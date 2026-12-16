"""Lab189 H1: actual installed user HTTP -> v293 worker -> joint Cubic64.
One source workspace, two representative requests; no engine fork, no mocks.
Retain bounded public QA Native evidence, not original source DB or credentials.
Historical 71423 fixture is an evidence identity, not a production restriction.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import pathlib
import shutil
import time
import zipfile

from fastapi.testclient import TestClient
import v106_user_session_controller as core
import v113_local_web_api as web
import v216_environment_build_coordinator as owner
import v167_product_season_gear_adapter as gear_adapter
import v101_common_representative_equipment as common
import v848_embellishment_recipe_source as emb_source
import v286_representative_oil_source_binding as oil_source
import v289_retail_live_build_source as retail
import v293_local_longrun_session as lr
import joint_static_group as group
from addon_b_actual_native_71423_once import PIN, BUILD, CLI_SHA, CLI_ZIP_SHA, need
from addon_a_actual_warm_pilot_71423_once import B_RECEIPT_SHA
from p1_static_oil_installed_71423_once import verified_install, budget
from ssfindout_talent_conversion import file_sha, write_json

CAP = 64
WAVES = (24, 16, 16, 8)
TRINKETS = (273796, 273649)  # exact previous public Fire QA pair, re-admitted normally


def selected_crafts(catalog, public, options):
    """Same source-owned physical selection as the earlier A pilot.
    No unrelated third-trinket scan or Native probe to choose a test item.
    """
    raw = {r["item_id"]: r for rows in catalog["catalog"]["gear"]["slot_groups"].values()
           for r in rows}
    candidates = []
    for r in sorted(public["choices"]["selectable_stat_craft"], key=lambda x: x["item_id"]):
        slot, iid = r.get("slot_hint"), r["item_id"]
        if (slot not in ("wrists", "feet", "waist", "back", "neck")
                or "mage/fire" not in r["compatible_dps_specs"]
                or common.inherent_variable_crafted_input(raw[iid]) is not None):
            continue
        for token, entry in sorted(options.items()):
            if iid in entry["item_ids"]:
                candidates.append({"slot": slot, "item_id": iid, "ilevel": 334,
                                   "options": {"crafted_stats": "49/36", "embellishment": token}})
    pair = next(([a, b] for a in candidates for b in candidates
                 if a["slot"] != b["slot"] and a["item_id"] != b["item_id"]
                 and a["options"]["embellishment"] != b["options"]["embellishment"]), None)
    need(pair is not None, "H1_NO_TWO_SOURCE_SUPPORTED_CRAFTS")
    return pair


def group_files(output):
    return sorted((output / "groups").glob("group_*/complete.json"))


def retain(output, dest):
    """Bounded public generated QA records, including unsuccessful group evidence."""
    if not output.is_dir():
        return
    paths = [p for p in output.glob("V291_*") if p.is_file()]
    paths += [p for p in (output / "groups").rglob("*") if p.is_file()]
    # Native files only, no raw source databases, private user uploads or CLI.
    paths = sorted(set(p for p in paths if p.suffix in (".json", ".jsonl", ".simc", ".txt")))
    need(all(not p.is_symlink() and p.resolve().is_relative_to(output.resolve())
             for p in paths), "H1_EVIDENCE_PATH")
    need(sum(p.stat().st_size for p in paths) <= 256_000_000, "H1_EVIDENCE_BOUND")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for p in paths:
            z.write(p, p.relative_to(output).as_posix())


def main():
    p = argparse.ArgumentParser()
    for name in ("cli-zip", "prior-receipt", "workspace", "out"):
        p.add_argument("--" + name, required=True, type=pathlib.Path)
    p.add_argument("--prior-h1-dir", type=pathlib.Path)
    a = p.parse_args()
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    workspace = a.workspace.resolve(); workspace.mkdir(parents=True, exist_ok=False)
    root = workspace / "runs"
    rec = {"schema": "lab189_main_actual_native_h1_v1", "status": "STARTED",
           "source_revision": PIN, "game_build": BUILD, "binary_sha256": CLI_SHA,
           "compile_attempts": 0, "base_build_attempts": 0, "selected_oil_variant_attempts": 0,
           "dps_ceiling_total": CAP if a.prior_h1_dir else CAP * 2, "cases": [], "user_pc_tested": False,
           "scope": "PUBLIC_DEVELOPER_QA_ACTUAL_HTTP_WORKER_NATIVE_NOT_USER_PC"}
    start = time.monotonic()
    def save(): write_json(out / "receipt.json", rec)
    def phase(name):
        rec["phase"] = name; save()
        print("H1_PHASE", name, flush=True)
    save()
    app = None
    try:
        phase("RETAINED_CLI_AND_SOURCE_IDENTITY")
        live = retail.discover(region="KR")
        rec["observed_live_build"] = live["game_build"]; save()
        need(live["game_build"] == BUILD, "H1_LIVE_CHANGED_NO_HISTORICAL_SUBSTITUTE")
        need(file_sha(a.cli_zip) == CLI_ZIP_SHA and file_sha(a.prior_receipt) == B_RECEIPT_SHA,
             "H1_RETAINED_ARTIFACT_SHA")
        prior = json.loads(a.prior_receipt.read_bytes())
        need(prior["status"] == "PASS_ACTUAL_B_INSTALLED_NATIVE_COMPARISON"
             and prior["game_build"] == BUILD and prior["source_sha"] == PIN
             and prior["binary_sha256"] == CLI_SHA, "H1_PRIOR_SCOPE")
        talents = next(r["talents"] for r in prior["conversion_cases"] if r["row"] == 1)
        app = web.create_app(root=root, update_root=workspace / "managed",
                             token="lab189-h1-public-qa", update_platform="win32")
        jobs, updater = app.state.jobs, app.state.simc_updates
        phase("INSTALL_RETAINED_CLI")
        installed = updater.install_self_built(str(a.cli_zip.resolve()),
            sevenzip=__import__("v193_simc_local_updater").PY7ZR_TOOL)
        exe = pathlib.Path(installed["active_binary"]).resolve(strict=True)
        need(file_sha(exe) == CLI_SHA and installed["installed"]["source_revision_full"] == PIN
             and installed["installed"]["source_game_build"] == BUILD, "H1_CLI_IDENTITY")
        available = group.available_cpu_count()
        workers = 4 if available >= 4 else 1
        rec["available_cpu_count"] = available; rec["explicit_workers"] = workers
        rec["install_non_dps_smokes"] = installed.get("non_dps_cli_smoke_calls")
        common_args = dict(game_build=BUILD, target_ilevel=334, simc_revision_hint=PIN,
                           source_target_socket_count=4, observed_simc_build=BUILD,
                           prefer_installed_variant=True)
        phase("ONE_BASE_ENVIRONMENT")
        rec["base_build_attempts"] += 1; save()
        base = jobs.build_season_environment(**common_args, auto_initial_core_build=True,
            auto_initial_core_simc_binary=str(exe),
            progress=lambda n: phase("BASE_" + n) if isinstance(n, str) and n.isupper() else None)
        rec["base_native_calls_reported"] = base.get("native_calls")
        rec["base_environment_ready"] = base.get("environment_ready")
        rec["base_environment_status"] = base.get("status"); save()
        base_path, base_doc = verified_install(base)
        rec["base_budget"] = budget(base_doc); rec["base_manifest"] = base_doc["manifest_sha256"]
        flask = base_doc["official_F_physical_source"]["physical_item_id"]
        stage = root / "_fresh_season_sources" / ("wago_" + BUILD)
        save()
        with TestClient(app, base_url="http://127.0.0.1:8765") as client:
            headers = {"x-simc-local-token": "lab189-h1-public-qa", "origin": "http://127.0.0.1:8765"}
            def call(method, path, body=None, binary=False):
                res = client.request(method, path, headers=headers,
                                     **({"json": body} if body is not None else {}))
                if res.status_code != 200:
                    try: detail = res.json().get("detail")
                    except ValueError: detail = None
                    # Original API's safe diagnostic code, no raw credentials or source bytes.
                    rec["http_failure"] = {"route": path, "status": res.status_code,
                        "code": detail.get("code") if isinstance(detail, dict) else None}
                    save()
                    raise ValueError("H1_HTTP_" + str(res.status_code))
                return res.content if binary else res.json()

            def execute(name, doc, crafts, oils, manual_T, split):
                phase(name + "_REQUEST")
                controls = core.standard_controls(("mage", "fire"))
                intent = {"flask": "auto", "crafted": {
                    r["slot"]: ("auto" if i == 0 else "locked") for i, r in enumerate(crafts)}}
                controls.update(race="human", talents=talents, ilevel=334, final_T=manual_T,
                    oil_hands=list(oils), trinket_ids=list(TRINKETS), embellishments=crafts,
                    targets=1, duration_seconds=300,
                    report_options={"report_details": False, "collect_action_sequence": False},
                    research_profileset_group_size=64, research_cubic24=True,
                    joint_static_intent=intent)
                if workers > 1: controls["research_parallel_workers"] = workers
                req = dict(controls=controls, binary=str(exe), revision=PIN,
                    current_season_product=True, installed_season_game_build=BUILD,
                    installed_manifest_sha256=doc["manifest_sha256"], user_socket_total=4,
                    selected_flask_item_id=flask, selected_oil_item_ids_by_hand=oils,
                    max_native_calls=CAP, max_new_native_this_invocation=24,
                    max_elapsed_seconds=900, continuous=not split)
                web.LongRunStartRequest.model_validate(req)
                case = {"name": name, "intent": intent, "crafts": crafts, "manual_T": manual_T,
                        "expected_O": doc["official_O"], "dps_attempts": 0}
                rec["cases"].append(case); save()
                folder = None
                def wait_quiet(url):
                    end = time.monotonic() + 1000
                    while time.monotonic() < end:
                        st = call("GET", url + "/status")
                        prog = st["progress"]
                        case["dps_attempts"] = prog["native_attempts"]
                        case["completed_cases"] = prog["completed_jobs"]
                        need(0 <= case["dps_attempts"] <= CAP, "H1_DPS_CAP")
                        if not st["active"]:
                            case["worker_status"] = prog["worker"].get("status")
                            case["failure_diagnostic"] = st.get("failure_diagnostic")
                            save()
                            need(case["worker_status"] not in ("BLOCKED_OR_PARTIAL", "QUEUED", "RUNNING"),
                                 "H1_WORKER_FAILED")
                            return st
                        time.sleep(1)
                    call("POST", url + "/cancel", {})
                    raise ValueError("H1_WORKER_WAIT_BOUND")
                try:
                    first = call("POST", "/api/v1/longrun/start", req)
                    sid = first["session_id"]; folder = root / sid
                    case["session_id"] = sid; case["start_status"] = first.get("status")
                    case["start_static_counters"] = {k:v for k,v in first.items()
                        if ("native_calls" in k or "native_attempt" in k) and type(v) in (int, bool)}
                    save()
                    need(lr.config(folder).get("joint_execution") is True, "H1_JOINT_WORKER_REQUIRED")
                    url = "/api/v1/sessions/" + sid + "/longrun"
                    phase(name + "_ACTUAL_WORKER")
                    st = wait_quiet(url)
                    output = lr.stage_path(folder, CAP) / "simc_results"
                    if split:
                        need(st["progress"]["completed_jobs"] == 24
                             and st["progress"]["native_attempts"] == 24, "H1_FIRST_WAVE_ATOMIC_PAUSE")
                        before = {p.name: file_sha(p) for p in group_files(output)}
                        need(len(before) == 1, "H1_FIRST_WAVE_RECEIPT")
                        case["first_wave_checkpoint"] = 24; save()
                        phase(name + "_RESUME")
                        call("POST", url + "/resume", {"continuous": True,
                            "max_new_native_this_invocation": 24, "max_elapsed_seconds": 900})
                        st = wait_quiet(url)
                        need(file_sha(group_files(output)[0]) == next(iter(before.values())),
                             "H1_FIRST_WAVE_CHANGED")
                    need(st["progress"]["completed_jobs"] == CAP
                         and st["progress"]["native_attempts"] == CAP, "H1_FULL_64_NOT_COMPLETE")
                    phase(name + "_ACTUAL_RESULT")
                    result = call("GET", url + "/result")
                    u = result["user_result"]; g = result["joint_group_execution"]
                    need(result["status"] == "BUDGET_EXHAUSTED" and
                         result["completed_cases"] == result["native_calls_cumulative"] == CAP
                         and g["requested_iterations"] == 5696 and g["counted_samples"] == 5632
                         and u["confidence_level"] == 0.95 and not u["global_optimum_proven"],
                         "H1_RESULT_BUDGET_SAMPLE_OR_95")
                    need(u["fixed_O"] == doc["official_O"] and
                         u["final_T"] == u["base_B"] + sum(u["fixed_O"].values()) and
                         (manual_T is None or u["final_T"] == manual_T), "H1_MANUAL_T_O_DRIFT")
                    best = u["observed_first_choice"]
                    need(sum(best["absolute_rating_T"].values()) == u["final_T"] and
                         best["observed_dps_mean"] > 0 and best["simc_sem"] >= 0
                         and "joint" in best, "H1_WINNER_WITNESS_OR_RATING")
                    completed = [json.loads(p.read_bytes()) for p in group_files(output)]
                    need(tuple(len(d["results"]) for d in completed) == WAVES
                         and all(d["exit"]["returncode"] == 0 for d in completed), "H1_GROUP_WAVES")
                    rows = [r for d in completed for r in d["results"]]
                    option_values = {}
                    for row in rows:
                        accepted = row["joint_native_options"]["reported_options"]
                        need(set(accepted) == {"flask", *intent["crafted"]}, "H1_NATIVE_OWNER_SCOPE")
                        for k, v in accepted.items(): option_values.setdefault(k, set()).add(v)
                    counts = {k:len(v) for k,v in option_values.items()}
                    need(all(counts[k] == 1 for k,v in intent["crafted"].items() if v=="locked"),
                         "H1_LOCKED_OWNER_CHANGED")
                    case["observed_option_counts"] = counts
                    case["joint_scope"] = result["joint_scope"]
                    case["result"] = u; case["group_execution"] = g; save()
                    # Existing result context and export use original accepted group evidence.
                    ctx = call("GET", url + "/result-context")
                    key = ctx["candidate"]["case_key"]
                    raw = call("GET", url + "/export-best?case_key=" + key + "&native_calls=64", binary=True)
                    with zipfile.ZipFile(io.BytesIO(raw)) as z:
                        need(z.testzip() is None and set(z.namelist()) ==
                             {"executed_batch.simc", "candidate.simc", "result.json", "observation.json"},
                             "H1_EXPORT_FILES")
                        meta = json.loads(z.read("observation.json"))
                        need(meta["executed_batch_original_bytes"] is True and
                             meta["candidate_profile_executed"] is False and
                             all(hashlib.sha256(z.read(n)).hexdigest() == v
                                 for n,v in meta["sha256"].items()), "H1_EXPORT_SHA")
                    (out / (name + "-best.zip")).write_bytes(raw)
                    case["export_sha256"] = hashlib.sha256(raw).hexdigest()
                    if split:
                        phase(name + "_COMPLETED_CACHE_REPLAY")
                        before = [file_sha(p) for p in group_files(output)]
                        call("POST", url + "/cache-only", {})
                        st = wait_quiet(url)
                        cached = call("GET", url + "/result")
                        need(cached["native_calls_cumulative"] == CAP
                             and cached["cache_hits_this_run"] == CAP
                             and cached["user_result"] == u and
                             [file_sha(p) for p in group_files(output)] == before,
                             "H1_CACHE_ONLY_DRIFT")
                        case["cache_replayed"] = CAP
                    case["status"] = "PASS_ACTUAL_JOINT_64"; save()
                finally:
                    if folder is not None:
                        output = lr.stage_path(folder, CAP) / "simc_results"
                        if output.is_dir():
                            retain(output, out / (name + "-native.zip"))
                            case["native_archive_sha256"] = file_sha(out / (name + "-native.zip"))
                        save()

            if a.prior_h1_dir:
                phase("REUSE_VERIFIED_F_ONLY_HISTORICAL_RECEIPT")
                previous=a.prior_h1_dir.resolve()
                raw=previous/"receipt.json"
                need(file_sha(raw)=="d487223f93f679ab9a8a8451d384d478f5a5355b8ceee502e86256d8a3e10d54",
                     "H1_PRIOR_PARTIAL_RECEIPT_SHA")
                prior_h1=json.loads(raw.read_bytes())
                f=prior_h1["cases"][0]
                need(prior_h1["status"]=="FAIL_OR_BLOCKED" and
                     prior_h1["http_failure"]["code"]=="JOINT_SELECTED_CRAFT_BARE_RECORD_PENDING"
                     and prior_h1["binary_sha256"]==CLI_SHA and prior_h1["game_build"]==BUILD
                     and f["name"]=="F_ONLY" and f["status"]=="PASS_ACTUAL_JOINT_64"
                     and f["completed_cases"]==64 and f["observed_option_counts"]["flask"]>1
                     and file_sha(previous/"F_ONLY-best.zip")==f["export_sha256"]
                     and file_sha(previous/"F_ONLY-native.zip")==f["native_archive_sha256"],
                     "H1_PRIOR_PARTIAL_SCOPE")
                rec["reused_historical_f_only"]={"run_id":49717825035,"artifact_id":16962484635,
                    "receipt_sha256":file_sha(raw),"evidence":f,"new_dps_calls":0}
                save()
            else:
                execute("F_ONLY", base_doc, [], {}, None, False)
            phase("REUSE_BASE_FOR_POSITIVE_O_VARIANT")
            choices = oil_source.preparation_options_from_sealed_stage(stage_root=stage, game_build=BUILD)
            oils = [r for r in choices["items"] if r["simc_enchant_id"] == 8052]
            need(len(oils) == 1, "H1_PREVIOUSLY_OBSERVED_O_SOURCE_UNAVAILABLE")
            oilid = oils[0]["physical_item_id"]
            rec["selected_oil_variant_attempts"] += 1; save()
            positive = jobs.build_season_environment(**common_args, native_G_binary=str(exe),
                consumable_native_binary=str(exe), auto_native_F_requested=True,
                auto_native_O_requested=True, selected_flask_item_id=flask,
                selected_oil_item_ids_by_hand={"main_hand": oilid},
                progress=lambda n: phase("OIL_" + n) if isinstance(n, str) and n.isupper() else None)
            rec["oil_variant_native_calls_reported"] = positive.get("native_calls")
            rec["oil_variant_status"] = positive.get("status")
            rec["common_source_reuse"] = (positive.get("zero_history_build") or {}).get(
                "selected_preparation_reused_common_sources"); save()
            path, doc = verified_install(positive)
            need(sum(doc["official_O"].values()) > 0, "H1_POSITIVE_O_REQUIRED")
            rec["positive_budget"] = budget(doc); save()
            matched = owner.find_verified_installed_season_environment(root, 334,
                expected_game_build=BUILD, expected_installed_manifest_sha256=doc["manifest_sha256"],
                exact_catalog_documents=True)
            need(matched is not None, "H1_CATALOG")
            _, catalog = matched
            public = gear_adapter.public_installed_v213_candidates(catalog,
                        installed_manifest_sha256=doc["manifest_sha256"])
            options = emb_source.effective_installed_options(path, doc)
            if not options:
                options = owner.refresh_existing_embellishments(stage_root=stage,
                    installed_manifest_sha256=doc["manifest_sha256"], include_options=True).get("options")
            need(bool(options), "H1_CRAFT_SOURCE_UNAVAILABLE")
            crafts = selected_crafts(catalog, public, options)
            execute("MIXED", doc, crafts, {"main_hand": oilid}, doc["official_T"] + 10, True)
        rec["status"] = ("PASS_MIXED_ACTUAL_MAIN_JOINT_64" if a.prior_h1_dir else
                         "PASS_TWO_ACTUAL_MAIN_JOINT_64")
    except Exception as exc:
        rec["status"] = "FAIL_OR_BLOCKED"
        rec["reason"] = str(exc).splitlines()[0][:300] if isinstance(exc, ValueError) else type(exc).__name__
        raise
    finally:
        rec["wall_seconds"] = round(time.monotonic() - start, 3); save()
        print("H1_TERMINAL", rec["status"], rec["phase"], rec.get("reason", ""), flush=True)


if __name__ == "__main__":
    main()
