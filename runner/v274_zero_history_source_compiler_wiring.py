#!/usr/bin/env python3
"""P3-CC: wire real v216 collected files to ORIGINAL v241 compilers.

This is a tiny path/identity adapter, NOT a second Environment Build, source
collector, effect model, certification engine or fallback to old-season data.
Every optional input comes from the current v216 source-stage result; absent
sources remain PENDING. v241 performs the full source-byte checks when ready.
"""
from __future__ import annotations

import json
from pathlib import Path

import v191_unified_season_data_update as season_compiler
import v168_current_season_tier_discovery as tier_compiler
import v211_enchant_source_effect_classification as enchant_classifier
import v286_representative_oil_source_binding as representative_oil
import v241_fresh_source_stage_adapter as adapter
import v217_stage_execution_engine as stages
import v213_source_to_catalog as source_catalog

SCHEMA = "v274_v216_collected_to_v241_fresh_compile_inputs_v1"
STAGED = frozenset(("EXECUTED_AND_SEALED", "REUSED_VERIFIED",
                    "RECOVERED_VERIFIED"))
NEEDED = ("GEAR_V167", "TIER_V168", "V189", "V190",
          "GENERATED_PERMANENT", "GENERATED_TEMPORARY", "GENERATED_GEM",
          "SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST", "PINNED_SIMC_REVISION")

# ORIGINAL v191/v211/v213 catalog compiler dependencies: NOT nine separate
# item-season/quality proofs or the selected G/J/F/O numeric source owners.
COMPILER_INPUT_OWNER = {
    "GEAR_V167":("v216/v167","REPRESENTATIVE_GEAR_CATALOG_SOURCE"),
    "TIER_V168":("v216/v251/v276","ALL_FIVE_TIER_SLOTS_CATALOG_SOURCE"),
    "V189":("v216/v189","SIMC_CONSUMABLE_HANDLER_SOURCE"),
    "V190":("v216/v190/v281/v285","CONSUMABLE_PHYSICAL_ITEM_SOURCE"),
    "GENERATED_PERMANENT":("v275","OPTIONAL_PERMANENT_ENCHANT_CATALOG"),
    "GENERATED_TEMPORARY":("v229/v275","TEMPORARY_ENCHANT_CATALOG"),
    "GENERATED_GEM":("v229/v275","GEM_ENCHANT_CATALOG"),
    "SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST":
        ("v275","ENCHANT_EFFECT_CLASSIFIER_SOURCE"),
    "PINNED_SIMC_REVISION":("v229","PINNED_SOURCE_VERSION_IDENTITY"),
}


def compiler_input_impact(missing):
    """Report exactly which ORIGINAL compiler file/producer is missing.

    A missing optional enchant catalog file still blocks the all-in-one v213
    compiler today, but does not prove a selected G/J/F/O rating is unknown.
    Do not infer a new certification Gate, source approval, or partial READY.
    """
    if type(missing) is not list or len(set(missing))!=len(missing) or any(
            x not in COMPILER_INPUT_OWNER for x in missing):
        raise ValueError("V274_COMPILER_MISSING_INPUT_KEYS_INVALID")
    return {
        "schema":"v274_original_compiler_input_impact_v1",
        "catalog_input_missing":[
            {"input":name,"existing_producer":COMPILER_INPUT_OWNER[name][0],
             "catalog_role":COMPILER_INPUT_OWNER[name][1]}
            for name in missing],
        "full_catalog_compilation_pending":bool(missing),
        "base_GJFO_numeric_evidence_verified_here":False,
        "individual_optional_item_quality_approval_verified_here":False,
        "unused_season_item_membership_not_required":True,
        "new_collector_or_native_requested_here":False,
    }


def _safe_file(value, stage_root):
    if not isinstance(value, (str, Path)):
        return None
    path = Path(value).expanduser()
    if not path.is_file() or path.is_symlink():
        return None
    if not path.resolve().is_relative_to(stage_root):
        return None
    return path.resolve()


def _exact_schema(path, schema):
    if path is None or path.stat().st_size > season_compiler.MAX_FILE:
        return False
    try:
        with path.open(encoding="utf8") as stream:
            doc = json.load(stream)
    except (OSError, ValueError, UnicodeError):
        return False
    return isinstance(doc, dict) and doc.get("schema") == schema


def _from_sealed_candidate(row, stage_root, schema):
    if not isinstance(row, dict) or not isinstance(row.get("source_stage"), dict):
        return None
    stage = row["source_stage"]
    if stage.get("status") not in STAGED:
        return None
    file = _safe_file(row.get("candidate_path"), stage_root)
    return file if _exact_schema(file, schema) else None


def _stage_output(row, stage_root, output_key, schema):
    if not isinstance(row, dict):
        return None
    stage = row.get("source_stage")
    if not isinstance(stage, dict) or stage.get("status") not in STAGED:
        return None
    rel = stage.get("output_paths", {}).get(output_key)
    if not isinstance(rel, str):
        return None
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts:
        return None
    file = _safe_file(stage_root / path, stage_root)
    return file if _exact_schema(file, schema) else None


def discover(collected):
    """Find compiler inputs with NO user file paths or historical seed files.

    v229 currently collects two of v191's generated files; permanent and
    v211's six-file manifest still require their original source producers.
    The v260 structural tier output is NOT silently rebranded as v168.
    """
    if not isinstance(collected, dict) or collected.get("schema") != (
        "v216_fresh_source_stage_v1"):
        return {"schema": SCHEMA, "status": "COLLECTED_SOURCE_REQUIRED",
                "missing": list(NEEDED), "inputs": None, "network_calls": 0,
                "compiler_input_impact":compiler_input_impact(list(NEEDED))}
    snapshot = collected.get("snapshot_receipt_path")
    if not isinstance(snapshot, str):
        return {"schema": SCHEMA, "status": "COLLECTED_SOURCE_ROOT_PENDING",
                "missing": list(NEEDED), "inputs": None, "network_calls": 0,
                "compiler_input_impact":compiler_input_impact(list(NEEDED))}
    receipt = Path(snapshot).expanduser()
    if (receipt.name != "receipt.json" or receipt.parent.name != "wago" or
            not receipt.is_file() or receipt.is_symlink() or
            receipt.parent.is_symlink()):
        return {"schema": SCHEMA, "status": "COLLECTED_SOURCE_ROOT_PENDING",
                "missing": list(NEEDED), "inputs": None, "network_calls": 0,
                "compiler_input_impact":compiler_input_impact(list(NEEDED))}
    root = receipt.parent.parent.resolve()
    if not root.is_dir() or root.is_symlink():
        return {"schema": SCHEMA, "status": "COLLECTED_SOURCE_ROOT_PENDING",
                "missing": list(NEEDED), "inputs": None, "network_calls": 0,
                "compiler_input_impact":compiler_input_impact(list(NEEDED))}

    gear = _from_sealed_candidate(collected.get("fresh_ordinary_gear"),
                                  root, "v167_product_season_gear_db_v1")
    # New zero-history production source is a SAME-BUILD DB2 physical
    # read of v251's sealed 13x5 SimC exact pair, NOT a schema relabel.
    # Keep the original v168 direct-source mode for validated old callers.
    tier = _from_sealed_candidate(
        collected.get("fresh_compiler_tier_source"),root,tier_compiler.SCHEMA)
    if tier is None:
        tier = _from_sealed_candidate(
            collected.get("fresh_tier"),root,tier_compiler.SCHEMA)
    consumable = collected.get("fresh_food_potion_item_sources")
    v189 = _stage_output(consumable, root, "v189",
             "v189_pinned_simc_effect_registration_candidates_v1")
    v190 = _from_sealed_candidate(consumable, root,
             "v190_same_build_consumable_item_candidates_v1")
    # One original compiler: prefer the sealed exact ItemEffect successor.
    joined=_from_sealed_candidate(
        collected.get("fresh_consumable_item_spell_source"),root,
        "v190_same_build_consumable_item_candidates_v1")
    if joined is not None:
        v190=joined
    # The original v191 compiler consumes the sealed successor when present.
    simc_bound=_from_sealed_candidate(
        collected.get("fresh_consumable_simc_effect_relation"),root,
        "v190_same_build_consumable_item_candidates_v1")
    if simc_bound is not None:
        v190=simc_bound
    # Same selected physical source with actual SpellEquippedItems masks,
    # when its separate immutable successor has been sealed.
    weapon_bound=_from_sealed_candidate(
        collected.get("fresh_consumable_weapon_source"),root,
        "v190_same_build_consumable_item_candidates_v1")
    if weapon_bound is not None:
        v190=weapon_bound

    simc = collected.get("fresh_pinned_first_party_simc_source")
    source_dir = simc.get("source_dir") if isinstance(simc, dict) else None
    generated = Path(source_dir).expanduser() if isinstance(source_dir, str) else None
    if generated is not None:
        if (not generated.is_dir() or generated.is_symlink() or
                not generated.resolve().is_relative_to(root)):
            generated = None
    generated_files = {
        key: (_safe_file(generated / filename, root)
              if generated is not None else None)
        for key, filename in season_compiler.GENERATED.items()
    }
    # Read the ORIGINAL v229 receipt (small metadata only) for its exact
    # 40-char pinned revision; don't use a 7-char UI hint or historical build.
    revision = None
    if (generated is not None and isinstance(simc, dict) and
            isinstance(simc.get("source_stage"), dict) and
            simc["source_stage"].get("status") in STAGED):
        receipt_file = _safe_file(generated / "simc_seed_receipt.json", root)
        if receipt_file is not None and receipt_file.stat().st_size <= 200000:
            try:
                doc = json.loads(receipt_file.read_text(encoding="utf8"))
            except (OSError, ValueError, UnicodeError):
                doc = {}
            candidate = doc.get("simc_revision")
            if (doc.get("schema") ==
                    "v229_simc_only_first_party_source_seed_v1" and
                    doc.get("simc_generated_build") ==
                    collected.get("expected_game_build") and
                    doc.get("receipt_sha256") ==
                    simc.get("simc_receipt_sha256") and
                    isinstance(candidate, str) and len(candidate) == 40 and
                    all(ch in "0123456789abcdef" for ch in candidate)):
                revision = candidate
    v211 = collected.get("fresh_pinned_v211_source")
    v211_dir = (v211.get("source_dir") if isinstance(v211, dict)
                else None)
    v211_manifest = (v211.get("manifest_path") if isinstance(v211, dict)
                     else None)
    v211_manifest = _safe_file(v211_manifest, root)
    if (not isinstance(v211_dir, str) or not Path(v211_dir).is_dir() or
            Path(v211_dir).is_symlink() or
            not Path(v211_dir).resolve().is_relative_to(root)):
        v211_dir = None
    if (v211_dir is None or v211_manifest is None or
            not isinstance(v211, dict) or
            not isinstance(v211.get("source_stage"), dict) or
            v211["source_stage"].get("status") not in STAGED or
            any(_safe_file(Path(v211_dir) / name, root) is None
                for name in enchant_classifier.FRESH_REQUIRED)):
        v211_dir = None
    # v275's one sealed folder carries all three generated sources plus the
    # original six v211 classification inputs. v229 remains the independent
    # revision authority, while its original bytes/receipt remain unchanged.
    # Retain the prior independent-folder mode for the existing v241 test
    # fixtures and callers with explicitly complete original inputs.
    if v211_dir is not None and all(
            _safe_file(Path(v211_dir) / name, root) is not None
            for name in season_compiler.GENERATED.values()):
        generated = Path(v211_dir)
        generated_files = {
            key:_safe_file(generated / filename, root)
            for key,filename in season_compiler.GENERATED.items()
        }

    files = {"GEAR_V167": gear, "TIER_V168": tier,
             "V189": v189, "V190": v190,
             "GENERATED_PERMANENT": generated_files["permanent_enchant"],
             "GENERATED_TEMPORARY": generated_files["temporary_enchant"],
             "GENERATED_GEM": generated_files["gem_property"],
             "SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST": v211_manifest
                 if v211_dir is not None else None,
             "PINNED_SIMC_REVISION": revision}
    missing = [key for key in NEEDED if files[key] is None]
    shared=(v211 or {}).get("shared_dbc") if isinstance(v211,dict) else None
    partial=(set(missing)=={"GENERATED_PERMANENT","SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST"}
             and isinstance(shared,dict) and shared.get("status")=="PINNED_SHARED_DBC_SEALED"
             and shared.get("game_build")==collected["expected_game_build"]
             and shared.get("simc_revision")==revision
             and (shared.get("source_stage") or {}).get("status") in STAGED
             and isinstance(shared["source_stage"].get("receipt_sha256"),str))
    if missing and not partial:
        return {
            "schema": SCHEMA, "status": "COLLECTED_COMPILER_INPUTS_PENDING",
            "missing": missing,
            "compiler_input_impact":compiler_input_impact(missing),
            "available": [key for key in NEEDED if key not in missing],
            "inputs": None, "network_calls": 0,
            "environment_ready": False,
        }
    return {
        "schema": SCHEMA, "status": ("COLLECTED_BASE_COMPILER_INPUTS_COMPLETE_OPTIONAL_PENDING"
                                      if partial else "COLLECTED_COMPILER_INPUTS_COMPLETE"),
        "missing": missing, "available": [key for key in NEEDED if key not in missing],
        "compiler_input_impact":compiler_input_impact(missing),
        "inputs": {
            "stage_root": root,
            "fresh_v191_inputs": {
                "gear": gear, "tier": tier, "v189": v189, "v190": v190,
                "simc_generated_folder": generated,
                "event": collected.get("simc_source_collection_context", {})
                          .get("requested_game_event", "season_change")},
            "simc_source_dir": None if partial else Path(v211_dir).resolve(),
            "simc_manifest_path": None if partial else v211_manifest,
            **({"partial_shared_dbc_receipt":shared["source_stage"]["receipt_sha256"]}
               if partial else {}),
            "expected_game_build": collected["expected_game_build"],
            "expected_simc_revision": revision,
        },
        "network_calls": 0, "environment_ready": False,
    }


def reuse_installed_compiler_outputs(*, verified_catalog_artifact_sha256,
                                     stage_root, simc_source_dir,
                                     simc_manifest_path, expected_game_build,
                                     expected_simc_revision, fresh_v191_inputs,
                                     partial_shared_dbc_receipt=None):
    """Read the already installed full compiler generation for selected prep.

    The artifact SHA is supplied ONLY by the caller's authenticated v212/v217
    install lookup, not by a user or this function's own hash. All current
    compiler source bytes must match original embedded provenance. Preserve
    original COMPLETE receipts and source-only output flags; no compilation,
    writes, new cache, or selected F/J/O admission. Partial generations and
    changed/missing inputs use the existing compiler path.
    """
    if partial_shared_dbc_receipt is not None:
        return None
    try:
        root=Path(stage_root).resolve()
        generation=adapter.generation_paths(False)
        catalog_path=root/generation["v213"][1]
        raw=adapter.raw_file(catalog_path,adapter.MAX_V191_BYTES)
        if adapter.sha(raw)!=verified_catalog_artifact_sha256:
            return None
        catalog=json.loads(raw)
        source_catalog.verify_catalog(catalog)
        if (catalog["game_build"]!=expected_game_build or
                catalog["simc_revision"]!=expected_simc_revision or
                "optional_permanent_enchants_status" in catalog):
            return None
        provenance=catalog["source_provenance"]
        original=provenance["v191"]
        season,manifest,identity=adapter.source_inputs(
            root/generation["v191"][1],simc_source_dir,simc_manifest_path,
            expected_game_build=expected_game_build,
            expected_simc_revision=expected_simc_revision)
        if (identity["v191_sha256"]!=original["sha256"] or
                season.get("update_event")!=fresh_v191_inputs["event"] or
                original["sha256_by_input"]!=season["sha256_by_input"] or
                original["simc_generated_sources"]!=season["simc_generated_sources"] or
                catalog["enchant_classification"]["source_manifest_sha256"]!=
                    enchant_classifier.sha256(
                        enchant_classifier.canonical(manifest).encode("utf8"))):
            return None
        for key in ("gear","tier","v189","v190"):
            if adapter.sha(adapter.raw_file(
                    fresh_v191_inputs[key],season_compiler.MAX_FILE))!=original[
                        "sha256_by_input"][key]:
                return None
        generated=Path(fresh_v191_inputs["simc_generated_folder"])
        for key,name in season_compiler.GENERATED.items():
            if adapter.sha(adapter.raw_file(
                    generated/name,season_compiler.MAX_FILE))!=original[
                        "simc_generated_sources"][key]["sha256"]:
                return None
        expected={"v191":original["sha256"],
                  "v211":provenance["v211"]["sha256"],
                  "v213":verified_catalog_artifact_sha256}
        result={}
        for name in ("v191","v211","v213"):
            sid,relative=generation[name]
            output="classification" if name=="v211" else "candidate"
            paths,receipt_path=stages._safe_paths(root,sid,{output:relative})
            receipt=stages._read_receipt(receipt_path)
            fingerprint=receipt.get("input_fingerprint")
            if (receipt.get("status")!="COMPLETE" or
                    not isinstance(fingerprint,str) or len(fingerprint)!=64 or
                    any(c not in "0123456789abcdef" for c in fingerprint)):
                return None
            stages._check_identity(receipt,sid,"1",fingerprint,paths)
            if receipt["outputs"][output]["sha256"]!=expected[name]:
                return None
            total=stages._verify_outputs(receipt,paths)
            result[name+"_stage"]=stages._summary(
                receipt,"REUSED_VERIFIED",False,False,0,total)
        return {**result,"source_catalog_path":str(catalog_path),
                "status":"FRESH_SOURCE_CANDIDATE_UNAPPROVED_GJFO_PENDING",
                "network_calls_by_adapter":0,"native_calls_by_adapter":0,
                "environment_installed":False,
                "upstream_fetch_authenticated_by_adapter":False,
                "installed_common_compiler_outputs_reused":True}
    except (OSError,ValueError,TypeError,KeyError):
        return None


def compile_collected(collected, *, compiler):
    """Run the EXISTING v241 once only when all original source types exist."""
    plan = discover(collected)
    # Reuse the exact selected v232 representative and sealed v167/v285
    # source files. This creates neither a second source compiler nor
    # an oil admission Gate: missing weapon data remains source PENDING.
    oil_sources = representative_oil.match_collected(collected)
    if plan["inputs"] is None:
        return {**{k: v for k, v in plan.items() if k != "inputs"},
                "representative_oil_source_options_unadmitted":oil_sources}
    compiled = compiler(**plan["inputs"])
    # Normal v241 Build supplies exact fresh_v191_inputs. Historical
    # source-only mock/legacy callers may omit these optional provenance
    # paths; never fabricate them or break their existing compiler result.
    originals=plan["inputs"].get("fresh_v191_inputs")
    links=({"catalog": compiled["source_catalog_path"],
            "gear": str(originals["gear"]),
            "tier": str(originals["tier"])}
           if isinstance(originals,dict) and
           {"gear","tier"} <= set(originals) else None)
    return {"schema": SCHEMA,
            "representative_oil_source_options_unadmitted":oil_sources,
            "status": "FRESH_V191_V211_V213_COMPILED_UNADMITTED",
            "missing": plan["missing"], "available": plan["available"],
            "compiler_input_impact":plan["compiler_input_impact"],
            "source_catalog_path": compiled["source_catalog_path"],
            **({"v191_original_gear_tier_source_paths": links}
               if links is not None else {}),
            "stage_root": str(plan["inputs"]["stage_root"]),
            "v191_stage": compiled["v191_stage"],
            "v211_stage": compiled["v211_stage"],
            "v213_stage": compiled["v213_stage"],
            **({"installed_common_compiler_outputs_reused":True}
               if compiled.get("installed_common_compiler_outputs_reused") is True else {}),
            "simc_revision": plan["inputs"]["expected_simc_revision"],
            "environment_ready": False,
            "environment_installed": False,
            "additional_network_calls": 0, "native_calls": 0}
