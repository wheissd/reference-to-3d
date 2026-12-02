"""Measure reflected anatomy and explicitly named planar surface patches.

Blender: -b scene.blend --python-exit-code 1 --python probe-forms.py
         -- manifest.json output.json

Manifest: {"plane": {"point": [0,0,0], "normal": [1,0,0]},
"meters_per_unit": 1, "groups": [{"id": "skin", "objects": ["Head"],
"bounds": [[-1,-1,1.45],[1,1,1.75]], "max_distance_mm": 0.1}]}.
Bounds and reflection plane are world coordinates. Bounds are optional,
are applied to source samples only, and should cover both paired sides.
Give both objects of a pair in one group. Hair, pose, expression and
intentional asymmetry need their own explicit scope; do not silently
mirror them. Tolerance is optional: without it the report is diagnostic.
Uses evaluated vertices and triangle centers, independent of vertex IDs.
Optional planes: [{"id":"cheek","object":"Head",
"vertex_group":"FORM_cheek", "max_distance_mm":0.05,
"max_normal_angle_degrees":1}]. Declare genuine planar patches only;
limits are construction-specific. Full-weight group vertices define
the patch. The script rejects collinear supports and empty patches.
It does not prove anatomical correctness, visible likeness or exact
continuous Hausdorff distance. Compare same sample scheme across versions.
"""
import hashlib,json,math,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def measure(job):
    if not job.get('groups') and not job.get('planes'):raise ValueError('No form checks supplied')
    point=Vector(job['plane']['point']);normal=Vector(job['plane']['normal'])
    if normal.length<1e-12:raise ValueError('Reflection normal must be nonzero')
    normal.normalize();scale=job.get('meters_per_unit',1)*1000
    if scale<=0:raise ValueError('meters_per_unit must be positive')
    dg=bpy.context.evaluated_depsgraph_get();result=[]
    for group in job.get('groups', []):
        verts=[];triangles=[];owners=[]
        for name in group['objects']:
            obj=bpy.context.scene.objects[name]
            if obj.type!='MESH':raise ValueError(f'{name}: expected mesh')
            evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
            try:
                mesh.calc_loop_triangles();base=len(verts)
                verts.extend(evaluated.matrix_world@v.co for v in mesh.vertices)
                triangles.extend(tuple(base+i for i in t.vertices) for t in mesh.loop_triangles)
                owners.extend([name]*len(mesh.loop_triangles))
            finally:evaluated.to_mesh_clear()
        if not triangles:raise ValueError('Empty surface')
        tree=BVHTree.FromPolygons(verts,triangles,all_triangles=True)
        bounds=group.get('bounds');rows=[]
        samples=[('vertex',i,v,None) for i,v in enumerate(verts)]
        for i,t in enumerate(triangles):
            a,b,c=(verts[k] for k in t);n=(b-a).cross(c-a)
            if n.length<1e-12:raise ValueError(f'Degenerate triangle in {group["id"]}: {i}')
            samples.append(('triangle_center',i,(a+b+c)/3,n.normalized()))
        for kind,index,p,n in samples:
            if bounds and not all(bounds[0][a]<=p[a]<=bounds[1][a] for a in range(3)):continue
            signed=(p-point).dot(normal)
            reflected=p-2*signed*normal
            nearest,tn,ti,distance=tree.find_nearest(reflected)
            if nearest is None:raise ValueError('No mirrored surface')
            angle=None
            if n is not None:
                expected=n-2*n.dot(normal)*normal
                angle=math.degrees(math.acos(max(-1,min(1,expected.dot(tn)))))
            rows.append({'kind':kind,'index':index,'side':'positive' if signed>1e-8 else 'negative' if signed<-1e-8 else 'center',
                         'point':list(p),'reflected':list(reflected),'nearest':list(nearest),
                         'distance_mm':distance*scale,'normal_angle_degrees':angle,'target_object':owners[ti]})
        if not rows:raise ValueError(f'No samples in {group["id"]}')
        sides={s:[r['distance_mm'] for r in rows if r['side']==s] for s in ('negative','positive','center')}
        if not sides['negative'] or not sides['positive']:raise ValueError('Bounds must sample both sides of the symmetry plane')
        def stats(values):
            if not values:return None
            a=sorted(values)
            return {'count':len(a),'mean_mm':sum(a)/len(a),'p95_mm':a[math.ceil(.95*len(a))-1],'max_mm':a[-1]}
        summary=stats([r['distance_mm'] for r in rows]);tol=group.get('max_distance_mm')
        if tol is not None and tol<0:raise ValueError('Distance tolerance must be nonnegative')
        geometry=json.dumps({'vertices':[list(v) for v in verts],'triangles':triangles},separators=(',',':')).encode()
        result.append({'id':group['id'],'objects':group['objects'],'evaluated_geometry_sha256':hashlib.sha256(geometry).hexdigest(),
                       'vertices':len(verts),'triangles':len(triangles),'bounds':bounds,'summary':summary,
                       'by_side':{s:stats(v) for s,v in sides.items()},'max_distance_mm':tol,
                       'status':'diagnostic' if tol is None else 'pass' if summary['max_mm']<=tol else 'fail',
                       'worst_samples':sorted(rows,key=lambda r:r['distance_mm'],reverse=True)[:12]})
    return {'scene':bpy.data.filepath,'plane':job['plane'],'meters_per_unit':scale/1000,
            'method':'evaluated vertices + triangle centers reflected onto same grouped surface; sampled diagnostic',
            'groups':result, 'planes': [measure_plane(g,dg,scale) for g in job.get('planes', [])]}

def measure_plane(spec,dg,scale):
    obj=bpy.context.scene.objects[spec['object']]
    if obj.type!='MESH':raise ValueError('Plane region must be a mesh')
    gi=obj.vertex_groups[spec['vertex_group']].index
    evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
    try:
        ids={v.index for v in mesh.vertices if any(g.group==gi and g.weight>=.999 for g in v.groups)}
        if len(ids)<3:raise ValueError('Planar patch needs at least three supported vertices')
        xyz=np.array([list(evaluated.matrix_world@mesh.vertices[i].co) for i in sorted(ids)])
        center=xyz.mean(axis=0);_,singular,axes=np.linalg.svd(xyz-center,full_matrices=False)
        if singular[1]<max(1e-10,singular[0]*1e-6):raise ValueError('Plane supports are collinear or nearly collinear')
        normal=axes[-1];residual=np.abs((xyz-center)@normal)*scale
        mesh.calc_loop_triangles();angles=[];polygons={}
        for tri in mesh.loop_triangles:
            if not set(tri.vertices)<=ids:continue
            a,b,c=(evaluated.matrix_world@mesh.vertices[i].co for i in tri.vertices)
            tn=(b-a).cross(c-a)
            if tn.length<1e-12:raise ValueError('Collapsed triangle in planar patch')
            tn.normalize();angles.append(math.degrees(math.acos(min(1,abs(np.dot(tn,normal))))))
            polygons.setdefault(tri.polygon_index,[]).append(tn)
        if not angles:raise ValueError('Planar region contains no complete triangles')
        bends=[math.degrees(math.acos(max(-1,min(1,a.dot(b))))) for ns in polygons.values() for i,a in enumerate(ns) for b in ns[i+1:]]
        tol=spec.get('max_distance_mm');atol=spec.get('max_normal_angle_degrees')
        passed=(tol is None or max(residual)<=tol) and (atol is None or max(angles)<=atol)
        return {'id':spec['id'],'object':spec['object'],'vertex_group':spec['vertex_group'],
                'vertices':len(ids),'triangles':len(angles),'center':center.tolist(),'normal':normal.tolist(),
                'support_span_ratio':float(singular[1]/singular[0]),'max_distance_mm':float(max(residual)),
                'rms_distance_mm':float(np.sqrt(np.mean(residual**2))),'max_normal_angle_degrees':max(angles),
                'max_internal_polygon_bend_degrees':max(bends,default=0),
                'limits':{'distance_mm':tol,'normal_angle_degrees':atol},
                'status':'diagnostic' if tol is None and atol is None else 'pass' if passed else 'fail'}
    finally:evaluated.to_mesh_clear()

if __name__=='__main__':
    manifest,output=map(Path,sys.argv[sys.argv.index('--')+1:])
    output.write_text(json.dumps(measure(json.loads(manifest.read_text())),indent=2,ensure_ascii=False)+'\n')
