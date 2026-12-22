"""Internal selected-owner preparation for Lab184 joint allocation.
Selected preparation owns authenticated source and physical budget. Stat-only
craft alternatives can be composed without caller tuples; numeric F evidence
alone is not compatible-use evidence. No new cache, IO, Native or admission.
"""
import re
from decimal import Decimal, InvalidOperation
import v046_static_item_cache as cache
import joint_static_domain as geometry

STATS=cache.STATS
MODS={32:0,36:1,49:2,40:3}
SCHEMA="joint_static_selected_options_v1"
INTENT_FIELD="joint_static_intent"
SLOTS=frozenset(("head","neck","shoulders","back","chest","wrists","hands",
                 "waist","legs","feet","finger1","finger2","main_hand","off_hand"))

def need(ok,why):
    if not ok:raise ValueError(why)

def vector(value):
    need(type(value) is dict and set(value)==set(STATS),"JOINT_VECTOR_FIELDS")
    return geometry.vec(tuple(value[s] for s in STATS))

def sha(value):
    need(type(value) is str and re.fullmatch(r"[a-f0-9]{64}",value),"JOINT_EVIDENCE_SHA_REQUIRED")
    return value

def checked_intent(raw,selected_slots):
    """Internal only; absent field preserves historical execution."""
    if raw is None:return None
    need(type(raw) is dict and set(raw)=={"flask","crafted"},"JOINT_INTENT_FIELDS")
    slots=tuple(selected_slots)
    need(len(slots)<=2 and len(set(slots))==len(slots) and set(slots)<=SLOTS,"JOINT_SELECTED_SLOTS")
    need(type(raw["crafted"]) is dict and set(raw["crafted"])==set(slots),"JOINT_INTENT_OWNER_MISMATCH")
    need(all(type(x) is str and x in ("auto","locked") for x in (raw["flask"],*raw["crafted"].values())),"JOINT_INTENT_MODE")
    return {"flask":raw["flask"],"crafted":{k:raw["crafted"][k] for k in sorted(slots)}}

def _slot(line,known):
    _,opts=cache.parse_encoded(line)
    need("\n" not in line and "\r" not in line and "crafted_stats" in opts,"JOINT_CRAFT_SLOT_FORMAT")
    pair=tuple(map(int,opts["crafted_stats"].split("/")))
    need(len(pair)==2 and len(set(pair))==2 and set(pair)<=set(MODS),"JOINT_CRAFT_PAIR")
    bs=opts.get("bonus_id","")
    ids=tuple(map(int,bs.split("/"))) if bs else ()
    need(all(x>0 for x in ids) and len(set(ids))==len(ids),"JOINT_CRAFT_BONUS_IDS")
    hit=[b for b in ids if b in known]
    need(len(hit)<=1,"JOINT_CRAFT_MULTIPLE_STAT_BONUS")
    return opts,pair,hit[0] if hit else None

def _variant_key(season,slot,opts):
    return {"season":season,"item_id":int(opts["id"]),"ilevel":int(opts["ilevel"]),
            "slot":cache.normalize_slot(slot),"options":{k:v for k,v in opts.items()
                 if k not in ("id","ilevel","source")}}

def _record(checked_cache,slot,opts,*,bare_static=False):
    if bare_static:
        import v432_selected_4pc_budget_bridge as selected
        ident=selected._bare({"slot":slot,"item_id":int(opts["id"]),
             "ilevel":int(opts["ilevel"]),"options":{k:v for k,v in opts.items()
             if k not in ("id","ilevel","source")}},checked_cache["season"])
    else:
        ident=_variant_key(checked_cache["season"],slot,opts)
    row=checked_cache["variants"].get(cache.digest(ident))
    if row is None:return None
    need(row["identity"]==ident and cache.normalize_slot(row["observed_slot"])==
         cache.normalize_slot(slot),"JOINT_STATIC_RECORD_SCOPE")
    if cache.environment_G_scope(row) is not None:return None
    if row["source_kind"]!="NATIVE_JSON2_RESOLVED_VARIANT" or row.get(
            "eligible_for_gear_sum_only_in_exact_same_variant") is not True:return None
    need(row["static_digest"]==cache.digest(row["static"]),"JOINT_STATIC_RECORD_DIGEST")
    sha(row.get("metadata",{}).get("native_json_sha256"))
    return row

def _derived_equal_allocation(geometry_source,opts,known,root_vec,effective,pair):
    """Same physical item/level: two equal placeholder allocations, exact
    root observation, no unknown bonus or changed non-stat field.
    No inferred native observation or persistent cache entry.
    """
    if geometry_source is None:return None
    item=geometry_source["item"]
    need(item["item_id"]==int(opts["id"]),"JOINT_GEOMETRY_ITEM_DRIFT")
    proof=sha(geometry_source["geometry_sha256"])
    rows=item.get("stat_allocations_from_simc_source",[])
    mod=[r["modifier"] for r in rows]
    if any(x in MODS for x in mod) or mod.count(24)!=1 or mod.count(25)!=1:return None
    ph=[r for r in rows if r["modifier"] in (24,25)]
    try:factors=[Decimal(r["socket_factor"]) for r in ph]
    except (InvalidOperation,ValueError,TypeError):return None
    if (any(type(r["allocation"]) is not int or r["allocation"]<=0 for r in ph)
         or ph[0]["allocation"]!=ph[1]["allocation"]
         or not all(f.is_finite() and f>=0 for f in factors)
         or factors[0]!=factors[1]):return None
    bonus=opts.get("bonus_id","")
    if bonus and any(int(b) not in known for b in bonus.split("/")):return None
    observed=[root_vec[MODS[m]] for m in effective]
    if len(observed)!=2 or observed[0]<=0 or observed[0]!=observed[1]:return None
    if set(opts)-{"id","ilevel","source","bonus_id","crafted_stats",
                   "embellishment","gem_id","enchant","enchant_id"}:return None
    return tuple(observed[0] if m in pair else 0 for m in (32,36,49,40)),proof

def project_craft(*,slot,selected_line,source_item,checked_cache,owner_total,source_sha,mode,
                  bare_static=False,geometry_source=None):
    """Exact stat option projection. Cache already checked once by caller.
    owner_total must be a disjoint physical P, not decorated L/E/J aggregate.
    Pending alternatives retain their source relationship and proposed token.
    """
    need(slot in SLOTS and mode in ("auto","locked"),"JOINT_CRAFT_OWNER")
    sha(source_sha)
    need(type(owner_total) is int and owner_total>0,"JOINT_CRAFT_OWNER_TOTAL")
    need(source_item.get("status")=="SOURCE_RELATION_ONLY","JOINT_CRAFT_SOURCE_PENDING")
    relations=source_item["options"]
    known={r["bonus_id"]:tuple(r["pair"]) for r in relations}
    need(bool(known) and len(known)==len(relations) and
         len({tuple(sorted(p)) for p in known.values()})==len(known) and
         all(len(p)==2 and len(set(p))==2 and set(p)<=set(MODS) for p in known.values()),"JOINT_CRAFT_SOURCE_AMBIGUOUS")
    opts,lexical,explicit=_slot(selected_line,known)
    need(int(opts["id"])==source_item["item_id"],"JOINT_CRAFT_ITEM_SCOPE")
    effective=known[explicit] if explicit is not None else lexical
    need(set(effective) in [set(p) for p in known.values()],"JOINT_CRAFT_ROOT_PAIR_NOT_SOURCE_OWNED")
    root=_record(checked_cache,slot,opts,bare_static=bare_static)
    need(root is not None,"JOINT_CRAFT_SELECTED_EXACT_STATIC_PENDING")
    root_vec=vector(root["static"]["secondary"])
    need(sum(root_vec)==owner_total and {m for m,i in MODS.items() if root_vec[i]>0}==set(effective),
         "JOINT_CRAFT_SELECTED_OWNER_TOTAL_OR_DIRECTION")
    accepted=[];pending=[];origins={}
    for relation in sorted(relations,key=lambda r:(r["pair"],r["bonus_id"])):
        b=relation["bonus_id"];pair=known[b]
        if mode=="locked" and set(pair)!=set(effective):continue
        parts=[]
        for part in selected_line.split(","):
            if mode=="auto" and part.startswith("crafted_stats="):
                part="crafted_stats="+"/".join(map(str,pair))
            elif mode=="auto" and explicit is not None and part.startswith("bonus_id="):
                part="bonus_id="+"/".join(str(b) if int(v)==explicit else v for v in part.split("=",1)[1].split("/"))
            parts.append(part)
        proposed=",".join(parts)
        po,lp,pb=_slot(proposed,known)
        need(set(known[pb] if pb is not None else lp)==set(pair),"JOINT_CRAFT_PROJECTION_DIRECTION")
        row=_record(checked_cache,slot,po,bare_static=bare_static)
        reason=None;derived=None
        if row is None:
            derived=_derived_equal_allocation(geometry_source,opts,known,root_vec,effective,pair) if mode=="auto" and bare_static else None
            if derived is None:reason="EXACT_STATIC_VARIANT_PENDING"
        else:
            ratings=vector(row["static"]["secondary"])
            if sum(ratings)!=owner_total or {m for m,i in MODS.items() if ratings[i]>0}!=set(pair):
                reason="OWNER_TOTAL_OR_DIRECTION_NOT_EQUAL"
            elif any(row["static"][k]!=root["static"][k] for k in ("primary_other","weapon_if_native")):
                reason="NON_SECONDARY_STATIC_CHANGED"
        if reason:
            pending.append({"pair":list(pair),"bonus_id":b,"token":proposed,"reason":reason})
            continue
        if derived is not None:
            ratings,geometry_sha=derived
            evidence=cache.digest({"kind":"SOURCE_DERIVED_EQUAL_ALLOCATION",
                "source_projection_sha256":source_sha,"geometry_sha256":geometry_sha,
                "relation":relation,"root_static_identity":root["identity"],
                "root_static_digest":root["static_digest"],
                "root_native_json_sha256":root["metadata"]["native_json_sha256"],
                "candidate_token":proposed,"rating":ratings})
        else:
            evidence=cache.digest({"source_projection_sha256":source_sha,"relation":relation,
                "static_identity":row["identity"],"static_digest":row["static_digest"],
                "native_json_sha256":row["metadata"]["native_json_sha256"]})
        accepted.append(geometry.Option(slot,proposed,ratings,evidence))
        origins[proposed]="SOURCE_DERIVED_EQUAL_ALLOCATION" if derived is not None else "EXACT_NATIVE_VARIANT"
    return {"owner":slot,"options":tuple(accepted),"pending":pending,
            "owner_total":owner_total,"selected_token":selected_line,"origins":origins}

def project_flasks(*,rows,selected_token,owner_total,mode):
    """Rows must be pre-authenticated compatible F family/scope by owner.
    Names, quality and equal total alone never establish compatibility.
    """
    need(mode in ("auto","locked"),"JOINT_FLASK_MODE")
    need(type(owner_total) is int and owner_total>=0,"JOINT_FLASK_TOTAL")
    need(type(rows) in (list,tuple) and 1<=len(rows)<=128,"JOINT_FLASK_ROWS")
    seen=set();options=[];pending=[]
    for row in rows:
        need(type(row) is dict and set(row)=={"token","rating","evidence_sha256"},"JOINT_FLASK_OWNER_ROW")
        token=row["token"]
        need(type(token) is str and re.fullmatch(r"[a-z0-9_]{1,90}",token) and token not in seen,"JOINT_FLASK_TOKEN")
        seen.add(token);rating=vector(row["rating"]);proof=sha(row["evidence_sha256"])
        if mode=="locked" and token!=selected_token:continue
        if sum(rating)!=owner_total:
            pending.append({"token":token,"reason":"UNEQUAL_F_TOTAL"});continue
        options.append(geometry.Option("flask",token,rating,proof))
    need(any(o.token==selected_token for o in options),"JOINT_FLASK_SELECTED_TOTAL_OR_SOURCE_DRIFT")
    return {"owner":"flask","options":tuple(sorted(options,key=geometry.Option.key)),
            "pending":pending,"owner_total":owner_total,"selected_token":selected_token}

def prepare_domain(*,total_T,oil,lower,upper,fixed,flask,crafts,allowed,scope):
    """Bind caller-authorized compatible tuples; no inferred Cartesian legality.
    One in-memory domain per selected preparation; no per-candidate scans.
    """
    owners=[flask,*sorted(crafts,key=lambda r:r["owner"])]
    need(flask["owner"]=="flask" and len(crafts)<=2 and len({r["owner"] for r in owners})==len(owners),
         "JOINT_DOMAIN_OWNERS")
    lookup={}
    for r in owners:
        need(bool(r["options"]),"JOINT_OPTION_DOMAIN_PENDING:"+r["owner"])
        lookup[r["owner"]]={o.token:o for o in r["options"]}
        need(len(lookup[r["owner"]])==len(r["options"]),"JOINT_OPTION_DUPLICATE")
    need(type(allowed) in (list,tuple) and allowed,"JOINT_COMPATIBLE_TUPLES_REQUIRED")
    tuples=[]
    for row in allowed:
        need(type(row) is dict and set(row)==set(lookup),"JOINT_TUPLE_OWNERS")
        need(all(token in lookup[k] for k,token in row.items()),"JOINT_UNVERIFIED_TUPLE")
        tuples.append(tuple(lookup[k][row[k]] for k in sorted(row)))
    scope_sha=cache.digest({"schema":SCHEMA,"scope":scope,"owners":[
        {"owner":r["owner"],"owner_total":r["owner_total"],"selected_token":r["selected_token"],
         "pending":r["pending"],"verified":[o.key() for o in r["options"]]} for r in owners]})
    return geometry.Domain(total_T=total_T,oil=oil,flask_total=flask["owner_total"],
        craft_totals={r["owner"]:r["owner_total"] for r in crafts},fixed=fixed,
        lower=lower,upper=upper,allowed=tuples,scope=scope_sha)


def _compose_selected_options(*,flask,crafts,intent,fsource):
    """Only called after the actual selected profile and each P owner were
    verified. Stat-only recipe substitutions preserve the selected item,
    slot, level, non-stat bonuses, embellishment and other options, so do
    not change the already selected physical equipment limits. The recipe
    projection admits only unconditional stat-only relations, and each
    numeric option was checked against the selected bare owner.

    Source-owned F cohorts carry an exact use-scope/direct CHMV projection
    in addition to original measured vectors. A numeric-only cohort cannot
    authorize alternatives. Partial domains remain explicit and non-runnable.
    """
    from itertools import product
    selected=flask["selected_token"]
    need(any(o.token==selected for o in flask["options"]),
         "JOINT_F_SELECTED_OPTION_REQUIRED")

    pending=[];flask_tokens=(selected,);resolved=intent["flask"]=="locked"
    if intent["flask"]=="auto":
        verified=fsource.get("compatible_tokens",[])
        if verified:
            need(fsource.get("schema")=="joint_single_environment_F_sources_v1" and
                 (fsource.get("compatibility_source") or {}).get("status")==
                    "JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED" and
                 type(verified) is list and selected in verified and
                 len(set(verified))==len(verified) and
                 set(verified)<={o.token for o in flask["options"]},
                 "JOINT_F_COMPATIBLE_SOURCE_DRIFT")
            flask_tokens=tuple(sorted(verified))
        resolved=len(flask_tokens)>1
        if not resolved:
            pending.append({"owner":"flask","reason":"AUTO_F_COMPATIBLE_SCOPE_PENDING",
                            "cohort_available":fsource.get("schema")=="joint_single_environment_F_sources_v1"})
        pending.extend({"owner":"flask","token":o.token,
                        "reason":"F_USE_EFFECT_COMPATIBILITY_PENDING"}
                       for o in flask["options"] if o.token not in flask_tokens)
        pending.extend({"owner":"flask",**p} for p in fsource.get("pending",[]))
    owners=[("flask",flask_tokens)]
    for row in sorted(crafts,key=lambda r:r["owner"]):
        slot=row["owner"]
        need(slot in intent["crafted"] and 1<=len(row["options"])<=6 and
             len({o.token for o in row["options"]})==len(row["options"]) and
             all(o.owner==slot and row["origins"].get(o.token) in
                 ("EXACT_NATIVE_VARIANT","SOURCE_DERIVED_EQUAL_ALLOCATION")
                 for o in row["options"]),"JOINT_CRAFT_COMPOSITION_OWNER")
        if intent["crafted"][slot]=="locked":
            need([o.token for o in row["options"]]==[row["selected_token"]],
                 "JOINT_LOCKED_CRAFT_COMPOSITION_DRIFT")
        owners.append((slot,tuple(sorted(o.token for o in row["options"]))))
        pending.extend({"owner":slot,**p} for p in row["pending"])
        if intent["crafted"][slot]=="auto" and len(row["options"])==1:
            pending.append({"owner":slot,"reason":"AUTO_CRAFT_NO_VERIFIED_ALTERNATIVE"})
    names=[name for name,_ in owners]
    need(len(set(names))==len(names) and set(names)=={"flask",*intent["crafted"]},
         "JOINT_COMPOSITION_OWNER_SCOPE")
    allowed=[dict(zip(names,choice)) for choice in product(*(tokens for _,tokens in owners))]
    return {"schema":"joint_selected_compatible_tuples_v1",
            "status":"PARTIAL_SOURCE_OWNED_OPTIONS" if pending else
                     "SOURCE_OWNED_OPTIONS_PREPARED",
            "allowed_tokens":allowed,"pending":pending,
            "auto_flask_scope_resolved":resolved}


def flask_source_scope_sha256(source):
    """Same evidence regardless of measurement/cache counters."""
    return cache.digest({k:v for k,v in source.items() if k not in
        ("new_native_calls","cache_replays","measurement_attempts","network_calls")})

def source_owned_flasks(*,sessions_root,proof,intent,binary,environment_result=None,native_budget=0):
    """One existing installed environment; no caller-provided option tuples."""
    import v216_environment_build_coordinator as environment
    anchor=proof["installed_v212_manifest_sha256"]
    args=dict(sessions_root=sessions_root,game_build=proof["game_build"],
              target_ilevel=proof["target_ilevel"])
    if intent["flask"]=="auto" and (environment_result is not None or binary is not None):
        try:
            return environment.prepare_joint_flask_cohort(**args,manifest_sha=anchor,
                environment_result=environment_result,binary=binary,
                max_new_native_calls=native_budget,source_owned=True)
        except environment.EnvironmentBuildBlocked as exc:
            if str(exc)!="JOINT_F_RECOVERY_SOURCE_PENDING":raise
            out=environment.read_joint_flask_owner_rows(**args,manifest_shas=[anchor])
            out["pending"].append({"reason":str(exc)})
            return out
    return environment.read_joint_flask_owner_rows(**args,manifest_shas=[anchor])


def prepare_from_plain_admitted(*,context,season_source,sessions_root,intent,binary):
    """F-only joint domain from the normal authenticated v212/v096 owner.
    No synthetic selected G proof, no extra profile, no fresh source download.
    """
    import math
    import v065_v015_scheduler_adapter as scheduler
    need(season_source.get("fresh_v212_installed") is True and
         not season_source.get("fresh_selected_v436_admitted"),"JOINT_PLAIN_INSTALLED_SOURCE")
    p=context["bundle"]["prepared"];b=context["identity"];cfg=p["scenario"]["scenario"]
    need(not cfg["equipment"]["crafted"] and not cfg["equipment"]["special"] and
         not cfg["equipment"].get("catalyst_special_tier_slots"),"JOINT_PLAIN_NO_SELECTED_CRAFT_OR_L")
    intent=checked_intent(intent,())
    proof={**season_source["season_budget"],
        "installed_v212_manifest_sha256":season_source["season_source_identity"]["environment_manifest_sha256"]}
    B=proof["base_B"];T=proof["final_T"];O=vector(proof["fixed_O"])
    L=vector(p["static_budget"]["locked_L_when_all_specials_observed"])
    E=vector(season_source.get("signed_installed_E",season_source.get("positive_user_E",dict.fromkeys(STATS,0))))
    need(B==T-sum(O) and B>=proof["J"]+proof["F"]+sum(L)+sum(E),"JOINT_PHYSICAL_BUDGET_INFEASIBLE")
    fsource=source_owned_flasks(sessions_root=sessions_root,proof=proof,intent=intent,binary=binary)
    token=cfg["consumables"]["flask"]
    flask=project_flasks(rows=fsource["rows"],selected_token=token,owner_total=proof["F"],mode=intent["flask"])
    selected_F=dict(zip(STATS,next(x.rating for x in flask["options"] if x.token==token)))
    need(selected_F==season_source["joint_anchor_F"],"JOINT_PLAIN_ANCHOR_F_DRIFT")
    comp=_compose_selected_options(flask=flask,crafts=[],intent=intent,fsource=fsource)
    total,_,upper=scheduler.bounds(p["scenario"],p["static_budget"])
    c=cfg["constraints"]
    lower=tuple(max(c["minimum_rating"][k],math.ceil(c["min_fraction"][k]*B-1e-9)) for k in STATS)
    need(total==B,"JOINT_PLAIN_B_DRIFT")
    scope={"admitted_plain_source":season_source["season_source_identity"],
           "profile_sha256":b["source_profile_sha256"],"intent":intent,
           "F_sources":{k:v for k,v in fsource.items() if k not in
               ("new_native_calls","cache_replays","measurement_attempts","network_calls")},
           "source_owned_compatibility":comp}
    domain=prepare_domain(total_T=T,oil=O,lower=lower,upper=upper,fixed={"L":L,"E":E},
                          flask=flask,crafts=[],allowed=comp["allowed_tokens"],scope=scope)
    return {"schema":SCHEMA,"status":"JOINT_SELECTED_DOMAIN_PREPARED_NOT_ADMITTED",
        "domain":domain,"flask":flask,"crafted":[],"fixed_crafts":{},"intent":intent,
        "source_owned_compatibility":comp,"flask_source_pending":fsource["pending"],
        "flask_source_scope_sha256":flask_source_scope_sha256(fsource),
        "source_profile":context["bundle"]["oil"]["profile"],
        "selected_source_binding":{"source_profile_sha256":b["source_profile_sha256"],
            "final_source_identity_sha256":cache.digest(season_source["season_source_identity"]),
            "installed_v212_manifest_sha256":proof["installed_v212_manifest_sha256"],
            "base_B":B,"final_T":T,"J":proof["J"],"F":proof["F"],
            "fixed_L":dict(zip(STATS,L)),"fixed_E":dict(zip(STATS,E)),
            "fixed_O":proof["fixed_O"],"selected_F":selected_F,"scenario_digest":b["scenario_digest"]},
        "runtime_native_authorized":False}


def prepare_from_selected(*,selected,checked_cache,stage_root,sessions_root,
                          intent,flask_manifest_shas=None,allowed_tokens=None,
                          joint_environment_result=None,joint_flask_binary=None,
                          joint_flask_native_budget=0,_prepare_timing=None,
                          _item_observation=None):
    """Internal next-mode preparation from the real v098/v432/v434 result.
    Call only after the original selected preparation and its exact cache
    consumer have succeeded. This returns an in-memory domain, not a
    runnable manifest. With no explicit diagnostic tuples, compose the
    source-owned stat-only craft domain and disclose unresolved auto F.
    """
    import math
    import pathlib
    import v216_environment_build_coordinator as environment
    import joint_static_recipe_source as recipe
    need(selected.get("status")=="B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
         "JOINT_SELECTED_PREFLIGHT_REQUIRED")
    proof=selected["budget_preflight"];verified=selected["v096_selected_source_only_preflight"]
    need(verified["status"]=="B8_V096_SOURCE_ONLY_PROFILE_AND_STATIC_BOUNDS_VALIDATED"
         and proof["selected_budget_identity_sha256"]==verified["selected_budget_identity_sha256"]
         and proof["installed_v212_manifest_sha256"]==verified["installed_v212_manifest_sha256"]
         and all(proof[k]==verified[k] for k in ("base_B","final_T","fixed_O","fixed_E")),
         "JOINT_SELECTED_BUDGET_BINDING_DRIFT")
    need(checked_cache["season"]==proof["static_cache_season"],"JOINT_SELECTED_CACHE_SEASON")
    cfg=selected["scenario_source_only"];profile=selected["profile_simc"]
    need(cache.digest(profile.encode("utf8"))==selected["source_profile_sha256"]==
         verified["source_profile_sha256"],"JOINT_SELECTED_PROFILE_DRIFT")
    crafts=cfg["equipment"]["crafted"]
    # Fixed-source crafted items with no variable pair are not introduced
    # into the joint option owners; their existing selected budget remains.
    all_crafts={r["slot"]:r for r in crafts}
    need(len(all_crafts)==len(crafts)<=2,"JOINT_SELECTED_CRAFT_SLOT_SCOPE")
    variable={k:r for k,r in all_crafts.items() if "crafted_stats" in r["options"]}
    intent=checked_intent(intent,variable)
    need(intent is not None,"JOINT_EXPLICIT_INTENT_REQUIRED")
    root=pathlib.Path(stage_root)
    need(root.name=="wago_"+proof["game_build"],"JOINT_SELECTED_BUILD_DRIFT")
    anchor=proof["installed_v212_manifest_sha256"]
    # Multiple installed F environments remain an explicit historical
    # diagnostic only; the source-owned path uses one selected environment.
    if allowed_tokens is None:
        need(flask_manifest_shas in (None,[anchor],(anchor,)),
             "JOINT_SOURCE_OWNED_SINGLE_F_ENVIRONMENT")

    # The F and craft readers independently authenticate their stage files.
    # Share only a bounded, same-byte SpellEffect projection within this
    # synchronous preparation; fixed/legacy and plain-F routes are unchanged.
    spell_share={} if variable and intent["flask"]=="auto" and allowed_tokens is None else None
    if _prepare_timing is not None:_prepare_timing("JOINT_F_SOURCE_BEGIN")
    if allowed_tokens is None:
        with recipe.shared_spell_effect_scan(spell_share):
            fsource=source_owned_flasks(sessions_root=sessions_root,proof=proof,intent=intent,
                binary=joint_flask_binary,environment_result=joint_environment_result,
                native_budget=joint_flask_native_budget)
    elif intent["flask"]=="auto" and joint_environment_result is not None:
        need(flask_manifest_shas in (None,[anchor],(anchor,)),
             "JOINT_SINGLE_ENVIRONMENT_F_SCOPE")
        try:
            fsource=environment.prepare_joint_flask_cohort(sessions_root=sessions_root,
                game_build=proof["game_build"],target_ilevel=proof["target_ilevel"],
                manifest_sha=anchor,environment_result=joint_environment_result,
                binary=joint_flask_binary,max_new_native_calls=joint_flask_native_budget,
                source_owned=allowed_tokens is None)
        except environment.EnvironmentBuildBlocked as exc:
            if allowed_tokens is not None or str(exc)!="JOINT_F_RECOVERY_SOURCE_PENDING":raise
            fsource=environment.read_joint_flask_owner_rows(sessions_root=sessions_root,
                game_build=proof["game_build"],target_ilevel=proof["target_ilevel"],
                manifest_shas=[anchor])
            fsource["pending"].append({"reason":str(exc)})
    else:
        manifests=[anchor] if flask_manifest_shas is None else flask_manifest_shas
        need(anchor in manifests,"JOINT_SELECTED_F_INSTALL_REQUIRED")
        fsource=environment.read_joint_flask_owner_rows(sessions_root=sessions_root,
            game_build=proof["game_build"],target_ilevel=proof["target_ilevel"],
            manifest_shas=manifests)
    if _prepare_timing is not None:_prepare_timing("JOINT_F_SOURCE_END")
    lines={}
    for line in profile.splitlines():
        k,sep,v=line.partition("=")
        if sep and k in {"flask",*all_crafts}:
            need(k not in lines,"JOINT_DUPLICATE_SELECTED_LINE");lines[k]=v
    need(set(lines)=={"flask",*all_crafts},"JOINT_SELECTED_LINES")
    flask=project_flasks(rows=fsource["rows"],selected_token=lines["flask"],
                         owner_total=proof["F"],mode=intent["flask"])
    need(next(o.rating for o in flask["options"] if o.token==lines["flask"])==
         vector(verified["flask_F"]),"JOINT_SELECTED_F_VECTOR_DRIFT")
    fixed_crafts={}
    for slot,row in sorted(all_crafts.items()):
        if slot in variable:continue
        _,opts=cache.parse_encoded(lines[slot])
        need(int(opts["id"])==row["item_id"] and int(opts["ilevel"])==row["ilevel"] and
             {k:v for k,v in opts.items() if k not in ("id","ilevel","source")}==row["options"],
             "JOINT_FIXED_CRAFT_PHYSICAL_DRIFT")
        record=_record(checked_cache,slot,opts,bare_static=True)
        need(record is not None,"JOINT_FIXED_CRAFT_STATIC_PENDING")
        fixed_crafts["craft_fixed:"+slot]=vector(record["static"]["secondary"])
    owners=[]
    if variable:
        ids=[r["item_id"] for r in variable.values()]
        if _prepare_timing is not None:_prepare_timing("JOINT_RECIPE_SOURCE_BEGIN")
        with recipe.shared_spell_effect_scan(spell_share):
            source=environment.read_selected_crafted_stat_sources(stage_root=root,
                       game_build=proof["game_build"],item_ids=ids)
        if _prepare_timing is not None:_prepare_timing("JOINT_RECIPE_SOURCE_END")
        # Only request geometry if at least one auto craft has missing exact
        # alternatives. First project from cached observations.
        by_id={r["item_id"]:r for r in source["items"]}
        def craft(slot,geom=None):
            row=variable[slot];_,opts=cache.parse_encoded(lines[slot])
            need(int(opts["id"])==row["item_id"] and int(opts["ilevel"])==row["ilevel"] and
                 {k:v for k,v in opts.items() if k not in ("id","ilevel","source")}==row["options"],
                 "JOINT_SELECTED_CRAFT_PHYSICAL_DRIFT")
            record=_record(checked_cache,slot,opts,bare_static=True)
            need(record is not None,"JOINT_SELECTED_CRAFT_BARE_RECORD_PENDING")
            # Original v432 selected changed-slot G proof must agree.
            changed=[r for r in proof["changed_physical_slots"] if r["slot"]==slot]
            if changed:
                need(len(changed)==1 and changed[0]["selected_id"]==row["item_id"],
                     "JOINT_SELECTED_CRAFT_CHANGED_SLOT_DRIFT")
                g=changed[0]["selected_static"]
                if g is not None:
                    need(g["rating"]==record["static"]["secondary"] and
                         g["static_digest"]==record["static_digest"],
                         "JOINT_SELECTED_CRAFT_G_OWNER_DRIFT")
            return project_craft(slot=slot,selected_line=lines[slot],source_item=by_id[row["item_id"]],
                checked_cache=checked_cache,owner_total=sum(record["static"]["secondary"].values()),
                source_sha=source["source_projection_sha256"],mode=intent["crafted"][slot],
                bare_static=True,geometry_source=geom)
        owners=[craft(slot) for slot in sorted(variable)]
        need_geometry=[r["owner"] for r in owners if intent["crafted"][r["owner"]]=="auto" and
                       any(p["reason"]=="EXACT_STATIC_VARIANT_PENDING" for p in r["pending"])]
        if need_geometry:
            geometry_pending=None
            if _prepare_timing is not None:_prepare_timing("JOINT_GEOMETRY_SOURCE_BEGIN")
            try:
                g=recipe.read_selected_geometry(root,proof["game_build"],
                      [variable[slot]["item_id"] for slot in need_geometry],
                      **({"_item_observation":_item_observation} if _item_observation is not None else {}))
            except (OSError,ValueError,KeyError,TypeError) as exc:
                # Missing optional geometry is not zero or a fallback mode.
                # Exact already observed choices remain usable.
                geometry_pending=str(exc)
            if _prepare_timing is not None:_prepare_timing("JOINT_GEOMETRY_SOURCE_END")
            if geometry_pending is None:
                gm={r["item_id"]:r for r in g["items"]}
                owners=[craft(r["owner"],{"geometry_sha256":g["geometry_sha256"],
                    "item":gm[variable[r["owner"]]["item_id"]]}) if r["owner"] in need_geometry else r
                    for r in owners]
        else:geometry_pending=None
    else:geometry_pending=None
    B=proof["base_B"];T=proof["final_T"];O=vector(proof["fixed_O"])
    L=vector(proof["fixed_L_in_G_once"]);E=vector(proof["fixed_E"])
    need(B==T-sum(O) and B>=proof["J"]+proof["F"]+sum(L)+sum(E)+
         sum(r["owner_total"] for r in owners)+sum(sum(v) for v in fixed_crafts.values()),
         "JOINT_PHYSICAL_BUDGET_INFEASIBLE")
    # Do not reuse obsolete selected-F floor. Preserve user's actual
    # min_fraction/minimum_rating and exact existing final-T caps.
    constraints=cfg["constraints"]
    lower=tuple(max(constraints["minimum_rating"][s],
          math.ceil(constraints["min_fraction"][s]*B-1e-9)) for s in STATS)
    upper=vector(verified["upper_B"])
    scope={"selected_final_source_sha256":selected["final_source_identity_sha256"],
           "source_profile_sha256":selected["source_profile_sha256"],
           "F_sources":{k:v for k,v in fsource.items() if k not in
              ("new_native_calls","cache_replays","measurement_attempts","network_calls")},
           "intent":intent}
    compatibility=None
    if _prepare_timing is not None:_prepare_timing("JOINT_DOMAIN_BUILD_BEGIN")
    if allowed_tokens is None:
        compatibility=_compose_selected_options(flask=flask,crafts=owners,
                                                intent=intent,fsource=fsource)
        allowed_tokens=compatibility["allowed_tokens"]
        scope["source_owned_compatibility"]=compatibility
    domain=prepare_domain(total_T=T,oil=O,lower=lower,upper=upper,
        fixed={"L":L,"E":E,**fixed_crafts},flask=flask,crafts=owners,
        allowed=allowed_tokens,scope=scope)
    if _prepare_timing is not None:_prepare_timing("JOINT_DOMAIN_BUILD_END")
    return {"schema":SCHEMA,"status":"JOINT_SELECTED_DOMAIN_PREPARED_NOT_ADMITTED",
            "domain":domain,"flask":flask,"crafted":owners,"fixed_crafts":fixed_crafts,"intent":intent,
            **({"source_owned_compatibility":compatibility} if compatibility is not None else {}),
            "flask_source_pending":fsource["pending"],"geometry_pending":geometry_pending,
            "flask_source_scope_sha256":flask_source_scope_sha256(fsource),
            "source_profile":profile,
            "selected_source_binding":{"source_profile_sha256":selected["source_profile_sha256"],
                "final_source_identity_sha256":selected["final_source_identity_sha256"],
                "installed_v212_manifest_sha256":anchor,
                "base_B":B,"final_T":T,"J":proof["J"],"F":proof["F"],
                "fixed_L":dict(proof["fixed_L_in_G_once"]),"fixed_E":dict(proof["fixed_E"]),
                "fixed_O":dict(proof["fixed_O"]),"selected_F":dict(verified["flask_F"]),
                "scenario_digest":verified.get("scenario_digest")},
            "new_native_calls":fsource.get("new_native_calls",0),
            "network_calls":0,
            "runtime_native_authorized":False}
