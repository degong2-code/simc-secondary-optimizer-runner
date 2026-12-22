"""Single environment F source cohort; synthetic original-owner boundaries."""
import json
import pathlib
import tempfile
import unittest
from unittest import mock
import v216_environment_build_coordinator as env

S=env.season_budget_contract.STATS
def vec(*v):return dict(zip(S,v))

class JointFlaskCohort(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.base=pathlib.Path(tmp.name).resolve()
        self.build="99.1.2.34567";self.rev="a"*40;self.key="b"*64
        self.root=self.base/"_fresh_season_sources"/("wago_"+self.build)
        source=self.root/"source";source.mkdir(parents=True)
        self.profile=source/"v278_v233_precombat_test.simc";self.profile.write_bytes(b"source")
        psha=env.digest(self.profile.read_bytes())
        d=source/"v278_baseline_test";d.mkdir()
        receipt=d/"receipt.json"
        receipt.write_text(json.dumps({"schema":env.native_effect_pair.SCHEMA,
          "status":"NATIVE_JSON2_CAPTURED","identity":{"simc_revision":self.rev,
          "source_profile_sha256":psha,"variant":"baseline"}}))
        self.baseline=env.digest(receipt.read_bytes())
        self.source={}
        for iid,token,quality in ((10,"flask_crit_2",2),(11,"flask_haste_2",2),
             (12,"flask_crit_1",1),(13,"flask_mastery_2",2),(14,"flask_vers_2",2)):
            self.source[iid]={"schema":env.consumable_simc_relation.MEASUREMENT_BINDING_SCHEMA,
                "source_only":True,"environment_ready":False,"game_build":self.build,
                "simc_revision":self.rev,"kind":"flask","physical_item_id":iid,
                "crafting_quality":quality,"simc_input_token":token,"selected_hand":None,
                "source_candidate_sha256":"c"*64,"source_stage_receipt_sha256":"d"*64,
                "flask_use_source_scope":{"item_class":0,"item_subclass":3,
                "inventory_type":0,"expansion_id":99,"on_use_spell_ids":[iid+100]}}
        self.ratings={10:vec(90,0,0,0),11:vec(0,90,0,0),12:vec(80,0,0,0),
                       13:vec(0,0,100,0),14:vec(0,0,0,90)}
        def observation(iid,cache_only=True):
            s=self.source[iid];v=self.ratings[iid];token=s["simc_input_token"]
            return {"status":"SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED",
                "kind":"flask","token":token,"simc_revision":self.rev,
                "binary_sha256":"e"*64,"source_profile_sha256":psha,
                "static_CHMV_candidate":v,"F_candidate_unadmitted":sum(v.values()),
                "observed":{"schema":env.simc_snapshot_delta.SCHEMA,"kind":"flask",
                    "token":token,"simc_revision":self.rev,"binary_sha256":"e"*64,
                    "source_profile_sha256":psha,"static_CHMV_candidate":v},
                "native_case_receipts":[{"variant":"baseline","receipt_path":str(receipt),
                      "receipt_sha256":self.baseline},
                     {"variant":"active","receipt_sha256":format(iid,"064x")}],
                "new_native_calls":0 if cache_only else 1}
        self.observation=observation
        pair=[self.baseline,format(10,"064x")]
        ident=env._selected_F_source_identity(build=self.build,revision=self.rev,item_id=10,
            quality=2,token=self.source[10]["simc_input_token"],candidate_sha="c"*64,
            receipts=pair,vector=self.ratings[10])
        sha=env.digest(env.canonical(ident).encode("utf8"))
        self.doc={"manifest_sha256":self.key,"game_build":self.build,"simc_revision":self.rev,
            "target_ilevel":501,"official_F":90,"official_F_physical_source":{
                "physical_item_id":10,"simc_input_token":self.source[10]["simc_input_token"],
                "crafting_quality":2,"static_CHMV_vector":self.ratings[10],"F_rating":90,
                "v278_native_pair_receipt_sha256":pair,"original_F_source_sha256":sha,
                "source_verification":"EXACT_NATIVE","source_authentication_created_here":False,
                "other_flask_effects_unverified_here":True},
            "trusted_budget_component_source_identities":{"F":{"source_sha256":sha,
                   "source_verification":"EXACT_NATIVE"}}}
        self.result={"expected_game_build":self.build,"fresh_consumable_simc_effect_relation":{},
            "source_compilation":{"stage_root":str(self.root),"simc_revision":self.rev,
                "automatic_F_O_measurement_candidates_unadmitted":{
                    "status":"MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED",
                    "flask":list(self.source.values())}},
            "native_effect_numeric_sources_unadmitted":[observation(10)]}
        self.missing={14};self.failed=False
    def run_cohort(self,budget,source_owned=False,scope=None):
        def measure(**kw):
            self.assertEqual(kw["source_profile_path"],self.profile)
            iid=next(k for k,s in self.source.items() if s["simc_input_token"]==kw["token"])
            if iid in self.missing and kw["cache_only"]:
                raise env.native_effect_pair.NativePairBlocked("V278_CACHED_NATIVE_REQUIRED_NO_EXECUTION")
            if self.failed and iid==14:
                raise env.native_effect_pair.NativePairBlocked("V278_CACHED_NATIVE_OUTPUT_TAMPERED:native.json")
            return self.observation(iid,kw["cache_only"])
        with mock.patch.object(env,"find_verified_installed_season_environment",
                    return_value=(self.doc,{})) as lookup, \
             mock.patch.object(env.consumable_simc_relation,"_load_native_item_source",
                    return_value=object()) as load, \
             mock.patch.object(env.consumable_simc_relation,"_resolve_loaded_native_item",
                    side_effect=lambda **kw:self.source[kw["item_id"]]), \
             mock.patch.object(env.native_effect_pair,"measure",side_effect=measure) as native, \
             mock.patch.object(env,"_joint_flask_source_scope",return_value=scope) as source_scope:
            out=env.prepare_joint_flask_cohort(sessions_root=self.base,game_build=self.build,
                target_ilevel=501,manifest_sha=self.key,environment_result=self.result,
                binary="test-only",max_new_native_calls=budget,source_owned=source_owned)
        self.assertEqual(source_scope.call_count,int(source_owned))
        lookup.assert_called_once();load.assert_called_once()
        return out,native
    def test_single_install_cache_only_quality_and_unequal_F(self):
        out,native=self.run_cohort(0)
        self.assertEqual([r["token"] for r in out["rows"]],["flask_crit_2","flask_haste_2"])
        self.assertEqual(out["new_native_calls"],0)
        self.assertTrue(all(c.kwargs["cache_only"] for c in native.call_args_list))
        scopes=[c.kwargs["_binary_scope"] for c in native.call_args_list]
        self.assertTrue(all(s is scopes[0] for s in scopes))
        self.assertTrue(scopes[0]._closed)
        self.assertIn({"physical_item_id":13,"reason":"UNEQUAL_F_TOTAL"},out["pending"])
        self.assertIn({"physical_item_id":14,"reason":"NATIVE_BUDGET_PENDING"},out["pending"])
        self.assertFalse(out["compatible_group_inferred"])
        self.assertFalse(out["other_installations_required"])
    def test_read_only_cohort_does_not_publish_if_final_binary_check_fails(self):
        with mock.patch.object(env.native_effect_pair.CacheOnlyBinaryScope,"finish",
                 side_effect=env.native_effect_pair.NativePairBlocked("V278_CACHE_ONLY_BINARY_CHANGED")), \
             mock.patch.object(env,"_zero_history_F_O_native_component_candidates") as numeric:
            with self.assertRaisesRegex(env.native_effect_pair.NativePairBlocked,"BINARY_CHANGED"):
                self.run_cohort(0)
            numeric.assert_not_called()

    def test_only_missing_top_option_measured_and_stable_identity(self):
        out,native=self.run_cohort(2)
        self.assertEqual(out["new_native_calls"],1)
        seen=native.call_args_list
        first_native=next(i for i,c in enumerate(seen) if not c.kwargs["cache_only"])
        shared=seen[0].kwargs["_binary_scope"]
        self.assertTrue(all(c.kwargs.get("_binary_scope") is shared
                            for c in seen[:first_native]))
        self.assertTrue(shared._closed)
        self.assertTrue(all("_binary_scope" not in c.kwargs for c in seen[first_native:]))
        self.assertEqual([c.kwargs["token"] for c in seen if not c.kwargs["cache_only"]],
                         ["flask_vers_2"])
        self.missing.clear()
        replay,_=self.run_cohort(0)
        self.assertEqual(out["source_identity_sha256"],replay["source_identity_sha256"])
        self.assertEqual(replay["new_native_calls"],0)

    def test_start_all_cached_shares_read_only_scope_and_matches_worker(self):
        self.missing.clear()
        start,calls=self.run_cohort(8)
        replay,_=self.run_cohort(0)
        self.assertEqual(start,replay)
        self.assertTrue(all(c.kwargs["cache_only"] for c in calls.call_args_list))
        scope=calls.call_args_list[0].kwargs["_binary_scope"]
        self.assertTrue(scope._closed)
        self.assertTrue(all(c.kwargs["_binary_scope"] is scope
                            for c in calls.call_args_list))

    def test_start_cache_miss_verifies_scope_before_native(self):
        original=self.observation
        def forbid_native(iid,cache_only=True):
            self.assertTrue(cache_only,"Native must not execute after binary drift")
            return original(iid,cache_only)
        self.observation=forbid_native
        with mock.patch.object(env.native_effect_pair.CacheOnlyBinaryScope,"finish",
                 side_effect=env.native_effect_pair.NativePairBlocked("V278_CACHE_ONLY_BINARY_CHANGED")), \
             mock.patch.object(env,"_zero_history_F_O_native_component_candidates") as numeric:
            with self.assertRaisesRegex(env.native_effect_pair.NativePairBlocked,"BINARY_CHANGED"):
                self.run_cohort(8)
            numeric.assert_not_called()

    def test_source_owned_scope_before_measurement_and_direction(self):
        scope={"status":"JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED","items":[
            {"physical_item_id":10,"stats":["crit_rating"]},
            {"physical_item_id":11,"stats":["haste_rating"]},
            {"physical_item_id":13,"stats":["mastery_rating"]}]}
        out,native=self.run_cohort(8,True,scope)
        self.assertEqual(out["compatible_tokens"],["flask_crit_2","flask_haste_2"])
        self.assertEqual(out["new_native_calls"],0)
        self.assertNotIn("flask_vers_2",[c.kwargs["token"] for c in native.call_args_list])
        self.assertIn({"physical_item_id":14,"reason":"F_USE_EFFECT_COMPATIBILITY_PENDING"},out["pending"])
        scope["items"][1]["stats"]=["crit_rating"]
        wrong,_=self.run_cohort(0,True,scope)
        self.assertEqual(wrong["compatible_tokens"],["flask_crit_2"])
        self.assertIn({"physical_item_id":11,"reason":"F_STATIC_DIRECTION_SOURCE_DRIFT"},wrong["pending"])

    def test_original_raw_direct_scope_and_recovery(self):
        import csv
        se=env.stage_engine
        root=self.root
        use_id="fresh-consumable-item-use-spell-source-other"
        spell_id="fresh-consumable-simc-spell-effect-source-other"
        use_rel="source/v283_ItemEffect.csv";spell_rel="source/v284_SpellEffect.csv"
        use_fields=["ID","SpellID","TriggerType","Charges","CoolDownMSec",
                    "CategoryCoolDownMSec","SpellCategoryID","ChrSpecializationID",
                    "PlayerConditionID","LegacySlotIndex"]
        spell_fields=["ID","SpellID","DifficultyID","EffectIndex","Effect","EffectAura",
                      "EffectAuraPeriod","EffectMiscValue_0","EffectMiscValue_1",
                      "ImplicitTarget_0","ImplicitTarget_1"]
        def write(path,fields,values):
            with (root/path).open("w",encoding="utf8",newline="") as f:
                w=csv.writer(f);w.writerow(fields);w.writerows(values)
        def use_rows():
            write(use_rel,use_fields,[(i+200,i+100,0,1,0,0,0,0,1 if i==13 else 0,0)
                                     for i in self.source])
        use=se.execute_stage(root=root,stage_id=use_id,stage_version="v280-real-other-consumables-v2",
            inputs={"fixture":True},outputs={"item_effect":use_rel},execute=use_rows)
        candidate_rel="source/v284_simc_consumable_relations.json"
        items={}
        masks=[0x700,0xe0000,0x700,0x2000000,0x70000000]
        for iid in self.source:
            items[iid]=[{"item_effect_source":{"observed_effects":[{"item_effect_id":iid+200,
                "spell_id":iid+100,"trigger_type":0}],"missing_item_effect_ids":[],
                "item_effect_ids":[iid+200]},"spell_effect_source":{"observed_spell_effects":[
                {"effect":6,"difficulty_id":0}]}}]
        source={"item_use_spell_join":{"item_effect_sha256":env.digest((root/use_rel).read_bytes())}}
        def spell_rows():
            write(spell_rel,spell_fields,[(i+300,i+100,0,0,6,23 if i==14 else 189,0,m,0,1,0)
                for i,m in zip(self.source,masks)])
            (root/candidate_rel).write_text("{}",encoding="utf8")
        spell=se.execute_stage(root=root,stage_id=spell_id,stage_version="v281-real-other-consumables-v2",
            inputs={"fixture":True},outputs={"spell_effect":spell_rel,"candidate":candidate_rel},
            execute=spell_rows)
        relation={"source_stage":spell}
        loaded=(source,items,spell["receipt_sha256"],"c"*64,set())
        # Full authenticated raw fixture: compare with unfiltered original
        # projection, then count actual authenticated reads vs parsed scans.
        import joint_static_recipe_source as recipe
        original_rows=recipe.rows
        def without_filter(*args,**kwargs):
            kwargs.pop("_first_filter",None)
            return original_rows(*args,**kwargs)
        with mock.patch.object(recipe,"_FLASK_SCOPE_PROJECTIONS",recipe._ProjectionMemo()), \
             mock.patch.object(recipe,"rows",side_effect=without_filter):
            baseline=env._joint_flask_source_scope(root,relation,loaded,self.source,10)
        with mock.patch.object(recipe,"_FLASK_SCOPE_PROJECTIONS",recipe._ProjectionMemo()), \
             mock.patch.object(recipe,"rows",wraps=original_rows) as scans, \
             mock.patch.object(recipe,"_subset",wraps=recipe._subset) as checks:
            proof=env._joint_flask_source_scope(root,relation,loaded,self.source,10)
            repeated=env._joint_flask_source_scope(root,relation,loaded,self.source,10)
            self.assertEqual(proof,baseline)
            self.assertEqual(repeated,baseline)
            self.assertEqual(scans.call_count,2)
            self.assertEqual(checks.call_count,4)
            self.assertTrue(all(c.kwargs["_expected_raw_sha"] for c in scans.call_args_list))
            repeated["items"][0]["stats"].clear()
            self.assertEqual(env._joint_flask_source_scope(
                root,relation,loaded,self.source,10),baseline)
            # A different anchor/selection cannot borrow the original proof.
            other=env._joint_flask_source_scope(root,relation,loaded,self.source,13)
            self.assertEqual([r["physical_item_id"] for r in other["items"]],[13])
            selected={i:r for i,r in self.source.items() if i!=11}
            self.assertNotIn(11,[r["physical_item_id"] for r in env._joint_flask_source_scope(
                root,relation,loaded,selected,10)["items"]])
            self.assertEqual(scans.call_count,6)
            raw=(root/spell_rel).read_bytes()
            (root/spell_rel).write_bytes(raw+b"\n")
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_ORIGINAL_STAGE_BYTES"):
                env._joint_flask_source_scope(root,relation,loaded,self.source,10)
            (root/spell_rel).write_bytes(raw)
        self.assertEqual([r["physical_item_id"] for r in proof["items"]],[10,11,12])
        self.assertEqual(proof["items"][1]["stats"],["haste_rating"])
        # Recovery matches the installed original F identity, not the most
        # recent or arbitrary source locator.
        anchor=self.doc["official_F_physical_source"]
        identity=env._selected_F_source_identity(build=self.build,revision=self.rev,
            item_id=10,quality=2,token=anchor["simc_input_token"],
            candidate_sha=env.digest((root/candidate_rel).read_bytes()),
            receipts=anchor["v278_native_pair_receipt_sha256"],vector=anchor["static_CHMV_vector"])
        anchor["original_F_source_sha256"]=env.digest(env.canonical(identity).encode("utf8"))
        recovered=env._recover_joint_F_relation(root,self.doc)
        self.assertEqual(recovered["candidate_path"],str(root/candidate_rel))
        self.assertEqual(recovered["source_stage"]["receipt_sha256"],spell["receipt_sha256"])
        # Change raw bytes after _subset authentication but before the
        # first parse. The result must never be retained under the old key.
        raw=(root/spell_rel).read_bytes()
        def drift_on_second_table(*args,**kwargs):
            if kwargs.get("large"):
                (root/spell_rel).write_bytes(raw+b"\n")
            return original_rows(*args,**kwargs)
        with mock.patch.object(recipe,"_FLASK_SCOPE_PROJECTIONS",recipe._ProjectionMemo()), \
             mock.patch.object(recipe,"rows",side_effect=drift_on_second_table):
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT"):
                env._joint_flask_source_scope(root,relation,loaded,self.source,10)
        (root/spell_rel).write_bytes(raw)
        (root/use_rel).write_text("changed",encoding="utf8")
        with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_ORIGINAL_STAGE_BYTES"):
            env._joint_flask_source_scope(root,relation,loaded,self.source,10)

    def test_tamper_does_not_launch(self):
        self.missing.clear();self.failed=True
        with self.assertRaisesRegex(ValueError,"TAMPERED"):self.run_cohort(8)

if __name__=="__main__":unittest.main()
