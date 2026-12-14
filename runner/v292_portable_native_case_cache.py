#!/usr/bin/env python3
"""v292: verified portability of source-bound SimC cases across output paths.

The old Native input, JSON2 and v065 receipt MUST validate under the exact
original request. The unmodified JSON2 is separately validated against the
new request. No SimC execution or change to existing v064/v065 validators.
"""
from __future__ import annotations

import hashlib
import heapq
import io
import json
import os
import pathlib
import re
import shutil
import stat
import tempfile
import time
import zipfile

import v063_numeric_injection as numeric
import v291_durable_multiscale_native_runner as runner

SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_ARCHIVE_BYTES = 64_000_000
MAX_EXPANDED_BYTES = 160_000_000
MAX_FILE_BYTES = 50_000_000
MAX_CASES = 32


def need(ok, reason):
    runner.need(ok, "PORTABLE_" + reason)


def _load_zip(path, expected_sha):
    need(type(expected_sha) is str and SHA.fullmatch(expected_sha),
         "EXACT_ORIGINAL_ARCHIVE_SHA_REQUIRED")
    path = pathlib.Path(path).resolve(strict=True)
    need(path.is_file() and 0 < path.stat().st_size <= MAX_ARCHIVE_BYTES,
         "BOUNDED_ARCHIVE_FILE_REQUIRED")
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == expected_sha,
         "ORIGINAL_ARCHIVE_SHA_MISMATCH")
    archive = zipfile.ZipFile(io.BytesIO(raw))
    seen, expanded = set(), 0
    for item in archive.infolist():
        need(item.filename not in seen and not item.is_dir(),
             "DUPLICATE_OR_DIRECTORY_MEMBER")
        seen.add(item.filename)
        mode = item.external_attr >> 16 & 0o170000
        need(mode in (0, 0o100000), "NONREGULAR_ARCHIVE_MEMBER")
        need(0 <= item.file_size <= MAX_FILE_BYTES,
             "OVERSIZED_ARCHIVE_MEMBER")
        expanded += item.file_size
        need(expanded <= MAX_EXPANDED_BYTES, "ARCHIVE_EXPANSION_LIMIT")
    return archive, seen


def _current_seal(context, flask, binary, limit):
    binary = pathlib.Path(binary).resolve(strict=True)
    identity = context["identity"]
    with binary.open("rb") as executable:
        binary_sha=hashlib.file_digest(executable,"sha256").hexdigest()
    need(binary_sha == identity["binary_sha256"], "BINARY_BYTES_CHANGED")
    need(runner.adaptive.identity(context["bundle"],
         identity["binary_sha256"], identity["revision"],
         identity["scout_iterations"],
         identity["confirm_iterations"]) == identity,
         "UNVERIFIED_CURRENT_CONTEXT")
    scenario = context["bundle"]["prepared"]["scenario"]
    need(type(limit) is int and 1 <= limit <=
         scenario["scenario"]["runtime"]["max_native_calls"],
         "CURRENT_NATIVE_BUDGET_EXCEEDED")
    runner.scenario.vector(flask, "V292_FLASK_F")
    need(sum(flask.values()) == scenario["budget"]["F"],
         "CURRENT_FLASK_BUDGET_CHANGED")
    B, lower, upper = runner.constraints.bounds(
        scenario, runner.adaptive.feasible_budget(context, flask))
    need(B == identity["base_B"] and
         identity["scout_iterations"] < identity["confirm_iterations"],
         "CURRENT_BASE_OR_ITERATIONS_CHANGED")
    seal = {
        "schema": runner.SCHEMA,
        "policy_sha256": hashlib.sha256(
            pathlib.Path(runner.search.__file__).read_bytes()).hexdigest(),
        "context": identity,
        "flask_F": flask,
        "max_native_calls": limit,
        "scout_iterations": identity["scout_iterations"],
        "confirm_iterations": identity["confirm_iterations"],
        "B": B,
        "lower": runner.constraints.to_target(lower),
        "upper": runner.constraints.to_target(upper),
        "statistical_confidence": 0.95,
    }
    return seal, (B, lower, upper)


def _same_context(origin, active):
    need(type(origin) is dict and type(active) is dict,
         "SOURCE_CONTEXT_REQUIRED")
    a, b = dict(origin), dict(active)
    old_env = a.pop("admitted_season_environment_identity", None)
    new_env = b.pop("admitted_season_environment_identity", None)
    need(a == b, "SIMC_PROFILE_SCENARIO_BINARY_OR_OPTIONS_CHANGED")
    need((old_env is None) == (new_env is None),
         "ENVIRONMENT_ATTESTATION_PRESENCE_DRIFT")
    if old_env is not None:
        keys = {"environment_build_receipt_sha256",
                "environment_manifest_sha256",
                "source_catalog_artifact_sha256", "source_input_sha256"}
        need(type(old_env) is dict and type(new_env) is dict and
             set(old_env) == keys and set(new_env) == keys and
             all(type(x) is str and SHA.fullmatch(x) for x in
                 (*old_env.values(), *new_env.values())),
             "ENVIRONMENT_ATTESTATION_STRUCTURE_DRIFT")
        # Only source wrapper receipt/input hashes may vary across runs.
        # Actual catalog, scenario, exact slots and whole profile must match.
        need(old_env["source_catalog_artifact_sha256"] ==
             new_env["source_catalog_artifact_sha256"],
             "SEASON_SOURCE_CATALOG_CHANGED")


def _original_json2(source, index):
    paths = [s.partition("=")[2] for s in source.splitlines()
             if s.startswith("json2=")]
    need(len(paths) == 1 and paths[0] and
         pathlib.Path(paths[0]).is_absolute(),
         "ORIGINAL_ABSOLUTE_JSON2_DESTINATION_REQUIRED")
    p = pathlib.Path(paths[0])
    need(p.name == "result.json" and p.parent.name == "native" and
         p.parent.parent.name == "case_%05d" % index,
         "ORIGINAL_CASE_DESTINATION_DRIFT")
    return p


def _verify_case(archive, old, context, flask, destination, index, bounds, history, limit):
    plan = {k: old[k] for k in ("index", "phase", "target", "iterations")}
    need(plan["index"] == index, "ORIGIN_JOURNAL_OUT_OF_ORDER")
    B, lower, upper = bounds
    proposed = runner.search.next_plan(
        history, total=B, lower=lower, upper=upper,
        native_calls_used=index, max_native_calls=limit,
        scout_iterations=context["identity"]["scout_iterations"],
        confirmation_iterations=context["identity"]["confirm_iterations"],
        max_iterations=context["identity"]["confirm_iterations"])
    next_req = proposed["next_request"]
    need(next_req is not None and
         all(next_req[k] == plan[k] for k in ("target", "phase", "iterations")),
         "POLICY_SEQUENCE_CHANGED")
    root = "cases/case_%05d/" % index
    old_bytes = archive.read(root + "input.simc")
    native_bytes = archive.read(root + "result.json")
    original_receipt_raw = archive.read(root + "native_receipt.json")
    original_receipt = json.loads(original_receipt_raw)
    original_source = old_bytes.decode("utf8")
    old_path = _original_json2(original_source, index)
    mode = runner._mode(plan["phase"], plan["iterations"],
                        context["identity"])
    old_request = runner.adaptive.request(
        context, plan["target"], flask, old_path, phase=mode)
    need(old_request["input"].encode("utf8") == old_bytes and
         old_request["input_sha256"] ==
         hashlib.sha256(old_bytes).hexdigest(),
         "ORIGINAL_EXACT_SIMC_SOURCE_NOT_REPRODUCIBLE")
    new_request, _ = runner._request(
        context, flask, destination, plan)
    need(old_request["case_key"] == new_request["case_key"] ==
         old["case_key"], "PATH_INVARIANT_CASE_KEY_DRIFT")
    need(numeric.input_parts(original_source) ==
         numeric.input_parts(new_request["input"]) and
         old_request["target"] == new_request["target"] and
         old_request["iterations"] == new_request["iterations"],
         "NON_JSON2_SIMC_INPUT_DRIFT")
    calibration = {"native_revision": context["identity"]["revision"]}
    # Reuse original v064 complete byte/source/static-CHMV/DPS acceptance.
    runner.engine.evaluator.verify_disk_cache(
        old_request, calibration, original_receipt, native_bytes)
    doc = json.loads(native_bytes)
    old_actual = runner.oil.ingest_native(old_request, doc, native_bytes)
    old_actual["simc_seed"] = runner._source_seed(doc, original_receipt)
    expected = runner._compact(old_request, old_actual, old["source"], plan)
    if old.get("simc_seed") is None and expected["simc_seed"] is not None:
        expected["simc_seed"] = None
    need(expected == old, "ORIGINAL_JOURNAL_NATIVE_SHA_DRIFT")
    # Revalidate the UNMODIFIED JSON2 under the new exact destination.
    new_actual = runner.oil.ingest_native(new_request, doc, native_bytes)
    new_actual["simc_seed"] = runner._source_seed(doc, original_receipt)
    new_receipt = runner.engine.evaluator.ingest_native(
        new_request, doc, calibration, native_bytes)
    new_receipt["simc_seed"] = new_actual["simc_seed"]
    digest = hashlib.sha256(native_bytes).hexdigest()
    need(digest == new_actual["native_json_sha256"] ==
         new_receipt["native_json_sha256"],
         "CURRENT_NATIVE_JSON2_REVALIDATION_DRIFT")
    row = runner._compact(new_request, new_actual,
                          "PORTABLE_REVALIDATED_NATIVE", plan)
    provenance = {
        "schema": "v292_portable_case_provenance_v1",
        "original_case_key": old["case_key"],
        "original_input_sha256": old["input_sha256"],
        "original_native_sha256": old["native_sha256"],
        "original_receipt_sha256":
            hashlib.sha256(original_receipt_raw).hexdigest(),
        "current_input_sha256": new_request["input_sha256"],
        "native_reexecuted": False,
    }
    return (plan, new_request, new_receipt, native_bytes, row, provenance)


# Opportunistic same-workspace lookup. This is not a new cache database
# or an admission requirement. Existing sessions keep their exact seals.
MAX_LOCAL_LOOKUPS = 48


def _local_read(root, path, limit=MAX_FILE_BYTES):
    """Read one bounded regular file below the workspace; no symlink hops."""
    path = pathlib.Path(path)
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        need(not current.is_symlink() and current.resolve() == current,
             "LOCAL_SOURCE_LINK")
    need(path.is_file() and 0 < path.stat().st_size <= limit,
         "LOCAL_SOURCE_FILE_BOUND")
    raw = path.read_bytes()
    need(0 < len(raw) <= limit, "LOCAL_SOURCE_FILE_BOUND")
    return raw


class _LocalCaseReader:
    """Use the existing v292 verifier against the real local case layout."""
    def __init__(self, root, output):
        self.root = root
        self.output = output
        self.bytes_read = 0

    def read(self, name):
        parts = pathlib.PurePosixPath(name).parts
        need(len(parts) == 3 and parts[0] == "cases" and
             re.fullmatch(r"case_[0-9]{5}", parts[1]) and
             parts[2] in ("input.simc", "result.json", "native_receipt.json"),
             "LOCAL_CASE_MEMBER_INVALID")
        raw = _local_read(self.root, self.output / parts[0] /
                          parts[1] / "native" / parts[2])
        self.bytes_read += len(raw)
        return raw


def _recent_local_sources(root, rel, *, stopped=lambda:False):
    """Same bounded recent-origin selection; avoid resolving every path.

    Directory entry metadata and the journal's regular-file mtime are
    discovery hints only. Resolve shortlisted source paths exactly as before.
    If any shortlisted source is unsafe or changed, run the original
    validated discovery, so an invalid high-mtime locator cannot hide a
    legitimate older origin. The full original seal/case validator follows.
    No persistent negative cache or new database.
    """
    def candidates(strict):
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index%128==0 and stopped():
                    return
                if (entry.name==rel.parts[0] or
                        not re.fullmatch(r"[a-f0-9]{20}",entry.name)):
                    continue
                try:
                    if not entry.is_dir(follow_symlinks=False) or entry.is_symlink():
                        continue
                    source=root/entry.name
                    source=source.joinpath(*rel.parts[1:])
                    journal=source/"V291_JOURNAL.jsonl"
                    if strict and source.resolve()!=source:
                        continue
                    info=journal.stat(follow_symlinks=False)
                    if stat.S_ISREG(info.st_mode):
                        yield (info.st_mtime_ns,str(source),source)
                except OSError:
                    continue
    shortlist=heapq.nlargest(MAX_LOCAL_LOOKUPS,candidates(False))
    if stopped():
        return []
    for stamp,_,source in shortlist:
        try:
            journal=source/"V291_JOURNAL.jsonl"
            if (source.resolve()!=source or journal.is_symlink() or
                    not journal.is_file() or journal.stat().st_mtime_ns!=stamp):
                break
        except OSError:
            break
    else:
        return shortlist
    # Keep the legacy exact path filter for abnormal candidates.
    return heapq.nlargest(MAX_LOCAL_LOOKUPS,candidates(True))


def reuse_local_verified_prefix(context, flask, destination, sessions_root,
                                *, seal, bounds, cancel_file=None,
                                max_elapsed_seconds=None):
    """Best-effort import of one equivalent committed prefix into a NEW run.

    The caller has already independently authenticated the active context,
    binary and bounds. Original session provenance may differ only as in
    v292's existing explicit archive contract. Reconstruct every proposal
    and original input, validate original receipt/JSON2 and seed, then
    rebind to the new path. Never copy pending/failed attempts, modify the
    origin, or reuse data after a current session exists.
    """
    root = pathlib.Path(sessions_root).resolve()
    destination = pathlib.Path(destination)
    try:
        rel = destination.relative_to(root)
        need(len(rel.parts) == 4 and
             re.fullmatch(r"[a-f0-9]{20}", rel.parts[0]) and
             rel.parts[1] == "generated" and
             rel.parts[2] == "v291_longrun_%d" % seal["max_native_calls"] and
             rel.parts[3] == "simc_results", "LOCAL_DESTINATION_SCOPE")
        need(not destination.exists() and not destination.is_symlink() and
             destination.parent.resolve() == destination.parent,
             "LOCAL_DESTINATION_NOT_NEW")
        started = time.monotonic()
        def stopped():
            return ((cancel_file is not None and pathlib.Path(cancel_file).exists()) or
                    (max_elapsed_seconds is not None and
                     time.monotonic() - started >= max_elapsed_seconds))
        if stopped():
            return False
        # Discovery remains bounded to the same recent candidate count.
        # Full path resolution normally touches only the shortlist.
        for _, _, source in _recent_local_sources(root,rel,stopped=stopped):
            if stopped():
                return False
            try:
                former = json.loads(_local_read(root,source/"V291_SESSION.json",1_000_000))
                current = dict(seal)
                need(type(former) is dict, "LOCAL_SESSION_SEAL_INVALID")
                _same_context(former.pop("context", None), current.pop("context", None))
                need(former == current, "LOCAL_SESSION_POLICY_OR_BUDGET_CHANGED")
                journal_raw = _local_read(root, source/"V291_JOURNAL.jsonl",20_000_000)
                need(journal_raw.endswith(b"\n"), "LOCAL_JOURNAL_TORN")
                lines = journal_raw.splitlines()
                need(1 <= len(lines) <= seal["max_native_calls"] and
                     all(len(line) < 12_000 for line in lines), "LOCAL_JOURNAL_BOUND")
            except (OSError, ValueError, TypeError, KeyError):
                continue
            # Try only one compatible origin, and stream one case at a time.
            # Failed optional reuse never turns past corruption into a new
            # execution prerequisite. The destination remains absent.
            stage = pathlib.Path(tempfile.mkdtemp(prefix=".v292-local-",
                                                   dir=destination.parent))
            try:
                reader = _LocalCaseReader(root, source)
                runner.atomic(stage / "V291_SESSION.json", seal)
                history = []
                for index, line in enumerate(lines):
                    if stopped():
                        return False
                    old = json.loads(line)
                    need(type(old) is dict and old.get("source") in
                         ("NEW_NATIVE","CACHED_VERIFIED_NATIVE","PORTABLE_REVALIDATED_NATIVE"),
                         "LOCAL_ORIGIN_MUST_BE_VERIFIED_NATIVE")
                    plan, req, receipt, native, row, provenance = _verify_case(
                        reader, old, context, flask, destination, index,
                        bounds, history, seal["max_native_calls"])
                    # Reuse the existing archive expansion budget as a
                    # bounded local copy budget. A longer valid prefix
                    # can continue normally after the copied prefix.
                    if reader.bytes_read > MAX_EXPANDED_BYTES:
                        break
                    folder = runner.case_folder(stage,index)
                    folder.mkdir(parents=True)
                    (folder/"input.simc").write_bytes(req["input"].encode("utf8"))
                    (folder/"result.json").write_bytes(native)
                    runner.atomic(folder/"native_receipt.json",receipt)
                    runner.atomic(folder.parent/"V065_PROGRESS.json",{
                        "native_attempts":1,"status":"PORTABLE_VERIFIED_NATIVE_NO_NEW_SIMC"})
                    runner.atomic(folder.parent/"V292_ORIGIN.json",provenance)
                    runner._append_journal(stage/"V291_JOURNAL.jsonl",row)
                    history.append(row)
                if not history:
                    return False
                runner.atomic(stage/"V292_IMPORT.json",{
                    "schema":"v292_local_verified_case_import_v1",
                    "original_session_id":source.relative_to(root).parts[0],
                    "original_journal_sha256":hashlib.sha256(journal_raw).hexdigest(),
                    "imported_native_cases":len(history),"new_native_executions":0,
                    "validated_case_keys":[row["case_key"] for row in history],
                    "source_catalog_and_full_simc_profile_verified":True})
                if stopped() or destination.exists() or destination.is_symlink():
                    return False
                os.replace(stage,destination)
                return True
            finally:
                if stage.exists():
                    shutil.rmtree(stage)
        return False
    except (OSError, ValueError, TypeError, KeyError):
        # A miss or invalid optional origin is not an error in current inputs.
        # Existing destination integrity is still checked by v291 below.
        return False


def import_verified_archive(context, flask, binary, destination, archive_path,
                            expected_sha256, *, max_native_calls):
    """Import a bounded, exact-SHA ZIP into a brand-new sealed v291 session."""
    destination = pathlib.Path(destination).resolve()
    need(not destination.exists(), "IMPORT_DESTINATION_MUST_BE_NEW")
    seal, bounds = _current_seal(context, flask, binary, max_native_calls)
    archive, members = _load_zip(archive_path, expected_sha256)
    try:
        need({"V291_SESSION.json", "V291_JOURNAL.jsonl"} <= members,
             "ORIGINAL_SESSION_AND_JOURNAL_REQUIRED")
        original = json.loads(archive.read("V291_SESSION.json"))
        former, current = dict(original), dict(seal)
        _same_context(former.pop("context", None),
                      current.pop("context", None))
        need(former == current, "SOURCE_SESSION_POLICY_OR_BUDGET_CHANGED")
        lines = archive.read("V291_JOURNAL.jsonl").splitlines()
        need(1 <= len(lines) <= min(max_native_calls, MAX_CASES),
             "ORIGINAL_CASE_COUNT_BOUND")
        expected = {"V291_SESSION.json", "V291_JOURNAL.jsonl"}
        for i in range(len(lines)):
            expected.update({
                "cases/case_%05d/%s" % (i, name)
                for name in ("input.simc", "result.json",
                             "native_receipt.json")})
        need(expected <= members and members - expected <=
             {"V291_RESULT.json", "V291_PROGRESS.json"},
             "FOREIGN_OR_MISSING_ARCHIVE_MEMBERS")
        cases, history = [], []
        for i, raw_line in enumerate(lines):
            old = json.loads(raw_line)
            need(type(old) is dict and old.get("source") in
                 ("NEW_NATIVE", "CACHED_VERIFIED_NATIVE",
                  "PORTABLE_REVALIDATED_NATIVE"),
                 "ORIGIN_MUST_BE_VERIFIED_NATIVE")
            case = _verify_case(archive, old, context, flask, destination,
                                i, bounds, history, max_native_calls)
            cases.append(case)
            history.append(case[4])
    finally:
        archive.close()
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".v292-stage-", dir=destination.parent))
    try:
        runner.atomic(stage / "V291_SESSION.json", seal)
        for plan, req, receipt, native, row, provenance in cases:
            folder = runner.case_folder(stage, plan["index"])
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "input.simc").write_bytes(req["input"].encode("utf8"))
            (folder / "result.json").write_bytes(native)
            runner.atomic(folder / "native_receipt.json", receipt)
            runner.atomic(folder.parent / "V065_PROGRESS.json", {
                "native_attempts": 1,
                "status": "PORTABLE_VERIFIED_NATIVE_NO_NEW_SIMC"})
            runner.atomic(folder.parent / "V292_ORIGIN.json", provenance)
            runner._append_journal(stage / "V291_JOURNAL.jsonl", row)
        runner.atomic(stage / "V292_IMPORT.json", {
            "schema": "v292_portable_native_case_import_v1",
            "original_archive_sha256": expected_sha256,
            "imported_native_cases": len(cases),
            "new_native_executions": 0,
            "validated_case_keys": [case[4]["case_key"]
                                    for case in cases],
            "source_catalog_and_full_simc_profile_verified": True,
        })
        need(not destination.exists(), "IMPORT_DESTINATION_RACE")
        os.replace(stage, destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    # v291 itself verifies EVERY imported row and the new exact input SHA.
    replay = runner.run(context, flask, binary, destination,
                        max_native_calls=max_native_calls,
                        max_new_native_this_invocation=0, cache_only=True)
    need(replay["completed_cases"] == len(cases) and
         replay["new_native_this_invocation"] == 0,
         "POST_IMPORT_REPLAY_MUST_USE_ZERO_NATIVE")
    return replay
