"""P3-CH: v269 exact SimC F/O delta, shared baseline, no double Native.

The process is mocked, but original v269.prepare/compare and real immutable
profile/json/log/receipts run, not mocked delta or self-declared fixed values.
"""
import json
import pathlib
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))

import v216_environment_build_coordinator as build
import v278_sealed_simc_consumable_native_pair as pair
from tests.test_v269_simc_chmv_effect_snapshot import PROFILE,report

REV="a"*40
FLASK="flask_of_the_magisters_2"
OIL="main_hand:thalassian_phoenix_oil_2"


class TwoNativeOptions(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)/"fresh_source"
        self.root.mkdir()
        self.profile=self.root/"representative_profile.simc"
        self.profile.write_text(PROFILE,encoding="utf8")
        self.binary=self.root/"simc_fake"
        self.binary.write_bytes(b"mocked binary, no actual SimC execution")
        self.commands=[]

    def execute(self,cmd,*,cwd,stdout,stderr,check,timeout):
        source=pathlib.Path(cmd[1]).read_text(encoding="utf8")
        self.commands.append(source)
        opts={}
        for key in ("flask","food","temporary_enchant"):
            lines=[row for row in source.splitlines()
                   if row.startswith(key+"=")]
            self.assertEqual(len(lines),1)
            opts[key]=lines[0].split("=",1)[1]
        self.assertTrue(all(opts[k]=="disabled" for k in
            ("food",) if opts["flask"]!= "disabled"))
        crit=2500
        haste=1300
        if opts["flask"]==FLASK:crit+=108
        if opts["temporary_enchant"]==OIL:
            crit+=16
            haste+=16
        dest=pathlib.Path(cwd)/"native.json"
        dest.write_bytes(report(opts,crit=crit,haste=haste))
        stdout.write(b"original SimC test stdout\n")
        return SimpleNamespace(returncode=0)

    def measure(self,kind="flask",token=FLASK,binary=None):
        return pair.measure(stage_root=self.root,
             source_profile_path=self.profile,
             binary=self.binary if binary is None else binary,
             simc_revision=REV,kind=kind,token=token)

    def test_original_v269_measure_first_two_native_second_zero(self):
        with mock.patch.object(pair.subprocess,"run",
                               side_effect=self.execute) as run:
            one=self.measure()
            two=self.measure()
        self.assertEqual(run.call_count,2)
        self.assertEqual(one["new_native_calls"],2)
        self.assertEqual(two["new_native_calls"],0)
        self.assertEqual(one["F_candidate_unadmitted"],108)
        self.assertEqual(one["static_CHMV_candidate"]["crit_rating"],108)
        self.assertFalse(one["quality_or_slot_verified"])
        self.assertFalse(one["budget_owner_verified"])
        self.assertFalse(one["environment_ready"])
        self.assertEqual(one["status"],
                 "SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED")
        self.assertEqual(len(two["native_case_receipts"]),2)
        self.assertTrue(all(v["cache_reused"]
                            for v in two["native_case_receipts"]))

    def linked_case(self,item_id,*,profile=None,original_G_sha="b"*64,
                    revision=REV,binary_sha=None):
        profile=profile or (
            'paladin="sample"\nspec=retribution\n'
            'head=sample,id=12345,ilevel=334,source=local\n'
            'chest=sample2,id=23456,ilevel=334,source=local\n')
        layout={"socket_counts":{"head":2,"chest":1},
                "special_slot":"head","special_gem_id":item_id,
                "ordinary_gem_ids":[240906,240907]}
        special={"item_id":item_id,"enchant_id":item_id+100}
        return build._linked_special_gem_native(
            root=self.root,socket_profile=profile,layout=layout,special=special,
            binary=self.binary,binary_sha=binary_sha or pair.file_sha(self.binary),
            revision=revision,game_build="12.2.0.99999",
            original_G_sha=original_G_sha)

    def execute_linked(self,cmd,*,cwd,stdout,stderr,check,timeout):
        # Real generated physical tokens and original v269/v046 comparison;
        # only the external SimC process is replaced by a deterministic fixture.
        source=pathlib.Path(cmd[1]).read_text(encoding="utf8")
        self.commands.append(source)
        gear={}
        for line in source.splitlines():
            slot,_,encoded=line.partition("=")
            if slot in ("head","chest"):
                gear[slot]={"encoded_item":encoded}
        raw=json.loads(report({}))
        raw["sim"]["players"][0]["gear"]=gear
        (pathlib.Path(cwd)/"native.json").write_text(json.dumps(raw),encoding="utf8")
        stdout.write(b"fixture linked gem static snapshot\n")
        return SimpleNamespace(returncode=0)

    def test_linked_special_shared_exact_baseline_across_choices(self):
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute_linked) as run:
            first=self.linked_case(240967)
            second=self.linked_case(240968)
            repeated=self.linked_case(240968)
            self.assertEqual(run.call_count,3)
            for result in (first,second,repeated):
                self.assertEqual(result["status"],"EXACT_LINKED_SPECIAL_STATIC_ZERO",result)
                self.assertTrue(result["exact_physical_gem_options_observed"])
            self.assertEqual([x["new_native_calls"] for x in (first,second,repeated)],[2,1,0])
            self.assertEqual(first["baseline_native_sha256"],second["baseline_native_sha256"])
            self.assertNotEqual(first["active_native_sha256"],second["active_native_sha256"])
            # Same bytes but changed original G authority or binary cannot
            # use the previously observed baseline or active measurement.
            changed_G=self.linked_case(240968,original_G_sha="c"*64)
            self.assertEqual(changed_G["new_native_calls"],2)
            self.assertEqual(changed_G["status"],"EXACT_LINKED_SPECIAL_STATIC_ZERO",changed_G)
            self.binary.write_bytes(b"changed mock binary")
            changed_binary=self.linked_case(240968)
            self.assertEqual(changed_binary["new_native_calls"],2)
            self.assertEqual(changed_binary["status"],"EXACT_LINKED_SPECIAL_STATIC_ZERO",changed_binary)
            self.assertEqual(run.call_count,7)

    def test_linked_special_legacy_pair_reused_and_tamper_not_bypassed(self):
        profile=('paladin="sample"\nspec=retribution\n'
                 'head=sample,id=12345,ilevel=334,source=local\n'
                 'chest=sample2,id=23456,ilevel=334,source=local\n')
        layout={"socket_counts":{"head":2,"chest":1},
                "special_slot":"head","special_gem_id":240967,
                "ordinary_gem_ids":[240906,240907]}
        special={"item_id":240967,"enchant_id":241067}
        identity=build.digest(build.canonical({"layout":layout,"source":special,
                    "original_G_native_sha256":"b"*64}).encode("utf8"))
        baseline,active,_=build._linked_special_gem_pair_profiles(profile,layout)
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute_linked) as run:
            cases=[pair.run_case(stage_root=self.root,profile=p,source_identity=identity,
                    binary=self.binary,binary_sha256=pair.file_sha(self.binary),
                    revision=REV,variant=v,timeout_seconds=180)
                   for v,p in (("baseline",baseline),("active",active))]
            before=[(c["folder"]/"receipt.json").read_bytes() for c in cases]
            replay=self.linked_case(240967,profile=profile)
            self.assertEqual(replay["status"],"EXACT_LINKED_SPECIAL_STATIC_ZERO",replay)
            self.assertEqual(replay["new_native_calls"],0)
            self.assertEqual(run.call_count,2)
            self.assertEqual(before,[(c["folder"]/"receipt.json").read_bytes() for c in cases])
            (cases[0]["folder"]/"native.json").write_bytes(b"tampered")
            blocked=self.linked_case(240967,profile=profile)
            self.assertEqual(blocked["status"],"LINKED_SPECIAL_STATIC_ACCOUNTING_PENDING")
            self.assertIn("V278_CACHED_NATIVE_OUTPUT_TAMPERED",blocked["reason"])
            self.assertEqual(blocked["new_native_calls"],0)
            self.assertEqual(run.call_count,2)

    def test_cache_only_pair_missing_never_launches(self):
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            kw=dict(stage_root=self.root,source_profile_path=self.profile,
                    binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
            with self.assertRaisesRegex(pair.NativePairBlocked,"CACHED_NATIVE_REQUIRED"):
                pair.measure(**kw,cache_only=True)
            self.assertEqual(run.call_count,0)
            first=pair.measure(**kw)
            cached=pair.measure(**kw,cache_only=True)
            self.assertEqual(run.call_count,2)
            self.assertEqual(cached["new_native_calls"],0)
            self.assertEqual(cached["static_CHMV_candidate"],first["static_CHMV_candidate"])
            self.assertEqual([x["receipt_sha256"] for x in cached["native_case_receipts"]],
                             [x["receipt_sha256"] for x in first["native_case_receipts"]])
            self.profile.write_text(PROFILE+"\n# changed representative\n",encoding="utf8")
            with self.assertRaisesRegex(pair.NativePairBlocked,"CACHED_NATIVE_REQUIRED"):
                pair.measure(**kw,cache_only=True)
            self.assertEqual(run.call_count,2)

    def test_cache_only_binary_scope_exact_pair_and_hash_count(self):
        tokens=(FLASK,"flask_other_one","flask_other_two","flask_other_three")
        kw=dict(stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,kind="flask")
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            for token in tokens:
                pair.measure(**kw,token=token)
            self.assertEqual(run.call_count,len(tokens)+1)
            baseline=[pair.measure(**kw,token=token,cache_only=True) for token in tokens]
            original=pair.file_sha
            with mock.patch.object(pair,"file_sha",wraps=original) as hashes:
                scope=pair.CacheOnlyBinaryScope()
                result=[pair.measure(**kw,token=token,cache_only=True,
                         _binary_scope=scope) for token in tokens]
                scope.finish()
                self.assertEqual(sum(c.args[0]==self.binary for c in hashes.call_args_list),2)
                self.assertEqual(result,baseline)
                self.assertTrue(all(r["new_native_calls"]==0 for r in result))
            with self.assertRaisesRegex(pair.NativePairBlocked,"SCOPE_CLOSED"):
                pair.measure(**kw,token=FLASK,cache_only=True,_binary_scope=scope)
            self.assertEqual(run.call_count,len(tokens)+1)

    def test_cache_only_scope_single_hash_and_missing_case_still_blocks(self):
        kw=dict(stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            scope=pair.CacheOnlyBinaryScope()
            with self.assertRaisesRegex(pair.NativePairBlocked,"CACHED_NATIVE_REQUIRED"):
                pair.measure(**kw,cache_only=True,_binary_scope=scope)
            scope.finish()
            self.assertEqual(run.call_count,0)
            pair.measure(**kw)
            scope=pair.CacheOnlyBinaryScope()
            with mock.patch.object(pair,"file_sha",wraps=pair.file_sha) as hashes:
                pair.measure(**kw,cache_only=True,_binary_scope=scope)
                scope.finish()
                self.assertEqual(sum(c.args[0]==self.binary for c in hashes.call_args_list),1)
            self.assertEqual(run.call_count,2)

    def test_cache_only_binary_scope_drift_and_no_execution(self):
        kw=dict(stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            pair.measure(**kw)
            scope=pair.CacheOnlyBinaryScope()
            with self.assertRaisesRegex(pair.NativePairBlocked,"SCOPE_REQUIRED"):
                pair.measure(**kw,_binary_scope=scope)
            pair.measure(**kw,cache_only=True,_binary_scope=scope)
            self.binary.write_bytes(b"changed")
            with self.assertRaisesRegex(pair.NativePairBlocked,"BINARY_CHANGED"):
                pair.measure(**kw,cache_only=True,_binary_scope=scope)
            self.assertEqual(run.call_count,2)

    def test_cache_only_binary_scope_final_exact_hash_even_same_metadata(self):
        # Simulate a filesystem where metadata cannot detect modification.
        kw=dict(stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            pair.measure(**kw)
            scope=pair.CacheOnlyBinaryScope()
            with mock.patch.object(scope,"_stamp",return_value=(0,0,0,0,0)):
                for _ in range(2):
                    pair.measure(**kw,cache_only=True,_binary_scope=scope)
                raw=self.binary.read_bytes()
                self.binary.write_bytes(bytes([raw[0]^1])+raw[1:])
                with self.assertRaisesRegex(pair.NativePairBlocked,"BINARY_CHANGED"):
                    scope.finish()
            self.assertEqual(run.call_count,2)

    def test_cache_only_binary_scope_still_checks_active_and_baseline_receipts(self):
        kw=dict(stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as run:
            pair.measure(**kw)
            scope=pair.CacheOnlyBinaryScope()
            cached=pair.measure(**kw,cache_only=True,_binary_scope=scope)
            for rec in cached["native_case_receipts"]:
                native=pathlib.Path(rec["receipt_path"]).parent/"native.json"
                raw=native.read_bytes()
                native.write_bytes(raw+b" ")
                with self.assertRaisesRegex(pair.NativePairBlocked,"OUTPUT_TAMPERED"):
                    pair.measure(**kw,cache_only=True,_binary_scope=scope)
                native.write_bytes(raw)
            self.assertEqual(run.call_count,2)

    def test_selected_F_replays_original_installed_pair_across_profile_change(self):
        season="12.2.0.99999"
        root=self.root/"_fresh_season_sources"/("wago_"+season)
        cache=root/"source"
        cache.mkdir(parents=True)
        docs=root/"fresh_source"
        docs.mkdir()
        profile=cache/"v278_v233_precombat_aaaaaaaaaaaaaaaaaaaaaaaa.simc"
        profile.write_text(PROFILE,encoding="utf8")
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute) as proc:
            prior=pair.measure(stage_root=root,source_profile_path=profile,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        self.assertEqual(proc.call_count,2)
        source={"schema":build.consumable_simc_relation.MEASUREMENT_BINDING_SCHEMA,
                "game_build":season,"simc_revision":REV,"physical_item_id":123,
                "crafting_quality":2,"simc_input_token":FLASK,
                "source_candidate_sha256":"b"*64,"source_stage_receipt_sha256":"c"*64,
                "selected_hand":None,"source_only":True,"environment_ready":False,
                "kind":"flask"}
        vector=prior["static_CHMV_candidate"]
        hashes=[x["receipt_sha256"] for x in prior["native_case_receipts"]]
        original={"kind":"selected_flask_SimC_static_F","game_build":season,
                  "simc_revision":REV,"physical_item_id":123,"crafting_quality":2,
                  "simc_input_token":FLASK,"source_candidate_sha256":"b"*64,
                  "native_pair_receipt_sha256":hashes,"static_CHMV_vector":vector}
        owner_sha=build.digest(build.canonical(original).encode("utf8"))
        key="d"*64
        meta={"physical_item_id":123,"crafting_quality":2,"simc_input_token":FLASK,
              "static_CHMV_vector":vector,"v278_native_pair_receipt_sha256":hashes,
              "original_F_source_sha256":owner_sha,"source_verification":"EXACT_NATIVE"}
        doc={"manifest_sha256":key,"game_build":season,"simc_revision":REV,
             "target_ilevel":334,"official_F":108,"official_F_physical_source":meta,
             "trusted_budget_component_source_identities":{"F":{
                 "source_sha256":owner_sha,"source_verification":"EXACT_NATIVE"}}}
        (docs/("v212_installed_"+key[:20]+".json")).write_text(json.dumps(doc),encoding="utf8")
        new_profile=root/"new_representative.simc"
        new_profile.write_text(PROFILE+"\n# new representative\n",encoding="utf8")
        collected={"expected_game_build":season,"fresh_one_spec_physical_G_probe":{
            "profile_path":str(new_profile),"source_stage":{"status":"REUSED_VERIFIED"}}}
        compilation={"stage_root":str(root),"simc_revision":REV,
                     "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                     "automatic_F_O_measurement_candidates_unadmitted":{"flask":[source]}}
        # Mock the existing authenticated-install and physical relation boundaries;
        # real v278 files, v269 replay and production caller run unmocked.
        with mock.patch.object(build,"find_verified_installed_season_environment",
                               return_value=(doc,{})) as verify, \
             mock.patch.object(build.consumable_simc_relation,"resolve_native_input",
                               return_value=source), \
             mock.patch.object(pair.subprocess,"run",
                               side_effect=AssertionError("NATIVE_MUST_NOT_RUN")) as proc:
            rows,status=build._auto_F_native_from_sealed_v281(
                collected=collected,compilation=compilation,binary=self.binary,
                selected_item_id=123,reuse_installed_F_at_ilevel=334)
            self.assertEqual(proc.call_count,0)
            verify.assert_called_once()
            self.assertEqual(status["new_native_calls"],0)
            self.assertTrue(status["per_item"][0]["reused_installed_F_original_pair"])
            self.assertEqual(rows[0]["static_CHMV_candidate"],vector)
            self.assertEqual([r["receipt_sha256"] for r in rows[0]["native_case_receipts"]],hashes)
            self.assertEqual(rows[0]["physical_item_native_source_unadmitted"],source)
            # Existing production owners must consume the replay, not merely
            # expose a cache hit to diagnostics. Use the unchanged original
            # numeric, quality and F owner functions with real receipt bytes.
            numeric=build._zero_history_F_O_native_component_candidates(
                observations=rows,game_build=season,simc_revision=REV)
            choices=build._zero_history_quality_weapon_candidate_join(
                numeric=numeric,weapon_source=None,game_build=season,simc_revision=REV)
            selected={"flask_item_id":123,"oil_item_ids_by_hand":{}}
            linked=build._zero_history_selected_F_O_v222_reconcile(
                selected=selected,numeric=numeric,choices=choices,
                existing_budget=None,budget_evidence=None)
            preflight={"schema":build.FRESH_SOURCE_PREFLIGHT_SCHEMA,
                       "game_build":season,"simc_revision":REV,
                       "source_catalog_manifest_sha256":"f"*64,"environment_ready":False}
            owner_compilation={**compilation,
                "selected_physical_F_O_budget_link_unadmitted":linked,
                "observed_quality_weapon_choices_unadmitted":choices}
            owner_numeric=build._fresh_source_owner_selected_J_F_numeric(
                preflight=preflight,compilation=owner_compilation,
                selected_physical_items=selected)
            quality=build._fresh_source_owner_observed_J_F_quality(
                preflight=preflight,compilation=owner_compilation,owner_numeric=owner_numeric)
            staged={"status":"FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED",
                    "stage_status":"REUSED_VERIFIED","stage_receipt_sha256":"1"*64}
            owners=build._fresh_source_owner_original_J_F_components(
                preflight=preflight,compilation=owner_compilation,staged=staged,
                owner_numeric=owner_numeric,quality_scope=quality,effect_observations=rows)
            self.assertEqual(owners["F"]["source_sha256"],owner_sha)
            self.assertEqual(owners["F"]["rating"],108)
            self.assertEqual(owners["F"]["static_CHMV_vector"],vector)
            self.assertEqual(owners["F"]["native_pair_receipt_sha256"],hashes)
            self.assertEqual(owners["F"]["source_catalog_manifest_sha256"],"f"*64)
            self.assertNotIn("J",owners)
            kw=dict(compilation=compilation,source=source,binary=self.binary,target_ilevel=334)
            self.assertIsNone(build._reuse_installed_selected_F_native(
                **{**kw,"source":{**source,"source_candidate_sha256":"e"*64}}))
            self.assertIsNone(build._reuse_installed_selected_F_native(
                **{**kw,"target_ilevel":331}))
            verify.return_value=None
            self.assertIsNone(build._reuse_installed_selected_F_native(**kw))
            verify.return_value=(doc,{})
            native=pathlib.Path(prior["native_case_receipts"][1]["receipt_path"]).parent/"native.json"
            native.write_bytes(b"tampered")
            self.assertIsNone(build._reuse_installed_selected_F_native(**kw))
            self.assertEqual(proc.call_count,0)

    def test_flask_and_oil_share_original_disabled_baseline_only_once(self):
        with mock.patch.object(pair.subprocess,"run",
                               side_effect=self.execute) as run:
            flask=self.measure()
            oil=self.measure("temporary_enchant",OIL)
            reused=self.measure("temporary_enchant",OIL)
        self.assertEqual(run.call_count,3)
        self.assertEqual(flask["new_native_calls"],2)
        self.assertEqual(oil["new_native_calls"],1)
        self.assertEqual(reused["new_native_calls"],0)
        self.assertEqual(oil["O_candidate_unadmitted"],{
            "crit_rating":16,"haste_rating":16,
            "mastery_rating":0,"versatility_rating":0})
        self.assertIsNone(oil["F_candidate_unadmitted"])
        self.assertTrue(oil["native_case_receipts"][0]["cache_reused"])
        self.assertEqual(len(set(x["baseline_profile_sha256"]
                            for x in (flask["observed"],oil["observed"]))),1)

    def test_failure_keeps_real_log_and_no_automatic_retry(self):
        def fail(cmd,*,cwd,stdout,stderr,check,timeout):
            stdout.write(b"SimC real original diagnostic: unknown consumable\n")
            return SimpleNamespace(returncode=8)
        with mock.patch.object(pair.subprocess,"run",side_effect=fail) as run:
            one=self.measure()
            two=self.measure()
        self.assertEqual(run.call_count,1)
        self.assertEqual(one["new_native_calls"],1)
        self.assertEqual(two["new_native_calls"],0)
        self.assertEqual(one["status"],
                         "SIMC_CONSUMABLE_NATIVE_FAILED_NO_AUTO_RETRY")
        self.assertIn("original diagnostic",one["native_log_excerpt"])
        self.assertEqual(two["native_log_excerpt"],one["native_log_excerpt"])

    def test_windows_long_paths_use_short_temp_without_repeating_native(self):
        # Simulate the real Windows CI path boundary without running SimC.
        root=self.root/("p"*max(1,197-len(str(self.root))-1))
        root.mkdir()
        source=root/"source.simc"
        source.write_text(PROFILE,encoding="utf8")
        scratch_folders=[]
        def execute_short(cmd,*,cwd,stdout,stderr,check,timeout):
            cwd=pathlib.Path(cwd)
            scratch_folders.append(cwd)
            self.assertFalse(cwd.is_relative_to(root))
            self.assertLess(len(str(cwd/"input.simc")),260)
            self.assertLess(len(str(cwd/"native.json")),260)
            self.assertEqual(pathlib.Path(cmd[1]),cwd/"input.simc")
            self.assertIn("\njson2=native.json\n",(cwd/"input.simc").read_text("utf8"))
            return self.execute(cmd,cwd=cwd,stdout=stdout,stderr=stderr,
                                check=check,timeout=timeout)
        kw=dict(stage_root=root,source_profile_path=source,binary=self.binary,
                simc_revision=REV,kind="flask",token=FLASK)
        with mock.patch.object(pair.sys,"platform","win32"),\
             mock.patch.object(pair.subprocess,"run",side_effect=execute_short) as run:
            first=pair.measure(**kw)
            again=pair.measure(**kw)
        self.assertEqual(run.call_count,2)
        self.assertEqual(first["F_candidate_unadmitted"],108)
        self.assertEqual(again["new_native_calls"],0)
        self.assertTrue(all(not p.exists() for p in scratch_folders))
        for case in again["native_case_receipts"]:
            path=pathlib.Path(case["receipt_path"])
            receipt=json.loads(path.read_text("utf8"))
            self.assertEqual(receipt["identity"]["io_mode"],"short_temp_cwd_v2")
            # Windows TEMP may be spelled through a short-name alias.
            # The original engine resolves the stage root before sealing.
            self.assertTrue(path.resolve().is_relative_to(root.resolve()))
            self.assertEqual(pair.file_sha(path.parent/"native.json"),
                             receipt["native_json2_sha256"])
            self.assertEqual(pair.file_sha(path.parent/"input.simc"),
                             receipt["input_sha256"])

    def test_tamper_cached_json_fails_before_relaunch(self):
        with mock.patch.object(pair.subprocess,"run",side_effect=self.execute):
            one=self.measure()
        receipt=pathlib.Path(one["native_case_receipts"][0]["receipt_path"])
        (receipt.parent/"native.json").write_bytes(b"MODIFIED")
        with mock.patch.object(pair.subprocess,"run",
                    side_effect=AssertionError("NEW_NATIVE_FORBIDDEN")):
            with self.assertRaisesRegex(pair.NativePairBlocked,
                     "V278_CACHED_NATIVE_OUTPUT_TAMPERED"):
                self.measure()

    def test_unsealed_source_and_oil_gear_override_block(self):
        outsider=self.root.parent/"outside.simc"
        outsider.write_text(PROFILE,encoding="utf8")
        with self.assertRaisesRegex(pair.NativePairBlocked,
                                    "V278_SOURCE_PROFILE_NOT_FROM_THIS_STAGE"):
            pair.measure(stage_root=self.root,source_profile_path=outsider,
                binary=self.binary,simc_revision=REV,kind="flask",token=FLASK)
        self.profile.write_text(PROFILE+"gear_crit_rating=350\n",
                                encoding="utf8")
        with mock.patch.object(pair.subprocess,"run",
                               side_effect=AssertionError("NO_PROCESS")):
            with self.assertRaisesRegex(pair.NativePairBlocked,
                        "V269_OIL_BASELINE_CANNOT_USE_GEAR_RATING_OVERRIDE"):
                self.measure("temporary_enchant",OIL)

    def test_missing_local_binary_remains_pending_without_fake_zero_F(self):
        with mock.patch.object(pair.subprocess,"run",
                 side_effect=AssertionError("NO_PROCESS")):
            pending=pair.measure(stage_root=self.root,
                    source_profile_path=self.profile,binary=None,
                    simc_revision=REV,kind="flask",token=FLASK)
        self.assertEqual(pending["status"],
                         "SIMC_CONSUMABLE_SOURCE_OR_BINARY_PENDING")
        self.assertEqual(pending["new_native_calls"],0)
        self.assertIsNone(pending["static_CHMV_candidate"])

    def test_one_gem_native_delta_is_sealed_cached_and_never_admitted_as_J(self):
        """Two first cases, one new active case for another gem, then zero."""
        gem_ids=(320001,320002)
        def execute_gem(cmd,*,cwd,stdout,stderr,check,timeout):
            raw=pathlib.Path(cmd[1]).read_text(encoding="utf8")
            present=[i for i in gem_ids if ",gem_id="+str(i) in raw]
            self.assertLessEqual(len(present),1)
            gem_id=present[0] if present else None
            # A real JSON2 pair must confirm the exact applied physical item.
            gear={"head":{"encoded_item":
                        "sample,id=12345,ilevel=334"+
                        (",gem_id="+str(gem_id) if gem_id else "")},
                  "main_hand":{"encoded_item":
                               "sword,id=23456,ilevel=334"}}
            stats={"crit_rating":2500+(16 if gem_id==320001 else 0),
                   "haste_rating":1300+(7 if gem_id==320001 else 0),
                   "mastery_rating":1100+(16 if gem_id==320002 else 0),
                   "versatility_rating":700+(7 if gem_id==320002 else 0)}
            document={"git_revision":REV[:10],"sim":{"players":[{
                "name":"sample","gear":gear,
                "collected_data":{"buffed_stats":{"stats":stats}}}]}}
            (pathlib.Path(cwd)/"native.json").write_text(
                json.dumps(document),encoding="utf8")
            stdout.write(b"original SimC gem test\n")
            return SimpleNamespace(returncode=0)
        def measure(gem_id):
            return pair.measure_ordinary_gem(
                stage_root=self.root,source_profile_path=self.profile,
                binary=self.binary,simc_revision=REV,
                slot="head",ordinary_gem_id=gem_id)
        with mock.patch.object(pair.subprocess,"run",
                               side_effect=execute_gem) as proc:
            one=measure(320001)
            two=measure(320002)
            repeated=measure(320002)
        self.assertEqual(proc.call_count,3)
        self.assertEqual((one["new_native_calls"],
                          two["new_native_calls"],
                          repeated["new_native_calls"]),(2,1,0))
        self.assertEqual(one["schema"],pair.GEM_OBSERVATION_SCHEMA)
        self.assertEqual(one["simc_effective_two_stat_rating_unadmitted"],23)
        self.assertEqual(two["simc_effective_two_stat_rating_unadmitted"],23)
        self.assertEqual(one["simc_effective_two_stat_vector_unadmitted"][
                          "crit_rating"],16)
        self.assertTrue(two["native_case_receipts"][0]["cache_reused"])
        self.assertTrue(all(r["cache_reused"] for r in
                            repeated["native_case_receipts"]))
        for value in (one,two,repeated):
            self.assertIsNone(value["J"])
            self.assertFalse(value["environment_ready"])
            self.assertFalse(value["highest_quality_verified"])
            self.assertFalse(value["game_socket_legality_verified"])
            self.assertFalse(value["same_effect_conditions_verified"])
            self.assertEqual(value["network_calls"],0)

    def test_one_gem_absent_source_failure_does_not_forge_rating_or_retry(self):
        def fail(cmd,*,cwd,stdout,stderr,check,timeout):
            stdout.write(b"SimC source item not found\n")
            return SimpleNamespace(returncode=8)
        kw={"stage_root":self.root,
            "source_profile_path":self.profile,"binary":self.binary,
            "simc_revision":REV,"slot":"head","ordinary_gem_id":320003}
        with mock.patch.object(pair.subprocess,"run",side_effect=fail) as proc:
            bad=pair.measure_ordinary_gem(**kw)
            repeat=pair.measure_ordinary_gem(**kw)
        self.assertEqual(proc.call_count,1)
        self.assertEqual(bad["status"],
            "SIMC_ORDINARY_GEM_NATIVE_FAILED_NO_AUTO_RETRY")
        self.assertEqual(bad["new_native_calls"],1)
        self.assertEqual(repeat["new_native_calls"],0)
        self.assertIn("source item not found",repeat["native_log_excerpt"])
        self.assertIsNone(bad["J"])
        with mock.patch.object(pair.subprocess,"run",
                  side_effect=AssertionError("NATIVE_NOT_ALLOWED")):
            missing=pair.measure_ordinary_gem(
                **{**kw,"binary":None})
            self.assertEqual(missing["new_native_calls"],0)
            self.assertIsNone(missing["simc_effective_two_stat_rating_unadmitted"])
            self.profile.write_text(PROFILE.replace(
                "head=sample,id=12345,ilevel=334\n",""),encoding="utf8")
            with self.assertRaisesRegex(pair.NativePairBlocked,
                    "V269_GEM_SOURCE_PHYSICAL_SLOT_REQUIRED"):
                pair.measure_ordinary_gem(**kw)

    def test_original_v216_normal_build_reaches_measured_F_O_without_ready(self):
        source={"schema":"v216_fresh_source_stage_v1",
            "source_stage":{"status":"EXECUTED_AND_SEALED","reused":False},
            "environment_installed":False,"environment_ready":False,
            "native_calls":0,"G":None,"J":None,"F":None,"O":None,
            "B":None,"T":None}
        source["expected_game_build"]="12.2.0.99999"
        source["snapshot_receipt_path"]=str(self.root/"wago"/"receipt.json")
        compiled={"status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                  "stage_root":str(self.root),"simc_revision":REV,
                  "source_catalog_path":str(self.root/"catalog.json"),
                  "missing":[]}
        p={"expected_game_build":"12.2.0.99999",
           "representative_request":None,"g_probe_character":None,
           "simc_revision_hint":None,
           "effect_probe_requests":[{
                "source_profile_path":str(self.profile),
                "kind":"flask","token":FLASK},
                {"source_profile_path":str(self.profile),
                 "kind":"temporary_enchant","token":OIL}]}
        with mock.patch.object(build,"collect_wago_new_season_source",
                               return_value=source),\
             mock.patch.object(build.source_wiring,"compile_collected",
                               return_value=compiled),\
             mock.patch.object(build,"preflight_new_season_source",
                               return_value={"preflight_sha256":"f"*64,
                                   "status":"FRESH_SOURCE_UNADMITTED"}),\
             mock.patch.object(build.zero_history_G_native,"collect",
                               return_value={"status":"PENDING",
                                             "new_native_calls":0}),\
             mock.patch.object(pair.subprocess,"run",
                               side_effect=self.execute) as native_run:
            actual=build.build_environment(sessions_root=self.root,
                  session_folder=None,user=None,binary=self.binary,
                  revision=None,static_cache=None,
                  source_catalog_path=None,bootstrap_result=None,
                  fresh_collection_inputs=p)
        self.assertEqual(native_run.call_count,3)
        self.assertEqual(actual["native_calls"],3)
        self.assertEqual(len(actual[
            "native_effect_numeric_sources_unadmitted"]),2)
        self.assertEqual(actual["zero_history_build"]["new_native_calls"],3)
        self.assertEqual(actual["zero_history_build"][
            "F_O_effect_numeric_candidates_unadmitted"]["F"],[108])
        self.assertEqual(actual["zero_history_build"][
            "F_O_effect_numeric_candidates_unadmitted"]["O"][0][
               "crit_rating"],16)
        self.assertIsNone(actual["G"])
        self.assertIsNone(actual["J"])
        self.assertIsNone(actual["F"])
        self.assertIsNone(actual["O"])
        self.assertFalse(actual["zero_history_build"]["environment_ready"])

    def test_v216_does_not_use_effect_requests_before_verified_compiler(self):
        source={"schema":"v216_fresh_source_stage_v1",
            "source_stage":{"status":"EXECUTED_AND_SEALED","reused":False},
            "environment_installed":False,"environment_ready":False,
            "native_calls":0,"G":None,"J":None,"F":None,"O":None,
            "B":None,"T":None}
        p={"expected_game_build":"12.2.0.99999",
           "representative_request":None,"g_probe_character":None,
           "simc_revision_hint":None,
           "effect_probe_requests":[{
                "source_profile_path":str(self.profile),
                "kind":"flask","token":FLASK}]}
        with mock.patch.object(build,"collect_wago_new_season_source",
                               return_value=source),\
             mock.patch.object(build.source_wiring,"compile_collected",
                     return_value={"status":"COLLECTED_COMPILER_INPUTS_PENDING",
                                   "missing":["V189"],"network_calls":0}),\
             mock.patch.object(build.zero_history_G_native,"collect",
                               return_value={"status":"PENDING",
                                             "new_native_calls":0}),\
             mock.patch.object(pair.subprocess,"run",
                 side_effect=AssertionError("NATIVE_TOO_EARLY")):
            actual=build.build_environment(sessions_root=self.root,
                session_folder=None,user=None,binary=self.binary,
                revision=None,static_cache=None,
                source_catalog_path=None,bootstrap_result=None,
                fresh_collection_inputs=p)
        self.assertEqual(actual["native_calls"],0)
        self.assertIn("F_O_SIMC_EFFECT_PROBES_WAIT_FOR_SAME_BUILD_CATALOG",
                      actual["zero_history_build"]["requires"])


if __name__=="__main__":
    unittest.main()
