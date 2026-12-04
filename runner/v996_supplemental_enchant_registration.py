#!/usr/bin/env python3
"""Publish exact existing v583/v584 supplemental armor enchants.

The original v212 budget/catalog stays immutable. Existing v607 crafting
quality policy and v584 known-static-E classification are reused. No
new Native, raw DB2 fetch, spell execution or independent effect engine.
"""
from __future__ import annotations
import json
import pathlib
import re

import v217_stage_execution_engine as stages
import v212_environment_manifest as manifests

VERSION="v996-supplemental-armor-enchant-v1"
MAX_BYTES=1_000_000
ADDITION_VERSION="v1024-supplemental-direct-rank-addition-v1"
STATS=("crit_rating","haste_rating","mastery_rating","versatility_rating")
def need(ok,code):
    if not ok:raise ValueError(code)

def _contract(root,doc):
    sha=doc["manifest_sha256"]
    need(manifests.valid_sha(sha),"SUPPLEMENTAL_ENCHANT_INSTALL_SHA")
    sid="supplemental-enchant-install-v996-"+sha
    return dict(root=pathlib.Path(root),stage_id=sid,stage_version=VERSION,
                inputs={"installed_manifest_sha256":sha},
                outputs={"registry":"source/"+sid+".json"})

def _physical(root,ref):
    sid=ref["stage_id"];rel=ref["relative_path"]
    need(re.fullmatch(r"fresh-v583-enchant-join-[a-f0-9]{20}",sid) and
         rel=="source/v583_permanent_join_"+sid.rsplit("-",1)[1]+".json",
         "SUPPLEMENTAL_ENCHANT_PHYSICAL_PATH")
    paths,stamp_path=stages._safe_paths(root,sid,{"candidate":rel})
    stamp=stages._read_receipt(stamp_path)
    path=paths["candidate"][1]
    need(stamp.get("status")=="COMPLETE" and stamp.get("stage_id")==sid and
         stamp.get("stage_version")=="v583-source-only-join-v1" and
         stamp.get("receipt_sha256")==ref["receipt_sha256"] and
         stamp.get("output_paths")=={"candidate":rel} and
         0<path.stat().st_size<=25_000_000,"SUPPLEMENTAL_ENCHANT_PHYSICAL_SEAL")
    raw=path.read_bytes()
    need(stamp["outputs"]["candidate"]=={"path":rel,"size":len(raw),
           "sha256":stages.digest(raw)},"SUPPLEMENTAL_ENCHANT_PHYSICAL_DRIFT")
    return json.loads(raw)

def _family_key(row):
    return tuple(row.get(k) for k in (
        "simc_token","item_class","inventory_type_mask","item_subclass_mask"))

def _physical_leg_trace(physical,classified,registered,projected,rejections):
    """Trace the sealed physical source before highest-rank classification.

    An omitted lower rank is not a missing game item or a new approval.
    No source names, arbitrary paths, or new external reads are needed.
    """
    highest=physical.get("additional_dps_gear_highest_source_rank_candidate_ids")
    highest=set(highest) if isinstance(highest,list) else None
    classified_ids={row["enchant_id"] for row in classified}
    output=[]
    for bucket,field in (("BASE_SOURCE","matches"),("SUPPLEMENTAL_SOURCE","additional_enchants_unadmitted")):
        for match in physical.get(field,[]):
            eid=match.get("enchant_id")
            rows=match.get("simc_rank_rows" if field=="matches" else "simc_source_rows",[])
            leg_rows=[row for row in rows if row.get("item_class")==4
                      and type(row.get("inventory_type_mask")) is int
                      and row["inventory_type_mask"]&128]
            if type(eid) is not int or not leg_rows:continue
            if eid in registered:status="BASE_REGISTERED"
            elif eid in projected:status="PROJECTED_REGISTERABLE"
            elif eid in classified_ids:status=rejections.get(eid,"CLASSIFIED_NOT_PROJECTED")
            elif bucket=="BASE_SOURCE":status="BASE_SOURCE_NOT_REGISTERED"
            elif highest is None:status="HIGHEST_SOURCE_ROSTER_UNAVAILABLE"
            elif eid not in highest:status="NOT_IN_HIGHEST_SOURCE_ROSTER"
            else:status="HIGHEST_SOURCE_NOT_CLASSIFIED"
            output.append({"enchant_id":eid,"source_bucket":bucket,"status":status,
                "source_quality_ranks":sorted({row["quality_rank"] for row in leg_rows
                                               if type(row.get("quality_rank")) is int}),
                "physical_item_ids":sorted({row["item_id"] for row in match.get("physical_items",[])
                                            if type(row.get("item_id")) is int and row["item_id"]>0}),
                "physical_rank_links":[{k:p.get(k) for k in
                    ("item_id","exact_join","crafting_data_id","quality_rank_wago",
                     "wago_quality_row_id","apply_spell_id","item_effect_trigger_type",
                     "expansion_id")} for p in match.get("physical_items",[])]})
    return sorted(output,key=lambda row:(row["enchant_id"],row["source_bucket"]))

def _direct_rank_quality(*, family, rank, links, item_owners, physical, source_ref):
    """Alternative proof for exact Wago effect-53 apply spells.

    v584 independently owns the complete pinned SimC rank family and DBC
    rank-specific id_spell. Require the actual Wago apply spell to agree
    for EVERY rank, not a shared name, shared spell, or guessed craft ID.
    No numerical effect superiority or runtime certification is inferred.
    """
    if len(family)<2 or rank.get("source_same_scaling_and_use_conditions") is not True:
        return None
    observed=rank.get("by_source_rank",[])
    if (type(observed) is not list or
            sorted((r["enchant_id"],r["quality_rank"]) for r in observed)!=
            sorted((r["enchant_id"],r["quality_rank"]) for r in family)):
        return None
    by_rank={r["enchant_id"]:r for r in observed}
    witness=[]
    for member in sorted(family,key=lambda r:r["quality_rank"]):
        eid=member["enchant_id"]
        linked=links.get(eid,[])
        if len(linked)!=1:
            return None
        match=linked[0]
        items=match.get("physical_items",[])
        if (match.get("scope")!="DPS_EQUIPMENT_PERMANENT_CANDIDATE_UNADMITTED"
                or match.get("simc_source_rows")!=[member] or len(items)!=1):
            return None
        item=items[0]
        iid=item.get("item_id")
        spell=by_rank[eid].get("id_spell")
        effect=item.get("item_effect_id")
        if (item.get("exact_join")!="WAGO_53_DIRECT_TO_SIMC_ID"
                or any(item.get(k) is not None for k in
                    ("crafting_data_id","quality_rank_wago","wago_quality_row_id"))
                or type(iid) is not int or iid<=0
                or item_owners.get(iid)!={eid}
                or type(spell) is not int or spell<=0
                or item.get("apply_spell_id")!=spell
                or type(effect) is not int or effect<=0
                or item.get("item_effect_trigger_type")!=0
                or type(item.get("expansion_id")) is not int
                or item["expansion_id"]!=physical.get("expansion_id")
                or any(type(item.get(k)) is not int or item[k]<0 for k in
                       ("item_class","item_subclass"))):
            return None
        witness.append({"enchant_id":eid,"simc_rank":member["quality_rank"],
                        "physical_item_id":iid,"apply_spell_id":spell,
                        "item_effect_id":effect,"item_class":item["item_class"],
                        "item_subclass":item["item_subclass"],
                        "item_effect_trigger_type":0,
                        "expansion_id":item["expansion_id"]})
    if (len({r["physical_item_id"] for r in witness})!=len(witness)
            or len({r["apply_spell_id"] for r in witness})!=len(witness)
            or len({r["item_effect_id"] for r in witness})!=len(witness)
            or len({(r["item_class"],r["item_subclass"]) for r in witness})!=1):
        return None
    highest=witness[-1]
    if highest["enchant_id"] not in physical.get(
            "additional_dps_gear_highest_source_rank_candidate_ids",[]):
        return None
    payload={"source_scope":"SEALED_SAME_BUILD_DIRECT_APPLY_PINNED_RANK_FAMILY",
             "game_build":physical["game_build"],"simc_revision":physical["simc_revision"],
             "v583_stage_sha256":source_ref["receipt_sha256"],
             "family_key":list(_family_key(family[0])),
             "pinned_rank_evidence":rank,"ranks":witness,
             "highest_enchant_id":highest["enchant_id"]}
    return ({"verified_quality_rank":highest["simc_rank"],
             "quality_source_sha256":stages.digest(stages.canonical(payload).encode("utf8")),
             "source_quality_family_verified":True,
             "same_build_physical_join_verified":True,
             "exact_application_scope_verified":True,
             "quality_owner":"SEALED_V584_V583_DIRECT_APPLY_RANK_FAMILY_NOT_EFFECT_STRENGTH"},
            highest["physical_item_id"])


def project(doc,physical,source_ref,*,include_diagnostic=False):
    """Only complete sealed rank families, exact armor masks and E0."""
    from v216_environment_build_coordinator import (
        _v607_sealed_highest_crafting_quality,
        _v216_reuse_sealed_v584_selected_supplemental)
    from v213_source_to_catalog import ARMOR_ENCHANT_SLOTS
    from v191_unified_season_data_update import inventory_options
    build=doc["game_build"];rev=doc["simc_revision"]
    supplement=physical.get("supplemental_gear_effects_source_only") or {}
    need(physical.get("game_build")==build and physical.get("simc_revision")==rev and
         physical.get("status")=="PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY" and
         physical.get("source_only") is True and
         physical.get("automatic_ui_promotion") is False and
         supplement.get("game_build")==build and supplement.get("simc_revision")==rev and
         supplement.get("status")=="SUPPLEMENTAL_DPS_ENCHANT_EFFECTS_CLASSIFIED_UNADMITTED",
         "SUPPLEMENTAL_ENCHANT_SOURCE_PENDING")
    # The v584 comparator has already checked the COMPLETE pinned SimC
    # rank family. The v607 helper will also require every physical rank.
    raw_rows=[r for x in physical.get("additional_enchants_unadmitted",[])
              for r in x.get("simc_source_rows",[])]
    original={"game_build":build,"simc_revision":rev,
              "enchants":{"permanent":{"source_records":raw_rows}}}
    # One family index for the whole projection, not a full raw-rank scan
    # per classified enchant. Preserve duplicate rows for ambiguity checks.
    families={}
    for raw in raw_rows:
        families.setdefault(_family_key(raw),[]).append(raw)
    known_nonchmv={"PRIMARY_ATTRIBUTE","PRIMARY_ATTRIBUTE_HYBRID",
                  "NON_CHMV_STAT","TERTIARY_RATING","NON_CHMV_RESISTANCE"}
    candidates=[];pending=[];rejections={};rank_context={}
    def reject(eid,reason):
        pending.append(eid)
        if include_diagnostic:rejections[eid]=reason
    registered={r["enchant_id"] for r in doc["published_verified_options"]}
    for row in supplement["rows"]:
        eid=row["enchant_id"]
        if eid in registered:continue
        linked=_v216_reuse_sealed_v584_selected_supplemental(physical,eid,rev)
        slot=row.get("source_slot",{})
        masks=row.get("source_class_and_masks",{})
        rank=row.get("raw_rank_component_evidence") or {}
        if (linked is None or slot.get("status")!="SOURCE_MASK_RESOLVED" or
            masks.get("item_class")!=4 or
            row.get("static_E_source_status")!="NO_STATIC_CHMV_COMPONENT_IN_SIMC_DBC" or
            row.get("static_chmv_present") is not False or row.get("unknown_components")!=[] or
            not all(c.get("category") in known_nonchmv for c in row["static_components"]) or
            not (row["static_components"] or row["spell_effects"])):
            reject(eid,"EXACT_LINK_ARMOR_OR_STATIC_E_UNPROVEN");continue
        exact=linked["simc_rank_rows"][0]
        mask_slots=inventory_options(exact)
        if (not mask_slots or any(v not in ARMOR_ENCHANT_SLOTS for v in mask_slots) or
                {ARMOR_ENCHANT_SLOTS[v] for v in mask_slots}!={slot.get("slot_group")} or
                any(r.get("item_effect_trigger_type",0)!=0 for r in linked["physical_items"])):
            reject(eid,"PHYSICAL_SLOT_OR_USE_CONDITIONS_UNPROVEN");continue
        family=families.get(_family_key(exact),[])
        # All ranks must be present; v584 raw-rank roster is independent of
        # physical link coverage. Do not accept a partially observed family.
        # v607 user-approved 2026-11-19 permanent-enchant rank convention:
        # exact crafting family + scope, not a separate effect-numeric gate.
        # A source-known lower-rank stronger observation must still be held.
        actual=sorted((r["enchant_id"],r["quality_rank"]) for r in family)
        observed=sorted((r["enchant_id"],r["quality_rank"])
                        for r in rank.get("by_source_rank",[]))
        if (not actual or actual!=observed or
                rank.get("source_same_scaling_and_use_conditions") is not True or
                rank.get("status")=="SOURCE_SELECTED_RANK_RAW_COMPONENT_NOT_NONINFERIOR"):
            reject(eid,"RANK_ROSTER_SCOPE_OR_SOURCE_DIRECTION_UNPROVEN");continue
        rank_context[eid]=(family,rank)
        candidates.append({"enchant_id":eid,"token":exact["simc_token"],
            "quality_rank":exact["quality_rank"],"inventory_type_mask":exact["inventory_type_mask"],
            "slot":slot["slot_group"]})
    catalog={"game_build":build,"simc_revision":rev,
             "v196_enchant_source":{"rows":candidates}}
    display={}
    # v584's pinned-source comparison and the original v583 receipt own
    # the full supplemental rank roster; use the existing v607 comparator.
    quality_rejections={}
    quality=_v607_sealed_highest_crafting_quality(catalog=catalog,
        original_v191=original,physical_v583=physical,
        v191_sha=source_ref["receipt_sha256"],v583_sha=source_ref["receipt_sha256"],
        display_item_ids=display,include_supplemental=True,
        rejection_reasons=quality_rejections)
    # Preserve the original v607 proof byte-for-byte. Only its precise
    # missing-301-link outcome can enter the alternative direct-FK proof;
    # ambiguous IDs, incomplete ranks, mask drift or conflicting craft
    # families must never be rescued by this route.
    direct_candidates=[eid for eid,reason in quality_rejections.items()
                       if reason=="EXACT_WAGO_301_CRAFTING_QUALITY_LINK_MISSING"]
    if direct_candidates:
        links={};item_owners={}
        for match in physical.get("additional_enchants_unadmitted",[]):
            links.setdefault(match["enchant_id"],[]).append(match)
        for match in [*physical["matches"],*physical.get("additional_enchants_unadmitted",[])]:
            for item in match.get("physical_items",[]):
                iid=item.get("item_id")
                if type(iid) is int and iid>0:
                    item_owners.setdefault(iid,set()).add(match["enchant_id"])
        for eid in direct_candidates:
            family,rank=rank_context[eid]
            direct=_direct_rank_quality(family=family,rank=rank,links=links,
                item_owners=item_owners,physical=physical,source_ref=source_ref)
            if direct is not None:
                quality[eid],display[eid]=direct
                quality_rejections.pop(eid)
            else:
                quality_rejections[eid]="EXACT_WAGO_53_PINNED_RANK_SPELL_LINK_UNPROVEN"
    rows=[]
    for row in candidates:
        eid=row["enchant_id"]
        if eid not in quality:
            reject(eid,"EXACT_HIGHEST_PHYSICAL_CRAFTING_RANK_UNPROVEN");continue
        identity={"game_build":build,"simc_revision":rev,"enchant_id":eid,
            "source":source_ref,"quality":quality[eid],"slot":row["slot"],
            "physical_scroll_item_id":display[eid],"static_E":dict.fromkeys(STATS,0),
            "input_field":"enchant_id="+str(eid)}
        rows.append({"enchant_id":eid,"slot":row["slot"],"simc_token":row["token"],
            "highest_verified_quality_rank":row["quality_rank"],
            "quality_source_sha256":quality[eid]["quality_source_sha256"],
            "verified_fixed_E":dict.fromkeys(STATS,0),
            "chmv_budget_receipt_sha256":stages.digest(stages.canonical(identity).encode("utf8")),
            "ui_selectable":True})
    return {"schema":VERSION,"installed_manifest_sha256":doc["manifest_sha256"],
        "game_build":build,"simc_revision":rev,"physical_source":source_ref,
        "rows":sorted(rows,key=lambda r:r["enchant_id"]),
        "scroll_item_ids":{str(r["enchant_id"]):display[r["enchant_id"]] for r in rows},
        "pending_ids":sorted(set(pending)),
        **({"leg_candidates":[{"enchant_id":r["enchant_id"],
             "status":("BASE_REGISTERED" if r["enchant_id"] in registered else
                       rejections.get(r["enchant_id"],"PROJECTED_REGISTERABLE")),
             **({"quality_rejection_reason":quality_rejections[r["enchant_id"]]}
                if r["enchant_id"] in quality_rejections else {})}
             for r in supplement["rows"]
             if r.get("source_slot",{}).get("slot_group")=="legs" or
                (r.get("source_class_and_masks",{}).get("item_class")==4 and
                 r.get("source_class_and_masks",{}).get("inventory_type_mask",0)&128)]}
           if include_diagnostic else {}),
        **({"physical_leg_candidates":_physical_leg_trace(physical,supplement["rows"],
                registered,{r["enchant_id"] for r in rows},rejections)}
           if include_diagnostic else {})}

def _addition_contract(root,doc,base):
    """One policy revision, bound to the exact immutable original attachment."""
    contract=_contract(root,doc)
    sid=contract["stage_id"]+"-add-v1024"
    return dict(root=contract["root"],stage_id=sid,stage_version=ADDITION_VERSION,
        inputs={"installed_manifest_sha256":doc["manifest_sha256"],
                "base_registration_sha256":base["registry_sha256"]},
        outputs={"registry":"source/"+sid+".json"})

def _read_registration(doc,contract,*,base=None):
    path=contract["root"]/contract["outputs"]["registry"]
    if not path.exists():return None
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=MAX_BYTES,
         "SUPPLEMENTAL_ENCHANT_ATTACHMENT_SIZE")
    stages.verify_stage(**contract)
    raw=path.read_bytes();registry=json.loads(raw)
    need(registry.get("schema")==VERSION and
         registry.get("installed_manifest_sha256")==doc["manifest_sha256"] and
         registry.get("game_build")==doc["game_build"] and registry.get("simc_revision")==doc["simc_revision"],
         "SUPPLEMENTAL_ENCHANT_ATTACHMENT_SCOPE")
    if base is None:
        need("base_registration_sha256" not in registry,
             "SUPPLEMENTAL_ENCHANT_BASE_SHAPE")
    else:
        need(registry.get("base_registration_sha256")==base["registry_sha256"] and
             registry["physical_source"]==base["registry"]["physical_source"] and
             not ({r["enchant_id"] for r in registry["rows"]}&
                  {r["enchant_id"] for r in base["rows"]}),
             "SUPPLEMENTAL_ENCHANT_ADDITION_BASE_OR_ID_DRIFT")
    # Recheck compact source-owner receipt identity, not raw DB2 on reads.
    ref=registry["physical_source"]
    sid=ref["stage_id"];rel=ref["relative_path"]
    need(re.fullmatch(r"fresh-v583-enchant-join-[a-f0-9]{20}",sid) and
         rel=="source/v583_permanent_join_"+sid.rsplit("-",1)[1]+".json",
         "SUPPLEMENTAL_ENCHANT_ATTACHMENT_SOURCE_PATH")
    stamp=stages._read_receipt(contract["root"]/".stage_receipts"/(sid+".json"))
    need(stamp.get("status")=="COMPLETE" and stamp.get("stage_id")==sid and
         stamp.get("stage_version")=="v583-source-only-join-v1" and
         stamp.get("receipt_sha256")==ref["receipt_sha256"] and
         stamp.get("output_paths")=={"candidate":rel} and
         (contract["root"]/rel).is_file() and not (contract["root"]/rel).is_symlink(),
         "SUPPLEMENTAL_ENCHANT_ATTACHMENT_SOURCE_DRIFT")
    rows=registry["rows"]
    need(type(rows) is list and len({r["enchant_id"] for r in rows})==len(rows) and
         all(r["ui_selectable"] is True and r["verified_fixed_E"]==dict.fromkeys(STATS,0) and
             manifests.valid_sha(r["chmv_budget_receipt_sha256"]) and
             manifests.valid_sha(r["quality_source_sha256"]) and
             type(r["enchant_id"]) is int and r["enchant_id"]>0 and
             type(r["slot"]) is str and
             type(r["simc_token"]) is str and bool(r["simc_token"]) and
             type(r["highest_verified_quality_rank"]) is int and
             r["highest_verified_quality_rank"]>=0 for r in rows) and
         not ({r["enchant_id"] for r in rows}&
              {r["enchant_id"] for r in doc["published_verified_options"]}) and
         set(registry["scroll_item_ids"])=={str(r["enchant_id"]) for r in rows} and
         all(type(v) is int and v>0 for v in registry["scroll_item_ids"].values()),
         "SUPPLEMENTAL_ENCHANT_ATTACHMENT_ROWS")
    return {"registry":registry,"registry_sha256":stages.digest(raw),
            "rows":rows,"supplemental":True}

def read(root,doc):
    return _read_registration(doc,_contract(root,doc))

def optional_read(root,doc):
    try:return read(root,doc)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):return None

def _read_addition(root,doc,base,*,retry_incomplete=False):
    contract=_addition_contract(root,doc,base)
    if retry_incomplete:
        _,receipt=stages._safe_paths(contract["root"],contract["stage_id"],
                                    contract["outputs"])
        if receipt.is_file() and stages._read_receipt(receipt).get("status")=="RUNNING":
            # execute_stage owns exact identity checks and crash recovery.
            return None
    return _read_registration(doc,contract,base=base)

def optional_registrations(root,doc):
    """Separate immutable owners; a bad addition never hides the base."""
    base=optional_read(root,doc)
    if base is None:return []
    if not base["registry"].get("pending_ids"):return [base]
    try:
        addition=_read_addition(root,doc,base)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        addition=None
    return [base]+([addition] if addition is not None else [])

def _refresh_addition(root,doc,base):
    """Reproject the already sealed original source once for this policy.

    Never replace the base receipt or change the old per-item SHA identity.
    Even a zero-addition evaluation may be sealed, to avoid repeatedly
    reading the large original source on subsequent preparations.
    """
    old_pending=base["registry"]["pending_ids"]
    if not old_pending:
        return {"status":"SUPPLEMENTAL_ENCHANTS_REUSED","registered":len(base["rows"]),
                "pending_ids":old_pending,"native_calls":0,"network_calls":0}
    try:
        addition=_read_addition(root,doc,base,retry_incomplete=True)
        status="SUPPLEMENTAL_ENCHANTS_REUSED"
        if addition is None:
            ref=base["registry"]["physical_source"]
            physical=_physical(root,ref)
            registry=project(doc,physical,ref)
            prior={r["enchant_id"] for r in base["rows"]}
            registry["rows"]=[r for r in registry["rows"] if r["enchant_id"] not in prior]
            registry["scroll_item_ids"]={str(r["enchant_id"]):
                registry["scroll_item_ids"][str(r["enchant_id"])] for r in registry["rows"]}
            added={r["enchant_id"] for r in registry["rows"]}
            pending=(set(old_pending)|set(registry["pending_ids"]))-prior-added
            pending-={r["enchant_id"] for r in doc["published_verified_options"]}
            registry["pending_ids"]=sorted(pending)
            registry["base_registration_sha256"]=base["registry_sha256"]
            contract=_addition_contract(root,doc,base)
            raw=(stages.canonical(registry)+"\n").encode("utf8")
            need(len(raw)<=MAX_BYTES,"SUPPLEMENTAL_ENCHANT_ATTACHMENT_SIZE")
            dest=contract["root"]/contract["outputs"]["registry"]
            stages.execute_stage(**contract,execute=lambda:stages._atomic_write(dest,raw),
                validate=lambda files:files["registry"].read_bytes()==raw)
            addition=_read_addition(root,doc,base)
            need(addition is not None,"SUPPLEMENTAL_ENCHANT_ADDITION_NOT_SEALED")
            if addition["rows"]:status="SUPPLEMENTAL_ENCHANTS_REGISTERED"
        return {"status":status,"registered":len(base["rows"])+len(addition["rows"]),
                "pending_ids":addition["registry"]["pending_ids"],"native_calls":0,"network_calls":0}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        # Retain published old rows and report only the addition as pending.
        return {"status":"SUPPLEMENTAL_ENCHANTS_PENDING","registered":len(base["rows"]),
                "pending_ids":old_pending,"reason":str(exc).split(":",1)[0][:150],
                "native_calls":0,"network_calls":0}

def _physical_ref(root,doc,source):
    stage=(source or {}).get("source_stage")
    if not stage:
        # Existing partial install's recovered registration owns its
        # exact physical source. Do not scan arbitrary recent files.
        recovered=manifests.read_recovered_enchant_registration(root,doc)
        need(recovered is not None,"SUPPLEMENTAL_ENCHANT_SOURCE_PENDING")
        ref=recovered["registry"]["physical_source"]
    else:
        ref={"stage_id":stage["stage_id"],"relative_path":stage["output_paths"]["candidate"],
             "receipt_sha256":stage["receipt_sha256"]}
    return ref

def diagnose(root,doc,source=None,*,existing_registrations=None):
    """Explicit read-only explanation of an empty leg menu; no new approval."""
    base=sorted(r["enchant_id"] for r in doc["published_verified_options"]
                if r.get("slot")=="legs")
    result={"schema":"v1003_supplemental_enchant_diagnostic_v1",
            "installed_manifest_sha256":doc["manifest_sha256"],
            "published_base_leg_ids":base,"native_calls":0,"network_calls":0}
    try:
        registrations=(existing_registrations if existing_registrations is not None
                       else optional_registrations(root,doc))
        installed=sorted(r["enchant_id"] for item in registrations for r in item["rows"]
                         if r.get("slot")=="legs")
        result["published_supplemental_leg_ids"]=installed
        result["attachment_present"]=bool(registrations)
        ref=(registrations[0]["registry"]["physical_source"] if registrations
             else _physical_ref(root,doc,source))
        projected=project(doc,_physical(root,ref),ref,include_diagnostic=True)
        return {**result,"status":"SOURCE_DIAGNOSTIC_COMPLETE",
                "projected_leg_ids":sorted(r["enchant_id"] for r in projected["rows"]
                                           if r.get("slot")=="legs"),
                "leg_candidates":projected["leg_candidates"],
                "physical_leg_candidates":projected["physical_leg_candidates"]}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        reason=str(exc).split(":",1)[0]
        return {**result,"status":"SOURCE_DIAGNOSTIC_PENDING",
                "reason":reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                               else "EXACT_SOURCE_OR_ATTACHMENT_UNAVAILABLE"}

def refresh(root,doc,source):
    try:
        manifests.verify_fresh_installed_environment(doc)
        contract=_contract(root,doc)
        old=read(root,doc)
        if old is not None:
            return _refresh_addition(root,doc,old)
        root=contract["root"]
        ref=_physical_ref(root,doc,source)
        physical=_physical(root,ref)
        registry=project(doc,physical,ref)
        if not registry["rows"]:
            pending=set(registry["pending_ids"])
            highest=physical.get("additional_dps_gear_highest_source_rank_candidate_ids")
            roster_known=(type(highest) is list and
                all(type(eid) is int and eid>0 for eid in highest) and
                len(set(highest))==len(highest) and
                physical.get("additional_dps_gear_highest_source_rank_candidate_count")==len(highest))
            if roster_known:
                pending.update(set(highest)-{r["enchant_id"] for r in
                                            doc["published_verified_options"]})
            # An empty classifier result is not an empty verified source roster.
            # Never display a missing/legacy roster as completed coverage.
            not_required=roster_known and not pending
            return {"status":("SUPPLEMENTAL_ENCHANTS_NOT_REQUIRED" if not_required else
                              "SUPPLEMENTAL_ENCHANTS_PENDING"),
                    "reason":("NO_ADDITIONAL_UNREGISTERED_CANDIDATES" if not_required else
                              "SUPPLEMENTAL_ENCHANT_NO_EXACT_OPTIONS" if pending else
                              "SUPPLEMENTAL_ENCHANT_HIGHEST_SOURCE_ROSTER_UNAVAILABLE"),
                    "registered":0,"pending_ids":sorted(pending),"native_calls":0,"network_calls":0}
        raw=(stages.canonical(registry)+"\n").encode("utf8")
        need(len(raw)<=MAX_BYTES,"SUPPLEMENTAL_ENCHANT_ATTACHMENT_SIZE")
        dest=root/contract["outputs"]["registry"]
        stages.execute_stage(**contract,execute=lambda:stages._atomic_write(dest,raw),
            validate=lambda files:files["registry"].read_bytes()==raw)
        return {"status":"SUPPLEMENTAL_ENCHANTS_REGISTERED","registered":len(registry["rows"]),
                "pending_ids":registry["pending_ids"],"native_calls":0,"network_calls":0}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        return {"status":"SUPPLEMENTAL_ENCHANTS_PENDING","reason":str(exc).split(":",1)[0][:150],
                "registered":0,"native_calls":0,"network_calls":0}

def refresh_snapshot(sessions_root,build,digest,snapshot):
    try:
        root=pathlib.Path(sessions_root)/"_fresh_season_sources"/("wago_"+build)
        path=root/"fresh_source"/("v212_installed_"+digest[:20]+".json")
        if not path.is_file() or path.is_symlink():return {}
        doc,_=manifests.read_json(path)
        need(doc["manifest_sha256"]==digest and doc["game_build"]==build,
             "SUPPLEMENTAL_ENCHANT_INSTALL_DRIFT")
        return refresh(root,doc,(snapshot or {}).get("fresh_permanent_enchant_item_source"))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):return {}
