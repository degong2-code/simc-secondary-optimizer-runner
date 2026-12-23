#!/usr/bin/env python3
"""P1-3: opt-in local long-run session adapter to existing v096/v291/v292.

No new optimization/effect engine. The parent v106 session identity and its
OS worker lock are shared by legacy and long-run executions.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import zipfile

import v096_unified_product_entry as entry
import v106_user_session_controller as sessions
import v291_durable_multiscale_native_runner as durable

SCHEMA = "v293_local_longrun_session_v1"
# Existing configs without a field are permanently legacy N35.
# v331 engineering selection: new v290 sessions N56; old sessions stay N35.
LEGACY_SCOUT_ITERATIONS = 35
DEFAULT_SCOUT_ITERATIONS = 56
ALLOWED_SCOUT_ITERATIONS = (35, 48, 56, 64)


class LocalLongRunBlocked(ValueError):
    pass


def need(condition, code):
    if not condition:
        raise LocalLongRunBlocked(code)


def config_path(folder):
    return pathlib.Path(folder) / "V293_LONGRUN_CONFIG.json"


def worker_state_path(folder):
    return pathlib.Path(folder) / "V293_WORKER_STATE.json"


def source_manifest(folder):
    path = pathlib.Path(folder).resolve() / "generated" / "manifest.json"
    need(path.is_file() and not path.is_symlink(),
         "V293_EXISTING_V106_MANIFEST_REQUIRED")
    return path


def source_identity(folder):
    path = source_manifest(folder)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config(folder):
    path = config_path(folder)
    if not path.is_file():
        return None
    need(not path.is_symlink() and path.stat().st_size <= 16384,
         "V293_CONFIG_INVALID_FILE")
    doc = json.loads(path.read_text(encoding="utf8"))
    fields={"schema","native_budget","manifest_sha256"}
    need(type(doc) is dict and fields<=set(doc)<=fields|{"scout_iterations","research_profileset_group_size","research_cubic24","research_parallel_workers","joint_execution","establish_in_worker"} and
         ("establish_in_worker" not in doc or
          (doc["establish_in_worker"] is True and doc.get("joint_execution") is True
           and doc.get("research_cubic24") is True)) and
         ("joint_execution" not in doc or
          (doc["joint_execution"] is True and doc.get("research_cubic24") is True)) and
         ("research_parallel_workers" not in doc or
          (doc.get("research_cubic24") is True and
           type(doc["research_parallel_workers"]) is int and
           doc["research_parallel_workers"] in (2,3,4,8,16))) and
         ("research_cubic24" not in doc or (doc["research_cubic24"] is True and
          doc.get("native_budget")==64 and doc.get("scout_iterations")==56 and
          type(doc.get("research_profileset_group_size")) is int and
          24<=doc["research_profileset_group_size"]<=64)) and
         ("research_profileset_group_size" not in doc or
          (type(doc["research_profileset_group_size"]) is int and
           2<=doc["research_profileset_group_size"]<=64)) and
         type(doc.get("scout_iterations",LEGACY_SCOUT_ITERATIONS)) is int and
         doc.get("scout_iterations",LEGACY_SCOUT_ITERATIONS) in ALLOWED_SCOUT_ITERATIONS and
         doc["schema"] == SCHEMA and
         type(doc["native_budget"]) is int and
         12 <= doc["native_budget"] <= 2000 and
         doc["manifest_sha256"] == source_identity(folder),
         "V293_SEALED_CONFIG_OR_MANIFEST_DRIFT")
    return doc


def requested_execution_mode(folder):
    """Read the actual saved v106 user intent, not the caller's current form."""
    path=pathlib.Path(folder)/"user.json"
    if not path.is_file():
        return None,False,None
    user=durable.read_json(path)
    combat=user["combat"]
    if "research_profileset_group_size" not in combat:
        need("research_cubic24" not in combat and "research_parallel_workers" not in combat,
             "LAB154_CUBIC_REQUIRES_GROUP")
        return None,False,None
    identity=durable.read_json(path.parent/"V106_SESSION_IDENTITY.json")
    need(identity.get("schema")==sessions.SCHEMA and identity.get("user")==user and
         sessions.sha(sessions.canonical(identity).encode("utf8"))[:20]==path.parent.name,
         "LAB153_RESEARCH_USER_IDENTITY_DRIFT")
    size=durable.scenario.checked_research_group_size(
        combat["research_profileset_group_size"],combat.get("report_options"))
    cubic=(durable.scenario.checked_cubic24(combat["research_cubic24"],size)
           if "research_cubic24" in combat else False)
    workers=(sessions.bootstrap.checked_parallel_workers(
        combat["research_parallel_workers"],cubic,size)
        if "research_parallel_workers" in combat else None)
    return size,cubic,workers


def requested_group_mode(folder):
    return requested_execution_mode(folder)[:2]


def requested_group_size(folder):
    return requested_group_mode(folder)[0]


def selected_scout_iterations(saved):
    # The legacy absence means 35, not "follow future global default".
    n=(DEFAULT_SCOUT_ITERATIONS if saved is None else
       saved.get("scout_iterations",LEGACY_SCOUT_ITERATIONS))
    need(type(n) is int and n in ALLOWED_SCOUT_ITERATIONS,
         "V293_SEALED_SCOUT_ITERATIONS_INVALID")
    return n


def rebind_scout_iterations(context, n):
    old=context["identity"]
    need(type(n) is int and n in ALLOWED_SCOUT_ITERATIONS,
         "V293_SCOUT_N_INVALID")
    if old["scout_iterations"]==n:
        return context
    rebound=durable.adaptive.prepare(context["bundle"],old["binary_sha256"],
        old["revision"],scout_iterations=n,
        confirm_iterations=old["confirm_iterations"])
    need(rebound["identity"]==dict(old,scout_iterations=n),
         "V293_SCOUT_N_CHANGED_NON_ITERATION_IDENTITY")
    if "joint_proposal" in context:
        import joint_static_runtime as joint
        return joint.rebind_iterations(context,rebound)
    return rebound


def stage_path(folder, budget):
    need(type(budget) is int and 12 <= budget <= 2000,
         "V293_BOUNDED_NATIVE_BUDGET_REQUIRED")
    return pathlib.Path(folder).resolve() / "generated" / (
        "v291_longrun_%d" % budget)


def fresh_unestablished(folder, budget):
    """Only a never-staged worker may defer its first full launch preflight.

    No existing worker, budget, stage, or failed launch evidence can be
    adopted via this optimization. The actual launch still uses establish()
    and the child independently runs prepare() as before.
    """
    folder=pathlib.Path(folder)
    generated=folder/"generated"
    if generated.is_symlink() or not generated.is_dir():
        return False
    paths=(config_path(folder),worker_state_path(folder),
           folder/"V293_WORKER.log",stage_path(folder,budget))
    return (all(not p.exists() and not p.is_symlink() for p in paths)
            and not any(generated.glob("v291_longrun_*")))


def _existing_selected_stage(folder, budget, manifest, saved, *, _prepare_timing=None,
                             _plan_replay_item_metadata=None,_defer_fresh_worker=False):
    """Authenticate a canonical selected v436 runtime fork in one replay.

    For a never-staged session, write only the exact derived INPUT bytes;
    they are not an admitted session until v096 independently replays the
    original owner, profile, budget and cap-only change. Existing stages
    still require their sealed config and all four exact input bytes.
    The worker independently repeats this verification as before.
    """
    fresh=saved is None and fresh_unestablished(folder,budget)
    if _defer_fresh_worker and not fresh:
        return None
    if not fresh and (saved is None or saved["native_budget"]!=budget):
        return None
    stage=stage_path(folder,budget)
    names=("profile.simc","scenario.json","fillers.json","manifest.json")
    if not fresh and (stage.is_symlink() or not stage.is_dir() or
            any((stage/name).is_symlink() or not (stage/name).is_file()
                for name in names)):
        # Keep original partial repair and historical error semantics.
        return None
    original_sha=source_identity(folder) if fresh else saved["manifest_sha256"]
    original=entry.read_object(manifest)
    if (type(original) is not dict or
            original.get("schema")!=entry.SCHEMA or
            (entry.SELECTED_FRESH_SEASON_FIELD not in original and not
             (entry.JOINT_FIELD in original and entry.FRESH_SEASON_FIELD in original)) or
            any(original.get(field)!=name for field,name in (
                ("profile_simc","profile.simc"),("scenario_json","scenario.json"),
                ("fillers_json","fillers.json"),("output_dir","simc_results"),
                ("cancel_file","CANCEL"))) or
            type(original.get("native_limit")) is not int or
            original["native_limit"]!=6):
        return None
    season=original.get(entry.SELECTED_FRESH_SEASON_FIELD,original.get(entry.FRESH_SEASON_FIELD))
    # Only the real v436 writer's absolute external source paths qualify.
    # Other (including historical) layouts retain the original two passes.
    external=(original.get("static_cache_json"),original.get("native_binary"),
              season.get("installed_environment_path") if type(season) is dict else None)
    plain_joint=(entry.JOINT_FIELD in original and entry.FRESH_SEASON_FIELD in original)
    if not all((value is None and i==0 and plain_joint) or
               (type(value) is str and pathlib.Path(value).is_absolute())
               for i,value in enumerate(external)):
        return None
    paths={key:entry.path_for(manifest.parent,original[key],nullable=key=="static_cache_json")
           for key in ("profile_simc","scenario_json","fillers_json",
                       "static_cache_json","native_binary")}
    if any((manifest.parent/name).is_symlink() or
           not (manifest.parent/name).is_file() for name in names):
        return None
    # The original lower cap must itself satisfy v096's selected 6-call
    # minimum. The staged admission checks the exact original normalized
    # scenario against replay, with ONLY this bounded cap increased.
    baseline=entry.read_object(paths["scenario_json"])
    cap=(baseline.get("runtime",{}).get("max_native_calls")
         if type(baseline) is dict and type(baseline.get("runtime")) is dict
         else None)
    if type(cap) is not int or not 6<=cap<budget:
        return None
    inputs=durable._extended_manifest_inputs(original,paths,budget)
    need(original_sha==source_identity(folder),
         "V293_SEALED_CONFIG_OR_MANIFEST_DRIFT")
    def verify_fresh_inputs():
        need(original_sha==source_identity(folder),
             "V293_SEALED_CONFIG_OR_MANIFEST_DRIFT")
        durable.need(inputs==durable._extended_manifest_inputs(original,paths,budget)
                     and all(not (stage/name).is_symlink() and
                             (stage/name).read_bytes()==data for name,data in inputs.items()),
                     "LONGRUN_STAGED_SESSION_SOURCE_DRIFT")
    created=[]
    if fresh:
        # No existing stage is overwritten. These are unadmitted inputs,
        # not a fabricated ready context or a persisted verification proof.
        stage.mkdir(exist_ok=False)
    try:
        for name,data in inputs.items():
            path=stage/name
            if fresh:
                with path.open("xb") as stream:
                    created.append((path,data))
                    stream.write(data)
            durable.need(path.read_bytes()==data,
                         "LONGRUN_STAGED_SESSION_SOURCE_DRIFT")
        if _prepare_timing is not None:_prepare_timing("V293_STAGED_BYTES_VERIFIED")
        if _defer_fresh_worker:
            # Only the exact cap-only inputs exist here. This is NOT a
            # prepared runtime context or a successful source admission.
            verify_fresh_inputs()
            return {"status":"V293_FRESH_INPUTS_STAGED_WORKER_ADMISSION_PENDING"}
        upgraded=entry.source(stage/"manifest.json",
            **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
               if fresh and _plan_replay_item_metadata is not None else {}),
            **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
        expected_selected=entry.SELECTED_FRESH_SEASON_FIELD in original
        need(upgraded["plan"].get("budget_source")==
                 ("ADMITTED_SELECTED_FRESH_SEASON_B8_V436" if expected_selected else
                  "ADMITTED_FRESH_SEASON_GJFO_V212_V217") and
             (not expected_selected or
              upgraded["plan"].get("selected_source_replay_recomputed_at_native_entry") is True)
             and upgraded["paths"]["output_dir"]==stage/"simc_results"
             and upgraded["paths"]["cancel_file"]==stage/"CANCEL"
             and upgraded["context"]["bundle"]["prepared"]["scenario"][
                 "scenario"]["runtime"]["max_native_calls"]==budget,
             "V293_STAGE_OR_APPROVED_BUDGET_DRIFT")
        if fresh:verify_fresh_inputs()
        return upgraded
    except Exception:
        if fresh and not stage.is_symlink():
            # Best effort: discard only our unchanged unadmitted inputs.
            # On interruption/drift, retain the partial stage for the old
            # fail-closed repair path. Never publish a config on failure.
            for path,data in created:
                try:
                    if not path.is_symlink() and path.read_bytes()==data:
                        path.unlink()
                except OSError:
                    pass
            try:
                stage.rmdir()
            except OSError:
                pass
        raise


def prepare(folder, budget, *, _prepare_timing=None,_plan_replay_item_metadata=None):
    """Re-authenticate the product source and typed budget; zero Native."""
    manifest = source_manifest(folder)
    saved=config(folder)
    if _prepare_timing is not None:_prepare_timing("V293_CONFIG_VERIFIED")
    staged=_existing_selected_stage(folder,budget,manifest,saved,
        **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
           if saved is None and _plan_replay_item_metadata is not None else {}),
        **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
    if staged is not None:
        if _prepare_timing is not None:_prepare_timing("V293_SCOUT_REBIND_BEGIN")
        return dict(staged,context=rebind_scout_iterations(
            staged["context"],selected_scout_iterations(saved)))
    if _prepare_timing is not None:_prepare_timing("V293_ORIGINAL_SOURCE_FALLBACK")
    source_loader=(entry.source if _prepare_timing is None else
                   lambda path:entry.source(path,_prepare_timing=_prepare_timing))
    ready = source_loader(manifest)
    original_cap = ready["context"]["bundle"]["prepared"]["scenario"][
        "scenario"]["runtime"]["max_native_calls"]
    need(type(original_cap) is int and original_cap < budget,
         "V293_LONGRUN_NEEDS_DISTINCT_TYPED_BUDGET")
    if _prepare_timing is not None:_prepare_timing("V293_EXTENDED_STAGE_BEGIN")
    staged, new_manifest = durable.stage_extended_manifest(
        ready, manifest, budget, source_loader=source_loader)
    stage = stage_path(folder, budget)
    need(new_manifest == (stage / "manifest.json") and
         staged["paths"]["output_dir"] == stage / "simc_results" and
         staged["paths"]["cancel_file"] == stage / "CANCEL" and
         staged["context"]["identity"]["approved_final_T"] ==
            ready["context"]["identity"]["approved_final_T"],
         "V293_STAGE_OR_APPROVED_BUDGET_DRIFT")
    n=selected_scout_iterations(config(folder))
    if _prepare_timing is not None:_prepare_timing("V293_SCOUT_REBIND_BEGIN")
    return dict(staged,context=rebind_scout_iterations(staged["context"],n))


def _establish_preflight(prepared, budget, group_size, cubic, workers, joint_mode):
    if joint_mode:
        import joint_static_runtime as joint
        joint.checked_execution_domain(prepared["context"])
    if cubic:
        durable.cubic_preflight(prepared["context"],prepared["flask"],
            prepared["paths"]["output_dir"],max_native_calls=budget,group_size=group_size)
    if workers is not None:
        import parallel_native_contract as parallel
        parallel.checked_revision(prepared["context"]["identity"]["revision"])


def establish(folder, budget, *, _prepare_timing=None,_plan_replay_item_metadata=None,
              _defer_fresh_joint_worker=False):
    """Seal a typed budget, normally after full parent admission.

    PERF42b: an explicitly internal fresh joint launch may stage only the
    exact cap-only input fork. The sealed worker-owned config is execution INTENT,
    not source admission; the existing locked worker must authenticate the
    source and run the same establish preflight before any Native or replay.
    No prepared objects cross processes. Existing/legacy paths are unchanged.
    """
    existing = config(folder)
    group_size,cubic,workers=requested_execution_mode(folder)
    if cubic:
        need(budget==64,"LAB154_EXPLICIT_64_CALL_RESEARCH_BUDGET_REQUIRED")
    joint_mode=entry.JOINT_FIELD in entry.read_object(source_manifest(folder))
    need(not joint_mode or cubic,"JOINT_REQUIRES_V293_CUBIC64")
    if existing is not None:
        need(existing.get("research_profileset_group_size")==group_size and
             existing.get("research_cubic24",False)==cubic and
             existing.get("research_parallel_workers")==workers and
             existing.get("joint_execution",False)==joint_mode,
             "LAB153_GROUP_MODE_IMMUTABLE")
        need(existing["native_budget"] == budget,
             "V293_EXISTING_SESSION_BUDGET_CANNOT_CHANGE")
    deferred=None
    if _defer_fresh_joint_worker and existing is None and joint_mode and cubic:
        deferred=_existing_selected_stage(folder,budget,source_manifest(folder),None,
            _defer_fresh_worker=True,
            **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
    if deferred is None:
        prepared = prepare(folder, budget,
            **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
               if existing is None and _plan_replay_item_metadata is not None else {}),
            **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
        _establish_preflight(prepared,budget,group_size,cubic,workers,joint_mode)
    else:
        prepared=deferred
    document = {"schema": SCHEMA, "native_budget": budget,
                "manifest_sha256": source_identity(folder)}
    if existing is None:
        n=selected_scout_iterations(None)
        # Explicitly seal a changed new default; old N35 config bytes stay
        # compatible with the prior product and portable-cache workflow.
        if n!=LEGACY_SCOUT_ITERATIONS:
            document["scout_iterations"]=n
        if group_size is not None:
            document["research_profileset_group_size"]=group_size
        if cubic:
            document["research_cubic24"]=True
        if workers is not None:
            document["research_parallel_workers"]=workers
        if joint_mode:document["joint_execution"]=True
        if deferred is not None:document["establish_in_worker"]=True
        durable.atomic(config_path(folder), document)
        if deferred is not None and _prepare_timing is not None:
            _prepare_timing("V293_WORKER_ADMISSION_DEFERRED")
    return prepared


FAILURE_STAGES = ("SESSION_PREPARE", "NATIVE_OR_REPLAY", "PORTABLE_IMPORT")
# Exact observed product codes only. Unknown exceptions must remain unknown.
FAILURE_CODES = {
    "V293_WORKER_LAUNCH_FAILED_BEFORE_NATIVE": "WORKER_LAUNCH",
    "PARTIAL_NATIVE_NEEDS_EXPLICIT_RECOVERY": "UNVERIFIED_ATTEMPT",
    "PARTIAL_NATIVE_OUTPUT_REQUIRES_EXPLICIT_RECOVERY": "UNVERIFIED_ATTEMPT",
    "TORN_JOURNAL_VERIFIED_NATIVE_RECEIPT_REQUIRED": "UNVERIFIED_ATTEMPT",
    "TORN_JOURNAL_PENDING_REQUIRED": "CACHE_INTEGRITY",
    "TORN_JOURNAL_TAIL_NOT_VERIFIED_PREFIX": "CACHE_INTEGRITY",
    "TORN_JOURNAL_TAIL_CHANGED": "CACHE_INTEGRITY",
    "TORN_OR_OVERSIZED_JOURNAL_LINE": "CACHE_INTEGRITY",
    "CACHED_NATIVE_INPUT_MISSING_OR_MODIFIED": "CACHE_INTEGRITY",
    "CACHE_NATIVE_BYTES_DIGEST_MISMATCH": "CACHE_INTEGRITY",
    "CACHE_RESULT_CHANGED": "CACHE_INTEGRITY",
    "CACHE_IDENTITY_MISMATCH": "CACHE_INTEGRITY",
    "RECORDED_NATIVE_CASE_BYTES_OR_SUMMARY_DRIFT": "CACHE_INTEGRITY",
    "SIMC_BINARY_SHA_CHANGED": "SESSION_IDENTITY",
    "SEALED_SESSION_IDENTITY_DRIFT": "SESSION_IDENTITY",
    "V293_SEALED_CONFIG_OR_MANIFEST_DRIFT": "SESSION_IDENTITY",
    "EXACT_ADAPTIVE_CONTEXT_IDENTITY_DRIFT": "SESSION_IDENTITY",
    "SOURCE_LOCKED_REQUEST_DRIFT": "SESSION_IDENTITY",
    "APPROVED_B_CHANGED": "SESSION_IDENTITY",
    "FLASK_F_NOT_SCENARIO": "SESSION_IDENTITY",
    "SIMC_JSON2_ABSENT_OR_TOO_LARGE": "NATIVE_OUTPUT",
    "SIMC_REPORT_VERSION": "NATIVE_OUTPUT",
    "SIMC_REVISION_CHANGED": "NATIVE_OUTPUT",
    "DPS_SAMPLE_COUNT": "NATIVE_OUTPUT",
    "DPS_MEAN_SEM_MISSING": "NATIVE_OUTPUT",
    "FINAL_NUMERIC_RATING_MISMATCH": "NATIVE_OUTPUT",
    "STATIC_C_COMPONENT_SUM_MISMATCH": "NATIVE_OUTPUT",
}


def failure_diagnostic(worker, progress, active):
    """Bounded classification of current failure; never authorize a retry.

    Older state files need no migration. Never attribute old progress errors
    to a newer blocked worker. Full original errors stay in existing logs.
    """
    if active or (worker.get("status") or progress.get("status")) not in (
            "BLOCKED_OR_PARTIAL", "PARTIAL_OR_BLOCKED"):
        return None
    reason = (worker.get("reason") if worker.get("status") else progress.get("error"))
    stage = worker.get("failure_stage")
    code = None
    category = "UNKNOWN"
    if isinstance(reason, str):
        # Worker exceptions have TypeName:CODE[:details]; launch uses CODE.
        kind, sep, message = reason.partition(":")
        candidate = message.split(":", 1)[0] if sep else kind
        if candidate in FAILURE_CODES:
            code, category = candidate, FAILURE_CODES[candidate]
        elif re.fullmatch(r"SIMC_NATIVE_EXIT_-?\d{1,10}_SEE_UNMODIFIED_STDERR", candidate):
            code, category = candidate, "NATIVE_EXIT"
        elif kind == "TimeoutExpired" and sep and stage == "NATIVE_OR_REPLAY":
            code, category = "NATIVE_PROCESS_TIMEOUT", "NATIVE_TIMEOUT"
    return {"category": category, "code": code,
            "stage": stage if stage in FAILURE_STAGES else None,
            "local_log": "V293_WORKER.log"}


def state(folder, status, *, reason=None, native_calls=None, failure_stage=None):
    item = {"schema": SCHEMA, "status": status}
    if reason is not None:
        item["reason"] = str(reason)[:500]
    if failure_stage in FAILURE_STAGES:
        item["failure_stage"] = failure_stage
    if native_calls is not None:
        item["new_native_this_invocation"] = native_calls
    durable.atomic(worker_state_path(folder), item)


def run_worker(folder, budget, batch, *, cache_only=False,
               portable_archive=None, portable_sha256=None,
               max_elapsed_seconds=900, continuous=False,
               case_timing_trace=False):
    folder = pathlib.Path(folder).resolve(strict=True)
    need(type(batch) is int and 0 <= batch <= 32,
         "V293_NATIVE_BATCH_LIMIT")
    need(type(max_elapsed_seconds) is int and
         60 <= max_elapsed_seconds <= 3600,
         "V293_ELAPSED_BOUND")
    need(not continuous or (not cache_only and not portable_archive),
         "V293_CONTINUOUS_REQUIRES_NATIVE_MODE")
    need(bool(portable_archive) == bool(portable_sha256),
         "V293_ARCHIVE_REQUIRES_APPROVED_SHA")
    need(not portable_archive or (cache_only and batch == 0),
         "V293_IMPORT_MUST_BE_ZERO_NATIVE")
    failure_stage = "SESSION_PREPARE"
    # Use the existing developer trace flag and worker log, not a new
    # journal or receipt. A failed/partial diagnostic cannot admit anything.
    timing=None
    deep=None
    if case_timing_trace and not cache_only and not portable_archive:
        import time
        started=time.perf_counter()
        started_epoch=time.time()
        marks=[]
        def timing(name):
            if len(marks)<64:
                marks.append({"phase":name,"elapsed_seconds":time.perf_counter()-started})
            if deep is not None:deep.mark(name)
        timing("V293_WORKER_ENTRY")
        def emit_timing(status):
            try:
                print("V293_WORKER_PREPARE_TIMING "+json.dumps({
                    "schema":"v293_worker_prepare_timing_v1",
                    "status":status,"marks":marks,
                    **({"deep_prepare":deep.report()} if deep is not None else {})},allow_nan=False),flush=True)
            except (OSError,ValueError):
                pass  # A diagnostic log failure must not affect the worker.
        def emit_group_run_timing(status):
            try:
                print("V293_WORKER_GROUP_RUN_TIMING "+json.dumps({
                    "schema":"v293_worker_group_run_timing_v1",
                    "status":status,"started_utc_epoch":started_epoch,
                    "observed_utc_epoch":time.time(),"marks":marks},allow_nan=False),flush=True)
            except (OSError,ValueError):
                pass  # Same diagnostic-only boundary as the preparation log.
    preparation_logged=False
    grouped_trace=False
    try:
        with sessions.worker_lock(folder):
            try:
                if timing is not None:timing("V293_LOCK_ACQUIRED")
                saved = config(folder)
                need(saved is not None and saved["native_budget"] == budget,
                     "V293_SESSION_CONFIG_NOT_SEALED")
                group_size=saved.get("research_profileset_group_size")
                grouped_trace=timing is not None and group_size is not None
                cubic=saved.get("research_cubic24",False)
                workers=saved.get("research_parallel_workers")
                joint_mode=saved.get("joint_execution",False)
                need((group_size,cubic,workers)==requested_execution_mode(folder),"LAB153_GROUP_MODE_IMMUTABLE")
                need(group_size is None or not portable_archive,"LAB153_GROUP_PORTABLE_IMPORT_UNSUPPORTED")
                if timing is not None:timing("V293_PREPARE_BEGIN")
                if timing is None:
                    prepared=prepare(folder,budget)
                else:
                    try:
                        from ssfindout_deep_prepare_trace import capture
                    except (ImportError,OSError):
                        prepared=prepare(folder,budget,_prepare_timing=timing)
                    else:
                        with capture() as deep:
                            prepared=prepare(folder,budget,_prepare_timing=timing)
                need(("joint_proposal" in prepared["context"])==joint_mode,"JOINT_SESSION_MODE_DRIFT")
                if group_size is not None:
                    combat=prepared["context"]["bundle"]["prepared"]["scenario"]["scenario"]["combat"]
                    durable.scenario.checked_research_group_size(group_size,combat.get("report_options"))
                if saved.get("establish_in_worker") is True:
                    # The first locked worker replaces ONLY the redundant parent
                    # replay. Full v096 source auth above and the same establish
                    # preflight must succeed; failed preparation leaves the seal
                    # intact and no RUNNING state or Native is authorized.
                    _establish_preflight(prepared,budget,group_size,cubic,workers,joint_mode)
                    need(config(folder)==saved,"V293_SEALED_CONFIG_OR_MANIFEST_DRIFT")
                    if timing is not None:timing("V293_WORKER_ADMISSION_FINISHED")
                if timing is not None:timing("V293_PREPARE_END")
                state(folder, "RUNNING")
                if timing is not None:
                    timing("V293_RUNNING_STATE_WRITTEN")
                    emit_timing("PREPARED")
                    preparation_logged=True
                path = prepared["paths"]
                output = path["output_dir"]
                if portable_archive:
                    failure_stage = "PORTABLE_IMPORT"
                    import v292_portable_native_case_cache as portable
                    result = portable.import_verified_archive(
                        prepared["context"], prepared["flask"],
                        path["native_binary"], output,
                        portable_archive, portable_sha256,
                        max_native_calls=budget)
                else:
                    failure_stage = "NATIVE_OR_REPLAY"
                    if grouped_trace:timing("V293_GROUP_RUN_BEGIN")
                    result = durable.run(
                        prepared["context"], prepared["flask"],
                        path["native_binary"], output,
                        max_native_calls=budget,
                        max_new_native_this_invocation=(0 if cache_only else None if continuous else batch),
                        cache_only=cache_only,
                        cancel_file=path["cancel_file"],
                        max_elapsed_seconds=max_elapsed_seconds,
                        recover_verified_partial=False,
                        recover_verified_journal_tail=True,
                        local_reuse_root=folder.parent if not cache_only else None,
                        open_folder=False,
                        **({"joint_execution":True} if joint_mode else {}),
                        **({"research_profileset_group_size":group_size,
                            **({"research_cubic24":True} if cubic else {}),
                            **({"research_parallel_workers":workers} if workers is not None else {})} if group_size is not None else
                           {"case_timing_trace":True} if case_timing_trace and not cache_only else {}))
                if grouped_trace:timing("V293_GROUP_RUN_END")
                state(folder, result["status"],
                      native_calls=result["new_native_this_invocation"])
                if grouped_trace:
                    timing("V293_TERMINAL_STATE_WRITTEN")
                    emit_group_run_timing(result["status"])
                return 0
            except Exception as exc:
                try:
                    state(folder, "BLOCKED_OR_PARTIAL",
                          reason=type(exc).__name__+":"+str(exc),
                          failure_stage=failure_stage)
                except Exception as persist_error:
                    print("V293_FAILURE_STATE_WRITE_BLOCKED:",
                          type(persist_error).__name__,str(persist_error),
                          file=sys.stderr,flush=True)
                raise
    except Exception as exc:
        if timing is not None and not preparation_logged:
            timing("V293_PREPARE_BLOCKED")
            emit_timing("BLOCKED")
        # A competing worker owns the shared v106 lock. Never overwrite its
        # running status or cancel marker when this invocation is rejected.
        # Log the original exception even if the worker-state file cannot
        # be updated. Failure diagnostics must not authorize a retry or
        # turn an unsuccessful worker into a successful invocation.
        print("V293_LONGRUN_BLOCKED:",type(exc).__name__,str(exc),
              file=sys.stderr,flush=True)

        if grouped_trace and preparation_logged:
            timing("V293_GROUP_RUN_BLOCKED")
            emit_group_run_timing("BLOCKED")
        return 3


def read_status(folder, active=False):
    saved = config(folder)
    if saved is None:
        return {"enabled": False, "native_calls_now": 0}
    budget = saved["native_budget"]
    stage = stage_path(folder,budget)
    output = stage/"simc_results"
    progress_file = output/"V291_PROGRESS.json"
    result_file = output/"V291_RESULT.json"
    worker_file = worker_state_path(folder)
    progress = (durable.read_json(progress_file)
                if progress_file.is_file() else {})
    worker = (durable.read_json(worker_file)
              if worker_file.is_file() else {})
    completed = progress.get("completed_cases",0)
    attempts = progress.get("native_attempts_cumulative",0)
    need(type(completed) is int and 0 <= completed <= budget and
         type(attempts) is int and 0 <= attempts <= budget,
         "V293_PROGRESS_BUDGET_DRIFT")
    # v291 also seals a report on a zero-observation pause. Its existence
    # alone cannot authorize a DPS result GET. Use the existing progress
    # count, not a second result-file parse on every status poll.
    result_file_saved=result_file.is_file()
    return {
        "enabled": True, "session_id": pathlib.Path(folder).name,
        "active": bool(active), "cancel_requested": (stage/"CANCEL").exists(),
        "result_file_saved": result_file_saved,
        "result_ready": result_file_saved and completed>0,
        "native_calls_now": 0,
        "failure_diagnostic": failure_diagnostic(worker, progress, active),
        "native_budget": budget,
        **({"establish_in_worker":True}
           if saved.get("establish_in_worker") is True else {}),
        "scout_iterations_per_CHMV":selected_scout_iterations(saved),
        **({"research_profileset_group_size":saved["research_profileset_group_size"],
            "profileset_execution":progress.get("experimental_profileset_group")}
           if "research_profileset_group_size" in saved else {}),
        **({"research_cubic24":True,"next_wave_candidates":
            {0:24,24:16,40:16,56:8,64:0}.get(completed)}
           if saved.get("research_cubic24") else {}),
        **({"research_parallel_workers":saved["research_parallel_workers"]}
           if "research_parallel_workers" in saved else {}),
        "progress": {
            "status": progress.get("status","NOT_STARTED"),
            "completed_jobs": completed, "planned_jobs": budget,
            "progress_percent": (100.0 * completed / budget),
            "native_attempts": attempts,
            "cache_hits":progress.get("verified_cached_this_invocation",0),
            "worker":worker,
            "error":progress.get("error")
        }
    }


def user_result(report):
    """Only map v291 actual measurements to the existing v113 display."""
    summary = report.get("summary")
    need(type(summary) is dict,
         "V293_RESULT_NO_OBSERVATIONS" if "summary" in report and
         summary is None and report.get("completed_cases")==0 else
         "V293_RESULT_SUMMARY_INVALID")
    need(report["confidence_for_display"] == 0.95 and
         report["no_global_optimum_proof"] is True,
         "V293_ONLY_REAL_95_NONOPTIMAL_RESULT")
    T = summary["final_T"]
    best = summary["observed_best_T"]
    need(T > 0 and sum(best.values()) == T,
         "V293_OBSERVED_T_MISMATCH")
    pair = report.get("confirmed_selected_pair_95")
    alternatives = []
    for alt in summary["material_alternatives"]:
        alternatives.append({
            "absolute_rating_T": alt["T"],
            "percent_of_final_T":{k:100.0*v/T for k,v in alt["T"].items()},
            "observed_dps_mean":alt["dps_mean"],
            "simc_sem":alt["dps_sem"],
            "observed_dps_loss_pct":100.0*alt["observed_relative_dps_loss"],
            "rating_moved_fraction_B":alt["fraction_B_moved"],
            "pairwise_95_label": alt["label"],
            **({"joint":alt["joint"]} if "joint" in alt else {})
        })
    return {
        "confidence_level":0.95, "global_optimum_proven":False,
        "base_B":summary["underlying_B"],
        "final_T":T, "fixed_O":summary["fixed_O"],
        "observed_first_choice":{
            "absolute_rating_T":best,
            "percent_of_final_T":{k:100.0*v/T for k,v in best.items()},
            "observed_dps_mean":summary["observed_best_dps"],
            "simc_sem":summary["observed_best_sem"],
            **({"joint":summary["observed_best_joint"]} if "observed_best_joint" in summary else {})},
        "observed_unique_candidates":summary["observed_unique_targets"],
        "material_near_alternatives":alternatives,
        # Display-only metadata from the saved summary. Never invent a
        # threshold for older records or change their canonical alternatives.
        **({"material_threshold_B_fraction":summary["material_threshold_B_fraction"]}
           if type(summary.get("material_threshold_B_fraction")) in (int,float)
           and 0<summary["material_threshold_B_fraction"]<=1 else {}),
        "confirmation_pair_direction_supported_at_95": bool(
            pair and pair["pairwise_direction_supported"]),
        "selected_pair_95_only":True,
        "selection_multiplicity_corrected":False
    }


def read_result(folder):
    saved = config(folder)
    need(saved is not None, "V293_NOT_CONFIGURED")
    path = stage_path(folder,saved["native_budget"])/"simc_results"/"V291_RESULT.json"
    need(path.is_file(), "V293_RESULT_NOT_READY")
    report = durable.read_json(path)
    return _result_projection(folder,saved,report,user_result(report))


def _result_projection(folder,saved,report,result):
    """Project a single already-read report for either saved-result consumer."""
    return {"session_id":pathlib.Path(folder).name,
            "status":report["status"],
            "completed_cases":report.get("completed_cases"),
            "native_calls_cumulative":report["native_attempts_cumulative"],
            "cache_hits_this_run":report["verified_cache_cases_this_invocation"],
            "scout_iterations_per_CHMV":selected_scout_iterations(saved),
            "user_result":result,
            **({"research_cubic24":report["experimental_cubic24"]}
               if "experimental_cubic24" in report else {}),
            **({"profileset_execution":report["experimental_profileset_group"]}
               if "experimental_profileset_group" in report else {}),
            **({"profileset_parallel_execution":report["experimental_profileset_parallel"]}
               if "experimental_profileset_parallel" in report else {}),
            **({"joint_group_execution":report["joint_group_execution"],
                "joint_scope":{"verified_tuple_count":len(report["joint_proposal_identity"]["source_owned_compatibility"]["allowed_tokens"]),
                               "pending_count":len(report["joint_proposal_identity"]["source_owned_compatibility"]["pending"])}}
               if "joint_group_execution" in report else {}),
            "confirmed_selected_pair_95":report.get("confirmed_selected_pair_95"),
            "selected_from_multiple_candidates":True,
            "global_optimum_proven":False}


def accepted_input_choices(assignments):
    """Project six display positions from the already receipt-bound input.

    This is proof of input used for the saved observation, not effect/proc
    verification. No request tokens, current catalogue or extra file reads.
    Inherent/bonus-driven embellishments cannot be classified from syntax.
    """
    def unknown():
        return {"state":"UNKNOWN"}
    def token(value):
        return (value if type(value) is str and
                re.fullmatch(r"[a-zA-Z0-9_]{1,90}",value) and
                value!="source_default" else None)
    def item_fields(value):
        if type(value) is not str:
            return {}
        fields={}
        for part in value.split(","):
            key,sep,val=part.partition("=")
            if not sep or key not in ("id","embellishment"):
                continue
            if key in fields:
                return {}
            fields[key]=val
        return fields
    def physical_id(fields):
        value=fields.get("id")
        if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,8}",value):
            return int(value)
        return None
    choices={}
    for key in ("flask","potion"):
        value=token(assignments.get(key))
        choices[key]=({"state":"INPUT_DISABLED" if value=="disabled" else
                       "INPUT_TOKEN","token":value} if value else unknown())
    for slot in ("trinket1","trinket2"):
        iid=physical_id(item_fields(assignments.get(slot)))
        choices[slot]=({"state":"INPUT_ITEM","item_id":iid} if iid else unknown())
    # Order by physical slot, not a fabricated proc priority or user row order.
    explicit=[]
    for slot in sorted(sessions.bootstrap.item_mod.SLOTS):
        fields=item_fields(assignments.get(slot))
        value=token(fields.get("embellishment"))
        iid=physical_id(fields)
        if value and value!="disabled" and iid:
            explicit.append({"state":"INPUT_EXPLICIT_EMBELLISHMENT",
                             "slot":slot,"item_id":iid,"token":value})
    for i in range(2):
        choices["embellishment"+str(i+1)]=(explicit[i]
            if len(explicit)<=2 and i<len(explicit) else unknown())
    return {"source":"RECEIPT_BOUND_NATIVE_INPUT",
            "embellishment_scope":"EXPLICIT_INPUT_OPTIONS_ONLY",
            "inherent_embellishment_status":"NOT_CLASSIFIED",
            "explicit_embellishment_count":len(explicit),
            "choices":choices,"independent_effect_verification":False}


def selected_saved_budget_context(scenario_document, identity, user, result):
    """Read-only arithmetic from the v435-bound final scenario, not exact G.

    v061's manual_total is internal B even for user auto-ilvl mode.
    Never reclassify it as a manually entered final T. No original reference
    or individual E/L values are inferred from the residual.
    """
    try:
        binding=identity.get("v435_selected_source_identity")
        if (type(binding) is not dict or
                binding.get("schema")!="v435_selected_fresh_session_key_preview_v1"):
            return None
        normalized=durable.scenario.normalize(scenario_document)
        cfg=normalized["scenario"]
        budget=normalized["budget"]
        target=user["target"]
        B,J,F,T=(result["base_B"],budget["J"],budget["F"],result["final_T"])
        O=budget["external_temporary_rating"]
        requested=target["final_T"]
        if (normalized["scenario_digest"]!=binding.get("v434_scenario_digest") or
                cfg["source"]["profile_sha256"]!=binding.get("v434_source_profile_sha256") or
                cfg["target"]["ilevel"]!=target["ilevel"] or
                cfg["target"]["mode"]!="manual_total" or
                any(type(x) is not int or x<0 for x in (B,J,F,T)) or
                B<=0 or B<J+F or
                B!=budget["T"] or O!=result["fixed_O"] or
                B+sum(O.values())!=T or
                (requested is not None and
                 (type(requested) is not int or requested!=T))):
            return None
        return {
            "source":"V435_BOUND_FINAL_SCENARIO_AND_ACCEPTED_RESULT",
            "mode":"AUTO_ILEVEL" if requested is None else "MANUAL_FINAL_T",
            "base_B":B,"final_T":T,"J":J,"F":F,"fixed_O":dict(O),
            "residual_B_minus_J_F":B-J-F,
            "residual_basis":("EFFECTIVE_G_BUDGET_INCLUDES_E"
                              if requested is None else
                              "MANUAL_REMAINING_BUDGET_NOT_MEASURED_G"),
            "reference_G_exact":False,
            "reference_delta_attributed":False,
        }
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError):
        # Optional display evidence must never invalidate a saved DPS result.
        return None


# Display-only projection of ONE already accepted Native candidate.
# No worker, environment build, profile regeneration or JSON2 revalidation.
def _accepted_best(folder):
    """Single owner of saved observation -> exact case selection and input receipt."""
    folder=pathlib.Path(folder).resolve()
    saved=config(folder)
    need(saved is not None,"V959_RESULT_CONTEXT_NOT_RECORDED")
    output=stage_path(folder,saved["native_budget"])/"simc_results"
    report=durable.read_json(output/"V291_RESULT.json")
    result=user_result(report)
    best=result["observed_first_choice"]
    # Reuse original journal parser and same higher-iterations/tie-key
    # precedence as v094._candidate_summary, not another search policy.
    rows=durable._load_journal(output/"V291_JOURNAL.jsonl")
    need(len(rows)==report["completed_cases"],"V959_RESULT_CONTEXT_CHANGED")
    matching=[r for r in rows if r["final_T"]==best["absolute_rating_T"]]
    need(bool(matching),"V959_RESULT_CONTEXT_NOT_RECORDED")
    row=max(matching,key=lambda r:(r["iterations"],r["case_key"]))
    need(row["dps_mean"]==best["observed_dps_mean"] and
         row["dps_sem"]==best["simc_sem"],"V959_RESULT_CONTEXT_CHANGED")
    group_evidence=None
    identity=durable.read_json(folder/"V106_SESSION_IDENTITY.json")
    user=durable.read_json(folder/"user.json")
    if "profileset_group_start" in row:
        import lab152_saved_group_result as grouped
        native,raw,group_evidence=grouped.resolve(output,rows,row,identity,saved,report)
        case=None
    else:
        case=durable.case_folder(output,row["index"])
        need(case.resolve()==case and case.is_relative_to(folder),
             "V959_RESULT_CONTEXT_NOT_RECORDED")
        native=durable.read_json(case/"native_receipt.json")
        need(native.get("status") in ("PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT",
                                       "PASS_NATIVE_DPS_AND_RATING") and
             all(native.get(k)==v for k,v in {
                 "case_key":row["case_key"],"target":row["final_T"],
                 "iterations":row["iterations"],"input_sha256":row["input_sha256"],
                 "native_json_sha256":row["native_sha256"],
                 "dps_mean":row["dps_mean"],"dps_sem":row["dps_sem"],
                 "dps_samples":row["samples"]}.items()),"V959_RESULT_CONTEXT_CHANGED")
        path=case/"input.simc"
        need(path.is_file() and not path.is_symlink() and
             0<path.stat().st_size<=2_000_000,"V959_RESULT_CONTEXT_NOT_RECORDED")
        raw=path.read_bytes()
        need(hashlib.sha256(raw).hexdigest()==row["input_sha256"],
             "V959_RESULT_CONTEXT_CHANGED")
    # Stored session identity, not the form currently open in the browser.
    need(identity.get("schema")==sessions.SCHEMA and identity.get("user")==user and
         sessions.sha(sessions.canonical(identity).encode("utf8"))[:20]==folder.name and
         native.get("simc_binary_sha256")==identity.get("simc_binary_sha256") and
         isinstance(identity.get("simc_binary_sha256"),str),
         "V959_RESULT_CONTEXT_CHANGED")
    return folder,saved,report,result,row,case,native,raw,identity,user,group_evidence


def result_context(folder, *, include_result=False):
    """When requested, project result and context from one verified snapshot."""
    folder,saved,report,result,row,case,native,raw,identity,user,group_evidence=_accepted_best(folder)
    profile_fields=("race","spec","talents","level","role","fight_style",
        "desired_targets","max_time","vary_combat_length","fixed_time",
        "optimal_raid","default_actions","food","flask","potion","augmentation",
        "temporary_enchant","iterations","omnium_talents","external_buffs.pool")
    slots=sessions.bootstrap.item_mod.SLOTS
    applied_modules=user.get("season_modules",[])
    module_settings={}
    for module in applied_modules:
        for key,value in module["assignments"].items():
            need(key not in module_settings,"V959_RESULT_CONTEXT_CHANGED")
            module_settings[key]=value
    allowed=set(profile_fields)|set(slots)|{"gear_"+s for s in durable.scenario.STATS}|set(module_settings)
    assignments={}
    for line in raw.decode("utf8").splitlines():
        if line.startswith("#") or "=" not in line:continue
        key,value=line.split("=",1)
        if key not in allowed:continue
        need(key not in assignments and len(value)<=4096,
             "V959_RESULT_CONTEXT_CHANGED")
        assignments[key]=value
    need(assignments.get("talents")==user["character"]["talents"] and
         assignments.get("iterations")==str(row["iterations"]) and
         all(assignments.get(k)==v for k,v in module_settings.items()),
         "V959_RESULT_CONTEXT_CHANGED")
    # Tier rows are configured physical pieces, not independent effect or
    # proc certification. Cross-check against the actual input's slot IDs.
    tiers=None
    saved_budget=None
    manifest=durable.read_json(source_manifest(folder))
    scenario_value=manifest.get("scenario_json")
    if isinstance(scenario_value,str):
        p=pathlib.Path(scenario_value)
        p=(p if p.is_absolute() else folder/"generated"/p).resolve()
        if p.is_relative_to(folder/"generated") and p.is_file():
            try:
                # Reuse the scenario read already used for the tier display.
                # A corrupt/oversized optional document cannot expand I/O.
                with p.open("rb") as stream:
                    raw_scenario=stream.read(524289)
                if len(raw_scenario)>524288:
                    raise ValueError("OPTIONAL_SCENARIO_TOO_LARGE")
                scenario_document=json.loads(raw_scenario)
                saved_budget=selected_saved_budget_context(
                    scenario_document,identity,user,result)
                candidate=scenario_document["equipment"]["tier"]
                if (isinstance(candidate,list) and len(candidate)==4 and
                    len({t["slot"] for t in candidate})==4 and
                    all(t["slot"] in slots and ("id="+str(t["item_id"])) in
                        assignments.get(t["slot"],"").split(",") for t in candidate)):
                    tiers=[{"slot":t["slot"],"item_id":t["item_id"]}
                           for t in candidate]
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                pass
    context={"schema":"v959_saved_result_context_v1",
        "session_id":folder.name,"native_calls_cumulative":report["native_attempts_cumulative"],
        "user_result":result,"user":user,
        "revision":identity["simc_revision"],
        "game_build":(identity.get("current_season_source_catalog") or {}).get("game_build"),
        "scout_iterations_per_CHMV":selected_scout_iterations(saved),
        "simc_reported_revision":native.get("native_revision"),
        "candidate":{"iterations":row["iterations"],"samples":row["samples"],
                     "phase":row["phase"],"case_key":row["case_key"],
                     **({"joint_allocation":row["joint_allocation"],
                         "joint_native_options":row["joint_native_options"]}
                        if "joint_allocation" in row else {})},
        "accepted_input_choices":accepted_input_choices(assignments),
        "saved_budget_context":saved_budget,
        "profile_settings":{k:assignments.get(k) for k in profile_fields},
        **({"applied_season_modules":applied_modules} if applied_modules else {}),
        "equipment":{k:assignments[k] for k in sorted(slots) if k in assignments},
        "configured_tier_pieces":tiers,
        "raw_gear_override":{k:assignments.get("gear_"+k) for k in durable.scenario.STATS},
        **({"external_trinkets":native["external_trinkets"],
            "native_static_rating_including_known_trinkets":
                native["native_static_rating_including_known_trinkets"]}
           if "external_trinkets" in native else {}),
        "native_calls_now":0,"network_calls_now":0,
        "saved_receipt_only":True,"independent_effect_verification":False}
    if group_evidence is not None:
        context["profileset_evidence"]={
            "group_start":group_evidence["group_start"],"slot":group_evidence["slot"],
            "attempt":group_evidence["attempt"],"executed_batch_sha256":row["input_sha256"],
            "profile_is_reconstructed_not_executed":True,
            "source_profile_sha256":group_evidence["source_profile_sha256"]}
    if include_result:
        return _result_projection(folder,saved,report,result),context
    return context


def export_best(folder,expected_case_key,expected_native_calls):
    """Opt-in exact saved pair only; no source rebuild, Native or session writes."""
    folder,saved,report,result,row,case,native,raw,identity,user,group_evidence=_accepted_best(folder)
    need(row["case_key"]==expected_case_key and
         report["native_attempts_cumulative"]==expected_native_calls,
         "V959_RESULT_CONTEXT_CHANGED")
    # The existing Native cache ingestion limit also bounds export memory.
    # Read only the accepted case; never traverse/copy the workspace.
    if group_evidence is not None:
        observed=group_evidence["observed"]
    else:
        path=case/"result.json"
        need(path.is_file() and not path.is_symlink() and path.resolve()==path,
             "RESULT_EXPORT_NATIVE_MISSING")
        import v046_static_item_cache as cache
        with path.open("rb") as stream:
            observed=stream.read(cache.MAX_NATIVE_BYTES+1)
        need(0<len(observed)<=cache.MAX_NATIVE_BYTES,"RESULT_EXPORT_SIZE_LIMIT")
        need(hashlib.sha256(observed).hexdigest()==row["native_sha256"],
             "RESULT_EXPORT_NATIVE_HASH_MISMATCH")
    # Do not regenerate SimC or redact original bytes silently. The original
    # profile and JSON may include character names, talents and local paths.
    meta={"schema":"ssfindout_best_observation_export_v1",
          "session_id":folder.name,"status":report["status"],
          "native_calls_cumulative":report["native_attempts_cumulative"],
          "completed_cases":report["completed_cases"],
          "selection":"OBSERVED_FIRST_CHOICE_NOT_GLOBAL_OPTIMUM",
          "case_key":row["case_key"],"case_index":row["index"],
          "iterations":row["iterations"],"samples":row["samples"],
          "phase":row["phase"],"simc_binary_sha256":identity["simc_binary_sha256"],
          "requested_revision":identity["simc_revision"],
          "native_revision":native.get("native_revision"),
          "simc_seed":row.get("simc_seed"),
          "user_result":result,
          "sha256":{"input.simc":row["input_sha256"],
                    "result.json":row["native_sha256"]},
          "original_bytes":True,"native_calls_now":0,
          "privacy_notice":"Original SimC files may contain character information and local paths. Review before sharing."}
    if "reported_iterations" in native:
        meta.update(reported_iterations=native["reported_iterations"],
                    actual_threads=native["actual_threads"])
    if "external_trinkets" in native:
        meta["external_trinkets"]=native["external_trinkets"]
        meta["native_static_rating_including_known_trinkets"]=native["native_static_rating_including_known_trinkets"]
    if group_evidence is not None:
        meta.update(schema="ssfindout_best_profileset_observation_export_v1",
            original_bytes=False,executed_batch_original_bytes=True,
            selected_json2_original_bytes=True,candidate_profile_executed=False,
            profileset_evidence={k:group_evidence[k] for k in (
                "group_start","slot","attempt","ordinary_case_key",
                "source_profile_sha256","scenario_digest")},
            sha256={"executed_batch.simc":row["input_sha256"],
                    "candidate.simc":group_evidence["ordinary_input_sha256"],
                    "result.json":row["native_sha256"]})
    with io.BytesIO() as output:
        with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            if group_evidence is None:
                z.writestr("input.simc",raw)
            else:
                z.writestr("executed_batch.simc",group_evidence["batch"])
                z.writestr("candidate.simc",raw)
            z.writestr("result.json",observed)
            z.writestr("observation.json",json.dumps(meta,sort_keys=True,ensure_ascii=False,
                allow_nan=False,indent=2)+"\n")
        return output.getvalue()


def main(argv=None):
    p = argparse.ArgumentParser(description="P1-3 existing v291 long-run local worker")
    p.add_argument("--session",required=True)
    p.add_argument("--max-native-calls",type=int,required=True)
    p.add_argument("--batch",type=int,default=4)
    p.add_argument("--max-elapsed-seconds",type=int,default=900)
    p.add_argument("--cache-only",action="store_true")
    p.add_argument("--continuous",action="store_true")
    p.add_argument("--portable-archive")
    p.add_argument("--portable-sha256")
    x=p.parse_args(argv)
    # Developer measurement only. The existing launcher passes its environment
    # to this child; no change to source seals, budgets or ordinary defaults.
    # Cache-only/import paths retain their existing behavior.
    trace=(os.environ.get("SSFINDOUT_CASE_TIMING_TRACE")=="1" and
           not x.cache_only and not x.portable_archive)
    return run_worker(x.session,x.max_native_calls,x.batch,
                      cache_only=x.cache_only,
                      portable_archive=x.portable_archive,
                      portable_sha256=x.portable_sha256,
                      max_elapsed_seconds=x.max_elapsed_seconds,continuous=x.continuous,
                      **({"case_timing_trace":True} if trace else {}))


if __name__=="__main__":
    raise SystemExit(main())
