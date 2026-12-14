"""Lab155: continue exactly the two accepted Lab154 grouped cases.
One existing worker, cap16 unchanged, at most fourteen NEW candidates.
Diagnostic manual source, not current installed-season HTTP admission.
"""
import argparse,hashlib,io,json,pathlib,subprocess,sys,time,zipfile
import py7zr
import v293_local_longrun_session as local
import v291_durable_multiscale_native_runner as durable
import lab131_profileset_group as group
from design_lab154_retained_manual_native import REV,BUILD,CLI_SHA,ZIP_SHA
SID="2b871b2c3b5dbe464aab"
RECEIPT_SHA="03fb782eb64e9d81ad5777af459c5db6d705456e3e3034b0d4d55d8f3c097d2c"
ORIGINAL={"V291_JOURNAL.jsonl":"48ee88f62960b9b54814701a73b808b45c780414f35f7e1e416eeba281f99fe7",
"V291_SESSION.json":"4996cef2a8a301c2f38e674063eca7954161e9ce70889165b96b16783c91502f",
"groups/group_00000/complete.json":"1955ddeddf0bd6dcb8b77327ac4e92e86dc78863f1bfd40dfdc7c628d1e5e81b"}
CACHE_SHA="6964307d5128abf5f9cc18a422c6a117989a56fa6180b6c16b1ab74b4e4650a3"
def need(ok,code):
    if not ok:raise ValueError(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())
def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","retained","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab155_retained_mixed_resume_v1","status":"STARTED",
         "scope":"RETAINED_MANUAL_DIAGNOSTIC_NOT_CURRENT_INSTALLED_V436",
         "new_candidate_ceiling":14,"reused_prefix":2,"new_environment_builds":0,"compile_attempts":0}
    def save():(out/"receipt.json").write_text(json.dumps(rec,sort_keys=True,indent=2),encoding="utf8")
    save()
    try:
        need(sha(a.cli_zip.read_bytes())==ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"CLI_META")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        # Exact archived absolute paths are part of the old requests and seal.
        # Do not rewrite them or silently change any sealed identity.
        folder=a.retained.resolve()/"diagnostic-sessions"/SID
        manifest=read(folder/"generated/manifest.json")
        binary=pathlib.Path(manifest["native_binary"])
        cache=pathlib.Path(manifest["static_cache_json"])
        need(binary==out.parent/"lab154-manual-cli"/"simc.exe" and
             cache==a.prior.resolve()/"new-cache.json","ARCHIVED_ABSOLUTE_PATHS_UNAVAILABLE")
        need(sha(cache.read_bytes())==CACHE_SHA and
             sha((a.retained/"receipt.json").read_bytes())==RECEIPT_SHA,"PRIOR_ARTIFACT_BIND")
        binary.parent.mkdir()
        archive=binary.parent/"simc.7z";archive.write_bytes(packed)
        with py7zr.SevenZipFile(archive) as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=binary.parent)
        need(sha(binary.read_bytes())==CLI_SHA,"CLI_SHA")
        saved=local.config(folder)
        need(saved["native_budget"]==16 and saved["scout_iterations"]==56 and
             saved["research_profileset_group_size"]==2,"ORIGINAL_SEALED_MODE")
        output=local.stage_path(folder,16)/"simc_results"
        for name,digest in ORIGINAL.items():need(sha((output/name).read_bytes())==digest,"ORIGINAL_SHA:"+name)
        prefix=(output/"V291_JOURNAL.jsonl").read_bytes()
        old=durable._load_journal(output/"V291_JOURNAL.jsonl")
        need(len(old)==2 and all(r["profileset_group_start"]==0 for r in old),"ORIGINAL_TWO")
        prior_raw={str(p.relative_to(output)):sha(p.read_bytes()) for p in
                   (output/"groups/group_00000/attempt_000001").glob("case_*.json")}
        need(len(prior_raw)==2 and list(prior_raw.values()) and
             set(prior_raw.values())=={r["native_sha256"] for r in old},"ORIGINAL_RAW")
        def worker(batch,cache_only=False):
            cmd=[sys.executable,str(pathlib.Path(local.__file__).resolve()),"--session",str(folder),
                 "--max-native-calls","16","--batch",str(batch),"--max-elapsed-seconds","120"]
            if cache_only:cmd.append("--cache-only")
            t=time.monotonic()
            with (out/"worker.log").open("ab") as f:
                proc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=180)
            need(proc.returncode==0,"WORKER_EXIT:"+str(proc.returncode)+":"+(out/"worker.log").read_text("utf8",errors="replace")[-2000:])
            return time.monotonic()-t
        rec["worker_wall_seconds"]=worker(14)
        report=read(output/"V291_RESULT.json");rows=durable._load_journal(output/"V291_JOURNAL.jsonl")
        rec.update(new_native=report["new_native_this_invocation"],completed=len(rows),physical_group=report["experimental_profileset_group"]);save()
        need(report["status"]=="BUDGET_EXHAUSTED" and report["completed_cases"]==16 and
             report["new_native_this_invocation"]==14 and report["native_attempts_cumulative"]==16,
             "EXACT_RETAINED_CAP")
        need(rows[:2]==old and (output/"V291_JOURNAL.jsonl").read_bytes().startswith(prefix),
             "ORIGINAL_PREFIX_MUTATED")
        need(sha((output/"V291_SESSION.json").read_bytes())==ORIGINAL["V291_SESSION.json"] and
             sha((output/"groups/group_00000/complete.json").read_bytes())==ORIGINAL["groups/group_00000/complete.json"],
             "ORIGINAL_SEAL_OR_GROUP_MUTATED")
        need(all(sha((output/k).read_bytes())==v for k,v in prior_raw.items()),"ORIGINAL_JSON_MUTATED")
        grouped=[r for r in rows if "profileset_group_start" in r];ordinary=[r for r in rows if "profileset_group_start" not in r]
        precise=[r for r in rows if r["phase"]=="precision"]
        need(len(grouped)>2 and ordinary and len(precise)>=2 and
             all(r["iterations"]==320 for r in precise) and len({r["simc_seed"] for r in rows})==16,
             "MIXED_AND_CONFIRMATION")
        pair=report["confirmed_selected_pair_95"]
        need(pair["distinct_simc_seeds_observed"] is True and
             pair["global_optimum_proven"] is False and report["confidence_for_display"]==.95,
             "CONFIRMED_95")
        raw_paths={}
        for row in rows:
            if "profileset_group_start" in row:
                start=row["profileset_group_start"];root=group.group_root(output,start)
                attempt=read(root/"complete.json")["attempt"]
                path=root/("attempt_%06d"%attempt)/("case_%03d.json"%(row["index"]-start))
            else:path=durable.case_folder(output,row["index"])/"result.json"
            need(sha(path.read_bytes())==row["native_sha256"],"RAW_SHA")
            raw_paths[str(path.relative_to(output))]=row["native_sha256"]
        context=local.result_context(folder);case_key=context["candidate"]["case_key"]
        result=context["user_result"]
        need(result["confidence_level"]==.95 and result["global_optimum_proven"] is False and
             sum(result["observed_first_choice"]["absolute_rating_T"].values())==3108,"RESULT_CONTEXT_95")
        raw=local.export_best(folder,case_key,16)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            meta=json.loads(z.read("observation.json"))
            for name,digest in meta["sha256"].items():need(sha(z.read(name))==digest,"EXPORT_SHA")
        (out/"best.zip").write_bytes(raw)
        rec.update(grouped_candidates=len(grouped),ordinary_candidates=len(ordinary),
                   precision_candidates=len(precise),iterations_total=sum(r["iterations"] for r in rows),
                   confirmed_selected_pair_95=pair,result=result,
                   winner_is_grouped="profileset_evidence" in context,rows=rows)
        save()
        rec["cache_replay_wall_seconds"]=worker(0,True)
        replay=read(output/"V291_RESULT.json")
        need(replay["new_native_this_invocation"]==0 and replay["completed_cases"]==16 and
             replay["summary"]==report["summary"] and replay["confirmed_selected_pair_95"]==pair and
             all(sha((output/k).read_bytes())==v for k,v in raw_paths.items()),"FULL_MIXED_CACHE_REPLAY")
        rec["cache_replay_new_native"]=0
        rec["status"]="PASS_RETAINED_MIXED_WORKER_16_NOT_INSTALLED_ADMISSION"
        # Only developer/public diagnostic evidence, no private user files.
        import shutil
        shutil.copytree(output,out/"simc_results")
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:3000];raise
    finally:
        save();print("LAB155_MIXED_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
