"""Lab133 bounded paired Native comparison: original v290 versus four large waves.
Reuses authenticated exact profile and Lab131 executor; not product admission.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile, math
import lab132_large_wave_policy as wave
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

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--profile",choices=("craft_change","craft_and_trinket_change"),required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab133_combination_wave_pair_v1","profile":a.profile,"status":"STARTED","revision":REV,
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
        cli=out.parent/("lab133-cli-"+a.profile);cli.mkdir();(cli/"simc.7z").write_bytes(packed)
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
        order=("ordinary_grouped","large_wave") if a.profile=="craft_change" else ("large_wave","ordinary_grouped")
        rec["arm_order"]=order
        for arm in order:
            folder=out/arm;folder.mkdir()
            rows=[];sizes=[];planner_seconds=0.;native_seconds=0.;started=time.perf_counter()
            armrec={"rows":rows,"group_sizes":sizes};rec["arms"][arm]=armrec;save()
            while len(rows)<64:
                n=len(rows);t=time.perf_counter()
                if arm=="large_wave":
                    plans=wave.plans(rows,total=B,lower=lower,upper=upper)
                else:
                    prefix=group.independent_global_prefix(rows,total=B,lower=lower,upper=upper,
                        native_calls_used=n,max_native_calls=64,max_group=64,invocation_calls_remaining=64-n,
                        pending_exists=False,scout_iterations=56,confirmation_iterations=320,max_iterations=320)
                    plans=[{"index":x["index"],"phase":x["next_request"]["phase"],
                            "target":x["next_request"]["target"],"iterations":x["next_request"]["iterations"],
                            "decision":x["decision"]} for x in prefix["actions"]]
                    if not plans:
                        proposal=group.policy.next_plan(rows,total=B,lower=lower,upper=upper,
                            native_calls_used=n,max_native_calls=64,scout_iterations=56,
                            confirmation_iterations=320,max_iterations=320)
                        q=proposal["next_request"]
                        if q is None:break
                        plans=[{"index":n,"phase":q["phase"],"target":q["target"],"iterations":q["iterations"],"decision":proposal["decision"]}]
                planner_seconds+=time.perf_counter()-t
                need(plans and n+len(plans)<=64,"ARM_CAP")
                requests=[]
                for plan in plans:
                    i=plan["index"];target=plan["target"];it=plan["iterations"]
                    path=folder/"proposal-only"/("case_%03d.json"%i)
                    rendered=numeric.render_static_chmv_candidate(reference,target,fixed,path,it)
                    body=rendered["input"]+"report_details=0\ncollect_action_sequence=0\n"
                    requests.append({"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                        "case_key":sha(("LAB133_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode()),
                        "target":target,"iterations":it,"input":body,"input_sha256":sha(body.encode()),
                        "json2_location":str(path),"simc_binary_sha256":CLI_SHA,"native_revision":REV,
                        "scenario_digest":sha(b"LAB133_DIAGNOSTIC_ONLY"),"raw_gear_override":rendered["raw_gear_override"],
                        "static_flask_F_vector":fixed,"external_trinkets":witness["external_trinkets"],
                        "native_static_target_including_known_trinkets":target,
                        "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
                        "v091_declaration_O":zero,"v092_base_B":B,"v092_final_T":B})
                rec["requested_slots"]+=len(plans);need(rec["requested_slots"]<=128,"TOTAL_CAP");save()
                sizes.append(len(plans))
                t=time.perf_counter()
                if len(plans)>1:
                    root=group.group_root(folder,n)
                    projected,actual,fresh=group.execute_or_replay(root,plans,requests,binary)
                    need(fresh,"UNEXPECTED_GROUP_CACHE")
                    paths=[root/"attempt_000001"/("case_%03d.json"%i) for i in range(len(plans))]
                else:
                    dest=folder/"single"/("case_%03d"%n);dest.mkdir(parents=True)
                    path=dest/"result.json";q=dict(requests[0]);body=q["input"].replace("json2="+q["json2_location"],"json2="+str(path))
                    need("json2="+str(path) in body.splitlines(),"SINGLE_OUTPUT_BIND")
                    q.update(input=body,input_sha256=sha(body.encode()),json2_location=str(path))
                    inp=dest/"input.simc";inp.write_bytes(body.encode())
                    with (dest/"stdout.txt").open("wb") as stdout,(dest/"stderr.txt").open("wb") as stderr:
                        proc=subprocess.run([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,timeout=240)
                    (dest/"exit.json").write_text(json.dumps({"returncode":proc.returncode}))
                    need(proc.returncode==0,"SINGLE_NATIVE_EXIT_"+str(proc.returncode))
                    value,doc=oil.ingest_native_bytes(q,path.read_bytes())
                    value["simc_seed"]=doc["sim"]["options"]["seed"]
                    projected,actual,paths=[q],[value],[path]
                native_seconds+=time.perf_counter()-t
                for plan,q,row,path in zip(plans,projected,actual,paths):
                    raw=path.read_bytes();doc=json.loads(raw);actor=doc["sim"]["players"][0]
                    opts=doc["sim"]["options"]
                    need(row["static_rating_verified"]==plan["target"] and row["native_json_sha256"]==sha(raw)
                        and row["input_sha256"]==q["input_sha256"] and opts["iterations"]==plan["iterations"]
                        and opts["threads"]==1 and type(opts["seed"]) is int and opts["seed"]>0
                        and row["dps_samples"]==plan["iterations"]-1,"NATIVE_RESULT_SCOPE")
                    need(all(actor[k]==original_actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"ACTOR_DRIFT")
                    need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==
                         {k:v.get("encoded_item") for k,v in original_actor["gear"].items()},"GEAR_DRIFT")
                    rows.append(plan|{"dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                        "samples":row["dps_samples"],"seed":opts["seed"],"input_sha256":q["input_sha256"],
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
                observed_best=max(rows,key=lambda r:r["dps_mean"]))
            print("LAB133_ARM",a.profile,arm,json.dumps({k:v for k,v in armrec.items() if k!="rows"},sort_keys=True),flush=True);save()
        x=rec["arms"]["ordinary_grouped"];y=rec["arms"]["large_wave"]
        gap=y["best_confirmed"]["dps_mean"]-x["best_confirmed"]["dps_mean"]
        half=1.959963984540054*math.hypot(x["best_confirmed"]["dps_sem"],y["best_confirmed"]["dps_sem"])
        rec["comparison"]={"wall_reduction":1-y["wall_seconds"]/x["wall_seconds"],
            "confirmed_dps_delta":gap,"relative_confirmed_dps_delta":gap/x["best_confirmed"]["dps_mean"],
            "selected_pair_nominal95_halfwidth":half,"selected_pair_nominal95_interval":[gap-half,gap+half],
            "equal_iterations":x["requested_iterations"]==y["requested_iterations"],
            "global_optimum_proven":False,"selection_bias_corrected":False,"single_profile_one_run_order":True}
        rec["status"]="PASS_PAIRED_RESEARCH_NOT_POLICY_PROMOTION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB133_SUMMARY",json.dumps({**rec,"arms":{a:{k:v for k,v in b.items() if k!="rows"} for a,b in rec["arms"].items()}},sort_keys=True),flush=True)
if __name__=="__main__":main()
