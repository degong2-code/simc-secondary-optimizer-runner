"""Lab129 developer-only partial output and forced interruption witness.
No product cache/receipt writes, no claim that hard kill is normal cancel.
Authenticate original Lab127 archive before reusing its exact input/outputs.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile
import py7zr
import v063_numeric_injection as numeric
import v091_weapon_oil_external_adapter as oil

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
RECEIPT_SHA="b5a69b928526f665abd041ab47dc29c2e6eeb71c0ca700cccc9f8245f3444dc6"
ORDER=[1,2,3,0] # baseline-last *logical* order, no change to physical execution
FIXED=dict.fromkeys(numeric.STATS,0)
FIXED["versatility_rating"]=165

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def file_sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def write(path,value):
    path.write_bytes((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())

def classify(raw,row,original_doc,*,archived=False):
    if raw is None:return "ABSENT"
    try:
        if archived:need(sha(raw)==row["json_sha256"],"ARCHIVE_HASH_MISMATCH")
        need(0<len(raw)<50_000_000,"SIZE")
        doc=json.loads(raw)
        check=numeric.validate_static_native(doc,{
            "raw_gear_override":row["raw_gear_override"],
            "flask_component_in_T":FIXED,"expected_static_rating":row["target"]},REV)
        oil._check_native_oil({"v091_expected_temporary_enchant":"disabled"},doc)
        a=doc["sim"]["players"][0];b=original_doc["sim"]["players"][0]
        opt=doc["sim"]["options"];old=original_doc["sim"]["options"]
        need(type(opt["seed"]) is int and opt["seed"]>0 and opt["iterations"]==56 and opt["threads"]==1,"OPTIONS")
        need(check["dps_samples"]==row["samples"]==55,"EXPECTED_COMPLETE_SAMPLE_COUNT_THIS_FIXTURE")
        need(all(a[k]==b[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"ACTOR")
        need({k:v.get("encoded_item") for k,v in a["gear"].items()}==
             {k:v.get("encoded_item") for k,v in b["gear"].items()},"GEAR")
        need(all(opt[k]==old[k] for k in ("fight_style","desired_targets","max_time","vary_combat_length","fixed_time","optimal_raid")),"COMBAT")
        # This is an additional *archived fixture* comparison, NOT a general
        # inverse stat formula or proof of static rating from buffed stats.
        need(check["actual_buffed_stats_rating"]==row["buffed_CHMV"],"FIXTURE_BUFFED_CHMV_MISMATCH")
        if archived:need(opt["seed"]==row["actual_seed"] and check["dps_mean"]==row["dps"] and check["dps_sem"]==row["sem"],"ARCHIVE_RESULT_DRIFT")
        return "ARCHIVE_VALID" if archived else "STRUCTURALLY_COMPLETE_QUARANTINED"
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,UnicodeError) as exc:
        return "REJECTED:"+type(exc).__name__+":"+str(exc)[:160]

def contiguous(order,states,ok):
    accepted=[]
    for i in order:
        if states[str(i)]!=ok:break
        accepted.append(i)
    return accepted

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab129_partial_recovery_research_v1","status":"STARTED",
         "process_attempts":0,"candidate_ceiling":4,"reserved_candidate_slots":0,
         "actual_candidate_starts":None,"product_admission":False,
         "product_cache_writes":0,"new_environment_builds":0,"new_wcl_calls":0}
    def save():write(out/"receipt.json",rec)
    save()
    try:
        raw_receipt=(a.prior/"receipt.json").read_bytes()
        need(sha(raw_receipt)==RECEIPT_SHA,"LAB127_RECEIPT")
        prior=json.loads(raw_receipt)
        need(prior["status"]=="PASS_64_DISTINCT_CANDIDATES_NOT_PRODUCT_ADMISSION" and prior["revision"]==REV and prior["binary_sha256"]==CLI_SHA and prior["distinct_seeds"]==64,"LAB127_SCOPE")
        src=(a.prior/"batch/input.simc").read_bytes()
        need(sha(src)==prior["batch"]["input_sha256"],"LAB127_INPUT")
        rows={i:prior["cases"][i] for i in range(4)}
        original={i:(a.prior/"batch"/("case_%03d.json"%i)).read_bytes() for i in range(4)}
        docs={i:json.loads(raw) for i,raw in original.items()}
        good={str(i):classify(original[i],rows[i],docs[i],archived=True) for i in range(4)}
        need(set(good.values())=={"ARCHIVE_VALID"},"ARCHIVE_REPORTS")
        # Negative cases use authentic bytes; only selected inputs are removed,
        # truncated, tampered or exchanged. No Native or synthetic DPS.
        scenarios={"all":dict(original),"baseline_missing":{i:original[i] for i in (1,2,3)},
                   "only_first_child":{1:original[1]},
                   "middle_missing":{0:original[0],1:original[1],3:original[3]},
                   "truncated":{**original,2:original[2][:len(original[2])//2]},
                   "swapped":{**original,1:original[2],2:original[1]},
                   "changed_valid_json":{**original,1:original[1]+b" "}}
        outcomes={}
        for name,data in scenarios.items():
            states={str(i):classify(data.get(i),rows[i],docs[i],archived=True) for i in range(4)}
            outcomes[name]={"states":states,
                "baseline_first_prefix":contiguous([0,1,2,3],states,"ARCHIVE_VALID"),
                "baseline_last_prefix":contiguous(ORDER,states,"ARCHIVE_VALID"),
                "reserved_slots":4,"automatic_retry_permitted":False}
        need(outcomes["baseline_missing"]["baseline_first_prefix"]==[] and
             outcomes["baseline_missing"]["baseline_last_prefix"]==[1,2,3],"BASELINE_ORDER")
        need(outcomes["only_first_child"]["baseline_last_prefix"]==[1],"CHILD_PREFIX")
        need(outcomes["middle_missing"]["baseline_first_prefix"]==[0,1] and
             outcomes["middle_missing"]["baseline_last_prefix"]==[1],"GAP")
        need(all(outcomes[x]["states"]["1" if x!="truncated" else "2"].startswith("REJECTED") for x in ("truncated","swapped","changed_valid_json")),"NEGATIVE_CASE")
        rec["archive_fault_matrix"]=outcomes;save()
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["cli_sha256"]==CLI_SHA and meta["source_game_build"]=="12.1.7.71423" and meta["binary_embedded_build_verified"] is True,"CLI_BUILD")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab129-cli";cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")
        batch=out/"interrupted";batch.mkdir()
        paths={i:batch/("case_%03d.json"%i) for i in range(4)}
        # Exact prior options for baseline and first three variants; only output
        # destination changes and remaining 60 variants are omitted.
        lines=[]
        for line in src.decode().splitlines():
            if line.startswith("profileset."):
                if not any(line.startswith('profileset."candidate_%03d"+='%i) for i in (1,2,3)):continue
                if "+=json2=" in line:
                    i=int(line.split('candidate_')[1][:3])
                    line=line.split("+=json2=")[0]+"+=json2="+str(paths[i])
            elif line.startswith("json2="):
                line="json2="+str(paths[0])
            lines.append(line)
        need(sum("+=json2=" in l for l in lines)==3 and sum(l.startswith("json2=") for l in lines)==1,"BATCH_SHAPE")
        body=("\n".join(lines)+"\n").encode()
        inp=batch/"input.simc";inp.write_bytes(body)
        # Reservation written before spawn, all four are uncertain until
        # proven otherwise. This is diagnostic accounting, not product state.
        reservation={"input_sha256":sha(body),"physical_slots":[0,1,2,3],
            "logical_order":ORDER,"reserved_slots":4,"actual_starts":None,
            "state":"LAUNCH_INTENT_NO_AUTOMATIC_RETRY","product_admission":False}
        with (batch/"reservation.json").open("wb") as f:
            import os
            f.write(json.dumps(reservation,sort_keys=True).encode());f.flush();os.fsync(f.fileno())
        rec["reserved_candidate_slots"]=4;rec["process_attempts"]=1;save()
        start=time.perf_counter();killed=False;seen=None
        with (batch/"stdout.txt").open("wb") as stdout,(batch/"stderr.txt").open("wb") as stderr:
            child=subprocess.Popen([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
            try:
                while child.poll() is None:
                    if time.perf_counter()-start>30:raise TimeoutError("PROBE_TIMEOUT")
                    if paths[1].is_file():
                        try:raw=paths[1].read_bytes()
                        except OSError:raw=None
                        if classify(raw,rows[1],docs[1])=="STRUCTURALLY_COMPLETE_QUARANTINED":
                            seen=time.perf_counter()-start
                            # Deliberately hard termination to model a crash.
                            # It is NOT the product's after-current-case cancel.
                            child.kill();child.wait(timeout=10);killed=True;break
                    time.sleep(.005)
            finally:
                if child.poll() is None:child.kill();child.wait()
        rec["interruption"]={"hard_kill_requested":killed,"returncode":child.returncode,
             "first_child_complete_observed_seconds":seen,"wall_seconds":time.perf_counter()-start,
             "input_sha256":file_sha(inp),"stdout_sha256":file_sha(batch/"stdout.txt"),
             "stderr_sha256":file_sha(batch/"stderr.txt"),"normal_after_case_cancel_proven":False}
        states={};evidence={}
        for i,path in paths.items():
            raw=path.read_bytes() if path.is_file() else None
            states[str(i)]=classify(raw,rows[i],docs[i])
            if raw is not None:evidence[str(i)]={"bytes":len(raw),"sha256":sha(raw)}
        rec["interruption"].update(states=states,raw_evidence=evidence,
            baseline_first_structural_prefix=contiguous([0,1,2,3],states,"STRUCTURALLY_COMPLETE_QUARANTINED"),
            baseline_last_structural_prefix=contiguous(ORDER,states,"STRUCTURALLY_COMPLETE_QUARANTINED"),
            committed_product_cases=0,automatic_retry_permitted=False)
        need(killed and child.returncode!=0,"FORCED_INTERRUPTION_NOT_OBSERVED")
        need(states["1"]=="STRUCTURALLY_COMPLETE_QUARANTINED","FIRST_CHILD_NOT_RETAINED")
        rec["status"]="PASS_ARCHIVE_FAULTS_AND_REAL_HARD_KILL_NOT_PRODUCT_RECOVERY"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB129_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
