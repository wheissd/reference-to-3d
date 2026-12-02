"""Locate construction seams on evaluated geometry; never certify likeness.

Blender -b scene.blend --python-exit-code 1 --python probe-transition-edges.py
        -- manifest.json output.json

Manifest: {"scene_sha256":"...", "cameras":["HEAD_Q","HEAD_F","HEAD_P"],
"objects":[{"name":"Head", "raw_polygon_count":574,
"regions":{"cheek":[10,11,12],"chin":[20,21]},
"boundaries":[{"regions":["cheek","chin"],"role":"sharp"}],
"shading_jump_degrees":1, "physical_turn_degrees":20}]}.
Region polygon IDs are bound to this exact saved scene. Regenerate mappings
after topology changes. Internal edges are expected continuous. Cross-region
edges are always reported; unlisted boundaries stay unresolved. Thresholds
locate candidates, not aesthetic defects. Inspect first visibility and actual
sections before fixing geometry or normals. Separate objects need fit checks.
"""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def angle(a,b):
    return math.degrees(2*math.asin(min(1,(a.normalized()-b.normalized()).length/2)))

def measure(job):
    path=Path(bpy.data.filepath)
    actual=hashlib.sha256(path.read_bytes()).hexdigest()
    if actual!=job['scene_sha256']:raise ValueError('Scene hash mismatch; refresh semantic mapping')
    if not job.get('objects'):raise ValueError('At least one semantic object required')
    scene=bpy.context.scene;output=[]
    cameras={n:scene.objects[n] for n in job.get('cameras',[])}
    width=scene.render.resolution_x*scene.render.resolution_percentage/100
    height=scene.render.resolution_y*scene.render.resolution_percentage/100
    for spec in job['objects']:
        ob=scene.objects[spec['name']];mesh=ob.data
        if ob.type!='MESH' or len(mesh.polygons)!=spec['raw_polygon_count']:raise ValueError('Raw mesh mapping mismatch')
        regions=spec['regions'];owners={}
        if not regions:raise ValueError('Semantic regions required')
        for name,ids in regions.items():
            if len(set(ids))<2:raise ValueError('A semantic patch must contain more than one polygon')
            for i in ids:
                if i in owners or not 0<=i<len(mesh.polygons):raise ValueError('Duplicate or invalid region face')
                owners[i]=name
        policies={}
        for item in spec.get('boundaries',[]):
            pair=tuple(sorted(item['regions']));role=item['role']
            if len(pair)!=2 or any(n not in regions for n in pair) or role not in ['sharp','continuous','unresolved']:raise ValueError('Invalid boundary policy')
            policies[pair]=role
        shading_limit=spec['shading_jump_degrees'];physical_limit=spec['physical_turn_degrees']
        if not 0<=shading_limit<=180 or not 0<=physical_limit<=180:raise ValueError('Invalid angle limit')
        # Temporary provenance attribute survives Mirror without relying on its
        # output face ordering. It is removed and the scene is never saved.
        attr=mesh.attributes.new('_r2d_probe_source_face','INT','FACE')
        for i,v in enumerate(attr.data):v.value=i+1
        mesh.update();bpy.context.view_layer.update()
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh()
        try:
            em.calc_loop_triangles();provenance=em.attributes.get(attr.name)
            if not provenance:raise ValueError('Modifier dropped face provenance')
            normal_matrix=ev.matrix_world.to_3x3().inverted().transposed()
            vertices=[ev.matrix_world@v.co for v in em.vertices];edges={};triangles=[]
            for t in em.loop_triangles:
                raw=provenance.data[t.polygon_index].value-1
                if not 0<=raw<len(mesh.polygons):raise ValueError('Invalid evaluated provenance')
                a,b,c=(vertices[i] for i in t.vertices);normal=(b-a).cross(c-a)
                if normal.length<1e-14:raise ValueError('Degenerate evaluated triangle')
                record={'triangle':t.index,'raw_polygon':raw,'region':owners.get(raw),'normal':normal.normalized(),
                        'corners':{v:(normal_matrix@em.corner_normals[l].vector).normalized() for v,l in zip(t.vertices,t.loops)}}
                triangles.append(record)
                for a,b in zip(t.vertices,list(t.vertices)[1:]+list(t.vertices)[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append(t.index)
            rows=[];open_edges=[]
            for edge,ts in edges.items():
                touching=[triangles[i] for i in ts]
                if not any(t['region'] is not None for t in touching):continue
                if len(ts)!=2:
                    open_edges.append({'edge':edge,'triangle_count':len(ts)});continue
                a,b=touching;names=[a['region'],b['region']]
                internal=names[0] is not None and names[0]==names[1]
                role='continuous' if internal else policies.get(tuple(sorted(n or '<unmapped>' for n in names)),'unresolved')
                jumps=[angle(a['corners'][v],b['corners'][v]) for v in edge]
                physical=angle(a['normal'],b['normal']);mid=(vertices[edge[0]]+vertices[edge[1]])/2
                projection={}
                for name,cam in cameras.items():
                    p=world_to_camera_view(scene,cam,mid);projection[name]=[p.x*width,(1-p.y)*height,p.z]
                flags=[]
                if role=='continuous':
                    if max(jumps)>shading_limit:flags.append('corner_normal_jump')
                    if physical>physical_limit:flags.append('physical_turn')
                rows.append({'edge':edge,'triangles':ts,'raw_polygons':[a['raw_polygon'],b['raw_polygon']],
                  'regions':names,'internal':internal,'boundary_role':role,'corner_jump_degrees':jumps,
                  'physical_turn_degrees':physical,'midpoint_world':list(mid),'camera_pixels_depth':projection,'candidates':flags})
            candidates=[i for i,row in enumerate(rows) if row['candidates']]
            remaining=set(candidates);chains=[]
            while remaining:
                seed=remaining.pop();chain=[seed];points=set(rows[seed]['edge']);changed=True
                while changed:
                    linked={i for i in remaining if points.intersection(rows[i]['edge'])};changed=bool(linked)
                    remaining-=linked
                    for i in linked:chain.append(i);points.update(rows[i]['edge'])
                chains.append(chain)
            summaries={}
            for name in regions:
                inside=[row for row in rows if row['internal'] and row['regions'][0]==name]
                summaries[name]={'internal_edges':len(inside),'max_corner_jump_degrees':max((max(x['corner_jump_degrees']) for x in inside),default=None),
                                 'max_physical_turn_degrees':max((x['physical_turn_degrees'] for x in inside),default=None)}
            output.append({'object':ob.name,'regions':summaries,'limits':{'shading_jump_degrees':shading_limit,'physical_turn_degrees':physical_limit},
                           'edges':rows,'candidate_edge_chains':chains,'open_or_nonmanifold_edges':open_edges,
                           'unresolved_boundary_edges':sum(x['boundary_role']=='unresolved' for x in rows),
                           'status':'inspection_required' if candidates or open_edges or any(x['boundary_role']=='unresolved' for x in rows) else 'no_candidates_at_declared_limits'})
        finally:
            ev.to_mesh_clear();mesh.attributes.remove(attr);mesh.update()
    assert actual==hashlib.sha256(path.read_bytes()).hexdigest()
    return {'scene':str(path),'scene_sha256':actual,'immutable_file':True,'objects':output,
            'limits':'Candidate locator only. Projection is not first-visible ownership. Unmapped boundaries, physical sections, reference style and whole-component review remain separate checks.'}

if __name__=='__main__':
    manifest,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.write_text(json.dumps(measure(json.loads(manifest.read_text())),indent=2)+'\n')
