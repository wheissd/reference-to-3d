"""Small coordinate and record checks. No model or renderer is started."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'modeling'))
try:
    import numpy as np
except ImportError:
    np = None


def load_script(relative):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipIf(np is None, 'projection solver requires NumPy')
class Coordinates(unittest.TestCase):
    def test_advisory_rows_neither_displace_nor_reject_a_control(self):
        from fit_projection import fit_controls
        front = [[1, 0, 0, 0], [0, 0, 1, 0]]
        profile = [[0, 1, 0, 0], [0, 0, 1, 0]]
        cameras = dict(F=front, P=profile)
        observations = [dict(view=v, pixel=p, weights={0: 1}, exact=True)
                        for v,p in [('F',[4,9]), ('P',[7,9]), ('Q',[99,99])]]
        for exact in [True, False]:
            observations[-1]['exact'] = exact
            np.testing.assert_allclose(fit_controls([[0,0,0]],observations,cameras), [[4,7,9]])
            cameras['Q'] = front
        observations[1]['pixel'][1] = 11
        with self.assertRaisesRegex(ValueError, 'Inconsistent'):
            fit_controls([[0,0,0]],observations,cameras)

    def test_oblique_sections_keep_their_signed_residuals(self):
        from fit_projection import section_polygon
        pair = [(0,-2,2), (90,-3,3)]
        expected, _ = section_polygon(pair)
        shape, residuals = section_polygon([*pair,(-32,7,8)])
        np.testing.assert_allclose(shape,expected)
        self.assertLess(residuals[-1],0)
        shape, residuals = section_polygon([*pair,(-32,None,None)])
        np.testing.assert_allclose(shape, expected)
        self.assertTrue(np.isnan(residuals[-2:]).all())
        with self.assertRaisesRegex(ValueError, 'source section'):
            section_polygon([*pair,(180,7,8)])
        with self.assertRaisesRegex(ValueError, 'source section'):
            section_polygon([*pair,(-32,7,8)], view_ids=['F','P','back'])


class SourceReadback(unittest.TestCase):
    def test_oblique_errors_stay_visible_and_do_not_set_the_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            original = base / 'source.png'
            original.write_bytes(b'metadata fixture')
            record = dict(path=original.name, sha256=hashlib.sha256(original.read_bytes()).hexdigest())
            scene = SimpleNamespace(objects={v: SimpleNamespace(evaluated_get=lambda graph: object()) for v in 'FPQ'})
            images = SimpleNamespace(load=lambda *a, **kw: SimpleNamespace(size=(100,100)), remove=lambda x: None)
            bpy = SimpleNamespace(context=SimpleNamespace(scene=scene, evaluated_depsgraph_get=lambda:None), data=SimpleNamespace(images=images))
            with patch.dict(sys.modules, bpy=bpy, **{
                    'bpy_extras.object_utils': SimpleNamespace(world_to_camera_view=None),
                    'mathutils': SimpleNamespace(Vector=tuple)}):
                script = load_script('modeling/project-landmarks.py')
            data = dict(canvas=[100,100], images={v: record for v in 'FPQ'}, tests=[
                dict(id=v, kind='landmark', view=v, object='part', group='point', pixel=[0,0],
                     tolerance_px=1, evidence='frozen point') for v in 'FPQ'])
            row = dict(object='part', group='point', views={v: dict(pixel=[0,0], inside_frame=True) for v in 'FPQ'})
            result = dict(canvas=[100,100], points=[row], placement={'part': {}})
            job = dict(objects=[dict(name='part', placement={})], views=list('FPQ'))
            path = base/'source-tests.json'
            path.write_text(json.dumps(data))
            row['views']['Q']['pixel'] = [25,0]
            measured = script.check_source_tests(path, result, job)
            self.assertTrue(measured['pass'])
            self.assertEqual(measured['tests']['Q']['error_px'], 25)
            self.assertFalse(measured['tests']['Q']['pass'])
            job['views'].remove('Q')
            self.assertTrue(script.check_source_tests(path, result, job)['pass'])
            row['views']['P']['pixel'] = [2,0]
            self.assertFalse(script.check_source_tests(path, result, job)['pass'])


class FaceGate(unittest.TestCase):
    def test_missing_oblique_image_cannot_decide_a_governing_review(self):
        gate = load_script('maintenance/check-face-gate.py')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            def bind(name, text):
                (base / name).write_text(text)
                return dict(path=name, sha256=hashlib.sha256(text.encode()).hexdigest())
            scene = bind('scene', 'frozen scene')
            views = {v: bind(v, v) for v in gate.VIEWS}
            (base/'Q-left').unlink()
            doc = dict(phase='primary', scene=scene, rig=bind('rig', 'fixed lights'), views=views,
                       coordinator='lead', builders=['builder'], reviews=[],
                       coordinator_accepted=True, decision='front and profile passed')
            for i in range(5):
                regions = {name: dict(view=view, status=status, observation='source comparison')
                           for name, view, status in [('cheekbone','F-left','pass'), ('cheek','Q-left','advisory'),
                                                      ('jaw','P-right','pass')]}
                review = dict(reviewer=f'critic{i}', role=f'role{i}', scene_sha256=scene['sha256'],
                              regions=regions, verdict='pass')
                doc['reviews'].append(bind(str(i), json.dumps(review)))
            path = base/'gate.json'
            path.write_text(json.dumps(doc))
            notes = []
            self.assertEqual(gate.validate(path, notes=notes)[1], [])
            self.assertTrue(any('Q-left' in note for note in notes))
            for i in range(5):
                review = json.loads((base/str(i)).read_text())
                review['regions']['jaw']['view'] = 'Q-right'
                doc['reviews'][i] = bind(str(i), json.dumps(review))
            path.write_text(json.dumps(doc))
            self.assertTrue(any('cover front and profile' in e for e in gate.validate(path)[1]))
