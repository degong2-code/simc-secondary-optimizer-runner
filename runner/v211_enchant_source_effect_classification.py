#!/usr/bin/env python3
"""v211: source-derived classification of all 38 current-season SimC enchants.

Reads the exact v191 candidate list and source-pinned SimC DBC, spell text,
and Midnight effect-registration files. This is a metadata compiler only:
no Native calls, no proc/effect reimplementation, no UI promotion.
"""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path

SCHEMA="v211_current_season_enchant_effect_classification_v1"
SIMC_COMMIT="710c2408bfd3ae4df71b8cd55cdf01f63fd6c926"
MAX_SOURCE=10_000_000
STATS=("crit_rating","haste_rating","mastery_rating","versatility_rating")
SOURCE_PINS={
 "permanent_enchant.inc":("engine/dbc/generated/permanent_enchant.inc",86347,
                          "2321ad985ab4ee960a5a3a80d41b25db9fb2b8af"),
 "spell_item_enchantment.inc":("engine/dbc/generated/spell_item_enchantment.inc",1093702,
                               "7262db77d57d3c041a561de4d3d404431685a7ff"),
 "spelltext_data.inc":("engine/dbc/generated/spelltext_data.inc",3971792,
                       "0197c596fd5dfddbe04a1d7284ec9025d51d3bf3"),
 "data_enums.hh":("engine/dbc/data_enums.hh",75791,
                  "23e5af4d5c407aef6092225030019757c9fa3354"),
 "unique_gear_midnight.cpp":("engine/player/unique_gear_midnight.cpp",243844,
                             "9bb01bff903f22c3332f9cb6464ed72c0cae27ea"),
 "enchants.cpp":("engine/item/enchants.cpp",19322,
                 "4876fc816c275844ad6da9be3ca026cdb4a52090"),
}
PERM_ROW=re.compile(r'^\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*(0x[0-9a-fA-F]+)\s*,\s*"([^"]+)"\s*\},?\s*$')
DBC_ROW=re.compile(
 r'^\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(-?\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,'
 r'\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,'
 r'\s*\{([^}]*)\}\s*,\s*\{([^}]*)\}\s*,\s*\{([^}]*)\}\s*,\s*\{([^}]*)\}\s*,'
 r'\s*(\d+)\s*,\s*"([^"]*)"\s*\},?\s*$')
SPELLTEXT_ROW=re.compile(r'^\s*\{\s*(\d+)\s*,\s*("(?:\\.|[^"\\])*")')
ENUM_ROW=re.compile(r'^\s*(ITEM_ENCHANTMENT_[A-Z0-9_]+|ITEM_MOD_[A-Z0-9_]+)\s*=\s*(-?\d+)')
class SourceBlocked(ValueError):pass
def need(ok,code):
    if not ok:raise SourceBlocked(code)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))
def sha256(raw):
    return hashlib.sha256(raw).hexdigest()
def git_blob_sha(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def read_bytes(path):
    p=Path(path)
    need(p.is_file() and 0<p.stat().st_size<=MAX_SOURCE,
         "SIMC_SOURCE_FILE_MISSING_OR_SIZE_INVALID:"+p.name)
    return p.read_bytes()
def load_pinned_sources(folder):
    out={};receipt={}
    for name,(relative,size,blob) in SOURCE_PINS.items():
        raw=read_bytes(Path(folder)/name)
        need(len(raw)==size,"SIMC_SOURCE_SIZE_DRIFT:"+name)
        actual=git_blob_sha(raw)
        need(actual==blob,"SIMC_SOURCE_GIT_BLOB_DRIFT:"+name)
        try:out[name]=raw.decode("utf8")
        except UnicodeError as e:raise SourceBlocked("SIMC_SOURCE_NON_UTF8:"+name) from e
        receipt[name]={"path":relative,"size_bytes":len(raw),
                       "git_blob_sha1":actual,"sha256":sha256(raw)}
    return out,receipt
def build_from_header(text,label):
    m=re.search(r"wow build (\d+\.\d+\.\d+\.\d+)", "\n".join(text.splitlines()[:5]))
    need(m is not None,"SIMC_SOURCE_BUILD_HEADER_MISSING:"+label)
    return m.group(1)
def parse_permanent(text):
    # The full historical SimC DBC array may repeat an enchant ID across
    # different item masks/tokens. Preserve all rows and match the exact
    # v191 token+rank+class+mask identity; never assume ID alone is unique.
    rows={}
    for line in text.splitlines():
        if not line.lstrip().startswith("{"):continue
        m=PERM_ROW.fullmatch(line)
        need(m is not None,"SIMC_PERMANENT_ENCHANT_ROW_UNPARSED")
        eid,rank,item_class,inv,sub,token=m.groups()
        row={"enchant_id":int(eid),"quality_rank":int(rank),
             "item_class":int(item_class),"inventory_type_mask":int(inv,16),
             "item_subclass_mask":int(sub,16),"token":token}
        rows.setdefault(row["enchant_id"],[]).append(row)
    return rows
def ints(raw):
    return [int(x.strip(),0) for x in raw.split(",")]
def floats(raw):
    return [float(x.strip().removesuffix("f")) for x in raw.split(",")]
def parse_dbc_rows(text,target_ids,*,allow_missing_optional_ids=False):
    rows={}
    for line in text.splitlines():
        if not line.lstrip().startswith("{"):continue
        first=re.match(r'^\s*\{\s*(\d+)\s*,',line)
        if first is None or int(first.group(1)) not in target_ids:continue
        m=DBC_ROW.fullmatch(line)
        need(m is not None,"SIMC_ITEM_ENCHANTMENT_TARGET_ROW_UNPARSED:"+first.group(1))
        vals=m.groups()
        eid=int(vals[0])
        row={"id":eid,"id_gem":int(vals[1]),"id_scaling":int(vals[2]),
             "min_scaling_level":int(vals[3]),"max_scaling_level":int(vals[4]),
             "min_ilevel":int(vals[5]),"max_ilevel":int(vals[6]),
             "req_skill":int(vals[7]),"req_skill_value":int(vals[8]),
             "ench_type":ints(vals[9]),"ench_amount":ints(vals[10]),
             "ench_prop":ints(vals[11]),"ench_coeff":floats(vals[12]),
             "id_spell":int(vals[13]),"dbc_name":vals[14]}
        need(eid not in rows,"SIMC_ITEM_ENCHANTMENT_DUPLICATE_ID")
        rows[eid]=row
    # The shared numeric J/O readers retain exact coverage. Only the
    # fresh permanent-enchant catalogue may retain an absent optional ID.
    # Malformed or duplicate rows for a requested ID still fail closed.
    need(allow_missing_optional_ids or set(rows)==set(target_ids),
         "SIMC_ITEM_ENCHANTMENT_TARGET_COVERAGE_MISMATCH")
    return rows
def primary_gem_quality_projection(candidate_rows):
    """Compare exact source components within the same observed gem family.

    This is a quality preference, NOT runtime rating, application or UI
    admission. Keep unranked/ambiguous/unknown families independent.
    """
    import math
    groups={}
    seen=set()
    direct_CHMV={}
    primary={3,4,5,71,72,73,74}
    for row in candidate_rows:
        item=row["item_id"];meta=row["metadata"]
        prop=row["physical_property"];enc=row["enchant_source_row"]
        need(type(item) is int and item>0 and item not in seen and
             item==meta["item_id"]==prop["item_id"]==enc["id_gem"] and
             prop["enchant_id"]==enc["id"] and meta["class_id"]==3 and
             type(meta["crafting_quality"]) is int and
             meta["crafting_quality"]>=0,
             "SPECIAL_GEM_QUALITY_EXACT_ITEM_RELATION_REQUIRED")
        seen.add(item)
        need(all(type(enc[k]) is list and len(enc[k])==3 for k in
                 ("ench_type","ench_prop","ench_amount","ench_coeff")) and
             all(type(n) in (int,float) and math.isfinite(n)
                 for k in ("ench_amount","ench_coeff") for n in enc[k]),
             "SPECIAL_GEM_QUALITY_NUMERIC_SHAPE_REQUIRED")
        # Exact direct DBC components only. A pure primary/armor row
        # cannot contribute direct CHMV rating; a linked spell or unknown
        # component remains unobserved. Do not infer runtime effects from
        # missing JSON2 fields or scale primary/armor ourselves.
        components=list(zip(enc["ench_type"],enc["ench_prop"],
                            enc["ench_amount"],enc["ench_coeff"]))
        pure=(enc["id_spell"]==0 and enc["req_skill"]==0
              and enc["req_skill_value"]==0
              and any(typ==5 and arg in primary and (amount>0 or coeff>0)
                      for typ,arg,amount,coeff in components)
              and all(amount>=0 and coeff>=0 and
                      ((typ==0 and arg==0 and amount==0 and coeff==0)
                       or (typ==5 and arg in primary)
                       or (typ==4 and arg==0))
                      for typ,arg,amount,coeff in components))
        linked=[arg for typ,arg,amount,coeff in components
                if typ==3 and type(arg) is int and arg>0 and amount==coeff==0]
        linked_candidate=(bool(linked) and enc["id_spell"]==0 and
            enc["req_skill"]==enc["req_skill_value"]==0 and
            any(typ==5 and arg in primary and (amount>0 or coeff>0)
                for typ,arg,amount,coeff in components) and
            all(amount>=0 and coeff>=0 and (
                (typ==0 and arg==0 and amount==coeff==0) or
                (typ==5 and arg in primary) or (typ==4 and arg==0) or
                (typ==3 and arg in linked and amount==coeff==0))
                for typ,arg,amount,coeff in components))
        direct_CHMV[str(item)]={
            "item_id":item,"enchant_id":enc["id"],
            **({"linked_equip_spell_ids_source_only":linked}
               if linked_candidate else {}),
            "direct_static_CHMV_vector_source_only":
                {stat:0 for stat in STATS} if pure else None,
            "source_basis":("EXACT_PRIMARY_OR_ARMOR_COMPONENTS_NO_LINKED_SPELL"
                            if pure else "DIRECT_CHMV_OR_LINKED_EFFECT_PENDING"),
            "effective_runtime_CHMV_verified":False}
        key=(meta["item_name"],meta["quality"],meta["class_id"],
             meta["subclass_id"],prop["expansion_id"],prop["color_mask"],
             prop["minimum_ilevel"])
        groups.setdefault(key,[]).append(row)
    preferred=[];dominated=[];pending=[];unranked=[];comparisons=[]
    condition_fields=("id_scaling","min_scaling_level","max_scaling_level",
                      "min_ilevel","max_ilevel","req_skill","req_skill_value",
                      "id_spell","ench_type","ench_prop","dbc_name")
    def comparable(low,high):
        a=low["enchant_source_row"];b=high["enchant_source_row"]
        if any(a[k]!=b[k] for k in condition_fields):
            return False
        if a["id_scaling"] not in (0,-1,-7):
            return False
        if not any(typ==5 and prop in primary and
                   (amount>0 or coeff>0)
                   for typ,prop,amount,coeff in zip(
                       a["ench_type"],a["ench_prop"],a["ench_amount"],a["ench_coeff"])):
            return False
        for typ,prop,am,bm,ac,bc in zip(a["ench_type"],a["ench_prop"],
               a["ench_amount"],b["ench_amount"],a["ench_coeff"],b["ench_coeff"]):
            if typ==4 or (typ==5 and prop in primary):
                if min(am,bm,ac,bc)<0 or bm<am or bc<ac:
                    return False
            elif typ in (0,3):
                if (am,ac)!=(bm,bc):
                    return False
            else:
                # Unknown or CHMV component needs its existing owner.
                return False
        return True
    for family in groups.values():
        ranked=[r for r in family if r["metadata"]["crafting_quality"]>0]
        unranked.extend(r["item_id"] for r in family if
                        r["metadata"]["crafting_quality"]==0)
        if not ranked:continue
        top_rank=max(r["metadata"]["crafting_quality"] for r in ranked)
        top=[r for r in ranked if r["metadata"]["crafting_quality"]==top_rank]
        if len(top)!=1 or len(ranked)<2:
            pending.extend(r["item_id"] for r in ranked)
            continue
        winner=top[0]
        others=[r for r in ranked if r is not winner]
        if not all(comparable(r,winner) for r in others):
            pending.extend(r["item_id"] for r in ranked)
            continue
        preferred.append(winner["item_id"])
        dominated.extend(r["item_id"] for r in others)
        comparisons.append({"preferred_item_id":winner["item_id"],
                            "lower_source_coefficient_item_ids":sorted(
                                r["item_id"] for r in others),
                            "same_source_component_and_condition_fields":True})
    return {"preferred_rank_item_ids_source_only":sorted(preferred),
            "lower_rank_item_ids_source_only":sorted(dominated),
            "comparison_pending_item_ids":sorted(pending),
            "unranked_distinct_item_ids":sorted(unranked),
            "comparisons":sorted(comparisons,key=lambda r:r["preferred_item_id"]),
            "direct_static_CHMV_source_by_item_id":direct_CHMV,
            "resolved_numeric_noninferiority_verified":False,
            "user_selectable":False,"environment_ready":False}


def parse_enums(text):
    out={}
    for line in text.splitlines():
        m=ENUM_ROW.match(line)
        if m:out[m.group(1)]=int(m.group(2))
    required={
      "ITEM_ENCHANTMENT_EQUIP_SPELL":3,"ITEM_ENCHANTMENT_STAT":5,
      "ITEM_MOD_AGILITY":3,"ITEM_MOD_STRENGTH":4,"ITEM_MOD_INTELLECT":5,
      "ITEM_MOD_STAMINA":7,"ITEM_MOD_CRIT_RATING":32,
      "ITEM_MOD_HASTE_RATING":36,"ITEM_MOD_VERSATILITY_RATING":40,
      "ITEM_MOD_MASTERY_RATING":49,"ITEM_MOD_SPEED_RATING":61,
      "ITEM_MOD_LEECH_RATING":62,"ITEM_MOD_AVOIDANCE_RATING":63,
      "ITEM_MOD_STRENGTH_AGILITY_INTELLECT":71}
    need(all(out.get(k)==v for k,v in required.items()),
         "SIMC_ENCHANT_OR_ITEM_MOD_ENUM_DRIFT")
    return out
def parse_spelltexts(text):
    out={}
    for line in text.splitlines():
        m=SPELLTEXT_ROW.match(line)
        if not m:continue
        try:value=json.loads(m.group(2))
        except ValueError as e:raise SourceBlocked("SIMC_SPELLTEXT_STRING_INVALID") from e
        spell_id=int(m.group(1))
        # SpellTextData can contain both a human-facing description and a
        # helper expression for the same ID. Keep the descriptive row.
        if spell_id not in out or (
            isinstance(out[spell_id],str) and out[spell_id].startswith("$")
            and not value.startswith("$")):
            out[spell_id]=value
    return out
def resolve_spelltext(spell_id,spelltexts):
    value=spelltexts.get(spell_id)
    for _ in range(4):
        if not isinstance(value,str):return None
        m=re.fullmatch(r"\$@spelldesc(\d+)",value.strip())
        if not m:return value
        value=spelltexts.get(int(m.group(1)))
    return value if isinstance(value,str) else None
def parse_custom_handlers(text):
    # Only direct Midnight register_special_effect() bindings are recorded.
    source=re.sub(r"//[^\n]*","",text)
    found={}
    for match in re.finditer(r"register_special_effect\s*\((.*?)\)\s*;",source,re.S):
        args=match.group(1);depth=0;split=-1
        for i,ch in enumerate(args):
            if ch=="{":depth+=1
            elif ch=="}":depth-=1
            elif ch=="," and depth==0:
                split=i;break
        if split<0:continue
        first=args[:split];rest=args[split+1:]
        handler=re.search(r"(?:[A-Za-z_]\w*::)?([A-Za-z_]\w*)\s*(?:,|$)",rest.strip())
        if not handler:continue
        name=handler.group(1)
        for value in re.findall(r"\b\d{6,7}\b",first):
            eid=int(value)
            if eid in found:need(found[eid]==name,"SIMC_SPECIAL_EFFECT_HANDLER_CONFLICT")
            found[eid]=name
    return found
MODS={
 3:("agility","PRIMARY_ATTRIBUTE"),4:("strength","PRIMARY_ATTRIBUTE"),
 5:("intellect","PRIMARY_ATTRIBUTE"),6:("spirit","NON_CHMV_STAT"),
 7:("stamina","NON_CHMV_STAT"),32:("crit_rating","CHMV_SECONDARY_RATING"),
 36:("haste_rating","CHMV_SECONDARY_RATING"),
 40:("versatility_rating","CHMV_SECONDARY_RATING"),
 49:("mastery_rating","CHMV_SECONDARY_RATING"),
 61:("speed_rating","TERTIARY_RATING"),
 62:("leech_rating","TERTIARY_RATING"),
 63:("avoidance_rating","TERTIARY_RATING"),
 71:("strength_agility_intellect","PRIMARY_ATTRIBUTE_HYBRID"),
 72:("strength_agility","PRIMARY_ATTRIBUTE_HYBRID"),
 73:("agility_intellect","PRIMARY_ATTRIBUTE_HYBRID"),
 74:("strength_intellect","PRIMARY_ATTRIBUTE_HYBRID")}
def spell_role(text,handler):
    low=(text or "").lower()
    if handler=="eyes_of_the_eagle":return "CRIT_EFFECTIVENESS_PASSIVE"
    if handler=="stat_weapon_enchant":
        if "critical strike" in low:return "TEMPORARY_CRIT_RATING_PROC"
        if "haste" in low:return "TEMPORARY_HASTE_RATING_PROC"
        if "mastery" in low:return "TEMPORARY_MASTERY_RATING_PROC"
        if "versatility" in low:return "TEMPORARY_VERSATILITY_RATING_PROC"
        if "$pri" in low or "primary" in low:return "TEMPORARY_PRIMARY_STAT_PROC"
    if handler=="rite_of_the_hashey" or "random secondary stat" in low:
        return "ADAPTIVE_TEMPORARY_SECONDARY_RATING_PROC"
    if handler in ("strength_of_halazzi","flames_of_the_sindorei"):
        return "DAMAGE_PROC"
    if "barrier" in low:return "ABSORB_OR_DEFENSIVE_PROC"
    if "mana pool" in low:return "MANA_UTILITY"
    if "skyriding" in low:return "TRAVEL_UTILITY"
    if "health whenever you defeat" in low:return "OUTDOOR_HEAL_UTILITY"
    if "movement speed whenever" in low:return "OUTDOOR_MOVEMENT_UTILITY"
    if text:return "SIMC_DBC_SPELL_EFFECT"
    return "SIMC_SPELL_TEXT_UNRESOLVED"
def verify_evidence(path,kind):
    data=json.loads(Path(path).read_text("utf8"))
    if kind=="8025":
        need(data.get("schema")=="v202_one_exact_enchant_source_evidence_v1"
             and data.get("status")=="VERIFIED_IN_TWO_NATIVE_PAIR_PROFILES_NOT_UI_PROMOTED"
             and data.get("enchant_id")==8025
             and data.get("static_enchant_E")=={
                "crit_rating":0,"haste_rating":30,"mastery_rating":0,
                "versatility_rating":0},
             "V202_8025_NATIVE_EVIDENCE_DRIFT")
        return {"status":"MEASURED_ONE_LINUX_FROST_334_PROFILE",
                "static_E":dict(data["static_enchant_E"]),
                "ui_selectable":False,"source_file":"data/v202_verified_enchant_8025_source.json"}
    need(data.get("schema")=="v206_one_eyes_of_eagle_nonchmv_native_rating_scope_v1"
         and data.get("status")=="PASS_EAGLE_7967_ONE_WINDOWS_PROFILE_STATIC_E_ZERO"
         and data.get("static_CHMV_E")==dict.fromkeys(STATS,0),
         "V206_7967_NATIVE_EVIDENCE_DRIFT")
    return {"status":"MEASURED_ZERO_ONE_WINDOWS_PALADIN_334_PROFILE",
            "static_E":dict(data["static_CHMV_E"]),
            "ui_selectable":True,"source_file":"data/v206_eagle_7967_windows_E0_proof.json"}
def classify_row(candidate,dbc,enums,spelltexts,handlers,evidence,*,
                 unknown_item_mods_pending=False):
    stat_type=enums["ITEM_ENCHANTMENT_STAT"]
    equip_type=enums["ITEM_ENCHANTMENT_EQUIP_SPELL"]
    static=[];spells=[];unknown=[]
    for idx,(typ,amount,prop,coeff) in enumerate(zip(
            dbc["ench_type"],dbc["ench_amount"],dbc["ench_prop"],dbc["ench_coeff"])):
        if typ==0:continue
        if typ==stat_type:
            mod=MODS.get(prop)
            if mod is None:
                # Keep the normal historical strict parser unchanged.
                # An OPTIONAL source-only extra enchant may legitimately
                # introduce a future item modifier. Do not misclassify it as
                # a known CHMV stat, E, or approve its user selection.
                if not unknown_item_mods_pending:
                    need(False,"CURRENT_SEASON_ITEM_MOD_UNCLASSIFIED:"+str(prop))
                unknown.append({
                    "component_index":idx+1,
                    "enchant_type_id":typ,
                    "item_mod_or_spell_id":prop,
                    "amount":amount,"coefficient":coeff,
                    "reason":"UNRECOGNIZED_ITEM_MOD_SOURCE_PENDING"})
                continue
            name,category=mod
            static.append({"component_index":idx+1,"item_mod_id":prop,
                           "item_mod":name,"category":category,
                           "dbc_amount":amount,"scaling_id":dbc["id_scaling"],
                           "coefficient":coeff})
        elif typ==enums.get("ITEM_ENCHANTMENT_RESISTANCE"):
            # Pinned SimC declares a non-CHMV resistance-category component.
            # Preserve raw scaling; SimC alone computes its combat value.
            static.append({"component_index":idx+1,
                           "item_mod_id":prop,"item_mod":"resistance",
                           "category":"NON_CHMV_RESISTANCE",
                           "source_enchant_type":"ITEM_ENCHANTMENT_RESISTANCE",
                           "dbc_amount":amount,"scaling_id":dbc["id_scaling"],
                           "coefficient":coeff})
        elif typ==equip_type:
            text=resolve_spelltext(prop,spelltexts)
            handler=handlers.get(prop)
            spells.append({"component_index":idx+1,"driver_spell_id":prop,
                           "source_description":text,
                           "simc_custom_handler":handler,
                           "handler_status":("REGISTERED_IN_PINNED_MIDNIGHT_SOURCE"
                               if handler else
                               "NO_CUSTOM_MIDNIGHT_HANDLER_FOUND_GENERIC_DBC_PATH_NOT_CERTIFIED"),
                           "effect_role":spell_role(text,handler)})
        else:
            unknown.append({"component_index":idx+1,"enchant_type_id":typ,
                            "item_mod_or_spell_id":prop,"amount":amount,
                            "coefficient":coeff})
    chmv=[x for x in static if x["category"]=="CHMV_SECONDARY_RATING"]
    if candidate["enchant_id"]==7967:
        family="crit_effectiveness"
        summary="치명타 효과 강화; 치명타 rating 증가와 별개"
    elif chmv:
        names=sorted({x["item_mod"] for x in chmv})
        family="static_chmv_rating_"+("_".join(names))
        summary="정적 CHMV rating: "+", ".join(names)
    elif static and spells:
        family="static_nonchmv_plus_simc_spell"
        summary="정적 비CHMV 스탯 + SimC 주문 효과"
    elif static:
        family="static_nonchmv_item_mod"
        summary="정적 비CHMV 스탯: "+", ".join(sorted({x["item_mod"] for x in static}))
    elif spells:
        family="simc_spell_effect"
        summary="SimC 주문/발동 효과"
    else:
        family="unclassified_source_effect"
        summary="원본 효과 분류 미확정"
    dynamic=[x for x in spells if x["effect_role"] in (
        "TEMPORARY_CRIT_RATING_PROC","TEMPORARY_HASTE_RATING_PROC",
        "TEMPORARY_MASTERY_RATING_PROC","TEMPORARY_VERSATILITY_RATING_PROC",
        "ADAPTIVE_TEMPORARY_SECONDARY_RATING_PROC")]
    eid=candidate["enchant_id"]
    native=evidence.get(eid,{"status":"NOT_MEASURED","static_E":None,
                             "ui_selectable":False,"source_file":None})
    return {
      "token":candidate["token"],"enchant_id":eid,
      "dbc_name":dbc["dbc_name"],"quality_rank":candidate["quality_rank"],
      "kind":candidate["token"].split("__",1)[0].replace("enchant_",""),
      "item_class":candidate["item_class"],
      "inventory_type_mask":candidate["inventory_type_mask"],
      "item_subclass_mask":candidate["item_subclass_mask"],
      "static_components":static,"spell_effects":spells,
      "unknown_components":unknown,
      "effect_family":family,"effect_summary":summary,
      "static_chmv_rating_present_in_dbc":bool(chmv),
      "static_chmv_stats":sorted({x["item_mod"] for x in chmv}),
      "dynamic_chmv_proc_present_in_spell_text":bool(dynamic),
      "dynamic_chmv_proc_roles":sorted({x["effect_role"] for x in dynamic}),
      "simc_effect_owner":"SIMC",
      "simc_effect_reimplemented":False,
      "simc_custom_handlers":sorted({x["simc_custom_handler"] for x in spells
                                     if x["simc_custom_handler"]}),
      "simc_generic_or_unregistered_spell_count":sum(
          not x["simc_custom_handler"] for x in spells),
      "native_E_evidence":native,
      "budget_policy":("STATIC_E_REQUIRES_EXACT_MATCHED_NATIVE_PROFILE_AND_IS_FIXED_INSIDE_G"
                       if chmv else
                       "NO_STATIC_CHMV_COMPONENT_IN_DBC_ROW; DYNAMIC_EFFECTS_STAY_WITH_SIMC"),
      "selection_status":("EXISTING_EAGLE_ONE_SCOPE_USER_CHOICE" if eid==7967 else
                          "DEVELOPER_ONLY_EXACT_SCOPE" if eid==8025 else
                          "LOCKED_NO_GENERAL_USER_ADMISSION"),
      "effect_source_status":("DBC_STAT_AND_SPELLTEXT_SOURCE_CLASSIFIED"
                              if not unknown else "UNKNOWN_DBC_COMPONENT_REVIEW_REQUIRED")
    }
V191_SCHEMA="v191_unified_patch_season_expansion_data_candidates_v1"

def candidates_from_v191(season):
    """Project v191's live SimC candidates into the classifier input contract.

    No checked-in 38-row candidate copy is read on this path. v191 owns the
    current source rows; this projection preserves exact identity/masks.
    """
    need(season.get("schema")==V191_SCHEMA and
         season.get("source_first") is True and
         season.get("automatic_ui_promotion") is False and
         season.get("native_calls")==0 and
         season.get("network_calls_by_compiler")==0 and
         season.get("simc_revision")==SIMC_COMMIT and
         season.get("game_build")=="12.1.5.70575",
         "V191_LIVE_CANDIDATE_SOURCE_CONTRACT_INVALID")
    current=season.get("enchants",{}).get("current_season_midnight",{})
    rows=current.get("highest_rank_candidates")
    need(current.get("count")==38 and type(rows) is list and len(rows)==38,
         "V191_LIVE_ENCHANT_CANDIDATE_COUNT_INVALID")
    projected=[];seen=set()
    for row in rows:
        need(type(row) is dict and row.get("user_selectable") is False,
             "V191_LIVE_ENCHANT_AUTO_SELECTION_INVALID")
        token=row.get("simc_token")
        eid=row.get("enchant_id")
        need(type(token) is str and token.startswith("enchant_")
             and type(eid) is int and eid>0 and eid not in seen,
             "V191_LIVE_ENCHANT_IDENTITY_INVALID")
        seen.add(eid)
        mask=row.get("inventory_type_mask")
        options=row.get("inventory_type_options")
        need(type(mask) is int and mask>=0 and type(options) is list
             and options==[i for i in range(1,31) if mask&(1<<i)],
             "V191_LIVE_ENCHANT_SLOT_MASK_DRIFT:"+str(eid))
        projected.append({
          "token":token,"enchant_id":eid,
          "quality_rank":row.get("quality_rank"),
          "item_class":row.get("item_class"),
          "inventory_type_mask":mask,
          "item_subclass_mask":row.get("item_subclass_mask"),
          "approved":False
        })
    return {
      "schema":"v196_source_first_enchant_candidates_v1",
      "status":"SOURCE_OBSERVED_NOT_NATIVE_BUDGET_VERIFIED",
      "season_game_build":season["game_build"],
      "simc_commit":season["simc_revision"],
      "source_artifact_id":None,
      "user_selectable":False,
      "rows":projected
    }

def compile_catalog(candidates,source_dir,proof_8025,proof_7967):
    candidate_source_schema=candidates.get("schema")
    if candidate_source_schema==V191_SCHEMA:
        candidates=candidates_from_v191(candidates)
    elif candidate_source_schema!="v196_source_first_enchant_candidates_v1":
        need(False,"V191_ENCHANT_CANDIDATE_SOURCE_DRIFT")
    need(candidates.get("schema")=="v196_source_first_enchant_candidates_v1"
         and candidates.get("status")=="SOURCE_OBSERVED_NOT_NATIVE_BUDGET_VERIFIED"
         and candidates.get("simc_commit")==SIMC_COMMIT
         and candidates.get("season_game_build")=="12.1.5.70575"
         and candidates.get("user_selectable") is False,
         "V191_ENCHANT_CANDIDATE_SOURCE_DRIFT")
    need(type(candidates.get("rows")) is list and len(candidates["rows"])==38,
         "V191_ENCHANT_CANDIDATE_COUNT_INVALID")
    sources,source_receipt=load_pinned_sources(source_dir)
    builds={name:build_from_header(sources[name],name)
            for name in ("permanent_enchant.inc","spell_item_enchantment.inc",
                         "spelltext_data.inc")}
    need(set(builds.values())=={"12.1.5.70575"},
         "SIMC_GENERATED_ENCHANT_BUILD_MISMATCH")
    permanent=parse_permanent(sources["permanent_enchant.inc"])
    ids={r["enchant_id"] for r in candidates["rows"]}
    need(len(ids)==38,"V191_ENCHANT_IDS_DUPLICATE")
    for row in candidates["rows"]:
        matches=[source for source in permanent.get(row["enchant_id"],[])
                 if source["token"]==row["token"]
                 and source["quality_rank"]==row["quality_rank"]
                 and source["item_class"]==row["item_class"]
                 and source["inventory_type_mask"]==row["inventory_type_mask"]
                 and source["item_subclass_mask"]==row["item_subclass_mask"]]
        need(len(matches)==1,
             "V191_CANDIDATE_VS_PINNED_PERMANENT_SOURCE_DRIFT:"+str(row["enchant_id"]))
    dbc=parse_dbc_rows(sources["spell_item_enchantment.inc"],ids)
    enums=parse_enums(sources["data_enums.hh"])
    spelltexts=parse_spelltexts(sources["spelltext_data.inc"])
    handlers=parse_custom_handlers(sources["unique_gear_midnight.cpp"])
    enchant_pipeline=sources["enchants.cpp"]
    need("case ITEM_ENCHANTMENT_STAT:" in enchant_pipeline
         and "case ITEM_ENCHANTMENT_EQUIP_SPELL:" in enchant_pipeline
         and "passive_enchant" in enchant_pipeline,
         "SIMC_ITEM_ENCHANT_PIPELINE_SOURCE_CONTRACT_DRIFT")
    evidence={
      8025:verify_evidence(proof_8025,"8025"),
      7967:verify_evidence(proof_7967,"7967")}
    rows=[classify_row(r,dbc[r["enchant_id"]],enums,spelltexts,handlers,evidence)
          for r in sorted(candidates["rows"],key=lambda x:x["enchant_id"])]
    need(len(rows)==38 and len({x["enchant_id"] for x in rows})==38,
         "V211_CLASSIFICATION_COVERAGE_INVALID")
    need(sum(x["static_chmv_rating_present_in_dbc"] for x in rows)==8,
         "V211_STATIC_CHMV_SOURCE_COUNT_DRIFT")
    need(sum(x["selection_status"]=="EXISTING_EAGLE_ONE_SCOPE_USER_CHOICE"
             for x in rows)==1 and
         sum(x["selection_status"]=="DEVELOPER_ONLY_EXACT_SCOPE" for x in rows)==1,
         "V211_SELECTION_BOUNDARY_DRIFT")
    need(not any(x["unknown_components"] for x in rows),
         "V211_UNKNOWN_DBC_EFFECT_COMPONENT")
    return {
      "schema":SCHEMA,
      "status":"SOURCE_CLASSIFIED_NOT_GENERAL_NATIVE_ACCEPTANCE_OR_UI_PROMOTION",
      "season_game_build":candidates["season_game_build"],
      "simc_commit":SIMC_COMMIT,
      "source_files":source_receipt,
      "simc_item_enchant_pipeline":{
        "static_stat_path":"ITEM_ENCHANTMENT_STAT",
        "spell_effect_path":"ITEM_ENCHANTMENT_EQUIP_SPELL",
        "passive_spell_path":"passive_enchant",
        "owner":"SIMC",
        "source_file":"engine/item/enchants.cpp"
      },
      "candidate_source_artifact_id":candidates.get("source_artifact_id"),
      "candidate_source_schema":candidate_source_schema,
      "counts":{"total":38,"static_chmv_rating":8,
                "static_nonchmv_only_or_mixed":sum(
                    bool(x["static_components"]) and
                    not x["static_chmv_rating_present_in_dbc"] for x in rows),
                "spell_effects":sum(bool(x["spell_effects"]) for x in rows),
                "native_E_measured":2,"user_selectable_existing_scope":1,
                "developer_only_exact_scope":1,"locked":36},
      "native_calls":0,"network_calls_by_classifier":0,
      "automatic_ui_promotion":False,
      "simc_effect_reimplemented":False,
      "rows":rows,
      "limitations":[
        "DBC static component classification is not a generalized exact Native E measurement.",
        "enchant_id 8025 E=haste30 is one Linux Frost ilvl334 finger1 profile only.",
        "enchant_id 7967 E=0 is one Windows Retribution Paladin ilvl334 finger1 profile only.",
        "The other six static CHMV ring enchants have no exact Native E measurement.",
        "Spell descriptions and custom registration identify SimC-owned effect semantics, not independent proof of all proc acceptance or mechanics.",
        "Weapon subclass mask zero does not certify exact hand/weapon eligibility.",
        "All 37 choices other than existing one-scope Eagle remain non-user-selectable; 8025 remains developer-only."
      ]
    }
# Fresh-season production source path, sharing the normal v211 parser and
# classification logic. The earlier fixed 38-row/old-E routine is retained
# ONLY for backwards compatibility with an already-installed season.
FRESH_SOURCE_SCHEMA="v211_fresh_simc_source_manifest_v1"
FRESH_REQUIRED=("permanent_enchant.inc","spell_item_enchantment.inc",
                "spelltext_data.inc","data_enums.hh",
                "unique_gear.cpp","enchants.cpp")
FRESH_FIXED_PATHS={
    "permanent_enchant.inc":"engine/dbc/generated/permanent_enchant.inc",
    "spell_item_enchantment.inc":
        "engine/dbc/generated/spell_item_enchantment.inc",
    "spelltext_data.inc":"engine/dbc/generated/spelltext_data.inc",
    "data_enums.hh":"engine/dbc/data_enums.hh",
    "enchants.cpp":"engine/item/enchants.cpp"}
HASH40=re.compile("[0-9a-f]{40}\\Z")
HASH64=re.compile("[0-9a-f]{64}\\Z")
BUILD_RE=re.compile("[0-9]+(?:\\.[0-9]+){3}\\Z")


def load_fresh_sources(folder,manifest,*,game_build,simc_revision):
    """Reuse the real v211 parsers with exact new pinned source bytes.

    The manifest binds downloaded bytes; it is not independent proof that
    the URL was actually retrieved. Normal v161/v191 source receipts own
    that provenance. No historical v202/v206 Native E receipts are loaded.
    """
    need(type(manifest) is dict and
         manifest.get("schema")==FRESH_SOURCE_SCHEMA and
         manifest.get("game_build")==game_build and
         manifest.get("simc_revision")==simc_revision and
         type(manifest.get("files")) is dict and
         set(manifest["files"])==set(FRESH_REQUIRED),
         "FRESH_SIMC_SOURCE_MANIFEST_BUILD_OR_FILES_INVALID")
    outputs={};receipts={}
    for key in FRESH_REQUIRED:
        row=manifest["files"][key]
        need(type(row) is dict and
             set(row)=={"source_path","size_bytes","sha256","git_blob_sha1"}
             and type(row["source_path"]) is str
             and type(row["size_bytes"]) is int and
             0<row["size_bytes"]<=MAX_SOURCE and
             type(row["sha256"]) is str and HASH64.fullmatch(row["sha256"]) and
             type(row["git_blob_sha1"]) is str and HASH40.fullmatch(
                 row["git_blob_sha1"]),
             "FRESH_SIMC_SOURCE_FILE_RECORD_INVALID:"+key)
        if key=="unique_gear.cpp":
            need(re.fullmatch(
                r"engine/player/unique_gear_[a-z0-9_]+\.cpp",
                row["source_path"]) is not None,
                "FRESH_SIMC_HANDLER_RELATIVE_PATH_INVALID")
        else:
            need(row["source_path"]==FRESH_FIXED_PATHS[key],
                 "FRESH_SIMC_SOURCE_RELATIVE_PATH_CHANGED:"+key)
        raw=read_bytes(Path(folder)/key)
        need(len(raw)==row["size_bytes"] and
             sha256(raw)==row["sha256"] and
             git_blob_sha(raw)==row["git_blob_sha1"],
             "FRESH_SIMC_SOURCE_BYTES_OR_GIT_BLOB_CHANGED:"+key)
        try:
            outputs[key]=raw.decode("utf8")
        except UnicodeError as exc:
            raise SourceBlocked("FRESH_SIMC_SOURCE_UTF8_INVALID:"+key) from exc
        receipts[key]={"path":row["source_path"],
                       "size_bytes":len(raw),"sha256":sha256(raw),
                       "git_blob_sha1":git_blob_sha(raw)}
    for key in ("permanent_enchant.inc","spell_item_enchantment.inc",
                "spelltext_data.inc"):
        need(build_from_header(outputs[key],key)==game_build,
             "FRESH_SIMC_GENERATED_BUILD_DRIFT:"+key)
    return outputs,receipts


def candidates_from_v191_fresh(season):
    """A live v191 input, not a fixed old 38-entry Midnight snapshot."""
    need(type(season) is dict and
         season.get("schema")==V191_SCHEMA and
         season.get("source_first") is True and
         season.get("automatic_ui_promotion") is False and
         season.get("native_calls")==0 and
         season.get("network_calls_by_compiler")==0 and
         type(season.get("simc_revision")) is str and
         HASH40.fullmatch(season["simc_revision"]) is not None and
         type(season.get("game_build")) is str and
         BUILD_RE.fullmatch(season["game_build"]) is not None,
         "FRESH_V191_SOURCE_IDENTITY_REQUIRED")
    enchants=season.get("enchants",{})
    current=enchants.get("current_season")
    if current is None:
        current=enchants.get("current_season_midnight")
    need(type(current) is dict and
         type(current.get("highest_rank_candidates")) is list and
         current.get("count")==len(current["highest_rank_candidates"]) and
         1<=current["count"]<=1000,
         "FRESH_V191_SOURCE_CANDIDATES_REQUIRED")
    rows=[]; seen=set()
    for row in current["highest_rank_candidates"]:
        need(type(row) is dict and row.get("user_selectable") is False
             and type(row.get("enchant_id")) is int and
             row["enchant_id"]>0 and row["enchant_id"] not in seen
             and type(row.get("simc_token")) is str and
             row["simc_token"].startswith("enchant_")
             and type(row.get("quality_rank")) is int
             and type(row.get("item_class")) is int and
             type(row.get("inventory_type_mask")) is int and
             row["inventory_type_mask"]>=0 and
             type(row.get("item_subclass_mask")) is int and
             type(row.get("inventory_type_options")) is list and
             row["inventory_type_options"]==[
                 i for i in range(1,31)
                 if row["inventory_type_mask"]&(1<<i)],
             "FRESH_V191_ENCHANT_ID_TOKEN_MASK_OR_OPTION_INVALID")
        seen.add(row["enchant_id"])
        rows.append({
            "enchant_id":row["enchant_id"],
            "token":row["simc_token"],
            "quality_rank":row["quality_rank"],
            "item_class":row["item_class"],
            "inventory_type_mask":row["inventory_type_mask"],
            "item_subclass_mask":row["item_subclass_mask"],
            "approved":False})
    return rows



def source_rank_component_comparison(ordered, dbc, selected_id, enums):
    """Existing pinned SimC DBC: compare raw *static shape and coefficients*.

    Exact same source component types, stat IDs, scaling and use conditions
    and component-wise nondecreasing rank values are evidence of raw strength
    direction, NOT proof of same in-game effect, runtime amount or UI rank
    dominance. Different equip spell driver IDs, unknown stat types or
    negative/scaled semantics never silently qualify. This is an optional
    detail inside the existing v211 quality observation, not a new Gate.
    """
    stat_type=enums["ITEM_ENCHANTMENT_STAT"]
    resist_type=enums.get("ITEM_ENCHANTMENT_RESISTANCE")
    conditions=("id_gem","id_scaling","min_scaling_level",
                "max_scaling_level","min_ilevel","max_ilevel",
                "req_skill","req_skill_value")
    records=[dbc[r["enchant_id"]] for r in ordered]
    selected=next(i for i,r in enumerate(ordered)
                  if r["enchant_id"]==selected_id)
    shapes=[]
    components=[]
    for record in records:
        parts=[(int(t),int(p),int(a),float(c))
               for t,p,a,c in zip(
                   record["ench_type"],record["ench_prop"],
                   record["ench_amount"],record["ench_coeff"])
               if t!=0]
        shapes.append([(t,p) for t,p,_,_ in parts])
        components.append(parts)
    same_conditions=(len({tuple(x[k] for k in conditions)
                          for x in records})==1)
    same_components=(bool(shapes[0])
                     and all(shape==shapes[0] for shape in shapes))
    allowed_types={stat_type}
    if resist_type is not None:
        allowed_types.add(resist_type)
    only_known_static=(same_components and
                       all(t in allowed_types and
                           (t!=stat_type or p in MODS)
                           for t,p in shapes[0]))
    nonnegative_values=(only_known_static and all(
        a>=0 and c>=0.0 and c<float("inf")
        for parts in components for _,_,a,c in parts))
    compare=(len(ordered)>1 and same_conditions
             and only_known_static and nonnegative_values)
    raw_noninferior=(compare and all(
        components[selected][k][2]>=other[k][2] and
        components[selected][k][3]>=other[k][3]
        for other in components for k in range(len(components[selected]))))
    strictly_higher=(raw_noninferior and any(
        components[selected][k][2]>other[k][2] or
        components[selected][k][3]>other[k][3]
        for j,other in enumerate(components) if j!=selected
        for k in range(len(components[selected]))))
    drivers=[{"enchant_id":ordered[i]["enchant_id"],
              "quality_rank":ordered[i]["quality_rank"],
              "id_spell":record["id_spell"],
              "components":[{"enchant_type_id":t,"stat_or_spell_id":p,
                             "amount":a,"coefficient":c}
                            for t,p,a,c in components[i]]}
             for i,record in enumerate(records)]
    if not same_conditions:
        status="SOURCE_USE_OR_SCALING_SCOPE_DIFFERS"
    elif not only_known_static:
        status="SOURCE_COMPONENT_KIND_OR_SPELL_DRIVER_NEEDS_REVIEW"
    elif not nonnegative_values or not compare:
        status="SOURCE_STATIC_NUMERIC_COMPARISON_PENDING"
    elif not raw_noninferior:
        status="SOURCE_SELECTED_RANK_RAW_COMPONENT_NOT_NONINFERIOR"
    else:
        status="SOURCE_STATIC_COMPONENTS_RAW_NONDECREASING_UNADMITTED"
    observation={
        "status":status,
        "source_same_scaling_and_use_conditions":bool(same_conditions),
        "source_same_component_types_and_ids":bool(same_components),
        "source_all_components_known_static":bool(only_known_static),
        "source_raw_amount_and_coefficient_nondecreasing":bool(raw_noninferior),
        "source_strictly_stronger_raw_component":bool(strictly_higher),
        "source_id_spell_identical":len({r["id_spell"] for r in records})==1,
        # Original pinned SimC sc_item_data.cpp first reads the linked
        # E_ENCHANT_ITEM spell average, using DBC coefficients only as
        # fallback. Therefore increasing coefficients NEVER certify the
        # actual runtime amounts when the source has id_spell > 0.
        "simc_spell_value_may_override_raw_coefficient":
            any(r["id_spell"]>0 for r in records),
        "stat_value_precedence_source":
            "SIMC_ENCHANT_SPELL_AVERAGE_FIRST_THEN_DBC_COEFFICIENT_FALLBACK",
        "by_source_rank":drivers,
        "same_effect_and_use_conditions_verified":False,
        "quality_noninferiority_runtime_verified":False,
        "policy_A_product_input_verified":False,
        "ui_selectable":False}
    observation["source_observation_sha256"]=sha256(
        canonical(observation).encode("utf8"))
    return observation


def _fresh_static_quality_source_only(season,candidates,permanent,dbc_text,enums):
    """Compare source-observed rank variants; NEVER emit a Policy A proof.

    The existing v191 raw permanent records retain the lower-ranked variants.
    A source-only numerical comparison is possible only with the same exact
    SimC token/masks, stable DBC use restrictions, non-scaled static stats and
    no spell/unknown effect components. Physical item/season membership and
    actual user applicability are outside this projection.
    """
    permanent_source=season.get("enchants",{}).get("permanent",{})
    raw=permanent_source.get("source_records")
    if raw is None:
        return {"schema":"v211_static_quality_source_only_v1",
                "status":"RAW_PERMANENT_RANK_SOURCE_NOT_PRESENT",
                "observations":[],"policy_A_product_input_verified":False,
                "ui_selectable":False,"native_calls":0}
    need(type(raw) is list and
         type(permanent_source.get("source_rows")) is int and
         permanent_source["source_rows"]==len(raw) and len(raw)<=10000,
         "FRESH_QUALITY_RAW_SOURCE_COUNT_DRIFT")
    fields=("enchant_id","quality_rank","item_class",
            "inventory_type_mask","item_subclass_mask","simc_token")
    observations=[]
    all_families=[]
    for selected in candidates:
        key=(selected["token"],selected["item_class"],
             selected["inventory_type_mask"],selected["item_subclass_mask"])
        family=[x for x in raw if type(x) is dict and
                (x.get("simc_token"),x.get("item_class"),
                 x.get("inventory_type_mask"),x.get("item_subclass_mask"))==key]
        need(bool(family) and
             all(type(x.get("enchant_id")) is int and x["enchant_id"]>0 and
                 type(x.get("quality_rank")) is int and x["quality_rank"]>=0
                 for x in family) and
             len({x["enchant_id"] for x in family})==len(family) and
             any(x["enchant_id"]==selected["enchant_id"] and
                 x["quality_rank"]==selected["quality_rank"]
                 for x in family) and
             selected["quality_rank"]==max(x["quality_rank"] for x in family),
             "FRESH_QUALITY_SELECTED_RANK_OR_SOURCE_FAMILY_DRIFT")
        # Verify the WHOLE selected family against the independently pinned
        # SimC table. Otherwise a lower-rank variant could be omitted or
        # relabeled in v191 and falsely appear non-inferior by comparison
        # with only the remaining ranks.
        original_family=sorted(
            (p["enchant_id"],p["quality_rank"])
            for variants in permanent.values() for p in variants
            if (p["token"],p["item_class"],p["inventory_type_mask"],
                p["item_subclass_mask"])==key)
        actual_family=sorted((x["enchant_id"],x["quality_rank"])
                             for x in family)
        need(actual_family==original_family,
             "FRESH_QUALITY_FULL_PINNED_RANK_FAMILY_COVERAGE_DRIFT")
        for row in family:
            expected={k:row[k] for k in fields}
            observed=[x for x in permanent.get(row["enchant_id"],[])
                      if (x["enchant_id"],x["quality_rank"],
                          x["item_class"],x["inventory_type_mask"],
                          x["item_subclass_mask"],x["token"])==
                         (expected["enchant_id"],expected["quality_rank"],
                          expected["item_class"],expected["inventory_type_mask"],
                          expected["item_subclass_mask"],expected["simc_token"])]
            need(len(observed)==1,"FRESH_QUALITY_RAW_PINNED_SIMC_DRIFT")
        all_families.append((selected,family))
    ids={x["enchant_id"] for _,family in all_families for x in family}
    dbc=parse_dbc_rows(dbc_text,ids)
    stat_type=enums["ITEM_ENCHANTMENT_STAT"]
    condition_keys=("id_gem","min_scaling_level","max_scaling_level",
                    "min_ilevel","max_ilevel","req_skill","req_skill_value")
    for selected,family in all_families:
        ordered=sorted(family,key=lambda x:(-x["quality_rank"],x["enchant_id"]))
        vectors=[]
        use_scope=[]
        static_only=True
        for row in ordered:
            record=dbc[row["enchant_id"]]
            use_scope.append(tuple(record[k] for k in condition_keys))
            if record["id_scaling"]!=0 or record["id_spell"]!=0:
                static_only=False
            vector={}
            for typ,amount,prop,coeff in zip(
                    record["ench_type"],record["ench_amount"],
                    record["ench_prop"],record["ench_coeff"]):
                if typ==0:
                    continue
                if (typ!=stat_type or coeff!=0.0 or amount<0 or prop<=0):
                    static_only=False
                    continue
                vector[prop]=vector.get(prop,0)+amount
            if not vector:
                static_only=False
            vectors.append(vector)
        same_effect=(len(ordered)>=2 and static_only and
                     len(set(use_scope))==1 and
                     all(set(v)==set(vectors[0]) for v in vectors))
        chosen=next(i for i,r in enumerate(ordered)
                    if r["enchant_id"]==selected["enchant_id"])
        noninferior=(same_effect and
                     all(all(vectors[chosen][k]>=v[k] for k in vectors[chosen])
                         for v in vectors))
        status=("STATIC_DBC_SOURCE_NONINFERIOR_UNADMITTED"
                if same_effect and noninferior else
                "STATIC_DBC_SOURCE_LOWER_RANK_STRONGER_UNADMITTED"
                if same_effect else "SOURCE_EFFECT_OR_USE_CONDITIONS_PENDING")
        evidence={"game_build":season["game_build"],
                  "simc_revision":season["simc_revision"],
                  "selected_enchant_id":selected["enchant_id"],
                  "observed_ranks":[{"enchant_id":r["enchant_id"],
                                     "quality_rank":r["quality_rank"],
                                     "raw_stat_mod_amounts":vectors[i]}
                                    for i,r in enumerate(ordered)],
                  "source_use_restrictions_identical":len(set(use_scope))==1,
                  "static_unscaled_same_stat_kinds":bool(same_effect)}
        observations.append({
            "selected_enchant_id":selected["enchant_id"],
            "status":status,
            "source_only_noninferior":bool(noninferior),
            "source_observation_sha256":sha256(canonical(evidence).encode("utf8")),
            "source_rank_component_comparison":
                source_rank_component_comparison(
                    ordered,dbc,selected["enchant_id"],enums),
            "observed_rank_count":len(ordered),
            "policy_A_product_input_verified":False,
            "ui_selectable":False})
    return {"schema":"v211_static_quality_source_only_v1",
            "status":"PINNED_STATIC_DBC_RANK_COMPARISON_NOT_GAME_ADMISSION",
            "observations":observations,
            "policy_A_product_input_verified":False,
            "ui_selectable":False,"native_calls":0}


def compile_pending_optional_permanent(season,*,shared_record,shared_receipt_sha256,
                                       shared_manifest_sha256):
    """No optional bundle: retain the mandatory original DBC identity only.
    Called by v241 after exact v275 receipt/bytes verification. No inferred
    absence of enchant effects, no input-route proof, no E measurement.
    """
    status="OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING"
    need(season.get("schema")==V191_SCHEMA and
         season.get("optional_permanent_enchants_status")==status and
         season.get("source_budget_state")=="NEW_SEASON_J_F_EVIDENCE_PENDING" and
         season.get("enchants",{}).get("current_season",{}).get("count")==0 and
         season["enchants"]["current_season"].get("highest_rank_candidates")==[] and
         season.get("enchants",{}).get("permanent",{}).get("source_rows","MISSING") is None and
         set(season.get("simc_generated_sources",{}))=={"temporary_enchant","gem_property"} and
         type(shared_receipt_sha256) is str and HASH64.fullmatch(shared_receipt_sha256) and
         type(shared_manifest_sha256) is str and HASH64.fullmatch(shared_manifest_sha256) and
         type(shared_record) is dict and
         shared_record.get("source_path")==FRESH_FIXED_PATHS["spell_item_enchantment.inc"],
         "FRESH_OPTIONAL_PERMANENT_PENDING_SOURCE_INVALID")
    return {"schema":SCHEMA,
        "status":"SOURCE_CLASSIFIED_NOT_GENERAL_NATIVE_ACCEPTANCE_OR_UI_PROMOTION",
        "optional_permanent_enchants_status":status,
        "season_game_build":season["game_build"],"simc_commit":season["simc_revision"],
        "source_files":{"spell_item_enchantment.inc":{
            "path":shared_record["source_path"],"size_bytes":shared_record["size_bytes"],
            "sha256":shared_record["sha256"],"git_blob_sha1":shared_record["git_blob_sha1"]}},
        "simc_item_enchant_pipeline":None,
        "candidate_source_artifact_id":None,"candidate_source_schema":V191_SCHEMA,
        "counts":dict.fromkeys(("total","static_chmv_rating","static_nonchmv_only_or_mixed",
            "spell_effects","native_E_measured","user_selectable_existing_scope",
            "developer_only_exact_scope","locked"),0),
        "native_calls":0,"network_calls_by_classifier":0,
        "automatic_ui_promotion":False,"simc_effect_reimplemented":False,
        "rows":[],"source_manifest_sha256":shared_manifest_sha256,
        "shared_dbc_receipt_sha256":shared_receipt_sha256,
        "source_retrieval_independently_authenticated_here":False,
        "J_F_O_G_not_calculated":True,
        "limitations":["Optional permanent enchant source coverage unknown; no candidates observed or approved."]}


def compile_fresh_season(season,source_dir,manifest):
    """New season source-bound classification, without old 38/native E pins.

    This is the original v211 compiler reused by the normal Build, NOT a
    second Environment Builder. Unverified choices remain unapproved.
    """
    candidates=candidates_from_v191_fresh(season)
    build=season["game_build"];commit=season["simc_revision"]
    sources,source_receipt=load_fresh_sources(
        source_dir,manifest,game_build=build,simc_revision=commit)
    permanent=parse_permanent(sources["permanent_enchant.inc"])
    ids=set()
    for row in candidates:
        eid=row["enchant_id"]
        need(eid not in ids,"FRESH_V191_ENCHANT_ID_DUPLICATE")
        ids.add(eid)
        matches=[p for p in permanent.get(eid,[])
                 if p["token"]==row["token"]
                 and p["quality_rank"]==row["quality_rank"]
                 and p["item_class"]==row["item_class"]
                 and p["inventory_type_mask"]==row["inventory_type_mask"]
                 and p["item_subclass_mask"]==row["item_subclass_mask"]]
        need(len(matches)==1,
             "FRESH_V191_SIMC_PERMANENT_ENCHANT_NOT_EXACT:"+str(eid))
    dbc=parse_dbc_rows(sources["spell_item_enchantment.inc"],ids,
                       allow_missing_optional_ids=True)
    enums=parse_enums(sources["data_enums.hh"])
    # Optional static rank comparison never blocks fresh-season base inputs.
    # The prior code referenced this output without ever computing it in
    # this function; retain the strict selected-row validation above.
    try:
        quality_source_only=_fresh_static_quality_source_only(
            season,candidates,permanent,
            sources["spell_item_enchantment.inc"],enums)
    except SourceBlocked as exc:
        quality_source_only={
            "schema":"v211_static_quality_source_only_v1",
            "status":"OPTIONAL_SOURCE_QUALITY_COMPARISON_PENDING",
            "reason_code":str(exc),
            "observations":[],
            "policy_A_product_input_verified":False,
            "ui_selectable":False,"native_calls":0}
    spells=parse_spelltexts(sources["spelltext_data.inc"])
    handlers=parse_custom_handlers(sources["unique_gear.cpp"])
    need("case ITEM_ENCHANTMENT_STAT:" in sources["enchants.cpp"] and
         "case ITEM_ENCHANTMENT_EQUIP_SPELL:" in sources["enchants.cpp"] and
         "passive_enchant" in sources["enchants.cpp"],
         "FRESH_SIMC_ENCHANT_PIPELINE_MISSING")
    rows=[]
    for row in sorted(candidates,key=lambda r:r["enchant_id"]):
        if row["enchant_id"] in dbc:
            rows.append(classify_row(row,dbc[row["enchant_id"]],enums,
                                     spells,handlers,{}))
        else:
            # Preserve the exact v191/permanent table identity; absence of
            # this optional DBC ID is not an observation of zero static E.
            # The existing v213 join can retain the physical candidate,
            # but v216 must not issue a SimC-input or static-E proof for it.
            rows.append({
                **{k:row[k] for k in ("token","enchant_id","quality_rank",
                     "item_class","inventory_type_mask","item_subclass_mask")},
                "dbc_name":None,
                "kind":row["token"].split("__",1)[0].replace("enchant_",""),
                "static_components":[],"spell_effects":[],
                "unknown_components":[{"reason":
                    "OPTIONAL_PERMANENT_ENCHANT_DBC_ID_ABSENT"}],
                "effect_family":"unclassified_source_effect",
                "effect_summary":"마부 원본 효과 정보 미확정",
                "static_chmv_rating_present_in_dbc":None,
                "static_chmv_stats":[],
                "dynamic_chmv_proc_present_in_spell_text":None,
                "dynamic_chmv_proc_roles":[],
                "simc_effect_owner":"SIMC",
                "simc_effect_reimplemented":False,
                "simc_custom_handlers":[],
                "simc_generic_or_unregistered_spell_count":None,
                "budget_policy":"OPTIONAL_PERMANENT_ENCHANT_DBC_ID_PENDING",
                "effect_source_status":"OPTIONAL_PERMANENT_ENCHANT_DBC_ID_PENDING",
            })
    # Existing id7967/8025 approvals, E measurements and semantics are
    # strictly scope-specific; do NOT transfer old evidence to a new build.
    for row in rows:
        row["selection_status"]="LOCKED_PENDING_CURRENT_SEASON_ITEM_EFFECT_PROOF"
        row["native_E_evidence"]={
            "status":"NOT_MEASURED_NEW_BUILD","static_E":None,
            "ui_selectable":False,"source_file":None}
        if row["enchant_id"]==7967:
            row["effect_family"]="SIMC_SOURCE_EFFECT_REQUIRES_NEW_BUILD_PROOF"
            row["effect_summary"]="기존 시즌 치명 효과 설명 미승격; 새 빌드 원본·SimC 확인 필요"
    counts={"total":len(rows),
            "static_chmv_rating":sum(
                x["static_chmv_rating_present_in_dbc"] is True for x in rows),
            "static_nonchmv_only_or_mixed":sum(
                bool(x["static_components"]) and
                not x["static_chmv_rating_present_in_dbc"] for x in rows),
            "spell_effects":sum(bool(x["spell_effects"]) for x in rows),
            "native_E_measured":0,"user_selectable_existing_scope":0,
            "developer_only_exact_scope":0,"locked":len(rows)}
    result={
       "schema":SCHEMA,
       "status":"SOURCE_CLASSIFIED_NOT_GENERAL_NATIVE_ACCEPTANCE_OR_UI_PROMOTION",
       "season_game_build":build,
       "simc_commit":commit,
       "source_files":source_receipt,
       "static_quality_comparison_source_only":quality_source_only,
       "simc_item_enchant_pipeline":{
           "static_stat_path":"ITEM_ENCHANTMENT_STAT",
           "spell_effect_path":"ITEM_ENCHANTMENT_EQUIP_SPELL",
           "passive_spell_path":"passive_enchant","owner":"SIMC",
           "source_file":"engine/item/enchants.cpp"},
       "candidate_source_artifact_id":None,
       "candidate_source_schema":V191_SCHEMA,
       "counts":counts,
       "native_calls":0,"network_calls_by_classifier":0,
       "automatic_ui_promotion":False,
       "simc_effect_reimplemented":False,
       "rows":rows,
       "source_manifest_sha256":sha256(canonical(manifest).encode("utf8")),
       "source_retrieval_independently_authenticated_here":False,
       "J_F_O_G_not_calculated":True,
       "limitations":[
           "Fresh source hashes bind bytes but cannot prove actual upstream retrieval.",
           "Current-season enchant item/effect ownership and highest quality require evidence.",
           "Existing prior-season E/7967 approvals were NOT reused.",
           "Unknown DBC components remain unapproved, not reimplemented.",
           "New G/J/F/O and user UI admission remain pending."]}
    return result


def verify_runtime_manifest(compiled,runtime):
    """The checked-in UI metadata must be an exact compact projection."""
    need(runtime.get("schema")==SCHEMA and
         runtime.get("status")==compiled["status"] and
         runtime.get("simc_commit")==compiled["simc_commit"] and
         runtime.get("season_game_build")==compiled["season_game_build"] and
         (runtime.get("candidate_source_artifact_id")==compiled.get("candidate_source_artifact_id")
          or (compiled.get("candidate_source_schema")==V191_SCHEMA
              and runtime.get("candidate_source_artifact_id")==12961140046)) and
         runtime.get("source_files")==compiled["source_files"] and
         runtime.get("simc_item_enchant_pipeline")==compiled["simc_item_enchant_pipeline"] and
         runtime.get("counts")==compiled["counts"] and
         runtime.get("native_calls")==0 and
         runtime.get("automatic_ui_promotion") is False and
         runtime.get("simc_effect_reimplemented") is False,
         "V211_RUNTIME_MANIFEST_PROVENANCE_OR_COUNTS_DRIFT")
    rows=runtime.get("rows")
    need(type(rows) is list and len(rows)==38,
         "V211_RUNTIME_MANIFEST_ROW_COUNT_INVALID")
    compact={x.get("enchant_id"):x for x in rows}
    need(len(compact)==38,"V211_RUNTIME_MANIFEST_DUPLICATE_ID")
    for source in compiled["rows"]:
        target=compact.get(source["enchant_id"])
        need(target is not None and target.get("token")==source["token"],
             "V211_RUNTIME_MANIFEST_IDENTITY_DRIFT:"+str(source["enchant_id"]))
        expected={
          "effect_family":source["effect_family"],
          "static_components":[x["item_mod"] for x in source["static_components"]],
          "static_chmv_rating_present":source["static_chmv_rating_present_in_dbc"],
          "static_chmv_stats":source["static_chmv_stats"],
          "driver_spell_ids":[x["driver_spell_id"] for x in source["spell_effects"]],
          "spell_effect_roles":[x["effect_role"] for x in source["spell_effects"]],
          "dynamic_chmv_proc_roles":source["dynamic_chmv_proc_roles"],
          "dynamic_chmv_proc_present":source["dynamic_chmv_proc_present_in_spell_text"],
          "simc_custom_handlers":source["simc_custom_handlers"],
          "simc_generic_or_unregistered_spell_count":source["simc_generic_or_unregistered_spell_count"],
          "native_E_status":source["native_E_evidence"]["status"],
          "native_E":source["native_E_evidence"]["static_E"],
          "selection_status":source["selection_status"],
          "simc_effect_owner":source["simc_effect_owner"],
          "simc_effect_reimplemented":source["simc_effect_reimplemented"]}
        mismatches=[k for k,v in expected.items() if target.get(k)!=v]
        need(not mismatches,
             "V211_RUNTIME_MANIFEST_CLASSIFICATION_DRIFT:"+
             str(source["enchant_id"])+":"+",".join(mismatches))
    return True

def fresh_main(argv):
    p=argparse.ArgumentParser(description=
        "Existing v211 source compiler; new game-build no historical E/UI proofs")
    p.add_argument("--fresh-v191",type=Path,required=True)
    p.add_argument("--fresh-source-dir",type=Path,required=True)
    p.add_argument("--fresh-manifest",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        season=json.loads(a.fresh_v191.read_text("utf8"))
        manifest=json.loads(a.fresh_manifest.read_text("utf8"))
        result=compile_fresh_season(season,a.fresh_source_dir,manifest)
    except (OSError,ValueError,KeyError,TypeError) as e:
        print("V211_FRESH_SEASON_SOURCE_CLASSIFICATION_BLOCKED",
              type(e).__name__,str(e),flush=True)
        return 3
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,ensure_ascii=False,
                        sort_keys=True,indent=2)+"\n",encoding="utf8")
    print("V211_FRESH_SOURCE_CLASSIFIED_NOT_ADMITTED",
          result["counts"]["total"],"NATIVE_0","OLD_E_0",
          "NO_USER_UI",flush=True)
    return 0


def main(argv=None):
    import sys
    args=sys.argv[1:] if argv is None else argv
    if '--fresh-v191' in args:
        return fresh_main(args)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates",type=Path,required=True)
    p.add_argument("--source-dir",type=Path,required=True)
    p.add_argument("--proof-8025",type=Path,required=True)
    p.add_argument("--proof-7967",type=Path,required=True)
    p.add_argument("--runtime-manifest",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        out=compile_catalog(json.loads(a.candidates.read_text("utf8")),
                            a.source_dir,a.proof_8025,a.proof_7967)
        runtime=json.loads(a.runtime_manifest.read_text("utf8"))
        verify_runtime_manifest(out,runtime)
    except (OSError,ValueError,KeyError) as e:
        print("V211_SOURCE_CLASSIFICATION_BLOCKED",str(e))
        return 3
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True,
                                ensure_ascii=False)+"\n",encoding="utf8")
    print("V211_ENCHANT_SOURCE_CLASSIFICATION_PASS",
          json.dumps(out["counts"],sort_keys=True),
          "NATIVE_0","NO_UI_PROMOTION",flush=True)
    return 0
if __name__=="__main__":raise SystemExit(main())
