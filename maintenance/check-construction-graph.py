"""Check a linked source-geometry packet before passing it to modeling."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from view_authority import is_advisory_view, reference_orientation


def advisory(views, view):
    # A deliberately single-view study can measure its one supplied drawing.
    return not (len(views) == 1 and view in views) and is_advisory_view(view, views.get(view))


def required_views(views, names=None):
    return {v for v in (views if names is None else names) if not advisory(views, v)}


def advisory_issue(issue, views, advisory_zones=frozenset()):
    """A view can qualify a projection finding. It cannot waive physical geometry."""
    projection = {'registration', 'unregistered', 'projection', 'reprojection', 'source_fit',
                  'source_conflict', 'visibility', 'silhouette', 'coverage', 'missing_overlay'}
    if isinstance(issue, str):
        if issue in advisory_zones:
            return True
        view, sep, finding = issue.partition(':')
        # Native first-hit audits also use Q:excess:<owner> and Q:seam:<pair>.
        return bool(sep and advisory(views, view) and finding.partition(':')[0] in projection | {'excess', 'seam'})
    if isinstance(issue, dict):
        kinds = [issue[k] for k in ('kind', 'type', 'category') if k in issue]
        if not kinds or not all(k in projection for k in kinds):
            return False
        affected = issue.get('views', [])
        if not isinstance(affected, list):
            return False
        if 'view' in issue:
            affected = [*affected, issue['view']]
        return bool(affected) and all(advisory(views, v) for v in affected)
    return False


def review_closed(status, accepted, issues, views, advisory_zones=frozenset()):
    if not isinstance(issues, list) or any(not advisory_issue(i, views, advisory_zones) for i in issues):
        return False
    return status == accepted or (bool(issues) and status in {'open', 'review', 'pending'})


def optional_regions(rows, views):
    required = {r['id'] for r in rows if not advisory(views, r.get('view', r['id'].partition(':')[0]))}
    return {r['id'] for r in rows} - required


def crossed_outline(path):
    def orient(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    edges=list(zip(path,path[1:]+path[:1]))
    return any(orient(a,b,c)*orient(a,b,d)<0 and orient(c,d,a)*orient(c,d,b)<0
               for i,(a,b) in enumerate(edges) for c,d in edges[i+1:])


def check(graph, atlas, advisory_zones=frozenset()):
    issues = []
    views = graph["views"]
    sources = graph["sources"]
    rows = {k: {r["id"]: r for r in graph[k]} for k in ("points", "lines", "planes")}
    ids = [r["id"] for k in rows for r in graph[k]]
    if len(ids) != len(set(ids)):
        issues.append("duplicate geometry id")
    for view, spec in views.items():
        if advisory(views, view):
            continue
        sheet = sources.get(spec["sheet"])
        if not sheet:
            issues.append(f"{view}: unknown source")
            continue
        width, height = sheet["size"]
        x,y,right,bottom = spec["crop_xyxy"]
        if not (0 <= x < right <= width and 0 <= y < bottom <= height):
            issues.append(f"{view}: crop outside original")

    def position(view, xy):
        if view not in views or not isinstance(xy, (tuple,list)) or len(xy) != 2:
            return False
        x,y=xy
        if not all(isinstance(t,(int,float)) and math.isfinite(t) for t in (x,y)):
            return False
        l,t,r,b=views[view]["crop_xyxy"]
        return l<=x<r and t<=y<b

    for kind, index in rows.items():
        for rid, row in index.items():
            required = {"points":("kind","side","space","constraint"), "lines":("kind","confidence","constraint"),
                        "planes":("component","turn","build","test","confidence")}[kind]
            if not all(row.get(field) for field in ("label","views",*required)):
                issues.append(f"{rid}: missing name, evidence or construction semantics")
            for v, obs in row["views"].items():
                if advisory(views, v):
                    continue
                if v not in views:
                    issues.append(f"{rid}/{v}: undeclared view")
                    continue
                if kind == "points":
                    if not obs.get('status'):
                        issues.append(f"{rid}/{v}: missing visibility")
                    if 'xy' not in obs:
                        if not obs.get('note') or obs.get('status')=='observed':
                            issues.append(f"{rid}/{v}: unlocated point without explanation")
                    elif not (position(v,obs['xy']) and isinstance(obs.get('u'),(int,float)) and math.isfinite(obs['u']) and obs['u']>0):
                        issues.append(f"{rid}/{v}: missing tolerance or point outside crop")
                    continue
                if len(obs) < (3 if kind=='planes' else 2) or not all(position(v,xy) for xy in obs):
                    issues.append(f"{rid}/{v}: invalid trace or footprint")
                    continue
                if kind=='planes':
                    area=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(obs,obs[1:]+obs[:1])))/2
                    if area < 1: issues.append(f"{rid}/{v}: degenerate area")
                    if crossed_outline(obs): issues.append(f"{rid}/{v}: crossing surface boundary")
            links = {"lines":[("ends",rows["points"])],
                     "planes":[("anchors",rows["points"]),("lines",rows["lines"]),("adjacent",rows["planes"]),("atlas",atlas)]}.get(kind,[])
            for field, targets in links:
                native_only = field=='atlas' and (graph.get('schema')=='primary-guides-v1' or bool(row.get('native_evidence')))
                if not native_only and (field not in row or (not row[field] and field!='adjacent')):
                    issues.append(f"{rid}: missing {field}")
                    continue
                for t in row.get(field, []):
                    if field == 'atlas' and t in advisory_zones:
                        continue
                    if t not in targets or t==rid: issues.append(f"{rid}: invalid {field} {t}")
            if kind=='lines':
                if len(row.get("ends",[]))!=2:
                    issues.append(f"{rid}: expected two ordered endpoints")
                    continue
                for v,path in row['views'].items():
                    if advisory(views, v) or len(path)<2:continue
                    for p,xy in zip(row['ends'],(path[0],path[-1])):
                        obs=rows['points'].get(p,{}).get('views',{}).get(v,{})
                        if 'xy' not in obs or math.dist(obs['xy'],xy)>obs.get('u',0):
                            issues.append(f"{rid}/{v}: endpoint {p} does not meet its observed location")
    for rid,plane in rows['planes'].items():
        for peer in plane.get('adjacent',[]):
            if peer in rows['planes'] and rid not in rows['planes'][peer].get('adjacent',[]):
                issues.append(f"{rid}: one-way adjacency with {peer}")
    strict_zones = [z for z in graph.get('zones', []) if z['id'] not in advisory_zones]
    for z in strict_zones:
        expected={p for p,row in rows['planes'].items() if z['id'] in row['atlas']}
        if z['id'] not in atlas or set(z.get('planes',[]))!=expected:
            issues.append(f"{z['id']}: inconsistent atlas bindings")
        if not expected and not z.get('reason'):
            issues.append(f"{z['id']}: unmapped zone without disposition")
    if 'zones' in graph and ({z['id'] for z in strict_zones}!=atlas - advisory_zones or len(strict_zones)!=len(atlas - advisory_zones)):
        issues.append("incomplete atlas disposition inventory")
    audit=graph.get('visible_surface_audit')
    if audit is not None:
        entries=audit.get('views',{})
        if required_views(views, entries) != required_views(views):
            issues.append("missing or extra view in whole-silhouette audit")
        for v,item in entries.items():
            if advisory(views, v):
                continue
            fg,named,gap,number=(item.get(k) for k in ('foreground','named','gap','region_count'))
            if not all(isinstance(n,int) and n>=0 for n in (fg,named,gap,number)) or not fg or not number or named+gap!=fg:
                issues.append(f"{v}: invalid silhouette area reconciliation")
            if not all(item.get(k) for k in ('mask_sha256','id_map_sha256','named_mask_sha256')):
                issues.append(f"{v}: missing mask provenance")
    return issues


def correspondence_line(views, anchor_view, target_view, anchor_xy):
    """Project an anchor ray into a second camera, in native whole-sheet pixels."""
    if not isinstance(anchor_view, str) or anchor_view not in views or anchor_view == target_view:
        return None
    def camera(view):
        rows = views[view].get("matrix")
        if not isinstance(rows, list) or len(rows) not in (2, 3):
            return None
        if any(not isinstance(row, list) or len(row) != 4 or
               not all(type(n) in (int, float) and math.isfinite(n) for n in row) for row in rows):
            return None
        return rows if len(rows) == 3 else rows + [[0, 0, 0, 1]]

    source, target = camera(anchor_view), camera(target_view)
    if source is None or target is None:
        return None
    if not isinstance(anchor_xy, list) or len(anchor_xy) != 2 or not all(
            type(n) in (float, int) and math.isfinite(n) for n in anchor_xy):
        return None
    x0, y0, x1, y1 = views[anchor_view]["crop_xyxy"]
    if not (x0 <= anchor_xy[0] < x1 and y0 <= anchor_xy[1] < y1):
        return None
    # The two source pixel equations define a ray. Each four-row determinant
    # projects it onto one homogeneous line coordinate in the target image.
    a, b = [[v - pixel*w for v, w in zip(row, source[2])]
            for row, pixel in zip(source[:2], anchor_xy)]
    def determinant(c, d):
        value = 0.0
        for i in range(4):
            for j in range(i+1, 4):
                k, l = [column for column in range(4) if column not in (i, j)]
                value += (-1)**(i+j+1) * (a[i]*b[j]-a[j]*b[i]) * (c[k]*d[l]-c[l]*d[k])
        return value

    line = [determinant(target[i], target[j]) for i, j in ((1, 2), (2, 0), (0, 1))]
    norm = math.hypot(*line[:2])
    return [v/norm for v in line] if norm and all(map(math.isfinite, line)) else None


def has_choice_image(decision, packet_dir, views):
    record = decision.get("visual_comparison")
    if not isinstance(record, dict) or record.get("shown_in_chat") is not True:
        return False
    if record.get("panel_order") != decision.get("options"):
        return False
    view = record.get("source_view")
    if not isinstance(view, str) or view not in views:
        return False
    crop = record.get("crop_xyxy")
    if not isinstance(crop, list) or len(crop) != 4 or not all(type(n) is int for n in crop):
        return False
    left, top, right, bottom = crop
    x0, y0, x1, y1 = views[view]["crop_xyxy"]
    if not (x0 <= left < right <= x1 and y0 <= top < bottom <= y1):
        return False
    overlays = record.get("overlays")
    if not isinstance(overlays, list) or len(overlays) != 3:
        return False
    guide = None
    if (decision.get("kind") == "point_correspondence" or record.get("transfer_from") is not None
            or (decision.get("fixed_marks") and any(isinstance(o, dict) and o.get("kind") == "point" for o in overlays))):
        anchor = record.get("transfer_from")
        marks = decision.get("fixed_marks")
        if not isinstance(anchor, str) or not isinstance(marks, dict):
            return False
        guide = correspondence_line(views, anchor, view, marks.get(anchor))
        if guide is None:
            return False
    traces = set()
    for overlay, option in zip(overlays, record["panel_order"]):
        if not isinstance(overlay, dict) or overlay.get("id") != option:
            return False
        kind, points = overlay.get("kind"), overlay.get("points_xy")
        if not isinstance(kind, str) or not kind.strip() or not isinstance(points, list) or not points:
            return False
        if guide is not None and (kind != "point" or len(points) != 1):
            return False
        for xy in points:
            if (not isinstance(xy, list) or len(xy) != 2
                    or not all(type(n) in (int, float) and math.isfinite(n) for n in xy)
                    or not (left <= xy[0] < right and top <= xy[1] < bottom)):
                return False
            if guide is not None and abs(guide[0]*xy[0] + guide[1]*xy[1] + guide[2]) > 1e-6:
                return False
        traces.add((kind, tuple(tuple(xy) for xy in points)))
    if len(traces) != 3:
        return False
    filename = record.get("path")
    if not isinstance(filename, str) or not filename or Path(filename).is_absolute():
        return False
    path = packet_dir / filename
    if not path.is_file():
        return False
    data = path.read_bytes()
    image = (data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")
             or (data.startswith(b"RIFF") and data[8:12] == b"WEBP"))
    return image and hashlib.sha256(data).hexdigest() == record.get("sha256")


def verified_file(record, directory):
    if not isinstance(record, dict) or not isinstance(record.get("path"), str) or not record["path"]:
        raise ValueError("Missing file in reference validation")
    relative = Path(record["path"])
    if relative.is_absolute():
        raise ValueError("Use packet-relative reference paths")
    path = directory / relative
    if hashlib.sha256(path.read_bytes()).hexdigest() != record.get("sha256"):
        raise ValueError(f"Reference revision mismatch: {relative}")
    return path


def validated_references(path):
    packet = json.loads(path.read_text())
    if "turnaround" in packet:
        verified_file(packet["turnaround"], path.parent)
    views = packet.get("views")
    if not isinstance(views, dict) or not views:
        raise ValueError("Stage 0 has no working references")
    if not packet.get("scope") or not review_closed(packet.get("status"), "accepted", packet.get("open_defects"), views):
        raise ValueError("Stage 0 is incomplete for the requested scope")
    orientations = {reference_orientation(v, spec) for v, spec in views.items()}
    if "turnaround" in packet and not {"front", "profile"} <= orientations:
        raise ValueError("A turnaround requires both governing drawings. Scope a single-view study separately.")
    required = required_views(views)
    if not required:
        raise ValueError("Stage 0 lacks a governing reference")
    usable = {}
    for name, view in views.items():
        try:
            verified_file(view.get("original"), path.parent)
            verified_file(view.get("working"), path.parent)
            same = view["original"]["sha256"] == view["working"]["sha256"]
            if (view.get("action") not in {"identity", "registration", "artwork_repair", "replacement"} or
                    (view["action"] == "identity" and not same) or
                    (view["action"] in {"artwork_repair", "replacement"} and same) or not view.get("provenance")):
                raise ValueError(f"{name}: invalid working-image disposition")
        except (ValueError, OSError, TypeError, AttributeError):
            if name in required:
                raise
            continue
        usable[name] = view
    fit_ids = packet.get("fit_ids")
    if not isinstance(fit_ids, list):
        raise ValueError("Stage 0 requires a fit inventory (possibly empty)")
    used_ids = set(fit_ids)
    covered = set()
    for test in packet.get("checks", []):
        tested = test.get("views")
        # A comparison involving an oblique drawing cannot certify or reject a strict axis.
        if isinstance(tested, list) and any(advisory(views, v) for v in tested):
            if any(v not in views and not advisory(views, v) for v in tested):
                raise ValueError(f"{test.get('id')}: unknown check view")
            # Mixed checks are comparisons only. Every strict view still needs its own coverage.
            continue
        name = test.get("id")
        error, tolerance = test.get("error"), test.get("tolerance")
        if not name or name in used_ids or not all(type(v) in (int, float) and math.isfinite(v)
                                                   for v in (error, tolerance)) or not 0 <= error <= tolerance:
            raise ValueError(f"Missing, reused or failed stage-0 check: {name}")
        if not isinstance(tested, list) or not tested or not set(tested) <= set(views):
            raise ValueError(f"{name}: unknown or missing check views")
        covered.update(tested)
        used_ids.add(name)
    if covered != required:
        raise ValueError("Stage 0 lacks checks for a governing view")
    return usable


def inspect_feature_guides(graph, directory):
    """A declared structural crease must be the same finite edge on both faces."""
    planes = {p['id']:p for p in graph['planes']}
    lines = {l['id']:l for l in graph['lines']}
    for name, record in graph.get('feature_guides', {}).items():
        path = verified_file(record,directory)
        receipt = json.loads(path.read_text())
        edges = record.get('shared_edges', {})
        if receipt.get('id')!=name or not edges or set(receipt.get('features',{})) != set(edges):
            raise ValueError(f"{name}: missing or unbound shared-edge evidence")
        for feature, entry in edges.items():
            line = lines[entry['line']]
            a,b = [planes[k] for k in entry['planes']]
            if (a==b or a['id'] not in b['adjacent'] or b['id'] not in a['adjacent'] or
                any(line['id'] not in face['lines'] or not set(line['ends'])<=set(face['anchors']) for face in (a,b)) or
                line.get('feature_guide') != name+'/'+feature):
                raise ValueError(f"{name}/{feature}: adjacent patches do not share the measured edge")


def inspect_surfaces(graph, atlas_rows, directory):
    """Reconcile receiver membership and finite support with every original atlas region."""
    path = verified_file(graph.get('surface_review'), directory)
    report = json.loads(path.read_text())
    if report.get('schema') != 'surface-ownership-v1':
        raise ValueError("Unknown surface review format")
    owners, zones = report['carriers'], report['zones']
    optional = optional_regions(atlas_rows, graph['views'])
    inventory = {r['id']: r for r in atlas_rows if r['id'] not in optional}
    dispositions = {r['id']: r for r in graph['zones']}
    if set(zones) - optional != set(inventory) or len(inventory) != sum(r['id'] not in optional for r in atlas_rows):
        raise ValueError("Surface review must account for the entire per-view atlas")
    memberships = [z for owner in owners.values() for z in owner['regions'] if z not in optional]
    if sorted(memberships) != sorted(inventory) or any(not o['regions'] for o in owners.values()):
        raise ValueError("Each source region must appear on exactly one receiving surface")
    planes = {p['id'] for p in graph['planes']}
    for key, row in zones.items():
        if key in optional:
            continue
        receiver, role = row['surface'], row['role']
        zone = dispositions[key]
        if (key not in owners[receiver]['regions'] or zone.get('surface_owner') != receiver
                or zone.get('surface_role') != role):
            raise ValueError(f"{key}: mismatched receiver or role")
        if role not in {'form','parent','paint','applique','cast','relief_cue'}:
            raise ValueError(f"{key}: unknown surface role")
        if role == 'cast' and (not row.get('caster') or row['caster']==receiver):
            raise ValueError(f"{key}: missing distinct casting component")
        counts = [row[k] for k in ('working_support_pixels','secondary_only_pixels','outside_support_pixels')]
        if (not all(type(x) is int and x>=0 for x in counts) or
                sum(counts) != row['pixels'] or row['pixels'] != inventory[key]['pixels']):
            raise ValueError(f"{key}: finite support does not reconcile with source area")
        overlaps = row['overlap_by_plane']
        eligible = set(zone['planes']) | set(zone.get('carrier_planes', []))
        if (not set(overlaps) <= planes & eligible or
                any(type(n) is not int or not 0<n<=row['pixels'] for n in overlaps.values()) or
                (overlaps and max(overlaps.values())>sum(counts[:2])) or
                sum(overlaps.values())<sum(counts[:2])):
            raise ValueError(f"{key}: inconsistent finite plane overlap")
        if counts[1]+counts[2]:
            if not row.get('limit'):
                raise ValueError(f"{key}: missing explanation of the open geometry")
    return report


def primary_guide_issues(graph):
    from view_authority import cross, norm, project, span_distance, sub

    issues = []
    components = graph.get("components", [])
    if not graph.get("scope") or not graph.get("frame") or not components or len(set(components)) != len(components):
        return ["Name the scope, common frame and distinct in-scope components."]
    if not graph["lines"]:
        return ["The primary drawing contains no construction lines."]
    points = {p["id"]: p for p in graph["points"]}
    lines = {g["id"]: g for g in graph["lines"]}
    planes = {p["id"]: p for p in graph["planes"]}
    used = set()
    from collections import Counter
    references = Counter(k for line in lines.values() for k in set(line.get("ordered_controls",line["ends"])))
    supported = {k for face in planes.values() for k in face["anchors"]}
    for p in points.values():
        xyz = p.get("xyz")
        if not isinstance(xyz, list) or len(xyz) != 3 or not all(type(c) in (float,int) and math.isfinite(c) for c in xyz):
            return [f"{p['id']}: missing or invalid working XYZ in the primary drawing."]
        observed = [(v,o) for v,o in p["views"].items() if isinstance(o, dict) and "xy" in o]
        located = [(v,o) for v,o in observed if not advisory(graph["views"], v)]
        if not observed or (len(located) < 2 and not p.get("depth_basis")):
            issues.append(f"{p['id']}: record the source or the chosen hidden depth.")
        for view, observation in located:
            error = math.dist(project(graph["views"][view]["matrix"], xyz), observation["xy"])
            orientation = reference_orientation(view, graph["views"][view])
            if error > observation["u"] + 1e-6 and (orientation in {"front", "profile"} or not observation.get("resolved_difference")):
                issues.append(f"{p['id']}/{view}: control lies outside its source uncertainty.")
    # Compare complete runs in both directions, including between the traced corners.
    def path_error(path, other):
        maximum = 0.
        for a,b in zip(path,path[1:]):
            steps = max(1, math.ceil(math.dist(a,b)))
            for i in range(steps+1):
                sample = [x+(y-x)*i/steps for x,y in zip(a,b)]
                maximum = max(maximum, min(span_distance(sample, edge) for edge in zip(other,other[1:])))
        return maximum

    for key, line in lines.items():
        ids = line.get("ordered_controls", line["ends"])
        if len(ids)<2 or [ids[0],ids[-1]] != line["ends"] or not set(ids)<=points.keys() or any(a==b for a,b in zip(ids,ids[1:])):
            issues.append(f"{key}: broken control chain.")
            continue
        used.update(ids)
        dispensable = {i for i in range(1,len(ids)-1) if references[ids[i]]==1
                       and ids[i] not in supported and not points[ids[i]].get("depth_basis")
                       and points[ids[i]]["kind"] not in {"joint","attachment","junction","depth extremum"}}
        for view, trace in line["views"].items():
            if advisory(graph["views"], view):
                continue
            actual = [project(graph["views"][view]["matrix"],points[k]["xyz"]) for k in ids]
            supplied = line.get("tolerance_px", {}).get(view)
            if supplied is None:
                supplied = max(points[k]["views"][view]["u"] for k in line["ends"])
            if type(supplied) not in (int,float) or not math.isfinite(supplied) or supplied <= 0:
                issues.append(f"{key}/{view}: invalid source tolerance.")
            elif max(path_error(trace,actual),path_error(actual,trace)) > supplied + 1e-6 and (
                    reference_orientation(view, graph["views"][view]) in {"front", "profile"}
                    or not line.get("resolved_differences",{}).get(view)):
                issues.append(f"{key}/{view}: spatial line departs from its registered trace.")
            if type(supplied) in (float,int) and math.isfinite(supplied) and supplied>0:
                for i in list(dispensable):
                    simpler = actual[:i]+actual[i+1:]
                    if max(path_error(trace,simpler),path_error(simpler,trace))>supplied+1e-6:
                        dispensable.remove(i)
        if dispensable:
            issues.append(f"{key}: redundant controls with no observed turn, junction or depth constraint: " +
                          ", ".join(ids[i] for i in sorted(dispensable)))
    for key, face in planes.items():
        ids = face["anchors"]
        used.update(ids)
        verts = [points[k]["xyz"] for k in ids]
        directions = [cross(sub(a,verts[0]),sub(b,verts[0])) for a,b in zip(verts[1:],verts[2:])]
        best = max(directions,key=norm,default=(0.,0.,0.))
        if norm(best)<=1e-12:
            issues.append(f"{key}: plane supports are collinear.")
            continue
        normal = face.get("normal_unit", [x/norm(best) for x in best])
        if len(normal)!=3 or not all(type(x) in (float,int) and math.isfinite(x) for x in normal) or abs(norm(normal)-1)>1e-5:
            issues.append(f"{key}: invalid plane normal.")
            continue
        def signed_height(vertex):
            return sum(a*b for a,b in zip(normal, vertex))
        offset = face.get("offset", -signed_height(verts[0]))
        tolerance = face.get("planarity_tolerance", 1e-7*max(1.,max(norm(sub(v,verts[0])) for v in verts)))
        if (not math.isfinite(offset) or not math.isfinite(tolerance) or tolerance<0 or
                any(abs(signed_height(v)+offset)>tolerance for v in verts)):
            issues.append(f"{key}: declared plane does not contain its supports.")
        for peer in face.get("adjacent",[]):
            common = set(face["lines"]) & set(planes[peer]["lines"])
            if not any(set(lines[k]["ends"]) <= set(ids) & set(planes[peer]["anchors"]) for k in common):
                issues.append(f"{key}: no shared line with adjacent plane {peer}.")
    for key in points.keys()-used:
        issues.append(f"{key}: unused construction control.")
    recorded = {g.get("component") for g in [*lines.values(),*planes.values()]}
    if recorded != set(components):
        issues.append("Components in the inventory and primary drawing differ.")
    for part in components:
        local = [g for g in lines.values() if g.get("component")==part]
        if not local or not (any(f["component"]==part for f in planes.values()) or any(g["kind"]=="section" for g in local)):
            issues.append(f"{part}: missing principal lines and plane or volume section.")
    return issues


def modeling_issues(graph, atlas, packet_dir=Path("."), advisory_zones=frozenset()):
    """Additional release checks. Partial source graphs remain valid during analysis."""
    issues = []
    try:
        path = verified_file(graph.get("reference_validation"), packet_dir)
        accepted = validated_references(path)
        represented = {reference_orientation(v, spec) for v, spec in graph["views"].items()}
        for name, view in accepted.items():
            orientation = reference_orientation(name, view)
            if orientation in {"front", "profile"} and orientation not in represented:
                issues.append(f"{name}: missing governing drawing from the registered graph")
        for name, view in graph["views"].items():
            if advisory(graph["views"], name):
                continue
            if graph.get("schema")=="primary-guides-v1":
                matrix=view["matrix"]
                if len(matrix) not in (2,3) or any(len(r)!=4 or not all(type(x) in (int,float) and math.isfinite(x) for x in r) for r in matrix):
                    issues.append(f"{name}: invalid registered projection.")
                verified_file(graph["sources"][view["sheet"]], packet_dir)
            sheet = graph["sources"][view["sheet"]]
            if name not in accepted or sheet.get("sha256") != accepted[name]["working"]["sha256"]:
                issues.append(f"{name}: graph uses a different working reference revision")
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        issues.append(f"Stage 0: {exc}")
    # Declaring a camera and hashing its file do not prove the drawing was used.
    points = {point["id"]: point for point in graph["points"]}
    scope_controls = {}
    if graph.get("schema") == "primary-guides-v1":
        for line in graph["lines"]:
            scope_controls.setdefault(line["component"], set()).update(line.get("ordered_controls", line["ends"]))
        for plane in graph["planes"]:
            scope_controls.setdefault(plane["component"], set()).update(plane["anchors"])
    else:
        scope_controls["source graph"] = set(points)
    for component, controls in scope_controls.items():
        for view, spec in graph["views"].items():
            if reference_orientation(view, spec) not in {"front", "profile"}:
                continue
            if not any("xy" in points[p]["views"].get(view, {}) for p in controls):
                issues.append(f"{component}/{view}: no located governing observation for this component")

    review = graph.get("form_review", {})
    decisions = review.get("decisions")
    outstanding = review.get("open_issues", [])
    if not review_closed(review.get("status"), "clear", outstanding, graph["views"]):
        issues.append("Form clarification is open; return to analysis before modeling.")
    if not isinstance(decisions, list):
        issues.append("Missing form decision inventory (use an empty list if no design choice remained).")
    else:
        for decision in decisions:
            options = decision.get("options", [])
            affected = set(decision.get("affected_views", []))
            if affected and all(advisory(graph["views"], v) for v in affected):
                continue
            affected = required_views(graph["views"], affected)
            checked = required_views(graph["views"], decision.get("rechecked_views", []))
            if len(options) != 3 or len(set(options)) != 3 or not all(options):
                issues.append(f"{decision.get('id')}: expected two extremes and one middle choice")
            if not has_choice_image(decision, packet_dir, graph["views"]):
                issues.append(f"{decision.get('id')}: missing, invalid or changed source-markup alternatives shown in chat")
            if not (str(decision.get("answer") or "").strip() and decision.get("source") == "user"
                    and affected and affected <= checked <= set(graph["views"])):
                issues.append(f"{decision.get('id')}: pending user choice or projection recheck")
    if review.get("symmetry_status") not in {"passed", "inapplicable"} or not review.get("symmetry_evidence"):
        issues.append("Missing bilateral comparison or evidence that pairing is inapplicable.")
    if graph.get("schema") == "primary-guides-v1":
        return issues or primary_guide_issues(graph)
    audits = graph.get("visible_surface_audit", {}).get("views", {})
    required = required_views(graph["views"])
    if not required or required_views(graph["views"], audits) != required:
        issues.append("Missing coverage review for a source view.")
    for view, desc in audits.items():
        if not advisory(graph["views"], view) and desc.get("gap") != 0:
            issues.append(f"{view}: visible surface gaps remain")
    zones = [z for z in graph.get("zones", []) if z["id"] not in advisory_zones]
    if not zones or {z["id"] for z in zones} != atlas - advisory_zones:
        issues.append("Modeling requires a disposition for the entire in-scope atlas.")
    planes = {p["id"] for p in graph["planes"]}
    if review.get("automatic_resolution"):
        required = {ref for z in zones for ref in (z.get('planes') or z.get('carrier_planes') or [])}
        for plane in graph['planes']:
            if plane.get('confidence') != 'working_support_plane' and plane['id'] in required:
                issues.append(f"{plane['id']}: authoritative controls do not determine the carrier surface")
    for z in zones:
        carriers = z.get("planes") or z.get("carrier_planes")
        if not carriers or not set(carriers) <= planes:
            issues.append(f"{z['id']}: missing buildable surface; an owner label or reason is insufficient")
    return issues


def check_mirror_plane(parts, plane):
    """Verify optional bilateral construction in the neutral frame, including face winding."""
    from bisect import bisect_left, bisect_right
    from collections import Counter

    n = plane["normal"]
    offset = plane["offset"]
    if len(n) != 3 or abs(math.hypot(*n)-1) > 1e-7 or not math.isfinite(sum(n)+offset):
        raise ValueError("Mirror plane requires a unit normal and finite offset")
    exempt = set(plane.get("exempt", []))
    if exempt - parts.keys() or len(exempt) == len(parts):
        raise ValueError("Mirror exemptions must leave a verifiable component")
    peers = {k:k for k in parts if k not in exempt}
    for a,b in plane.get("pairs", []):
        if a == b or peers.get(a) != a or peers.get(b) != b:
            raise ValueError("Overlapping or unknown mirror pair")
        peers[a],peers[b] = b,a

    def ordered(face):
        i = face.index(min(face))
        return tuple(face[i:]+face[:i])

    for a,b in peers.items():
        if a>b:
            continue
        src,dst = parts[a],parts[b]
        vertices = dst["vertices"]
        indices = sorted(range(len(vertices)),key=lambda i:vertices[i][0])
        xs = [vertices[i][0] for i in indices]
        span = max(max(c)-min(c) for c in zip(*vertices))
        tol = max(1e-10,span*1e-6)
        mirror = []
        for point in src["vertices"]:
            step = 2*(sum(x*y for x,y in zip(point,n))-offset)
            target = [x-step*y for x,y in zip(point,n)]
            lo,hi = bisect_left(xs,target[0]-tol),bisect_right(xs,target[0]+tol)
            hits = [i for i in indices[lo:hi] if math.dist(vertices[i],target)<=tol]
            if len(hits)!=1:
                raise ValueError(f"{a}/{b}: missing or ambiguous mirrored vertex")
            mirror.append(hits[0])
        if len(set(mirror))!=len(vertices) or len(mirror)!=len(vertices):
            raise ValueError(f"{a}/{b}: mirrored vertices are not one-to-one")
        reflected = Counter(ordered([mirror[i] for i in reversed(f)]) for f in src["faces"])
        if reflected != Counter(ordered(f) for f in dst["faces"]):
            raise ValueError(f"{a}/{b}: mirrored face connections or winding differ")


def inspect_coarse_shell(shell, graph=None):
    """Check the actual sparse exterior, its boundaries and the locked guide chains."""
    from collections import Counter
    from view_authority import cross, norm, span_distance, sub

    if shell.get("schema")!="coarse-shell-v1" or not shell.get("scope") or not shell.get("frame"):
        raise ValueError("Missing a scoped, registered coarse shell")
    parts = {p["id"]:p for p in shell["parts"]}
    declared = shell["components"]
    if (not parts or len(parts)!=len(shell["parts"]) or set(declared)!={p["component"] for p in parts.values()}
            or len(declared)!=len(set(declared))):
        raise ValueError("Shell parts do not cover the component inventory")
    if graph and (shell["scope"]!=graph["scope"] or shell["frame"]!=graph["frame"] or set(declared)!=set(graph["components"])):
        raise ValueError("Coarse shell and guides must use the same scope, frame and components")
    for name,part in parts.items():
        vs=part["vertices"]; faces=part["faces"]
        if not faces or not part.get("basis") or any(len(v)!=3 or not all(type(n) in (int,float) and math.isfinite(n) for n in v) for v in vs):
            raise ValueError(f"{name}: missing source basis, valid XYZ or surface")
        oriented=Counter(); edges=Counter(); used=set()
        for face in faces:
            if len(face)<3 or len(set(face))!=len(face) or any(type(i)!=int or not 0<=i<len(vs) for i in face):
                raise ValueError(f"{name}: invalid face")
            normal=[0.,0.,0.]
            for i,j in zip(face,face[1:]+face[:1]):
                edge=tuple(sorted((i,j))); edges[edge]+=1; oriented[(i,j)]+=1
                n=cross(sub(vs[i],vs[face[0]]),sub(vs[j],vs[face[0]]))
                normal=[a+b for a,b in zip(normal,n)]
            if norm(normal)<=1e-14: raise ValueError(f"{name}: zero-area face")
            used.update(face)
        boundary=set()
        for loop in part.get("open_boundaries",{}).values():
            if len(loop)<3 or len(set(loop))!=len(loop): raise ValueError(f"{name}: invalid design cut")
            boundary.update(tuple(sorted((i,j))) for i,j in zip(loop,loop[1:]+loop[:1]))
        if (used!=set(range(len(vs))) or boundary!={k for k,v in edges.items() if v==1}
                or any(count>2 for count in edges.values()) or any(count>1 for count in oriented.values())):
            raise ValueError(f"{name}: unused vertex, hole, non-manifold edge or inconsistent winding")
        for key,ids in part.get("guides",{}).items():
            if len(ids)<2 or any(tuple(sorted((i,j))) not in edges for i,j in zip(ids,ids[1:])):
                raise ValueError(f"{name}/{key}: guide leaves the shell edges")
    if "mirror_plane" in shell:
        check_mirror_plane(parts, shell["mirror_plane"])
    if graph:
        coords={p["id"]:p["xyz"] for p in graph["points"]}
        for line in graph["lines"]:
            if line.get("shell_role")=="interior": continue
            binding=graph.get("shell_bindings",{}).get(line["id"],{})
            part=parts.get(binding.get("part"),{})
            chain=part.get("guides",{}).get(binding.get("guide"),[])
            if not chain or part["component"]!=line["component"]:
                raise ValueError(f"{line['id']}: missing matching surface edge chain")
            controls=line.get("ordered_controls",line["ends"])
            # Intermediate mesh samples can be added without moving a principal turn.
            path=[part["vertices"][k] for k in chain]; ref=[coords[k] for k in controls]
            def on_chain(point, path):
                return min(span_distance(point,e) for e in zip(path,path[1:]))
            if (math.dist(path[0],ref[0])>1e-5 or math.dist(path[-1],ref[-1])>1e-5
                or any(on_chain(p,ref)>1e-5 for p in path) or any(on_chain(p,path)>1e-5 for p in ref)):
                raise ValueError(f"{line['id']}: shell moved the frozen guide")
        for plane in graph["planes"]:
            binding=graph.get("shell_bindings",{}).get(plane["id"],{})
            part=parts.get(binding.get("part"),{})
            faces=binding.get("faces",[])
            if (not faces or part.get("component")!=plane["component"] or
                    any(type(i)!=int or not 0<=i<len(part["faces"]) for i in faces)):
                raise ValueError(f"{plane['id']}: missing supported patch on the shell")
            anchors=[coords[k] for k in plane["anchors"]]
            normals=[cross(sub(a,anchors[0]),sub(b,anchors[0])) for a,b in zip(anchors[1:],anchors[2:])]
            normal=max(normals,key=norm);normal=[x/norm(normal) for x in normal]
            axes=[j for j in range(3) if j!=max(range(3),key=lambda j:abs(normal[j]))]
            project2=lambda p: [p[j] for j in axes]
            tolerance=max(1e-5,plane.get("planarity_tolerance",0))
            patches=[]
            for i in faces:
                vertices=[part["vertices"][j] for j in part["faces"][i]]
                if any(abs(sum(a*b for a,b in zip(normal,sub(v,anchors[0]))))>tolerance for v in vertices):
                    raise ValueError(f"{plane['id']}: shell changes the measured plane")
                patches.append([project2(v) for v in vertices])
            def within(q,poly):
                edges=list(zip(poly,poly[1:]+poly[:1]))
                if any(span_distance(q,edge)<=tolerance for edge in edges): return True
                return sum((a[1]>q[1])!=(b[1]>q[1]) and q[0]<a[0]+(b[0]-a[0])*(q[1]-a[1])/(b[1]-a[1]) for a,b in edges)%2==1
            if any(not any(within(project2(v),poly) for poly in patches) for v in anchors):
                raise ValueError(f"{plane['id']}: shell patch misses its measured supports")
    return parts


def inspect_shell(path, graph_path, graph, requested_scope, advisory_zones=frozenset()):
    """Bind complete spatial markup and first-visible-owner results to the same observations."""
    receipt = json.loads(path.read_text())
    graph_hash = hashlib.sha256(graph_path.read_bytes()).hexdigest()
    if (receipt['schema'] != 'surface-markup-review-v2' or receipt['scope'] != requested_scope
            or receipt['graph_sha256'] != graph_hash):
        raise ValueError("Missing completed 3D surface markup for this graph and scope")
    packet = json.loads(verified_file(receipt['markup'], path.parent).read_text())
    expected = json.loads(verified_file(receipt['inventory'], path.parent).read_text())
    audit = json.loads(verified_file(receipt['measurements'], path.parent).read_text())
    for data in (packet, expected, audit):
        if data['graph_sha256'] != graph_hash or data['scope'] != requested_scope:
            raise ValueError("Evidence is bound to another graph or scope")
    if (audit['markup_sha256'] != receipt['markup']['sha256']
            or audit['inventory_sha256'] != receipt['inventory']['sha256']):
        raise ValueError("Evidence measures another geometry or inventory revision")
    views = graph["views"]
    original_regions = {row['id'] for row in graph['zones']} - advisory_zones
    regions = set(expected['regions']) - advisory_zones
    if not regions or not regions <= original_regions or (requested_scope == 'full' and regions != original_regions):
        raise ValueError("Invalid scoped source region inventory")
    if set(audit['zones']) - advisory_zones != regions or set(packet['regions']) - advisory_zones != regions:
        raise ValueError("The first-hit audit or spatial markup omits source regions")
    surface_ids = set(packet['surfaces'])
    used = set()
    for name in surface_ids:
        if not packet['surfaces'][name].get('construction'):
            raise ValueError("Missing surface construction and evidence: " + name)
    for part in packet['parts']:
        vertices, faces, owners = part['vertices'], part['faces'], part['owners']
        if not faces or len(faces) != len(owners) or not set(owners) <= surface_ids:
            raise ValueError("Empty or unowned physical faces")
        if any(len(v) != 3 or not all(type(x) in (float,int) and math.isfinite(x) for x in v) for v in vertices):
            raise ValueError("Invalid world coordinates")
        for face in faces:
            if (len(face)!=3 or len(set(face))!=3 or
                    any(type(i) != int or not 0 <= i < len(vertices) for i in face)):
                raise ValueError("Invalid surface boundary indices")
            a,b,c = (vertices[i] for i in face)
            u = [y-x for x,y in zip(a,b)]
            v = [y-x for x,y in zip(a,c)]
            if all(u[(i+1)%3]*v[(i+2)%3] == u[(i+2)%3]*v[(i+1)%3] for i in range(3)):
                raise ValueError("Zero-area physical face")
        used.update(owners)
    if used != surface_ids:
        raise ValueError("A named surface lacks bounded 3D geometry")
    criteria = verified_file(audit['criteria'], path.parent)
    if hashlib.sha256(criteria.read_bytes()).hexdigest() != expected['criteria_file']:
        raise ValueError("Visibility thresholds were changed after the inventory was frozen")
    minimum = expected['minimum_correct_visible_fraction']
    if type(minimum) not in (float,int) or not 0 < minimum <= 1:
        raise ValueError("Missing visibility threshold")
    conflicts = audit['source_conflicts']
    for key in regions:
        spec, zone = expected['regions'][key], audit['zones'][key]
        if (packet['regions'][key]['owner'] != spec['owner'] or spec['owner'] not in used
                or zone['owner'] != spec['owner'] or zone['view'] != spec['view']
                or zone['source_pixels'] != spec['source_pixels'] or spec['source_pixels'] < 1):
            raise ValueError("Region or measurement provenance mismatch: " + key)
        hits, exact, count = zone['samples_within'], zone['exact'], spec['source_pixels']
        if not (type(hits) == type(exact) == int and 0 <= exact <= hits <= count):
            raise ValueError("Invalid first-hit counts: " + key)
        if zone['status'] == 'source_conflict':
            conflict = conflicts[zone['conflict_id']]
            if not (key in conflict['regions'] and conflict['observations'] and conflict['chosen_solution']
                    and conflict['governing_views'] and set(conflict['governing_views']) <= required_views(views)):
                raise ValueError("Unsubstantiated source conflict: " + key)
        elif zone['status'] != 'passed' or hits < count*minimum:
            raise ValueError("Unresolved spatial surface: " + key)
    if required_views(views, receipt['overlays']) != required_views(views):
        raise ValueError("Missing registered surface projections")
    for view, overlay in receipt['overlays'].items():
        if advisory(views, view):
            continue
        source = graph['sources'][graph['views'][view]['sheet']]
        if overlay['source_sha256'] != source['sha256'] or overlay['markup_sha256'] != receipt['markup']['sha256']:
            raise ValueError("Overlay revision mismatch: " + view)
        verified_file(overlay, path.parent)
    if (not isinstance(audit['blocking'], list)
            or any(not advisory_issue(i, views, advisory_zones) for i in audit['blocking'])
            or not review_closed(receipt['status'], 'accepted', receipt['open_issues'], views, advisory_zones)):
        raise ValueError("Spatial markup remains open for review")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph",type=Path)
    parser.add_argument("--atlas", type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--for-surface-review",action="store_true",help="Require a complete inventory of receiving surfaces and inspect quantified limits before handoff.")
    mode.add_argument("--apply-front-profile",nargs=2,metavar=("FRONT","PROFILE"),help="Apply the authorized view order to working controls after source validation.")
    parser.add_argument("--output",type=Path,help="Sibling graph to write in automatic mode; retains the original.")
    mode.add_argument("--for-analysis", action="store_true", help="Check a stage-0 reference set before tracing.")
    mode.add_argument("--for-guides",action="store_true",help="Check a compact line and plane study before assembling the shell.")
    mode.add_argument("--for-analysis-completion", action="store_true", help="Validate the primary 3D lines and planes, or the surface audit for a legacy atlas packet.")
    mode.add_argument("--for-modeling",action="store_true",help="Require the approved in-scope construction handoff.")
    parser.add_argument("--shell", type=Path, help="Analysis projection receipt, default shell-review.json alongside the graph")
    parser.add_argument("--shell-scope", default="full", help="Explicit extent for a partial modeling release")
    args=parser.parse_args()
    if (args.shell or args.shell_scope != "full") and not (args.for_modeling or args.for_analysis_completion):
        parser.error("Surface release options require --for-analysis-completion or --for-modeling")
    from view_authority import derive, file_record, verify_revision
    if bool(args.apply_front_profile) != bool(args.output):
        parser.error("--apply-front-profile and --output must be given together")
    try:
        if args.for_analysis:
            accepted = validated_references(args.graph)
            for name, view in accepted.items():
                print(f"{name}  {(args.graph.parent / view['working']['path']).resolve()}")
            sys.exit(0)
        graph=json.loads(args.graph.read_text())
        compact=graph.get("schema")=="primary-guides-v1"
        if graph.get("schema")=="coarse-shell-v1":
            if any((args.for_analysis_completion,args.for_modeling,args.for_guides,args.for_surface_review,args.apply_front_profile,args.shell,args.atlas)):
                parser.error("For release, check the primary guide packet linked to this shell")
            inspect_coarse_shell(graph)
            print("Coarse shell components, faces, boundaries and named edge chains verified.")
            sys.exit(0)
        if args.for_guides and not compact:
            parser.error("--for-guides requires a compact primary drawing")
        if not args.atlas and (not compact or args.for_surface_review or args.shell):
            parser.error("--atlas is required for an atlas or shell audit")
        if compact and args.shell_scope != "full" and not args.shell and args.shell_scope != graph.get("scope"):
            parser.error("Requested scope differs from primary drawing")
        atlas_rows=json.loads(args.atlas.read_text())['regions'] if args.atlas else []
        atlas={r['id'] for r in atlas_rows}
        advisory_zones = optional_regions(atlas_rows, graph['views'])
        errors=check(graph,atlas,advisory_zones)
        if not errors and args.apply_front_profile:
            path = verified_file(graph["reference_validation"],args.graph.parent)
            accepted = validated_references(path)
            for v,spec in graph["views"].items():
                if advisory(graph["views"], v):
                    continue
                sheet = graph["sources"][spec["sheet"]]
                if sheet["sha256"] != accepted[v]["working"]["sha256"]:
                    raise ValueError(f"{v}: input marks belong to another reference revision")
            if args.output.resolve().parent != args.graph.resolve().parent or args.output.resolve()==args.graph.resolve():
                raise ValueError("Write a separate sibling graph to preserve source observations and relative assets")
            graph = derive(graph,args.graph.parent,*args.apply_front_profile,file_record(args.graph))
            errors = check(graph,atlas,advisory_zones)
        if not errors:
            verify_revision(graph,args.graph.parent)
            inspect_feature_guides(graph,args.graph.parent)
        if not errors and (args.for_surface_review or graph.get('surface_review')):
            try:
                inspect_surfaces(graph,atlas_rows,args.graph.parent)
            except (KeyError, ValueError, OSError, TypeError) as exc:
                errors.append(f"Surface review: {exc}")
        if not errors and (args.for_modeling or args.for_analysis_completion or args.for_guides):
            errors.extend(modeling_issues(graph,atlas,args.graph.parent,advisory_zones))
            if not errors and compact and not args.for_guides:
                if not graph.get("coarse_shell"):
                    raise ValueError("The guides are a study. Assemble the complete coarse shell for release.")
                path=verified_file(graph["coarse_shell"],args.graph.parent)
                shell=json.loads(path.read_text())
                inspect_coarse_shell(shell,graph)
                if not graph.get("source_features"):
                    raise ValueError("Missing independent source feature inventory for this release")
                from source_features import audit, inspect_hand_volumes
                source=verified_file(graph["source_features"],args.graph.parent)
                inventory=json.loads(source.read_text())
                checks=audit(inventory,graph.get("feature_bindings",{}),graph,shell)
                for key,entry in checks.items():
                    for view, result in entry.get('views', {}).items():
                        if not result['passed'] and result.get('authority') == 'advisory':
                            print(f"Advisory {key}/{view}: {result.get('note', 'outside source checks')}", file=sys.stderr)
                    if not entry['passed']:
                        failed=[v for v,r in entry.get('views',{}).items() if not r['passed'] and r.get('authority') != 'advisory']
                        errors.append(f"{key}: "+entry.get('error','outside source checks in '+', '.join(failed)))
                if not errors:
                    inspect_hand_volumes(shell, inventory)
            if not errors and (args.shell or not compact):
                inspect_shell(args.shell or args.graph.parent / 'shell-review.json', args.graph, graph, args.shell_scope, advisory_zones)
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, OSError) as exc:
        sys.exit(f"Invalid packet: {exc}")
    if errors:
        sys.exit("\n".join(errors))
    if args.output:
        encoded = (json.dumps(graph,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode()
        if args.output.exists():
            if args.output.read_bytes()!=encoded:
                sys.exit("Output exists with different content; choose a new revision filename.")
        else:
            with args.output.open("xb") as stream:
                stream.write(encoded)
        print("Working graph written:",args.output)
    else:
        if compact and (args.for_analysis_completion or args.for_modeling):
            print("Complete coarse shell and frozen structural guides verified.")
        elif args.for_guides:
            print("Primary 3D controls, line projections, component coverage and plane supports verified.")
        else:
            print("Source graph references, crop bounds and ordered endpoints verified.")
