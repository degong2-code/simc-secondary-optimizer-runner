"""Shared sequential campaign checkpoint for A and B, using existing LocalJobs.

No solver, budget/effect calculation, parallel worker manager or web route.
One explicit advance at a time. The core owns all source preparation, actual
execution, Native receipts, cache and resume. SQLite is only an addon-local
queue/checkpoint (stdlib, one row per candidate, no raw Native duplication).
"""
from __future__ import annotations

import contextlib
import copy
import json
import math
import os
import pathlib
import re
import sqlite3
import sys
import time
import threading

import v106_user_session_controller as core
from ssfindout_addon_a import iter_start_requests,verify_exact_two

TERMINAL={"BUDGET_EXHAUSTED","NO_NEW_FEASIBLE_POLICY_CANDIDATE"}
PAUSED={"PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
        "PAUSED_INVOCATION_NATIVE_BUDGET","PAUSED_CACHE_ONLY"}
DB="campaign.sqlite3"
A_SCHEMA="addon_a_campaign_v2"
B_SCHEMA="addon_b_campaign_v1"
A_RESEARCH_SCHEMA="addon_a_cross_axis_research_v1"
A_SLICE_SCHEMA="addon_a_sliced_allocation_research_v1"
A_SCHEMAS=(A_SCHEMA,A_RESEARCH_SCHEMA,A_SLICE_SCHEMA)
SLICE_MILESTONES=(16,32,64)
# Exact positive physical constraints emitted by v101 via v098.need and
# v113.blocked. Not a list of all possible 422s. Missing/ambiguous evidence,
# source drift, build mismatch, budget/static preparation and launch errors
# are deliberately NOT exclusions.
PREPARE_PHYSICAL_CONFLICTS=frozenset((
    "TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
    "INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
    "COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED",
    "INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT",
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
def _open(folder, *, schema=A_SCHEMA):
    folder=pathlib.Path(folder).resolve(strict=True)
    with core.worker_lock(folder):
        path=folder/DB
        core.need(path.is_file() and not path.is_symlink(),"ADDON_A_CAMPAIGN_REQUIRED")
        db=sqlite3.connect(path)
        db.row_factory=sqlite3.Row
        try:
            found=db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
            core.need(found is not None and found[0]==schema,"ADDON_A_CAMPAIGN_SCHEMA")
            yield db
        finally:
            db.close()


def create_campaign(folder, base_request, trinket_ids=None,
                    embellishment_candidates=None, *, mode="joint", sessions_root=None,
                    locked_trinket_ids=None, locked_embellishments=None,
                    locked_effect_tokens=None, research_cross_axis=False, research_slices=False,
                    auto_craft_stats=False, gem_variants=None, potion_tokens=None,
                    _timing=None):
    """Explicit local creation, lazy plan consumption, no preparation/Native.

    Cross-axis research is a fresh joint-only campaign, never a migration
    or an ordinary web/API default. Its distinct schema protects old readers.
    """
    core.need(type(research_cross_axis) is bool and type(research_slices) is bool and
              not (research_cross_axis and research_slices) and
              (not (research_cross_axis or research_slices) or mode=="joint") and
              (not (research_cross_axis or research_slices) or (gem_variants is None and potion_tokens is None)),
              "ADDON_A_RESEARCH_JOINT_ONLY")
    plans=iter_start_requests(base_request,trinket_ids,
        embellishment_candidates,mode=mode,sessions_root=sessions_root,
        locked_trinket_ids=locked_trinket_ids,
        locked_embellishments=locked_embellishments,
        locked_effect_tokens=locked_effect_tokens,auto_craft_stats=auto_craft_stats,
        **({"gem_variants":gem_variants} if gem_variants is not None else {}),
        **({"potion_tokens":potion_tokens} if potion_tokens is not None else {}))
    return _create_campaign(folder,plans,mode=mode,_timing=_timing,
                            schema=(A_SLICE_SCHEMA if research_slices else
                                    A_RESEARCH_SCHEMA if research_cross_axis else A_SCHEMA))


def _create_campaign(folder,plans,*,mode,schema,_timing=None):
    """Shared checkpoint storage. A and B keep separate schema/mode contracts."""
    core.need((schema==A_SCHEMA and mode in ("joint","trinkets","embellishments","consumables"))
              or (schema in (A_RESEARCH_SCHEMA,A_SLICE_SCHEMA) and mode=="joint")
              or (schema==B_SCHEMA and mode=="talents"),"ADDON_CAMPAIGN_MODE")
    folder=pathlib.Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    with core.worker_lock(folder):
        db=sqlite3.connect(folder/DB)
        try:
            if _timing is not None:_timing.mark("PLAN_DB_OPEN")
            db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.execute("""CREATE TABLE candidates (
                ordinal INTEGER PRIMARY KEY, plan TEXT NOT NULL,
                state TEXT NOT NULL, session_id TEXT, detail TEXT, result TEXT,
                effective_user TEXT)""")
            n=0
            locks=None
            if _timing is not None:_timing.mark("PLAN_ITERATION_BEGIN")
            for plan in plans:
                if n==0 and _timing is not None:_timing.mark("PLAN_FIRST_CANDIDATE")
                n+=1
                core.need(plan["ordinal"]==n,"ADDON_A_PLAN_ORDINAL_DRIFT")
                if locks is None:
                    locks=plan["locks"]
                core.need(plan["locks"]==locks,"ADDON_A_LOCK_SCOPE_DRIFT")
                state=("PENDING" if "start_request" in plan else
                       "UNRESOLVED" if plan["status"] in ("EXACT_TWO_SOURCE_PENDING","CONVERSION_PENDING","EMBELLISHMENT_SOURCE_PENDING") else "EXCLUDED")
                if schema==A_SLICE_SCHEMA and state=="PENDING":
                    core.need(plan["start_request"]["max_native_calls"]==64,
                              "ADDON_A_SLICE_RESEARCH_REQUIRES_64")
                db.execute("INSERT INTO candidates VALUES (?,?,?,NULL,NULL,NULL,NULL)",
                           (n,_json(plan),state))
            if _timing is not None:_timing.mark("PLAN_ITERATION_END")
            core.need(n>0,"ADDON_A_EMPTY_CAMPAIGN")
            db.executemany("INSERT INTO meta VALUES (?,?)",[
                ("schema",schema),("mode",mode),
                ("count",str(n)),("paused","0"),("cursor","1"),("locks",_json(locks))])
            if schema in (A_RESEARCH_SCHEMA,A_SLICE_SCHEMA):
                # Plan once, not on polls or every candidate. Every original
                # ordinal remains present; only the separate rank changes.
                db.row_factory=sqlite3.Row
                wave=_cross_axis_wave(db)
                first=set(wave)
                order=wave+[i for i in range(1,n+1) if i not in first]
                db.execute("ALTER TABLE candidates ADD COLUMN research_rank INTEGER")
                db.executemany("UPDATE candidates SET research_rank=? WHERE ordinal=?",
                               enumerate(order,1))
                db.execute("CREATE UNIQUE INDEX research_rank_idx ON candidates(research_rank)")
            if schema==A_SLICE_SCHEMA:
                db.execute("ALTER TABLE candidates ADD COLUMN slice_attempts INTEGER NOT NULL DEFAULT 0")
                db.execute("ALTER TABLE candidates ADD COLUMN slice_score REAL")
                db.execute("ALTER TABLE candidates ADD COLUMN slice_history TEXT NOT NULL DEFAULT '[]'")
                db.execute("CREATE INDEX slice_schedule_idx ON candidates(state,slice_attempts,slice_score,research_rank)")
                db.executemany("INSERT INTO meta VALUES (?,?)", [("slice_active","0"),("slice_sequence","0")])
            db.commit()
            if _timing is not None:_timing.mark("PLAN_COMMITTED")
        finally:
            db.close()
    return n


def _set(db, ordinal, state, *, sid=None, detail=None, result=None, research_rank=None,
         slice_terminal=False):
    db.execute("""UPDATE candidates SET state=?, session_id=COALESCE(?,session_id),
                 detail=?, result=COALESCE(?,result) WHERE ordinal=?""",
               (state,sid,detail,_json(result) if result is not None else None,ordinal))
    if state in ("COMPLETE","EXCLUDED"):
        if slice_terminal:
            _release_slice(db,ordinal)
        else:
            db.execute("UPDATE meta SET value=? WHERE key='cursor'",(str((ordinal if research_rank is None else research_rank)+1),))
    db.commit()


def _current(db):
    meta=dict(db.execute("SELECT key,value FROM meta"))
    core.need(meta.get("schema") in (*A_SCHEMAS,B_SCHEMA),"ADDON_A_CAMPAIGN_SCHEMA")
    if meta["schema"]==A_SLICE_SCHEMA:
        active=int(meta["slice_active"])
        if active:
            row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(active,)).fetchone()
            core.need(row is not None and row["state"] not in ("COMPLETE","EXCLUDED","UNRESOLVED"),
                      "ADDON_A_SLICE_ACTIVE_DRIFT")
            return row
        # Only an explicit, verified slice release can make a different row
        # eligible. Uncertain launch/preparation can never be skipped.
        core.need(db.execute("""SELECT 1 FROM candidates WHERE state NOT IN
                 ('PENDING','SLICED','COMPLETE','EXCLUDED','UNRESOLVED') LIMIT 1""").fetchone() is None,
                  "ADDON_A_SLICE_ORPHANED_ACTIVE")
        return db.execute("""SELECT * FROM candidates WHERE state IN ('PENDING','SLICED')
            ORDER BY slice_attempts ASC,slice_score DESC,research_rank ASC LIMIT 1""").fetchone()
    cursor=int(meta["cursor"])
    if meta["schema"]==A_RESEARCH_SCHEMA:
        return db.execute("""SELECT * FROM candidates WHERE research_rank>=? AND state NOT IN
                          ('COMPLETE','EXCLUDED','UNRESOLVED') ORDER BY research_rank LIMIT 1""",
                          (cursor,)).fetchone()
    return db.execute("""SELECT * FROM candidates WHERE ordinal>=? AND state NOT IN
                      ('COMPLETE','EXCLUDED','UNRESOLVED') ORDER BY ordinal LIMIT 1""",
                      (cursor,)).fetchone()


def _finished(db):
    if db.execute("SELECT 1 FROM candidates WHERE state='UNRESOLVED' LIMIT 1").fetchone():
        return {"state":"PARTIAL_SOURCE_PENDING"}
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


def _prepared_input(jobs, sid, request, *, exact_gem=False):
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
    # Core derives this from installed F evidence, not a user control.
    source_field=core.bootstrap.entry.JOINT_SOURCE_FIELD
    if core.bootstrap.entry.JOINT_FIELD in expected:
        pin=actual.get(source_field)
        core.need(type(pin) is str and len(pin)==64 and all(c in "0123456789abcdef" for c in pin),
                  "ADDON_A_CORE_JOINT_SOURCE_SCOPE_REQUIRED")
        expected[source_field]=pin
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
    if exact_gem:
        core.need(type(variant) is dict and variant.get("socket_total")==request.user_socket_total
                  and "special_gem_id" in variant and variant["special_gem_id"]==request.user_special_gem_id,
                  "ADDON_A_CORE_PREPARED_VARIANT_DRIFT")
    if type(variant) is dict:
        for field,requested in (("socket_total",request.user_socket_total),
                                ("special_gem_id",request.user_special_gem_id),
                                ("flask_item_id",request.selected_flask_item_id)):
            if requested is not None and variant.get(field) is not None:
                core.need(variant[field]==requested,"ADDON_A_CORE_PREPARED_VARIANT_DRIFT")
    return actual,oils


def _record_prepared(db,row,sid,actual,oils,*,exact_two=None,
                     worker_validation_deferred=False):
    """Pin effective fixed inputs on first successful preparation.

    Only dimensions explicitly searched by this mode may vary. Automatic
    B/T and physical profile assembly still belong to each core scenario.
    No extra source query on status polling or result comparison.
    """
    plan=json.loads(row["plan"])
    mode=plan["mode"]
    fixed=copy.deepcopy(actual)
    if mode in ("trinkets","joint"):
        del fixed["trinkets"]
    if mode in ("embellishments","joint"):
        del fixed["embellishments"]
        intent=fixed.get(core.bootstrap.entry.JOINT_FIELD)
        if intent is not None:
            modes=set(intent["crafted"].values())
            core.need(len(modes)<=1,"ADDON_A_SEARCH_CRAFT_MODE_DRIFT")
            # Child slots vary; each immutable plan owns its mode.
            fixed[core.bootstrap.entry.JOINT_FIELD]={"flask":intent["flask"]}
    if mode=="talents":
        del fixed["character"]["talents"]
    if (plan.get("consumable_search") or {}).get("potion"):
        fixed.get("consumable_choices",{}).pop("potion",None)
    gem_scope=None
    if (plan.get("consumable_search") or {}).get("gem"):
        # The existing F owner includes selected v212 SHA in its digest.
        # That proof must stay exact for this J layout, not equal to a
        # different J layout's independently authenticated F proof.
        source=core.bootstrap.entry.JOINT_SOURCE_FIELD
        key="effective_gem_flask_scope:"+plan["start_request"]["installed_manifest_sha256"]
        value=_json(fixed.pop(source,None))
        pinned=db.execute("SELECT value FROM meta WHERE key=?",(key,)).fetchone()
        core.need(pinned is None or pinned[0]==value,"ADDON_A_GEM_FLASK_SOURCE_SCOPE_DRIFT")
        if pinned is None:gem_scope=(key,value)
    scope=_json({"user":fixed,"verified_oils":oils})
    prior=db.execute("SELECT value FROM meta WHERE key='effective_fixed_scope'").fetchone()
    core.need(prior is None or prior[0]==scope,"ADDON_A_FIXED_EFFECTIVE_SCOPE_DRIFT")
    if prior is None:
        db.execute("INSERT INTO meta VALUES ('effective_fixed_scope',?)",(scope,))
    if gem_scope is not None:
        db.execute("INSERT INTO meta VALUES (?,?)",gem_scope)
    if exact_two is not None or worker_validation_deferred:
        # Retain the original planning diagnostics and immutable request.
        # This is execution evidence, not a new source or session identity.
        if exact_two is not None:plan["prepared_exact_two"]=exact_two
        if worker_validation_deferred:plan["worker_validation_deferred"]=True
        db.execute("""UPDATE candidates SET state='PREPARED',session_id=?,
                      effective_user=?,detail=NULL,plan=? WHERE ordinal=?""",
                   (sid,_json(actual),_json(plan),row["ordinal"]))
    else:
        db.execute("""UPDATE candidates SET state='PREPARED',session_id=?,
                      effective_user=?,detail=NULL WHERE ordinal=?""",
                   (sid,_json(actual),row["ordinal"]))
    db.commit()


def _inspect(jobs,row,request,*,research_slices=False):
    """Do not trust a saved report alone: require inactive matching worker,
    progress and result; reuse core result-context verification before accept.
    """
    folder=_session(jobs,row)
    status=jobs.longrun_status(folder)
    if (status.get("enabled") is False and row["state"]=="PREPARED" and
            json.loads(row["plan"]).get("worker_validation_deferred") is True):
        # No V293 config exists yet only for this explicit new checkpoint.
        # If any worker or launch evidence appears, hold instead of retrying.
        import v293_local_longrun_session as longrun
        if (not jobs.is_active(folder) and
                longrun.fresh_unestablished(folder,request.max_native_calls)):
            return "NOT_STARTED",None
        return "HELD",None
    core.need(status.get("enabled") is True and status.get("session_id")==row["session_id"]
              and status.get("native_budget")==request.max_native_calls,
              "ADDON_A_CORE_SESSION_STATUS_DRIFT")
    if status.get("active") is True:
        # Presentation only: reuse the existing core status, never parse a
        # second result or expose raw worker diagnostics/local paths.
        p=status.get("progress") or {}
        budget=status["native_budget"]
        completed,attempts=p.get("completed_jobs"),p.get("native_attempts")
        worker=p.get("worker") or {}
        progress=None
        if (type(completed) is int and type(attempts) is int and
                0<=completed<=attempts<=budget):
            progress={"completed_cases":completed,"native_attempts":attempts,
                      "native_budget":budget,
                      "worker_running":worker.get("status")=="RUNNING"}
            # Reuse the already-read sealed longrun status; no additional I/O.
            size=status.get("research_profileset_group_size")
            if type(size) is int and 2<=size<=64:
                progress["research_profileset_group_size"]=size
                if status.get("research_cubic24") is True and size>=24 and budget==64:
                    progress["research_cubic24"]=True
                    workers=status.get("research_parallel_workers")
                    if type(workers) is int and workers in (2,3,4,8,16):
                        progress["research_parallel_workers"]=workers
        return "ACTIVE",progress
    core.need(status.get("active") is False,"ADDON_A_CORE_ACTIVITY_UNKNOWN")
    p=status["progress"]
    worker=p.get("worker") or {}
    recorded=p.get("status")
    slice_paused=research_slices and recorded in PAUSED and worker.get("status")==recorded
    if slice_paused and status.get("result_ready") is not True:
        core.need(p.get("completed_jobs")==0 and p.get("native_attempts")==0,
                  "ADDON_A_SLICE_PARTIAL_RESULT_MISSING")
        return "PAUSED",{"status":recorded,"completed_cases":0,"native_calls_cumulative":0,
                         "research_cancel_requested":status.get("cancel_requested") is True}
    if worker.get("status")==recorded and (recorded in TERMINAL or slice_paused):
        core.need(status.get("result_ready") is True,"ADDON_A_TERMINAL_RESULT_MISSING")
        # One locked report snapshot supplies both the public result and
        # the existing receipt-bound context; no second JSON/config read.
        result,context=jobs.longrun_result_context(folder,include_result=True)
        core.need(result.get("session_id")==row["session_id"] and
                  result.get("status")==recorded and
                  result.get("completed_cases")==p.get("completed_jobs") and
                  result.get("native_calls_cumulative")==p.get("native_attempts") and
                  result.get("global_optimum_proven") is False and
                  result["user_result"].get("confidence_level")==0.95,
                  "ADDON_A_CORE_RESULT_DRIFT")
        # Existing raw best-case input/receipt/context verification. Bind
        # the result to the same saved observation and physical selection.
        expected=json.loads(row["effective_user"])
        actual=context["user"]
        core.need(context.get("session_id")==row["session_id"] and
                  context.get("native_calls_cumulative")==result["native_calls_cumulative"] and
                  context.get("user_result")==result["user_result"] and
                  actual==expected and
                  str(context.get("revision","")).lower()==request.revision.lower(),
                  "ADDON_A_CORE_RESULT_CONTEXT_DRIFT")
        if slice_paused:
            return "PAUSED",{**result,"research_cancel_requested":status.get("cancel_requested") is True}
        return "COMPLETE",result
    if worker.get("status")==recorded and recorded in PAUSED:
        return "PAUSED",None
    if recorded=="NOT_STARTED" and not worker and not status.get("result_file_saved"):
        return "NOT_STARTED",None
    return "HELD",None


def _needs_exact_two_source(plan,request):
    if plan["mode"] in ("talents","consumables"):
        return False
    check=plan.get("source_check") or {}
    return (len(request.controls.get("embellishments",[]))<2 or
            check.get("positive_total_embellishment_count")==2 and
            (check.get("fixed_refresh_binding") is not None or
             check.get("selected_craft_refresh_generation") is not None))


def _verify_prepared_refresh_binding(folder,sid,expected,user,request):
    """Read only the already-written v436 binding for a refreshed selection.

    The core owns replay admission and session/cache identity. Compare the
    exact selected binding against the same digest-sealed replay, not a new
    source lookup or full profile rebuild. No extra read for non-refreshed
    rows. Core launch still independently authenticates its manifest.
    """
    generated=pathlib.Path(folder)/"generated"
    def raw_file(name):
        path=generated/name
        core.need(path.is_file() and not path.is_symlink() and
                  0<path.stat().st_size<=12_000_000,
                  "ADDON_A_PREPARED_REFRESH_REPLAY_MISSING")
        with path.open("rb") as stream:
            raw=stream.read(12_000_001)
        core.need(0<len(raw)<=12_000_000,"ADDON_A_PREPARED_REFRESH_REPLAY_INVALID")
        return raw
    manifest=json.loads(raw_file("manifest.json"))
    seal=manifest.get(core.bootstrap.entry.SELECTED_FRESH_SEASON_FIELD)
    core.need(type(seal) is dict and
              seal.get("schema")==core.bootstrap.entry.SELECTED_FRESH_SEASON_SCHEMA and
              seal.get("selected_replay_file")=="v436_selected_source_replay.json" and
              seal.get("installed_manifest_sha256")==request.installed_manifest_sha256 and
              type(seal.get("selected_v435_identity_sha256")) is str and
              seal["selected_v435_identity_sha256"][:20]==sid,
              "ADDON_A_PREPARED_REFRESH_MANIFEST_DRIFT")
    raw=raw_file("v436_selected_source_replay.json")
    core.need(core.sha(raw)==seal.get("selected_replay_sha256"),
              "ADDON_A_PREPARED_REFRESH_REPLAY_SHA_DRIFT")
    replay=json.loads(raw)
    core.need(replay.get("schema")=="v436_selected_fresh_v098_replay_v1" and
              replay.get("user")==user and
              replay.get("selected_v435_identity_sha256")==seal["selected_v435_identity_sha256"] and
              (replay.get("environment_result") or {}).get("selected_refresh_binding")==expected,
              "ADDON_A_PREPARED_REFRESH_BINDING_DRIFT")


def _check_talent_binary(plan,request):
    if plan["mode"]!="talents":
        return
    # Only at prepare/launch, never during ordinary status polling.
    from ssfindout_talent_conversion import file_sha
    identity=plan["conversion_identity"]
    core.need(identity["source_sha"].startswith(request.revision.lower()) and
              identity["game_build"]==request.installed_season_game_build and
              plan["controls"]["talents"]==request.controls["talents"] and
              file_sha(pathlib.Path(request.binary))==identity["binary_sha256"],
              "ADDON_B_CONVERSION_BINARY_OR_BUILD_DRIFT")


class _AdvanceTiming:
    """Bounded local diagnostic only; never part of cache or admission."""
    def __init__(self,folder,enabled):
        self.path=pathlib.Path(folder)/"V_ADDON_A_PHASE_TIMINGS.jsonl"
        self.enabled=enabled
        self.started=time.perf_counter()
        self.marks=[]
        self.deep=None

    @contextlib.contextmanager
    def deep_prepare(self):
        # The existing PC trace flag opts into the deeper diagnostic.
        # Normal runs retain the existing lightweight phase trace only.
        if not self.enabled or os.environ.get("SSFINDOUT_CASE_TIMING_TRACE")!="1":
            yield
            return
        try:
            from ssfindout_deep_prepare_trace import capture
        except (ImportError,OSError):
            yield
            return
        with capture() as self.deep:
            yield

    def mark(self,stage):
        if (self.enabled and len(self.marks)<96 and type(stage) is str and
                re.fullmatch(r"[A-Z0-9_]{1,80}",stage)):
            self.marks.append({"stage":stage,
                               "offset_seconds":round(time.perf_counter()-self.started,6)})
        if self.deep is not None:self.deep.mark(stage)

    def record(self,ordinal,phase,**facts):
        if not self.enabled:return
        try:
            if (self.path.is_symlink() or
                    (self.path.exists() and (not self.path.is_file() or
                     self.path.stat().st_size>=8*1024*1024))):
                return
            value={"schema":"addon_a_phase_timing_v1","ordinal":ordinal,
                   "phase":phase,"utc_epoch":time.time(),
                   "elapsed_seconds":round(time.perf_counter()-self.started,6),
                   "marks":self.marks,
                   "python_implementation":sys.implementation.name,
                   "python_version":list(sys.version_info[:3]),**facts}
            if self.deep is not None:value["deep_prepare"]=self.deep.report()
            with self.path.open("a",encoding="utf8") as stream:
                stream.write(json.dumps(value,separators=(",",":"))+"\n")
        except (OSError,ValueError,TypeError):
            pass  # Diagnostic loss must never alter the calculation.


def _verify_launch_source(jobs,row,request,folder):
    plan=json.loads(row["plan"])
    _check_talent_binary(plan,request)
    prepared=plan.get("prepared_exact_two")
    if prepared is not None or _needs_exact_two_source(plan,request):
        pinned=(prepared or {}).get("selected_refresh_binding")
        binding=verify_exact_two(jobs.root,request,pinned_refresh=pinned)
        if prepared is not None:
            core.need(prepared=={"selected_refresh_binding":binding},
                      "ADDON_A_PREPARED_REFRESH_BINDING_DRIFT")
        if binding is not None:
            _verify_prepared_refresh_binding(folder,row["session_id"],binding,
                                             json.loads(row["effective_user"]),request)

def _slice_target(row):
    return next((n for n in SLICE_MILESTONES if n>row["slice_attempts"]),64)


def _pin_slice(db,ordinal):
    active=db.execute("SELECT value FROM meta WHERE key='slice_active'").fetchone()[0]
    core.need(active in ("0",str(ordinal)),"ADDON_A_SLICE_ACTIVE_DRIFT")
    if active=="0":
        db.execute("UPDATE meta SET value=? WHERE key='slice_active'",(str(ordinal),))
        db.commit()


def _release_slice(db,ordinal):
    core.need(db.execute("SELECT value FROM meta WHERE key='slice_active'").fetchone()[0]==str(ordinal),
              "ADDON_A_SLICE_ACTIVE_DRIFT")
    db.execute("UPDATE meta SET value='0' WHERE key='slice_active'")


def _slice_result_sha(result):
    return core.sha(_json({k:v for k,v in result.items()
                          if k!="research_cancel_requested"}).encode("utf8"))


def _slice_checkpoint(db,row,result,*,terminal=False):
    """Record only the existing verified result projection, not new DPS or a
    second journal. No exclusion or terminal promotion at a slice boundary.
    The next existing core worker still revalidates its entire journal.
    """
    attempts=result["native_calls_cumulative"];completed=result["completed_cases"]
    history=json.loads(row["slice_history"])
    core.need(type(attempts) is int and type(completed) is int and
              row["slice_attempts"]<=attempts<=64 and 0<completed<=64 and
              (not history or completed>=history[-1]["completed_cases"]) and
              len(history)<3 and (terminal or attempts==_slice_target(row)<64),
              "ADDON_A_SLICE_CHECKPOINT_DRIFT")
    best=result["user_result"]["observed_first_choice"]
    mean,sem=best["observed_dps_mean"],best["simc_sem"]
    core.need(type(mean) in (float,int) and math.isfinite(mean) and mean>0 and
              type(sem) in (float,int) and math.isfinite(sem) and sem>=0,
              "ADDON_A_SLICE_SCORE_INVALID")
    # Priority only, within the same completed attempt milestone. This is
    # NOT an upper/lower bound for an unmeasured combination optimum.
    score=mean-1.959963984540054*sem
    core.need(math.isfinite(score),"ADDON_A_SLICE_SCORE_INVALID")
    sequence=int(db.execute("SELECT value FROM meta WHERE key='slice_sequence'").fetchone()[0])+1
    entry={"sequence":sequence,"native_attempts":attempts,"completed_cases":completed,
           "core_status":result["status"],"observed_dps_mean":mean,"simc_sem":sem,
           "result_projection_sha256":_slice_result_sha(result),
           "terminal":terminal,"global_optimum_proven":False}
    history.append(entry)
    db.execute("UPDATE meta SET value=? WHERE key='slice_sequence'",(str(sequence),))
    db.execute("UPDATE candidates SET slice_attempts=?,slice_score=?,slice_history=? WHERE ordinal=?",
               (attempts,score,_json(history),row["ordinal"]))
    if not terminal:
        db.execute("UPDATE candidates SET state='SLICED',detail=NULL WHERE ordinal=?",(row["ordinal"],))
        _release_slice(db,row["ordinal"])
        db.commit()
    return entry


def read_research_slice_history(folder,ordinal):
    """Explicit diagnostic read, not a status-poll scan or result admission."""
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_SLICE_ORDINAL")
    with _open(folder,schema=A_SLICE_SCHEMA) as db:
        row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
        core.need(row is not None,"ADDON_A_SLICE_ORDINAL")
        return {**_view(row),"checkpoints":json.loads(row["slice_history"]),
                "native_budget":64,"partial_is_not_complete":True}


def _launch(db,jobs,row,request,*,admit=None,timing=None,research_slice_attempts=None,
            _campaign_item_metadata=None):
    if admit is not None:admit(row)
    folder=_session(jobs,row)
    if timing is not None:timing.mark("ADDON_LAUNCH_SOURCE_VERIFY")
    _verify_launch_source(jobs,row,request,folder)
    if timing is not None:timing.mark("ADDON_LAUNCH_SOURCE_VERIFIED")
    batch=request.max_new_native_this_invocation;continuous=request.continuous
    if research_slice_attempts is not None:
        core.need(request.max_native_calls==64 and type(research_slice_attempts) is int and
                  row["slice_attempts"]<=research_slice_attempts<_slice_target(row),
                  "ADDON_A_SLICE_LAUNCH_ATTEMPTS")
        batch=_slice_target(row)-research_slice_attempts
        continuous=False
    _set(db,row["ordinal"],"LAUNCHING")
    # Crash/exception after launch intent: inspect existing core state on the
    # next call, never blindly repeat this call. Core validates identity.
    if timing is not None:timing.mark("CORE_LAUNCH")
    try:
        jobs.longrun_launch(folder,budget=request.max_native_calls,
            batch=batch,
            elapsed=request.max_elapsed_seconds,continuous=continuous,
            **({"_campaign_item_metadata":_campaign_item_metadata}
               if _campaign_item_metadata is not None else {}),
            **({"progress":timing.mark,"detail_timing":timing.mark} if timing is not None and timing.enabled else {}))
    except Exception:
        if timing is not None:timing.record(row["ordinal"],"LAUNCH_FAILED")
        raise
    _set(db,row["ordinal"],"ACTIVE")
    if timing is not None:timing.record(row["ordinal"],"LAUNCHED")
    return _view(row,"ACTIVE")


class _CampaignItemMetadataOwner:
    """One in-memory observation, owned by an optional web mount.

    Never persisted or passed to a worker. Fresh deferred launch planning
    may borrow the existing parse; the v098 reader authenticates raw
    bytes on every hit; a different physical ID scope scans normally.
    Campaign locks serialize preparation within a folder; the owner lock
    only protects switching the single retained observation between folders.
    """
    def __init__(self):
        self._lock=threading.Lock()
        self._entry=None

    def acquire(self,folder,schema,request,*,existing_only=False):
        from v098_target_user_scenario_bootstrap import _SelectedPreparationItemMetadata
        scope=(pathlib.Path(folder).resolve(),schema,
               request.installed_season_game_build,request.installed_manifest_sha256,
               request.binary,request.revision)
        with self._lock:
            if (schema not in (A_SCHEMA,B_SCHEMA) or not scope[2] or not scope[3] or
                    not (request.controls.get("special_items") or request.controls.get("embellishments"))):
                if not existing_only:self._entry=None
                return None
            if self._entry is None or self._entry[0]!=scope:
                if existing_only:return None
                self._entry=(scope,_SelectedPreparationItemMetadata())
            return self._entry[1]

    def clear(self,folder,schema):
        key=(pathlib.Path(folder).resolve(),schema)
        with self._lock:
            if self._entry is not None and self._entry[0][:2]==key:
                self._entry=None


def advance(folder,jobs,*,resume=False,schema=A_SCHEMA,
            defer_worker_validation=False,check_lane=False,measure_timing=False,
            include_progress=False,_item_metadata_owner=None):
    """One explicit step. No background loop, no implicit retry or next launch
    while a previous row is active/paused/held. Use the same LocalJobs owner
    (or its restart-aware lock status) as the local core product.
    """
    from v113_local_web_api import LongRunStartRequest
    timing=_AdvanceTiming(folder,measure_timing and schema in A_SCHEMAS)
    sliced=schema==A_SLICE_SCHEMA
    lane_checked=False
    def clear_metadata():
        if _item_metadata_owner is not None:_item_metadata_owner.clear(folder,schema)
    @contextlib.contextmanager
    def clear_on_failure():
        # Only the advance holding this campaign lock may discard its memo.
        # Preserve the original exception and existing launch/checkpoint state.
        try:
            yield
        except Exception:
            clear_metadata()
            raise
    def admit(row):
        # Reconciliation/status is read-only with respect to the worker.
        # Keep full restart-aware lane admission at every work boundary.
        # The core independently checks its actual launch under its lock.
        nonlocal lane_checked
        if (check_lane or sliced) and not lane_checked:
            timing.mark("LANE_ADMISSION")
            jobs.assert_calculation_idle(except_session=row["session_id"])
            lane_checked=True
    with _open(folder,schema=schema) as db, clear_on_failure():
        row=_current(db)
        if resume:clear_metadata()
        if row is None:
            clear_metadata()
            return _finished(db)
        if db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="1":
            clear_metadata()
            if not resume:
                return _view(row,"CAMPAIGN_PAUSED")
            # Cancellation is after-current-case. While the old worker is
            # still active, retain pause and do not consume the resume intent
            # or let the browser start a new combination.
            if row["session_id"] is not None and jobs.is_active(_session(jobs,row)):
                return {**_view(row,"CAMPAIGN_PAUSED"),
                        "detail":"ADDON_A_CANCEL_SETTLING"}
            # Resume explicitly clears campaign-level stop only.
            admit(row)
            db.execute("UPDATE meta SET value='0' WHERE key='paused'")
            db.commit()
        if sliced:_pin_slice(db,row["ordinal"])
        state=row["state"]
        if state in ("PREPARING","HELD"):
            clear_metadata()
            return _view(row,"HELD")
        plan=json.loads(row["plan"])
        request=LongRunStartRequest.model_validate(plan["start_request"])
        if state=="PENDING":
            admit(row)
            _set(db,row["ordinal"],"PREPARING")
            # This is actual core admission; static preparation may execute.
            # A crash before the session ID is recorded is intentionally held.
            try:
                exact_two=None
                _check_talent_binary(plan,request)
                if _needs_exact_two_source(plan,request):
                    timing.mark("ADDON_EXACT_TWO_SOURCE")
                    binding=verify_exact_two(jobs.root,request)
                    exact_two={"selected_refresh_binding":binding}
                    check=plan.get("source_check") or {}
                    if (check.get("fixed_refresh_binding") is not None or
                            check.get("selected_craft_refresh_generation") is not None):
                        core.need(binding is not None,"ADDON_A_EXACT_TWO_EFFECT_SOURCE_PENDING")
                    timing.mark("ADDON_EXACT_TWO_SOURCE_READY")
                timing.mark("CORE_SOURCE_PREPARE")
                memo=(_item_metadata_owner.acquire(folder,schema,request)
                      if _item_metadata_owner is not None else None)
                with timing.deep_prepare():
                    prepared=jobs.longrun_prepare(request,
                        **({"_campaign_item_metadata":memo} if memo is not None else {}),
                        **({"defer_worker_validation":True}
                           if defer_worker_validation and schema in A_SCHEMAS else {}),
                        **({"progress":timing.mark,"detail_timing":timing.mark}
                           if timing.enabled else {}))
            except Exception as exc:
                clear_metadata()
                timing.record(row["ordinal"],"PREPARE_FAILED")
                reason=_prepare_conflict(exc) if schema in A_SCHEMAS else None
                if reason is not None:
                    # Core has positively rejected this equipment scenario.
                    # No worker was started. Keep original plan and code.
                    # Static preparation may have consumed existing resources;
                    # do not claim zero Native merely because no DPS launched.
                    _set(db,row["ordinal"],"EXCLUDED",detail=reason,
                         research_rank=row["research_rank"] if schema==A_RESEARCH_SCHEMA else None,
                         slice_terminal=sliced)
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
                deferred=prepared.get("worker_validation_deferred") is True
                core.need(not deferred or (defer_worker_validation and schema in A_SCHEMAS),
                          "ADDON_A_UNEXPECTED_DEFERRED_WORKER_VALIDATION")
                timing.mark("PREPARED_INPUT_CHECK")
                actual,oils=_prepared_input(jobs,sid,request, **({"exact_gem":True} if (plan.get("consumable_search") or {}).get("gem") else {}))
                if sliced:
                    core.need(db.execute("SELECT 1 FROM candidates WHERE session_id=? AND ordinal!=? LIMIT 1",
                                         (sid,row["ordinal"])).fetchone() is None,
                              "ADDON_A_SLICE_DUPLICATE_SESSION")
                _check_talent_binary(plan,request)
                if exact_two is not None and exact_two["selected_refresh_binding"] is not None:
                    _verify_prepared_refresh_binding(jobs.folder(sid),sid,
                        exact_two["selected_refresh_binding"],actual,request)
                timing.mark("CHECKPOINT_PREPARED")
                _record_prepared(db,row,sid,actual,oils,exact_two=exact_two,
                                 worker_validation_deferred=deferred)
            except Exception as exc:
                clear_metadata()
                timing.record(row["ordinal"],"PREPARED_CHECK_FAILED")
                _set(db,row["ordinal"],"HELD",detail=type(exc).__name__+":"+str(exc))
                raise
            timing.record(row["ordinal"],"PREPARED",worker_validation_deferred=deferred,
                **{k:prepared[k] for k in ("static_L_native_calls_this_start",
                   "selected_static_native_calls_this_start",
                   "selected_G_delta_native_calls_this_start",
                   "selected_oil_native_calls_this_start")
                   if type(prepared.get(k)) is int})
            return {"ordinal":row["ordinal"],"state":"PREPARED","session_id":sid}
        core.need(state in ("PREPARED","LAUNCHING","ACTIVE","PAUSED") or
                  (sliced and state=="SLICED"),"ADDON_A_UNKNOWN_CHECKPOINT")
        timing.mark("CORE_STATUS_AND_RESULT")
        observed,result=_inspect(jobs,row,request,research_slices=sliced)
        if sliced and state=="SLICED":
            # A previously released session is not active on our behalf.
            # Re-bind the saved projection before starting the next slice.
            history=json.loads(row["slice_history"])
            core.need(observed=="PAUSED" and history and
                      result["native_calls_cumulative"]==row["slice_attempts"] and
                      _slice_result_sha(result)==history[-1]["result_projection_sha256"],
                      "ADDON_A_SLICE_RELEASED_SESSION_DRIFT")
            return _launch(db,jobs,row,request,admit=admit,timing=timing,
                           research_slice_attempts=row["slice_attempts"])
        if observed=="COMPLETE":
            if sliced:_slice_checkpoint(db,row,result,terminal=True)
            _set(db,row["ordinal"],"COMPLETE",result=result,
                 research_rank=row["research_rank"] if schema==A_RESEARCH_SCHEMA else None,
                 slice_terminal=sliced)
            timing.record(row["ordinal"],"COMPLETED",
                          native_calls=result["native_calls_cumulative"])
            return _view(row,"COMPLETE")
        if observed=="ACTIVE":
            # An externally launched prepared session is not owned by this
            # campaign. Do not adopt/cancel it while it is still active.
            if state=="PREPARED" and getattr(jobs,"shared_calculation_lane",False) is True:
                clear_metadata()
                return {**_view(row,"HELD"),"detail":"CORE_SESSION_ACTIVE_OUTSIDE_CAMPAIGN"}
            # Active polling is normally read-only. Persist only a real
            # state transition or clearing a prior uncertainty diagnostic.
            if state!="ACTIVE" or row["detail"] is not None:
                _set(db,row["ordinal"],"ACTIVE")
            return {**_view(row,"ACTIVE"),
                    **({"native_progress":result}
                       if include_progress and schema in A_SCHEMAS and result is not None else {})}
        if observed=="PAUSED":
            clear_metadata()
            if sliced:
                core.need(state!="PREPARED" and type(result) is dict,
                          "ADDON_A_SLICE_UNOWNED_PAUSE")
                attempts=result["native_calls_cumulative"]
                target=_slice_target(row)
                core.need(type(attempts) is int and row["slice_attempts"]<=attempts<=target,
                          "ADDON_A_SLICE_CHECKPOINT_DRIFT")
                expected=result["status"]=="PAUSED_INVOCATION_NATIVE_BUDGET"
                # An invocation pause below its requested boundary is
                # uncertain; do not release or silently retry.
                core.need(not expected or attempts==target,
                          "ADDON_A_SLICE_INCOMPLETE_INVOCATION")
                if attempts==target and target<64 and (resume or
                        (expected and not result["research_cancel_requested"] and state!="PAUSED")):
                    entry=_slice_checkpoint(db,row,result)
                    timing.record(row["ordinal"],"RESEARCH_SLICE_CHECKPOINT",**entry)
                    return {**_view(row,"SLICED"),"checkpoint":entry}
                _set(db,row["ordinal"],"PAUSED")
                if resume and attempts<target:
                    return _launch(db,jobs,row,request,admit=admit,timing=timing,
                                   research_slice_attempts=attempts)
                return _view(row,"PAUSED")
            _set(db,row["ordinal"],"PAUSED")
            return _launch(db,jobs,row,request,admit=admit,timing=timing) if resume else _view(row,"PAUSED")
        if observed=="NOT_STARTED" and state=="PREPARED":
            # Only the first deferred ordinary A launch may borrow the
            # in-process observation; no allocation on restart or resume.
            memo=(_item_metadata_owner.acquire(folder,schema,request,existing_only=True)
                  if _item_metadata_owner is not None and schema==A_SCHEMA and
                  not resume and plan.get("worker_validation_deferred") is True else None)
            return _launch(db,jobs,row,request,admit=admit,timing=timing,
                           research_slice_attempts=0 if sliced else None,
                           **({"_campaign_item_metadata":memo} if memo is not None else {}))
        # A new LocalJobs owner can observe the spawn-to-worker-lock gap.
        # Keep the recorded launch intent available for later read-only
        # reconciliation; neither NOT_STARTED nor an unknown status proves
        # that a repeat launch is safe. Never advance to another candidate.
        clear_metadata()
        if state in ("LAUNCHING","ACTIVE"):
            detail="CORE_STATE_UNCONFIRMED:"+observed
            _set(db,row["ordinal"],state,detail=detail)
            return {**_view(row,"HELD"),"detail":detail}
        _set(db,row["ordinal"],"HELD",detail="CORE_STATE_UNCONFIRMED:"+observed)
        return {**_view(row,"HELD"),"detail":"CORE_STATE_UNCONFIRMED:"+observed}


def cancel(folder,jobs,*,schema=A_SCHEMA,_item_metadata_owner=None):
    """Stop campaign progression and request ordinary after-current-case cancel."""
    with _open(folder,schema=schema) as db:
        if _item_metadata_owner is not None:_item_metadata_owner.clear(folder,schema)
        row=_current(db)
        # A terminal campaign has no remaining executable candidate. Do not
        # rewrite its saved pause flag on an obsolete/repeated stop request.
        if row is None:
            return _finished(db)
        db.execute("UPDATE meta SET value='1' WHERE key='paused'")
        db.commit()
        if row["session_id"] is not None:
            target=_session(jobs,row)
            owns_active=(row["state"] in ("LAUNCHING","ACTIVE") or
                         getattr(jobs,"shared_calculation_lane",False) is not True)
            if schema==A_SLICE_SCHEMA:
                owns_active=(row["state"] in ("LAUNCHING","ACTIVE") and
                    db.execute("SELECT value FROM meta WHERE key='slice_active'").fetchone()[0]==str(row["ordinal"]))
            if owns_active and jobs.is_active(target):
                jobs.longrun_cancel(target)
        return _view(row,"CAMPAIGN_PAUSED")


def campaign_current(folder,*,schema=A_SCHEMA):
    """Read only the current candidate for existing shared-lane admission.

    Keep the same schema, cursor and campaign lock. advance() independently
    opens the campaign again; this projection is not execution authority.
    """
    with _open(folder,schema=schema) as db:
        row=_current(db)
        return _view(row) if row else None


def _display_combination(row):
    """Presentation of the stored candidate, not source/admission authority."""
    try:
        plan=json.loads(row["plan"])
        controls=plan["controls"]
        ids=controls.get("trinket_ids",[])
        crafts=controls.get("embellishments",[])
        if (not isinstance(ids,list) or len(ids)!=2 or
            any(type(i) is not int or i<=0 for i in ids) or
            not isinstance(crafts,list) or len(crafts)>2):
            return None
        result=[]
        for craft in crafts:
            item,slot=craft["item_id"],craft["slot"]
            effect=craft.get("options",{}).get("embellishment")
            if type(item) is not int or item<=0 or type(slot) is not str or (effect is not None and type(effect) is not str):
                return None
            result.append({"item_id":item,"slot":slot,"effect":effect})
        return {"trinket_ids":ids,"embellishments":result,
                **({"consumable_variant":plan["consumable_variant"]} if "consumable_variant" in plan else {})}
    except (KeyError,TypeError,ValueError,AttributeError):
        return None


def campaign_status(folder,*,schema=A_SCHEMA):
    """Read-only checkpoint snapshot, no core/Native calls."""
    with _open(folder,schema=schema) as db:
        counts=dict(db.execute("SELECT state,COUNT(*) FROM candidates GROUP BY state"))
        row=_current(db)
        current=_view(row) if row else None
        if current is not None and schema in A_SCHEMAS:
            combination=_display_combination(row)
            if combination is not None:current["combination"]=combination
        return {"counts":counts,"current":current,
                "paused":db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="1"}


def read_completed_result(folder, ordinal,*,schema=A_SCHEMA):
    """One saved comparison row, with the original plan and core session ID.
    No core reexecution, ranking, or unobserved DPS inference.
    """
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_RESULT_ORDINAL_REQUIRED")
    with _open(folder,schema=schema) as db:
        row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
        core.need(row is not None and row["state"]=="COMPLETE" and row["result"] is not None,
                  "ADDON_A_COMPLETED_RESULT_REQUIRED")
        return {**_view(row),"plan":json.loads(row["plan"]),
                "result":json.loads(row["result"])}


def research_warm_start_hints(folder,jobs,ordinal,*,target_seal,schema=A_SCHEMA):
    """Read-only A research: earlier completed rows, exact geometry only.

    The caller supplies the target's actual prepared v291 geometry. This
    function is NOT invoked by ordinary campaign advance. Journal numbers
    are proposal-ranking hints, not new admission evidence or copied DPS.
    No target outcome is read. Missing/invalid optional origins are skipped.
    """
    core.need(schema in (A_SCHEMA,A_RESEARCH_SCHEMA),"ADDON_A_CAMPAIGN_SCHEMA")
    with _open(folder,schema=schema) as db:
        return _research_warm_start_hints(db,jobs,ordinal,target_seal=target_seal,schema=schema)


def _hint_scope(seal):
    ident=seal["context"]
    env=ident["admitted_season_environment_identity"]
    return (seal["schema"],seal["policy_sha256"],seal["B"],
            seal["lower"],seal["upper"],seal["flask_F"],
            seal["scout_iterations"],seal["confirm_iterations"],
            ident["base_B"],ident["approved_final_T"],ident["oil_vector"],
            ident["binary_sha256"],ident["revision"],ident["threads"],
            env["source_catalog_artifact_sha256"])


def _research_warm_start_hints(db,jobs,ordinal,*,target_seal,schema):
    import math
    import v290_warm_start_proposals as warm
    import v292_portable_native_case_cache as portable
    import v293_local_longrun_session as longrun
    import v291_durable_multiscale_native_runner as durable
    stats=warm.base.STATS
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_HINT_ORDINAL")
    target_scope=_hint_scope(target_seal)
    total=target_seal["B"]
    low=tuple(target_seal["lower"][k] for k in stats)
    high=tuple(target_seal["upper"][k] for k in stats)
    core.need(target_scope[0]==durable.SCHEMA and
              target_seal["statistical_confidence"]==0.95 and
              target_seal["max_native_calls"] in range(warm.MIN_BUDGET,warm.MAX_BUDGET+1),
              "ADDON_A_HINT_TARGET_SCOPE")
    vectors=[];origins=[];seen=set()
    # Fixed single-lane research ranks reflect execution chronology.
    # A future rank is never an origin, even for a historical target.
    axis="research_rank" if schema==A_RESEARCH_SCHEMA else "ordinal"
    target=db.execute(f"SELECT {axis} FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
    core.need(target is not None,"ADDON_A_HINT_TARGET_NOT_FOUND")
    prior=db.execute(f"""SELECT ordinal,session_id,result FROM candidates
        WHERE {axis}<? AND state='COMPLETE' AND result IS NOT NULL
        ORDER BY {axis} DESC LIMIT 8""",(target[0],)).fetchall()
    for source in prior:
        try:
            saved=json.loads(source["result"])
            if (saved["session_id"]!=source["session_id"] or
                saved["status"] not in TERMINAL or
                saved["global_optimum_proven"] is not False or
                saved["user_result"]["confidence_level"]!=0.95):
                continue
            sf=_session(jobs,source)
            root=sf.parent.resolve()
            if sf.is_symlink() or sf.resolve()!=sf:
                continue
            cfg=longrun.config(sf)
            if cfg is None:continue
            out=longrun.stage_path(sf,cfg["native_budget"])/"simc_results"
            seal=json.loads(portable._local_read(root,out/"V291_SESSION.json",262144))
            if _hint_scope(seal)!=target_scope:continue
            raw=portable._local_read(root,out/"V291_JOURNAL.jsonl",1048576)
            rows=[json.loads(line) for line in raw.splitlines()]
            if not (len(rows)==saved["completed_cases"]<=cfg["native_budget"]<=64 and
                    all(r["index"]==i for i,r in enumerate(rows))):
                continue
            # Confirmed observations only; never rank DPS across different
            # equipment profiles. Prefer the newest compatible source.
            options=[]
            for r in rows:
                if (r["phase"]!="precision" or
                    r["iterations"]!=seal["confirm_iterations"] or
                    r["source"] not in ("NEW_NATIVE","CACHED_VERIFIED_NATIVE","PORTABLE_REVALIDATED_NATIVE") or
                    not re.fullmatch(r"[0-9a-f]{64}",r["case_key"]) or
                    type(r["dps_mean"]) not in (int,float) or
                    not math.isfinite(r["dps_mean"]) or r["dps_mean"]<0):
                    continue
                try:
                    vector=warm.validate([r["target"]],total,low,high,
                                         target_seal["max_native_calls"])[0]
                except ValueError:
                    continue
                options.append((r["dps_mean"],r["case_key"],vector))
            for _,key,v in sorted(options,key=lambda x:(-x[0],x[1])):
                identity=tuple(v[k] for k in stats)
                if identity in seen:continue
                seen.add(identity);vectors.append(v)
                origins.append({"ordinal":source["ordinal"],"session_id":source["session_id"],
                                "case_key":key})
                if len(vectors)==warm.MAX_HINTS:
                    return {"vectors":vectors,"origins":origins,"proposal_only":True}
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            continue
    return {"vectors":vectors,"origins":origins,"proposal_only":True}




def research_archive_hints(path,sha256,*,target_seal):
    """Explicit previous completed pilot ZIP, proposal-only, never a DPS cache.

    The caller pins the known earlier artifact before target execution.
    Verify exact archive and confirmed-row input/JSON2/receipt bytes;
    incompatible scope returns no hints. No case or result is imported.
    """
    import hashlib
    import math
    import v290_warm_start_proposals as warm
    import v292_portable_native_case_cache as portable
    import v291_durable_multiscale_native_runner as durable
    archive,members=portable._load_zip(path,sha256)
    empty={"vectors":[],"origins":[],"proposal_only":True}
    try:
        seal=json.loads(archive.read("V291_SESSION.json"))
        report=json.loads(archive.read("V291_RESULT.json"))
        rows=[json.loads(line) for line in archive.read("V291_JOURNAL.jsonl").splitlines()]
        core.need(seal["schema"]==durable.SCHEMA and
                  report["status"] in TERMINAL and
                  report["no_global_optimum_proof"] is True and
                  report["confidence_for_display"]==0.95 and
                  seal["statistical_confidence"]==0.95 and
                  len(rows)==report["completed_cases"]==report["native_attempts_cumulative"]<=64 and
                  len(rows)<=seal["max_native_calls"] and
                  all(r["index"]==i for i,r in enumerate(rows)),
                  "ADDON_A_ARCHIVE_NOT_COMPLETE")
        if (_hint_scope(seal)!=_hint_scope(target_seal) or
            seal["context"]["source_profile_sha256"]==target_seal["context"]["source_profile_sha256"]):
            return empty
        stats=warm.base.STATS
        total=target_seal["B"]
        lower=tuple(target_seal["lower"][k] for k in stats)
        upper=tuple(target_seal["upper"][k] for k in stats)
        options=[]
        for row in rows:
            if row["phase"]!="precision":continue
            core.need(row["iterations"]==seal["confirm_iterations"] and
                      row["source"] in ("NEW_NATIVE","CACHED_VERIFIED_NATIVE","PORTABLE_REVALIDATED_NATIVE") and
                      re.fullmatch(r"[0-9a-f]{64}",row["case_key"]) and
                      type(row["dps_mean"]) in (int,float) and math.isfinite(row["dps_mean"]) and
                      row["dps_mean"]>=0,"ADDON_A_ARCHIVE_PRECISION_ROW")
            prefix="cases/case_%05d/native/"%row["index"]
            receipt=json.loads(archive.read(prefix+"native_receipt.json"))
            core.need(receipt["status"] in ("PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT","PASS_NATIVE_DPS_AND_RATING") and
                      all(receipt.get(k)==v for k,v in {
                        "case_key":row["case_key"],"iterations":row["iterations"],
                        "target":row["final_T"],"dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                        "dps_samples":row["samples"],"input_sha256":row["input_sha256"],
                        "native_json_sha256":row["native_sha256"],
                        "simc_binary_sha256":seal["context"]["binary_sha256"],
                        "native_revision":seal["context"]["revision"]}.items()) and
                      hashlib.sha256(archive.read(prefix+"input.simc")).hexdigest()==row["input_sha256"] and
                      hashlib.sha256(archive.read(prefix+"result.json")).hexdigest()==row["native_sha256"],
                      "ADDON_A_ARCHIVE_NATIVE_BYTES_DRIFT")
            vector=warm.validate([row["target"]],total,lower,upper,target_seal["max_native_calls"])[0]
            options.append((row["dps_mean"],row["case_key"],vector,row["index"]))
        vectors=[];origins=[];seen=set()
        for _,key,vector,index in sorted(options,key=lambda x:(-x[0],x[1])):
            identity=tuple(vector[k] for k in stats)
            if identity in seen:continue
            seen.add(identity);vectors.append(vector)
            origins.append({"archive_sha256":sha256,"case_key":key,"index":index})
            if len(vectors)==warm.MAX_HINTS:break
        return {"vectors":vectors,"origins":origins,"proposal_only":True}
    finally:
        archive.close()


def _pilot_target_seal(prepared,budget):
    """Project the exact prepared v291 plain-policy geometry, not UI totals."""
    import hashlib
    import v291_durable_multiscale_native_runner as durable
    context=prepared["context"]
    identity=context["identity"]
    normalized=context["bundle"]["prepared"]["scenario"]
    flask=prepared["flask"]
    B,lower,upper=durable.constraints.bounds(
        normalized,durable.adaptive.feasible_budget(context,flask))
    core.need(B==identity["base_B"],"APPROVED_B_CHANGED")
    return {"schema":durable.SCHEMA,
            "policy_sha256":hashlib.sha256(pathlib.Path(durable.search.__file__).read_bytes()).hexdigest(),
            "context":identity,"flask_F":flask,"max_native_calls":budget,
            "scout_iterations":identity["scout_iterations"],
            "confirm_iterations":identity["confirm_iterations"],
            "B":B,"lower":durable.constraints.to_target(lower),
            "upper":durable.constraints.to_target(upper),"statistical_confidence":0.95}


def run_research_warm_trial(folder,jobs,ordinal,*,arm,max_new_native,
                            max_elapsed_seconds=900, historical_origin=None):
    """Explicit local/offline paired pilot; never an ordinary campaign launch.

    Reuse the admitted current PREPARED scenario and exact core runner.
    Independent arm paths prohibit importing ordinary or other-arm outputs.
    A receipt pins the original hints before v291 starts; resume does not
    reselect them. Campaign state/results remain untouched. The caller may
    request cancellation via the arm's CANCEL file; clear it explicitly
    before resuming. No automatic launch, background loop, or budget change.
    """
    from v113_local_web_api import LongRunStartRequest
    import v293_local_longrun_session as lr
    import v291_durable_multiscale_native_runner as durable
    import v290_warm_start_proposals as warm
    core.need(arm in ("baseline","warm") and type(ordinal) is int and ordinal>0,
              "ADDON_A_RESEARCH_TRIAL_ARGUMENT")
    core.need(historical_origin is None or
              (type(historical_origin) is tuple and len(historical_origin)==2 and
               arm=="warm"),"ADDON_A_RESEARCH_ARCHIVE_ARGUMENT")
    with _open(folder,schema=A_RESEARCH_SCHEMA) as db:
        row=_current(db)
        core.need(row is not None and row["ordinal"]==ordinal and
                  row["state"]=="PREPARED" and
                  db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="0",
                  "ADDON_A_RESEARCH_TRIAL_NEEDS_CURRENT_PREPARED")
        request=LongRunStartRequest.model_validate(json.loads(row["plan"])["start_request"])
        budget=request.max_native_calls
        core.need(warm.MIN_BUDGET<=budget<=warm.MAX_BUDGET and
                  type(max_new_native) is int and 1<=max_new_native<=budget and
                  type(max_elapsed_seconds) is int and 60<=max_elapsed_seconds<=3600,
                  "ADDON_A_RESEARCH_TRIAL_BUDGET")
        sf=_session(jobs,row)
        # Same LocalJobs admission and v106 OS worker lock. This explicitly
        # synchronous research operation is not exposed via HTTP.
        with jobs.lock:
            jobs.assert_calculation_idle(except_session=sf.name)
            core.need(not jobs.is_active(sf),"ADDON_A_RESEARCH_TRIAL_WORKER_ACTIVE")
            with core.worker_lock(sf):
                environment=jobs._read_environment_summary(sf)
                core.need(type(environment) is dict and
                          environment.get("fresh_v212_installed_manifest_sha256")==
                            request.installed_manifest_sha256 and
                          environment.get("game_build")==request.installed_season_game_build and
                          request.installed_manifest_sha256 is not None,
                          "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED")
                jobs.args_for_existing(sf,environment_summary=environment)
                _verify_launch_source(jobs,row,request,sf)
                saved=lr.config(sf)
                core.need(saved is not None and saved["native_budget"]==budget,
                          "ADDON_A_RESEARCH_TRIAL_NEEDS_SEALED_CONFIG")
                prepared=lr.prepare(sf,budget)
                seal=_pilot_target_seal(prepared,budget)
                base=pathlib.Path(folder).resolve(strict=True)
                root=base/"research_warm_trials"/str(ordinal)/arm
                core.need(all(not p.is_symlink() for p in
                              (root.parent.parent,root.parent,root)),
                          "ADDON_A_RESEARCH_TRIAL_SYMLINK")
                root.mkdir(parents=True,exist_ok=True)
                receipt=root/"proposal.json"
                output=root/"simc_results"
                cancel=root/"CANCEL"
                core.need(all(not p.is_symlink() for p in (receipt,output,cancel)),
                          "ADDON_A_RESEARCH_TRIAL_SYMLINK")
                binding={"schema":"addon_a_warm_trial_v1","ordinal":ordinal,
                         "arm":arm,"session_id":sf.name,"research_rank":row["research_rank"],
                         "target_seal":seal}
                other=root.parent/("baseline" if arm=="warm" else "warm")
                other_receipt=other/"proposal.json"
                core.need(not other.is_symlink() and not other_receipt.is_symlink(),
                          "ADDON_A_RESEARCH_TRIAL_SYMLINK")
                if other_receipt.exists():
                    other_doc=durable.read_json(other_receipt)
                    core.need(type(other_doc) is dict and
                              all(other_doc.get(k)==v for k,v in binding.items() if k!="arm") and
                              other_doc.get("arm")!=arm,
                              "ADDON_A_RESEARCH_TRIAL_PAIRED_SCOPE_DRIFT")
                if receipt.exists():
                    doc=durable.read_json(receipt)
                    core.need(type(doc) is dict and set(doc)==set(binding)|{"hints"} and
                              all(doc[k]==v for k,v in binding.items()),
                              "ADDON_A_RESEARCH_TRIAL_IDENTITY_DRIFT")
                    hints=doc["hints"]
                    if historical_origin is not None:
                        core.need(all(o.get("archive_sha256")==historical_origin[1]
                                      for o in hints["origins"]),
                                  "ADDON_A_RESEARCH_ARCHIVE_RESUME_DRIFT")
                else:
                    core.need(not output.exists(),"ADDON_A_RESEARCH_TRIAL_UNSEALED_OUTPUT")
                    if historical_origin is not None:
                        hints=research_archive_hints(*historical_origin,target_seal=seal)
                    else:
                        hints=(_research_warm_start_hints(db,jobs,ordinal,target_seal=seal,
                                    schema=A_RESEARCH_SCHEMA) if arm=="warm" else
                               {"vectors":[],"origins":[],"proposal_only":True})
                    if arm=="warm" and not hints["vectors"]:
                        return {"status":"NO_COMPATIBLE_HINTS","ordinal":ordinal,"arm":arm}
                    durable.atomic(receipt,dict(binding,hints=hints))
                core.need(type(hints) is dict and set(hints)=={"vectors","origins","proposal_only"} and
                          hints["proposal_only"] is True and
                          len(hints["vectors"])==len(hints["origins"]) and
                          (bool(hints["vectors"])==(arm=="warm")),
                          "ADDON_A_RESEARCH_TRIAL_HINT_DRIFT")
                if arm=="warm":
                    stats=warm.base.STATS
                    vectors=warm.validate(hints["vectors"],seal["B"],
                        tuple(seal["lower"][k] for k in stats),
                        tuple(seal["upper"][k] for k in stats),budget)
                else:
                    vectors=None
                result=durable.run(prepared["context"],prepared["flask"],
                    prepared["paths"]["native_binary"],output,
                    max_native_calls=budget,max_new_native_this_invocation=max_new_native,
                    max_elapsed_seconds=max_elapsed_seconds,cancel_file=cancel,
                    recover_verified_journal_tail=True,warm_start_vectors=vectors)
                return {"ordinal":ordinal,"arm":arm,"proposal":hints,"result":result}


def research_cross_axis_wave(folder, *, limit=None, schema=A_SCHEMA):
    """Read-only joint-A research proposal: one pending cell per trinket pair.

    Prefer pairs with fewer completed cells; within each pair prefer the
    exact physical craft layout with the fewest completed or proposed cells.
    The latter proposal count is only a diversity tie-break, never measured
    DPS or a completion claim. This is not the campaign execution order.
    Original ordinals, checkpoint/cursor, plans and results stay unchanged.
    """
    core.need(schema in (A_SCHEMA,A_RESEARCH_SCHEMA),"ADDON_A_CAMPAIGN_SCHEMA")
    with _open(folder,schema=schema) as db:
        return _cross_axis_wave(db,limit=limit)


def _cross_axis_wave(db, *, limit=None):
    from collections import Counter, defaultdict
    core.need(limit is None or (type(limit) is int and limit>0),
              "ADDON_A_RESEARCH_WAVE_LIMIT")
    pending=defaultdict(list)
    completed_pairs=Counter()
    craft_coverage=Counter()
    mode=db.execute("SELECT value FROM meta WHERE key='mode'").fetchone()
    core.need(mode is not None and mode[0]=="joint","ADDON_A_RESEARCH_JOINT_ONLY")
    for row in db.execute("""SELECT ordinal,state,plan FROM candidates
            WHERE state IN ('PENDING','COMPLETE') ORDER BY ordinal"""):
        controls=json.loads(row["plan"])["controls"]
        # Preserve trinket slot ordering. Normalize only craft row order
        # for a coverage label; retain every actual slot/ID/option/level.
        pair=tuple(controls["trinket_ids"])
        craft=_json(sorted(controls["embellishments"],key=lambda r:r["slot"]))
        if row["state"]=="COMPLETE":
            completed_pairs[pair]+=1
            craft_coverage[craft]+=1
        else:
            pending[pair].append((row["ordinal"],craft))
    ordered=sorted(pending,key=lambda p:(completed_pairs[p],pending[p][0][0]))
    wave=[]
    for pair in ordered:
        if limit is not None and len(wave)>=limit:
            break
        ordinal,craft=min(pending[pair],key=lambda x:(craft_coverage[x[1]],x[0]))
        wave.append(ordinal)
        craft_coverage[craft]+=1
    return wave


def read_excluded_candidate(folder, ordinal,*,schema=A_SCHEMA):
    """Original candidate and positive exclusion reason; no core calls."""
    core.need(type(ordinal) is int and ordinal>0,"ADDON_A_RESULT_ORDINAL_REQUIRED")
    with _open(folder,schema=schema) as db:
        row=db.execute("SELECT * FROM candidates WHERE ordinal=?",(ordinal,)).fetchone()
        core.need(row is not None and row["state"]=="EXCLUDED",
                  "ADDON_A_EXCLUDED_CANDIDATE_REQUIRED")
        plan=json.loads(row["plan"])
        return {"ordinal":ordinal,"state":"EXCLUDED","plan":plan,
                "reason":row["detail"] or plan["reason"],
                "stage":("CORE_PREPARE" if row["detail"] else "PLAN")}


def comparison_report(folder,*,schema=A_SCHEMA):
    """Rank completed, receipt-bound snapshots; no new core or Native calls.

    The same session is one observation, not independent replications.
    Pair differences use the core's nominal normal 95% formula, conditional
    on independent mean estimates. Cross-session independence, selection
    adjustment and global optimality have NOT been established. Partial
    campaigns are explicitly partial. Preserve each core's own B/T and
    near-rating alternatives; full original detail is available by ordinal.
    """
    import math
    from v094_durable_inclusive_adaptive_runner import Z95
    from v061_scenario_contract import STATS

    def number(value,positive=False):
        return (type(value) in (int,float) and math.isfinite(value) and
                (value>0 if positive else value>=0))

    def ratings(value):
        return (type(value) is dict and set(value)==set(STATS) and
                all(type(v) is int and v>=0 for v in value.values()))

    with _open(folder,schema=schema) as db:
        _current(db)  # existing campaign schema check
        counts=dict(db.execute("SELECT state,COUNT(*) FROM candidates GROUP BY state"))
        meta=dict(db.execute("SELECT key,value FROM meta"))
        total=int(meta["count"])
        core.need(sum(counts.values())==total,"ADDON_A_CAMPAIGN_COUNT_DRIFT")
        completed=counts.get("COMPLETE",0)
        excluded=counts.get("EXCLUDED",0)
        outstanding=total-completed-excluded
        rows=[]
        seen={}
        for row in db.execute("""SELECT ordinal,session_id,result,effective_user,plan
                                 FROM candidates WHERE state='COMPLETE'
                                 ORDER BY ordinal"""):
            sid=row["session_id"]
            result=json.loads(row["result"])
            user=json.loads(row["effective_user"])
            u=result["user_result"]
            first=u["observed_first_choice"]
            B,T,O=u["base_B"],u["final_T"],u["fixed_O"]
            vector=first["absolute_rating_T"]
            mean,sem=first["observed_dps_mean"],first["simc_sem"]
            core.need(type(sid) is str and re.fullmatch(r"[a-f0-9]{20}",sid)
                      and result["session_id"]==sid and result["status"] in TERMINAL
                      and result["global_optimum_proven"] is False
                      and u["global_optimum_proven"] is False
                      and u["confidence_level"]==0.95
                      and number(mean,True) and number(sem)
                      and type(B) is int and B>0 and type(T) is int and T>0
                      and ratings(O) and T==B+sum(O.values())
                      and ratings(vector) and sum(vector.values())==T
                      and all(vector[k]>=O[k] for k in STATS)
                      and (user["target"]["final_T"] is None or
                           user["target"]["final_T"]==T),
                      "ADDON_A_COMPARISON_RESULT_INVALID")
            # Equal session ID can occur when core resolves different input
            # aliases to the same scenario. Do not weight or compare twice.
            snapshot=(core.sha(row["result"].encode("utf8")),
                      core.sha(row["effective_user"].encode("utf8")))
            if sid in seen:
                entry,prior_snapshot=seen[sid]
                core.need(snapshot==prior_snapshot,
                          "ADDON_A_DUPLICATE_SESSION_RESULT_DRIFT")
                entry["alias_ordinals"].append(row["ordinal"])
                continue
            entry={"ordinal":row["ordinal"],"session_id":sid,"alias_ordinals":[],
                   "trinkets":user["trinkets"],"embellishments":user["embellishments"],
                   "base_B":B,"final_T":T,"fixed_O":O,
                   "absolute_rating_T":vector,
                   "percent_of_final_T":{k:100.0*v/T for k,v in vector.items()},
                   "observed_dps_mean":mean,"simc_sem":sem,
                   "completed_cases":result["completed_cases"],
                   "native_calls_cumulative":result["native_calls_cumulative"],
                   "observed_unique_candidates":u["observed_unique_candidates"],
                   "material_near_rating_alternative_count":len(u["material_near_alternatives"])}
            plan=json.loads(row["plan"])
            if "consumable_variant" in plan:
                entry["consumable_variant"]=plan["consumable_variant"]
            if schema==B_SCHEMA:
                core.need(user["character"]["talents"]==plan["controls"]["talents"],
                          "ADDON_B_RESULT_TALENT_DRIFT")
                entry.update(talents=user["character"]["talents"],
                             conversion_key=plan["conversion_key"],
                             exact_pairs=plan["conversion_identity"]["exact_pairs"])
            rows.append(entry)
            seen[sid]=(entry,snapshot)
        rows.sort(key=lambda v:(-v["observed_dps_mean"],v["ordinal"]))
        unresolved=[]
        if rows:
            best=rows[0]
            rank=1
            previous=None
            for i,row in enumerate(rows,1):
                mean=row["observed_dps_mean"]
                if previous is not None and mean!=previous:
                    rank=i
                row["observed_rank"]=rank
                previous=mean
                delta=best["observed_dps_mean"]-mean
                row["observed_dps_loss_pct"]=100.0*delta/best["observed_dps_mean"]
                if i==1:
                    row["pairwise_95_vs_observed_leader"]=None
                    continue
                width=Z95*math.hypot(best["simc_sem"],row["simc_sem"])
                lower=delta>width
                row["pairwise_95_vs_observed_leader"]={
                    "difference_dps":delta,"halfwidth_approx":width,
                    "interval_approx":[delta-width,delta+width],
                    "label":("OBSERVED_LOWER_AT_NOMINAL_95" if lower else
                             "OBSERVED_UNRESOLVED_AT_NOMINAL_95")}
                if not lower:
                    unresolved.append(row["ordinal"])
        return {"schema":("addon_b_observed_comparison_v1" if schema==B_SCHEMA else "addon_a_observed_comparison_v1"),"mode":meta["mode"],
                "state":("PARTIAL" if outstanding else
                         "COMPLETE" if rows else "NO_ELIGIBLE_CANDIDATES"),
                "locks":json.loads(meta.get("locks",'{"trinket_ids":[],"embellishments":[]}')),
                "coverage":("EXPLICIT_SELECTED_EXACT_TALENT_BUILDS_ONLY" if schema==B_SCHEMA else "EXPLICIT_TWO_ROWS_AND_POSITIVE_INHERENT_EXTENSIONS_ONLY"),
                "unresolved_source_count":counts.get("UNRESOLVED",0),
                "planned_count":total,"completed_count":completed,
                "excluded_count":excluded,"outstanding_count":outstanding,
                "counts":counts,"paused":meta["paused"]=="1",
                "unique_observed_sessions":len(rows),
                "duplicate_session_count":completed-len(rows),
                "observed_leader_ordinal":rows[0]["ordinal"] if rows else None,
                "nominal_95_unresolved_alternative_ordinals":unresolved,
                "confidence_level":0.95,"pairwise_independence_verified":False,
                "selection_multiplicity_corrected":False,
                "global_optimum_proven":False,"rows":rows}
