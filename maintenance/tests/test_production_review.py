"""Synthetic metadata controls. Real reference/render comparisons are a separate artistic test."""
import copy
import hashlib
import json
import unittest
import test_check_evidence as fixtures
from production_review import trace_errors


class ProductionTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.SourceVolumeTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.base, self.doc = fixture.base, fixture.doc
        self.doc['schema_version'] = 3
        self.scene = self.doc['volume_review']['scene_sha256']
        self.spec = dict(levels=[10, 12, 14], reference=[-2, 1, 5], tolerance=2, units='px',
                         view='front', basis='registered outer edge', kind='contour', source_id='source', boundary_role='skin edge')
        self.rr = self.doc['production_review'] = dict(scene_sha256=self.scene, decisions={}, issues=[])
        self.plan = dict(sources={'source': self.scene}, target={'profile':'static_game', 'engine':'fixture',
                         'platform':'test', 'use':'static object', 'budgets':{'triangles':100}, 'budgets_basis':'fixture only'},
                         inventory={'reader':'independent', 'source_sheet':self.bind('source.png'),
                                    'parts':{'region':['visible edge'],'whole_assembly':['stance']}}, regions={})
        self.plan['registered_views']={'front':dict(source_id='source',image=self.bind('source.png'),registration='fixed texture fixture')}
        self.rr['source_panels']={'front':self.bind('source.png')}
        for rid in ('local', 'whole'):
            cid, feature = ('region','visible edge') if rid == 'local' else ('whole_assembly','stance')
            self.doc['anatomy_review']['regions'][0 if rid=='local' else 1]['component_ids'] = [cid]
            self.plan['regions'][rid] = dict(features={cid:[feature]}, relation='edge/contact', repair_owner='modeler',
                test='same registration and oblique', occluded_by_gear=True, source_view='F', diagnostic_view='P',
                traces={'edge':copy.deepcopy(self.spec)})
            modes = ('comparison', 'other_angle', 'uncovered')
            self.rr['decisions'][rid] = dict(status='pass', reviewer='reviewer', finding='fixture',
                scene_sha256=self.scene, values={'edge':[-3, 2, 5]}, images={m:self.bind(m+'.png',m) for m in modes})
            self.rr['decisions'][rid]['feature_decisions'] = {cid:{feature:dict(status='pass',finding='fixture',image=self.bind('comparison.png'))}}
            self.rr['decisions'][rid]['trace_ownership'] = {'edge':{'role':'skin edge','geometry':'body mesh', 'image':self.bind('comparison.png')}}
        export = self.bind('asset.gltf', json.dumps({'nodes':[{'mesh':0}]}))
        self.run = dict(engine='fixture',platform='test',engine_version='1',export_sha256=export['sha256'],
            scene_sha256=self.scene, screenshot=self.bind('comparison.png'), metrics={'triangles':90},
            checks={k:{'status':'pass','observation':'fixture'} for k in
                ('instantiate','scale_axes_pivot','shading_textures','dependencies','mesh_integrity','view_at_game_scale')})
        self.rr['delivery'] = {'export':export,'mesh_bindings':{'region':['0']}}

        self.panel_reports = []
        for role in ('face','joins','style','fit','delivery'):
            report = dict(reviewer='critic-'+role,role=role,scene_sha256=self.scene,verdict='pass',
                          observation='fixture review',evidence=['comparison.png'],findings=[])
            self.panel_reports.append(self.bind(role+'.json',json.dumps(report)))
        self.panel = dict(scene=self.doc['components'][0]['candidate'], change='fixture release',
                          builders=['modeler'],views=[self.bind('comparison.png')],reports=self.panel_reports,dispositions={})

    def bind(self, name, contents=None):
        path = self.base/name
        if contents is not None:
            path.write_text(contents)
        return {'path':name, 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

    def errors(self, stage='production', historical=False):
        self.doc['iteration_history'] = self.bind('history.json',json.dumps({'rounds':[self.panel]}))
        self.rr['plan'] = self.bind('relations.json',json.dumps(self.plan))
        self.rr['delivery']['runtime_record'] = self.bind('runtime.json',json.dumps(self.run))
        return fixtures.checker.check(self.doc,self.base,stage,historical)

    def test_dependent_release_requires_matching_proof_and_passing_panel(self):
        from panel_review import stage_errors
        history = self.base/'history.json'
        history.write_text(json.dumps({'rounds':[self.panel]}))
        draft = dict(stage='analysis',route='visual_review',placement={'Part':{'pass':True}},
                     source_fit={'pass':True,'sha256':'observations'},placement_manifest_sha256='plan')
        proof = self.base/'proof.json'
        proof.write_text(json.dumps(draft))
        final = dict(draft,stage='execution',scene_sha256=self.scene,
                     analysis_proof_sha256=hashlib.sha256(proof.read_bytes()).hexdigest())
        readback = self.base/'readback.json'
        readback.write_text(json.dumps(final))
        self.assertEqual(stage_errors(history,readback,proof),[])
        readback.write_text(json.dumps(dict(final,stage='analysis')))
        self.assertTrue(stage_errors(history,readback,proof))
        readback.write_text(json.dumps(dict(final,scene_sha256='other scene')))
        self.assertTrue(stage_errors(history,readback,proof))
        readback.write_text(json.dumps(dict(final,placement_manifest_sha256='other plan')))
        self.assertTrue(stage_errors(history,readback,proof))
        readback.write_text(json.dumps(final))
        critic=self.panel_reports[0]
        record=json.loads((self.base/critic['path']).read_text())
        record.update(verdict='revise',findings=[dict(id='shape',severity='blocker',region='part',
                      observation='fold is flat',fix='rebuild section',retest='side view')])
        self.panel_reports[0]=self.bind(critic['path'],json.dumps(record))
        history.write_text(json.dumps({'rounds':[self.panel]}))
        self.assertTrue(any('unresolved verdict' in e for e in stage_errors(history,readback,proof)))

    def test_static_and_gray_records(self):
        for stage in ('analysis','gray','final','production'):
            self.assertEqual(self.errors(stage), [])

    def test_panel_omission_duplicate_and_stale_binder(self):
        self.panel_reports.pop()
        self.assertTrue(any('five distinct' in e for e in self.errors()))
        self.panel_reports.append(self.panel_reports[0])
        self.assertTrue(any('repeated reviewer' in e for e in self.errors()))
        (self.base/'face.json').write_text('{}')
        self.assertTrue(any('stale file' in e for e in self.errors()))

    def test_oblique_profile_is_optional_even_with_a_frozen_reference(self):
        self.plan['registered_views']['crop'] = dict(self.plan['registered_views']['front'], orientation='three-quarter')
        self.plan['regions']['local']['traces']['comparison'] = dict(self.spec, view='crop')
        self.assertEqual(self.errors(), [])
        decision = self.rr['decisions']['local']
        decision['values']['comparison'] = [80, 90, 100]
        self.assertEqual(self.errors(), [])
        decision['values']['edge'] = [80, 90, 100]
        self.assertTrue(any('tolerance' in e for e in self.errors()))

    def test_panel_keeps_advisory_observation_without_a_repair_order(self):
        f = self.panel_reports[0]
        report = json.loads((self.base/f['path']).read_text())
        finding = dict(id='source', severity='advisory', region='chin', view='Q', observation='contour falls outside Q')
        report['findings'] = [finding]
        self.panel_reports[0] = self.bind(f['path'],json.dumps(report))
        self.assertEqual(self.errors(), [])
        finding['severity'] = 'blocker'
        self.panel_reports[0] = self.bind(f['path'],json.dumps(report))
        self.assertTrue(any('mandatory defect' in e for e in self.errors()))

    def test_review_with_untracked_blocker(self):
        f = self.panel_reports[0]
        report = json.loads((self.base/f['path']).read_text())
        report.update(verdict='revise',findings=[dict(id='eyes', severity='blocker',region='head',
                      observation='closed',fix='open lids',retest='clay Q')])
        self.panel_reports[0]=self.bind(f['path'],json.dumps(report))
        errors=self.errors()
        self.assertTrue(any('unresolved verdict' in e for e in errors))
        self.assertTrue(any('missing or extra finding' in e for e in errors))

    def test_later_round_must_retest_each_fixed_issue(self):
        from panel_review import check_panel
        first=copy.deepcopy(self.panel)
        old=self.bind('previous.blend','prior shell')
        first['scene']=old
        first['reports']=[]
        for f in self.panel['reports']:
            report=json.loads((self.base/f['path']).read_text())
            report['scene_sha256']=old['sha256']
            report['reviewer']='prior-'+report['reviewer']
            if report['role']=='face':
                report.update(verdict='revise',findings=[dict(id='eye',severity='blocker',region='eye',
                              observation='sealed',fix='rebuild lids',retest='gray in profile')])
            first['reports'].append(self.bind('prior-'+f['path'],json.dumps(report)))
        key='prior-critic-face/eye'
        first['dispositions'][key]=dict(group='orbital aperture',owner='modeler',action='rebuild lids',retest='gray in profile',
            status='fixed',tested_sha256=self.scene,proof=self.bind('comparison.png'),verified_by='critic-face')
        self.panel['parent_sha256']=old['sha256']
        self.panel['likeness_anchor_sha256']=old['sha256']
        first['views'].append(self.bind('earlier-view.png','earlier comparison'))
        for index, binding in enumerate(self.panel['reports']):
            report=json.loads((self.base/binding['path']).read_text())
            if report['role'] not in ('face','style'):continue
            report['evidence'].append('earlier-view.png')
            report['whole_form']={'anchor_sha256':old['sha256'],'anchor_view':'earlier-view.png',
                                 'current_view':'comparison.png','result':'preserved',
                                 'keep':'original cranial profile','observation':'same head silhouette in profile'}
            self.panel['reports'][index]=self.bind(binding['path'],json.dumps(report))
        def panel_errors():
            self.doc['iteration_history']=self.bind('history.json',json.dumps({'rounds':[first,self.panel]}))
            return check_panel(self.doc,self.base)
        self.assertTrue(any('signed-off retest' in e for e in panel_errors()))
        f=self.panel['reports'][0]
        report=json.loads((self.base/f['path']).read_text())
        report['rechecked']=[key]
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        self.assertEqual(panel_errors(),[])
        first['dispositions'][key]['proof']=self.bind('unseen.png','another view')
        self.assertTrue(any('signed-off retest' in e for e in panel_errors()))
        extra=self.bind('alternative.png','another inspected angle')
        self.panel['views'].append(extra)
        report['evidence'].append(extra['path'])
        report['recheck_images']={key:extra['path']}
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        first['dispositions'][key]['proof']=self.bind('comparison.png')
        self.assertTrue(any('signed-off retest' in e for e in panel_errors()))
        report['recheck_images'][key]='comparison.png'
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        self.assertEqual(panel_errors(),[])
        report['whole_form']['result']='regressed'
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        self.assertTrue(any('whole-form outcome' in e for e in panel_errors()))
        report['whole_form']['result']='preserved'
        report['whole_form']['anchor_view']='comparison.png'
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        self.assertTrue(any('distinct signed' in e for e in panel_errors()))
        report['whole_form']['anchor_view']='earlier-view.png'
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        first['builders'].append('critic-face')
        self.assertTrue(any('self-review' in e for e in panel_errors()))
        first['builders'].remove('critic-face')
        report['reviewer']='prior-critic-face'
        self.panel['reports'][0]=self.bind(f['path'],json.dumps(report))
        self.assertTrue(any('repeated reviewer' in e for e in panel_errors()))

    def test_unplanned_or_unbound_part(self):
        del self.plan['regions']['local']
        del self.plan['inventory']['parts']['region']
        self.assertTrue(any('component' in e for e in self.errors('analysis')))
        self.assertTrue(any('regions' in e for e in self.errors('analysis')))

    def test_subfeature_cannot_disappear_inside_a_passed_region(self):
        self.plan['inventory']['parts']['region'].append('cuff seam')
        self.assertTrue(any('subfeatures omitted' in e for e in self.errors('analysis')))
        self.plan['regions']['local']['features']['region'].append('cuff seam')
        self.assertTrue(any('missing or unplanned feature decision' in e for e in self.errors()))

    def test_sparse_volume_cannot_pass_a_bad_transition(self):
        self.rr['decisions']['local']['values']['edge'] = [-2, 12, 5]
        self.assertTrue(any('station 12' in e and 'modeler' in e for e in self.errors()))

    def test_gap_without_both_absolute_endpoints(self):
        self.plan['regions']['local']['traces']['edge']['kind'] = 'gap'
        self.assertTrue(any('boundaries' in e for e in self.errors('analysis')))

    def test_matching_coordinate_on_a_different_layer(self):
        self.rr['decisions']['local']['trace_ownership']['edge']['role'] = 'shield'
        self.assertTrue(any('different or unknown part' in e for e in self.errors()))

    def test_camera_translation_applied_to_source(self):
        self.rr['source_panels']['front']=self.bind('shifted.png','translated reference pixels')
        self.assertTrue(any('transformed or replaced' in e for e in self.errors()))

    def test_invalid_stations(self):
        for spec in (dict(self.spec,levels=[10,10,11]), dict(self.spec,tolerance=float('inf'))):
            self.assertTrue(trace_errors(spec,[0,1,5]))
        self.assertTrue(trace_errors(self.spec,[False,1,5]))

    def test_qualitative_waiver_requires_source_and_retest(self):
        row = self.plan['regions']['local']
        row.update(traces={},qualitative_basis='not measurable')
        self.assertTrue(any('source-supported' in e for e in self.errors('analysis')))
        row['qualitative_basis'] = dict(reason='hidden by adjacent layer', source_id='source',
            source_evidence=self.bind('source.png'), alternative_test='uncovered oblique fit')
        self.assertEqual(self.errors('analysis'),[])

    def test_hidden_and_reused_evidence(self):
        r = self.rr['decisions']['local']['images']
        r['other_angle'] = r['comparison']
        del r['uncovered']
        errors = self.errors()
        self.assertTrue(any('uncovered' in e for e in errors))
        self.assertTrue(any('distinct' in e for e in errors))

    def test_unresolved_repair(self):
        self.rr['issues'] = [dict(id='break',owner='builder',regions=['local'], retest='verify joint',status='open')]
        self.assertTrue(any('defect/break: open' in e for e in self.errors()))

    def test_stale_or_self_approved_repair(self):
        self.rr['issues'] = [dict(id='break',owner='builder',regions=['local'],retest='inspect',status='closed',
            reviewer='builder',scene_sha256='old',before=self.bind('comparison.png'),after=self.bind('comparison.png'))]
        self.assertTrue(any('self-approved' in e for e in self.errors()))
        self.assertTrue(any('regression evidence' in e for e in self.errors()))

    def test_export_audits_real_nodes(self):
        self.rr['delivery']['mesh_bindings']['region'] = ['1']
        self.assertTrue(any('foreign mesh' in e for e in self.errors()))

    def test_runtime_target_budget_screenshot_and_version(self):
        self.run.update(platform='different',metrics={'triangles':101},export_sha256='older',screenshot={})
        errors = self.errors()
        for needle in ('target mismatch','over budget','different version','screenshot'):
            self.assertTrue(any(needle in e for e in errors),needle)

    def test_runtime_regression_not_hidden_by_import(self):
        self.run['checks']['shading_textures']['status'] = 'fail'
        self.assertTrue(any('runtime/asset' in e for e in self.errors()))

    def test_target_scope_and_downgrade(self):
        self.plan['target']['profile'] = 'animated_game'
        self.assertTrue(any('runtime/asset' in e for e in self.errors()))
        self.plan['target']['profile'] = 'visual'
        self.assertTrue(any('visual milestone' in e for e in self.errors()))
        self.doc['schema_version'] = 2
        self.assertTrue(any('historical character' in e for e in self.errors('analysis')))
        self.assertTrue(any('current character' in e for e in self.errors(historical=True)))


if __name__ == '__main__':
    unittest.main()
