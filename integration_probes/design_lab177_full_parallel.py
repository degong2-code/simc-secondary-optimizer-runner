"""Lab177 matched same-host full adaptive Cubic64 one versus four workers. Diagnostic only; reuse exact planner and static raw-byte consumer, no product cache or runtime changes."""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile, math
import lab135_method_policy as wave
import psutil, platform
import v094_durable_inclusive_adaptive_runner as bounded
import py7zr
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v091_weapon_oil_external_adapter as oil
import lab131_profileset_group as group

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
ORIGINAL_RECEIPT_SHA="f1d219afafe2d4fb45768990aa7bbc6247ba9d1bd8cbd21a7e40d410e2844bec"
ORIGINAL_INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
ORIGINAL_JSON_SHA="803f5d043cf8460cbe533d5fc679c60f67f9a0dda94a29966cae3c7ff7acef34"
N=64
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


def execute_wave(folder,n,plans,requests,binary,workers,all_seeds,original):
    root=folder/f"group_{n:05d}";root.mkdir()
    body,projected,paths=group.make_batch(requests,root)
    lines=body.decode().splitlines()
    need(lines.count("threads=1")==1,"ROOT_THREADS")
    lines=[f"threads={workers}" if s=="threads=1" else s for s in lines]
    body=("\n".join(lines)+"\n").encode()
    inp=root/"input.simc";inp.write_bytes(body);bs=sha(body)
    projected=[dict(q,input=body.decode(),input_sha256=bs,
        case_key=sha(f"LAB177_DIAGNOSTIC:{bs}:{i}".encode())) for i,q in enumerate(projected)]
    start=time.perf_counter();peak=0;cpu=0;max_threads=0
    with (root/"stdout.txt").open("wb") as so,(root/"stderr.txt").open("wb") as se:
        p=subprocess.Popen([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=so,stderr=se)
        try:
            child=psutil.Process(p.pid)
            while p.poll() is None:
                if time.perf_counter()-start>180:
                    p.kill();p.wait();raise TimeoutError("NATIVE_TIMEOUT")
                try:
                    m=child.memory_info();peak=max(peak,m.rss,getattr(m,"peak_wset",0))
                    ct=child.cpu_times();cpu=max(cpu,ct.user+ct.system)
                    max_threads=max(max_threads,child.num_threads())
                except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                time.sleep(.05)
        finally:
            if p.poll() is None:p.kill();p.wait()
    wall=time.perf_counter()-start
    record={"start_index":n,"size":len(plans),"workers":workers,"input_sha256":bs,
       "stdout_sha256":sha((root/"stdout.txt").read_bytes()),"stderr_sha256":sha((root/"stderr.txt").read_bytes()),
       "exit_code":p.returncode,"process_wall_seconds":wall,"sampled_peak_working_set_bytes":peak,
       "sampled_cpu_seconds_lower_bound":cpu,"sampled_max_os_threads":max_threads}
    (root/"exit.json").write_text(json.dumps(record,indent=2),encoding="utf8")
    need(p.returncode==0,"NATIVE_EXIT")
    actual=[];parent=None;obs=[]
    for i,(q,path,plan) in enumerate(zip(projected,paths,plans)):
        raw=path.read_bytes();row,doc=oil.ingest_native_bytes(q,raw)
        opts=doc["sim"]["options"];t=workers if i==0 else 1
        req=plan["iterations"];reported=opts["iterations"];count=row["dps_samples"];seed=opts["seed"]
        need(type(seed) is int and seed>0 and seed not in all_seeds,"SEED_IDENTITY")
        all_seeds.add(seed)
        need(opts["threads"]==t and type(reported) is int and req<=reported<=req+t-1 and count==reported-t,"REPORTED_SAMPLE_ACCOUNTING")
        need(all(opts[k]==original["sim"]["options"][k] for k in ("max_time","vary_combat_length","target_error","fixed_time","optimal_raid","desired_targets","fight_style","deterministic","confidence","dbc","rng")),"COMBAT_SCOPE")
        need(doc["sim"]["overrides"]==original["sim"]["overrides"],"OVERRIDES_SCOPE")
        if i==0:
            records=doc["sim"]["profilesets"]["results"];parent={v["name"]:v for v in records}
            need(len(records)==len(plans)-1 and set(parent)=={f"candidate_{j:03d}" for j in range(1,len(plans))},"PARENT_NAMES")
        else:
            v=parent[f"candidate_{i:03d}"]
            need(v["iterations"]==req and v["mean"]==row["dps_mean"] and v["mean_stddev"]==row["dps_sem"],"PARENT_CHILD_BIND")
        row.update(simc_seed=seed,reported_iterations=reported,actual_threads=t)
        actual.append(row);obs.append({"slot":i,"raw_sha256":sha(raw),"requested_iterations":req,"reported_iterations":reported,"count":count,"seed":seed})
    record["observations"]=obs
    (root/"wave_receipt.json").write_text(json.dumps(record,indent=2,allow_nan=False),encoding="utf8")
    return projected,actual,paths,record

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--profile",choices=("craft_change",),required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab177_full_parallel_pair_v1","profile":a.profile,"status":"STARTED","revision":REV,
         "binary_sha256":CLI_SHA,"candidate_ceiling":128,"requested_slots":0,
         "new_environment_builds":0,"new_wcl_calls":0,"compile_attempts":0,
         "product_cache_writes":0,"product_admission":False,"arms":{}}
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
        cli=out.parent/("lab177-cli-"+a.profile);cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")
        need(file_sha(a.prior/"receipt.json")=="28dfedabec9f8cdbe4b70cecd3ed868d15e180b453779d9c5e71b5b411c3f6d9","PRIOR_RECEIPT_SHA")
        evidence=json.loads((a.prior/"receipt.json").read_bytes())
        need(evidence["status"]=="PASS_ACTUAL_A_ARCHIVED_ORIGIN_DIVERSE_PILOT" and evidence["source_revision"]==REV and evidence["binary_sha256"]==CLI_SHA,"PRIOR_SCOPE")
        archives={"craft_change":"9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152",
                  "craft_and_trinket_change":"7fe10d20261ab8a5685540e71b644cf01331a6f6da1787b708c4e8b8f3c2e557"}
        archive=a.prior/(a.profile+"-baseline.zip")
        need(file_sha(archive)==archives[a.profile],"EXACT_ARCHIVE_SHA")
        with zipfile.ZipFile(archive) as z:
            need(z.testzip() is None,"ARCHIVE_CRC")
            seal=json.loads(z.read("V291_SESSION.json"))
            history=[json.loads(x) for x in z.read("V291_JOURNAL.jsonl").splitlines()]
            prefix="cases/case_00000/native/"
            witness=json.loads(z.read(prefix+"native_receipt.json"))
            raw_input=z.read(prefix+"input.simc");raw_native=z.read(prefix+"result.json")
            original=json.loads(raw_native);reference=raw_input.decode("utf8")
        identity=seal["context"];original_actor=original["sim"]["players"][0]
        need(identity["revision"]==REV and identity["binary_sha256"]==CLI_SHA and identity["threads"]==1 and
             seal["max_native_calls"]==64 and seal["scout_iterations"]==56 and seal["confirm_iterations"]==320 and
             seal["policy_sha256"]==file_sha(pathlib.Path(group.policy.__file__)) and seal["statistical_confidence"]==0.95,"EXACT_SEAL_SCOPE")
        need(witness["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT" and
             witness["input_sha256"]==sha(raw_input)==history[0]["input_sha256"] and
             witness["native_json_sha256"]==sha(raw_native)==history[0]["native_sha256"] and
             witness["case_key"]==history[0]["case_key"] and witness["target"]==history[0]["final_T"] and
             witness["native_revision"]==REV and witness["simc_binary_sha256"]==CLI_SHA and
             witness["iterations"]==56 and witness["target"]==witness["static_rating_verified"] and
             witness["simc_seed"]==original["sim"]["options"]["seed"],"ORIGINAL_BIND")
        need(not any(l.startswith(("seed=","profileset","report_details=","collect_action_sequence=")) for l in reference.splitlines()) and
             "threads=1" in reference.splitlines(),"ORIGINAL_SCOPE")
        zero=dict.fromkeys(numeric.STATS,0)
        need(witness["external_trinkets"]==identity["external_trinkets"] and witness["external_trinkets"]["known_vector"]==zero and
             identity["oil_vector"]==zero and original_actor["temporary_enchant"]=="disabled","ZERO_EXTERNAL_SCOPE")
        fixed=seal["flask_F"];B=seal["B"];lower=tuple(seal["lower"][k] for k in group.policy.STATS);upper=tuple(seal["upper"][k] for k in group.policy.STATS)
        need(fixed==witness["flask_F_component"] and B==identity["base_B"]==identity["approved_final_T"]==sum(witness["target"].values()),"BOUND_IDENTITY")
        rec["source"]={"archive_sha256":archives[a.profile],"input_sha256":sha(raw_input),"native_sha256":sha(raw_native),
                       "source_profile_sha256":identity["source_profile_sha256"],"specialization":original_actor["specialization"],
                       "external_trinkets":witness["external_trinkets"],"historical_observations":len(history)}
        rec["bounds"]={"B":B,"lower":lower,"upper":upper,"scout":56,"confirm":320}
        logical=psutil.cpu_count(logical=True)
        affinity=psutil.Process().cpu_affinity()
        workers=min(4,logical,len(affinity));need(workers>=2,"INSUFFICIENT_CPU")
        rec["host"]={"logical":logical,"physical":psutil.cpu_count(logical=False),"affinity":affinity,"platform":platform.platform()}
        order=("workers_1",f"workers_{workers}")
        all_seeds=set()
        rec["arm_order"]=order
        for arm in order:
            folder=out/arm;folder.mkdir()
            rows=[];sizes=[];planner_seconds=0.;native_seconds=0.;started=time.perf_counter()
            threads=1 if arm=="workers_1" else workers
            armrec={"rows":rows,"group_sizes":sizes,"workers":threads,"waves":[]};rec["arms"][arm]=armrec;save()
            while len(rows)<64:
                n=len(rows);t=time.perf_counter()
                plans=wave.plans(rows,method="cubic24",total=B,lower=lower,upper=upper)
                planner_seconds+=time.perf_counter()-t
                need(plans and n+len(plans)<=64,"ARM_CAP")
                requests=[]
                for plan in plans:
                    i=plan["index"];target=plan["target"];it=plan["iterations"]
                    path=folder/"proposal-only"/("case_%03d.json"%i)
                    rendered=numeric.render_static_chmv_candidate(reference,target,fixed,path,it)
                    body=rendered["input"]+"report_details=0\ncollect_action_sequence=0\n"
                    requests.append({"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                        "case_key":sha(("LAB177_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode()),
                        "target":target,"iterations":it,"input":body,"input_sha256":sha(body.encode()),
                        "json2_location":str(path),"simc_binary_sha256":CLI_SHA,"native_revision":REV,
                        "scenario_digest":sha(b"LAB177_DIAGNOSTIC_ONLY"),"raw_gear_override":rendered["raw_gear_override"],
                        "static_flask_F_vector":fixed,"external_trinkets":witness["external_trinkets"],
                        "native_static_target_including_known_trinkets":target,
                        "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
                        "v091_declaration_O":zero,"v092_base_B":B,"v092_final_T":B})
                rec["requested_slots"]+=len(plans);need(rec["requested_slots"]<=128,"TOTAL_CAP");save()
                sizes.append(len(plans))
                t=time.perf_counter()
                need(len(plans) in (24,16,8),"WAVE_SIZE")
                projected,actual,paths,wrec=execute_wave(folder,n,plans,requests,binary,threads,all_seeds,original)
                armrec["waves"].append(wrec)
                native_seconds+=time.perf_counter()-t
                for plan,q,row,path in zip(plans,projected,actual,paths):
                    raw=path.read_bytes();doc=json.loads(raw);actor=doc["sim"]["players"][0]
                    opts=doc["sim"]["options"]
                    need(row["static_rating_verified"]==plan["target"] and row["native_json_sha256"]==sha(raw)
                        and row["input_sha256"]==q["input_sha256"] and opts["iterations"]==row["reported_iterations"]
                        and opts["threads"]==row["actual_threads"] and type(opts["seed"]) is int and opts["seed"]>0
                        and row["dps_samples"]==opts["iterations"]-opts["threads"],"NATIVE_RESULT_SCOPE")
                    need(all(actor[k]==original_actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"ACTOR_DRIFT")
                    need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==
                         {k:v.get("encoded_item") for k,v in original_actor["gear"].items()},"GEAR_DRIFT")
                    rows.append(plan|{"dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                        "samples":row["dps_samples"],"reported_iterations":opts["iterations"],"actual_threads":opts["threads"],"case_key":q["case_key"],"seed":opts["seed"],"input_sha256":q["input_sha256"],
                        "native_sha256":sha(raw),"raw_path":str(path.relative_to(out))})
                save()
            need(len(rows)==64,"ARM_NOT_64")
            confirmed=[r for r in rows if r["phase"]=="precision"]
            need(len(confirmed)>=2,"CONFIRMATION_REQUIRED")
            best=max(confirmed,key=lambda r:r["dps_mean"])
            armrec.update(wall_seconds=time.perf_counter()-started,planner_seconds=planner_seconds,
                native_adapter_seconds=native_seconds,processes=len(sizes),scouts=len(rows)-len(confirmed),
                confirms=len(confirmed),requested_iterations=sum(r["iterations"] for r in rows),
                distinct_seeds=len({r["seed"] for r in rows}),best_confirmed=best,
                reported_iterations=sum(r["reported_iterations"] for r in rows),counted_samples=sum(r["samples"] for r in rows),
                summary=bounded._candidate_summary([dict(r,v092_base_target=r["target"]) for r in rows],B,zero),
                observed_best=max(rows,key=lambda r:r["dps_mean"]))
            print("LAB177_ARM",a.profile,arm,json.dumps({k:v for k,v in armrec.items() if k!="rows"},sort_keys=True),flush=True);save()
        rec["comparisons"]={}
        for left,right in (order,):
            x,y=rec["arms"][left],rec["arms"][right]
            gap=y["best_confirmed"]["dps_mean"]-x["best_confirmed"]["dps_mean"]
            half=1.959963984540054*math.hypot(x["best_confirmed"]["dps_sem"],y["best_confirmed"]["dps_sem"])
            rec["comparisons"][right+"_minus_"+left]={"wall_reduction":1-y["wall_seconds"]/x["wall_seconds"],
                "confirmed_dps_delta":gap,"relative_confirmed_dps_delta":gap/x["best_confirmed"]["dps_mean"],
                "selected_pair_nominal95_interval":[gap-half,gap+half],
                "equal_iterations":x["requested_iterations"]==y["requested_iterations"],
                "selection_bias_corrected":False}
        rec["status"]="PASS_FULL_CUBIC64_PARALLEL_RESEARCH_NOT_PRODUCT_ADMISSION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB177_SUMMARY",json.dumps({**rec,"arms":{a:{k:v for k,v in b.items() if k!="rows"} for a,b in rec["arms"].items()}},sort_keys=True),flush=True)
if __name__=="__main__":main()
