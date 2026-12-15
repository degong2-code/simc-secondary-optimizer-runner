"""Lab186: bounded Feral counterfactual rating floors and same-target option control.
Reuse exact historical candidate coordinate and current-revision Feral witness.
Seven actual N800 rows, one process. Not adaptive search or legal recipe catalog.
"""
import argparse, math, pathlib, re, subprocess, time
from lab182_183_static_native_once import REV,BUILD,CLI_SHA,STATS,need,file_sha,read,save,value,replace_one,rating
from lab184b_option_gap_native_once import FLASKS

HIST="8a66793a1fd8c6e9c093d61c7b9d21e8323c2ac520190a1ede3e90eb04aa2b19"
OPTION="cdf183627d640bd5511263c498635dde26ecda42b0d6e526e1dd1f64e2133bc0"
ROOT="db29e09ad619688fd0a447be880e0c3e7be2e0e53645b36354e4e00b18459813"
T=3107
IT=800
WORKERS=4
SLOTS=("back","wrists")
MH=(0,56,56,0)
HV=(0,56,0,56)
FH=(0,165,0,0)
FV=(0,0,0,165)
def vec(d):return tuple(d.get(k,0) for k in STATS)
def move(v,vers):
    # Deterministic proportional displacement of C/H/M, largest remainder.
    # Selected from old coordinate only, no pretend constrained optimization.
    n=sum(v[:3]);need(v[3]==0 and n==T,"BASE_COORDINATE")
    x=[q*(T-vers)//n for q in v[:3]]
    order=sorted(range(3),key=lambda i:(-(v[i]*(T-vers)%n),i))
    for i in order[:T-vers-sum(x)]:x[i]+=1
    return tuple(x)+(vers,)
def source(a,r):
    need(file_sha(a.feral/"receipt.json")==HIST and file_sha(a.option/"receipt.json")==OPTION,"RECEIPTS")
    h=read(a.feral/"receipt.json");rows=h["arms"]["cubic24"]["rows"]
    need(h["bounds"]=={"B":T,"confirm":320,"lower":[0,0,0,0],"scout":56,"upper":[1864]*4}
         and h["source"]["F_disabled"] and h["source"]["O_disabled"] and len(rows)==64,"HISTORICAL_SCOPE")
    for x in rows:
        p=a.feral/x["raw_path"].replace("\\","/")
        need(file_sha(p)==x["native_sha256"],"HISTORICAL_RAW")
        d=read(p);actor=d["sim"]["players"][0];dp=actor["collected_data"]["dps"]
        need(vec(rating(actor))==vec(x["target"]) and dp["mean"]==x["dps_mean"] and dp["mean_std_dev"]==x["dps_sem"]
             and dp["count"]==x["samples"] and d["sim"]["options"]["seed"]==x["seed"],"HISTORICAL_ROW")
    best=max(rows[56:],key=lambda x:x["dps_mean"]);base=vec(best["target"])
    need(base==(788,1169,1150,0),"ARCHIVED_COORDINATE")
    rp=a.feral/"cubic24/groups/group_00000/attempt_000001/input.simc"
    need(file_sha(rp)==ROOT==rows[0]["input_sha256"],"ROOT_HASH")
    root=[s for s in rp.read_text(encoding="utf8").splitlines() if not s.startswith(("profileset.","profileset_"))]
    option=read(a.option/"receipt.json")
    w=next(w for w in option["waves"] if w["kind"]=="feral_bonus")
    prior=w["rows"][0]
    raw=a.option/"feral_bonus/case_000.json";pp=a.option/"feral_bonus/proposal_000.simc"
    need(option["status"]=="PASS_INPUT_SCOPE_ONLY" and file_sha(raw)==prior["sha"]
         and file_sha(a.option/"feral_bonus/input.simc")==w["input_sha256"],"CURRENT_WITNESS")
    d=read(raw);orig=d["sim"]["players"][0];opt=d["sim"]["options"]
    need(REV.startswith(d["git_revision"]) and opt["dbc"]["Live"]["wow_version"]==BUILD
         and orig["flask"]=="disabled" and value(root,"flask")=="disabled" and value(root,"temporary_enchant")=="disabled"
         and vec(rating(orig))==(777,777,777,776) and all(vec(orig["gear"][s])==MH for s in SLOTS),"CURRENT_SCOPE")
    pp_lines=pp.read_text(encoding="utf8").splitlines()
    need([s for s in root if not s.startswith(("json2=","iterations=","threads="))]
         ==[s for s in pp_lines if not s.startswith(("json2=","iterations=","threads="))],"CURRENT_PROFILE_DRIFT")
    for s in SLOTS:
        line=value(root,s);need(line==orig["gear"][s]["encoded_item"] and line.count("bonus_id=8793/")==1
             and len(re.findall(r"crafted_stats=\d+/\d+",line))==1,"CRAFT_SOURCE")
    binary=a.cli.resolve()/"simc.exe";ident=read(a.cli/"identity.json")
    need(file_sha(binary)==ident["binary_sha256"]==CLI_SHA and ident["source_revision"]==REV and ident["game_build"]==BUILD,"CLI")
    r.update(binary_identity=ident,archived_leader=best,root_sha=file_sha(rp),current_witness_sha=file_sha(raw),historical_raw_verified=64)
    return root,d,binary,base

def main():
    p=argparse.ArgumentParser()
    for k in ("feral","option","cli","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);rp=out/"receipt.json"
    r={"schema":"lab186_feral_floor_counterfactual_v1","status":"STARTED","launches":0,"compile":0,"candidate_ceiling":7,"requested_ceiling":5600,
       "recipe_reachability_proven":False,"adaptive_comparison":False,"old_scores_reused_as_new":False,"rows":[]}
    save(rp,r)
    try:
        root,old,binary,base=source(a,r);orig=old["sim"]["players"][0];opts=old["sim"]["options"]
        # At the three displaced targets: original poor-choice physical options,
        # then same target with H flask + HM crafts. This separates target cost
        # from any direct option effect; it does not assume effects equivalent.
        arms=[("zero_auto",0,False,False),
              ("craft_floor",112,False,True),("craft_same_target_auto",112,False,False),
              ("flask_floor",165,True,False),("flask_same_target_auto",165,False,False),
              ("both_floor",277,True,True),("both_same_target_auto",277,False,False)]
        lines=[];planned=[]
        for i,(name,v,vflask,vcraft) in enumerate(arms):
            target=move(base,v);f=FV if vflask else FH;c=HV if vcraft else MH
            residual=tuple(b-x-2*y for b,x,y in zip(target,f,c))
            need(sum(target)==T and min(residual)>=0,"PHYSICAL_FLOOR")
            s=root.copy();replace_one(s,"flask",FLASKS[3 if vflask else 1])
            for k,b,x in zip(STATS,target,f):replace_one(s,"gear_"+k,str(b-x))
            for slot in SLOTS:
                if vcraft:
                    v0=value(s,slot).replace("bonus_id=8793/","bonus_id=8792/")
                    replace_one(s,slot,re.sub(r"crafted_stats=\d+/\d+","crafted_stats=36/40",v0))
            replace_one(s,"iterations",str(IT));replace_one(s,"threads",str(WORKERS if i==0 else 1))
            replace_one(s,"json2",str(out/("case_%03d.json"%i)))
            pp=out/("proposal_%03d.simc"%i);pp.write_bytes(("\n".join(s)+"\n").encode())
            lines.append(s);planned.append({"name":name,"target":target,"F":f,"craft_each":c,"residual":residual,
                 "flask_requested":value(s,"flask"),"slots_requested":{k:value(s,k) for k in SLOTS},"proposal_sha":file_sha(pp)})
        r["planned"]=planned
        body=lines[0]+["profileset_work_threads=1","profileset_init_threads=1"]
        for i,s in enumerate(lines[1:],1):
            for key in ("json2","flask",*SLOTS,*("gear_"+k for k in STATS)):
                if value(s,key)!=value(lines[0],key):
                    body.append('profileset."candidate_%03d"+=%s=%s'%(i,key,value(s,key)))
        inp=out/"input.simc";inp.write_bytes(("\n".join(body)+"\n").encode())
        r.update(launches=1,input_sha=file_sha(inp),requested=7*IT);save(rp,r)
        t=time.perf_counter()
        with (out/"stdout.txt").open("wb") as so,(out/"stderr.txt").open("wb") as se:
            p=subprocess.run([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=so,stderr=se,timeout=360)
        r.update(exit=p.returncode,native_seconds=time.perf_counter()-t,stdout_sha=file_sha(out/"stdout.txt"),stderr_sha=file_sha(out/"stderr.txt"))
        save(rp,r);need(p.returncode==0,"NATIVE_EXIT")
        docs=[read(out/("case_%03d.json"%i)) for i in range(7)]
        by={x["name"]:x for x in docs[0]["sim"]["profilesets"]["results"]}
        need(set(by)=={"candidate_%03d"%i for i in range(1,7)},"CHILD_SUMMARY")
        seeds=set()
        # Preserve actual observations even if a new option fails validation.
        for i,(plan,d) in enumerate(zip(planned,docs)):
            actor=d["sim"]["players"][0];o=d["sim"]["options"];dp=actor["collected_data"]["dps"]
            r["rows"].append(dict(plan,actual_flask=actor["flask"],actual_slots={k:actor["gear"][k] for k in SLOTS},
                buffed=rating(actor),mean=dp["mean"],sem=dp["mean_std_dev"],samples=dp["count"],reported=o["iterations"],
                threads=o["threads"],seed=o["seed"],raw_sha=file_sha(out/("case_%03d.json"%i))))
        save(rp,r)
        for i,(row,d) in enumerate(zip(r["rows"],docs)):
            actor=d["sim"]["players"][0];o=d["sim"]["options"];th=WORKERS if i==0 else 1
            need(len(d["git_revision"])>=7 and REV.startswith(d["git_revision"]) and o["dbc"]["Live"]["wow_version"]==BUILD
                 and d["report_version"]=="2.0.0" and len(d["sim"]["players"])==1,"NATIVE_IDENTITY")
            need(row["seed"]>0 and row["seed"] not in seeds and row["threads"]==th
                 and IT<=row["reported"]<=IT+th-1 and row["samples"]==row["reported"]-th==IT-1
                 and row["mean"]>0 and row["sem"]>=0 and math.isfinite(row["mean"]) and math.isfinite(row["sem"]),"SAMPLES")
            seeds.add(row["seed"])
            need(all(o[k]==opts[k] for k in ("max_time","vary_combat_length","fixed_time","optimal_raid","desired_targets","fight_style",
                 "target_error","deterministic","confidence","dbc","rng")) and d["sim"]["overrides"]==old["sim"]["overrides"],"COMBAT")
            need(all(actor[k]==orig[k] for k in ("name","race","specialization","talents","food","potion","augmentation","temporary_enchant","role","level"))
                 and actor["flask"]==row["flask_requested"],"ACTOR")
            need(set(actor["gear"])==set(orig["gear"]) and all(actor["gear"][k]==orig["gear"][k] for k in orig["gear"] if k not in SLOTS),"NON_TARGET_GEAR")
            for k in SLOTS:
                g=actor["gear"][k];b=orig["gear"][k]
                need(g["encoded_item"]==row["slots_requested"][k] and vec(g)==row["craft_each"]
                     and all(g.get(s)==b.get(s) for s in set(g)|set(b) if s not in STATS and s!="encoded_item"),"CRAFT:"+k)
            need(vec(row["buffed"])==row["target"] and all(actor["collected_data"]["buffed_stats"][k]==orig["collected_data"]["buffed_stats"][k]
                 for k in ("attribute","resources")),"TARGET")
            if i:
                child=by["candidate_%03d"%i]
                need(child["mean"]==row["mean"] and child["mean_stddev"]==row["sem"] and child["iterations"]==IT,"CHILD_BINDING")
        def cmp(x,y):
            # x minus y, independent-style nominal 95; no simultaneous claim.
            a,b=r["rows"][x],r["rows"][y];delta=a["mean"]-b["mean"];half=1.96*math.hypot(a["sem"],b["sem"])
            return {"a":a["name"],"b":b["name"],"delta":delta,"percent_of_b":100*delta/b["mean"],"nominal95":[delta-half,delta+half]}
        r["comparisons"]={"combined_vs_zero":cmp(5,0),"craft_vs_zero":cmp(1,0),"flask_vs_zero":cmp(3,0),
             "craft_direct_same_target":cmp(1,2),"flask_direct_same_target":cmp(3,4),"both_direct_same_target":cmp(5,6),
             "pure_target_112":cmp(2,0),"pure_target_165":cmp(4,0),"pure_target_277":cmp(6,0)}
        r.update(status="PASS_SCOPED_FLOOR_COUNTERFACTUAL",samples=sum(x["samples"] for x in r["rows"]),
                 reported=sum(x["reported"] for x in r["rows"]))
        save(rp,r);print("LAB186_RESULT",r["comparisons"],flush=True)
    except Exception as e:
        r.update(status="FAIL_OR_BLOCKED",problem=str(e));save(rp,r);raise
if __name__=="__main__":main()
