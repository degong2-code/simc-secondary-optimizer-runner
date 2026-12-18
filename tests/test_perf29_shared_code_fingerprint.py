"""Reader-local parsed-import reuse; real v217 receipts, synthetic item rows."""
from __future__ import annotations
import json,pathlib,statistics,sys,tempfile,time,unittest
from unittest import mock
import ssfindout_code_fingerprint as fast
import v217_stage_execution_engine as engine
import v216_environment_build_coordinator as owner
import v218_v098_profile_stage_adapter as profile

BUILD='13.0.0.88888'

def entry_sets():
    return [[pathlib.Path(m.__file__) for m in modules] for modules in (
        (owner.a7_source_contract,owner.source_gear_pool,owner.product_gear_db,engine),
        (owner.bonus_effect_review,owner.product_gear_db,owner.source_gear_pool,engine))]


def fixture(root):
    def seal(stage,version,inputs,outputs,docs):
        def execute():
            for key,relative in outputs.items():
                path=root/relative
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(engine.canonical(docs[key]),encoding='utf8')
        return engine.execute_stage(root=root,stage_id=stage,stage_version=version,
            inputs=inputs,outputs=outputs,execute=execute)
    origin={'source':'mplus_journal','season_evidence':'DB2_DISPLAY_SEASON_MATCH',
        'display_season_id':83,'world_state_expression_id':991,'journal_encounter_id':221,
        'journal_instance_id':222,'challenge_mode_id':223,'expansion_id':27,
        'active_rotation_display_season_id':83}
    source={'schema':owner.season_join.SCHEMA,'source_provider':'WAGO_TOOLS_PINNED_DB2_WCL_LIVE',
        'build':BUILD,'old_item_catalog_imported':False,'full_season_completeness_confirmed':False,
        'db2_expansion_id':27,'db2_display_season_id':83,
        'items':[{'item_id':111,'slot':9,'acquisition_sources':[origin]}]}
    parent_path='source/v163_unapproved_candidates_token_provenance.json'
    seal('fresh-v163-token-provenance','live-unique-scope-token-provenance-1',{},
         {'candidate':parent_path},{'candidate':source})
    parent_sha=engine.digest((root/parent_path).read_bytes())
    source={**source,'parent_v163_sha256':parent_sha}
    item={'item_id':111,'name':'Fixture wrist','category':'special_effect_gear_candidate',
        'inventory_type':9,'slot_hint':'wrists','class_id':4,'subclass_id':1,
        'allowed_class_mask':-1,'stat_modifier_codes':[],'item_set_id':0,
        'source_kinds':['mplus_journal'],'source_evidence':[origin]}
    candidate={'schema':owner.product_gear_db.SCHEMA,'season_build':BUILD,
        'status':'CURRENT_SEASON_CANDIDATE_SELECTION_ONLY','no_old_catalog_seed':True,
        'new_native_calls':0,'new_api_calls':0,'db2_display_season_id':83,'expansion_id':27,
        'item_count':1,'items':[item],'role_counts':{'special_effect_gear_candidate':1},
        'not_certified':{'tier_four_set':True,'simc_item_effects':True}}
    stage='season-gear-catalog-'+'a'*24
    relative='source/'+stage+'/'
    outputs={'candidate':relative+'v167_candidates.json',
             'expanded_source':relative+'v163_selectable_extension.json',
             'delve':relative+'v162_delve.json'}
    sealed=seal(stage,'derived-gear-catalog-v1',{},outputs,
        {'candidate':candidate,'expanded_source':source,'delve':{'status':'NOT_REQUESTED'}})
    source_sha=engine.digest((root/outputs['expanded_source']).read_bytes())
    candidate_sha=engine.digest((root/outputs['candidate']).read_bytes())
    a7,effect=[engine.module_dependency_fingerprint(x)['sha256'] for x in entry_sets()]
    audit_inputs={'game_build':BUILD,'v163_sha256':source_sha,'v167_sha256':candidate_sha,
        'v254_receipt_sha256':sealed['receipt_sha256'],'code_sha256':a7}
    audit_id=owner._derived_source_generation('season-gear-provenance',audit_inputs)
    audit_path='source/'+audit_id+'.json'
    proof=owner.a7_source_contract.assess(source=source,catalog=candidate,expected_game_build=BUILD,
        source_report_sha256=source_sha,candidate_sha256=candidate_sha)
    seal(audit_id,'v405-source-choice-proof-v1',audit_inputs,{'a7_provenance':audit_path},{'a7_provenance':proof})
    effect_inputs={'game_build':BUILD,'gear_receipt_sha256':sealed['receipt_sha256'],'code_sha256':effect}
    effect_id=owner._derived_source_generation('season-bonus-effect-review',effect_inputs)
    effect_path='source/'+effect_id+'.json'
    effect_row={**item,'season_list_basis':'SEALED_CONTEXT_FREE_EFFECT_OPTION','required_options':{'bonus_id':'123'}}
    review={'schema':owner.bonus_effect_review.SCHEMA,'game_build':BUILD,'source_identity':effect_inputs,
            'selected_effect_option_rows':[effect_row]}
    effect_receipt=seal(effect_id,'bonus-effect-source-only-v1',effect_inputs,{'review':effect_path},{'review':review})
    overlay=engine.digest(engine.canonical({'gear':sealed['receipt_sha256'],
        'effect_review':effect_receipt['receipt_sha256']}).encode('utf8'))
    return sealed['receipt_sha256'],overlay,root/effect_path,root/outputs['candidate']


def read(root,*,old=False,pin=None):
    if old:
        # Same production reader and all actual source validation. Substitute
        # only the original v217 graph computation, not receipt/output checks.
        with mock.patch.object(fast,'module_dependency_fingerprint',
                side_effect=lambda entries,**kw:engine.module_dependency_fingerprint(entries)):
            return owner.read_sealed_selectable_gear_generation(stage_root=root,build=BUILD,generation_sha256=pin)
    return owner.read_sealed_selectable_gear_generation(stage_root=root,build=BUILD,generation_sha256=pin)


class SharedCodeFingerprint(unittest.TestCase):
    def test_real_closures_equal_and_share_parse_not_hash(self):
        entries=entry_sets();expected=[engine.module_dependency_fingerprint(x) for x in entries]
        memo={}
        with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed, \
             mock.patch.object(pathlib.Path,'read_bytes',autospec=True,side_effect=pathlib.Path.read_bytes) as reads:
            self.assertEqual(expected,[fast.module_dependency_fingerprint(x,parsed_imports=memo) for x in entries])
            self.assertEqual(parsed.call_count,len(set(expected[0]['files'])|set(expected[1]['files'])))
            self.assertEqual(reads.call_count,sum(x['module_count'] for x in expected))
        self.assertEqual(expected,[fast.module_dependency_fingerprint(x) for x in entries])

    def test_nested_imports_changes_and_new_module_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);entry=root/'entry.py';dep=root/'dep.py';memo={}
            entry.write_text('import dep\nif True:\n import later\ntry:\n pass\nexcept Exception:\n from nested import child\nmatch 1:\n case 1:\n  import case_mod\n',encoding='utf8')
            dep.write_text('x=1\n',encoding='utf8')
            def equal():
                expected=engine.module_dependency_fingerprint([entry])
                self.assertEqual(fast.module_dependency_fingerprint([entry],parsed_imports=memo),expected)
                return expected
            first=equal();self.assertNotIn('later.py',first['files'])
            for name in ('later','case_mod'):(root/(name+'.py')).write_text('pass\n',encoding='utf8')
            (root/'nested').mkdir();(root/'nested/__init__.py').write_text('pass\n',encoding='utf8')
            (root/'nested/child.py').write_text('pass\n',encoding='utf8')
            changed=equal();self.assertIn('later.py',changed['files']);self.assertIn('nested/child.py',changed['files']);self.assertIn('case_mod.py',changed['files'])
            dep.write_text('import later\n',encoding='utf8');self.assertNotEqual(changed,equal())
            dep.write_text('broken (\n',encoding='utf8')
            for f in (engine.module_dependency_fingerprint,lambda x:fast.module_dependency_fingerprint(x,parsed_imports=memo)):
                with self.assertRaisesRegex(engine.StageExecutionBlocked,'STAGE_CODE_DEPENDENCY_PARSE_FAILED:SyntaxError'):f([entry])

    def test_existing_profile_wrapper_equals_original_contract(self):
        entries=[pathlib.Path(profile.__file__),pathlib.Path(profile.__file__).with_name('v113_local_web_api.py')]
        self.assertEqual(profile._profile_module_dependency_fingerprint(entries),engine.module_dependency_fingerprint(entries))

    def test_actual_sealed_reader_same_default_pin_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);base,overlay,review,candidate=fixture(root)
            for pin in (None,base,overlay,'f'*64):
                self.assertEqual(read(root,old=True,pin=pin),read(root,pin=pin))
            self.assertEqual(read(root)['source_generation_sha256'],overlay)
            self.assertEqual(read(root)['candidate']['items'][0]['required_options'],{'bonus_id':'123'})
            self.assertNotIn('required_options',read(root,pin=base)['candidate']['items'][0])
            original=review.read_bytes();review.write_bytes(original+b' ')
            self.assertIsNone(read(root,pin=overlay));self.assertEqual(read(root)['source_generation_sha256'],base)
            self.assertEqual(read(root,old=True),read(root))
            review.write_bytes(original);candidate.write_bytes(candidate.read_bytes()+b' ')
            self.assertIsNone(read(root));self.assertIsNone(read(root,old=True))

    def test_profile_preview_scope_reuses_exact_imports_across_real_readers(self):
        entries=entry_sets()
        profile_entries=[pathlib.Path(profile.__file__),pathlib.Path(profile.__file__).with_name('v113_local_web_api.py')]
        expected=engine.module_dependency_fingerprint(profile_entries)
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);fixture(root)
            original=read(root)
            with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed:
                with fast.preparation_import_scope():
                    self.assertEqual(read(root),original)
                    count=parsed.call_count
                    self.assertEqual(fast.reader_parsed_imports(),fast._PREPARATION_IMPORTS.get())
                    self.assertEqual(profile._profile_module_dependency_fingerprint(profile_entries),expected)
                    shared=parsed.call_count-count
                    self.assertGreater(shared,0)
                    self.assertLess(shared,expected['module_count'])
                    with mock.patch.object(pathlib.Path,'read_bytes',autospec=True,
                                           side_effect=pathlib.Path.read_bytes) as reads:
                        self.assertEqual(profile._profile_module_dependency_fingerprint(profile_entries),expected)
                        self.assertEqual(reads.call_count,expected['module_count'])
                    self.assertEqual(parsed.call_count,count+shared)
                self.assertIsNone(fast._PREPARATION_IMPORTS.get())
                with fast.preparation_import_scope():
                    self.assertEqual(read(root),original)
                    self.assertEqual(parsed.call_count,count+shared+count)
                self.assertIsNone(fast._PREPARATION_IMPORTS.get())

    def test_preview_scope_exact_bytes_changed_module_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);entry=root/'entry.py';dep=root/'dep.py'
            entry.write_text('import dep\nimport later\n',encoding='utf8')
            dep.write_text('x=1\n',encoding='utf8')
            with self.assertRaisesRegex(engine.StageExecutionBlocked,'PARSE_FAILED'):
                with fast.preparation_import_scope():
                    first=fast.module_dependency_fingerprint([entry])
                    (root/'later.py').write_text('pass\n',encoding='utf8')
                    self.assertIn('later.py',fast.module_dependency_fingerprint([entry])['files'])
                    dep.write_text('x=2\n',encoding='utf8')
                    changed=fast.module_dependency_fingerprint([entry])
                    self.assertNotEqual(first,changed)
                    self.assertEqual(changed,engine.module_dependency_fingerprint([entry]))
                    dep.write_text('broken (\n',encoding='utf8')
                    fast.module_dependency_fingerprint([entry])
            self.assertIsNone(fast._PREPARATION_IMPORTS.get())

    def test_worker_preview_decorator_scope_does_not_escape_or_share_between_calls(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        original=bootstrap.need
        seen=[]
        def inspect_scope(ok,reason):
            memo=fast._PREPARATION_IMPORTS.get()
            self.assertIsNotNone(memo)
            seen.append(memo)
            return original(ok,reason)
        with mock.patch.object(bootstrap,'need',side_effect=inspect_scope):
            for _ in range(2):
                with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'SEASON_V216_NORMAL_BUILD'):
                    bootstrap.preview_from_environment_build({},'unused','unused','a'*40,environment_result=None)
                self.assertIsNone(fast._PREPARATION_IMPORTS.get())
        self.assertEqual(len(seen),2)
        self.assertIsNot(seen[0],seen[1])

    def test_new_reader_does_not_reuse_previous_parse_memo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);fixture(root)
            with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed:
                one=read(root);count=parsed.call_count;two=read(root)
                self.assertIsNotNone(one);self.assertEqual(one,two);self.assertGreater(count,0)
                self.assertEqual(parsed.call_count,2*count)


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp);fixture(root);expected=read(root,old=True);assert expected is not None
        times={False:[],True:[]}
        for old in (True,False,False,True,True,False,False,True,True,False):
            start=time.perf_counter();observed=read(root,old=old);times[old].append(time.perf_counter()-start)
            assert observed==expected
        print(json.dumps({'original_seconds':times[True],'shared_seconds':times[False],
            'median_original':statistics.median(times[True]),'median_shared':statistics.median(times[False]),
            'generation_exact_match':True,'synthetic_sealed_catalog':True,'native_calls':0},indent=2))

if __name__=='__main__':
    if '--benchmark' in sys.argv:benchmark()
    else:unittest.main(verbosity=2)
