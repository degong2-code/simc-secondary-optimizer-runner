"""Independent Addon A sequential campaign checkpoint, using existing LocalJobs.

No solver, budget/effect calculation, parallel worker manager or web route.
One explicit advance at a time. The core owns all source preparation, actual
execution, Native receipts, cache and resume. SQLite is only an addon-local
queue/checkpoint (stdlib, one row per candidate, no raw Native duplication).
"""
from __future__ import annotations

import contextlib
import copy
import json
import pathlib
import re
import sqlite3

import v106_user_session_controller as core
from ssfindout_addon_a import iter_start_requests

TERMINAL={"BUDGET_EXHAUSTED","NO_NEW_FEASIBLE_POLICY_CANDIDATE"}
PAUSED={"PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
        "PAUSED_INVOCATION_NATIVE_BUDGET","PAUSED_CACHE_ONLY"}
DB="campaign.sqlite3"
# Exact positive physical constraints emitted by v101 via v098.need and
# v113.blocked. Not a list of all possible 422s. Missing/ambiguous evidence,
# source drift, build mismatch, budget/static preparation and launch errors
# are deliberately NOT exclusions.
PREPARE_PHYSICAL_CONFLICTS=frozenset((
    "TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
    "INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
    "COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED",
))


def _prepare_conflict(exc):
    from fastapi import HTTPException
    if (isinstance(exc,HTTPException) and exc.status_code==422 and
            type(exc.detail) is dict and set(exc.detail)=={"code"} and
            type(exc.detail["code"]) is str and
            exc.detail["code"] in PREPARE_PHYSICAL_CONFLICTS):
        return exc.detail["code"]
    return None


def _json(value):
    return core.canonical(value)


@contextlib.contextmanager
def _open(folder):
    folder=pathlib.Path(folder).resolve(strict=True)
    with core.worker_lock(folder):
        path=folder/DB
        core.need(path.is_file() and not path.is_symlink(),"ADDON_A_CAMPAIGN_REQUIRED")
        db=sqlite3.connect(path)
        db.row_factory=sqlite3.Row
        try:
            yield db
        finally:
            db.close()


def create_campaign(folder, base_request, trinket_ids=None,
                    embellishment_candidates=None, *, mode="joint", sessions_root=None):
    """Explicit local creation, lazy plan consumption, no preparation/Native."""
    folder=pathlib.Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    with core.worker_lock(folder):
        db=sqlite3.connect(folder/DB)
        try:
            db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.execute("""CREATE TABLE candidates (
                ordinal INTEGER PRIMARY KEY, plan TEXT NOT NULL,
                state TEXT NOT NULL, session_id TEXT, detail TEXT, result TEXT,
                effective_user TEXT)""")
            n=0
            for plan in iter_start_requests(base_request,trinket_ids,
                    embellishment_candidates,mode=mode,sessions_root=sessions_root):
                n+=1
                core.need(plan["ordinal"]==n,"ADDON_A_PLAN_ORDINAL_DRIFT")
                state=("PENDING" if "start_request" in plan else "EXCLUDED")
                db.execute("INSERT INTO candidates VALUES (?,?,?,NULL,NULL,NULL,NULL)",
                           (n,_json(plan),state))
            core.need(n>0,"ADDON_A_EMPTY_CAMPAIGN")
            db.executemany("INSERT INTO meta VALUES (?,?)",[
                ("schema","addon_a_campaign_v2"),("mode",mode),
                ("count",str(n)),("paused","0"),("cursor","1")])
            db.commit()
        finally:
            db.close()
    return n


def _set(db, ordinal, state, *, sid=None, detail=None, result=None):
    db.execute("""UPDATE candidates SET state=?, session_id=COALESCE(?,session_id),
                 detail=?, result=COALESCE(?,result) WHERE ordinal=?""",
               (state,sid,detail,_json(result) if result is not None else None,ordinal))
    if state in ("COMPLETE","EXCLUDED"):
        db.execute("UPDATE meta SET value=? WHERE key='cursor'",(str(ordinal+1),))
    db.commit()


def _current(db):
    meta=dict(db.execute("SELECT key,value FROM meta"))
    core.need(meta.get("schema")=="addon_a_campaign_v2","ADDON_A_CAMPAIGN_SCHEMA")
    cursor=int(meta["cursor"])
    return db.execute("""SELECT * FROM candidates WHERE ordinal>=? AND state NOT IN
                      ('COMPLETE','EXCLUDED') ORDER BY ordinal LIMIT 1""",
                      (cursor,)).fetchone()


def _finished(db):
    observed=db.execute("SELECT 1 FROM candidates WHERE state='COMPLETE' LIMIT 1").fetchone()
    return {"state":"COMPLETE" if observed else "NO_ELIGIBLE_CANDIDATES"}


def _view(row,state=None):
    return {"ordinal":row["ordinal"],"state":state or row["state"],
            "session_id":row["session_id"],
            **({"detail":row["detail"]} if row["detail"] and
               state in (None,"HELD","CAMPAIGN_PAUSED") else {})}


def _session(jobs,row):
    sid=row["session_id"]
    core.need(type(sid) is str and re.fullmatch(r"[a-f0-9]{20}",sid) is not None,
              "ADDON_A_CORE_SESSION_REQUIRED")
    return jobs.folder(sid)


def _prepared_input(jobs, sid, request):
    """Reuse the existing core saved-input reader once after preparation.

    Allow only the core's documented effective default resolution. Do not
    select alternative consumables, gear, talent codes or a budget here.
    Missing optional display metadata does not establish a conflict.
    """
    saved=jobs.inputs(jobs.folder(sid))
    actual=saved["user"]
    expected=core.user_scenario(request.controls,allow_inherent_variable=True,
                                default_ordinary_combat=True)
    if not (request.controls.get("talents") or "").strip():
        # Existing v113 owns the source-resolved default talent code.
        code=actual["character"]["talents"]
        core.need(type(code) is str and bool(code.strip()),
                  "ADDON_A_CORE_DEFAULT_TALENTS_MISSING")
        expected["character"]["talents"]=code
    rows=actual["embellishments"]
    core.need(len(rows)==len(expected["embellishments"]),
              "ADDON_A_CORE_PREPARED_INPUT_DRIFT")
    for e,a in zip(expected["embellishments"],rows):
        if "ilevel" not in e:
            level=a.get("ilevel")
            core.need(type(level) is int and 1<=level<=1000,
                      "ADDON_A_CORE_DEFAULT_CRAFT_LEVEL_MISSING")
            e["ilevel"]=level
    core.need(saved.get("session_id")==sid and
              saved.get("current_season_product") is True and
              saved.get("installed_season_game_build")==request.installed_season_game_build and
              saved.get("installed_manifest_sha256")==request.installed_manifest_sha256 and
              str(saved.get("revision","")).lower()==request.revision.lower() and
              actual==expected,"ADDON_A_CORE_PREPARED_INPUT_DRIFT")
    oils=saved.get("verified_oil_item_ids_by_hand")
    core.need(type(oils) is dict and set(oils)==set(actual["oil_hands"]) and
              (not request.selected_oil_item_ids_by_hand or
               oils==request.selected_oil_item_ids_by_hand),
              "ADDON_A_CORE_PREPARED_OIL_DRIFT")
    variant=saved.get("verified_user_variant")
    if type(variant) is dict:
        for field,requested in (("socket_total",request.user_socket_total),
                                ("special_gem_id",request.user_special_gem_id),
                                ("flask_item_id",request.selected_flask_item_id)):
            if requested is not None and variant.get(field) is not None:
                core.need(variant[field]==requested,"ADDON_A_CORE_PREPARED_VARIANT_DRIFT")
    return actual,oils


def _record_prepared(db,row,sid,actual,oils):
    """Pin effective fixed inputs on first successful preparation.

    Only dimensions explicitly searched by this mode may vary. Automatic
    B/T and physical profile assembly still belong to each core scenario.
    No extra source query on status polling or result comparison.
    """
    mode=json.loads(row["plan"])["mode"]
    fixed=copy.deepcopy(actual)
    if mode in ("trinkets","joint"):
        del fixed["trinkets"]
    if mode in ("embellishments","joint"):
        del fixed["embellishments"]
    scope=_json({"user":fixed,"verified_oils":oils})
    prior=db.execute("SELECT value FROM meta WHERE key='effective_fixed_scope'").fetchone()
    core.need(prior is None or prior[0]==scope,"ADDON_A_FIXED_EFFECTIVE_SCOPE_DRIFT")
    if prior is None:
        db.execute("INSERT INTO meta VALUES ('effective_fixed_scope',?)",(scope,))
    db.execute("""UPDATE candidates SET state='PREPARED',session_id=?,
                  effective_user=?,detail=NULL WHERE ordinal=?""",
               (sid,_json(actual),row["ordinal"]))
    db.commit()


def _inspect(jobs,row,request):
    """Do not trust a saved report alone: require inactive matching worker,
    progress and result; reuse core result-context verification before accept.
    """
    folder=_session(jobs,row)
    status=jobs.longrun_status(folder)
    core.need(status.get("enabled") is True and status.get("session_id")==row["session_id"]
              and status.get("native_budget")==request.max_native_calls,
              "ADDON_A_CORE_SESSION_STATUS_DRIFT")
    if status.get("active") is True:
        return "ACTIVE",None
    core.need(status.get("active") is False,"ADDON_A_CORE_ACTIVITY_UNKNOWN")
    p=status["progress"]
    worker=p.get("worker") or {}
    recorded=p.get("status")
    if worker.get("status")==recorded and recorded in TERMINAL:
        core.need(status.get("result_ready") is True,"ADDON_A_TERMINAL_RESULT_MISSING")
        result=jobs.longrun_result(folder)
        core.need(result.get("session_id")==row["session_id"] and
                  result.get("status")==recorded and
                  result.get("completed_cases")==p.get("completed_jobs") and
                  result.get("native_calls_cumulative")==p.get("native_attempts") and
                  result.get("global_optimum_proven") is False and
                  result["user_result"].get("confidence_level")==0.95,
                  "ADDON_A_CORE_RESULT_DRIFT")
        # Existing raw best-case input/receipt/context verification. Bind
        # the result to the same saved observation and physical selection.
        context=jobs.longrun_result_context(folder)
        expected=json.loads(row["effective_user"])
        actual=context["user"]
        core.need(context.get("session_id")==row["session_id"] and
                  context.get("native_calls_cumulative")==result["native_calls_cumulative"] and
                  context.get("user_result")==result["user_result"] and
                  actual==expected and
                  str(context.get("revision","")).lower()==request.revision.lower(),
                  "ADDON_A_CORE_RESULT_CONTEXT_DRIFT")
        return "COMPLETE",result
    if worker.get("status")==recorded and recorded in PAUSED:
        return "PAUSED",None
    if recorded=="NOT_STARTED" and not worker and not status.get("result_file_saved"):
        return "NOT_STARTED",None
    return "HELD",None


def _launch(db,jobs,row,request):
    folder=_session(jobs,row)
    _set(db,row["ordinal"],"LAUNCHING")
    # Crash/exception after launch intent: inspect existing core state on the
    # next call, never blindly repeat this call. Core validates identity.
    jobs.longrun_launch(folder,budget=request.max_native_calls,
        batch=request.max_new_native_this_invocation,
        elapsed=request.max_elapsed_seconds,continuous=request.continuous)
    _set(db,row["ordinal"],"ACTIVE")
    return _view(row,"ACTIVE")


def advance(folder,jobs,*,resume=False):
    """One explicit step. No background loop, no implicit retry or next launch
    while a previous row is active/paused/held. Use the same LocalJobs owner
    (or its restart-aware lock status) as the local core product.
    """
    from v113_local_web_api import LongRunStartRequest
    with _open(folder) as db:
        row=_current(db)
        if row is None:
            return _finished(db)
        if db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="1":
            if not resume:
                return _view(row,"CAMPAIGN_PAUSED")
            # Resume explicitly clears campaign-level stop only.
            db.execute("UPDATE meta SET value='0' WHERE key='paused'")
            db.commit()
        state=row["state"]
        if state in ("PREPARING","HELD"):
            return _view(row,"HELD")
        request=LongRunStartRequest.model_validate(json.loads(row["plan"])["start_request"])
        if state=="PENDING":
            _set(db,row["ordinal"],"PREPARING")
            # This is actual core admission; static preparation may execute.
            # A crash before the session ID is recorded is intentionally held.
            try:
                prepared=jobs.longrun_prepare(request)
            except Exception as exc:
                reason=_prepare_conflict(exc)
                if reason is not None:
                    # Core has positively rejected this equipment scenario.
                    # No worker was started. Keep original plan and code.
                    # Static preparation may have consumed existing resources;
                    # do not claim zero Native merely because no DPS launched.
                    _set(db,row["ordinal"],"EXCLUDED",detail=reason)
                    return {**_view(row,"EXCLUDED"),"detail":reason}
                _set(db,row["ordinal"],"HELD",detail=type(exc).__name__+":"+str(exc))
                raise
            try:
                sid=prepared["session_id"]
                core.need(type(sid) is str and re.fullmatch(r"[a-f0-9]{20}",sid) is not None,
                          "ADDON_A_CORE_PREPARE_SESSION_INVALID")
                core.need(prepared.get("native_attempt_ceiling_cumulative")==request.max_native_calls
                          and prepared.get("new_dps_native_calls")==0,
                          "ADDON_A_CORE_PREPARE_RECEIPT_DRIFT")
                actual,oils=_prepared_input(jobs,sid,request)
                _record_prepared(db,row,sid,actual,oils)
            except Exception as exc:
                _set(db,row["ordinal"],"HELD",detail=type(exc).__name__+":"+str(exc))
                raise
            return {"ordinal":row["ordinal"],"state":"PREPARED","session_id":sid}
        core.need(state in ("PREPARED","LAUNCHING","ACTIVE","PAUSED"),
                  "ADDON_A_UNKNOWN_CHECKPOINT")
        observed,result=_inspect(jobs,row,request)
        if observed=="COMPLETE":
            _set(db,row["ordinal"],"COMPLETE",result=result)
            return _view(row,"COMPLETE")
        if observed=="ACTIVE":
            _set(db,row["ordinal"],"ACTIVE")
            return _view(row,"ACTIVE")
        if observed=="PAUSED":
            _set(db,row["ordinal"],"PAUSED")
            return _launch(db,jobs,row,request) if resume else _view(row,"PAUSED")
        if observed=="NOT_STARTED" and state=="PREPARED":
            return _launch(db,jobs,row,request)
        # A new LocalJobs owner can observe the spawn-to-worker-lock gap.
        # Keep the recorded launch intent available for later read-only
        # reconciliation; neither NOT_STARTED nor an unknown status proves
        # that a repeat launch is safe. Never advance to another candidate.
        if state in ("LAUNCHING","ACTIVE"):
            detail="CORE_STATE_UNCONFIRMED:"+observed
            _set(db,row["ordinal"],state,detail=detail)
            return {**_view(row,"HELD"),"detail":detail}
        _set(db,row["ordinal"],"HELD",detail="CORE_STATE_UNCONFIRMED:"+observed)
        return {**_view(row,"HELD"),"detail":"CORE_STATE_UNCONFIRMED:"+observed}


def cancel(folder,jobs):
    """Stop campaign progression and request ordinary after-current-case cancel."""
    with _open(folder) as db:
        row=_current(db)
        db.execute("UPDATE meta SET value='1' WHERE key='paused'")
        db.commit()
        if row is None:
            return _finished(db)
        if row["session_id"] is not None:
            target=_session(jobs,row)
            if jobs.is_active(target):
                jobs.longrun_cancel(target)
        return _view(row,"CAMPAIGN_PAUSED")


def campaign_status(folder):
    """Read-only checkpoint snapshot, no core/Native calls."""
    with _open(folder) as db:
        counts=dict(db.execute("SELECT state,COUNT(*) FROM candidates GROUP BY state"))
        row=_current(db)
        return {"counts":counts,"current":_view(row) if row else None,
                "paused":db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="1"}


def read_completed_result(folder, ordinal):
    """One saved comparison row, with the original plan and core session ID.
    No core reexecution, ranking, or unobserved DPS inference.
    """
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_RESULT_ORDINAL_REQUIRED")
    with _open(folder) as db:
        row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
        core.need(row is not None and row["state"]=="COMPLETE" and row["result"] is not None,
                  "ADDON_A_COMPLETED_RESULT_REQUIRED")
        return {**_view(row),"plan":json.loads(row["plan"]),
                "result":json.loads(row["result"])}


def read_excluded_candidate(folder, ordinal):
    """Original candidate and positive exclusion reason; no core calls."""
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_RESULT_ORDINAL_REQUIRED")
    with _open(folder) as db:
        row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
        core.need(row is not None and row["state"]=="EXCLUDED",
                  "ADDON_A_EXCLUDED_CANDIDATE_REQUIRED")
        plan=json.loads(row["plan"])
        return {"ordinal":ordinal,"state":"EXCLUDED","plan":plan,
                "reason":row["detail"] or plan["reason"],
                "stage":("CORE_PREPARE" if row["detail"] else "PLAN")}
