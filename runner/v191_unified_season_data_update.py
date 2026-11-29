#!/usr/bin/env python3
"""v191: one request-scoped, source-pinned *candidate* season update.

Assembles existing source-first gear/tier/CHMV, v189 SimC effect handlers,
v190 same-build consumable items and exact SimC generated enchant/gem tables.
SimC owns effects. This code owns IDs, options, slot masks, version evidence
and deterministic high-quality reduction. No Native, API fetch or UI promotion.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,re
from pathlib import Path

SCHEMA="v191_unified_patch_season_expansion_data_candidates_v1"
MAX_FILE=5_000_000
HEX40=re.compile(r"[a-f0-9]{40}\Z")
GENERATED={
  "permanent_enchant":"permanent_enchant.inc",
  "temporary_enchant":"temporary_enchant.inc",
  "gem_property":"gem_data.inc"}
PAT_PERM=re.compile(r'^\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*"([^"]+)"\s*\},?\s*$')
PAT_TEMP=re.compile(r'^\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*"([^"]+)"\s*\},?\s*$')
PAT_GEM=re.compile(r'^\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*(\d+)\s*\},?\s*(?://.*)?$')
COUNTER=re.compile(r'std::array<\w+,\s*(\d+)>')
BUILD=re.compile(r'wow build (\d+\.\d+\.\d+\.\d+)')
class CatalogBlocked(ValueError):pass
def need(value,reason):
    if not value:raise CatalogBlocked(reason)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))
def digest(data):
    return hashlib.sha256(data).hexdigest()
def read_small(path):
    p=Path(path)
    need(p.is_file() and 0<p.stat().st_size<=MAX_FILE,
         "SMALL_INPUT_MISSING_OR_TOO_LARGE:"+p.name)
    return p.read_bytes()
def load_json(path):
    data=read_small(path)
    try:return json.loads(data.decode("utf8")),digest(data)
    except (UnicodeError,ValueError) as e:
        raise CatalogBlocked("INVALID_JSON:"+Path(path).name) from e
def parse_generated(name,data):
    need(name in GENERATED,"UNSUPPORTED_SIMC_GENERATED_DATA")
    try:s=data.decode("utf8")
    except UnicodeError as e:raise CatalogBlocked("SIMC_GENERATED_NON_UTF8") from e
    header=s.splitlines()[:5]
    m=BUILD.search("\n".join(header));n=COUNTER.search("\n".join(header))
    need(m is not None and n is not None,"SIMC_GENERATED_HEADER_MISSING:"+name)
    total=int(n.group(1));need(total>0,"SIMC_GENERATED_EMPTY:"+name)
    pat={"permanent_enchant":PAT_PERM,
         "temporary_enchant":PAT_TEMP,
         "gem_property":PAT_GEM}[name]
    parsed=[]
    for line in s.splitlines():
        if not line.lstrip().startswith("{"):continue
        found=pat.fullmatch(line)
        need(found is not None,"UNPARSED_SIMC_GENERATED_ROW:"+name)
        vals=found.groups()
        if name=="permanent_enchant":
            eid,rank,item_class,inventory_mask,subclass_mask,token=vals
            entry={"enchant_id":int(eid),"quality_rank":int(rank),
                   "item_class":int(item_class),
                   "inventory_type_mask":int(inventory_mask,16),
                   "item_subclass_mask":int(subclass_mask,16),
                   "simc_token":token,
                   "input_form":"enchant=token_or_enchant_id",
                   "effect_magnitude":"UNRESOLVED"}
        elif name=="temporary_enchant":
            eid,rank,spell,token=vals
            entry={"enchant_id":int(eid),"quality_rank":int(rank),
                   "effect_spell_id":int(spell),"simc_token":token,
                   "input_form":"temporary_enchant=weapon_slot:token",
                   "effect_magnitude":"UNRESOLVED"}
        else:
            property_id,enchant_id,color_mask,desc_id=vals
            # Historical v191/v213 wire key is misnamed: SimC gem_data.hpp
            # and GemPropertyDataGenerator define field 4 as desc_id.
            # Preserve sealed catalog bytes; never use this as an ilvl bound.
            entry={"gem_property_id":int(property_id),
                   "enchant_id":int(enchant_id),
                   "color_mask":int(color_mask,16),
                   "minimum_ilevel":int(desc_id),
                   "gem_item_id":"UNRESOLVED"}
        parsed.append(entry)
    need(len(parsed)==total,"SIMC_GENERATED_ROW_COUNT_MISMATCH:"+name)
    return {"source_build":m.group(1),"declared_rows":total,
            "sha256":digest(data),"rows":parsed}

def highest_known_quality(rows,name):
    """Collapse only exact same SimC token+physical applicability.
    
    Never mix distinct effects, item-slot masks or armor/weapon subclasses.
    Rank 0 (not tiered) is legitimate. Rank alone does not certify potency
    against different effects, and unknown spell magnitude is not guessed.
    """
    groups=collections.defaultdict(list)
    for x in rows:
        if name=="permanent_enchant":
            key=(x["simc_token"],x["item_class"],
                 x["inventory_type_mask"],x["item_subclass_mask"])
        else:key=(x["simc_token"],)
        groups[key].append(x)
    winners=[]
    for family in groups.values():
        rank=max(x["quality_rank"] for x in family)
        best=[x for x in family if x["quality_rank"]==rank]
        # Multiple records at the highest rank can be distinct enchant
        # variants. Do not choose an arbitrary 'strongest' without stats.
        distinct={canonical(v):v for v in best}
        winners.extend(distinct.values())
    return sorted(winners,key=lambda x:(x["simc_token"],x["quality_rank"],
                 x["enchant_id"]))

def highest_effect_variants(rows):
    """Keep non-dominated scalar candidates within the same effect/slot family.

    A higher quality rank does not outweigh an inferior numeric effect.
    Unknown, NaN or infinite strength means source comparison is pending:
    keep the full family. This pure helper never certifies use conditions or
    publishes a user option; those proofs belong to the source/Policy A join.
    """
    families=collections.defaultdict(list)
    for row in rows:
        need(all(k in row for k in ("kind","effect_fingerprint","allowed_slots",
                                    "quality_rank","effect_strength")),
             "EFFECT_COMPARISON_SCHEMA_MISSING")
        key=(row["kind"],row["effect_fingerprint"],
             tuple(sorted(row["allowed_slots"])))
        families[key].append(row)
    kept=[]
    for group in families.values():
        if len(group)==1:kept.extend(group);continue
        comparable=all(type(x["quality_rank"]) is int and
                       x["quality_rank"]>=0 and
                       (type(x["effect_strength"]) is int or
                        (type(x["effect_strength"]) is float and
                         math.isfinite(x["effect_strength"])))
                       for x in group)
        if not comparable:
            kept.extend(group)
            continue
        # Pareto dominance: rank and effect strength must BOTH be at least
        # as good. Equal rank/strength records may represent distinct IDs.
        for item in group:
            dominated=any(
                (other["quality_rank"]>=item["quality_rank"] and
                 other["effect_strength"]>=item["effect_strength"] and
                 (other["quality_rank"]>item["quality_rank"] or
                  other["effect_strength"]>item["effect_strength"]))
                for other in group)
            if not dominated:
                kept.append(item)
    return kept

def current_season_enchant_candidates(generated_permanent):
    """Source-observed Midnight enchant_ names, not historical 772 entries.

    These new-enchant tokens are tied to a real built-in SimC slot mask and
    each exact token retains only highest quality; profession tools (class19)
    are excluded. No game item ID, DPS strength, Native acceptance or UI
    publication is inferred from these generated tables alone.
    """
    observed=[x for x in generated_permanent["rows"]
              if x["simc_token"].startswith("enchant_")
              and x["item_class"] in (2,4)]
    winners=highest_known_quality(observed,"permanent_enchant")
    need(len({x["simc_token"] for x in winners})==len(winners),
         "SAME_ENCHANT_TOKEN_CONFLICTING_EQUIPMENT_CLASS")
    for row in winners:
        row["inventory_type_options"]=inventory_options(row)
        need(row["inventory_type_options"] or row["item_class"]==2,
             "CURRENT_SEASON_ENCHANT_SLOT_MASK_UNRESOLVED")
        row["user_selectable"]=False
        row["season_basis"]="SIMC_MIDNIGHT_ENCHANT_TOKEN_PREFIX_NOT_ITEM_RECIPE_CERTIFIED"
    return winners

def inventory_options(entry):
    mask=entry["inventory_type_mask"]
    # SimC find() evaluates (1 << inventory_type), not a human-readable
    # enchant slot enum. Unrestricted 0 means we CANNOT infer a slot list.
    return [i for i in range(1,31) if mask&(1<<i)] if mask else []

def compile_catalog(gear,tier,budget,effects,consumables,generated,*,event,
                    optional_permanent_pending=False):
    need(event in ("mid_patch","season_change","expansion_change"),
         "UPDATE_EVENT_NOT_EXPLICIT")
    # The same source compiler must work when new-season J/F is unknown.
    # No installed budget file is consulted on this path.
    budget_pending=budget is None
    need(gear.get("schema")=="v167_product_season_gear_db_v1"
         and tier.get("schema")=="v168_source_first_class_tier_5pc_v1"
         and (budget_pending or
              budget.get("schema")=="v165_current_season_chmv_consumables_v1"),
         "SOURCE_FIRST_CORE_CATALOG_SCHEMA_MISMATCH")
    build=gear["season_build"]
    need(tier["retail_build"]==build
         and (budget_pending or budget["retail_build"]==build)
         and tier["expansion_id"]==gear["expansion_id"]
         and len(tier["classes"])==13 and
         len(gear["items"])==gear["item_count"],
         "CORE_BUILD_OR_COUNTS_MISMATCH")
    need(effects.get("schema")=="v189_pinned_simc_effect_registration_candidates_v1"
         and effects.get("auto_promote_to_user_ui") is False
         and consumables.get("schema")=="v190_same_build_consumable_item_candidates_v1"
         and consumables.get("automatic_ui_promotion") is False
         and consumables["source"]["wago_snapshot_build"]==build
         and consumables["source"]["simc_revision"]==effects["source"]["commit"]
         and consumables["source"]["simc_registration_sha256"]==
             effects["source"]["sha256"],
         "SIMC_AND_DB2_PROVENANCE_MISMATCH")
    need(type(optional_permanent_pending) is bool and
         (budget_pending and set(generated)==set(GENERATED)-{"permanent_enchant"}
          if optional_permanent_pending else all(k in generated for k in GENERATED)),
         "SIMC_GENERATED_FILES_MISSING")
    builds={k:v["source_build"] for k,v in generated.items()}
    # Independent native DBC snapshot is often a different *build* from
    # current Wago CSV; this is material and must remain in the receipt.
    counts=collections.Counter(x["category"] for x in gear["items"])
    need(len(set(x["item_id"] for x in gear["items"]))==len(gear["items"]),
         "GEAR_DUPLICATE_ITEM_IDS")
    tiers={cl:{slot:entry["item_id"] if type(entry) is dict else entry
               for slot,entry in data["pieces"].items()}
           for cl,data in tier["classes"].items()}
    need(all(len(v)==5 for v in tiers.values())
         and len({v for record in tiers.values() for v in record.values()})==65,
         "SIXTY_FIVE_UNIQUE_TIER_IDS_REQUIRED")
    permanent_source=generated.get("permanent_enchant")
    permanent=[] if optional_permanent_pending else highest_known_quality(
        permanent_source["rows"],"permanent_enchant")
    temporary=highest_known_quality(
        generated["temporary_enchant"]["rows"],"temporary_enchant")
    season_enchants=[] if optional_permanent_pending else current_season_enchant_candidates(
        permanent_source)
    for item in permanent:
        item["inventory_type_options"]=inventory_options(item)
        item["user_selectable"]=False
    for item in temporary:item["user_selectable"]=False
    warnings=["PUBLISHED_CATALOG_NOT_READY_SIMC_ITEM_EFFECT_AND_CRAFT_QUALITY",
        "SIMC_EFFECT_IMPLEMENTED_IS_DISCOVERY_AUTHORITY_NOT_PHYSICAL_SLOT_MASK"]
    if set(builds.values())!={build}:
        warnings.append("SIMC_COMPILED_DBC_AND_GAME_DB2_BUILDS_DIFFER_REVIEW")
    if budget_pending:
        warnings.append("NEW_SEASON_J_F_UNKNOWN_NO_PREVIOUS_SEASON_BUDGET_INPUT")
    # Preserve the exact option of an already verified variant. This is
    # a projection only; it must not merge selectable overlays into G.
    import v167_product_season_gear_adapter as product_gear
    gear_candidates=[]
    for x in sorted(gear["items"],key=lambda row:row["item_id"]):
        required=product_gear.required_effect_options(x)
        projected={k:x.get(k) for k in (
            "item_id","name","category","class_id","subclass_id","inventory_type",
            "allowed_class_mask","item_set_id","slot_hint","source_kinds",
            "season_list_basis","stat_modifier_codes")}
        if required:projected["required_options"]=required
        gear_candidates.append(projected)
    tier_classes={
      cl:{
        "allowed_class_mask":data["allowed_class_mask"],
        "item_set_id":data["item_set_id"],
        "names":dict(sorted(data["names"].items())),
        "pieces":dict(sorted(tiers[cl].items()))
      }
      for cl,data in sorted(tier["classes"].items())
    }
    related_source_counts={
      "gear_item_candidates":len(gear_candidates),
      "tier_piece_ids":sum(len(x["pieces"]) for x in tier_classes.values()),
      "food_raw_item_candidates":sum(x["kind"]=="food" for x in consumables["items"]),
      "potion_raw_item_candidates":sum(x["kind"]=="potion" for x in consumables["items"]),
      "flask_raw_item_candidates":sum(x["kind"]=="flask" for x in consumables["items"]),
      "item_enhancement_raw_candidates":sum(
          x["kind"]=="item_enhancement" for x in consumables["items"]),
      "food_handler_registrations":len(effects["candidates"].get("food",[])),
      "potion_handler_registrations":len(effects["candidates"].get("potion",[])),
      "embellishment_darkmoon_registrations":len(
          effects["candidates"].get("embellishment_or_darkmoon",[])),
      "temporary_enchant_entries":generated["temporary_enchant"]["declared_rows"],
      "gem_property_records":generated["gem_property"]["declared_rows"]
    }
    return {
      "schema":SCHEMA,"status":"SOURCE_COMBINED_NOT_YET_USER_SELECTABLE",
      **({"optional_permanent_enchants_status":"OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING"}
         if optional_permanent_pending else {}),
      "update_event":event,"game_build":build,"expansion_id":gear["expansion_id"],
      "simc_revision":effects["source"]["commit"],"simc_generated_builds":builds,
      "simc_generated_sources":{
        name:{"source_build":value["source_build"],
              "declared_rows":value["declared_rows"],"sha256":value["sha256"]}
        for name,value in sorted(generated.items())},
      "warnings":warnings,"native_calls":0,"network_calls_by_compiler":0,
      "source_first":True,"automatic_ui_promotion":False,
      "source_budget_state":("NEW_SEASON_J_F_EVIDENCE_PENDING"
                             if budget_pending else "EXPLICIT_SAME_BUILD_BUDGET_REFERENCE"),
      "environment_ready":False,"G":None,"B":None,"T":None,
      "source_artifacts":{
        "v189":{"schema":effects["schema"],"simc_commit":effects["source"]["commit"],
                "source_sha256":effects["source"]["sha256"]},
        "v190":{"schema":consumables["schema"],
                "game_build":consumables["source"]["wago_snapshot_build"],
                "simc_revision":consumables["source"]["simc_revision"],
                "simc_registration_sha256":consumables["source"]["simc_registration_sha256"]}
      },
      "related_source_counts":related_source_counts,
      "gear":{"count":len(gear_candidates),"role_counts":dict(sorted(counts.items())),
              "item_ids_by_role":{kind:sorted(x["item_id"] for x in gear["items"]
                                    if x["category"]==kind) for kind in sorted(counts)},
              "candidates":gear_candidates},
      "tier":{"class_count":13,"piece_count":65,"item_ids":tiers,
              "classes":tier_classes},
      "consumables":{
         "food":{"candidates":[x for x in consumables["items"]
                                if x["kind"]=="food"],"stage":"DB2_ID_ONLY"},
         "potion":{"candidates":[x for x in consumables["items"]
                                  if x["kind"]=="potion"],"stage":"DB2_ID_ONLY"},
         "flask":{"reference":None if budget_pending else budget["flasks"],
                   "physical_item_candidates":[
                       x for x in consumables["items"] if x["kind"]=="flask"],
                   "simc_token_join_verified":False,
                   "highest_quality_effect_verified":False,
                   "stage":("NEW_SEASON_F_EVIDENCE_PENDING" if budget_pending
                            else "CHMV_F_REFERENCE_NOT_ALL_SIMC_VALIDATED")},
         "augmentation_rune":{"stage":"SIMC_DBC_ITEM_MATCH_PENDING"},
         "weapon_oils":{
             "item_enhancement_source_candidates":[
                 x for x in consumables["items"]
                 if x["kind"]=="item_enhancement"],
             "temporary_simc_token_candidates":temporary,
             "item_to_temporary_enchant_join_verified":False,
             "weapon_and_hand_applicability_verified":False,
             "stage":"PHYSICAL_SUBCLASS_NOT_WEAPON_OIL_PROOF"},
         "general_gems":{"reference":None if budget_pending else budget["ordinary_gem"],
                         "stage":("NEW_SEASON_J_EVIDENCE_PENDING" if budget_pending
                                  else "CHMV_J_REFERENCE_NOT_FULL_GEM_CATALOG")},
         "special_diamonds":{"stage":"ITEM_GEM_EFFECT_ID_JOIN_PENDING"}},
      "embellishments":{"registered_effects":
            effects["candidates"]["embellishment_or_darkmoon"],
            "stage":"SIMC_IMPLEMENTED_EFFECT_DISCOVERY_RECIPE_TYPE_AND_SLOT_LINK_PENDING"},
      "enchants":{("current_season" if budget_pending else
                    "current_season_midnight"):{
                    "highest_rank_candidates":season_enchants,
                    "count":len(season_enchants),
                    "quality_effect_equivalence_verified":False,
                    "stage":("OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING"
                             if optional_permanent_pending else
                             "SIMC_CURRENT_BUILD_TOKEN_AND_SLOT_MASK_CANDIDATE_NOT_NATIVE_UI"
                             if budget_pending else
                             "SIMC_MIDNIGHT_TOKEN_AND_SLOT_MASK_CANDIDATE_NOT_NATIVE_UI")},
                  "permanent":{"source_rows":None if optional_permanent_pending else permanent_source["declared_rows"],
                    "highest_rank_candidates":permanent,
                    "source_records":[
                        {**{k:row[k] for k in (
                            "enchant_id","quality_rank","item_class",
                            "inventory_type_mask","item_subclass_mask",
                            "simc_token")},
                         "effect_magnitude":row.get(
                             "effect_magnitude","UNRESOLVED")}
                        for row in (permanent_source["rows"] if permanent_source else [])],
                    "quality_effect_equivalence_verified":False,
                    "stage":("OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING"
                             if optional_permanent_pending else
                             "SIMC_ENCHANT_SLOT_MASK_KNOWN_SEASON_EFFECT_UNVERIFIED")},
                  "temporary":{"source_rows":generated["temporary_enchant"]["declared_rows"],
                    "highest_rank_candidates":temporary,
                    "quality_effect_equivalence_verified":False,
                    "source_records":[
                        {k:row[k] for k in ("enchant_id","quality_rank",
                                          "effect_spell_id","simc_token")}
                        for row in generated["temporary_enchant"]["rows"]],
                    "stage":"SIMC_TEMPORARY_EFFECT_SPELL_KNOWN_SEASON_UNVERIFIED"}},
      "gem_properties":{"source_count":generated["gem_property"]["declared_rows"],
                        "source_records":[
                            {k:row[k] for k in ("gem_property_id","enchant_id",
                                              "color_mask","minimum_ilevel")}
                            for row in generated["gem_property"]["rows"]],
                        "stage":"SIMC_ENCHANT_PROPERTIES_NOT_GEM_ITEM_IDS"},
      "pending":["SAME_BUILD_SIMC_COMPILED_DBC_ITEM_AND_EFFECT_LINK",
                 "SOURCE_VERIFIED_HIGHEST_QUALITY_AND_STRONGEST_EQUIVALENT_EFFECT",
                 "SLOT_CONSTRAINED_GEM_ENCHANT_EMBELLISHMENT_VALIDITY",
                 "KOKR_NAMES_AND_TOOLTIPS",
                 "NEW_CHOICES_SELECTED_NATIVE_ONLY",
                 "VERSIONED_UI_CATALOG_AND_SESSION_IDENTITY"],
      "historical_cache_modified":False,
      "no_optimizer_changes":True}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("gear","tier","v189","v190","simc-generated-folder","out"):
        p.add_argument("--"+x,required=True,type=Path)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--budget",type=Path)
    group.add_argument("--fresh-budget-pending",action="store_true")
    p.add_argument("--event",choices=("mid_patch","season_change","expansion_change"),
                   required=True)
    p.add_argument("--optional-permanent-pending",action="store_true")
    args=p.parse_args(argv)
    need(not args.optional_permanent_pending or args.fresh_budget_pending,
         "OPTIONAL_PERMANENT_PENDING_FRESH_ONLY")
    inputs={}
    for key in ("gear","tier","v189","v190"):
        inputs[key]=load_json(getattr(args,key))[0]
    inputs["budget"]=load_json(args.budget)[0] if args.budget else None
    src={}
    for key,filename in GENERATED.items():
        if args.optional_permanent_pending and key=="permanent_enchant":
            continue
        src[key]=parse_generated(key,read_small(args.simc_generated_folder/filename))
    out=compile_catalog(inputs["gear"],inputs["tier"],inputs["budget"],
                        inputs["v189"],inputs["v190"],src,event=args.event,
                        optional_permanent_pending=args.optional_permanent_pending)
    out["sha256_by_input"]={key:load_json(getattr(args,key))[1]
                             for key in ("gear","tier","v189","v190")}
    out["sha256_by_input"]["budget"]=load_json(args.budget)[1] if args.budget else None
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(out,indent=2,sort_keys=True,
                                  ensure_ascii=False)+"\n",encoding="utf8")
    print("V191_UNIFIED",out["status"],"gear",out["gear"]["count"],
          "tier",out["tier"]["piece_count"],"enchant_candidates",
          len(out["enchants"]["permanent"]["highest_rank_candidates"]),
          "NATIVE_0","NO_UI_PROMOTION",flush=True)
    return 0
if __name__=="__main__":raise SystemExit(main())
