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


def iter_control_candidates(base_controls, trinket_ids=None,
                            embellishment_candidates=None, *, mode="joint"):
    """Yield plans for one explicit independent comparison mode.

    trinkets: enumerate pairs, preserve the exact two fixed craft rows.
    embellishments: preserve the ordered fixed trinkets, enumerate craft pairs.
    joint: enumerate both. Default joint preserves the earlier internal API.
    A pool for a fixed dimension is an error, never silently ignored.
    All emitted plans have two selected craft rows; source-dependent inherent
    effects and actual legal total count still require core verification.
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
        core.need(type(rows) is list and len(rows)==2,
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
        core.need(len(rows)>=2,"ADDON_A_TWO_DISTINCT_CRAFT_ROWS_REQUIRED")
        fixed["embellishments"]=[]
    if mode!="embellishments":
        fixed["trinket_ids"]=ids[:2]
    core.user_scenario(fixed,allow_inherent_variable=True,
                       default_ordinary_combat=True)
    ordinal=0
    pairs=(iter((tuple(ids),)) if mode=="embellishments"
           else itertools.combinations(ids,2))
    for pair in pairs:
        selections=(iter((tuple(rows),)) if mode=="trinkets"
                    else itertools.combinations(rows,2))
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
                       "reason":reason,"controls":controls}
            else:
                yield {"ordinal":ordinal,"mode":mode,
                       "status":"PENDING_CORE_SOURCE_VALIDATION",
                       "controls":controls}


def _observed_trinket_limits(sessions_root, request, trinket_ids):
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
    return owner.read_trinket_equipment_limits(
        stage_root=pathlib.Path(sessions_root).expanduser().resolve()/
                   "_fresh_season_sources"/("wago_"+build),
        build=build,item_ids=set(known),crafted_ids=crafted)


def iter_start_requests(base_request, trinket_ids=None, embellishment_candidates=None,
                        *, mode="joint", sessions_root=None):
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
    limits=None
    source_loaded=False
    for candidate in iter_control_candidates(fixed["controls"],trinket_ids,
                                              embellishment_candidates,mode=mode):
        if candidate["status"]!="PENDING_CORE_SOURCE_VALIDATION":
            yield candidate
            continue
        payload=LongRunStartRequest.model_validate(
            {**fixed,"controls":candidate["controls"]}).model_dump(mode="json")
        if sessions_root is not None and not source_loaded:
            limits=_observed_trinket_limits(sessions_root,request,
                                            _trinket_pool(fixed['controls'],trinket_ids,mode))
            source_loaded=True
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
        yield {**candidate,"start_request":payload}
