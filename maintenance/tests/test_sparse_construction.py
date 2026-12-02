import importlib.util
from pathlib import Path
import unittest

modeling = Path(__file__).resolve().parents[2] / 'modeling'
spec = importlib.util.spec_from_file_location('shape_compiler', modeling / 'compile-shape.py')
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)


def fixture():
    doc = dict(schema='shape-patches-v1', object='facets', curves={}, controls={}, patches=[])
    for k, x in [('a',0), ('b',1), ('c',4)]:
        for i, (dx,y) in enumerate([(0,0),(1,0),(1,1),(0,1)]):
            doc['controls'][k+str(i)] = dict(xyz=[x+dx,y,0], role='corner', evidence='fixture')
        for name,a,b in [('lo',0,1),('hi',3,2),('left',0,3),('right',1,2)]:
            doc['curves'][k+name] = [k+str(a),k+str(b)]
        doc['patches'].append(dict(id=k,surface='plane',diagonal='ac',bottom=k+'lo',top=k+'hi',left=k+'left',right=k+'right'))
    doc['controls']['split']=dict(xyz=[1,.5,0],role='shared edge',evidence='fixture')
    doc['curves']['aright']=['a1','split','a2']
    doc['patches'][1]['left']='aright'
    return doc


class SamplingTests(unittest.TestCase):
    def test_detail_stays_on_connected_axis(self):
        doc=fixture()
        legacy,old=compiler.compile_spec(doc)
        doc['sampling']='source_corners'
        mesh,current=compiler.compile_spec(doc)
        for patch,count in [('a',6),('b',6),('c',4)]:
            self.assertEqual(len(mesh['groups']['patch:'+patch]),count)
        shared=set(mesh['groups']['patch:a']) & set(mesh['groups']['patch:b'])
        self.assertEqual(shared,set(mesh['groups']['curve:aright']))
        self.assertEqual(current['triangles'],10)
        self.assertLess(current['triangles'],old['triangles'])
        self.assertEqual(old['resolution'],3)

    def test_continuous_bowed_surface_keeps_interior_support(self):
        doc=fixture()
        doc['sampling']='source_corners'
        doc['patches'][-1].update(surface='turn',interior_offset=[0,0,.2])
        mesh,_=compiler.compile_spec(doc)
        self.assertIn((4.5,.5,.2),mesh['vertices'])


class PrimaryDrawingTests(unittest.TestCase):
    def setUp(self):
        import sys
        maintenance = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(maintenance))
        self.addCleanup(sys.path.remove, str(maintenance))
        spec = importlib.util.spec_from_file_location('guide_check', maintenance / 'check-construction-graph.py')
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        self.inspect_coarse = checker.inspect_coarse_shell
        self.check = checker.primary_guide_issues
        xyz = [[0,0,0], [10,0,0], [0,10,0]]
        self.graph = {
            "scope":"plate","frame":"local","components":["plate"],
            "views":{"F":{"matrix":[[1,0,0,0],[0,1,0,0]]}},
            "points":[dict(id=k,xyz=v,kind="corner",depth_basis="Plate on measured plane z=0",
                           views={"F":dict(xy=v[:2],u=.5)}) for k,v in zip("abc",xyz)],
            "lines":[dict(id="rim",component="plate",kind="ridge",ends=["a","b"],
                          views={"F":[[0,0],[5,0],[10,0]]})],
            "planes":[dict(id="front",component="plate",anchors=["a","b","c"],lines=["rim"])]}

    def test_single_straight_run_needs_no_shell(self):
        self.assertEqual(self.check(self.graph), [])

    def test_extra_collinear_control_requires_construction_reason(self):
        self.graph["views"]["P"]=self.graph["views"]["F"]
        self.graph["points"].append(dict(id="extra",kind="corner",xyz=[5,0,0],
                                        views={v:dict(xy=[5,0],u=.5) for v in ["P","F"]}))
        self.graph["lines"][0]["ordered_controls"]=["a","extra","b"]
        self.assertIn("redundant controls", " ".join(self.check(self.graph)))

    def test_straight_endpoints_cannot_hide_bent_trace(self):
        self.graph["lines"][0]["views"]["F"][1]=[5,3]
        self.assertIn("departs from", " ".join(self.check(self.graph)))

    def test_plane_cannot_face_the_wrong_direction(self):
        self.graph["planes"][0]["normal_unit"]=[0,1,0]
        self.assertIn("does not contain", " ".join(self.check(self.graph)))

    def test_missing_equipment_is_detected(self):
        self.graph["components"].append("backpack")
        self.assertIn("inventory", " ".join(self.check(self.graph)))

    def test_coarse_exterior_and_missing_face(self):
        tetra = {"id":"bulk","component":"plate","basis":"source views","vertices":[[0,0,0],[10,0,0],[0,10,0],[0,0,1]],
                 "faces":[[0,2,1],[0,1,3],[1,2,3],[2,0,3]],"guides":{"rim":[0,1]}}
        shell = {"schema":"coarse-shell-v1","scope":"plate","frame":"local","components":["plate"],"parts":[tetra]}
        self.graph["shell_bindings"]={"rim":{"part":"bulk","guide":"rim"},"front":{"part":"bulk","faces":[0]}}
        self.inspect_coarse(shell,self.graph)
        self.graph["shell_bindings"]["front"]["faces"]=[1]
        with self.assertRaisesRegex(ValueError,"plane"): self.inspect_coarse(shell,self.graph)
        self.graph["shell_bindings"]["front"]["faces"]=[0]
        tetra["vertices"][1][0]=9
        with self.assertRaisesRegex(ValueError,"moved"): self.inspect_coarse(shell,self.graph)
        tetra["vertices"][1][0]=10
        tetra["faces"].pop()
        with self.assertRaisesRegex(ValueError,"hole"): self.inspect_coarse(shell,self.graph)

    def test_bilateral_release_rejects_drift_and_opposite_diagonal(self):
        from copy import deepcopy
        right = dict(id="right",component="pair",basis="neutral drawing",guides={},
                     vertices=[[1,0,0],[2,0,0],[2,1,0],[1,1,0],[1.5,.5,1]],
                     faces=[[0,2,1],[0,3,2],[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        left=deepcopy(right)
        left.update(id="left",vertices=[[-x,y,z] for x,y,z in right["vertices"]],
                    faces=[f[::-1] for f in right["faces"]])
        gear=deepcopy(right)
        gear["id"]="one-sided"
        shell=dict(schema="coarse-shell-v1",scope="pair",frame="neutral",components=["pair"],
                   parts=[left,right,gear],mirror_plane=dict(normal=[1,0,0],offset=0,
                   pairs=[["right","left"]],exempt=["one-sided"]))
        self.inspect_coarse(shell)
        left["vertices"][4][1]+=.03
        with self.assertRaisesRegex(ValueError,"mirrored vertex"):self.inspect_coarse(shell)
        left["vertices"][4][1]-=.03
        left["faces"][:2]=[[0,1,3],[1,2,3]]
        with self.assertRaisesRegex(ValueError,"face connections"):self.inspect_coarse(shell)


class ViewReleaseTests(unittest.TestCase):
    """Exercise the real CLI on a compact tetrahedron and a formal first-hit receipt."""
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.cli = Path(__file__).resolve().parents[1] / 'check-construction-graph.py'
        self.sources = {v: dict(self.save(v, v), size=[20, 20]) for v in ('F', 'P')}
        self.stage = dict(scope='plate', status='review', open_defects=['Q:unregistered'],
                          fit_ids=[], checks=[dict(id=v, views=[v], error=0, tolerance=1) for v in self.sources],
                          views={v:dict(original=rec, working=rec, action='identity', provenance='fixture')
                                 for v, rec in self.sources.items()})
        self.stage['views']['Q'] = {}
        self.stage['checks'].append(dict(id='comparison', views=['F','Q'], error=50, tolerance=1))
        self.views = {v:dict(sheet=v, crop_xyxy=[0,0,20,20],
                             matrix=[[1,0,0,0] if v=='F' else [0,0,1,0], [0,1,0,0]])
                      for v in self.sources}
        self.views['Q'] = dict(sheet='missing')
        xyz = [[1,1,1], [5,1,5], [1,5,1]]
        self.part = dict(id='bulk', component='plate', basis='source views', vertices=xyz+[[1,1,5]],
                         faces=[[0,2,1],[0,1,3],[1,2,3],[2,0,3]], guides={'rim':[0,1]})
        shell = dict(schema='coarse-shell-v1', scope='plate', frame='local', components=['plate'], parts=[self.part])
        points = [dict(id=k, label=k, xyz=coord, kind='corner', side='center', space='local', constraint='measured',
                       views={v:dict(xy=coord[:2], u=.25, status='observed') for v in ('F','P')})
                  for k, coord in zip('abc', xyz)]
        self.graph = dict(schema='primary-guides-v1', scope='plate', frame='local', components=['plate'],
                          sources=self.sources, views=self.views, reference_validation=self.save('stage',self.stage),
                          coarse_shell=self.save('shell',shell), points=points,
                          form_review=dict(status='clear', symmetry_status='inapplicable', symmetry_evidence='local sample',
                                           decisions=[dict(id='pending-Q',affected_views=['Q'])]),
                          lines=[dict(id='rim',label='rim',kind='ridge',component='plate',ends=['a','b'],
                                      confidence='measured', constraint='edge',
                                      views={'F':[[1,1],[5,1]],'P':[[1,1],[5,1]],'Q':[[9,9],[18,18]]})],
                          planes=[dict(id='plane',label='plane',component='plate',turn='flat',build='patch',test='projection',
                                       confidence='measured',anchors=['a','b','c'],lines=['rim'],adjacent=[],
                                       views={'F':[[1,1],[5,1],[1,5]]})],
                          shell_bindings=dict(rim=dict(part='bulk',guide='rim'),plane=dict(part='bulk',faces=[0])))
        self.graph['points'][0]['views']['Q'] = dict(xy=[19,19],status='observed',u=.25)
        # Tag the frozen edge to exercise actual source projection and advisory reporting on release.
        self.graph['feature_bindings'] = {'rim':dict(guide='rim')}
        inventory = dict(scope='plate', sheets={v:r['sha256'] for v,r in self.sources.items()},
                         features=[dict(id='rim',kind='edge',parts=['bulk'],
                                        views={v:dict(role='fit', fragment=True, tolerance_px=.25, xy=[[2,1],[4,1]])
                                               for v in ('F','P')})])
        self.graph['source_features'] = self.save('features',inventory)

    def save(self, name, obj):
        import hashlib
        import json
        data = json.dumps(obj).encode()
        (self.base/name).write_bytes(data)
        return dict(path=name, sha256=hashlib.sha256(data).hexdigest())

    def run_cli(self, *args, failure=None):
        import subprocess
        import sys
        proc = subprocess.run([sys.executable, '-B', str(self.cli), *args], cwd=self.base,
                              capture_output=True, text=True)
        if failure:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn(failure, proc.stderr)
        else:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc

    def test_stage0_optional_check_cannot_replace_or_override_profile(self):
        self.run_cli('stage','--for-analysis')
        self.stage['checks'][1]['error'] = 2
        self.save('stage',self.stage)
        self.run_cli('stage','--for-analysis',failure='failed stage-0 check: P')
        self.stage['checks'][1]['views'] = ['P','Q']
        self.save('stage',self.stage)
        self.run_cli('stage','--for-analysis',failure='lacks checks')

    def test_compact_release_ignores_only_oblique_observations(self):
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides')
        for flag in ['--for-analysis-completion','--for-modeling']:
            self.assertIn('Advisory rim/Q', self.run_cli('graph',flag).stderr)
        self.graph['lines'][0]['views']['P'].insert(1,[3,6])
        self.graph['lines'][0]['resolved_differences'] = {'P':'trust the oblique angle'}
        self.save('graph',self.graph)
        self.run_cli('graph','--for-modeling',failure='rim/P: spatial line departs')
        self.graph['lines'][0]['views']['P'].pop(1)
        self.graph['views'].pop('P')
        self.save('graph', self.graph)
        self.run_cli('graph','--for-modeling',failure='undeclared view')

    def test_registered_profile_must_have_native_marks_and_single_view_remains_scoped(self):
        for row in self.graph['points']:
            row['views'].pop('P')
            row['depth_basis']='Single-view estimate of thickness'
        self.graph['lines'][0]['views'].pop('P')
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides',failure='plate/P: no located governing observation')
        self.graph['views'].pop('P')
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides',failure='missing governing drawing')
        self.stage['views'] = {'F':self.stage['views']['F']}
        self.stage['checks'] = self.stage['checks'][:1]
        self.stage['turnaround'] = self.sources['F']
        self.save('stage',self.stage)
        self.run_cli('stage','--for-analysis',failure='both governing drawings')
        self.stage.pop('turnaround')
        self.graph['reference_validation'] = self.save('stage',self.stage)
        self.graph['views'].pop('Q')
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides')
        self.graph['points'][0].pop('depth_basis')
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides',failure='chosen hidden depth')

    def test_form_review_only_waives_identified_oblique_findings(self):
        self.graph['form_review'].update(status='review',open_issues=[dict(view='Q',kind='registration')])
        self.save('graph',self.graph)
        self.run_cli('graph','--for-guides')
        for finding in ('unconfirmed wrist attachment', 'Q:mesh hole', dict(view='Q',kind='topology'),
                        dict(views=['F','Q'],kind='projection'), dict(view='P',views=['Q'],kind='registration')):
            with self.subTest(finding=finding):
                self.graph['form_review']['open_issues'] = [finding]
                self.save('graph',self.graph)
                self.run_cli('graph','--for-guides',failure='Form clarification is open')

    def formal_packet(self, failing_view=None, broken_face=False):
        g=self.graph
        g.pop('schema',None)
        atlas = [dict(id=v+'-patch', view=v, pixels=1) for v in ('F','P','Q')]
        self.save('atlas',dict(regions=atlas))
        g['planes'][0]['atlas'] = ['F-patch','P-patch']
        g['zones'] = [dict(id=v+'-patch', planes=['plane']) for v in ('F','P')]
        g['visible_surface_audit'] = dict(views={v:dict(foreground=1,named=1,gap=0,region_count=1,
                                                        mask_sha256='fixture',id_map_sha256='fixture',named_mask_sha256='fixture')
                                                  for v in ('F','P')})
        graph_sha = self.save('graph',g)['sha256']
        header = dict(scope='full',graph_sha256=graph_sha)
        expected = {r['id']:dict(owner='plate',view=r['view'],source_pixels=1) for r in atlas}
        criteria = self.save('criteria', 'frozen threshold')
        inventory = self.save('inventory', dict(**header,regions=expected,criteria_file=criteria['sha256'],
                                                 minimum_correct_visible_fraction=1))
        regions = {k:dict(owner='plate') for k in expected if k != 'Q-patch'}
        parts = [dict(vertices=self.part['vertices'], faces=[[0,0,2] if broken_face else [0,1,2]],owners=['plate'])]
        markup = self.save('markup',dict(**header,surfaces={'plate':dict(construction='triangle')},parts=parts,regions=regions))
        zones = {k:dict(**spec, status='failed' if spec['view']==failing_view else 'passed',
                        samples_within=1, exact=1) for k,spec in expected.items()}
        measured = self.save('measurements',dict(**header, markup_sha256=markup['sha256'],
                                                 inventory_sha256=inventory['sha256'],criteria=criteria,zones=zones,
                                                 blocking=['Q-patch','Q:excess:plate'],source_conflicts={}))
        overlays = {v:dict(**self.save('overlay'+v,'projection'), source_sha256=self.sources[v]['sha256'],
                           markup_sha256=markup['sha256']) for v in ('F','P')}
        self.save('shell-review.json',dict(**header, schema='surface-markup-review-v2',status='review',
                                           open_issues=['Q-patch'],markup=markup,inventory=inventory,
                                           measurements=measured, overlays=overlays))

    def test_formal_release_keeps_strict_silhouettes_and_physical_faces(self):
        args = ['graph','--atlas','atlas','--for-modeling']
        self.formal_packet(failing_view='Q')
        self.run_cli(*args)
        self.formal_packet(failing_view='P')
        self.run_cli(*args,failure='Unresolved spatial surface: P-patch')
        self.formal_packet(broken_face=True)
        self.run_cli(*args,failure='Invalid surface boundary indices')
