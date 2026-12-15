"""Reuse authenticated Lab142 control64 and its first24; run only divergent40.
Historical timing is descriptive. No installed product admission or cache import.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile, math
import lab164_medium_quota_policy as wave
import lab135_method_policy as original
import py7zr
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v091_weapon_oil_external_adapter as oil
import lab131_profileset_group as group

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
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


RECEIPTS={
    "shadow":"c58f5c1108f71b9e00da6d920fa07c0d5da428374805f061976d1e041710dc95",
    "fury":"253cb75f0a4ebaf956bf9daefefc3e0af712491f8d3c8afe11315d4042a49a48"}
ARTIFACTS={"shadow":16730410262,"fury":16729397806}
BLOBS={"shadow":"b613a34fa10e42cd454e08c253a5742acf79f41a",
       "fury":"a8337d70c68056f74b41cf40634952c1d2749bdf"}

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--profile",choices=("fury","shadow"),required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab164_medium_quota_v1","profile":a.profile,"status":"STARTED",
         "revision":REV,"binary_sha256":CLI_SHA,"new_candidate_ceiling":40,"requested_slots":0,
         "new_environment_builds":0,"compile_attempts":0,"new_wcl_calls":0,"product_cache_writes":0,
         "product_admission":False,"controlled_wall_comparison":False,"prior_artifact":ARTIFACTS[a.profile],
         "prior_receipt_sha256":RECEIPTS[a.profile]}
    def save():
        (out/"receipt.json").write_bytes((json.dumps(rec,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    save()
    try:
        prior=a.prior.resolve()
        need(file_sha(prior/"receipt.json")==RECEIPTS[a.profile],"PRIOR_RECEIPT_SHA")
        retained=json.loads((prior/"receipt.json").read_bytes())
        need(retained["status"]=="PASS_ADAPTIVE_RESEARCH_NOT_POLICY_PROMOTION" and
             retained["profile"]==a.profile and retained["revision"]==REV and
             retained["binary_sha256"]==CLI_SHA,"PRIOR_SCOPE")
        source=retained["source"];bounds=retained["bounds"]
        B=bounds["B"];lower=tuple(bounds["lower"]);upper=tuple(bounds["upper"])
        need(B==3107 and lower==(0,)*4 and upper==(1864,)*4 and
             bounds["scout"]==56 and bounds["confirm"]==320,"PRIOR_BOUNDS")
        raw=(prior/"upstream_original.simc").read_bytes()
        reference_bytes=(prior/"research_reference.simc").read_bytes()
        need(sha(raw)==source["upstream_sha256"] and
             hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOBS[a.profile]==source["upstream_blob"] and
             sha(reference_bytes)==source["research_reference_sha256"],"EXACT_SOURCE_SHA")
        reference=reference_bytes.decode("utf8");spec=source["specialization"]
        (out/"research_reference.simc").write_bytes(reference_bytes)
        control=retained["arms"]["cubic24"];oldrows=control["rows"]
        need(len(oldrows)==64 and control["group_sizes"]==[24,16,16,8] and
             control["requested_iterations"]==5696 and control["confirms"]==8,"PRIOR_CAP")
        for n in (0,24,40,56):
            expected=original.plans(oldrows[:n],method="cubic24",total=B,lower=lower,upper=upper)
            need(all(all(x[k]==y[k] for k in ("index","phase","iterations","target","decision"))
                     for x,y in zip(expected,oldrows[n:n+len(expected)])),"PRIOR_PLANNER_DRIFT")
        old_seeds=set()
        for i,row in enumerate(oldrows):
            raw=(prior/row["raw_path"]).read_bytes()
            need(sha(raw)==row["native_sha256"] and row["index"]==i,"PRIOR_RAW_SHA")
            doc=json.loads(raw);opts=doc["sim"]["options"];actor=doc["sim"]["players"][0]
            dps=actor["collected_data"]["dps"]
            need(opts["seed"]==row["seed"] and type(row["seed"]) is int and row["seed"] not in old_seeds and
                 opts["iterations"]==row["iterations"] and opts["threads"]==opts["desired_targets"]==1 and
                 dps["count"]==row["samples"]==row["iterations"]-1 and
                 math.isclose(dps["mean"],row["dps_mean"],rel_tol=1e-12) and
                 math.isclose(dps["mean_std_dev"],row["dps_sem"],rel_tol=1e-12),"PRIOR_RAW_SCOPE")
            need(all(actor[k]==v for k,v in retained["first_actual_character"].items()) and
                 {k:v.get("encoded_item") for k,v in actor["gear"].items()}==retained["first_actual_gear"],"PRIOR_ACTOR_GEAR")
            old_seeds.add(row["seed"])
        need(max(oldrows[56:],key=lambda r:r["dps_mean"])==control["best_confirmed"],"PRIOR_BEST")
        kw=dict(total=B,lower=lower,upper=upper)
        baseline_medium=original.plans(oldrows[:24],method="cubic24",**kw)
        alt_medium=wave.plans(oldrows[:24],**kw)
        key=lambda p:tuple(p["target"][s] for s in numeric.STATS)
        need(len(alt_medium)==len({key(p) for p in alt_medium})==16 and
             len(set(map(key,baseline_medium))&set(map(key,alt_medium)))==14,"EXPECTED_DIVERGENCE")
        need(wave.plans([],**kw)==original.plans([],method="cubic24",**kw) and
             wave.plans(oldrows[:40],**kw)==original.plans(oldrows[:40],method="cubic24",**kw) and
             wave.plans(oldrows[:56],**kw)==original.plans(oldrows[:56],method="cubic24",**kw),"NON_MEDIUM_DRIFT")
        rec.update(source=source,bounds=bounds,prior_verified=64,shared_prefix_count=24,
                   shared_prefix_sha256=[r["native_sha256"] for r in oldrows[:24]],
                   prior_control={k:v for k,v in control.items() if k!="rows"},
                   baseline_medium_overlap=14)
        save()
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"BUILD_RECEIPT")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/("lab164-cli-"+a.profile);cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")

        zero=dict.fromkeys(numeric.STATS,0);fixed=dict(zero)
        ids=source["unclassified_trinkets"]
        witness={"external_trinkets":{"known_vector":zero,"outside_T":True,
                  "slots":[{"slot":slot,"item_id":ids[slot],"status":"UNOBSERVED_DIAGNOSTIC_ONLY"} for slot in ids],
                  "unknown_slots":list(ids)}}
        folder=out/"medium2";folder.mkdir()
        rows=list(oldrows[:24]);sizes=[24]
        planner_seconds=native_seconds=0.
        rec["new_rows"]=[];started=time.perf_counter()
        while len(rows)<64:
            n=len(rows);t=time.perf_counter()
            plans=wave.plans(rows,**kw)
            planner_seconds+=time.perf_counter()-t
            need(len(plans)=={24:16,40:16,56:8}[n],"WAVE_SIZE")
            requests=[]
            for plan in plans:
                i=plan["index"];target=plan["target"];it=plan["iterations"]
                path=folder/"proposal-only"/("case_%03d.json"%i)
                rendered=numeric.render_static_chmv_candidate(reference,target,fixed,path,it)
                body=rendered["input"]+"report_details=0\ncollect_action_sequence=0\n"
                requests.append({"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                    "case_key":sha(("LAB164_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode()),
                    "target":target,"iterations":it,"input":body,"input_sha256":sha(body.encode()),
                    "json2_location":str(path),"simc_binary_sha256":CLI_SHA,"native_revision":REV,
                    "scenario_digest":sha(reference.encode()),"raw_gear_override":rendered["raw_gear_override"],
                    "static_flask_F_vector":fixed,"external_trinkets":witness["external_trinkets"],
                    "native_static_target_including_known_trinkets":target,
                    "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
                    "v091_declaration_O":zero,"v092_base_B":B,"v092_final_T":B})
            rec["requested_slots"]+=len(plans);need(rec["requested_slots"]<=40,"TOTAL_CAP");save()
            sizes.append(len(plans))
            t=time.perf_counter()
            root=group.group_root(folder,n)
            projected,actual,fresh=group.execute_or_replay(root,plans,requests,binary)
            need(fresh and len(actual)==len(plans),"NEW_GROUP_REQUIRED")
            paths=[root/"attempt_000001"/("case_%03d.json"%i) for i in range(len(plans))]
            native_seconds+=time.perf_counter()-t
            for plan,q,row,path in zip(plans,projected,actual,paths):
                raw=path.read_bytes();doc=json.loads(raw);actor=doc["sim"]["players"][0]
                opts=doc["sim"]["options"]
                need(row["static_rating_verified"]==plan["target"] and row["native_json_sha256"]==sha(raw)
                    and row["input_sha256"]==q["input_sha256"] and opts["iterations"]==plan["iterations"]
                    and opts["threads"]==1 and type(opts["seed"]) is int and opts["seed"]>0
                    and row["dps_samples"]==plan["iterations"]-1,"NATIVE_RESULT_SCOPE")
                need(actor["specialization"]==spec and actor["flask"]=="disabled" and actor["temporary_enchant"]=="disabled","ACTOR_SPEC_OR_CONSUMABLE_DRIFT")
                need(all(actor[k]==v for k,v in retained["first_actual_character"].items()),"ACTOR_DRIFT")
                need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==retained["first_actual_gear"],"GEAR_DRIFT")
                need(opts["desired_targets"]==1 and opts["seed"] not in old_seeds and
                     opts["seed"] not in {r["seed"] for r in rows},"NEW_SEED_OR_TARGET_DRIFT")
                rows.append(plan|{"dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                    "samples":row["dps_samples"],"seed":opts["seed"],"input_sha256":q["input_sha256"],
                    "native_sha256":sha(raw),"raw_path":str(path.relative_to(out))})
            rec["new_rows"]=rows[24:];save()

        wall=time.perf_counter()-started
        need(rows[:24]==oldrows[:24] and len(rows)==64 and rec["requested_slots"]==40 and
             sum(r["iterations"] for r in rows)==5696 and sizes==[24,16,16,8] and
             len({r["seed"] for r in rows})==64 and
             len({(key(r),r["iterations"]) for r in rows})==64,"FINAL_MATCHED_WORK")
        best=max(rows[56:],key=lambda r:r["dps_mean"]);oldbest=control["best_confirmed"]
        delta=best["dps_mean"]-oldbest["dps_mean"]
        half=1.959963984540054*math.hypot(best["dps_sem"],oldbest["dps_sem"])
        rec.update(new_rows=rows[24:],new_accepted=40,new_requested_iterations=sum(r["iterations"] for r in rows[24:]),
             new_successful_processes=3,logical_candidates=64,logical_iterations=5696,group_sizes=sizes,
             postfork_wall_seconds=wall,planner_seconds=planner_seconds,native_adapter_seconds=native_seconds,
             logical_composite_wall_seconds=wall+retained["shared_prefix"]["wall_seconds"],
             best_confirmed=best,winning_scout=next(r for r in rows[:56] if r["target"]==best["target"]),
             delta_dps=delta,delta_relative=delta/oldbest["dps_mean"],nominal_selected_pair95=[delta-half,delta+half],
             selection_bias_corrected=False,status="PASS_MEDIUM_QUOTA_RESEARCH_NOT_POLICY_PROMOTION")
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB164_SUMMARY",json.dumps({k:v for k,v in rec.items() if k!="new_rows"},sort_keys=True),flush=True)
if __name__=="__main__":main()
