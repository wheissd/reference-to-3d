"""Validate attribution and completeness of a modeling review; visual judgments remain human/agent work."""
import hashlib
import json
from pathlib import Path
from view_authority import is_advisory_view

ROLES = {'face', 'joins', 'style', 'fit', 'delivery'}
IMAGES = {'.png', '.jpg', '.jpeg', '.webp'}


def check_panel(document, base):
    errors = []
    digests = {}

    def bound(item, label):
        if not isinstance(item, dict) or not isinstance(item.get('path'), str):
            errors.append(label + ': missing bound file')
            return None
        path = base / item['path']
        if not path.is_file():
            errors.append(label + ': file missing')
            return None
        if path not in digests:
            digests[path] = hashlib.sha256(path.read_bytes()).hexdigest()
        if digests[path] != item.get('sha256'):
            errors.append(label + ': stale file')
            return None
        return path

    path = bound(document.get('iteration_history'), 'five-reviewer history')
    if not path:
        return errors
    rounds = json.loads(path.read_text()).get('rounds', [])
    if not rounds:
        return ['five-reviewer history: no rounds']
    hashes = [row.get('scene', {}).get('sha256') for row in rounds]
    if len(set(hashes)) != len(hashes):
        errors.append('iteration: repeated candidate')
    candidates = {c.get('candidate', {}).get('sha256') for c in document.get('components', [])}
    if candidates != {hashes[-1]}:
        errors.append('panel: last round is not the submitted assembly')
    if document.get('mode') == 'new' or document.get('reopened_artistic_repair'):
        work = [r for r in rounds if r.get('kind') != 'baseline']
        if len(work) < 2:
            errors.append('iteration: structural pass and subsequent refinement required')
    passed_retests = {}
    reviewers_used = set()
    builders = {builder for row in rounds for builder in row.get('builders', [])}
    contested = []
    signed_reports = {}
    claimed_fixes = []
    prior_packets = {}
    for index, row in enumerate(rounds):
        prefix = 'panel round ' + str(index + 1)
        bound(row.get('scene'), prefix + '/scene')
        if index and row.get('parent_sha256') != hashes[index - 1]:
            errors.append(prefix + ': broken candidate sequence')
        if not row.get('change') or not row.get('builders'):
            errors.append(prefix + ': missing change or authors')
        packet = {p.resolve() for entry in row.get('views', []) if (p := bound(entry, prefix+'/view')) and p.suffix.lower() in IMAGES}
        anchor = row.get('likeness_anchor_sha256')
        # Closed legacy rounds retain their original schema and signatures.
        check_anchor = bool(index and (index == len(rounds)-1 or anchor is not None))
        if check_anchor and (not isinstance(anchor, str) or anchor not in prior_packets):
            errors.append(prefix + ': missing earlier likeness anchor')
        preferred = document.get('likeness_anchor_sha256')
        if index == len(rounds)-1 and preferred and anchor != preferred:
            errors.append(prefix + ': user-selected likeness anchor changed')
        seen, roles, findings = set(), set(), {}
        advisory_notes = set()
        for item in row.get('reports', []):
            path = bound(item, prefix + '/critic')
            if not path:
                continue
            report = json.loads(path.read_text())
            who, role = report.get('reviewer'), report.get('role')
            if not who or who in seen or who in reviewers_used or who in builders or who == row.get('coordinator'):
                errors.append(prefix + ': repeated reviewer or self-review')
            seen.add(who)
            roles.add(role)
            if report.get('scene_sha256') != hashes[index]:
                errors.append(prefix + ': reviewer inspected another scene')
            if report.get('verdict') not in ('pass', 'revise') or (index == len(rounds)-1 and report.get('verdict') != 'pass'):
                errors.append(prefix + ': unresolved verdict for ' + str(who))
            if not report.get('findings') and not report.get('observation'):
                errors.append(prefix + ': no review observation')
            if report.get('verdict')=='revise' and not report.get('findings'):
                errors.append(prefix + ': return to modeling lacks a finding')
            evidence_root = base / report.get('evidence_root', item.get('evidence_root', '.'))
            evidence = [evidence_root / f for f in report.get('evidence', [])]
            if not evidence or not all(f.is_file() for f in evidence) or not any(f.suffix.lower() in IMAGES for f in evidence):
                errors.append(prefix + ': missing view evidence for ' + str(who))
            if not packet.intersection(f.resolve() for f in evidence):
                errors.append(prefix + ': no inspected render bound to this candidate for ' + str(who))
            actual_views = packet.intersection(f.resolve() for f in evidence)
            if check_anchor and role in ('face', 'style'):
                comparison = report.get('whole_form')
                if not isinstance(comparison, dict):
                    comparison = {}
                outcome = comparison.get('result')
                if comparison.get('anchor_sha256') != anchor or not comparison.get('keep') or not comparison.get('observation'):
                    errors.append(prefix + ': missing whole-form comparison for ' + str(who))
                if outcome not in ('improved','preserved','regressed','uncertain') or (report.get('verdict')=='pass' and outcome not in ('improved','preserved')):
                    errors.append(prefix + ': whole-form outcome cannot support verdict for ' + str(who))
                earlier = comparison.get('anchor_view')
                current = comparison.get('current_view')
                signed = {p.resolve() for p in evidence}
                if (not isinstance(anchor, str) or not isinstance(earlier, str) or not isinstance(current, str)
                    or (evidence_root/earlier).resolve() not in prior_packets.get(anchor, set()) & signed
                    or (evidence_root/current).resolve() not in actual_views
                    or (evidence_root/earlier).resolve() == (evidence_root/current).resolve()):
                    errors.append(prefix + ': missing distinct signed anchor and current views for ' + str(who))
            signed_reports[path.resolve()] = (hashes[index], who, report.get('verdict'))
            for key in report.get('rechecked', []):
                if not isinstance(key, str):
                    continue
                claimed_image = report.get('recheck_images', {}).get(key)
                if isinstance(claimed_image, str):
                    proof = (evidence_root / claimed_image).resolve()
                    if proof in actual_views:
                        passed_retests[(hashes[index], who, key)] = {proof}
                elif len(actual_views) == 1 and 'recheck_images' not in report:
                    # Older single-image reviews identify their only possible proof unambiguously.
                    passed_retests[(hashes[index], who, key)] = actual_views
            for f in report.get('findings', []):
                key = str(who) + '/' + str(f.get('id'))
                fields = ['id', 'severity', 'region', 'observation']
                if f.get('severity') == 'advisory' and is_advisory_view(f.get('view'), f):
                    advisory_notes.add(key)
                else:
                    fields.extend(['fix', 'retest'])
                if key in findings or not all(f.get(k) for k in fields):
                    errors.append(prefix + ': incomplete or repeated finding ' + key)
                if f.get('severity') == 'blocker' and report.get('verdict') == 'pass':
                    errors.append(prefix + ': mandatory defect inside a pass')
                findings[key] = f
        if roles != ROLES or len(seen) != 5 or len(row.get('reports', [])) != 5:
            errors.append(prefix + ': five distinct reviewers and all five roles required')
        prior_packets[hashes[index]] = packet
        reviewers_used.update(seen)
        decisions = row.get('dispositions', {})
        if not set(findings) - advisory_notes <= set(decisions) <= set(findings):
            errors.append(prefix + ': missing or extra finding disposition')
        for key, d in decisions.items():
            if not all(d.get(k) for k in ('group','owner','action','retest')):
                errors.append(prefix + ': incomplete work order ' + key)
            state = d.get('status')
            if state not in ('fixed','adjudicated'):
                errors.append(prefix + ': open finding ' + key)
                continue
            view = bound(d.get('proof'), prefix + '/retest ' + key)
            if view and view.suffix.lower() not in IMAGES:
                errors.append(prefix + ': retest needs an image ' + key)
            target = d.get('tested_sha256')
            if target not in hashes[index + (1 if state == 'fixed' else 0):]:
                errors.append(prefix + ': correction not tested on an admissible candidate ' + key)
            if state=='adjudicated' and findings.get(key,{}).get('severity')=='blocker':
                confirmation=bound(d.get('independent_recheck'),prefix+'/contested blocker')
                if confirmation:
                    contested.append((target,key,confirmation.resolve(),view.resolve() if view else None))
            if state == 'fixed':
                claimed_fixes.append((target,d.get('verified_by'),key,view.resolve() if view else None))
            if state == 'adjudicated' and not d.get('reason'):
                errors.append(prefix + ': counterevidence requires a reason ' + key)
    for target,who,key,image in claimed_fixes:
        if image not in passed_retests.get((target,who,key),set()):
            errors.append('iteration: no individual signed-off retest on this proof image for '+key)
    for target,key,path,image in contested:
        tested,who,vote=signed_reports.get(path,(None,None,None))
        if (tested!=target or vote!='pass' or who==key.split('/',1)[0] or
                image not in passed_retests.get((target,who,key),set())):
            errors.append('iteration: contested mandatory issue needs another reviewer and a bound recheck for '+key)
    return errors


def stage_errors(history, readback, proof):
    """Check the prerequisite immediately before a dependent packet is handed out."""
    current = json.loads(readback.read_text())
    draft = json.loads(proof.read_text())
    for record, stage in ((draft, 'analysis'), (current, 'execution')):
        if (record.get('stage') != stage or record.get('route') != 'visual_review'
                or not record.get('placement') or not all(c.get('pass') is True for c in record['placement'].values())
                or record.get('source_fit', {}).get('pass') is not True):
            return ['Prerequisite has no passing '+stage+' comparison']
    if (current.get('analysis_proof_sha256') != hashlib.sha256(proof.read_bytes()).hexdigest()
            or not draft.get('placement_manifest_sha256') or not draft['source_fit'].get('sha256')
            or current.get('placement_manifest_sha256') != draft['placement_manifest_sha256']
            or current['source_fit'].get('sha256') != draft['source_fit']['sha256']):
        return ['Analysis proof, plan or original-source observations changed']
    document = {
        'components': [{'candidate': {'sha256': current['scene_sha256']}}],
        'iteration_history': {'path': history.name, 'sha256': hashlib.sha256(history.read_bytes()).hexdigest()},
    }
    return check_panel(document, history.parent)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Release a checked component for dependent work.')
    parser.add_argument('history', type=Path)
    parser.add_argument('readback', type=Path)
    parser.add_argument('analysis_proof', type=Path)
    args = parser.parse_args()
    issues = stage_errors(args.history, args.readback, args.analysis_proof)
    if issues:
        parser.exit(1, '\n'.join(issues)+'\n')
    print('Prerequisite passed on the reviewed scene.')
