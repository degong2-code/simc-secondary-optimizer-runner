"""One-shot historical public QA: v290 vs scoped precision deferral.
Not a product executor, current-season readiness test, or new policy default.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from unittest import mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runner"))
import v290_multiscale_adaptive_policy as base
import v063_numeric_injection as numeric
import v193_simc_local_updater as updater

REV="04e8e41dba7876cf9853224bf74fb7f7c60a8cab"
BUILD="12.1.7.71319"
BINARY="de70a4235304e338350e8278a089570c98f151904fa8d7c83294fc3f702cf18d"
PROFILE="3b436a17bf65e50e828343b79508fddec5e8f8766adb0382c3c3ca42835c2e7f"
JSON2="38af5f088d5acda6dff981e413bb19ee8f2eea8116160940fe86cf45672b3f52"
POLICY="878f1f8b87c25e3ce5183e11d2f33a0a7fe9ca7cf85671b9462bb06dec3e816d"
STATS=tuple(base.STATS)
B=2965
# Explicit experimental feasible box, NOT measured installed gear L/E/G.
F=(0,0,0,165)
R=(0,143,0,0)
LO=(0,0,0,165)
HI=(1779,1779,1779,1779)
CALLS=64
COST=5696
SCOUT=56
CONFIRM=320
HOLDOUT=640
# Round 8: same retained public QA, only the enemy count changes.
TARGETS=3
Z=base.Z95

def need(ok,code):
    if not ok:raise ValueError(code)
def sha(data):return hashlib.sha256(data).hexdigest()
def vec(row):return tuple(row["target"][s] for s in STATS)
def dictionary(v):return dict(zip(STATS,v))
def assign(text,key,value):
    lines=text.splitlines()
    need(sum(x.startswith(key+"=") for x in lines)==1,"ASSIGNMENT_DRIFT:"+key)
    return "\n".join(key+"="+str(value) if x.startswith(key+"=") else x for x in lines)+"\n"
def stable(text):
    exclude={"iterations","seed","json2",*("gear_"+s for s in STATS)}
    return "\n".join(x for x in text.splitlines() if x.partition("=")[0] not in exclude)
def seed_for(v,n,rep):
    # Shared exact observations within this single campaign only; distinct
    # candidates and independent holdout repetitions have distinct identities.
    return 1+int(sha(repr(("quality-first-p0e-v2-targets3",v,n,rep)).encode())[:8],16)%2147483646
def choose(rows,bank,spent,mode):
    opts=dict(total=B,lower=LO,upper=HI,native_calls_used=len(rows),
              max_native_calls=CALLS,scout_iterations=SCOUT,
              confirmation_iterations=CONFIRM,max_iterations=CONFIRM)
    request=base.next_plan(rows,**opts).get("next_request")
    left=COST-spent
    if len(rows)>=CALLS:return None,bank,"CALL_BUDGET"
    if mode=="base":
        return (request if request and request["iterations"]<=left else None),bank,"BASE"
    by,identities=base._best_by_vector(rows,B,LO,HI)
    confirmed=[r for r in by.values() if r["iterations"]>=CONFIRM]
    available=[(v,r) for v,r in by.items() if r["iterations"]<CONFIRM and (v,CONFIRM) not in identities]
    ref=max(confirmed,key=lambda r:r["dps_mean"],default=None)
    competitive=lambda r: ref is None or ref["dps_mean"]-r["dps_mean"]<=Z*math.hypot(ref["dps_sem"],r["dps_sem"])
    # Bank no more than one slot. If the pool exhausts or final calls are
    # reached, repay on a valid unconfirmed candidate, not a duplicate.
    repay=(bank and available and left>=CONFIRM and
           (request is None or (request["phase"]=="scout" and len(rows)>=60)))
    if repay:
        v,_=max(available,key=lambda x:(x[1]["dps_mean"],x[0]))
        return {"phase":"precision","target":dictionary(v),"iterations":CONFIRM},0,"REPAY"
    if (not bank and ref is not None and available and len(rows)<60 and
        request and request["phase"]=="precision" and
        not any(competitive(r) for _,r in available)):
        # Actual v290 scout generator, suppress just this precision decision.
        with mock.patch.object(base,"_precision_action",return_value=None):
            scout=base.next_plan(rows,**opts).get("next_request")
        # Retain enough resource to repay. If no scout, keep original action.
        if scout and scout["phase"]=="scout" and left>=SCOUT+CONFIRM:
            return scout,1,"DEFER"
    return (request if request and request["iterations"]<=left else None),bank,"NORMAL"

def prefix(rows,budget):
    take=[];spent=0
    for row in rows:
        if spent+row["iterations"]>budget:break
        spent+=row["iterations"];take.append(row)
    return take,spent
def selected(rows):
    by,_=base._best_by_vector(rows,B,LO,HI)
    need(bool(by),"EMPTY_OBSERVATIONS")
    return max(by.values(),key=lambda r:(r["dps_mean"],vec(r)))
def selfcheck():
    need(STATS==("crit_rating","haste_rating","mastery_rating","versatility_rating"),"STATS")
    need(sha(Path(base.__file__).read_bytes())==POLICY,"POLICY_SHA")
    for mode in ("base","defer"):
        rows=[];spent=0;bank=0
        while True:
            request,bank,action=choose(rows,bank,spent,mode)
            if request is None:break
            v=vec(request);n=request["iterations"]
            need(sum(v)==B and all(a<=x<=b for a,x,b in zip(LO,v,HI)),"SELFTEST_BOUNDS")
            need((v,n) not in {(vec(r),r["iterations"]) for r in rows},"SELFTEST_DUP")
            rows.append({**request,"dps_mean":210000-sum((a-b)**2 for a,b in zip(v,(700,700,700,865)))/100,
                         "dps_sem":1000 if n==SCOUT else 400})
            spent+=n
        need(len(rows)<=CALLS and spent<=COST,"SELFTEST_BUDGET")
        print("SELFTEST",mode,len(rows),spent,bank,flush=True)

def run(cli,prior,out):
    selfcheck()
    cli=cli.resolve();prior=prior.resolve();out=out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    receipt=json.loads((prior/"factors/receipt.json").read_text("utf8"))
    identity=json.loads((cli.parent/"identity.json").read_text("utf8"))
    need(identity["binary_sha256"]==receipt["binary_sha256"]==BINARY and
         identity["source_revision"]==receipt["source_revision"]==REV and
         identity["game_build"]==receipt["game_build"]==BUILD,"RETAINED_IDENTITY")
    need(updater.sha256(cli)==BINARY,"RETAINED_BINARY_SHA")
    raw=(prior/"factors/04_vary20/input.simc").read_bytes()
    native=(prior/"factors/04_vary20/result.json").read_bytes()
    old=receipt["cases"]["04_vary20"]
    need(sha(raw)==old["input_sha256"]==PROFILE and sha(native)==old["json2_sha256"]==JSON2,"RETAINED_CASE_SHA")
    need(receipt["policy_test_T"]==B and receipt["F_test_vector"]==dictionary(F) and
         receipt["external_trinkets"]["known_vector"]==dictionary(R),"RETAINED_RATING_SCOPE")
    original_profile=raw.decode("utf8")
    need("desired_targets=1" in original_profile.splitlines(),"REFERENCE_TARGET_DRIFT")
    profile=assign(original_profile,"desired_targets",TARGETS)
    need(assign(profile,"desired_targets",1) == assign(original_profile,"desired_targets",1),"TARGET_ONLY_CHANGE")
    template=stable(profile)
    updater.probe_cli(cli,expected_build=BUILD)
    data={"schema":"p2_quality_first_deferral_historical_v2","status":"STARTED",
          "source_revision":REV,"game_build":BUILD,"binary_sha256":BINARY,
          "reference_input_sha256":PROFILE,"reference_json2_sha256":JSON2,"policy_sha256":POLICY,
          "scope":"PUBLIC_HISTORICAL_QA_NOT_CURRENT_LIVE_OR_USER_PC",
          "B":B,"lower":LO,"upper":HI,"F":F,"R":R,
          "desired_targets":TARGETS,"campaign":"round8_fire_3target",
          "campaign_seed_namespace":"quality-first-p0e-v2-targets3",
          "derived_profile_sha256":sha(profile.encode("utf8")),
          "limits":{"calls_per_arm":CALLS,"iterations_per_arm":COST,"holdout_max_calls":4},
          "physical_native_attempts":0,"search_cache_hits":0,"arms":{},"native_records":[],
          "global_optimum_proven":False}
    memo={};seeds={}
    def save():
        tmp=out/"receipt.tmp"
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        tmp.replace(out/"receipt.json")
    def measure(v,n,rep):
        key=(v,n,rep)
        if key in memo:
            data["search_cache_hits"]+=1
            return memo[key]
        need(sum(v)==B and all(a<=x<=b for a,x,b in zip(LO,v,HI)),"CANDIDATE_SCOPE")
        need(data["physical_native_attempts"]<132,"PHYSICAL_CALL_LIMIT")
        seed=seed_for(v,n,rep)
        need(seed not in seeds or seeds[seed]==key,"SEED_COLLISION")
        seeds[seed]=key
        d=out/("case-%03d"%data["physical_native_attempts"])
        d.mkdir()
        overrides=tuple(x-f+r for x,f,r in zip(v,F,R))
        text=profile
        for s,x in zip(STATS,overrides):text=assign(text,"gear_"+s,x)
        text=assign(text,"iterations",n);text=assign(text,"seed",seed)
        text=assign(text,"json2",str(d/"result.json").replace("\\","/"))
        need(stable(text)==template,"PROFILE_NON_CHMV_DRIFT")
        inp=text.encode("utf8");(d/"input.simc").write_bytes(inp)
        data["physical_native_attempts"]+=1;data["last_attempt"]=d.name;save()
        started=time.perf_counter()
        with (d/"simc.log").open("wb") as log:
            p=subprocess.run([str(cli),str(d/"input.simc")],cwd=cli.parent,
                             stdout=log,stderr=subprocess.STDOUT,timeout=120)
        wall=time.perf_counter()-started
        need(p.returncode==0,"NATIVE_EXIT:"+str(p.returncode))
        raw=(d/"result.json").read_bytes();report=json.loads(raw)
        options=report["sim"]["options"]
        need(options["seed"]==seed and options["threads"]==2 and
             options["target_error"]==0 and options["max_time"]==300 and
             options["vary_combat_length"]==.2,"NATIVE_OPTIONS_DRIFT")
        # JSON2 exposure differs by SimC reporting settings; validate if present.
        reported_targets=options.get("desired_targets")
        if reported_targets is not None:
            need(reported_targets==TARGETS,"NATIVE_TARGET_COUNT_DRIFT")
        validated=numeric.validate_static_native(report,{
            "raw_gear_override":dictionary(overrides),"flask_component_in_T":dictionary(F),
            "expected_static_rating":dictionary(tuple(x+r for x,r in zip(v,R)))},REV)
        need(validated["dps_samples"]==n-1,"NATIVE_SAMPLE_DRIFT")
        observed=validated["actual_buffed_stats_rating"]
        row={"target":dictionary(v),"iterations":n,"replicate":rep,
             "dps_mean":validated["dps_mean"],"dps_sem":validated["dps_sem"],
             "samples":validated["dps_samples"],"seed":seed,"case":d.name,
             "reported_desired_targets":reported_targets,
             "input_sha256":sha(inp),"json2_sha256":sha(raw),"actual_buffed_rating":observed,
             "process_wall_seconds":wall,
             "simc_internal_seconds":report["sim"]["statistics"]["elapsed_time_seconds"]}
        memo[key]=row;data["native_records"].append(row);save()
        print("NATIVE",d.name,n,round(row["dps_mean"],2),flush=True)
        return row
    try:
        for mode in ("base","defer"):
            rows=[];spent=0;bank=0
            data["arms"][mode]={"rows":rows,"status":"STARTED"}
            while True:
                request,next_bank,action=choose(rows,bank,spent,mode)
                if request is None:break
                n=request["iterations"];v=vec(request)
                need((v,n) not in {(vec(r),r["iterations"]) for r in rows},"ARM_DUPLICATE")
                need(len(rows)<CALLS and spent+n<=COST,"ARM_BUDGET")
                hit=(v,n,0) in memo
                observed=measure(v,n,0)
                rows.append({**observed,"phase":request["phase"],"action":action,
                             "reused_same_campaign":hit,"bank_after":next_bank})
                spent+=n;bank=next_bank;save()
            data["arms"][mode].update(status="COMPLETE",logical_calls=len(rows),
                requested_iterations=spent,unrepaid_precision=bank,
                full_selected=selected(rows),unique=len({vec(r) for r in rows}))
            save()
        budget=min(a["requested_iterations"] for a in data["arms"].values())
        finalists={}
        for mode,a in data["arms"].items():
            rows,spent=prefix(a["rows"],budget)
            a.update(common_ceiling=budget,common_prefix_cost=spent,
                     common_prefix_calls=len(rows),common_selected=selected(rows))
            finalists[mode]=vec(a["common_selected"])
        # Freeze both selections before observing any independent result.
        data["prefrozen_finalists"]={k:dictionary(v) for k,v in finalists.items()};save()
        holdouts={}
        for v in dict.fromkeys(finalists.values()):
            reps=[measure(v,HOLDOUT,i) for i in (1,2)]
            holdouts[v]={"target":dictionary(v),"rows":reps,
                         "mean":sum(r["dps_mean"] for r in reps)/2,
                         "sem":math.hypot(*(r["dps_sem"] for r in reps))/2}
        data["holdouts"]=list(holdouts.values())
        a,b=(holdouts[finalists[k]] for k in ("base","defer"))
        delta=b["mean"]-a["mean"]
        same=finalists["base"]==finalists["defer"]
        half=0 if same else Z*math.hypot(a["sem"],b["sem"])
        data["comparison"]={"same_finalist":same,"defer_minus_base":delta,
             "nominal_independent_95_halfwidth":half,
             "direction_supported":not same and abs(delta)>half,
             "common_iterations_ceiling":budget,
             "identical_prefix_cost":data["arms"]["base"]["common_prefix_cost"]==data["arms"]["defer"]["common_prefix_cost"],
             "single_public_profile_not_universal":True}
        data["status"]="PASS_HISTORICAL_NATIVE_COMPARISON";save()
        print("QUALITY_FIRST_RESULT",json.dumps({k:v for k,v in data.items() if k in ("status","physical_native_attempts","search_cache_hits","comparison","prefrozen_finalists","desired_targets","holdouts")}),flush=True)
        print("QUALITY_FIRST_SUMMARY",json.dumps({
            "arms":{k:{**{x:v for x,v in a.items() if x!="rows"},
                "precision_slots":[i+1 for i,r in enumerate(a["rows"]) if r["phase"]=="precision"],
                "defer_slots":[i+1 for i,r in enumerate(a["rows"]) if r["action"]=="DEFER"],
                "repay_slots":[i+1 for i,r in enumerate(a["rows"]) if r["action"]=="REPAY"]}
                for k,a in data["arms"].items()},
            "physical_iterations":sum(r["iterations"] for r in data["native_records"]),
            "physical_samples":sum(r["samples"] for r in data["native_records"]),
            "native_seconds":sum(r["simc_internal_seconds"] for r in data["native_records"]),
            "process_seconds":sum(r["process_wall_seconds"] for r in data["native_records"]),
            "reported_targets_values":list(dict.fromkeys(r["reported_desired_targets"] for r in data["native_records"]))
        }),flush=True)
    except Exception as exc:
        data["status"]="BLOCKED";data["reason"]=str(exc)[:1000];save();raise

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--selfcheck",action="store_true")
    p.add_argument("--cli",type=Path);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.selfcheck:selfcheck()
    else:run(a.cli,a.prior,a.out)
