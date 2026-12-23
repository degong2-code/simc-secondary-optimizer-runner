#!/usr/bin/env python3
"""Season-independent SimC profile contracts for source-free DPS migration.

This contains stable class/spec syntax, armor and weapon semantics, primary
stat, and tier slot rules. NO season item IDs, talents, APL, SimC executable,
official full-profile fixtures, DPS weights or Native calls.

The 24 source-backed DPS profiles remain on their existing execution path.
Add their contracts only as the common catalog route becomes ready; presence
here is not itself evidence of SimC Native acceptance for a new season.
"""
from __future__ import annotations

TIER_SLOTS=("head","shoulders","chest","hands","legs")
SLOT_ORDER=("head","neck","shoulders","back","chest","wrists",
            "hands","waist","legs","feet","finger1","finger2",
            "trinket1","trinket2","main_hand","off_hand")
RATING_STATS=("crit_rating","haste_rating","mastery_rating",
              "versatility_rating")
NON_TIER_ORDINARY=frozenset(("wrists","waist","feet"))
WEAPON_SLOTS=frozenset(("main_hand","off_hand"))
WEAPON_FORMS={
    "one_hand_frill":("main_hand","off_hand"),
    "one_hand_shield":("main_hand","off_hand"),
    "dual_one_hand":("main_hand","off_hand"),
    "dual_two_hand":("main_hand","off_hand"),
    "single_one_hand":("main_hand",),
    "single_two_hand":("main_hand",),
    "ranged":("main_hand",),
}

# Stable physical slot contract for the representative loadout. This is
# NOT a full class proficiency/loot-specialization table. No season IDs.
SELECTED_CORE_INVENTORY={
    "head":(1,), "shoulders":(3,), "chest":(5,20),
    "hands":(10,), "legs":(7,), "wrists":(9,),
    "waist":(6,), "feet":(8,), "neck":(2,), "back":(16,),
    "finger1":(11,), "finger2":(11,),
}
# Retail InventoryType 13 is either-hand, 21 is main-hand only and 22
# off-hand only. Preserve the existing weapon-form/primary/subclass checks;
# restricted one-hand items must never be assigned to the opposite hand.
SELECTED_WEAPON_INVENTORY={
    "one_hand_frill":{"main_hand":(13,21),"off_hand":(23,)},
    "one_hand_shield":{"main_hand":(13,21),"off_hand":(14,)},
    "dual_one_hand":{"main_hand":(13,21),"off_hand":(13,22)},
    "dual_two_hand":{"main_hand":(17,),"off_hand":(17,)},
    "single_one_hand":{"main_hand":(13,21)},
    "single_two_hand":{"main_hand":(17,)},
    "ranged":{"main_hand":(15,26)},
}

def selected_slot_inventory(weapon_form):
    """A fresh projection of the exact server-side physical slot rules."""
    return {**SELECTED_CORE_INVENTORY,**SELECTED_WEAPON_INVENTORY[weapon_form]}

def public_selected_slot_inventory():
    # Use lists explicitly: the JSON contract must not depend on encoder
    # treatment of Python tuples.
    return {form:{slot:list(types) for slot,types in
                  selected_slot_inventory(form).items()}
            for form in WEAPON_FORMS}


# Explicitly product-proven source-independent P1 cases; not yet 26 native-
# verified profile compiler contracts. Season IDs must not appear here.
CONTRACTS={
    "druid/balance":{
        "simc_class":"druid","simc_spec":"balance","family":"leather",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "evoker/devastation":{
        "simc_class":"evoker","simc_spec":"devastation","family":"mail",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_frill",
        "allowed_races":("dracthyr","dracthyr_visage"),
    },
    # Migrating first legacy source-backed case. The default v098/v106
    # execution and existing 24-spec Native caches are NOT promoted/changed.
    "mage/frost":{
        "simc_class":"mage","simc_spec":"frost","family":"cloth",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "paladin/retribution":{
        "simc_class":"paladin","simc_spec":"retribution","family":"plate",
        "primary":"strength","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
    # Catalog-only migration previews; NOT source-free Native-approved.
    "warrior/fury":{
        "simc_class":"warrior","simc_spec":"fury","family":"plate",
        "primary":"strength","role":"attack","position":"back",
        "weapon_form":"dual_two_hand","allowed_races":None,
    },
    "hunter/beast_mastery":{
        "simc_class":"hunter","simc_spec":"beast_mastery","family":"mail",
        "primary":"agility","role":"attack","position":"ranged_back",
        "weapon_form":"ranged","allowed_races":None,
    },
    "rogue/outlaw":{
        "simc_class":"rogue","simc_spec":"outlaw","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "rogue/subtlety":{
        "simc_class":"rogue","simc_spec":"subtlety","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "shaman/elemental":{
        "simc_class":"shaman","simc_spec":"elemental","family":"mail",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_shield","allowed_races":None,
    },
    "mage/arcane":{
        "simc_class":"mage","simc_spec":"arcane","family":"cloth",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "mage/fire":{
        "simc_class":"mage","simc_spec":"fire","family":"cloth",
        "primary":"intellect","role":"spell","position":"ranged_back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "priest/shadow":{
        "simc_class":"priest","simc_spec":"shadow","family":"cloth",
        "primary":"intellect","role":"spell","position":"ranged_back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "warlock/affliction":{
        "simc_class":"warlock","simc_spec":"affliction","family":"cloth",
        "primary":"intellect","role":"spell","position":"ranged_back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "warlock/demonology":{
        "simc_class":"warlock","simc_spec":"demonology","family":"cloth",
        "primary":"intellect","role":"spell","position":"ranged_back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    "warlock/destruction":{
        "simc_class":"warlock","simc_spec":"destruction","family":"cloth",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"one_hand_frill","allowed_races":None,
    },
    # Remaining 11 legacy source-backed DPS specs; data-only preview.
    # No default-route promotion and no claim of new Native acceptance.
    "deathknight/frost":{
        "simc_class":"deathknight","simc_spec":"frost","family":"plate",
        "primary":"strength","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "deathknight/unholy":{
        "simc_class":"deathknight","simc_spec":"unholy","family":"plate",
        "primary":"strength","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
    "demonhunter/devourer":{
        "simc_class":"demonhunter","simc_spec":"devourer","family":"leather",
        "primary":"intellect","role":"spell","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "demonhunter/havoc":{
        "simc_class":"demonhunter","simc_spec":"havoc","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "druid/feral":{
        "simc_class":"druid","simc_spec":"feral","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
    "hunter/marksmanship":{
        "simc_class":"hunter","simc_spec":"marksmanship","family":"mail",
        "primary":"agility","role":"attack","position":"ranged_back",
        "weapon_form":"ranged","allowed_races":None,
    },
    "hunter/survival":{
        "simc_class":"hunter","simc_spec":"survival","family":"mail",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
    "monk/windwalker":{
        "simc_class":"monk","simc_spec":"windwalker","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
    "rogue/assassination":{
        "simc_class":"rogue","simc_spec":"assassination","family":"leather",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "shaman/enhancement":{
        "simc_class":"shaman","simc_spec":"enhancement","family":"mail",
        "primary":"agility","role":"attack","position":"back",
        "weapon_form":"dual_one_hand","allowed_races":None,
    },
    "warrior/arms":{
        "simc_class":"warrior","simc_spec":"arms","family":"plate",
        "primary":"strength","role":"attack","position":"back",
        "weapon_form":"single_two_hand","allowed_races":None,
    },
}

def lookup(class_name,specialization):
    """Return a stable contract, or None for a not-yet-migrated spec."""
    return CONTRACTS.get(class_name+"/"+specialization)

# Additional normal DPS weapon layouts, separate from the historical default.
# Values are source-selection subclass preferences for the alternate form,
# not an exhaustive proficiency/loot table or a Native admission. In
# particular do not infer mixed Titan's Grip/one-hand layouts from equipability.
ALTERNATE_WEAPON_FORMS={
    "deathknight/frost":{"single_two_hand":(8,1,5,6)},
    "monk/windwalker":{"dual_one_hand":(13,7,4,0)},
    "druid/balance":{"single_two_hand":(10,5,6)},
    "evoker/devastation":{"single_two_hand":(10,8,5,1)},
    "mage/arcane":{"single_two_hand":(10,)},
    "mage/fire":{"single_two_hand":(10,)},
    "mage/frost":{"single_two_hand":(10,)},
    "priest/shadow":{"single_two_hand":(10,)},
    "shaman/elemental":{"single_two_hand":(10,5,1)},
    "warlock/affliction":{"single_two_hand":(10,)},
    "warlock/demonology":{"single_two_hand":(10,)},
    "warlock/destruction":{"single_two_hand":(10,)},
}

def weapon_forms_for_spec(class_name,specialization):
    """Default first; other source-supported topology candidates next."""
    base=lookup(class_name,specialization)
    if base is None:return ()
    return (base["weapon_form"],*ALTERNATE_WEAPON_FORMS.get(
        class_name+"/"+specialization,{}))

def resolve_weapon_contract(class_name,specialization,weapon_form=None):
    """Explicit nondefault form never mutates the default contract.

    This is a source/profile construction capability, not permission to skip
    the installed layout, exact numeric ownership or Native requirements.
    """
    base=lookup(class_name,specialization)
    if base is None:return None
    if weapon_form is None or weapon_form==base["weapon_form"]:return base
    if type(weapon_form) is not str or weapon_form not in weapon_forms_for_spec(
            class_name,specialization):return None
    return {**base,"weapon_form":weapon_form}

def representative_scope_key(class_name,specialization,weapon_form=None):
    """Canonical physical-layout selector, legacy pair for the default.

    Alternate layouts need an exact scope; absence of an older layout
    receipt must not establish compatibility with a different topology.
    """
    effective=resolve_weapon_contract(class_name,specialization,weapon_form)
    if effective is None:raise ValueError("WEAPON_FORM_SPEC_MISMATCH")
    base=lookup(class_name,specialization)
    key=class_name+"/"+specialization
    return (key if effective["weapon_form"]==base["weapon_form"] else
            key+"/"+effective["weapon_form"])

def parse_representative_scope_key(scope):
    """(class, spec, nondefault form or None); reject noncanonical inputs."""
    if type(scope) is not str:raise ValueError("REPRESENTATIVE_SCOPE_INVALID")
    parts=scope.split("/")
    if len(parts) not in (2,3):raise ValueError("REPRESENTATIVE_SCOPE_INVALID")
    cl,sp=parts[:2]
    form=parts[2] if len(parts)==3 else None
    if representative_scope_key(cl,sp,form)!=scope:
        raise ValueError("REPRESENTATIVE_SCOPE_NONCANONICAL")
    return cl,sp,form

def representative_scope_matches(requested,installed):
    """Old unscoped J is reusable only under legacy/default semantics."""
    try:
        req_alt=(requested is not None and
                 parse_representative_scope_key(requested)[2] is not None)
        inst_alt=(installed is not None and
                  parse_representative_scope_key(installed)[2] is not None)
    except ValueError:
        return False
    if req_alt or inst_alt:return requested==installed
    return requested is None or installed is None or requested==installed

def validate_contracts():
    """Cheap offline invariant, without season records or external sources."""
    assert set(SELECTED_WEAPON_INVENTORY)==set(WEAPON_FORMS)
    for form,slots in WEAPON_FORMS.items():
        assert tuple(SELECTED_WEAPON_INVENTORY[form])==slots
    expected={"simc_class","simc_spec","family","primary","role",
              "position","weapon_form","allowed_races"}
    for key,info in CONTRACTS.items():
        assert set(info)==expected and key==(
            info["simc_class"]+"/"+info["simc_spec"])
        assert info["family"] in ("leather","mail","plate","cloth")
        assert info["primary"] in ("intellect","strength","agility")
        assert info["role"] in ("spell","attack","tank","heal")
        assert info["weapon_form"] in WEAPON_FORMS
    assert set(ALTERNATE_WEAPON_FORMS)<=set(CONTRACTS)
    for key,alternates in ALTERNATE_WEAPON_FORMS.items():
        assert CONTRACTS[key]["weapon_form"] not in alternates
        assert set(alternates)<=set(WEAPON_FORMS)
        assert all(p and len(p)==len(set(p)) for p in alternates.values())
    return True
