"""Project semantic points from the actual evaluated mesh of a saved scene.

Blender -b scene.blend --python-exit-code 1 --python project-landmarks.py
        -- manifest.json output.json
Manifest: {"canvas":[512,1024],"views":["F","Q","P"],
"objects":[{"name":"Head","group_prefix":"POINT_"}]}.
Every selected full-weight vertex group must name exactly one evaluated
vertex. A spec may list explicitly retired names in inactive_groups; those
must exist and have zero full-weight vertices. They are reported separately,
never silently skipped. Mirrored semantic groups are supported. Output pixels refer to the
full unbordered canvas declared in the manifest, not a cropped render or
an exported copy of the builder's input coordinates. Projection alone does
not establish visibility, semantic correspondence or a rendered contour.
Use probe-visible and the shaded review for those checks.
"""
import argparse
import bpy,json,sys,hashlib,math
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'maintenance'))
from view_authority import is_advisory_view

def check_placement(lock, measured, mesh):
    """Compare evaluated vertices to the coordinator's frozen first-pass plan."""
    expected = lock['points']
    if not isinstance(expected, dict) or not expected:
        raise ValueError('A placement lock must declare its named points')
    actual = {row['group']: row for row in measured}
    issues = []
    if 'counts' in lock:
        for label, count in [('vertices', len(mesh.vertices)), ('faces', len(mesh.polygons))]:
            planned = lock['counts'][label]
            if type(planned) is not int or planned < 0:
                raise ValueError('Invalid planned count: '+label)
            if count != planned:
                issues.append(f'{label}: expected {planned}, found {count}')
    max_world = max_pixels = 0.0
    on_surface = {i for polygon in mesh.polygons for i in polygon.vertices}

    def coordinate(value, size):
        if len(value) != size or not all(math.isfinite(v) for v in value):
            raise ValueError('Invalid coordinate in placement lock')
        return value

    for name in sorted(actual.keys() ^ expected.keys()):
        issues.append(f'{name}: ' + ('missing vertex group' if name in expected else 'unplanned vertex group'))
    for name in sorted(actual.keys() & expected.keys()):
        row, target = actual[name], expected[name]
        if row['evaluated_vertex'] not in on_surface:
            issues.append(f'{name}: vertex is detached from the surface')
        delta = math.dist(coordinate(row['world'], 3), coordinate(target['world'], 3))
        max_world = max(max_world, delta)
        if delta > 1e-5:
            issues.append(f'{name}: moved {delta:.8g} world units')
        if not target['pixels']:
            raise ValueError(f'{name}: missing planned projection')
        for view, pixel in target['pixels'].items():
            projected = row['views'][view]
            error = math.dist(coordinate(projected['pixel'], 2), coordinate(pixel, 2))
            max_pixels = max(max_pixels, error)
            if not projected['inside_frame'] or error > 0.01:
                issues.append(f'{name}/{view}: projection error {error:.6g} px, inside={projected["inside_frame"]}')
    edges = {edge for polygon in mesh.polygons for edge in polygon.edge_keys}
    for a, b in lock.get('edges', []):
        if a == b or a not in expected or b not in expected:
            raise ValueError(f'Invalid planned edge {a} -> {b}')
        if a in actual and b in actual:
            pair = tuple(sorted((actual[a]['evaluated_vertex'], actual[b]['evaluated_vertex'])))
            if pair not in edges:
                issues.append(f'{a} -> {b}: planned edge missing')
    if lock.get('faces'):
        # Ignore the cyclic starting corner, retaining winding and adjacency.
        def cycle(indices):
            ids = tuple(indices)
            start = ids.index(min(ids))
            return ids[start:] + ids[:start]
        faces = {cycle(poly.vertices) for poly in mesh.polygons}
        for face in lock['faces']:
            if len(set(face)) != len(face) or len(face) < 3 or any(n not in expected for n in face):
                raise ValueError(f'Invalid planned face {face}')
            if all(n in actual for n in face) and cycle(actual[n]['evaluated_vertex'] for n in face) not in faces:
                issues.append(f'{face}: planned face or winding missing')
    return {'pass': not issues, 'max_world_error': max_world, 'max_pixel_error': max_pixels,
            'matched_points': len(actual.keys() & expected.keys()), 'findings': issues}


def measure(job, require_placement=False):
 if require_placement and (not job.get('objects') or any('placement' not in obj for obj in job['objects'])):
  raise ValueError('First-pass verification requires an analysis placement lock on every declared object')
 s=bpy.context.scene;w,h=job['canvas'];rx,ry=s.render.resolution_x,s.render.resolution_y
 if w<=0 or h<=0 or not math.isclose(w/h,rx/ry,rel_tol=1e-9):raise ValueError('Positive full canvas must preserve scene aspect ratio')
 if not job.get('views') or not job.get('objects'):raise ValueError('Views and objects are required')
 cameras=[s.objects[n] for n in job['views']]
 if any(c.type!='CAMERA' for c in cameras):raise ValueError('Expected camera objects')
 dg=bpy.context.evaluated_depsgraph_get();points=[];hashes={};inactive=[];placements={}
 for spec in job['objects']:
  obj=s.objects[spec['name']];prefix=spec['group_prefix']
  if obj.type!='MESH' or not prefix:raise ValueError('Mesh object and nonempty semantic group prefix required')
  ev=obj.evaluated_get(dg);mesh=ev.to_mesh()
  try:
   start=len(points)
   groups=[g for g in obj.vertex_groups if g.name.startswith(prefix)]
   if not groups:raise ValueError('No semantic groups matched')
   retired=set(spec.get('inactive_groups',[]));matched={g.name for g in groups}
   if retired-matched:raise ValueError('Inactive names did not match semantic groups: '+repr(sorted(retired-matched)))
   verts=[ev.matrix_world@v.co for v in mesh.vertices]
   hashes[obj.name]=hashlib.sha256(json.dumps([list(v) for v in verts],separators=(',',':')).encode()).hexdigest()
   for g in groups:
    ids=[v.index for v in mesh.vertices if any(x.group==g.index and x.weight>=.99999 for x in v.groups)]
    if g.name in retired:
     if ids:raise ValueError(f'{obj.name}/{g.name}: declared inactive but has full-weight vertices')
     inactive.append({'object':obj.name,'group':g.name,'full_weight_vertices':0});continue
    if len(ids)!=1:raise ValueError(f'{obj.name}/{g.name}: expected one full-weight vertex, found {len(ids)}')
    point=verts[ids[0]];views={}
    for camera in cameras:
     uv=world_to_camera_view(s,camera,point)
     views[camera.name]={'pixel':[uv.x*w-.5,(1-uv.y)*h-.5],'camera_depth':uv.z,'inside_frame':bool(0<=uv.x<=1 and 0<=uv.y<=1 and camera.data.clip_start<=uv.z<=camera.data.clip_end)}
    points.append({'object':obj.name,'group':g.name,'evaluated_vertex':ids[0],'world':list(point),'views':views})
   if 'placement' in spec:
    if obj.name in placements:raise ValueError('Duplicate locked object: '+obj.name)
    placements[obj.name]=check_placement(spec['placement'],points[start:],mesh)
  finally:ev.to_mesh_clear()
 path=Path(bpy.data.filepath)
 result = {'scene':str(path),'scene_sha256':hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,'canvas':[w,h],'pixel_space':'full unbordered declared canvas; centers at integer indices, top-left origin','evaluated_world_vertices_sha256':hashes,'points':points,'explicitly_inactive_groups':inactive}

 if placements:result['placement']=placements
 return result

def check_source_tests(path, result, job):
    """Compare the reopened scene with observations frozen on the original views."""
    data = json.loads(path.read_text())
    w, h = result['canvas']
    if data['canvas'] != [w, h] or not data['tests']:
        raise ValueError('Source checks require a matching canvas and at least one observation')
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = {(p['object'], p['group']): p for p in result['points']}
    locked_edges = {obj['name']: {tuple(sorted(e)) for e in obj['placement'].get('edges', [])}
                    for obj in job['objects']}
    def registered_camera(name, source):
        if name not in job['views']:
            raise ValueError('Source uses an unregistered camera: '+name)
        original = (path.parent / source['path']).resolve()
        if hashlib.sha256(original.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Changed source image: '+name)
        image = bpy.data.images.load(str(original), check_existing=False)
        try:
            if tuple(image.size) != (w, h):
                raise ValueError('Source image dimensions differ: '+name)
        finally:
            bpy.data.images.remove(image)
        return scene.objects[name].evaluated_get(depsgraph)

    views, unavailable = {}, {}
    for name, source in data['images'].items():
        try:
            views[name] = registered_camera(name, source)
        except (OSError, KeyError, RuntimeError, TypeError, ValueError) as error:
            if not is_advisory_view(name, source):
                raise
            unavailable[name] = str(error)

    def pixel(value):
        if (len(value) != 2 or not all(math.isfinite(v) for v in value)
                or not (0 <= value[0] < w and 0 <= value[1] < h)):
            raise ValueError('Sample outside registered source image: '+str(value))
        return value

    def first_normal(cam, xy, owner):
        # Blender frame corners are top-right, bottom-right, bottom-left, top-left.
        if cam.data.type not in ('PERSP', 'ORTHO'):
            raise ValueError('Surface checks require a perspective or orthographic view')
        x, y = pixel(xy)
        tr, br, bl, tl = cam.data.view_frame(scene=scene)
        frame = tl + (tr-tl)*((x+.5)/w) + (bl-tl)*((y+.5)/h)
        direction = Vector((0, 0, -1)) if cam.data.type == 'ORTHO' else frame.normalized()
        origin = Vector((frame.x, frame.y, 0)) if cam.data.type == 'ORTHO' else Vector((0, 0, 0))
        near, far = cam.data.clip_start / -direction.z, cam.data.clip_end / -direction.z
        matrix = cam.matrix_world.normalized()
        hit, _, normal, _, obj, _ = scene.ray_cast(
            depsgraph, matrix @ (origin + near*direction),
            (matrix.to_3x3() @ direction).normalized(), distance=far-near)
        # Restrict these diagnostics to matching viewport/render visibility, opaque geometry.
        return normal.normalized() if hit and obj.name == owner and normal.length > 0 else None

    def compare(test, key, kind, view, owner):
        camera = views[view]
        if kind in ('landmark', 'edge_sample'):
            tolerance = test['tolerance_px']
            if not math.isfinite(tolerance) or tolerance <= 0:
                raise ValueError('Expected a positive source tolerance')
            target = pixel(test['pixel'])
            if kind == 'landmark':
                names = [test['group']]
            else:
                names = test['edge']
                if len(names) != 2 or tuple(sorted(names)) not in locked_edges[owner]:
                    raise ValueError('Source sample requires an edge declared in the placement lock: '+key)
            samples = [points[(owner, n)]['views'][view] for n in names if (owner, n) in points]
            error = None
            if len(samples) == len(names) and all(s['inside_frame'] for s in samples):
                nearest = Vector(samples[0]['pixel'])
                if kind == 'edge_sample':
                    delta = Vector(samples[1]['pixel']) - nearest
                    if delta.length_squared == 0:
                        raise ValueError('Cannot sample a collapsed projected edge: '+key)
                    fraction = (Vector(target)-nearest).dot(delta)/delta.length_squared
                    nearest += max(0.0, min(fraction, 1.0))*delta
                error = math.dist(nearest, target)
            row = {'error_px': error, 'pass': error is not None and error <= tolerance}
        elif kind == 'turn_order':
            margin = test['margin_deg']
            if not math.isfinite(margin) or not 0 < margin <= 180:
                raise ValueError('Expected a positive construction margin in degrees')
            row = {}
            for region in ('across', 'quiet'):
                if len(test[region]) != 2 or test[region][0] == test[region][1]:
                    raise ValueError('Use distinct interior pixels for each surface pair')
                a, b = [first_normal(camera, xy, owner) for xy in test[region]]
                row[region+'_deg'] = math.degrees(a.angle(b)) if a is not None and b is not None else None
            across, quiet = row['across_deg'], row['quiet_deg']
            row['pass'] = across is not None and quiet is not None and across-quiet >= margin
        return row

    outcomes = {}
    for test in data['tests']:
        key, kind, view, owner = (test[k] for k in ('id', 'kind', 'view', 'object'))
        if not key or key in outcomes or not test.get('evidence') or owner not in result['placement']:
            raise ValueError('Expected unique ID, source evidence and a locked object: '+str(key))
        if kind not in ('landmark', 'edge_sample', 'turn_order'):
            raise ValueError('Unknown source check: '+kind)
        advisory = is_advisory_view(view, data['images'].get(view, test))
        try:
            row = compare(test, key, kind, view, owner)
        except (KeyError, TypeError, ValueError) as error:
            if not advisory:
                raise
            row = {'pass': False, 'unavailable': unavailable.get(view, str(error))}
        row.update(view=view, advisory=advisory)
        outcomes[key] = row
    required = [row for row in outcomes.values() if not row['advisory']]
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'pass': bool(required) and all(row['pass'] for row in required), 'tests': outcomes}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--require-placement', action='store_true')
    parser.add_argument('--source-tests', type=Path, help='Coordinator-owned observations from original registered images')
    parser.add_argument('--analysis-proof', type=Path, help='Preflight readback retained by the coordinator')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.analysis_proof and not args.source_tests:
        parser.error('--analysis-proof requires --source-tests')
    job = json.loads(args.manifest.read_text())
    result = measure(job, require_placement=args.require_placement or bool(args.source_tests))
    if args.source_tests:
        result['placement_manifest_sha256'] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
        result['source_fit'] = check_source_tests(args.source_tests, result, job)
        result['stage'] = 'execution' if args.analysis_proof else 'analysis'
        tests_pass = result['source_fit']['pass']
        placement_pass = all(check['pass'] for check in result['placement'].values())
        if args.analysis_proof:
            proof_bytes = args.analysis_proof.read_bytes()
            proof = json.loads(proof_bytes)
            original = proof.get('source_fit', {})
            same_tests = original.get('sha256') == result['source_fit']['sha256']
            same_plan = proof.get('placement_manifest_sha256') == result['placement_manifest_sha256']
            if not (same_tests and same_plan and proof.get('stage') == 'analysis'
                    and proof.get('route') == 'visual_review'
                    and original.get('pass') is True and proof.get('placement')
                    and all(check['pass'] for check in proof['placement'].values())):
                raise ValueError('Missing passing preflight for the same source checks and placement plan')
            result['analysis_proof_sha256'] = hashlib.sha256(proof_bytes).hexdigest()
        if not placement_pass:
            result['route'] = 'correct_execution'
        elif not tests_pass:
            result['route'] = 'inspect_assembly_and_registration' if args.analysis_proof else 'revise_analysis'
        else:
            result['route'] = 'visual_review'
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    if any(not check['pass'] for check in result.get('placement', {}).values()):
        raise ValueError('First-pass placement differs from the frozen analysis; see '+str(args.output))
    if args.source_tests and not result['source_fit']['pass']:
        raise ValueError('Original-reference checks failed; see '+str(args.output))
