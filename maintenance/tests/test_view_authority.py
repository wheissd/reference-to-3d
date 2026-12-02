from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from view_authority import derive


def example():
    cameras = {
        'front': [[3,0,0,10],[0,0,-3,50]],
        'side': [[0,-5,0,20],[0,0,-5,100]],
        'check': [[2,-1,0,15],[0,0,-2,40]]}
    point = dict(id='p',label='p',kind='corner',correspondence='same_landmark',views={
        'front': dict(xy=[16,38],status='observed',u=2),
        'side': dict(xy=[5,81],status='observed',u=2),
        'check': dict(xy=[33,31],status='observed',u=2)})
    return dict(views={v:dict(matrix=m) for v,m in cameras.items()}, points=[point],
                lines=[],planes=[],form_review=dict(decisions=[]))


class AuthorityTest(unittest.TestCase):
    def run_case(self,graph):
        with TemporaryDirectory() as folder:
            return derive(graph,Path(folder),'front','side',{})['points'][0]

    def test_axes_and_independent_residual(self):
        g=example()
        p=self.run_case(g)
        self.assertEqual(p['xyz'],[2,3,4])
        self.assertEqual(p['views']['side']['residual'],1)
        self.assertEqual(p['views']['check']['projection'],[16,32])
        self.assertNotIn('xyz',g['points'][0])
        g['points'][0]['views']['check']['xy']=[0,0]
        self.assertEqual(self.run_case(g)['xyz'],p['xyz'])

    def test_unavailable_advisory_camera_does_not_move_working_target(self):
        graph = example()
        graph['points'][0]['views']['Q'] = dict(xy=[95,19], status='observed', u=1)
        for view in (None, {'orientation':'oblique'}, {'matrix':[[1,0,0,1],[0,0,1,0],[0,0,0,0]]}):
            if view is not None:
                graph['views']['Q'] = view
            target = self.run_case(graph)
            self.assertEqual(target['xyz'], [2,3,4])
            self.assertIn('projection_note', target['views']['Q'])

    def test_incompatible_registration(self):
        g=example()
        g['views']['side']['matrix'] = g['views']['front']['matrix']
        with self.assertRaises(ValueError):
            self.run_case(g)

    def test_manual_target_precedence(self):
        g=example()
        g['form_review']['decisions']=[dict(id='d',source='user',answer='custom',point_id='p',xyz_design=[1,2,3])]
        p=self.run_case(g)
        self.assertEqual((p['resolution'],p['xyz']),('user',[1,2,3]))

    def test_unknown_depth_and_compatible_estimate(self):
        g=example()
        del g['points'][0]['views']['side']
        self.assertIsNone(self.run_case(g)['xyz'])
        g['points'][0].update(xyz=[2,2.6,4],status='fit_only',fit_views=['front','check'])
        p=self.run_case(g)
        self.assertEqual(p['resolution'],'secondary_estimate')
        self.assertFalse(p['exact_placement'])
        self.assertEqual(p['xyz'],[2,2.6,4])

    def test_tangent_or_unmatched_point_cannot_become_control(self):
        g=example()
        g['points'][0]['kind']='view-local extent'
        self.assertIsNone(self.run_case(g)['xyz'])
        g['points'][0]['kind']='surface landmark'
        g['points'][0].pop('correspondence')
        self.assertIsNone(self.run_case(g)['xyz'])
