"""Lab130: matched throughput, 14 policy-derived independent candidates.
All 14 individual replays use exact observed seeds. No product scheduler/cache,
no environment build, no private PC assets. Research-only identities.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile
import py7zr
import psutil
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v091_weapon_oil_external_adapter as oil
import v290_multiscale_adaptive_policy as policy

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
ORIGINAL_RECEIPT_SHA="f1d219afafe2d4fb45768990aa7bbc6247ba9d1bd8cbd21a7e40d410e2844bec"
ORIGINAL_INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
ORIGINAL_JSON_SHA="803f5d043cf8460cbe533d5fc679c60f67f9a0dda94a29966cae3c7ff7acef34"
N=14
ITERATIONS=56

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def project(doc):
    sim=doc["sim"]; player=sim["players"][0]; cd=player["collected_data"]
    return {"dps":cd["dps"],"buffed_stats":cd["buffed_stats"],
            "gear":player["gear"],"character":{k:player[k] for k in
                ("name","race","level","specialization","talents","flask","food","potion","augmentation","temporary_enchant")},
            "options":{k:sim["options"][k] for k in ("iterations","seed","threads")}}
def file_sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"design_lab130_profileset_capacity_v1","status":"STARTED",
         "revision":REV,"build":BUILD,"binary_sha256":CLI_SHA,"planned_candidates":N,
         "requested_iterations_per_candidate":ITERATIONS,"process_ceiling":N+1,
         "dps_simulation_ceiling":2*N,"process_attempts":0,"dps_simulations_requested":0,
         "new_environment_builds":0,"new_wcl_calls":0,"compile_attempts":0,
         "product_cache_writes":0,"product_admission":False,"cases":[],"replays":[]}
    def save():
        (out/"receipt.json").write_bytes((json.dumps(rec,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    save()
    try:
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"BUILD_RECEIPT")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab130-cli";cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")
        need(file_sha(a.prior/"receipt.json")==ORIGINAL_RECEIPT_SHA and
             file_sha(a.prior/"dps/input.simc")==ORIGINAL_INPUT_SHA and
             file_sha(a.prior/"dps/result.json")==ORIGINAL_JSON_SHA,"ORIGINAL_ARTIFACT_SHA")
        evidence=json.loads((a.prior/"receipt.json").read_bytes())
        witness=json.loads((a.prior/"dps/native_receipt.json").read_bytes())
        original=json.loads((a.prior/"dps/result.json").read_bytes())
        reference=(a.prior/"dps/input.simc").read_bytes().decode("utf8")
        original_actor=original["sim"]["players"][0]
        need(evidence["status"]=="PASS_ACTUAL_INSTALLED_G_BASELINE_REUSE_AND_ONE_NATIVE" and
             evidence["simc_revision"]==REV and evidence["binary_sha256"]==CLI_SHA and
             witness["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT" and
             witness["input_sha256"]==ORIGINAL_INPUT_SHA and witness["native_json_sha256"]==ORIGINAL_JSON_SHA and
             witness["native_revision"]==REV and witness["simc_binary_sha256"]==CLI_SHA and
             witness["iterations"]==ITERATIONS and witness["target"]==witness["static_rating_verified"] and
             witness["simc_seed"]==original["sim"]["options"]["seed"],"ORIGINAL_BIND")
        need(not any(l.startswith(("seed=","profileset","report_details=","collect_action_sequence=")) for l in reference.splitlines()) and
             "threads=1" in reference.splitlines(),"ORIGINAL_SCOPE")
        zero=dict.fromkeys(numeric.STATS,0)
        need(witness["external_trinkets"]["known_vector"]==zero and original_actor["temporary_enchant"]=="disabled","ZERO_EXTERNAL_SCOPE")
        baseline=dict(witness["target"]);fixed=witness["flask_F_component"]
        # Use actual independent-prefix logic from Lab128, with a declared
        # research 60% cap (same as historical diverse-pilot setting).
        # Not claiming this is the complete installed scenario contract.
        B=sum(baseline.values())
        lower=tuple(fixed[k] for k in policy.STATS)
        upper=(B*60//100,)*4
        prefix=policy.independent_global_prefix([],total=B,lower=lower,upper=upper,
            native_calls_used=0,max_native_calls=64,max_group=N,
            invocation_calls_remaining=64,pending_exists=False,scout_iterations=56,
            confirmation_iterations=320,max_iterations=320)
        need(len(prefix["actions"])==N,"EXACT_PREFIX_COUNT")
        targets=[p["next_request"]["target"] for p in prefix["actions"]]
        rec["research_bounds"]={"B":B,"lower":lower,"upper":upper,"stat_cap_percent":60}
        rec["prefix"]=prefix
        need(len({tuple(t[k] for k in numeric.STATS) for t in targets})==N,"CANDIDATES_NOT_DISTINCT")
        batch=out/"batch";batch.mkdir()
        paths=[batch/("case_%03d.json"%i) for i in range(N)]
        rendered=[numeric.render_static_chmv_candidate(reference,t,fixed,path,ITERATIONS)
                  for t,path in zip(targets,paths)]
        def lean(body):return body+"report_details=0\ncollect_action_sequence=0\n"
        content=lean(rendered[0]["input"])+"seed="+str(witness["simc_seed"])+"\nprofileset_work_threads=1\nprofileset_init_threads=1\n"
        for i in range(1,N):
            for key,v in rendered[i]["raw_gear_override"].items():
                content+='profileset."candidate_%03d"+=gear_%s=%s\n'%(i,key,v)
            content+='profileset."candidate_%03d"+=json2=%s\n'%(i,paths[i])
        def execute(folder,content,count,watch=False):
            inp=folder/"input.simc";inp.write_bytes(content.encode("utf8"))
            rec["process_attempts"]+=1;rec["dps_simulations_requested"]+=count
            need(rec["process_attempts"]<=N+1 and rec["dps_simulations_requested"]<=2*N,"RESEARCH_CAP")
            save();start=time.perf_counter();peak=0;milestones={};child_peak=0
            with (folder/"stdout.txt").open("wb") as stdout,(folder/"stderr.txt").open("wb") as stderr:
                child=subprocess.Popen([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
                try:
                    process=psutil.Process(child.pid)
                    while child.poll() is None:
                        elapsed=time.perf_counter()-start
                        if elapsed>240:
                            child.kill();child.wait();raise TimeoutError("PROCESS_LIMIT")
                        try:
                            mem=process.memory_info()
                            peak=max(peak,mem.rss,getattr(mem,"peak_wset",0))
                            child_peak=max(child_peak,len(process.children(recursive=True)))
                        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                        if watch:
                            # Presence is a progress observation only, not acceptance.
                            seen=sum(p.is_file() and p.stat().st_size>0 for p in paths)
                            for k in (2,4,8,14):
                                if seen>=k:milestones.setdefault(str(k),elapsed)
                        time.sleep(0.05)
                finally:
                    if child.poll() is None:child.kill();child.wait()
            elapsed=time.perf_counter()-start
            if watch:
                seen=sum(p.is_file() and p.stat().st_size>0 for p in paths)
                for k in (2,4,8,14):
                    if seen>=k:milestones.setdefault(str(k),elapsed)
            return {"returncode":child.returncode,"wall_seconds":elapsed,"input_sha256":file_sha(inp),
                    "stdout_sha256":file_sha(folder/"stdout.txt"),"stderr_sha256":file_sha(folder/"stderr.txt"),
                    "sampled_peak_working_set_bytes":peak,"observed_descendant_processes_max":child_peak,
                    "file_presence_milestones_seconds":milestones}
        def accept(i,path,input_sha):
            raw=path.read_bytes();need(0<len(raw)<50_000_000,"JSON2_SIZE")
            req={"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                 "case_key":sha(("LAB130_DIAGNOSTIC:"+input_sha+":"+str(i)).encode()),
                 "target":targets[i],"iterations":ITERATIONS,"input_sha256":input_sha,
                 "simc_binary_sha256":CLI_SHA,"scenario_digest":sha(b"LAB130_DIAGNOSTIC_ONLY"),
                 "raw_gear_override":rendered[i]["raw_gear_override"],"static_flask_F_vector":fixed,
                 "native_revision":REV,"external_trinkets":witness["external_trinkets"],
                 "native_static_target_including_known_trinkets":targets[i],
                 "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],"v091_declaration_O":zero,
                 "v092_base_B":sum(targets[i].values()),"v092_final_T":sum(targets[i].values())}
            actual,doc=oil.ingest_native_bytes(req,raw)
            sim=doc["sim"];actor=sim["players"][0];opts=sim["options"];cd=actor["collected_data"]
            need(actual["static_rating_verified"]==targets[i] and opts["iterations"]==ITERATIONS and opts["threads"]==1 and
                 type(opts["seed"]) is int and opts["seed"]>0 and actual["dps_samples"]>=20,"CASE_RESULT_SCOPE")
            need(all(actor[k]==original_actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"CASE_CHARACTER_OR_CONSUMABLE_DRIFT")
            need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==
                 {k:v.get("encoded_item") for k,v in original_actor["gear"].items()},"GEAR_IDENTITY_DRIFT")
            need(not cd.get("action_sequence") and not cd.get("action_sequence_precombat"),"ACTION_SEQUENCE_NOT_DISABLED")
            return {"index":i,"target":targets[i],"raw_gear_override":rendered[i]["raw_gear_override"],
                    "actual_seed":opts["seed"],"iterations":opts["iterations"],
                    "dps":actual["dps_mean"],"sem":actual["dps_sem"],"samples":actual["dps_samples"],
                    "buffed_CHMV":actual["rating_actual"],"bytes":len(raw),"json_sha256":sha(raw),
                    "reported_simc_elapsed_seconds":sim["statistics"]["elapsed_time_seconds"]},project(doc)
        rec["batch"]=execute(batch,content,N,watch=True);save()
        need(rec["batch"]["returncode"]==0,"BATCH_EXIT")
        observed=[]
        for i,path in enumerate(paths):
            row,projection=accept(i,path,rec["batch"]["input_sha256"])
            rec["cases"].append(row);observed.append(projection);save()
        need(len(rec["cases"])==N,"CASE_COUNT")
        rec["distinct_seeds"]=len({row["actual_seed"] for row in rec["cases"]})
        rec["all_14_consumers_pass"]=True
        rec["total_json_bytes"]=sum(row["bytes"] for row in rec["cases"])
        rec["baseline_seed_matches"]=rec["cases"][0]["actual_seed"]==witness["simc_seed"]
        rec["baseline_dps_matches_original"]=all(rec["cases"][0][k]==witness[w] for k,w in
                                                   (("dps","dps_mean"),("sem","dps_sem"),("samples","dps_samples")))
        save()
        # Replay every observed seed separately; exact paired core and elapsed sum.
        for i in range(N):
            folder=out/("replay_%03d"%i);folder.mkdir()
            path=folder/"result.json"
            single=numeric.render_static_chmv_candidate(reference,targets[i],fixed,path,ITERATIONS)
            body=lean(single["input"])+"seed="+str(rec["cases"][i]["actual_seed"])+"\n"
            timing=execute(folder,body,1);need(timing["returncode"]==0,"REPLAY_EXIT")
            row,projection=accept(i,path,timing["input_sha256"])
            base=observed[i]
            fields={k:projection[k]==base[k] for k in base}
            rec["replays"].append({"index":i,"timing":timing,"result":row,
                                   "projection_equal":all(fields.values()),"fields_equal":fields})
            save()
        need(len(rec["replays"])==N and all(x["projection_equal"] for x in rec["replays"]),"MATCHED_CORE_PARITY")
        rec["standalone_wall_seconds"]=sum(x["timing"]["wall_seconds"] for x in rec["replays"])
        rec["batch_wall_seconds"]=rec["batch"]["wall_seconds"]
        rec["matched_process_wall_reduction_fraction"]=1-rec["batch_wall_seconds"]/rec["standalone_wall_seconds"]
        rec["status"]="PASS_MATCHED_14_PROFILESET_AND_STANDALONE_NOT_PRODUCT_ADMISSION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save()
        # Complete per-case results retained in receipt, compact stdout summary.
        print("LAB130_SUMMARY",json.dumps({k:v for k,v in rec.items() if k!="cases"},sort_keys=True),flush=True)
if __name__=="__main__":main()
