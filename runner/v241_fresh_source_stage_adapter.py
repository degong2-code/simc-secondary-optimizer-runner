#!/usr/bin/env python3
"""v241: receipt-backed bridge for EXISTING fresh v191 -> v211 -> v213.

Only a stage adapter inside the original v216 Build coordinator. This does
not collect source bytes, authorize old J/F/E, install an environment or
run Native. Source fetch/identity is owned by the normal upstream collectors.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import v191_unified_season_data_update as v191
import v211_enchant_source_effect_classification as v211
import v213_source_to_catalog as v213
import v217_stage_execution_engine as stages
import v275_pinned_simc_compiler_inputs as pinned_source

MAX_V191_BYTES = 25_000_000
MAX_MANIFEST_BYTES = 1_000_000
# Process-local only: no new persistent cache or authority. The old
# COMPLETE output is verified on every reuse, even after a replay hit.
_REPLAYED_IDENTICAL = {}
_MAX_REPLAY_IDENTITIES = 128


def require(ok, code):
    if not ok:
        raise stages.StageExecutionBlocked(code)


def raw_file(path, limit):
    path = Path(path).expanduser()
    require(path.is_file() and not path.is_symlink()
            and 0 < path.stat().st_size <= limit,
            "FRESH_STAGE_INPUT_MISSING_OR_TOO_LARGE")
    return path.read_bytes()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(doc):
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=2, allow_nan=False) + "\n"


def _compile_or_reuse_identical(*,root,stage_id,inputs,output_name,
                                relative,compile_to,validate):
    """Reuse a fixed catalog after an update only by exact compiler replay.

    Installed v212 receipts and saved sessions reference the original v213
    artifact. Never replace any of the three fixed source files or bless a
    different result merely because the new code uses the same season.
    The regular v217 rules remain unchanged for all other stage owners.
    """
    version="1"
    outputs={output_name:relative}
    paths,receipt_path=stages._safe_paths(root,stage_id,outputs)
    target=root/relative
    current=stages._input_sha(stage_id,version,inputs)
    if receipt_path.is_file():
        prior=stages._read_receipt(receipt_path)
        old=prior.get("input_fingerprint")
        if old!=current:
            require(type(old) is str and len(old)==64 and
                    all(c in "0123456789abcdef" for c in old),
                    "FRESH_STAGE_ORIGINAL_FINGERPRINT_INVALID")
            stages._check_identity(prior,stage_id,version,old,paths)
            if prior.get("status")=="RUNNING":
                # No completed compiler output was sealed. Keep the old
                # receipt and any partial file, then run just this compiler
                # again under its current identity. Normal API holds the
                # season-source lock; no new native or raw source acquisition.
                require(prior.get("outputs") is None,
                        "FRESH_STAGE_INTERRUPTED_OUTPUT_SEAL_INVALID")
                archive_root=receipt_path.parent/"abandoned-compiler"
                archive=archive_root/prior["receipt_sha256"]
                require(not archive_root.is_symlink() and not archive.is_symlink(),
                        "FRESH_STAGE_INTERRUPTED_ARCHIVE_PATH_INVALID")
                archive.mkdir(parents=True,exist_ok=True)
                saved_intent=archive/"intent.json"
                saved_output=archive/"partial-output"
                require(not saved_intent.is_symlink() and not saved_output.is_symlink(),
                        "FRESH_STAGE_INTERRUPTED_ARCHIVE_PATH_INVALID")
                original=receipt_path.read_bytes()
                if saved_intent.exists():
                    require(saved_intent.is_file() and saved_intent.read_bytes()==original,
                            "FRESH_STAGE_INTERRUPTED_ARCHIVE_COLLISION")
                else:
                    stages._atomic_write(saved_intent,original)
                if target.exists():
                    require(target.is_file() and not target.is_symlink() and not saved_output.exists(),
                            "FRESH_STAGE_INTERRUPTED_OUTPUT_PATH_INVALID")
                    target.rename(saved_output)
                receipt_path.unlink()
                return stages.execute_stage(
                    root=root,stage_id=stage_id,stage_version=version,
                    inputs=inputs,outputs=outputs,execute=lambda:compile_to(target),
                    validate=validate)
            require(prior.get("status")=="COMPLETE",
                    "FRESH_STAGE_ORIGINAL_INCOMPLETE")
            total=stages._verify_outputs(prior,paths)
            key=(str(root.resolve()),stage_id,prior["receipt_sha256"],current)
            if key not in _REPLAYED_IDENTICAL:
                # No changes to the permanent workspace, even on failure.
                # Use the SAME compiler and writer as first acquisition,
                # including platform text encoding/newline behavior.
                with tempfile.TemporaryDirectory(prefix="simc-catalog-replay-") as temp:
                    candidate=Path(temp)/target.name
                    compile_to(candidate)
                    require(validate({output_name:candidate}) is True,
                            "FRESH_STAGE_REPLAY_VALIDATION_FAILED")
                    raw=raw_file(candidate,MAX_V191_BYTES)
                    original=prior["outputs"][output_name]
                    require(len(raw)==original["size"] and
                            sha(raw)==original["sha256"],
                            "FRESH_STAGE_REPLAY_OUTPUT_CHANGED_EXACT_CORRECTION_REQUIRED:"+stage_id)
                if len(_REPLAYED_IDENTICAL)>=_MAX_REPLAY_IDENTITIES:
                    _REPLAYED_IDENTICAL.pop(next(iter(_REPLAYED_IDENTICAL)))
                _REPLAYED_IDENTICAL[key]=True
            return {**stages._summary(prior,"REUSED_VERIFIED",False,False,0,total),
                    "result":None}
    return stages.execute_stage(
        root=root,stage_id=stage_id,stage_version=version,
        inputs=inputs,outputs=outputs,execute=lambda:compile_to(target),
        validate=validate)


def source_inputs(v191_path, simc_source_dir, simc_manifest_path,
                  *, expected_game_build, expected_simc_revision):
    """Pin all input bytes BEFORE any stage receipt/output is written."""
    season_raw = raw_file(v191_path, MAX_V191_BYTES)
    manifest_raw = raw_file(simc_manifest_path, MAX_MANIFEST_BYTES)
    season = json.loads(season_raw)
    manifest = json.loads(manifest_raw)
    require(type(season) is dict and type(manifest) is dict,
            "FRESH_STAGE_INPUT_OBJECT_REQUIRED")
    require(season.get("game_build") == expected_game_build
            and season.get("simc_revision") == expected_simc_revision
            and manifest.get("game_build") == expected_game_build
            and manifest.get("simc_revision") == expected_simc_revision,
            "FRESH_STAGE_INDEPENDENT_BUILD_MISMATCH")
    inp = season.get("sha256_by_input")
    consumables = season.get("consumables", {})
    require(season.get("source_budget_state")
            == "NEW_SEASON_J_F_EVIDENCE_PENDING"
            and type(inp) is dict and inp.get("budget", "MISSING") is None
            and consumables.get("flask", {}).get("reference", "MISSING") is None
            and consumables.get("general_gems", {}).get(
                "reference", "MISSING") is None,
            "FRESH_STAGE_HISTORIC_BUDGET_FORBIDDEN")
    require(manifest.get("schema") == v211.FRESH_SOURCE_SCHEMA
            and type(manifest.get("files")) is dict
            and set(manifest["files"]) == set(v211.FRESH_REQUIRED),
            "FRESH_STAGE_SIMC_MANIFEST_INVALID")
    folder = Path(simc_source_dir).expanduser()
    require(folder.is_dir() and not folder.is_symlink(),
            "FRESH_STAGE_SIMC_SOURCE_DIR_REQUIRED")
    file_shas = {}
    for name in v211.FRESH_REQUIRED:
        raw = raw_file(folder / name, v211.MAX_SOURCE)
        row = manifest["files"][name]
        require(type(row) is dict and row.get("sha256") == sha(raw)
                and row.get("size_bytes") == len(raw),
                "FRESH_STAGE_SOURCE_SHA_MISMATCH:" + name)
        file_shas[name] = sha(raw)
    return season, manifest, {
        "v191_sha256": sha(season_raw),
        "manifest_sha256": sha(manifest_raw),
        "source_sha256": file_shas,
        "expected_build": expected_game_build,
        "expected_revision": expected_simc_revision,
    }



def generation_paths(partial=False):
    suffix="_optional_pending" if partial else ""
    stage_suffix="-optional-pending" if partial else ""
    return {
        "v191":("fresh-v191"+stage_suffix,"fresh_source/v191_candidate"+suffix+".json"),
        "v211":("fresh-v211"+stage_suffix,"fresh_source/v211_classification"+suffix+".json"),
        "v213":("fresh-v213"+stage_suffix,"fresh_source/v213_candidate_catalog"+suffix+".json")}


def compile_fresh_v191_stage(*, stage_root, fresh_v191_inputs,
                            expected_game_build, expected_simc_revision,
                            optional_permanent_pending=False):
    """Run the ORIGINAL v191 compiler from explicit new-source files.

    No legacy --budget/default-source fallback: --fresh-budget-pending is
    mandatory. This stage never downloads anything or reads installed season
    references; normal upstream collectors must supply these inputs.
    """
    require(type(fresh_v191_inputs) is dict
            and set(fresh_v191_inputs) == {
                "gear", "tier", "v189", "v190",
                "simc_generated_folder", "event"},
            "FRESH_V191_INPUT_CONTRACT_INVALID")
    event = fresh_v191_inputs["event"]
    require(event in ("season_change", "expansion_change", "mid_patch"),
            "FRESH_V191_EVENT_INVALID")
    root = Path(stage_root).expanduser()
    require(root.is_dir() and not root.is_symlink(),
            "FRESH_STAGE_WORKSPACE_REQUIRED")
    pinned = {}
    for key in ("gear", "tier", "v189", "v190"):
        pinned[key] = sha(raw_file(fresh_v191_inputs[key], v191.MAX_FILE))
    generated = Path(fresh_v191_inputs["simc_generated_folder"]).expanduser()
    require(generated.is_dir() and not generated.is_symlink(),
            "FRESH_V191_GENERATED_SOURCE_DIR_REQUIRED")
    for key, filename in v191.GENERATED.items():
        if optional_permanent_pending and key=="permanent_enchant":
            continue
        pinned["generated_" + key] = sha(
            raw_file(generated / filename, v191.MAX_FILE))
    code = stages.module_dependency_fingerprint(
        [Path(__file__), Path(v191.__file__)])
    stage_id,output=generation_paths(optional_permanent_pending)["v191"]
    target = root / output

    def compile_to(destination):
        arguments = []
        for key in ("gear", "tier", "v189", "v190"):
            arguments.extend(["--" + key, str(fresh_v191_inputs[key])])
        arguments.extend([
            "--simc-generated-folder", str(generated),
            "--fresh-budget-pending", "--event", event,
            "--out", str(destination)])
        if optional_permanent_pending:arguments.append("--optional-permanent-pending")
        require(v191.main(arguments) == 0, "FRESH_V191_COMPILER_BLOCKED")

    def validate(paths):
        doc = json.loads(paths["candidate"].read_text(encoding="utf8"))
        budget = doc.get("sha256_by_input", {})
        cons = doc.get("consumables", {})
        return (
            doc.get("schema") == v191.SCHEMA
            and doc.get("game_build") == expected_game_build
            and doc.get("simc_revision") == expected_simc_revision
            and doc.get("source_budget_state") ==
                "NEW_SEASON_J_F_EVIDENCE_PENDING"
            and type(budget) is dict
            and budget.get("budget", "MISSING") is None
            and all(budget.get(k) == pinned[k]
                    for k in ("gear", "tier", "v189", "v190"))
            and cons.get("flask", {}).get("reference", "MISSING") is None
            and cons.get("general_gems", {}).get(
                "reference", "MISSING") is None
            and doc.get("environment_ready") is False)
    result = _compile_or_reuse_identical(
        root=root, stage_id=stage_id,
        inputs={**pinned, "event": event,
                "expected_build": expected_game_build,
                "expected_revision": expected_simc_revision,
                "code_sha256": code["sha256"]},
        output_name="candidate", relative=output,
        compile_to=compile_to, validate=validate)
    return str(target.resolve()), {
        k: v for k, v in result.items() if k != "result"}


def compile_fresh_candidate(*, stage_root, simc_source_dir,
                            simc_manifest_path, expected_game_build,
                            expected_simc_revision, v191_path=None,
                            fresh_v191_inputs=None,partial_shared_dbc_receipt=None):
    """Reuse v217 stages; never read installed-season data or caches.

    root must be an existing, dedicated build-source workspace outside the
    product session/cache root. On changed input identity, exact compiler
    replay must reproduce existing bytes or the fixed catalog stays pending.
    A new season uses a distinct stage root, never overwriting receipts.
    """
    root = Path(stage_root).expanduser()
    require(root.is_dir() and not root.is_symlink(),
            "FRESH_STAGE_WORKSPACE_REQUIRED")
    require((v191_path is None) != (fresh_v191_inputs is None),
            "FRESH_V191_EXACTLY_ONE_INPUT_MODE_REQUIRED")
    partial=partial_shared_dbc_receipt is not None
    shared_record=None
    if partial:
        require(fresh_v191_inputs is not None and simc_source_dir is None and
                simc_manifest_path is None,
                "FRESH_PARTIAL_COMPILER_EXPLICIT_SCOPE_REQUIRED")
        # Authenticate the original mandatory shared DBC before writing
        # any compiler artifact; no synthetic six-file manifest.
        _,shared_record,_=pinned_source.load_shared_dbc(root=root,
            build=expected_game_build,revision=expected_simc_revision,
            expected_receipt=partial_shared_dbc_receipt)
        # v229 still owns the two generated mandatory files.
        import v229_simc_only_source_seed as seed
        generated=Path(fresh_v191_inputs["simc_generated_folder"]).resolve()
        require(generated==root.resolve()/"source/v229_pinned_generated",
                "FRESH_PARTIAL_V229_GENERATED_PATH_DRIFT")
        source_id="fresh-v229-pinned-simc-generated"
        subset={name:"source/v229_pinned_generated/"+name for name in
                (seed.RECEIPT,"temporary_enchant.inc","gem_data.inc")}
        source_paths,receipt_path=stages._safe_paths(root,source_id,subset)
        seal=stages._read_receipt(receipt_path)
        require(seal.get("status")=="COMPLETE" and seal.get("stage_id")==source_id
                and seal.get("stage_version")=="source-three-small-files-no-native-v1"
                and all(seal.get("output_paths",{}).get(k)==v for k,v in subset.items()),
                "FRESH_PARTIAL_V229_STAGE_IDENTITY_DRIFT")
        actual,_=stages._snapshot(source_paths)
        require(all(seal["outputs"].get(k)==v for k,v in actual.items()),
                "FRESH_PARTIAL_V229_STAGE_SHA_DRIFT")
        seed_doc=json.loads(raw_file(generated/seed.RECEIPT,MAX_MANIFEST_BYTES))
        require(seed_doc.get("schema")==seed.SCHEMA and
                seed_doc.get("simc_generated_build")==expected_game_build and
                seed_doc.get("simc_revision")==expected_simc_revision and
                seed_doc.get("provenance_tree_blob_authenticated") is True and
                seed_doc.get("receipt_sha256")==seed.digest(seed.canonical({
                    k:v for k,v in seed_doc.items() if k!="receipt_sha256"}).encode("utf8")),
                "FRESH_PARTIAL_V229_RECEIPT_DRIFT")
        for name in ("temporary_enchant.inc","gem_data.inc"):
            raw=raw_file(generated/name,v191.MAX_FILE)
            meta=seed_doc.get("source_files",{}).get(name,{})
            require(meta.get("sha256")==sha(raw) and
                    meta.get("git_blob_sha1")==seed.git_blob(raw) and
                    meta.get("source_build")==expected_game_build,
                    "FRESH_PARTIAL_V229_GENERATED_SHA_DRIFT:"+name)
    first_stage = None
    if fresh_v191_inputs is not None:
        v191_path, first_stage = compile_fresh_v191_stage(
            stage_root=root, fresh_v191_inputs=fresh_v191_inputs,
            expected_game_build=expected_game_build,
            expected_simc_revision=expected_simc_revision,
            optional_permanent_pending=partial)
    if partial:
        season_raw=raw_file(v191_path,MAX_V191_BYTES)
        season=json.loads(season_raw)
        manifest=json.loads(raw_file(root/pinned_source.SHARED_OUTPUTS["manifest"],MAX_MANIFEST_BYTES))
        identity={"v191_sha256":sha(season_raw),
            "manifest_sha256":v211.sha256(v211.canonical(manifest).encode("utf8")),
            "shared_dbc_receipt_sha256":partial_shared_dbc_receipt,
            "source_sha256":{"spell_item_enchantment.inc":shared_record["sha256"]},
            "expected_build":expected_game_build,"expected_revision":expected_simc_revision}
    else:
        season, manifest, identity = source_inputs(
            v191_path, simc_source_dir, simc_manifest_path,
            expected_game_build=expected_game_build,
            expected_simc_revision=expected_simc_revision)
    code_identity = stages.module_dependency_fingerprint(
        [Path(__file__), Path(v211.__file__), Path(v213.__file__)])
    base_inputs = {**identity, "code_sha256": code_identity["sha256"]}
    generation=generation_paths(partial)
    first_id,first_rel=generation["v211"]
    second_id,second_rel=generation["v213"]
    first = root / first_rel
    second = root / second_rel

    def compile_v211_to(destination):
        classified=(v211.compile_pending_optional_permanent(season,
                shared_record=shared_record,shared_receipt_sha256=partial_shared_dbc_receipt,
                shared_manifest_sha256=identity["manifest_sha256"])
            if partial else v211.compile_fresh_season(season,simc_source_dir,manifest))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(encode(classified), encoding="utf8")

    def validate_v211(paths):
        doc = json.loads(paths["classification"].read_text(encoding="utf8"))
        return (doc.get("source_manifest_sha256") ==
                v211.sha256(v211.canonical(manifest).encode("utf8"))
                and doc.get("season_game_build") == expected_game_build
                and doc.get("simc_commit") == expected_simc_revision
                and doc.get("counts", {}).get("user_selectable_existing_scope") == 0
                and doc.get("counts", {}).get("native_E_measured") == 0)

    one = _compile_or_reuse_identical(
        root=root, stage_id=first_id,
        inputs=base_inputs, output_name="classification", relative=first_rel,
        compile_to=compile_v211_to, validate=validate_v211)
    classified_raw = raw_file(first, MAX_V191_BYTES)
    classified = json.loads(classified_raw)

    def compile_v213_to(destination):
        joined = v213.compile_catalog(
            season, identity["v191_sha256"], classified, sha(classified_raw))
        v213.verify_catalog(joined)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(encode(joined), encoding="utf8")

    def validate_v213(paths):
        artifact = json.loads(paths["candidate"].read_text(encoding="utf8"))
        return v213.verify_catalog(artifact) is True

    two = _compile_or_reuse_identical(
        root=root, stage_id=second_id,
        inputs={**base_inputs, "v211_output_sha256": sha(classified_raw)},
        output_name="candidate", relative=second_rel,
        compile_to=compile_v213_to, validate=validate_v213)
    return {
        "source_catalog_path": str(second.resolve()),
        "v191_stage": first_stage,
        "v211_stage": {k: v for k, v in one.items() if k != "result"},
        "v213_stage": {k: v for k, v in two.items() if k != "result"},
        "status": "FRESH_SOURCE_CANDIDATE_UNAPPROVED_GJFO_PENDING",
        "network_calls_by_adapter": 0,
        "native_calls_by_adapter": 0,
        "environment_installed": False,
        "upstream_fetch_authenticated_by_adapter": False,
    }
