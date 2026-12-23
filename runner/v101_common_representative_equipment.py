#!/usr/bin/env python3
"""Shared source-backed representative-equipment assembly.

v127 owns declarative specialization source, tier, weapon, F and fifth-item
metadata. The v082/v083/v084/v086/v104 producers remain immutable source/APL
adapters while all downstream gear, CHMV and Native execution logic is shared.
No seasonal equipment DB, proc engine, or general 27-spec readiness claim.
"""
from __future__ import annotations
import copy,pathlib

import v055_simc_item_selection as items
import v102_ordinary_armor_seed_pool as ordinary_pool
import v103_source_observed_weapon_types as weapon_types
import v082_fury_plate_dual_twohand_native as fury
import v083_paladin_single_2h_native as paladin
import v084_frost_cloth_1h_frill_native as frost
import v086_hunter_fixed_mail_representative as hunter
import v104_shared_pinned_rogue_shaman_composer as first_use
import v127_dps_source_metadata as metadata
import v134_shared_mid2_profile_adapter as generic
import v133_mid2_target_representative_preview as target_preview
import v132_dps_source_batch_smoke as mid2_pins

ARMOR_CLASSES={
    "cloth":frozenset(("mage","priest","warlock")),
    "leather":frozenset(("demonhunter","druid","monk","rogue")),
    "mail":frozenset(("evoker","hunter","shaman")),
    "plate":frozenset(("deathknight","paladin","warrior"))}
CLASS_ARMOR={cl:armor for armor,classes in ARMOR_CLASSES.items() for cl in classes}
TIER_FIVE=("head","shoulders","chest","hands","legs")
# Current-season code-only tier placement changes must rekey new v106 sessions.
CURRENT_SEASON_TIER_LAYOUT_POLICY="v187_selected_4_of_5_and_catalyst_overflow_v1"
# v127 source-backed metadata supplies per-spec tier, F, fixture, weapon and
# fifth ordinary selection. Legacy producers remain exact APL adapters.
CLASS_TIER_ITEMS={entry.character_class:entry.tier_ids()
                  for entry in metadata.SOURCE_BACKED}
# The 17 MID2 pinned sources reuse the same v134 adapter. Feral entered
# beta after v133 physical Native acceptance and subsequently completed
# its own target334 adaptive 6/6 Native/selected-pair 95% user receipt.
# Keep v136's separate historical accepted sixteen source receipts frozen.
GENERIC_PENDING=frozenset(
    tuple(k.split("/")) for k in mid2_pins.NEW)
for _key in GENERIC_PENDING:
    _cls=_key[0]
    _tier=dict(zip(TIER_FIVE,target_preview.FIVE_TIER[_cls]))
    if _cls not in CLASS_TIER_ITEMS:
        CLASS_TIER_ITEMS[_cls]=_tier
    else:
        assert CLASS_TIER_ITEMS[_cls]==_tier, "MID2_CLASS_TIER_DATA_DRIFT"
WEAPON_FORMS={
    "dual_two_hand":("main_hand","off_hand"),
    "dual_one_hand":("main_hand","off_hand"),
    "one_hand_shield":("main_hand","off_hand"),
    "one_hand_frill":("main_hand","off_hand"),
    "single_one_hand":("main_hand",),
    "single_two_hand":("main_hand",),
    "ranged":("main_hand",)}

PRODUCERS={
    "v082_fury":fury.source_profile,
    "v083_retribution":paladin.source_profile,
    "v084_frost":frost.source_profile,
    "v086_fixed_mail":hunter.source_profile}

def resolved_producer(entry):
    if entry.producer_id=="v104_shared":
        return first_use.producer(entry.key)
    if entry.producer_id not in PRODUCERS:
        raise metadata.SourceMetadataBlocked(
            "UNRESOLVED_SOURCE_PRODUCER:"+entry.producer_id)
    return PRODUCERS[entry.producer_id]

class _LazySourceRegistry(dict):
    """Keep all 24 legacy keys visible without reading 17 source fixtures.

    A legacy value is resolved and source-validated only on first access.
    The existing source producer performs its original checks on execution.
    This registry is NOT part of the source-independent season compiler.
    """
    def __getitem__(self,key):
        value=dict.__getitem__(self,key)
        if value is None:
            _resolve_generic_source(key)
            value=dict.__getitem__(self,key)
        return value

    def get(self,key,default=None):
        return self[key] if key in self else default

    def _resolve_all(self):
        for key in self:
            self[key]

    def items(self):
        self._resolve_all()
        return dict.items(self)

    def values(self):
        self._resolve_all()
        return dict.values(self)

    def copy(self):
        self._resolve_all()
        return dict.copy(self)


ARCHETYPES=_LazySourceRegistry({
    entry.key:(entry.source_fixture,resolved_producer(entry),
               entry.weapon_form,entry.flask_vector())
    for entry in metadata.SOURCE_BACKED})
FIXTURES=pathlib.Path(__file__).resolve().parents[1]/"integration_probes/fixtures"
FIFTH_TIER=_LazySourceRegistry({
    entry.key:entry.fifth_replacement()
    for entry in metadata.SOURCE_BACKED})

def validate_source_registry():
    """Fail closed on changes to six prior source-pinned contracts."""
    metadata.validate()
    for entry in metadata.SOURCE_BACKED:
        key=entry.key
        if CLASS_ARMOR.get(key[0])!=entry.armor_family:
            raise metadata.SourceMetadataBlocked(
                "REGISTERED_ARMOR_FAMILY_DRIFT:"+"/".join(key))
        if entry.producer_id=="v104_shared":
            source=first_use.PROFILES[key]
            if not (entry.source_fixture==source["filename"] and
                    entry.source_git_blob==source["source_sha"] and
                    entry.tier_ids()==first_use.TIERS[key[0]] and
                    entry.fifth_ordinary==source["fifth"] and
                    entry.flask_vector()==first_use.F_DECLARED):
                raise metadata.SourceMetadataBlocked(
                    "V104_LEGACY_PRODUCER_METADATA_DRIFT:"+"/".join(key))
        else:
            old_F={
                "v082_fury":fury.DECLARED_F,
                "v083_retribution":paladin.DECLARED_F,
                "v084_frost":frost.F_DECLARED,
                "v086_fixed_mail":{"crit_rating":0,"haste_rating":165,
                                  "mastery_rating":0,"versatility_rating":0}
            }[entry.producer_id]
            if entry.flask_vector()!=old_F:
                raise metadata.SourceMetadataBlocked(
                    "REGISTERED_SOURCE_FLASK_F_DRIFT:"+"/".join(key))
    return True

def ordinary_armor_seed(family,slot,ilevel):
    """Explicitly source-backed ordinary candidate for a future class build.

    The returned row is NOT automatically injected into the six already
    source-validated archetypes; missing ordinary family slots fail closed.
    """
    ordinary_pool.verify_pool()
    return ordinary_pool.row(family,slot,ilevel)

def available_ordinary_seed_slots(family):
    """Coverage is partial; no promise of an entire season armor set."""
    if family not in ordinary_pool.FAMILY_ROWS:return ()
    return tuple(sorted(ordinary_pool.FAMILY_ROWS[family]))

# P1-WEB-3: representative 23-rating gem examples, with source-observed
# colors. This is NOT a second gem/stat effect engine; SimC owns color effects.
from v135_source_gem_colors import SOURCE_GEM_COLOR, FOUR_COLOR_GEMS
# Publish all 24 supported legacy keys without opening complete official
# SimC fixture files at import.  For old 17-source execution (or legacy
# defaults), resolve the same v134 metadata and validate the same source
# bytes only when that particular spec is accessed.  New v139/v144 pure
# profile construction can therefore start independently of those fixtures.
for _key in GENERIC_PENDING:
    dict.__setitem__(ARCHETYPES,_key,None)
    dict.__setitem__(FIFTH_TIER,_key,None)

def _resolve_generic_source(key):
    if key not in GENERIC_PENDING:
        raise KeyError(key)
    info=generic.source_metadata("/".join(key))
    slot,ordinary=info["fifth"]
    need_tier=CLASS_TIER_ITEMS[key[0]]
    assert info["tier"]==need_tier and info["tier"][slot]>0, (
        "MID2_CLASS_TIER_DATA_DRIFT")
    dict.__setitem__(ARCHETYPES,key,
                     (info["fixture"],generic.producer(key),
                      info["form"],info["F"]))
    dict.__setitem__(FIFTH_TIER,key,
                     (slot,info["tier"][slot],ordinary))
# v104 pins these two original source wrist slots as socketed, but its
# ordinary wrist replacements discard the source options. For 240967 ONLY,
# recover that one source-observed gem position before four-color adjustment.
# This is not proof the replacement item accepts a socket in Native SimC.
SOURCE_SOCKETED_WRIST_REPLACEMENTS={
    268240:240900,   # Subtlety: original wrist 271506 carried 240900
    273775:240906}  # Elemental: original wrist 244584 carried 240906

def ensure_representative_gem_colors(rows,diamond_id,need,*,
                                    ordinary_count=6,diamond_slot="head",
                                    allow_partial=False):
    """Reuse the source-observed 240967 four-color selection for N gems.

    The default 6/head path is byte-compatible with pinned v101 plans.
    Opt-in layouts select an actual diamond slot and count; this adjusts
    physical gem IDs, not CHMV ratings or game socket eligibility.
    """
    if diamond_id!=240967:
        return False
    need(type(ordinary_count) is int and ordinary_count>=0 and
         type(diamond_slot) is str and diamond_slot in rows and
         type(allow_partial) is bool,
         "REPRESENTATIVE_GEM_LAYOUT_ARGUMENTS_INVALID")
    slots=[]
    for slot in sorted(rows):
        if slot.startswith("trinket"):
            continue
        gem_ids=rows[slot]["options"].get("gem_id")
        if gem_ids is None:
            continue
        tokens=gem_ids.split("/")
        for idx,token in enumerate(tokens):
            if slot==diamond_slot and idx==0:
                # The v098 user diamond swap happens after this function.
                continue
            need(token.isdigit() and int(token) not in (240967,240983),
                 "REPRESENTATIVE_ORDINARY_GEM_INVALID")
            slots.append((slot,idx,int(token)))
    if ordinary_count==6 and diamond_slot=="head" and len(slots)==5:
        wrist=rows.get("wrists")
        prior=(SOURCE_SOCKETED_WRIST_REPLACEMENTS.get(wrist["item_id"])
               if wrist else None)
        # Fail closed on arbitrary five-gem layouts; only the two source-
        # pinned v104 substitutions are allowed to regain the one wrist gem.
        if (prior is not None and
            "gem_id" not in wrist["options"] and
            all(gem_id==prior for _,_,gem_id in slots)):
            wrist["options"]["gem_id"]=str(prior)
            slots.append(("wrists",0,prior))
    need(len(slots)==ordinary_count,
         "REPRESENTATIVE_SIX_ORDINARY_GEMS_REQUIRED" if
         ordinary_count==6 else "REPRESENTATIVE_ORDINARY_GEM_COUNT_MISMATCH")
    if len(slots)<4 and allow_partial:
        # SimC may calculate a partial 240967 color effect. Never claim four.
        return False
    present=set()
    replaceable=[]
    for slot,idx,gem_id in slots:
        color=SOURCE_GEM_COLOR.get(gem_id)
        if color is None or color in present:
            replaceable.append((slot,idx))
        else:
            present.add(color)
    missing=[color for color in FOUR_COLOR_GEMS if color not in present]
    need(len(replaceable)>=len(missing),"REPRESENTATIVE_GEM_COLORS_NOT_FEASIBLE")
    # For the 240967 physical color-set contract, source gems with no
    # validated color mapping cannot be counted as one of the four colors.
    # Replace only those unknown-color IDs with previously source-seen gems;
    # keep original IDs otherwise. The existing seven 240967 plans contain
    # no such unknown IDs, so their sealed bytes remain unchanged.
    unknown={(slot,idx) for slot,idx,gem_id in slots
             if SOURCE_GEM_COLOR.get(gem_id) is None}
    replacement={(slot,idx):FOUR_COLOR_GEMS[color]
                 for (slot,idx),color in zip(replaceable,missing)}
    for slot,idx in unknown:
        replacement.setdefault((slot,idx),FOUR_COLOR_GEMS["garnet"])
    if not replacement:
        return False
    slot_tokens={slot:rows[slot]["options"]["gem_id"].split("/")
                 for slot,_,_ in slots}
    for (slot,idx),gem_id in replacement.items():
        slot_tokens[slot][idx]=str(gem_id)
    for slot,tokens in slot_tokens.items():
        rows[slot]["options"]["gem_id"]="/".join(tokens)
    return True

# Opt-in only. A 35-iteration physical Native smoke accepted this precise
# season-2 Havoc feet replacement; target CHMV/native gear_* is NOT certified.
# Never rewrite the 24 existing default profiles or historical DPS identities.
ORDINARY_VARIANTS={
    "mid2_havoc_leather_feet_v1":{
        "key":("demonhunter","havoc"),"family":"leather","slot":"feet",
        "source_item_id":159327,"item_id":268261,
        "options":{"enchant_id":"7963"}}
}

def source_backed_gear(key,folder,ilevel,need,*,ordinary_variant=None):
    """Factory APL is source-owned; gear assembly is shared; variant opt-in."""
    need(key in ARCHETYPES,"REPRESENTATIVE_ARCHETYPE_NOT_READY")
    if ordinary_variant is not None:
        need(type(ordinary_variant) is str
             and ordinary_variant in ORDINARY_VARIANTS,
             "ORDINARY_VARIANT_NOT_PINNED")
        spec=ORDINARY_VARIANTS[ordinary_variant]
        need(key==spec["key"] and ilevel==334,
             "ORDINARY_VARIANT_SPEC_OR_TARGET_LEVEL_NOT_VERIFIED")
    validate_source_registry()
    filename,producer,form,F=ARCHETYPES[key]
    need(form in WEAPON_FORMS,"WEAPON_FORM_NOT_MAPPED")
    template=(FIXTURES/filename).read_text(encoding="utf8")
    base,cfg,fillers,_=producer(template,folder)
    need((cfg["character"]["class"],cfg["character"]["spec"])==key,
         "SOURCE_CHARACTER_DRIFT")
    need(key[0] in CLASS_ARMOR and key[0] in CLASS_TIER_ITEMS,
         "CLASS_ARMOR_OR_TIER_SOURCE_NOT_READY")
    # The minimum four-armor-family seed catalog has independent, pinned
    # source ID/slot provenance. It does not replace this builder's already
    # checked equipment or claim complete target-ilvl Native stat records.
    ordinary_pool.verify_pool()
    rows={r["slot"]:copy.deepcopy(r) for group in
          (cfg["equipment"]["tier"],cfg["equipment"]["crafted"],
           cfg["equipment"]["trinkets"],fillers) for r in group}
    groups={r["slot"]:group for group in ("tier","crafted","trinkets")
            for r in cfg["equipment"][group]}
    need(len(rows) in (15,16),"TEMPLATE_EXPECTED_FIFTEEN_OR_SIXTEEN_SLOTS")
    need(set(rows)&{"main_hand","off_hand"}==set(WEAPON_FORMS[form]),
         "SOURCE_WEAPON_TOPOLOGY_DRIFT")
    # Source-observed EXACT weapon subtypes and IDs, no imagined
    # alternate class/spec skill permissions or changed weapon DPS.
    if key in GENERIC_PENDING:
        # All new weapon item IDs were accepted by original-source SimC
        # smoke; preserve exactly those hand IDs on representative profiles.
        _source=mid2_pins.validate_source("/".join(key))["source"]
        _ids,_=generic.draft.fields.equipment(_source,items.SLOTS,need=need,
            duplicate_prefix="MID2_SOURCE_DUPLICATE_WEAPON_OR_GEAR:",
            missing_id_prefix="MID2_SOURCE_MISSING_ID:")
        need(all(rows[hand]["item_id"]==_ids[hand]
                 for hand in WEAPON_FORMS[form]),
             "MID2_SOURCE_WEAPON_ITEM_DRIFT")
    else:
        weapon_types.validate_existing(key,rows,form)
    expected_tier=CLASS_TIER_ITEMS[key[0]]
    need(len(cfg["equipment"]["tier"])==4
         and all(slot in TIER_FIVE and row["item_id"]==expected_tier[slot]
                 for slot,row in
                 ((r["slot"],r) for r in cfg["equipment"]["tier"])),
         "SOURCE_CLASS_TIER_ID_DRIFT")
    fifth,known_tier,ordinary=FIFTH_TIER[key]
    need(known_tier==expected_tier[fifth] and groups.get(fifth) is None
         and rows[fifth]["item_id"]==ordinary,
         "SOURCE_FIFTH_CLASS_TIER_OR_ORDINARY_ID_DRIFT")
    for row in rows.values():
        row["ilevel"]=ilevel
    if ordinary_variant is not None:
        spec=ORDINARY_VARIANTS[ordinary_variant]
        slot=spec["slot"]
        need(groups.get(slot) is None
             and rows[slot]["item_id"]==spec["source_item_id"]
             and rows[slot]["options"]==spec["options"],
             "ORDINARY_VARIANT_SOURCE_SLOT_OR_OPTIONS_CHANGED")
        candidate=ordinary_pool.row(spec["family"],slot,ilevel)
        need(candidate["item_id"]==spec["item_id"]
             and candidate["options"]=={}
             and ordinary_pool.provenance(spec["family"],slot)["source_kind"]=="ordinary",
             "ORDINARY_VARIANT_PROVENANCE_CHANGED")
        # Keep exactly the separately source-observed original enchant.
        # No sockets, proc reimplementation, primary/rating guess or gear_DB.
        rows[slot]={**candidate,"options":dict(spec["options"])}
    return base,cfg,rows,groups,form,F

def reconcile_four_tier(key,rows,groups,taken,ilevel,need,*,fifth_override=None):
    """Restore an exact source-backed fifth tier when one of four is displaced."""
    fifth_data=FIFTH_TIER.get(key) if fifth_override is None else fifth_override
    need(fifth_data is not None,"FIFTH_CLASS_TIER_ID_UNAVAILABLE")
    count=sum(groups.get(k)=="tier" for k in TIER_FIVE)
    need(count<=4,"FIVE_TIER_LAYOUT_OUTSIDE_FOUR_ROW_CONTRACT")
    added=[]
    if count<4:
        slot,tier_id,ordinary_id=fifth_data
        need(slot not in taken and groups.get(slot) is None
             and rows[slot]["item_id"]==ordinary_id,
             "FOUR_TIER_UNAVAILABLE_SELECTED_FIFTH_OR_UNKNOWN_SOURCE")
        options={k:v for k,v in rows[slot]["options"].items()
                 if k in ("gem_id","enchant","enchant_id")}
        rows[slot]={"slot":slot,"item_id":tier_id,"ilevel":ilevel,
                    "options":options}
        groups[slot]="tier"
        added.append(slot)
    need(sum(groups.get(k)=="tier" for k in TIER_FIVE)==4,
         "FOUR_TIER_NOT_SATISFIED")
    return added

def _selected_current_season_sources(key,tier_map,need,*,
                                     season_source_gear=None,
                                     season_source_tier=None):
    """Return matched sources; v098 alone authenticates their original SHA.

    A supplied fresh-season document must NEVER silently fall back to the
    packaged v167/v168 snapshot. This helper does not certify item effects,
    tier set procs, season loot ownership or numeric G/L budgets.
    """
    import v167_product_season_gear_adapter as product_gear
    import v169_source_first_representative_stage as source_stage
    need((season_source_gear is None)==(season_source_tier is None),
         "CURRENT_SEASON_SELECTED_SOURCE_PAIR_REQUIRED")
    if season_source_gear is None:
        return product_gear.read(),source_stage.load_tier()
    db=product_gear.validate(season_source_gear)
    tier=season_source_tier
    cls=key[0]
    need(type(tier) is dict and
         db.get("season_build")==tier.get("retail_build") and
         type(tier.get("classes")) is dict and
         type(tier["classes"].get(cls)) is dict and
         tier["classes"][cls].get("pieces")==tier_map and
         type(tier["classes"][cls].get("allowed_class_mask")) is int and
         tier["classes"][cls]["allowed_class_mask"]>0,
         "CURRENT_SEASON_SELECTED_SOURCE_BUILD_OR_TIER_DRIFT")
    return db,tier


def reconcile_current_season_five_tier(key,rows,groups,taken,ilevel,
                                       need,*,tier_map,
                                       season_source_gear=None,
                                       season_source_tier=None,
                                       _resolved_sources=None,
                                       selected_refresh_rows=None,
                                       catalyst_observation_loader=None):
    """Deterministic 4-of-5 layout after user items, not gear-combo search.

    Preserve selected effects and options. Fill unoccupied native tier
    slots first; only a still-short layout may use exact source-supported
    special-to-tier inheritance. Never invent an item or bonus ID.
    """
    import v143_specialization_contracts as contracts
    import v167_product_season_gear_adapter as product_gear
    import v169_source_first_representative_stage as source_stage
    need(set(tier_map)==set(TIER_FIVE),
         "CURRENT_SEASON_FIVE_CLASS_TIER_IDS_REQUIRED")
    need(all(slot in rows for slot in TIER_FIVE),
         "CURRENT_SEASON_FIVE_PHYSICAL_TIER_SLOTS_REQUIRED")
    restored=[]
    tier_count=sum(groups.get(slot)=="tier" for slot in TIER_FIVE)
    # First preserve every selected row and restore all available native
    # tier positions. A second occupied position may be resolved by an
    # exact observed catalyst variant, never by dropping the selected item.
    if tier_count<4:
        for slot in TIER_FIVE:
            if groups.get(slot) is None and slot not in taken:
                options={k:v for k,v in rows[slot]["options"].items()
                         if k in ("gem_id","enchant","enchant_id")}
                rows[slot]={"slot":slot,"item_id":tier_map[slot],
                            "ilevel":ilevel,"options":options}
                groups[slot]="tier"
                restored.append(slot)
                tier_count+=1
                if tier_count==4:break
        if tier_count<4 and season_source_gear is not None and _resolved_sources is not None:
            # These rows already passed the ordinary selected-item/source
            # validation (including class, primary, slot and exact options).
            # Do not scan/fetch any new source when an ordinary 4pc is possible.
            from v991_selected_catalyst_source import eligible_effect_bonus
            product,tier=_resolved_sources
            wanted={rows[slot]["item_id"] for slot in TIER_FIVE
                    if slot in taken and groups.get(slot)=="special"}
            indexed={r["item_id"]:r for r in product["items"] if r["item_id"] in wanted}
            indexed.update({r["item_id"]:r for r in (selected_refresh_rows or [])
                            if r["item_id"] in wanted})
            for slot in TIER_FIVE:
                if slot not in taken or groups.get(slot)!="special":continue
                old=rows[slot]
                args=dict(key=key,slot=slot,source=indexed.get(old["item_id"]),
                    physical=old,tier=tier,build=product["season_build"],armor_classes=CLASS_ARMOR)
                bonus=eligible_effect_bonus(**args,
                    observation_loader=catalyst_observation_loader)
                if bonus is None:continue
                # Keep exact selected ilevel, required effect and gem/enchant.
                # The existing v208/v432 exact static L/G owners see this
                # final physical variant; no duplicate special item or rating.
                rows[slot]={**old,"item_id":tier_map[slot],
                    "options":{**old["options"],"redirected_base_stats":str(old["item_id"])}}
                groups[slot]="tier"
                tier_count+=1
                if tier_count==4:break
        if tier_count<4:
            # Missing exact inheritance evidence is not proof that the
            # selected noncrafted item is impossible to convert in-game.
            remaining_specials=sum(slot in taken and groups.get(slot)=="special"
                                   for slot in TIER_FIVE)
            reason=("FOUR_TIER_CONVERSION_EVIDENCE_PENDING"
                    if tier_count+remaining_specials>=4 else
                    "FOUR_TIER_IMPOSSIBLE_USER_OCCUPIES_TOO_MANY_SLOTS")
            need(False,reason)
    # An eligible catalyst special in the original fifth (chest) is a tier
    # contributor, so exactly ONE other unselected native tier must become
    # an ordinary *same-season, same-armor, correct-primary* representative.
    if tier_count>4:
        spec=contracts.lookup(*key)
        need(spec is not None,"CURRENT_SEASON_SPEC_UNKNOWN")
        product,tier=(_resolved_sources if _resolved_sources is not None else
            _selected_current_season_sources(
                key,tier_map,need,season_source_gear=season_source_gear,
                season_source_tier=season_source_tier))
        mask=tier["classes"][key[0]]["allowed_class_mask"]
        used={r["item_id"] for r in rows.values()}
        # Keep historical overflow order and exclude selected occupied slots.
        for slot in (*source_stage.FIFTH_PLAIN_ORDER[1:],"chest"):
            if slot in taken or groups.get(slot)!="tier":continue
            candidates=source_stage.available_plain(product,slot=slot,
                family=spec["family"],class_mask=mask,used=used,
                primary=spec["primary"])
            if not candidates:continue
            options={k:v for k,v in rows[slot]["options"].items()
                     if k in ("gem_id","enchant","enchant_id")}
            rows[slot]={"slot":slot,"item_id":candidates[0],
                        "ilevel":ilevel,"options":options}
            del groups[slot]
            tier_count-=1
            if tier_count==4:break
        need(tier_count==4,
             "FOUR_TIER_UNAVAILABLE_ORDINARY_REPLACEMENT_FOR_FIFTH_CATALYST")
    need(sum(groups.get(slot)=="tier" for slot in TIER_FIVE)==4,
         "FOUR_TIER_CURRENT_SEASON_NOT_SATISFIED")
    need(all(rows[slot]["item_id"]==tier_map[slot]
             for slot in TIER_FIVE if groups.get(slot)=="tier"),
         "FOUR_TIER_CLASS_ITEM_ID_MISMATCH")
    return restored


def crafted_only_special_source(row):
    """Explicit source kind, not name or item ID inference."""
    if not isinstance(row,dict) or row.get("category")!="special_effect_gear_candidate":
        return False
    kinds=set(row.get("source_kinds") or ())
    kinds.update(r.get("source") for r in row.get("source_evidence",[]))
    return bool(kinds) and kinds<={"crafted_fixed_gear","selectable_stat_craft"}


def inherent_crafted_input(row):
    """Internal sealed source marker. Never accepted from browser options."""
    proof=row.get("inherent_crafted_input") if isinstance(row,dict) else None
    if (not crafted_only_special_source(row) or not isinstance(proof,dict) or
            set(proof) not in ({"basis","limit_category_id","equipment_quantity"},
                               {"basis","limit_category_id","equipment_quantity","required_bonus_id"}) or
            proof["basis"]!="SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL" or
            type(proof["limit_category_id"]) is not int or proof["limit_category_id"]<=0 or
            type(proof["equipment_quantity"]) is not int or not 1<=proof["equipment_quantity"]<=255):
        return None
    if "required_bonus_id" in proof:
        import re
        value=proof["required_bonus_id"]
        if type(value) is not str or re.fullmatch(r"[1-9][0-9]{0,9}",value) is None:
            return None
    return proof


def inherent_variable_crafted_input(row):
    """Separate sealed input on an unchanged selectable-stat craft role."""
    if not isinstance(row,dict) or row.get("category")!="selectable_stat_craft":
        return None
    kinds=set(row.get("source_kinds") or ())
    kinds.update(r.get("source") for r in row.get("source_evidence",[]))
    proof=row.get("inherent_crafted_input")
    if kinds!={"selectable_stat_craft"} or not isinstance(proof,dict) or \
            proof.get("basis")!="SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL":
        return None
    # Reuse fixed marker shape validation, not fixed physical ownership.
    fixed={**proof,"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL"}
    if inherent_crafted_input({**row,"category":"special_effect_gear_candidate",
                              "inherent_crafted_input":fixed}) is None:
        return None
    return proof


def validate_combined_inherent_embellishments(user,indexed,need,*,trinket_limits=None):
    """Validate source-owned inherent effects together with added tokens.

    Run before changing any physical rows. Inherent variable crafts are
    already counted in the crafted selection list, never counted twice.
    """
    count=len(user["embellishments"]);categories=set();cap=2
    for selected in user["special_items"]:
        options=selected["options"]
        origin=options.get("redirected_base_stats",selected["item_id"])
        row=indexed.get(int(origin)) if str(origin).isdigit() else None
        if not crafted_only_special_source(row):continue
        proof=inherent_crafted_input(row)
        need(proof is not None,"INHERENT_CRAFTED_INPUT_SOURCE_PENDING:"+selected["slot"])
        need(set(options)<={"gem_id","enchant","enchant_id","bonus_id"} and
             ("bonus_id" not in options or
              options["bonus_id"]==proof.get("required_bonus_id")),
             "INHERENT_CRAFTED_INPUT_OPTION_CONFLICT:"+selected["slot"])
        categories.add(proof["limit_category_id"])
        cap=min(cap,proof["equipment_quantity"])
        count+=1
    for selected in user["embellishments"]:
        options=selected["options"]
        proof=inherent_variable_crafted_input(indexed.get(selected["item_id"]))
        if "embellishment" in options:
            need(proof is None,"INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT")
            continue
        need(proof is not None,"INHERENT_VARIABLE_CRAFTED_INPUT_SOURCE_PENDING:"+selected["slot"])
        need("crafted_stats" in options and
             set(options)<={"crafted_stats","gem_id","enchant","enchant_id","bonus_id"} and
             ("bonus_id" not in options or options["bonus_id"]==proof.get("required_bonus_id")),
             "INHERENT_VARIABLE_CRAFTED_INPUT_OPTION_CONFLICT:"+selected["slot"])
        categories.add(proof["limit_category_id"])
        cap=min(cap,proof["equipment_quantity"])
    # Source-owned default physical trinket restrictions, not inferred
    # from crafting origin or the numerical cap alone.
    trinket_groups={}
    for selected in user.get("trinkets",[]):
        if selected.get("options",{}).get("bonus_id"):continue
        proof=(trinket_limits or {}).get(selected["item_id"])
        if proof is None:continue
        cid=proof["limit_category_id"];quantity=proof["equipment_quantity"]
        if proof["kind"]=="embellishment":
            categories.add(cid);cap=min(cap,quantity);count+=1
        else:
            prior,limit=trinket_groups.get(cid,(0,quantity))
            trinket_groups[cid]=(prior+1,min(limit,quantity))
    need(all(n<=limit for n,limit in trinket_groups.values()),
         "TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED")
    need(len(categories)<=1,"INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT")
    need(count<=cap,"COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED")
    return count


def validate_current_season_selected_slots(key,user,tier_map,need,*,
                                           season_source_gear=None,
                                           season_source_tier=None,
                                           selected_refresh_rows=None,
                                           _resolved_sources=None,
                                           installed_embellishments=None,
                                           catalyst_observation_loader=None):
    """Source catalog item/slot consistency; not proc/effect certification."""
    if not user["special_items"] and not user["embellishments"]:
        return {}
    import v143_specialization_contracts as contracts
    import v167_product_season_gear_adapter as product_gear
    import v169_source_first_representative_stage as source_stage
    import v188_user_choice_metadata as choice_metadata
    db,tier=(_resolved_sources if _resolved_sources is not None else
        _selected_current_season_sources(
            key,tier_map,need,season_source_gear=season_source_gear,
            season_source_tier=season_source_tier))
    indexed={x["item_id"]:x for x in db["items"]}
    if selected_refresh_rows:
        need(season_source_gear is not None and
             type(selected_refresh_rows) is list and
             all(type(r) is dict and type(r.get("item_id")) is int
                 and (r["item_id"] not in indexed or
                      (indexed[r["item_id"]]["category"]=="plain_representative_candidate" and
                       r.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION") or
                      product_gear.existing_effect_option_extension(indexed[r["item_id"]],r) or
                      (crafted_only_special_source(indexed[r["item_id"]]) and
                       inherent_crafted_input(r) is not None and
                       all(indexed[r["item_id"]].get(k)==r.get(k)
                           for k in ("class_id","subclass_id","inventory_type"))))
                 and r.get("category")=="special_effect_gear_candidate"
                 or (type(r) is dict and r.get("item_id") in indexed and
                     indexed[r["item_id"]]["category"]=="selectable_stat_craft" and
                     inherent_variable_crafted_input(r) is not None and
                     all(indexed[r["item_id"]].get(k)==r.get(k)
                         for k in ("class_id","subclass_id","inventory_type")))
                 for r in selected_refresh_rows) and
             len({r["item_id"] for r in selected_refresh_rows})==len(selected_refresh_rows),
             "CURRENT_SEASON_SELECTED_REFRESH_ROWS_INVALID")
        # v098 authenticates the separate A7 generation. Only selected
        # slot validation sees these rows; tier/G selection uses original db.
        indexed.update({r["item_id"]:r for r in selected_refresh_rows})
    validate_combined_inherent_embellishments(user,indexed,need)
    spec=contracts.resolve_weapon_contract(*key,user.get("weapon_form"))
    need(spec is not None,"CURRENT_SEASON_EQUIPMENT_SPEC_REQUIRED")
    armor_type=product_gear.ARMOR_SUBCLASS[spec["family"]]
    form=spec["weapon_form"]
    weapon_slots=contracts.WEAPON_FORMS[form]
    allowed_slots=contracts.selected_slot_inventory(form)
    expected_primary=source_stage.PRIMARY_STAT_CODES[spec["primary"]]
    mask=tier["classes"][key[0]]["allowed_class_mask"]
    for group,selection in (("special",user["special_items"]),
                             ("crafted",user["embellishments"])):
        for raw in selection:
            slot,item_id=raw["slot"],raw["item_id"]
            options=raw["options"]
            if group=="crafted" and "embellishment" in options:
                if installed_embellishments is None:
                    choice_metadata.check_embellishment(
                        options.get("embellishment"),slot,need)
                else:
                    entry=installed_embellishments.get(options.get("embellishment"))
                    need(entry is not None and item_id in entry["item_ids"],
                         "CURRENT_SEASON_EMBELLISHMENT_WRONG_PHYSICAL_ITEM:"+slot)
            # A catalyst piece uses the class-specific tier ID instead of a
            # separately catalogued seasonal item. SimC owns inheritance.
            catalyst=group=="special" and (
                "redirected_base_stats" in options and slot in tier_map
                and item_id==tier_map[slot])
            if catalyst:
                # The tier token proves only the tier-piece identity. The
                # redirected original must independently exist in this
                # exact same-build source catalog and match the occupied
                # physical slot, armor family, class mask and primary.
                raw_origin=options.get("redirected_base_stats")
                need(type(raw_origin) in (str,int) and
                     str(raw_origin).isdigit() and
                     not str(raw_origin).startswith("0"),
                     "CURRENT_SEASON_CATALYST_ORIGIN_ID_INVALID:"+slot)
                origin_id=int(raw_origin)
                need(origin_id!=item_id,
                     "CURRENT_SEASON_CATALYST_ORIGIN_EQUALS_TIER_ID:"+slot)
                origin=indexed.get(origin_id)
                need(origin is not None and origin.get("category") in {
                    "plain_representative_candidate",
                    "special_effect_gear_candidate"},
                    "CURRENT_SEASON_CATALYST_SOURCE_NOT_IN_APPROVED_ROLE:"+slot)
                need(slot in allowed_slots and
                     origin.get("inventory_type") in allowed_slots[slot],
                     "CURRENT_SEASON_CATALYST_SOURCE_WRONG_PHYSICAL_SLOT:"+slot)
                if slot in product_gear.ARMOR_SLOTS:
                    need(origin.get("class_id")==4 and
                         origin.get("subclass_id")==armor_type,
                         "CURRENT_SEASON_CATALYST_SOURCE_WRONG_ARMOR_FAMILY:"+slot)
                origin_mask=origin.get("allowed_class_mask")
                need(origin_mask is None or (
                    type(origin_mask) is int and
                    (origin_mask&mask)==mask),
                    "CURRENT_SEASON_CATALYST_SOURCE_CLASS_NOT_ALLOWED:"+slot)
                origin_codes=origin.get("stat_modifier_codes")
                need(type(origin_codes) is list and
                     any(code in expected_primary for code in origin_codes),
                     "CURRENT_SEASON_CATALYST_SOURCE_PRIMARY_MISMATCH:"+slot)
                if origin["category"]=="special_effect_gear_candidate":
                    # SimC redirect_item_id copies base stat allocation,
                    # not ItemID-owned direct effects. An explicit redirect
                    # must not bypass the same exact effect-option source
                    # rule used by the automatic four-piece fallback.
                    from v991_selected_catalyst_source import eligible_effect_bonus
                    required=product_gear.required_effect_options(origin)
                    physical_options={k:v for k,v in options.items()
                                      if k!="redirected_base_stats"}
                    if "bonus_id" in required:
                        existing=physical_options.get("bonus_id")
                        need(existing is None or existing==required["bonus_id"],
                             "SELECTED_EFFECT_BONUS_OPTION_CONFLICT")
                        physical_options["bonus_id"]=required["bonus_id"]
                    bonus=eligible_effect_bonus(key=key,slot=slot,source=origin,
                        physical={"item_id":origin_id,"options":physical_options},
                        tier=tier,build=db["season_build"],armor_classes=CLASS_ARMOR,
                        observation_loader=catalyst_observation_loader)
                    need(bonus is not None,"FOUR_TIER_CONVERSION_EVIDENCE_PENDING")
                continue
            row=indexed.get(item_id)
            expected="special_effect_gear_candidate" if group=="special" else "selectable_stat_craft"
            need(row is not None and row["category"]==expected,
                 "CURRENT_SEASON_SELECTED_ITEM_NOT_IN_APPROVED_ROLE:"+slot)
            need(slot in allowed_slots and
                 row["inventory_type"] in allowed_slots[slot],
                 "CURRENT_SEASON_SELECTED_ITEM_WRONG_PHYSICAL_SLOT:"+slot)
            if slot in product_gear.ARMOR_SLOTS:
                need(row["class_id"]==4 and
                     row["subclass_id"]==armor_type,
                     "CURRENT_SEASON_SELECTED_ITEM_WRONG_ARMOR_FAMILY:"+slot)
            class_mask=row.get("allowed_class_mask")
            need(class_mask is None or (
                 type(class_mask) is int and (class_mask&mask)==mask),
                 "CURRENT_SEASON_SELECTED_ITEM_CLASS_NOT_ALLOWED:"+slot)
            if row["class_id"]==2:
                need(slot in weapon_slots,"CURRENT_SEASON_WEAPON_WRONG_SLOT")
                # Crafted primary may be supplied by crafted_stats. Fixed
                # special weapons must include the requested primary code.
                if group=="special":
                    codes=row.get("stat_modifier_codes")
                    need(type(codes) is list and
                         any(x in expected_primary for x in codes),
                         "CURRENT_SEASON_SPECIAL_WEAPON_WRONG_PRIMARY:"+slot)
                need(source_stage.weapon_subclass_compatible("/".join(key),row),
                     "CURRENT_SEASON_SELECTED_WEAPON_WRONG_SUBCLASS:"+slot)
            elif group=="special":
                # Match the existing public choice rule for non-weapon fixed
                # gear, including armor, shields and frills. A positive
                # incompatible primary stat is not a valid selected profile;
                # absent primary evidence (e.g. jewelry) stays selectable.
                compatibility=product_gear.equipment_primary_armor_compatibility(row)
                need("/".join(key) in compatibility["compatible_dps_specs"],
                     "CURRENT_SEASON_SPECIAL_ITEM_WRONG_PRIMARY:"+slot)
    # Use the same authenticated rows that passed slot validation,
    # whether already in the base source or from a sealed refresh.
    required_by_id={}
    for raw in user["special_items"]:
        iid=int(raw["options"].get("redirected_base_stats",raw["item_id"]))
        required=product_gear.required_effect_options(indexed[iid])
        inherent=inherent_crafted_input(indexed[iid])
        if inherent is not None and "required_bonus_id" in inherent:
            bonus=inherent["required_bonus_id"]
            need(not required or required=={"bonus_id":bonus},
                 "INHERENT_CRAFTED_INPUT_REQUIRED_BONUS_CONFLICT")
            required={"bonus_id":bonus}
        if required:required_by_id[iid]=required
    for raw in user["embellishments"]:
        if "embellishment" in raw["options"]:continue
        proof=inherent_variable_crafted_input(indexed[raw["item_id"]])
        if proof is not None and "required_bonus_id" in proof:
            required_by_id[raw["item_id"]]={"bonus_id":proof["required_bonus_id"]}
    return required_by_id


def apply_user_equipment(key,rows,groups,user,ilevel,need,*,
                         tier_override=None,fifth_override=None,
                         flexible_current_tier=False,
                         season_source_gear=None,season_source_tier=None,
                         selected_refresh_rows=None,
                         installed_embellishments=None,
                         catalyst_observation_loader=None):
    """Overlay selected items and reassign tier 4pc without item-combo search.

    Mutates only its private rows/groups objects. Selected catalyst specials
    are represented as ONE tier row plus optional typed fixed-L metadata.
    """
    need(type(flexible_current_tier) is bool,"FLEXIBLE_TIER_FLAG_BOOL")
    need(not flexible_current_tier or tier_override is not None,
         "CURRENT_SEASON_TIER_SOURCE_REQUIRED")
    need(flexible_current_tier or
         (season_source_gear is None and season_source_tier is None
          and selected_refresh_rows is None),
         "CURRENT_SEASON_SELECTED_SOURCE_WITHOUT_CURRENT_MODE")
    tier_map=(CLASS_TIER_ITEMS[key[0]] if tier_override is None
              else tier_override)
    fifth_data=(FIFTH_TIER[key] if fifth_override is None
                else fifth_override)
    required_by_id={}
    resolved_sources=None
    if catalyst_observation_loader is not None:
        # One profile construction shares the same read-only evidence
        # snapshot across explicit and automatic conversions.
        from functools import lru_cache
        catalyst_observation_loader=lru_cache(maxsize=1)(catalyst_observation_loader)
    if flexible_current_tier:
        if user["special_items"] or user["embellishments"]:
            resolved_sources=_selected_current_season_sources(
                key,tier_map,need,season_source_gear=season_source_gear,
                season_source_tier=season_source_tier)
        required_by_id=validate_current_season_selected_slots(
            key,user,tier_map,need,season_source_gear=season_source_gear,
            season_source_tier=season_source_tier,
            selected_refresh_rows=selected_refresh_rows,
            _resolved_sources=resolved_sources,
            installed_embellishments=installed_embellishments,
            catalyst_observation_loader=catalyst_observation_loader)
    taken=set()
    for group,selection in (("trinkets",user["trinkets"]),
                            ("special",user["special_items"]),
                            ("crafted",user["embellishments"])):
        for raw in selection:
            need(type(raw) is dict and set(raw) in (
                 {"slot","item_id","options"},
                 {"slot","item_id","options","ilevel"}) and
                 ("ilevel" not in raw or group!="trinkets"),
                 "SELECTED_ITEM_FIELDS")
            selected_level=items.checked_level(raw.get("ilevel",ilevel))
            need(selected_level==ilevel or flexible_current_tier,
                 "MIXED_SELECTED_ILEVEL_REQUIRES_CURRENT_SEASON")
            slot=raw["slot"]
            need(slot in rows and slot not in taken,
                 "SELECTED_SLOT_INVALID_OR_DUPLICATE")
            taken.add(slot)
            opts=items.checked_options(raw["options"])
            if group=="special" or (group=="crafted" and "embellishment" not in opts):
                origin=int(opts.get("redirected_base_stats",raw["item_id"]))
                required=required_by_id.get(origin,{})
                if "bonus_id" in required:
                    token=required["bonus_id"]
                    existing=opts.get("bonus_id")
                    need(existing is None or existing==token,
                         "SELECTED_EFFECT_BONUS_OPTION_CONFLICT")
                    opts["bonus_id"]=token
            items.checked_id(raw["item_id"])
            # Retain the existing representative socket layout when a user
            # swaps special/crafted gear. SimC must still accept the exact item.
            if group in ("special","crafted") and "gem_id" not in opts:
                source_gems=rows[slot]["options"].get("gem_id")
                if source_gems:
                    opts["gem_id"]=source_gems
            slot_group=group
            if group=="trinkets":
                need(slot in ("trinket1","trinket2") and not
                     (set(opts)&{"crafted_stats","embellishment",
                                  "redirected_base_stats"}),
                     "INVALID_TRINKET_SELECTION")
            elif group=="special":
                need(not slot.startswith("trinket") and
                     not (set(opts)&{"crafted_stats","embellishment"}),
                     "SPECIAL_NOT_VALID_NONCRAFTED_SLOT")
                if groups.get(slot)=="tier":
                    if ("redirected_base_stats" in opts or
                        not flexible_current_tier):
                        need(raw["item_id"]==tier_map[slot]
                             and "redirected_base_stats" in opts
                             and int(opts["redirected_base_stats"])!=raw["item_id"],
                             "CATALYST_CLASS_TIER_ID_AND_ORIGIN_REQUIRED")
                        slot_group="tier"
                    else:
                        need(raw["item_id"]!=tier_map[slot],
                             "NONCATALYST_SPECIAL_CANNOT_IMPERSONATE_TIER")
                        slot_group="special"
                elif (slot==fifth_data[0] and
                      "redirected_base_stats" in opts):
                    need(raw["item_id"]==tier_map[slot] and
                         int(opts["redirected_base_stats"])!=raw["item_id"],
                         "CATALYST_FIFTH_CLASS_TIER_ID_OR_ORIGIN")
                    slot_group="tier"
                else:
                    need("redirected_base_stats" not in opts,
                         "CATALYST_REQUIRES_CLASS_TIER_SLOT")
            else:
                need(not slot.startswith("trinket") and
                     ("embellishment" in opts or
                      (flexible_current_tier and "crafted_stats" in opts)) and
                     "redirected_base_stats" not in opts,
                     "EMBELLISHMENT_NOT_ON_CRAFTED_EQUIPMENT")
            rows[slot]={"slot":slot,"item_id":raw["item_id"],
                        "ilevel":selected_level,"options":opts}
            groups[slot]=slot_group
    need({r["slot"] for r in user["trinkets"]}=={"trinket1","trinket2"},
         "USER_TRINKET_SLOTS_NOT_EXACT")
    if flexible_current_tier:
        restored=reconcile_current_season_five_tier(
            key,rows,groups,taken,ilevel,need,tier_map=tier_map,
            season_source_gear=season_source_gear,
            season_source_tier=season_source_tier,
            _resolved_sources=resolved_sources,
            selected_refresh_rows=selected_refresh_rows,
            catalyst_observation_loader=catalyst_observation_loader)
    else:
        restored=reconcile_four_tier(key,rows,groups,taken,ilevel,need,
                                     fifth_override=fifth_data)
    catalyst=[{"slot":slot,"tier_item_id":row["item_id"],
               "source_item_id":int(row["options"]["redirected_base_stats"])}
              for slot,row in rows.items()
              if groups.get(slot)=="tier"
              and "redirected_base_stats" in row["options"]]
    return restored,catalyst

def physical_gear_groups(rows,groups,catalyst):
    """Build current v061 contract with no duplicate slots or special L."""
    equip={g:[copy.deepcopy(row) for slot,row in rows.items()
              if groups.get(slot)==g]
           for g in ("tier","special","crafted","trinkets")}
    if catalyst:
        equip["catalyst_special_tier_slots"]=sorted(x["slot"] for x in catalyst)
    fillers=[copy.deepcopy(row) for slot,row in rows.items()
             if slot not in groups]
    return equip,fillers
