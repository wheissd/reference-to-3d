"""Fit a candidate 3D witness to named image observations.

Blender: -b scene.blend --python-exit-code 1 --python probe-correspondence.py
         -- manifest.json output.json
Manifest: {"points":[{"id":"lip midline", "role":"hypothesis",
"observations":[{"camera":"F","xy":[256,123],"tolerance_px":1},
{"camera":"P","xy":[310,128],"tolerance_px":1}]}]}.
Pixel centers, top-left origin on the full native render canvas.
Only explicitly homologous points should be tested. A moving silhouette
extremum, tone boundary or occluded landmark is not an automatic point
correspondence. Compatibility does not validate the semantic annotation.
A passing fit supplies a witness within every declared tolerance. A failed
least-squares fit does not prove infeasibility; another point may satisfy
all intervals. The tool is read-only and supports registered orthographic cameras.
"""
import json,sys
from pathlib import Path
import bpy
import numpy as np

def measure(job):
    s=bpy.context.scene
    if s.render.use_border:raise ValueError('Use full native render canvas')
    width=s.render.resolution_x*s.render.resolution_percentage//100
    height=s.render.resolution_y*s.render.resolution_percentage//100
    def rows(name):
        o=s.objects[name]
        if o.type!='CAMERA' or o.data.type!='ORTHO':raise ValueError('Registered orthographic camera required')
        frame=o.data.view_frame(scene=s);l,r=min(v.x for v in frame),max(v.x for v in frame)
        b,t=min(v.y for v in frame),max(v.y for v in frame)
        m=np.array(o.matrix_world.normalized());right,up,origin=m[:3,0],m[:3,1],m[:3,3]
        sx,sy=width/(r-l),height/(t-b)
        return np.array([sx*right,-sy*up]),np.array([-sx*(np.dot(right,origin)+l)-.5,sy*(t+np.dot(up,origin))-.5])
    if not job.get('points'):raise ValueError('No point correspondences supplied')
    if 'canvas' in job and job['canvas'] != [width,height]:raise ValueError('Manifest and native render canvas differ')
    result=[]
    for point in job['points']:
        obs=point['observations'];matrices=[];targets=[];tolerances=[]
        if len({o['camera'] for o in obs})<2:raise ValueError('At least two distinct registered views are required')
        for o in obs:
            a,c=rows(o['camera']);tol=o['tolerance_px']
            if tol<=0:raise ValueError('Positive native-pixel tolerance required')
            matrices.append(a);targets.append(np.array(o['xy'])-c);tolerances.extend([tol]*2)
        a=np.vstack(matrices);b=np.concatenate(targets);w=1/np.array(tolerances)
        xyz,_,rank,singular=np.linalg.lstsq(a*w[:,None],b*w,rcond=None)
        observations=[]
        for o in obs:
            m,c=rows(o['camera']);pred=m@xyz+c;delta=pred-np.array(o['xy'])
            observations.append({**o,'xy':list(o['xy']),'predicted_px':pred.tolist(),'residual_px':delta.tolist(),'distance_px':float(np.linalg.norm(delta))})
        good=all(o['distance_px']<=o['tolerance_px'] for o in observations)
        result.append({'id':point['id'],'role':point.get('role','hypothesis'),'rank':int(rank),
                       'status':'underconstrained' if rank<3 else 'compatible' if good else 'fit_outside_tolerance',
                       'fitted_world_point':xyz.tolist(),'observations':observations,
                       'condition_number':float(singular[0]/singular[-1]) if rank==3 else None})
    return {'scene':bpy.data.filepath,'canvas':[width,height],'method':'weighted orthographic least squares witness; a failed fit is unresolved, not proof of incompatible constraints; semantic correspondence needs separate verification','points':result}

if __name__=='__main__':
    manifest,output=map(Path,sys.argv[sys.argv.index('--')+1:])
    output.write_text(json.dumps(measure(json.loads(manifest.read_text())),indent=2,ensure_ascii=False)+'\n')
