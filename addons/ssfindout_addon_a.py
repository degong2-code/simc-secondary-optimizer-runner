"""Addon A: bounded-scope exhaustive control combinations, not a DPS engine.

Only Python control planning. No environment load, Native, budget prediction,
API launch, or source admission here. The existing core must authenticate
each surviving scenario (including installed physical item and trinket limits)
before its normal independent CHMV optimization. Not in the core package.
"""
from __future__ import annotations

import copy
import itertools

import v106_user_session_controller as core


def iter_control_candidates(base_controls, trinket_ids, embellishment_candidates):
    """Yield syntactically valid plans and explicit structural conflicts.

    The supplied trinket pool represents distinct item IDs, not variants.
    Unordered distinct pairs are emitted in stable first-seen input order
    (slot order is fixed for this enumeration; swapped-slot performance has
    NOT been established equivalent). Each craft is an exact core gear row.
    User-approved Addon A scope: exactly TWO selected craft rows. No 0/1
    comparison mode. Existing base embellishments are replaced, not pinned.
    Inherent effects in fixed special gear/trinkets still count in the core;
    two selected rows are not a claim of actual legal total equipment effects.
    Unchanged controls are deep-copied, including manual T, modules and PI.
    Source-dependent legality, actual G/J/F/O/L/E/R and session/cache keys
    remain exclusively the core's responsibility. Results are lazy.
    """
    core.need(type(base_controls) is dict, "ADDON_A_CONTROL_OBJECT_REQUIRED")
    core.need(type(trinket_ids) is list and all(type(i) is int and i>0
              for i in trinket_ids), "ADDON_A_EXACT_TRINKET_IDS_REQUIRED")
    ids=list(dict.fromkeys(trinket_ids))
    core.need(len(ids)>=2, "ADDON_A_TWO_DISTINCT_TRINKETS_REQUIRED")
    core.need(type(embellishment_candidates) is list,
              "ADDON_A_EXACT_CRAFT_ROWS_REQUIRED")
    # Validate fixed fields and candidate syntax once, with the real current
    # control parser. Exact source verification is intentionally deferred.
    fixed=copy.deepcopy(base_controls)
    fixed["trinket_ids"]=ids[:2]
    fixed["embellishments"]=[]
    core.user_scenario(fixed,allow_inherent_variable=True,
                       default_ordinary_combat=True)
    rows=[];seen=set()
    for raw in embellishment_candidates:
        row=core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                         allow_inherent_variable=True)[0]
        key=core.canonical(row)
        if key not in seen:
            seen.add(key);rows.append(row)
    core.need(len(rows)>=2,"ADDON_A_TWO_DISTINCT_CRAFT_ROWS_REQUIRED")
    ordinal=0
    for pair in itertools.combinations(ids,2):
        for selected in itertools.combinations(rows,2):
            ordinal+=1
            controls=copy.deepcopy(fixed)
            controls["trinket_ids"]=list(pair)
            controls["embellishments"]=copy.deepcopy(list(selected))
            try:
                core.user_scenario(controls,allow_inherent_variable=True,
                                   default_ordinary_combat=True)
            except core.SessionBlocked as exc:
                # Only existing combination-dependent structural errors
                # are ordinary exclusions. Unexpected parser errors stop.
                reason=str(exc)
                if reason not in ("V106_DUPLICATE_SELECTED_GEAR_SLOT",
                                  "V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"):
                    raise
                yield {"ordinal":ordinal,"status":"STRUCTURAL_CONFLICT",
                       "reason":reason,"controls":controls}
            else:
                yield {"ordinal":ordinal,
                       "status":"PENDING_CORE_SOURCE_VALIDATION",
                       "controls":controls}


def iter_start_requests(base_request, trinket_ids, embellishment_candidates):
    """Build exact existing v113 request payloads; no HTTP or worker launch.

    Base request is an ordinary current-season LongRunStartRequest. Only
    candidate controls change; the exact binary, environment SHA, physical
    consumables, runtime budget and all other outer fields remain the same.
    Source-dependent validation remains pending. Call the existing core start
    path only in an explicitly authorized execution step, not planning.
    """
    from v113_local_web_api import LongRunStartRequest

    request=LongRunStartRequest.model_validate(base_request)
    core.need(request.current_season_product and
              request.installed_season_game_build is not None and
              request.installed_manifest_sha256 is not None,
              "ADDON_A_EXACT_INSTALLED_SEASON_REQUIRED")
    fixed=request.model_dump(mode="json")
    for candidate in iter_control_candidates(fixed["controls"],trinket_ids,
                                              embellishment_candidates):
        if candidate["status"]!="PENDING_CORE_SOURCE_VALIDATION":
            yield candidate
            continue
        payload=LongRunStartRequest.model_validate(
            {**fixed,"controls":candidate["controls"]}).model_dump(mode="json")
        yield {**candidate,"start_request":payload}
