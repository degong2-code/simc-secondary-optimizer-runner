"""Optional Addon B explicit talent-only planning and shared campaign lifecycle.

No WCL collection, automatic representative selection, source preparation,
optimizer, web routes, or new worker. Selection consumes exact admitted
conversion cache entries; missing conversions remain visibly unresolved.
"""
from __future__ import annotations
import copy
import pathlib
import json
from functools import partial

import v106_user_session_controller as core
import ssfindout_addon_a_execution as lifecycle
from ssfindout_talent_conversion import Converter, normalized_pairs, canonical, digest

SCHEMA=lifecycle.B_SCHEMA

def plan_candidates(base_request,selected_pairs,*,converter):
    """Plan only user/research-explicit selected builds, using existing v113/v106."""
    from v113_local_web_api import LongRunStartRequest
    core.need(isinstance(converter,Converter),"ADDON_B_CONVERTER_REQUIRED")
    request=LongRunStartRequest.model_validate(base_request)
    core.need(request.current_season_product and request.installed_season_game_build is not None
              and request.installed_manifest_sha256 is not None,"ADDON_B_EXACT_INSTALLED_SEASON_REQUIRED")
    core.need(converter.identity["game_build"]==request.installed_season_game_build
              and converter.identity["source_sha"].startswith(request.revision.lower())
              and pathlib.Path(request.binary).resolve(strict=True)==converter.exe,
              "ADDON_B_CONVERSION_REQUEST_IDENTITY_DRIFT")
    core.need(type(selected_pairs) in (list,tuple) and 1<=len(selected_pairs)<=3,
              "ADDON_B_EXPLICIT_ONE_TO_THREE_BUILDS_REQUIRED")
    base=request.model_dump(mode="json")
    original=core.user_scenario(base["controls"],allow_inherent_variable=True,
                                default_ordinary_combat=True)
    char=original["character"];cls=char["class"];spec=char["spec"]
    seen=set();tokens=set();plans=[]
    for ordinal,raw in enumerate(selected_pairs,1):
        pairs=normalized_pairs(raw)
        sig=digest(canonical(pairs).encode())
        core.need(sig not in seen,"ADDON_B_DUPLICATE_EXACT_BUILD")
        seen.add(sig)
        result=converter.lookup(cls,spec,pairs)
        plan=dict(ordinal=ordinal,mode="talents",locks={},exact_pairs=pairs,
                  exact_build_sha256=sig)
        if result is None:
            plans.append(dict(**plan,status="CONVERSION_PENDING",
                              reason="ADDON_B_EXACT_CONVERSION_REQUIRED"))
            continue
        identity=result["identity"];code=result["talents"]
        core.need(identity["exact_pairs"]==pairs and identity["character_class"]==cls
                  and identity["spec"]==spec,"ADDON_B_CONVERSION_PAIR_DRIFT")
        core.need(code not in tokens,"ADDON_B_DUPLICATE_CONVERTED_CODE")
        tokens.add(code)
        controls=copy.deepcopy(base["controls"]);controls["talents"]=code
        payload=LongRunStartRequest.model_validate({**base,"controls":controls}).model_dump(mode="json")
        expected=copy.deepcopy(original);expected["character"]["talents"]=code
        core.need(core.user_scenario(payload["controls"],allow_inherent_variable=True,
                                     default_ordinary_combat=True)==expected,
                  "ADDON_B_FIXED_USER_INPUT_DRIFT")
        plans.append(dict(**plan,status="PENDING_CORE_SOURCE_VALIDATION",
                          controls=controls,start_request=payload,
                          conversion_key=result["key"],conversion_identity=identity))
    return plans

def create_campaign(folder,base_request,selected_pairs,*,converter,evidence_by_signature=None):
    plans=plan_candidates(base_request,selected_pairs,converter=converter)
    if evidence_by_signature is not None:
        for plan in plans:
            key=plan["exact_build_sha256"]
            core.need(key in evidence_by_signature,"ADDON_B_EVIDENCE_PLAN_DRIFT")
            plan["evidence"]=copy.deepcopy(evidence_by_signature[key])
    return lifecycle._create_campaign(folder,plans,mode="talents",schema=SCHEMA)

advance=partial(lifecycle.advance,schema=SCHEMA)
cancel=partial(lifecycle.cancel,schema=SCHEMA)
campaign_status=partial(lifecycle.campaign_status,schema=SCHEMA)
campaign_current=partial(lifecycle.campaign_current,schema=SCHEMA)
comparison_report=partial(lifecycle.comparison_report,schema=SCHEMA)
read_completed_result=partial(lifecycle.read_completed_result,schema=SCHEMA)

def read_plan(folder):
    """All explicit choices, including unresolved; no core execution."""
    with lifecycle._open(folder,schema=SCHEMA) as db:
        return [dict(ordinal=row["ordinal"],state=row["state"],
                     session_id=row["session_id"],plan=json.loads(row["plan"]))
                for row in db.execute("SELECT * FROM candidates ORDER BY ordinal")]
