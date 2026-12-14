"""One new v290 control at the exact archived Lab156 source/cap.
Reuse all 64 prior cubic results; no new cubic run, no installed-source claim.
Different Windows jobs and independent seeds: descriptive comparison only.
"""
import argparse,hashlib,io,json,math,pathlib,subprocess,sys,time,zipfile
import py7zr
import v106_user_session_controller as core
import v293_local_longrun_session as local
import v291_durable_multiscale_native_runner as durable
import lab131_profileset_group as groups
from design_lab156_retained_cubic_worker import REV,BUILD,CLI_SHA,ZIP_SHA

SID="dd35608c9ed5e3213e99"
HASHES={
    "receipt.json":"993631ffc3a820e8894c7dd61dd7ea3ce5646cd118dcaabff51a2e5f5c82c47e",
    "user.json":"c6fb104b48190f798faa85d295366693fd71f0514d16b187376a35e7049c4c21",
    "V106_SESSION_IDENTITY.json":"01907d3c1c27002019a6871e26da437b1038cb42731fd599335667a72713a98c",
    "generated/manifest.json":"53c620b7faf3e8ed47477aded06b040e380f633538864839614be9430c1137cb",
    "generated/scenario.json":"73532bd5859b65c9671531c3690e0cffcf9c7cfd59911df52d9c60a348e978a9",
    "generated/profile.simc":"8ea1a6031cc554ebba7cf00ad112ee5629f32f4ffcfa92838896205ea506521b",
    "generated/fillers.json":"ad48ad033ec77da7632de3e4beec45c65752898bc9c0b5bc326b42620f5b7ea5",
    "generated/v291_longrun_64/simc_results/V291_SESSION.json":"49ed1396c77d69b0667c654e58d2818ca95fb24876e1196f699cc350406148ff",
    "generated/v291_longrun_64/simc_results/V291_RESULT.json":"de133d7259ecaf06d5c011617014038ebae2dad692836e9feeb183ee5db616fd",
    "generated/v291_longrun_64/simc_results/V291_JOURNAL.jsonl":"a964a7925b27ef4f39cecc41ce02c6d4b0d02dd4b35babfa2fb3853edbc7f318"}
CACHE_SHA="6964307d5128abf5f9cc18a422c6a117989a56fa6180b6c16b1ab74b4e4650a3"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
def need(ok,code):
    if not ok:raise ValueError(code)
def output_path(output,row):
    if "profileset_group_start" not in row:
        return durable.case_folder(output,row["index"])/"result.json"
    start=row["profileset_group_start"];root=groups.group_root(output,start)
    attempt=read(root/"complete.json")["attempt"]
    return root/("attempt_%06d"%attempt)/("case_%03d.json"%(row["index"]-start))

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","cubic","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab157_same_source_cap64_control_v1","status":"STARTED",
        "scope":"MATCHED_ARCHIVED_MANUAL_SOURCE_NOT_CURRENT_INSTALLED_V436_OR_USER_PC",
        "new_candidate_ceiling":64,"reused_cubic_candidates":64,"new_environment_builds":0,
        "compile_attempts":0,"controlled_wall_comparison":False,"matched_rng":False}
    def save():(out/"receipt.json").write_text(json.dumps(rec,sort_keys=True,indent=2),encoding="utf8")
    save()
    try:
        archived=a.cubic.resolve()/"diagnostic-sessions"/SID
        for name,digest in HASHES.items():
            path=a.cubic/"receipt.json" if name=="receipt.json" else archived/name
            need(sha(path.read_bytes())==digest,"ARCHIVED_FILE_SHA:"+name)
        prior=read(a.cubic/"receipt.json")
        need(prior["status"]=="PASS_ACTUAL_CUBIC64_FOUR_WAVES_RETAINED_MANUAL_WORKER_NOT_INSTALLED",
             "CUBIC_RECEIPT")
        oldout=archived/"generated/v291_longrun_64/simc_results"
        seal=read(oldout/"V291_SESSION.json");oldreport=read(oldout/"V291_RESULT.json")
        oldrows=durable._load_journal(oldout/"V291_JOURNAL.jsonl")
        need(oldrows==prior["rows"] and len(oldrows)==64 and oldreport["completed_cases"]==64
             and oldreport["confirmed_selected_pair_95"]==prior["confirmed_pair"],"CUBIC_JOURNAL")
        for row in oldrows:
            need(sha(output_path(oldout,row).read_bytes())==row["native_sha256"],"CUBIC_RAW_SHA")
        need(sha(a.cli_zip.read_bytes())==ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"CLI_META")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab157-cli";cli.mkdir()
        archive=cli/"simc.7z";archive.write_bytes(packed)
        with py7zr.SevenZipFile(archive) as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";cache=a.prior.resolve()/"new-cache.json"
        need(sha(binary.read_bytes())==CLI_SHA and sha(cache.read_bytes())==CACHE_SHA,"BINARY_CACHE_SHA")
        olduser=read(archived/"user.json")
        need(read(archived/"V106_SESSION_IDENTITY.json")["user"]==olduser and
             olduser["combat"]["research_cubic24"] is True,"CUBIC_USER")
        user=json.loads(json.dumps(olduser));del user["combat"]["research_cubic24"]
        folder=core.store_session(user,out/"diagnostic-sessions",binary,REV,cache)
        need(folder.name!=SID,"DISTINCT_PLANNER_SESSION")
        g=folder/"generated";g.mkdir()
        for name in ("profile.simc","scenario.json","fillers.json"):
            (g/name).write_bytes((archived/"generated"/name).read_bytes())
        manifest=read(archived/"generated/manifest.json")
        manifest.update(native_binary=str(binary),static_cache_json=str(cache))
        (g/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2),encoding="utf8")
        prepared=local.establish(folder,64);ctx=prepared["context"];output=prepared["paths"]["output_dir"]
        # Match every semantic v093 context field and exact generated files,
        # rather than assuming equal budget alone means equal source.
        need(ctx["identity"]==seal["context"],"MATCHED_FULL_CONTEXT")
        B,lo,hi=durable.constraints.bounds(ctx["bundle"]["prepared"]["scenario"],
                                          durable.adaptive.feasible_budget(ctx,prepared["flask"]))
        need(B==seal["B"] and durable.constraints.to_target(lo)==seal["lower"] and
             durable.constraints.to_target(hi)==seal["upper"] and
             prepared["flask"]==seal["flask_F"],"MATCHED_BOUNDS")
        need(local.config(folder)["research_profileset_group_size"]==24 and
             "research_cubic24" not in local.config(folder),"CONTROL_POLICY")
        rec.update(control_session=folder.name,context=ctx["identity"],B=B,
            lower=seal["lower"],upper=seal["upper"],cubic_session=SID,
            retained_receipt_sha256=HASHES["receipt.json"]);save()
        def worker(batch,continuous=False,cache_only=False):
            cmd=[sys.executable,str(pathlib.Path(local.__file__).resolve()),"--session",str(folder),
                 "--max-native-calls","64","--batch",str(batch),"--max-elapsed-seconds","180"]
            if continuous:cmd.append("--continuous")
            if cache_only:cmd.append("--cache-only")
            t=time.monotonic()
            with (out/"worker.log").open("ab") as log:
                proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=240)
            need(proc.returncode==0,"WORKER_EXIT:"+str(proc.returncode)+":"+(out/"worker.log").read_text("utf8",errors="replace")[-2000:])
            return time.monotonic()-t
        rec["first_worker_seconds"]=worker(24)
        first=read(output/"V291_RESULT.json")
        need(first["completed_cases"]==24 and first["new_native_this_invocation"]==24,"FIRST24_CONTROL")
        first_prefix=(output/"V291_JOURNAL.jsonl").read_bytes()
        rec["remaining_worker_seconds"]=worker(0,continuous=True)
        report=read(output/"V291_RESULT.json");rows=durable._load_journal(output/"V291_JOURNAL.jsonl")
        rec.update(completed=len(rows),new_native_after_resume=report["new_native_this_invocation"],
                   physical_group=report["experimental_profileset_group"]);save()
        need(report["policy"]=="v290_multiscale_noisy_simplex_policy_v1" and
             len(rows)==report["completed_cases"]==report["native_attempts_cumulative"]==64 and
             report["new_native_this_invocation"]==40 and report["status"]=="BUDGET_EXHAUSTED" and
             (output/"V291_JOURNAL.jsonl").read_bytes().startswith(first_prefix),"CONTROL_CAP_AND_RESUME")
        control_seal=read(output/"V291_SESSION.json")
        need({k:v for k,v in seal.items() if k!="experimental_cubic24"}==control_seal,
             "MATCHED_SEAL_EXCEPT_PLANNER")
        paths={};grouped=0
        for i,row in enumerate(rows):
            path=output_path(output,row);raw=path.read_bytes()
            need(sha(raw)==row["native_sha256"] and sum(row["final_T"].values())==3108 and
                 row["samples"]==row["iterations"]-1,"CONTROL_RAW_ROW")
            paths[path]=sha(raw);grouped+=int("profileset_group_start" in row)
        need(len({r["simc_seed"] for r in rows})==64 and
             not ({r["simc_seed"] for r in rows}&{r["simc_seed"] for r in oldrows}),"DISTINCT_REAL_SEEDS")
        ctx_result=local.result_context(folder);pair=report["confirmed_selected_pair_95"]
        need(pair and pair["distinct_simc_seeds_observed"] and not pair["global_optimum_proven"],
             "CONTROL_CONFIRMED_PAIR")
        best=local.export_best(folder,ctx_result["candidate"]["case_key"],64)
        with zipfile.ZipFile(io.BytesIO(best)) as z:
            meta=json.loads(z.read("observation.json"))
            for name,digest in meta["sha256"].items():need(sha(z.read(name))==digest,"CONTROL_EXPORT_SHA")
        (out/"best.zip").write_bytes(best)
        rec["cache_only_worker_seconds"]=worker(0,cache_only=True)
        replay=read(output/"V291_RESULT.json")
        need(replay["new_native_this_invocation"]==0 and replay["summary"]==report["summary"] and
             replay["confirmed_selected_pair_95"]==pair and all(sha(p.read_bytes())==v for p,v in paths.items()),
             "CONTROL_CACHE_REPLAY")
        actual_group=report["experimental_profileset_group"]
        need(actual_group["group_failed_process_exits"]==actual_group["group_launch_intents_without_exit_record"]==0,
             "CONTROL_GROUP_EXIT")
        def summary(r,p,seconds,processes,size):
            return {"candidate_count":len(r),"unique_targets":len({tuple(sorted(x["target"].items())) for x in r}),
              "precision_count":sum(x["phase"]=="precision" for x in r),
              "iterations":sum(x["iterations"] for x in r),"worker_seconds":seconds,
              "processes":processes,"json2_bytes":size,
              "best_confirmed_dps":p["first_dps"],"best_confirmed_sem":p["first_sem"],
              "best_confirmed_target":p["first_target"]}
        control=summary(rows,pair,rec["first_worker_seconds"]+rec["remaining_worker_seconds"],
            64-grouped+actual_group["group_successful_process_exits"],sum(p.stat().st_size for p in paths))
        cubic=summary(oldrows,prior["confirmed_pair"],prior["first_wave_worker_seconds"]+prior["remaining_worker_seconds"],
            4,sum(w["json2_bytes"] for w in prior["waves"]))
        gap=cubic["best_confirmed_dps"]-control["best_confirmed_dps"]
        half=durable.search.Z95*math.hypot(cubic["best_confirmed_sem"],control["best_confirmed_sem"])
        rec.update(control=control,cubic=cubic,grouped_control_candidates=grouped,control_rows=rows,
            control_result=ctx_result["user_result"],control_pair=pair,cache_replay_new_native=0,
            cubic_minus_control_dps=gap,nominal_selected_pair95=[gap-half,gap+half],
            quality_equivalence_proven=False,global_optimum_proven=False,
            multiplicity_and_winner_bias_not_corrected=True)
        rec["status"]="PASS_SAME_SOURCE_CAP64_DIAGNOSTIC_NOT_CONTROLLED_TIMING_OR_INSTALLED"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:3000];raise
    finally:
        save();print("LAB157_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
