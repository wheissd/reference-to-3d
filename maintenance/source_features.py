"""Compare independently inventoried drawing features with their released construction."""
import hashlib
import json
import math

from math import ceil, floor, hypot, inf, isfinite

from view_authority import cross, dot, is_advisory_view, reference_orientation, project, span_distance, sub


def part_digest(part):
    encoded = json.dumps(part, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def topology_digest(part):
    return part_digest({'vertex_count': len(part['vertices']), 'faces': part['faces']})


def inspect_topology_locks(parts, locks):
    for name, expected in locks.items():
        if name not in parts or topology_digest(parts[name]) != expected:
            raise ValueError(f'{name}: approved vertex count or ordered face layout changed')


def edges(path):
    return list(zip(path, path[1:]))


def face_edges(face):
    return {tuple(sorted(e)) for e in edges(face + face[:1])}


def directed_distance(path, target):
    if len(path) < 2 or len(target) < 2:
        raise ValueError('A source line needs two distinct ends')
    worst = 0
    for a,b in edges(path):
        steps = max(2, math.ceil(math.dist(a,b)))
        for i in range(steps+1):
            xy = [p+(q-p)*i/steps for p,q in zip(a,b)]
            worst = max(worst, min(span_distance(xy,e) for e in edges(target)))
    return worst


def line_bearing(trace, path, tol):
    """Distinguish rotation from translation on a trace straight enough to define an axis."""
    a,b=trace[0],trace[-1]
    length=math.dist(a,b)
    if length<=2*tol or any(span_distance(p,(a,b))>tol for p in trace):
        return None
    def nearest(p):
        def foot(seg):
            start,end=seg
            direction=[y-x for x,y in zip(start,end)]
            length2=sum(x*x for x in direction)
            t=sum((x-y)*z for x,y,z in zip(p,start,direction))/length2 if length2 else 0
            return [x+min(1,max(0,t))*y for x,y in zip(start,direction)]
        return min((foot(e) for e in edges(path)),key=lambda q:math.dist(q,p))
    c,d=nearest(a),nearest(b)
    def angle(start,end):return math.degrees(math.atan2(end[1]-start[1],end[0]-start[0]))
    delta=abs((angle(a,b)-angle(c,d)+90)%180-90)
    limit=math.degrees(math.asin(2*tol/length))
    return {'error_deg':delta,'tolerance_deg':limit,'passed':math.dist(c,d)>0 and delta<=limit+1e-6}


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def triangles(points):
    """First valid ear in cyclic order, flattening along the dominant normal.
    
    This explicitly defines the diagonal on warped loops. Pass exported triangles
    as faces when their particular diagonals matter. Loops must be simple in
    this projection. A polygon that cannot be triangulated raises ValueError.
    """
    if len(points) == 3:
        yield (0, 1, 2)
        return
    edges = [cross(a, b) for a, b in zip(points, points[1:] + points[:1])]
    normal = [sum(axis) for axis in zip(*edges)]
    drop = max(range(3), key=lambda i: abs(normal[i]))
    if normal[drop] == 0:
        raise ValueError("Zero-area or self-intersecting polygon")
    # Cyclic retained axes preserve the sign of the selected normal component.
    flat = [(p[(drop+1) % 3], p[(drop+2) % 3]) for p in points]
    sign = 1 if normal[drop] > 0 else -1
    remaining = list(range(len(points)))
    while len(remaining) > 3:
        for pos, b in enumerate(remaining):
            a, c = remaining[pos-1], remaining[(pos+1) % len(remaining)]
            if sign * turn(flat[a], flat[b], flat[c]) <= 0:
                continue
            if any(all(sign * turn(flat[i], flat[j], flat[k]) >= 0
                       for i, j in ((a, b), (b, c), (c, a)))
                   for k in remaining if k not in (a, b, c)):
                continue
            yield a, b, c
            del remaining[pos]
            break
        else:
            raise ValueError("No ear in polygon; supply explicit triangles")
    yield tuple(remaining)


def visible_witness(parts, matrix, xy, expected_part_id, expected_face_ids, tolerance_px):
    """For affine views cross(pixel_right, pixel_down) points away from camera.
    For pinhole views positive homogeneous w increases away from the camera.
    """
    if not isfinite(tolerance_px) or tolerance_px < 0:
        raise ValueError("Tolerance must be finite and nonnegative")
    if len(matrix) not in (2, 3) or any(len(row) != 4 for row in matrix):
        raise ValueError("Expected a 2x4 affine or 3x4 pinhole camera")
    perspective = len(matrix) == 3
    depth_axis = cross(matrix[0][:3], matrix[1][:3])
    if (perspective and dot(matrix[2][:3], depth_axis) == 0) or not any(depth_axis):
        raise ValueError("Singular camera")
    if not perspective:
        depth_axis = tuple(value / hypot(*depth_axis) for value in depth_axis)
    x, y = xy
    wanted = set(expected_face_ids)
    candidates = []
    for part in parts:
        vertices = part["vertices"]
        uvw = [tuple(dot(row, (*p, 1)) for row in matrix) for p in vertices]
        if not perspective:
            uvw = [(*uv, 1) for uv in uvw]
        for face_id, face in enumerate(part["faces"]):
            corners = [uvw[i] for i in face]
            if all(w <= 0 for _, _, w in corners):
                continue
            if all(w > 0 for _, _, w in corners):
                us, vs = zip(*[(u/w, v/w) for u, v, w in corners])
                if (max(us) < x-tolerance_px or min(us) > x+tolerance_px or
                        max(vs) < y-tolerance_px or min(vs) > y+tolerance_px):
                    continue
            world = [vertices[i] for i in face]
            target = part["id"] == expected_part_id and face_id in wanted
            for i, j, k in triangles(world):
                a, b, c = corners[i], corners[j], corners[k]
                # Homogeneous edge functions also work across the camera plane.
                edges = (cross(b, c), cross(c, a), cross(a, b))
                determinant = dot(a, edges[0])
                if determinant:
                    depths = tuple(dot(depth_axis, world[t]) for t in (i, j, k))
                    candidates.append((edges, determinant, depths, target))

    def at(u, v):
        pixel = (u, v, 1)
        near_target = near_other = inf
        for edges, determinant, depths, target in candidates:
            weights = [dot(edge, pixel) for edge in edges]
            total = sum(weights)
            if not total or min(weights) < 0 < max(weights):
                continue
            # weights / total are barycentric coordinates on the WORLD triangle.
            depth = determinant / total if perspective else dot(weights, depths) / total
            if perspective and depth <= 0:
                continue
            if target:
                near_target = min(near_target, depth)
            else:
                near_other = min(near_other, depth)
        if not isfinite(near_target):
            return False
        if not isfinite(near_other):
            return True
        epsilon = 1e-10 * max(1, abs(near_target), abs(near_other))
        return near_target < near_other - epsilon

    if at(x, y):
        return True
    return any(at(u, v)
               for v in range(ceil(y-tolerance_px), floor(y+tolerance_px)+1)
               for u in range(ceil(x-tolerance_px), floor(x+tolerance_px)+1)
               if (u-x)**2 + (v-y)**2 <= tolerance_px**2 and (u, v) != (x, y))


def section_extents(part, binding, axis):
    """Measure the supported width against a physical cut through the bound shell faces."""
    if len(axis)!=2: raise ValueError('use two extents for the measured section')
    normal=binding['cut_normal']
    if len(normal)!=3 or abs(math.hypot(*normal)-1)>1e-6: raise ValueError('invalid section normal')
    a,b=axis
    length=math.dist(a,b)
    if not length: raise ValueError('zero section span')
    direction=[(y-x)/length for x,y in zip(a,b)]
    if abs(sum(x*y for x,y in zip(direction,normal)))>1e-6: raise ValueError('span outside cut plane')
    faces=part['faces']
    ids=binding.get('cut_faces',range(len(faces)))
    if any(type(i)!=int or not 0<=i<len(faces) for i in ids): raise ValueError('invalid section face')
    values=[]
    for i in ids:
        for u,v in edges(faces[i]+faces[i][:1]):
            p,q=part['vertices'][u],part['vertices'][v]
            dp,dq=(sum((x-y)*n for x,y,n in zip(point,a,normal)) for point in (p,q))
            if abs(dp)<1e-10: point=p
            elif dp*dq<0:
                point=[x+dp/(dp-dq)*(y-x) for x,y in zip(p,q)]
            else: continue
            values.append(sum((x-y)*n for x,y,n in zip(point,a,direction)))
    if not values: raise ValueError('section misses the bound shell')
    return [[x+t*n for x,n in zip(a,direction)] for t in (min(values),max(values))]


def compare_feature(feature, binding, graph, parts):
    kind=feature['kind']
    if kind=='retained':
        approved=feature['approved']
        if not feature.get('decision') or set(approved)!=set(feature['parts']):
            raise ValueError('missing accepted revision or part')
        for name in feature['parts']:
            if part_digest(parts[name])!=approved[name]:
                raise ValueError(f'{name}: accepted geometry or placement changed')
        return {}
    if len(feature['parts'])!=1:
        raise ValueError('bind a feature to its physical component')
    part=parts[feature['parts'][0]]
    vertex=part['vertices']
    faces=part['faces']
    if kind in ('crease','edge'):
        chain=part['guides'].get(binding.get('guide'))
        if not chain or len(chain)<2:
            raise ValueError('missing physical edge chain')
        allowed={tuple(sorted(e)) for e in edges(chain)}
        edge_owners={}
        for face_id,face in enumerate(faces):
            for edge in face_edges(face):
                edge_owners.setdefault(edge,set()).add(face_id)
        mesh_edges=set(edge_owners)
        if not allowed<=mesh_edges:
            raise ValueError('guide leaves the mesh')
    elif kind=='section':
        line=next((l for l in graph['lines'] if l['id']==binding.get('section') and l['kind']=='section'
                   and l['component']==part['component']),None)
        if line is None:
            raise ValueError('missing registered section')
        pts={p['id']:p['xyz'] for p in graph['points']}
        axis=section_extents(part,binding,[pts[i] for i in line.get('ordered_controls',line['ends'])])
    elif kind not in ('surface','marking'):
        raise ValueError('unknown construction kind')

    sides=binding.get('faces',{})
    if kind in ('crease','surface','marking'):
        names=feature['sides']
        if not names or set(sides)!=set(names) or (kind=='crease' and len(set(names))!=2):
            raise ValueError('missing named neighbouring surfaces')
        for ids in sides.values():
            if not ids or any(type(i)!=int or not 0<=i<len(faces) for i in ids):
                raise ValueError('surface binding outside mesh')
        if kind=='crease':
            a,b=(set(sides[k]) for k in names)
            if a&b or any(not allowed<=set.union(*(face_edges(faces[i]) for i in patch)) for patch in (a,b)):
                raise ValueError('the two patches must meet along the same physical edge')
            def normal(face):
                points=[vertex[i] for i in face]
                n=[sum((p[(i+1)%3]-q[(i+1)%3])*(p[(i+2)%3]+q[(i+2)%3])
                       for p,q in edges(points+points[:1])) for i in range(3)]
                length=math.hypot(*n)
                if not length: raise ValueError('zero-area neighbouring face')
                return [x/length for x in n]
            lo,hi=feature.get('turn_deg',[1e-5,180])
            if not 0<lo<=hi<=180:raise ValueError('invalid supported crease-angle range')
            for edge in allowed:
                pair=[normal(faces[next(i for i in side if edge in face_edges(faces[i]))]) for side in (a,b)]
                turn=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(*pair))))))
                if not lo<=turn<=hi: raise ValueError('adjacent planes lose the declared turn')
    def measure(view, obs, label):
        if obs['role'] not in ('fit', 'check'):
            raise ValueError('unknown source observation role')
        cam=graph['views'][view]['matrix']
        tol=obs['tolerance_px']
        if type(tol) not in (int,float) or not math.isfinite(tol) or tol<=0:
            raise ValueError('invalid source uncertainty')
        metrics={};bearing=None
        if kind in ('edge','crease','section'):
            if kind=='section':
                path=[project(cam,p) for p in axis]
            else:
                run=binding.get('visible_runs',{}).get(label,chain)
                closed=chain[0]==chain[-1]
                search=(chain+chain[1:]) if closed else chain
                matches=any(path[start:start+len(run)]==run for path in (search,search[::-1])
                            for start in range(len(path)-len(run)+1))
                if not 2<=len(run)<=len(chain) or len(set(run))<2 or not matches:
                    raise ValueError('visible span leaves its named guide')
                path=[project(cam,vertex[i]) for i in run]
            trace=obs['xy']
            if len(trace)<2 or len({tuple(p) for p in trace})<2:
                raise ValueError('mark more than one source position')
            if any(len(p)!=2 or not all(math.isfinite(n) for n in p) for p in trace):
                raise ValueError('invalid source coordinate')
            if obs.get('fragment'):
                metrics['trace_px']=directed_distance(trace,path)
            else:
                metrics['trace_px']=max(directed_distance(trace,path),directed_distance(path,trace))
                if trace[0]!=trace[-1]:
                    metrics['ends_px']=min(max(math.dist(trace[0],p[0]),math.dist(trace[-1],p[-1])) for p in (path,path[::-1]))
            bearing=line_bearing(trace,path,tol)
        witnesses=obs.get('interior',{})
        if kind in ('surface','marking') and not witnesses:
            raise ValueError('missing interior source evidence')
        if kind=='crease' and set(witnesses)!=set(sides) and not obs.get('side_visibility'):
            raise ValueError('document which adjacent side is hidden or indistinct')
        misses=[]
        if kind in ('edge','crease') and metrics['trace_px']<=tol:
            for start,end in edges(trace):
                probes=[start,[(x+y)/2 for x,y in zip(start,end)],end]
                for xy in probes:
                    segment=min(range(len(path)-1),key=lambda i:span_distance(xy,path[i:i+2]))
                    owners=edge_owners[tuple(sorted(run[segment:segment+2]))]
                    if not visible_witness(parts.values(),cam,xy,part['id'],owners,tol):
                        misses.append('edge')
                        break
                if misses: break
        for side,samples in witnesses.items():
            if side not in sides or not samples:
                raise ValueError('unbound interior witness')
            for xy in samples:
                if not visible_witness(parts.values(),cam,xy,part['id'],sides[side],tol):
                    misses.append(side)
        return {'distances':metrics,'tolerance_px':tol,'outside':misses,'bearing':bearing,
                       'passed':all(v<=tol+1e-6 for v in metrics.values()) and not misses and (bearing is None or bearing['passed'])}

    def reserved_span(obs):
        held=obs['held_out']
        if obs['role']!='fit' or held['role']!='check' or held==obs:
            raise ValueError('reserve a separate visible span on a fit view')
        fit_points={tuple(p) for p in obs.get('xy',[])}
        check_points={tuple(p) for p in held.get('xy',[])}
        if kind in ('edge','crease','section') and not check_points-fit_points:
            raise ValueError('held-out span repeats fitted source marks')
        fit_samples={tuple(p) for pts in obs.get('interior',{}).values() for p in pts}
        check_samples={tuple(p) for pts in held.get('interior',{}).values() for p in pts}
        if kind in ('surface','marking') and not check_samples-fit_samples:
            raise ValueError('held-out interior repeats fitted source marks')
        return held

    observations = feature['views']
    cameras = graph['views']
    if any(not is_advisory_view(v) for v in observations.keys() - cameras.keys()):
        raise ValueError('observation refers to an unregistered view')
    visible = set()
    independent = False
    results = {}
    for view, camera in cameras.items():
        advisory = len(cameras) > 1 and is_advisory_view(view, camera)
        if view not in observations:
            if not advisory:
                raise ValueError(f'{view}: missing required view observation (mark hidden features explicitly)')
            results[view] = {'authority': 'advisory', 'passed': False, 'note': 'no observation'}
            continue
        obs = observations[view]
        label = view
        try:
            if obs['role'] == 'hidden':
                if not obs.get('reason'):
                    raise ValueError('explain hidden evidence')
                continue
            results[view] = measure(view, obs, view)
            if advisory:
                results[view]['authority'] = 'advisory'
            else:
                visible.add(view)
                independent |= obs['role'] == 'check'
            if 'held_out' in obs:
                label = view + '/held_out'
                results[label] = measure(view, reserved_span(obs), label)
                if advisory:
                    results[label]['authority'] = 'advisory'
                else:
                    independent = True
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            if not advisory:
                raise ValueError(f'{label}: {exc}') from exc
            results[label] = {'authority': 'advisory', 'passed': False, 'note': str(exc)}

    pair = {reference_orientation(v, cameras[v]) for v in visible} >= {'front', 'profile'}
    if not visible or (len(visible) > 1 and not (independent or pair)) or (len(visible) == 1 and not feature.get('depth_limit')):
        raise ValueError('reserve an independent visible observation or state the single-view depth limit')
    return results


def inspect_hand_volumes(shell, inventory=None):
    """Verify whole-hand volume independently of a successful line or silhouette fit."""
    inventory = inventory or {}
    designs = inventory.get('hand_designs', {})
    expected = {'thumb': 2, 'index': 3, 'middle': 3, 'ring': 3, 'little': 3}
    parts = {part['id']: part for part in shell['parts']}
    if set(designs) - parts.keys():
        raise ValueError('The inventoried hand is missing from the shell')
    for name, part in parts.items():
        normalized = name.lower().replace('-', '_').replace('.', '_')
        anatomical = normalized in {'hand', 'hand_l', 'hand_r', 'left_hand', 'right_hand',
                                    'hand_left', 'hand_right', 'l_hand', 'r_hand'}
        if not (anatomical or name in designs or 'hand_sections' in part or part.get('anatomical_role') == 'hand'):
            continue
        sections = part.get('hand_sections')
        if not sections:
            raise ValueError(f'{name}: supply full wrist, palm and digit sections; a local study cannot release a hand')
        counts = expected
        if name in designs and 'phalanges' in designs[name]:
            design = designs[name]
            counts = design['phalanges']
            if not design.get('evidence') or not counts or any(type(n) != int or n < 1 for n in counts.values()):
                raise ValueError(f'{name}: give the drawing evidence for the intended digit plan')
        digits = sections.get('digits', {})
        tips = part.get('tip_rims', {})
        if set(digits) != set(counts) or set(tips) != set(counts):
            raise ValueError(f'{name}: digit inventory and tip rims must match the anatomical plan')
        from collections import defaultdict
        owners = defaultdict(list)
        edges_by_face = [face_edges(face) for face in part['faces']]
        for face, face_rim in enumerate(edges_by_face):
            for edge in face_rim:
                owners[edge].append(face)
        neighbors = defaultdict(set)
        for a,b in owners:
            neighbors[a].add(b)
            neighbors[b].add(a)
        # Contact at one vertex cannot seat a finger. Connect faces across shared edges.
        island = {}
        for face in range(len(edges_by_face)):
            if face in island:
                continue
            island[face] = face
            pending = [face]
            while pending:
                for edge in edges_by_face[pending.pop()]:
                    for adjacent in owners[edge]:
                        if adjacent not in island:
                            island[adjacent] = face
                            pending.append(adjacent)

        def ring_island(ring):
            a = ring[0]
            b = ring[1] if len(ring) > 1 else next(iter(neighbors[a]))
            return island[owners[tuple(sorted((a,b)))][0]]

        rings = [sections.get('wrist'), sections.get('palm')]
        checked = set()

        def section(label, ring, is_digit):
            if (not isinstance(ring, list) or len(ring) < 3 or
                    any(type(i) != int or not 0 <= i < len(part['vertices']) for i in ring) or
                    len(set(ring)) != len(ring) or not face_edges(ring) <= owners.keys()):
                raise ValueError(f'{name}/{label}: expected a closed section made of real surface edges')
            if is_digit and any(len(owners[e]) != 2 for e in face_edges(ring)):
                raise ValueError(f'{name}/{label}: digit section has exposed edges around its perimeter')
            key = frozenset(ring)
            if key in checked:
                raise ValueError(f'{name}/{label}: reuses the same section')
            checked.add(key)
            points = [part['vertices'][i] for i in ring]
            center = [sum(axis) / len(points) for axis in zip(*points)]
            radial = [sub(p, center) for p in points]
            area_vector = [sum(axis) for axis in zip(*(cross(p, q) for p, q in zip(radial, radial[1:] + radial[:1])))]
            area2 = math.hypot(*area_vector)
            diameter = max(math.dist(p, q) for p in points for q in points)
            # Gross degeneracy guard. Actual anatomical depth is determined by source and side-view evidence.
            if not diameter or area2 < (.40 if is_digit else .12) * diameter**2:
                raise ValueError(f'{name}/{label}: cross-section collapses in depth')
            normal = [v / area2 for v in area_vector]
            if max(abs(dot(p, normal)) for p in radial) > .15 * diameter:
                raise ValueError(f'{name}/{label}: section folds out of its cross-sectional plane')
            if is_digit:
                spans = [sub(q, p) for p, q in zip(points, points[1:] + points[:1])]
                # Collinear subdivisions add no bevel. Count actual convex turns around the section.
                turns = sum(dot(cross(a, b), normal) > .12 * math.hypot(*a) * math.hypot(*b)
                            for a, b in zip(spans, spans[1:] + spans[:1]))
                if turns < 6:
                    raise ValueError(f'{name}/{label}: finger needs a rounded faceted perimeter')
            return center, normal, area2

        def chain(label, loops, digit=False):
            stations = [section(f'{label}/{i}', ring, digit) for i, ring in enumerate(loops)]
            if len({ring_island(ring) for ring in loops}) != 1:
                raise ValueError(f'{name}/{label}: disconnected section stations')
            for (a, na, _), (b, nb, _) in zip(stations, stations[1:]):
                delta = sub(b, a)
                length = math.hypot(*delta)
                if not length or min(abs(dot(n, delta)) for n in (na, nb)) < .25 * length:
                    raise ValueError(f'{name}/{label}: section stations must progress across the finger or palm volume')
            return stations
        chain('wrist-palm', rings)
        for digit, count in counts.items():
            if len(digits[digit]) != count + 1:
                raise ValueError(f'{name}/{digit}: mark each joint section and the distal pad')
            loops = digits[digit]
            stations = chain(digit, loops, True)
            if ring_island(loops[0]) != ring_island(rings[0]):
                raise ValueError(f'{name}/{digit}: digit is detached from the wrist and palm surface')
            cap = tips[digit]
            if not cap or not isinstance(cap, list):
                raise ValueError(f'{name}/{digit}: supply the terminal rim or a surface pole')
            if len(cap) == 1:
                pole = cap[0]
                if type(pole) != int or pole not in neighbors or len(neighbors[pole]) < 3:
                    raise ValueError(f'{name}/{digit}: invalid terminal pole')
                tip, tip_area = part['vertices'][pole], 0
            else:
                tip, _, tip_area = section(f'{digit}/tip', cap, False)
            pad, axis, pad_area = stations[-1]
            direction = sub(pad, stations[-2][0])
            if dot(direction, axis) < 0:
                axis = [-v for v in axis]
            if dot(sub(tip, pad), axis) <= 0 or tip_area >= .95 * pad_area:
                raise ValueError(f'{name}/{digit}: distal pad needs a tapering terminal turn')
            # Cutting the pad ring separates this tip from every proximal station.
            seen = set(loops[-1])
            if seen.intersection(cap) or ring_island(cap) != ring_island(loops[-1]):
                raise ValueError(f'{name}/{digit}: the tip must continue beyond its own pad')
            branch = [cap[0]]
            wanted = set(loops[-2])
            while branch:
                v = branch.pop()
                if v in seen:
                    continue
                if v in wanted:
                    raise ValueError(f'{name}/{digit}: the marked tip is outside its own distal branch')
                if any(len(owners[tuple(sorted((v, neighbor)))]) != 2 for neighbor in neighbors[v]):
                    raise ValueError(f'{name}/{digit}: terminal pad has an open surface edge')
                seen.add(v)
                branch.extend(neighbors[v] - seen)
        if len(set(island.values())) != 1:
            raise ValueError(f'{name}: disconnected surface in the physical hand part')


def audit(inventory, bindings, graph, shell):
    if inventory['scope']!=graph['scope'] or shell['scope']!=graph['scope']:
        raise ValueError('source feature scope differs from the shell')
    cameras = graph['views']
    sheets = inventory['sheets']
    unverified = sheets.keys() - cameras.keys()
    if any(not is_advisory_view(v) for v in unverified):
        raise ValueError('source features refer to unregistered drawings')
    for view, camera in cameras.items():
        digest = graph['sources'].get(camera.get('sheet'), {}).get('sha256')
        if not digest or sheets.get(view) != digest:
            if len(cameras) == 1 or not is_advisory_view(view, camera):
                raise ValueError(f'{view}: source features refer to different registered drawings')
            unverified.add(view)
    parts={p['id']:p for p in shell['parts']}
    inspect_topology_locks(parts, inventory.get('topology_locks', {}))
    features=inventory['features']
    ids=[f['id'] for f in features]
    if not features or len(ids)!=len(set(ids)) or set(bindings)-set(ids):
        raise ValueError('missing, duplicate or unlisted source feature')
    covered={p for f in features for p in f['parts']}
    if covered!=set(parts):
        raise ValueError('source feature coverage differs from shell parts: '+str(sorted(covered^set(parts))))
    out={}
    for f in features:
        key=f['id']
        try:
            if key not in bindings:
                raise ValueError('source feature omitted from the handoff')
            checked = f
            if unverified and f['kind'] != 'retained':
                checked = dict(f, views={k:v for k,v in f['views'].items() if k not in unverified})
            views=compare_feature(checked,bindings[key],graph,parts)
            for view in unverified:
                views[view] = {'authority':'advisory', 'passed':False, 'note':'drawing unavailable or revision mismatch'}
            out[key]={'passed':all(v['passed'] for v in views.values() if v.get('authority') != 'advisory'), 'views':views}
        except (ValueError, KeyError, IndexError, TypeError) as e:
            out[key]={'passed':False,'error':str(e)}
    return out
