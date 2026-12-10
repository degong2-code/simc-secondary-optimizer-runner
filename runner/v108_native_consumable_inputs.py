#!/usr/bin/env python3
"""v108: bounded SimC-native consumable and primary-only diamond overrides.

Not a consumable optimizer or stat-effect simulator. Supported flask stays
source-pinned because declared F=165 has not been Native remeasured for an
alternative flask. Omnium Folio is NOT augmentation (augment rune): do not
invent a SimC option for its five chosen runes.
"""
from __future__ import annotations
import copy, hashlib, re
import v061_scenario_contract as scenario

SCHEMA="v108_source_native_consumable_overrides_v1"
ASSIGNMENTS=("flask","food","potion","augmentation")
# Exact spellings witnessed in pinned six MID2 SimC source fixtures.
SUPPORTED={
 "food":frozenset(("harandar_celebration","silvermoon_parade",
                    "royal_roast","blooming_feast","disabled")),
 "potion":frozenset(("potion_of_recklessness_2","lights_potential_2",
                      "liquid_luster_2","disabled")),
 "augmentation":frozenset(("void_touched","void_touched_augment_rune","disabled"))}
# Both are PRIMARY or effect-only Midnight diamonds; they contribute
# zero secondary rating, so they do not alter legacy fixed J=138.
DIAMONDS=frozenset((240983,240967))
# Whole loadouts from source-pinned MID2 fixtures, including v131 Outlaw. Mixing rune choices between
# independently sourced rows is NOT enabled until checked on real SimC.
OMNIUM_PRESETS=frozenset((
 "136822:1/136816:1/136817:1/136818:1/136814:1",
 "136822:1/136819:1/136817:1/136815:1/136814:1",
 "136822:1/136819:1/136817:1/136821:1/136814:1",
 "136822:1/136823:1/136817:1/136818:1/136814:1",
 "136822:1/136816:1/136817:1/136821:1/136814:1",
 "136822:1/136816:1/136817:1/136815:1/136814:1",
 "136822:1/136823:1/136817:1/136820:1/136814:1",
 # The following are copied verbatim from exact v132 official MID2 sources,
 # each with actual original-source SimC Native smoke PASS (user home PC).
 "136822:1/136819:1/136817:1/136818:1/136814:1",
 "136822:1/136817:1/136821:1/136814:1",
 "136822:1/136816:1/136817:1/136820:1/136814:1",
 "136822:1/136823:1/136817:1/136821:1/136814:1",
 "136814:1/136821:1/136817:1/136823:1/136822:1",
 "rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload",
 "rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_masterful_cunning/rune_of_overload",
 "rune_of_unleashed_fire/rune_of_selfmending/rune_of_lingering/rune_of_critical_power/rune_of_overload"))
# User-facing row-four stat choice only. The other source rune rows are
# unchanged; the exact trait name is delegated to SimC, not reimplemented.
# 136820:1 is source-observed in the pinned MID2 profile. The descriptive
# rune_of_versatile_warrior spelling was REJECTED by actual SimC v182 exit80;
# use the already native-recognized ID for the Versatility choice.
# New whole combinations still require actual Native acceptance.
OMNIUM_ROW4_BY_STAT={
    "row4_crit":"rune_of_critical_power",
    "row4_haste":"rune_of_burning_haste",
    "row4_mastery":"rune_of_masterful_cunning",
    "row4_vers":"136820:1",
}
OMNIUM_ROW4_SOURCE_IDS=frozenset(("136818:1","136815:1","136821:1","136820:1"))
OMNIUM_ROW4_SOURCE_NAMES=frozenset((
    "rune_of_critical_power","rune_of_burning_haste",
    "rune_of_masterful_cunning","rune_of_versatile_warrior",
    "rune_of_the_versatile_warrior",
))
def change_row_four(base,choice):
    """Replace only the source row-four rune. Other row choices are preserved."""
    need(choice in OMNIUM_ROW4_BY_STAT,"OMNIUM_ROW4_CHOICE_INVALID")
    parts=base.split("/")
    indices=[i for i,v in enumerate(parts)
             if v in OMNIUM_ROW4_SOURCE_IDS|OMNIUM_ROW4_SOURCE_NAMES]
    need(len(indices)==1,"OMNIUM_SOURCE_ROW4_AMBIGUOUS")
    parts[indices[0]]=OMNIUM_ROW4_BY_STAT[choice]
    return "/".join(parts)

CHOICE_FIELDS=frozenset(("flask","food","potion","augmentation",
                         "diamond_id","omnium_talents"))

class ConsumableBlocked(ValueError):pass
def need(ok,why):
    if not ok:raise ConsumableBlocked("V108_"+why)

def source_tokens(profile):
    out={}
    for line in profile.splitlines():
        key,sep,value=line.partition("=")
        if sep and key in ASSIGNMENTS:
            need(key not in out,"DUPLICATE_CONSUMABLE_SOURCE:"+key)
            need(bool(re.fullmatch(r"[a-z0-9_]{1,90}",value)),
                 "SOURCE_CONSUMABLE_TOKEN_INVALID:"+key)
            out[key]=value
    need(set(out)==set(ASSIGNMENTS),"SOURCE_FOUR_CONSUMABLES_REQUIRED")
    return out

def default_choice(profile,head):
    tokens=source_tokens(profile)
    gem=head.get("options",{}).get("gem_id")
    need(gem is None or gem.isdigit() and int(gem) in DIAMONDS,
         "SOURCE_PRIMARY_ONLY_DIAMOND_NOT_READY")
    folio=[line.partition("=")[2] for line in profile.splitlines()
           if line.startswith("omnium_talents=")]
    need(len(folio)==1 and folio[0] in OMNIUM_PRESETS,
         "SOURCE_OMNIUM_LOADOUT_NOT_PINNED")
    return {**tokens,"diamond_id":int(gem) if gem else 0,
            "omnium_talents":folio[0]}

def validate_choice(raw,base):
    need(type(raw) is dict and set(raw)==CHOICE_FIELDS,"CHOICE_FIELDS")
    need(type(base) is dict and set(base)==CHOICE_FIELDS,"DEFAULT_CHOICES_FIELDS")
    result={}
    need(raw["flask"] in ("source_default",base["flask"]),
         "ALTERNATE_FLASK_F_VECTOR_NOT_NATIVE_VERIFIED")
    result["flask"]=base["flask"]
    for key in ("food","potion","augmentation"):
        v=raw[key]
        if v=="source_default":v=base[key]
        need(type(v) is str and v in SUPPORTED[key],
             "UNVERIFIED_SIMC_TOKEN:"+key)
        result[key]=v
    diamond=base["diamond_id"] if raw["diamond_id"]==0 else raw["diamond_id"]
    need(type(diamond) is int and diamond in (DIAMONDS|{0}),
         "DIAMOND_SECONDARY_BUDGET_NOT_VERIFIED")
    result["diamond_id"]=diamond
    folio=raw["omnium_talents"]
    if folio=="source_default":
        folio=base["omnium_talents"]
    elif type(folio) is str and folio in OMNIUM_ROW4_BY_STAT:
        # User changes ONLY row four; all other source tokens are immutable.
        folio=change_row_four(base["omnium_talents"],folio)
    else:
        need(type(folio) is str and folio in OMNIUM_PRESETS,
             "OMNIUM_LOADOUT_NOT_SOURCE_OBSERVED")
    result["omnium_talents"]=folio
    return result

def apply(profile,cfg,rows,chosen=None):
    """Profile/cfg are already assembled from exact user gear rows.

    Receives user selections BEFORE oil.configure() rehashes the final SimC
    profile. Existing v098/v061 remain owners of budget B,J,F/O/L, Native.
    """
    initial=default_choice(profile,rows["head"])
    raw=initial if chosen is None else validate_choice(chosen,initial)
    need(cfg["consumables"]["gem_budget_J"]==138 and
         cfg["consumables"]["flask_budget_F"]==165,
         "SOURCE_J_F_UNEXPECTED")
    need(cfg["consumables"]["flask"]==initial["flask"],
         "SOURCE_FLASK_SCENARIO_MISMATCH")
    seen=set();out=[]
    for line in profile.splitlines():
        key,sep,_=line.partition("=")
        if sep and key in ASSIGNMENTS+("omnium_talents",):
            need(key not in seen,"DUPLICATE_PROFILE_CONSUMABLE:"+key)
            seen.add(key)
            out.append(key+"="+raw[key])
        else:
            out.append(line)
    need(seen==set(ASSIGNMENTS)|{"omnium_talents"},
         "INCOMPLETE_CONSUMABLE_OR_OMNIUM_ASSIGNMENTS")
    updated=copy.deepcopy(cfg)
    for key in ("flask","food","potion"):
        updated["consumables"][key]=raw[key]
    # v061 consumable schema has no separate augmentation: the SimC line
    # and final profile_sha256 are the exact Native ownership boundary.
    head=rows["head"]
    need((str(head["options"].get("gem_id","0"))==
          str(initial["diamond_id"])),"DIAMOND_SOURCE_ROW_CHANGED")
    if raw["diamond_id"]:
        head["options"]["gem_id"]=str(raw["diamond_id"])
    else:
        head["options"].pop("gem_id",None)
    updated["consumables"]["special_gem_id"]=raw["diamond_id"] or None
    new_profile="\n".join(out).rstrip()+"\n"
    updated["source"]["profile_sha256"]=hashlib.sha256(
        new_profile.encode("utf8")).hexdigest()
    # The equipment override happens after profile's original gear rows
    # were generated: caller must recompose equipment lines using head.
    scenario.normalize(updated)
    return {"profile":new_profile,"scenario":updated,
            "selected":raw,"changed":raw!=initial,
            "gem_secondary_J_unchanged":True,
            "flask_F_unchanged":True,
            "omnium_folio_not_augmentation":True,
            "omnium_whole_source_preset_only":True}


def season_static_consumables_source_only(profile,cfg,*,gem_budget_J,
                                          flask_budget_F,flask_item_id,
                                          flask_simc_token):
    """Season-agnostic exact SimC flask and J/F serializer, not admission.

    The original v216 source stage must independently establish physical
    ItemID, quality, socket and Native rating; this helper only composes the
    already selected values without injecting old-season J=138/F=165.
    Legacy v108.apply remains byte-identical in the existing product path.
    """
    need(type(profile) is str and type(cfg) is dict
         and type(gem_budget_J) is int and 0<=gem_budget_J<=100000
         and type(flask_budget_F) is int and 0<flask_budget_F<=100000
         and type(flask_item_id) is int and flask_item_id>0
         and type(flask_simc_token) is str and
         re.fullmatch(r"[a-z0-9_]{1,90}",flask_simc_token) is not None,
         "SEASON_J_F_EXACT_SOURCE_INPUTS_REQUIRED")
    original=scenario.normalize(cfg)
    if original["scenario"]["source"]["kind"]=="user_supplied":
        need(hashlib.sha256(profile.encode("utf8")).hexdigest()==
             original["scenario"]["source"]["profile_sha256"],
             "SEASON_FLASK_SOURCE_PROFILE_SHA_MISMATCH")
    lines=profile.splitlines()
    need(sum(line.startswith("flask=") for line in lines)==1,
         "SEASON_FLASK_EXACT_ONE_SIMC_ASSIGNMENT")
    updated_profile="\n".join(
        ("flask="+flask_simc_token if line.startswith("flask=") else line)
        for line in lines).rstrip()+"\n"
    updated=copy.deepcopy(cfg)
    updated["consumables"]["gem_budget_J"]=gem_budget_J
    updated["consumables"]["flask_budget_F"]=flask_budget_F
    updated["consumables"]["flask"]=flask_simc_token
    if updated["source"]["kind"]=="user_supplied":
        updated["source"]["profile_sha256"]=hashlib.sha256(
            updated_profile.encode("utf8")).hexdigest()
    normalized=scenario.normalize(updated)
    need(normalized["budget"]["J"]==gem_budget_J
         and normalized["budget"]["F"]==flask_budget_F
         and normalized["scenario"]["equipment"]==
             original["scenario"]["equipment"]
         and normalized["scenario"]["character"]==
             original["scenario"]["character"]
         and normalized["scenario"]["target"]==
             original["scenario"]["target"],
         "SEASON_J_F_SERIALIZER_CHANGED_GEAR_OR_TARGET")
    return {"schema":"v108_season_static_consumables_source_only_v1",
            "status":"SEASON_J_F_PROFILE_SERIALIZED_NOT_ADMITTED",
            "profile":updated_profile,"scenario":updated,
            "physical_flask_item_id_unadmitted":flask_item_id,
            "flask_simc_token":flask_simc_token,
            "gem_budget_J_unadmitted":gem_budget_J,
            "flask_budget_F_unadmitted":flask_budget_F,
            "source_only":True,"environment_ready":False,
            "new_native_calls":0,"network_calls":0}


def set_head_gem(profile,head):
    """Apply only gem_id to the already assembled physical head item.

    The earlier equipment producer owns its name, ID, level, source and
    all other options. Preserve those bytes; do not re-select a naming
    mode or let a diamond update become a physical equipment replacement.
    Canonical generated profiles keep the historical sorted option order.
    """
    import v055_simc_item_selection as items
    import v046_static_item_cache as cache
    lines=profile.splitlines(keepends=True)
    slots=[i for i,line in enumerate(lines) if line.startswith("head=")]
    need(len(slots)==1,"SINGLE_HEAD_REQUIRED")
    i=slots[0]
    line=lines[i]
    body=line.rstrip("\r\n")
    ending=line[len(body):]
    _,existing=cache.parse_encoded(body.partition("=")[2])
    target=items.checked_options(head["options"])
    need(int(existing["id"])==items.checked_id(head["item_id"]) and
         int(existing["ilevel"])==items.checked_level(head["ilevel"]),
         "HEAD_GEM_PHYSICAL_ITEM_DRIFT")
    # No unrelated option may be lost or changed at this late boundary.
    reserved={"id","ilevel","source","gem_id"}
    need({k:v for k,v in existing.items() if k not in reserved}==
         {k:v for k,v in target.items() if k!="gem_id"},
         "HEAD_GEM_NON_GEM_OPTION_DRIFT")
    gem=target.get("gem_id")
    if existing.get("gem_id")==gem:
        return profile
    tokens=body.split(",")
    if "gem_id" in existing:
        pos=next(j for j,token in enumerate(tokens[1:],1)
                 if token.startswith("gem_id="))
        if gem is None:
            del tokens[pos]
        else:
            tokens[pos]="gem_id="+gem
    else:
        # Generated v055 lines use id/ilevel/source, then sorted options.
        # Insertion preserves that layout without sorting unrelated tokens.
        pos=next((j for j,token in enumerate(tokens[1:],1)
                  if token.partition("=")[0] not in reserved and
                     token.partition("=")[0]>"gem_id"),len(tokens))
        tokens.insert(pos,"gem_id="+gem)
    lines[i]=",".join(tokens)+ending
    return "".join(lines)
