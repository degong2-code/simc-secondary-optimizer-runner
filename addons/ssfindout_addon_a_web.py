"""Opt-in Addon A web extension on the SAME authenticated LocalJobs app.

Run from the development checkout: python addons/ssfindout_addon_a_web.py
--open-browser. No addon import or asset is needed by the ordinary core
launcher. Browser actions are explicit; no server background scheduler.
"""
from __future__ import annotations

import pathlib
import re
import secrets
import shutil
import sys
from typing import Literal

if __name__=="__main__":
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))

from fastapi import HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, StrictInt, StrictBool

import v113_local_web_api as web
from ssfindout_addon_a_execution import (
    create_campaign, advance, cancel, campaign_status, campaign_current, comparison_report,
    read_completed_result, read_excluded_candidate, DB, _CampaignItemMetadataOwner,
    _AdvanceTiming)

script_path="/assets/addon-a.js"
PREFIX="/api/v1/addon-a"
CAMPAIGN_ID=re.compile(r"[a-f0-9]{32}\Z")


class CreateRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    base_request:web.LongRunStartRequest
    mode:Literal["trinkets","embellishments","joint","consumables"]="joint"
    trinket_ids:list[StrictInt]|None=None
    embellishment_candidates:list[dict]|None=None
    locked_trinket_ids:list[StrictInt]|None=None
    locked_embellishments:list[dict]|None=None
    locked_effect_tokens:list[str]|None=None
    auto_craft_stats:StrictBool=False
    gem_variants:list[dict]|None=None
    potion_tokens:list[str]|None=None


class AdvanceRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    resume:StrictBool=False


class EmptyRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")


def _root(jobs, *, create=False):
    root=jobs.root/"_addon_a_campaigns"
    if root.is_symlink() or (root.exists() and not root.is_dir()):
        raise HTTPException(409,detail={"code":"ADDON_A_CAMPAIGN_ROOT_INVALID"})
    if create:
        root.mkdir(parents=True,exist_ok=True)
    return root


def _folder(jobs,key):
    if not CAMPAIGN_ID.fullmatch(key):
        raise HTTPException(404,detail={"code":"ADDON_A_CAMPAIGN_NOT_FOUND"})
    path=_root(jobs)/key
    if (path.is_symlink() or not path.is_dir() or
        (path/DB).is_symlink() or not (path/DB).is_file()):
        raise HTTPException(404,detail={"code":"ADDON_A_CAMPAIGN_NOT_FOUND"})
    return path


def _safe_view(value):
    # Existing execution checkpoint detail may contain a local exception
    # string. Expose only fixed diagnostic code tokens, not raw paths or
    # exception payloads. Full private records stay in local SQLite.
    if not isinstance(value,dict):return value
    out=dict(value)
    if "detail" in out:
        detail=out["detail"]
        code=detail.split(":") if isinstance(detail,str) else []
        out["detail"]=next((x for x in code if re.fullmatch(
            r"(?:ADDON_A_|V[0-9]+_|CORE_|SIMC_|INHERENT_|TRINKET_|COMBINED_)[A-Z0-9_]{2,120}",x)),
            "ADDON_A_LOCAL_EXECUTION_HELD")
    if "current" in out:out["current"]=_safe_view(out["current"])
    return out


def _call(fn):
    try:return fn()
    except HTTPException:raise
    except Exception as exc:raise web.blocked(exc) from None


def mount(app,jobs):
    """All routes share the existing localhost/token/CSP/workspace middleware."""
    metadata_owner=_CampaignItemMetadataOwner()
    @app.get(script_path)
    def script():
        return FileResponse(pathlib.Path(__file__).with_name("ssfindout_addon_a.js"),
                            media_type="text/javascript")

    @app.get(PREFIX+"/campaigns")
    def campaigns():
        def read():
            root=_root(jobs)
            if not root.is_dir():return {"campaign_ids":[]}
            # No campaign replay or DB scan for the restore menu.
            paths=[p for p in root.iterdir() if CAMPAIGN_ID.fullmatch(p.name)
                   and not p.is_symlink() and p.is_dir()
                   and not (p/DB).is_symlink() and (p/DB).is_file()]
            paths.sort(key=lambda p:(-p.stat().st_mtime,p.name))
            return {"campaign_ids":[p.name for p in paths]}
        return _call(read)

    @app.post(PREFIX+"/campaigns")
    def create(request:CreateRequest):
        def perform():
            root=_root(jobs,create=True)
            key=secrets.token_hex(16)
            folder=root/key
            timing=_AdvanceTiming(folder,True)
            # Only this server-generated fresh directory is eligible for
            # cleanup on a failed creation; no existing campaign is replaced.
            try:
                count=create_campaign(folder,request.base_request.model_dump(mode="json"),
                    request.trinket_ids,request.embellishment_candidates,
                    mode=request.mode,sessions_root=jobs.root,_timing=timing,
                    locked_trinket_ids=request.locked_trinket_ids,
                    locked_embellishments=request.locked_embellishments,
                    locked_effect_tokens=request.locked_effect_tokens,
                    **({"auto_craft_stats":True} if request.auto_craft_stats else {}),
                    **({"gem_variants":request.gem_variants} if request.gem_variants is not None else {}),
                    **({"potion_tokens":request.potion_tokens} if request.potion_tokens is not None else {}))
            except FileExistsError:raise
            except Exception:
                if folder.is_dir() and not folder.is_symlink():shutil.rmtree(folder)
                raise
            result={"campaign_id":key,"planned_count":count,
                    "status":_safe_view(campaign_status(folder))}
            timing.mark("CREATE_STATUS_READY")
            # Ordinal zero is campaign-level, not a candidate or readiness
            # signal. Only append after a successfully committed plan/status.
            timing.record(0,"CAMPAIGN_CREATED",planned_count=count)
            return result
        return _call(perform)

    @app.get(PREFIX+"/campaigns/{key}")
    def status(key:str):
        return _call(lambda:_safe_view(campaign_status(_folder(jobs,key))))

    @app.post(PREFIX+"/campaigns/{key}/advance")
    def step(key:str,request:AdvanceRequest):
        def perform():
            folder=_folder(jobs,key)
            return _safe_view(advance(folder,jobs,resume=request.resume,
                defer_worker_validation=True,check_lane=jobs.shared_calculation_lane,
                measure_timing=True,include_progress=True,_item_metadata_owner=metadata_owner))
        return _call(perform)

    @app.post(PREFIX+"/campaigns/{key}/cancel")
    def stop(key:str,request:EmptyRequest):
        return _call(lambda:_safe_view(cancel(_folder(jobs,key),jobs,_item_metadata_owner=metadata_owner)))

    @app.get(PREFIX+"/campaigns/{key}/comparison")
    def compare(key:str):
        return _call(lambda:comparison_report(_folder(jobs,key)))

    @app.get(PREFIX+"/campaigns/{key}/completed/{ordinal}")
    def completed(key:str,ordinal:int):
        return _call(lambda:read_completed_result(_folder(jobs,key),ordinal))

    @app.get(PREFIX+"/campaigns/{key}/excluded/{ordinal}")
    def excluded(key:str,ordinal:int):
        return _call(lambda:read_excluded_candidate(_folder(jobs,key),ordinal))


if __name__=="__main__":
    web.main(optional_web_extension=sys.modules[__name__])
