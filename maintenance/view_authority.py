"""Derive a working construction from two registered upright orthographic drawings."""
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path


_VIEW_NAMES = {
    'front': {'f', 'front', 'frontal', 'anfas', 'анфас', 'спереди'},
    'profile': {'p', 'profile', 'side', 'leftprofile', 'rightprofile', 'профиль', 'сбоку'},
    'oblique': {'q', 'ql', 'qr', '34', '34left', '34right', '3q', '3quarter', '3quarters',
                'oblique', 'threequarter', 'threequarters', 'threequarterleft', 'threequarterright',
                'leftthreequarter', 'rightthreequarter', 'тричетверти', 'втричетверти'},
    'back': {'b', 'back', 'rear', 'сзади'},
}


def reference_orientation(view, spec=None):
    """Resolve a camera identity, including a named crop of a registered drawing."""
    for label in (view, (spec or {}).get('orientation'), (spec or {}).get('sheet')):
        normalized = ''.join(c for c in str(label).casefold() if c.isalnum())
        for orientation, names in _VIEW_NAMES.items():
            if normalized in names:
                return orientation
    return None


def is_advisory_view(view, spec=None):
    return reference_orientation(view, spec) == 'oblique'


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def sub(a, b):
    return [x-y for x, y in zip(a, b)]


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    length = norm(a)
    if length < 1e-10:
        raise ValueError("Degenerate camera or surface")
    return [n/length for n in a]


def project(matrix, xyz):
    uv = [dot(row, [*xyz, 1]) for row in matrix]
    if len(uv) == 3:
        if abs(uv[2]) < 1e-10:
            raise ValueError("Point at infinity in check view")
        return [uv[0]/uv[2], uv[1]/uv[2]]
    return uv


def camera_basis(views, front, profile):
    f, p = (views[v]['matrix'] for v in (front, profile))
    if len(f) != 2 or len(p) != 2:
        raise ValueError("Prepare upright orthographic working references first")
    rows = [r[:3] for r in (f[0], f[1], p[0])]
    axes = [unit(r) for r in rows]
    if (max(abs(dot(a,b)) for a,b in itertools.combinations(axes,2)) > 1e-6
            or dot(axes[1],unit(p[1][:3])) < 1-1e-8):
        raise ValueError("Front and profile must share vertical and have perpendicular horizontal axes")
    return rows


def span_distance(uv, span):
    a,b = span
    v = sub(b,a)
    t = min(1, max(0, dot(sub(uv,a),v)/dot(v,v))) if dot(v,v) else 0
    return math.dist(uv, [val+t*d for val,d in zip(a,v)])


def user_targets(graph, base):
    targets = {}
    for decision in graph['form_review']['decisions']:
        if decision.get('source') != 'user' or not decision.get('answer'):
            continue
        record = decision
        if decision.get('working_markup'):
            record = json.loads((base/decision['working_markup']).read_text())
        if record.get('source') != 'user' or record.get('answer') != decision['answer']:
            raise ValueError("User decision and working markup disagree")
        ident = record.get('observation', record.get('point_id'))
        xyz = record.get('xyz_design')
        if not ident or not isinstance(xyz,list) or len(xyz)!=3 or not all(math.isfinite(x) for x in xyz):
            raise ValueError(f"Link accepted decision {decision['id']} to its working controls before applying automatic resolution")
        candidates = [p['id'] for p in graph['points'] if p['id']==ident or p['label']==ident]
        if len(candidates)!=1 or (candidates[0] in targets and targets[candidates[0]]!=xyz):
            raise ValueError(f"Ambiguous control for {decision['id']}")
        targets[candidates[0]] = xyz
    return targets


def transfer_point(point, front, profile, matrices, rows, pinned):
    obs = point['views']
    if point['id'] in pinned:
        return pinned[point['id']], 'user'
    pair = [obs.get(v,{}) for v in (front,profile)]
    if any(o.get('status') not in ('observed','design') or 'xy' not in o for o in pair):
        return None, 'missing_pair'
    if point.get('kind','').startswith('view-local'):
        return None, 'view_dependent'
    proven = {front,profile} == set(point.get('fit_views',[]))
    design = any(o['status']=='design' for o in pair) and point.get('xyz') is not None
    if not (proven or design or point.get('correspondence')=='same_landmark'):
        return None, 'correspondence_open'
    f, p = (matrices[v] for v in (front,profile))
    coords = [pair[0]['xy'][0]-f[0][3], pair[0]['xy'][1]-f[1][3], pair[1]['xy'][0]-p[0][3]]
    # In this registered orthogonal basis each row controls one independent dimension.
    xyz = [sum(c*r[k]/dot(r,r) for c,r in zip(coords,rows)) for k in range(3)]
    source = 'authorized_design' if design else 'front_profile'
    return xyz, source


def derive(graph, base, front, profile, source_record):
    if graph['form_review'].get('automatic_resolution'):
        raise ValueError("Regenerate from the original observations")
    if any(is_advisory_view(v, graph['views'].get(v)) for v in (front, profile)):
        raise ValueError('A three-quarter reference cannot serve as the front or profile')
    rows = camera_basis(graph['views'], front, profile)
    matrices = {v: spec.get('matrix') for v, spec in graph['views'].items()}

    def observation_projection(view, xyz):
        try:
            matrix = matrices[view]
            if len(matrix) not in (2,3) or any(len(row) != 4 for row in matrix):
                raise ValueError(f'{view}: invalid projection matrix')
            uv = project(matrix, xyz)
            if not all(math.isfinite(n) for n in uv):
                raise ValueError(f'{view}: nonfinite projection')
            return uv
        except (ValueError, KeyError, TypeError, IndexError):
            if not is_advisory_view(view, graph['views'].get(view)):
                raise
            return None

    locked = user_targets(graph,base)
    active = copy.deepcopy(graph)
    coords = {}
    exact = set()
    tolerances = {}
    for point in active['points']:
        xyz,method = transfer_point(point,front,profile,matrices,rows,locked)
        if point.get('kind')=='view-local endpoint' and xyz is None:
            continue
        if xyz is None and point.get('xyz') is not None and point.get('status') in ('checked','fit_only'):
            # Leave a compatible earlier fit intact when one governing view is missing.
            point.update(resolution='secondary_estimate',authority_limit=method,exact_placement=False)
            coords[point['id']]=point['xyz']
            continue
        point['exact_placement'] = xyz is not None
        point.update(xyz=xyz, source_fit_status=point.get('status'), resolution=method,
                     status='working_target' if xyz is not None else 'open', fit_views=[], check_views=[])
        for key in ('condition','world_uncertainty_H'):
            point.pop(key,None)
        for v,obs in point['views'].items():
            for key in ('projection','residual','distance_to_span'):
                obs.pop(key,None)
            if xyz is None:
                continue
            uv = observation_projection(v, xyz)
            if uv is None:
                obs['projection_note'] = 'advisory camera unavailable'
                continue
            obs['projection'] = uv
            try:
                if 'xy' in obs:
                    obs['residual'] = math.dist(uv,obs['xy'])
                elif 'xy_span' in obs:
                    obs['distance_to_span'] = span_distance(uv,obs['xy_span'])
            except (ValueError, TypeError, IndexError):
                if not is_advisory_view(v, graph['views'].get(v)):
                    raise
                obs['projection_note'] = 'advisory mark unavailable'
        if xyz is not None:
            coords[point['id']] = xyz
            exact.add(point['id'])
            tolerances[point['id']] = min((point['views'][v]['u']/norm(row) for v,row in
                                           ((front,rows[0]),(front,rows[1]),(profile,rows[2]))
                                           if v in point['views'] and 'u' in point['views'][v]),default=0)
            if method != 'user':
                point['fit_views'] = [front,profile]
            point['constraint'] = 'User-selected or automatically authorized working target; see resolution and original evidence.'
    for line in active['lines']:
        ids = line.get('ordered_controls')
        if not ids and line['kind']=='support span':
            ids = line['ends']
        if ids and (len(ids)<2 or [ids[0],ids[-1]] != line['ends']):
            raise ValueError(f"Inconsistent ordered controls: {line['id']}")
        if ids and all(k in coords for k in ids):
            line['working_controls'] = ids
            line['exact_placement'] = all(k in exact for k in ids)
            line['working_views'] = {}
            for v in line['views']:
                path = [observation_projection(v, coords[k]) for k in ids]
                if None not in path:
                    line['working_views'][v] = path
    for plane in active['planes']:
        previous = plane.pop('normal_unit',None)
        for k in ('offset','max_deviation_H','equation'):
            plane.pop(k,None)
        plane['confidence']='open_supports'
        if not all(k in coords for k in plane['anchors']):
            continue
        xs=[coords[k] for k in plane['anchors']]
        if len(xs)<3:
            continue
        normals=[cross(sub(b,a),sub(c,a)) for a,b,c in itertools.combinations(xs,3)]
        best=max(normals,key=norm)
        if norm(best)<1e-9:
            continue
        n=unit(best)
        if previous and dot(n,previous)<0:
            n=[-x for x in n]
        offset=-sum(dot(n,q) for q in xs)/len(xs)
        deviation=max(abs(dot(n,q)+offset) for q in xs)
        confidence='uses_secondary_estimates'
        if all(k in exact for k in plane['anchors']):
            tolerance=min(tolerances[k] for k in plane['anchors'])
            confidence='working_support_plane' if deviation<=tolerance else 'nonplanar_supports'
        plane.update(normal_unit=n,offset=offset,max_deviation_H=deviation,
                     equation='n·X + offset = 0',confidence=confidence)
    active['form_review']['automatic_resolution'] = {
        'mode':'front_profile','front':front,'profile':profile,'source_graph':source_record,
        'priority':['existing_user_decision','front_u_and_v','profile_u'],
        'remaining_views':'compare to source in native pixels; never feed discrepancies back into the working controls'}
    return active


def file_record(path):
    return {'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def verify_revision(graph, directory):
    policy = graph['form_review'].get('automatic_resolution')
    if policy is None:
        return
    if policy['mode']!='front_profile':
        raise ValueError("Unknown automatic resolution mode")
    rec=policy['source_graph']
    if Path(rec['path']).name!=rec['path']:
        raise ValueError("Expected the sibling source graph")
    source=directory/rec['path']
    if file_record(source)!=rec:
        raise ValueError("Automatic resolution source changed")
    expected=derive(json.loads(source.read_text()),directory,policy['front'],policy['profile'],rec)
    if expected!=graph:
        raise ValueError("Working targets differ from the authorized source and policy; regenerate the revision")
