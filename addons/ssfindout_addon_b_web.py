"""Explicit combined A+B local extension with shared input and B evidence UI.

Same LocalJobs, token, workspace and A asset. No extra server or background
scheduler. Run from checkout: python addons/ssfindout_addon_b_web.py.
"""
from __future__ import annotations
import pathlib,re,secrets,shutil,sys
if __name__=="__main__":
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
from fastapi import HTTPException
from fastapi.responses import Response
from pydantic import BaseModel,ConfigDict,StrictInt,StrictBool,Field
import v113_local_web_api as web
import ssfindout_addon_a_web as a_web
import ssfindout_addon_b as b
import ssfindout_addon_b_evidence as evidence
import ssfindout_addon_b_wcl as wcl
from ssfindout_addon_b_source import admitted_converter
from ssfindout_talent_conversion import normalized_pairs, InitError
from ssfindout_addon_a_execution import DB, _CampaignItemMetadataOwner

script_path="/assets/addon-b.js"
shared_calculation_lane=True
PREFIX="/api/v1/addon-b"
class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid")
    base_request:web.LongRunStartRequest
    selected_pairs:list[list[tuple[StrictInt,StrictInt]]]=Field(min_length=1,max_length=3)
    evidence_id:str|None=Field(default=None,pattern=r"^[a-f0-9]{64}$")

class PlanSelection(Selection):
    # Explicit consent only; existing cache-only API callers remain unchanged.
    convert_missing:StrictBool=False

def _root(jobs,*,create=False):
    root=jobs.root/"_addon_b_campaigns"
    if root.is_symlink() or (root.exists() and not root.is_dir()):
        raise HTTPException(409,detail={"code":"ADDON_B_CAMPAIGN_ROOT_INVALID"})
    if create:root.mkdir(parents=True,exist_ok=True)
    return root

def _folder(jobs,key):
    if not a_web.CAMPAIGN_ID.fullmatch(key):
        raise HTTPException(404,detail={"code":"ADDON_B_CAMPAIGN_NOT_FOUND"})
    folder=_root(jobs)/key
    if folder.is_symlink() or not folder.is_dir() or (folder/DB).is_symlink() or not (folder/DB).is_file():
        raise HTTPException(404,detail={"code":"ADDON_B_CAMPAIGN_NOT_FOUND"})
    return folder

def _safe_view(value):
    result=a_web._safe_view(value)
    if isinstance(value,dict) and "detail" in value:
        detail=value["detail"]
        if isinstance(detail,str):
            found=re.search(r"\bADDON_B_[A-Z0-9_]{2,100}\b",detail)
            if found:result["detail"]=found[0]
    if isinstance(value,dict) and "current" in value:result["current"]=_safe_view(value["current"])
    return result

def _call(fn):
    try:return fn()
    except HTTPException:raise
    except InitError as exc:
        # Original local CLI output retained in optional evidence directory;
        # no raw filesystem paths or arbitrary exception messages in HTTP.
        raise HTTPException(422,detail={"code":exc.reason}) from None
    except ValueError as exc:
        code=str(exc).split(":",1)[0]
        if re.fullmatch(r"(?:ADDON_B_|TRAIT_|OBSERVED_|CONVERSION_|SIMC_|V229_)[A-Z0-9_]{2,100}",code):
            raise HTTPException(422,detail={"code":code}) from None
        raise web.blocked(exc) from None
    except Exception as exc:raise web.blocked(exc) from None

def _selection(request):
    rows=[normalized_pairs(p) for p in request.selected_pairs]
    if len({tuple(map(tuple,p)) for p in rows})!=len(rows):
        raise HTTPException(422,detail={"code":"ADDON_B_DUPLICATE_EXACT_BUILD"})
    return rows

def _public_plan(row):
    p=row["plan"]
    # Full fixed snapshot stays in the checkpoint. No binary/local paths.
    return dict(ordinal=row["ordinal"],state=row["state"],session_id=row["session_id"],
                exact_build_sha256=p["exact_build_sha256"],exact_pairs=p["exact_pairs"],
                **({"evidence":p["evidence"]} if "evidence" in p else {}),
                **({"talents":p["controls"]["talents"],"conversion_key":p["conversion_key"],
                    "native_budget":p["start_request"]["max_native_calls"],
                    "combat":{k:p["controls"][k] for k in ("targets","duration_seconds")}}
                   if "start_request" in p else {"reason":p["reason"]}))

def _convert_rows(jobs,c,request,rows):
    char=request.base_request.controls
    results=[]
    for pairs in rows:
        # Explicit conversion only. Preserve successful entries if a
        # later candidate fails. No repeated init for a cache hit.
        result=c.lookup(char["class"],char["spec"],pairs)
        if result is None:
            root=jobs.root/"_addon_b_sources"/"conversion_evidence"
            root.mkdir(parents=True,exist_ok=True)
            result=c.convert(char["class"],char["spec"],pairs,
                             evidence_dir=root/secrets.token_hex(16))
        results.append({"key":result["key"],"talents":result["talents"],"exact_pairs":pairs})
    return {"conversions":results,"counters":dict(c.counters),"new_dps_native_calls":0}

def mount(app,jobs):
    a_web.mount(app,jobs)
    metadata_owner=_CampaignItemMetadataOwner()
    updater=app.state.simc_updates
    @app.get(script_path)
    def script():
        root=pathlib.Path(__file__).parent
        # Existing v113 supports a single optional asset; preserve exact A
        # behavior and append B as a separate listener, no inline code/CSP change.
        return Response((root/"ssfindout_addon_a.js").read_text("utf8")+"\n"+
                        (root/"ssfindout_addon_b.js").read_text("utf8"),
                        media_type="text/javascript")

    @app.post(PREFIX+"/wcl/scope")
    def wcl_scope(request:wcl.Scope):
        return _call(lambda:wcl.season_scope(jobs,request))
    @app.post(PREFIX+"/wcl/collect")
    def wcl_collect(request:wcl.Collect):
        def perform():
            jobs.assert_calculation_idle()
            return wcl.collect(jobs,updater,request)
        return _call(perform)

    @app.post(PREFIX+"/evidence")
    def import_evidence(request:evidence.Evidence):
        return _call(lambda:evidence.save(jobs,request))
    @app.get(PREFIX+"/evidence")
    def list_evidence():
        return _call(lambda:{"evidence_ids":evidence.list_ids(jobs)})
    @app.get(PREFIX+"/evidence/{key}")
    def get_evidence(key:str):
        return _call(lambda:evidence.get(jobs,key))

    @app.post(PREFIX+"/convert")
    def convert(request:Selection):
        def perform():
            rows=_selection(request)
            bound=evidence.bind(jobs,request.evidence_id,request.base_request,rows)
            jobs.assert_calculation_idle()
            c=admitted_converter(jobs,updater,request.base_request)
            if bound is not None:
                from ssfindout_talent_conversion import need
                need(all(r["source_revision"]==c.identity["source_sha"] for r in bound.values()),
                     "ADDON_B_EVIDENCE_SCOPE_MISMATCH")
            return _convert_rows(jobs,c,request,rows)
        return _call(perform)

    @app.get(PREFIX+"/campaigns")
    def list_campaigns():
        def perform():
            root=_root(jobs)
            return {"campaign_ids":sorted(p.name for p in root.iterdir()
                  if a_web.CAMPAIGN_ID.fullmatch(p.name) and not p.is_symlink()
                  and p.is_dir() and (p/DB).is_file() and not (p/DB).is_symlink())
                    if root.is_dir() else []}
        return _call(perform)

    @app.post(PREFIX+"/campaigns")
    def create(request:PlanSelection):
        def perform():
            pairs=_selection(request)
            bound=evidence.bind(jobs,request.evidence_id,request.base_request,pairs)
            c=admitted_converter(jobs,updater,request.base_request)
            if bound is not None:
                from ssfindout_talent_conversion import need
                need(all(r["source_revision"]==c.identity["source_sha"] for r in bound.values()),
                     "ADDON_B_EVIDENCE_SCOPE_MISMATCH")
            conversion=None
            if request.convert_missing:
                jobs.assert_calculation_idle()
                # Use the same admitted converter; cache hits never initialize SimC.
                # Fail before creating a campaign; completed conversions remain cached.
                conversion=_convert_rows(jobs,c,request,pairs)
            key=secrets.token_hex(16);folder=_root(jobs,create=True)/key
            try:
                count=b.create_campaign(folder,request.base_request.model_dump(mode="json"),pairs,converter=c,
                                        evidence_by_signature=bound)
            except FileExistsError:raise
            except Exception:
                if folder.is_dir() and not folder.is_symlink():shutil.rmtree(folder)
                raise
            return {"campaign_id":key,"planned_count":count,"status":_safe_view(b.campaign_status(folder)),
                    "plan":[_public_plan(p) for p in b.read_plan(folder)],
                    **({"conversion":conversion} if conversion is not None else {})}
        return _call(perform)

    @app.get(PREFIX+"/campaigns/{key}")
    def status(key:str):return _call(lambda:_safe_view(b.campaign_status(_folder(jobs,key))))
    @app.get(PREFIX+"/campaigns/{key}/plan")
    def plan(key:str):return _call(lambda:{"plan":[_public_plan(p) for p in b.read_plan(_folder(jobs,key))]})
    @app.post(PREFIX+"/campaigns/{key}/advance")
    def advance(key:str,request:a_web.AdvanceRequest):
        def perform():
            folder=_folder(jobs,key);current=b.campaign_current(folder)
            jobs.assert_calculation_idle(except_session=current["session_id"] if current else None)
            return _safe_view(b.advance(folder,jobs,resume=request.resume,_item_metadata_owner=metadata_owner))
        return _call(perform)
    @app.post(PREFIX+"/campaigns/{key}/cancel")
    def cancel(key:str,request:a_web.EmptyRequest):
        return _call(lambda:_safe_view(b.cancel(_folder(jobs,key),jobs,_item_metadata_owner=metadata_owner)))
    @app.get(PREFIX+"/campaigns/{key}/comparison")
    def compare(key:str):return _call(lambda:b.comparison_report(_folder(jobs,key)))
    @app.get(PREFIX+"/campaigns/{key}/completed/{ordinal}")
    def completed(key:str,ordinal:int):
        def perform():
            saved=b.read_completed_result(_folder(jobs,key),ordinal)
            # Preserve full core result and candidate identity, not local paths.
            p=saved.pop("plan")
            saved["candidate"]={"exact_pairs":p["exact_pairs"],"conversion_key":p["conversion_key"],
                                "talents":p["controls"]["talents"],
                                **({"evidence":p["evidence"]} if "evidence" in p else {})}
            return saved
        return _call(perform)

if __name__=="__main__":web.main(optional_web_extension=sys.modules[__name__])
