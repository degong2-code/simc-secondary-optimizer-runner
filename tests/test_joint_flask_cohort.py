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
    def run_cohort(self,budget):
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
             mock.patch.object(env.native_effect_pair,"measure",side_effect=measure) as native:
            out=env.prepare_joint_flask_cohort(sessions_root=self.base,game_build=self.build,
                target_ilevel=501,manifest_sha=self.key,environment_result=self.result,
                binary="test-only",max_new_native_calls=budget)
        lookup.assert_called_once();load.assert_called_once()
        return out,native
    def test_single_install_cache_only_quality_and_unequal_F(self):
        out,native=self.run_cohort(0)
        self.assertEqual([r["token"] for r in out["rows"]],["flask_crit_2","flask_haste_2"])
        self.assertEqual(out["new_native_calls"],0)
        self.assertTrue(all(c.kwargs["cache_only"] for c in native.call_args_list))
        self.assertIn({"physical_item_id":13,"reason":"UNEQUAL_F_TOTAL"},out["pending"])
        self.assertIn({"physical_item_id":14,"reason":"NATIVE_BUDGET_PENDING"},out["pending"])
        self.assertFalse(out["compatible_group_inferred"])
        self.assertFalse(out["other_installations_required"])
    def test_only_missing_top_option_measured_and_stable_identity(self):
        out,native=self.run_cohort(2)
        self.assertEqual(out["new_native_calls"],1)
        self.assertEqual([c.kwargs["token"] for c in native.call_args_list if not c.kwargs["cache_only"]],
                         ["flask_vers_2"])
        self.missing.clear()
        replay,_=self.run_cohort(0)
        self.assertEqual(out["source_identity_sha256"],replay["source_identity_sha256"])
        self.assertEqual(replay["new_native_calls"],0)
    def test_tamper_does_not_launch(self):
        self.missing.clear();self.failed=True
        with self.assertRaisesRegex(ValueError,"TAMPERED"):self.run_cohort(8)

if __name__=="__main__":unittest.main()
