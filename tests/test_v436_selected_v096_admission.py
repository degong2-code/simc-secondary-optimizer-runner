"""v436: selected v217/v212 replay admission + v098 writer (NO Native).

The receipt/layout fixture is synthetic and original v098 replay is mocked
where specified; these tests do not prove 70783 selected item DPS.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"tests")]
import v046_static_item_cache as static
import v061_scenario_contract as scenario
import v096_unified_product_entry as entry
import v098_target_user_scenario_bootstrap as bootstrap
import v212_environment_manifest as installed
import v216_environment_build_coordinator as coordinator
from test_p3_ho_fresh_v212_user_bridge import FreshInstalledV096Bridge

def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False)

class SelectedV436Receipt(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # Windows TEMP may use an 8.3 alias. Match the real v098/v291
        # writers, which resolve paths before sealing exact source bytes.
        self.root=pathlib.Path(self.temp.name).resolve()
        base=FreshInstalledV096Bridge()
        (self.installed,self.doc,self.cfg,self.flask,self.profile,
         self.unselected,self.attested)=base.make_case(self.root)
        self.key="f"*20
        self.folder=self.root/self.key/"generated"
        self.folder.mkdir(parents=True)
        self.binary=self.root/"native-not-used.exe"
        self.binary.write_bytes(b"TEST-NO-SIMC")
        self.cache=self.root/"static.json"
        self.cache.write_bytes((canonical(static.empty_cache())+"\n").encode("utf8"))
        self.digest=hashlib.sha256(self.profile.encode("utf8")).hexdigest()
        self.cfg["source"]["profile_sha256"]=self.digest
        self.user={"character":{"class":"mage","spec":"frost"},
                   "target":{"ilevel":334,"final_T":None},
                   "special_items":[],
                   "embellishments":[{"slot":"head","item_id":239652}],
                   "oil_hands":[]}
        self.future="e"*64
        binary_sha=hashlib.sha256(self.binary.read_bytes()).hexdigest()
        cache_sha=hashlib.sha256(self.cache.read_bytes()).hexdigest()
        self.computed={
            "schema":"v433_v098_selected_user_physical_budget_preflight_v1",
            "status":"B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
            "fresh_installed_v212_source_reused":True,
            "final_source_identity_sha256":"d"*64,
            "source_profile_sha256":self.digest,
            "profile_simc":self.profile,
            "scenario_source_only":self.cfg,
            "selected_fillers_source_only":[],
            "selected_weapon_layout_source_only":"single_two_hand",
            "v096_typed_input_unadmitted":{
                "scenario":self.cfg,"base_B":3150,
                "final_T":3150,"flask_F":self.flask},
            "seed_targets_B_unadmitted":[{
                "crit_rating":750,"haste_rating":800,
                "mastery_rating":800,"versatility_rating":800},{
                "crit_rating":850,"haste_rating":700,
                "mastery_rating":800,"versatility_rating":800}],
            "budget_preflight":{
                "installed_v212_manifest_sha256":self.doc["manifest_sha256"],
                "base_B":3150,"final_T":3150,
                "fixed_O":self.doc["official_O"],
                "selected_budget_identity_sha256":"7"*64},
            "bound_source_identity":{"static_cache_content_sha256":cache_sha},
            "v096_selected_source_only_preflight":{
                "base_B":3150,"final_T":3150,
                "static_cache_content_sha256":cache_sha,
                "flask_F":self.flask,"fixed_O":self.doc["official_O"]},
            "v435_future_v106_session_key_unadmitted":{
                "identity_sha256":self.future,
                "session_key_preview":self.key,
                "full_session_identity":{"simc_binary_sha256":binary_sha,
                    "simc_revision":self.doc["simc_revision"],
                    "static_cache_sha256":cache_sha},
                "identity_components":{"native_binary_sha256":binary_sha,
                    "simc_revision":self.doc["simc_revision"],
                    "selected_static_cache_content_sha256":cache_sha},
                "native_execution_authorized":False,
                "runtime_manifest_created":False,
                "session_folder_created":False},
        }
        self.env={"source_compilation":{
            "verified_environment_install":{
                "stage_output_path":str(self.installed),
                "manifest_sha256":self.doc["manifest_sha256"]},
            "v098_source_only_profile_inputs_unadmitted":{
                "oil_by_hand":{}}}}
        self.replay={"schema":"v436_selected_fresh_v098_replay_v1",
                     "user":self.user,"environment_result":self.env,
                     "season_controls":None,
                     "selected_final_source_sha256":"d"*64,
                     "selected_v435_identity_sha256":self.future}
        self.receipt=self.folder/"v436_selected_source_replay.json"
        # v098 seals UTF-8 LF bytes, not platform-translated text.
        self.receipt.write_bytes((canonical(self.replay)+"\n").encode("utf8"))
        self.season={
            "schema":entry.SELECTED_FRESH_SEASON_SCHEMA,
            "installed_environment_path":str(self.installed),
            "installed_manifest_sha256":self.doc["manifest_sha256"],
            "selected_replay_file":self.receipt.name,
            "selected_replay_sha256":hashlib.sha256(
                self.receipt.read_bytes()).hexdigest(),
            "oil_by_hand":{},
            "selected_v435_identity_sha256":self.future}
        self.args={
            "manifest_path":self.folder/"manifest.json",
            "season":self.season,
            "revision":self.doc["simc_revision"],
            "user_scenario":self.cfg,
            "flask_F":self.flask,"oil_hands":[],
            "profile":self.profile,"fillers":[],
            "cache_path":self.cache,
            "binary":self.binary,
            "seed_targets":self.computed["seed_targets_B_unadmitted"],
            "weapon_layout":"single_two_hand"}

    def invoke(self):
        with (mock.patch.object(coordinator,
             "find_verified_installed_season_environment",
             return_value=self.attested) as v217,
              mock.patch.object(bootstrap,"preview_from_environment_build",
                                return_value=self.computed) as replayer):
            result=entry._admitted_selected_fresh_source(**self.args)
        return result,v217,replayer

    def test_v217_installed_owner_and_v098_replay_rebind_selected_budget(self):
        result,v217,replayer=self.invoke()
        self.assertEqual(result["season_budget"]["base_B"],3150)
        self.assertEqual(result["season_budget"]["final_T"],3150)
        self.assertTrue(result["fresh_selected_v436_admitted"])
        self.assertEqual(result["selected_session_identity_sha256"],self.future)
        self.assertEqual(result["selected_native_binary_sha256"],
                         hashlib.sha256(self.binary.read_bytes()).hexdigest())
        self.assertEqual(result["season_source_identity"][
            "environment_build_receipt_sha256"],self.doc["manifest_sha256"])
        v217.assert_called_once()
        self.assertEqual(replayer.call_count,1)
        self.assertEqual(replayer.call_args.kwargs[
            "selected_static_cache_path"],self.cache)
        self.assertFalse((self.folder/"V094_RESULT.json").exists())

    def test_joint_replay_transfers_original_preflight_and_checked_cache_once(self):
        intent={"flask":"locked","crafted":{}}
        self.user[entry.JOINT_FIELD]=intent
        self.computed["seed_targets_B_unadmitted"]=[]
        self.args["seed_targets"]=[]
        self.receipt.write_bytes((canonical(self.replay)+"\n").encode("utf8"))
        self.season["selected_replay_sha256"]=hashlib.sha256(self.receipt.read_bytes()).hexdigest()
        parsed=json.loads(self.cache.read_bytes())
        def replay(*args,**kwargs):
            kwargs["_selected_cache_consumer"](self.cache.resolve(),
                hashlib.sha256(self.cache.read_bytes()).hexdigest(),parsed)
            return self.computed
        with mock.patch.object(coordinator,"find_verified_installed_season_environment",
                              return_value=self.attested), \
             mock.patch.object(bootstrap,"preview_from_environment_build",side_effect=replay) as preview:
            out=entry._admitted_selected_fresh_source(**self.args,_reuse_verified_cache=True,
                                                      _joint_intent=intent)
            self.assertIs(out["_joint_selected_preflight"],self.computed)
            self.assertIs(out["_selected_runtime_cache"],parsed)
            self.assertEqual(out["_joint_original_scenario"],self.cfg)
            preview.assert_called_once()
            with self.assertRaisesRegex(entry.EntryBlocked,"JOINT_SELECTED_REPLAY_INTENT_DRIFT"):
                entry._admitted_selected_fresh_source(**self.args,_reuse_verified_cache=True,
                    _joint_intent={"flask":"auto","crafted":{}})
            self.assertEqual(preview.call_count,1)

    def test_v1078_replay_preserves_old_identity_only_for_code_fingerprint_change(self):
        # Real historical identity comparison at the v096 admission
        # boundary. Upstream v098 physical proof is the existing fixture.
        import v106_user_session_controller as sessions
        import v218_v098_profile_stage_adapter as stage
        def sha(value):
            return sessions.sha(sessions.canonical(value).encode("utf8"))
        def make(code,**changes):
            fingerprint={"schema":stage.SCHEMA,"stage_id":stage.STAGE_ID,
                "stage_version":stage.STAGE_VERSION,"code_sha256":code*64,
                "code_module_count":80,"data_fingerprints":{"catalog":{"sha256":"a"*64,"size":1}},
                "mode":{"current_season_product":True}}
            fingerprint["identity_sha256"]=sha(fingerprint)
            base={"schema":sessions.SCHEMA,"user":self.user,
                "simc_binary_sha256":hashlib.sha256(self.binary.read_bytes()).hexdigest(),
                "simc_revision":self.args["revision"],
                "static_cache_sha256":hashlib.sha256(self.cache.read_bytes()).hexdigest(),
                "profile_stage":fingerprint,**changes}
            payload={"schema":"v435_selected_fresh_session_key_preview_v1",
                "v106_original_session_identity_sha256":sha(base),
                "v434_final_source_identity_sha256":self.computed["final_source_identity_sha256"],
                "v434_source_profile_sha256":self.digest,
                "selected_budget_identity_sha256":"7"*64,
                "native_binary_sha256":base["simc_binary_sha256"],
                "simc_revision":base["simc_revision"]}
            full={**base,"v435_selected_source_identity":payload}
            return {"identity_sha256":sha(full),"session_key_preview":sha(full)[:20],
                    "full_session_identity":full,"identity_components":payload}
        original=make("b")
        old_folder=self.folder
        self.folder=self.root/original["session_key_preview"]/"generated"
        self.folder.parent.mkdir()
        old_folder.rename(self.folder)
        self.receipt=self.folder/self.receipt.name
        identity=self.folder.parent/"V106_SESSION_IDENTITY.json"
        identity.write_bytes((canonical(original["full_session_identity"])+"\n").encode("utf8"))
        self.future=original["identity_sha256"]
        self.replay["selected_v435_identity_sha256"]=self.future
        self.receipt.write_bytes((canonical(self.replay)+"\n").encode("utf8"))
        self.season.update(selected_replay_sha256=hashlib.sha256(
            self.receipt.read_bytes()).hexdigest(),selected_v435_identity_sha256=self.future)
        self.args["manifest_path"]=self.folder/"manifest.json"
        self.computed["v435_future_v106_session_key_unadmitted"]=original
        before,_,_=self.invoke()
        saved={p:p.read_bytes() for p in (identity,self.receipt)}
        current=make("c")
        self.assertNotEqual(original["identity_sha256"],current["identity_sha256"])
        self.computed["v435_future_v106_session_key_unadmitted"]=current
        after,_,_=self.invoke()
        self.assertEqual(before,after)
        self._stage_selected_longrun()
        staged,_,_=self.invoke()
        self.assertEqual(staged,before)
        self.assertEqual(saved,{p:p.read_bytes() for p in saved})
        # A code change does not excuse changed source data or binary.
        for changed in (make("c",simc_binary_sha256="0"*64),
                        make("c",static_cache_sha256="0"*64)):
            self.computed["v435_future_v106_session_key_unadmitted"]=changed
            with self.assertRaisesRegex(entry.EntryBlocked,"EFFECTIVE_SESSION_DRIFT"):
                self.invoke()
        self.computed["v435_future_v106_session_key_unadmitted"]=current
        identity.write_bytes(saved[identity]+b" ")
        # Whitespace is not a change in canonical identity; semantic drift is.
        old=json.loads(saved[identity])
        old["simc_revision"]="different"
        identity.write_bytes((canonical(old)+"\n").encode("utf8"))
        with self.assertRaisesRegex(entry.EntryBlocked,"HISTORICAL_SESSION_SHA_DRIFT"):
            self.invoke()
        identity.write_bytes(saved[identity])
        self.computed["final_source_identity_sha256"]="0"*64
        with self.assertRaisesRegex(entry.EntryBlocked,"RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET"):
            self.invoke()

    def test_recomputed_binary_proof_must_bind_digest_and_revision(self):
        future=self.computed["v435_future_v106_session_key_unadmitted"]
        for field,value in (("native_binary_sha256","0"*64),
                            ("simc_revision","other-revision")):
            with self.subTest(field=field):
                saved=future["identity_components"][field]
                future["identity_components"][field]=value
                with self.assertRaisesRegex(entry.EntryBlocked,
                                           "SELECTED_REPLAY_BINARY_IDENTITY_DRIFT"):
                    self.invoke()
                future["identity_components"][field]=saved

    def test_joint_replay_propagates_signed_e_and_requires_exact_profile(self):
        # The v098 replayer remains the authority; exercise the real v436
        # admission boundary with its synthetic recomputed proof.
        line=next(x for x in self.profile.splitlines() if x.startswith("head="))
        fields=line.split("=",1)[1].split(",")
        item_id=int(next(x[3:] for x in fields if x.startswith("id=")))
        self.assertFalse(any(x.startswith(("enchant=","enchant_id=")) for x in fields))
        profile=self.profile.replace(line,line+",enchant_id=90001",1)
        digest=hashlib.sha256(profile.encode("utf8")).hexdigest()
        self.cfg["source"]["profile_sha256"]=digest
        self.args["profile"]=profile
        self.computed.update(profile_simc=profile,source_profile_sha256=digest)
        self.user["selected_season_enchants"]={"head":90001}
        E={s:30 if s=="haste_rating" else 0 for s in scenario.STATS}
        signed={"identity_sha256":"1"*64,"selected":[{
            "slot":"head","item_id":item_id,"enchant_id":90001,
            "selected_identity_sha256":"2"*64,
            "chmv_budget_receipt_sha256":"3"*64}]}
        self.computed["budget_preflight"].update(
            selected_signed_enchants=signed,fixed_E=E)
        self.computed["v096_selected_source_only_preflight"]["fixed_E"]=E
        self.receipt.write_bytes((canonical(self.replay)+"\n").encode("utf8"))
        self.season["selected_replay_sha256"]=hashlib.sha256(
            self.receipt.read_bytes()).hexdigest()
        result,_,_=self.invoke()
        self.assertEqual(result["signed_installed_E"],E)
        self.assertEqual(result["signed_installed_E_identity_sha256"],"1"*64)
        self.assertEqual(result["joint_signed_enchants"]["choice"],{"head":90001})
        # A missing exact ID cannot be accepted even if other replay fields match.
        signed["selected"][0]["item_id"]+=1
        with self.assertRaisesRegex(entry.EntryBlocked,"FINAL_PROFILE_TOKEN_DRIFT"):
            self.invoke()
        signed["selected"][0]["item_id"]-=1
        self.computed["budget_preflight"].pop("selected_signed_enchants")
        with self.assertRaisesRegex(entry.EntryBlocked,"REPLAY_PROOF_REQUIRED"):
            self.invoke()

    def test_modified_replay_bytes_rejected_before_rebuilding(self):
        self.receipt.write_bytes(self.receipt.read_bytes()+b"\n")
        with self.assertRaisesRegex(entry.EntryBlocked,"REPLAY_BYTES_SHA_CHANGED"):
            self.invoke()

    def test_replay_origin_drift_is_rejected(self):
        self.computed["final_source_identity_sha256"]="0"*64
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET"):
            self.invoke()

    def test_installed_receipt_drift_not_accepted_by_replay(self):
        self.season["installed_manifest_sha256"]="9"*64
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "INSTALLED_MANIFEST_IDENTITY"):
            self.invoke()

    def test_bare_user_supplied_oil_without_v212_source_fails(self):
        self.season["oil_by_hand"]={"main_hand":{
            "physical_item_id":11,"simc_input_token":"main_hand:fake",
            "static_CHMV_vector":{"crit_rating":0,"haste_rating":16,
                "mastery_rating":0,"versatility_rating":0}}}
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "SAME_INSTALLED_F_O_B_T"):
            self.invoke()

    def test_changed_seed_or_weapon_layout_fails_before_native(self):
        self.args["seed_targets"]=[]
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET"):
            self.invoke()
        self.args["seed_targets"]=self.computed["seed_targets_B_unadmitted"]
        self.args["weapon_layout"]="dual_two_hand"
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET"):
            self.invoke()

    def test_changing_session_folder_disallows_old_v106_key(self):
        self.args["manifest_path"]=(
            self.root/("a"*20)/"generated"/"manifest.json")
        with self.assertRaisesRegex(entry.EntryBlocked,
                                    "SEPARATE_FUTURE_SESSION_FOLDER"):
            # Need a valid replay at the newly supplied location.
            alt=self.args["manifest_path"].parent
            alt.mkdir(parents=True)
            (alt/self.receipt.name).write_bytes(self.receipt.read_bytes())
            self.invoke()

    def _stage_selected_longrun(self):
        # Same layout as v291: only runtime budget differs, no duplicate v436.
        self.cfg["runtime"]["max_native_calls"]=6
        original={"profile_simc":"profile.simc","scenario_json":"scenario.json",
                  "fillers_json":"fillers.json","static_cache_json":str(self.cache),
                  "native_binary":str(self.binary),"output_dir":"simc_results",
                  "cancel_file":"CANCEL",entry.SELECTED_FRESH_SEASON_FIELD:self.season}
        (self.folder/"manifest.json").write_bytes((canonical(original)+"\n").encode("utf8"))
        (self.folder/"scenario.json").write_bytes((canonical(self.cfg)+"\n").encode("utf8"))
        stage=self.folder/"v291_longrun_12"
        stage.mkdir()
        manifest=stage/"manifest.json"
        manifest.write_bytes((canonical(original)+"\n").encode("utf8"))
        expanded=copy.deepcopy(self.cfg)
        expanded["runtime"]["max_native_calls"]=12
        (stage/"scenario.json").write_bytes((canonical(expanded)+"\n").encode("utf8"))
        self.args.update(manifest_path=manifest,user_scenario=expanded)
        return stage

    def test_longrun_reuses_original_replay_and_preserves_selected_identity(self):
        original,_,_=self.invoke()
        stage=self._stage_selected_longrun()
        staged,_,replayer=self.invoke()
        self.assertEqual(original,staged)
        self.assertEqual(replayer.call_args.args[1],self.folder)
        self.assertFalse((stage/self.receipt.name).exists())

    def test_actual_v291_stage_writer_reuses_original_v436(self):
        import v291_durable_multiscale_native_runner as durable
        # Reuse the same original verified-source fixture; remove the
        # hand-authored child so actual v291 must produce its own stage.
        stage=self._stage_selected_longrun()
        for path in stage.iterdir():
            path.unlink()
        stage.rmdir()
        original_manifest=json.loads((self.folder/"manifest.json").read_bytes())
        original_manifest["native_limit"]=6
        (self.folder/"manifest.json").write_bytes(
            (canonical(original_manifest)+"\n").encode("utf8"))
        (self.folder/"profile.simc").write_bytes(self.profile.encode("utf8"))
        (self.folder/"fillers.json").write_bytes(b"[]\n")
        plan={"base_B":3150,"fixed_O":self.doc["official_O"],"final_T":3150,
              "source_profile_sha256":self.digest,"budget_source":"selected",
              "binary_sha256":hashlib.sha256(self.binary.read_bytes()).hexdigest(),
              "scenario_digest":"original"}
        ready={"manifest":original_manifest,"plan":plan,
               "paths":{"scenario_json":self.folder/"scenario.json",
                        "profile_simc":self.folder/"profile.simc",
                        "fillers_json":self.folder/"fillers.json",
                        "static_cache_json":self.cache,"native_binary":self.binary}}
        def verify_child(path):
            cfg=json.loads((path.parent/"scenario.json").read_bytes())
            self.args.update(manifest_path=path,user_scenario=cfg)
            verified,_,replayer=self.invoke()
            self.assertEqual(verified["selected_session_identity_sha256"],self.future)
            self.assertEqual(replayer.call_args.args[1],self.folder)
            return {"plan":dict(plan,scenario_digest="expanded"),
                    "context":{"bundle":{"prepared":{"scenario":{"scenario":cfg}}}}}
        _,manifest=durable.stage_extended_manifest(
            ready,self.folder/"manifest.json",12,source_loader=verify_child)
        self.assertEqual(manifest,stage/"manifest.json")
        self.assertFalse((stage/self.receipt.name).exists())

    def test_fresh_selected_stage_establishes_only_after_one_exact_replay(self):
        import v293_local_longrun_session as local
        import v291_durable_multiscale_native_runner as durable
        # Actual v436 input writer and original-owner verification; the
        # upstream installed source and downstream context are synthetic.
        with (mock.patch.object(bootstrap,"preview_from_environment_build",
                                return_value=self.computed),
              mock.patch.object(bootstrap.entry,"run_manifest",
                return_value={"budget_source":
                    "ADMITTED_SELECTED_FRESH_SEASON_B8_V436",
                    "base_B":3150,"final_T":3150,
                    "source_profile_sha256":self.digest,
                    "selected_v435_identity_sha256":self.future})):
            bootstrap.materialize_selected_verified_environment(
                user=self.user,folder=self.folder,binary=self.binary,
                revision=self.doc["simc_revision"],
                environment_result=self.env,selected_static_cache_path=self.cache)
        folder=self.folder.parent
        parent=self.folder/"manifest.json"
        original=entry.read_object(parent)
        cfg=entry.read_object(self.folder/"scenario.json")
        cfg["runtime"]["max_native_calls"]=6
        self.cfg=cfg
        self.computed["v096_typed_input_unadmitted"]["scenario"]=cfg
        (self.folder/"scenario.json").write_bytes((canonical(cfg)+"\n").encode("utf8"))
        paths={k:entry.path_for(parent.parent,original[k]) for k in (
            "profile_simc","scenario_json","fillers_json","static_cache_json","native_binary")}
        expected=durable._extended_manifest_inputs(original,paths,12)
        stage=local.stage_path(folder,12)
        raw_replay=self.receipt.read_bytes()
        def load_staged(path,**kwargs):
            self.assertEqual(path,stage/"manifest.json")
            self.args.update(manifest_path=path,user_scenario=entry.read_object(path.parent/"scenario.json"))
            verified,_,replayer=self.invoke()
            self.assertEqual(verified["selected_session_identity_sha256"],self.future)
            replayer.assert_called_once()
            return {"plan":{"budget_source":"ADMITTED_SELECTED_FRESH_SEASON_B8_V436",
                            "selected_source_replay_recomputed_at_native_entry":True},
                    "paths":{"output_dir":stage/"simc_results","cancel_file":stage/"CANCEL"},
                    "context":{"identity":{"scout_iterations":local.DEFAULT_SCOUT_ITERATIONS},
                        "bundle":{"prepared":{"scenario":{"scenario":self.args["user_scenario"]}}}}}
        with mock.patch.object(entry,"source",side_effect=load_staged) as load:
            self.receipt.write_bytes(raw_replay+b"\n")
            with self.assertRaisesRegex(entry.EntryBlocked,"REPLAY_BYTES_SHA_CHANGED"):
                local.establish(folder,12)
            self.assertFalse(stage.exists())
            self.assertFalse(local.config_path(folder).exists())
            load.assert_called_once_with(stage/"manifest.json")
            self.receipt.write_bytes(raw_replay)
            load.reset_mock()
            out=local.establish(folder,12)
            load.assert_called_once_with(stage/"manifest.json")
            self.assertEqual({p.name:p.read_bytes() for p in stage.iterdir()},expected)
            self.assertEqual(local.config(folder)["native_budget"],12)
            self.assertEqual(local.config(folder)["scout_iterations"],local.DEFAULT_SCOUT_ITERATIONS)
            self.assertEqual(local.prepare(folder,12),out)
            self.assertEqual(load.call_count,2)

    def test_established_selected_stage_replays_once_and_rejects_copy_drift(self):
        import v293_local_longrun_session as local
        import v291_durable_multiscale_native_runner as durable
        # Actual original v436 writer supplies its canonical manifest and
        # exact profile/scenario/fillers. Source owners are synthetic as in
        # this fixture, but the staged v096 selected replay is real.
        with (mock.patch.object(bootstrap,"preview_from_environment_build",
                                return_value=self.computed),
              mock.patch.object(bootstrap.entry,"run_manifest",
                return_value={"budget_source":
                    "ADMITTED_SELECTED_FRESH_SEASON_B8_V436",
                    "base_B":3150,"final_T":3150,
                    "source_profile_sha256":self.digest,
                    "selected_v435_identity_sha256":self.future})):
            bootstrap.materialize_selected_verified_environment(
                user=self.user,folder=self.folder,binary=self.binary,
                revision=self.doc["simc_revision"],
                environment_result=self.env,selected_static_cache_path=self.cache)
        parent=self.folder/"manifest.json"
        original=json.loads(parent.read_bytes())
        cfg=json.loads((self.folder/"scenario.json").read_bytes())
        cfg["runtime"]["max_native_calls"]=6
        self.cfg=cfg
        self.computed["v096_typed_input_unadmitted"]["scenario"]=cfg
        (self.folder/"scenario.json").write_bytes((canonical(cfg)+"\n").encode("utf8"))
        paths={k:entry.path_for(parent.parent,original[k]) for k in (
            "profile_simc","scenario_json","fillers_json","static_cache_json","native_binary")}
        stage=local.stage_path(self.folder.parent,12)
        stage.mkdir()
        for name,raw in durable._extended_manifest_inputs(original,paths,12).items():
            (stage/name).write_bytes(raw)
        config={"schema":local.SCHEMA,"native_budget":12,
                "manifest_sha256":local.source_identity(self.folder.parent)}
        local.config_path(self.folder.parent).write_text(json.dumps(config),"utf8")
        # Test actual v436 replay/original-owner binding; synthetic downstream
        # context avoids pretending this fixture is a fully admitted Native run.
        def load_staged(path,**kwargs):
            if "_prepare_timing" in kwargs:kwargs["_prepare_timing"]("V096_SOURCE_BEGIN")
            self.args.update(manifest_path=path,user_scenario=entry.read_object(path.parent/"scenario.json"))
            verified,_,replayer=self.invoke()
            self.assertEqual(verified["selected_session_identity_sha256"],self.future)
            replayer.assert_called_once()
            return {"plan":{"budget_source":"ADMITTED_SELECTED_FRESH_SEASON_B8_V436",
                            "selected_source_replay_recomputed_at_native_entry":True},
                    "paths":{"output_dir":stage/"simc_results","cancel_file":stage/"CANCEL"},
                    "context":{"identity":{"scout_iterations":35},
                        "bundle":{"prepared":{"scenario":{"scenario":self.args["user_scenario"]}}}}}
        with mock.patch.object(entry,"source",side_effect=load_staged) as load:
            out=local.prepare(self.folder.parent,12)
            load.assert_called_once_with(stage/"manifest.json")
            self.assertEqual(out["context"]["identity"]["scout_iterations"],35)
            marks=[]
            self.assertEqual(local.prepare(self.folder.parent,12,_prepare_timing=marks.append),out)
            self.assertEqual(marks,["V293_CONFIG_VERIFIED","V293_STAGED_BYTES_VERIFIED",
                                    "V096_SOURCE_BEGIN","V293_SCOUT_REBIND_BEGIN"])
            self.assertEqual(load.call_count,2)
            # Even a semantically equivalent but changed original/child
            # file must fail the same byte comparison as the original writer.
            for file in (self.folder/"profile.simc",stage/"fillers.json",
                         stage/"scenario.json",stage/"manifest.json"):
                raw=file.read_bytes()
                file.write_bytes(raw+b"\n")
                with self.assertRaisesRegex(durable.LongRunBlocked,
                                            "LONGRUN_STAGED_SESSION_SOURCE_DRIFT"):
                    local.prepare(self.folder.parent,12)
                file.write_bytes(raw)
            self.assertEqual(load.call_count,2)
            # Original replay mutation cannot ride the stage-copy shortcut.
            self.receipt.write_bytes(self.receipt.read_bytes()+b"\n")
            with self.assertRaisesRegex(entry.EntryBlocked,"REPLAY_BYTES_SHA_CHANGED"):
                local.prepare(self.folder.parent,12)
            self.assertEqual(load.call_count,3)

    def test_longrun_rejects_any_non_cap_runtime_change(self):
        self._stage_selected_longrun()
        self.args["user_scenario"]["runtime"]["scout_iterations"]+=1
        with self.assertRaisesRegex(entry.EntryBlocked,"ONLY_RUNTIME_CAP_MAY_CHANGE"):
            self.invoke()

    def test_longrun_rejects_changed_parent_replay_and_manifest(self):
        stage=self._stage_selected_longrun()
        self.receipt.write_bytes(self.receipt.read_bytes()+b"\n")
        with self.assertRaisesRegex(entry.EntryBlocked,"REPLAY_BYTES_SHA_CHANGED"):
            self.invoke()
        self.receipt.write_bytes((canonical(self.replay)+"\n").encode("utf8"))
        manifest=stage/"manifest.json"
        changed=json.loads(manifest.read_text("utf8"))
        changed["output_dir"]="other"
        manifest.write_bytes((canonical(changed)+"\n").encode("utf8"))
        with self.assertRaisesRegex(entry.EntryBlocked,"LONGRUN_MANIFEST_SOURCE_DRIFT"):
            self.invoke()

    def test_writer_creates_only_source_locked_manifest_and_plan(self):
        future=self.computed["v435_future_v106_session_key_unadmitted"]
        with (mock.patch.object(bootstrap,"preview_from_environment_build",
              return_value={**self.computed,
                 "v435_future_v106_session_key_unadmitted":future}) as preview,
              mock.patch.object(bootstrap.entry,"run_manifest",
              return_value={"budget_source":
                  "ADMITTED_SELECTED_FRESH_SEASON_B8_V436",
                  "base_B":3150,"final_T":3150,
                  "source_profile_sha256":self.digest,
                  "selected_v435_identity_sha256":self.future}) as run):
            result=bootstrap.materialize_selected_verified_environment(
                user=self.user,folder=self.folder,binary=self.binary,
                revision=self.doc["simc_revision"],
                environment_result=self.env,
                selected_static_cache_path=self.cache)
        self.assertEqual(result["status"],
            "READY_SELECTED_SOURCE_LOCKED_V096_MANIFEST_ZERO_NATIVE")
        self.assertEqual(result["new_native_calls"],0)
        self.assertEqual(preview.call_count,1)
        self.assertTrue(run.call_args.kwargs["plan_only"])
        manifest=json.loads((self.folder/"manifest.json").read_text())
        self.assertEqual(manifest["static_cache_json"],str(self.cache))
        self.assertIn(entry.SELECTED_FRESH_SEASON_FIELD,manifest)
        self.assertTrue((self.folder/"profile.simc").is_file())
        self.assertTrue((self.folder/"v436_selected_source_replay.json").is_file())
        # Use the original v096 source dispatcher and selected replay boundary.
        # The synthetic upstream v435 stand-in hashes the actual test binary;
        # stop before downstream numeric preparation. Count only executable
        # reads, not other source verification or a Native execution.
        captured=[]
        def replay(*args,**kwargs):
            with self.binary.open("rb") as executable:
                digest=hashlib.file_digest(executable,"sha256").hexdigest()
            self.assertEqual(digest,future["identity_components"]["native_binary_sha256"])
            raw=self.cache.read_bytes()
            cache=static.check_cache(json.loads(raw))
            captured.append(cache)
            kwargs["_selected_cache_consumer"](
                self.cache.resolve(),hashlib.sha256(raw).hexdigest(),cache)
            return self.computed
        with (mock.patch.object(coordinator,
                "find_verified_installed_season_environment",return_value=self.attested),
              mock.patch.object(bootstrap,"preview_from_environment_build",side_effect=replay),
              mock.patch.object(entry.hashlib,"file_digest",wraps=hashlib.file_digest) as hashed,
              mock.patch.object(entry.item_cache,"load",side_effect=AssertionError(
                  "NO_DUPLICATE_CACHE_LOAD")),
              mock.patch.object(entry.oil_adapter,"prepare",
                               side_effect=RuntimeError("STOP_BEFORE_NUMERIC_PREP")) as prep):
            marks=[]
            with self.assertRaisesRegex(RuntimeError,"STOP_BEFORE_NUMERIC_PREP"):
                entry.source(self.folder/"manifest.json",_prepare_timing=marks.append)
            self.assertEqual(marks,["V096_SOURCE_BEGIN","V217_INSTALLED_VERIFY_BEGIN",
                "V217_INSTALLED_VERIFY_END","V098_SELECTED_PREVIEW_BEGIN",
                "V098_SELECTED_PREVIEW_END","V091_RUNTIME_PREPARE_BEGIN"])
            binary_reads=[call for call in hashed.call_args_list
                          if pathlib.Path(call.args[0].name)==self.binary]
            self.assertEqual(len(binary_reads),1)
            self.assertIs(prep.call_args.args[3],captured[0])
            # Exercise the real source dispatcher with a plan-local parse
            # memo, preserving exact replay verification and cache binding.
            memo=bootstrap._SelectedPreparationItemMetadata()
            with mock.patch.object(bootstrap,"preview_from_environment_build",
                    side_effect=replay) as selected:
                with self.assertRaisesRegex(RuntimeError,"STOP_BEFORE_NUMERIC_PREP"):
                    entry.source(self.folder/"manifest.json",_plan_replay_item_metadata=memo)
                self.assertIs(selected.call_args.kwargs["_plan_replay_item_metadata"],memo)
                with self.assertRaisesRegex(RuntimeError,"STOP_BEFORE_NUMERIC_PREP"):
                    entry.source(self.folder/"manifest.json")
                self.assertNotIn("_plan_replay_item_metadata",selected.call_args.kwargs)
                self.assertIs(prep.call_args.args[3],captured[-1])
            # A changed cache identity or missing callback cannot reach runtime.
            prep.reset_mock()
            for owner,field in (
                (self.computed["bound_source_identity"],"static_cache_content_sha256"),
                (self.computed["v096_selected_source_only_preflight"],"static_cache_content_sha256"),
                (future["full_session_identity"],"static_cache_sha256"),
                (future["identity_components"],"selected_static_cache_content_sha256")):
                old=owner[field]
                owner[field]="0"*64
                with self.assertRaisesRegex(entry.EntryBlocked,"SELECTED_REPLAY_CACHE_IDENTITY_DRIFT"):
                    entry.source(self.folder/"manifest.json")
                owner[field]=old
            prep.assert_not_called()
            with mock.patch.object(bootstrap,"preview_from_environment_build",
                                   return_value=self.computed) as missing:
                blocked_marks=[]
                with self.assertRaisesRegex(entry.EntryBlocked,"SELECTED_REPLAY_CACHE_IDENTITY_DRIFT"):
                    entry.source(self.folder/"manifest.json",_prepare_timing=blocked_marks.append)
                self.assertIn("_prepare_timing",missing.call_args.kwargs)
                self.assertNotIn("V091_RUNTIME_PREPARE_BEGIN",blocked_marks)
                self.assertEqual(blocked_marks[-1],"V098_SELECTED_PREVIEW_END")
            prep.assert_not_called()

    def test_writer_rejects_legacy_session_folder_without_writes(self):
        with mock.patch.object(bootstrap,"preview_from_environment_build",
                               return_value=self.computed):
            wrong=self.root/("a"*20)/"generated"
            with self.assertRaisesRegex(
                bootstrap.UserScenarioBlocked,
                "SOURCE_REPLAY_OR_SESSION_ID_REQUIRED"):
                bootstrap.materialize_selected_verified_environment(
                    user=self.user,folder=wrong,binary=self.binary,
                    revision=self.doc["simc_revision"],
                    environment_result=self.env,
                    selected_static_cache_path=self.cache)
            self.assertFalse(wrong.exists())

from tests.test_v230_simc_item_metadata import synthetic_item_data,BUILD,OLD,REVISION
from tests.test_v229_simc_only_source_seed import raw_sources
import joint_static_recipe_source as recipe
import joint_static_options as options
import v217_stage_execution_engine as stages
import v229_simc_only_source_seed as seed
import v230_simc_item_metadata as item

class WorkerObservationConnection(unittest.TestCase):
    def test_actual_source_dispatch_reuses_only_independent_auto_selected_observation(self):
        f=SelectedV436Receipt();f.setUp();self.addCleanup(f.doCleanups)
        raw=synthetic_item_data()
        root=f.root/('wago_'+BUILD);root.mkdir()
        data=raw_sources();data['item_data.inc']=raw
        doc=seed.inventory(data,simc_revision=REVISION,expected_build=BUILD,
            previous_game_build=OLD,expected_git_blob={k:seed.git_blob(v) for k,v in data.items()})
        data[seed.RECEIPT]=json.dumps(doc).encode();outputs={k:'source/v256_full_pinned_simc/'+k for k in data}
        def execute():
            for k,v in data.items():stages._atomic_write(root/outputs[k],v)
        stages.execute_stage(root=root,stage_id='fresh-v229-full-item-data-for-one-spec',
            stage_version='v229-reuse-three-download-one-v1',inputs={},outputs=outputs,execute=execute)
        source=root/'source/v256_full_pinned_simc'
        with mock.patch.object(recipe,'_GEOMETRY_PROJECTIONS',recipe._ProjectionMemo()):
            expected=recipe.read_selected_geometry(root,BUILD,[9001,9012])
        observed=item.from_seed(directory=source,item_ids=[9001,9012,99999],allow_missing=True)
        f.computed['seed_targets_B_unadmitted']=[]
        f.args['seed_targets']=[]
        identity={'simc_binary_sha256':hashlib.sha256(f.binary.read_bytes()).hexdigest(),
                  'fresh_v212_installed_manifest_sha256':f.doc['manifest_sha256']}
        (f.folder/'profile.simc').write_text(f.profile,encoding='utf8')
        (f.folder/'scenario.json').write_text(canonical(f.cfg),encoding='utf8')
        (f.folder/'fillers.json').write_text('[]',encoding='utf8')
        manifest={'schema':entry.SCHEMA,'profile_simc':'profile.simc','scenario_json':'scenario.json',
            'fillers_json':'fillers.json','static_cache_json':str(f.cache),'weapon_layout':'single_two_hand',
            'oil_hands':[],'flask_F':f.flask,'seed_targets_B':[],'native_binary':str(f.binary),
            'native_revision':f.doc['simc_revision'],'output_dir':'results','scouts':1,'material_scouts':1,
            'native_limit':6,'step':100,'cancel_file':'CANCEL',entry.SELECTED_FRESH_SEASON_FIELD:f.season}
        parsed=json.loads(f.cache.read_bytes())
        for mode,parent,want in [('auto',False,True),('auto',True,False),('locked',False,False)]:
            with self.subTest(mode=mode,parent=parent):
                intent={'flask':'locked','crafted':{'head':mode}}
                f.user[entry.JOINT_FIELD]=intent
                f.receipt.write_bytes((canonical(f.replay)+'\n').encode())
                f.season['selected_replay_sha256']=hashlib.sha256(f.receipt.read_bytes()).hexdigest()
                manifest[entry.JOINT_FIELD]=intent
                path=f.folder/'manifest.json';path.write_text(canonical(manifest),encoding='utf8')
                seen=[]
                def preview(*args,**kwargs):
                    kwargs['_selected_cache_consumer'](f.cache.resolve(),
                        hashlib.sha256(f.cache.read_bytes()).hexdigest(),parsed)
                    consumer=kwargs.get('_selected_item_observation_consumer')
                    self.assertEqual(consumer is not None,want)
                    if consumer:
                        consumer(source,observed);seen.append(consumer.__self__)
                    return f.computed
                def allocate(**kwargs):
                    obs=kwargs.get('_item_observation')
                    self.assertEqual(obs is not None,want)
                    if want:self.assertIs(obs,seen[0])
                    with mock.patch.object(recipe,'_GEOMETRY_PROJECTIONS',recipe._ProjectionMemo()),mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan:
                        self.assertEqual(recipe.read_selected_geometry(root,BUILD,[9001,9012],_item_observation=obs),expected)
                        self.assertEqual(scan.call_count,0 if want else 1)
                    raise RuntimeError('STOP_AFTER_GEOMETRY')
                prepared={'approved_total':{'base_B':3150,'final_T':3150},
                    'oil':{'declared_O':f.doc['official_O']},'prepared':{'scenario':f.cfg}}
                with (mock.patch.object(entry,'_joint_session_user',return_value=(intent,identity)),
                      mock.patch.object(coordinator,'find_verified_installed_season_environment',return_value=f.attested),
                      mock.patch.object(bootstrap,'preview_from_environment_build',side_effect=preview),
                      mock.patch.object(entry.oil_adapter,'prepare',return_value=prepared),
                      mock.patch.object(entry.adaptive,'prepare',return_value={}),
                      mock.patch.object(options,'prepare_from_selected',side_effect=allocate)):
                    with self.assertRaisesRegex(RuntimeError,'STOP_AFTER_GEOMETRY'):
                        entry.source(path,**({'_plan_replay_item_metadata':bootstrap._SelectedPreparationItemMetadata()} if parent else {}))

    def test_preview_observation_requires_selected_replay_scope(self):
        env={'normal_build_entry':True,'zero_history_build':{'environment_ready':True},
             'source_compilation':{'verified_environment_install':{'environment_ready':True,
                 'environment_installed':True,'status':'FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY','stage_output_path':'unused'}}}
        user={'special_items':[{}]};consumer=mock.Mock()
        args=dict(environment_result=env,selected_static_cache_path='fixture',allow_existing_effect_refresh=False,
                  _selected_cache_consumer=lambda *a:None)
        expected=bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,**args)
        self.assertEqual(bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,
            **args,_selected_item_observation_consumer=consumer),expected)
        consumer.assert_not_called()
        for change in ({'allow_existing_effect_refresh':True},{'_selected_cache_consumer':None},
                       {'selected_static_cache_path':None},{'_defer_selected_session_key':True},
                       {'static_special_probe_only':True},{'_plan_replay_item_metadata':bootstrap._SelectedPreparationItemMetadata()}):
            with self.subTest(change=change),self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'B8_SELECTED_ITEM_OBSERVATION_SCOPE'):
                bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,
                    **(args|change),_selected_item_observation_consumer=consumer)

if __name__=="__main__":unittest.main()
