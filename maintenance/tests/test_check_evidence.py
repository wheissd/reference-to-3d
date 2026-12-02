"""Metadata regression tests only: these fixtures do not certify any artwork."""
import copy
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

maintenance = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(maintenance))
spec = importlib.util.spec_from_file_location('checker', maintenance / 'check-evidence.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class AnatomyEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        for name in ('source.png', 'render.png', 'analysis.txt', 'scene.blend'):
            (self.base / name).write_bytes(b'metadata-only test fixture')
        self.digest = hashlib.sha256(b'metadata-only test fixture').hexdigest()
        candidate = {'path': 'scene.blend', 'sha256': self.digest}
        gate = {'status': 'pass', 'scene_sha256': self.digest, 'reviewer': 'reviewer', 'evidence': ['render.png'], 'rationale': 'test fixture only'}
        component = {
            'id': 'region', 'owner': 'builder', 'source_ids': ['source'],
            'interfaces': ['neighbor'], 'analysis_evidence': ['analysis.txt'],
            'requirements': [{'id': 'construction', 'description': 'fixture', 'source_id': 'source', 'view': 'front', 'semantic_role': 'volume', 'evidence_status': 'interpreted', 'check': 'volume', 'mandatory': True, 'tolerance': 'fixture', 'status': 'pass', 'decision_owner': 'reviewer', 'evidence': ['render.png']}],
            'candidate': candidate,
            'gates': {n: copy.deepcopy(gate) for n in ('likeness', 'style_anatomy', 'fit', 'technical', 'materials', 'delivery')},
        }
        def region(rid, kind, directions):
            views = [{'id': str(i), 'camera': 'camera'+str(i), 'view_direction': d, 'status': 'pass', 'reviewer': 'reviewer', 'scene_sha256': self.digest, 'finding': 'fixture view '+str(i), 'evidence': ['render.png']} for i, d in enumerate(directions)]
            return {'id': rid, 'kind': kind, 'component_ids': ['region'], 'construction_evidence': ['analysis.txt'], 'required_views': [v['id'] for v in views], 'candidate': candidate, 'views': views}
        directions = [[0,-1,0], [0,1,0], [-1,0,0], [1,0,0], [1,-1,0], [-1,-1,0], [1,1,0]]
        self.doc = {
            'schema_version': 1, 'asset_kind': 'character', 'run_id': 'fixture', 'mode': 'repair', 'skill_version': 'fixture',
            'sources': [{'id': 'source', 'path': 'source.png', 'sha256': self.digest, 'role': 'front'}],
            'style': {'invariants': ['fixture'], 'identity_variables': ['fixture'], 'evidence': ['analysis.txt']},
            'components': [component],
            'anatomy_review': {'body_plan': 'test', 'required_regions': ['local', 'whole'], 'regions': [region('local', 'anatomy', directions[:5]), region('whole', 'assembly', directions)]},
        }

    def errors(self, stage='final'):
        return checker.check(self.doc, self.base, stage, historical=True)

    def test_valid_metadata(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.errors('analysis'), [])

    def test_color_is_due_at_final(self):
        color = dict(self.doc['components'][0]['requirements'][0], id='color',
                     check='appearance', required_from='final', status='open')
        self.doc['components'][0]['requirements'].append(color)
        self.assertEqual(self.errors('gray'), [])
        self.assertIn('region/color: mandatory requirement not passed', self.errors('final'))
        color['status'] = 'pass'
        self.assertEqual(self.errors('final'), [])

    def test_gray_form_cannot_be_deferred(self):
        requirement = self.doc['components'][0]['requirements'][0]
        requirement['status'] = 'open'
        self.assertIn('region/construction: mandatory requirement not passed', self.errors('gray'))
        requirement['required_from'] = 'final'
        self.assertIn('region/construction: geometry and fit are due in gray', self.errors('analysis'))
        requirement['required_from'] = 'postpone'
        self.assertIn('region/construction: invalid required_from', self.errors('gray'))

    def test_missing_matrix(self):
        del self.doc['anatomy_review']
        self.assertTrue(self.errors())

    def test_advisory_drawing_curve_and_independent_geometry_failure(self):
        req = self.doc['components'][0]['requirements'][0]
        req.update(view='Q', check='curve', evidence_status='observed', status='fail')
        self.assertEqual(self.errors(), [])
        req['view'] = 'profile'
        self.assertTrue(self.errors())
        req.update(view='Q', check='technical')
        self.assertTrue(self.errors())

    def test_missing_or_advisory_anatomy_comparison(self):
        reg = self.doc['anatomy_review']['regions'][0]
        reg['required_views'][4] = 'Q'
        reg['views'][4].update(id='Q', status='advisory')
        self.assertEqual(self.errors(), [])
        reg['views'][4]['status'] = 'fail'
        self.assertTrue(self.errors())
        reg['views'].pop(4)
        self.assertEqual(self.errors(), [])

    def test_missing_region(self):
        self.doc['anatomy_review']['regions'].pop(0)
        self.assertTrue(self.errors('analysis'))

    def test_assembly_cannot_cover_local_inventory(self):
        self.doc['anatomy_review']['regions'].pop(0)
        self.doc['anatomy_review']['required_regions'] = ['whole']
        self.assertTrue(any('coverage' in e for e in self.errors('analysis')))

    def test_missing_view(self):
        self.doc['anatomy_review']['regions'][0]['views'].pop()
        self.assertTrue(self.errors())

    def test_renamed_same_camera(self):
        views = self.doc['anatomy_review']['regions'][0]['views']
        views[1]['view_direction'] = [0, -2, 0]
        self.assertTrue(any('repeated camera' in e for e in self.errors()))

    def test_stale_view(self):
        self.doc['anatomy_review']['regions'][0]['views'][0]['scene_sha256'] = 'old'
        self.assertTrue(any('stale' in e for e in self.errors()))

    def test_self_approval(self):
        self.doc['anatomy_review']['regions'][0]['views'][0]['reviewer'] = 'builder'
        self.assertTrue(any('independent' in e for e in self.errors()))

    def test_prose_only(self):
        self.doc['anatomy_review']['regions'][0]['views'][0]['evidence'] = ['analysis.txt']
        self.assertTrue(any('no rendered image' in e for e in self.errors()))

    def test_old_archive_remains_readable(self):
        del self.doc['asset_kind']
        del self.doc['anatomy_review']
        self.assertEqual(self.errors(), [])


class SourceVolumeTests(unittest.TestCase):
    def setUp(self):
        fixture = AnatomyEvidenceTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.doc, self.base = fixture.doc, fixture.base
        component = self.doc['components'][0]
        assembly = copy.deepcopy(component)
        assembly['id'] = 'whole_assembly'
        self.doc['components'].append(assembly)
        self.doc['schema_version'] = 2
        stations = [{'id': f'{cid}-{feature}-{axis}', 'component_id': cid, 'feature': feature, 'axis': axis,
                     'source_id': 'source', 'view': view, 'basis': 'fixture endpoints', 'method': 'observed', 'range': [8, 12]}
                    for cid, features in [('region', ['mid']), ('whole_assembly', ['upper', 'lower'])]
                    for feature in features for axis, view in [('width','front'), ('depth','profile')]]
        self.plan = {'source_hashes': {'source': fixture.digest}, 'registration': 'fixed stature', 'units': 'px at common scale', 'stations': stations}
        self.volume = self.doc['volume_review'] = {'scene_sha256': fixture.digest, 'reviewer': 'reviewer',
            'results': {s['id']: {'status': 'pass', 'finding': 'fixture only', 'evidence': ['render.png'], 'value': 10, 'before': 6} for s in stations}}
        self.freeze()

    def freeze(self):
        target = self.base / 'plan.json'
        target.write_text(json.dumps(self.plan))
        self.volume['plan'] = {'path': target.name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}

    def errors(self, stage='final'):
        return checker.check(self.doc, self.base, stage, historical=True)

    def test_complete_plan(self):
        self.assertEqual(self.errors(), [])

    def test_no_anatomy_only_downgrade(self):
        self.doc['schema_version'] = 1
        self.assertTrue(checker.check(self.doc, self.base))

    def test_local_width_cannot_cancel_bad_depth(self):
        self.volume['results']['region-mid-depth']['value'] = 13
        self.assertTrue(any('outside' in e for e in self.errors()))

    def test_oblique_volume_neither_blocks_nor_supplies_required_depth(self):
        station = dict(self.plan['stations'][1], id='oblique', view='three_quarter')
        self.plan['stations'].append(station)
        self.freeze()
        self.assertEqual(self.errors(), [])
        self.volume['results']['oblique'] = dict(status='fail', value=99)
        self.assertEqual(self.errors(), [])
        self.plan['stations'].pop(1)
        self.freeze()
        self.assertTrue(any('width/depth coverage' in e for e in self.errors('analysis')))

    def test_assembly_height_cannot_cover_all_parts(self):
        self.plan['stations'].pop(0)
        self.freeze()
        self.assertTrue(any('coverage' in e for e in self.errors('analysis')))

    def test_single_assembly_level_not_a_mass_profile(self):
        self.plan['stations'].pop()
        self.freeze()
        self.assertTrue(any('multiple levels' in e for e in self.errors('analysis')))

    def test_hidden_depth_is_not_an_exact_measurement(self):
        station = self.plan['stations'][1]
        station.update(method='inferred', basis='no clear edge; constrained by cuff fit')
        del station['range']
        self.freeze()
        self.assertTrue(self.errors())
        del self.volume['results'][station['id']]['value']
        self.assertEqual(self.errors(), [])

    def test_stale_plan_or_assembly(self):
        (self.base / 'plan.json').write_text(json.dumps(self.plan, indent=2))
        self.volume['scene_sha256'] = 'older model'
        issues = self.errors()
        self.assertTrue(any('hash' in e for e in issues))
        self.assertTrue(any('wrong assembly' in e for e in issues))

    def test_visible_part_cannot_waive_both_axes(self):
        for station in self.plan['stations'][:2]:
            station['method'] = 'inferred'
            del station['range']
        self.freeze()
        self.assertTrue(any('fully hidden' in e for e in self.errors('analysis')))


if __name__ == '__main__':
    unittest.main()
