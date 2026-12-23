"""Opt-in, preparation-only timing. No producer edits, cache or source authority.

Use CPython's per-code monitoring events (3.12+). No global call/line
profiler or new dependency. Only PY_UNWIND is global for 3.12 compatibility.
The existing parent/worker timing records own delivery and invocation clocks.
"""
from __future__ import annotations

from bisect import bisect_right
from contextlib import contextmanager
from functools import lru_cache
import inspect
import sys
import threading
import time
from types import CodeType

SCHEMA = "ssfindout_deep_prepare_timing_v1"
_MAX_ROWS = 384
_MAX_DEPTH = 24
_LOCK = threading.Lock()
# (actual module, qualified code name, fixed diagnostic label).
_TARGETS = {
    "v098_target_user_scenario_bootstrap": {
        "preview_from_environment_build": "PROFILE_PREVIEW",
        "build": "PROFILE_BUILD",
        "_v191_raw_gear_tier_link": "GEAR_TIER_LINK",
        "_selected_season_profile_budget_preflight": "PROFILE_BUDGET_PREFLIGHT",
        "_selected_refresh_special_source": "SELECTED_SPECIAL_SOURCE",
        "_request_selected_enchant_source_consumer": "ENCHANT_CONSUMER",
        "_final_user_enchant_source_mask": "FINAL_ENCHANT_MASK",
        "_replan_selected_J_socket_layout": "SOCKET_REPLAN",
        "_read_final_socket_metadata": "FINAL_SOCKET_METADATA",
        "preview_from_environment_build.<locals>.final_socket_source": "FINAL_SOCKET_SOURCE",
        "preview_from_environment_build.<locals>.recover_final_socket_source": "SOCKET_RAW_RECOVERY_CONSUMER",
        "_SelectedPreparationItemMetadata.read": "REQUEST_ITEM_METADATA",
        "_RequestSelectedEnchantSourceConsumer.read_socket_metadata": "ENCHANT_SOCKET_METADATA",
        "prepare_joint_selected_profile_source_only": "JOINT_PROFILE_SOURCE",
        "season_profile_source_only": "SEASON_PROFILE_SOURCE",
        "_materialize_admitted_season_v096": "PROFILE_MATERIALIZE",
    },
    "v101_common_representative_equipment": {"apply_user_equipment": "APPLY_EQUIPMENT"},
    "v216_environment_build_coordinator": {
        "find_verified_installed_season_environment": "INSTALL_VERIFY",
        "_read_exact_installed_source_catalog": "INSTALL_CATALOG",
        "_fresh_first_sealed_representative_enchant_mask_preview": "ENCHANT_SOURCE_MASK",
        "read_trinket_equipment_limits": "TRINKET_LIMITS",
        "_fresh_socket_bonus_source_projection": "SOCKET_BONUS_REVIEW",
        "recover_final_socket_bonus_rows": "SOCKET_RAW_RECOVERY",
        "prepare_joint_flask_cohort": "F_COHORT",
        "_recover_joint_F_relation": "F_RELATION_RECOVERY",
        "_joint_flask_source_scope": "F_DIRECT_SCOPE",
        "_joint_flask_source_scope.<locals>.project_scope": "F_SCOPE_COMPUTE",
        "prepare_joint_flask_cohort.<locals>.match_receipt": "F_MATCH_RECEIPT",
        "_zero_history_F_O_native_component_candidates": "F_NUMERIC_JOIN",
        "_zero_history_quality_weapon_candidate_join": "F_QUALITY_JOIN",
        "read_joint_flask_owner_rows": "F_OWNER_ROWS",
    },
    "v213_source_to_catalog": {"verify_catalog": "CATALOG_VERIFY", "_source_join_audit": "CATALOG_JOIN_AUDIT"},
    "v212_environment_manifest": {
        "read_json": "ENV_JSON_READ",
        "verify_fresh_installed_environment": "INSTALL_MANIFEST_VERIFY",
        "verify_fresh_source_environment": "SOURCE_MANIFEST_VERIFY",
    },
    "v217_stage_execution_engine": {
        "verify_stage": "STAGE_VERIFY",
        "_snapshot": "RAW_STAGE_HASH",
        "module_dependency_fingerprint": "DEPENDENCY_FINGERPRINT",
    },
    "v405_a7_selected_source_contract": {"assess": "A7_ASSESS"},
    "v229_simc_only_source_seed": {"bounded_read": "SIMC_SOURCE_BYTES", "git_blob": "GIT_BLOB_HASH", "digest": "SIMC_SOURCE_HASH"},
    "v230_simc_item_metadata": {"from_seed": "ITEM_FULL_SOURCE", "parse_exact": "ITEM_FULL_PARSE"},
    "ssfindout_selected_item_projection": {"try_read": "ITEM_PROJECTION", "_project": "ITEM_PROJECT_ROWS", "_physical_read_contract": "ITEM_PROJECTION_CONTRACT"},
    "v706_selectable_bonus_effect_candidates": {"discover": "BONUS_GRAPH"},
    "v281_consumable_simc_relation": {
        "plan_physical_native_measurements": "F_NATIVE_PLAN",
        "_load_native_item_source": "F_NATIVE_SOURCE_LOAD",
        "_resolve_loaded_native_item": "F_NATIVE_ITEM_RESOLVE",
    },
    "v278_sealed_simc_consumable_native_pair": {
        "measure": "F_PAIR_MEASURE", "run_case": "F_PAIR_CASE",
        "file_sha": "F_FILE_HASH", "CacheOnlyBinaryScope.digest": "F_BINARY_DIGEST",
        "CacheOnlyBinaryScope.finish": "F_BINARY_RECHECK",
    },
    "v269_simc_chmv_effect_snapshot": {"compare": "F_COMPARE", "_player": "F_REPORT_PARSE"},
    "joint_static_recipe_source": {
        "_subset": "RAW_SCOPE_VERIFY", "rows": "CSV_ROWS",
        "_ProjectionMemo.get_or_compute": "SOURCE_PROJECTION_MEMO",
        "read_existing": "RECIPE_SOURCE", "read_selected_geometry": "GEOMETRY_SOURCE",
    },
    "joint_static_options": {
        "prepare_from_selected": "JOINT_SELECTED_PREP",
        "prepare_from_plain_admitted": "JOINT_PLAIN_PREP",
        "source_owned_flasks": "F_SOURCE",
        "project_flasks": "F_PROJECTION",
        "project_craft": "CRAFT_PROJECTION",
        "prepare_domain": "ALLOCATION_DOMAIN",
    },
    "json": {"loads": "JSON_DECODE"},
    "pathlib": {"Path.read_bytes": "FILE_BYTES_READ"},
    "subprocess": {"run": "SUBPROCESS_RUN"},
}
# No instrumentation of inner per-row loops. The only local LINE events
# cover bounded orchestration functions/sections and late import discovery.
_ROOTS = frozenset(("PROFILE_PREVIEW", "PROFILE_BUILD", "JOINT_PROFILE_SOURCE",
                    "JOINT_SELECTED_PREP", "JOINT_PLAIN_PREP", "F_SOURCE", "F_COHORT",
                    "GEAR_TIER_LINK", "FINAL_SOCKET_METADATA", "F_DIRECT_SCOPE", "F_PAIR_MEASURE"))
_LATE = frozenset(("FINAL_SOCKET_METADATA", "F_DIRECT_SCOPE"))
_ANCHORS = {
    "GEAR_TIER_LINK": (
        ("for name,path in files.items():", "ORIGINAL_BYTES_READ"),
        ('catalog=json.loads(raw["catalog"])', "CATALOG_DECODE"),
        ("original_catalog.verify_catalog(catalog)", "CATALOG_VERIFY"),
        ("need(generations[files", "SOURCE_SCOPE_AND_GEAR_TIER_COMPARE"),
        ('return {"schema":"v098_v191_original_gear_tier_link_v1"', "RESULT_IDENTITY"),
    ),
    "F_COHORT": (
        ("verified=find_verified_installed_season_environment(", "INSTALL_VERIFY"),
        ('anchor=doc.get("official_F_physical_source")', "ANCHOR_AND_RELATION_PLAN"),
        ("loaded=consumable_simc_relation._load_native_item_source(", "SOURCE_LOAD_AND_WORKLIST"),
        ('source_root=root/"source"', "ANCHOR_RECEIPT_LOCATE"),
        ('psha=original["identity"]["source_profile_sha256"]', "ANCHOR_PROFILE_LOCATE"),
        ("binary_scope=native_effect_pair.CacheOnlyBinaryScope()", "ANCHOR_CACHE_REPLAY"),
        ("scope_proof=None;direct={}", "DIRECT_SOURCE_SCOPE"),
        ('priority=_prioritize_highest_source_quality_F(plan["flask"])', "OPTION_CACHE_OR_NATIVE"),
        ("numeric=_zero_history_F_O_native_component_candidates(", "QUALITY_NUMERIC_AND_OUTPUT"),
    ),
}
_TARGET_LABELS = frozenset(label for names in _TARGETS.values() for label in names.values())


def _resolved(module, qualname):
    """Find actual loaded code, including a decorated function or nested code.
    Never import a product module early or substitute a callable."""
    pieces = qualname.split(".<locals>.")
    obj = module
    for name in pieces[0].split("."):
        obj = inspect.getattr_static(obj, name, None)
        if obj is None:
            return None, None
    fn = inspect.unwrap(obj)
    code = getattr(fn, "__code__", None)
    if not isinstance(code, CodeType):
        return None, None
    for name in pieces[1:]:
        code = next((c for c in code.co_consts if isinstance(c, CodeType)
                     and c.co_name == name), None)
        if code is None:
            return None, None
    return code, fn


@lru_cache(maxsize=4)
def _sections(fn, label):
    lines, start = inspect.getsourcelines(fn)
    pairs = []
    for prefix, name in _ANCHORS[label]:
        hits = [start+i for i, line in enumerate(lines) if line.strip().startswith(prefix)]
        if len(hits) != 1:
            return None
        pairs.append((hits[0], name))
    if pairs != sorted(pairs):
        return None
    return (tuple(x[0] for x in pairs), tuple(x[1] for x in pairs))


class Trace:
    def __init__(self):
        self.status = "NOT_STARTED"
        self.phase = "PREPARATION"
        self.owner = threading.get_ident()
        self.tool = None
        self.monitor = getattr(sys, "monitoring", None)
        self.locked = False
        self.active = False
        self.codes = {}
        self.attachments = set()
        self.sections = {}
        self.section_missing = set()
        self.rows = {}
        self.stack = []
        self.truncated = False
        self.error = False
        self.incomplete_calls = 0
        self.started = time.perf_counter()
        self.setup_seconds = 0.0
        self.duration = 0.0

    def start(self):
        if self.monitor is None:
            self.status = "UNAVAILABLE_PYTHON"
            return
        if not _LOCK.acquire(blocking=False):
            self.status = "UNAVAILABLE_CONCURRENT_TRACE"
            return
        self.locked = True
        try:
            m = self.monitor
            # Avoid debugger/coverage/profiler IDs; if both are busy, skip.
            for tool in (3, 4):
                if m.get_tool(tool) is None:
                    try:
                        m.use_tool_id(tool, "SSfindout preparation diagnostic")
                    except ValueError:
                        continue
                    self.tool = tool
                    break
            if self.tool is None:
                self.status = "UNAVAILABLE_TOOL_IN_USE"
                self.close()
                return
            e = m.events
            for event, cb in ((e.PY_START, self._enter), (e.PY_RETURN, self._return),
                              (e.PY_UNWIND, self._unwind), (e.LINE, self._line)):
                m.register_callback(self.tool, event, cb)
            self._refresh()
            # 3.12 does not support local PY_UNWIND. This is the only global
            # event; unrelated code and threads are rejected immediately.
            m.set_events(self.tool, e.PY_UNWIND)
            self.status = "OBSERVED"
            now=time.perf_counter()
            self.setup_seconds=now-self.started
            self.started=now
            self.active = True
        except Exception:
            self.status = "UNAVAILABLE_SETUP"
            self.close()

    def _refresh(self):
        m = self.monitor
        e = m.events
        for module_name, names in _TARGETS.items():
            module = sys.modules.get(module_name)
            if module is None:
                continue
            for qualname, label in names.items():
                if label in self.attachments:
                    continue
                code, fn = _resolved(module, qualname)
                if code is None:
                    continue
                if code in self.codes:
                    continue
                events = e.PY_START | e.PY_RETURN
                if label in _ANCHORS:
                    try:
                        mapping = _sections(fn, label)
                    except (OSError, TypeError, ValueError):
                        mapping = None
                    if mapping is None:
                        self.section_missing.add(label)
                    else:
                        self.sections[code] = mapping
                        events |= e.LINE
                if label in _LATE:
                    events |= e.LINE
                self.codes[code] = label
                m.set_local_events(self.tool, code, events)
                self.attachments.add(label)

    def mark(self, phase):
        if not self.active or self.error:
            return
        try:
            if type(phase) is str and len(phase) <= 80 and all(
                    c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in phase):
                self.phase = phase
            self._refresh()
        except Exception:
            self.error = True

    def _enter(self, code, offset):
        if not self.active or self.error or threading.get_ident() != self.owner:
            return
        try:
            label = self.codes.get(code)
            if label is None or (not self.stack and label not in _ROOTS):
                return
            if len(self.stack) >= _MAX_DEPTH:
                self.error = True
                self.truncated = True
                return
            now = time.perf_counter()
            phase = self.stack[0][1] if self.stack else self.phase
            path = self.stack[-1][2]+(label,) if self.stack else (label,)
            # Frame: code, initial phase, fixed label path, start, child time,
            # section name/start, bounded section accumulators.
            self.stack.append([code, phase, path, now, 0.0, "ENTRY", now, {}])
        except Exception:
            self.error = True

    def _line(self, code, lineno):
        if not self.active or self.error or threading.get_ident() != self.owner:
            return
        try:
            if not self.stack or self.stack[-1][0] is not code:
                return
            late=self.codes[code]
            if ((late=="FINAL_SOCKET_METADATA" and "ITEM_PROJECTION" not in self.attachments
                 and "ssfindout_selected_item_projection" in sys.modules) or
                (late=="F_DIRECT_SCOPE" and "SOURCE_PROJECTION_MEMO" not in self.attachments
                 and "joint_static_recipe_source" in sys.modules)):
                # No eager import: register the newly loaded projection
                # before the next source line invokes it.
                self._refresh()
            mapping = self.sections.get(code)
            if mapping is None:
                return
            idx = bisect_right(mapping[0], lineno)-1
            label = mapping[1][idx] if idx >= 0 else "ENTRY"
            frame = self.stack[-1]
            if frame[5] != label:
                now = time.perf_counter()
                frame[7][frame[5]] = frame[7].get(frame[5], 0.0)+now-frame[6]
                frame[5:7] = [label, now]
        except Exception:
            self.error = True

    def _return(self, code, offset, value):
        self._exit(code, value, False)

    def _unwind(self, code, offset, exc):
        if code in self.codes:
            self._exit(code, None, True)

    def _exit(self, code, value, failed):
        if not self.active or self.error or threading.get_ident() != self.owner:
            return
        try:
            if not self.stack or self.stack[-1][0] is not code:
                return
            now = time.perf_counter()
            frame = self.stack.pop()
            elapsed = now-frame[3]
            if self.stack:
                self.stack[-1][4] += elapsed
            key = (frame[1], frame[2])
            row = self.rows.get(key)
            if row is None:
                if len(self.rows) >= _MAX_ROWS:
                    self.truncated = True
                    return
                row = self.rows[key] = [0, 0, 0.0, 0.0, {}, {}]
            row[0] += 1
            row[1] += int(failed)
            row[2] += elapsed
            row[3] += max(0.0, elapsed-frame[4])
            if code in self.sections:
                frame[7][frame[5]] = frame[7].get(frame[5], 0.0)+now-frame[6]
                for k, v in frame[7].items():
                    row[4][k] = row[4].get(k, 0.0)+v
            if failed:
                return
            # Only fixed counters, never values/token/ID/path/error text.
            label = frame[2][-1]
            facts = row[5]
            def count(k, n=1):
                facts[k] = facts.get(k, 0)+n
            if label == "ITEM_PROJECTION":
                count("projected" if value is not None else "fallback")
            elif label in ("SIMC_SOURCE_BYTES", "FILE_BYTES_READ") and type(value) is bytes:
                count("bytes_read", len(value))
            elif label in ("F_PAIR_MEASURE", "F_COHORT") and type(value) is dict:
                n = value.get("new_native_calls")
                if type(n) is int and 0 <= n <= 8:
                    count("reported_native_calls", n)
                else:
                    count("native_count_unobserved")
            elif label == "F_PAIR_CASE" and type(value) is dict:
                reused = value.get("cache_reused")
                if type(reused) is bool:
                    count("reused_cases" if reused else "non_reused_cases")
        except Exception:
            self.error = True

    def close(self):
        self.active = False
        self.duration = time.perf_counter()-self.started
        self.incomplete_calls = len(self.stack)
        self.stack.clear()
        if self.tool is not None:
            m, t = self.monitor, self.tool
            def safe(fn, *args):
                try:fn(*args)
                except Exception:self.error = True
            safe(m.set_events, t, 0)
            for code in self.codes:
                safe(m.set_local_events, t, code, 0)
            for event in (m.events.PY_START, m.events.PY_RETURN,
                          m.events.PY_UNWIND, m.events.LINE):
                safe(m.register_callback, t, event, None)
            safe(m.free_tool_id, t)
            self.tool = None
        if self.locked:
            self.locked = False
            _LOCK.release()

    def report(self):
        status = self.status
        if status == "OBSERVED" and (self.error or self.truncated or self.incomplete_calls):
            status = "PARTIAL"
        return {
            "schema": SCHEMA, "status": status,
            "scope_seconds": round(self.duration, 6),
            "monitor_setup_seconds": round(self.setup_seconds, 6),
            "missing_targets": sorted(_TARGET_LABELS-self.attachments),
            "missing_sections": sorted(self.section_missing),
            "incomplete_calls": self.incomplete_calls,
            "truncated": self.truncated,
            "rows": [
                {"phase": phase, "path": list(path), "calls": row[0], "unwound": row[1],
                 "inclusive_seconds": round(row[2], 6),
                 "exclusive_of_observed_children_seconds": round(row[3], 6),
                 **({"sections_seconds": {k: round(v, 6) for k, v in row[4].items()}} if row[4] else {}),
                 **({"counts": row[5]} if row[5] else {})}
                for (phase, path), row in self.rows.items()],
        }


@contextmanager
def capture():
    trace = Trace()
    trace.start()
    try:
        yield trace
    finally:
        trace.close()
