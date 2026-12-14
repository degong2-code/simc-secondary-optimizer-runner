"""Lab149 cross-specialization comparison of four existing methods.
Reuses authenticated exact profile and Lab131 executor; not product admission.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile, math
import lab149_continuation_policy as wave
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
N=128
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
    for k in ("cli-zip","upstream","prior","prior128","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--profile",choices=("feral",),required=True)
    p.add_argument("--condition",choices=("low_st","high_aoe"),required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab149_combination_wave_pair_v1","profile":a.profile,"status":"STARTED","revision":REV,
         "binary_sha256":CLI_SHA,"candidate_ceiling":67,"condition":a.condition,"requested_slots":0,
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
        cli=out.parent/("lab149-cli-"+a.profile);cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")
        # Source profiles are pinned upstream reference profiles, NOT our
        # installed representative target-ilvl environment. Manual diagnostic
        # CHMV budget; disable F/O and preserve exact remaining gear/APL.
        profiles={"feral":("MID2_Druid_Feral.simc","1ccbeb9ce7aa186a8bda97446407c846d067e19f","Feral Druid")}
        name,blob,spec=profiles[a.profile]
        upstream=a.upstream.resolve()
        need(subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"],text=True).strip()==REV,"UPSTREAM_REF")
        raw=(upstream/"profiles"/"MID2"/name).read_bytes()
        need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob,"UPSTREAM_BLOB")
        (out/"upstream_original.simc").write_bytes(raw)
        lines=raw.decode("utf8").splitlines()
        need([l for l in lines if l.startswith("spec=")]==["spec="+a.profile],"UPSTREAM_SPEC")
        settings={"flask":"disabled","temporary_enchant":"disabled"}
        for k,v in settings.items():
            need(sum(l.startswith(k+"=") for l in lines)==1,"UPSTREAM_SETTING:"+k)
            lines=[k+"="+v if l.startswith(k+"=") else l for l in lines]
        # Keep all original APL, talents, item identities, omnium setting and
        # other consumables. No season DB claim; original item levels vary.
        runtime={"iterations":"56","threads":"1","fight_style":"Patchwerk",
                 "desired_targets":"1" if a.condition=="low_st" else "3","max_time":"300","vary_combat_length":"0.2",
                 "fixed_time":"1","optimal_raid":"1"}
        need(not any(l.startswith(tuple(k+"=" for k in runtime)+("seed=","profileset","json2=",
                    "report_details=","collect_action_sequence=")+tuple("gear_"+k+"=" for k in numeric.STATS)) for l in lines),"UPSTREAM_RUNTIME_COLLISION")
        reference="\n".join(lines+[k+"="+v for k,v in runtime.items()]+["gear_"+k+"=0" for k in numeric.STATS])+"\n"
        (out/"research_reference.simc").write_bytes(reference.encode())
        zero=dict.fromkeys(numeric.STATS,0);fixed=dict(zero)
        B=2000 if a.condition=="low_st" else 5000;lower=(0,)*4;upper=(B*60//100,)*4
        # Original trinkets retained. Their static components have not been
        # classified here. Unknown is NOT zero; this is only a diagnostic
        # injected rating domain, not official T or installed budget admission.
        ids={}
        for slot in ("trinket1","trinket2"):
            line=next(l for l in lines if l.startswith(slot+"="))
            ids[slot]=int(next(x[3:] for x in line.split(",") if x.startswith("id=")))
        external={"known_vector":zero,"outside_T":True,
                  "slots":[{"slot":slot,"item_id":ids[slot],"status":"UNOBSERVED_DIAGNOSTIC_ONLY"} for slot in ids],
                  "unknown_slots":list(ids)}
        witness={"external_trinkets":external}
        original_actor=None
        rec["source"]={"upstream_path":"profiles/MID2/"+name,"upstream_blob":blob,"upstream_sha256":sha(raw),
                       "research_reference_sha256":sha(reference.encode()),"specialization":spec,
                       "diagnostic_manual_injected_budget":B,"official_season_GJFT_admission":False,
                       "F_disabled":True,"O_disabled":True,"unclassified_trinkets":ids,
                       "original_gear_talents_APL_retained":True}
        rec["bounds"]={"B":B,"lower":lower,"upper":upper,"scout":56,"confirm":320,"targets":int(runtime["desired_targets"])}
        validation_started=time.perf_counter()
        expected={"low_st":"de6e6b934ecbe383b00b0334283334447f3c29f2f0a62d2cfdd6faca14cb76a5",
                  "high_aoe":"376cf0a5963a354509b4ab2cdaf57c3dfbf61277938eff1c8f886428a96d3272"}[a.condition]
        expected128={"low_st":"f64c01e079df7924a726650e7d2b13db82c0bbd3658d90a96a185a085ee03ba7",
                     "high_aoe":"e7be4b85078a1936c9829324de416ac8f7117f554ddbf928baa3d32a81342738"}[a.condition]
        prior_seeds=set()
        def audit_prior(root,digest,status,arm,count,work):
            receipt=root/"receipt.json"
            need(file_sha(receipt)==digest,"PRIOR_RECEIPT_SHA")
            old=json.loads(receipt.read_bytes())
            need(old["status"]==status and old["condition"]==a.condition and old["revision"]==REV
                 and old["binary_sha256"]==CLI_SHA and old["source"]==rec["source"]
                 and old["bounds"]==json.loads(json.dumps(rec["bounds"])),"PRIOR_SCOPE")
            block=old["arms"][arm];rows=block["rows"]
            need(len(rows)==count and block["requested_iterations"]==work
                 and [r["index"] for r in rows]==list(range(count)),"PRIOR_ARM")
            wave.base._best_by_vector(rows,B,lower,upper)
            for row in rows:
                raw=(root/pathlib.Path(row["raw_path"])).read_bytes()
                need(sha(raw)==row["native_sha256"],"PRIOR_RAW_SHA")
                doc=json.loads(raw);player=doc["sim"]["players"][0];dps=player["collected_data"]["dps"];opts=doc["sim"]["options"]
                need(dps["mean"]==row["dps_mean"] and dps["mean_std_dev"]==row["dps_sem"]
                     and opts["seed"]==row["seed"] and type(row["seed"]) is int and row["seed"] not in prior_seeds
                     and opts["iterations"]==row["iterations"] and row["samples"]==row["iterations"]-1
                     and opts["threads"]==1 and opts["desired_targets"]==int(runtime["desired_targets"])
                     and player["specialization"]==spec and player["flask"]=="disabled"
                     and player["temporary_enchant"]=="disabled","PRIOR_RAW_SCOPE")
                prior_seeds.add(row["seed"])
            need(max((row for row in rows if row["phase"]=="precision"),key=lambda row:row["dps_mean"])==block["best_confirmed"],"PRIOR_LEADER")
            return old,block
        old64,basearm=audit_prior(a.prior,expected,"PASS_CAP_VALUE_RESEARCH_NOT_POLICY_PROMOTION","cubic24",64,5696)
        old128,fullarm=audit_prior(a.prior128,expected128,"PASS_CAP128_RESEARCH_NOT_POLICY_PROMOTION","cubic128",128,11392)
        for row in old64["arms"]["independent_holdout"]["rows"]:
            need(row["seed"] not in prior_seeds,"PRIOR_HOLDOUT_SEED")
            prior_seeds.add(row["seed"])
        need(old64["historical128"]["receipt_sha256"]==expected128,"PRIOR_CHAIN")
        base_rows=basearm["rows"]
        rec["reused64"]={k:v for k,v in basearm.items() if k!="rows"}
        rec["reused64"].update(receipt_sha256=expected,audited_raw_count=64)
        rec["historical128"]={k:v for k,v in fullarm.items() if k!="rows"}
        rec["historical128"].update(receipt_sha256=expected128,audited_raw_count=128)
        rec["prior_validation_seconds"]=time.perf_counter()-validation_started
        # All prior64 rows remain byte-identical in their original receipt; no raw copying.
        rec["arm_order"]=["continued128","independent_holdout"]
        for arm in rec["arm_order"]:
            folder=out/arm;folder.mkdir()
            rows=list(base_rows) if arm=="continued128" else []
            fresh_rows=[];sizes=[];planner_seconds=0.;native_seconds=0.;started=time.perf_counter()
            armrec={"rows":fresh_rows,"group_sizes":sizes};rec["arms"][arm]=armrec
            if arm=="independent_holdout":
                named={"base64":basearm["best_confirmed"]["target"],
                       "continued128":rec["arms"]["continued128"]["best_confirmed"]["target"],
                       "historical128":fullarm["best_confirmed"]["target"]}
                targets=[];mapping={}
                for label,v in named.items():
                    if v not in targets:targets.append(v)
                    mapping[label]=targets.index(v)
                rec["holdout_target_identity"]=mapping
                cap=len(targets)
            else:cap=128
            save()
            while len(rows)<cap:
                n=len(rows);t=time.perf_counter()
                if arm=="continued128":
                    plans=wave.plans(rows,total=B,lower=lower,upper=upper)
                else:
                    plans=[{"index":i,"phase":"precision","target":v,"iterations":320,"decision":"INDEPENDENT_SELECTED_TARGET"} for i,v in enumerate(targets)]
                planner_seconds+=time.perf_counter()-t
                need(plans and n+len(plans)<=cap,"ARM_CAP")
                requests=[]
                for plan in plans:
                    i=plan["index"];target=plan["target"];it=plan["iterations"]
                    path=folder/"proposal-only"/("case_%03d.json"%i)
                    rendered=numeric.render_static_chmv_candidate(reference,target,fixed,path,it)
                    body=rendered["input"]+"report_details=0\ncollect_action_sequence=0\n"
                    requests.append({"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                        "case_key":sha(("LAB149_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode()),
                        "target":target,"iterations":it,"input":body,"input_sha256":sha(body.encode()),
                        "json2_location":str(path),"simc_binary_sha256":CLI_SHA,"native_revision":REV,
                        "scenario_digest":sha(reference.encode()),"raw_gear_override":rendered["raw_gear_override"],
                        "static_flask_F_vector":fixed,"external_trinkets":witness["external_trinkets"],
                        "native_static_target_including_known_trinkets":target,
                        "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
                        "v091_declaration_O":zero,"v092_base_B":B,"v092_final_T":B})
                rec["requested_slots"]+=len(plans);need(rec["requested_slots"]<=67,"TOTAL_CAP");save()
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
                    need(actor["specialization"]==spec and actor["flask"]=="disabled" and actor["temporary_enchant"]=="disabled","ACTOR_SPEC_OR_CONSUMABLE_DRIFT")
                    if original_actor is None:
                        original_actor=actor
                        rec["first_actual_character"]={k:actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")}
                        rec["first_actual_gear"]={k:v.get("encoded_item") for k,v in actor["gear"].items()}
                    need(all(actor[k]==original_actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"ACTOR_DRIFT")
                    need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==
                         {k:v.get("encoded_item") for k,v in original_actor["gear"].items()},"GEAR_DRIFT")
                    accepted=plan|{"dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                        "samples":row["dps_samples"],"seed":opts["seed"],"input_sha256":q["input_sha256"],
                        "native_sha256":sha(raw),"raw_path":str(path.relative_to(out))}
                    need(accepted["seed"] not in prior_seeds,"FRESH_SEED_COLLISION")
                    prior_seeds.add(accepted["seed"]);rows.append(accepted);fresh_rows.append(accepted)
                save()
            need(len(rows)==cap,"ARM_INCOMPLETE")
            confirmed=[r for r in rows if r["phase"]=="precision"]
            best=max(confirmed,key=lambda r:r["dps_mean"])
            armrec.update(wall_seconds=time.perf_counter()-started,planner_seconds=planner_seconds,
                native_adapter_seconds=native_seconds,processes=len(sizes),
                fresh_requests=len(fresh_rows),fresh_requested_iterations=sum(r["iterations"] for r in fresh_rows),
                cumulative_requests=len(rows),cumulative_requested_iterations=sum(r["iterations"] for r in rows),
                cumulative_confirmations=len(confirmed),distinct_seeds=len({r["seed"] for r in rows}),
                best_confirmed=best,best_from_reused_prefix=arm=="continued128" and best["index"]<64)
            if arm=="continued128":
                wave.base._best_by_vector(rows,B,lower,upper)
                need(rows[:64]==base_rows and len(fresh_rows)==64 and sizes==[16,16,24,8]
                     and armrec["fresh_requested_iterations"]==5696 and armrec["cumulative_requested_iterations"]==11392
                     and armrec["cumulative_confirmations"]==16 and armrec["distinct_seeds"]==128,"CONTINUATION_CONTRACT")
            print("LAB149_ARM",a.condition,arm,json.dumps({k:v for k,v in armrec.items() if k!="rows"},sort_keys=True),flush=True);save()
        extended=rec["arms"]["continued128"];hold=rec["arms"]["independent_holdout"]["rows"];h=rec["holdout_target_identity"]
        need(rec["requested_slots"]==64+len(hold),"MATCHED_WORK")
        def comparison(x,y):
            # JSON deserialization can create separate objects for the same raw witness.
            if x==y:return {"same_target":True,"same_measurement":True,"delta":0,"nominal95_interval":None}
            gap=y["dps_mean"]-x["dps_mean"]
            half=1.959963984540054*math.hypot(x["dps_sem"],y["dps_sem"])
            return {"same_target":x["target"]==y["target"],"delta":gap,"relative_delta":gap/x["dps_mean"],"nominal95_interval":[gap-half,gap+half]}
        rec["search_selected_pair"]={"continued_minus_base":comparison(basearm["best_confirmed"],extended["best_confirmed"]),
            "continued_minus_historical128":comparison(fullarm["best_confirmed"],extended["best_confirmed"])}
        rec["holdout_selected_pair"]={"continued_minus_base":comparison(hold[h["base64"]],hold[h["continued128"]]),
            "continued_minus_historical128":comparison(hold[h["historical128"]],hold[h["continued128"]])}
        rec["wall_comparison"]={"base64_seconds":basearm["wall_seconds"],"additional64_seconds":extended["wall_seconds"],
            "composite128_seconds":basearm["wall_seconds"]+extended["wall_seconds"],
            "historical128_seconds":fullarm["wall_seconds"],"same_runner_controlled":False}
        rec["status"]="PASS_CONTINUATION_RESEARCH_NOT_POLICY_PROMOTION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB149_SUMMARY",json.dumps({**rec,"arms":{a:{k:v for k,v in b.items() if k!="rows"} for a,b in rec["arms"].items()}},sort_keys=True),flush=True)
if __name__=="__main__":main()
