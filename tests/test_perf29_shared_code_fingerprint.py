"""Reader-local parsed-import reuse; real v217 receipts, synthetic item rows."""
from __future__ import annotations
import json,pathlib,statistics,sys,tempfile,time,unittest
from unittest import mock
import ssfindout_code_fingerprint as fast
import v217_stage_execution_engine as engine
import v216_environment_build_coordinator as owner
import v218_v098_profile_stage_adapter as profile

BUILD='13.0.0.88888'

def expected_release_index():
    # Expected supported matrix, not a call back into product eligibility.
    import sysconfig
    version=tuple(sys.version_info[:3])
    return sys.implementation.name=="cpython" and (
        version in ((3,12,16),(3,13,5),(3,13,2)) or
        (version==(3,15,3) and sys.platform=="win32" and
         sys.version_info.releaselevel=="final" and
         sysconfig.get_platform()=="win-amd64" and
         not sysconfig.get_config_var("Py_GIL_DISABLED")))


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

    def test_profile_preview_primes_before_actual_sealed_gear_read(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        runner=pathlib.Path(profile.__file__).resolve().parent
        eligible=expected_release_index()
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);base,overlay,review,candidate=fixture(root)
            expected=read(root)
            gear=root/'gear.json';tier=root/'tier.json';spec=root/'spec.json'
            gear.write_text(json.dumps({"season_build":BUILD}),encoding="utf8")
            tier.write_text(json.dumps({"retail_build":BUILD}),encoding="utf8")
            spec.write_text("{}",encoding="utf8")
            inputs={"schema":"v098_internal_season_profile_inputs_v1",
                    "v216_numeric_preview":{"schema":"v216_zero_history_selected_v222_numeric_preview_v1",
                    "status":"SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED",
                    "numeric_preview_only":True,"environment_ready":False,
                    "calculation":{"numeric_preview_only":True,"game_build":BUILD,
                                   "simc_revision":"a"*40,"target_ilevel":334,"J":92,"F":165}}}
            compilation={"status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                         "source_catalog_path":str(root/"catalog.json"),
                         "v191_original_gear_tier_source_paths":{"catalog":str(root/"catalog.json"),
                             "gear":str(gear),"tier":str(tier)},
                         "v098_source_only_profile_inputs_unadmitted":inputs,
                         "simc_revision":"a"*40,"stage_root":str(root),
                         "verified_environment_install":{"environment_ready":True,
                            "environment_installed":True,
                            "status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
                            "stage_output_path":str(root/"install.json")}}
            env={"normal_build_entry":True,"zero_history_build":{"environment_ready":True},
                 "source_compilation":compilation,
                 "fresh_one_spec_simc_representative":{"candidate_path":str(spec)}}
            user={"target":{"ilevel":334,"final_T":None},"special_items":[{"item_id":123}]}
            def observe(**kwargs):
                memo=fast.reader_parsed_imports()
                if eligible:self.assertIn(runner/"v217_stage_execution_engine.py",memo)
                else:self.assertEqual(memo,{})
                with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed:
                    self.assertEqual(read(root),expected)
                    if eligible:self.assertEqual(parsed.call_count,0)
                    else:self.assertGreater(parsed.call_count,0)
                # Drift must still reject the old overlay despite the seeded code memo.
                raw=review.read_bytes();review.write_bytes(raw+b' ')
                try:
                    self.assertIsNone(read(root,pin=overlay))
                    self.assertEqual(read(root)['source_generation_sha256'],base)
                finally:review.write_bytes(raw)
                raise RuntimeError("STOP_AFTER_SEALED_READ")
            with (mock.patch.object(bootstrap,'_retarget_fresh_user_inputs',return_value=inputs),
                  mock.patch.object(bootstrap,'_choose_user_specific_fresh_G_source',return_value=({},False)),
                  mock.patch.object(bootstrap,'_request_selected_enchant_source_consumer',return_value=None),
                  mock.patch.object(bootstrap,'_selected_refresh_special_source',side_effect=observe)):
                with self.assertRaisesRegex(RuntimeError,"STOP_AFTER_SEALED_READ"):
                    bootstrap.preview_from_environment_build(
                        user,root/'session','unused','a'*40,environment_result=env,
                        selected_static_cache_path='unused',
                        season_settings={"default_consumables":{"gem_budget_J":92,"flask_budget_F":165}})
            self.assertIsNone(fast._PREPARATION_IMPORTS.get())

    def test_addon_actual_selected_source_shared_import_scope(self):
        from types import SimpleNamespace
        import ssfindout_addon_a as addon
        import v106_user_session_controller as core
        eligible=expected_release_index()
        with tempfile.TemporaryDirectory() as tmp:
            sessions=pathlib.Path(tmp)
            root=sessions/"_fresh_season_sources"/("wago_"+BUILD)
            root.mkdir(parents=True)
            base,overlay,review,candidate=fixture(root)
            gear=json.loads(candidate.read_bytes())
            req=SimpleNamespace(installed_season_game_build=BUILD,
                installed_manifest_sha256="a"*64,
                controls={"ilevel":334,"special_items":[{"item_id":111,"options":{}}]})
            user={"special_items":[{"item_id":111,"options":{}}],"embellishments":[]}
            with (mock.patch.object(owner,'find_verified_installed_season_environment',return_value=({},{})),
                  mock.patch.object(addon,'_installed_original_gear',return_value=gear),
                  mock.patch.object(owner,'read_trinket_equipment_limits',return_value={}),
                  mock.patch.object(owner,'read_sealed_selectable_gear_generation',
                      wraps=owner.read_sealed_selectable_gear_generation) as reads,
                  mock.patch.object(profile,'_profile_import_memo',wraps=profile._profile_import_memo) as seed,
                  mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parses):
                expected=None
                for ids,count in (([],1),([11,22],2)):
                    reads.reset_mock();seed.reset_mock();parses.reset_mock()
                    actual=addon._observed_sources(sessions,req,ids,exact_user=user)
                    self.assertEqual(reads.call_count,count)
                    seed.assert_called_once()
                    if eligible:self.assertEqual(parses.call_count,0)
                    else:self.assertGreater(parses.call_count,0)
                    self.assertEqual(actual['fixed_refresh_binding']['source_generation_sha256'],overlay)
                    self.assertEqual(actual['indexed'][111]['required_options'],{'bonus_id':'123'})
                    self.assertIsNone(fast._PREPARATION_IMPORTS.get())
                    # Force normal parsing via the original graph, independent
                    # of the release index and preparation-scope observations.
                    with mock.patch.object(fast,'module_dependency_fingerprint',
                         side_effect=lambda entries,**kw:engine.module_dependency_fingerprint(entries)):
                        self.assertEqual(actual,addon._observed_sources(sessions,req,ids,exact_user=user))
                    self.assertIsNone(fast._PREPARATION_IMPORTS.get())
                    expected=actual
                # Unsupported versions share only actual parsed imports.
                reads.reset_mock();seed.reset_mock();parses.reset_mock()
                with mock.patch.object(profile.sys,'version_info',(3,99,0)):
                    self.assertEqual(expected,addon._observed_sources(sessions,req,[11,22],exact_user=user))
                self.assertEqual(reads.call_count,2);seed.assert_called_once()
                self.assertEqual(parses.call_count,len(set().union(*(
                    set(engine.module_dependency_fingerprint(entries)['files'])
                    for entries in entry_sets()))))
                # No A7 requested: do not prime or read an unrelated source.
                req.controls["special_items"]=[]
                reads.reset_mock();seed.reset_mock()
                addon._observed_sources(sessions,req,[],exact_user={"special_items":[],"embellishments":[]})
                reads.assert_not_called();seed.assert_not_called()
                self.assertIsNone(fast._PREPARATION_IMPORTS.get())
                req.controls["special_items"]=user["special_items"]
                # A later request cannot inherit admission or an earlier
                # valid receipt, even when the source code matches the index.
                review.write_bytes(review.read_bytes()+b" ")
                with self.assertRaisesRegex(core.SessionBlocked,"SELECTED_REFRESH_PINNED_SOURCE_UNAVAILABLE"):
                    addon._observed_sources(sessions,req,[11,22],exact_user=user,
                        pinned_refresh=expected['fixed_refresh_binding'])
                self.assertIsNone(fast._PREPARATION_IMPORTS.get())

    def test_new_reader_does_not_reuse_previous_parse_memo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);fixture(root)
            with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed:
                one=read(root);count=parsed.call_count;two=read(root)
                self.assertIsNotNone(one);self.assertEqual(one,two);self.assertGreater(count,0)
                self.assertEqual(parsed.call_count,2*count)


    def test_physical_read_contract_exact_seal_drift_and_formula_fallback(self):
        import ssfindout_selected_item_projection as projection
        # Produce the existing contract/receipt with unmodified producer and
        # verify it through the exact new read-only consumer.
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);data=root/"item_data.inc"
            data.write_bytes(b"synthetic item data\n"*1024)
            kw=dict(root=root,build=BUILD,
                    request={"class":"mage","spec":"frost","target_ilevel":334},
                    gear_bytes=b"gear",tier_bytes=b"tier",source_receipt_bytes=b"seed",item_data=data)
            original=owner._one_spec_representative_stage_contract(**kw)
            def execute():
                out=root/original["outputs"]["candidate"]
                out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b"{}")
            receipt=engine.execute_stage(**original,root=root,execute=execute)
            with mock.patch.object(fast.ast,"parse",wraps=fast.ast.parse) as parsed:
                actual=projection._physical_read_contract(**kw)
                self.assertEqual(actual,original)
                self.assertEqual(engine.verify_stage(root=root,**actual)["receipt_sha256"],
                                 receipt["receipt_sha256"])
                if expected_release_index():
                    # CPython 3.12 inspect.getsource(class) itself parses the
                    # owner module; the 57 dependency observations do not.
                    self.assertLessEqual(parsed.call_count,1)
            # A mismatched formula, even with unchanged raw data, routes to
            # the original producer. The pinned formula is not an admission.
            with mock.patch.object(projection,"_PHYSICAL_CONTRACT_FORMULAS",
                    (("_physical_G_stage_code_sha256","0"*64),)), \
                 mock.patch.object(fast,"module_dependency_fingerprint",
                    side_effect=AssertionError("guard must use original producer")):
                self.assertEqual(projection._physical_read_contract(**kw),original)
            for field,value in (("gear_bytes",b"other"),("tier_bytes",b"other"),
                                ("source_receipt_bytes",b"other")):
                changed={**kw,field:value}
                actual=projection._physical_read_contract(**changed)
                self.assertEqual(actual,owner._one_spec_representative_stage_contract(**changed))
                self.assertNotEqual(actual,original)
                with self.assertRaises(engine.StageExecutionBlocked):
                    engine.verify_stage(root=root,**actual)
            data.write_bytes(b"changed")
            actual=projection._physical_read_contract(**kw)
            self.assertEqual(actual,owner._one_spec_representative_stage_contract(**kw))
            self.assertNotEqual(actual,original)
            with self.assertRaises(engine.StageExecutionBlocked):
                engine.verify_stage(root=root,**actual)
            # Unrecognized interpreter still computes exact current imports.
            with mock.patch.object(profile.sys,"version_info",(3,99,0)), \
                 mock.patch.object(fast.ast,"parse",wraps=fast.ast.parse) as parsed:
                self.assertEqual(projection._physical_read_contract(**kw),actual)
                self.assertGreater(parsed.call_count,0)

    def test_release_owned_profile_observations_match_original_ast(self):
        # Check the actual embedded records, not a reconstructed helper memo.
        # Future changed code is deliberately a miss; all still-exact rows
        # must independently reproduce under the actual test interpreter.
        import ast,base64,hashlib,zlib
        raw=zlib.decompress(base64.b64decode(profile._PROFILE_IMPORT_INDEX,validate=True))
        self.assertEqual(hashlib.sha256(raw).hexdigest(),profile._PROFILE_IMPORT_INDEX_SHA256)
        index=json.loads(raw)
        root=pathlib.Path(profile.__file__).resolve().parent
        matched=0
        for relative,(sha,names) in index.items():
            path=root/relative
            self.assertTrue(path.is_relative_to(root))
            if not path.is_file():continue
            source=path.read_bytes()
            if engine.digest(source)!=sha:continue
            tree=ast.parse(source.decode("utf8"),filename=str(path))
            actual=set()
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    actual.update(alias.name for alias in node.names)
                elif isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
                    actual.add(node.module)
                    actual.update(node.module+"."+alias.name for alias in node.names
                                  if alias.name!="*")
            self.assertEqual(names,sorted(actual),relative)
            matched+=1
        self.assertGreater(matched,0)

    def test_release_owned_profile_contract_full_graph_and_byte_reads(self):
        root=pathlib.Path(profile.__file__).resolve().parent
        entries=[root/'v218_v098_profile_stage_adapter.py',root/'v113_local_web_api.py']
        expected=engine.module_dependency_fingerprint(entries)
        profile._code_contract.cache_clear()
        try:
            with mock.patch.object(fast.ast,'parse',wraps=fast.ast.parse) as parsed, \
                 mock.patch.object(pathlib.Path,'read_bytes',autospec=True,
                    side_effect=pathlib.Path.read_bytes) as reads:
                actual=profile._code_contract()
                self.assertEqual(actual,expected)
                self.assertEqual(reads.call_count,expected['module_count'])
                if expected_release_index():
                    self.assertLess(parsed.call_count,expected['module_count'])
        finally:profile._code_contract.cache_clear()

    def test_managed_version_rejects_other_abis_platforms_and_patches(self):
        import sysconfig
        from collections import namedtuple
        version=namedtuple("Version","major minor micro releaselevel serial")
        root=pathlib.Path(profile.__file__).resolve().parent
        for tag,platform,abi,gil,expected in (
                (version(3,15,3,"final",0),"win32","win-amd64",0,True),
                (version(3,15,3,"final",0),"win32","win-amd64",1,False),
                (version(3,15,3,"final",0),"win32","win-arm64",0,False),
                (version(3,15,3,"final",0),"linux","linux-x86_64",0,False),
                (version(3,15,4,"final",0),"win32","win-amd64",0,False),
                (version(3,15,3,"candidate",1),"win32","win-amd64",0,False)):
            with (self.subTest(tag=tag,platform=platform,abi=abi,gil=gil),
                  mock.patch.object(profile.sys,"version_info",tag),
                  mock.patch.object(profile.sys,"platform",platform),
                  mock.patch.object(sysconfig,"get_platform",return_value=abi),
                  mock.patch.object(sysconfig,"get_config_var",return_value=gil)):
                memo=profile._profile_import_memo(root)
                if expected:self.assertEqual(len(memo),184)
                else:self.assertEqual(memo,{})

    def test_release_owned_index_forgery_unknown_interpreter_and_source_drift(self):
        import base64,zlib
        source_root=pathlib.Path(profile.__file__).resolve().parent
        index=json.loads(zlib.decompress(base64.b64decode(profile._PROFILE_IMPORT_INDEX)))
        # A real byte-identical file with an import that did not initially
        # exist in this isolated local module namespace.
        name='v217_stage_execution_engine.py'
        raw=(source_root/name).read_bytes()
        self.assertEqual(engine.digest(raw),index[name][0])
        self.assertIn('tempfile',index[name][1])
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);entry=root/name;entry.write_bytes(raw)
            with mock.patch.object(profile.sys,'version_info',(3,13,5)):
                memo=profile._profile_import_memo(root)
                self.assertIn(entry,memo)
                first=fast.module_dependency_fingerprint([entry],parsed_imports=memo)
                late=root/'tempfile.py';late.write_text('pass\n',encoding='utf8')
                second=fast.module_dependency_fingerprint([entry],parsed_imports=memo)
                self.assertIn('tempfile.py',second['files'])
                self.assertEqual(second,engine.module_dependency_fingerprint([entry]))
                self.assertNotEqual(first,second)
                # Same counterexample as Phase B's untrusted transport:
                # omit "tempfile" but keep genuine per-file SHA, recompress.
                # The separately pinned shipped digest forbids this.
                index[name][1].remove('tempfile')
                forged=base64.b64encode(zlib.compress(json.dumps(index).encode())).decode()
                with mock.patch.object(profile,'_PROFILE_IMPORT_INDEX',forged):
                    self.assertEqual(profile._profile_import_memo(root),{})
                with mock.patch.object(profile,'_PROFILE_IMPORT_INDEX','not base64'):
                    self.assertEqual(profile._profile_import_memo(root),{})
                entry.write_bytes(raw+b"\nimport later\n")
                (root/'later.py').write_text('pass\n',encoding='utf8')
                self.assertEqual(fast.module_dependency_fingerprint([entry],parsed_imports=memo),
                                 engine.module_dependency_fingerprint([entry]))
                entry.write_bytes(raw+b"\nbroken (\n")
                with self.assertRaisesRegex(engine.StageExecutionBlocked,'PARSE_FAILED'):
                    fast.module_dependency_fingerprint([entry],parsed_imports=memo)
            with mock.patch.object(profile.sys,'version_info',(3,99,0)):
                self.assertEqual(profile._profile_import_memo(root),{})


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
