"""Lab189 E2 source-only proposal bridge; no new executor or admission.

Reuse v090/v091/v092 for original profile binding, numeric injection,
fixed O, external R and candidate identity. Only after that exact proposal,
substitute the source-owned F/P witness. No fabricated static gear records.
"""
import copy
import math
import re

import v046_static_item_cache as cache
import v063_numeric_injection as numeric
import v065_v015_scheduler_adapter as bounds
import v091_weapon_oil_external_adapter as oil
import v093_inclusive_adaptive_scheduler_bridge as adaptive
import joint_static_domain as geometry

SCHEMA="joint_static_candidate_proposal_v1"
STATS=cache.STATS

def need(ok,reason):
    if not ok:raise ValueError(reason)

def vector(raw):
    need(type(raw) is dict and set(raw)==set(STATS),"JOINT_RUNTIME_VECTOR_FIELDS")
    return geometry.vec(tuple(raw[s] for s in STATS))

def _settings(profile,owners):
    out={}
    for line in profile.splitlines():
        k,sep,v=line.partition("=")
        if sep and k in owners:
            need(k not in out,"JOINT_RUNTIME_DUPLICATE_OWNER:"+k)
            out[k]=v
    need(set(out)==set(owners),"JOINT_RUNTIME_OWNER_LINES_MISSING")
    return out

def _craft_identity(token):
    _,opts=cache.parse_encoded(token)
    return {k:v for k,v in opts.items() if k!="source"}

def _validate_replacement(slot,original,replacement):
    if slot=="flask":
        need(re.fullmatch(r"[a-z0-9_]{1,90}",replacement) is not None,
             "JOINT_RUNTIME_F_TOKEN")
        return
    a=_craft_identity(original);b=_craft_identity(replacement)
    need({k:v for k,v in a.items() if k not in ("crafted_stats","bonus_id")}==
         {k:v for k,v in b.items() if k not in ("crafted_stats","bonus_id")},
         "JOINT_RUNTIME_NONSTAT_CRAFT_DRIFT:"+slot)
    left=a.get("bonus_id","").split("/");right=b.get("bonus_id","").split("/")
    need(len(left)==len(right) and sum(x!=y for x,y in zip(left,right))<=1,
         "JOINT_RUNTIME_CRAFT_BONUS_DRIFT:"+slot)
    need(len(b.get("crafted_stats","").split("/"))==2,"JOINT_RUNTIME_CRAFT_STATS")

def bind_for_proposals(context,prepared_joint,*,verified_original_scenario=None):
    """Bind existing v091/adaptive context once; not a runnable seal."""
    need(context.get("schema")==adaptive.SCHEMA and
         context.get("status")=="READY_TO_SELECT_B_SCOUT_WITH_FINAL_T_NATIVE" and
         "joint_proposal" not in context,"JOINT_RUNTIME_BASE_CONTEXT")
    b=context["identity"];bundle=context["bundle"];p=bundle["prepared"]
    need(adaptive.identity(bundle,b["binary_sha256"],b["revision"],
         b["scout_iterations"],b["confirm_iterations"])==b,"JOINT_RUNTIME_CONTEXT_DRIFT")
    need(prepared_joint.get("status")=="JOINT_SELECTED_DOMAIN_PREPARED_NOT_ADMITTED" and
         prepared_joint.get("runtime_native_authorized") is False and
         type(prepared_joint.get("source_owned_compatibility")) is dict,
         "JOINT_RUNTIME_SOURCE_OWNED_PREPARATION_REQUIRED")
    d=prepared_joint["domain"];s=prepared_joint["selected_source_binding"]
    scenario_digest=b["scenario_digest"]
    if verified_original_scenario is not None:
        # v096 has authenticated the original v436 scenario and the
        # cap-only longrun fork. Independently check the exact typed delta.
        import v061_scenario_contract as scenario
        original=scenario.normalize(verified_original_scenario)
        need(original["scenario_digest"]==s["scenario_digest"],
             "JOINT_RUNTIME_ORIGINAL_SCENARIO_DRIFT")
        expected=copy.deepcopy(original["scenario"])
        actual=p["scenario"]["scenario"]
        expected["runtime"]["max_native_calls"]=actual["runtime"]["max_native_calls"]
        need(expected==actual,"JOINT_RUNTIME_ONLY_CAP_MAY_CHANGE")
        scenario_digest=original["scenario_digest"]
    need(isinstance(d,geometry.Domain) and
         cache.digest(prepared_joint["source_profile"].encode("utf8"))==
            s["source_profile_sha256"]==b["source_profile_sha256"] and
         prepared_joint["source_profile"]==bundle["oil"]["profile"] and
         s["scenario_digest"]==scenario_digest and
         d.total==s["base_B"]==b["base_B"] and
         d.total_T==s["final_T"]==b["approved_final_T"] and
         d.oil==vector(s["fixed_O"])==vector(b["oil_vector"]) and
         s["J"]==p["scenario"]["budget"]["J"] and s["F"]==p["scenario"]["budget"]["F"] and
         s["fixed_L"]==p["static_budget"]["locked_L_when_all_specials_observed"],
         "JOINT_RUNTIME_SELECTED_SOURCE_OR_BUDGET_DRIFT")
    env=b.get("admitted_season_environment_identity")
    if env is not None:
        need(env["environment_manifest_sha256"]==s["installed_v212_manifest_sha256"],
             "JOINT_RUNTIME_INSTALLED_ENVIRONMENT_DRIFT")
    for name in ("v634_signed_installed_E","v531_verified_positive_E","v202_verified_enchant"):
        if name in b:need(b[name]["fixed_E"]==s["fixed_E"],"JOINT_RUNTIME_E_DRIFT")
    need(d.fixed==geometry.plus(vector(s["fixed_L"]),vector(s["fixed_E"]),
         *prepared_joint["fixed_crafts"].values()),"JOINT_RUNTIME_FIXED_OWNER_DRIFT")
    total,_,upper=bounds.bounds(p["scenario"],p["static_budget"])
    cfg=p["scenario"]["scenario"]["constraints"]
    lower=tuple(max(cfg["minimum_rating"][k],math.ceil(cfg["min_fraction"][k]*total-1e-9))
                for k in STATS)
    d.validate_geometry(total,lower,upper)
    owners=[prepared_joint["flask"],*prepared_joint["crafted"]]
    selected={q["owner"]:q["selected_token"] for q in owners}
    need(len(selected)==len(owners) and _settings(bundle["oil"]["profile"],selected)==selected,
         "JOINT_RUNTIME_SELECTED_OWNER_DRIFT")
    options={q["owner"]:{x.token:x for x in q["options"]} for q in owners}
    need(any(x.token==selected["flask"] and x.rating==vector(s["selected_F"])
             for x in prepared_joint["flask"]["options"]),"JOINT_RUNTIME_SELECTED_F_DRIFT")
    for owner,rows in options.items():
        for token in rows:_validate_replacement(owner,selected[owner],token)
    allowed={tuple(sorted(row.items())) for row in prepared_joint["source_owned_compatibility"]["allowed_tokens"]}
    for choice,_,_ in d._choices:
        need(tuple(sorted((x.owner,x.token) for x in choice)) in allowed and
             all(x.owner in options and options[x.owner].get(x.token)==x for x in choice),
             "JOINT_RUNTIME_DOMAIN_OPTION_DRIFT")
    identity={"schema":SCHEMA,"domain_sha256":d.identity,
              "selected_source_sha256":s["final_source_identity_sha256"],
              "base_context_sha256":cache.digest(b),"selected_tokens":selected,
              "selected_F":dict(s["selected_F"]),
              "intent":copy.deepcopy(prepared_joint.get("intent")),
              "source_owned_compatibility":copy.deepcopy(prepared_joint["source_owned_compatibility"])}
    return {**context,"joint_proposal":{"identity":identity,
               "identity_sha256":cache.digest(identity),"domain":d,
               "runtime_native_authorized":False}}

def checked_domain(context):
    j=context["joint_proposal"];identity=j["identity"];d=j["domain"]
    need(j["runtime_native_authorized"] is False and isinstance(d,geometry.Domain) and
         identity["domain_sha256"]==d.identity and
         identity["base_context_sha256"]==cache.digest(context["identity"]) and
         cache.digest(identity)==j["identity_sha256"],"JOINT_RUNTIME_PROPOSAL_IDENTITY_DRIFT")
    return d

def checked_execution_domain(context):
    """Internal F mode only. No silent anchor-only fallback for auto owners."""
    d=checked_domain(context)
    identity=context["joint_proposal"]["identity"]
    comp=identity["source_owned_compatibility"]
    intent=identity["intent"]
    need(type(intent) is dict and set(intent)=={"flask","crafted"} and
         comp["auto_flask_scope_resolved"] is True,
         "JOINT_GROUP_AUTO_SCOPE_PENDING")
    for owner,mode in {"flask":intent["flask"],**intent["crafted"]}.items():
        # Source-proven alternatives can legitimately collapse to one
        # feasible choice under a user's bounds. Do not conflate those.
        tokens={row[owner] for row in comp["allowed_tokens"]}
        need((mode=="locked" and tokens=={identity["selected_tokens"][owner]}) or
             (mode=="auto" and len(tokens)>1),"JOINT_GROUP_OWNER_SCOPE_PENDING:"+owner)
    need(set(identity["selected_tokens"])=={"flask",*intent["crafted"]},
         "JOINT_GROUP_OWNER_SCOPE_DRIFT")
    return d

def rebind_iterations(context,rebound):
    """Retain exact domain and owner policy across the existing N56 rebind."""
    checked_domain(context)
    old=context["identity"];new=rebound["identity"]
    need(new==dict(old,scout_iterations=new["scout_iterations"]),
         "JOINT_RUNTIME_ITERATION_REBIND_DRIFT")
    j=context["joint_proposal"];identity=dict(j["identity"],base_context_sha256=cache.digest(new))
    return {**rebound,"joint_proposal":{**j,"identity":identity,"identity_sha256":cache.digest(identity)}}

def request(context,base_target,path,*,phase):
    d=checked_domain(context);b=context["identity"];j=context["joint_proposal"]
    need(phase in ("seed","scout","confirm"),"JOINT_RUNTIME_PHASE")
    iterations=b["confirm_iterations"] if phase=="confirm" else b["scout_iterations"]
    witness=copy.deepcopy(d.allocate(vector(base_target)))
    # JSON-stable, same target -> same witness at either iteration level.
    for k in ("base","final","flask","residual"):witness[k]=list(witness[k])
    for row in witness["options"]:row["rating"]=list(row["rating"])
    f=dict(zip(STATS,witness["flask"]))
    selected=j["identity"]["selected_tokens"]
    replacements={q["owner"]:q["token"] for q in witness["options"]}
    need(set(replacements)==set(selected),"JOINT_RUNTIME_WITNESS_OWNER_DRIFT")
    # v090 enforces original L and user caps, not selected F. v091/v092
    # calculate c_final - F + known R. Never subtract P/E/residual again.
    req=oil.propose(context["bundle"],base_target,f,b["binary_sha256"],
                    b["revision"],iterations,path)
    need(req["v092_final_T"]==d.total_T and vector(req["target"])==tuple(witness["final"]) and
         req["v092_fixed_O"]==b["oil_vector"] and
         req.get("external_trinkets")==b.get("external_trinkets") and
         req["scenario_digest"]==b["scenario_digest"] and
         _settings(req["input"],selected)==selected,"JOINT_RUNTIME_ORIGINAL_REQUEST_DRIFT")
    for owner,token in replacements.items():_validate_replacement(owner,selected[owner],token)
    lines=[]
    for line in req["input"].splitlines():
        k,sep,v=line.partition("=")
        lines.append(k+"="+replacements[k] if sep and k in replacements else line)
    content="\n".join(lines)+"\n"
    parts=numeric.input_parts(content)
    need(parts["gear_override"]==req["raw_gear_override"] and
         _settings(content,replacements)==replacements,"JOINT_RUNTIME_RENDER_DRIFT")
    stable=numeric.input_parts(req["input"])["stable_lines"]
    restored="\n".join(k+"="+selected[k] if sep and k in selected else line
            for line in parts["stable_lines"].splitlines() for k,sep,v in [line.partition("=")])+"\n"
    need(restored==stable,"JOINT_RUNTIME_UNRELATED_PROFILE_DRIFT")
    old=req["case_key"]
    req.update(input=content,input_sha256=cache.digest(content.encode("utf8")),
        profile_stable_sha256=parts["stable_sha256"],
        case_key=cache.digest({"schema":SCHEMA,"base_request_key":old,
             "joint_context_sha256":j["identity_sha256"],
             "allocation_sha256":witness["allocation_sha256"],
             "actual_stable_profile_sha256":parts["stable_sha256"]}),
        joint_allocation=witness,joint_context_sha256=j["identity_sha256"],
        joint_original_request_key=old,
        v093_phase=phase,v093_session_digest=j["identity_sha256"])
    return req

def accept_options(req,native):
    """Check actual reported input identity in addition to v064/v091."""
    w=req["joint_allocation"]
    need(geometry.digest({k:v for k,v in w.items() if k!="allocation_sha256"})==
         w["allocation_sha256"],"JOINT_RUNTIME_WITNESS_DIGEST")
    players=(native.get("sim") or {}).get("players") or []
    need(len(players)==1,"JOINT_RUNTIME_NATIVE_PLAYER")
    p=players[0];observed={}
    for row in w["options"]:
        owner=row["owner"];token=row["token"]
        if owner=="flask":
            need(p.get("flask")==token,"JOINT_NATIVE_FLASK_DRIFT")
            observed[owner]=token
        else:
            item=(p.get("gear") or {}).get(owner) or {}
            encoded=item.get("encoded_item")
            need(type(encoded) is str and
                 _craft_identity(encoded)==_craft_identity(token) and
                 item.get("ilevel")==int(_craft_identity(token)["ilevel"]),
                 "JOINT_NATIVE_CRAFT_DRIFT:"+owner)
            observed[owner]=encoded
    return {"allocation_sha256":w["allocation_sha256"],"reported_options":observed}
