#!/usr/bin/env python3
"""Compile named controls and shared boundary patches into standalone bpy code.

Pure stdlib; run outside Blender. This builds a described surface, not anatomy
recognition or automatic source fitting. Read references/shape-construction.md.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def vec(value):
    if len(value) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in value):
        raise ValueError('Expected three finite coordinates')
    return tuple(float(v) for v in value)


def add(a, b): return tuple(x+y for x, y in zip(a, b))
def sub(a, b): return tuple(x-y for x, y in zip(a, b))
def mul(a, s): return tuple(x*s for x in a)
def lerp(a, b, t): return add(mul(a, 1-t), mul(b, t))
def distance(a, b): return math.sqrt(sum(x*x for x in sub(a, b)))


def compile_spec(spec, resolution=None):
    if spec.get('schema') != 'shape-patches-v1':
        raise ValueError('schema must be shape-patches-v1')
    sampling = spec.get('sampling', 'legacy_uniform')
    if sampling not in ('legacy_uniform', 'source_corners'):
        raise ValueError('Unknown sampling mode: '+str(sampling))
    if resolution is None:
        resolution = spec.get('resolution', 1 if sampling == 'source_corners' else 3)
    if not isinstance(resolution, int) or not 1 <= resolution <= 16:
        raise ValueError('resolution must be an integer in 1..16')
    raw = spec['controls']; controls = {}; visiting = set()

    def resolve(name):
        if name in controls: return controls[name]
        if name in visiting: raise ValueError('Cyclic control: '+name)
        visiting.add(name); value = raw[name]
        if 'xyz' in value:
            out = vec(value['xyz'])
        else:
            weights = value['mix']
            if not weights or abs(sum(weights.values())-1) > 1e-8:
                raise ValueError('Derived control weights must sum to one: '+name)
            out = (0., 0., 0.)
            for parent, weight in weights.items(): out = add(out, mul(resolve(parent), weight))
            out = add(out, vec(value.get('offset', [0, 0, 0])))
        if not value.get('role') or not value.get('evidence'):
            raise ValueError('Control needs role and source/hypothesis evidence: '+name)
        controls[name] = out; visiting.remove(name); return out

    for name in raw: resolve(name)
    curves = spec['curves']
    knots = {i/resolution for i in range(resolution+1)}
    for name, points in curves.items():
        if len(points) < 2: raise ValueError('Curve needs at least two controls: '+name)
        for point in points: resolve(point)
        knots.update(i/(len(points)-1) for i in range(len(points)))
    knots = sorted(knots)
    curve_knots = {}
    if sampling == 'source_corners':
        # Opposite patch boundaries share one parameter axis. Linked patches
        # inherit only the samples necessary for those continuous edge strips.
        links = {name: set() for name in curves}
        midpoint = set()
        for patch in spec['patches']:
            for a, b in [('bottom', 'top'), ('left', 'right')]:
                left, right = (patch[k].lstrip('-') for k in (a, b))
                links[left].add(right)
                links[right].add(left)
                if any(patch.get('interior_offset', [])):
                    midpoint.update((left, right))
        for first in curves:
            if first in curve_knots:
                continue
            strip = {first}
            queue = [first]
            while queue:
                neighbors = links[queue.pop()] - strip
                strip.update(neighbors)
                queue.extend(neighbors)
            samples = {i/resolution for i in range(resolution+1)}
            for name in strip:
                count = len(curves[name])-1
                samples.update(i/count for i in range(count+1))
            if midpoint & strip:
                samples.add(.5)
            ordered = sorted(samples)
            for name in strip:
                curve_knots[name] = ordered


    def sample(ref, t):
        reverse = ref.startswith('-'); name = ref[1:] if reverse else ref
        points = curves[name]
        t = 1-t if reverse else t
        u = max(0., min(1., t))*(len(points)-1)
        index = min(int(u), len(points)-2)
        return lerp(controls[points[index]], controls[points[index+1]], u-index)

    vertices = []; faces = []; patch_ids = []; lookup = {}; groups = {}

    def vertex(point):
        key = tuple(round(x, 10) for x in point)
        if key not in lookup: lookup[key] = len(vertices); vertices.append(vec(point))
        return lookup[key]

    def group(name, indices): groups.setdefault(name, set()).update(indices)

    names = set()
    for patch in spec['patches']:
        name = patch['id']
        if name in names: raise ValueError('Duplicate patch: '+name)
        names.add(name)
        b, t, l, r = [patch[k] for k in ('bottom', 'top', 'left', 'right')]
        knots_u = curve_knots.get(b.lstrip('-'), knots)
        knots_v = curve_knots.get(l.lstrip('-'), knots)
        corners = [sample(b, 0), sample(b, 1), sample(t, 0), sample(t, 1)]
        for a, c in [(corners[0], sample(l, 0)), (corners[1], sample(r, 0)),
                     (corners[2], sample(l, 1)), (corners[3], sample(r, 1))]:
            if distance(a, c) > 1e-8: raise ValueError('Boundary endpoints disagree: '+name)
        if patch.get('diagonal') not in ('ac', 'bd'):
            raise ValueError('Choose an explicit ac/bd diagonal: '+name)
        bow = vec(patch.get('interior_offset', [0, 0, 0]))
        if patch.get('surface') == 'plane':
            a, c = sub(corners[1], corners[0]), sub(corners[2], corners[0])
            normal = (a[1]*c[2]-a[2]*c[1], a[2]*c[0]-a[0]*c[2], a[0]*c[1]-a[1]*c[0])
            length = distance(normal, (0, 0, 0))
            if length < 1e-10: raise ValueError('Degenerate plane: '+name)
            for ref in (b, t, l, r):
                for k in curve_knots.get(ref.lstrip('-'), knots):
                    error = abs(sum(x*y for x, y in zip(sub(sample(ref, k), corners[0]), normal)))/length
                    if error > 1e-7: raise ValueError('Nonplanar boundary labeled plane: '+name)
            if distance(bow, (0, 0, 0)) > 1e-10: raise ValueError('Plane cannot have interior offset')
        elif patch.get('surface') != 'turn':
            raise ValueError('surface must be plane or turn: '+name)
        grid = []
        for v in knots_v:
            row = []
            for u in knots_u:
                bilinear = lerp(lerp(corners[0], corners[1], u), lerp(corners[2], corners[3], u), v)
                point = sub(add(lerp(sample(b, u), sample(t, u), v),
                                lerp(sample(l, v), sample(r, v), u)), bilinear)
                point = add(point, mul(bow, 16*u*(1-u)*v*(1-v)))
                row.append(vertex(point))
            grid.append(row)
        group('patch:'+name, [i for row in grid for i in row])
        for ref, indices in [(b, grid[0]), (t, grid[-1]),
                             (l, [row[0] for row in grid]), (r, [row[-1] for row in grid])]:
            group('curve:'+ref.lstrip('-'), indices)
        for j in range(len(knots_v)-1):
            for i in range(len(knots_u)-1):
                a, b0, c, d = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
                triangles = [(a,b0,c),(a,c,d)] if patch['diagonal']=='ac' else [(a,b0,d),(b0,c,d)]
                for triangle in triangles:
                    if patch.get('flip'): triangle = tuple(reversed(triangle))
                    faces.append(triangle); patch_ids.append(name)
    if spec.get('mirror_x'):
        original = list(vertices); original_faces = list(faces); original_ids = list(patch_ids)
        mirrored = [vertex((-x,y,z)) for x,y,z in original]
        for face, patch in zip(original_faces, original_ids):
            reflected = tuple(mirrored[i] for i in reversed(face))
            if set(reflected) != set(face): faces.append(reflected); patch_ids.append(patch+':mirror')
        for name, ids in list(groups.items()):
            groups[name+':mirror'] = {mirrored[i] for i in ids}
    for name, point in controls.items():
        key = tuple(round(x, 10) for x in point)
        if key in lookup: group('control:'+name, [lookup[key]])
    if not faces: raise ValueError('No surface patches')
    degenerate = []
    for i, face in enumerate(faces):
        a, b, c = [vertices[j] for j in face]
        ab, ac = sub(b,a), sub(c,a)
        cross = (ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0])
        if distance(cross,(0,0,0)) < 1e-12: degenerate.append(i)
    if degenerate: raise ValueError('Degenerate triangles: '+str(degenerate[:10]))
    digest = hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    payload = {'object':spec['object'], 'vertices':vertices, 'faces':faces,
               'groups':{k:sorted(v) for k,v in groups.items()}, 'spec_sha256':digest,
               'color':spec.get('color',[.42,.42,.42,1])}
    independent = sum('xyz' in c for c in raw.values())
    report = {'schema':'shape-patches-v1','spec_sha256':digest,'controls_total':len(raw),
              'explicit_xyz_controls':independent,'explicit_coordinate_scalars':independent*3,
              'derived_controls':len(raw)-independent,'patches':len(spec['patches']),
              'interior_offset_scalars':sum(3 for p in spec['patches'] if 'interior_offset' in p),
              'vertices':len(vertices),'triangles':len(faces),'resolution':resolution,
              'sampling':sampling,
              'scope':'described surface only; no automatic source fitting or anatomy certification'}
    return payload, report


def blender_code(payload):
    data = repr(json.dumps(payload,separators=(',',':')))
    return f'''import bpy, json, bmesh
shape = json.loads({data})
name = shape['object']
if bpy.data.objects.get(name) is not None:
    raise ValueError('Candidate name exists; use a new revision name: '+name)
mesh = bpy.data.meshes.new(name)
mesh.from_pydata(shape['vertices'], [], shape['faces'])
mesh.update()
obj = bpy.data.objects.new(name, mesh)
bpy.context.collection.objects.link(obj)
for name, indices in shape['groups'].items():
    group = obj.vertex_groups.new(name=name)
    group.add(indices, 1.0, 'REPLACE')
material = bpy.data.materials.new(shape['object']+' material')
material.use_nodes = True
node = next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
node.inputs['Base Color'].default_value = shape['color']
node.inputs['Roughness'].default_value = .85
material.diffuse_color = shape['color']
mesh.materials.append(material)
obj['shape_spec_sha256'] = shape['spec_sha256']
obj['construction'] = 'shared boundary Coons patches; explicit corner diagonals'
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.to_mesh(mesh)
bm.free()
print('SHAPE_CREATED',obj.name,len(mesh.vertices),len(mesh.polygons),shape['spec_sha256'])
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True);parser.add_argument('--resolution',type=int)
    parser.add_argument('--stdout-code',action='store_true')
    args=parser.parse_args();spec=json.loads(args.spec.read_text())
    payload,report=compile_spec(spec,args.resolution)
    code=blender_code(payload)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(code)
    args.manifest.parent.mkdir(parents=True,exist_ok=True);args.manifest.write_text(json.dumps(report,indent=2)+'\n')
    print(code if args.stdout_code else json.dumps(report))


if __name__=='__main__': main()
