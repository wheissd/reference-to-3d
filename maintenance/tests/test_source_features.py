"""Regressions for source marks that a global silhouette check cannot detect."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source_features import audit, line_bearing, part_digest, topology_digest, section_extents, visible_witness


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.front=[[1,0,0,0],[0,1,0,0]]
        self.graph=dict(scope='sample',views={
            'F':dict(sheet='front',matrix=self.front),
            'B':dict(sheet='rear',matrix=[[1,0,.25,0],[0,1,0,0]])},
            sources={'front':{'sha256':'f'},'rear':{'sha256':'b'}})
        self.part=dict(id='fold',component='skin',vertices=[[0,0,3],[10,0,3],[10,5,4],
                       [0,5,4],[0,-5,3],[10,-5,3]],faces=[[0,1,2,3],[1,0,4,5]],guides={'ridge':[0,1]})
        self.shell=dict(scope='sample',parts=[self.part])
        obs={'F':dict(role='fit',xy=[[0,0],[10,0]],tolerance_px=.25,interior={'upper':[[5,2]],'lower':[[5,-2]]}),
             'B':dict(role='check',xy=[[.75,0],[10.75,0]],tolerance_px=.25,interior={'upper':[[6,2]],'lower':[[6,-2]]})}
        self.feature=dict(id='ridge',kind='crease',parts=['fold'],sides=['upper','lower'],views=obs)
        self.inventory=dict(scope='sample',sheets={'F':'f','B':'b'},features=[self.feature])
        self.binding={'ridge':dict(guide='ridge',faces={'upper':[0],'lower':[1]})}

    def result(self):
        return audit(self.inventory,self.binding,self.graph,self.shell)['ridge']

    def test_real_shared_edge_passes_then_missing_binding_fails(self):
        self.assertTrue(self.result()['passed'])
        self.binding.clear()
        self.assertIn('omitted',self.result()['error'])

    def test_flat_faces_cannot_explain_a_turn(self):
        for v in self.part['vertices']:
            v[2]=3
        self.assertIn('lose the declared turn',self.result()['error'])

    def test_approved_layout_allows_shape_changes_but_rejects_same_count_rewiring(self):
        self.inventory['topology_locks']={'fold':topology_digest(self.part)}
        self.part['vertices'][3][2]+=.1
        self.assertTrue(self.result()['passed'])
        self.part['faces'][0][2:]=reversed(self.part['faces'][0][2:])
        with self.assertRaisesRegex(ValueError,'face layout changed'):
            self.result()

    def test_approved_layout_rejects_subdivision(self):
        self.inventory['topology_locks']={'fold':topology_digest(self.part)}
        a,b,c,d=self.part['faces'].pop(0)
        self.part['faces'].extend([[a,b,c],[a,c,d]])
        with self.assertRaisesRegex(ValueError,'face layout changed'):
            self.result()

    def test_same_length_different_bearing(self):
        trace=[[0,0],[8,6]]
        self.assertTrue(line_bearing(trace,trace,.25)['passed'])
        self.assertFalse(line_bearing(trace,[[0,6],[8,0]],.25)['passed'])

    def test_occluded_surface_cannot_supply_witness(self):
        self.part['vertices'].extend([[-1,-7,1],[15,-7,1],[15,7,1],[-1,7,1]])
        self.part['faces'].append([6,7,8,9])
        self.assertCountEqual(self.result()['views']['F']['outside'],['upper','lower','edge'])

    def test_visible_portion_must_follow_the_edge_in_order(self):
        self.binding['ridge']['visible_runs']={'B':[0,1,0,1]}
        self.assertIn('named guide',self.result()['error'])

    def test_same_view_must_withhold_a_new_source_span(self):
        obs=self.feature['views']
        obs['B']['role']='fit'
        self.assertIn('independent',self.result()['error'])
        held=deepcopy(obs['F'])
        held.update(role='check',fragment=True)
        obs['F']['held_out']=held
        self.assertIn('repeats',self.result()['error'])
        held['xy']=[[3,0],[6,0]]
        obs['F'].update(fragment=True,xy=[[0,0],[2,0]])
        self.assertTrue(self.result()['passed'])

    def test_front_profile_authority(self):
        # The trace runs laterally in this camera-fixture. A second non-collinear
        # camera sees the same line; the real sheet regression uses a true profile.
        self.graph['views']['P'] = self.graph['views'].pop('B')
        self.graph['views']['Q'] = dict(sheet='Q', matrix=self.front)
        self.graph['sources']['Q'] = {'sha256':'q'}
        self.inventory['sheets']['P'] = self.inventory['sheets'].pop('B')
        self.inventory['sheets']['Q'] = 'q'
        obs = self.feature['views']
        obs['P'] = obs.pop('B')
        obs['P']['role'] = 'fit'
        obs['Q'] = dict(obs['F'], role='check', xy=[[0,3],[10,3]])
        result = self.result()
        self.assertTrue(result['passed'])
        self.assertFalse(result['views']['Q']['passed'])
        self.assertEqual(result['views']['Q']['authority'], 'advisory')
        self.assertAlmostEqual(result['views']['Q']['distances']['trace_px'], 3)
        obs['Q']['xy'] = [[0,0]]
        self.assertTrue(self.result()['passed'])
        self.assertIn('note', self.result()['views']['Q'])
        del obs['Q']
        self.assertTrue(self.result()['passed'])
        del self.inventory['sheets']['Q']
        self.assertTrue(self.result()['passed'])
        self.inventory['sheets']['Q'] = 'q'
        obs['Q'] = dict(obs['F'],role='check')
        for anchor in ('F','P'):
            with self.subTest(anchor=anchor):
                good = obs.pop(anchor)
                self.assertIn(anchor, self.result()['error'])
                obs[anchor] = dict(good, xy=[[0,5],[10,5]])
                result = self.result()
                self.assertFalse(result['passed'])
                self.assertFalse(result['views'][anchor]['passed'])
                self.assertTrue(result['views']['Q']['passed'])
                obs[anchor] = good
        self.graph['views'].pop('Q')
        self.assertTrue(self.result()['passed'])
        self.assertIn('unavailable', self.result()['views']['Q']['note'])

    def test_scoped_single_view_study_records_depth_limit(self):
        self.graph['views'] = {'Q': self.graph['views']['F']}
        self.inventory['sheets'] = {'Q':'f'}
        self.feature['views'] = {'Q':self.feature['views']['F']}
        self.assertIn('depth limit', self.result()['error'])
        self.feature['depth_limit'] = 'local study, depth inferred'
        self.assertTrue(self.result()['passed'])

    def test_named_advisory_camera(self):
        from view_authority import is_advisory_view
        for label in ('Q','3/4','three-quarter','three_quarters','oblique', 'Q_L'):
            self.assertTrue(is_advisory_view(label))
        self.assertTrue(is_advisory_view('crop07', {'orientation':'three-quarter'}))
        for label in ('F','P','rear','profile'):
            self.assertFalse(is_advisory_view(label, {'sheet':'Q'}))

    def test_section_measures_the_physical_shell(self):
        extent=section_extents(self.part,{'cut_normal':[0,1,0]},[[2,0,3],[5,0,3]])
        self.assertEqual(extent,[[0,0,3],[10,0,3]])

    def test_retained_geometry_detects_an_offset(self):
        self.inventory['features']=[dict(id='ridge',parts=['fold'],kind='retained',decision='Approved sample',
                                        approved={'fold':part_digest(self.part)})]
        self.assertTrue(self.result()['passed'])
        self.part['vertices'][0][0]=.1
        self.assertIn('changed',self.result()['error'])

    def test_perspective_witness_with_occluder_and_hole(self):
        camera=self.front+[[0,0,1,0]]
        lower=dict(id='inside',vertices=[[-4,-4,2],[4,-4,2],[4,4,2],[-4,4,2]],faces=[[0,1,2,3]])
        cover=dict(id='cover',vertices=[[-4,-4,1],[4,-4,1],[4,-1,1],[-1,-1,1],[-1,4,1],[-4,4,1]],
                   faces=[[0,1,2,3,4,5]])
        self.assertTrue(visible_witness([lower,cover],camera,[0,0],'inside',[0],0))
        self.assertFalse(visible_witness([lower,cover],camera,[-1.5,0],'inside',[0],0))

class WholeHandVolumeTests(unittest.TestCase):
    """Closed faceted sections distinguish a digit volume from a collection of planar marks."""

    def setUp(self):
        from source_features import inspect_hand_volumes
        self.check = inspect_hand_volumes
        self.make_hand(['thumb','index','middle','ring','little'])

    def make_hand(self, names):
        self.part = {'id':'hand_R', 'vertices':[], 'faces':[]}
        self.shell = {'parts':[self.part]}
        verts, faces = self.part['vertices'], self.part['faces']
        xs = [2*i-1 for i in range(len(names)+1)]
        outline = [(x,-1.2) for x in xs] + [(x,1.2) for x in reversed(xs)]
        cuff = []
        for z in (0,1,2):
            cuff.append(list(range(len(verts),len(verts)+len(outline))))
            verts.extend([[x,y,z] for x,y in outline])
        faces.append(cuff[0][::-1])
        for lo,hi in zip(cuff,cuff[1:]):
            for j in range(len(lo)):
                faces.append([lo[j-1],lo[j],hi[j],hi[j-1]])
        self.digits = {}
        self.seats = {}
        self.part['tip_rims'] = {}
        top = cuff[-1]
        for i,name in enumerate(names):
            x = 2*i
            steps = [2,3,4] if name=='thumb' else [2,3,4,5]
            loops = self.tube(x,steps+[steps[-1]+.35],.65)
            root, cap = loops[0], loops[-1]
            faces.remove(root[::-1])
            cell = [top[i],top[i+1],top[-2-i],top[-1-i]]
            seat = [[u,cell[(j+1)%4],root[(2*j+2)%8],root[2*j+1],root[2*j]]
                    for j,u in enumerate(cell)]
            faces.extend(seat)
            self.seats[name] = seat
            for v in cap:
                verts[v][0] = x + .65*(verts[v][0]-x)
                verts[v][1] *= .65
            self.digits[name] = loops[:-1]
            self.part['tip_rims'][name] = cap
        self.part['hand_sections'] = {'wrist':cuff[0],'palm':cuff[1],'digits':self.digits}

    def tube(self, x, zs, width):
        shape = [(-1,-.45),(-.63,-.8),(.65,-.8),(1,-.42),
                 (1,.43),(.65,.75),(-.66,.75),(-1,.4)]
        points, faces = self.part['vertices'], self.part['faces']
        rings = []
        for z in zs:
            ring = list(range(len(points), len(points)+len(shape)))
            points.extend([[x+width*u,v,z] for u,v in shape])
            if rings:
                before = rings[-1]
                faces.extend([[a,b,ring[(i+1)%len(ring)],ring[i]]
                              for i,(a,b) in enumerate(zip(before,before[1:]+before[:1]))])
            rings.append(ring)
        faces.extend([rings[0][::-1], rings[-1]])
        return rings

    def test_complete_volumes_and_different_documented_anatomy(self):
        self.check(self.shell)
        del self.digits['little']
        with self.assertRaisesRegex(ValueError, 'digit inventory'):
            self.check(self.shell)
        self.make_hand(['thumb','index','middle','ring'])
        plan={'thumb':2,'index':3,'middle':3,'ring':3}
        self.check(self.shell, {'hand_designs':{'hand_R':{'phalanges':plan,'evidence':'Source depicts four digits.'}}})

    def test_missing_hand_mark_or_terminal_section(self):
        self.digits['index'].pop()
        with self.assertRaisesRegex(ValueError, 'distal pad'):
            self.check(self.shell)
        self.part.pop('hand_sections')
        with self.assertRaisesRegex(ValueError, 'local study'):
            self.check(self.shell)
        self.part['id']='waist_pouch'
        self.check(self.shell)

    def test_flat_finger_fails_despite_complete_inventory(self):
        for ring in self.digits['middle']:
            for i in ring:
                self.part['vertices'][i][1] *= .005
        with self.assertRaisesRegex(ValueError, 'collapses in depth'):
            self.check(self.shell)

    def test_square_bar_with_extra_collinear_vertices_fails(self):
        square = [(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]
        for ring in self.digits['index']:
            for i,(x,y) in zip(ring,square):
                self.part['vertices'][i][:2] = [x,y]
        with self.assertRaisesRegex(ValueError, 'rounded faceted'):
            self.check(self.shell)

    def test_untapered_fingertip_with_full_width_cap_fails(self):
        for i in self.part['tip_rims']['thumb']:
            vertex = self.part['vertices'][i]
            vertex[0] /= .65
            vertex[1] /= .65
        with self.assertRaisesRegex(ValueError, 'terminal turn'):
            self.check(self.shell)

    def test_tip_opening_cannot_be_accepted_as_a_turn(self):
        self.part['faces'].remove(self.part['tip_rims']['little'])
        with self.assertRaisesRegex(ValueError, 'open surface edge'):
            self.check(self.shell)

    def test_another_fingers_tip_cannot_close_the_pad(self):
        self.part['tip_rims']['index'] = self.part['tip_rims']['ring']
        with self.assertRaisesRegex(ValueError, 'own (pad|distal branch)'):
            self.check(self.shell)

    def test_disconnected_closed_slices_fail(self):
        replacement = self.tube(4,[3,4],.65)
        self.digits['ring'][-1] = replacement[-1]
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            self.check(self.shell)

    def test_intact_closed_finger_detached_from_palm_fails(self):
        # Remove the wrist-facing joint, then separately cap both bodies.
        # Their outlines can coincide exactly while sharing no skin edges.
        faces = self.part['faces']
        seat = self.seats['index']
        for polygon in seat:
            faces.remove(polygon)
        faces.append([polygon[0] for polygon in seat])
        faces.append(self.digits['index'][0][::-1])
        with self.assertRaisesRegex(ValueError, 'index: digit is detached'):
            self.check(self.shell)

    def test_flat_marks_spread_across_palm_fail(self):
        for ring in self.digits['index']:
            for i in ring:
                xyz = self.part['vertices'][i]
                xyz[0] += 2 * xyz[2]
                xyz[2] = 0
        with self.assertRaisesRegex(ValueError, 'progress'):
            self.check(self.shell)


if __name__=='__main__':
    unittest.main()
