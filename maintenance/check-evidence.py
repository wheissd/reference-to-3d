#!/usr/bin/env python3
"""Check evidence completeness and freshness; never certify visual quality."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from production_review import check_production
from panel_review import check_panel
from view_authority import is_advisory_view


def check(document, base, stage='gray', historical=False):
    errors = []
    digests = {}
    requested_stage = stage
    if stage == 'production':
        stage = 'final'
    def need(condition, message):
        if not condition:
            errors.append(message)
    def file_ok(name):
        return isinstance(name, str) and bool(name) and (base / name).is_file()
    def evidence(paths, label):
        need(isinstance(paths, list) and bool(paths), label + ': missing evidence')
        if isinstance(paths, list):
            for p in paths:
                need(file_ok(p), label + ': missing file ' + str(p))
    def hashed(item, label):
        p = item.get('path')
        if not file_ok(p):
            errors.append(label + ': missing candidate/source')
            return None
        path = (base / p).resolve()
        if path not in digests:
            digests[path] = hashlib.sha256(path.read_bytes()).hexdigest()
        digest = digests[path]
        need(item.get('sha256') == digest, label + ': stale or missing hash')
        return digest
    version = document.get('schema_version')
    need(version in (1, 2, 3), 'unsupported schema_version')
    character = document.get('asset_kind') == 'character' or 'anatomy_review' in document
    if character and version in (1, 2):
        need(historical, 'historical character contract: current relationship and delivery review missing')
    if requested_stage == 'production':
        need(character and version == 3 and not historical, 'production requires a current character contract')
    if version in (2, 3):
        need(document.get('asset_kind') in ('character', 'object'), 'missing or unknown asset_kind')
    for key in ('run_id', 'mode', 'skill_version'):
        need(bool(document.get(key)), 'missing ' + key)
    sources = document.get('sources', [])
    need(bool(sources), 'no sources')
    source_ids = set()
    for source in sources:
        sid = source.get('id')
        need(bool(sid) and sid not in source_ids, 'invalid/duplicate source id')
        source_ids.add(sid)
        need(bool(source.get('role')), str(sid) + ': missing view role')
        hashed(source, str(sid))
    style = document.get('style', {})
    for key in ('invariants', 'identity_variables'):
        need(bool(style.get(key)), 'style missing ' + key)
    evidence(style.get('evidence'), 'style')
    components = document.get('components', [])
    need(bool(components), 'empty component inventory')
    component_ids = set()
    for component in components:
        cid = str(component.get('id', ''))
        need(bool(cid) and cid not in component_ids, 'invalid/duplicate component id')
        component_ids.add(cid)
        owner = component.get('owner')
        need(bool(owner), cid + ': missing owner')
        need(bool(component.get('source_ids')) and set(component.get('source_ids', [])) <= source_ids, cid + ': missing/unknown sources')
        need(bool(component.get('interfaces')), cid + ': missing interfaces')
        evidence(component.get('analysis_evidence'), cid + ' analysis')
        requirements = component.get('requirements', [])
        need(bool(requirements), cid + ': no requirements')
        req_ids = set()
        for req in requirements:
            rid = cid + '/' + str(req.get('id', ''))
            need(bool(req.get('id')) and req['id'] not in req_ids, rid + ': invalid/duplicate requirement id')
            req_ids.add(req.get('id'))
            for key in ('description', 'view', 'semantic_role', 'tolerance'):
                need(bool(req.get(key)), rid + ': missing ' + key)
            need(req.get('source_id') in source_ids, rid + ': unknown source')
            need(req.get('evidence_status') in ('observed', 'interpreted', 'occluded'), rid + ': invalid evidence status')
            need(req.get('check') in ('curve', 'volume', 'fit', 'appearance', 'technical'), rid + ': invalid check type')
            need(isinstance(req.get('mandatory'), bool), rid + ': mandatory must be boolean')
            curve = req.get('check') == 'curve' and req.get('evidence_status') == 'observed'
            advisory_curve = curve and is_advisory_view(req.get('view'), req)
            status = req.get('status')
            need(status in ('open', 'pass', 'fail', 'not_applicable') or (advisory_curve and status == 'advisory'), rid + ': invalid status')
            required_from = req.get('required_from', 'gray')
            need(required_from in ('gray', 'final'), rid + ': invalid required_from')
            if required_from == 'final':
                need(req.get('check') in ('appearance', 'technical'), rid + ': geometry and fit are due in gray')
            if stage == 'analysis':
                continue
            if req.get('mandatory') and not advisory_curve and (stage == 'final' or required_from == 'gray'):
                need(status == 'pass', rid + ': mandatory requirement not passed')
            if status in ('pass', 'not_applicable'):
                need(bool(req.get('decision_owner')) and req['decision_owner'] != owner, rid + ': independent decision missing')
                evidence(req.get('evidence'), rid)
            if req.get('status') == 'not_applicable':
                need(bool(req.get('rationale')), rid + ': missing exclusion rationale')
            if curve and status == 'pass':
                need(bool(req.get('binding')), rid + ': missing visible mesh binding')
                need(file_ok(req.get('projection_evidence')), rid + ': missing projection evidence')
                m = req.get('measurement', {})
                if m.get('method') == 'bounded_visual':
                    need(bool(m.get('uncertainty')) and bool(m.get('rationale')), rid + ': unbounded qualitative pass')
                else:
                    numbers = [m.get('max_error'), m.get('tolerance')]
                    valid = all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and n >= 0 for n in numbers)
                    need(bool(m.get('method')) and bool(m.get('space')) and valid, rid + ': incomplete measurement')
                    if valid and not advisory_curve:
                        need(numbers[0] <= numbers[1], rid + ': error exceeds tolerance')
        if stage == 'analysis':
            continue
        digest = hashed(component.get('candidate', {}), cid)
        gates = ['likeness', 'style_anatomy', 'fit', 'technical']
        if stage == 'final':
            gates += ['materials'] + (['delivery'] if document.get('delivery_required', True) else [])
        for name in gates:
            g = component.get('gates', {}).get(name, {})
            label = cid + '/' + name
            need(g.get('status') == 'pass', label + ': gate open/failed')
            need(bool(digest) and g.get('scene_sha256') == digest, label + ': stale review')
            need(bool(g.get('reviewer')), label + ': missing reviewer')
            if name in ('likeness', 'style_anatomy', 'fit', 'materials'):
                need(g.get('reviewer') != owner, label + ': builder cannot approve artistic gate')
            need(bool(g.get('rationale')), label + ': missing rationale')
            evidence(g.get('evidence'), label)
    if document.get('asset_kind') == 'character' or 'anatomy_review' in document:
        review = document.get('anatomy_review', {})
        need(bool(review.get('body_plan')), 'anatomy: missing body plan')
        required = review.get('required_regions', [])
        regions = review.get('regions', [])
        need(isinstance(required, list) and bool(required) and len(required) == len(set(required)), 'anatomy: invalid required regions')
        ids = [r.get('id') for r in regions]
        need(len(ids) == len(set(ids)) and set(ids) == set(required), 'anatomy: missing/duplicate/unplanned regions')
        covered = set()
        components_by_id = {c['id']: c for c in components}
        minima = {'head': 3, 'wearable': 3, 'anatomy': 5, 'hand': 5, 'foot': 5, 'assembly': 7}
        need(any(r.get('kind') == 'assembly' for r in regions), 'anatomy: missing whole assembly region')
        for region in regions:
            label = 'anatomy/' + str(region.get('id'))
            linked = region.get('component_ids', [])
            need(bool(linked) and set(linked) <= component_ids, label + ': unknown/missing components')
            if region.get('kind') != 'assembly':
                covered.update(linked)
            evidence(region.get('construction_evidence'), label + ' construction')
            views_required = region.get('required_views', [])
            minimum = minima.get(region.get('kind'))
            need(minimum is not None, label + ': unknown region kind')
            need(bool(views_required) and len(views_required) == len(set(views_required)) and len(views_required) >= (minimum or 3), label + ': insufficient/duplicate required views')
            if stage == 'analysis':
                continue
            digest = hashed(region.get('candidate', {}), label)
            linked_hashes = {components_by_id[c].get('candidate', {}).get('sha256') for c in linked if c in components_by_id}
            need(bool(digest) and linked_hashes == {digest}, label + ': not the reviewed component assembly')
            views = region.get('views', [])
            view_ids = [v.get('id') for v in views]
            required = {v for v in views_required if not is_advisory_view(v)}
            need(len(view_ids) == len(set(view_ids)) and required <= set(view_ids) <= set(views_required), label + ': missing/duplicate/unplanned view decisions')
            directions = []
            owners = {components_by_id[c].get('owner') for c in linked if c in components_by_id}
            for view in views:
                vl = label + '/' + str(view.get('id'))
                diagnostic = view.get('status') == 'advisory' and is_advisory_view(view.get('id'), view)
                need(view.get('status') == 'pass' or diagnostic, vl + ': anatomy view not passed')
                need(bool(view.get('reviewer')) and view['reviewer'] not in owners, vl + ': independent review missing')
                need(bool(digest) and view.get('scene_sha256') == digest, vl + ': stale review')
                need(bool(view.get('finding')), vl + ': missing specific finding')
                need(bool(view.get('camera')), vl + ': missing camera')
                paths = view.get('evidence', [])
                evidence(paths, vl)
                need(any(Path(p).suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'} for p in paths if isinstance(p, str)), vl + ': no rendered image evidence')
                d = view.get('view_direction', [])
                valid = isinstance(d, list) and len(d) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in d)
                length = math.sqrt(sum(x*x for x in d)) if valid else 0
                need(length > 1e-10, vl + ': invalid camera direction')
                if length > 1e-10:
                    unit = tuple(x/length for x in d)
                    need(all(sum((a-b)**2 for a,b in zip(unit, prev)) > 1e-8 for prev in directions), vl + ': repeated camera direction')
                    directions.append(unit)
        anatomical_inventory = {c['id'] for c in components if c.get('id') != 'whole_assembly'}
        need(anatomical_inventory <= covered, 'anatomy: regional inventory coverage incomplete; assembly views cannot substitute for regions')
    if version in (2, 3) and character:
        volume = document.get('volume_review', {})
        plan_ref = volume.get('plan', {})
        if not hashed(plan_ref, 'volume plan'):
            return errors
        plan = json.loads((base / plan_ref['path']).read_text())
        need(bool(plan.get('registration')) and bool(plan.get('units')), 'volume: missing registration/units')
        need(plan.get('source_hashes') == {s['id']: s.get('sha256') for s in sources},
             'volume: plan source hashes do not match')
        stations = plan.get('stations', [])
        ids = [s.get('id') for s in stations]
        need(bool(ids) and all(ids) and len(set(ids)) == len(ids), 'volume: duplicate or missing stations')
        need('whole_assembly' in component_ids, 'volume: missing whole_assembly')
        results = volume.get('results', {})
        if stage != 'analysis':
            required = {s.get('id') for s in stations if not is_advisory_view(s.get('view'), s)}
            need(required <= set(results) <= set(ids), 'volume: decisions do not cover planned stations')
            need(bool(volume.get('reviewer')) and all(volume['reviewer'] != c.get('owner') for c in components),
                 'volume: independent reviewer required')
            need(bool(volume.get('scene_sha256')) and all(c.get('candidate', {}).get('sha256') == volume['scene_sha256'] for c in components),
                 'volume: wrong assembly')
        def finite(value):
            return type(value) in (int, float) and math.isfinite(value) and value >= 0
        axes = {cid: set() for cid in component_ids}
        for station in stations:
            sid = station.get('id')
            label = 'volume/' + str(sid)
            cid, axis, method = (station.get(k) for k in ('component_id','axis','method'))
            need(cid in axes and axis in ('width','depth'), label + ': unknown component or axis')
            advisory = is_advisory_view(station.get('view'), station)
            if cid in axes and not advisory:
                axes[cid].add(axis)
            need(station.get('source_id') in source_ids and all(station.get(k) for k in ('view','feature','basis')), label + ': missing source constraint')
            need(method in ('observed','bounded','inferred'), label + ': invalid method')
            if advisory:
                continue
            bounds = station.get('range')
            numeric = method in ('observed','bounded')
            valid = isinstance(bounds, list) and len(bounds) == 2 and all(finite(n) for n in bounds) and bounds[0] <= bounds[1]
            need(valid if numeric else bounds is None, label + ': invalid source interval or invented hidden measurement')
            if stage == 'analysis':
                continue
            result = results.get(sid, {})
            need(result.get('status') == 'pass' and bool(result.get('finding')), label + ': open or undocumented decision')
            paths = result.get('evidence', [])
            evidence(paths, label)
            need(any(isinstance(p, str) and Path(p).suffix.lower() in ('.png','.jpg','.jpeg','.webp') for p in paths), label + ': missing annotated image')
            value = result.get('value')
            if numeric:
                need(finite(value) and valid and bounds[0] <= value <= bounds[1], label + ': value outside source interval or missing')
                if document.get('mode') == 'repair':
                    need(finite(result.get('before')), label + ': missing baseline')
            else:
                need(value is None, label + ': inferred axis cannot claim a measured match')
        governing_stations = [s for s in stations if not is_advisory_view(s.get('view'), s)]
        for cid, covered_axes in axes.items():
            need(covered_axes == {'width','depth'}, 'volume/' + cid + ': width/depth coverage incomplete')
            if not any(s.get('component_id') == cid and s.get('method') in ('observed','bounded') for s in governing_stations):
                occluded = plan.get('fully_occluded', {}).get(cid, {})
                need(bool(occluded.get('reason')) and occluded.get('source_id') in source_ids and
                     file_ok(occluded.get('containment_evidence')), 'volume/' + cid + ': no source bound or documented fully hidden component')
        for axis in ('width', 'depth'):
            levels = {s.get('feature') for s in governing_stations if s.get('component_id') == 'whole_assembly' and s.get('axis') == axis}
            need(len(levels) >= 2, 'volume: assembly needs mass distribution at multiple levels on ' + axis)
        need(any(s.get('component_id') == 'whole_assembly' and s.get('method') != 'inferred' for s in governing_stations),
             'volume: no observable whole-character constraint')
    if version == 3 and character:
        errors.extend(check_production(document, base, requested_stage))
    if requested_stage != 'analysis' and not historical:
        errors.extend(check_panel(document, base))
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', type=Path)
    parser.add_argument('--stage', choices=['analysis', 'gray', 'final', 'production'], default='gray')
    parser.add_argument('--historical', action='store_true', help='inspect an archived character under the earlier rules')
    args = parser.parse_args()
    try:
        findings = check(json.loads(args.contract.read_text()), args.contract.resolve().parent, args.stage, args.historical)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as exc:
        findings = ['invalid contract: ' + str(exc)]
    print(json.dumps({'record_consistency': 'blocked' if findings else 'complete', 'artistic_quality_certified': False, 'historical': args.historical, 'stage': args.stage, 'findings': findings}, ensure_ascii=False, indent=2))
    raise SystemExit(bool(findings))
