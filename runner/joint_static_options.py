"""Internal selected-owner preparation for Lab184 joint allocation.
Caller owns authenticated source, physical budget, selected slot/effect
compatibility and F family/quality. No new cache, IO, Native or admission.
"""
import re
import v046_static_item_cache as cache
import joint_static_domain as geometry

STATS=cache.STATS
MODS={32:0,36:1,49:2,40:3}
SCHEMA="joint_static_selected_options_v1"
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

def _record(checked_cache,slot,opts):
    ident=_variant_key(checked_cache["season"],slot,opts)
    row=checked_cache["variants"].get(cache.digest(ident))
    if row is None:return None
    need(row["identity"]==ident and cache.normalize_slot(row["observed_slot"])==
         cache.normalize_slot(slot),"JOINT_STATIC_RECORD_SCOPE")
    if row["source_kind"]!="NATIVE_JSON2_RESOLVED_VARIANT" or row.get(
            "eligible_for_gear_sum_only_in_exact_same_variant") is not True:return None
    need(row["static_digest"]==cache.digest(row["static"]),"JOINT_STATIC_RECORD_DIGEST")
    sha(row.get("metadata",{}).get("native_json_sha256"))
    return row

def project_craft(*,slot,selected_line,source_item,checked_cache,owner_total,source_sha,mode):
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
    root=_record(checked_cache,slot,opts)
    need(root is not None,"JOINT_CRAFT_SELECTED_EXACT_STATIC_PENDING")
    root_vec=vector(root["static"]["secondary"])
    need(sum(root_vec)==owner_total and {m for m,i in MODS.items() if root_vec[i]>0}==set(effective),
         "JOINT_CRAFT_SELECTED_OWNER_TOTAL_OR_DIRECTION")
    accepted=[];pending=[]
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
        row=_record(checked_cache,slot,po)
        reason=None
        if row is None:reason="EXACT_STATIC_VARIANT_PENDING"
        else:
            ratings=vector(row["static"]["secondary"])
            if sum(ratings)!=owner_total or {m for m,i in MODS.items() if ratings[i]>0}!=set(pair):
                reason="OWNER_TOTAL_OR_DIRECTION_NOT_EQUAL"
            elif any(row["static"][k]!=root["static"][k] for k in ("primary_other","weapon_if_native")):
                reason="NON_SECONDARY_STATIC_CHANGED"
        if reason:
            pending.append({"pair":list(pair),"bonus_id":b,"token":proposed,"reason":reason})
            continue
        evidence=cache.digest({"source_projection_sha256":source_sha,"relation":relation,
            "static_identity":row["identity"],"static_digest":row["static_digest"],
            "native_json_sha256":row["metadata"]["native_json_sha256"]})
        accepted.append(geometry.Option(slot,proposed,ratings,evidence))
    return {"owner":slot,"options":tuple(accepted),"pending":pending,
            "owner_total":owner_total,"selected_token":selected_line}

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
