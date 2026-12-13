"""Addon B observed-build grouping and two transparent candidate proposals.
Research only: no DPS equivalence, automatic admission, WCL call, or fixed distance
threshold. All full observed builds survive; group membership is descriptive.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import pathlib
import urllib.request

from addon_b_talent_conversion_once import (
    PIN, BUILD, TRAIT_BLOB, TRAIT_BYTES, URL, SAMPLE_SHA, CLI_SHA,
    source_metadata, project, need, write_json, file_sha,
)

# One specific previously observed incomplete sample; never a universal point cap.
HELD={"d25e460233448479294f2d441b1865cb09746dd1f32da8df242370b232bb91b7":
      "OBSERVED_81_RANK_CAUSE_UNRESOLVED"}
CONVERSION_RECEIPT="caf2167414646207794eef1f968f37eb13adbe96470b1b9bf2f0491200753935"
AXES={"class":(1,), "spec":(2,), "hero":(3,4), "joint":(2,3,4)}

def signature(pairs):
    return tuple(sorted((e,r) for e,r in pairs if r>0))

def sig_sha(sig):
    return hashlib.sha256(json.dumps(sig,separators=(",",":")).encode()).hexdigest()

def delta(a,b):
    x,y=dict(a),dict(b)
    return [(e,x.get(e,0),y.get(e,0)) for e in sorted(x.keys()|y.keys())
            if x.get(e,0)!=y.get(e,0)]

def distance(a,b):
    return sum(abs(r-s) for _,r,s in delta(a,b))

def report_groups(rows,axis):
    groups=collections.defaultdict(list)
    for r in rows:
        groups[r["signatures"][axis]].append(r)
    out=[]
    for key,members in groups.items():
        eligible=[r for r in members if not r["hold"]]
        costs={r["id"]:sum(s["count"]*distance(r["signatures"]["class"],s["signatures"]["class"])
                            for s in eligible) for r in eligible}
        # For exact spec+hero groups, mode first; tie by class medoid cost,
        # then canonical signature hash. For other axes these are descriptive,
        # not a claim that omitted trees are irrelevant.
        mode=min(eligible,key=lambda r:(-r["count"],costs[r["id"]],r["id"])) if eligible else None
        medoid=min(eligible,key=lambda r:(costs[r["id"]],-r["count"],r["id"])) if eligible else None
        out.append(dict(signature=key,signature_sha256=sig_sha(key),
            observations=sum(r["count"] for r in members),
            eligible_observations=sum(r["count"] for r in eligible),
            full_builds=len(members),members=[r["id"] for r in sorted(members,key=lambda r:r["id"])],
            representative=mode["id"] if mode else None,
            class_medoid=medoid["id"] if medoid else None,
            class_distance_costs=costs))
    return sorted(out,key=lambda g:(-g["eligible_observations"],g["signature_sha256"]))

def analyze(builds,index,*,held=None,converted=None,max_candidates=3):
    need(type(max_candidates) is int and 1<=max_candidates<=3,"PROPOSAL_SIZE")
    held=held or {};converted=converted or {}
    rows=[];seen=set()
    for n,b in enumerate(builds,1):
        pairs=b["talent_pairs"];count=b["count"]
        need(type(count) is int and count>0,"BAD_COUNT")
        need(all(type(e) is int and type(r) is int and r>=0 for e,r in pairs),"BAD_PAIR")
        need(len({e for e,r in pairs})==len(pairs),"DUPLICATE_ENTRY")
        sig=signature(pairs);sid=sig_sha(sig)
        # Existing positive rank and class/spec/hero/choice transport checks.
        # Canonical zero normalization is descriptive only; keep raw inputs.
        projection=project(sig,index)
        need(sid not in seen,"CANONICAL_DUPLICATE_BUILD")
        seen.add(sid)
        row=dict(id=sid,row=n,count=count,hold=held.get(sid),raw_pairs=pairs,
                 canonical_pairs=sig,selected_hero=projection["hero"],
                 signatures={a:tuple((e,r) for e,r in sig if index[e]["tree"] in trees)
                             for a,trees in AXES.items()},
                 rank_sums={str(tree):sum(r for e,r in sig if index[e]["tree"]==tree)
                            for tree in (1,2,3,4)},
                 conversion=converted.get(sid))
        rows.append(row)
    need(bool(rows),"EMPTY_SAMPLE")
    need(set(held)<=seen,"HELD_BUILD_NOT_IN_SAMPLE")
    by_id={r["id"]:r for r in rows}
    groups={a:report_groups(rows,a) for a in AXES}
    for a,gs in groups.items():
        need(sum(g["observations"] for g in gs)==sum(r["count"] for r in rows),"GROUP_COUNT_MISMATCH")
        need(sum(g["full_builds"] for g in gs)==len(rows),"GROUP_MEMBER_LOSS")
    joint=groups["joint"]
    joint_for={sid:g for g in joint for sid in g["members"]}
    spec_for={sid:g for g in groups["spec"] for sid in g["members"]}
    hero_for={sid:g for g in groups["hero"] for sid in g["members"]}
    # Two different questions, never a disguised universal DPS score:
    # 1. highest support exact joint spec+hero groups;
    # 2. highest support distinct spec signatures, best observed joint group
    #    inside each. The latter keeps specialization reallocations visible
    #    rather than spending all slots on hero choices.
    top_joint=[g["representative"] for g in joint if g["representative"]][:max_candidates]
    top_spec=[]
    for g in groups["spec"]:
        ids=set(g["members"])
        best=next((j for j in joint if j["representative"] in ids),None)
        if best: top_spec.append(best["representative"])
        if len(top_spec)==max_candidates: break
    anchor=top_joint[0] if top_joint else None
    def describe(sid):
        r=by_id[sid];j=joint_for[sid];s=spec_for[sid];h=hero_for[sid]
        changes={}
        if anchor:
            for a in ("class","spec","hero"):
                d=delta(by_id[anchor]["signatures"][a],r["signatures"][a])
                changes[a]=dict(l1=sum(abs(x-y) for _,x,y in d),
                    entries=[dict(entry=e,node=index[e]["node"],before=x,after=y,
                                  node_type=index[e]["type"]) for e,x,y in d])
        return dict(id=sid,row=r["row"],count=r["count"],hold=r["hold"],hero=r["selected_hero"],
                    joint_support=j["observations"],spec_support=s["observations"],
                    hero_signature_support=h["observations"],class_medoid_id=j["class_medoid"],
                    differences_from_anchor=changes,conversion=r["conversion"])
    def proposal(ids):
        return dict(candidates=[describe(sid) for sid in ids],
                    exact_full_observations=sum(by_id[sid]["count"] for sid in ids),
                    distinct_joint_group_observations=sum(g["observations"] for g in joint
                        if set(g["members"])&set(ids)),
                    distinct_spec_group_observations=sum(g["observations"] for g in groups["spec"]
                        if set(g["members"])&set(ids)),
                    conversion_reuse=sum(by_id[sid]["conversion"] is not None for sid in ids))
    hero_alternatives=[]
    if anchor:
        for hero in sorted({r["selected_hero"] for r in rows if not r["hold"]}-{by_id[anchor]["selected_hero"]}):
            j=next(g for g in joint if g["representative"] and by_id[g["representative"]]["selected_hero"]==hero)
            hero_alternatives.append(describe(j["representative"]))
    return dict(observations=sum(r["count"] for r in rows),full_builds=len(rows),
                held_observations=sum(r["count"] for r in rows if r["hold"]),
                groups=groups,full_rows=rows,anchor=anchor,
                joint_frequency_proposal=proposal(top_joint),
                distinct_specialization_proposal=proposal(top_spec),
                hero_alternatives=hero_alternatives,
                group_support_is_not_dps_equivalence=True,
                final_selection_performed=False,automatic_admission=False,
                population_usage_estimated=False)

def read_conversion(root,builds):
    need(file_sha(root/"receipt.json")==CONVERSION_RECEIPT,"CONVERSION_RECEIPT_SHA")
    doc=json.loads((root/"receipt.json").read_bytes())
    need(doc["status"]=="PASS_EXACT_SAMPLE_PROFILE_INIT_ROUNDTRIP" and doc["source_sha"]==PIN
         and doc["game_build"]==BUILD and doc["binary_sha256"]==CLI_SHA
         and doc["sample_json_sha256"]==SAMPLE_SHA and doc["trait_git_blob"]==TRAIT_BLOB,"CONVERSION_IDENTITY")
    out={}
    for c in doc["cases"]:
        pairs=builds[c["row"]-1]["talent_pairs"];sid=sig_sha(signature(pairs))
        need(c["status"]=="PASS" and c["pairs_sha256"]==sid,"CONVERSION_PAIR_BINDING")
        for phase in ("manual","replay"):
            proof=c[phase];directory=root/f"row{c['row']}"/phase
            need(signature(proof["effective_pairs"])==signature(pairs)
                 and proof["talents"]==c["talents"],"CONVERSION_PROOF_BINDING")
            for name,key in (("input.simc","input_sha256"),("generated.simc","generated_sha256"),
                             ("stdout.log","stdout_sha256"),("stderr.log","stderr_sha256")):
                need(file_sha(directory/name)==proof[key],"CONVERSION_RAW_SHA")
        need(c["replay"]["native_hash_regenerated"] is True,"CONVERSION_REGEN_PROOF")
        out[sid]=dict(talents=c["talents"],source_sha=PIN,game_build=BUILD,binary_sha256=CLI_SHA,
                      exact_build_sha256=sid,receipt_sha256=CONVERSION_RECEIPT)
    return out

def main():
    ap=argparse.ArgumentParser()
    for name in ("sample","conversion","out"): ap.add_argument("--"+name,type=pathlib.Path,required=True)
    a=ap.parse_args()
    raw=a.sample.read_bytes();need(hashlib.sha256(raw).hexdigest()==SAMPLE_SHA,"SAMPLE_SHA")
    original=json.loads(raw);builds=original["talent_sample"]["exact_raw_builds"]
    need(len(builds)==49 and sum(b["count"] for b in builds)==72,"SAMPLE_COUNTS")
    converted=read_conversion(a.conversion,builds)
    req=urllib.request.Request(URL,headers={"User-Agent":"SSfindout-AddonB-GroupingQA/1.0"})
    with urllib.request.urlopen(req,timeout=25) as response:
        need(response.status==200 and response.geturl()==URL,"TRAIT_ENDPOINT")
        index=source_metadata(response.read(TRAIT_BYTES+1))
    report=analyze(builds,index,held=HELD,converted=converted)
    report.update(schema="addon_b_observed_group_research_v1",scope=original["scope"],
                  source_sha=PIN,game_build=BUILD,trait_git_blob=TRAIT_BLOB,
                  sample_json_sha256=SAMPLE_SHA,conversion_receipt_sha256=CONVERSION_RECEIPT,
                  wcl_requests=0,profile_init_attempts=0,native_dps_calls=0,
                  production_changed=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);write_json(a.out,report)
    print("ADDON_B_GROUP_RESEARCH",json.dumps(dict(
        observations=report["observations"],builds=report["full_builds"],held=report["held_observations"],
        groups={k:[g["observations"] for g in v] for k,v in report["groups"].items()},
        joint=report["joint_frequency_proposal"],spec=report["distinct_specialization_proposal"],
        hero_alternatives=report["hero_alternatives"],native_dps_calls=0),sort_keys=True),flush=True)

if __name__=="__main__": main()
