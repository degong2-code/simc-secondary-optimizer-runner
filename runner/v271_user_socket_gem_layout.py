#!/usr/bin/env python3
"""P3-BZ: opt-in physical socket/gem composition, never an admission gate.

Uses the existing v101 four-color ID selector. A caller must separately prove
how many sockets really exist on chosen equipment, and which gem IDs are
valid for the season. Any existing socket accepts an ordinary or special gem:
no gem-color/type-to-socket compatibility gate. This stage does not
authenticate real socket existence or calculate DPS.
"""
from __future__ import annotations

import copy
import v101_common_representative_equipment as representative

SCHEMA = "v271_user_socket_gem_layout_stage_v1"
DIAMONDS = frozenset((240983, 240967))
FIELDS = frozenset(("socket_counts", "special_gem_id", "special_slot",
                    "ordinary_gem_ids"))
# An opt-in list of physical IDs from the ORIGINAL, sealed v221 join.
# v216 MUST compare it with that exact same-build source before even a
# source-only J preview is used. This list itself grants no admission.
SOURCE_IDS_FIELD = "source_observed_gem_item_ids"
SOCKET_BONUS_FIELD = "source_socket_bonus_by_slot"



# Nominal ordinary secondary-stat types, not special-gem effects.
ORDINARY_FOUR_STATS = (
    "crit_rating", "haste_rating", "mastery_rating", "versatility_rating")


def ordinary_four_stat_default(*, observed_by_stat, socket_total,
                               special_gem_id, need):
    """Select 1 of each ordinary CHMV type from a sealed same-build join.

    v268 projects these nominal source-only candidates from v221/v266.
    SimC owns runtime effects; no special gem classification happens here.
    """
    # The normal product has four ordinary types; one existing special
    # is optional and remains entirely SimC-owned.
    with_special=special_gem_id is not None
    need(type(socket_total) is int and
         (5 if with_special else 4)<=socket_total<=64,
         ("SOCKET_FOUR_ORDINARY_TYPES_NEED_FIVE_PHYSICAL_SOCKETS"
          if with_special else
          "SOCKET_FOUR_ORDINARY_TYPES_SOCKET_COUNT_REQUIRED"))
    need(not with_special or
         (type(special_gem_id) is int and special_gem_id>0),
         "SOCKET_EXISTING_SPECIAL_ID_REQUIRED")
    need(type(observed_by_stat) is dict and
         set(observed_by_stat)==set(ORDINARY_FOUR_STATS),
         "SOCKET_FOUR_ORDINARY_STAT_SOURCES_REQUIRED")
    ids=[]
    for stat in ORDINARY_FOUR_STATS:
        candidate=observed_by_stat[stat]
        need(type(candidate) is dict and
             set(candidate)=={"item_id","raw_nominal_points"} and
             type(candidate["item_id"]) is int and
             candidate["item_id"]>0 and
             candidate["item_id"]!=special_gem_id and
             candidate["item_id"] not in DIAMONDS and
             type(candidate["raw_nominal_points"]) is int and
             candidate["raw_nominal_points"]>0,
             "SOCKET_FOUR_ORDINARY_SOURCE_CANDIDATE_INVALID")
        ids.append(candidate["item_id"])
    need(len(set(ids))==4,"SOCKET_FOUR_ORDINARY_PHYSICAL_IDS_REQUIRED")
    # Fixed repeated order. The 26-DPS optimizer never chooses gem types.
    return [ids[i%4] for i in range(socket_total-int(with_special))]


def nominal_four_stat_from_season_source(*, source, game_build,
                                         socket_total, special_gem_id, need):
    """Project independently sourced ordinary gem TOTAL rating into existing J.

    The upstream season owner supplies four physical IDs and one nominal
    CHMV total per ID. The source may describe the two stats separately,
    but neither v266 EffectPointsMin nor a SimC delta is needed to sum J.
    A source SHA is an identity, NOT proof of quality or admission.
    """
    import re
    need(type(source) is dict and
         set(source) in ({"game_build","source_sha256","by_stat"},
                        {"game_build","source_sha256","by_stat",
                         "observed_quality_rank_by_id"}) and
         source.get("game_build")==game_build and
         type(source.get("source_sha256")) is str and
         re.fullmatch(r"[0-9a-f]{64}",source["source_sha256"]) is not None,
         "SOCKET_NOMINAL_J_SAME_BUILD_SOURCE_IDENTITY_REQUIRED")
    by_stat=source["by_stat"]
    need(type(by_stat) is dict and
         set(by_stat)==set(ORDINARY_FOUR_STATS) and
         all(type(row) is dict and set(row)=={"item_id","rating"} and
             type(row["item_id"]) is int and row["item_id"]>0 and
             type(row["rating"]) is int and 0<row["rating"]<=10000
             for row in by_stat.values()),
         "SOCKET_NOMINAL_J_FOUR_PHYSICAL_TOTALS_REQUIRED")
    if "observed_quality_rank_by_id" in source:
        ranks=source["observed_quality_rank_by_id"]
        need(type(ranks) is dict and
             set(ranks)=={str(row["item_id"]) for row in by_stat.values()} and
             all(type(q) is int and q>0 for q in ranks.values()),
             "SOCKET_NOMINAL_J_QUALITY_RANK_SCOPE_INVALID")
    normalized={stat:{"item_id":row["item_id"],
                      "raw_nominal_points":row["rating"]}
                for stat,row in by_stat.items()}
    ordinary=ordinary_four_stat_default(
        observed_by_stat=normalized,socket_total=socket_total,
        special_gem_id=special_gem_id,need=need)
    rating={str(row["item_id"]):row["rating"]
            for row in by_stat.values()}
    return {"ordinary_gem_ids":ordinary,
            "rating_by_id":rating,
            "J_candidate_unadmitted":sum(rating[str(i)] for i in ordinary),
            "season_source_sha256":source["source_sha256"],
            "source_build":game_build,
            "simc_gem_delta_required":False,
            "v266_raw_static_rating_required":False,
            "environment_ready":False,"native_calls":0}


def load_packaged_season_nominal_source(*, game_build, need,
                                        source_folder=None):
    """Return existing season item-tooltip TOTALS for v216's original J path.

    No HTTP or SimC execution. The exact source bytes are SHA-bound, while
    actual v221 same-build item ownership, quality and v220 admission remain
    the existing environment engine's responsibility. Absent season data
    is PENDING, never zero and never a historical-season substitution.
    """
    import hashlib
    import json
    import pathlib
    import re

    need(type(game_build) is str and
         re.fullmatch(r"[0-9]+(?:[.][0-9]+){3}", game_build) is not None,
         "SOCKET_NOMINAL_SEASON_GAME_BUILD_INVALID")
    folder=(pathlib.Path(source_folder) if source_folder is not None else
            pathlib.Path(__file__).resolve().parents[1]/
            "data"/"season_ordinary_gem_nominal")
    path=folder/(game_build+".json")
    if not path.exists():
        return None
    need(path.is_file() and not path.is_symlink() and
         0<path.stat().st_size<=50000,
         "SOCKET_NOMINAL_SEASON_SOURCE_FILE_INVALID")
    raw=path.read_bytes()
    try:
        payload=json.loads(raw.decode("utf8"))
    except (ValueError,UnicodeError) as exc:
        raise ValueError("SOCKET_NOMINAL_SEASON_JSON_INVALID") from exc
    need(type(payload) is dict and
         set(payload)=={"schema","game_build","season_key",
                        "by_stat","source_scope"} and
         payload["schema"]=="season_ordinary_gem_nominal_v1" and
         payload["game_build"]==game_build and
         type(payload["season_key"]) is str and
         bool(payload["season_key"]) and
         payload["source_scope"]=="STATIC_NOMINAL_SOURCE_ONLY_NOT_ADMISSION",
         "SOCKET_NOMINAL_SEASON_SOURCE_SCOPE_INVALID")
    by_stat=payload["by_stat"]
    need(type(by_stat) is dict and
         set(by_stat)==set(ORDINARY_FOUR_STATS),
         "SOCKET_NOMINAL_SEASON_FOUR_TYPES_REQUIRED")
    totals={}
    for stat in ORDINARY_FOUR_STATS:
        item=by_stat[stat]
        need(type(item) is dict and
             set(item)=={"item_id","quality_rank",
                         "secondary_components","evidence_url"} and
             type(item["item_id"]) is int and item["item_id"]>0 and
             type(item["quality_rank"]) is int and
             item["quality_rank"]>0 and
             type(item["evidence_url"]) is str and
             item["evidence_url"].startswith("https://") and
             len(item["evidence_url"])<=512,
             "SOCKET_NOMINAL_SEASON_ITEM_FIELDS_INVALID")
        components=item["secondary_components"]
        need(type(components) is dict and len(components)==2 and
             stat in components and
             set(components)<=set(ORDINARY_FOUR_STATS) and
             all(type(n) is int and 0<n<=10000
                 for n in components.values()) and
             components[stat]>min(components.values()),
             "SOCKET_NOMINAL_SEASON_DUAL_STAT_SOURCE_REQUIRED")
        totals[stat]={"item_id":item["item_id"],
                      "rating":sum(components.values())}
    need(len({row["item_id"] for row in totals.values()})==4,
         "SOCKET_NOMINAL_SEASON_DISTINCT_PHYSICAL_IDS_REQUIRED")
    return {"game_build":game_build,
            "source_sha256":hashlib.sha256(raw).hexdigest(),
            "by_stat":totals,
            "observed_quality_rank_by_id":{
                str(by_stat[stat]["item_id"]):by_stat[stat]["quality_rank"]
                for stat in ORDINARY_FOUR_STATS}}


# Declared SimC gem_id placement: no socket-granting item or spell is needed.
FULL_SOCKET_SLOT_ORDER=("head","neck","finger1","finger2","wrists",
                        "waist","feet","hands","legs","shoulders","chest",
                        "back","main_hand","off_hand")

def declared_full_socket_counts(*,available_slots,socket_total,need,
                                intrinsic_socket_counts=None):
    """Fixed gem_id positions over source-observed representative slot names.

    This is a profile declaration, not proof that equipment has sockets.
    Item IDs are still authenticated by the original v232 source path.
    """
    need(type(available_slots) in (list,tuple) and bool(available_slots)
         and all(type(s) is str for s in available_slots)
         and len(set(available_slots))==len(available_slots)
         and type(socket_total) is int and 4<=socket_total<=64,
         "SOCKET_DECLARED_TARGET_AND_PHYSICAL_SLOTS_REQUIRED")
    ordered=[s for s in FULL_SOCKET_SLOT_ORDER if s in available_slots]
    need(len(ordered)==len(available_slots) and
         socket_total<=3*len(ordered),
         "SOCKET_DECLARED_GEAR_SLOT_CAPACITY_EXCEEDED")
    planned={s:0 for s in sorted(available_slots)}
    missing=socket_total
    if intrinsic_socket_counts is not None:
        need(type(intrinsic_socket_counts) is dict
             and set(intrinsic_socket_counts)==set(planned)
             and all(type(n) is int and 0<=n<=3
                     for n in intrinsic_socket_counts.values()),
             "SOCKET_DECLARED_INTRINSIC_SOURCE_COUNTS_INVALID")
        # Consume actual source-observed sockets first. A remaining
        # declaration is only a prospective layout, not socket proof.
        for layer in range(3):
            for slot in ordered:
                if missing==0: break
                if layer<intrinsic_socket_counts[slot]:
                    planned[slot]+=1
                    missing-=1
            if missing==0: break
    for layer in range(3):
        for slot in ordered:
            if missing==0: break
            if planned[slot]>layer: continue
            planned[slot]+=1
            missing-=1
        if missing==0: break
    need(missing==0,"SOCKET_DECLARED_LAYOUT_COUNT_DRIFT")
    return planned


def source_supported_socket_candidate(*,intrinsic_counts,selected_rows,
                                      socket_total,need,verified_bonus_by_slot=None,
                                      preferred_counts=None,capacity_by_slot=None):
    """Exact N over intrinsic and source-linked direct bonus capacity.

    Type 6 is the socket record; retain a complete list including type 26
    only as a Native-validation candidate. No stacking of alternative lists
    and no inference of in-game acquisition permission from tree reachability.
    """
    need(type(intrinsic_counts) is dict and bool(intrinsic_counts)
         and all(type(n) is int and 0<=n<=3 for n in intrinsic_counts.values())
         and type(socket_total) is int and 4<=socket_total<=64
         and type(selected_rows) is list,
         "SOCKET_BONUS_SOURCE_PLAN_INPUT_INVALID")
    by_slot={r["slot"]:r for r in selected_rows}
    need(len(by_slot)==len(selected_rows) and set(by_slot)==set(intrinsic_counts)
         and all(type(r.get("item_id")) is int and r["item_id"]>0
                 for r in selected_rows),"SOCKET_BONUS_SOURCE_ITEM_SCOPE_DRIFT")
    ordered=[slot for slot in FULL_SOCKET_SLOT_ORDER if slot in by_slot]
    need(len(ordered)==len(by_slot),"SOCKET_BONUS_SOURCE_SLOT_INVALID")
    verified=verified_bonus_by_slot or {}
    need(type(verified) is dict and set(verified)<=set(by_slot),
         "SOCKET_VERIFIED_REUSE_SCOPE_DRIFT")
    # The environment builder retains its original ranking. A selected
    # replan instead minimizes changed bonus variants (static cache keys)
    # and moved sockets before the original intrinsic/list tie breakers.
    # One best plan per count keeps the same bounded dynamic program.
    selected_replan=preferred_counts is not None
    need(not selected_replan or
         (type(preferred_counts) is dict and set(preferred_counts)<=set(by_slot)
          and all(type(n) is int and 0<=n<=3 for n in preferred_counts.values())
          and sum(preferred_counts.values())==socket_total),
         "SOCKET_PREFERRED_LAYOUT_SCOPE_DRIFT")
    states={0:((0,0,0,0,0) if selected_replan else (0,0,0),{}, {})}
    for slot in ordered:
        intrinsic=intrinsic_counts[slot]
        row=by_slot[slot]
        choices={n:(None,0) for n in range(intrinsic+1)}
        prior=verified.get(slot)
        if prior is not None:
            need(type(prior) is dict and set(prior)=={
                 "item_id","bonus_id","added_socket_count"} and
                 prior["item_id"]==row["item_id"] and
                 type(prior["bonus_id"]) is int and prior["bonus_id"]>0 and
                 type(prior["added_socket_count"]) is int and
                 1<=prior["added_socket_count"]<=3-intrinsic,
                 "SOCKET_VERIFIED_REUSE_PHYSICAL_SCOPE_DRIFT")
            choices[intrinsic+prior["added_socket_count"]]=(dict(prior),0)
        for candidate in sorted(row.get("candidate_bonus_lists",[]),
                                key=lambda x:x["bonus_id"]):
            b=candidate["bonus_id"]
            types=candidate.get("bonus_types")
            records=candidate.get("socket_rows")
            if (type(b) is not int or b<=0
                    or candidate.get("source_bonus_ids")!=[b]
                    or type(types) is not list or 6 not in types
                    or not set(types)<={6,26}
                    or type(records) is not list or not records):
                continue
            if any(type(x) is not dict or x.get("source_bonus_id")!=b
                   or x.get("Type") not in ("6",6)
                   or str(x.get("Value_0","")) not in ("1","2","3")
                   for x in records):
                continue
            added=sum(int(x["Value_0"]) for x in records)
            n=intrinsic+added
            if n>3:continue
            option=({"item_id":row["item_id"],"bonus_id":b,
                     "added_socket_count":added},int(26 in types))
            if n not in choices or option[1]<choices[n][1]:
                choices[n]=option
        if capacity_by_slot is not None:
            capacity_by_slot[slot]=sorted(choices)
        next_states={}
        for used,(score,counts,bonuses) in states.items():
            for n,(bonus,mixed) in sorted(choices.items(),reverse=True):
                total=used+n
                if total>socket_total:continue
                added=0 if bonus is None else bonus["added_socket_count"]
                if selected_replan:
                    cost=(score[0]+int(bonus!=prior),
                          score[1]+abs(n-preferred_counts.get(slot,0)),
                          score[2]+added,score[3]+int(bonus is not None),
                          score[4]+mixed)
                else:
                    cost=(score[0]+added,score[1]+int(bonus is not None),score[2]+mixed)
                if total in next_states and next_states[total][0]<=cost:continue
                next_states[total]=(cost,{**counts,slot:n},
                    {**bonuses,**({slot:bonus} if bonus is not None else {})})
        states=next_states
    if socket_total not in states:
        return {"status":"EXACT_SOCKET_SOURCE_CAPACITY_PENDING",
                **({"reachable_socket_counts":sorted(states)} if capacity_by_slot is not None else {}),
                "requested_socket_total":socket_total,
                "socket_counts":None,SOCKET_BONUS_FIELD:{},
                "game_socket_legal_verified":False}
    _,counts,bonuses=states[socket_total]
    return {"status":"EXACT_SOCKET_SOURCE_CANDIDATE_NOT_NATIVE_VERIFIED",
            "requested_socket_total":socket_total,"socket_counts":counts,
            SOCKET_BONUS_FIELD:bonuses,"game_socket_legal_verified":False}


def source_effect_bonus_token(proof,*,item_id,ilevel,need):
    """Serialize one effect-only list from an authenticated selected source."""
    need(type(proof) is dict and set(proof)=={"item_id","ilevel","bonus_id"}
         and all(type(proof[k]) is int and proof[k]>0 for k in proof)
         and proof["item_id"]==item_id and proof["ilevel"]==ilevel,
         "SOCKET_EFFECT_BONUS_PHYSICAL_SCOPE_DRIFT")
    return str(proof["bonus_id"])


def compose_source_bonus_token(socket_token,effect_token,need):
    """Keep separately owned effect and socket lists; never union arbitrary options."""
    if effect_token is None:return socket_token
    if socket_token is None:return effect_token
    need(effect_token!=socket_token,"SOCKET_EFFECT_BONUS_DUPLICATE")
    # SimC sorts the two non-scaling list IDs numerically before applying
    # them and serializing the resolved item. Match that exact variant key.
    return "/".join(sorted((effect_token,socket_token),key=int))


def apply_source_socket_bonuses(rows,plan,need,*,verify_only=False,
                                effect_bonus_by_slot=None):
    """Apply exact item-bound options; effect proof is supplied only by the source owner."""
    bonuses=plan.get(SOCKET_BONUS_FIELD,{})
    need(type(bonuses) is dict and set(bonuses)<=set(plan["socket_counts"]),
         "SOCKET_BONUS_PLAN_SCOPE_DRIFT")
    effects={} if effect_bonus_by_slot is None else effect_bonus_by_slot
    need(type(effects) is dict and set(effects)<=set(rows),
         "SOCKET_EFFECT_BONUS_SCOPE_DRIFT")
    effect_tokens={}
    for slot,proof in effects.items():
        row=rows[slot]
        need("redirected_base_stats" not in row["options"],
             "SOCKET_EFFECT_BONUS_REDIRECT_CONFLICT")
        token=source_effect_bonus_token(proof,item_id=row["item_id"],
                                        ilevel=row["ilevel"],need=need)
        effect_tokens[slot]=token
        if slot not in bonuses:
            need(row["options"].get("bonus_id")==token,
                 "SOCKET_EFFECT_BONUS_OPTION_CHANGED_OR_CONFLICT")
    for slot,proof in bonuses.items():
        need(type(proof) is dict and set(proof)=={
                "item_id","bonus_id","added_socket_count"}
             and all(type(proof[k]) is int and proof[k]>0 for k in proof)
             and slot in rows and rows[slot]["item_id"]==proof["item_id"]
             and proof["added_socket_count"]<=plan["socket_counts"][slot],
             "SOCKET_BONUS_PHYSICAL_ITEM_OR_COUNT_DRIFT")
        options=rows[slot]["options"]
        effect=effect_tokens.get(slot)
        token=compose_source_bonus_token(str(proof["bonus_id"]),effect,need)
        existing=options.get("bonus_id")
        need(existing==token if verify_only else existing in (effect,token),
             "SOCKET_BONUS_OPTION_CHANGED_OR_CONFLICT")
        if not verify_only:options["bonus_id"]=token


def intrinsic_source_plan(*, intrinsic_socket_counts, special_gem_id,
                          ordinary_gem_ids, source_observed_gem_item_ids,
                          need):
    """Reuse source-observed v232 slots; NEVER decide gem roles or approve J.

    The selection of a real special ID and ordinary IDs is a separate
    same-season source-owner decision. This only removes manual socket
    positioning from that selection. It consumes every intrinsic socket,
    adds NO socket bonus and keeps the exactly-one-special v271 contract.
    """
    counts=intrinsic_socket_counts
    need(type(counts) is dict and bool(counts) and
         all(type(slot) is str and bool(slot) and
             type(n) is int and 0<=n<=3 for slot,n in counts.items()),
         "SOCKET_INTRINSIC_SOURCE_COUNTS_INVALID")
    available={slot:n for slot,n in sorted(counts.items()) if n>0}
    total=sum(available.values())
    with_special=special_gem_id is not None
    need((2 if with_special else 4)<=total<=64,
         "SOCKET_INTRINSIC_ORDINARY_COUNT_REQUIRED")
    need((not with_special or
          (type(special_gem_id) is int and special_gem_id>0)) and
         type(ordinary_gem_ids) is list and
         len(ordinary_gem_ids)==total-int(with_special) and
         all(type(i) is int and i>0 and i!=special_gem_id
             and i not in DIAMONDS for i in ordinary_gem_ids) and
         (with_special or len(set(ordinary_gem_ids[:4]))==4),
         "SOCKET_INTRINSIC_SPECIAL_AND_ORDINARY_IDS_REQUIRED")
    observed=source_observed_gem_item_ids
    ids=sorted(set(ordinary_gem_ids)|(
        {special_gem_id} if with_special else set()))
    need(type(observed) is list and observed==ids,
         "SOCKET_INTRINSIC_EXACT_SOURCE_ITEM_IDS_REQUIRED")
    # An existing special keeps its legacy position; ordinary-only uses None.
    position=("head" if available.get("head",0)>0 else sorted(available)[0]) if with_special else None
    return {"socket_counts":available,
            "special_gem_id":special_gem_id,
            "special_slot":position,
            "ordinary_gem_ids":list(ordinary_gem_ids),
            SOURCE_IDS_FIELD:list(ids)}


def arrange(rows, plan, need, *, observed_rating_per_ordinary=None,
            effect_bonus_by_slot=None):
    """Return independent physical rows and an explicitly UNADMITTED J preview.

    socket_counts maps chosen physical slots to final gem counts (zero allowed).
    It is a user override, not evidence that a socket can exist in the game.
    ordinary_gem_ids are actual source-observed physical IDs in slot order.
    The existing v101 selector replaces duplicated colors for 240967.
    """
    need(type(rows) is dict and rows, "SOCKET_ROWS_REQUIRED")
    source_mode=(type(plan) is dict and SOURCE_IDS_FIELD in plan)
    need(type(plan) is dict and
         set(plan) in (FIELDS,FIELDS|{SOURCE_IDS_FIELD},
                       FIELDS|{SOURCE_IDS_FIELD,SOCKET_BONUS_FIELD}),
         "SOCKET_PLAN_FIELDS")
    source_ids=None
    if source_mode:
        selected=plan[SOURCE_IDS_FIELD]
        need(type(selected) is list and 1<=len(selected)<=64 and
             all(type(g) is int and g>0 for g in selected) and
             len(set(selected))==len(selected),
             "SOCKET_V221_SOURCE_ITEM_ID_SELECTION_INVALID")
        source_ids=set(selected)
    physical = set(rows) - {"trinket1", "trinket2"}
    counts = plan["socket_counts"]
    need(type(counts) is dict and bool(counts) and
         all(type(slot) is str and slot in physical and
             type(count) is int and 0 <= count <= 16
             for slot, count in counts.items()),
         "SOCKET_COUNTS_PHYSICAL_SLOTS_REQUIRED")
    total = sum(counts.values())
    need(1 <= total <= 64, "SOCKET_TOTAL_INPUT_BOUNDS")
    special = plan["special_gem_id"]
    where = plan["special_slot"]
    ordinary_only=source_mode and special is None and where is None
    need(ordinary_only or
         (type(special) is int and special>0 and
          (special in source_ids if source_mode else special in DIAMONDS) and
          type(where) is str and counts.get(where, 0) >= 1),
         "SOCKET_SINGLE_SPECIAL_GEM_POSITION_REQUIRED")
    ordinary = plan["ordinary_gem_ids"]
    # SOURCE_GEM_COLOR is used only for the existing four-color special
    # effect; it is NOT a restriction on which open socket accepts a gem.
    source_colors = representative.SOURCE_GEM_COLOR
    need(type(ordinary) is list and
         len(ordinary)==total-int(not ordinary_only) and
         all(type(g) is int and g!=special and g not in DIAMONDS and
             (g in source_ids if source_mode else g in source_colors)
             for g in ordinary) and
         (not source_mode or
          source_ids==set(ordinary)|({special} if not ordinary_only else set())) and
         (not ordinary_only or
          (total>=4 and len(set(ordinary[:4]))==4)),
         "SOCKET_ORDINARY_GEMS_SOURCE_OBSERVED_AND_COUNTED")
    need(observed_rating_per_ordinary is None or
         (type(observed_rating_per_ordinary) is int and
          observed_rating_per_ordinary >= 0),
         "SOCKET_OBSERVED_GEM_RATING_INVALID")

    staged = copy.deepcopy(rows)
    apply_source_socket_bonuses(staged,plan,need,
                                effect_bonus_by_slot=effect_bonus_by_slot)
    for slot in physical:
        staged[slot]["options"].pop("gem_id", None)
    cursor = iter(ordinary)
    for slot in sorted(counts):
        chosen = []
        if slot == where and not ordinary_only:
            chosen.append(special)
        chosen.extend(next(cursor) for _ in
                      range(counts[slot] -
                            (1 if slot == where and not ordinary_only else 0)))
        if chosen:
            staged[slot]["options"]["gem_id"] = "/".join(map(str, chosen))

    # Existing Midnight four-color selection is valid ONLY for the
    # historically source-observed colored IDs. A new same-build ordinary
    # gem must not be rewritten into an old-season fallback item ID.
    if (special == 240967 and total - 1 >= 4 and
            all(g in source_colors for g in ordinary)):
        representative.ensure_representative_gem_colors(
            staged, special, need, ordinary_count=total - 1,
            diamond_slot=where, allow_partial=True)
    actual = []
    special_count = 0
    # In the new source-scoped mode, the physical J identity follows
    # sorted socket slots, matching the existing v098 reconciliation.
    # Keep legacy insertion-order receipts BYTE IDENTICAL.
    scan=(staged.items() if not source_mode else
          ((slot,staged[slot]) for slot in sorted(staged)))
    for slot, row in scan:
        tokens = row["options"].get("gem_id", "").split("/")
        for index, token in enumerate(tokens):
            if not token:
                continue
            gem = int(token)
            special_count += gem==special
            if slot == where and index == 0:
                need(gem == special, "SOCKET_SPECIAL_GEM_NOT_EQUIPPED")
            elif gem==special or gem in DIAMONDS:
                need(False, "SOCKET_SECOND_SPECIAL_GEM")
            elif slot in physical:
                actual.append(gem)
    need(special_count==int(not ordinary_only) and
         len(actual)==total-int(not ordinary_only),
         "SOCKET_ACTUAL_PHYSICAL_GEM_COUNT_DRIFT")
    colors = {source_colors[g] for g in actual if g in source_colors}
    complete = special == 240967 and set(
        representative.FOUR_COLOR_GEMS).issubset(colors)
    return staged, {
        "schema": SCHEMA,
        "status": "PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
        "socket_counts": dict(counts),
        "socket_total": total,
        "ordinary_count": len(actual),
        "special_gem_id": special,
        "special_slot": where,
        "ordinary_gem_ids": list(actual),
        **({SOURCE_IDS_FIELD: sorted(source_ids)}
           if source_mode else {}),
        **({SOCKET_BONUS_FIELD:copy.deepcopy(plan[SOCKET_BONUS_FIELD])}
           if SOCKET_BONUS_FIELD in plan else {}),
        "ordinary_colors_observed": sorted(colors),
        "four_colors_physically_present": complete,
        "max_four_color_effect_claimed": False,
        "candidate_J_unadmitted": (
            None if observed_rating_per_ordinary is None else
            len(actual) * observed_rating_per_ordinary),
        "game_socket_applicability_verified": False,
        "highest_quality_gem_ids_verified_for_new_season": False,
        "CHMV_J_source_authenticated": False,
        "environment_ready": False,
        "native_calls": 0,
    }



def replan_final_equipment(*,rows,baseline,plan,scope,metadata,bonus_rows,
                           selected_slots,need,diagnostic=None,
                           effect_bonus_by_slot=None):
    """Rebuild exact final layout, not the installed representative J receipt.

    Caller authenticates installed scope and same-build metadata/review.
    Reuse a measured bonus only on its identical physical variant. New
    candidates use the SAME direct-list contract as environment planning
    (socket type 6, optionally type 26). They are not Native proof. The
    existing selected G delta consumes exact final bare variants, including
    their new bonus_id. A separately authenticated effect-only option can
    coexist with the common direct socket list contract (6 or 6+26),
    not nested, scaling or other competing options.
    Never overwrite competing/redirected options.
    """
    counts={s:n for s,n in plan["socket_counts"].items() if n}
    need(counts==scope["socket_counts"] and
         plan["ordinary_gem_ids"]==scope["ordinary_gem_ids"] and
         plan["special_gem_id"]==scope["special_gem_id"] and
         plan["special_slot"]==scope["special_slot"] and
         plan.get(SOCKET_BONUS_FIELD,{})==scope["source_socket_bonus_by_slot"] and
         set(baseline)==set(rows),
         "FINAL_SOCKET_ORIGINAL_J_LAYOUT_DRIFT")
    staged=copy.deepcopy(rows)
    ids=scope["physical_item_ids_by_slot"]
    prior=scope["source_socket_bonus_by_slot"]
    effects={} if effect_bonus_by_slot is None else effect_bonus_by_slot
    need(type(effects) is dict and set(effects)<=set(selected_slots)
         and set(effects)<=set(staged),"SOCKET_EFFECT_BONUS_SCOPE_DRIFT")
    for s,n in counts.items():
        old=baseline[s]
        need(old["item_id"]==ids[s] and old["ilevel"]==scope["target_ilevel"],
             "FINAL_SOCKET_ORIGINAL_J_ITEM_DRIFT")
        if s in prior:
            need(old["options"].get("bonus_id")==str(prior[s]["bonus_id"]),
                 "FINAL_SOCKET_ORIGINAL_J_BONUS_DRIFT")
    reusable={}
    intrinsic={}
    source_rows=[]
    capacity_rows=[] if diagnostic is not None else None
    for s,row in staged.items():
        if s.startswith("trinket"):
            continue
        opts=row["options"]
        old=baseline[s]
        proof=prior.get(s)
        # Never remove an explicit user's effect/bonus option. Only the
        # old automatically placed bonus on an unchanged ordinary row.
        if (proof is not None and s not in selected_slots and
                row==old and opts.get("bonus_id")==str(proof["bonus_id"])):
            opts.pop("bonus_id")
            reusable[s]=proof
        item=metadata.get(row["item_id"])
        effect=(source_effect_bonus_token(effects[s],item_id=row["item_id"],
                    ilevel=row["ilevel"],need=need) if s in effects else None)
        if effect is not None:
            need(opts.get("bonus_id")==effect and "redirected_base_stats" not in opts,
                 "SOCKET_EFFECT_BONUS_OPTION_CHANGED_OR_CONFLICT")
        # An authenticated, effect-only list does not consume socket capacity.
        # All unknown, mixed, scaling and redirected variants keep the old exclusion.
        safe=(item is not None and "redirected_base_stats" not in opts and
              ("bonus_id" not in opts or effect is not None))
        n=item["intrinsic_socket_count_from_simc_source"] if safe else 0
        if not safe:
            reusable.pop(s,None)
        intrinsic[s]=n
        raw=bonus_rows.get(row["item_id"],[]) if safe else []
        if effect is not None:
            # Keep the common solver's already bounded direct socket list
            # contract, including 6+26; do not allow the same effect list twice.
            raw=[b for b in raw if str(b.get("bonus_id"))!=effect]
        # Retain the common single-list solver for every physical row:
        # the common solver already rejects nested/unknown bonus types and
        # validates exact direct socket rows. Changed variants remain in
        # the existing selected G-delta/Native path, not the old witness.
        source_rows.append({"slot":s,"item_id":row["item_id"],
                            "candidate_bonus_lists":raw})
        if capacity_rows is not None:
            all_source=bonus_rows.get(row["item_id"],[])
            capacity_rows.append({"slot":s,"item_id":row["item_id"],
                "ilevel":row["ilevel"],"original_item_id":old["item_id"],
                "original_socket_count":counts.get(s,0),
                "intrinsic_source_count":item["intrinsic_socket_count_from_simc_source"] if item is not None else None,
                "has_bonus_option":"bonus_id" in opts,
                "has_redirect_option":"redirected_base_stats" in opts,
                "source_candidate_count":len(all_source),
                "pure_candidate_count":sum(b.get("bonus_types")==[6] for b in all_source),
                "prior_bonus_reusable":s in reusable})
    capacity={} if diagnostic is not None else None
    proposed=source_supported_socket_candidate(
        intrinsic_counts=intrinsic,selected_rows=source_rows,
        socket_total=sum(counts.values()),need=need,
        verified_bonus_by_slot=reusable,preferred_counts=counts,
        capacity_by_slot=capacity)
    if diagnostic is not None and proposed["socket_counts"] is None:
        diagnostic.update(requested_socket_total=sum(counts.values()),
            reachable_socket_counts=proposed["reachable_socket_counts"],
            rows=[{**r,"eligible_socket_counts":capacity[r["slot"]]}
                  for r in capacity_rows])
    need(proposed["socket_counts"] is not None,
         "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING")
    new_counts={s:n for s,n in proposed["socket_counts"].items() if n}
    where=plan["special_slot"]
    if plan["special_gem_id"] is not None and where not in new_counts:
        where="head" if "head" in new_counts else sorted(new_counts)[0]
    new_plan={**plan,"socket_counts":new_counts,"special_slot":where}
    new_plan.pop(SOCKET_BONUS_FIELD,None)
    if proposed[SOCKET_BONUS_FIELD]:
        new_plan[SOCKET_BONUS_FIELD]=proposed[SOCKET_BONUS_FIELD]
    final,receipt=arrange(staged,new_plan,need,
                          effect_bonus_by_slot=effects)
    need(receipt["ordinary_gem_ids"]==plan["ordinary_gem_ids"] and
         receipt["special_gem_id"]==plan["special_gem_id"] and
         receipt["socket_total"]==scope["socket_total"],
         "FINAL_SOCKET_J_GEM_IDS_OR_TOTAL_DRIFT")
    return final,new_plan


def reconcile_observed_J(layout, per_gem_rating_by_id, need):
    """Match static J candidate against actual placed ordinary gem IDs.

    Only arithmetic; no independent item quality, source provenance, socket
    legality, or SimC buffed_stats +1 certification is performed here.
    """
    need(type(layout) is dict and layout.get("schema")==SCHEMA and
         layout.get("status")==
         "PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
         "GEM_J_PHYSICAL_LAYOUT_STAGE_REQUIRED")
    ids=layout.get("ordinary_gem_ids")
    counts=layout.get("socket_counts")
    source_ids=layout.get(SOURCE_IDS_FIELD)
    source_mode=source_ids is not None
    need(not source_mode or
         (type(ids) is list and type(source_ids) is list and
          1<=len(source_ids)<=64 and
          all(type(g) is int and g>0 for g in source_ids) and
          len(set(source_ids))==len(source_ids) and
          set(source_ids)==set(ids)|(
              {layout["special_gem_id"]}
              if layout.get("special_gem_id") is not None else set())),
         "GEM_J_V221_SOURCE_ITEM_ID_SELECTION_DRIFT")
    need(type(ids) is list and
         all(type(gem) is int and gem not in DIAMONDS and
             (gem in source_ids if source_mode else
              gem in representative.SOURCE_GEM_COLOR)
             for gem in ids) and
         type(counts) is dict and
         all(type(n) is int and n>=0 for n in counts.values()) and
         layout.get("ordinary_count")==len(ids) and
         layout.get("socket_total")==len(ids)+int(
             layout.get("special_gem_id") is not None) and
         sum(counts.values())==layout.get("socket_total") and
         ((layout.get("special_gem_id") is None and
           layout.get("special_slot") is None and source_mode and
           len(ids)>=4 and len(set(ids[:4]))==4) or
          ((type(layout.get("special_gem_id")) is int and
            layout["special_gem_id"]>0 and
            (layout["special_gem_id"] in source_ids if source_mode
             else layout["special_gem_id"] in DIAMONDS)) and
           type(layout.get("special_slot")) is str and
           counts.get(layout["special_slot"],0)>=1)),
         "GEM_J_LAYOUT_COUNTS_OR_IDS_DRIFT")
    need(type(per_gem_rating_by_id) is dict and
         set(per_gem_rating_by_id)=={str(gem) for gem in ids} and
         all(type(n) is int and 0<n<=10000
             for n in per_gem_rating_by_id.values()),
         "GEM_J_EXACT_PHYSICAL_ITEM_RATINGS_REQUIRED")
    return {
        "status":"PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED",
        "source_layout_schema":SCHEMA,
        "ordinary_count":len(ids),
        "physical_gem_item_ids":list(ids),
        "J_candidate_unadmitted":sum(
            per_gem_rating_by_id[str(gem)] for gem in ids),
        "source_quality_and_applicability_authenticated_here":False,
        "game_socket_legality_verified_here":False,
        "environment_ready":False,
        "native_calls":0,
    }
