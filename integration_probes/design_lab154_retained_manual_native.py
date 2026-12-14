"""Developer-only retained exact profile, real v096/v293/v291 execution.
Not an installed-season source replay or a normal HTTP profile plan.
No new environment build, no patch to product admission, six fresh candidates.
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
N=2
BUDGET=16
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
    rec={"schema":"lab154_retained_manual_source_actual_v1","status":"STARTED",
         "scope":"DEVELOPER_MANUAL_T_ARCHIVED_PROFILE_REAL_WORKER_NOT_INSTALLED_OR_HTTP_ADMISSION",
         "revision":REV,"binary_sha256":CLI_SHA,"new_dps_candidate_ceiling":6,
         "environment_builds":0,"compile_attempts":0,"arms":{}}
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
        cli=out.parent/"lab154-manual-cli";cli.mkdir()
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
        sessions_root=out/"diagnostic-sessions";setups=[]
        for name,details,action,grouped in (("full",True,True,False),("lean",False,False,False),("grouped",False,False,True)):
            pair={"report_details":details,"collect_action_sequence":action}
            controls=core.standard_controls(("mage","fire"))
            controls.update(race=char["race"],talents=char["talents"],oil_hands=[],
                trinket_ids=[273796,273649],targets=1,duration_seconds=300,final_T=T,
                embellishments=groups["crafted"],report_options=pair,vary_combat_length_pct=20,fixed_time=True)
            if grouped:controls["research_profileset_group_size"]=2
            user=core.user_scenario(controls,allow_inherent_variable=True)
            folder=core.store_session(user,sessions_root,binary,REV,cache)
            g=folder/"generated";g.mkdir()
            body=profile.decode("utf8")+"report_details="+str(int(details))+"\ncollect_action_sequence="+str(int(action))+"\n"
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
            prefix=group.independent_global_prefix([],total=total,lower=lo,upper=hi,
                native_calls_used=0,max_native_calls=BUDGET,max_group=N,invocation_calls_remaining=N,
                pending_exists=False,scout_iterations=identity["scout_iterations"],
                confirmation_iterations=identity["confirm_iterations"],max_iterations=identity["confirm_iterations"])
            plans=[{"index":x["index"],"phase":x["next_request"]["phase"],
                "target":x["next_request"]["target"],"iterations":x["next_request"]["iterations"],
                "decision":x["decision"]} for x in prefix["actions"]]
            need(len(plans)==N,"PREFIX")
            req=[durable._request(ctx,prepared["flask"],outdir,p)[0] for p in plans]
            need(not grouped or all(group.eligible_profile(r) for r in req),"EXACT_ARCHIVED_PROFILE_ELIGIBLE")
            stable=[l for l in req[0]["input"].splitlines() if not l.startswith(("report_details=","collect_action_sequence=","json2="))]
            arm={"session_id":folder.name,"plans":plans,"common_input_sha256":sha(("\n".join(stable)+"\n").encode()),
                "B":B,"T":T,"native_calls":0,"profile_eligible":group.eligible_profile(req[0])}
            rec["arms"][name]=arm;save();setups.append((name,folder,outdir,plans,arm))
        need(len({a["common_input_sha256"] for a in rec["arms"].values()})==1 and
             rec["arms"]["full"]["plans"]==rec["arms"]["lean"]["plans"]==rec["arms"]["grouped"]["plans"],
             "MATCHED_ACTUAL_SOURCE_AND_POLICY")
        def worker(folder,batch,cache_only=False):
            cmd=[sys.executable,str(pathlib.Path(local.__file__).resolve()),"--session",str(folder),
                 "--max-native-calls",str(BUDGET),"--batch",str(batch),"--max-elapsed-seconds","120"]
            if cache_only:cmd.append("--cache-only")
            t=time.monotonic()
            with (folder/"V293_WORKER.log").open("ab") as log:
                proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=180)
            need(proc.returncode==0,"ACTUAL_WORKER_EXIT:"+str(proc.returncode)+":"+
                 (folder/"V293_WORKER.log").read_text("utf8",errors="replace")[-2000:])
            return time.monotonic()-t
        for name,folder,outdir,plans,arm in setups:
            arm["worker_wall_seconds"]=worker(folder,N)
            report=read(outdir/"V291_RESULT.json");rows=durable._load_journal(outdir/"V291_JOURNAL.jsonl")
            arm["native_calls"]=report["new_native_this_invocation"];save()
            need(report["completed_cases"]==report["native_attempts_cumulative"]==arm["native_calls"]==N and
                [{k:r[k] for k in ("index","phase","target","iterations")} for r in rows]==
                [{k:r[k] for k in ("index","phase","target","iterations")} for r in plans],"EXACT_V290_PREFIX")
            grouped=name=="grouped"
            if grouped:
                need(report["experimental_profileset_group"]["group_process_launch_intents"]==1 and
                    all(r.get("profileset_group_start")==0 for r in rows),"PHYSICAL_GROUP")
                paths=[outdir/"groups/group_00000/attempt_000001"/("case_%03d.json"%i) for i in range(N)]
            else:paths=[durable.case_folder(outdir,i)/"result.json" for i in range(N)]
            before={str(p.relative_to(outdir)):sha(p.read_bytes()) for p in paths}
            need(all(sha(p.read_bytes())==r["native_sha256"] for p,r in zip(paths,rows)) and
                 len({r["simc_seed"] for r in rows})==N,"RAW_AND_SEED")
            arm.update(rows=rows,json2_bytes=sum(p.stat().st_size for p in paths),
                physical_group=report.get("experimental_profileset_group"))
            context=local.result_context(folder)
            need(context["user_result"]["confidence_level"]==.95 and
                 not context["user_result"]["global_optimum_proven"],"RESULT_95")
            case_key=context["candidate"]["case_key"]
            with zipfile.ZipFile(io.BytesIO(local.export_best(folder,case_key,N))) as z:
                meta=json.loads(z.read("observation.json"))
                for filename,digest in meta["sha256"].items():need(sha(z.read(filename))==digest,"EXPORT_SHA")
                need(("candidate.simc" in z.namelist())==grouped,"EXPORT_SCOPE")
                arm["winner_slot"]=context["profileset_evidence"]["slot"] if grouped else None
            if grouped:
                cancel=local.stage_path(folder,BUDGET)/"CANCEL";cancel.touch()
                worker(folder,2)
                paused=read(outdir/"V291_RESULT.json")
                need(paused["status"]=="PAUSED_USER_CANCEL" and paused["completed_cases"]==N and
                     paused["new_native_this_invocation"]==0,"CANCEL_WITH_COMPLETED_GROUP")
                cancel.unlink()
            arm["cache_only_wall_seconds"]=worker(folder,0,cache_only=True)
            replay=read(outdir/"V291_RESULT.json")
            need(replay["completed_cases"]==N and replay["new_native_this_invocation"]==0 and
                replay["summary"]==report["summary"] and
                all(sha((outdir/k).read_bytes())==v for k,v in before.items()),"CACHE_REPLAY")
            arm["cache_replay_native"]=0;save()
        rec["status"]="PASS_ACTUAL_V096_V293_V291_NATIVE_MANUAL_DIAGNOSTIC_NOT_INSTALLED_ADMISSION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:3000];raise
    finally:
        save();print("LAB154_MANUAL_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
