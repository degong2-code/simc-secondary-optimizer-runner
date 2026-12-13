"""Bounded developer Windows A warm-start prospective pilot.

One retained CLI, one real verified installed environment, one completed A
origin and one distinct A target. Existing optimizer and 64-cap unchanged.
No WCL collection, compilation, fake source or borrowed DPS. Not PC replay.
"""
import argparse
import hashlib
import json
import pathlib
import re
import time
import zipfile

import v106_user_session_controller as core
import v113_local_web_api as web
import v216_environment_build_coordinator as owner
import v212_environment_manifest as manifest
import v167_product_season_gear_adapter as gear_adapter
import v848_embellishment_recipe_source as emb_source
import v289_retail_live_build_source as retail
import v293_local_longrun_session as lr
import v101_common_representative_equipment as common
import ssfindout_addon_a_execution as execution
from addon_b_actual_native_71423_once import PIN, BUILD, CLI_SHA, CLI_ZIP_SHA, need
from ssfindout_talent_conversion import file_sha, write_json

B_RECEIPT_SHA="306b46e5b229473a84020191255ce40484da1a4a1b4aadfb48f101568eb44a60"
CAP=64
CHECKPOINTS=(16,24)
ARCHIVED_ORIGIN_SHA="279126d7a60ade58f10cda7bdca9446969641286429ecf9bd5da8a1ffc0c8baf"


def retain_native(output,archive):
    # Only exact public test input/Native/runner evidence, not workspace or secrets.
    files=[output/n for n in ("V291_SESSION.json","V291_JOURNAL.jsonl",
                            "V291_RESULT.json","V291_PROGRESS.json")]
    files+=sorted(p for p in output.glob("cases/case_*/native/*")
                  if p.name in ("input.simc","result.json","native_receipt.json"))
    need(all(p.is_file() and not p.is_symlink() for p in files),"PILOT_NATIVE_EVIDENCE_MISSING")
    total=sum(p.stat().st_size for p in files)
    need(total<=256_000_000,"PILOT_NATIVE_EVIDENCE_BOUND")
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files:z.write(p,p.relative_to(output).as_posix())
    return {"name":archive.name,"sha256":file_sha(archive),"bytes":archive.stat().st_size,
            "files":len(files)}


def selected_pool(catalog,options,gear,stage_root):
    # Same compatibility and exact installed token membership as product;
    # deterministic physical representative, not a claim of best gear.
    original={r["item_id"]:r for group in catalog["catalog"]["gear"]["slot_groups"].values() for r in group}
    trinkets=gear["choices"]["trinket"]
    by_id={r["item_id"]:r for r in trinkets}
    first=(273796,273649) # previously actually admitted 71423 Fire pair
    need(all(i in by_id and "mage/fire" in by_id[i]["compatible_dps_specs"] for i in first),
         "PILOT_PRIOR_TRINKETS_NOT_IN_CURRENT_SOURCE")
    extra=sorted(r["item_id"] for r in trinkets if r["item_id"] not in first
        and "mage/fire" in r["compatible_dps_specs"] and r.get("primary_source_observed")
        and not {"crafted_fixed_gear","selectable_stat_craft"}.intersection(
            original[r["item_id"]].get("source_kinds",[])))
    need(bool(extra),"PILOT_NO_COMPATIBLE_THIRD_TRINKET")
    limits=owner.read_trinket_equipment_limits(stage_root=stage_root,build=BUILD,
                  item_ids=set(first)|set(extra),crafted_ids=set())
    # Exclude positively observed inherent embellishments and shared unique
    # groups for the prospective two-pair test. Full core admission remains.
    def allowed(i):
        return not limits.get(i,{}).get("kind")=="embellishment"
    need(all(allowed(i) for i in first),"PILOT_PRIOR_TRINKET_EMBELLISHMENT")
    def compatible(i):
        a,b=limits.get(first[0],{}),limits.get(i,{})
        return allowed(i) and not (a.get("limit_category_id") is not None and
            a.get("limit_category_id")==b.get("limit_category_id") and
            min(a.get("equipment_quantity",1),b.get("equipment_quantity",1))<2)
    third=next((i for i in extra if compatible(i)),None)
    need(third is not None,"PILOT_NO_PHYSICAL_THIRD_TRINKET")
    candidates=[]
    for r in sorted(gear["choices"]["selectable_stat_craft"],key=lambda x:x["item_id"]):
        slot=r.get("slot_hint");iid=r["item_id"]
        if (slot not in ("wrists","feet","waist","back","neck") or
            "mage/fire" not in r["compatible_dps_specs"] or
            common.inherent_variable_crafted_input(original[iid]) is not None):
            continue
        for token,entry in sorted(options.items()):
            if iid in entry["item_ids"]:
                candidates.append({"slot":slot,"item_id":iid,"ilevel":334,
                    "options":{"crafted_stats":"49/36","embellishment":token}})
    pair=next(([a,b] for a in candidates for b in candidates
        if a["slot"]!=b["slot"] and a["item_id"]!=b["item_id"] and
           a["options"]["embellishment"]!=b["options"]["embellishment"]),None)
    need(pair is not None,"PILOT_NO_TWO_REGISTERED_PHYSICAL_CRAFTS")
    return [*first,third],pair



def archived_preflight(directory):
    """Verify original pilot proposal evidence before any new Native."""
    need(file_sha(directory/"receipt.json")=="128546eecdddf173f0d9442b113abc5a09a8d811ff5aff94e4a9a724d99c8758",
         "PILOT_PREVIOUS_A_RECEIPT_SHA")
    prior=json.loads((directory/"receipt.json").read_bytes())
    need(prior["status"]=="PASS_ACTUAL_A_PAIRED_CHECKPOINT_PILOT" and
         prior["binary_sha256"]==CLI_SHA and prior["source_revision"]==PIN and
         prior["origin_evidence"]["sha256"]==ARCHIVED_ORIGIN_SHA,
         "PILOT_PREVIOUS_A_RECEIPT_SCOPE")
    origin=directory/"origin-native.zip"
    previous=directory/"target-baseline-24.zip"
    need(file_sha(previous)=="8e2d4fb33a323d26f55740f6a00af8b0a8e0bd14ca9eb003eddad5182e17fa1e",
         "PILOT_PREVIOUS_A_TARGET_SHA")
    with zipfile.ZipFile(previous) as z:
        seal=json.loads(z.read("V291_SESSION.json"))
    expected=next(x["proposal"]["vectors"] for x in prior["trials"] if x["arm"]=="warm")
    actual=execution.research_archive_hints(origin,ARCHIVED_ORIGIN_SHA,target_seal=seal)
    need(actual["vectors"]==expected and actual["proposal_only"] is True,
         "PILOT_ARCHIVED_HINTS_REPLAY_DRIFT")
    # Same source and different geometry must never be transferred.
    with zipfile.ZipFile(origin) as z:
        original_seal=json.loads(z.read("V291_SESSION.json"))
    need(not execution.research_archive_hints(origin,ARCHIVED_ORIGIN_SHA,
                target_seal=original_seal)["vectors"],"PILOT_ARCHIVE_SAME_PROFILE")
    need(not execution.research_archive_hints(origin,ARCHIVED_ORIGIN_SHA,
                target_seal=dict(seal,B=seal["B"]+1))["vectors"],"PILOT_ARCHIVE_GEOMETRY")
    try:
        execution.research_archive_hints(origin,"0"*64,target_seal=seal)
    except ValueError:
        pass
    else:
        raise ValueError("PILOT_ARCHIVE_WRONG_SHA_ACCEPTED")
    return prior,origin


def archived_targets(*,prior,options,gear):
    """Choose changed effect before any target DPS, same physical slots/IDs."""
    crafts=json.loads(json.dumps(prior["selected_crafts"]))
    tokens={r["options"]["embellishment"] for r in crafts}
    choices={r["item_id"]:r for r in gear["choices"]["selectable_stat_craft"]}
    need(all(r["item_id"] in choices and
             "mage/fire" in choices[r["item_id"]]["compatible_dps_specs"] and
             r["item_id"] in options[r["options"]["embellishment"]]["item_ids"]
             for r in crafts),"PILOT_ARCHIVED_PHYSICAL_SCOPE_CHANGED")
    change=next(((i,token) for i,r in enumerate(crafts) for token,e in sorted(options.items())
                  if token not in tokens and r["item_id"] in e["item_ids"]),None)
    need(change is not None,"PILOT_NO_DISTINCT_REGISTERED_EFFECT")
    i,token=change;crafts[i]["options"]["embellishment"]=token
    a,b,c=prior["selected_trinket_pool"]
    return [("craft_change",[a,b],crafts,(16,32,64)),
            ("craft_and_trinket_change",[a,c],crafts,(16,32))]


def run_archived_targets(*,prior,origin,options,gear,controls,req,workspace,jobs,root,out,rec,save,phase):
    targets=archived_targets(prior=prior,options=options,gear=gear)
    rec["target_plans"]=[{"name":name,"trinkets":ids,"crafts":crafts,"checkpoints":list(points)}
                         for name,ids,crafts,points in targets]
    rec["planned_dps_native_ceiling"]=sum(2*points[-1] for _,_,_,points in targets)
    save()
    schema=execution.A_RESEARCH_SCHEMA
    for target_index,(name,ids,crafts,points) in enumerate(targets):
        folder=workspace/name
        typed=dict(req,controls=dict(controls,trinket_ids=ids,embellishments=crafts))
        phase(name.upper()+"_PREPARE")
        execution.create_campaign(folder,typed,ids,crafts,sessions_root=root,
                                  locked_trinket_ids=ids,research_cross_axis=True)
        need(execution.campaign_status(folder,schema=schema)["counts"].get("PENDING")==1,
             "PILOT_ARCHIVE_TARGET_PLAN")
        target=execution.advance(folder,jobs,schema=schema,check_lane=True,measure_timing=True)
        need(target["state"]=="PREPARED","PILOT_ARCHIVE_TARGET_PREPARE")
        timing=folder/"V_ADDON_A_PHASE_TIMINGS.jsonl"
        rec.setdefault("preparations",[]).append({"name":name,"session_id":target["session_id"],
                      "timing":[json.loads(line) for line in timing.read_text().splitlines()]})
        save()
        previous=0
        for checkpoint_index,checkpoint in enumerate(points):
            # Alternate first arm by target/checkpoint; preserve identical budgets.
            arms=("warm","baseline") if (target_index+checkpoint_index)%2==0 else ("baseline","warm")
            for arm in arms:
                phase(name.upper()+"_"+arm.upper()+"_"+str(checkpoint))
                start=time.monotonic()
                trial=execution.run_research_warm_trial(folder,jobs,target["ordinal"],arm=arm,
                            max_new_native=checkpoint-previous,max_elapsed_seconds=900,
                            **({"historical_origin":(origin,ARCHIVED_ORIGIN_SHA)} if arm=="warm" else {}))
                elapsed=time.monotonic()-start
                need(trial.get("status")!="NO_COMPATIBLE_HINTS","PILOT_ARCHIVE_NO_COMPATIBLE_HINTS")
                result=trial["result"]
                rec["trials"].append({"target":name,"arm":arm,"checkpoint":checkpoint,
                    "elapsed_seconds":elapsed,"proposal":trial["proposal"],"status":result["status"],
                    "completed_cases":result["completed_cases"],
                    "native_attempts_cumulative":result["native_attempts_cumulative"],
                    "new_native_this_invocation":result["new_native_this_invocation"],
                    "summary":result["summary"],
                    "confirmed_selected_pair_95":result["confirmed_selected_pair_95"]})
                save()
                need(result["native_attempts_cumulative"]==checkpoint and
                     result["completed_cases"]==checkpoint and
                     result["new_native_this_invocation"]==checkpoint-previous,
                     "PILOT_ARCHIVE_CHECKPOINT_NOT_REACHED")
                if checkpoint==points[-1]:
                    arm_root=folder/"research_warm_trials"/str(target["ordinal"])/arm
                    rec["trials"][-1]["evidence"]=retain_native(arm_root/"simc_results",
                                     out/(name+"-"+arm+".zip"))
                    save()
            previous=checkpoint
    rec["status"]="PASS_ACTUAL_A_ARCHIVED_ORIGIN_DIVERSE_PILOT"
    rec["dps_native_attempts"]=sum(x["new_native_this_invocation"] for x in rec["trials"])
    save()
    print("A_WARM_ARCHIVE_PASS",json.dumps({"origin_new_native":0,
        "dps_native_attempts":rec["dps_native_attempts"],
        "environment_native_calls":rec["environment_native_calls"]},sort_keys=True),flush=True)


def main():
    p=argparse.ArgumentParser()
    for n in ("cli-zip","prior-receipt","workspace","out"):
        p.add_argument("--"+n,type=pathlib.Path,required=True)
    p.add_argument("--prior-a-pilot",type=pathlib.Path)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    workspace=a.workspace.resolve();workspace.mkdir(parents=True,exist_ok=False)
    rec={"schema":"addon_a_71423_warm_pilot_v1","status":"STARTED",
         "game_build":BUILD,"source_revision":PIN,"binary_sha256":CLI_SHA,
         "scope":"NEW_DEVELOPER_WINDOWS_A_PROSPECTIVE_NOT_USER_PC_REPLAY",
         "native_cap_per_profile":CAP,"checkpoints":list(CHECKPOINTS),
         "planned_dps_native_ceiling":CAP+2*CHECKPOINTS[-1],
         "compile_attempts":0,"new_wcl_requests":0,"environment_build_attempts":0,
         "environment_native_calls":None,"origin_attempts":0,"trials":[],
         "global_optimum_proven":False}
    def save():write_json(out/"receipt.json",rec)
    def phase(name):
        rec["phase"]=name;save();print("A_WARM_PHASE",name,flush=True)
    app=None;sf=None
    save()
    try:
        if a.prior_a_pilot is not None:
            phase("ARCHIVED_ORIGIN_PREFLIGHT")
            prior_a,archived_origin=archived_preflight(a.prior_a_pilot)
            rec["archived_origin_sha256"]=ARCHIVED_ORIGIN_SHA
            rec["origin_new_native"]=0
            rec["scope"]="NEW_DIVERSE_A_PILOT_ARCHIVED_PROPOSALS_ONLY"
            rec["planned_dps_native_ceiling"]=192
            save()
        phase("EXACT_LIVE_AND_ARTIFACT")
        live=retail.discover(region="KR")
        rec["observed_live_build"]=live["game_build"];save()
        need(live["game_build"]==BUILD,"LIVE_CHANGED_STOP_NO_SUBSTITUTE")
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA and file_sha(a.prior_receipt)==B_RECEIPT_SHA,
             "PILOT_RETAINED_ARTIFACT_SHA")
        prior=json.loads(a.prior_receipt.read_bytes())
        need(prior["status"]=="PASS_ACTUAL_B_INSTALLED_NATIVE_COMPARISON" and
             prior["game_build"]==BUILD and prior["source_sha"]==PIN and
             prior["binary_sha256"]==CLI_SHA,"PILOT_PRIOR_SOURCE_SCOPE")
        talents=next(r["talents"] for r in prior["conversion_cases"] if r["row"]==1)
        root=workspace/"runs"
        app=web.create_app(root=root,update_root=workspace/"managed",
                           token="addon-a-warm-one-shot",update_platform="win32")
        jobs=app.state.jobs;updater=app.state.simc_updates
        jobs.shared_calculation_lane=True
        phase("INSTALL_RETAINED_CLI")
        installed=updater.install_self_built(str(a.cli_zip.resolve()),
                          sevenzip=__import__("v193_simc_local_updater").PY7ZR_TOOL)
        exe=pathlib.Path(installed["active_binary"]).resolve(strict=True)
        need(file_sha(exe)==CLI_SHA and installed["installed"]["source_revision_full"]==PIN
             and installed["installed"]["source_game_build"]==BUILD,"MANAGED_CLI_IDENTITY")
        rec["install_non_dps_smokes"]=installed.get("non_dps_cli_smoke_calls")
        phase("BUILD_EXACT_SEASON_ONCE")
        rec["environment_build_attempts"]=1;save()
        environment=jobs.build_season_environment(game_build=BUILD,target_ilevel=334,
            auto_initial_core_build=True,auto_initial_core_simc_binary=str(exe),
            simc_revision_hint=PIN,source_target_socket_count=4,
            observed_simc_build=BUILD,prefer_installed_variant=True,
            progress=lambda name:phase("ENV_"+name) if isinstance(name,str) and name.isupper() else None)
        rec["environment_native_calls"]=environment.get("native_calls")
        compilation=environment.get("source_compilation") or {}
        verified=compilation.get("verified_environment_install") or {}
        sha=verified.get("manifest_sha256");rec["installed_manifest_sha256"]=sha
        rec["environment_status"]=verified.get("status");save()
        need(environment.get("environment_ready") is True and environment.get("environment_installed") is True
             and verified.get("status")=="FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY"
             and isinstance(sha,str),"EXACT_SEASON_INSTALL_NOT_READY")
        installed_doc,_=manifest.read_json(pathlib.Path(verified["stage_output_path"]))
        manifest.verify_fresh_installed_environment(installed_doc)
        rec["environment_budget"]={k:installed_doc["official_"+k] for k in ("G","J","F","O","B","T")}
        save()
        phase("SELECT_VERIFIED_A_PHYSICAL_POOL")
        matched=owner.find_verified_installed_season_environment(root,334,
            expected_game_build=BUILD,expected_installed_manifest_sha256=sha,
            exact_catalog_documents=True)
        need(matched is not None,"PILOT_INSTALLED_SOURCE_MISSING")
        doc,catalog=matched
        stage=root/"_fresh_season_sources"/("wago_"+BUILD)
        options=emb_source.effective_installed_options(pathlib.Path(verified["stage_output_path"]),doc)
        if not options:
            refresh=owner.refresh_existing_embellishments(stage_root=stage,
                                installed_manifest_sha256=sha,include_options=True)
            rec["embellishment_refresh"]={k:refresh.get(k) for k in
                ("status","reason","option_count","network_calls","native_calls")}
            save();options=refresh.get("options")
        need(bool(options),"PILOT_VERIFIED_EMBELLISHMENTS_UNAVAILABLE")
        gear=gear_adapter.public_installed_v213_candidates(catalog,installed_manifest_sha256=sha)
        if a.prior_a_pilot is not None:
            ids,crafts=prior_a["selected_trinket_pool"],prior_a["selected_crafts"]
        else:
            ids,crafts=selected_pool(catalog,options,gear,stage)
        rec["selected_trinket_pool"]=ids;rec["selected_crafts"]=crafts;save()
        controls=core.standard_controls(("mage","fire"))
        controls.update(race="human",talents=talents,ilevel=334,final_T=None,
                        oil_hands=[],trinket_ids=ids[:2],embellishments=crafts,
                        targets=1,duration_seconds=300)
        req=dict(controls=controls,binary=str(exe),revision=PIN,current_season_product=True,
                 installed_season_game_build=BUILD,installed_manifest_sha256=sha,
                 user_socket_total=4,max_native_calls=CAP,max_new_native_this_invocation=4,
                 max_elapsed_seconds=900,continuous=True)
        if a.prior_a_pilot is not None:
            run_archived_targets(prior=prior_a,origin=archived_origin,options=options,gear=gear,
                 controls=controls,req=req,workspace=workspace,jobs=jobs,root=root,out=out,
                 rec=rec,save=save,phase=phase)
            return
        folder=workspace/"research-campaign"
        schema=execution.A_RESEARCH_SCHEMA
        execution.create_campaign(folder,req,ids,crafts,sessions_root=root,
                                  locked_trinket_ids=[ids[0]],research_cross_axis=True)
        rec["initial_campaign"]=execution.campaign_status(folder,schema=schema);save()
        need(rec["initial_campaign"]["counts"].get("PENDING")==2,
             "PILOT_TWO_SOURCE_ADMISSIBLE_CANDIDATES_REQUIRED")
        phase("ORIGIN_PREPARE")
        origin=execution.advance(folder,jobs,schema=schema,check_lane=True)
        need(origin["state"]=="PREPARED","PILOT_ORIGIN_PREPARE")
        sf=jobs.folder(origin["session_id"]);rec["origin_session"]=sf.name;save()
        phase("ORIGIN_NATIVE")
        need(execution.advance(folder,jobs,schema=schema,check_lane=True)["state"]=="ACTIVE",
             "PILOT_ORIGIN_LAUNCH")
        start=time.monotonic()
        while time.monotonic()-start<900:
            status=jobs.longrun_status(sf)
            rec["origin_attempts"]=status["progress"]["native_attempts"];save()
            need(rec["origin_attempts"]<=CAP,"PILOT_ORIGIN_CAP")
            if not status["active"]:break
            time.sleep(2)
        else:
            jobs.longrun_cancel(sf);raise ValueError("PILOT_ORIGIN_WAIT_BOUND")
        rec["origin_elapsed_seconds"]=time.monotonic()-start;save()
        need(execution.advance(folder,jobs,schema=schema,check_lane=True)["state"]=="COMPLETE",
             "PILOT_ORIGIN_NOT_COMPLETE")
        rec["origin_result"]=execution.read_completed_result(folder,origin["ordinal"],schema=schema)["result"]
        rec["origin_evidence"]=retain_native(lr.stage_path(sf,CAP)/"simc_results",out/"origin-native.zip")
        save()
        phase("TARGET_PREPARE")
        target=execution.advance(folder,jobs,schema=schema,check_lane=True)
        need(target["state"]=="PREPARED" and target["session_id"]!=sf.name,"PILOT_TARGET_PREPARE")
        rec["target_session"]=target["session_id"];rec["target_ordinal"]=target["ordinal"];save()
        previous=0
        for checkpoint in CHECKPOINTS:
            for arm in ("warm","baseline"):
                phase("TARGET_"+arm.upper()+"_"+str(checkpoint))
                start=time.monotonic()
                trial=execution.run_research_warm_trial(folder,jobs,target["ordinal"],arm=arm,
                            max_new_native=checkpoint-previous,max_elapsed_seconds=900)
                elapsed=time.monotonic()-start
                need(trial.get("status")!="NO_COMPATIBLE_HINTS","PILOT_NO_COMPATIBLE_HINTS")
                result=trial["result"]
                rec["trials"].append({"arm":arm,"checkpoint":checkpoint,"elapsed_seconds":elapsed,
                    "proposal":trial["proposal"],"status":result["status"],
                    "completed_cases":result["completed_cases"],
                    "native_attempts_cumulative":result["native_attempts_cumulative"],
                    "new_native_this_invocation":result["new_native_this_invocation"],
                    "summary":result["summary"]})
                save()
                arm_root=folder/"research_warm_trials"/str(target["ordinal"])/arm
                rec["trials"][-1]["evidence"]=retain_native(arm_root/"simc_results",
                                    out/("target-%s-%d.zip"%(arm,checkpoint)))
                save()
                need(result["native_attempts_cumulative"]==checkpoint and
                     result["completed_cases"]==checkpoint,"PILOT_CHECKPOINT_NOT_REACHED")
            previous=checkpoint
        rec["status"]="PASS_ACTUAL_A_PAIRED_CHECKPOINT_PILOT"
        rec["dps_native_attempts"]=rec["origin_attempts"]+sum(
            next(x["native_attempts_cumulative"] for x in reversed(rec["trials"]) if x["arm"]==arm)
            for arm in ("warm","baseline"))
        save();print("A_WARM_PASS",json.dumps({"origin_attempts":rec["origin_attempts"],
            "dps_native_attempts":rec["dps_native_attempts"],"environment_native_calls":rec["environment_native_calls"],
            "checkpoints":CHECKPOINTS},sort_keys=True),flush=True)
    except Exception as exc:
        rec["status"]="BLOCKED"
        rec["problem_type"]=type(exc).__name__
        code=str(exc).split(":",1)[0]
        rec["problem"]=code if re.fullmatch(r"[A-Z][A-Z0-9_]{2,160}",code) else "SEE_LOCAL_CORE_FAILURE"
        if app is not None and sf is not None:
            try:
                if app.state.jobs.is_active(sf):app.state.jobs.longrun_cancel(sf)
            except Exception:pass
        save();print("A_WARM_BLOCKED",rec["phase"],rec["problem_type"],rec["problem"],flush=True)
        raise SystemExit(1)
if __name__=="__main__":main()
