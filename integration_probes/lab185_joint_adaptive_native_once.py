"""Lab185: two actual matched-budget Cubic64 arms, research-only.
Fixed physical F/craft witness vs joint allowed options on exact Fire scope.
No product runtime/cache, no new compile; no reuse of historical DPS scores.
"""
import argparse, itertools, math, pathlib, subprocess, time, hashlib, shutil
from collections import Counter
from lab182_183_static_native_once import REV,BUILD,CLI_SHA,STATS,need,file_sha,read,save,value,replace_one,rating,observed_gear
from lab184_joint_static_domain import Domain,Option,ZERO
from lab184b_option_gap_native_once import FLASKS,MODS
import lab135_method_policy as planner

T=3107
UPPER=(1864,)*4
BASE=(736,736,735,900)
ROOT_RECEIPT="a063bd01893b6554f82bf5aa0461bf1c01f546615281ac31ded5ea02c28a6337"
OPTION_RECEIPT="cdf183627d640bd5511263c498635dde26ecda42b0d6e526e1dd1f64e2133bc0"
HISTORY_RECEIPT="cb1405bc931271e80f7d0cc7ef3d0129dbbfedb69f199e4650f8cd72daa8a3a6"
KEYS=("flask","waist","wrists")
WORKERS=4
def vector(d):
    return tuple(d.get(k,0) for k in STATS)
def buffed(v):
    # Scope-specific archived observation, not product/rating-effect implementation.
    return tuple(math.floor(x*1.02+0.5) for x in v)
def source(lab,option,prior,cli,receipt):
    for p,h in ((lab/"receipt.json",ROOT_RECEIPT),(option/"receipt.json",OPTION_RECEIPT),(prior/"receipt.json",HISTORY_RECEIPT)):
        need(file_sha(p)==h,"SOURCE_RECEIPT_SHA:"+str(p))
    ident=read(cli/"identity.json");binary=cli/"simc.exe"
    need(file_sha(binary)==CLI_SHA==ident["binary_sha256"] and ident["source_revision"]==REV and ident["game_build"]==BUILD,"CLI")
    root_receipt=read(lab/"receipt.json"); r=root_receipt["waves"][0]["rows"][0]
    root_path=lab/"serial/proposal_000.simc"; root_raw=lab/"serial/case_000.json"
    need(file_sha(root_path)==r["proposal_sha256"] and file_sha(root_raw)==r["raw_sha256"],"ROOT_MEMBER_SHA")
    root=root_path.read_text(encoding="utf8").splitlines()
    old=read(root_raw);orig=old["sim"]["players"][0]
    need(value(root,"flask")==FLASKS[3] and value(root,"temporary_enchant")=="disabled"
         and value(root,"report_details")==value(root,"collect_action_sequence")=="0"
         and not any(s.startswith(("profileset.","profileset_","seed=")) for s in root),"ROOT_SCOPE")
    need(vector(r["target"])==BASE and vector(rating(orig))==buffed(BASE)
         and tuple(int(value(root,"gear_"+k)) for k in STATS)==(736,736,735,735),"ROOT_RATING")
    history=read(prior/"receipt.json")
    need(history["bounds"]["B"]==T and history["bounds"]["upper"]==list(UPPER)
         and history["bounds"]["lower"]==[0,0,0,165],"OLD_BOUNDS")
    for h in history["arms"]["cubic24"]["rows"]:
        p=prior/h["raw_path"].replace("\\","/")
        need(file_sha(p)==h["native_sha256"] and vector(rating(read(p)["sim"]["players"][0]))==buffed(vector(h["target"])),"OLD_TRANSFORM")
    # Directly observed option vectors on exactly these two selected crafted slots.
    # Compositional scope only: no claim of 144 directly measured joint tuples.
    choices={k:{} for k in KEYS}
    def observe(doc,sha,expected_f):
        a=doc["sim"]["players"][0];flask=a["flask"]
        need(REV.startswith(doc["git_revision"]) and doc["sim"]["options"]["dbc"]["Live"]["wow_version"]==BUILD
             and vector(rating(a))==buffed(BASE) and flask in FLASKS,"OPTION_SCOPE")
        entries=[("flask",flask,expected_f)]
        for slot in ("waist","wrists"):
            g=a["gear"][slot];token=g["encoded_item"].split("crafted_stats=")[1].split(",")[0]
            need(g["encoded_item"]==orig["gear"][slot]["encoded_item"].replace("crafted_stats=49/36","crafted_stats="+token),"CRAFT_SCOPE")
            v=vector(g);n=75 if slot=="waist" else 57
            need(v==tuple(n if m in tuple(map(int,token.split("/"))) else 0 for m in MODS) and sum(v)==2*n,"CRAFT_VECTOR")
            entries.append((slot,token,v))
        for owner,token,v in entries:
            if token in choices[owner]:need(choices[owner][token].rating==v,"OPTION_CONFLICT")
            else:choices[owner][token]=Option(owner,token,v,"Native JSON2 "+sha)
    observe(old,r["raw_sha256"],vector(r["declared_F"]))
    opts=read(option/"receipt.json")
    need(opts["status"]=="PASS_INPUT_SCOPE_ONLY","OPTION_STATUS")
    for w in opts["waves"]:
        if not w["kind"].startswith("fire"):continue
        folder=option/w["kind"]
        need(file_sha(folder/"input.simc")==w["input_sha256"],"OPTION_BATCH_SHA")
        for row in w["rows"]:
            p=folder/("case_%03d.json"%row["slot"])
            need(file_sha(p)==row["sha"],"OPTION_RAW_SHA")
            raw=read(p);flask=row["flask"];f=tuple(165 if k==FLASKS.index(flask) else 0 for k in range(4))
            pp=folder/("proposal_%03d.simc"%row["slot"])
            lines=pp.read_text(encoding="utf8").splitlines()
            need(value(lines,"flask")==flask and tuple(int(value(lines,"gear_"+k)) for k in STATS)==tuple(x-y for x,y in zip(BASE,f)),"OPTION_COMPENSATION")
            observe(raw,row["sha"],f)
    # Equivalent MC pair appears under both ordered spellings; retain only
    # the exact ordered token seen on BOTH slots in the six-pair direct trial.
    tokens=("32/36","32/49","32/40","36/40","49/36","49/40")
    need(set(choices["flask"])==set(FLASKS) and all(set(tokens)<=set(choices[k]) for k in ("waist","wrists")),"OPTION_COVERAGE")
    allowed=list(itertools.product([choices["flask"][f] for f in FLASKS],*[ [choices[k][t] for t in tokens] for k in ("waist","wrists")]))
    fixed=[(choices["flask"][FLASKS[3]],choices["waist"]["49/36"],choices["wrists"]["49/36"])]
    domains={}
    for name,tuples in (("fixed",fixed),("joint",allowed)):
        d=Domain(total_T=T,oil=ZERO,flask_total=165,craft_totals={"waist":150,"wrists":114},fixed={},
                 lower=ZERO,upper=UPPER,allowed=tuples,scope="Lab185 exact Fire 334; component-observed compatible scope; "+name)
        domains[name]=d
        receipt["domains"][name]={"sha":d.identity,"regions":len(d.regions),"allowed_count":len(tuples),"envelope":list(d.envelope),
            "history_feasible":sum(d.feasible(vector(h["target"])) for h in history["arms"]["cubic24"]["rows"])}
    receipt["binary_identity"]=ident
    receipt["root_sha"]=r["proposal_sha256"]
    receipt["historical_transform_checked"]=64
    receipt["option_sources"]={k:{t:o.key() for t,o in v.items()} for k,v in choices.items()}
    return root,old,binary,domains

def wave(folder,root,old,binary,domain,props,record,receipt,receipt_path,seeds,archived=None):
    if archived is None:folder.mkdir(parents=True)
    else:shutil.copytree(archived[0],folder)
    it=props[0]["iterations"]; lines=[]; allocations=[]
    orig=old["sim"]["players"][0];opts0=old["sim"]["options"]
    prep=time.perf_counter()
    for i,p in enumerate(props):
        target=vector(p["target"]);a=domain.allocate(target)
        need(sum(target)==T and a==domain.allocate(target) and all(x>=0 for x in a["residual"]),"ALLOCATION")
        s=root.copy();choices={o["owner"]:o for o in a["options"]}
        replace_one(s,"flask",choices["flask"]["token"])
        for k,b,f in zip(STATS,target,a["flask"]):
            replace_one(s,"gear_"+k,str(b-f))
        for k in ("waist","wrists"):
            replace_one(s,k,value(s,k).replace("crafted_stats=49/36","crafted_stats="+choices[k]["token"]))
        replace_one(s,"json2",str(folder/("case_%03d.json"%i)))
        replace_one(s,"iterations",str(it));replace_one(s,"threads",str(WORKERS if i==0 else 1))
        path=folder/("proposal_%03d.simc"%i);expected_bytes=("\n".join(s)+"\n").encode()
        if archived is None:path.write_bytes(expected_bytes)
        else:need(path.read_bytes()==expected_bytes,"ARCHIVED_PROPOSAL_DRIFT")
        lines.append(s);allocations.append(a)
    body=lines[0]+["profileset_work_threads=1","profileset_init_threads=1"]
    for i,s in enumerate(lines[1:],1):
        for k in ("json2","flask","waist","wrists",*("gear_"+k for k in STATS)):
            if value(s,k)!=value(lines[0],k):
                body.append('profileset."candidate_%03d"+=%s=%s'%(i,k,value(s,k)))
    inp=folder/"input.simc";expected_bytes=("\n".join(body)+"\n").encode()
    if archived is None:inp.write_bytes(expected_bytes)
    else:need(inp.read_bytes()==expected_bytes,"ARCHIVED_BATCH_DRIFT")
    w={"wave":len(record["waves"]),"count":len(props),"iterations":it,"requested":len(props)*it,"input_sha":file_sha(inp),
       "prepare_seconds":time.perf_counter()-prep,"status":"LAUNCH_REQUESTED","rows":[]}
    record["waves"].append(w)
    if archived is None:
        receipt["launches"]+=1;receipt["new_launches"]+=1;save(receipt_path,receipt)
        t=time.perf_counter()
        with (folder/"stdout.txt").open("wb") as so,(folder/"stderr.txt").open("wb") as se:
            p=subprocess.run([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,stdout=so,stderr=se,timeout=420)
        w.update(exit=p.returncode,native_seconds=time.perf_counter()-t,stdout_sha=file_sha(folder/"stdout.txt"),stderr_sha=file_sha(folder/"stderr.txt"),source="NEW_NATIVE")
    else:
        previous=archived[1]
        need(all(w[k]==previous[k] for k in ("wave","count","iterations","requested","input_sha")) and previous["exit"]==0
             and file_sha(folder/"stdout.txt")==previous["stdout_sha"] and file_sha(folder/"stderr.txt")==previous["stderr_sha"],"ARCHIVED_LAUNCH_DRIFT")
        w.update(exit=0,native_seconds=previous["native_seconds"],original_prepare_seconds=previous["prepare_seconds"],
                 stdout_sha=previous["stdout_sha"],stderr_sha=previous["stderr_sha"],source="REVALIDATED_ORIGINAL_NATIVE")
        receipt["revalidated_launches"]+=1
    save(receipt_path,receipt);need(w["exit"]==0,"NATIVE_EXIT")
    t=time.perf_counter()
    docs=[read(folder/("case_%03d.json"%i)) for i in range(len(props))]
    summary={s["name"]:s for s in docs[0]["sim"]["profilesets"]["results"]}
    need(set(summary)=={"candidate_%03d"%i for i in range(1,len(props))},"CHILD_NAMES")
    for i,(p,a,d) in enumerate(zip(props,allocations,docs)):
        raw=folder/("case_%03d.json"%i);pp=folder/("proposal_%03d.simc"%i)
        actor=d["sim"]["players"][0];o=d["sim"]["options"];dp=actor["collected_data"]["dps"]
        choices={x["owner"]:x for x in a["options"]};th=WORKERS if i==0 else 1
        row=dict(p,allocation=a,raw_sha=file_sha(raw),proposal_sha=file_sha(pp),dps_mean=dp["mean"],dps_sem=dp["mean_std_dev"],
            samples=dp["count"],reported=o["iterations"],threads=o["threads"],seed=o["seed"],buffed=rating(actor),
            actual_flask=actor["flask"],actual_crafts={k:actor["gear"][k] for k in ("waist","wrists")})
        w["rows"].append(row)
        need(d["report_version"]=="2.0.0" and len(d["git_revision"])>=7 and REV.startswith(d["git_revision"])
             and len(d["sim"]["players"])==1 and o["dbc"]["Live"]["wow_version"]==BUILD,"NATIVE_IDENTITY")
        need(row["seed"]>0 and row["seed"] not in seeds and row["threads"]==th and it<=row["reported"]<=it+th-1
             and row["samples"]==row["reported"]-th==it-1 and row["dps_mean"]>0 and row["dps_sem"]>=0
             and math.isfinite(row["dps_mean"]) and math.isfinite(row["dps_sem"]),"SAMPLE_SCOPE")
        seeds.add(row["seed"])
        need(all(o[k]==opts0[k] for k in ("max_time","vary_combat_length","fixed_time","optimal_raid","desired_targets","fight_style",
             "target_error","deterministic","confidence","dbc","rng")) and d["sim"]["overrides"]==old["sim"]["overrides"],"COMBAT_SCOPE")
        need(all(actor[k]==orig[k] for k in ("name","race","specialization","talents","food","potion","augmentation","temporary_enchant","level","role"))
             and actor["flask"]==choices["flask"]["token"],"ACTOR_SCOPE")
        need(set(actor["gear"])==set(orig["gear"]) and all(actor["gear"][k]==orig["gear"][k] for k in orig["gear"] if k not in ("waist","wrists")),"OTHER_GEAR")
        for k in ("waist","wrists"):
            g=actor["gear"][k];oldg=orig["gear"][k]
            need(vector(g)==tuple(choices[k]["rating"]) and g["encoded_item"]==oldg["encoded_item"].replace("crafted_stats=49/36","crafted_stats="+choices[k]["token"])
                 and all(g.get(z)==oldg.get(z) for z in set(g)|set(oldg) if z not in STATS and z!="encoded_item"),"CRAFT_VARIANT")
        need(vector(row["buffed"])==buffed(vector(p["target"])) and all(actor["collected_data"]["buffed_stats"][k]==orig["collected_data"]["buffed_stats"][k] for k in ("attribute","resources")),"STATIC_TARGET")
        if i:
            c=summary["candidate_%03d"%i];need(c["mean"]==row["dps_mean"] and c["mean_stddev"]==row["dps_sem"] and c["iterations"]==it,"CHILD_BINDING")
    w["validation_seconds"]=time.perf_counter()-t;w["status"]="PASS"
    w["reported"]=sum(x["reported"] for x in w["rows"]);w["samples"]=sum(x["samples"] for x in w["rows"])
    save(receipt_path,receipt)
    print("LAB185",record["name"],w["wave"],w["count"],w["native_seconds"],flush=True)
    return w["rows"]

def main():
    p=argparse.ArgumentParser()
    for k in ("lab","option","prior","cli","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--partial",type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);rp=out/"receipt.json"
    receipt={"schema":"lab185_native_matched_scope_v1","status":"STARTED","launches":2,"new_launches":0,"revalidated_launches":0,"compile":0,"domains":{},"arms":{},
             "candidate_ceiling":128,"requested_ceiling":11392,"workers":WORKERS,"scope":"two physical feasible arms; no production admission; conditional composition"}
    save(rp,receipt)
    try:
        root,old,binary,domains=source(a.lab,a.option,a.prior,a.cli.resolve(),receipt);save(rp,receipt)
        # Exact authenticated 87-member partial archive; both original
        # Native launches exited 0. Replay all 40 raw rows including the
        # partially checked second wave, with corrected source rounding.
        partial=a.partial.resolve()
        members=sorted(p.relative_to(partial).as_posix() for p in partial.rglob("*") if p.is_file())
        manifest=hashlib.sha256("".join(k+"\t"+file_sha(partial/k)+"\n" for k in members).encode()).hexdigest()
        need(len(members)==87 and manifest=="50b5cb49a282843edee0165603fbe748a229fddebfd99053859d7a886e52fdc0","PARTIAL_MANIFEST")
        first=read(partial/"receipt.json")
        need(first["status"]=="FAIL_OR_BLOCKED" and first["problem"]=="STATIC_TARGET" and first["launches"]==2
             and first["domains"]==receipt["domains"],"PARTIAL_SCOPE")
        receipt["prior_failure"]={"manifest_sha":manifest,"receipt_sha":file_sha(partial/"receipt.json"),"original_launches":2,"original_candidates":40,
            "cause":"Python ties-to-even versus SimC util::round floor(arg+0.5); V375 -> 383, not 382"}
        seeds=set()
        for name,d in domains.items():
            start=time.perf_counter();r={"name":name,"waves":[],"planner_seconds":0};receipt["arms"][name]=r;rows=[]
            for i in range(4):
                t=time.perf_counter()
                props=planner.plans(rows,method="cubic24",total=d.total,lower=d.lower,upper=d.upper,domain=d)
                r["planner_seconds"]+=time.perf_counter()-t
                need(len(props)==[24,16,16,8][i],"WAVE_SIZE")
                archived=(partial/name/("wave_%02d"%i),first["arms"][name]["waves"][i]) if name=="fixed" and i<2 else None
                rows.extend(wave(out/name/("wave_%02d"%i),root,old,binary,d,props,r,receipt,rp,seeds,archived))
            need(len(rows)==64 and len({vector(x["target"]) for x in rows[:56]})==56 and sum(x["iterations"] for x in rows)==5696
                 and all(x["allocation"]==d.allocate(vector(x["target"])) for x in rows),"FINAL_BUDGET")
            ranked=sorted(rows[56:],key=lambda x:(-x["dps_mean"],x["index"]))
            lead=ranked[0];runner=ranked[1];gap=lead["dps_mean"]-runner["dps_mean"];half=1.96*math.hypot(lead["dps_sem"],runner["dps_sem"])
            r.update(status="PASS",wall_seconds=time.perf_counter()-start,native_seconds=sum(w["native_seconds"] for w in r["waves"]),
                     requested=sum(w["requested"] for w in r["waves"]),reported=sum(w["reported"] for w in r["waves"]),samples=sum(w["samples"] for w in r["waves"]),
                     leader=lead,runner_up=runner,selected_pair95=[gap-half,gap+half],geometry=d._geometry_stats,
                     option_usage={k:dict(Counter(next(o["token"] for o in row["allocation"]["options"] if o["owner"]==k) for row in rows[:56])) for k in KEYS})
            save(rp,receipt)
        x=receipt["arms"]["fixed"]["leader"];y=receipt["arms"]["joint"]["leader"]
        delta=y["dps_mean"]-x["dps_mean"];half=1.96*math.hypot(x["dps_sem"],y["dps_sem"])
        receipt["comparison"]={"delta":delta,"percent":100*delta/x["dps_mean"],"nominal_selected_pair95":[delta-half,delta+half],
             "joint_leader_feasible_fixed":domains["fixed"].feasible(vector(y["target"])),"selected_pair_not_global_proof":True}
        need(receipt["launches"]==8 and receipt["new_launches"]==6 and receipt["revalidated_launches"]==2,"TOTAL_LAUNCHES")
        receipt["status"]="PASS_SCOPED_MATCHED_BUDGET";save(rp,receipt);print("LAB185_RESULT",receipt["comparison"],flush=True)
    except Exception as e:
        receipt.update(status="FAIL_OR_BLOCKED",problem=str(e));save(rp,receipt);raise
if __name__=="__main__":main()
