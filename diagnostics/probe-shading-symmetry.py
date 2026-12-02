"""Compare reflected evaluated corner normals on matching physical triangles.

Blender -b scene.blend --python-exit-code 1 --python probe-shading-symmetry.py
        -- manifest.json output.json
Manifest: {"plane":{"point":[0,0,0],"normal":[1,0,0]},
"groups":[{"id":"ears","objects":["Ear.R","Ear.L"],
"position_key_precision":6,"max_angle_degrees":0.1}]}.
This is a shading diagnostic, not a shape/anatomy/likeness score. It requires
corresponding triangle geometry. Unmatched or ambiguous triangle keys make a
group not_comparable; do not quietly discard those regions. Use probe-forms
for physical symmetry. The position key precision is decimal places in world
units and is recorded. Review a symmetric gray render as an independent check.
"""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector

def measure(job):
 plane=job['plane'];origin=Vector(plane['point']);axis=Vector(plane['normal'])
 if axis.length<1e-12:raise ValueError('Nonzero reflection normal required')
 axis.normalize();dg=bpy.context.evaluated_depsgraph_get();groups=[]
 if not job.get('groups'):raise ValueError('Groups required')
 for group in job['groups']:
  records=[];precision=group.get('position_key_precision',6)
  if not isinstance(precision,int) or not 0<=precision<=12:raise ValueError('Precision must be integer 0..12')
  tolerance=group.get('max_angle_degrees')
  if tolerance is not None and not 0<=tolerance<=180:raise ValueError('Angle tolerance must be in 0..180')
  for name in group['objects']:
   obj=bpy.context.scene.objects[name]
   if obj.type!='MESH':raise ValueError('Expected mesh: '+name)
   ev=obj.evaluated_get(dg);em=ev.to_mesh()
   try:
    em.calc_loop_triangles();nm=ev.matrix_world.to_3x3().inverted().transposed()
    for tri in em.loop_triangles:
     points=[ev.matrix_world@em.vertices[i].co for i in tri.vertices];normals=[(nm@em.corner_normals[i].vector).normalized() for i in tri.loops]
     if any(n.length<.99 for n in normals):raise ValueError('Invalid corner normal')
     records.append({'object':name,'triangle':tri.index,'points':points,'normals':normals})
   finally:ev.to_mesh_clear()
  if not records:raise ValueError('Empty mesh group')
  key=lambda points:tuple(sorted(tuple(round(v[a],precision) for a in range(3)) for v in points));lookup={}
  for row in records:lookup.setdefault(key(row['points']),[]).append(row)
  rows=[];missing=[];ambiguous=[];max_position_delta=0
  for row in records:
   reflected=[p-2*(p-origin).dot(axis)*axis for p in row['points']];matches=lookup.get(key(reflected),[])
   if len(matches)!=1:
    (missing if not matches else ambiguous).append({'object':row['object'],'triangle':row['triangle'],'matches':len(matches)});continue
   other=matches[0];used=set()
   for p,n in zip(reflected,row['normals']):
    j=min(range(3),key=lambda j:(other['points'][j]-p).length)
    if j in used:raise ValueError('Triangle key precision collapsed distinct corners; increase precision')
    used.add(j);max_position_delta=max(max_position_delta,(other['points'][j]-p).length)
    expected=n-2*n.dot(axis)*axis;actual=other['normals'][j];distance=(expected-actual).length
    angle=math.degrees(2*math.asin(min(1,distance/2)))
    rows.append({'object':row['object'],'triangle':row['triangle'],'point':list(p),'angle_degrees':angle})
  maximum=max((r['angle_degrees'] for r in rows),default=None)
  state='not_comparable' if missing or ambiguous else 'diagnostic' if tolerance is None else 'pass' if maximum<=tolerance else 'fail'
  groups.append({'id':group['id'],'objects':group['objects'],'triangles':len(records),'compared_corners':len(rows),'position_key_precision':precision,'max_matched_position_delta_world':max_position_delta,'unmatched_triangles':missing,'ambiguous_triangles':ambiguous,'max_angle_degrees':maximum,'mean_angle_degrees':sum(r['angle_degrees'] for r in rows)/len(rows) if rows else None,'angle_limit_degrees':tolerance,'worst':sorted(rows,key=lambda r:-r['angle_degrees'])[:12],'status':state})
 path=Path(bpy.data.filepath)
 return {'scene':str(path),'scene_sha256':hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,'plane':plane,'method':'evaluated reflected corner vectors on matched physical triangles','not_a_likeness_score':True,'groups':groups}

if __name__=='__main__':
 manifest,output=map(Path,sys.argv[sys.argv.index('--')+1:]);output.write_text(json.dumps(measure(json.loads(manifest.read_text())),indent=2)+'\n')
