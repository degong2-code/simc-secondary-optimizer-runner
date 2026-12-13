"""Shared descriptive exact-build grouping. No source acquisition or DPS."""
import collections,hashlib,json
from ssfindout_talent_conversion import project,need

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

def analyze(builds,index,*,held=None,converted=None,max_candidates=3,spec_id=63):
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
        projection=project(sig,index,spec_id=spec_id)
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
