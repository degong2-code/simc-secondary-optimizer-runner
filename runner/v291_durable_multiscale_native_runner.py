#!/usr/bin/env python3
"""v291: durable multi-case runner of the opt-in v290 search policy.

Reuse v093 request generation, v065 exact-case SimC execution/cache and v091
oil-inclusive Native JSON2 acceptance. This module neither implements SimC
effects nor changes the established v094 six-case execution mode.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import sys
import time
import uuid

import v046_static_item_cache as cache
import v061_scenario_contract as scenario
import v065_original_scheduler_native_bridge as engine
import v065_v015_scheduler_adapter as constraints
import v091_weapon_oil_external_adapter as oil
import v093_inclusive_adaptive_scheduler_bridge as adaptive
import v094_durable_inclusive_adaptive_runner as bounded
import v290_multiscale_adaptive_policy as search
import v318_sem_distance_precision_priority as sem_priority
import v298_adaptive_percent_grid as percent_grid
import v299_multiregion_percent_policy as multiregion_grid
import v300_multiregion_throughput_resolution as measured_resolution
import v301_nested_multiregion_policy as nested_regions
import v302_weak_multiregion_zoom as region_geometry
import v303_adaptive_region_resource_policy as region_resources
import v304_v303_durable_adapter as durable_regions
import v305_grid_pairwise_adaptive_hybrid as hybrid_regions
import v306_seed_retained_coarse_escape_regions as seed_escape_regions
import v328_idea002_evidence_gated_radius as idea002_radius
import v330_idea003_stratified_reserve as idea003_reserve
import v307_dense_nested_coverage_grid as dense_grid
import v309_prior_anchored_level21_progressive as progressive21
import v310_external_frontier_50_only as frontier50
import v311_external_frontier_100_only as frontier100
import v312_model_guided_multiregion_policy as model_guided
import v316_optin_case_time_trace as time_trace

SCHEMA = "v291_durable_multiscale_native_runner_v1"


class LongRunBlocked(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise LongRunBlocked(reason)


def digest(obj):
    return cache.digest(obj)


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf8"))


def atomic(path, data):
    # Windows may briefly deny atomic replacement while another process
    # reads/scans the checkpoint. Retry only the Windows sharing/access
    # errors, never rerun a candidate or replace a file non-atomically.
    # Keep this at the runtime boundary so static source fingerprints do
    # not change just because progress persistence became more resilient.
    delays = (0.05, 0.1, 0.2, 0.4, 0.8)
    for attempt in range(len(delays) + 1):
        try:
            engine.write_atomic(path, data)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in (5, 32, 33) or attempt == len(delays):
                raise
            time.sleep(delays[attempt])


def case_folder(output, number):
    need(type(number) is int and 0 <= number < 100000,
         "CASE_INDEX_BOUND")
    return output / "cases" / ("case_%05d" % number) / "native"


def _mode(phase, iterations, identity):
    need(phase in ("scout", "precision"), "UNKNOWN_PLANNED_PHASE")
    selected = (identity["scout_iterations"] if phase == "scout"
                else identity["confirm_iterations"])
    need(iterations == selected, "UNTYPED_SIMC_ITERATION_IDENTITY")
    return "scout" if phase == "scout" else "confirm"


def _request(context, flask, output, plan):
    need(type(plan) is dict and set(plan) >=
         {"phase", "target", "iterations", "index"},
         "PENDING_PLAN_FIELDS")
    folder = case_folder(output, plan["index"])
    phase = _mode(plan["phase"], plan["iterations"], context["identity"])
    if "joint_proposal" in context:
        import joint_static_runtime as joint
        request=joint.request(context,plan["target"],folder/"result.json",phase=phase)
    else:
        request = adaptive.request(
            context, plan["target"], flask, folder / "result.json", phase=phase)
    need(request["iterations"] == plan["iterations"] and
         request["v092_base_target"] == plan["target"] and
         request["v092_fixed_O"] == context["identity"]["oil_vector"],
         "SOURCE_LOCKED_REQUEST_DRIFT")
    return request, folder


def _verified_row(req, binary, folder, calibration, *, allow_cache):
    # No second Native. Original v065 checks input bytes, JSON2 and receipt
    # against exact v064 case-key and real SimC revision/stat validation.
    receipt = engine.execute_one(
        req, calibration, binary, folder, {"native_attempts": 0},
        cache_only=allow_cache)
    actual = _accept_execution_result(
        req, folder, receipt, "EXISTING_NATIVE_AND_OIL_VALIDATOR_DISAGREE")
    return actual, receipt["source"]


def _accept_execution_result(req, folder, receipt, drift_reason):
    """Shared acceptance path for fresh execution and verified resume.

    Independently reread the original bytes after v065 execution/cache
    verification. The v091/v064 byte path parses this read only once.
    Keep byte digest, oil, numeric and seed checks for both.
    """
    native_bytes = (folder / "result.json").read_bytes()
    actual, native_doc = oil.ingest_native_bytes(req, native_bytes)
    actual["simc_seed"] = _source_seed(native_doc, receipt)
    if "joint_allocation" in req:
        import joint_static_runtime as joint
        actual["joint_native_options"]=joint.accept_options(req,native_doc)
    need(actual["native_json_sha256"] == receipt["native_json_sha256"]
         and actual["case_key"] == receipt["case_key"], drift_reason)
    return actual


def _source_seed(native_json, accepted_receipt):
    """Read actual SimC JSON2 seed, never manufacture a seed from the target."""
    options = (native_json.get("sim") or {}).get("options") or {}
    observed = options.get("seed")
    recorded = accepted_receipt.get("simc_seed")
    if recorded is not None:
        need(type(observed) is int and recorded == observed,
             "SIMC_SEED_NATIVE_JSON_RECEIPT_DRIFT")
    return observed if type(observed) is int else None


V304_METADATA = ("adaptive_stage", "region_id",
                 "region_center", "region_radius_fraction")


def _compact(req, native, source, plan):
    row = {
        "index": plan["index"], "phase": plan["phase"],
        "target": dict(plan["target"]), "iterations": plan["iterations"],
        "v092_base_target": dict(req["v092_base_target"]),
        "final_T": dict(req["target"]), "case_key": req["case_key"],
        "input_sha256": req["input_sha256"],
        "native_sha256": native["native_json_sha256"],
        "dps_mean": native["dps_mean"], "dps_sem": native["dps_sem"],
        "samples": native["dps_samples"], "source": source,
        "simc_seed": native.get("simc_seed"),
    }
    if "joint_allocation" in req:
        need(native.get("joint_native_options",{}).get("allocation_sha256")==
             req["joint_allocation"]["allocation_sha256"],
             "JOINT_NATIVE_OPTION_ACCEPTANCE_REQUIRED")
        row["joint_allocation"]=req["joint_allocation"]
        row["joint_native_options"]=native["joint_native_options"]
    if "reported_iterations" in native:
        row.update(reported_iterations=native["reported_iterations"],
                   actual_threads=native["actual_threads"])
    if "adaptive_stage" in plan:
        need(all(key in plan for key in V304_METADATA),
             "V304_PENDING_REGION_METADATA_MISSING")
        row.update({key: plan[key] for key in V304_METADATA})
        if "hybrid_method" in plan:
            row["hybrid_method"] = plan["hybrid_method"]
    if "grid_stage" in plan:
        need(all(k in plan for k in dense_grid.METADATA),
             "V307_PENDING_GRID_METADATA_MISSING")
        row.update({k: plan[k] for k in dense_grid.METADATA})
    if "new_level_stage" in plan:
        need(all(k in plan for k in progressive21.METADATA),
             "V309_PENDING_PROGRESSIVE_METADATA_MISSING")
        row.update({k: plan[k] for k in progressive21.METADATA})
    if "frontier_stage" in plan:
        need(all(k in plan for k in frontier50.METADATA),
             "V310_PENDING_FRONTIER_METADATA_MISSING")
        row.update({k: plan[k] for k in frontier50.METADATA})
    if "frontier100_stage" in plan:
        need(all(k in plan for k in frontier100.METADATA),
             "V311_PENDING_FRONTIER_METADATA_MISSING")
        row.update({k: plan[k] for k in frontier100.METADATA})
    if "surrogate_stage" in plan:
        need(all(k in plan for k in model_guided.METADATA),
             "V312_PENDING_SURROGATE_METADATA_MISSING")
        row.update({k: plan[k] for k in model_guided.METADATA})
    return row


def _read_journal_prefix(path, *, allow_torn_tail=False):
    if not path.exists():
        return [], b""
    need(path.stat().st_size <= 20_000_000,
         "JOURNAL_SIZE_LIMIT")
    result = []
    with path.open("rb") as reader:
        for line in reader:
            need(len(line) < 12_000, "TORN_OR_OVERSIZED_JOURNAL_LINE")
            if not line.endswith(b"\n"):
                need(allow_torn_tail, "TORN_OR_OVERSIZED_JOURNAL_LINE")
                return result, line
            doc = json.loads(line)
            need(type(doc) is dict and doc.get("index") == len(result),
                 "JOURNAL_INDEX_CONTIGUITY_DRIFT")
            result.append(doc)
    return result, b""


def _load_journal(path):
    return _read_journal_prefix(path)[0]


def _journal_line(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf8")


def _append_journal(path, row):
    with path.open("ab") as writer:
        writer.write(_journal_line(row))
        writer.flush()
        os.fsync(writer.fileno())


def _finish_verified_journal_tail(path, tail, req, actual, plan):
    """Complete only the exact pending row, never discard original bytes."""
    # The torn prefix may already identify the original NEW_NATIVE source.
    # Otherwise prefer the actual cached verification during recovery.
    for source in ("CACHED_VERIFIED_NATIVE", "NEW_NATIVE"):
        row = _compact(req, actual, source, plan)
        encoded = _journal_line(row)
        if encoded.startswith(tail) and len(encoded)>len(tail):
            break
    else:
        raise LongRunBlocked("TORN_JOURNAL_TAIL_NOT_VERIFIED_PREFIX")
    with path.open("r+b") as writer:
        writer.seek(-len(tail), os.SEEK_END)
        need(writer.read()==tail, "TORN_JOURNAL_TAIL_CHANGED")
        writer.write(encoded[len(tail):])
        writer.flush()
        os.fsync(writer.fileno())
    return row


def _group_execution_cost(output):
    """Saved process exit durations only; not full optimization wall time."""
    import lab131_profileset_group as groups
    cost=groups.physical_cost(output)
    succeeded=failed=0
    success_wall=failed_wall=0.0
    for path in (output/"groups").glob("group_*/attempt_*/exit.json"):
        record=read_json(path)
        elapsed=record["wall_seconds"]
        need(type(elapsed) in (float,int) and math.isfinite(elapsed) and elapsed>=0,
             "LAB153_GROUP_EXIT_DURATION")
        if record["returncode"]==0:
            succeeded+=1
            success_wall+=elapsed
        else:
            failed+=1
            failed_wall+=elapsed
    cost.update(group_successful_process_exits=succeeded,group_failed_process_exits=failed,
        group_process_wall_seconds_successful_exits=success_wall,
        group_process_wall_seconds_failed_exits=failed_wall,
        group_launch_intents_without_exit_record=cost["group_process_launch_intents"]-succeeded-failed)
    return cost


def _count_attempts(output):
    parent = output / "cases"
    attempts = 0
    if not parent.exists():
        return attempts
    for folder in parent.iterdir():
        need(folder.is_dir() and not folder.is_symlink() and
             folder.name.startswith("case_") and
             len(folder.name) == 10 and folder.name[5:].isdigit(),
             "FOREIGN_CASE_FOLDER")
        marker = folder / "V065_PROGRESS.json"
        if marker.exists():
            rec = read_json(marker)
            need(type(rec.get("native_attempts")) is int and
                 0 <= rec["native_attempts"] <= 1,
                 "ONE_NATIVE_ATTEMPT_PER_CASE_REQUIRED")
            attempts += rec["native_attempts"]
    return attempts


def _summary(observations, context):
    B = context["identity"]["base_B"]
    O = context["identity"]["oil_vector"]
    if not observations:
        return None
    # Reuse v094 real-DPS near-alternative reporting, never predicted DPS.
    records = [
        {"v092_base_target": row["v092_base_target"],
         "target": row["final_T"], "iterations": row["iterations"],
         "case_key": row["case_key"], "dps_mean": row["dps_mean"],
         "dps_sem": row["dps_sem"]}
        for row in observations
    ]
    result=bounded._candidate_summary(records, B, O)
    if "joint_proposal" in context:
        # Existing summary's winner/near-alternative selection is unchanged.
        # Use the highest iteration row for each identical target and retain
        # the exact actual option evidence, not a new inferred allocation.
        by_target={}
        for row in observations:
            key=constraints.key(row["final_T"])
            if key not in by_target or (row["iterations"],row["case_key"])>(
                    by_target[key]["iterations"],by_target[key]["case_key"]):
                by_target[key]=row
        def actual_options(target):
            row=by_target[constraints.key(target)]
            return {"case_key":row["case_key"],"allocation":row["joint_allocation"],
                    "native_options":row["joint_native_options"]}
        result["observed_best_joint"]=actual_options(result["observed_best_T"])
        for alt in result["material_alternatives"]:
            alt["joint"]=actual_options(alt["T"])
    return result


def confirmed_selected_pair_95(observations, confirm_iterations):
    """Normal-approx 95% for two SELECTED confirmed Native candidates only."""
    by_vector = {}
    for row in observations:
        if row["phase"] == "precision" and row["iterations"] == confirm_iterations:
            vector = constraints.key(row["target"])
            need(vector not in by_vector, "DUPLICATE_CONFIRMED_VECTOR_IDENTITY")
            by_vector[vector] = row
    if len(by_vector) < 2:
        return None
    ranked = sorted(by_vector.values(),
                    key=lambda row: (-row["dps_mean"], row["case_key"]))
    best, runner_up = ranked[:2]
    half = search.Z95 * math.hypot(best["dps_sem"], runner_up["dps_sem"])
    gap = best["dps_mean"] - runner_up["dps_mean"]
    seeds = (best.get("simc_seed"), runner_up.get("simc_seed"))
    distinct = all(seed is not None for seed in seeds) and seeds[0] != seeds[1]
    return {
        "schema": "v291_selected_confirmed_pair_approx95_v1",
        "comparison_scope": "SELECTED_CONFIRMED_PAIR_ONLY",
        "selected_from_multiple_candidates": True,
        "multiplicity_and_winner_bias_not_corrected": True,
        "first_target": dict(best["target"]),
        "second_target": dict(runner_up["target"]),
        "first_dps": best["dps_mean"], "second_dps": runner_up["dps_mean"],
        "first_sem": best["dps_sem"], "second_sem": runner_up["dps_sem"],
        "first_minus_second_dps": gap, "approx_ci95_halfwidth": half,
        "distinct_simc_seeds_observed": distinct,
        "pairwise_direction_supported": gap > half and distinct,
        "global_optimum_proven": False,
    }


def cubic_preflight(context, flask_vector, output, *, max_native_calls, group_size):
    """Research schedule admission only. Never infer a product default.
    
    Validate sufficient unique deterministic geometry for all 56 scouts
    and the exact generated candidate's report/thread/seed eligibility.
    This performs no Native, disk writes or effect certification.
    """
    import lab135_method_policy as cubic
    import lab131_profileset_group as groups
    identity=context["identity"]
    normalized=context["bundle"]["prepared"]["scenario"]
    domain=None
    if "joint_proposal" in context:
        import joint_static_runtime as joint
        import joint_static_method_policy as cubic
        domain=joint.checked_domain(context)
        B,lower,upper=domain.total,domain.lower,domain.upper
    else:
        B,lower,upper=constraints.bounds(normalized,adaptive.feasible_budget(context,flask_vector))
    need(max_native_calls==64 and type(group_size) is int and 24<=group_size<=64 and
         identity["scout_iterations"]==56 and identity["confirm_iterations"]==320,
         "LAB154_EXPLICIT_64_N56_N320_GROUP_AT_LEAST_24_REQUIRED")
    scenario.checked_research_group_size(group_size,
        normalized["scenario"]["combat"].get("report_options"))
    # Lab135's regional fallback uses the same 96-sample global pool.
    # >=56 distinct points guarantees enough remaining through wave 3.
    pool=(domain.global_pool(search,96) if domain is not None else
          search._global_pool(B,tuple(lower),tuple(upper),96))
    need(len(set(pool))>=56,"LAB154_NARROW_GEOMETRY_USE_ORDINARY_POLICY")
    kwargs={"method":"cubic24","total":B,"lower":lower,"upper":upper,
            "scout_iterations":56,"confirmation_iterations":320,
            **({"domain":domain} if domain is not None else {})}
    initial=cubic.plans([],**kwargs)
    req,_=_request(context,flask_vector,output,initial[0])
    need(groups.eligible_profile(req),"LAB154_PROFILE_INELIGIBLE_USE_ORDINARY_POLICY")
    return kwargs,initial


def run(context, flask_vector, binary, output, *,
        max_native_calls, max_new_native_this_invocation=None,
        cache_only=False, cancel_file=None, max_elapsed_seconds=None,
        recover_verified_partial=False, open_folder=False,
        recover_verified_journal_tail=False,
        percentage_grid_points=None, multiregion_percent_grid=False,
        nested_percent_grid=False, adaptive_region_resources=False,
        hybrid_region_grid_neighbors=False,
        seed_retained_coarse_escape_regions=False,
        idea002_radius_optin=False,
        idea003_stratified_reserve_optin=False,
        dense_nested_grid_max_level=None,
        dense_nested_grid_full_scan=False,
        v309_prior_compact_artifact_zip=None,
        v309_prior_raw_checkpoint_zip=None,
        v309_prior_raw_checkpoint_sha256=None,
        v310_frontier_manifest_path=None,
        v311_three_source_manifest_path=None,
        model_guided_multiregion=False,
        adaptive_initial_global_calls=160, adaptive_confirmation_calls=8,
        case_timing_trace=False, sem_precision_priority_optin=False,
        local_reuse_root=None, warm_start_vectors=None,
        research_profileset_group_size=None, research_cubic24=False,
        research_parallel_workers=None, joint_execution=False):
    """Resume an exact source-bound session, or execute one Native per plan.

    A previously committed journal is always re-validated against ORIGINAL
    exact-case Native bytes. A pending case has been sealed on disk before
    Native begins; a partial outcome cannot be silently retried.
    """
    joint_mode="joint_proposal" in context
    need(type(joint_execution) is bool and joint_execution==joint_mode,
         "JOINT_GROUP_EXECUTION_NOT_ADMITTED")
    if joint_mode:
        import joint_static_runtime as joint
        joint.checked_execution_domain(context)
        need(research_cubic24 is True and max_native_calls==64 and
             type(research_profileset_group_size) is int and
             24<=research_profileset_group_size<=64,
             "JOINT_GROUP_EXPLICIT_CUBIC64_REQUIRED")
    binary = pathlib.Path(binary).resolve(strict=True)
    output = pathlib.Path(output).resolve()
    need(type(recover_verified_journal_tail) is bool,
         "VERIFIED_JOURNAL_TAIL_RECOVERY_BOOL_REQUIRED")
    need(type(case_timing_trace) is bool,
         "V316_CASE_TIMING_TRACE_BOOL_REQUIRED")
    need(type(sem_precision_priority_optin) is bool,
         "V318_EXPLICIT_SEM_PRECISION_OPTIN_BOOL_REQUIRED")
    need(type(max_native_calls) is int and
         1 <= max_native_calls <= 100000,
         "EXPLICIT_TOTAL_NATIVE_BUDGET_REQUIRED")
    need(max_new_native_this_invocation is None or
         (type(max_new_native_this_invocation) is int and
          0 <= max_new_native_this_invocation <= max_native_calls),
         "PER_INVOCATION_NATIVE_CAP")
    need(max_elapsed_seconds is None or
         (type(max_elapsed_seconds) in (int, float) and
          0 < max_elapsed_seconds <= 86400),
         "ELAPSED_SECONDS_CAP")
    # New, explicitly opt-in experimental candidate strategy. Default None
    # means the original v290 session seal and journal remain byte-compatible.
    percent_enabled = percentage_grid_points is not None
    need(type(hybrid_region_grid_neighbors) is bool and
         type(adaptive_region_resources) is bool and
         not (adaptive_region_resources and hybrid_region_grid_neighbors),
         "V305_SEPARATE_EXPERIMENTAL_POLICY_OPT_INS")
    need(type(seed_retained_coarse_escape_regions) is bool and
         not (seed_retained_coarse_escape_regions and
              (adaptive_region_resources or hybrid_region_grid_neighbors)),
         "V306_EXCLUSIVE_EXPERIMENTAL_POLICY_OPT_INS")
    need(type(idea002_radius_optin) is bool and
         not (idea002_radius_optin and
              (adaptive_region_resources or hybrid_region_grid_neighbors
               or seed_retained_coarse_escape_regions)),
         "V328_EXCLUSIVE_IDEA002_OPT_IN")
    need(type(idea003_stratified_reserve_optin) is bool and
         not (idea003_stratified_reserve_optin and
              (adaptive_region_resources or hybrid_region_grid_neighbors
               or seed_retained_coarse_escape_regions or idea002_radius_optin)),
         "V330_EXCLUSIVE_IDEA003_OPT_IN")
    region_enabled = (adaptive_region_resources or hybrid_region_grid_neighbors
                      or seed_retained_coarse_escape_regions or idea002_radius_optin
                      or idea003_stratified_reserve_optin)
    grid_enabled = dense_nested_grid_max_level is not None
    p309_fields=(v309_prior_compact_artifact_zip,
                 v309_prior_raw_checkpoint_zip,
                 v309_prior_raw_checkpoint_sha256)
    progressive_enabled=any(x is not None for x in p309_fields)
    frontier50_enabled=v310_frontier_manifest_path is not None
    frontier100_enabled=v311_three_source_manifest_path is not None
    need(type(model_guided_multiregion) is bool and
         (not model_guided_multiregion or
          not (region_enabled or grid_enabled or percent_enabled or
               multiregion_percent_grid or nested_percent_grid or
               progressive_enabled or frontier50_enabled or
               frontier100_enabled)),
         "V312_EXCLUSIVE_EXPLICIT_MODEL_GUIDED_OPT_IN")
    need(not frontier100_enabled or
         (type(v311_three_source_manifest_path) is str and
          bool(v311_three_source_manifest_path) and
          not (frontier50_enabled or progressive_enabled or region_enabled or
               grid_enabled or percent_enabled or multiregion_percent_grid or
               nested_percent_grid)),
         "V311_EXCLUSIVE_THREE_SOURCE_FRONTIER_REQUIRED")
    need(not frontier50_enabled or
         (type(v310_frontier_manifest_path) is str and
          bool(v310_frontier_manifest_path) and
          not (progressive_enabled or region_enabled or grid_enabled or
               percent_enabled or multiregion_percent_grid or nested_percent_grid)),
         "V310_EXCLUSIVE_SHA_FRONTIER_PROOF_REQUIRED")
    need(not progressive_enabled or
         (all(type(x) is str and bool(x) for x in p309_fields)
          and not (region_enabled or grid_enabled or percent_enabled or
                   multiregion_percent_grid or nested_percent_grid)),
         "V309_EXCLUSIVE_VERIFIED_PRIOR_PROOF_REQUIRED")
    need(type(dense_nested_grid_full_scan) is bool and
         (grid_enabled or not dense_nested_grid_full_scan),
         "V307_FULL_SCAN_REQUIRES_EXPLICIT_GRID_OPT_IN")
    need(not grid_enabled or (
         type(dense_nested_grid_max_level) is int and
         dense_nested_grid_max_level in dense_grid.LEVELS and
         not (region_enabled or percent_enabled or multiregion_percent_grid or
              nested_percent_grid) and
         adaptive_initial_global_calls == 160 and
         adaptive_confirmation_calls == 8),
         "V307_EXCLUSIVE_DENSE_GRID_OPT_IN")
    need(not sem_precision_priority_optin or not (
         region_enabled or grid_enabled or progressive_enabled or
         frontier50_enabled or frontier100_enabled or
         model_guided_multiregion or percent_enabled or
         multiregion_percent_grid or nested_percent_grid),
         "V318_ONLY_PLAIN_V290_POLICY_WITH_EXPLICIT_OPTIN")
    special_enabled = (region_enabled or grid_enabled or
                       progressive_enabled or frontier50_enabled or
                       frontier100_enabled or model_guided_multiregion)
    need(not (region_enabled and
              (percent_enabled or multiregion_percent_grid or nested_percent_grid)),
         "V304_EXCLUSIVE_ADAPTIVE_REGION_OPT_IN")
    need(region_enabled or
         (adaptive_initial_global_calls == 160 and
          adaptive_confirmation_calls == 8),
         "V304_OPTIONS_REQUIRE_EXPLICIT_OPT_IN")
    region_planner = (idea003_reserve if idea003_stratified_reserve_optin
                      else idea002_radius if idea002_radius_optin
                      else seed_escape_regions if seed_retained_coarse_escape_regions
                      else hybrid_regions if hybrid_region_grid_neighbors
                      else durable_regions)
    metadata_keys = (model_guided.METADATA if model_guided_multiregion else
                     frontier100.METADATA if frontier100_enabled else
                     frontier50.METADATA if frontier50_enabled else
                     progressive21.METADATA if progressive_enabled else
                     dense_grid.METADATA if grid_enabled else
                     V304_METADATA + (("hybrid_method",)
                                      if (hybrid_region_grid_neighbors or
                                          seed_retained_coarse_escape_regions or
                                          idea002_radius_optin or
                                          idea003_stratified_reserve_optin)
                                      else ()))
    if model_guided_multiregion:
        need(adaptive_initial_global_calls == 160 and
             adaptive_confirmation_calls == 8,
             "V312_NO_REGION_POLICY_OPTIONS_WITH_MODEL_GUIDED")
        model_opts=model_guided.options(max_native_calls)
    if region_enabled:
        region_opts = durable_regions.options(
            max_native_calls, adaptive_initial_global_calls,
            adaptive_confirmation_calls)
    need(type(multiregion_percent_grid) is bool and
         (not multiregion_percent_grid or percent_enabled),
         "MULTIREGION_REQUIRES_PERCENT_GRID_OPT_IN")
    need(type(nested_percent_grid) is bool and
         (not nested_percent_grid or multiregion_percent_grid),
         "NESTED_GRID_REQUIRES_MULTIREGION_OPT_IN")
    need(not nested_percent_grid or percentage_grid_points == "auto" or
         (type(percentage_grid_points) is int and
          percentage_grid_points in nested_regions.LEVELS),
         "NESTED_GRID_LEVEL_6_11_21_41_ONLY")
    need(percentage_grid_points is None or
         percentage_grid_points == "auto" or
         (type(percentage_grid_points) is int and
          3 <= percentage_grid_points <= 41),
         "PERCENT_GRID_OPT_IN_POINTS_3_TO_41_OR_AUTO")
    need(context.get("schema") == adaptive.SCHEMA and
         context.get("status") == "READY_TO_SELECT_B_SCOUT_WITH_FINAL_T_NATIVE",
         "ADMITTED_ADAPTIVE_CONTEXT_REQUIRED")
    identity = context["identity"]
    normalized = context["bundle"]["prepared"]["scenario"]
    runtime = normalized["scenario"]["runtime"]
    need(max_native_calls <= runtime["max_native_calls"],
         "TOTAL_NATIVE_BUDGET_EXCEEDS_TYPED_SCENARIO")
    with binary.open("rb") as executable:
        binary_sha=hashlib.file_digest(executable,"sha256").hexdigest()
    need(binary_sha == identity["binary_sha256"], "SIMC_BINARY_SHA_CHANGED")
    need(adaptive.identity(context["bundle"], identity["binary_sha256"],
         identity["revision"], identity["scout_iterations"],
         identity["confirm_iterations"]) == identity,
         "EXACT_ADAPTIVE_CONTEXT_IDENTITY_DRIFT")
    scenario.vector(flask_vector, "V291_FLASK_F")
    need(sum(flask_vector.values()) == normalized["budget"]["F"],
         "FLASK_F_NOT_SCENARIO")
    if joint_mode:
        domain=joint.checked_execution_domain(context)
        B,lower,upper=domain.total,domain.lower,domain.upper
        need(flask_vector==context["joint_proposal"]["identity"]["selected_F"],
             "JOINT_GROUP_ANCHOR_F_DRIFT")
    else:
        B, lower, upper = constraints.bounds(
            normalized, adaptive.feasible_budget(context, flask_vector))
    need(B == identity["base_B"], "APPROVED_B_CHANGED")
    warm_enabled=warm_start_vectors is not None
    if warm_enabled:
        need(not special_enabled and not percent_enabled and
             not sem_precision_priority_optin,"WARM_START_EXCLUSIVE_OPT_IN")
        import v290_warm_start_proposals as warm
        warm_start_vectors=warm.validate(warm_start_vectors,B,lower,upper,max_native_calls)
    prior_v309=None
    frontier_v310=None
    frontier_v311=None
    if frontier100_enabled:
        frontier_v311=frontier100.load_three_original_sources(
            v311_three_source_manifest_path)
        need(frontier_v311["source_profile_sha256"]==
                 identity["source_profile_sha256"] and
             frontier_v311["binary_sha256"]==identity["binary_sha256"] and
             frontier_v311["revision"]==identity["revision"] and
             frontier_v311["B"]==B and
             tuple(frontier_v311["lower"])==tuple(lower) and
             tuple(frontier_v311["upper"])==tuple(upper) and
             frontier_v311["scout_iterations"]==identity["scout_iterations"] and
             frontier_v311["confirm_iterations"]==identity["confirm_iterations"] and
             max_native_calls==frontier100.geometry(
                 B,tuple(lower),tuple(upper))["calls"],
             "V311_ORIGINAL_THREE_SOURCE_PROFILE_OR_BUDGET_DRIFT")
    if frontier50_enabled:
        frontier_v310=frontier50.load_frontier(v310_frontier_manifest_path)
        need(frontier_v310["source_profile_sha256"]==
                 identity["source_profile_sha256"] and
             frontier_v310["binary_sha256"]==identity["binary_sha256"] and
             frontier_v310["revision"]==identity["revision"] and
             frontier_v310["B"]==B and
             tuple(frontier_v310["lower"])==tuple(lower) and
             tuple(frontier_v310["upper"])==tuple(upper) and
             frontier_v310["scout_iterations"]==identity["scout_iterations"] and
             frontier_v310["confirm_iterations"]==identity["confirm_iterations"] and
             max_native_calls==frontier50.geometry(
                 B,tuple(lower),tuple(upper))["native_cap"],
             "V310_EXACT_SOURCE_BOUNDS_OR_NEW50_BUDGET_DRIFT")
    if progressive_enabled:
        prior_v309=progressive21.load_original_prior(*p309_fields)
        need(prior_v309["source_profile_sha256"]==
                 identity["source_profile_sha256"] and
             prior_v309["binary_sha256"]==identity["binary_sha256"] and
             prior_v309["revision"]==identity["revision"] and
             prior_v309["B"]==B and
             tuple(prior_v309["lower"])==tuple(lower) and
             tuple(prior_v309["upper"])==tuple(upper) and
             prior_v309["scout_iterations"]==identity["scout_iterations"] and
             prior_v309["confirm_iterations"]==identity["confirm_iterations"] and
             max_native_calls==progressive21.geometry(
                 B,tuple(lower),tuple(upper))["total_calls"],
             "V309_ORIGINAL_SOURCE_PROFILE_BINARY_BOUNDS_OR_CAP_DRIFT")
    # Existing runtime provides only two exact iteration identities for now.
    scout_iters = identity["scout_iterations"]
    confirm_iters = identity["confirm_iterations"]
    need(scout_iters < confirm_iters, "LONG_RUN_REQUIRES_TWO_ITERATION_LEVELS")
    policy_sha = hashlib.sha256(pathlib.Path(search.__file__).read_bytes()).hexdigest()
    seal = {
        "schema": SCHEMA, "policy_sha256": policy_sha,
        "context": identity, "flask_F": flask_vector,
        "max_native_calls": max_native_calls,
        "scout_iterations": scout_iters,
        "confirm_iterations": confirm_iters,
        "B": B, "lower": constraints.to_target(lower),
        "upper": constraints.to_target(upper),
        "statistical_confidence": 0.95,
    }
    grouped=research_profileset_group_size is not None
    need(type(research_cubic24) is bool and (not research_cubic24 or grouped),
         "LAB154_EXPLICIT_GROUP_MODE_REQUIRED")
    need(research_parallel_workers is None or research_cubic24,
         "LAB178_PARALLEL_REQUIRES_CUBIC64")
    if grouped:
        import lab131_profileset_group as groups
        execute_group=groups.execute_or_replay
        need(type(research_profileset_group_size) is int and
             2<=research_profileset_group_size<=64 and not
             (special_enabled or percent_enabled or sem_precision_priority_optin or
              warm_enabled or case_timing_trace),
             "LAB131_EXCLUSIVE_ORDINARY_V290_GROUP_MODE")
        seal["experimental_profileset_group"]={
            "schema":groups.SCHEMA,"max_group_size":research_profileset_group_size,
            "source_sha256":hashlib.sha256(pathlib.Path(groups.__file__).read_bytes()).hexdigest(),
            "cancel":"finish_group_then_pause","retry":"whole_incomplete_group",
            "ordinary_portable_cache_admission":False}
    if joint_mode:
        import functools
        import joint_static_group as joint_group
        workers=1 if research_parallel_workers is None else research_parallel_workers
        prior_path=output/"V291_SESSION.json"
        prior_mode=(read_json(prior_path).get("joint_group_execution") if prior_path.exists() else None)
        if prior_path.exists():need(prior_mode is not None,"JOINT_GROUP_SESSION_CONTRACT_DRIFT")
        _,mode=joint_group.select(identity["revision"],workers,prior_mode)
        execute_group=functools.partial(joint_group.execute_or_replay,workers=workers)
        seal["joint_group_execution"]=mode
        seal["joint_proposal_identity"]=context["joint_proposal"]["identity"]
    elif research_parallel_workers is not None:
        import functools
        import parallel_extended_contract as parallel_contract
        prior_path=output/"V291_SESSION.json"
        prior_mode=(read_json(prior_path).get("experimental_profileset_parallel")
                    if prior_path.exists() else None)
        parallel,mode=parallel_contract.select(identity["revision"],research_parallel_workers,prior_mode)
        execute_group=functools.partial(parallel.execute_or_replay,
                                       workers=research_parallel_workers)
        seal["experimental_profileset_parallel"]=mode
    if research_cubic24:
        if joint_mode:
            import joint_static_method_policy as cubic
        else:
            import lab135_method_policy as cubic
        cubic_kwargs,cubic_initial=cubic_preflight(context,flask_vector,output,
            max_native_calls=max_native_calls,group_size=research_profileset_group_size)
        seal["experimental_cubic24"]={
            "schema":cubic.SCHEMA,"method":"cubic24","schedule":[24,16,16,8],
            "source_sha256":hashlib.sha256(pathlib.Path(cubic.__file__).read_bytes()).hexdigest(),
            "model_source_sha256":hashlib.sha256(pathlib.Path(model_guided.__file__).read_bytes()).hexdigest(),
            "scout_iterations":56,"confirm_iterations":320,"native_cap":64,
            "whole_wave_only":True,"proposal_only":True}
        def cubic_wave(rows):
            return cubic_initial if not rows else cubic.plans(rows,**cubic_kwargs)
    if warm_enabled:
        seal["experimental_warm_start"]={
            "schema":warm.SCHEMA,
            "source_sha256":hashlib.sha256(pathlib.Path(warm.__file__).read_bytes()).hexdigest(),
            "vectors":warm_start_vectors,
            "proposal_only":True}
    if sem_precision_priority_optin:
        seal["experimental_v318_sem_precision_priority"] = {
            "schema": sem_priority.SCHEMA,
            "source_sha256": hashlib.sha256(pathlib.Path(
                sem_priority.__file__).read_bytes()).hexdigest(),
            "baseline_v290_policy_sha256": policy_sha,
            "same_35_320_iteration_identities": True,
            "no_change_to_v290_scout_and_precision_cadence": True,
        }
    if region_enabled:
        seal["experimental_adaptive_regions"] = {
            "schema": durable_regions.SCHEMA,
            "v302_sha256": hashlib.sha256(
                pathlib.Path(region_geometry.__file__).read_bytes()).hexdigest(),
            "v303_sha256": hashlib.sha256(
                pathlib.Path(region_resources.__file__).read_bytes()).hexdigest(),
            "v304_sha256": hashlib.sha256(
                pathlib.Path(durable_regions.__file__).read_bytes()).hexdigest(),
            **region_opts,
        }
        if hybrid_region_grid_neighbors:
            seal["experimental_adaptive_regions"]["hybrid_v305"] = {
                "schema": hybrid_regions.SCHEMA,
                "source_sha256": hashlib.sha256(
                    pathlib.Path(hybrid_regions.__file__).read_bytes()).hexdigest(),
            }

        if (seed_retained_coarse_escape_regions or idea002_radius_optin or
                idea003_stratified_reserve_optin):
            seal["experimental_adaptive_regions"]["seed_retained_v306"] = {
                "schema": seed_escape_regions.SCHEMA,
                "source_sha256": hashlib.sha256(
                    pathlib.Path(seed_escape_regions.__file__).read_bytes()).hexdigest(),
                "v305_dependency_sha256": hashlib.sha256(
                    pathlib.Path(hybrid_regions.__file__).read_bytes()).hexdigest(),
            }
        if idea002_radius_optin:
            seal["experimental_adaptive_regions"]["idea002_v328"] = {
                "schema": idea002_radius.SCHEMA,
                "source_sha256": hashlib.sha256(pathlib.Path(
                    idea002_radius.__file__).read_bytes()).hexdigest(),
                "same_two_native_iteration_identities": True,
                "new_native_executor": False,
            }
        if idea003_stratified_reserve_optin:
            seal["experimental_adaptive_regions"]["idea003_v330"] = {
                "schema": idea003_reserve.SCHEMA,
                "source_sha256": hashlib.sha256(pathlib.Path(
                    idea003_reserve.__file__).read_bytes()).hexdigest(),
                "settings": idea003_reserve.SETTINGS,
                "only_global_reserve_candidate_changed": True,
            }
    if grid_enabled:
        dense_grid.budget(max_native_calls)
        seal["experimental_dense_nested_grid"] = {
            "schema": dense_grid.SCHEMA,
            "source_sha256": hashlib.sha256(
                pathlib.Path(dense_grid.__file__).read_bytes()).hexdigest(),
            "v302_geometry_sha256": hashlib.sha256(
                pathlib.Path(region_geometry.__file__).read_bytes()).hexdigest(),
            "max_level": dense_nested_grid_max_level,
            "complete_grid_first": dense_nested_grid_full_scan,
            "levels": [level for level in dense_grid.LEVELS
                       if level <= dense_nested_grid_max_level],
            "budget": dense_grid.budget(max_native_calls),
        }
    if model_guided_multiregion:
        seal["experimental_model_guided_regions"] = {
            "schema":model_guided.SCHEMA,
            "source_sha256":hashlib.sha256(pathlib.Path(
                model_guided.__file__).read_bytes()).hexdigest(),
            "v290_global_sha256":hashlib.sha256(pathlib.Path(
                search.__file__).read_bytes()).hexdigest(),
            "v307_pool_sha256":hashlib.sha256(pathlib.Path(
                dense_grid.__file__).read_bytes()).hexdigest(),
            "settings":model_opts,
            "prediction_is_only_a_candidate_heuristic":True,
        }
    if frontier100_enabled:
        seal["experimental_external_frontier100"]={
            "schema":frontier100.SCHEMA,
            "source_sha256":hashlib.sha256(pathlib.Path(
                frontier100.__file__).read_bytes()).hexdigest(),
            "geometry_sha256":hashlib.sha256(pathlib.Path(
                progressive21.__file__).read_bytes()).hexdigest(),
            "original_native_verifier_sha256":hashlib.sha256(pathlib.Path(
                frontier100.raw_checkpoint.__file__).read_bytes()).hexdigest(),
            "verified_original_three_source_frontier":json.loads(json.dumps(
                frontier_v311,sort_keys=True,allow_nan=False)),
        }
    if frontier50_enabled:
        seal["experimental_external_frontier50"]={
            "schema":frontier50.SCHEMA,
            "source_sha256":hashlib.sha256(pathlib.Path(
                frontier50.__file__).read_bytes()).hexdigest(),
            "v309_sha256":hashlib.sha256(pathlib.Path(
                progressive21.__file__).read_bytes()).hexdigest(),
            "v308_sha256":hashlib.sha256(pathlib.Path(
                frontier50.raw_checkpoint.__file__).read_bytes()).hexdigest(),
            "verified_historical_frontier":json.loads(json.dumps(
                frontier_v310,sort_keys=True,allow_nan=False)),
        }
    if progressive_enabled:
        seal["experimental_prior_anchored_21"] = {
            "schema":progressive21.SCHEMA,
            "source_sha256":hashlib.sha256(pathlib.Path(
                progressive21.__file__).read_bytes()).hexdigest(),
            "v307_geometry_sha256":hashlib.sha256(pathlib.Path(
                dense_grid.__file__).read_bytes()).hexdigest(),
            "v308_raw_proof_sha256":hashlib.sha256(pathlib.Path(
                progressive21.raw_checkpoint.__file__).read_bytes()).hexdigest(),
            "origin":json.loads(json.dumps(prior_v309,sort_keys=True,
                                          allow_nan=False)),
            "coverage":list(progressive21.geometry(
                B,tuple(lower),tuple(upper))["milestone_targets"]),
        }
    if percent_enabled:
        seal["experimental_percent_grid"] = {
            "schema": percent_grid.SCHEMA,
            "source_sha256": hashlib.sha256(
                pathlib.Path(percent_grid.__file__).read_bytes()).hexdigest(),
            "resolution": percentage_grid_points,
        }
        if multiregion_percent_grid:
            seal["experimental_multiregion"] = {
                "schema": multiregion_grid.SCHEMA,
                "source_sha256": hashlib.sha256(
                    pathlib.Path(multiregion_grid.__file__).read_bytes()).hexdigest(),
                "throughput_sha256": hashlib.sha256(
                    pathlib.Path(measured_resolution.__file__).read_bytes()
                ).hexdigest(),
            }
            if nested_percent_grid:
                seal["experimental_multiregion"]["nested_grid"] = {
                    "schema": nested_regions.SCHEMA,
                    "source_sha256": hashlib.sha256(
                        pathlib.Path(nested_regions.__file__).read_bytes()
                    ).hexdigest(),
                }
    # Normal local product runs can reuse the original v292 exact-case
    # validator before sealing a new output. Never alter an existing
    # session or enable reuse for research policies / explicit cache-only.
    local_reuse_started = None
    local_lookup_trace = None
    if (local_reuse_root is not None and not output.exists() and
            not cache_only and not special_enabled and not percent_enabled and
            not sem_precision_priority_optin and not warm_enabled and not grouped):
        import v292_portable_native_case_cache as portable
        local_reuse_started = time.monotonic()
        imported = portable.reuse_local_verified_prefix(context,flask_vector,output,
            local_reuse_root,seal=seal,bounds=(B,lower,upper),
            cancel_file=cancel_file,max_elapsed_seconds=max_elapsed_seconds)
        if case_timing_trace:
            local_lookup_trace = {
                "outcome": "IMPORTED" if imported else "NO_IMPORT",
                "elapsed_seconds": time.monotonic()-local_reuse_started,
            }
    if output.exists():
        need(not output.is_symlink(), "OUTPUT_SYMLINK_NOT_ALLOWED")
    output.mkdir(parents=True, exist_ok=True)
    seal_path = output / "V291_SESSION.json"
    if seal_path.exists():
        need(read_json(seal_path) == seal, "SEALED_SESSION_IDENTITY_DRIFT")
    else:
        need(not any(output.iterdir()), "NONEMPTY_UNSEALED_SESSION_REJECTED")
        atomic(seal_path, seal)
    (output / "cases").mkdir(exist_ok=True)
    journal_path = output / "V291_JOURNAL.jsonl"
    pending_path = output / "V291_PENDING.json"
    progress_path = output / "V291_PROGRESS.json"
    report_path = output / "V291_RESULT.json"
    calibration = {"native_revision": identity["revision"]}
    stored, torn_tail = _read_journal_prefix(
        journal_path, allow_torn_tail=recover_verified_journal_tail)
    need(len(stored) <= max_native_calls, "JOURNAL_EXCEEDS_SESSION_BUDGET")
    # Validation on resume is linear in existing case count, not a repeated
    # O(N^2) scan during each newly appended case.
    observations = []
    verified_groups={}
    verified_group_end=-1
    verified_group_start=None
    for row in stored:
        if research_cubic24:
            need("profileset_group_start" in row,"LAB154_NON_GROUP_ROW_IN_CUBIC_SESSION")
        plan = {k: row[k] for k in ("index", "phase",
                                    "target", "iterations")}
        if region_enabled:
            need(all(k in row for k in metadata_keys) and
                 (hybrid_region_grid_neighbors or
                  seed_retained_coarse_escape_regions or idea002_radius_optin or
                  idea003_stratified_reserve_optin or "hybrid_method" not in row) and
                 not any(k in row for k in dense_grid.METADATA),
                 "V305_JOURNAL_REGION_METADATA_MISSING")
            plan.update({k: row[k] for k in metadata_keys})
        elif grid_enabled:
            need(all(k in row for k in metadata_keys) and
                 not any(k in row for k in (*V304_METADATA,"hybrid_method",
                                           *progressive21.METADATA)),
                 "V307_JOURNAL_GRID_METADATA_MISSING")
            plan.update({k: row[k] for k in metadata_keys})
        elif progressive_enabled:
            need(all(k in row for k in metadata_keys) and
                 not any(k in row for k in (*V304_METADATA,"hybrid_method",
                                           *dense_grid.METADATA,*frontier50.METADATA)),
                 "V309_JOURNAL_PROGRESSIVE_METADATA_MISSING")
            plan.update({k: row[k] for k in metadata_keys})
        elif frontier50_enabled:
            need(all(k in row for k in metadata_keys) and
                 not any(k in row for k in (*V304_METADATA,"hybrid_method",
                                           *dense_grid.METADATA,
                                           *progressive21.METADATA,
                                           "frontier100_stage","level21_new_cursor")),
                 "V310_JOURNAL_FRONTIER_METADATA_MISSING")
            plan.update({k: row[k] for k in metadata_keys})
        elif frontier100_enabled:
            need(all(k in row for k in metadata_keys) and
                 not any(k in row for k in (*V304_METADATA,"hybrid_method",
                                           *dense_grid.METADATA,
                                           *progressive21.METADATA,
                                           "frontier_stage","new21_cursor",
                                           *model_guided.METADATA)),
                 "V311_JOURNAL_FRONTIER_METADATA_MISSING")
            plan.update({k: row[k] for k in metadata_keys})
        elif model_guided_multiregion:
            need(all(k in row for k in metadata_keys) and
                 not any(k in row for k in (*V304_METADATA,"hybrid_method",
                                           *dense_grid.METADATA,
                                           *progressive21.METADATA,
                                           *frontier50.METADATA,
                                           *frontier100.METADATA)),
                 "V312_JOURNAL_SURROGATE_METADATA_MISSING_OR_FOREIGN")
            plan.update({k: row[k] for k in metadata_keys})
        else:
            need(not any(k in row for k in
                         (*V304_METADATA, "hybrid_method",
                          *dense_grid.METADATA,
                          *progressive21.METADATA,
                          *frontier50.METADATA,
                          *frontier100.METADATA,
                          *model_guided.METADATA)),
                 "V307_UNSEALED_METADATA_IN_LEGACY_JOURNAL")
        if grouped and row["index"]<verified_group_end:
            need(row.get("profileset_group_start")==verified_group_start,
                 "LAB151_GROUP_JOURNAL_MEMBERSHIP_DRIFT")
        if grouped and "profileset_group_start" in row:
            start=row["profileset_group_start"]
            need(type(start) is int and 0<=start<=row["index"],"LAB131_GROUP_INDEX")
            if start not in verified_groups:
                root=groups.group_root(output,start)
                group_plans=groups.load(root/"plan.json")["plans"]
                if research_cubic24:
                    need(group_plans==cubic_wave(observations),"LAB154_REPLAY_WAVE_DRIFT")
                need(start==len(observations) and len(group_plans)>=2 and
                     start+len(group_plans)<=len(stored),"LAB131_GROUP_JOURNAL_CONTIGUITY")
                need([p["index"] for p in group_plans]==list(range(start,start+len(group_plans))),
                     "LAB151_GROUP_PLAN_INDEX_DRIFT")
                verified_group_start=start
                verified_group_end=start+len(group_plans)
                group_requests=[_request(context,flask_vector,output,p)[0] for p in group_plans]
                projected,actuals,_=execute_group(root,group_plans,group_requests,binary,cache_only=True)
                verified_groups[start]=[
                    _compact(q,a,"NEW_NATIVE",p)|{"profileset_group_start":start}
                    for q,a,p in zip(projected,actuals,group_plans)]
            offset=row["index"]-start
            need(0<=offset<len(verified_groups[start]),"LAB131_GROUP_ROW_OFFSET")
            expected=verified_groups[start][offset]
        else:
            need("profileset_group_start" not in row,"LAB131_UNSEALED_GROUP_ROW")
            req, folder = _request(context, flask_vector, output, plan)
            actual, _ = _verified_row(req, binary, folder, calibration, allow_cache=True)
            expected = _compact(req, actual, row["source"], plan)
        # Old v291 journals omitted a real seed. When every original
        # input/JSON2/receipt SHA has been revalidated above, permit only
        # that single missing metadata field and keep the old journal bytes.
        if row.get("simc_seed") is None and expected["simc_seed"] is not None:
            former = dict(expected)
            former["simc_seed"] = None
            need(former == row, "RECORDED_NATIVE_CASE_BYTES_OR_SUMMARY_DRIFT")
            observations.append(expected)
        else:
            need(expected == row, "RECORDED_NATIVE_CASE_BYTES_OR_SUMMARY_DRIFT")
            observations.append(row)
    if warm_enabled:
        warm_args=dict(total=B,lower=lower,upper=upper,max_native_calls=max_native_calls,
                       scout_iterations=scout_iters,confirmation_iterations=confirm_iters,
                       max_iterations=confirm_iters)
        warm.audit(observations,vectors=warm_start_vectors,**warm_args)
    if model_guided_multiregion:
        model_guided.audit_recorded_history(
            observations,total=B,lower=lower,upper=upper,
            max_native_calls=max_native_calls,
            scout_iterations=scout_iters,
            confirmation_iterations=confirm_iters)
    if frontier100_enabled:
        frontier100.audit_recorded_history(
            observations,total=B,lower=lower,upper=upper,
            max_native_calls=max_native_calls,
            scout_iterations=scout_iters,
            confirmation_iterations=confirm_iters)
    if frontier50_enabled:
        frontier50.audit_recorded_history(
            observations,total=B,lower=lower,upper=upper,
            max_native_calls=max_native_calls,
            scout_iterations=scout_iters,
            confirmation_iterations=confirm_iters)
    if progressive_enabled:
        progressive21.audit_committed_history(
            observations,total=B,lower=lower,upper=upper,
            max_native_calls=max_native_calls,
            scout_iterations=scout_iters,
            confirmation_iterations=confirm_iters)
    if grid_enabled:
        # Exact per-case Native input/JSON2/receipt is already authenticated
        # above; also reject a forged historical grid cursor or anchor that
        # would silently skip unmeasured lattice cells after restart.
        dense_grid.audit_recorded_history(
            observations,total=B,lower=lower,upper=upper,
            max_level=dense_nested_grid_max_level)
    pending = read_json(pending_path) if pending_path.exists() else None
    if research_cubic24:
        need(pending is None and not torn_tail,"LAB154_FOREIGN_PENDING_OR_TORN_WAVE")
    if torn_tail:
        need(pending is not None and pending.get("index")==len(stored),
             "TORN_JOURNAL_PENDING_REQUIRED")
    if pending is not None and pending["index"] < len(stored):
        row = stored[pending["index"]]
        need(all(row[k] == pending[k] for k in
                 ("index", "target", "iterations", "phase",
                  *(metadata_keys if special_enabled else ()))),
             "ALREADY_COMMITTED_PENDING_DISAGREES")
        pending_path.unlink()
        pending = None
    need(pending is None or
         (pending["index"] == len(stored) and
          set(pending) == ({"index", "target", "iterations", "phase",
                            "decision"} |
                           (set(metadata_keys) if special_enabled else set()))),
         "PENDING_CASE_NOT_CONTIGUOUS")
    if warm_enabled and pending is not None:
        replan=warm.next_plan(observations,vectors=warm_start_vectors,
                             native_calls_used=len(observations),**warm_args)
        action=replan["next_request"]
        need(action is not None and pending=={
            "index":len(observations),"target":action["target"],
            "iterations":action["iterations"],"phase":action["phase"],
            "decision":replan["decision"]},"WARM_START_PENDING_PROPOSAL_DRIFT")
    if sem_precision_priority_optin and pending is not None:
        replan = sem_priority.next_plan(
            [{"target": row["target"], "iterations": row["iterations"],
              "dps_mean": row["dps_mean"], "dps_sem": row["dps_sem"]}
             for row in observations],
            total=B, lower=lower, upper=upper,
            native_calls_used=len(observations),
            max_native_calls=max_native_calls,
            scout_iterations=scout_iters,
            confirmation_iterations=confirm_iters,
            max_iterations=confirm_iters)
        action = replan.get("next_request")
        need(action is not None and pending == {
            "index": len(observations),
            "target": action["target"],
            "iterations": action["iterations"],
            "phase": action["phase"],
            "decision": replan["decision"]},
            "V318_PENDING_REPLAN_OR_SESSION_IDENTITY_DRIFT")
    if special_enabled and pending is not None:
        # A persisted pending request is a source of truth ONLY after its
        # exact deterministic plan is reconstructed from verified journal.
        if model_guided_multiregion:
            proposed_pending=model_guided.next_plan(
                observations,total=B,lower=lower,upper=upper,
                max_native_calls=max_native_calls,
                scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters)
        elif frontier100_enabled:
            proposed_pending=frontier100.next_plan(
                observations,total=B,lower=lower,upper=upper,
                max_native_calls=max_native_calls,scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters)
        elif frontier50_enabled:
            proposed_pending=frontier50.next_plan(
                observations,total=B,lower=lower,upper=upper,
                max_native_calls=max_native_calls,scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters)
        elif progressive_enabled:
            proposed_pending=progressive21.next_plan(
                observations,total=B,lower=lower,upper=upper,
                max_native_calls=max_native_calls,scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters)
        elif grid_enabled:
            proposed_pending = dense_grid.next_plan(
                observations, total=B, lower=lower, upper=upper,
                max_native_calls=max_native_calls, scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters,
                max_level=dense_nested_grid_max_level,
                complete_grid_first=dense_nested_grid_full_scan)
        else:
            proposed_pending = region_planner.next_plan(
                observations, total=B, lower=lower, upper=upper,
                max_native_calls=max_native_calls, scout_iterations=scout_iters,
                confirmation_iterations=confirm_iters,
                initial_global_calls=adaptive_initial_global_calls,
                confirmation_calls=adaptive_confirmation_calls)
        need(proposed_pending["next_request"] is not None,
             "V304_PENDING_PLAN_DRIFT")
        action = proposed_pending["next_request"]
        expected_pending = {
            "index": len(observations), "phase": action["phase"],
            "target": action["target"], "iterations": action["iterations"],
            "decision": proposed_pending["decision"],
            **{key: action[key] for key in metadata_keys},
        }
        need(pending == expected_pending, "V304_PENDING_PLAN_DRIFT")
    attempts = _count_attempts(output)
    if grouped: attempts += sum("profileset_group_start" in row for row in stored)
    need(attempts <= max_native_calls, "PREVIOUS_NATIVE_ATTEMPTS_EXCEED_BUDGET")
    need(attempts >= len(stored), "JOURNAL_WITHOUT_NATIVE_ATTEMPT")
    if research_cubic24:
        need(attempts==len(stored) and len(stored) in (0,24,40,56,64),
             "LAB154_WAVE_BOUNDARY_DRIFT")
    if torn_tail:
        # Existing product lock, exact pending and prior journal validation
        # already hold. Reuse only the normal fully sealed Native receipt.
        # Missing/unreceipted output is never a retry or a recovery candidate.
        need(len(stored)<max_native_calls and attempts>len(stored),
             "TORN_JOURNAL_NO_RECORDED_NATIVE_ATTEMPT")
        req, folder = _request(context, flask_vector, output, pending)
        marker = folder.parent/"V065_PROGRESS.json"
        need(marker.is_file() and read_json(marker).get("native_attempts")==1
             and (folder/"result.json").is_file()
             and (folder/"native_receipt.json").is_file(),
             "TORN_JOURNAL_VERIFIED_NATIVE_RECEIPT_REQUIRED")
        actual, source = _verified_row(req, binary, folder, calibration, allow_cache=True)
        need(source=="CACHED_VERIFIED_NATIVE", "TORN_JOURNAL_RECOVERY_NATIVE_FORBIDDEN")
        row = _finish_verified_journal_tail(journal_path, torn_tail, req, actual, pending)
        stored.append(row)
        observations.append(row)
        pending_path.unlink()
        pending = None
    new_this_invocation = 0
    cached_this_invocation = len(stored)
    if local_lookup_trace is not None:
        # Only the imported prefix, after ordinary journal verification;
        # do not count later disk hits or resumed sessions.
        local_lookup_trace["verified_imported_cases"] = (
            len(stored) if local_lookup_trace["outcome"]=="IMPORTED" else 0)
    started = (local_reuse_started if local_reuse_started is not None
               else time.monotonic())
    status = "STARTED"
    # Opt-in telemetry is not part of the policy, cache, or source seal.
    # Missing case timestamps after a crash are visible gaps, not estimates.
    original_trace_path = output / time_trace.NAME
    timing_sha = (time_trace.identity_hash(seal_path)
                  if case_timing_trace else None)
    trace_invocation_id = (uuid.uuid4().hex if case_timing_trace else None)
    traced_cases = (time_trace.load(original_trace_path, observations,
                                    timing_sha) if case_timing_trace else [])
    # Optional throughput telemetry, not part of a native-DPS receipt or
    # the exact-cache identity. A lost/malformed hint must never block resume.
    timing_path = output / "V298_NATIVE_TIMINGS.json"
    timings = []
    if percent_enabled and timing_path.is_file():
        try:
            hints = read_json(timing_path)
            if type(hints) is list:
                for hint in hints[-11:]:
                    if (type(hint) is dict and
                            type(hint.get("index")) is int and
                            type(hint.get("seconds")) in (float, int) and
                            0 <= hint["index"] < len(observations) and
                            observations[hint["index"]]["phase"] == "scout" and
                            observations[hint["index"]]["source"] == "NEW_NATIVE" and
                            math.isfinite(hint["seconds"]) and
                            0 < hint["seconds"] <= 240):
                        timings.append(hint)
        except (OSError, ValueError, TypeError):
            pass
    try:
        while True:
            planning_started=(time.monotonic() if case_timing_trace else None)
            existing_pending = pending is not None
            plan_elapsed = 0.0
            if cancel_file and pathlib.Path(cancel_file).exists():
                status = "PAUSED_USER_CANCEL"
                break
            if max_elapsed_seconds is not None and (
                    time.monotonic() - started >= max_elapsed_seconds):
                status = "PAUSED_ELAPSED_BUDGET"
                break
            if pending is None and attempts >= max_native_calls:
                status = "BUDGET_EXHAUSTED"
                break
            if grouped and pending is None:
                remaining=max_native_calls-attempts
                if max_new_native_this_invocation is not None:
                    remaining=min(remaining,max_new_native_this_invocation-new_this_invocation)
                root=groups.group_root(output,len(observations))
                old_plan=root/"plan.json"
                if research_cubic24:
                    # No partial-wave planning: pause if invocation allowance
                    # cannot cover the entire next independent measured wave.
                    plans=cubic_wave(observations)
                    need(bool(plans),"LAB154_WAVE_PLAN_MISSING")
                    if old_plan.is_file():
                        need(groups.load(old_plan)["plans"]==plans,"LAB154_RETRY_WAVE_DRIFT")
                    if not (root/"complete.json").is_file():
                        if cache_only:
                            status="PAUSED_CACHE_ONLY";break
                        if len(plans)>remaining:
                            status="PAUSED_INVOCATION_NATIVE_BUDGET";break
                    allowed=len(plans)
                elif old_plan.is_file():
                    plans=groups.load(old_plan)["plans"]
                    need(2<=len(plans)<=research_profileset_group_size and
                         len(plans)<=max_native_calls-attempts,"LAB151_SAVED_GROUP_BUDGET_DRIFT")
                    if len(plans)>remaining and not (root/"complete.json").is_file():
                        status="PAUSED_INVOCATION_NATIVE_BUDGET";break
                    allowed=len(plans)
                else:
                    allowed=min(research_profileset_group_size,max(0,remaining))
                if allowed>=2:
                    if not research_cubic24:
                        prefix=groups.independent_global_prefix(
                            observations,total=B,lower=lower,upper=upper,
                            native_calls_used=attempts,max_native_calls=max_native_calls,
                            max_group=allowed,invocation_calls_remaining=allowed,
                            pending_exists=False,scout_iterations=scout_iters,
                            confirmation_iterations=confirm_iters,max_iterations=confirm_iters)
                        plans=[{"index":a["index"],"phase":a["next_request"]["phase"],
                                "target":a["next_request"]["target"],"iterations":a["next_request"]["iterations"],
                                "decision":a["decision"]} for a in prefix["actions"]]
                    if old_plan.is_file():
                        need(groups.load(old_plan)["plans"]==plans,"LAB131_RETRY_PLAN_DRIFT")
                    if len(plans)>=2:
                        requests=[_request(context,flask_vector,output,p)[0] for p in plans]
                        eligible=all(groups.eligible_profile(r) for r in requests)
                        if research_cubic24:
                            need(eligible,"LAB154_WAVE_PROFILE_DRIFT")
                        if old_plan.is_file():need(eligible,"LAB131_RETRY_PROFILE_DRIFT")
                        if eligible:
                            if cache_only and not (root/"complete.json").is_file():
                                status="PAUSED_CACHE_ONLY";break
                            if cancel_file and pathlib.Path(cancel_file).exists():
                                status="PAUSED_USER_CANCEL";break
                            projected,actuals,fresh=execute_group(
                                root,plans,requests,binary,cache_only=cache_only)
                            rows=[_compact(q,a,"NEW_NATIVE",p)|{"profileset_group_start":len(observations)}
                                  for q,a,p in zip(projected,actuals,plans)]
                            # Single atomic commit for the small whole-group journal.
                            # A complete receipt without journal commit is replayed
                            # on the next explicit invocation; no duplicate Native.
                            groups.atomic_bytes(journal_path,b"".join(_journal_line(r) for r in observations+rows))
                            observations.extend(rows)
                            attempts+=len(rows)
                            if fresh:new_this_invocation+=len(rows)
                            else:cached_this_invocation+=len(rows)
                            atomic(progress_path,{"schema":SCHEMA,"status":"CHECKPOINTED",
                                "completed_cases":len(observations),"native_attempts_cumulative":attempts,
                                "new_native_this_invocation":new_this_invocation,
                                "verified_cached_this_invocation":cached_this_invocation,
                                "last_case_key":rows[-1]["case_key"],"global_optimum_proven":False})
                            continue
            if pending is None:
                need(not research_cubic24,"LAB154_NO_V290_FALLTHROUGH")
                if model_guided_multiregion:
                    proposed=model_guided.next_plan(
                        observations,total=B,lower=lower,upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters)
                elif frontier100_enabled:
                    proposed=frontier100.next_plan(
                        observations,total=B,lower=lower,upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters)
                elif frontier50_enabled:
                    proposed=frontier50.next_plan(
                        observations,total=B,lower=lower,upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters)
                elif progressive_enabled:
                    proposed=progressive21.next_plan(
                        observations,total=B,lower=lower,upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters)
                elif grid_enabled:
                    proposed = dense_grid.next_plan(
                        observations, total=B, lower=lower, upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters,
                        max_level=dense_nested_grid_max_level,
                complete_grid_first=dense_nested_grid_full_scan)
                elif region_enabled:
                    proposed = region_planner.next_plan(
                        observations, total=B, lower=lower, upper=upper,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters,
                        initial_global_calls=adaptive_initial_global_calls,
                        confirmation_calls=adaptive_confirmation_calls)
                else:
                    planner = (nested_regions.next_plan if nested_percent_grid
                               else multiregion_grid.next_plan if multiregion_percent_grid
                               else percent_grid.next_plan if percent_enabled
                               else sem_priority.next_plan if sem_precision_priority_optin
                               else warm.next_plan if warm_enabled
                               else search.next_plan)
                    point_count = percentage_grid_points
                    if percentage_grid_points == "auto":
                        remaining_seconds = (
                            max_elapsed_seconds - (time.monotonic() - started)
                            if max_elapsed_seconds is not None else None)
                        estimate_kwargs = {
                            "remaining_calls": max(0, max_native_calls-attempts),
                            "seconds_available": (max(0.001, remaining_seconds)
                                if remaining_seconds is not None else None),
                        }
                        if multiregion_percent_grid:
                            estimator = (nested_regions.choose_points_from_throughput
                                         if nested_percent_grid else
                                         measured_resolution.choose_points_from_throughput)
                            point_count = estimator(
                                [hint["seconds"] for hint in timings],
                                confirmation_to_scout_iterations=(
                                    confirm_iters/scout_iters),
                                **estimate_kwargs)
                        else:
                            # Existing v298 auto sessions retain source SHA/algorithm.
                            point_count = percent_grid.choose_points_from_throughput(
                                [hint["seconds"] for hint in timings],
                                **estimate_kwargs)
                    proposed = planner(
                        [{"target": row["target"], "iterations": row["iterations"],
                          "dps_mean": row["dps_mean"], "dps_sem": row["dps_sem"]}
                         for row in observations],
                        total=B, lower=lower, upper=upper,
                        native_calls_used=attempts,
                        max_native_calls=max_native_calls,
                        scout_iterations=scout_iters,
                        confirmation_iterations=confirm_iters,
                        max_iterations=confirm_iters,
                        **({"reference_points": point_count}
                           if percent_enabled else {}),
                        **({"vectors":warm_start_vectors} if warm_enabled else {}))
                if proposed["next_request"] is None:
                    status = proposed["status"]
                    break
                action = proposed["next_request"]
                pending = {"index": len(observations),
                           "target": action["target"],
                           "iterations": action["iterations"],
                           "phase": action["phase"],
                           "decision": proposed["decision"]}
                if special_enabled:
                    pending.update({key: action[key] for key in metadata_keys})
                atomic(pending_path, pending)
                if case_timing_trace:
                    plan_elapsed=time.monotonic()-planning_started
            request_preflight_started = (
                time.monotonic() if case_timing_trace else None)
            req, folder = _request(context, flask_vector, output, pending)
            previous_marker = folder.parent / "V065_PROGRESS.json"
            prior_attempt = (read_json(previous_marker).get("native_attempts")
                             if previous_marker.exists() else 0)
            need(prior_attempt in (0, 1), "CASE_ATTEMPT_MARKER_INVALID")
            cached_case = (folder / "result.json").is_file() and (
                folder / "native_receipt.json").is_file()
            # Crash after starting Native with neither complete receipt nor
            # authenticated recoverable result must never consume another
            # Native automatically.
            if prior_attempt and not cached_case and not (
                    recover_verified_partial and
                    (folder / "result.json").is_file()):
                raise LongRunBlocked("PARTIAL_NATIVE_NEEDS_EXPLICIT_RECOVERY")
            if not cached_case and not prior_attempt:
                if cache_only:
                    status = "PAUSED_CACHE_ONLY"
                    break
                if (max_new_native_this_invocation is not None and
                        new_this_invocation >= max_new_native_this_invocation):
                    status = "PAUSED_INVOCATION_NATIVE_BUDGET"
                    break
                need(attempts < max_native_calls, "TOTAL_NATIVE_BUDGET_EXHAUSTED")
                if cancel_file and pathlib.Path(cancel_file).exists():
                    status = "PAUSED_USER_CANCEL"
                    break
            # v065 is a scoped per-case executor; per-case marker resides in a
            # unique parent, and v291 owns the global multi-case limit.
            progress = {"native_attempts": prior_attempt}
            native_started = time.monotonic()
            request_preflight_elapsed = (
                native_started-request_preflight_started
                if case_timing_trace else 0.0)
            result = engine.execute_one(
                req, calibration, binary, folder, progress,
                cancel_file=cancel_file, cache_only=cache_only,
                recover_verified_partial=recover_verified_partial)
            native_elapsed = time.monotonic() - native_started
            ingest_started = (time.monotonic() if case_timing_trace else None)
            native = _accept_execution_result(
                req, folder, result, "NATIVE_DOUBLE_ACCEPTANCE_DRIFT")
            source = result["source"]
            if source == "NEW_NATIVE":
                attempts += 1
                new_this_invocation += 1
            else:
                cached_this_invocation += 1
            row = _compact(req, native, source, pending)
            ingest_elapsed = (time.monotonic()-ingest_started
                              if case_timing_trace else 0.0)
            commit_started = (time.monotonic() if case_timing_trace else None)
            _append_journal(journal_path, row)
            observations.append(row)
            pending_path.unlink()
            if (percent_enabled and source == "NEW_NATIVE" and
                    row["phase"] == "scout" and
                    math.isfinite(native_elapsed) and native_elapsed > 0):
                timings.append({"index": row["index"],
                                "seconds": round(native_elapsed, 6)})
                timings = timings[-11:]
                try:
                    atomic(timing_path, timings)
                except OSError:
                    # Optional pacing telemetry never invalidates real Native.
                    pass
            pending = None
            atomic(progress_path, {
                "schema": SCHEMA, "status": "CHECKPOINTED",
                "completed_cases": len(observations),
                "native_attempts_cumulative": attempts,
                "new_native_this_invocation": new_this_invocation,
                "verified_cached_this_invocation": cached_this_invocation,
                "last_case_key": req["case_key"],
                "global_optimum_proven": False})
            if case_timing_trace:
                entry=time_trace.record(
                    row,session_sha256=timing_sha,
                    plan_pending_seconds=plan_elapsed,
                    request_preflight_seconds=request_preflight_elapsed,
                    engine_execute_seconds=native_elapsed,
                    native_json_ingest_seconds=ingest_elapsed,
                    journal_checkpoint_seconds=time.monotonic()-commit_started,
                    invocation_elapsed_seconds=time.monotonic()-started,
                    resumed_pending=existing_pending,
                    invocation_id=trace_invocation_id)
                time_trace.append(original_trace_path,entry)
                traced_cases.append(entry)
    except Exception as exc:
        status = "PARTIAL_OR_BLOCKED"
        try:
            atomic(progress_path, {
                "schema": SCHEMA, "status": status,
                "error": type(exc).__name__ + ":" + str(exc),
                "completed_cases": len(observations),
                "native_attempts_cumulative": (_count_attempts(output)+sum("profileset_group_start" in row for row in observations) if grouped else _count_attempts(output)),
                **({"experimental_profileset_group":_group_execution_cost(output)} if grouped else {}),
                "global_optimum_proven": False})
        except Exception as persist_error:
            # Failure reporting is best-effort. Even recounting the original
            # attempt markers can fail (malformed JSON or integrity error),
            # not just atomic I/O. Never replace the primary execution
            # exception or manufacture a trustworthy attempt count.
            # v293 owns the separate worker-state report.
            print("V291_FAILURE_PROGRESS_WRITE_BLOCKED:",
                  type(persist_error).__name__, str(persist_error), file=sys.stderr, flush=True)
        raise
    summary = _summary(observations, context)
    report = {"schema": SCHEMA, "status": status,
              "policy": (cubic.SCHEMA if research_cubic24
                         else model_guided.SCHEMA if model_guided_multiregion
                         else frontier100.SCHEMA if frontier100_enabled
                         else frontier50.SCHEMA if frontier50_enabled
                         else progressive21.SCHEMA if progressive_enabled
                         else dense_grid.SCHEMA if grid_enabled
                         else idea003_reserve.SCHEMA if idea003_stratified_reserve_optin
                         else idea002_radius.SCHEMA if idea002_radius_optin
                         else seed_escape_regions.SCHEMA if seed_retained_coarse_escape_regions
                         else hybrid_regions.SCHEMA if hybrid_region_grid_neighbors
                         else durable_regions.SCHEMA if adaptive_region_resources
                         else nested_regions.SCHEMA if nested_percent_grid
                         else multiregion_grid.SCHEMA if multiregion_percent_grid
                         else percent_grid.SCHEMA if percent_enabled
                         else sem_priority.SCHEMA if sem_precision_priority_optin
                         else warm.SCHEMA if warm_enabled
                         else "v290_multiscale_noisy_simplex_policy_v1"),
              "official_formula": "T=G+J+F+O",
              "base_B": B, "fixed_O": identity["oil_vector"],
              "final_T": identity["approved_final_T"],
              "native_attempts_cumulative": attempts,
              "new_native_this_invocation": new_this_invocation,
              "verified_cache_cases_this_invocation": cached_this_invocation,
              "completed_cases": len(observations),
              "summary": summary,
              "confirmed_selected_pair_95": confirmed_selected_pair_95(
                  observations, confirm_iters),
              "confidence_for_display": 0.95,
              "no_global_optimum_proof": True,
              "native_cases_not_to_be_confused_with_iterations": True}
    if research_cubic24:
        report["experimental_cubic24"]=seal["experimental_cubic24"]
    if grouped:
        report["experimental_profileset_group"]=_group_execution_cost(output)|{
            "logical_candidate_count":attempts,"max_group_size":research_profileset_group_size,
            "cancel":"finish_group_then_pause","product_portable_cache_admission":False}
    if joint_mode:
        report["joint_group_execution"]=seal["joint_group_execution"] | {
            "requested_iterations":sum(r["iterations"] for r in observations),
            "reported_iterations":sum(r["reported_iterations"] for r in observations),
            "counted_samples":sum(r["samples"] for r in observations)}
        report["joint_proposal_identity"]=seal["joint_proposal_identity"]
    elif research_parallel_workers is not None:
        report["experimental_profileset_parallel"]=seal["experimental_profileset_parallel"] | {
            "requested_iterations":sum(r["iterations"] for r in observations),
            "reported_iterations":sum(r["reported_iterations"] for r in observations),
            "counted_samples":sum(r["samples"] for r in observations)}
    if case_timing_trace:
        if local_lookup_trace is not None:
            report["experimental_local_cache_lookup"]=local_lookup_trace
        report["experimental_case_timing_trace"]=time_trace.summary(
            traced_cases,observations)
        report["experimental_wall_confirmed_checkpoints"]=time_trace.checkpoints(
            traced_cases,observations,confirm_iters)
    if model_guided_multiregion:
        report["model_guided_progress"]=model_guided.coverage(
            observations,max_native_calls=max_native_calls)
    if frontier100_enabled:
        report["frontier100_coverage"]=frontier100.coverage(
            observations,total=B,lower=lower,upper=upper,
            prior=frontier_v311)
        report["origin50_raw_sha256"]=frontier_v311["third50_raw_sha256"]
    if frontier50_enabled:
        report["frontier50_coverage"]=frontier50.coverage(
            observations,total=B,lower=lower,upper=upper,
            frontier=frontier_v310)
        report["origin25_raw_sha256"]=frontier_v310["old25_raw_archive_sha256"]
    if progressive_enabled:
        report["progressive_level21_coverage"]=progressive21.coverage(
            observations,total=B,lower=lower,upper=upper,
            prior_count=prior_v309["prior_level11_count"])
        report["origin11_artifact_sha256"]=prior_v309["raw_archive_sha256"]
    if grid_enabled:
        report["dense_grid_coverage"] = dense_grid.coverage(
            observations, total=B, lower=lower, upper=upper,
            max_level=dense_nested_grid_max_level)
    atomic(report_path, report)
    atomic(progress_path, {
        "schema": SCHEMA, "status": status,
        "completed_cases": len(observations),
        "native_attempts_cumulative": attempts,
        "new_native_this_invocation": new_this_invocation,
        "verified_cached_this_invocation": cached_this_invocation,
        **({"experimental_profileset_group":report["experimental_profileset_group"]}
           if grouped else {}),
        "global_optimum_proven": False})
    if open_folder and os.name == "nt":
        try:
            os.startfile(str(output))
        except Exception:
            pass
    return report



def _extended_manifest_inputs(original, paths, max_native_calls, *,
                              research_scout_floor=None):
    """Exact staged source bytes, without admission or any filesystem writes."""
    need(type(max_native_calls) is int and
         6 <= max_native_calls <= 100000,
         "EXTENDED_NATIVE_BUDGET_RANGE")
    cfg=read_json(paths["scenario_json"])
    existing=cfg["runtime"]["max_native_calls"]
    need(type(existing) is int and 1<=existing<max_native_calls,
         "ONLY_INCREASE_VERIFIED_RUNTIME_BUDGET")
    cfg["runtime"]["max_native_calls"]=max_native_calls
    # Bounded research-only opt-in for the fixed-N comparison. Re-authenticate
    # the new runtime via v096 instead of mutating an accepted identity.
    # Normal user staging and old session paths are byte-compatible.
    if research_scout_floor is not None:
        need(type(research_scout_floor) is int and research_scout_floor==32
             and cfg["runtime"]["scout_iterations"]==35
             and cfg["runtime"]["confirm_iterations"]==320,
             "V331_EXPLICIT_RESEARCH_SCOUT_FLOOR_32_ONLY")
        cfg["runtime"]["scout_iterations"]=research_scout_floor
    need(type(original) is dict and original["native_limit"]>=6 and
         original["native_limit"]<=max_native_calls,
         "EXISTING_TYPED_NATIVE_LIMIT_NOT_COMPATIBLE")
    copied=dict(original)
    copied.update({
        "profile_simc":"profile.simc",
        "scenario_json":"scenario.json",
        "fillers_json":"fillers.json",
        "static_cache_json":(
            str(paths["static_cache_json"])
            if paths["static_cache_json"] is not None else None),
        "native_binary":str(paths["native_binary"]),
        "output_dir":"simc_results",
        "cancel_file":"CANCEL",
    })
    return {
        "profile.simc":pathlib.Path(paths["profile_simc"]).read_bytes(),
        "scenario.json":(json.dumps(cfg,sort_keys=True,
                                     separators=(",",":"),ensure_ascii=False)
                         +"\n").encode("utf8"),
        "fillers.json":pathlib.Path(paths["fillers_json"]).read_bytes(),
        "manifest.json":(json.dumps(copied,sort_keys=True,
                                    separators=(",",":"),ensure_ascii=False)
                         +"\n").encode("utf8"),
    }



def stage_extended_manifest(ready, manifest_path, max_native_calls, *,
                            source_loader=None, research_scout_floor=None):
    """Fork a verified *input only*, not the old v094/v291 result/cache.

    This is the product user's explicit long-run budget opt-in. Keep exact
    profile, F/O/J/gear and source evidence byte-identical. The newly typed
    runtime changes the scenario digest; v096 must reauthenticate it BEFORE
    accepting any Native candidate. No historical sessions are overwritten.
    """
    manifest_path=pathlib.Path(manifest_path).resolve(strict=True)
    need(type(max_native_calls) is int and
         6 <= max_native_calls <= 100000,
         "EXTENDED_NATIVE_BUDGET_RANGE")
    need(type(ready) is dict and "manifest" in ready and
         "paths" in ready and "plan" in ready,
         "VERIFIED_V096_ENTRY_REQUIRED")
    paths=ready["paths"]
    inputs=_extended_manifest_inputs(
        ready["manifest"],paths,max_native_calls,
        research_scout_floor=research_scout_floor)
    directory=manifest_path.parent/(
        ("v291_longrun_%d"%max_native_calls) if research_scout_floor is None
        else ("v331_research_longrun_%d_floor%d"%(max_native_calls,research_scout_floor)))
    need(not directory.is_symlink(),"LONGRUN_STAGE_SYMLINK")
    directory.mkdir(parents=True,exist_ok=True)
    def write_identical(path,data):
        need(not path.is_symlink() and
             (not path.exists() or path.is_file() and
              path.read_bytes()==data),
             "LONGRUN_STAGED_SESSION_SOURCE_DRIFT")
        if not path.exists():
            path.write_bytes(data)
    for file,content in inputs.items():
        write_identical(directory/file,content)
    if source_loader is None:
        import v096_unified_product_entry as entry
        source_loader=entry.source
    upgraded=source_loader(directory/"manifest.json")
    old_plan=ready["plan"]
    new_plan=upgraded["plan"]
    need(all(new_plan.get(k)==old_plan.get(k) for k in
             ("base_B","fixed_O","final_T","source_profile_sha256",
              "budget_source","binary_sha256"))
         and new_plan["scenario_digest"]!=old_plan["scenario_digest"],
         "EXTENDED_RUNTIME_MUST_REAUTHENTICATE_SOURCE_NEW_SESSION")
    new_runtime=upgraded["context"]["bundle"]["prepared"]["scenario"][
        "scenario"]["runtime"]
    need(new_runtime["max_native_calls"]==max_native_calls and
         (research_scout_floor is None or
          new_runtime["scout_iterations"]==research_scout_floor),
         "EXTENDED_RUNTIME_NOT_EFFECTIVE")
    return upgraded, directory/"manifest.json"


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Long-run v290 Native execution through exact v093/v065")
    p.add_argument("--manifest", required=True)
    p.add_argument("--max-native-calls", type=int, required=True)
    p.add_argument("--max-new-native-this-invocation", type=int, default=None)
    p.add_argument("--max-elapsed-seconds", type=float, default=None)
    p.add_argument("--cache-only", action="store_true")
    p.add_argument("--recover-verified-partial", action="store_true")
    p.add_argument("--adaptive-region-resources", action="store_true",
                   help="EXPERIMENTAL, opt-in v303 region resource policy")
    p.add_argument("--hybrid-region-grid-neighbors", action="store_true",
                   help="EXPERIMENTAL, opt-in v305 grid + v290 regional moves")
    p.add_argument("--seed-retained-coarse-escape-regions", action="store_true",
                   help="EXPERIMENTAL, opt-in v306 seed retention and 12/24 pct B escapes")
    p.add_argument("--idea002-radius-optin", action="store_true",
                   help="EXPERIMENTAL, opt-in v328 measured regional radius")
    p.add_argument("--dense-nested-grid-max-level", type=int,
                   choices=dense_grid.LEVELS, default=None,
                   help="EXPERIMENTAL v307 nested coverage grid, 6/11/21/41/81")
    p.add_argument("--dense-nested-grid-full-scan", action="store_true",
                   help="EXPERIMENTAL v307 complete finite lattice before local zoom")
    p.add_argument("--model-guided-multiregion", action="store_true",
                   help="EXPERIMENTAL v312 cubic surrogate and diverse regional SimC proposals")
    p.add_argument("--warm-start-vectors-json",
                   help="RESEARCH ONLY JSON list of 1-5 feasible base-B vectors; proposals, not measured DPS")
    p.add_argument("--case-timing-trace", action="store_true",
                   help="RESEARCH ONLY v316 original per-case elapsed times, extra fsync")
    p.add_argument("--adaptive-global-calls", type=int, default=160)
    p.add_argument("--adaptive-confirm-calls", type=int, default=8)
    p.add_argument("--portable-archive",
                   help="Explicit original v291 Native case ZIP (import only)")
    p.add_argument("--portable-archive-sha256",
                   help="Approved SHA256 of exact original ZIP")
    args = p.parse_args(argv)
    import v096_unified_product_entry as product
    ready = product.source(args.manifest)
    original_runtime=ready["context"]["bundle"]["prepared"]["scenario"]["scenario"]["runtime"]
    if args.max_native_calls>original_runtime["max_native_calls"]:
        ready,_=stage_extended_manifest(ready,args.manifest,args.max_native_calls,
                                        source_loader=product.source)
    paths = ready["paths"]
    try:
        need(bool(args.portable_archive) ==
             bool(args.portable_archive_sha256),
             "PORTABLE_ARCHIVE_AND_SHA_MUST_BE_PAIRED")
        if args.portable_archive:
            # Import only: any new Native after rekeyed SHA validation requires
            # a separate explicit invocation on the sealed resumed session.
            need(args.max_new_native_this_invocation in (None, 0) and
                 args.recover_verified_partial is False and
                 args.warm_start_vectors_json is None,
                 "PORTABLE_IMPORT_SEPARATE_FROM_NEW_NATIVE_OR_PARTIAL_RECOVERY")
            import v292_portable_native_case_cache as portable
            result = portable.import_verified_archive(
                ready["context"], ready["flask"], paths["native_binary"],
                paths["output_dir"], args.portable_archive,
                args.portable_archive_sha256,
                max_native_calls=args.max_native_calls)
        else:
            result = run(
                ready["context"], ready["flask"], paths["native_binary"],
                paths["output_dir"], max_native_calls=args.max_native_calls,
                max_new_native_this_invocation=args.max_new_native_this_invocation,
                max_elapsed_seconds=args.max_elapsed_seconds,
                cancel_file=paths["cancel_file"], cache_only=args.cache_only,
                recover_verified_partial=args.recover_verified_partial,
                adaptive_region_resources=args.adaptive_region_resources,
                hybrid_region_grid_neighbors=args.hybrid_region_grid_neighbors,
                seed_retained_coarse_escape_regions=args.seed_retained_coarse_escape_regions,
                idea002_radius_optin=args.idea002_radius_optin,
                dense_nested_grid_max_level=args.dense_nested_grid_max_level,
                dense_nested_grid_full_scan=args.dense_nested_grid_full_scan,
                model_guided_multiregion=args.model_guided_multiregion,
                case_timing_trace=args.case_timing_trace,
                warm_start_vectors=(json.loads(args.warm_start_vectors_json)
                                    if args.warm_start_vectors_json is not None else None),
                adaptive_initial_global_calls=args.adaptive_global_calls,
                adaptive_confirmation_calls=args.adaptive_confirm_calls,
                open_folder=True)
        print(json.dumps({"status": result["status"],
                          "completed_cases": result["completed_cases"],
                          "native_attempts_cumulative":
                          result["native_attempts_cumulative"],
                          "report": str(paths["output_dir"] / "V291_RESULT.json")},
                         ensure_ascii=False))
        return 0
    except Exception as exc:
        print("V291_BLOCKED_OR_PARTIAL:", type(exc).__name__, str(exc),
              file=sys.stderr)
        print("Result folder:", paths["output_dir"], file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
