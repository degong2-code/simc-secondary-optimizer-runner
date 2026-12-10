#!/usr/bin/env python3
"""v167: one replaceable, small season gear DB for product input and previews.

From v166 saved evidence only. No HTTP, Native SimC, WCL or old item DB.
Offers IDs/names for current candidates; does not change any user scenario,
session identity, static-L cache, gear options or v139/v098 profiles.
Unverified tier and weapon rows are deliberately NOT auto-selected.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

SCHEMA = "v167_product_season_gear_db_v1"
SOURCE_SCHEMA = "v166_current_season_product_gear_db_v1"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data" / "current_season_product_gear_db.json"
MAX_BYTES = 2_000_000
CATEGORIES = (
    "trinket", "special_effect_gear_candidate", "selectable_stat_craft",
    "plain_representative_candidate"
)
# Retail inventory type to unambiguous SimC equipment slot. Ring, weapon and
# two-hand slots cannot safely be guessed from InventoryType alone.
SLOTS = {
    1: "head", 2: "neck", 3: "shoulders", 5: "chest",
    6: "waist", 7: "legs", 8: "feet", 9: "wrists",
    10: "hands", 16: "back"
}
ARMOR_SUBCLASS = {"cloth": 1, "leather": 2, "mail": 3, "plate": 4}
# Only true armor slots need the matching subclass; neck/cloak/rings do not.
ARMOR_SLOTS = frozenset(("head","shoulders","chest","waist","legs",
                         "feet","wrists","hands"))
COMMON_SLOTS = frozenset(("neck","back"))
REPRESENTATIVE_SLOTS = frozenset(("neck","back","wrists","waist","feet"))
# ItemSlot 12 is a trinket in Retail; never map it to a nontrinket name.
TRINKET_INVENTORY_TYPE = 12

class GearBlocked(ValueError):
    pass

def need(condition, reason):
    if not condition:
        raise GearBlocked(reason)

def required_effect_options(row):
    """Validate and copy the already proven option, never discover an effect.

    A context-free option marker without its exact option is not a usable
    variant. Untagged ordinary/direct rows keep their existing shape.
    """
    import re
    tagged=row.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION"
    if not tagged and "required_options" not in row:
        return {}
    options=row.get("required_options")
    need(tagged and row.get("category")=="special_effect_gear_candidate" and
         type(options) is dict and set(options)=={"bonus_id"} and
         type(options["bonus_id"]) is str and
         re.fullmatch(r"[1-9][0-9]{0,9}",options["bonus_id"]) is not None,
         "PRODUCT_REQUIRED_EFFECT_OPTION_INVALID")
    return dict(options)


def read(path=DEFAULT):
    path = Path(path)
    need(path.is_file() and 0 < path.stat().st_size <= MAX_BYTES,
         "SEASON_PRODUCT_DB_MISSING_OR_TOO_LARGE")
    return validate(json.loads(path.read_text(encoding="utf8")))

def from_v166(source):
    need(type(source) is dict and
         source.get("schema") == SOURCE_SCHEMA and
         source.get("status") == "COMPACT_CANDIDATE_DB_WITH_PENDING_GAPS" and
         source.get("no_old_catalog_seed") is True and
         source.get("native_calls") == 0,
         "REAL_V166_SOURCE_REQUIRED")
    rows = source.get("current_candidates")
    # A fresh season may have only WSE-conditional physical candidates.
    # Keep them internal while the public current-candidate list is empty.
    pending_count=source.get("internal_conditional_mplus_plain_count",0)
    need(type(rows) is list and
         len(rows) == source.get("current_candidate_count") and
         len(rows) <= 2000 and
         (bool(rows) or type(pending_count) is int and pending_count>0),
         "CURRENT_ITEM_COUNT_MISMATCH")
    result = []
    for entry in rows:
        need(type(entry) is dict and
             entry.get("selection_evidence") == "CURRENT_CANDIDATE" and
             entry.get("category") in CATEGORIES,
             "ONLY_CURRENT_SEASON_ROLE_CANDIDATES_ALLOWED")
        iid = entry.get("item_id")
        inventory_type = entry.get("slot")
        name = entry.get("name")
        cls = entry.get("class_id")
        sub = entry.get("subclass_id")
        need(type(iid) is int and iid > 0 and
             type(inventory_type) is int and inventory_type > 0 and
             type(cls) is int and cls in (2,4) and
             type(sub) is int and sub >= 0 and
             type(name) is str and 0 < len(name) <= 200,
             "PRODUCT_ITEM_METADATA_INVALID")
        if entry["category"] == "trinket":
            need(inventory_type == TRINKET_INVENTORY_TYPE,
                 "TRINKET_SLOT_MISMATCH")
        else:
            need(inventory_type != TRINKET_INVENTORY_TYPE,
                 "NONTRINKET_SLOT_MISMATCH")
        result.append({
            "item_id": iid, "name": name, "category": entry["category"],
            "inventory_type": inventory_type, "class_id": cls,
            "subclass_id": sub,
            "allowed_class_mask": entry.get("allowed_class_mask"),
            "stat_modifier_codes": entry.get("stat_modifier_codes"),
            "item_set_id": entry.get("item_set_id", 0),
            "slot_hint": SLOTS.get(inventory_type),
            "source_kinds": entry.get("source_kinds", []),
            "source_evidence":entry.get("source_evidence", []),
        })
    result.sort(key=lambda x:x["item_id"])
    pending=source.get("internal_conditional_mplus_plain_candidates",[])
    need(type(pending) is list and len(pending)<=2000 and
         len(pending)==source.get("internal_conditional_mplus_plain_count",
                                 len(pending)),
         "CONDITIONAL_MPLUS_SOURCE_COUNT_INVALID")
    internal=[]; seen={r["item_id"] for r in result}
    for entry in pending:
        need(type(entry) is dict
             and entry.get("selection_evidence")==
                 "CONDITIONAL_SEASON_NOT_ESTABLISHED"
             and entry.get("category")=="plain_representative_candidate"
             and entry.get("direct_item_effect_record") is False
             and entry.get("item_set_id")==0
             and type(entry.get("item_id")) is int
             and entry["item_id"]>0 and entry["item_id"] not in seen
             and type(entry.get("slot")) is int and entry["slot"]>0
             and entry["slot"]!=12
             and type(entry.get("class_id")) is int
             and entry["class_id"] in (2,4)
             and type(entry.get("subclass_id")) is int
             and type(entry.get("source_evidence")) is list
             and any(e.get("source")=="mplus_journal"
                 and e.get("display_season_id")==source.get("display_season_id")
                 and type(e.get("journal_encounter_id")) is int
                 and e["journal_encounter_id"]>0
                 and type(e.get("journal_instance_id")) is int
                 and e["journal_instance_id"]>0
                 for e in entry["source_evidence"]),
             "CONDITIONAL_MPLUS_SOURCE_NOT_JUSTIFIED")
        seen.add(entry["item_id"])
        internal.append({
            "item_id":entry["item_id"],"name":entry["name"],
            "category":"plain_representative_candidate",
            "inventory_type":entry["slot"],
            "class_id":entry["class_id"],"subclass_id":entry["subclass_id"],
            "allowed_class_mask":entry["allowed_class_mask"],
            "stat_modifier_codes":entry["stat_modifier_codes"],
            "item_set_id":0,
            "source_kinds":entry["source_kinds"],
            "source_evidence":entry["source_evidence"],
            "provisional_mplus_world_state_only":True,
            "season_membership_verified":False,"ui_selectable":False})
    internal.sort(key=lambda x:x["item_id"])
    # Separate internal G-only generic necks from all user equipment choices.
    # These were v165 effect-free same-build/expansion source rows, not
    # certified obtainable items. A newer SimC and Native must accept them.
    necks=source.get("internal_source_only_plain_neck_candidates",[])
    need(type(necks) is list and len(necks)<=2000
         and len(necks)==source.get("internal_source_only_plain_neck_count",
                                  len(necks)),
         "SOURCE_ONLY_NECK_COUNT_INVALID")
    internal_necks=[]
    for entry in necks:
        need(type(entry) is dict
             and type(entry.get("item_id")) is int
             and entry["item_id"]>0 and entry["item_id"] not in seen
             and entry.get("slot")==2 and entry.get("class_id")==4
             and type(entry.get("subclass_id")) is int
             and entry["subclass_id"]>=0
             and entry.get("category")=="plain_representative_candidate"
             and entry.get("selection_evidence")==
                "CONDITIONAL_SEASON_NOT_ESTABLISHED"
             and entry.get("direct_item_effect_record") is False
             and entry.get("item_set_id")==0
             and entry.get("source_expansion_id")==source["expansion_id"]
             and entry.get("internal_generic_G_only") is True
             and entry.get("user_selectable_candidate") is False
             and type(entry.get("source_kinds")) is list
             and bool(entry["source_kinds"])
             and type(entry.get("source_evidence")) is list
             and bool(entry["source_evidence"]),
             "SOURCE_ONLY_NECK_ORIGIN_OR_ROLE_INVALID")
        seen.add(entry["item_id"])
        internal_necks.append({
            "item_id":entry["item_id"],"name":entry["name"],
            "category":"plain_representative_candidate",
            "inventory_type":2,"class_id":4,
            "subclass_id":entry["subclass_id"],
            "allowed_class_mask":entry["allowed_class_mask"],
            "stat_modifier_codes":entry["stat_modifier_codes"],
            "item_set_id":0,
            "source_kinds":entry["source_kinds"],
            "source_evidence":entry["source_evidence"],
            "source_expansion_id":entry["source_expansion_id"],
            "internal_generic_G_only":True,
            "season_membership_verified":False,
            "ui_selectable":False})
    rings=source.get("internal_source_only_plain_ring_candidates",[])
    need(type(rings) is list and len(rings)<=2000
         and len(rings)==source.get("internal_source_only_plain_ring_count",
                                   len(rings)),
         "SOURCE_ONLY_RING_COUNT_INVALID")
    internal_rings=[]
    for entry in rings:
        need(type(entry) is dict
             and type(entry.get("item_id")) is int
             and entry["item_id"]>0 and entry["item_id"] not in seen
             and entry.get("slot")==11 and entry.get("class_id")==4
             and type(entry.get("subclass_id")) is int
             and entry["subclass_id"]>=0
             and entry.get("category")=="plain_representative_candidate"
             and entry.get("selection_evidence")==
                "CONDITIONAL_SEASON_NOT_ESTABLISHED"
             and entry.get("direct_item_effect_record") is False
             and entry.get("item_set_id")==0
             and entry.get("source_expansion_id")==source["expansion_id"]
             and entry.get("internal_generic_G_only") is True
             and entry.get("user_selectable_candidate") is False
             and type(entry.get("source_kinds")) is list
             and bool(entry["source_kinds"])
             and type(entry.get("source_evidence")) is list
             and bool(entry["source_evidence"]),
             "SOURCE_ONLY_RING_ORIGIN_OR_ROLE_INVALID")
        seen.add(entry["item_id"])
        internal_rings.append({
            "item_id":entry["item_id"],"name":entry["name"],
            "category":"plain_representative_candidate",
            "inventory_type":11,"class_id":4,
            "subclass_id":entry["subclass_id"],
            "allowed_class_mask":entry["allowed_class_mask"],
            "stat_modifier_codes":entry["stat_modifier_codes"],
            "item_set_id":0,
            "source_kinds":entry["source_kinds"],
            "source_evidence":entry["source_evidence"],
            "source_expansion_id":entry["source_expansion_id"],
            "internal_generic_G_only":True,
            "season_membership_verified":False,
            "ui_selectable":False})
    summary = {
        "schema": SCHEMA, "status": "CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
        "season_build": source["season_build"],
        "expansion_id": source["expansion_id"],
        "db2_display_season_id": source["display_season_id"],
        "item_count": len(result),
        "role_counts": dict(sorted(Counter(x["category"] for x in result).items())),
        "items": result,
        "internal_conditional_mplus_plain_candidates":internal,
        "internal_conditional_mplus_plain_count":len(internal),
        "internal_source_only_plain_neck_candidates":internal_necks,
        "internal_source_only_plain_neck_count":len(internal_necks),
        "internal_source_only_plain_ring_candidates":internal_rings,
        "internal_source_only_plain_ring_count":len(internal_rings),
        "source_ring_role_scope_counts":
            source.get("source_ring_role_scope_counts",{}),
        "source_neck_role_scope_counts":
            source.get("source_neck_role_scope_counts",{}),
        "conditional_ids_excluded": source.get("conditional_count"),
        "consumable_budget_source_mode": source.get(
            "consumable_budget_source_mode","LEGACY_UNRECORDED_SOURCE_MODE"),
        "J_F_NUMERIC_AUTHENTICATION_NOT_IN_GEAR_COLLECTOR": True,
        "no_old_catalog_seed": True,
        "not_certified": {
            "simc_item_effects": True, "tier_four_set": True,
            "full_mplus_world_state": True,
            "representative_physical_profile": True,
        },
        "new_api_calls": 0, "new_native_calls": 0
    }
    return validate(summary)

def validate(payload):
    need(type(payload) is dict and
         payload.get("schema") == SCHEMA and
         payload.get("status") == "CURRENT_SEASON_CANDIDATE_SELECTION_ONLY"
         and payload.get("no_old_catalog_seed") is True and
         payload.get("new_native_calls") == 0 and
         payload.get("new_api_calls") == 0,
         "PRODUCT_SEASON_DB_STATUS_INVALID")
    items = payload.get("items")
    need(type(items) is list and
         type(payload.get("item_count")) is int and
         len(items) == payload["item_count"] <= 2000 and
         (bool(items) or payload.get(
             "internal_conditional_mplus_plain_count",0)>0),
         "PRODUCT_SEASON_DB_COUNT_INVALID")
    ids = set()
    for x in items:
        need(type(x) is dict and
             type(x.get("item_id")) is int and x["item_id"] > 0
             and x["item_id"] not in ids
             and x.get("category") in CATEGORIES
             and type(x.get("name")) is str
             and type(x.get("inventory_type")) is int,
             "PRODUCT_SEASON_ITEM_INVALID")
        ids.add(x["item_id"])
        required_effect_options(x)
        evidence=x.get("source_evidence",[])
        need(type(evidence) is list and len(evidence)<=64 and
             all(type(r) is dict and
                 type(r.get("source")) is str and
                 r["source"] in (
                     "raid_journal","mplus_journal",
                     "selectable_stat_craft","localbots_delve_pool",
                     "crafted_fixed_gear")
                 and all(k in (
                     "source","season_evidence","display_season_id",
                     "world_state_expression_id","journal_encounter_id",
                     "journal_instance_id","challenge_mode_id",
                     "expansion_id","active_rotation_display_season_id") for k in r)
                 for r in evidence),
             "PRODUCT_SOURCE_EVIDENCE_INVALID")
        # Older already-sealed v166 catalogs contain source kinds but not
        # per-item DB2 conditions. Keep them as UNKNOWN provenance rather
        # than inventing evidence or rejecting compatible old source data.
        if evidence:
            need({r["source"] for r in evidence}==
                 set(x.get("source_kinds",[])),
                 "PRODUCT_SOURCE_EVIDENCE_KINDS_DISAGREE")
        if x["category"] == "trinket":
            need(x["inventory_type"] == TRINKET_INVENTORY_TYPE,
                 "PRODUCT_TRINKET_SLOT")
        else:
            need(x["inventory_type"] != TRINKET_INVENTORY_TYPE,
                 "PRODUCT_OTHER_SLOT")
    need(dict(sorted(Counter(x["category"] for x in items).items())) ==
         payload.get("role_counts"), "PRODUCT_ROLE_COUNTS_INVALID")
    pending=payload.get("internal_conditional_mplus_plain_candidates",[])
    need(type(pending) is list
         and len(pending)==payload.get("internal_conditional_mplus_plain_count",
                                       len(pending))
         and len(pending)<=2000,
         "PRODUCT_INTERNAL_MPLUS_SOURCE_COUNT_INVALID")
    for x in pending:
        ev=x.get("source_evidence",[]) if type(x) is dict else []
        need(type(x) is dict and type(x.get("item_id")) is int
             and x["item_id"]>0 and x["item_id"] not in ids
             and type(x.get("inventory_type")) is int
             and x["inventory_type"]!=12
             and x.get("category")=="plain_representative_candidate"
             and x.get("item_set_id")==0
             and x.get("provisional_mplus_world_state_only") is True
             and x.get("season_membership_verified") is False
             and x.get("ui_selectable") is False and type(ev) is list
             and any(type(e) is dict
                 and e.get("source")=="mplus_journal"
                 and e.get("display_season_id")==
                     payload.get("db2_display_season_id")
                 and type(e.get("journal_encounter_id")) is int
                 and e["journal_encounter_id"]>0
                 and type(e.get("journal_instance_id")) is int
                 and e["journal_instance_id"]>0 for e in ev),
             "PRODUCT_INTERNAL_MPLUS_SOURCE_NOT_PENDING")
        ids.add(x["item_id"])
    generic_necks=payload.get("internal_source_only_plain_neck_candidates",[])
    need(type(generic_necks) is list and len(generic_necks)<=2000
         and len(generic_necks)==payload.get(
            "internal_source_only_plain_neck_count",len(generic_necks)),
         "PRODUCT_INTERNAL_SOURCE_NECK_COUNT_INVALID")
    for x in generic_necks:
        ev=x.get("source_evidence",[]) if type(x) is dict else []
        need(type(x) is dict and type(x.get("item_id")) is int
             and x["item_id"]>0 and x["item_id"] not in ids
             and x.get("inventory_type")==2 and x.get("class_id")==4
             and x.get("item_set_id")==0
             and x.get("category")=="plain_representative_candidate"
             and x.get("source_expansion_id")==payload.get("expansion_id")
             and x.get("internal_generic_G_only") is True
             and x.get("season_membership_verified") is False
             and x.get("ui_selectable") is False
             and type(ev) is list and bool(ev)
             and type(x.get("source_kinds")) is list
             and {e.get("source") for e in ev}==set(x["source_kinds"]),
             "PRODUCT_INTERNAL_SOURCE_NECK_NOT_JUSTIFIED")
        ids.add(x["item_id"])
    generic_rings=payload.get("internal_source_only_plain_ring_candidates",[])
    need(type(generic_rings) is list and len(generic_rings)<=2000
         and len(generic_rings)==payload.get(
             "internal_source_only_plain_ring_count",len(generic_rings)),
         "PRODUCT_INTERNAL_SOURCE_RING_COUNT_INVALID")
    for x in generic_rings:
        ev=x.get("source_evidence",[]) if type(x) is dict else []
        need(type(x) is dict and type(x.get("item_id")) is int
             and x["item_id"]>0 and x["item_id"] not in ids
             and x.get("inventory_type")==11 and x.get("class_id")==4
             and x.get("item_set_id")==0
             and x.get("category")=="plain_representative_candidate"
             and x.get("source_expansion_id")==payload.get("expansion_id")
             and x.get("internal_generic_G_only") is True
             and x.get("season_membership_verified") is False
             and x.get("ui_selectable") is False
             and type(ev) is list and bool(ev)
             and type(x.get("source_kinds")) is list
             and {e.get("source") for e in ev}==set(x["source_kinds"]),
             "PRODUCT_INTERNAL_SOURCE_RING_NOT_JUSTIFIED")
        ids.add(x["item_id"])
    ring_counters=payload.get("source_ring_role_scope_counts",{})
    need(type(ring_counters) is dict and len(ring_counters)<=30
         and all(type(k) is str and type(v) is int
                 and 0<=v<=30000 for k,v in ring_counters.items()),
         "PRODUCT_SOURCE_RING_DIAGNOSTIC_INVALID")
    counters=payload.get("source_neck_role_scope_counts",{})
    need(type(counters) is dict and len(counters)<=30
         and all(type(k) is str and type(v) is int
                 and 0<=v<=30000 for k,v in counters.items()),
         "PRODUCT_SOURCE_NECK_DIAGNOSTIC_INVALID")
    need(payload.get("not_certified", {}).get("tier_four_set") is True and
         payload["not_certified"].get("simc_item_effects") is True,
         "PRODUCT_EFFECT_OR_TIER_OVERCLAIM")
    return payload

def existing_effect_option_extension(old,new):
    """Only augment an already admitted identical physical special item.

    This is not a permission to replace a conflicting option or role.
    Acquisition metadata can be refreshed independently by the sealed owner.
    """
    if (type(old) is not dict or type(new) is not dict or
            old.get("category")!="special_effect_gear_candidate" or
            new.get("category")!=old.get("category") or
            old.get("required_options") is not None or
            new.get("season_list_basis")!="SEALED_CONTEXT_FREE_EFFECT_OPTION"):
        return False
    if not all(old.get(k)==new.get(k) for k in (
            "item_id","inventory_type","class_id","subclass_id",
            "allowed_class_mask","stat_modifier_codes","item_set_id","slot_hint")):
        return False
    return bool(required_effect_options(new))


def effect_option_rows(base,review,source_rows,*,pending=None,direct_source_items=()):
    """Derive selected-only rows from sealed source review, not ordinary G.

    Single unconditional effect-only list, physical source and exact journal
    membership are required. Unresolved alternatives remain pending.
    """
    import re
    import v165_current_season_gear_pool as pool
    validate(base)
    old={r["item_id"]:r for r in base["items"]}
    rows={r["item_id"]:r for r in source_rows}
    result=[]
    def defer(iid,reason):
        if pending is not None:pending.append({"item_id":iid,"reason":reason})
    for option in review.get("effect_option_candidates",[]):
        iid=option["item_id"]
        row=rows.get(iid)
        if row is None or row.get("direct_item_effect_record") is not False:
            defer(iid,"NO_SCOPED_INDIRECT_PHYSICAL_ROW");continue
        meta=row.get("physical_metadata") or {}
        required=option.get("required_options") or {}
        if (set(required)!={"bonus_id"} or
                type(required["bonus_id"]) is not str or
                re.fullmatch(r"[1-9][0-9]{0,9}",required["bonus_id"]) is None or
                len(option.get("bonus_effects",[]))!=1 or
                option["bonus_effects"][0].get("bonus_id")!=int(required["bonus_id"])):
            defer(iid,"EFFECT_OPTION_NOT_SINGLE_EXACT_LIST");continue
        if (meta.get("class_id") not in (2,4) or
                type(meta.get("subclass_id")) is not int or meta["subclass_id"]<0 or
                type(meta.get("allowed_class_mask")) is not int or
                meta["allowed_class_mask"]==0 or
                type(meta.get("stat_modifier_codes")) is not list or
                meta.get("item_set_id")!=0 or
                row.get("slot") not in pool.SPECIAL_INVENTORY_TYPES):
            defer(iid,"PHYSICAL_METADATA_OR_SET_ROLE_UNRESOLVED");continue
        if row.get("conflicting_source_occurrences"):
            defer(iid,"CONFLICTING_SEASON_OCCURRENCES");continue
        if iid in old and old[iid]["category"]!="plain_representative_candidate":
            defer(iid,"EXISTING_ROLE_REQUIRES_MERGE");continue
        if iid in old and old[iid]["inventory_type"]!=row["slot"]:
            defer(iid,"EXISTING_PHYSICAL_SLOT_CONFLICT");continue
        sid=base["db2_display_season_id"]
        origins=[o for o in row.get("acquisition_sources",[])
                 if (pool._journal_origin_current(o,sid,raid=True)
                     and meta.get("expansion_id")==base["expansion_id"])
                 or pool._journal_origin_current(o,sid,raid=False)]
        if not origins:
            defer(iid,"CURRENT_JOURNAL_MEMBERSHIP_UNRESOLVED");continue
        evidence=[{k:o[k] for k in ("source","season_evidence","display_season_id",
            "world_state_expression_id","journal_encounter_id","journal_instance_id",
            "challenge_mode_id","expansion_id","active_rotation_display_season_id")
            if k in o} for o in origins]
        result.append({"item_id":iid,"name":row["name"],
            "category":"special_effect_gear_candidate","inventory_type":row["slot"],
            "class_id":meta["class_id"],"subclass_id":meta["subclass_id"],
            "allowed_class_mask":meta["allowed_class_mask"],
            "stat_modifier_codes":meta["stat_modifier_codes"],"item_set_id":0,
            "slot_hint":SLOTS.get(row["slot"]),
            "source_kinds":sorted({o["source"] for o in evidence}),
            "source_evidence":evidence,"required_options":dict(required),
            "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION"})
    # A direct base effect and a bonus-added effect are independent source
    # relationships. The previous indirect-only join lost the second one.
    # Reuse the already authenticated same-build pool and context-free proof;
    # do not invent a bonus from a name, tooltip, or a different item.
    direct={r["item_id"]:r for r in direct_source_items
            if r.get("direct_item_effect_record") is True and
               r.get("category")=="special_effect_gear_candidate" and
               r.get("season_selection")=="CURRENT_CANDIDATE" and
               r.get("user_selectable_candidate") is True}
    existing_ids={r["item_id"] for r in result}
    resolved={r["item_id"]:r for r in review.get("context_free_effect_bonus_candidates",[])}
    for item in review.get("items",[]):
        iid=item["item_id"]
        source=direct.get(iid)
        original=old.get(iid)
        if (source is None or original is None or iid in existing_ids or
                original.get("category")!="special_effect_gear_candidate" or
                original.get("required_options") is not None):
            continue
        if (source.get("inventory_type")!=original.get("inventory_type") or
                source.get("item_set_id")!=0 or original.get("item_set_id")!=0 or
                original.get("inventory_type") not in pool.SPECIAL_INVENTORY_TYPES):
            defer(iid,"DIRECT_EFFECT_PHYSICAL_VARIANT_UNRESOLVED");continue
        sid=base["db2_display_season_id"]
        if not any((pool._journal_origin_current(o,sid,raid=True) and
                     source.get("expansion_id")==base["expansion_id"]) or
                   pool._journal_origin_current(o,sid,raid=False) or
                   pool._rotation_special_origin_current(o,sid)
                   for o in original.get("source_evidence",[])):
            defer(iid,"DIRECT_EFFECT_CURRENT_JOURNAL_MEMBERSHIP_UNRESOLVED");continue
        proof=resolved.get(iid) or {}
        bonuses=proof.get("bonus_ids",[])
        witnesses=proof.get("bonus_effects",[])
        if (proof.get("source_basis")!="DIRECT_ROOT_CONTEXT_FREE_EFFECT_ONLY_LISTS" or
                proof.get("variant_source_conditions_resolved") is not True or
                len(bonuses)!=1 or type(bonuses[0]) is not int or bonuses[0]<=0 or
                len(witnesses)!=1 or witnesses[0].get("bonus_id")!=bonuses[0] or
                not witnesses[0].get("item_effect_ids") or not witnesses[0].get("roots") or
                item.get("bonus_effects")!=[{k:v for k,v in witnesses[0].items() if k!="roots"}]):
            defer(iid,"DIRECT_EFFECT_OPTION_NOT_SINGLE_EXACT_LIST");continue
        enriched={**original,"season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
                  "required_options":{"bonus_id":str(bonuses[0])}}
        need(existing_effect_option_extension(original,enriched),
             "DIRECT_EFFECT_OPTION_PHYSICAL_IDENTITY_DRIFT")
        result.append(enriched)
    return sorted(result,key=lambda r:r["item_id"])


def merge_effect_option_rows(base,rows):
    """Create a selectable view; keep original installed catalog immutable."""
    import copy
    validate(base)
    merged=copy.deepcopy(base)
    indexed={r["item_id"]:r for r in merged["items"]}
    for row in rows:
        iid=row["item_id"]
        need(row.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION" and
             row.get("category")=="special_effect_gear_candidate" and
             (iid not in indexed or indexed[iid]["category"]=="plain_representative_candidate" or
              (existing_effect_option_extension(indexed[iid],row) and
               {k:v for k,v in row.items() if k not in ("required_options","season_list_basis")}==
               {k:v for k,v in indexed[iid].items() if k not in ("required_options","season_list_basis")})),
             "EFFECT_OPTION_OVERLAY_ROLE_CONFLICT")
        indexed[iid]=copy.deepcopy(row)
    merged["items"]=sorted(indexed.values(),key=lambda r:r["item_id"])
    merged["item_count"]=len(indexed)
    merged["role_counts"]=dict(sorted(Counter(r["category"] for r in merged["items"]).items()))
    ids={r["item_id"] for r in rows}
    for key,count in (("internal_conditional_mplus_plain_candidates","internal_conditional_mplus_plain_count"),
                      ("internal_source_only_plain_neck_candidates","internal_source_only_plain_neck_count"),
                      ("internal_source_only_plain_ring_candidates","internal_source_only_plain_ring_count")):
        if key in merged:
            merged[key]=[r for r in merged[key] if r["item_id"] not in ids]
            merged[count]=len(merged[key])
    return validate(merged)


def equipment_primary_armor_compatibility(row):
    """Display-only exclusion on positive source evidence, not BiS ranking.

    An absent primary code on a proc/secondary-only trinket proves nothing.
    Keep unknowns visible until a reliable specialization/role source exists.
    Do not mutate or discard the original source catalog.
    """
    import v143_specialization_contracts as specs
    import v169_source_first_representative_stage as representative
    import v245_db2_first_tier_discovery as tier
    mask=row.get("allowed_class_mask")
    raw_codes=row.get("stat_modifier_codes")
    primary_codes=representative.PRIMARY_STAT_CODES
    observed=(set(raw_codes)&set().union(*primary_codes.values())
              if type(raw_codes) is list and all(type(x) is int for x in raw_codes)
              else set())
    slot=row.get("inventory_type")
    armor=slot in (1,3,5,6,7,8,9,10,20)
    eligible=[]
    for key,contract in sorted(specs.CONTRACTS.items()):
        cls=key.split("/")[0]
        class_bit=1<<(tier.CLASS_IDS[cls]-1)
        if type(mask) is int and mask not in (-1,0) and not mask&class_bit:
            continue
        if armor and row.get("class_id")==4 and type(row.get("subclass_id")) is int and row["subclass_id"] in (1,2,3,4):
            if row["subclass_id"]!=ARMOR_SUBCLASS[contract["family"]]:
                continue
        # Selectable craft primary is determined by the crafted variant,
        # not a fixed base item's provisional stat metadata.
        if row.get("category")!="selectable_stat_craft" and observed and not observed&primary_codes[contract["primary"]]:
            continue
        if not representative.weapon_subclass_compatible(key,row):
            continue
        eligible.append(key)
    return {"compatible_dps_specs":eligible,
            "spec_role_source_verified":False,
            "primary_source_observed":bool(observed)}


def public_options(payload, *, official_names=None, loot_spec_sources=None):
    """Selection-only public roles. Plain equipment remains an internal DB input."""
    db = validate(payload)
    visible = ("trinket","special_effect_gear_candidate","selectable_stat_craft")
    choices = {key: [] for key in visible}
    # Source-proven display-only Korean translations. Never modify ID/role/budget.
    import v332_blizzard_ko_item_labels as labels_ko
    eligible = {x["item_id"] for x in db["items"] if x["category"] in
                ("trinket","special_effect_gear_candidate")}
    korean = labels_ko.installed_names(db["season_build"], eligible)
    if official_names is not None:
        possible={r["item_id"] for r in db["items"]}
        need(type(official_names) is dict and all(
            type(item_id) is int and item_id in possible
            and type(name) is str and 0<len(name)<=200
            for item_id,name in official_names.items()),
            "OFFICIAL_NAMES_NOT_BOUND_TO_SEASON_ITEMS")
        korean.update({i:name for i,name in official_names.items()
                       if i in possible})
    for x in db["items"]:
        if x["category"] not in choices:
            continue
        choices[x["category"]].append({
            "item_id": x["item_id"],
            "name": x["name"],
            **({"name_ko":korean[x["item_id"]]} if x["item_id"] in korean else {}),
            "inventory_type": x["inventory_type"],
            "slot_hint": x["slot_hint"],
            # ItemClass and subclass are current-season source metadata;
            # UI selects a deterministic compatible crafted base privately.
            "class_id": x["class_id"],
            "subclass_id": x["subclass_id"],
            "season_list_basis": x.get("season_list_basis"),
            **({"required_options":dict(x["required_options"])} if "required_options" in x else {}),
            **equipment_primary_armor_compatibility(x)
        })
    for rows in choices.values():
        rows.sort(key=lambda x:(x["name"].casefold(), x["item_id"]))
    if loot_spec_sources is not None:
        from v737_trinket_loot_spec_source import annotate_trinkets
        annotate_trinkets(choices["trinket"],db["season_build"],loot_spec_sources)
    # Stable contract metadata, not a new equipment recommendation.
    import v143_specialization_contracts as specs
    weapon_forms={"/".join(key.split("/")):specs.lookup(*key.split("/"))["weapon_form"]
                  for key in sorted(specs.CONTRACTS)}
    return {
        "schema": SCHEMA,
        "status": db["status"],
        "season_build": db["season_build"],
        "choices": choices,
        "weapon_forms": weapon_forms,
        "selected_slot_inventory": specs.public_selected_slot_inventory(),
        "count": db["item_count"],
        "manual_exact_id_allowed": False,
        "manual_exact_id_exception": "CRAFTED_EQUIPMENT_VARIANTS_ONLY",
        "ordinary_equipment_user_selectable": False,
        "full_season_completeness_confirmed": False,
        "native_calls_now": 0,
        "verified_ko_item_names": len(korean),
    }


def public_installed_v213_candidates(catalog, *, installed_manifest_sha256,
                                     official_names=None, loot_spec_sources=None):
    """Candidate-only projection from a SHA-bound installed v212/v213 source.

    Caller verifies the v212 install, source bytes, and linked stage receipts.
    An internal v213 'user_selectable=False' is NOT Policy-A approval.
    """
    import v213_source_to_catalog as source_bridge
    import v143_specialization_contracts as specs
    source_bridge.verify_catalog(catalog)
    need(type(installed_manifest_sha256) is str and
         len(installed_manifest_sha256)==64 and
         all(x in "0123456789abcdef" for x in installed_manifest_sha256),
         "INSTALLED_V212_GEAR_SHA_INVALID")
    gear=catalog["catalog"]["gear"]
    groups=gear["slot_groups"]
    need(type(groups) is dict,"INSTALLED_V213_GEAR_GROUPS_INVALID")
    kinds=("trinket","special_effect_gear_candidate","selectable_stat_craft")
    choices={kind:[] for kind in kinds}
    ids=set()
    for group,rows in groups.items():
        need(type(group) is str and type(rows) is list,
             "INSTALLED_V213_GEAR_GROUP_INVALID")
        for entry in rows:
            iid=entry["item_id"]
            need(type(iid) is int and iid>0 and iid not in ids and
                 entry.get("user_selectable") is False,
                 "INSTALLED_V213_GEAR_CANDIDATE_ID_INVALID")
            ids.add(iid)
            kind=entry.get("category")
            if kind not in choices:
                continue
            need(type(entry.get("name")) is str and bool(entry["name"]) and
                 type(entry.get("inventory_type")) is int and
                 type(entry.get("class_id")) is int and
                 type(entry.get("subclass_id")) is int and
                 ((kind=="trinket")==(entry["inventory_type"]==12)),
                 "INSTALLED_V213_VISIBLE_GEAR_METADATA_INVALID")
            required=required_effect_options(entry)
            choices[kind].append({
                "item_id":iid,"name":entry["name"],
                "inventory_type":entry["inventory_type"],
                "slot_hint":entry.get("slot_hint"),
                "class_id":entry["class_id"],
                "subclass_id":entry["subclass_id"],
                "season_list_basis":entry.get("season_list_basis"),
                **({"required_options":required} if required else {}),
                **equipment_primary_armor_compatibility(entry)})
    need(len(ids)==gear["count"],"INSTALLED_V213_GEAR_COUNT_DRIFT")
    official=official_names if official_names is not None else {}
    need(type(official) is dict and all(
         type(i) is int and i in ids and type(name) is str and
         0<len(name)<=200 for i,name in official.items()),
         "INSTALLED_V213_KOREAN_NAME_OUTSIDE_SOURCE")
    for kind in kinds:
        for row in choices[kind]:
            if row["item_id"] in official:
                row["name_ko"]=official[row["item_id"]]
        choices[kind].sort(key=lambda x:(x["name"].casefold(),x["item_id"]))
    if loot_spec_sources is not None:
        from v737_trinket_loot_spec_source import annotate_trinkets
        annotate_trinkets(choices["trinket"],catalog["game_build"],loot_spec_sources)
    weapon_forms={"/".join(key.split("/")):
                  specs.lookup(*key.split("/"))["weapon_form"]
                  for key in sorted(specs.CONTRACTS)}
    return {
        "schema":SCHEMA,"status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
        "source_scope":"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
        "season_build":catalog["game_build"],
        "installed_manifest_sha256":installed_manifest_sha256,
        "source_catalog_manifest_sha256":catalog["manifest_sha256"],
        "choices":choices,"weapon_forms":weapon_forms,
        "selected_slot_inventory":specs.public_selected_slot_inventory(),
        "count":len(ids),"manual_exact_id_allowed":False,
        "manual_exact_id_exception":"CRAFTED_EQUIPMENT_VARIANTS_ONLY",
        "ordinary_equipment_user_selectable":False,
        "full_season_completeness_confirmed":False,
        "native_calls_now":0,"verified_ko_item_names":len(official)}

def ordinary_candidates(payload, family, *, slots=REPRESENTATIVE_SLOTS):
    """Small class-family-compatible interior candidate preview; no gear swap.

    Does not choose class/spec tier, weapon or bonus/embellishment. Item class,
    subclass and inventory type are only a prefilter, NOT Native acceptance.
    """
    db = validate(payload)
    need(family in ARMOR_SUBCLASS, "REPRESENTATIVE_ARMOR_FAMILY_UNKNOWN")
    need(set(slots) <= REPRESENTATIVE_SLOTS, "REPRESENTATIVE_SLOT_UNSUPPORTED")
    result = {slot:[] for slot in slots}
    for x in db["items"]:
        if x["category"] != "plain_representative_candidate":
            continue
        slot = x["slot_hint"]
        if slot not in result:
            continue
        if slot in ARMOR_SLOTS and (
            x["class_id"] != 4 or x["subclass_id"] != ARMOR_SUBCLASS[family]):
            continue
        result[slot].append({"item_id":x["item_id"],"name":x["name"]})
    for candidates in result.values():
        candidates.sort(key=lambda x:x["item_id"])
    return {"schema": SCHEMA, "status":"PREVIEW_ONLY_NOT_A_PROFILE",
            "season_build":db["season_build"],"armor_family":family,
            "candidate_slots":result,"tier_four_piece_id_confirmed":False,
            "weapon_profile_confirmed":False,"native_calls_now":0}

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--source-v166",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        source=json.loads(args.source_v166.read_text(encoding="utf8"))
        value=from_v166(source)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,
            separators=(",",":"),allow_nan=False)+"\n",encoding="utf8")
        print(json.dumps({"status":value["status"],"count":value["item_count"],
                          "roles":value["role_counts"],"native":0},sort_keys=True))
        return 0
    except (GearBlocked,KeyError,ValueError,TypeError,OSError) as e:
        print(json.dumps({"status":"BLOCKED",
                          "code":str(e) if isinstance(e,GearBlocked) else type(e).__name__}))
        return 3

if __name__ == "__main__":
    raise SystemExit(main())
