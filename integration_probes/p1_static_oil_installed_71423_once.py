"""Developer-only actual positive-O installation and selected-weapon comparison.
Uses original product build, preparation and worker. No source/receipt forgery.
One real common build, one selected variant, at most one final DPS case.
"""
import argparse
import json
import pathlib
import shutil
import time
from unittest import mock

import v098_target_user_scenario_bootstrap as bootstrap
import v106_user_session_controller as core
import v113_local_web_api as web
import v212_environment_manifest as manifest
import v216_environment_build_coordinator as owner
import v167_product_season_gear_adapter as gear_adapter
import v286_representative_oil_source_binding as oil_source
import v848_embellishment_recipe_source as emb_source
import v289_retail_live_build_source as retail
import v293_local_longrun_session as lr
import v101_common_representative_equipment as common
from addon_b_actual_native_71423_once import PIN, BUILD, CLI_SHA, CLI_ZIP_SHA, need
from addon_a_actual_warm_pilot_71423_once import B_RECEIPT_SHA
from ssfindout_talent_conversion import file_sha, write_json

BUDGET = 12  # diagnostic only; one actual case, not a product policy change
KEYS = ("G_projected_reference_not_native_exact", "effective_G_projected",
        "changed_slots_exact_static_delta", "J", "F", "fixed_O",
        "fixed_L_in_G_once", "fixed_E", "base_B", "final_T")

def verified_install(result):
    row = (result.get("source_compilation") or {}).get("verified_environment_install") or {}
    need(result.get("environment_ready") is True and result.get("environment_installed") is True
         and row.get("status") == "FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
         "P1_ACTUAL_INSTALL_NOT_READY")
    path = pathlib.Path(row["stage_output_path"])
    doc, _ = manifest.read_json(path)
    manifest.verify_fresh_installed_environment(doc)
    need(doc["game_build"] == BUILD and doc["simc_revision"] == PIN
         and doc["manifest_sha256"] == row["manifest_sha256"], "P1_ACTUAL_INSTALL_DRIFT")
    return path, doc

def budget(doc):
    return {k: doc["official_" + k] for k in ("G", "J", "F", "O", "B", "T")}

def select_weapon(catalog, doc, options, masks):
    public = gear_adapter.public_installed_v213_candidates(
        catalog, installed_manifest_sha256=doc["manifest_sha256"])
    raw = {r["item_id"]: r for rows in catalog["catalog"]["gear"]["slot_groups"].values()
           for r in rows}
    eligible = []
    for row in sorted(public["choices"]["selectable_stat_craft"], key=lambda x:x["item_id"]):
        iid = row["item_id"]
        if ("mage/fire" not in row["compatible_dps_specs"] or row["inventory_type"] != 13
            or not oil_source.weapon_metadata_matches_masks(
                row["class_id"], row["subclass_id"], row["inventory_type"], masks)
            or common.inherent_variable_crafted_input(raw[iid]) is not None):
            continue
        for token, entry in sorted(options.items()):
            if iid in entry["item_ids"]:
                eligible.append({"slot":"main_hand","item_id":iid,"ilevel":334,
                                 "options":{"crafted_stats":"49/36","embellishment":token}})
                break
    need(bool(eligible), "P1_NO_SOURCE_COMPATIBLE_CRAFT_WEAPON")
    return eligible[0]

def retain_pairs(stage, out, wanted):
    # Copy only exact case files whose original receipt hashes are requested.
    found = {}
    for path in (stage / "source").glob("v278_*/receipt.json"):
        digest = file_sha(path)
        if digest not in wanted:
            continue
        target = out / "pairs" / path.parent.name
        target.mkdir(parents=True, exist_ok=True)
        for name in ("receipt.json", "input.simc", "native.json", "simc.log"):
            source = path.parent / name
            need(source.is_file() and not source.is_symlink(), "P1_PAIR_RAW_MISSING")
            shutil.copyfile(source, target / name)
        found[digest] = target.name
    need(set(found) == set(wanted), "P1_PAIR_RECEIPT_FILES_MISSING")
    return found

def main():
    p = argparse.ArgumentParser()
    for n in ("cli-zip","prior-receipt","workspace","out"):
        p.add_argument("--"+n, type=pathlib.Path, required=True)
    a = p.parse_args()
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    workspace = a.workspace.resolve(); workspace.mkdir(parents=True, exist_ok=False)
    rec = {"schema":"p1_actual_installed_static_oil_71423_v1","status":"STARTED",
           "game_build":BUILD,"simc_revision":PIN,"binary_sha256":CLI_SHA,
           "environment_build_attempts":0,"dps_native_ceiling":1,
           "new_dps_native_calls":0,"compile_attempts":0,
           "scope":"DEVELOPER_WINDOWS_DIAGNOSTIC_NOT_USER_PC_OR_GLOBAL_OPTIMUM"}
    def save(): write_json(out/"receipt.json", rec)
    def phase(name):
        rec["phase"] = name; save(); print("P1_STATIC_OIL_PHASE",name,flush=True)
    start = time.monotonic()
    save()
    try:
        phase("EXACT_LIVE_AND_RETAINED_CLI")
        live = retail.discover(region="KR")
        rec["observed_live_build"] = live["game_build"]
        need(live["game_build"] == BUILD, "LIVE_CHANGED_STOP_NO_SUBSTITUTE")
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA and file_sha(a.prior_receipt)==B_RECEIPT_SHA,
             "P1_RETAINED_ARTIFACT_SHA")
        prior = json.loads(a.prior_receipt.read_bytes())
        need(prior["status"]=="PASS_ACTUAL_B_INSTALLED_NATIVE_COMPARISON"
             and prior["game_build"]==BUILD and prior["source_sha"]==PIN
             and prior["binary_sha256"]==CLI_SHA, "P1_PRIOR_SOURCE_SCOPE")
        talents = next(r["talents"] for r in prior["conversion_cases"] if r["row"]==1)
        root = workspace / "runs"
        app = web.create_app(root=root,update_root=workspace/"managed",
                             token="static-oil-one-shot",update_platform="win32")
        jobs, updater = app.state.jobs, app.state.simc_updates
        phase("INSTALL_RETAINED_CLI")
        installed = updater.install_self_built(str(a.cli_zip.resolve()),
            sevenzip=__import__("v193_simc_local_updater").PY7ZR_TOOL)
        exe = pathlib.Path(installed["active_binary"]).resolve(strict=True)
        need(file_sha(exe)==CLI_SHA and installed["installed"]["source_revision_full"]==PIN
             and installed["installed"]["source_game_build"]==BUILD,"P1_CLI_IDENTITY")
        rec["install_non_dps_smokes"] = installed.get("non_dps_cli_smoke_calls")
        common_args = dict(game_build=BUILD,target_ilevel=334,simc_revision_hint=PIN,
                           source_target_socket_count=4,observed_simc_build=BUILD,
                           prefer_installed_variant=True)
        phase("BUILD_COMMON_BASE")
        rec["environment_build_attempts"] += 1; save()
        t=time.monotonic()
        base_result = jobs.build_season_environment(**common_args,
            auto_initial_core_build=True,auto_initial_core_simc_binary=str(exe),
            progress=lambda n:phase("BASE_"+n) if isinstance(n,str) and n.isupper() else None)
        rec["base_build_seconds"]=time.monotonic()-t
        rec["base_environment_native_calls"]=base_result.get("native_calls")
        base_path, base_doc = verified_install(base_result)
        rec["base_manifest_sha256"]=base_doc["manifest_sha256"]
        rec["base_budget"]=budget(base_doc); save()
        shutil.copyfile(base_path,out/"base-installed.json")
        flask = base_doc["official_F_physical_source"]["physical_item_id"]
        stage = root/"_fresh_season_sources"/("wago_"+BUILD)
        choices = oil_source.preparation_options_from_sealed_stage(stage_root=stage,game_build=BUILD)
        # Choose the actual source candidate of the prior six-case comparison;
        # this exact test identity is not a production ID/rating whitelist.
        candidates=[r for r in choices["items"] if r["simc_enchant_id"]==8052]
        need(len(candidates)==1,"P1_EXACT_RETAINED_OIL_SOURCE_UNAVAILABLE")
        oilid=candidates[0]["physical_item_id"]; rec["physical_oil"]=candidates[0]; save()
        phase("BUILD_SELECTED_POSITIVE_O_VARIANT")
        rec["environment_build_attempts"] += 1; save()
        t=time.monotonic()
        positive = jobs.build_season_environment(**common_args,native_G_binary=str(exe),
            consumable_native_binary=str(exe),auto_native_F_requested=True,
            auto_native_O_requested=True,selected_flask_item_id=flask,
            selected_oil_item_ids_by_hand={"main_hand":oilid},
            progress=lambda n:phase("OIL_"+n) if isinstance(n,str) and n.isupper() else None)
        rec["positive_build_seconds"]=time.monotonic()-t
        rec["positive_environment_native_calls"]=positive.get("native_calls")
        rec["common_source_preparation_reused"]=(positive.get("zero_history_build") or {}).get(
            "selected_preparation_reused_common_sources")
        path, doc = verified_install(positive)
        rec["positive_manifest_sha256"]=doc["manifest_sha256"]
        rec["positive_budget"]=budget(doc); save()
        shutil.copyfile(path,out/"positive-installed.json")
        for k in ("G","J","F","B"):
            need(doc["official_"+k]==base_doc["official_"+k],"P1_COMMON_BUDGET_DRIFT:"+k)
        physical=doc["official_O_physical_source"]
        proof=physical.get("reusable_static_scopes_by_hand",{}).get("main_hand")
        need(proof is not None and proof["binary_sha256"]==CLI_SHA
             and proof["physical_item_id"]==oilid,"P1_ACTUAL_SCOPED_PROOF_MISSING")
        vector=proof["static_CHMV_vector"]
        need(sum(vector.values())>0 and vector==doc["official_O"]
             and doc["official_T"]==doc["official_B"]+sum(vector.values()),
             "P1_POSITIVE_O_BUDGET_DRIFT")
        rec["installed_scope"]=proof; save()
        rec["installed_pair_files"]=retain_pairs(stage,out,set(proof["native_case_receipt_sha256"])); save()
        phase("SELECT_EXACT_CHANGED_WEAPON")
        matched=owner.find_verified_installed_season_environment(root,334,
            expected_game_build=BUILD,expected_installed_manifest_sha256=doc["manifest_sha256"],
            exact_catalog_documents=True)
        need(matched is not None,"P1_INSTALLED_CATALOG_MISSING")
        _,catalog=matched
        options=emb_source.effective_installed_options(path,doc)
        if not options:
            refreshed=owner.refresh_existing_embellishments(stage_root=stage,
                installed_manifest_sha256=doc["manifest_sha256"],include_options=True)
            options=refreshed.get("options")
        need(bool(options),"P1_EMBELLISHMENT_SOURCE_UNAVAILABLE")
        fresh=jobs.load_fresh_profile_for_user(334,BUILD,selected_oil_hands=["main_hand"],
            selected_oil_item_ids_by_hand={"main_hand":oilid},
            required_gem_layout={"socket_total":4,"special_gem_id":None},
            selected_flask_item_id=flask,expected_installed_manifest_sha256=doc["manifest_sha256"])
        masks=fresh["source_compilation"]["v098_source_only_profile_inputs_unadmitted"][
            "oil_weapon_scope_source_only"]["main_hand"]["masks"]
        weapon=select_weapon(catalog,doc,options,masks)
        rec["selected_weapon"]=weapon; save()
        controls=core.standard_controls(("mage","fire"))
        controls.update(race="human",talents=talents,ilevel=334,final_T=None,
                        oil_hands=["main_hand"],trinket_ids=[273796,273649],
                        embellishments=[weapon],targets=1,duration_seconds=300)
        params=web.UserRequest(controls=controls,binary=str(exe),revision=PIN,
            current_season_product=True,installed_season_game_build=BUILD,
            installed_manifest_sha256=doc["manifest_sha256"],user_socket_total=4,
            selected_flask_item_id=flask,selected_oil_item_ids_by_hand={"main_hand":oilid})
        user,params=jobs._effective_user(params)
        season_controls=web._v680_preflight_optional_consumables(root,params,user)
        preview_args=dict(environment_result=fresh,season_controls=season_controls)
        def preview(**kwargs):
            return bootstrap.preview_from_environment_build(user,workspace/"preview-no-write",
                       exe,PIN,**preview_args,**kwargs)
        phase("NEW_ACTUAL_SELECTED_PREPARATION")
        probe=preview(static_special_probe_only=True)
        need(probe.get("selected_oil_static_scope_diagnostics",{}).get("main_hand")==
             "REUSE_VERIFIED_STATIC_SCOPE" and "selected_oil_measurement_request" not in probe
             and "main_hand" in {r["slot"] for r in probe["changed_G_rows"]["after"]},
             "P1_NEW_REUSE_NOT_ACTUALLY_EXERCISED")
        rec["new_probe_diagnostics"]=probe["selected_oil_static_scope_diagnostics"]; save()
        with mock.patch.object(bootstrap,"resolve_selected_oil_measurements",
                               wraps=bootstrap.resolve_selected_oil_measurements) as measure:
            t=time.monotonic()
            folder,hydrated,environment,_=jobs.prepare_with_internal_special_L(params)
            rec["new_prepare_seconds"]=time.monotonic()-t
            rec["new_prepare_selected_oil_measurement_requests"]=measure.call_count
        need(rec["new_prepare_selected_oil_measurement_requests"]==0,
             "P1_UNEXPECTED_SELECTED_OIL_REMEASUREMENT")
        cache=hydrated["static_cache_path"]
        rec["new_prepare_static_counts"]={k:v for k,v in hydrated.items()
            if k in ("native_new_calls","cache_reused","selected_static_native_calls",
                     "selected_G_delta_native_calls","selected_oil_native_calls")}
        rec["session_id"]=folder.name; save()
        new=preview(selected_static_cache_path=cache)
        need(new["status"]=="B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
             "P1_NEW_COMPLETE_SELECTED_BUDGET_REQUIRED")
        rec["new_budget"]={k:new["budget_preflight"][k] for k in KEYS}
        rec["new_profile_sha256"]=new["source_profile_sha256"]; save()
        phase("OLD_PATH_CONTROLLED_COMPARISON")
        # Diagnostic-only switch in this process. Keep every original owner,
        # applicability check and receipt validation. No production flag.
        with mock.patch.object(bootstrap,"_reuse_installed_static_oil",return_value={}):
            old_probe=preview(static_special_probe_only=True)
            request=old_probe.get("selected_oil_measurement_request")
            need(request is not None and set(request["hands"])=={"main_hand"},
                 "P1_OLD_PATH_MEASUREMENT_NOT_EXERCISED")
            t=time.monotonic()
            witness,calls=bootstrap.resolve_selected_oil_measurements(request,exe,PIN,cache_only=False)
            rec["old_selected_oil_native_calls"]=calls
            rec["old_pair_seconds"]=time.monotonic()-t
            rec["old_selected_oil_vector"]=witness["main_hand"]["static_CHMV_vector_unadmitted"]; save()
            need(calls==2,"P1_EXPECTED_FRESH_OLD_PAIR")
            old=preview(selected_static_cache_path=cache)
        need(old["status"]==new["status"],"P1_OLD_COMPLETE_SELECTED_BUDGET_REQUIRED")
        rec["old_budget"]={k:old["budget_preflight"][k] for k in KEYS}
        rec["old_profile_sha256"]=old["source_profile_sha256"]
        need(rec["old_budget"]==rec["new_budget"] and old["profile_simc"]==new["profile_simc"]
             and rec["old_selected_oil_vector"]==vector,
             "P1_OLD_NEW_NUMERIC_OR_PROFILE_DRIFT")
        rec["old_pair_files"]=retain_pairs(stage,out,set(witness["main_hand"]["native_case_receipt_sha256"]))
        rec["budget_and_profile_parity"]=True; save()
        phase("ACTUAL_EXISTING_WORKER_ONE_CASE")
        # Independent v096 replay in the existing worker, with the production
        # reuse path restored, and one real DPS Native only.
        lr.establish(folder,BUDGET)
        rc=lr.run_worker(folder,BUDGET,1,max_elapsed_seconds=120)
        need(rc==0,"P1_EXISTING_WORKER_BLOCKED")
        output=lr.stage_path(folder,BUDGET)/"simc_results"
        receipts=list(output.glob("cases/case_*/native/native_receipt.json"))
        rec["new_dps_native_calls"]=len(receipts); save()
        need(len(receipts)==1,"P1_ONE_DPS_RECEIPT_REQUIRED")
        rpath=receipts[0]; r=json.loads(rpath.read_bytes())
        need(r["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
             and r["native_revision"]==PIN and r["simc_binary_sha256"]==CLI_SHA
             and r["input_sha256"]==file_sha(rpath.parent/"input.simc")
             and r["native_json_sha256"]==file_sha(rpath.parent/"result.json")
             and r["static_rating_verified"]==r["target"]
             and sum(r["target"].values())==rec["new_budget"]["final_T"],
             "P1_FINAL_NATIVE_STATIC_OR_IDENTITY_DRIFT")
        dest=out/"dps"; dest.mkdir()
        for n in ("input.simc","result.json","native_receipt.json"):
            shutil.copyfile(rpath.parent/n,dest/n)
        rec["final_native"]={k:r[k] for k in ("target","static_rating_verified","dps_mean","dps_sem","iterations")}
        rec["status"]="PASS_ACTUAL_INSTALLED_O_SCOPE_SELECTED_BUDGET_AND_ONE_NATIVE"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED"
        rec["reason"]=str(exc)[:1000]
        raise
    finally:
        rec["wall_seconds"]=round(time.monotonic()-start,6); save()
        print("P1_STATIC_OIL_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
