"""Lab184B exact-source targeted option gaps, not a Cartesian or product test."""
import argparse, hashlib, json, pathlib, subprocess, time, math
from lab182_183_static_native_once import REV,BUILD,CLI_SHA,need,value,replace_one,save,read,file_sha,rating,observed_gear,STATS
FIRE_TARGET=(736,736,735,900)
FIRE_ROOT_SHA="2ba5fa878977236408ebf3d768ab0d904a7ccd2722f0e5e8c4cb4f0c18fa102e"
FIRE_RAW_SHA="c3b495285f238bf7cc911cb4f89d943cc929ec1733085e4d3843cc929f3b94572f"
FERAL_ROOT_SHA="db29e09ad619688fd0a447be880e0c3e7be2e0e53645b36354e4e00b18459813"
FERAL_RAW_SHA="aca0ca455ffa7c973af4ba08d66dc999d70ea7d9fef1d8d9c4bc20eeafe48e53"
FLASKS=("flask_of_the_shattered_sun_2","flask_of_the_blood_knights_2","flask_of_the_magisters_2","flask_of_thalassian_resistance_2")
MODS=(32,36,49,40)
PAIRS=((32,36),(32,49),(32,40),(36,40),(49,40))
def vpair(pair,n):
    return dict(zip(STATS,(n if k in pair else 0 for k in MODS)))
def check_root(p,sha,raw,rawsha):
    need(file_sha(p)==sha and file_sha(raw)==rawsha,"ROOT_SOURCE_HASH:"+str({"profile_expected":sha,"profile_actual":file_sha(p),"raw_expected":rawsha,"raw_actual":file_sha(raw)}))
    lines=[s for s in p.read_text(encoding="utf8").splitlines()
           if not s.startswith(("profileset.","profileset_"))]
    need(value(lines,"threads")=="1" and value(lines,"report_details")=="0"
         and value(lines,"collect_action_sequence")=="0","ROOT_MODE")
    return lines,read(raw)
def fire_variant(root,flask,waist,wrist):
    lines=root.copy();replace_one(lines,"flask",FLASKS[flask])
    for k,n in zip(STATS,FIRE_TARGET):
        replace_one(lines,"gear_"+k,str(n-165*(k==STATS[flask])))
    for slot,pair in (("waist",waist),("wrists",wrist)):
        s=value(lines,slot);need(s.count("crafted_stats=49/36")==1,"ROOT_CRAFT")
        replace_one(lines,slot,s.replace("crafted_stats=49/36","crafted_stats="+"/".join(map(str,pair))))
    return lines,{"flask":FLASKS[flask],"gear":{"waist":vpair(waist,75),"wrists":vpair(wrist,57)}}
def feral_variant(root,change):
    lines=root.copy()
    s=value(lines,"back")
    need("bonus_id=8793/" in s and "crafted_stats=49/32" in s,"FERAL_ROOT")
    if change:replace_one(lines,"back",s.replace("bonus_id=8793/","bonus_id=8791/"))
    return lines,{"flask":"disabled","gear":{"back":vpair((32,49) if change else (36,49),56)}}
def run(out,binary,props,workers,it,old,receipt,kind):
    out.mkdir(); lines=[];checks=[]
    for i,(p,expected) in enumerate(props):
        p=p.copy()
        replace_one(p,"iterations",str(it))
        replace_one(p,"threads",str(workers if i==0 else 1))
        replace_one(p,"json2",str(out/("case_%03d.json"%i)))
        lines.append(p);checks.append(expected)
        (out/("proposal_%03d.simc"%i)).write_bytes(("\n".join(p)+"\n").encode())
    body=lines[0]+["profileset_work_threads=1","profileset_init_threads=1"]
    for i,p in enumerate(lines[1:],1):
        keys=["json2","flask","back","waist","wrists"]+["gear_"+k for k in STATS]
        for k in keys:
            if value(p,k)!=value(lines[0],k):
                body.append('profileset."candidate_%03d"+=%s=%s'%(i,k,value(p,k)))
    inp=out/"input.simc";inp.write_bytes(("\n".join(body)+"\n").encode())
    wave={"kind":kind,"workers":workers,"requested":len(props)*it,"rows":[],"input_sha256":file_sha(inp)}
    receipt["waves"].append(wave);receipt["launches"]+=1;save(out.parent/"receipt.json",receipt)
    start=time.monotonic()
    with (out/"stdout.txt").open("wb") as stdout,(out/"stderr.txt").open("wb") as stderr:
        p=subprocess.run([str(binary),str(inp)],cwd=binary.parent,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,timeout=360)
    wave.update(exit=p.returncode,seconds=time.monotonic()-start)
    save(out.parent/"receipt.json",receipt);need(p.returncode==0,"SIMC_EXIT:"+str(p.returncode))
    docs=[read(out/("case_%03d.json"%i)) for i in range(len(props))]
    actors=[d["sim"]["players"][0] for d in docs]
    orig=old["sim"]["players"][0]; opts0=old["sim"]["options"]
    summary={s["name"]:s for s in docs[0]["sim"]["profilesets"]["results"]}
    need(set(summary)=={"candidate_%03d"%i for i in range(1,len(props))},"SUMMARY")
    seeds=set()
    for i,(d,a,exp) in enumerate(zip(docs,actors,checks)):
        opt=d["sim"]["options"]; dp=a["collected_data"]["dps"]
        row={"slot":i,"flask":a["flask"],"expected":exp,"gear":{k:a["gear"][k] for k in exp["gear"]},
            "buffed":rating(a),"mean":dp["mean"],"sem":dp["mean_std_dev"],"samples":dp["count"],
            "reported":opt["iterations"],"threads":opt["threads"],"seed":opt["seed"],
            "sha":file_sha(out/("case_%03d.json"%i))}
        wave["rows"].append(row)
    save(out.parent/"receipt.json",receipt)
    for i,(d,a,exp,row) in enumerate(zip(docs,actors,checks,wave["rows"])):
        o=d["sim"]["options"]; th=workers if i==0 else 1
        need(d["report_version"]=="2.0.0" and len(d["git_revision"])>=7 and REV.startswith(d["git_revision"])
             and o["dbc"]["Live"]["wow_version"]==BUILD and len(d["sim"]["players"])==1,"REVISION")
        need(row["seed"]>0 and row["seed"] not in seeds and row["threads"]==th and it<=row["reported"]<=it+th-1
            and row["samples"]==row["reported"]-th==it-1 and o["target_error"]==0 and o["deterministic"]==0
            and row["mean"]>0 and math.isfinite(row["mean"]) and row["sem"]>=0 and math.isfinite(row["sem"]),"SAMPLES")
        seeds.add(row["seed"])
        need(all(o[k]==opts0[k] for k in ("max_time","vary_combat_length","fixed_time","optimal_raid",
             "desired_targets","fight_style","target_error","deterministic","confidence","dbc","rng"))
             and d["sim"]["overrides"]==old["sim"]["overrides"],"COMBAT")
        need(all(a[k]==orig[k] for k in ("name","race","specialization","talents","food","potion","augmentation","temporary_enchant"))
             and a["flask"]==exp["flask"],"ACTOR")
        need(set(a["gear"])==set(orig["gear"]) and all(a["gear"][k]==orig["gear"][k] for k in orig["gear"] if k not in exp["gear"]),"UNCHANGED_GEAR")
        for k,v in exp["gear"].items():
            g=a["gear"][k]; oldg=orig["gear"][k]
            need(observed_gear(g)==v,"WRONG_STAT_PAIR:"+kind+":"+str(i)+":"+k)
            need(all(g.get(z)==oldg.get(z) for z in set(g)|set(oldg) if z not in STATS and z!="encoded_item"),"OTHER_SLOT_FIELDS")
            if kind.startswith("fire"):
                oldtoken="crafted_stats=49/36"
                newtoken=value(lines[i],k).split("crafted_stats=")[1].split(",")[0]
                need(g["encoded_item"]==oldg["encoded_item"].replace(oldtoken,"crafted_stats="+newtoken),"CRAFT_IDENTITY")
            else:
                need(g["encoded_item"]==oldg["encoded_item"].replace("bonus_id=8793/","bonus_id=8791/") if i else g["encoded_item"]==oldg["encoded_item"],"BONUS_IDENTITY")
        # Feral historical binary differs: compare full buffed stats within
        # this new wave, not its old DPS or all old snapshot fields.
        need(a["collected_data"]["buffed_stats"]==actors[0]["collected_data"]["buffed_stats"],"BUFFED_WAVE_DRIFT")
        if kind.startswith("fire"):
            need(a["collected_data"]["buffed_stats"]==orig["collected_data"]["buffed_stats"],"FIRE_STATIC_DRIFT")
        if i:
            s=summary["candidate_%03d"%i]
            need(s["mean"]==row["mean"] and s["mean_stddev"]==row["sem"] and s["iterations"]==it,"CHILD_BINDING")
    wave["status"]="PASS";wave["reported"]=sum(r["reported"] for r in wave["rows"]);wave["samples"]=sum(r["samples"] for r in wave["rows"])
    save(out.parent/"receipt.json",receipt)
    print("WAVE",json.dumps(wave),flush=True)
    return wave
def main():
    p=argparse.ArgumentParser()
    for k in ("lab","feral","cli","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    receipt={"status":"STARTED","launches":0,"waves":[],"new_compile":0,"ceiling":9,"requested_ceiling":3592}
    save(out/"receipt.json",receipt)
    try:
        binary=a.cli.resolve()/"simc.exe";ident=read(a.cli/"identity.json")
        need(file_sha(binary)==CLI_SHA==ident["binary_sha256"] and ident["source_revision"]==REV and ident["game_build"]==BUILD,"CLI")
        # Resolve member pins from the verified immutable Lab182 receipt;
        # never accept a current hash as its own expected hash.
        prior_receipt=a.lab/"receipt.json"
        need(file_sha(prior_receipt)=="a063bd01893b6554f82bf5aa0461bf1c01f546615281ac31ded5ea02c28a6337","LAB182_RECEIPT_SHA:"+file_sha(prior_receipt))
        witness=read(prior_receipt)["waves"][0]["rows"][0]
        need(witness["slot"]==0,"LAB182_ROOT_SLOT")
        root,old=check_root(a.lab/"serial/proposal_000.simc",witness["proposal_sha256"],a.lab/"serial/case_000.json",witness["raw_sha256"])
        # 5 additional pairs each on both selected slots, remaining C/M flask directions.
        variants=[fire_variant(root,f,p,p) for f,p in zip((0,2,3,1,3),PAIRS)]
        run(out/"fire_options",binary,variants,1,56,old,receipt,"fire_options")
        path=a.feral/"cubic24/groups/group_00000/attempt_000001"
        fr,fo=check_root(path/"input.simc",FERAL_ROOT_SHA,path/"case_000.json",FERAL_RAW_SHA)
        run(out/"feral_bonus",binary,[feral_variant(fr,i) for i in (False,True)],1,56,fo,receipt,"feral_bonus")
        # Matched precision for the specific earlier parallel contrast only.
        w=run(out/"fire_precision",binary,[fire_variant(root,3,(49,36),(49,36)),
              fire_variant(root,1,(49,32),(49,36))],4,1600,old,receipt,"fire_precision")
        x,y=w["rows"];delta=y["mean"]-x["mean"];half=1.96*math.hypot(x["sem"],y["sem"]);margin=.005*x["mean"]
        receipt["parallel_precision"]={"delta":delta,"nominal95":[delta-half,delta+half],"margin":margin,"within":abs(delta)+half<=margin}
        receipt["status"]="PASS_INPUT_SCOPE_ONLY"
        save(out/"receipt.json",receipt)
        print(json.dumps(receipt["parallel_precision"]),flush=True)
    except Exception as e:
        receipt["status"]="FAIL_OR_BLOCKED";receipt["problem"]=str(e);save(out/"receipt.json",receipt);raise
if __name__=="__main__":main()
