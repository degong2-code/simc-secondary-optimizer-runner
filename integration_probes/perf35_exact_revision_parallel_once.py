"""One-shot developer check of the existing parallel result contract on 5f689a4.
No product admission, no private inputs, no changes to runtime or season caches.
Reuse exact prior public profile and fixed Lab177 proposals; not adaptive quality A/B.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import time
import zipfile

import lab178_parallel_group as parallel
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v193_simc_local_updater as updater
import v1000_local_simc_source_build as builder

REV = "5f689a44c26a55470987f4213b6bee4031f9baac"
OLD = "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD = "12.1.7.71423"
OLD_CLI = "a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
PRIOR_RECEIPT = "28dfedabec9f8cdbe4b70cecd3ed868d15e180b453779d9c5e71b5b411c3f6d9"
PRIOR_ARCHIVE = "9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152"
WORKERS = 4
need = parallel.need
sha = parallel.sha


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
                    encoding="utf8")


def public_inputs(prior, lab177):
    need(file_sha(prior / "receipt.json") == PRIOR_RECEIPT, "PRIOR_RECEIPT_SHA")
    prior_doc = json.loads((prior / "receipt.json").read_bytes())
    need(prior_doc["status"] == "PASS_ACTUAL_A_ARCHIVED_ORIGIN_DIVERSE_PILOT"
         and prior_doc["source_revision"] == OLD
         and prior_doc["binary_sha256"] == OLD_CLI, "PRIOR_SCOPE")
    archive = prior / "craft_change-baseline.zip"
    need(file_sha(archive) == PRIOR_ARCHIVE, "PRIOR_ARCHIVE_SHA")
    with zipfile.ZipFile(archive) as z:
        need(z.testzip() is None, "PRIOR_CRC")
        seal = json.loads(z.read("V291_SESSION.json"))
        journal = [json.loads(x) for x in z.read("V291_JOURNAL.jsonl").splitlines()]
        prefix = "cases/case_00000/native/"
        witness = json.loads(z.read(prefix + "native_receipt.json"))
        input_raw = z.read(prefix + "input.simc")
        raw = z.read(prefix + "result.json")
    doc = json.loads(raw)
    ctx = seal["context"]
    need(ctx["revision"] == OLD and ctx["binary_sha256"] == OLD_CLI
         and ctx["threads"] == 1 and seal["max_native_calls"] == 64
         and seal["scout_iterations"] == 56 and seal["confirm_iterations"] == 320
         and seal["statistical_confidence"] == .95, "PRIOR_SESSION")
    need(witness["status"] == "PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
         and witness["input_sha256"] == sha(input_raw) == journal[0]["input_sha256"]
         and witness["native_json_sha256"] == sha(raw) == journal[0]["native_sha256"]
         and witness["case_key"] == journal[0]["case_key"]
         and witness["native_revision"] == OLD and witness["simc_binary_sha256"] == OLD_CLI
         and witness["target"] == witness["static_rating_verified"] == journal[0]["final_T"],
         "PRIOR_WITNESS")
    zero = dict.fromkeys(numeric.STATS, 0)
    fixed = seal["flask_F"]
    total = seal["B"]
    need(ctx["oil_vector"] == zero
         and witness["external_trinkets"] == ctx["external_trinkets"]
         and witness["external_trinkets"]["known_vector"] == zero
         and fixed == witness["flask_F_component"]
         and total == ctx["base_B"] == ctx["approved_final_T"],
         "PRIOR_FIXED_SCOPE")
    reference = input_raw.decode("utf8")
    need(not any(l.startswith(("seed=", "profileset", "report_details=", "collect_action_sequence="))
                 for l in reference.splitlines()) and "threads=1" in reference.splitlines(),
         "PRIOR_INPUT_SCOPE")
    # This is the exact completed public Lab177 artifact, acquired by pinned
    # Actions run and artifact name. No user trace or new candidate search.
    lab = json.loads((lab177 / "receipt.json").read_bytes())
    need(lab["status"] == "PASS_FULL_CUBIC64_PARALLEL_RESEARCH_NOT_PRODUCT_ADMISSION"
         and lab["revision"] == OLD and lab["binary_sha256"] == OLD_CLI
         and lab["profile"] == "craft_change"
         and lab["source"]["archive_sha256"] == PRIOR_ARCHIVE
         and lab["source"]["input_sha256"] == sha(input_raw)
         and lab["source"]["native_sha256"] == sha(raw), "LAB177_SOURCE_SCOPE")
    rows = lab["arms"]["workers_1"]["rows"]
    need(len(rows) == 64 and lab["arms"]["workers_1"]["group_sizes"] == [24,16,16,8],
         "LAB177_WAVE_SCOPE")
    selected = [("scout", rows[:24], 56), ("precision", rows[56:64], 320)]
    for phase, group, it in selected:
        need(len(group) == (24 if phase == "scout" else 8)
             and all(r["phase"] == phase and r["iterations"] == it
                     and sum(r["target"].values()) == total
                     and all(seal["lower"][k] <= r["target"][k] <= seal["upper"][k]
                             for k in numeric.STATS) for r in group)
             and len({tuple(r["target"][k] for k in numeric.STATS) for r in group}) == len(group),
             "FIXED_PROPOSAL_SCOPE")
    return reference, doc, witness, fixed, total, zero, selected


def run_wave(out, binary, binary_sha, source, phase, rows, it, receipt, seeds, checkpoint):
    reference, original, witness, fixed, total, zero, _ = source
    folder = out / phase
    folder.mkdir()
    requests = []
    for slot, row in enumerate(rows):
        rendered = numeric.render_static_chmv_candidate(reference, row["target"], fixed,
                                                         folder / ("proposal_%03d.json" % slot), it)
        body = rendered["input"] + "report_details=0\ncollect_action_sequence=0\n"
        requests.append({"schema":port.SCHEMA, "rating_semantics":"STATIC_CHMV_C_V1",
            "case_key":sha(("REVISION_DIAGNOSTIC_ONLY:"+str(slot)+":"+sha(body.encode())).encode()),
            "target":row["target"], "iterations":it, "input":body, "input_sha256":sha(body.encode()),
            "json2_location":str(folder / ("proposal_%03d.json" % slot)),
            "simc_binary_sha256":binary_sha, "native_revision":REV,
            "scenario_digest":sha(b"REVISION_DIAGNOSTIC_ONLY"),
            "raw_gear_override":rendered["raw_gear_override"], "static_flask_F_vector":fixed,
            "external_trinkets":witness["external_trinkets"],
            "native_static_target_including_known_trinkets":row["target"],
            "v091_expected_temporary_enchant":"disabled", "v091_oil_hands":[],
            "v091_declaration_O":zero, "v092_base_B":total, "v092_final_T":total})
    # Deliberately use only the existing batch builder and raw-result checker.
    # Production manifest/revision guard is NOT modified or monkeypatched.
    body, _, paths = parallel.make_batch(requests, folder, WORKERS)
    inp = folder / "input.simc"
    inp.write_bytes(body)
    info = {"phase":phase, "workers":WORKERS, "candidate_count":len(rows),
            "requested_iterations":len(rows)*it, "input_sha256":sha(body), "status":"LAUNCH_REQUESTED"}
    receipt["waves"].append(info)
    receipt["native_launch_requests"] += 1
    checkpoint("NATIVE_LAUNCH_REQUESTED")
    started = time.monotonic()
    with (folder/"stdout.txt").open("wb") as stdout, (folder/"stderr.txt").open("wb") as stderr:
        proc = subprocess.run([str(binary),str(inp)], cwd=binary.parent,
                              stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,timeout=240)
    info.update(returncode=proc.returncode, wall_seconds=time.monotonic()-started,
                stdout_sha256=file_sha(folder/"stdout.txt"), stderr_sha256=file_sha(folder/"stderr.txt"))
    save(folder/"exit.json", info)
    checkpoint("NATIVE_EXIT_OBSERVED")
    need(proc.returncode == 0, "NATIVE_EXIT_"+str(proc.returncode)+"_SEE_STDERR")
    projected, actual = parallel.checked_results(requests, folder, WORKERS)
    observations = []
    orig_actor = original["sim"]["players"][0]
    for row, result, request, path in zip(rows, actual, projected, paths):
        doc = json.loads(path.read_bytes())
        actor = doc["sim"]["players"][0]
        opts = doc["sim"]["options"]
        need(result["static_rating_verified"] == row["target"]
             and result["native_json_sha256"] == file_sha(path)
             and result["input_sha256"] == request["input_sha256"]
             and result["simc_seed"] not in seeds, "OBSERVATION_BINDING_OR_SEED_DRIFT")
        seeds.add(result["simc_seed"])
        need(all(actor[k] == orig_actor[k] for k in ("name","race","specialization","talents",
             "flask","food","potion","augmentation","temporary_enchant"))
             and {k:v.get("encoded_item") for k,v in actor["gear"].items()}
                 == {k:v.get("encoded_item") for k,v in orig_actor["gear"].items()}, "ACTOR_GEAR_DRIFT")
        need(all(opts[k] == original["sim"]["options"][k] for k in ("max_time","vary_combat_length",
             "target_error","fixed_time","optimal_raid","desired_targets","fight_style",
             "deterministic","confidence","dbc","rng"))
             and doc["sim"]["overrides"] == original["sim"]["overrides"], "COMBAT_SCOPE_DRIFT")
        observations.append({"target":row["target"],"requested":it,
            "reported":result["reported_iterations"],"samples":result["dps_samples"],
            "threads":result["actual_threads"],"seed":result["simc_seed"],
            "dps_mean":result["dps_mean"],"dps_sem":result["dps_sem"],
            "raw_sha256":result["native_json_sha256"]})
    info.update(status="PASS_EXISTING_RESULT_CONTRACT",observations=observations,
                reported_iterations=sum(x["reported"] for x in observations),
                samples=sum(x["samples"] for x in observations))
    save(folder/"wave_receipt.json", info)
    checkpoint("WAVE_PASS")


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","lab177","out","binary-out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    receipt={"schema":"perf35_exact_revision_parallel_diagnostic_v1","revision":REV,"game_build":BUILD,
             "workers":WORKERS,"status":"STARTED","compile_attempts":0,"native_launch_requests":0,
             "display_build_probes":0,"product_admission":False,"private_inputs":False,
             "candidate_ceiling":32,"requested_iteration_ceiling":3904,"waves":[]}
    def checkpoint(status):
        receipt["status"]=status
        save(out/"receipt.json",receipt)
        print("PERF35_REVISION_DIAGNOSTIC",status,flush=True)
    checkpoint("STARTED")
    try:
        source=public_inputs(a.prior.resolve(),a.lab177.resolve())
        receipt["public_source"]={"prior_archive_sha256":PRIOR_ARCHIVE,
             "prior_input_sha256":sha(source[0].encode()),"lab177_receipt_sha256":file_sha(a.lab177/"receipt.json")}
        receipt["local_capacity"]=parallel.available_cpu_count()
        need(receipt["local_capacity"]>=WORKERS,"INSUFFICIENT_WINDOWS_CPU")
        tools=builder.discover_tools()
        need(tools is not None,"EXISTING_WINDOWS_BUILD_TOOLS_UNAVAILABLE")
        log=out/"build.log";log.write_bytes(b"")
        with tempfile.TemporaryDirectory(prefix="perf35-revision-qa-") as td:
            scratch=pathlib.Path(td)
            checkpoint("FETCH_EXACT_SOURCE")
            env=builder.fetch_source(tools,scratch/"source",REV,BUILD,log)
            receipt["compile_attempts"]=1
            exe,build_parallel=builder.compile_cli(tools,scratch/"source",scratch/"build",env,log,checkpoint)
            receipt["build_parallel"]=build_parallel
            receipt["display_build_probes"]=1
            updater.probe_cli(exe,expected_build=BUILD)
            binary_sha=file_sha(exe)
            receipt["binary_sha256"]=binary_sha
            receipt["binary_origin"]="EXACT_OFFICIAL_SOURCE_REBUILT_WINDOWS_CLI"
            keep=a.binary_out.resolve();keep.mkdir(parents=True,exist_ok=False)
            binary=keep/"simc.exe"
            shutil.copy2(exe,binary)
            need(file_sha(binary)==binary_sha,"RETAINED_BINARY_DRIFT")
            save(keep/"identity.json",{"source_revision":REV,"game_build":BUILD,
                 "binary_sha256":binary_sha,"origin":receipt["binary_origin"]})
        checkpoint("EXACT_CLI_AVAILABLE")
        seeds=set()
        for phase,rows,it in source[-1]:
            run_wave(out,binary,binary_sha,source,phase,rows,it,receipt,seeds,checkpoint)
        need(len(seeds)==32 and receipt["native_launch_requests"]==2
             and sum(w["requested_iterations"] for w in receipt["waves"])==3904
             and sum(w["samples"] for w in receipt["waves"])==3872,"TOTAL_ACCOUNTING")
        checkpoint("PASS_TWO_FIXED_WAVES_NOT_PRODUCT_ADMISSION")
    except Exception as exc:
        receipt["problem"]=str(exc)
        checkpoint("FAIL_OR_BLOCKED")
        raise

if __name__=="__main__":
    main()
