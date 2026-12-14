"""One actual installed G source reuse comparison, developer-only.

No oil build, no new SimC compile, no duplicate final static probe.
Compare same final-only cache and exact physical user on both paths.
"""
import argparse
import json
import pathlib
import shutil
import time
from unittest import mock

import v046_static_item_cache as cache_mod
import v062_static_budget_bridge as budget
import v098_target_user_scenario_bootstrap as bootstrap
import v101_common_representative_equipment as common
import v106_user_session_controller as core
import v113_local_web_api as web
import v167_product_season_gear_adapter as gear_adapter
import v208_internal_exact_special_L_hydrator as static
import v216_environment_build_coordinator as owner
import v277_zero_history_native_G_stage as g_owner
import v289_retail_live_build_source as retail
import v293_local_longrun_session as lr
import v848_embellishment_recipe_source as emb_source
from addon_b_actual_native_71423_once import PIN, BUILD, CLI_SHA, CLI_ZIP_SHA, need
from addon_a_actual_warm_pilot_71423_once import B_RECEIPT_SHA
from p1_static_oil_installed_71423_once import verified_install, KEYS, BUDGET
from ssfindout_talent_conversion import file_sha, write_json

def copy_files(source, target, names):
    target.mkdir(parents=True,exist_ok=True)
    for name in names:
        path=source/name
        need(path.is_file() and not path.is_symlink(),"G_RAW_FILE_MISSING:"+name)
        shutil.copyfile(path,target/name)

def retain_static_probes(workspace,out):
    # Only this trial's bounded, public generated profile and Native outputs.
    paths=list((workspace/"static-item-probes").glob("*/native.json"))
    need(len(paths)<=2,"G_STATIC_PROBE_CEILING")
    for path in paths:
        copy_files(path.parent,out/"static-probes"/path.parent.name,
                   ("physical.simc","native.json","native.log"))

def main():
    p=argparse.ArgumentParser()
    for name in ("cli-zip","prior-receipt","workspace","out"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    workspace=a.workspace.resolve();workspace.mkdir(parents=True,exist_ok=False)
    rec={"schema":"p1_actual_installed_G_reuse_71423_v1","status":"STARTED",
         "game_build":BUILD,"simc_revision":PIN,"binary_sha256":CLI_SHA,
         "environment_build_attempts":0,"compile_attempts":0,
         "new_dps_native_calls":0,"diagnostic_static_native_ceiling":2,
         "scope":"DEVELOPER_WINDOWS_CONTROLLED_ONE_BASELINE_BATCH_NOT_USER_PC"}
    start=time.monotonic()
    def save():write_json(out/"receipt.json",rec)
    def phase(name):
        rec["phase"]=name;save();print("P1_STATIC_G_PHASE",name,flush=True)
    save()
    try:
        phase("EXACT_LIVE_AND_RETAINED_CLI")
        live=retail.discover(region="KR")
        rec["observed_live_build"]=live["game_build"]
        need(live["game_build"]==BUILD,"LIVE_CHANGED_STOP_NO_SUBSTITUTE")
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA and file_sha(a.prior_receipt)==B_RECEIPT_SHA,
             "G_RETAINED_ARTIFACT_SHA")
        prior=json.loads(a.prior_receipt.read_bytes())
        need(prior["status"]=="PASS_ACTUAL_B_INSTALLED_NATIVE_COMPARISON"
             and prior["game_build"]==BUILD and prior["source_sha"]==PIN
             and prior["binary_sha256"]==CLI_SHA,"G_PRIOR_SOURCE_SCOPE")
        talents=next(r["talents"] for r in prior["conversion_cases"] if r["row"]==1)
        root=workspace/"runs"
        app=web.create_app(root=root,update_root=workspace/"managed",
                           token="static-g-one-shot",update_platform="win32")
        jobs,updater=app.state.jobs,app.state.simc_updates
        phase("INSTALL_RETAINED_CLI")
        installed=updater.install_self_built(str(a.cli_zip.resolve()),
            sevenzip=__import__("v193_simc_local_updater").PY7ZR_TOOL)
        exe=pathlib.Path(installed["active_binary"]).resolve(strict=True)
        need(file_sha(exe)==CLI_SHA and installed["installed"]["source_revision_full"]==PIN
             and installed["installed"]["source_game_build"]==BUILD,"G_CLI_IDENTITY")
        rec["install_non_dps_smokes"]=installed.get("non_dps_cli_smoke_calls")
        phase("BUILD_COMMON_BASE_ONCE")
        rec["environment_build_attempts"]+=1;save()
        t=time.monotonic()
        base=jobs.build_season_environment(game_build=BUILD,target_ilevel=334,
            simc_revision_hint=PIN,source_target_socket_count=4,observed_simc_build=BUILD,
            prefer_installed_variant=True,auto_initial_core_build=True,
            auto_initial_core_simc_binary=str(exe),
            progress=lambda n:phase("BASE_"+n) if isinstance(n,str) and n.isupper() else None)
        rec["base_build_seconds"]=time.monotonic()-t
        rec["base_environment_native_calls"]=base.get("native_calls")
        path,doc=verified_install(base)
        rec["base_manifest_sha256"]=doc["manifest_sha256"]
        rec["base_budget"]={k:doc["official_"+k] for k in ("G","J","F","O","B","T")}
        shutil.copyfile(path,out/"base-installed.json")
        phase("RETAIN_ORIGINAL_G_OWNER")
        original=base["native_G_numeric_source"]
        probe=base["fresh_one_spec_physical_G_probe"]
        folder=pathlib.Path(original["native_run_folder"])
        profile=pathlib.Path(probe["profile_path"])
        prepared_path=pathlib.Path(probe["profile_receipt_path"])
        prepared=json.loads(prepared_path.read_bytes())
        g_sha=doc["trusted_budget_component_source_identities"]["G"]["source_sha256"]
        need(original["status"]=="G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"
             and original["native_json2_sha256"]==g_sha==file_sha(folder/"native.json")
             and original["native_receipt_sha256"]==file_sha(folder/"receipt.json")
             and original["source_profile_receipt_sha256"]==prepared["receipt_sha256"],
             "G_ORIGINAL_OWNER_DRIFT")
        dest=out/"original-G"
        copy_files(folder,dest,("input.simc","native.json","simc.log","receipt.json"))
        shutil.copyfile(profile,dest/"source-profile.simc")
        shutil.copyfile(prepared_path,dest/"source-profile-receipt.json")
        rec["original_G_owner"]={"native_json2_sha256":g_sha,
            "native_receipt_sha256":original["native_receipt_sha256"],
            "profile_receipt_sha256":prepared["receipt_sha256"],
            "selected_G_slot_ids":prepared["selected_G_slot_ids"]}
        save()
        phase("SELECT_ONE_SHARED_EXACT_BASELINE")
        stage=root/"_fresh_season_sources"/("wago_"+BUILD)
        flask=doc["official_F_physical_source"]["physical_item_id"]
        match=owner.find_verified_installed_season_environment(root,334,
            expected_game_build=BUILD,expected_installed_manifest_sha256=doc["manifest_sha256"],
            exact_catalog_documents=True)
        need(match is not None,"G_INSTALLED_CATALOG_MISSING")
        _,catalog=match
        public=gear_adapter.public_installed_v213_candidates(
            catalog,installed_manifest_sha256=doc["manifest_sha256"])
        raw={r["item_id"]:r for rows in catalog["catalog"]["gear"]["slot_groups"].values()
             for r in rows}
        options=emb_source.effective_installed_options(path,doc)
        if not options:
            options=owner.refresh_existing_embellishments(stage_root=stage,
                installed_manifest_sha256=doc["manifest_sha256"],include_options=True).get("options")
        need(bool(options),"G_EMBELLISHMENT_SOURCE_UNAVAILABLE")
        fresh=jobs.load_fresh_profile_for_user(334,BUILD,selected_oil_hands=[],
            required_gem_layout={"socket_total":4,"special_gem_id":None},
            selected_flask_item_id=flask,expected_installed_manifest_sha256=doc["manifest_sha256"])
        # Actual archived reference and Fire share cloak/neck/rings. Choose
        # only source-supported crafts in these non-tier slots, then require
        # exact original G identity of EVERY changed baseline row.
        candidates=[]
        for inv,slot in ((16,"back"),(2,"neck"),(11,"finger1"),(11,"finger2")):
            for row in sorted(public["choices"]["selectable_stat_craft"],key=lambda x:x["item_id"]):
                iid=row["item_id"]
                if ("mage/fire" not in row["compatible_dps_specs"] or row["inventory_type"]!=inv
                    or common.inherent_variable_crafted_input(raw[iid]) is not None):continue
                token=next((k for k,v in sorted(options.items()) if iid in v["item_ids"]),None)
                if token:
                    candidates.append({"slot":slot,"item_id":iid,"ilevel":334,
                        "options":{"crafted_stats":"49/36","embellishment":token}})
                    break
        need(candidates,"G_NO_COMPATIBLE_SHARED_SLOT_CRAFT")
        rec["candidate_rejections"]=[]
        picked=None
        for craft in candidates:
            try:
                controls=core.standard_controls(("mage","fire"))
                controls.update(race="human",talents=talents,ilevel=334,final_T=None,
                    oil_hands=[],trinket_ids=[273796,273649],
                    embellishments=[craft],targets=1,duration_seconds=300)
                params=web.UserRequest(controls=controls,binary=str(exe),revision=PIN,
                    current_season_product=True,installed_season_game_build=BUILD,
                    installed_manifest_sha256=doc["manifest_sha256"],user_socket_total=4,
                    selected_flask_item_id=flask)
                user,params=jobs._effective_user(params)
                season_controls=web._v680_preflight_optional_consumables(root,params,user)
                staged=bootstrap.preview_from_environment_build(user,workspace/"preview-no-write",
                    exe,PIN,environment_result=fresh,season_controls=season_controls,
                    static_special_probe_only=True)
                delta=staged["changed_G_rows"]
                need(not staged["special_rows"] and delta["before"] and delta["after"],
                     "G_EXPECTED_CRAFT_ONLY_CHANGED_ROWS")
                ids=[budget.exact_identity(budget.undecorated_special(r)) for r in delta["before"]]
                need(all(i["options"]=={} and i["ilevel"]==334 for i in ids),
                     "G_CHANGED_BASELINE_NOT_BARE")
                source_ids=prepared["selected_G_slot_ids"]
                need(all(source_ids.get(r["slot"])==r["item_id"] for r in delta["before"]),
                     "G_REFERENCE_AND_USER_BASELINE_DO_NOT_OVERLAP")
                need(len(g_owner.reuse_installed_plain_records(sessions_root=root,
                    environment_result=fresh,identities=ids))==len(set(cache_mod.digest(i) for i in ids)),
                    "G_ACTUAL_SOURCE_REPLAY_NOT_AVAILABLE")
                picked=(user,params,season_controls,staged,craft,ids)
                break
            except Exception as exc:
                rec["candidate_rejections"].append({"craft":craft,"reason":str(exc)[:300]})
                save()
        need(picked is not None,"G_NO_EXACT_REAL_BASELINE_OVERLAP")
        user,params,season_controls,staged,craft,ids=picked
        rec["selected_craft"]=craft
        rec["baseline_identities"]=ids
        phase("ONE_COMMON_FINAL_STATIC_PROBE")
        # Both paths start from exactly the same final-only cache. This one
        # original physical query is common work, not an extra comparison.
        initial=cache_mod.empty_cache()
        final=staged["changed_G_rows"]["after"]
        missing=static._missing_rows(initial,final)
        t=time.monotonic()
        records,calls,raw_sha=static._native_batch(root,exe,PIN,static.MAX_SECONDS,
            staged["profile"],final,missing,optional_trinkets=staged["trinket_rows"])
        rec["common_final_static_seconds"]=time.monotonic()-t
        rec["common_final_static_native_calls"]=calls
        need(calls==1,"G_EXPECTED_ONE_COMMON_FINAL_NATIVE")
        cache_mod.merge_native(initial,records)
        need(not static._missing_rows(initial,final)
             and all(budget.get_native_secondary(initial,r) is not None for r in staged["trinket_rows"]),
             "G_FINAL_OR_OPTIONAL_TRINKET_NOT_OBSERVED")
        need(len(static._missing_rows(initial,staged["changed_G_rows"]["before"]))==len(ids),
             "G_BASELINE_ALREADY_CACHED_OR_DUPLICATE")
        initial_path=static.snapshot(root,initial)
        shutil.copyfile(initial_path,out/"common-final-cache.json")
        rec["common_final_cache_sha256"]=file_sha(initial_path)
        rec["common_final_native_sha256"]=raw_sha
        retain_static_probes(workspace,out);save()
        params=params.model_copy(update={"static_cache":str(initial_path)})
        source_catalog=pathlib.Path(fresh["source_compilation"]["source_catalog_path"])
        def preview(cache):
            return bootstrap.preview_from_environment_build(user,workspace/"preview-no-write",
                exe,PIN,environment_result=fresh,season_controls=season_controls,
                selected_static_cache_path=cache)
        def summary(h):
            return {k:h.get(k) for k in ("native_new_calls","selected_static_native_calls",
                    "selected_G_delta_native_calls","environment_G_baseline_variants_reused")}
        phase("ACTUAL_NEW_PATH")
        actual_hydrate=static.hydrate
        timing={}
        def timed(*args,**kwargs):
            t=time.monotonic()
            try:return actual_hydrate(*args,**kwargs)
            finally:timing["seconds"]=time.monotonic()-t
        with mock.patch.object(static,"hydrate",side_effect=timed), \
             mock.patch.object(g_owner,"reuse_installed_plain_records",
                               wraps=g_owner.reuse_installed_plain_records) as reuse:
            t=time.monotonic()
            session,new_h,environment,_=jobs.prepare_with_internal_special_L(params)
            rec["new_full_prepare_seconds"]=time.monotonic()-t
            rec["new_hydrate_seconds"]=timing["seconds"]
            rec["new_reuse_attempts"]=reuse.call_count
        rec["new_counts"]=summary(new_h);save()
        need(rec["new_reuse_attempts"]==1 and new_h["selected_static_native_calls"]==0
             and new_h["environment_G_baseline_variants_reused"]==len(ids),
             "G_NEW_PATH_DID_NOT_SKIP_ACTUAL_BASELINE")
        new_cache=pathlib.Path(new_h["static_cache_path"])
        shutil.copyfile(new_cache,out/"new-cache.json")
        write_json(out/"new-start-receipt.json",new_h["start_receipt"])
        new=preview(new_cache)
        need(new["status"]=="B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
             "G_NEW_COMPLETE_PROFILE_REQUIRED")
        rec["new_budget"]={k:new["budget_preflight"][k] for k in KEYS}
        rec["new_profile_sha256"]=new["source_profile_sha256"]
        (out/"new-final.simc").write_bytes(new["profile_simc"].encode("utf8"))
        save()
        phase("CONTROLLED_OLD_BASELINE_BATCH")
        # Reuse the same pre-finalized cache and exact user/profile. Disable
        # only the new optional import in this developer process.
        need(file_sha(initial_path)==rec["common_final_cache_sha256"],
             "G_COMMON_START_CACHE_CHANGED")
        with mock.patch.object(g_owner,"reuse_installed_plain_records",return_value=[]):
            t=time.monotonic()
            old_h=static.hydrate(user,root,exe,PIN,existing=initial_path,
                source_catalog_path=source_catalog,environment_result=fresh,
                season_controls=season_controls)
            rec["old_hydrate_seconds"]=time.monotonic()-t
        rec["old_counts"]=summary(old_h)
        retain_static_probes(workspace,out);save()
        need(old_h["selected_static_native_calls"]==1,"G_OLD_EXPECTED_ONE_BASELINE_NATIVE")
        old_cache=pathlib.Path(old_h["static_cache_path"])
        shutil.copyfile(old_cache,out/"old-cache.json")
        write_json(out/"old-start-receipt.json",old_h["start_receipt"])
        old=preview(old_cache)
        need(old["status"]==new["status"],"G_OLD_COMPLETE_PROFILE_REQUIRED")
        rec["old_budget"]={k:old["budget_preflight"][k] for k in KEYS}
        rec["old_profile_sha256"]=old["source_profile_sha256"]
        (out/"old-final.simc").write_bytes(old["profile_simc"].encode("utf8"))
        left,right=cache_mod.load(new_cache),cache_mod.load(old_cache)
        need(all(left["variants"][cache_mod.digest(i)]["static"]==
                 right["variants"][cache_mod.digest(i)]["static"] for i in ids),
             "G_EXACT_ITEM_STATIC_MISMATCH")
        need(rec["new_budget"]==rec["old_budget"] and new["profile_simc"]==old["profile_simc"],
             "G_OLD_NEW_NUMERIC_OR_PROFILE_DRIFT")
        rec["budget_profile_exact_item_parity"]=True
        rec["controlled_old_static_calls"]=calls+old_h["selected_static_native_calls"]
        rec["controlled_new_static_calls"]=calls+new_h["selected_static_native_calls"]
        rec["controlled_hydrate_delta_seconds"]=rec["old_hydrate_seconds"]-rec["new_hydrate_seconds"]
        rec["timing_scope"]="same final-only cache; single new-first comparison; includes scoped snapshot I/O; no whole-run speedup claim"
        save()
        phase("ACTUAL_NEW_WORKER_ONE_CASE")
        lr.establish(session,BUDGET)
        rc=lr.run_worker(session,BUDGET,1,max_elapsed_seconds=120)
        need(rc==0,"G_EXISTING_WORKER_BLOCKED")
        output=lr.stage_path(session,BUDGET)/"simc_results"
        receipts=list(output.glob("cases/case_*/native/native_receipt.json"))
        rec["new_dps_native_calls"]=len(receipts);save()
        need(len(receipts)==1,"G_ONE_DPS_RECEIPT_REQUIRED")
        rpath=receipts[0];r=json.loads(rpath.read_bytes())
        need(r["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
             and r["native_revision"]==PIN and r["simc_binary_sha256"]==CLI_SHA
             and r["input_sha256"]==file_sha(rpath.parent/"input.simc")
             and r["native_json_sha256"]==file_sha(rpath.parent/"result.json")
             and r["static_rating_verified"]==r["target"]
             and sum(r["target"].values())==rec["new_budget"]["final_T"],
             "G_FINAL_NATIVE_STATIC_OR_IDENTITY_DRIFT")
        copy_files(rpath.parent,out/"dps",("input.simc","result.json","native_receipt.json"))
        rec["final_native"]={k:r[k] for k in ("target","static_rating_verified","dps_mean","dps_sem","iterations")}
        rec["status"]="PASS_ACTUAL_INSTALLED_G_BASELINE_REUSE_AND_ONE_NATIVE"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:1000]
        raise
    finally:
        rec["wall_seconds"]=round(time.monotonic()-start,6);save()
        print("P1_STATIC_G_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)

if __name__=="__main__":main()
