"""Additional evidence checks: source-defined relationships and actual delivery target."""
import hashlib
import json
import math
import struct
from pathlib import Path
from view_authority import is_advisory_view


def sha(path):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
        return digest.hexdigest()


def geometry_nodes(path):
    """Stable glTF node indices also work when display names are duplicated."""
    if path.suffix.lower() == '.gltf':
        doc = json.loads(path.read_text())
    else:
        with path.open('rb') as stream:
            header = stream.read(20)
            if len(header) != 20:
                raise ValueError('truncated GLB')
            magic, version, size, length, kind = struct.unpack('<4sIIII', header)
            if magic != b'glTF' or version != 2 or kind != 0x4E4F534A or size != path.stat().st_size or length > size-20:
                raise ValueError('invalid GLB header')
            doc = json.loads(stream.read(length))
    return {str(i) for i, node in enumerate(doc['nodes']) if 'mesh' in node}


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def trace_errors(spec, actual, view_spec=None):
    """Signed, ordered values in one registered coordinate system. Never average errors."""
    if is_advisory_view(spec.get('view'), view_spec or spec):
        return []
    levels, ref, tol = (spec.get(key) for key in ('levels', 'reference', 'tolerance'))
    if not (isinstance(levels, list) and isinstance(ref, list) and len(levels) == len(ref) >= 3
            and all(finite(n) for n in levels + ref) and all(a < b for a, b in zip(levels, levels[1:]))
            and finite(tol) and tol >= 0 and spec.get('units') and spec.get('basis') and spec.get('view')):
        return ['invalid reference profile or station order']
    if actual is None:
        return ['missing measured profile']
    if not isinstance(actual, list) or len(actual) != len(ref) or not all(finite(n) for n in actual):
        return ['missing or invalid measured stations']
    worst = max(range(len(ref)), key=lambda i: abs(actual[i] - ref[i]))
    if abs(actual[worst] - ref[worst]) > tol:
        return [f'station {levels[worst]}: actual {actual[worst]:g}, source {ref[worst]:g}, tolerance {tol:g} {spec["units"]}']
    return []


def check_production(document, base, stage):
    errors = []
    hashes = {}
    def fingerprint(path):
        if path not in hashes:
            hashes[path] = sha(path)
        return hashes[path]
    def require(ok, label):
        if not ok:
            errors.append(label)
        return ok
    def bound(ref, label, image=False):
        if not isinstance(ref, dict) or not isinstance(ref.get('path'), str):
            errors.append(label + ': missing file binding')
            return None
        path = base / ref['path']
        if not path.is_file() or (image and path.suffix.lower() not in ('.jpg','.png','.jpeg','.webp')):
            errors.append(label + ': missing or wrong file type')
            return None
        if not require(fingerprint(path) == ref.get('sha256'), label + ': file changed'):
            return None
        return path
    review = document.get('production_review', {})
    plan_path = bound(review.get('plan'), 'production plan')
    if not plan_path:
        return errors
    plan = json.loads(plan_path.read_text())
    target = plan.get('target', {})
    profile = target.get('profile')
    require(profile in ('visual', 'static_game', 'animated_game'), 'production: declare intended use')
    require(plan.get('sources') == {s['id']:s.get('sha256') for s in document['sources']}, 'production: plan sources changed')
    frozen_views = plan.get('registered_views',{})
    require(bool(frozen_views), 'production: analysis lacks fixed source views')
    panels = review.get('source_panels',{})
    if stage != 'analysis':
        required = {v for v, item in frozen_views.items() if not is_advisory_view(v, item)}
        require(required <= set(panels) <= set(frozen_views), 'production: actual comparison source panels incomplete')
    for view,item in frozen_views.items():
        if is_advisory_view(view, item) and view not in panels and stage != 'analysis':
            continue
        require(item.get('source_id') in plan['sources'] and bool(item.get('registration')), 'production/'+view+': missing source or registration')
        src=bound(item.get('image'),'production/'+view+'/fixed source',True)
        if stage != 'analysis':
            actual=bound(panels.get(view),'production/'+view+'/used source',True)
            require(src and actual and fingerprint(src) == fingerprint(actual), 'production/'+view+': displayed source panel was transformed or replaced')
    components = {c['id']:c for c in document['components']}
    inventory = plan.get('inventory', {})
    bound(inventory.get('source_sheet'), 'production/source inventory')
    require(bool(inventory.get('reader')) and inventory['reader'] not in {c.get('owner') for c in components.values()},
            'production: inventory needs independent source reader')
    parts = inventory.get('parts', {})
    def named_list(items):
        return isinstance(items,list) and bool(items) and all(isinstance(i,str) and i.strip() for i in items) and len(set(items)) == len(items)
    require(set(parts) == set(components) and all(named_list(v) for v in parts.values()),
            'production: reconcile each component with named source elements')
    covered_features = {c:set() for c in components}
    regions = {r['id']:r for r in document['anatomy_review']['regions']}
    rows = plan.get('regions', {})
    require(set(rows) == set(regions), 'production: omitted or unplanned regions')
    candidate = review.get('scene_sha256')
    owners = {c.get('owner') for c in components.values()}
    decisions = review.get('decisions', {})
    if stage != 'analysis':
        require(bool(candidate) and {c.get('candidate',{}).get('sha256') for c in components.values()} == {candidate}, 'production: stale assembly')
        require(set(decisions) == set(rows), 'production: missing or extra region decisions')
    for rid, reg in regions.items():
        label = 'production/' + rid
        row = rows.get(rid, {})
        features = row.get('features', {})
        require(isinstance(features,dict) and set(features) == set(reg['component_ids']) and all(named_list(v) for v in features.values()), label+': component features incomplete')
        for cid, entries in features.items():
            if cid in covered_features and named_list(entries):
                covered_features[cid].update(entries)
        require(bool(row.get('relation')) and bool(row.get('repair_owner')) and bool(row.get('test')), label+': missing relation, owner or retest')
        require(isinstance(row.get('occluded_by_gear'), bool), label+': missing visibility decision')
        require(bool(row.get('source_view')) and bool(row.get('diagnostic_view')) and row.get('source_view') != row.get('diagnostic_view'), label+': missing independent angle')
        traces = row.get('traces', {})
        governing_traces = {name for name, spec in traces.items()
                            if not is_advisory_view(spec.get('view'), frozen_views.get(spec.get('view'), spec))}
        if not governing_traces:
            limit = row.get('qualitative_basis', {})
            if not isinstance(limit,dict):
                limit = {}
            require(bool(limit.get('reason')) and bool(limit.get('alternative_test')) and limit.get('source_id') in plan['sources'],
                    label+': no measurable profile or source-supported alternative')
            bound(limit.get('source_evidence'),label+'/ambiguous reference')
        decision = decisions.get(rid, {})
        if stage != 'analysis':
            require(decision.get('status') == 'pass' and bool(decision.get('finding')), label+': unresolved relationship')
            require(bool(decision.get('reviewer')) and decision['reviewer'] not in owners | {row.get('repair_owner')} and bool(candidate) and decision.get('scene_sha256') == candidate, label+': stale or self-approved')
            modes = ['comparison','other_angle'] + (['uncovered'] if row.get('occluded_by_gear') else [])
            images = [bound(decision.get('images',{}).get(m), label+'/'+m, True) for m in modes]
            require(len({fingerprint(p) for p in images if p}) == len(modes), label+': distinct comparison views required')
            require(governing_traces <= set(decision.get('values',{})) <= set(traces), label+': profile decisions incomplete')
            feature_decisions = decision.get('feature_decisions',{})
            require(set(feature_decisions) == set(features), label+': missing component feature decisions')
            for cid, names in features.items():
                per_part = feature_decisions.get(cid,{})
                require(set(per_part) == set(names), label+'/'+cid+': missing or unplanned feature decision')
                for name, finding in per_part.items():
                    fl = label+'/'+cid+'/'+name
                    require(finding.get('status') == 'pass' and bool(finding.get('finding')), fl+': unresolved feature')
                    bound(finding.get('image'),fl,True)
        for name,spec in traces.items():
            if name not in governing_traces:
                continue
            require(spec.get('kind') in ('contour','gap','offset','span') and spec.get('source_id') in plan['sources'], label+'/'+name+': specify measurement and reference')
            require(spec.get('view') in frozen_views and frozen_views[spec['view']].get('source_id')==spec.get('source_id'),
                    label+'/'+name+': measurement uses unregistered source view')
            require(bool(spec.get('boundary_role')), label+'/'+name+': identify the source surface or gap')
            if stage != 'analysis':
                binding = decision.get('trace_ownership',{}).get(name,{})
                require(binding.get('role') == spec.get('boundary_role') and bool(binding.get('geometry')),
                        label+'/'+name+': actual edge belongs to a different or unknown part')
                bound(binding.get('image'),label+'/'+name+'/edge ownership',True)
            if spec.get('kind') == 'gap':
                ends = spec.get('edges', [])
                require(isinstance(ends,list) and len(ends) == 2 and ends[0] != ends[1] and
                        all(traces.get(edge,{}).get('kind') == 'contour' and traces[edge].get('levels') == spec.get('levels') and traces[edge].get('view') == spec.get('view') for edge in ends),
                        label+'/'+name+': verify both absolute gap boundaries')
            actual = spec.get('reference') if stage == 'analysis' else decision.get('values',{}).get(name)
            for issue in trace_errors(spec,actual):
                errors.append(f'{label}/{name}: {issue}; owner: {row.get("repair_owner")}; retest: {row.get("test")}')
    for cid, covered in covered_features.items():
        require(named_list(parts.get(cid)) and covered == set(parts[cid]), 'production/'+cid+': source subfeatures omitted or added')
    if stage == 'analysis':
        return errors
    issues = review.get('issues')
    require(isinstance(issues,list), 'production: missing defect ledger')
    if isinstance(issues,list):
        ids = [i.get('id') for i in issues]
        require(all(ids) and len(ids) == len(set(ids)), 'production: missing or duplicate defect id')
    for issue in issues or []:
        label = 'defect/' + str(issue.get('id'))
        require(bool(issue.get('owner')) and bool(issue.get('retest')) and bool(issue.get('regions')) and set(issue['regions']) <= set(regions), label+': unassigned or no retest')
        require(issue.get('status') == 'closed', label+': open — '+str(issue.get('retest')))
        if issue.get('status') == 'closed':
            require(issue.get('scene_sha256') == candidate and bool(issue.get('reviewer')) and issue['reviewer'] not in owners and issue['reviewer'] != issue.get('owner'), label+': stale or self-approved closure')
            before = bound(issue.get('before'), label+'/failed control',True)
            after = bound(issue.get('after'), label+'/retest',True)
            require(before and after and sha(before) != sha(after), label+': no distinct regression evidence')
    if stage == 'production' or (stage == 'final' and profile != 'visual'):
        require(profile in ('static_game','animated_game'), 'delivery: a visual milestone cannot certify a game asset')
        require(all(target.get(k) for k in ('engine','platform','use','budgets_basis')), 'delivery: target or project budget basis unspecified')
        budgets = target.get('budgets', {})
        require(bool(budgets), 'delivery: no agreed project limits')
        release = review.get('delivery', {})
        exported = bound(release.get('export'), 'delivery/export')
        record = bound(release.get('runtime_record'), 'delivery/runtime record')
        mesh_parts = set(components) - {'whole_assembly'}
        bindings = release.get('mesh_bindings', {})
        require(set(bindings) == mesh_parts and all(isinstance(v,list) and v for v in bindings.values()), 'delivery: export component bindings incomplete')
        if exported and exported.suffix.lower() in ('.glb','.gltf'):
            node_ids = geometry_nodes(exported)
            require(bool(node_ids) and node_ids == {str(i) for values in bindings.values() for i in values}, 'delivery: missing or foreign mesh in actual export')
        elif exported:
            # Other game formats are covered by the importer's enumeration.
            require(bool(record), 'delivery: imported mesh inventory required')
        if record:
            run = json.loads(record.read_text())
            require(bool(candidate) and run.get('scene_sha256') == candidate and exported and run.get('export_sha256') == sha(exported), 'delivery: runtime tested a different version')
            require(all(target.get(k) and target[k] == run.get(k) for k in ('engine','platform')) and bool(run.get('engine_version')), 'delivery: target mismatch')
            if exported and exported.suffix.lower() not in ('.glb','.gltf'):
                require(bool(run.get('import_mesh_ids')) and set(run['import_mesh_ids']) == {str(i) for values in bindings.values() for i in values}, 'delivery: imported mesh inventory mismatch')
            bound(run.get('screenshot'), 'delivery/in-engine screenshot',True)
            checks = {'instantiate', 'scale_axes_pivot', 'shading_textures', 'dependencies', 'mesh_integrity', 'view_at_game_scale'}
            if profile == 'animated_game':
                checks |= {'skeleton_weights','clip_playback','extreme_pose_contacts'}
            require(all(run.get('checks',{}).get(k,{}).get('status') == 'pass' and run['checks'][k].get('observation') for k in checks), 'delivery: required runtime/asset checks incomplete')
            for metric,limit in budgets.items():
                value = run.get('metrics',{}).get(metric)
                require(finite(limit) and limit >= 0 and finite(value) and 0 <= value <= limit, 'delivery: missing or over budget: '+metric)
    return errors
