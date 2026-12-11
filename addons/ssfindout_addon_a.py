"""Addon A: bounded-scope exhaustive control combinations, not a DPS engine.

Only Python control planning and optional existing read-only source reuse.
No Native, budget prediction, API launch, or source admission here. The existing core must authenticate
each surviving scenario (including installed physical item and trinket limits)
before its normal independent CHMV optimization. Not in the core package.
"""
from __future__ import annotations

import copy
import itertools

import v106_user_session_controller as core


MODES=("trinkets","embellishments","joint")


def _trinket_pool(base_controls,trinket_ids,mode):
    core.need(mode in MODES,"ADDON_A_UNKNOWN_MODE")
    if mode=="embellishments":
        core.need(trinket_ids is None,"ADDON_A_FIXED_TRINKETS_NO_POOL")
        ids=base_controls.get("trinket_ids")
    else:
        ids=trinket_ids
    core.need(type(ids) is list and all(type(i) is int and i>0 for i in ids),
              "ADDON_A_EXACT_TRINKET_IDS_REQUIRED")
    if mode=="embellishments":
        core.need(len(ids)==2 and len(set(ids))==2,
                  "ADDON_A_TWO_FIXED_DISTINCT_TRINKETS_REQUIRED")
        return list(ids)
    ids=list(dict.fromkeys(ids))
    core.need(len(ids)>=2,"ADDON_A_TWO_DISTINCT_TRINKETS_REQUIRED")
    return ids


def _pin_indices(pool,pins,key,code):
    """Exact inclusion constraints on the already selected candidate pool."""
    keys=[key(x) for x in pool]
    pinned=[key(x) for x in pins]
    core.need(len(pinned)<=2 and len(set(pinned))==len(pinned),code+"_INVALID")
    core.need(all(k in keys for k in pinned),code+"_NOT_IN_POOL")
    return tuple(i for i,k in enumerate(keys) if k in pinned)


def _choose_with_pins(pool,n,pinned):
    # Construct only requested subsets, not a full cross-product then filter.
    if n<len(pinned) or n>len(pool):
        return
    if not pinned:
        yield from itertools.combinations(pool,n)
        return
    required=set(pinned)
    remaining=(i for i in range(len(pool)) if i not in required)
    for extra in itertools.combinations(remaining,n-len(pinned)):
        yield tuple(pool[i] for i in sorted((*pinned,*extra)))


def iter_control_candidates(base_controls, trinket_ids=None,
                            embellishment_candidates=None, *, mode="joint",
                            locked_trinket_ids=None, locked_embellishments=None,
                            _source_counts=None):
    """Yield plans for one explicit independent comparison mode.

    trinkets: enumerate pairs, preserve the exact two fixed craft rows.
    embellishments: preserve the ordered fixed trinkets, enumerate craft pairs.
    joint: enumerate both. Default joint preserves the earlier internal API.
    A pool for a fixed dimension is an error, never silently ignored.
    Default source-free scope remains two selected craft rows. The internal
    source-backed caller may add smaller physical-row selections ONLY for
    positively observed inherent effects; actual legal total is core-owned.
    Optional locked IDs/physical craft rows are inclusion constraints, not
    new gear or slot assignments. Zero/one/two locks are allowed, each must
    already belong to the corresponding pool or fixed selection. Inherent
    fixed effects still consume slots; a smaller selection cannot drop a lock.
    Unordered distinct pairs use stable first-seen slot order; reversed
    trinket-slot performance is not established equivalent. Fixed selections
    are copied without normalization, reordering, or implicit substitutions.
    """
    core.need(type(base_controls) is dict,"ADDON_A_CONTROL_OBJECT_REQUIRED")
    ids=_trinket_pool(base_controls,trinket_ids,mode)
    fixed=copy.deepcopy(base_controls)
    if mode=="trinkets":
        core.need(embellishment_candidates is None,"ADDON_A_FIXED_CRAFTS_NO_POOL")
        rows=fixed.get("embellishments")
        core.need(type(rows) is list and
                  (len(rows)==2 or (_source_counts is not None and len(rows)<2)),
                  "ADDON_A_TWO_FIXED_CRAFT_ROWS_REQUIRED")
        core.validated_selected_gear(rows,"crafted",2,allow_inherent_variable=True)
    else:
        core.need(type(embellishment_candidates) is list,
                  "ADDON_A_EXACT_CRAFT_ROWS_REQUIRED")
        rows=[];seen=set()
        for raw in embellishment_candidates:
            row=core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                             allow_inherent_variable=True)[0]
            key=core.canonical(row)
            if key not in seen:
                seen.add(key);rows.append(row)
        core.need(len(rows)>=2 or _source_counts is not None,
                  "ADDON_A_TWO_DISTINCT_CRAFT_ROWS_REQUIRED")
        fixed["embellishments"]=[]
    locked_ids=[] if locked_trinket_ids is None else locked_trinket_ids
    core.need(type(locked_ids) is list and all(type(i) is int and i>0 for i in locked_ids),
              "ADDON_A_LOCKED_TRINKETS_INVALID")
    t_pins=_pin_indices(ids,locked_ids,lambda x:x,"ADDON_A_LOCKED_TRINKETS")
    locked_rows=[] if locked_embellishments is None else locked_embellishments
    core.need(type(locked_rows) is list and len(locked_rows)<=2,
              "ADDON_A_LOCKED_EMBELLISHMENTS_INVALID")
    normalized_locks=[core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                   allow_inherent_variable=True)[0] for raw in locked_rows]
    # Fixed rows remain untouched; canonical normalized keys identify locks.
    def row_key(raw):
        return core.canonical(core.validated_selected_gear([copy.deepcopy(raw)],
                     "crafted",2,allow_inherent_variable=True)[0])
    e_pins=_pin_indices(rows,normalized_locks,row_key,"ADDON_A_LOCKED_EMBELLISHMENTS")
    locks={"trinket_ids":[ids[i] for i in t_pins],
           "embellishments":[copy.deepcopy(rows[i]) for i in e_pins]}
    if mode!="embellishments":
        fixed["trinket_ids"]=ids[:2]
    core.user_scenario(fixed,allow_inherent_variable=True,
                       default_ordinary_combat=True)
    ordinal=0
    pairs=(iter((tuple(ids),)) if mode=="embellishments"
           else _choose_with_pins(ids,2,t_pins))
    for pair in pairs:
        counts=(2,) if _source_counts is None else _source_counts(pair)
        selections=(iter((tuple(rows),)) if mode=="trinkets"
                    else itertools.chain.from_iterable(
                        _choose_with_pins(rows,n,e_pins) for n in counts))
        for selected in selections:
            ordinal+=1
            controls=copy.deepcopy(fixed)
            controls["trinket_ids"]=list(pair)
            controls["embellishments"]=copy.deepcopy(list(selected))
            try:
                core.user_scenario(controls,allow_inherent_variable=True,
                                   default_ordinary_combat=True)
            except core.SessionBlocked as exc:
                reason=str(exc)
                if reason not in ("V106_DUPLICATE_SELECTED_GEAR_SLOT",
                                  "V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"):
                    raise
                yield {"ordinal":ordinal,"mode":mode,"status":"STRUCTURAL_CONFLICT",
                       "reason":reason,"controls":controls,"locks":copy.deepcopy(locks)}
            else:
                yield {"ordinal":ordinal,"mode":mode,
                       "status":"PENDING_CORE_SOURCE_VALIDATION",
                       "controls":controls,"locks":copy.deepcopy(locks)}
    core.need(ordinal>0,"ADDON_A_EXACT_TWO_SOURCE_OR_POOL_PENDING")


def _observed_sources(sessions_root, request, trinket_ids):
    """Reuse the exact installed catalog and sealed limit reader once.

    Only original catalog trinkets are checked in this narrow first pass.
    Refreshed/manual/unknown items and absent observations remain pending.
    This is not full v098 admission or a new authority.
    """
    import pathlib
    import v216_environment_build_coordinator as owner

    build=request.installed_season_game_build
    matched=owner.find_verified_installed_season_environment(
        sessions_root,request.controls["ilevel"],expected_game_build=build,
        expected_installed_manifest_sha256=request.installed_manifest_sha256,
        exact_catalog_documents=True)
    if matched is None:
        return None
    _,catalog=matched
    ids=set(trinket_ids)
    known={r["item_id"]:r for group in catalog["catalog"]["gear"]["slot_groups"].values()
           for r in group if r["item_id"] in ids and r["category"]=="trinket"}
    crafted={i for i,r in known.items() if
        {"crafted_fixed_gear","selectable_stat_craft"}.intersection(
            set(r.get("source_kinds",[]))|
            {e.get("source") for e in r.get("source_evidence",[])})}
    limits=owner.read_trinket_equipment_limits(
        stage_root=pathlib.Path(sessions_root).expanduser().resolve()/
                   "_fresh_season_sources"/("wago_"+build),
        build=build,item_ids=set(known),crafted_ids=crafted)
    indexed={r["item_id"]:r for group in catalog["catalog"]["gear"]["slot_groups"].values()
             for r in group}
    return {"indexed":indexed,"limits":limits}


def _positive_total(user,sources):
    """Core's observed count, not an assertion that missing effects are zero.

    Original catalog and positive sealed trinket observations only. Unresolved
    special/craft input is held by the existing validator. The existing core
    performs full admission, including refreshed rows and the maximum cap.
    """
    from v101_common_representative_equipment import validate_combined_inherent_embellishments
    return validate_combined_inherent_embellishments(
        user,sources["indexed"],core.need,trinket_limits=sources["limits"])


def _inherited_count(controls,pair,sources):
    if sources is None:
        return None
    user=core.user_scenario({**controls,"trinket_ids":list(pair),"embellishments":[]},
                            allow_inherent_variable=True,default_ordinary_combat=True)
    try:
        return _positive_total(user,sources)
    except core.SessionBlocked:
        # A base subset cannot authorize smaller rows when its positive
        # evidence is invalid or unresolved. Full candidates use core below.
        return None


def verify_smaller_exact_two(sessions_root,request):
    """Recheck positive evidence for fewer than two explicit rows locally.
    Call only on this narrow addon extension, never on ordinary core starts.
    """
    user=core.user_scenario(request.controls,allow_inherent_variable=True,
                            default_ordinary_combat=True)
    if len(user["embellishments"])==2:
        return
    sources=_observed_sources(sessions_root,request,request.controls["trinket_ids"])
    core.need(sources is not None and _positive_total(user,sources)==2,
              "ADDON_A_EXACT_TWO_EFFECT_SOURCE_PENDING")


def iter_start_requests(base_request, trinket_ids=None, embellishment_candidates=None,
                        *, mode="joint", sessions_root=None,
                        locked_trinket_ids=None, locked_embellishments=None):
    """Build exact existing v113 request payloads; no HTTP or worker launch.

    Base request is an ordinary current-season LongRunStartRequest. Only
    candidate controls change; the exact binary, environment SHA, physical
    consumables, runtime budget and all other outer fields remain the same.
    Optional sessions_root enables read-only reuse of existing sealed trinket
    limit observations. The existing combined-limit validator checks a subset
    of positive source constraints, never admits a full scenario. Missing
    evidence is not zero/unlimited. Call core start only at execution time.
    """
    from v113_local_web_api import LongRunStartRequest

    request=LongRunStartRequest.model_validate(base_request)
    core.need(request.current_season_product and
              request.installed_season_game_build is not None and
              request.installed_manifest_sha256 is not None,
              "ADDON_A_EXACT_INSTALLED_SEASON_REQUIRED")
    fixed=request.model_dump(mode="json")
    sources=None
    source_loaded=sessions_root is not None
    if source_loaded:
        sources=_observed_sources(sessions_root,request,
                                  _trinket_pool(fixed["controls"],trinket_ids,mode))
    limits=None if sources is None else sources["limits"]
    def counts(pair):
        inherited=_inherited_count(fixed["controls"],pair,sources)
        # Do not enumerate speculative zero/one-effect scenarios. Add a
        # smaller physical-row count only on positive source evidence.
        return (2,2-inherited) if inherited in (1,2) else (2,)
    for candidate in iter_control_candidates(fixed["controls"],trinket_ids,
            embellishment_candidates,mode=mode,
            locked_trinket_ids=locked_trinket_ids,
            locked_embellishments=locked_embellishments,
            _source_counts=counts if source_loaded else None):
        if candidate["status"]!="PENDING_CORE_SOURCE_VALIDATION":
            yield candidate
            continue
        payload=LongRunStartRequest.model_validate(
            {**fixed,"controls":candidate["controls"]}).model_dump(mode="json")
        small=len(payload["controls"]["embellishments"])<2
        if source_loaded:
            pair=payload["controls"]["trinket_ids"]
            observed={i:limits[i] for i in pair if limits is not None and i in limits}
            source_check={"status":("EXACT_INSTALL_NOT_FOUND" if limits is None
                                    else "OBSERVED_TRINKET_LIMIT_SUBSET"),
                          "observed_limit_item_ids":list(observed)}
            if observed:
                # Apply only positive trinket restrictions and explicitly
                # added craft effects. Omitting unresolved additional effects
                # in this lower-bound check cannot authorize admission. The
                # exact untouched full request still goes to v098/v101.
                import v101_common_representative_equipment as common
                user=core.user_scenario(payload["controls"],allow_inherent_variable=True,
                                        default_ordinary_combat=True)
                subset={**user,"special_items":[],
                        "embellishments":[r for r in user["embellishments"]
                                          if "embellishment" in r["options"]]}
                try:
                    common.validate_combined_inherent_embellishments(
                        subset,{},core.need,trinket_limits=observed)
                except core.SessionBlocked as exc:
                    reason=str(exc)
                    if reason not in ("V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                                      "V106_INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
                                      "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
                        raise
                    yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT",
                           "reason":reason,"source_check":source_check}
                    continue
            candidate={**candidate,"source_check":source_check}
            if small:
                user=core.user_scenario(payload["controls"],allow_inherent_variable=True,
                                        default_ordinary_combat=True)
                try:
                    count=None if sources is None else _positive_total(user,sources)
                except core.SessionBlocked as exc:
                    reason=str(exc)
                    if reason in ("V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                                  "V106_INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
                                  "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
                        yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT","reason":reason}
                        continue
                    count=None
                if count!=2:
                    yield {**candidate,"status":"EXACT_TWO_SOURCE_PENDING",
                           "reason":"ADDON_A_EXACT_TWO_EFFECT_SOURCE_PENDING"}
                    continue
                candidate={**candidate,"source_check":{**source_check,
                    "positive_total_embellishment_count":2}}
        yield {**candidate,"start_request":payload}
