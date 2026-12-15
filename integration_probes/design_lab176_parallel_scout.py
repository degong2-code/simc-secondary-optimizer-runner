"""Bounded research-only real SimC comparison of one vs four ProfileSet workers on a fixed scout wave.
Uses previously retained public developer artifacts. Does not import product
journal/cache or change production grouping, seeds, or statistical contracts.
"""
import argparse, hashlib, json, math, os, pathlib, platform, re, subprocess, time, zipfile
import psutil, py7zr

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
RECEIPT_SHA="cb1405bc931271e80f7d0cc7ef3d0129dbbfedb69f199e4650f8cd72daa8a3a6"
COMPLETE_SHA="c2bd28b9c8a6567a400ae7bef52bdae803108f22a6f01c768667aed2239bffa7"
INPUT_SHA="38339c14e6d75978b850ba7842f6ce9745573caad50a9427f2dcca0bad7de4ec"
DEST=re.compile(r'^(json2=|profileset\."candidate_(\d{3})"\+=json2=)(.*)$')
N=24
ITER=56
STATS=("crit_rating","haste_rating","mastery_rating","versatility_rating")
CHAR=("name","race","level","specialization","talents","flask","food","potion","augmentation","temporary_enchant")
OPT=("max_time","vary_combat_length","target_error","fixed_time","optimal_raid","desired_targets","fight_style","deterministic","confidence","dbc","rng")

def need(ok,code):
    if not ok: raise ValueError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,expected):
    b=p.read_bytes();need(sha(b)==expected,"SHA:"+str(p.name));return b
def close(a,b):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-8)
def norm(lines):
    return ["threads=<parent>" if s.startswith("threads=") else DEST.sub(lambda m:m.group(1)+"<destination>",s) for s in lines]
def render(lines,folder,threads):
    seen=[];out=[]
    for line in lines:
        m=DEST.fullmatch(line)
        if m:
            slot=int(m.group(2) or 0);seen.append(slot)
            need(m.group(3).replace("\\","/").endswith(f"/case_{slot:03d}.json"),"DEST_SLOT")
            out.append(m.group(1)+str(folder/f"case_{slot:03d}.json"))
        elif line=="threads=1":out.append(f"threads={threads}")
        else:out.append(line)
    need(seen==list(range(N)) and norm(lines)==norm(out),"INPUT_PARITY")
    need([s for s in out if s.startswith("threads=")]==[f"threads={threads}"],"THREAD_SCOPE")
    for k,v in (("iterations",ITER),("profileset_work_threads",1),("profileset_init_threads",1),("report_details",0),("collect_action_sequence",0)):
        need([s for s in out if s.startswith(k+"=")]==[f"{k}={v}"],"OPTION_SCOPE:"+k)
    return ("\n".join(out)+"\n").encode()

def project(doc):
    sim=doc["sim"];need(len(sim["players"])==1,"ONE_ACTOR")
    a=sim["players"][0]
    stats=a["collected_data"]["buffed_stats"]["stats"]
    return {"gear":a["gear"],"character":{k:a[k] for k in CHAR},
            "options":{k:sim["options"][k] for k in OPT},
            "rating":{k:stats.get(k,0) for k in STATS},
            "overrides":sim["overrides"]}
def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):p.add_argument("--"+k,required=True,type=pathlib.Path)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"design_lab176_profileset_parallel_v1","status":"STARTED","revision":REV,"binary_sha256":CLI_SHA,
         "process_attempts":0,"simulations_requested":0,"iterations_requested":0,"arms":[],"product_admission":False,
         "new_environment_builds":0,"compile_attempts":0,"new_wcl_calls":0,"product_cache_writes":0}
    def save(): (out/"receipt.json").write_text(json.dumps(rec,indent=2,allow_nan=False)+"\n",encoding="utf8")
    save()
    try:
        proc=psutil.Process()
        logical=psutil.cpu_count(logical=True)
        affinity=proc.cpu_affinity() if hasattr(proc,"cpu_affinity") else list(range(logical))
        workers=min(4,len(affinity),logical)
        rec["host"]={"platform":platform.platform(),"cpu":platform.processor(),"logical_cpus":logical,"physical_cpus":psutil.cpu_count(logical=False),"affinity":affinity,"available_memory_bytes":psutil.virtual_memory().available}
        need(workers>=2,"INSUFFICIENT_CPU_FOR_PARALLEL_TRIAL")
        rec["parallel_workers"]=workers
        read(a.cli_zip,CLI_ZIP_SHA)
        with zipfile.ZipFile(a.cli_zip) as z:
            need(z.testzip() is None,"CLI_ZIP_CRC")
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"CLI_BUILD")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_PACKED_SHA")
        cli=out.parent/"lab176-cli";cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBERS");z.extractall(path=cli)
        binary=cli/"simc.exe";read(binary,CLI_SHA)
        prior=a.prior.resolve();r=json.loads(read(prior/"receipt.json",RECEIPT_SHA))
        need(r["revision"]==REV and r["binary_sha256"]==CLI_SHA,"SOURCE_REV")
        group=prior/"cubic24/groups/group_00000"
        complete=json.loads(read(group/"complete.json",COMPLETE_SHA))
        raw=read(group/"attempt_000001/input.simc",INPUT_SHA);lines=raw.decode("utf8").splitlines()
        rows=r["arms"]["cubic24"]["rows"][:24];need(len(rows)==N,"SOURCE_ROWS")
        expected=[]
        for i,row in enumerate(rows):
            need(row["index"]==i and row["iterations"]==ITER and row["samples"]==55,"SOURCE_ROW")
            source=complete["results"][i]
            need(source["native_json_sha256"]==row["native_sha256"] and source["input_sha256"]==INPUT_SHA,"SOURCE_BIND")
            d=json.loads(read(prior/row["raw_path"].replace("\\","/"),row["native_sha256"]))
            opts=d["sim"]["options"];q=d["sim"]["players"][0]["collected_data"]["dps"]
            need(opts["threads"]==1 and opts["iterations"]==ITER and opts["seed"]==row["seed"] and q["count"]==55 and close(q["mean"],row["dps_mean"]) and close(q["mean_std_dev"],row["dps_sem"]),"SOURCE_OBSERVATION")
            expected.append(project(d))
        rec["source"]={"receipt_sha256":RECEIPT_SHA,"input_sha256":INPUT_SHA,"complete_sha256":COMPLETE_SHA,"original_raw_sha256":[x["native_sha256"] for x in rows],"targets":[x["target"] for x in rows]}
        all_seeds=set()
        for threads in (1,workers):
            folder=out/f"workers_{threads}";folder.mkdir()
            content=render(lines,folder,threads);inp=folder/"input.simc";inp.write_bytes(content)
            arm={"workers":threads,"parent_threads":threads,"child_threads":1,"input_sha256":sha(content),"rows":[],"status":"STARTED"}
            rec["arms"].append(arm);rec["process_attempts"]+=1;rec["simulations_requested"]+=N;rec["iterations_requested"]+=N*ITER
            need(rec["process_attempts"]<=2 and rec["iterations_requested"]<=2688,"CAP")
            save();start=time.perf_counter();peak=0;maxthreads=0;cpu_sample=0
            with (folder/"stdout.txt").open("wb") as stdout,(folder/"stderr.txt").open("wb") as stderr:
                p=subprocess.Popen([str(binary),str(inp)],cwd=cli,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
                try:
                    child=psutil.Process(p.pid)
                    while p.poll() is None:
                        if time.perf_counter()-start>180:
                            p.kill();p.wait();raise TimeoutError("NATIVE_TIMEOUT")
                        try:
                            mem=child.memory_info();peak=max(peak,mem.rss,getattr(mem,"peak_wset",0))
                            maxthreads=max(maxthreads,child.num_threads())
                            ct=child.cpu_times();cpu_sample=max(cpu_sample,ct.user+ct.system)
                        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                        time.sleep(.05)
                finally:
                    if p.poll() is None:p.kill();p.wait()
            arm.update({"wall_seconds":time.perf_counter()-start,"exit_code":p.returncode,"sampled_peak_working_set_bytes":peak,"sampled_max_os_threads":maxthreads,"sampled_process_cpu_seconds_lower_bound":cpu_sample,
                        "stdout_sha256":sha((folder/"stdout.txt").read_bytes()),"stderr_sha256":sha((folder/"stderr.txt").read_bytes())})
            save();need(p.returncode==0,"NATIVE_EXIT")
            seeds=set();parent=None
            for i in range(N):
                raw=(folder/f"case_{i:03d}.json").read_bytes();doc=json.loads(raw)
                sim=doc["sim"];opts=sim["options"];q=sim["players"][0]["collected_data"]["dps"];st=sim["statistics"]
                need(REV.startswith(doc["git_revision"]) and doc["git_revision"] and project(doc)==expected[i],"PHYSICAL_SCOPE:"+str(i))
                seed=opts["seed"];count=q["count"]
                need(type(seed) is int and seed>0 and seed not in all_seeds,"SEED_IDENTITY")
                seeds.add(seed);all_seeds.add(seed)
                actual_threads=threads if i==0 else 1
                actual_n=opts["iterations"]
                # This is a research observation envelope for this fixed-workload
                # nonstrict source, not a general production acceptance contract.
                need(opts["threads"]==actual_threads and type(actual_n) is int and ITER<=actual_n<=ITER+actual_threads-1,"ACTUAL_THREADS_ITERATIONS")
                need(type(count) is int and count==actual_n-actual_threads,"SAMPLE_ACCOUNTING")
                need(math.isfinite(q["mean"]) and q["mean"]>0 and math.isfinite(q["mean_std_dev"]) and q["mean_std_dev"]>0,"DPS_SEM")
                if i==0:
                    parent={v["name"]:v for v in sim["profilesets"]["results"]}
                    need(len(parent)==N-1 and set(parent)=={f"candidate_{j:03d}" for j in range(1,N)},"PARENT_NAMES")
                else:
                    v=parent[f"candidate_{i:03d}"]
                    need(v["iterations"]==ITER and close(v["mean"],q["mean"]) and close(v["mean_stddev"],q["mean_std_dev"]),"PARENT_CHILD_BIND")
                arm["rows"].append({"slot":i,"target":rows[i]["target"],"static_rating_projection":expected[i]["rating"],"raw_sha256":sha(raw),"seed":seed,"threads":opts["threads"],"requested_iterations":ITER,"reported_iterations":opts["iterations"],"samples":count,"dps":q["mean"],"sem":q["mean_std_dev"],"reported_elapsed_seconds":st["elapsed_time_seconds"],"reported_cpu_seconds":st["elapsed_cpu_seconds"]})
            arm["reported_iterations"]=sum(x["reported_iterations"] for x in arm["rows"]);arm["samples"]=sum(x["samples"] for x in arm["rows"]);arm["status"]="PASS";save()
        x,y=rec["arms"]
        rec["comparison"]={"wall_reduction_fraction":1-y["wall_seconds"]/x["wall_seconds"],"speedup":x["wall_seconds"]/y["wall_seconds"],"sample_count_difference":y["samples"]-x["samples"],
            "sampled_peak_memory_ratio":y["sampled_peak_working_set_bytes"]/x["sampled_peak_working_set_bytes"] if x["sampled_peak_working_set_bytes"] else None,
            "pairs":[{"slot":i,"delta_dps":b["dps"]-a["dps"],"nominal95_halfwidth":1.959963984540054*math.hypot(a["sem"],b["sem"]),"distinct_seed":a["seed"]!=b["seed"]} for i,(a,b) in enumerate(zip(x["rows"],y["rows"]))]}
        rec["status"]="PASS_FIXED_SCOUT_WAVE_PARALLEL_PILOT_NOT_PRODUCT_ADMISSION";save()
        print(json.dumps(rec,indent=2,allow_nan=False))
    except Exception as exc:
        rec["status"]="FAILED";rec["error"]=repr(exc);save();raise

if __name__=="__main__":main()
