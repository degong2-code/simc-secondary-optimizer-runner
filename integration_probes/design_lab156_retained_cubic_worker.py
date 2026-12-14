"""Lab156: one actual cubic 24/16/16/8 worker, same retained manual profile.
Reuse authenticated source and binary from Lab154; no environment rebuild.
Separate planner and session; not a comparison or current installed admission.
"""
import argparse, copy, hashlib, io, json, pathlib, subprocess, sys, time, zipfile
import py7zr
import v106_user_session_controller as core
import v096_unified_product_entry as entry
import v293_local_longrun_session as local
import v291_durable_multiscale_native_runner as durable
import v063_numeric_injection as numeric
import lab131_profileset_group as group

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
G_RECEIPT_SHA="f1d219afafe2d4fb45768990aa7bbc6247ba9d1bd8cbd21a7e40d410e2844bec"
INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
JSON_SHA="803f5d043cf8460cbe533d5fc679c60f67f9a0dda94a29966cae3c7ff7acef34"
BUDGET=64
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2),encoding="utf8")
def need(ok,code):
    if not ok:raise ValueError(code)

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab156_retained_cubic_worker_v1","status":"STARTED",
         "scope":"DEVELOPER_MANUAL_T_ARCHIVED_PROFILE_REAL_WORKER_NOT_INSTALLED_OR_HTTP_ADMISSION",
         "revision":REV,"binary_sha256":CLI_SHA,"new_dps_candidate_ceiling":64,
         "environment_builds":0,"compile_attempts":0,"waves":[]}
    def save():write(out/"receipt.json",rec)
    save()
    try:
        need(sha(a.cli_zip.read_bytes())==ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"CLI_META")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab156-manual-cli";cli.mkdir()
        (cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(sha(binary.read_bytes())==CLI_SHA,"CLI_SHA")
        prior=a.prior
        need(sha((prior/"receipt.json").read_bytes())==G_RECEIPT_SHA and
             sha((prior/"dps/input.simc").read_bytes())==INPUT_SHA and
             sha((prior/"dps/result.json").read_bytes())==JSON_SHA,"PRIOR_RAW_SHA")
        evidence=read(prior/"receipt.json");witness=read(prior/"dps/native_receipt.json")
        original=read(prior/"dps/result.json");profile=(prior/"new-final.simc").read_bytes()
        cache=prior/"new-cache.json"
        start=read(prior/"new-start-receipt.json")
        need(evidence["status"]=="PASS_ACTUAL_INSTALLED_G_BASELINE_REUSE_AND_ONE_NATIVE" and
             evidence["new_profile_sha256"]==sha(profile) and
             start["static_cache"]["sha256"]==sha(cache.read_bytes()) and
             witness["native_json_sha256"]==JSON_SHA and witness["input_sha256"]==INPUT_SHA and
             witness["target"]==witness["static_rating_verified"] and
             witness["simc_seed"]==original["sim"]["options"]["seed"],"PRIOR_SOURCE_BIND")
        B=evidence["new_budget"]["base_B"];T=evidence["new_budget"]["final_T"]
        F=witness["flask_F_component"];zero=dict.fromkeys(numeric.STATS,0)
        need(B==T==3108 and evidence["new_budget"]["J"]==92 and sum(F.values())==165 and
             evidence["new_budget"]["fixed_O"]==zero and witness["external_trinkets"]["known_vector"]==zero,
             "EXACT_ARCHIVED_BUDGET_SCOPE")
        lines=profile.decode("utf8").splitlines()
        assignments=dict(l.split("=",1) for l in lines if "=" in l)
        rows=[]
        for slot in sorted(core.bootstrap.item_mod.SLOTS):
            if slot not in assignments:continue
            parts=assignments[slot].split(",")
            fields=dict(x.split("=",1) for x in parts[1:])
            iid=int(fields.pop("id"));level=int(fields.pop("ilevel"))
            need(fields.pop("source")=="local","GEAR_SOURCE")
            rows.append({"slot":slot,"item_id":iid,"ilevel":level,"options":fields})
        groups={"tier":[],"special":[],"crafted":[],"trinkets":[]};fillers=[]
        for row in rows:
            slot=row["slot"]
            if slot.startswith("trinket"):groups["trinkets"].append(row)
            elif slot in {"head","shoulders","hands","legs"}:groups["tier"].append(row)
            elif "crafted_stats" in row["options"]:groups["crafted"].append(row)
            else:fillers.append(row)
        need(len(rows)==16 and len(groups["tier"])==4 and len(groups["crafted"])==1,"EXACT_ARCHIVED_GEAR")
        char={"class":"mage","spec":"fire","race":assignments["race"],"talents":assignments["talents"],"role":"spell"}
        common_combat={"fight_style":"Patchwerk","targets":1,"duration_seconds":300,
            "vary_combat_length_pct":20,"fixed_time":True,"raid_buffs":True,"bloodlust":"on_pull",
            "external_buffs":[],"events":[]}
        manifest_base={"schema":entry.SCHEMA,"profile_simc":"profile.simc","scenario_json":"scenario.json",
          "fillers_json":"fillers.json","static_cache_json":str(cache.resolve()),"weapon_layout":"one_hand_frill",
          "oil_hands":[],"flask_F":F,"seed_targets_B":[dict.fromkeys(numeric.STATS,777),
          dict(zip(numeric.STATS,(700,854,777,777)))],"native_binary":str(binary),
          "native_revision":REV,"output_dir":"simc_results","scouts":1,"material_scouts":1,
          "native_limit":6,"step":100,"cancel_file":"CANCEL","manual_final_T":T,
          entry.EXTERNAL_R_FIELD:durable.oil.EXTERNAL_R_POLICY}
        sessions_root=out/"diagnostic-sessions"
        pair={"report_details":False,"collect_action_sequence":False}
        controls=core.standard_controls(("mage","fire"))
        controls.update(race=char["race"],talents=char["talents"],oil_hands=[],
            trinket_ids=[273796,273649],targets=1,duration_seconds=300,final_T=T,
            embellishments=groups["crafted"],report_options=pair,vary_combat_length_pct=20,fixed_time=True)
        controls.update(research_profileset_group_size=24,research_cubic24=True)
        user=core.user_scenario(controls,allow_inherent_variable=True)
        folder=core.store_session(user,sessions_root,binary,REV,cache)
        g=folder/"generated";g.mkdir()
        body=profile.decode("utf8")+"report_details=0\ncollect_action_sequence=0\n"
        (g/"profile.simc").write_bytes(body.encode())
        cfg={"schema":durable.scenario.SCHEMA,"character":char,"source":{"kind":"user_supplied","profile_sha256":sha(body.encode())},
            "target":{"mode":"derived_ilevel","ilevel":334,"manual_total":None,"manual_total_scope":None},
            "equipment":groups,"consumables":{"gem_budget_J":92,"flask_budget_F":165,
                "special_gem_id":None,"flask":assignments["flask"],"food":"disabled","potion":"disabled",
                "weapon_temporary":None,"weapon_temporary_fixed_rating":zero},
            "combat":{**common_combat,"report_options":pair},
            "constraints":{"min_fraction":dict.fromkeys(numeric.STATS,0.0),"max_fraction":dict.fromkeys(numeric.STATS,1.0),
                "minimum_rating":zero,"max_single_stat_percent":60},
            "runtime":{"scout_iterations":35,"confirm_iterations":320,"max_native_calls":6,"seed":1,"threads":1,"resume":True}}
        write(g/"scenario.json",cfg);write(g/"fillers.json",fillers);write(g/"manifest.json",manifest_base)
        prepared=local.establish(folder,BUDGET);ctx=prepared["context"];identity=ctx["identity"]
        outdir=prepared["paths"]["output_dir"]
        total,lo,hi=durable.constraints.bounds(ctx["bundle"]["prepared"]["scenario"],
            durable.adaptive.feasible_budget(ctx,prepared["flask"]))
        need(total==B and identity["approved_final_T"]==T,"MANUAL_T_BOUNDARY")
        import lab135_method_policy as cubic
        kwargs,initial=durable.cubic_preflight(ctx,prepared["flask"],outdir,
            max_native_calls=BUDGET,group_size=24)
        rec.update(session_id=folder.name,B=B,T=T,initial_plans=initial,
                   source_profile_sha256=identity["source_profile_sha256"],
                   original_source_receipt_sha256=G_RECEIPT_SHA)
        save()
        def worker(batch,cache_only=False,continuous=False):
            cmd=[sys.executable,str(pathlib.Path(local.__file__).resolve()),"--session",str(folder),
                 "--max-native-calls","64","--batch",str(batch),"--max-elapsed-seconds","180"]
            if cache_only:cmd.append("--cache-only")
            if continuous:cmd.append("--continuous")
            t=time.monotonic()
            with (out/"worker.log").open("ab") as log:
                proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
            need(proc.returncode==0,"ACTUAL_WORKER_EXIT:"+str(proc.returncode)+":"+
                 (out/"worker.log").read_text("utf8",errors="replace")[-2000:])
            return time.monotonic()-t
        # Deliberately pause at the first complete wave, then finish the same
        # sealed session without rerunning it. No extra Native for the guard.
        rec["first_wave_worker_seconds"]=worker(24)
        first=read(outdir/"V291_RESULT.json")
        rec["first_completed"]=first["completed_cases"];save()
        need(first["completed_cases"]==first["new_native_this_invocation"]==24 and
             first["status"]=="PAUSED_INVOCATION_NATIVE_BUDGET","FIRST_WAVE_BOUNDARY")
        prefix=(outdir/"V291_JOURNAL.jsonl").read_bytes()
        group0=group.group_root(outdir,0)
        original_complete=sha((group0/"complete.json").read_bytes())
        rec["remaining_worker_seconds"]=worker(0,continuous=True)
        report=read(outdir/"V291_RESULT.json")
        rows=durable._load_journal(outdir/"V291_JOURNAL.jsonl")
        rec.update(completed=len(rows),new_native_after_resume=report["new_native_this_invocation"],
                   physical_group=report["experimental_profileset_group"]);save()
        need(len(rows)==report["completed_cases"]==report["native_attempts_cumulative"]==64 and
             report["new_native_this_invocation"]==40 and report["status"]=="BUDGET_EXHAUSTED" and
             report["policy"]==cubic.SCHEMA,"FINAL_CAP")
        need((outdir/"V291_JOURNAL.jsonl").read_bytes().startswith(prefix) and
             sha((group0/"complete.json").read_bytes())==original_complete,"ORIGINAL_WAVE_MUTATED")
        need(report["experimental_profileset_group"]["group_process_launch_intents"]==4 and
             report["experimental_profileset_group"]["group_successful_process_exits"]==4 and
             len({r["simc_seed"] for r in rows})==64 and
             sum(r["iterations"] for r in rows)==5696,"PHYSICAL_LOGICAL_AND_SEEDS")
        raw_paths={}
        for start,count,it in ((0,24,56),(24,16,56),(40,16,56),(56,8,320)):
            root=group.group_root(outdir,start)
            receipt=read(root/"complete.json");plan=receipt["manifest"]["plans"]
            need(plan==cubic.plans(rows[:start],**kwargs) and len(plan)==count,
                 "EXACT_MEASURED_WAVE_PLAN")
            attempt=root/("attempt_%06d"%receipt["attempt"])
            bytes_total=0
            for j,r in enumerate(rows[start:start+count]):
                path=attempt/("case_%03d.json"%j)
                raw=path.read_bytes();bytes_total+=len(raw)
                need(r["profileset_group_start"]==start and r["iterations"]==it and
                     sum(r["final_T"].values())==T and sha(raw)==r["native_sha256"] and
                     r["samples"]==it-1,"RAW_JSON2_ROW_BIND")
                raw_paths[str(path.relative_to(outdir))]=sha(raw)
            rec["waves"].append({"start":start,"count":count,"iterations":it,
                 "process_wall_seconds":receipt["exit"]["wall_seconds"],"json2_bytes":bytes_total,
                 "complete_sha256":sha((root/"complete.json").read_bytes())})
        rec["rows"]=rows
        result=local.result_context(folder)
        need(result["user_result"]["confidence_level"]==.95 and
             not result["user_result"]["global_optimum_proven"] and
             result["profileset_evidence"]["profile_is_reconstructed_not_executed"],"RESULT_CONTEXT")
        pair=report["confirmed_selected_pair_95"]
        need(pair and pair["distinct_simc_seeds_observed"] and not pair["global_optimum_proven"],
             "CONFIRMED_PAIR")
        best=local.export_best(folder,result["candidate"]["case_key"],64)
        with zipfile.ZipFile(io.BytesIO(best)) as z:
            meta=json.loads(z.read("observation.json"))
            need(meta["candidate_profile_executed"] is False,"GROUP_EXPORT_SCOPE")
            for path,digest in meta["sha256"].items():need(sha(z.read(path))==digest,"EXPORT_SHA")
        (out/"best.zip").write_bytes(best)
        rec.update(result=result["user_result"],confirmed_pair=pair,
                   winner_slot=result["profileset_evidence"]["slot"],iterations_total=5696)
        save()
        rec["cache_only_worker_seconds"]=worker(0,cache_only=True)
        replay=read(outdir/"V291_RESULT.json")
        need(replay["new_native_this_invocation"]==0 and replay["completed_cases"]==64 and
             replay["summary"]==report["summary"] and replay["confirmed_selected_pair_95"]==pair and
             all(sha((outdir/k).read_bytes())==v for k,v in raw_paths.items()),"CACHE_ONLY_PARITY")
        rec["cache_replay_new_native"]=0
        rec["status"]="PASS_ACTUAL_CUBIC64_FOUR_WAVES_RETAINED_MANUAL_WORKER_NOT_INSTALLED"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:3000];raise
    finally:
        save();print("LAB156_CUBIC_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
