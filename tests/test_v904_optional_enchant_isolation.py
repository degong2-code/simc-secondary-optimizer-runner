"""Real v216 E recovery, v217 receipt and v220 policy; synthetic source/Native outputs."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v216_environment_build_coordinator as v216

BUILD="13.1.0.99999"
REV="a"*40
MANIFEST="b"*64
ITEM=100001
LEVEL=334
ACTION="REUSE_EXACT_NATIVE_PAIR_OR_MEASURE_SELECTED_ITEM"
RECOVER=v216._fresh_source_owner_recover_permanent_enchant_scaled_E
POLICY=v216.auto_admission
ZERO=dict.fromkeys(v216.season_budget_contract.STATS,0)


def preflight(ids):
    return {"game_build":BUILD,"simc_revision":REV,
        "source_catalog_manifest_sha256":MANIFEST,"enchant_candidates":len(ids),
        "optional_policy_A_evidence_unadmitted":{"static_E_repair_plan_unadmitted":{
            "items":[{"enchant_id":eid,"next_action":ACTION} for eid in ids]}}}


def identity(eid):
    return {"kind":"permanent_enchant","exact_id":eid,
        "simc_token":"enchant_ring__fixture_"+str(eid),"slot":"finger1/finger2",
        "game_build":BUILD,"simc_revision":REV,"catalog_sha256":MANIFEST}


def proofs(eid,*,complete=False):
    parts={k:{"identity":identity(eid),"status":v,"evidence_sha256":"c"*64}
        for k,v in POLICY.PROOF_STATUSES.items() if k!="chmv_budget" or complete}
    if complete:parts["chmv_budget"].update(no_double_count=True,unknown_static_chmv=False,fixed_E=dict(ZERO))
    return parts


class OptionalEIsolation(unittest.TestCase):
    def test_recovered_scaled_E_reuses_original_sealed_profile_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/"source";folder.mkdir()
            rep={"schema":v216.simc_representative.SCHEMA,
                "game_build":BUILD,"simc_revision":REV,"target_ilevel":LEVEL,
                "selected_G_slot_ids":{"finger1":ITEM}}
            rep["receipt_sha256"]=v216.simc_source.digest(
                v216.simc_source.canonical(rep).encode("utf8"))
            relative="source/rep.json"
            rep_path=root/relative
            stage=v216.stage_engine.execute_stage(root=root,stage_id="fixture-rep",
                stage_version="fixture",inputs={},outputs={"candidate":relative},
                execute=lambda:rep_path.write_bytes(json.dumps(rep).encode("utf8")))
            installed={"manifest_sha256":MANIFEST,"game_build":BUILD,
                "simc_revision":REV,"target_ilevel":LEVEL}
            context={"expected_game_build":BUILD,"verified_target_ilevel":LEVEL,
                "source_compilation":{"verified_environment_install":{"manifest_sha256":MANIFEST}},
                "fresh_one_spec_simc_representative":{
                    "candidate_path":str(rep_path),"source_stage":stage},
                "fresh_lazy_full_pinned_simc_item_source":{"source_dir":str(folder)}}
            def seal(key,profile):
                outputs={"input":"source/v257_one_spec_G_probe_"+key+".simc",
                    "receipt":"source/v257_one_spec_G_probe_receipt_"+key+".json"}
                proof={"schema":v216.g_probe_profile.SCHEMA,
                    "status":"EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED",
                    "source_candidate_receipt_sha256":rep["receipt_sha256"],
                    "game_build_declared_by_simc_source":BUILD,"target_ilevel":LEVEL,
                    "selected_G_slot_ids":rep["selected_G_slot_ids"],
                    "physical_profile_sha256":v216.digest(profile)}
                proof["receipt_sha256"]=v216.simc_source.digest(
                    v216.simc_source.canonical(proof).encode("utf8"))
                def write():
                    (root/outputs["input"]).write_bytes(profile)
                    (root/outputs["receipt"]).write_bytes(json.dumps(proof).encode("utf8"))
                v216.stage_engine.execute_stage(root=root,
                    stage_id="fresh-one-spec-physical-G-probe-"+key,
                    stage_version="v232-v233-source-profile-v3",
                    inputs={},outputs=outputs,execute=write)
                return root/outputs["input"]
            first=seal("a"*16,b"original profile\n")
            def locate():
                return v216._saved_recovered_enchant_E_context(
                    root=root,installed=installed,profile_context=context)
            result=locate()
            self.assertEqual(result["fresh_one_spec_physical_G_probe"]["profile_path"],str(first))
            # A second distinct valid profile is NOT an arbitrary choice.
            second=seal("b"*16,b"different profile\n")
            with self.assertRaisesRegex(ValueError,"MISSING_OR_AMBIGUOUS"):
                locate()
            # A corrupted candidate cannot authorize a different profile.
            second.write_bytes(b"changed")
            self.assertEqual(locate(),result)
            first.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"MISSING_OR_AMBIGUOUS"):
                locate()

    def test_recovery_plans_only_exact_missing_E_and_reuses_normal_owner(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            binary=root/"simc.exe";binary.write_bytes(b"fixture")
            full={"game_build":BUILD,"simc_revision":REV,"manifest_sha256":MANIFEST,
                "catalog":{"enchants":{"count":3}}}
            original={1:proofs(1),2:proofs(2,complete=True),3:proofs(3)}
            prepared={"other_proofs_pending_by_item_id":{
                "1":["EVIDENCE_MISSING:chmv_budget"],
                "3":["EVIDENCE_MISSING:product_input","EVIDENCE_MISSING:chmv_budget"]}}
            plan={"items":[{"enchant_id":i,"next_action":ACTION} for i in (1,3)]}
            context={"fixture":"original"}
            collected={"fixture":"authenticated context"}
            with patch.object(POLICY,"plan_optional_permanent_enchant_budget_repair",
                              return_value=plan), \
                 patch.object(v216,"_saved_recovered_enchant_E_context",
                              return_value=collected) as locate, \
                 patch("v193_simc_local_updater.probe_cli",return_value=True) as cli, \
                 patch.object(v216,"_fresh_source_owner_recover_permanent_enchant_scaled_E",
                              return_value=(original,{"new_native_calls":0})) as owner:
                got,report=v216._recover_recovered_enchant_E(
                    root=root,full=full,source_path=root/"catalog.json",
                    artifact_sha256="d"*64,installed={"target_ilevel":LEVEL},
                    profile_context=context,binary=binary,proofs=original,prepared=prepared)
                self.assertEqual(got,original)
                self.assertEqual(report["new_native_calls"],0)
                locate.assert_called_once()
                cli.assert_called_once_with(binary.resolve(),expected_build=BUILD)
                args=owner.call_args.kwargs
                self.assertEqual(args["collected"],collected)
                self.assertEqual(args["original_receipts"],original)
                self.assertEqual(args["preflight"]["optional_policy_A_evidence_unadmitted"][
                    "static_E_repair_plan_unadmitted"]["items"],[plan["items"][0]])
                self.assertEqual(args["binary"],binary.resolve())

    def test_append_only_recovered_registry_selection_and_delta(self):
        import v212_environment_manifest as manifest
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            installed={"manifest_sha256":MANIFEST,"published_verified_options":[]}
            installed_path=root/"fresh_source"/("v212_installed_"+MANIFEST[:20]+".json")
            rows=[{"enchant_id":i,"verified_fixed_E":dict(ZERO)} for i in (1,2,3)]
            prepared={"verified_option_inputs_unpublished":rows,
                "quality_use_scope_pending_item_ids":[],
                "other_proofs_pending_by_item_id":{},
                "v220_exact_proof_eligible_count":3,
                "status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                "prepared_options_sha256":"fixture"}
            delta=manifest.recovered_enchant_addition_prepared(prepared,{1})
            self.assertEqual(delta["verified_option_inputs_unpublished"],rows[1:])
            self.assertEqual(delta["v220_exact_proof_eligible_count"],2)
            self.assertEqual(prepared["verified_option_inputs_unpublished"],rows)
            # Real v217 receipts and exact registry reader; this fixture
            # substitutes the already tested v213/physical source scope.
            def seal(selected,key=None,parent=None):
                data={"prepared":{"verified_option_inputs_unpublished":selected},
                      "physical_source":{"fixture":True},
                      "source_catalog_artifact_sha256":"c"*64}
                if parent is not None:data["base_registration_sha256"]=parent
                sid,outputs,paths,_=manifest._recovered_enchant_location(root,installed,key)
                encoded=(manifest.canonical(data)+"\n").encode("utf8")
                v216.stage_engine.execute_stage(root=root,stage_id=sid,
                    stage_version=manifest.RECOVERED_ENCHANT_VERSION,
                    inputs={"installed_manifest_sha256":MANIFEST,
                            "registry_sha256":manifest.sha(encoded)},
                    outputs=outputs,execute=lambda:v216.stage_engine._atomic_write(
                        paths["registry"][1],encoded))
                return manifest.sha(encoded),paths["registry"][1]
            with patch.object(manifest,"_recovered_enchant_scope",return_value={"fixture":True}):
                original_sha,original_path=seal(rows[:1])
                original_bytes=original_path.read_bytes()
                key=manifest._recovered_enchant_extension_key(rows[1:])
                extra_sha,extra_path=seal(rows[1:],key,original_sha)
                base=manifest.read_recovered_enchant_registration(root,installed)
                extra=manifest.read_recovered_enchant_extensions(root,installed,base)
                self.assertEqual(len(extra),1)
                self.assertEqual(extra[0]["registry_sha256"],extra_sha)
                for eid,expected in ((1,original_sha),(2,extra_sha),(3,extra_sha)):
                    selected=manifest.recovered_enchant_for_selection(installed_path,installed,eid)
                    self.assertEqual(selected["registry_sha256"],expected)
                self.assertIsNone(manifest.recovered_enchant_for_selection(installed_path,installed,4))
                self.assertEqual(original_path.read_bytes(),original_bytes)
                extra_path.write_bytes(b"corrupt")
                self.assertEqual(manifest.read_recovered_enchant_extensions(root,installed,base),[])
                self.assertEqual(manifest.recovered_enchant_for_selection(
                    installed_path,installed,1)["registry_sha256"],original_sha)
                self.assertIsNone(manifest.recovered_enchant_for_selection(installed_path,installed,2))

    def test_real_additive_publication_mixed_budget_and_profile(self):
        import v212_environment_manifest as manifest
        import v096_unified_product_entry as product
        import v241_fresh_source_stage_adapter as adapter
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            source_dir=root/"source"
            source_dir.mkdir()
            ids=(1001,1002,1003)
            def row(eid):
                return {"enchant_id":eid,"token":identity(eid)["simc_token"],
                    "slot_group":"finger1/finger2","slot_resolution_status":"SOURCE_MASK_RESOLVED",
                    "item_class":4,"inventory_type_mask":1<<11,"quality_rank":2}
            core={k:{} for k in ("gear","tier","consumables","embellishments",
                                   "temporary_enchants","gem_properties")}
            provenance={"v191":{"sha256_by_input":{},"simc_generated_sources":{}}}
            full={"game_build":BUILD,"simc_revision":REV,"manifest_sha256":MANIFEST,
                  "catalog":{**core,"enchants":{"items":[row(i) for i in ids],"count":len(ids)}},
                  "source_provenance":provenance}
            base={**full,"manifest_sha256":"d"*64,
                  "optional_permanent_enchants_status":"PENDING"}
            base_sha="e"*64
            doc={"manifest_sha256":"f"*64,"game_build":BUILD,"simc_revision":REV,
                 "target_ilevel":LEVEL,"published_verified_options":[],
                 "source_catalog_manifest_sha256":base["manifest_sha256"],
                 "source_catalog_artifact_sha256":base_sha,
                 "status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
                 "environment_ready":True,"environment_installed":True,
                 "official_G":2800,"official_effective_G":2800,"official_J":140,
                 "official_F":170,"official_B":3110,"official_T":3110,"official_O":dict(ZERO)}
            doc["v222_reconciled_budget"]={
                "reference_G":2800,"effective_G":2800,"J":140,"F":170,
                "reference_B":3110,"base_B":3110,"final_T":3110,
                "fixed_L":dict(ZERO),"fixed_E":dict(ZERO),"fixed_O":dict(ZERO),
                "G_reference_excludes_selected_E":True,"game_build":BUILD,
                "target_ilevel":LEVEL,"source_catalog_manifest_sha256":base["manifest_sha256"],
                "source_catalog_artifact_sha256":base_sha}
            path=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir(exist_ok=True)
            original_bytes=manifest.canonical(doc).encode("utf8")
            path.write_bytes(original_bytes)
            sid,rel=adapter.generation_paths(False)["v213"]
            def stage(sid,rel,data):
                p=root/rel
                p.parent.mkdir(parents=True,exist_ok=True)
                v216.stage_engine.execute_stage(root=root,stage_id=sid,
                    stage_version="fixture",inputs={},outputs={"candidate":rel},
                    execute=lambda:p.write_bytes(manifest.canonical(data).encode("utf8")))
                # Coordinator passes the persisted stage receipt (including
                # outputs), not execute_stage's compact return summary.
                return v216.stage_engine._read_receipt(root/".stage_receipts"/(sid+".json"))
            full_stage=stage(sid,rel,full)
            physical_sid="fresh-v583-enchant-join-"+"a"*20
            physical_rel="source/v583_permanent_join_"+"a"*20+".json"
            physical={"source_stage":stage(physical_sid,physical_rel,{"fixture":True})}
            def prepared(selected,pending):
                rows=[]
                for eid in selected:
                    rows.append({"enchant_id":eid,"simc_token":identity(eid)["simc_token"],
                        "slot":"finger1/finger2","highest_verified_quality_rank":2,
                        "policy_A_source_relation_sha256":"1"*64,"quality_source_sha256":"2"*64,
                        "exact_v220_identity":identity(eid),
                        "verified_fixed_E":{**ZERO,"haste_rating":eid-980},
                        "chmv_budget_receipt_sha256":"3"*64})
                data={"source_catalog_manifest_sha256":MANIFEST,
                      "verified_option_inputs_unpublished":rows,
                      "quality_use_scope_pending_item_ids":[],
                      "other_proofs_pending_by_item_id":{
                          str(eid):["EVIDENCE_MISSING:chmv_budget"] for eid in pending},
                      "v220_exact_proof_eligible_count":len(rows),
                      "status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                      "native_calls":0,"network_calls":0}
                return {**data,"prepared_options_sha256":manifest.sha(
                    manifest.canonical(data).encode("utf8"))}
            def publish(selected,pending,extension=False):
                return manifest.attach_recovered_enchant_registration(root,doc,base,full,
                    prepared=prepared(selected,pending),source_stage=full_stage,
                    physical_source=physical,scroll_item_ids={i:i+10000 for i in selected},
                    extension=extension)
            # Synthetic catalog/installed authority only; all registry scope,
            # prepared row checks, stage publication, budget and v096 profile
            # checks below run their production implementations.
            with patch.object(manifest.source_bridge,"verify_catalog",return_value=True), \
                 patch.object(manifest,"verify_fresh_installed_environment",return_value=True):
                first=publish([1001],[1002,1003])
                first_path=root/"source"/("permanent-enchant-install-"+doc["manifest_sha256"]+".json")
                first_bytes=first_path.read_bytes()
                old=manifest.preview_installed_selected_enchant_budget(
                    document=doc,slot="finger1",item_id=123,enchant_id=1001,installed_path=path)
                second=publish([1002],[1003],extension=True)
                third=publish([1003],[],extension=True)
                # Multiple independently sealed extensions: one catalog read
                # and one discovery per budget request, not per selected slot.
                with patch.object(manifest,"read_json",wraps=manifest.read_json) as reads, \
                     patch.object(manifest,"read_recovered_enchant_extensions",
                         wraps=manifest.read_recovered_enchant_extensions) as discover:
                    selected=[{"slot":"finger1","item_id":123,"enchant_id":1002},
                              {"slot":"finger2","item_id":456,"enchant_id":1003}]
                    mixed=manifest.preview_installed_selected_enchants_budget(
                        document=doc,selected=selected,installed_path=path)
                    self.assertEqual(discover.call_count,1)
                    self.assertEqual(sum(Path(call.args[0])==root/rel for call in reads.call_args_list),1)
                self.assertEqual(mixed["fixed_E"],{**ZERO,"haste_rating":45})
                self.assertEqual((mixed["base_B"],mixed["final_T"]),(3155,3155))
                manual=manifest.preview_installed_selected_enchants_budget(
                    document=doc,selected=selected,installed_path=path,manual_final_T=3500)
                self.assertEqual((manual["base_B"],manual["final_T"]),(3500,3500))
                selected[0]["enchant_id"]=1001
                mixed=manifest.preview_installed_selected_enchants_budget(
                    document=doc,selected=selected,installed_path=path)
                self.assertEqual(mixed["fixed_E"],{**ZERO,"haste_rating":44})
                self.assertEqual((mixed["base_B"],mixed["final_T"]),(3154,3154))
                self.assertEqual(mixed["selected"][0]["selected_identity_sha256"],
                                 old["selected_identity_sha256"])
                profile="finger1=id=123,enchant_id=1001\nfinger2=id=456,enchant_id=1003\n"
                for item,owner in zip(mixed["selected"],(first,third)):
                    consumed=product._signed_installed_user_E0_profile(doc=doc,
                        selected={k:item[k] for k in ("slot","item_id","enchant_id")}|
                            {"identity_sha256":item["selected_identity_sha256"]},
                        profile=profile,user_final_T=None,installed_path=path)
                    self.assertEqual(consumed["selected_identity"]["recovered_enchant_registration_sha256"],
                                     owner["registry_sha256"])
                self.assertEqual(path.read_bytes(),original_bytes)
                self.assertEqual(first_path.read_bytes(),first_bytes)
                self.assertEqual(publish([1002],[1003],extension=True)["registry_sha256"],
                                 second["registry_sha256"])
                self.assertEqual(publish([1003],[],extension=True)["registry_sha256"],
                                 third["registry_sha256"])

    def test_large_optional_worklist_does_not_abort_or_measure(self):
        ids=list(range(1000,1129));original={**{i:proofs(i) for i in ids},42:proofs(42,complete=True)}
        before=copy.deepcopy(original)
        with patch.object(v216.permanent_enchant_native_E,"measure",side_effect=AssertionError("NO_NATIVE")), \
             patch.object(v216.environment_manifest,"read_json",side_effect=AssertionError("NO_SOURCE_READ")):
            got,report=RECOVER(preflight=preflight(ids),compilation={},collected={},original_receipts=original,binary="fixture",target_ilevel=LEVEL)
        self.assertEqual(got,before);self.assertEqual(original,before)
        self.assertEqual(report["status"],"OPTIONAL_ENCHANT_WORKLIST_LIMIT_PENDING")
        self.assertEqual(report["native_E_pending"],[{"enchant_id":i,"reason":"V632_OPTIONAL_ENCHANT_WORKLIST_UNBOUNDED"} for i in ids])
        self.assertEqual(report["new_native_calls"],0)
        self.assertEqual(report["attempted_enchant_ids"],[])
        self.assertEqual(report["native_E_registered"],0)

    def test_missing_optional_workspace_keeps_original_receipts(self):
        ids=list(range(1000,1128));original={42:proofs(42,complete=True)}
        with tempfile.TemporaryDirectory() as td:
            with patch.object(v216.permanent_enchant_native_E,"measure",side_effect=AssertionError("NO_NATIVE")):
                got,report=RECOVER(preflight=preflight(ids),compilation={"stage_root":str(Path(td)/"missing")},collected={},original_receipts=original,binary="fixture",target_ilevel=LEVEL)
        self.assertEqual(got,original);self.assertEqual(report["status"],"OPTIONAL_ENCHANT_ORIGINAL_SOURCE_NOT_REUSABLE")
        self.assertEqual([r["enchant_id"] for r in report["native_E_pending"]],ids)
        self.assertEqual(report["new_native_calls"],0)

    def test_scoped_native_proof_rejection_is_per_option_not_base(self):
        # Real source reads, sealed representative, actual application-mask
        # predicate and v220 decisions. v230 metadata and v632 Native outputs
        # are synthetic boundary inputs, no real binary run or v212 install.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/"source";folder.mkdir()
            ids=[1001,1002,1003,1004]
            original={**{i:proofs(i) for i in ids},42:proofs(42,complete=True)}
            # One otherwise exact Native pair does not meet the existing
            # product proof status. v220 must reject it independently.
            original[1002]["product_input"]["status"]="PENDING"
            before=copy.deepcopy(original)
            catalog={"manifest_sha256":MANIFEST,"game_build":BUILD,"simc_revision":REV,
                "catalog":{"enchants":{"items":[{"enchant_id":i,"item_class":4,
                    "inventory_type_mask":1<<11,"item_subclass_mask":0} for i in ids]}},
                "enchant_classification":{"rows":[{"enchant_id":i,"unknown_components":[],
                    "static_chmv_rating_present_in_dbc":True,"budget_policy":
                    "STATIC_E_REQUIRES_EXACT_MATCHED_NATIVE_PROFILE_AND_IS_FIXED_INSIDE_G",
                    "static_chmv_stats":["haste_rating"]} for i in ids]}}
            catalog_path=folder/"catalog.json";catalog_path.write_text(json.dumps(catalog),encoding="utf8")
            rep={"game_build":BUILD,"simc_revision":REV,"target_ilevel":LEVEL,
                "selected_G_slot_ids":{"finger1":ITEM},"receipt_sha256":"d"*64,
                "item_data_sha256":"e"*64,"source_seed_receipt_sha256":"f"*64}
            relative="source/rep.json";rep_path=root/relative
            stage=v216.stage_engine.execute_stage(root=root,stage_id="test-representative",stage_version="fixture",
                inputs={"scope":"fixture"},outputs={"candidate":relative},
                execute=lambda:rep_path.write_text(json.dumps(rep),encoding="utf8"))
            profile=folder/"profile.simc";profile.write_text("fixture profile only\n",encoding="utf8")
            profile_sha=v216.digest(profile.read_bytes())
            profile_receipt=folder/"profile.json"
            profile_receipt.write_text(json.dumps({"status":"EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED",
                "physical_profile_sha256":profile_sha,"selected_G_slot_ids":rep["selected_G_slot_ids"],
                "source_candidate_receipt_sha256":rep["receipt_sha256"],"receipt_sha256":"1"*64,
                "game_build_declared_by_simc_source":BUILD,"target_ilevel":LEVEL}),encoding="utf8")
            collected={"fresh_one_spec_simc_representative":{"source_stage":stage,"candidate_path":str(rep_path)},
                "fresh_one_spec_physical_G_probe":{"profile_path":str(profile),"profile_receipt_path":str(profile_receipt)},
                "fresh_lazy_full_pinned_simc_item_source":{"source_dir":str(folder)}}
            pre={**preflight(ids),"source_artifact_sha256":v216.digest(catalog_path.read_bytes())}
            compilation={"stage_root":str(root),"source_catalog_path":str(catalog_path)}
            metadata={"game_build":BUILD,"simc_revision":REV,"source_sha256":"e"*64,"source_receipt_sha256":"f"*64,
                "items":[{"item_id":ITEM,"class_id":4,"subclass_id":0,"inventory_type":11}]}
            def measure(**args):
                eid=args["enchant_id"]
                return {"status":"SIMC_PERMANENT_ENCHANT_EXACT_INITIAL_GEAR_E_UNADMITTED",
                    "fixed_E_unadmitted":{**ZERO,"haste_rating":30},"new_native_calls":1 if eid==1001 else 0,
                    "enchant_id":9999 if eid==1001 else eid,"item_id":ITEM,"slot":"finger1",
                    "target_ilevel":LEVEL,"game_build":BUILD,"simc_revision":REV,
                    "source_profile_sha256":profile_sha,"binary_sha256":"2"*64,
                    "native_case_receipt_sha256":["3"*64,"4"*64],
                    "unbuffed_initial_gear_stats_from_simc":True,"gear_override_used":False,
                    "only_selected_item_enchant_changed":True}
            with patch.object(v216.simc_item_metadata,"from_seed",return_value=metadata), \
                 patch.object(v216.permanent_enchant_native_E,"measure",side_effect=measure) as mocked:
                got,report=RECOVER(preflight=pre,compilation=compilation,collected=collected,
                    original_receipts=original,binary="fixture",target_ilevel=LEVEL)
            self.assertEqual(mocked.call_count,4);self.assertEqual(original,before)
            self.assertEqual(report["status"],"OPTIONAL_ENCHANT_SCALED_E_PARTIAL_PENDING")
            self.assertEqual(report["native_E_pending"],[
                {"enchant_id":1001,"reason":"V632_INTERNAL_EXACT_SCOPED_NATIVE_PROOF_DRIFT"},
                {"enchant_id":1002,"reason":"V632_EXACT_NATIVE_POLICY_A_DECISION_NOT_ELIGIBLE"}])
            self.assertEqual(report["native_E_registered"],2)
            self.assertEqual(report["new_native_calls"],1) # mock accounting retained despite rejection
            self.assertEqual(got[1001],before[1001]);self.assertEqual(got[1002],before[1002]);self.assertEqual(got[42],before[42])
            for eid in (1003,1004):
                self.assertEqual(got[eid]["chmv_budget"]["fixed_E"],{**ZERO,"haste_rating":30})
                candidate={**identity(eid),"slot_status":"RING_HAND_SELECTED_BY_FINAL_USER_EQUIPMENT"}
                self.assertTrue(POLICY.decide(candidate,got[eid])["eligible"])


if __name__=="__main__":unittest.main()
