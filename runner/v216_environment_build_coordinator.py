#!/usr/bin/env python3
"""v216 request-driven incremental Environment Build coordinator.

Consumes the installed, immutable v213 source-to-catalog artifact and reuses
v191/v211 provenance embedded in it. It does not recollect season data, fetch
network resources, call SimC Native, mutate optimizer/DPS caches, or replace
historical sessions. Existing v098 and v212 components remain authoritative.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import re
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import v212_environment_manifest as environment_manifest
import v222_season_budget_contract as season_budget_contract
import v262_standardized_ilevel_budget_rows as standardized_budget_rows
import v269_simc_chmv_effect_snapshot as simc_snapshot_delta
import v221_gem_item_db2_relation as gem_item_join
import v268_gem_enchant_existing_source_stage as gem_enchant_stage
import v271_user_socket_gem_layout as physical_gems
import v274_zero_history_source_compiler_wiring as source_wiring
import v275_pinned_simc_compiler_inputs as pinned_compiler_source
import v295_season_runeforge_source as dk_rune_source
import v296_pinned_oil_static_rating_source as oil_raw_source
import v211_enchant_source_effect_classification as enchant_classifier
import v297_sealed_simc_oil_gear_delta as oil_precombat_gear
import v632_permanent_enchant_native_E as permanent_enchant_native_E
import v276_sealed_tier_compiler_source as compiler_tier_source
import v277_zero_history_native_G_stage as zero_history_G_native
import v278_sealed_simc_consumable_native_pair as native_effect_pair
import v280_consumable_item_use_spell_source as item_spell_bridge
import v281_consumable_simc_relation as consumable_simc_relation
import v583_permanent_enchant_physical_source as permanent_enchant_source
import v848_embellishment_recipe_source as embellishment_source
import v285_consumable_weapon_source as consumable_weapon_source
import v223_installed_season_budget_source as season_source_proof
import v213_source_to_catalog as source_to_catalog
import v161_wago_db2_snapshot as wago_snapshot
import v242_authenticated_season_source_stage as discovery_stage
import v163_zero_seed_db2_join as season_join
import v165_current_season_gear_pool as source_gear_pool
import v162_localbots_delve_provider as delve_provider
import v166_compact_product_gear_db as compact_gear_db
import v167_product_season_gear_adapter as product_gear_db
import v405_a7_selected_source_contract as a7_source_contract
import v245_db2_first_tier_discovery as tier_db
import v250_raid_tier_bonus_corroboration as raid_bonus
import v706_selectable_bonus_effect_candidates as bonus_effect_review
import v737_trinket_loot_spec_source as loot_spec_source
import v251_db2_raid_tier_simc_bridge as tier_simc_bridge
import v261_tier_source_evidence_reuse as tier_evidence_reuse
import v229_simc_only_source_seed as simc_source
import v230_simc_item_metadata as simc_item_metadata
import v189_simc_consumable_embellishment_discovery as simc_effect_candidates
import v190_consumable_item_snapshot_join as consumable_item_candidates
import v484_exact_optional_consumable_source_join as optional_source_join
import v232_simc_only_ordinary_representative as simc_representative
import v233_source_only_G_probe_profile as g_probe_profile
import v217_stage_execution_engine as stage_engine
import v196_current_season_user_catalog as user_catalog
import v220_catalog_auto_admission as auto_admission
import v241_fresh_source_stage_adapter as fresh_stage

SCHEMA = "v216_incremental_environment_build_receipt_v1"
SESSION_KEY = re.compile(r"[a-f0-9]{20}\Z")
MAX_RECEIPT_BYTES = 1_000_000
MAX_PRIOR_SESSIONS = 128

class EnvironmentBuildBlocked(environment_manifest.EnvironmentBlocked):
    pass


class SourceCompilerBlocked(EnvironmentBuildBlocked):
    """Keep bounded diagnostic fields; never export exception paths or text."""
    PHASES=frozenset(("SOURCE_COMPILER","DEFAULT_CONSUMABLES","SOCKET_SOURCE",
                      "GEM_SOURCE","SOURCE_PREFLIGHT","PREFLIGHT_RESULT"))
    def __init__(self,phase,exc):
        self.phase=phase if phase in self.PHASES else "SOURCE_COMPILER"
        self.error_kind=type(exc).__name__
        self.cause_codes=[]
        # Only machine-code tokens with known producer namespaces. Never
        # return generic KeyError text, a file path, or raw native output.
        visited=set()
        while exc is not None and id(exc) not in visited and len(visited)<8:
            visited.add(id(exc))
            for part in str(exc).split(":",3)[:3]:
                if (re.fullmatch(r"(?:V[0-9]+_|STAGE_|FRESH_|GEM_|SIMC_|SOURCE_)[A-Z0-9_]{2,105}",part)
                        and part not in self.cause_codes):
                    self.cause_codes.append(part)
            exc=exc.__cause__
        super().__init__("V216_ZERO_HISTORY_SOURCE_COMPILER_INVALID"+
                         (":"+self.cause_codes[0] if self.cause_codes else ""))


def need(condition, code):
    if not condition:
        raise EnvironmentBuildBlocked(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _raw_four_stat_j_can_finish(observed):
    """A complete raw four-family projection is not a scaled comparison."""
    return (observed.get("four_stat_ordinary_source_complete_unadmitted")
            is True and not observed.get(
                "ordinary_two_CHMV_scaled_shape_candidate_ids_source_only"))


def _existing_v268_four_stat_source_diagnostic(*, observed, csv_source):
    """Compact, read-only projection of already-computed v268 J candidates.

    Missing data is tri-state: None is unobserved, False is observed absent.
    Never turns raw EffectPointsMin into verified J or admits a UI choice.
    """
    candidate=observed if type(observed) is dict else {}
    sealed=csv_source if type(csv_source) is dict else {}
    expected=set(physical_gems.ORDINARY_FOUR_STATS)
    best=candidate.get("four_stat_ordinary_best_observed_unadmitted")
    best=best if type(best) is dict else {}
    known={key:{"item_id":row.get("item_id"),
                "raw_nominal_points":row.get("raw_nominal_points")}
           for key,row in best.items()
           if key in expected and type(row) is dict}
    missing_source_ids=candidate.get("selected_gem_v221_missing_item_ids")
    # A full same-build link with zero RAW_STATIC classifications is NOT
    # evidence that those gems have no effective rating. P3-GZ's real SimC
    # JSON2 buffed_stats already demonstrates an independent physical value.
    link_count=candidate.get("linked_gem_items")
    raw_count=candidate.get("raw_static_candidate_count")
    unresolved_count=candidate.get("unresolved_enchant_count")
    raw_zero_full_source=(
        type(link_count) is int and link_count>0 and
        type(raw_count) is int and raw_count==0 and
        type(unresolved_count) is int and
        unresolved_count==link_count)
    return {
        "schema":"p3_hb_existing_v268_j_source_diagnostic_v1",
        "v221_gem_relation_source_status":sealed.get("status"),
        "v268_status":candidate.get("status"),
        "v268_reason":candidate.get("reason"),
        "selected_special_in_same_build_v221":candidate.get(
            "selected_gem_v221_same_build_items_all_present"),
        "selected_source_missing_item_ids":(
            list(missing_source_ids)
            if type(missing_source_ids) is list else None),
        "four_ordinary_two_stat_types_complete":candidate.get(
            "four_stat_ordinary_source_complete_unadmitted"),
        "ordinary_two_CHMV_scaled_shape_candidate_ids_source_only":
            candidate.get("ordinary_two_CHMV_scaled_shape_candidate_ids_source_only"),
        "observed_leading_types":sorted(known),
        "missing_leading_types":sorted(expected-set(known)),
        "observed_nominal_candidates_by_type_unadmitted":known,
        "v221_linked_gem_item_count":candidate.get("linked_gem_items"),
        "v266_raw_static_candidate_count":candidate.get(
            "raw_static_candidate_count"),
        "v266_unresolved_enchant_count":candidate.get(
            "unresolved_enchant_count"),
        "raw_static_zero_across_linked_source":raw_zero_full_source,
        "J_numeric_next_owner":(
            "SEASON_NOMINAL_ITEM_TOTAL_SOURCE_OR_VERIFIED_REFERENCE_REQUIRED"
            if raw_zero_full_source else None),
        "original_v266_raw_gate_bypassed":False,
        "official_J":None,"environment_ready":False,
        "native_calls":0,"network_calls":0,
    }


def _atomic_write(path, encoded):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = encoded.encode("utf8")
    if path.is_file() and not path.is_symlink() and path.read_bytes() == raw:
        return False
    fd, temporary = tempfile.mkstemp(
        prefix=".v216-environment-build-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True


def environment_scope_identity(user):
    """Group comparable builds by exact user choices, across dependency changes.

    SimC binary/revision, installed source artifact and static-cache bytes are
    intentionally excluded: v212's dependency graph must compare those
    versions and report their downstream invalidations rather than hiding the
    previous environment behind a different lookup key.
    """
    need(type(user) is dict, "V216_USER_SCENARIO_OBJECT_REQUIRED")
    payload = {
        "schema": "v216_environment_scope_identity_v1",
        "user_scenario_sha256": digest(canonical(user).encode("utf8")),
    }
    return {**payload, "scope_sha256": digest(canonical(payload).encode("utf8"))}


def verify_receipt(document):
    need(type(document) is dict and document.get("schema") == SCHEMA,
         "V216_BUILD_RECEIPT_SCHEMA_INVALID")
    supplied = document.get("receipt_sha256")
    payload = {key: value for key, value in document.items()
               if key != "receipt_sha256"}
    need(type(supplied) is str and
         supplied == digest(canonical(payload).encode("utf8")),
         "V216_BUILD_RECEIPT_DIGEST_INVALID")
    session_id = document.get("session_id")
    need(type(session_id) is str and SESSION_KEY.fullmatch(session_id) is not None,
         "V216_BUILD_RECEIPT_SESSION_ID_INVALID")
    need(document.get("native_calls") == 0 and
         document.get("network_calls") == 0 and
         document.get("cache_mutations") == 0 and
         document.get("historical_sessions_preserved") is True,
         "V216_BUILD_RECEIPT_SIDE_EFFECT_CONTRACT_INVALID")
    return True


def _verified_manifest(path):
    path = pathlib.Path(path)
    if not path.is_file() or path.is_symlink():
        return None
    try:
        document, _ = environment_manifest.read_json(path)
        payload = {key: value for key, value in document.items()
                   if key != "manifest_sha256"}
        if (type(document) is not dict or
                document.get("schema") != environment_manifest.SCHEMA or
                document.get("manifest_sha256") !=
                digest(canonical(payload).encode("utf8"))):
            return None
        return document
    except (OSError, ValueError, TypeError, KeyError):
        return None


def installed_source_catalog_path(root,catalog):
    """Path projection only from an already authenticated catalog document."""
    partial="optional_permanent_enchants_status" in catalog
    return pathlib.Path(root)/fresh_stage.generation_paths(partial)["v213"][1]


def _read_exact_installed_source_catalog(root,installed):
    """Only the two known immutable compiler generations, exact stored SHA."""
    for partial in (False,True):
        relative=fresh_stage.generation_paths(partial)["v213"][1]
        path=root/relative
        if path.is_symlink() or not path.is_file():continue
        try:
            catalog,raw_sha=environment_manifest.read_json(path)
            if raw_sha!=installed["source_catalog_artifact_sha256"]:continue
            source_to_catalog.verify_catalog(catalog)
            if (catalog["manifest_sha256"]==installed["source_catalog_manifest_sha256"] and
                catalog["game_build"]==installed["game_build"] and
                catalog["simc_revision"]==installed["simc_revision"] and
                partial==("optional_permanent_enchants_status" in catalog)):
                return catalog,raw_sha
        except (OSError,ValueError,TypeError,KeyError):
            # Corruption of an unrelated generation must not suppress the
            # exact still-valid installed generation. Never accept bad bytes.
            continue
    return None


def find_verified_installed_season_environment(
        sessions_root, target_ilevel, *, expected_game_build,
        selected_oil_item_ids_by_hand=None, selected_oil_hands=None,
        expected_installed_manifest_sha256=None,
        require_unique_unqualified=False,
        required_reference_G_track=None,
        exact_catalog_documents=False,
        required_ordinary_socket_total=None,
        _expected_installed_raw_sha256=None):
    """Read-only, exact-build v217/v212 reuse across all 26 DPS profiles.

    Internal catalogue projection can request the already verified
    (installed document, catalog document) pair for ONE exact install SHA.
    This read-only mode derives O from that install, not a user's oil
    selection; it cannot be combined with the ordinary selection modes.
    The default result and O=0 semantics remain unchanged.

    A matching itemlevel alone is NEVER sufficient; even a fully sealed
    prior installed environment is stale for a different live game build.
    SimC binary revision changes do not by themselves invalidate static
    item-source evidence for the same authenticated build. Use the exact
    season folder to avoid scanning every historical patch and its files.
    A missing selection means explicit O=0. Multiple O variants of the
    same season/ilevel must NEVER be interchangeable on a cache hit.
    Ordinary unqualified Environment Build can opt into strict uniqueness:
    when several authentic same-build/level/O=0 installs exist, never
    silently pick the newest F/J quality or physical source.
    A requested ordinary socket total can exclude a manifest whose validated
    exact J layout differs, before reading its large linked catalog/stages.
    Legacy installs without exact J proof still require profile resolution.
    This exclusion is not evidence of a matching profile or admission.
    Hand-only user input is resolved only if EXACTLY ONE physical oil item
    map is verified for that hand set, not by whichever file is newest.
    """
    need(type(target_ilevel) is int and 1<=target_ilevel<=1000,
         "V216_REUSE_TARGET_ILEVEL_INVALID")
    need(type(expected_game_build) is str and
         re.fullmatch(r"\d+(?:\.\d+){3}",expected_game_build) is not None,
         "V216_REUSE_EXACT_GAME_BUILD_REQUIRED")
    need(type(exact_catalog_documents) is bool and
         (not exact_catalog_documents or
          (expected_installed_manifest_sha256 is not None and
           selected_oil_item_ids_by_hand is None and
           selected_oil_hands is None and
           not require_unique_unqualified and
           required_reference_G_track is None)),
         "V216_EXACT_CATALOG_DOCUMENT_SCOPE_REQUIRED")
    requested_oils=(
        {} if selected_oil_item_ids_by_hand is None
        else selected_oil_item_ids_by_hand)
    need(type(requested_oils) is dict and len(requested_oils)<=2
         and set(requested_oils)<={"main_hand","off_hand"}
         and all(type(v) is int and v>0 for v in requested_oils.values()),
         "V216_REUSE_EXACT_OIL_HAND_SELECTION_REQUIRED")
    need(expected_installed_manifest_sha256 is None or
         (type(expected_installed_manifest_sha256) is str and
          season_budget_contract.SHA.fullmatch(
              expected_installed_manifest_sha256) is not None),
         "V216_REUSE_EXPECTED_INSTALL_SHA_INVALID")
    need(_expected_installed_raw_sha256 is None or
         (expected_installed_manifest_sha256 is not None and
          type(_expected_installed_raw_sha256) is str and
          season_budget_contract.SHA.fullmatch(_expected_installed_raw_sha256) is not None),
         "V216_REUSE_EXPECTED_RAW_SHA_SCOPE_INVALID")
    need(required_reference_G_track in (
             None,"general","fury_dual_2h"),
         "V216_REUSE_G_REFERENCE_TRACK_INVALID")
    need(type(require_unique_unqualified) is bool and
         (not require_unique_unqualified or
          (selected_oil_hands is None and
           expected_installed_manifest_sha256 is None)),
         "V216_UNQUALIFIED_UNIQUE_REUSE_SELECTION_INVALID")
    need(required_ordinary_socket_total is None or
         (type(required_ordinary_socket_total) is int and
          4<=required_ordinary_socket_total<=64 and
          require_unique_unqualified and not requested_oils),
         "V216_REUSE_ORDINARY_SOCKET_SCOPE_INVALID")
    need(selected_oil_hands is None or
         (selected_oil_item_ids_by_hand is None and
          type(selected_oil_hands) is list and
          len(selected_oil_hands)<=2 and
          len(set(selected_oil_hands))==len(selected_oil_hands) and
          set(selected_oil_hands)<={"main_hand","off_hand"}),
         "V216_REUSE_OIL_HANDS_EXACT_SELECTION_REQUIRED")
    requested_hands=(set(selected_oil_hands)
                     if selected_oil_hands is not None else None)
    supplied=pathlib.Path(sessions_root).expanduser()
    need(not supplied.is_symlink(),"V216_REUSE_SESSION_ROOT_SYMLINK")
    workspace=supplied.resolve()/"_fresh_season_sources"
    if not workspace.is_dir() or workspace.is_symlink():
        return None
    folder=workspace/("wago_"+expected_game_build)
    if folder.is_symlink() or not folder.is_dir():
        return None
    docs=folder/"fresh_source"
    if docs.is_symlink() or not docs.is_dir():
        return None
    # Exact session identity already identifies one installed receipt.
    # When selecting by user oils/hands, inspect all receipts instead of
    # dropping valid variants (or ambiguity) after an arbitrary first 64.
    files=((docs/("v212_installed_"+
                  expected_installed_manifest_sha256[:20]+".json"),)
           if expected_installed_manifest_sha256 is not None else
           docs.glob("v212_installed_*.json"))
    candidates=[]
    for file in files:
        if (file.is_symlink() or not file.is_file() or
            re.fullmatch(r"v212_installed_[a-f0-9]{20}\.json",file.name)
               is None):
            continue
        try:
            candidates.append((file.stat().st_mtime,folder,file))
        except OSError:
            pass
    candidates.sort(key=lambda row:(-row[0],row[2].as_posix()))
    matched=None
    for _,root,file in candidates:
        try:
            if file.stat().st_size>MAX_RECEIPT_BYTES:
                continue
            doc,installed_raw_sha=environment_manifest.read_json(file,MAX_RECEIPT_BYTES)
            if (_expected_installed_raw_sha256 is not None and
                    installed_raw_sha!=_expected_installed_raw_sha256):
                continue
            # A decoded receipt is only a locator here. Exclude unrelated
            # build/level/track/SHA before expensive manifest verification.
            # No field from a rejected receipt is used as budget evidence.
            # Every candidate that can be returned still passes ALL original
            # manifest, catalog, source-stage and installed-stage checks.
            key=doc.get("manifest_sha256") if type(doc) is dict else None
            if (type(key) is not str or
                    not season_budget_contract.SHA.fullmatch(key) or
                    (expected_installed_manifest_sha256 is not None and
                     key!=expected_installed_manifest_sha256) or
                    (required_reference_G_track is not None and
                     doc.get("official_G_reference_track","general")!=
                         required_reference_G_track) or
                    file.name!="v212_installed_"+key[:20]+".json" or
                    doc.get("game_build")!=expected_game_build or
                    doc.get("game_build")!=root.name[5:] or
                    doc.get("target_ilevel")!=target_ilevel):
                continue
            environment_manifest.verify_fresh_installed_environment(doc)
            physical_O=doc.get("official_O_physical_source")
            installed_oils=(
                physical_O.get("selected_oil_item_ids_by_hand")
                if type(physical_O) is dict else {})
            if exact_catalog_documents:
                # Same physical oil-map constraints as normal exact reuse.
                # The exact verified SHA identifies this browsing variant.
                if (type(installed_oils) is not dict or len(installed_oils)>2 or
                        not set(installed_oils)<={"main_hand","off_hand"} or
                        not all(type(v) is int and v>0 for v in installed_oils.values())):
                    continue
            elif requested_hands is None and installed_oils!=requested_oils:
                continue
            if (requested_hands is not None and
                    (type(installed_oils) is not dict or
                     set(installed_oils)!=requested_hands)):
                continue
            # Only a validated manifest's explicit J layout may exclude
            # an unrelated candidate; no inferred J amount or missing field
            # can prove a different layout. Remaining candidates still pass
            # all original stage and profile verification.
            physical_J=doc.get("official_J_physical_socket_source")
            if (required_ordinary_socket_total is not None and
                    type(physical_J) is dict and
                    (physical_J["socket_total"]!=required_ordinary_socket_total or
                     physical_J.get("special_gem_id") is not None)):
                continue
            exact=_read_exact_installed_source_catalog(root,doc)
            if exact is None:continue
            catalog,raw_sha=exact
            staged_sha=doc["staged_source_environment_sha256"]
            staged=root/"fresh_source"/(
                "v212_environment_"+staged_sha[:20]+".json")
            if staged.is_symlink() or not staged.is_file():
                continue
            stage_doc,_=environment_manifest.read_json(staged,MAX_RECEIPT_BYTES)
            environment_manifest.verify_fresh_source_environment(stage_doc)
            if (stage_doc["manifest_sha256"]!=staged_sha or
                stage_doc["source_catalog_artifact_sha256"]!=raw_sha or
                stage_doc["target_ilevel"]!=target_ilevel):
                continue
            stage_engine.verify_stage(
                root=root,stage_id="fresh-v212-environment-"+staged_sha[:20],
                stage_version="v212-fresh-source-environment-1",
                inputs={"manifest_sha256":staged_sha,
                        "v216_preflight_sha256":
                            stage_doc["original_v216_preflight_sha256"]},
                outputs={"environment":"fresh_source/"+staged.name})
            receipt=stage_engine.verify_stage(
                root=root,stage_id="fresh-v212-installed-"+key[:20],
                stage_version="v212-fresh-installed-environment-1",
                inputs={"manifest_sha256":key,
                        "source_stage_sha256":staged_sha,
                        "trusted_budget_evidence_sha256":
                            doc["trusted_budget_evidence_sha256"],
                        "policy_A_prepared_sha256":
                            doc["original_v196_prepared_options_sha256"]},
                outputs={"environment":"fresh_source/"+file.name})
        except (OSError,ValueError,TypeError,KeyError,
                stage_engine.StageExecutionBlocked,
                environment_manifest.EnvironmentBlocked):
            continue
        if exact_catalog_documents:
            # Already authenticated in this request, including both stage
            # receipts. No extra read, mutation or cross-request retention.
            return doc,catalog
        found={
            "schema":"v216_verified_installed_season_reuse_v1",
            "status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
            "environment_ready":True,"environment_installed":True,
            "installed_source_game_build":doc["game_build"],
            "installed_source_simc_revision":doc["simc_revision"],
            "installed_manifest_sha256":key,
            "stage_receipt_sha256":receipt["receipt_sha256"],
            "target_ilevel":target_ilevel,
            "G":doc["official_G"],"J":doc["official_J"],
            "F":doc["official_F"],"O":doc["official_O"],
            **({"reference_G_track":
                    doc.get("official_G_reference_track","general")}
               if required_reference_G_track is not None else {}),
            "selected_oil_item_ids_by_hand":dict(installed_oils),
            "official_O_physical_source":doc.get("official_O_physical_source"),
            "official_F_physical_source":
                doc.get("official_F_physical_source"),
            "B":doc["official_B"],"T":doc["official_T"],
            "published_verified_options":doc["published_verified_options"],
            "published_verified_option_count":
                doc["published_verified_option_count"],
            **({"optional_permanent_enchants_status":
                    catalog["optional_permanent_enchants_status"]}
               if "optional_permanent_enchants_status" in catalog else {}),
            "active_season_reverified_in_this_lookup":False,
            "runtime_simc_version_does_not_invalidate_static_source":True,
            "network_calls":0,"native_calls":0,"cache_mutations":0,
            "dps_optimization_started":False,
        }
        if requested_hands is None and not require_unique_unqualified:
            return found
        if matched is not None and require_unique_unqualified:
            need(matched["installed_manifest_sha256"]==key,
                 "V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")
        elif matched is not None:
            # Same hand set with two different physical item maps requires
            # an explicit oil ID choice. Never infer the user-selected oil.
            need(matched["selected_oil_item_ids_by_hand"]==
                     found["selected_oil_item_ids_by_hand"],
                 "V216_REUSE_OIL_HANDS_MULTIPLE_VERIFIED_ITEMS_SELECT_ID")
        else:
            matched=found
    return matched


def find_previous_environment(sessions_root, current_folder, scope_sha256):
    """Find a prior same-input environment across source-versioned sessions.

    Only small, self-digested receipts and manifests are read. Paths are derived
    from validated 20-hex session IDs; symlinks and receipt-supplied paths are
    never followed. No session or cache is modified.
    """
    root = pathlib.Path(sessions_root).expanduser().resolve()
    current = pathlib.Path(current_folder).expanduser().resolve()
    if not root.is_dir():
        return None
    folders = []
    for folder in root.iterdir():
        if (folder.is_symlink() or not folder.is_dir() or
                SESSION_KEY.fullmatch(folder.name) is None):
            continue
        try:
            folders.append((folder.stat().st_mtime, folder))
        except OSError:
            continue
    folders.sort(key=lambda row: (-row[0], row[1].name))
    candidates = []
    for _, folder in folders[:MAX_PRIOR_SESSIONS]:
        if folder == current:
            continue
        generated = folder / "generated"
        if generated.is_symlink():
            continue
        receipt_path = generated / "environment_build_receipt.json"
        if not receipt_path.is_file() or receipt_path.is_symlink():
            continue
        try:
            if receipt_path.stat().st_size > MAX_RECEIPT_BYTES:
                continue
            receipt = json.loads(receipt_path.read_text(encoding="utf8"))
            verify_receipt(receipt)
            if (receipt.get("session_id") != folder.name or
                    receipt.get("environment_scope_sha256") != scope_sha256):
                continue
            manifest_path = folder / "generated" / "environment_manifest.json"
            manifest = _verified_manifest(manifest_path)
            if (manifest is None or
                    manifest.get("manifest_sha256") !=
                    receipt.get("environment_manifest_sha256")):
                continue
            candidates.append((receipt_path.stat().st_mtime,
                               folder.name, manifest_path, manifest))
        except (OSError, ValueError, TypeError, KeyError):
            continue
    candidates.sort(key=lambda row: (-row[0], row[1]))
    if not candidates:
        return None
    _, session_id, manifest_path, manifest = candidates[0]
    return {"session_id": session_id, "manifest_path": manifest_path,
            "manifest": manifest, "receipt": None,
            "legacy_same_session": False}


def _step(name, status, **details):
    return {"component": name, "status": status, **details}


FRESH_SOURCE_PREFLIGHT_SCHEMA="v216_new_season_source_preflight_v1"



def _fresh_gem_item_source_stage(*, stage_root, wago_folder,
                                 source_catalog_path, expected_game_build):
    """Join new-season gem property IDs to physical ItemSparse gem items.

    Reuse the original v221 verifier and the same v161 snapshot: no HTTP,
    Native, J rating guesses, item cache mutation, or user admission.
    v217 seals a deterministic compact candidate; replays recheck the two
    original DB2 file hashes without re-parsing their million rows.
    """
    root = pathlib.Path(stage_root).expanduser()
    snapshot = pathlib.Path(wago_folder).expanduser()
    need(root.is_dir() and not root.is_symlink() and
         snapshot.is_dir() and not snapshot.is_symlink(),
         "V216_FRESH_GEM_STAGE_OR_SNAPSHOT_ROOT_INVALID")
    source_path = pathlib.Path(source_catalog_path).expanduser()
    need(source_path.is_file() and not source_path.is_symlink(),
         "V216_FRESH_GEM_V213_SOURCE_REQUIRED")
    catalog, source_sha = environment_manifest.read_json(source_path)
    need(catalog.get("game_build") == expected_game_build,
         "V216_FRESH_GEM_V213_GAME_BUILD_MISMATCH")
    try:
        db2 = gem_item_join._verify_db2(snapshot, expected_game_build)
    except (gem_item_join.GemJoinBlocked, ValueError, OSError) as exc:
        raise EnvironmentBuildBlocked(
            "V216_FRESH_GEM_DB2_SOURCE_INVALID:" + str(exc)) from exc
    receipt = snapshot / "receipt.json"
    receipt_sha = digest(receipt.read_bytes())
    code = stage_engine.module_dependency_fingerprint([
        pathlib.Path(gem_item_join.__file__),
        pathlib.Path(stage_engine.__file__)])
    # v221 is a derived join, not the immutable seasonal DB2 acquisition.
    # Use the actual input identity for its output/receipt, just as v266
    # does downstream. An old generation must not be a prerequisite for
    # independently compiling the current authenticated catalogue + DB2.
    base_stage_id="fresh-v221-gem-item-source"
    version="source-only-same-build-v1"
    inputs={"source_artifact_sha256":source_sha,
            "game_build":expected_game_build,
            "wago_receipt_sha256":receipt_sha,
            "wago_core_db2_sha256":db2,
            "code_sha256":code["sha256"]}
    fingerprint=stage_engine._input_sha(base_stage_id,version,inputs)
    suffix="-g"+fingerprint[:20]
    stage_id=base_stage_id+suffix
    legacy_output="fresh_source/v221_new_season_gem_item_candidates.json"
    output="fresh_source/v221_new_season_gem_item_candidates"+suffix+".json"
    receipts=root/".stage_receipts"
    # Reuse an exact legacy generation if it exists and no current-keyed
    # generation has been established. A mismatched/invalid legacy locator
    # supplies no bytes or authority, and is never rewritten or removed.
    if (not receipts.is_symlink() and
            not (receipts/(stage_id+".json")).exists()):
        prior_path=receipts/(base_stage_id+".json")
        if prior_path.is_file() and not prior_path.is_symlink():
            try:
                prior=stage_engine._read_receipt(prior_path)
            except (stage_engine.StageExecutionBlocked,OSError):
                prior=None
            if prior is not None and prior.get("input_fingerprint")==fingerprint:
                stage_id=base_stage_id
                output=legacy_output
    path = root / output
    def execute():
        # The original _verify_db2 above has already checked both files.
        result = gem_item_join.join(catalog, snapshot, verified_tables=db2)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, sort_keys=True,
            ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf8")
    def validate(outputs):
        row = json.loads(outputs["candidate"].read_text(encoding="utf8"))
        return (row.get("schema") == gem_item_join.SCHEMA
                and row.get("game_build") == expected_game_build
                and row.get("v213_manifest_sha256") ==
                    catalog.get("manifest_sha256")
                and row.get("db2_tables") == db2
                and row.get("status") in (
                    "SOURCE_ITEM_PROPERTY_LINKS_ONLY_NOT_USER_ADMITTED",
                    "PENDING_GENERATED_SIMC_DBC_AND_DB2_BUILD_MISMATCH")
                and row.get("exact_link_count") ==
                    len(row.get("joins", []))
                and row.get("automatic_ui_promotion") is False
                and row.get("historical_cache_modified") is False
                and row.get("network_calls") == 0
                and row.get("simc_native_calls") == 0
                and all(x.get("ui_selectable") is False
                        for x in row.get("joins", [])))
    try:
        stage = stage_engine.execute_stage(
            root=root, stage_id=stage_id, stage_version=version,
            inputs=inputs,outputs={"candidate":output},
            execute=execute, validate=validate)
    except (gem_item_join.GemJoinBlocked,
            stage_engine.StageExecutionBlocked, ValueError, OSError) as exc:
        raise EnvironmentBuildBlocked(
            "V216_FRESH_GEM_ITEM_JOIN_BLOCKED:" + str(exc)) from exc
    result = json.loads(path.read_text(encoding="utf8"))
    return {
        "status":result["status"],
        "candidate_path":str(path.resolve()),
        "physical_gem_item_links":result["exact_link_count"],
        "source_stage":{k:v for k,v in stage.items() if k!="result"},
        "simc_dbc_build_matched":(
            result["simc_generated_gem_source_build"] ==
            expected_game_build),
        "highest_quality_J_verified":False,
        "J":None,"environment_ready":False,
        "network_calls_by_stage":0,"native_calls":0,
    }


def _fresh_selected_gem_simc_quality_stage(*, stage_root, seed_directory,
                                            game_build, simc_revision,
                                            selected_item_ids):
    """Reuse existing v230 exact selected-item fields from sealed v256 seed.

    This is a v217-cached SOURCE-ONLY projection, not quality equivalence,
    same-effect certification, special classification, socket permission
    or highest-quality option publication. No network or Native.
    """
    root=pathlib.Path(stage_root).resolve()
    seed=pathlib.Path(seed_directory).resolve()
    need(seed==root/"source"/"v256_full_pinned_simc" and
         seed.is_dir() and not seed.is_symlink() and
         type(selected_item_ids) is list and
         1<=len(selected_item_ids)<=simc_item_metadata.MAX_REQUEST_IDS and
         all(type(item) is int and item>0 for item in selected_item_ids) and
         len(set(selected_item_ids))==len(selected_item_ids) and
         type(game_build) is str and bool(game_build) and
         type(simc_revision) is str and
         re.fullmatch(r"[a-f0-9]{40}",simc_revision) is not None,
         "V216_SELECTED_GEM_PINNED_V230_SCOPE_INVALID")
    selected=sorted(selected_item_ids)
    receipt_file=seed/simc_source.RECEIPT
    need(receipt_file.is_file() and not receipt_file.is_symlink(),
         "V216_SELECTED_GEM_V230_SEED_RECEIPT_REQUIRED")
    receipt=json.loads(simc_source.bounded_read(receipt_file,2_000_000))
    need(receipt.get("schema")==simc_source.SCHEMA and
         receipt.get("provenance_tree_blob_authenticated") is True and
         receipt.get("item_data_present") is True and
         receipt.get("simc_generated_build")==game_build and
         receipt.get("simc_revision")==simc_revision and
         type(receipt.get("source_files",{}).get("item_data.inc")) is dict,
         "V216_SELECTED_GEM_V230_ORIGINAL_BUILD_REVISION_REQUIRED")
    input_seed={
        "game_build":game_build,"simc_revision":simc_revision,
        "seed_receipt_sha256":digest(receipt_file.read_bytes()),
        "selected_gem_item_ids":selected,
        "quality_source_projection":"ITEM_NAME_TIER_AND_INNER_CRAFTING_QUALITY_V2",
        "v230_parser_code_sha256":stage_engine.module_dependency_fingerprint(
            [pathlib.Path(simc_item_metadata.__file__),
             pathlib.Path(stage_engine.__file__)])["sha256"]}
    key=digest(canonical(input_seed).encode("utf8"))[:20]
    output="fresh_source/v230_selected_gem_item_source_"+key+".json"
    path=root/output
    def execute():
        original=simc_item_metadata.from_seed(
            directory=seed,item_ids=selected)
        need(original.get("schema")==simc_item_metadata.SCHEMA and
             original.get("game_build")==game_build and
             original.get("simc_revision")==simc_revision and
             original.get("requested_item_count")==len(selected) and
             [row.get("item_id") for row in original.get("items",[])]==
                selected and
             all(type(row.get("quality")) is int and
                 type(row.get("crafting_quality")) is int and
                 row["quality"]>=0 and row["crafting_quality"]>=0 and
                 row.get("class_id")==gem_item_join.GEM_CLASS
                 for row in original["items"]),
             "V216_SELECTED_GEM_V230_EXACT_GEM_METADATA_REQUIRED")
        payload={
            "schema":"v216_selected_gem_source_quality_observation_v2",
            "status":"PINNED_SIMC_GEM_QUALITY_SOURCE_ONLY_UNADMITTED",
            "game_build":game_build,"simc_revision":simc_revision,
            "seed_receipt_sha256":original["source_receipt_sha256"],
            "item_data_sha256":original["source_sha256"],
            "selected_item_ids":selected,
            "selected_item_quality_unadmitted":[{
                "item_id":row["item_id"],
                "item_name":row["name"],
                "item_ilevel_unscaled":row["ilevel_unscaled"],
                "quality":row["quality"],
                "crafting_quality":row["crafting_quality"],
                "class_id":row["class_id"],
                "subclass_id":row["subclass_id"],
            } for row in original["items"]],
            "exact_same_effect_and_conditions_verified":False,
            "highest_quality_selection_verified":False,
            "special_gem_role_verified":False,
            "game_socket_legality_verified":False,
            "environment_ready":False,
            "native_calls":0,"network_calls":0}
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(canonical(payload)+"\n",encoding="utf8")
    def validate(files):
        try:
            doc=json.loads(files["quality"].read_text("utf8"))
            qualities=doc["selected_item_quality_unadmitted"]
            return (doc.get("schema")==
                    "v216_selected_gem_source_quality_observation_v2" and
                    doc.get("status")==
                    "PINNED_SIMC_GEM_QUALITY_SOURCE_ONLY_UNADMITTED" and
                    doc.get("game_build")==game_build and
                    doc.get("simc_revision")==simc_revision and
                    doc.get("selected_item_ids")==selected and
                    doc.get("seed_receipt_sha256")==
                        receipt["receipt_sha256"] and
                    doc.get("item_data_sha256")==
                        receipt["source_files"]["item_data.inc"]["sha256"] and
                    type(qualities) is list and
                    len(qualities)==len(selected) and
                    [row.get("item_id") for row in qualities]==selected and
                    all(type(row.get(k)) is int and row[k]>=0
                        for row in qualities
                        for k in ("item_ilevel_unscaled","quality",
                                  "crafting_quality","class_id","subclass_id"))
                    and all(type(row.get("item_name")) is str and
                            bool(row["item_name"]) and
                            len(row["item_name"])<=300 for row in qualities) and
                    all(row["class_id"]==gem_item_join.GEM_CLASS
                        for row in qualities) and
                    doc.get("highest_quality_selection_verified") is False and
                    doc.get("special_gem_role_verified") is False and
                    doc.get("game_socket_legality_verified") is False and
                    doc.get("environment_ready") is False and
                    doc.get("native_calls")==0 and doc.get("network_calls")==0)
        except (OSError,ValueError,KeyError,TypeError):
            return False
    try:
        stage=stage_engine.execute_stage(
            root=root,stage_id="fresh-v230-selected-gem-"+key,
            stage_version="selected-gem-existing-v230-quality-source-v2",
            inputs=input_seed,outputs={"quality":output},
            execute=execute,validate=validate)
    except (simc_item_metadata.ItemMetadataBlocked,
            stage_engine.StageExecutionBlocked,
            EnvironmentBuildBlocked,ValueError,OSError,KeyError) as exc:
        return {"status":"PINNED_SIMC_SELECTED_GEM_METADATA_PENDING",
                "reason":str(exc).split(":",1)[0],
                "quality_source_authenticated":False,
                "native_calls":0,"network_calls":0}
    doc=json.loads(path.read_text("utf8"))
    return {**doc,"v230_stage_receipt_sha256":stage["receipt_sha256"],
            "v230_stage_cache_status":stage["status"],
            "quality_source_authenticated":True}


def _fresh_same_build_ordinary_gem_metadata_candidates(*, compiled,
                                                      gem_source, collected):
    """Reuse sealed v221 IDs and original v230 item quality for numeric J work.

    A bounded, source-only candidate producer. The original v269 SimC pair
    remains the owner of effective numbers, and v220/v216 own admission.
    No tooltip/name guess, historical gem IDs, Native, or extra source fetch.
    """
    pending={"status":"SAME_BUILD_ORDINARY_GEM_METADATA_SOURCE_PENDING",
             "candidate_count":0,"candidates_unadmitted":[],
             "highest_quality_verified":False,"J":None,
             "environment_ready":False,"native_calls":0,"network_calls":0}
    seed=(collected.get("fresh_lazy_full_pinned_simc_item_source") or {}).get(
        "source_dir")
    candidate_path=gem_source.get("candidate_path")
    source_receipt=(gem_source.get("source_stage") or {}).get("receipt_sha256")
    if not (seed and candidate_path and type(source_receipt) is str and
            re.fullmatch(r"[a-f0-9]{64}",source_receipt)):
        return pending
    root=pathlib.Path(compiled["stage_root"]).resolve()
    candidate=pathlib.Path(candidate_path).resolve()
    # Consume the path of the same-invocation v221 producer, not a fixed
    # previous generation. Both historical and current keyed receipts use
    # the existing v217 stage/output contract.
    stage_info=gem_source["source_stage"]
    match=re.fullmatch(r"fresh-v221-gem-item-source(-g[a-f0-9]{20})?",
                       stage_info.get("stage_id",""))
    relative=("fresh_source/v221_new_season_gem_item_candidates"+
              (match.group(1) or "")+".json") if match else None
    need(relative is not None and
         stage_info.get("output_paths")=={"candidate":relative} and
         not pathlib.Path(candidate_path).is_symlink() and
         candidate==root/relative,
         "V216_GEM_SOURCE_METADATA_V221_STAGE_PATH_DRIFT")
    original,_=environment_manifest.read_json(candidate)
    game_build=collected["expected_game_build"]
    revision=compiled["simc_revision"]
    need(original.get("schema")==gem_item_join.SCHEMA and
         original.get("status")==
             "SOURCE_ITEM_PROPERTY_LINKS_ONLY_NOT_USER_ADMITTED" and
         original.get("game_build")==game_build and
         original.get("simc_revision")==revision and
         original.get("simc_generated_gem_source_build")==game_build and
         original.get("exact_link_count")==len(original.get("joins",[])),
         "V216_GEM_SOURCE_METADATA_V221_SAME_BUILD_REQUIRED")
    rows=original["joins"]
    if not 1<=len(rows)<=simc_item_metadata.MAX_REQUEST_IDS:
        return pending
    ids=[r.get("item_id") for r in rows]
    need(all(type(item) is int and item>0 and
             r.get("status")=="EXACT_DB2_ITEMSPARSE_GEM_PROPERTY_RELATION"
             and r.get("ui_selectable") is False
             for item,r in zip(ids,rows)) and
         len(set(ids))==len(ids) and ids==sorted(ids),
         "V216_GEM_SOURCE_METADATA_V221_IDS_OR_SCOPE_DRIFT")
    quality=_fresh_selected_gem_simc_quality_stage(
        stage_root=root,seed_directory=seed,
        game_build=game_build,simc_revision=revision,
        selected_item_ids=ids)
    if quality.get("quality_source_authenticated") is not True:
        return {**pending,"reason":quality.get("reason"),
                "quality_source_status":quality.get("status")}
    metadata={r["item_id"]:r for r in
              quality["selected_item_quality_unadmitted"]}
    need(set(metadata)==set(ids),
         "V216_GEM_SOURCE_METADATA_V230_IDS_DRIFT")
    return {
        "schema":"v216_original_v221_v230_ordinary_gem_candidates_v1",
        "status":"SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED",
        "game_build":game_build,"simc_revision":revision,
        "v221_stage_receipt_sha256":source_receipt,
        "v230_stage_receipt_sha256":
            quality["v230_stage_receipt_sha256"],
        "v230_original_item_data_sha256":quality["item_data_sha256"],
        "candidate_count":len(ids),
        "candidates_unadmitted":[{
            "item_id":row["item_id"],"enchant_id":row["enchant_id"],
            "gem_property_id":row["gem_property_id"],
            "color_mask":row["color_mask"],
            "minimum_ilevel":row["minimum_ilevel"],
            "expansion_id":row["expansion_id"],
            "quality":metadata[row["item_id"]]["quality"],
            "class_id":metadata[row["item_id"]]["class_id"],
            "subclass_id":metadata[row["item_id"]]["subclass_id"],
            "crafting_quality":metadata[row["item_id"]]["crafting_quality"],
            "item_name":metadata[row["item_id"]]["item_name"],
            "item_ilevel_unscaled":
                metadata[row["item_id"]]["item_ilevel_unscaled"],
        } for row in rows],
        "numeric_four_stat_rating_measured":False,
        "same_effect_and_conditions_verified":False,
        "highest_quality_verified":False,
        "J":None,"environment_ready":False,
        "native_calls":0,"network_calls":0}


def _one_build_gem_dbc_reader():
    """One local successful raw projection, shared by the two J paths.

    Not a persistent cache or source admission. Each consumer still checks
    the original build, revision and exact enchant ID scope. A changed
    request is resolved normally; errors are not cached.
    """
    previous=None
    raw=None
    def read(**request):
        nonlocal previous,raw
        if previous is not None and request==previous:
            return raw
        result=oil_raw_source.from_v275(**request,include_source_rows=True)
        previous=copy.deepcopy(request)
        raw=result
        return result
    return read


def _fresh_primary_gem_rank_source(*, candidates, observed, collected,
                                    compilation, read_dbc):
    """Use the same v221/v230 batch and v296 read as ordinary J.
    Source preference only; optional failures never block the base budget.
    """
    pending={"status":"PRIMARY_GEM_RANK_SOURCE_PENDING",
             "user_selectable":False,"environment_ready":False,
             "native_calls":0,"network_calls":0}
    primary=observed.get("primary_attribute_special_gem_ids_source_only")
    if not isinstance(primary,list) or not primary:
        return pending
    if not isinstance(candidates,dict) or candidates.get("status")!=(
            "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"):
        return pending
    rows=candidates["candidates_unadmitted"]
    primary_ids=set(primary)
    chosen=[row for row in rows if row["item_id"] in primary_ids]
    ids={row["enchant_id"] for row in rows}
    pinned=collected.get("fresh_pinned_v211_source")
    build=collected["expected_game_build"]
    revision=compilation["simc_revision"]
    if (len(chosen)!=len(primary_ids) or len(chosen)!=len(primary)
            or not 0<len(ids)<=128 or min(ids)<=0
            or not oil_raw_source.has_pinned_dbc(pinned)):
        return pending
    try:
        raw=read_dbc(pinned_source=pinned,stage_root=compilation["stage_root"],
            game_build=build,simc_revision=revision,enchant_ids=ids)
        exact={row["id"]:row for row in raw.get("exact_enchant_source_rows",[])}
        need(raw.get("game_build")==build and raw.get("simc_revision")==revision
             and candidates.get("game_build")==build
             and candidates.get("simc_revision")==revision
             and set(exact)==ids and
             all(type(candidates.get(k)) is str and
                 season_budget_contract.SHA.fullmatch(candidates[k])
                 for k in ("v221_stage_receipt_sha256","v230_stage_receipt_sha256"))
             and type(raw.get("source_sha256")) is str
             and season_budget_contract.SHA.fullmatch(raw["source_sha256"]),
             "PRIMARY_GEM_EXACT_SOURCE_IDENTITY_REQUIRED")
        cohort=[{"item_id":row["item_id"],
            "metadata":{k:row[k] for k in ("item_id","item_name","quality",
                "class_id","subclass_id","crafting_quality","item_ilevel_unscaled")},
            "physical_property":{k:row[k] for k in ("item_id","enchant_id",
                "color_mask","minimum_ilevel","expansion_id","gem_property_id")},
            "enchant_source_row":exact[row["enchant_id"]]}
            for row in chosen]
        projected=enchant_classifier.primary_gem_quality_projection(cohort)
    except (EnvironmentBuildBlocked,ValueError,KeyError,TypeError,OSError) as exc:
        return {**pending,"reason":str(exc).split(":",1)[0]}
    return {**pending,**projected,
            "status":"PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED",
            "game_build":build,"simc_revision":revision,
            "v221_stage_receipt_sha256":candidates["v221_stage_receipt_sha256"],
            "v230_stage_receipt_sha256":candidates["v230_stage_receipt_sha256"],
            "enchant_source_sha256":raw["source_sha256"],
            "candidate_rows":cohort}


# A compact projection of the existing authenticated v221/v230/v296
# source cohort, NOT a new source collector or runtime admission stage.
_PRIMARY_GEM_MENU_MAX_BYTES=512_000
_PRIMARY_GEM_MENU_VERSION="v1053-primary-gem-preparation-source-v1"
_PRIMARY_GEM_MENU_KEYS=("status","game_build","simc_revision",
    "v221_stage_receipt_sha256","v230_stage_receipt_sha256",
    "enchant_source_sha256","candidate_rows")


def _primary_gem_menu_contract(root,rank):
    need(type(rank) is dict and set(rank)==set(_PRIMARY_GEM_MENU_KEYS)
         and rank["status"]=="PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED"
         and type(rank["game_build"]) is str
         and re.fullmatch(r"\d+(?:\.\d+){3}",rank["game_build"])
         and root.name=="wago_"+rank["game_build"]
         and type(rank["simc_revision"]) is str
         and re.fullmatch(r"[a-f0-9]{40}",rank["simc_revision"])
         and all(type(rank[k]) is str and re.fullmatch(r"[a-f0-9]{64}",rank[k])
                 for k in _PRIMARY_GEM_MENU_KEYS[3:6])
         and type(rank["candidate_rows"]) is list
         and 0<len(rank["candidate_rows"])<=128,
         "V1053_PRIMARY_GEM_SOURCE_IDENTITY_INVALID")
    raw=(stage_engine.canonical(rank)+"\n").encode("utf8")
    need(len(raw)<=_PRIMARY_GEM_MENU_MAX_BYTES,
         "V1053_PRIMARY_GEM_SOURCE_TOO_LARGE")
    sha=stage_engine.digest(raw)
    return raw,dict(root=root,stage_id="fresh-v1053-primary-gem-"+sha[:24],
        stage_version=_PRIMARY_GEM_MENU_VERSION,
        inputs={"game_build":rank["game_build"],
                "simc_revision":rank["simc_revision"],
                "source_cohort_sha256":sha},
        outputs={"cohort":"source/v1053_primary_gem_source_"+sha[:24]+".json"})


def seal_primary_gem_preparation_source(stage_root,rank):
    """Persist the existing trusted in-build source projection, optionally.

    Called at the v221/v230/v296 producer, before v212 installation.
    Do not use this as a validator of external or user-submitted rows.
    The original rank projection and budget path remain authoritative.
    """
    try:
        root=pathlib.Path(stage_root)
        compact={k:rank[k] for k in _PRIMARY_GEM_MENU_KEYS}
        raw,contract=_primary_gem_menu_contract(root,compact)
        path=root/contract["outputs"]["cohort"]
        def execute():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        return stage_engine.execute_stage(**contract,execute=execute,
            validate=lambda files:files["cohort"].stat().st_size==len(raw)
                and files["cohort"].read_bytes()==raw)["status"]
    except (OSError,ValueError,TypeError,KeyError):
        # Optional browsing evidence must not block G/J/F/O or Native.
        return "OPTIONAL_SOURCE_PROJECTION_PENDING"


def iter_primary_gem_preparation_sources(stage_root,game_build):
    """Read complete sealed compact cohorts; no installation/profile needed."""
    root=pathlib.Path(stage_root)
    folder=root/"source"
    if (root.name!="wago_"+game_build or root.is_symlink()
            or folder.is_symlink() or not folder.is_dir()):
        return
    for path in sorted(folder.glob("v1053_primary_gem_source_*.json")):
        try:
            if (not re.fullmatch(r"v1053_primary_gem_source_[a-f0-9]{24}\.json",path.name)
                    or path.is_symlink() or not path.is_file()):
                continue
            with path.open("rb") as stream:
                raw=stream.read(_PRIMARY_GEM_MENU_MAX_BYTES+1)
            if not 0<len(raw)<=_PRIMARY_GEM_MENU_MAX_BYTES:
                continue
            rank=json.loads(raw.decode("utf8"))
            expected,contract=_primary_gem_menu_contract(root,rank)
            if (expected!=raw or path!=root/contract["outputs"]["cohort"]
                    or rank["game_build"]!=game_build):
                continue
            stage_engine.verify_stage(**contract)
            yield rank
        except (OSError,ValueError,TypeError,KeyError):
            continue


def _gem_reference_ilevel_allowed(row,source,target_ilevel):
    """Only actual enchant DBC bounds on representative gear.

    v191/v221's historical minimum_ilevel key contains SimC gem desc_id,
    not an equipment restriction. Do not compare it to target ilvl.
    """
    if target_ilevel is None:
        return True  # legacy diagnostic callers without a target
    low,high=source.get("source_min_ilevel"),source.get("source_max_ilevel")
    return (type(target_ilevel) is int and target_ilevel>0
            and all(type(x) is int and x>=0 for x in (low,high))
            and target_ilevel>=low
            and (high==0 or target_ilevel<=high))


def _gem_scaled_two_stat_source(source):
    """The existing v548 measurable scope, shared by both J routes."""
    if set(source.get("source_reason_codes") or []) & {
            "NOT_A_PURE_STATIC_CHMV_COMPONENT","NO_STATIC_CHMV_COMPONENT",
            "REQUIRED_PROFESSION_CONDITION_PENDING"}:
        return False
    scaled=source.get("unresolved_simc_scaled_static_stats") or {}
    return (len(scaled)==2 and set(scaled)<=set(season_budget_contract.STATS)
            and all(type(v) is dict
                    and type(v.get("simc_scaling_id")) is int
                    and type(v.get("simc_coefficient")) in (int,float)
                    and v["simc_coefficient"]>0 for v in scaled.values())
            and len({v["simc_scaling_id"] for v in scaled.values()})==1
            and len({float(v["simc_coefficient"]) for v in scaled.values()})==2)


def _fresh_pinned_dbc_ordinary_gem_j_source(*, candidates, collected,
                                           stage_root, simc_revision,
                                           _read_dbc=None,target_ilevel=None,
                                           excluded_special_gem_id=None):
    """Reuse v275/v211/v296's sealed DBC static CHMV before gem Native.

    This is an UNADMITTED J candidate. Identical source conditions and
    observed crafting quality allow deterministic probing, not approval.
    Scaling and incomplete leading-stat source stay pending; multiple partners are allowed.
    """
    out={"status":"PINNED_SIMC_DBC_GEM_J_PENDING",
         "by_stat":None,"rating_by_id":None,"J_candidate_unadmitted":None,
         "source_sha256":None,"highest_quality_verified":False,
         "same_effect_use_scope_verified":False,
         "environment_ready":False,"native_calls":0,"network_calls":0}
    if type(candidates) is not dict or candidates.get("status")!=(
            "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"):
        return out
    build=collected.get("expected_game_build")
    need(candidates.get("game_build")==build and
         candidates.get("simc_revision")==simc_revision and
         all(type(candidates.get(k)) is str and
             season_budget_contract.SHA.fullmatch(candidates[k]) is not None
             for k in ("v221_stage_receipt_sha256",
                       "v230_stage_receipt_sha256",
                       "v230_original_item_data_sha256")),
         "V216_GEM_DBC_ORIGINAL_BUILD_AND_SHA_REQUIRED")
    rows=candidates.get("candidates_unadmitted")
    need(type(rows) is list and
         1<=len(rows)<=simc_item_metadata.MAX_REQUEST_IDS and
         len(rows)==candidates.get("candidate_count"),
         "V216_GEM_DBC_SOURCE_ROWS_DRIFT")
    ids=set();enchant_ids=set()
    for row in rows:
        need(type(row) is dict and
             all(type(row.get(k)) is int for k in (
                 "item_id","gem_property_id","enchant_id","color_mask",
                 "minimum_ilevel","expansion_id","quality","crafting_quality"))
             and row["item_id"]>0 and row["gem_property_id"]>0 and
             row["item_id"] not in ids,
             "V216_GEM_DBC_PHYSICAL_ITEM_ROW_INVALID")
        ids.add(row["item_id"])
        if row["enchant_id"]<=0:
            return {**out,"reason":"GEM_ENCHANT_ID_UNRESOLVED"}
        enchant_ids.add(row["enchant_id"])
    if len(enchant_ids)>128:
        return {**out,"reason":"GEM_DBC_EXACT_ID_BATCH_TOO_LARGE"}
    pinned=collected.get("fresh_pinned_v211_source")
    if not oil_raw_source.has_pinned_dbc(pinned):
        return {**out,"reason":"GEM_PINNED_V275_SOURCE_PENDING"}
    try:
        raw=(_read_dbc or oil_raw_source.from_v275)(
            pinned_source=pinned,stage_root=stage_root,
            game_build=build,simc_revision=simc_revision,
            enchant_ids=enchant_ids)
    except (oil_raw_source.OilSourceBlocked,OSError,ValueError,KeyError) as exc:
        return {**out,"reason":str(exc).split(":",1)[0]}
    by_enchant={v["enchant_id"]:v for v in raw["items"]}
    need(raw.get("game_build")==build and
         raw.get("simc_revision")==simc_revision and
         set(by_enchant)==enchant_ids and
         type(raw.get("source_sha256")) is str and
         season_budget_contract.SHA.fullmatch(raw["source_sha256"]) is not None,
         "V216_GEM_DBC_SEALED_ENCHANT_SOURCE_DRIFT")
    # Keep the full sealed source identity. Only the ordinary selection
    # excludes the explicitly selected physical special; no new scan.
    if excluded_special_gem_id is not None:
        need(type(excluded_special_gem_id) is int and
             excluded_special_gem_id in ids,
             "V818_J_SPECIAL_EXCLUSION_SOURCE_REQUIRED")
    groups={stat:[] for stat in physical_gems.ORDINARY_FOUR_STATS}
    unresolved=0
    eligible_scaled=0
    for row in rows:
        if row["item_id"]==excluded_special_gem_id:
            continue
        original=by_enchant[row["enchant_id"]]
        if not _gem_reference_ilevel_allowed(row,original,target_ilevel):
            continue
        if _gem_scaled_two_stat_source(original):
            eligible_scaled+=1
        vec=original.get("static_CHMV_vector")
        stats=physical_gems.ORDINARY_FOUR_STATS
        if not (original["status"]==oil_raw_source.STATUS and
                type(vec) is dict and set(vec)==set(stats) and
                all(type(v) is int and v>=0 for v in vec.values()) and
                sum(v>0 for v in vec.values())==2):
            unresolved+=1;continue
        positive=[stat for stat in stats if vec[stat]>0]
        if vec[positive[0]]==vec[positive[1]]:
            unresolved+=1;continue
        lead=max(positive,key=lambda stat:vec[stat])
        # This is nominal J selection, not same-effect UI quality pruning.
        groups[lead].append((row,vec))
    if any(not groups[stat] for stat in groups):
        return {**out,"reason":"FOUR_LEADING_CHMV_TYPES_INCOMPLETE",
                "observed_leading_types":[
                    stat for stat in groups if groups[stat]],
                "unresolved_item_count":unresolved,
                "source_sha256":raw["source_sha256"]}
    if eligible_scaled:
        # Four static families alone do not establish the best observed J.
        # The existing shared-DBC fallback compares both numeric origins.
        return {**out,"reason":"GEM_ELIGIBLE_SCALED_COMPARISON_PENDING",
                "source_sha256":raw["source_sha256"],
                "eligible_scaled_item_count":eligible_scaled,
                "unresolved_item_count":unresolved}
    chosen={}
    for lead,observed in groups.items():
        row,vector=max(observed,key=lambda x:_nominal_gem_order(*x))
        chosen[lead]={"item_id":row["item_id"],
                      "raw_nominal_points":sum(vector.values())}
    return {**out,
        "status":"PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED",
        "by_stat":chosen,
        **({"excluded_special_gem_id":excluded_special_gem_id}
           if excluded_special_gem_id is not None else {}),
        "rating_by_id":{str(r["item_id"]):r["raw_nominal_points"]
                        for r in chosen.values()},
        "J_candidate_unadmitted":sum(r["raw_nominal_points"]
                                    for r in chosen.values()),
        "source_sha256":raw["source_sha256"],
        "unresolved_item_count":unresolved,
        "simc_revision":simc_revision,"game_build":build}


def _fresh_match_pinned_dbc_ordinary_j(*, preview, layout, ratings,
                                        link, game_build, simc_revision):
    """Bind v275 static CHMV to the original v221/v271 physical layout.

    This is numeric identity only. Original v230/v232 quality/socket
    ownership and v220/v222 admission remain unchanged.
    """
    need(type(preview) is dict and preview.get("status")==
         "PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED"
         and preview.get("game_build")==game_build
         and preview.get("simc_revision")==simc_revision
         and type(preview.get("source_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preview["source_sha256"]) is not None
         and type(layout) is dict
         and type(link) is dict
         and link.get("same_build_gem_item_join_only") is True
         and link.get("special_gem_item_id")==layout.get("special_gem_id")
         and preview.get("excluded_special_gem_id")==layout.get("special_gem_id")
         and type(link.get("v221_stage_receipt_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             link["v221_stage_receipt_sha256"]) is not None,
         "V216_PINNED_DBC_J_ORIGINAL_SOURCE_REQUIRED")
    special=layout.get("special_gem_id")
    ids=physical_gems.ordinary_four_stat_default(
        observed_by_stat=preview["by_stat"],
        socket_total=layout["socket_total"],special_gem_id=special,need=need)
    four={str(row["item_id"]):row["raw_nominal_points"]
          for row in preview["by_stat"].values()}
    need(ids==layout.get("ordinary_gem_ids") and
         type(ratings) is dict and ratings==four
         and preview.get("rating_by_id")==four
         and preview.get("J_candidate_unadmitted")==
             sum(four.values())
         and link.get("selected_item_ids")==sorted(set(ids)|
             ({special} if special is not None else set())),
         "V216_PINNED_DBC_J_SELECTED_IDS_OR_RATINGS_DRIFT")
    return ids


def _fresh_match_simc_native_ordinary_j(*, preview, layout, ratings,
                                        link, game_build, simc_revision):
    """Bind source-equivalent selected gem IDs to actual sealed SimC samples.

    A selected unmeasured gem NEVER owns another physical item's Native
    receipt. Every inferred stat vector instead records its exact source
    coefficient signature and the item ID of its REAL Native representative.
    """
    need(type(preview) is dict and preview.get("status")==
         "FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED"
         and preview.get("game_build")==game_build
         and preview.get("simc_revision")==simc_revision
         and type(preview.get("source_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preview["source_sha256"]) is not None
         and type(layout) is dict
         and type(link) is dict and
         link.get("same_build_gem_item_join_only") is True
         and link.get("special_gem_item_id")==layout.get("special_gem_id")
         and preview.get("excluded_special_gem_id")==layout.get("special_gem_id")
         and preview.get("v221_stage_receipt_sha256")==
             link.get("v221_stage_receipt_sha256")
         and type(preview.get("v230_stage_receipt_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preview["v230_stage_receipt_sha256"]) is not None
         and type(preview.get("v230_original_item_data_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preview["v230_original_item_data_sha256"]) is not None,
         "V216_NATIVE_J_SOURCE_BUILD_SHA_OR_QUALITY_REQUIRED")
    special=layout.get("special_gem_id")
    ids=physical_gems.ordinary_four_stat_default(
        observed_by_stat=preview["by_stat"],
        socket_total=layout["socket_total"],special_gem_id=special,need=need)
    mapping={str(row["item_id"]):row["raw_nominal_points"]
             for row in preview["by_stat"].values()}
    need(ids==layout.get("ordinary_gem_ids")
         and link.get("selected_item_ids")==sorted(set(ids)|
             ({special} if special is not None else set()))
         and ratings==mapping and preview["rating_by_id"]==mapping
         and preview["J_candidate_unadmitted"]==
             sum(mapping.values()),
         "V216_NATIVE_J_IDS_RATING_VECTOR_DRIFT")
    observed=preview.get("native_observations_unadmitted")
    by_id={row["ordinary_gem_id"]:row for row in (observed or [])
           if type(row) is dict and
           type(row.get("ordinary_gem_id")) is int}
    measured=preview.get("measured_candidate_ids")
    receipts=preview.get("native_case_receipts_by_id")
    samples=preview.get("sample_numeric_signatures_by_item_id")
    proofs=preview.get("selected_numeric_source_proofs_by_item_id")
    need(type(observed) is list and type(measured) is list and
         type(receipts) is dict and type(samples) is dict
         and type(proofs) is dict and
         len(by_id)==len(observed)==len(measured) and
         set(measured)==set(by_id) and measured==sorted(measured)
         and set(receipts)==set(str(i) for i in measured)
         and len(preview.get("source_selected_tier_candidate_ids",[]))==
             preview.get("highest_quality_candidate_count")
         and set(ids)<=set(preview["source_selected_tier_candidate_ids"])
         and (special is None or
              (special not in preview["source_selected_tier_candidate_ids"]
               and special not in measured and str(special) not in samples))
         and set(proofs)==set(mapping)
         and all(type(item) is dict for item in proofs.values()),
         "V216_NATIVE_J_SOURCE_SAMPLE_AND_SELECTED_PROOFS_DRIFT")
    root=None
    for ident in sorted(set(ids)):
        proof=proofs[str(ident)]
        vector=proof.get("resolved_two_secondary_vector")
        sample_id=proof.get("representative_item_id")
        signature=proof.get("source_coefficient_signature")
        numeric_origin=proof.get("numeric_source")
        need(proof.get("item_id")==ident
             and type(vector) is dict
             and set(vector)==set(season_budget_contract.STATS)
             and all(type(v) is int and v>=0 for v in vector.values())
             and sum(v>0 for v in vector.values())==2
             and sum(vector.values())==mapping[str(ident)]
             and type(sample_id) is int and sample_id>0
             # Legacy four-field receipts remain readable; new scaled
             # signatures additionally bind base amounts and use scope.
             and type(signature) is list and len(signature) in (4,10)
             and samples.get(str(sample_id))==signature
             and numeric_origin in (
                 "EXACT_CONTROLLED_SIMC_NATIVE_DELTA",
                 "EXACT_CONTROLLED_SIMC_NATIVE_UNBUFFED_GEAR_DELTA",
                 "EXACT_SAME_BUILD_DBC_STATIC"),
             "V216_NATIVE_J_INFERRED_ITEM_AND_SOURCE_SIGNATURE_DRIFT")
        if numeric_origin=="EXACT_SAME_BUILD_DBC_STATIC":
            # The source DBC was already authenticated by the coordinator.
            # No Native receipts are fabricated for its unscaled fields.
            need(str(sample_id) not in receipts,
                 "V216_NATIVE_J_STATIC_SOURCE_CANNOT_CLAIM_NATIVE")
            continue
        item=by_id.get(sample_id)
        unbuffed=numeric_origin=="EXACT_CONTROLLED_SIMC_NATIVE_UNBUFFED_GEAR_DELTA"
        vector_field=("simc_unbuffed_gear_two_stat_vector_unadmitted"
                      if unbuffed else "simc_effective_two_stat_vector_unadmitted")
        need(type(item) is dict and item.get("status")==
             "SIMC_ORDINARY_GEM_TWO_STAT_OBSERVED_UNADMITTED"
             and (not unbuffed or item.get("simc_unbuffed_gear_rating_source")==
                  "V046_JSON2_RESOLVED_ITEM_STATIC_CHMV")
             and type(item.get(vector_field)) is dict
             and sorted(v for v in item[vector_field].values()
                 if v>0)==sorted(v for v in vector.values() if v>0)
             and type(item.get("observed")) is dict
             and item["observed"].get("source")==
                 "SIMC_JSON2_ACTUAL_GEM_ID_AND_BUFFED_STATS"
             and type(item.get("native_case_receipts")) is list
             and len(item["native_case_receipts"])==2
             and receipts.get(str(sample_id))==
                 item["native_case_receipts"],
             "V216_NATIVE_J_SOURCE_REPRESENTATIVE_RATING_OR_ID_DRIFT")
        for variant,receipt in zip(("baseline","active"),
                                    item["native_case_receipts"]):
            file=pathlib.Path(receipt.get("receipt_path","")).resolve()
            parent=file.parent.parent
            if root is None:root=parent
            need(file.name=="receipt.json" and file.is_file()
                 and not file.is_symlink() and
                 root.name=="source" and root.is_dir()
                 and not root.is_symlink() and parent==root
                 and file.parent.name.startswith("v278_"+variant+"_")
                 and type(receipt.get("receipt_sha256")) is str
                 and season_budget_contract.SHA.fullmatch(
                     receipt["receipt_sha256"]) is not None
                 and native_effect_pair.file_sha(file)==
                     receipt["receipt_sha256"],
                 "V216_NATIVE_J_SEALED_RECEIPT_SHA_DRIFT")
            sealed=json.loads(file.read_text("utf8"))
            native=file.parent/"native.json"
            identity=sealed.get("identity") or {}
            need(sealed.get("status")=="NATIVE_JSON2_CAPTURED"
                 and identity.get("variant")==variant
                 and identity.get("simc_revision")==simc_revision
                 and identity.get("binary_sha256")==item.get("binary_sha256")
                 and identity.get("source_profile_sha256")==
                     item.get("source_profile_sha256")
                 and type(sealed.get("native_json2_sha256")) is str
                 and season_budget_contract.SHA.fullmatch(
                     sealed["native_json2_sha256"]) is not None
                 and native.is_file() and not native.is_symlink()
                 and native_effect_pair.file_sha(native)==
                     sealed["native_json2_sha256"],
                 "V216_NATIVE_J_EXACT_SIMC_JSON2_SOURCE_DRIFT")
    return ids


def _gem_measurement_source_dominates(a,b):
    """Conservative shortlist reduction, not a UI/effect equivalence proof.

    Only compare component ordering within the same known source scope
    and numeric representation. Never compare coefficient sums between
    scaling IDs, or use rarity/item level/name as evidence of strength.
    """
    scope=("lead","partner","color_mask","expansion_id",
           "quality","numeric_kind")
    bounds=("source_min_ilevel","source_max_ilevel")
    if (any(k not in a or k not in b or a[k]!=b[k] for k in scope)
            or any(k not in a["source"] or k not in b["source"] or
                   a["source"][k]!=b["source"][k] for k in bounds)):
        return False
    if a["numeric_kind"]=="SIMC_SCALED":
        sa=a["source"]["unresolved_simc_scaled_static_stats"]
        sb=b["source"]["unresolved_simc_scaled_static_stats"]
        for stat in (a["lead"],a["partner"]):
            if (sa[stat]["simc_scaling_id"]!=sb[stat]["simc_scaling_id"]
                    or "dbc_base_amount" not in sa[stat]
                    or "dbc_base_amount" not in sb[stat]
                    or sa[stat]["dbc_base_amount"]!=sb[stat]["dbc_base_amount"]):
                return False
        va=[sa[s]["simc_coefficient"] for s in (a["lead"],a["partner"])]
        vb=[sb[s]["simc_coefficient"] for s in (b["lead"],b["partner"])]
    else:
        va=[a["source"]["static_CHMV_vector"][s] for s in (a["lead"],a["partner"])]
        vb=[b["source"]["static_CHMV_vector"][s] for s in (b["lead"],b["partner"])]
    return all(x>=y for x,y in zip(va,vb)) and any(x>y for x,y in zip(va,vb))


def _fresh_two_stat_gem_named_tier_measurement_plan(*, rows, by_enchant,
                                                    target_ilevel=None):
    """Plan minimal exact-SimC gem measurements from existing v230/v296 data.

    Names retain tier diagnostics and inner calibration ranks, not numeric
    priority. Keep incomparable source tiers and deduplicate numeric samples.
    Never freeze the number of tiers or ranks to 2 or 3.
    Same scaled numeric signature binds SimC scaling ID, BOTH source
    coefficients and base amounts (modulo stat orientation), and known
    item-level applicability. This is an inference contract,
    not an item-mechanics simulator or a fabricated per-item Native receipt.
    """
    stats=season_budget_contract.STATS
    by_direction={}
    unresolved=[]
    for row in rows:
        source=by_enchant.get(row["enchant_id"])
        if type(source) is not dict:
            unresolved.append(row["item_id"]);continue
        if not _gem_reference_ilevel_allowed(row,source,target_ilevel):
            continue
        reasons=set(source.get("source_reason_codes") or [])
        if reasons & {"NOT_A_PURE_STATIC_CHMV_COMPONENT",
                      "NO_STATIC_CHMV_COMPONENT",
                      "REQUIRED_PROFESSION_CONDITION_PENDING"}:
            continue
        name=row.get("item_name")
        level=row.get("item_ilevel_unscaled")
        if not (type(name) is str and name.strip() and
                type(level) is int and level>=0):
            return {"status":"PENDING",
                    "reason":"V230_GEM_NAMED_TIER_FIELDS_PENDING"}
        scaled=source.get("unresolved_simc_scaled_static_stats") or {}
        static=source.get("static_CHMV_vector") or {}
        if scaled:
            if not _gem_scaled_two_stat_source(source):
                continue
            props={stat:float(val["simc_coefficient"])
                   for stat,val in scaled.items()}
            ids={val["simc_scaling_id"] for val in scaled.values()}
            kind="SIMC_SCALED"
            main=max(props,key=props.get)
            partner=next(stat for stat in props if stat!=main)
            # Scope and base amounts must not disappear when samples are
            # shared. Incomplete legacy inputs can still be measured, but
            # cannot share a new inferred numeric observation across IDs.
            base_minor=scaled[partner].get("dbc_base_amount")
            base_major=scaled[main].get("dbc_base_amount")
            # Preserve the 10-field receipt format; the old descriptor
            # slot is neutral, not a claimed minimum item level. It must
            # not split identical coefficients across gem colors.
            scope=(0,source.get("source_min_ilevel"),
                   source.get("source_max_ilevel"))
            known=all(type(v) is int for v in
                      (base_minor,base_major,*scope))
            signature=(kind,next(iter(ids)),props[partner],props[main],
                       *(v if type(v) is int else -1 for v in
                         (base_minor,base_major,*scope)),
                       0 if known else row["item_id"])
            score=sum(props.values())
        else:
            positive={stat:value for stat,value in static.items()
                      if stat in stats and type(value) is int and value>0}
            if len(positive)!=2 or len(set(positive.values()))!=2:
                continue
            kind="SIMC_STATIC"
            signature=(kind,0,*sorted(positive.values()))
            main=max(positive,key=positive.get)
            partner=next(stat for stat in positive if stat!=main)
            score=sum(positive.values())
        item={**row,"lead":main,"partner":partner,"source":source,
              "signature":signature,"numeric_kind":kind,
              "source_strength":score}
        by_direction.setdefault((main,partner),{}).setdefault(
            name,[]).append(item)
    if not by_direction:
        return {"status":"PENDING",
                "reason":"NO_SOURCE_DEFINED_TWO_STAT_NAMED_GEMS",
                "unresolved_item_ids":unresolved}
    chosen=[];tier_proofs=[]
    for (lead,partner),by_name in sorted(by_direction.items()):
        ranked=[]
        for name,items in by_name.items():
            # Inner crafting ranks can legitimately have DIFFERENT
            # physical ItemIDs AND different item levels under one name.
            # A name identifies the outer item tier, not a fixed item level.
            levels=[item["item_ilevel_unscaled"] for item in items]
            qualities=[item["quality"] for item in items]
            strengths=[item["source_strength"] for item in items]
            ranked.append({
                "name":name,"items":items,
                "item_ilevel":max(levels),
                "minimum_item_ilevel":min(levels),
                "item_quality":max(qualities),
                "minimum_item_quality":min(qualities),
                "minimum_strength":min(strengths),
                "maximum_strength":max(strengths),
                "crafting_quality_steps":sorted({
                    item["crafting_quality"] for item in items})})
        # Names are diagnostic groupings, never proof of superiority.
        # Preserve an entire named tier unless every row is covered by
        # a strictly stronger row of another tier within the same numeric
        # and known applicability scope. Keep inner ranks for calibration.
        for tier in ranked:
            competitors=[item for other in ranked if other is not tier
                         for item in other["items"]]
            if all(any(_gem_measurement_source_dominates(other,item)
                       for other in competitors) for item in tier["items"]):
                continue
            chosen.extend(tier["items"])
            tier_proofs.append({
                "leading_stat":lead,"partner_stat":partner,
                "selected_name":tier["name"],
                "item_ilevel":tier["item_ilevel"],
                "minimum_item_ilevel":tier["minimum_item_ilevel"],
                "item_quality":tier["item_quality"],
                "internal_crafting_qualities":
                    tier["crafting_quality_steps"],
                "other_named_tier_count":len(ranked)-1,
                "tier_count":len(ranked)})
    # Each matching source numeric signature needs at most ONE SimC pair.
    # Stat orientation may be permuted; different base or scope cannot share.
    by_signature={}
    for item in chosen:
        by_signature.setdefault(item["signature"],[]).append(item)
    sample=[min(group,key=lambda item:item["item_id"])
            for _,group in sorted(by_signature.items())]
    return {
        "status":"NAMED_TIER_AND_INNER_QUALITY_PLAN_UNADMITTED",
        "selected_tier_candidate_count":len(chosen),
        "selected_tier_candidates":sorted(chosen,key=lambda r:r["item_id"]),
        "sample_items":sorted(sample,key=lambda r:r["item_id"]),
        "sample_count":len(sample),
        "numeric_signature_count":len(by_signature),
        "observed_direction_count":len(by_direction),
        "observed_tier_structure":tier_proofs,
        "unresolved_item_ids":unresolved}


def _nominal_gem_order(item,vector):
    """Default numeric J order shared by static and measured sources."""
    return (sum(vector.values()),item["crafting_quality"],-item["item_id"])


def _default_measured_ordinary_gems(*,items,proofs):
    """One nominal CHMV representative per leading stat, not UI pruning.

    Every already resolved candidate in the measured tier is considered.
    Compare actual total rating first, consistent with the raw v268
    representative policy; craft rank only breaks equal-total ties. Distinct
    partners, tradeoffs and use conditions are not certified equivalent.
    """
    groups={stat:[] for stat in season_budget_contract.STATS}
    for item in items:
        vector=proofs[str(item["item_id"])]["resolved_two_secondary_vector"]
        groups[item["lead"]].append((item,vector))
    if any(not group for group in groups.values()):
        return None
    selected={}
    for lead,options in groups.items():
        item,vector=max(options,key=lambda pair:_nominal_gem_order(*pair))
        selected[lead]={"item_id":item["item_id"],
                        "raw_nominal_points":sum(vector.values())}
    return selected


def _fresh_four_stat_simc_observed_j_preview(*, candidates, collected,
                                             stage_root, binary, simc_revision,
                                             native_G_status,_read_dbc=None,
                                             target_ilevel=None,excluded_special_gem_id=None):
    """One original v278 Native pair per DISTINCT same-season scale signature.

    Do not require exactly four effects: CH/CM/CV, HC/HM/HV, MC/MH/MV,
    VC/VH/VM may have many different names and internal quality ranks.
    Reuse actual SimC rating for the exact same scaling ID/coefficient
    signature, mapping major/minor to the other CHMV stat kinds. Inferred
    item IDs are NEVER represented as independently Native-measured.
    """
    pending={"status":"FOUR_STAT_GEM_NATIVE_SOURCE_PENDING",
             "by_stat":None,"rating_by_id":None,
             "J_candidate_unadmitted":None,
             "native_observations_unadmitted":[],
             "native_measurement_automatically_allowed":False,
             "highest_quality_verified":False,
             "same_effect_use_scope_verified":False,
             "game_socket_legality_verified":False,
             "environment_ready":False,"new_native_calls":0,
             "network_calls":0}
    if (type(candidates) is not dict or candidates.get("status")!=
            "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"):
        return pending
    build=collected.get("expected_game_build")
    need(candidates.get("game_build")==build and
         candidates.get("simc_revision")==simc_revision and
         all(type(candidates.get(k)) is str and
             season_budget_contract.SHA.fullmatch(candidates[k]) is not None
             for k in ("v221_stage_receipt_sha256",
                       "v230_stage_receipt_sha256",
                       "v230_original_item_data_sha256")),
         "V216_GEM_FOUR_FAMILY_SOURCE_IDENTITY_DRIFT")
    rows=candidates.get("candidates_unadmitted")
    need(type(rows) is list and
         1<=len(rows)<=simc_item_metadata.MAX_REQUEST_IDS and
         len(rows)==candidates.get("candidate_count"),
         "V216_GEM_FOUR_FAMILY_SOURCE_ROWS_DRIFT")
    ids=set();enchant_ids=set()
    for row in rows:
        need(type(row) is dict and
             all(type(row.get(k)) is int for k in (
                "item_id","enchant_id","gem_property_id","color_mask",
                "minimum_ilevel","expansion_id","quality","crafting_quality"))
             and row["item_id"]>0 and row["gem_property_id"]>0
             and row["item_id"] not in ids,
             "V216_GEM_FOUR_FAMILY_ITEM_SOURCE_DRIFT")
        ids.add(row["item_id"])
        if row["enchant_id"]>0:
            enchant_ids.add(row["enchant_id"])
    if not enchant_ids or len(enchant_ids)>128:
        return {**pending,"reason":"GEM_NATIVE_DBC_EXACT_ENCHANT_IDS_PENDING"}
    pinned=collected.get("fresh_pinned_v211_source")
    if not oil_raw_source.has_pinned_dbc(pinned):
        return {**pending,"reason":"GEM_NATIVE_EXACT_PINNED_DBC_PENDING"}
    try:
        raw=(_read_dbc or oil_raw_source.from_v275)(
            pinned_source=pinned,stage_root=stage_root,
            game_build=build,simc_revision=simc_revision,
            enchant_ids=enchant_ids)
    except (oil_raw_source.OilSourceBlocked,OSError,ValueError,KeyError) as exc:
        return {**pending,"reason":str(exc).split(":",1)[0]}
    by_enchant={item["enchant_id"]:item for item in raw["items"]}
    need(raw.get("game_build")==build and
         raw.get("simc_revision")==simc_revision and
         set(by_enchant)==enchant_ids and
         type(raw.get("source_sha256")) is str and
         season_budget_contract.SHA.fullmatch(raw["source_sha256"]) is not None,
         "V216_GEM_NATIVE_SEALED_DBC_SOURCE_DRIFT")
    if excluded_special_gem_id is not None:
        need(type(excluded_special_gem_id) is int and
             excluded_special_gem_id in ids,
             "V818_J_SPECIAL_EXCLUSION_SOURCE_REQUIRED")
    plan=_fresh_two_stat_gem_named_tier_measurement_plan(
        rows=[r for r in rows if r["item_id"]!=excluded_special_gem_id],
        by_enchant=by_enchant,target_ilevel=target_ilevel)
    if plan["status"]!="NAMED_TIER_AND_INNER_QUALITY_PLAN_UNADMITTED":
        return {**pending,"reason":plan["reason"],
                "tier_source_status":plan["status"],
                "source_sha256":raw["source_sha256"]}
    # No fixed 2/3 crafting quality count; measured count depends on the
    # distinct numeric scaling signatures of the actual selected tier.
    scaled_count=sum(row["numeric_kind"]=="SIMC_SCALED"
                     for row in plan["sample_items"])
    mixed=0<scaled_count<len(plan["sample_items"])
    if not plan["sample_items"] or scaled_count>24:
        return {**pending,"reason":"GEM_SOURCE_SCALING_SAMPLE_BUDGET_PENDING",
                "sample_count":plan["sample_count"],
                "selected_tier_candidate_count":
                    plan["selected_tier_candidate_count"],
                "source_sha256":raw["source_sha256"]}
    profile=collected.get("fresh_one_spec_physical_G_probe") or {}
    path=profile.get("profile_path")
    if binary is None or path is None or native_G_status!=(
            "G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"):
        return {**pending,
                "reason":"VERIFIED_G_PROBE_PROFILE_AND_NATIVE_REQUIRED",
                "sample_count":plan["sample_count"],
                "source_sha256":raw["source_sha256"]}
    source_profile=pathlib.Path(path).resolve()
    root=pathlib.Path(stage_root).resolve()
    need(source_profile.is_relative_to(root) and
         source_profile.is_file() and not source_profile.is_symlink(),
         "V216_GEM_FOUR_FAMILY_NATIVE_PROFILE_STAGE_DRIFT")
    profile_text=source_profile.read_text(encoding="utf8")
    slot=("neck" if any(line.startswith("neck=")
                      for line in profile_text.splitlines()) else "head")
    observed=[];numeric_by_signature={};receipts={};calls=0
    scaled_samples=[]
    stats=season_budget_contract.STATS
    def usable(measurement,candidate,*,unbuffed):
        prefix=("simc_unbuffed_gear_two_stat_" if unbuffed else
                "simc_effective_two_stat_")
        vector=measurement.get(prefix+"vector_unadmitted")
        return (type(vector) is dict and set(vector)==set(stats)
                and all(type(value) is int and value>=0
                        for value in vector.values())
                and sum(value>0 for value in vector.values())==2
                and type(measurement.get(prefix+"rating_unadmitted")) is int
                and measurement[prefix+"rating_unadmitted"]==sum(vector.values())
                and vector[candidate["lead"]]>vector[candidate["partner"]]>0
                and (not unbuffed or measurement.get(
                    "simc_unbuffed_gear_rating_source")==
                        "V046_JSON2_RESOLVED_ITEM_STATIC_CHMV"))
    for row in plan["sample_items"]:
        signature=row["signature"]
        if row["numeric_kind"]=="SIMC_STATIC":
            # The original pinned DBC supplied exact unscaled values.
            # No corresponding Native receipt is created or pretended.
            vector=row["source"]["static_CHMV_vector"]
            sample={"item_id":row["item_id"],"signature":signature,
                    "major_rating":vector[row["lead"]],
                    "minor_rating":vector[row["partner"]],
                    "numeric_source":"EXACT_SAME_BUILD_DBC_STATIC"}
        else:
            try:
                measured=native_effect_pair.measure_ordinary_gem(
                    stage_root=stage_root,source_profile_path=source_profile,
                    binary=binary,simc_revision=simc_revision,
                    ordinary_gem_id=row["item_id"],slot=slot)
            except (native_effect_pair.NativePairBlocked,
                    simc_snapshot_delta.SnapshotBlocked,
                    OSError,ValueError) as exc:
                return {**pending,
                        "reason":str(exc).split(":",1)[0],
                        "new_native_calls":calls,
                        "native_observations_unadmitted":observed}
            calls+=measured["new_native_calls"]
            observed.append(measured)
            scaled_samples.append((row,measured))
            # Keep the original failure-short-circuit; no subsequent
            # candidate Native calls after a failed observation.
            if (measured.get("status")!=
                    "SIMC_ORDINARY_GEM_TWO_STAT_OBSERVED_UNADMITTED"
                    or type(measured.get("observed")) is not dict
                    or measured["observed"].get("source")!=
                        "SIMC_JSON2_ACTUAL_GEM_ID_AND_BUFFED_STATS"):
                return {**pending,"reason":measured.get("status",
                            "SIMC_GEM_NUMERIC_OR_DIRECTION_PENDING"),
                        "new_native_calls":calls,
                        "native_observations_unadmitted":observed}
            raw_ok=usable(measured,row,unbuffed=True)
            effective_ok=usable(measured,row,unbuffed=False)
            if mixed and not raw_ok:
                return {**pending,"reason":"GEM_MIXED_UNBUFFED_RATING_PENDING",
                        "new_native_calls":calls,
                        "native_observations_unadmitted":observed}
            if not raw_ok and not effective_ok:
                return {**pending,"reason":"SIMC_GEM_NUMERIC_OR_DIRECTION_PENDING",
                        "new_native_calls":calls,
                        "native_observations_unadmitted":observed}
            receipts[str(row["item_id"])]=list(measured["native_case_receipts"])
            continue
        numeric_by_signature[signature]=sample
    # Prefer one consistent unbuffed basis for ALL scaled candidates when
    # available. Preserve historical pure-scaled effective-only behavior
    # without calling it unbuffed; never mix raw with buffed candidates.
    use_unbuffed=bool(scaled_samples) and all(
        usable(measured,row,unbuffed=True) for row,measured in scaled_samples)
    if scaled_samples and not use_unbuffed and not all(
            usable(measured,row,unbuffed=False) for row,measured in scaled_samples):
        return {**pending,"reason":"GEM_COMMON_NUMERIC_BASIS_PENDING",
                "new_native_calls":calls,
                "native_observations_unadmitted":observed}
    for row,measured in scaled_samples:
        vector=measured[
            "simc_unbuffed_gear_two_stat_vector_unadmitted" if use_unbuffed
            else "simc_effective_two_stat_vector_unadmitted"]
        signature=row["signature"]
        numeric_by_signature[signature]={
            "item_id":row["item_id"],"signature":signature,
            "major_rating":vector[row["lead"]],
            "minor_rating":vector[row["partner"]],
            "numeric_source":(
                "EXACT_CONTROLLED_SIMC_NATIVE_UNBUFFED_GEAR_DELTA"
                if use_unbuffed else "EXACT_CONTROLLED_SIMC_NATIVE_DELTA")}
    # Confirm exact scaling SOURCE equivalence for every inferred item.
    # This never claims an unseen item's own SimC Native was executed.
    proofs={}
    for item in plan["selected_tier_candidates"]:
        sample=numeric_by_signature[item["signature"]]
        vector={stat:0 for stat in stats}
        vector[item["lead"]]=sample["major_rating"]
        vector[item["partner"]]=sample["minor_rating"]
        proof={
            "item_id":item["item_id"],
            "representative_item_id":sample["item_id"],
            "numeric_source":sample["numeric_source"],
            "source_coefficient_signature":list(item["signature"]),
            "resolved_two_secondary_vector":vector,
            "item_name":item["item_name"],
            "item_ilevel_unscaled":item["item_ilevel_unscaled"],
            "item_quality":item["quality"],
            "crafting_quality":item["crafting_quality"],
            "source_enchant_id":item["enchant_id"],
            "same_signature_not_independently_native_measured":
                item["item_id"]!=sample["item_id"]}
        proofs[str(item["item_id"])]=proof
    selected=_default_measured_ordinary_gems(
        items=plan["selected_tier_candidates"],proofs=proofs)
    if selected is None:
        return {**pending,
                "reason":"GEM_FOUR_LEADING_STATS_NOT_FOUND_IN_SOURCE",
                "new_native_calls":calls,
                "native_observations_unadmitted":observed}
    chosen_ids={v["item_id"] for v in selected.values()}
    selected_proofs={str(i):proofs[str(i)] for i in sorted(chosen_ids)}
    return {**pending,
        "status":"FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED",
        "game_build":build,"simc_revision":simc_revision,
        "source_sha256":raw["source_sha256"],
        "v221_stage_receipt_sha256":candidates["v221_stage_receipt_sha256"],
        "v230_stage_receipt_sha256":candidates["v230_stage_receipt_sha256"],
        "v230_original_item_data_sha256":
            candidates["v230_original_item_data_sha256"],
        "source_effect_family_count":plan["observed_direction_count"],
        "highest_quality_candidate_count":
            plan["selected_tier_candidate_count"],
        "numeric_signature_count":plan["numeric_signature_count"],
        "numeric_rating_basis":(
            "UNBUFFED_DBC_AND_OR_RESOLVED_GEAR" if use_unbuffed or not scaled_samples
            else "LEGACY_PURE_SCALED_EFFECTIVE_ONLY"),
        "source_named_tier_structure":plan["observed_tier_structure"],
        "source_selected_tier_candidate_ids":[
            r["item_id"] for r in plan["selected_tier_candidates"]],
        "measured_candidate_ids":sorted(
            item["item_id"] for item in plan["sample_items"]
            if item["numeric_kind"]=="SIMC_SCALED"),
        "native_case_receipts_by_id":receipts,
        "sample_numeric_signatures_by_item_id":{
            str(row["item_id"]):list(row["signature"])
            for row in plan["sample_items"]},
        "selected_numeric_source_proofs_by_item_id":selected_proofs,
        "by_stat":selected,
        **({"excluded_special_gem_id":excluded_special_gem_id}
           if excluded_special_gem_id is not None else {}),
        "rating_by_id":{str(v["item_id"]):v["raw_nominal_points"]
                        for v in selected.values()},
        "J_candidate_unadmitted":sum(
            v["raw_nominal_points"] for v in selected.values()),
        "native_observations_unadmitted":observed,
        "native_measurement_automatically_allowed":True,
        "new_native_calls":calls}


def _selected_gem_quality_policy_A_preview(*, source_catalog,
                                           source_item_link, gem_enchant,
                                           ordinary_gem_ids):
    """Reuse original v221/v266/v230 comparable-effect observations.

    The best OBSERVED comparable secondary-stat vector suffices for the
    quality preference; no exhaustive market scan or separate use-condition
    certificate is required. Exact source/slot and four v220 proof families
    still control final admission, not this source-only grouping.
    """
    properties=source_item_link.get(
        "selected_gem_property_records_unadmitted")
    if properties is None:
        return {"status":"SELECTED_GEM_PROPERTY_SOURCE_PENDING",
                "per_item_policy_A_source_only":[],
                "quality_source_groups_unadmitted":[],
                "automatically_eligible":0,
                "user_selectable":False,"environment_ready":False}
    need(type(properties) is list and
         len(properties)==len(source_item_link["selected_item_ids"]) and
         [r.get("item_id") for r in properties]==
             source_item_link["selected_item_ids"],
         "V216_GEM_POLICY_A_PROPERTIES_IDENTITY_DRIFT")
    ordinary=set(ordinary_gem_ids)
    vectors=gem_enchant.get(
        "selected_gem_raw_CHMV_vectors_by_id_unadmitted") or {}
    need(type(vectors) is dict and len(vectors)<=64 and
         set(vectors)<=set(map(str,ordinary)),
         "V216_GEM_RAW_CHMV_VECTOR_SCOPE_DRIFT")
    quality=source_item_link.get(
        "selected_simc_gem_quality_source_unadmitted")
    metadata={}
    if type(quality) is dict and quality.get(
            "quality_source_authenticated") is True:
        need(quality.get("game_build")==source_catalog["game_build"]
             and quality.get("simc_revision")==source_catalog["simc_revision"]
             and quality.get("selected_item_ids")==
                 source_item_link["selected_item_ids"],
             "V216_GEM_QUALITY_SOURCE_BUILD_DRIFT")
        metadata={r["item_id"]:r
                  for r in quality["selected_item_quality_unadmitted"]}
        need(len(metadata)==len(properties),
             "V216_GEM_QUALITY_SOURCE_ITEM_COUNT_DRIFT")
    per_item=[]
    eligible_count=0
    source_groups={}
    for prop in properties:
        item_id=prop["item_id"]
        candidate=auto_admission.candidate_from_source_gem(
            source_catalog,prop)
        identity=auto_admission._identity(candidate)
        evidence={
            "v221_stage_receipt_sha256":
                source_item_link["v221_stage_receipt_sha256"],
            "v266_enchant_source_sha256":
                source_item_link["enchant_source_sha256"],
            "v221_exact_gem_property":prop}
        proof={"source_relation":{
            "identity":identity,
            "status":"EXACT_SOURCE_RELATION_VERIFIED",
            "evidence_sha256":digest(canonical(evidence).encode("utf8"))}}
        decision=auto_admission.decide(candidate,proof)
        eligible_count+=int(decision["eligible"])
        per_item.append({
            "item_id":item_id,"candidate":candidate,
            "source_relation_evidence_sha256":
                proof["source_relation"]["evidence_sha256"],
            "decision":decision,"user_selectable":False})
        if item_id not in ordinary or item_id not in metadata:
            continue
        row=metadata[item_id]
        # Compare exact source identities. The historical minimum_ilevel
        # key is gem desc_id, not evidence of a use restriction.
        # Retain its value for source identity, not an applicability gate.
        key=(prop["enchant_id"],prop["color_mask"],
             prop["expansion_id"],row["quality"],
             row["class_id"],row["subclass_id"],prop["minimum_ilevel"])
        if prop["enchant_id"]>0 and prop["color_mask"]>0:
            source_groups.setdefault(key,[]).append({
                "item_id":item_id,
                "crafting_quality":row["crafting_quality"],
                "raw_CHMV_vector_unadmitted":vectors.get(str(item_id))})
    groups=[]
    for key,items in sorted(source_groups.items()):
        if len(items)<2:
            continue
        ranked=sorted(items,key=lambda x:(
            -x["crafting_quality"],x["item_id"]))
        raw=[x["raw_CHMV_vector_unadmitted"] for x in ranked]
        numeric=(all(type(x) is dict and
                     set(x)==set(season_budget_contract.STATS) and
                     all(type(v) is int and v>=0 for v in x.values())
                     and any(x.values()) for x in raw))
        same_vector=(numeric and all(x==raw[0] for x in raw[1:]))
        # Compare EFFECT rating, not quality labels. A top candidate must
        # dominate every observed 4-stat vector of the same stat-kind set.
        # Ties use the documented craft rank, then stable physical item ID.
        strongest=(max(ranked,key=lambda x:(
            sum(x["raw_CHMV_vector_unadmitted"].values())
            if type(x["raw_CHMV_vector_unadmitted"]) is dict else -1,
            x["crafting_quality"],-x["item_id"])) if numeric else None)
        top_vector=(strongest["raw_CHMV_vector_unadmitted"]
                    if strongest is not None else None)
        comparable=(numeric and all(
            {k for k,v in vec.items() if v>0}==
            {k for k,v in raw[0].items() if v>0} for vec in raw)
            and all(all(top_vector[k]>=vec[k]
                        for k in season_budget_contract.STATS)
                    for vec in raw))
        observed_top=strongest["item_id"] if comparable else None
        groups.append({
            "enchant_id":key[0],
            "same_v221_color_expansion_and_v230_class_source":True,
            "gem_description_id_source_only":key[6],
            "observed_item_ids":[r["item_id"] for r in ranked],
            "observed_crafting_quality_ranks":[
                r["crafting_quality"] for r in ranked],
            "same_raw_four_stat_vector_source_only":bool(same_vector),
            "observed_effect_vectors_comparable_source_only":bool(comparable),
            "highest_observed_quality_item_id_unadmitted":observed_top,
            "highest_observed_effect_item_id_source_only":observed_top,
            "observed_strongest_effect_sufficient_quality_policy":bool(comparable),
            "actual_same_effect_and_use_conditions_verified":False,
            "all_available_quality_ranks_verified":False,
            "quality_filtered_user_options":False})
    return {
        "schema":"v216_selected_gem_quality_policy_A_preview_v1",
        "status":"SELECTED_GEM_SOURCE_RELATION_AND_QUALITY_UNADMITTED",
        "game_build":source_catalog["game_build"],
        "simc_revision":source_catalog["simc_revision"],
        "per_item_policy_A_source_only":per_item,
        "quality_source_groups_unadmitted":groups,
        "automatically_eligible":eligible_count,
        "source_relation_only":True,
        "highest_quality_verified":False,
        "actual_game_socket_verified":False,
        "user_selectable":False,"environment_ready":False,
        "native_calls":0,"network_calls":0}


def _reuse_observed_G_native_receipts(*, catalog, receipt_paths_by_ilevel):
    """Read v234's already-computed G once, no Native rerun or new verifier.

    This is a source-bound NUMERIC input, not item-eligibility certification.
    Even a well-formed observed native receipt must not imply environment READY.
    """
    need(type(receipt_paths_by_ilevel) is dict and
         1 <= len(receipt_paths_by_ilevel) <= 200 and
         all(type(k) is int and k > 0 for k in receipt_paths_by_ilevel),
         "V216_G_NATIVE_MEASURED_LEVELS_REQUIRED")
    result={}
    for level,path in sorted(receipt_paths_by_ilevel.items()):
        try:
            file=pathlib.Path(path)
            need(file.is_file() and not file.is_symlink() and
                 0 < file.stat().st_size <= MAX_RECEIPT_BYTES,
                 "V216_G_NATIVE_OBSERVATION_RECEIPT_FILE_INVALID")
            raw=file.read_bytes()
            need(0 < len(raw) <= MAX_RECEIPT_BYTES,
                 "V216_G_NATIVE_OBSERVATION_RECEIPT_TOO_LARGE")
            receipt=json.loads(raw)
            need(type(receipt) is dict and
                 type(receipt.get("observed_G")) is dict,
                 "V216_G_NATIVE_OBSERVED_OBJECT_REQUIRED")
            observed=receipt["observed_G"]
            original={k:v for k,v in observed.items() if k!="receipt_sha256"}
            expected_sha=digest(canonical(original).encode("utf8"))
            need(type(receipt.get("identity")) is dict and
                 observed.get("schema")==
                     "v234_one_source_only_physical_native_G_observation_v1"
                 and receipt.get("status")==
                     "PASS_NATIVE_PHYSICAL_G_OBSERVED_NOT_SEASON_APPROVED"
                 and receipt.get("native_returncode")==0
                 and receipt.get("new_native_calls")==1
                 and receipt.get("environment_ready") is False
                 and type(observed) is dict
                 and observed.get("receipt_sha256")==expected_sha
                 and observed.get("source_simc_revision")==
                     catalog["simc_revision"]
                 and observed.get(
                     "game_build_from_source_not_independently_binary_attested")==
                     catalog["game_build"]
                 and observed.get("target_ilevel")==level
                 and receipt.get("identity",{}).get("source_game_build")==
                     catalog["game_build"]
                 and receipt.get("native_json2_sha256")==
                     observed.get("native_json2_sha256")
                 and observed.get("full_G_approved") is False
                 and observed.get("environment_ready") is False,
                 "V216_G_NATIVE_OBSERVATION_IDENTITY_DRIFT")
            rounded=season_budget_contract.standardize_representative_G(
                observed_G_total=observed["observed_G_total"],
                target_ilevel=level,
                source_observation_sha256=observed["native_json2_sha256"])
            need(observed.get("standardized_G_preview_unapproved")==rounded,
                 "V216_G_NATIVE_ROUNDING_RECEIPT_DRIFT")
        except (OSError,TypeError,ValueError,KeyError,
                season_budget_contract.SeasonBudgetBlocked) as exc:
            raise EnvironmentBuildBlocked(
                "V216_EXISTING_G_NATIVE_RECEIPT_INVALID:" + str(exc)) from exc
        result[level]={
            "target_ilevel":level,
            "native_receipt_sha256":digest(raw),
            "native_json2_sha256":observed["native_json2_sha256"],
            "source_profile_receipt_sha256":
                observed["source_profile_receipt_sha256"],
            "source_candidate_receipt_sha256":
                observed.get("source_candidate_receipt_sha256"),
            "class":observed.get("class"),"spec":observed.get("spec"),
            "standardization":rounded,
            # The existing v232 plain/primary/weapon proof plus v234 Native
            # static observation is enough to use the numeric G reference.
            # Active-season acquisition remains a SEPARATE diagnostic.
            "generic_G_numeric_reference_usable":(
                observed.get("generic_G_numeric_reference_usable") is True
                and observed.get(
                    "generic_G_current_season_membership_required") is False),
            "generic_G_standard_rating":(
                rounded["standardized_G"]
                if observed.get("generic_G_numeric_reference_usable") is True
                and observed.get(
                    "generic_G_current_season_membership_required") is False
                else None),
            "current_season_acquisition_required_for_G":False,
            "source_selection_status":"OBSERVED_PHYSICAL_NOT_SEASON_ADMITTED",
        }
    return result


def _existing_simc_native_effect_snapshot(*, candidate, simc_revision):
    """Read two existing SimC JSON2 outputs, not a second effects engine.

    No Native execution, automatic F/O/J admission, or session mutation.
    v198 already established matched precombat rating deltas for enchants.
    """
    need(type(candidate) is dict and
         set(candidate)=={
             "source_profile_path","kind","token",
             "baseline_json2_path","active_json2_path","binary_sha256"},
         "V216_SIMC_EFFECT_PAIR_INTERNAL_INPUT_REQUIRED")
    try:
        paths={key:pathlib.Path(candidate[key]) for key in (
            "source_profile_path","baseline_json2_path",
            "active_json2_path")}
        need(all(p.is_file() and not p.is_symlink() and
                 0<p.stat().st_size<=(
                     4_000_000 if k=="source_profile_path"
                     else simc_snapshot_delta.MAX_JSON)
                 for k,p in paths.items()),
             "V216_SIMC_EFFECT_PAIR_SOURCE_FILES_INVALID")
        source=paths["source_profile_path"].read_text("utf8")
        paired=simc_snapshot_delta.prepare(
            profile=source,kind=candidate["kind"],token=candidate["token"])
        observed=simc_snapshot_delta.compare(
            baseline_json2=paths["baseline_json2_path"].read_bytes(),
            active_json2=paths["active_json2_path"].read_bytes(),
            prepared=paired,binary_sha256=candidate["binary_sha256"],
            simc_revision=simc_revision)
    except (OSError,UnicodeError,ValueError,TypeError,
            simc_snapshot_delta.SnapshotBlocked) as exc:
        raise EnvironmentBuildBlocked(
            "V216_EXISTING_SIMC_EFFECT_NATIVE_DELTA_INVALID:"+str(exc)) from exc
    return observed


def _reuse_v277_G_in_preprofile(*, catalog, target_ilevel, native_G,
                                budget_evidence):
    """Bind this Build's already-verified v277 numeric G to existing v222.

    No source collection, Native retry, new rounding rule or READY admission.
    v277 owns the original source/profile/binary/receipt verification. The
    preflight checks numeric identity and only fills a missing G in a supplied
    J/F/O arithmetic candidate; it does not authenticate those components.
    """
    need(native_G is None or type(native_G) is dict,
         "V216_ZERO_HISTORY_V277_SOURCE_OBJECT_INVALID")
    if (native_G is None or native_G.get("status") !=
            "G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"):
        return None, budget_evidence
    require_sha = season_budget_contract.SHA.fullmatch
    rounded = native_G.get("standardization")
    source_sha = native_G.get("native_json2_sha256")
    need(type(target_ilevel) is int and target_ilevel > 0
         and type(source_sha) is str and require_sha(source_sha) is not None
         and type(native_G.get("observed_G_total")) is int
         and native_G["observed_G_total"] > 0
         and type(native_G.get("standardized_G")) is int
         and type(rounded) is dict
         and all(type(native_G.get(k)) is str
                 and require_sha(native_G[k]) is not None for k in (
                     "native_receipt_sha256",
                     "source_profile_receipt_sha256",
                     "native_binary_sha256"))
         and type(native_G.get("new_native_calls")) is int
         and native_G["new_native_calls"] in (0, 1)
         and native_G.get("full_G_approved") is False
         and native_G.get("environment_ready") is False,
         "V216_ZERO_HISTORY_V277_NUMERIC_SOURCE_INVALID")
    try:
        expected = season_budget_contract.standardize_representative_G(
            observed_G_total=native_G["observed_G_total"],
            target_ilevel=target_ilevel,
            source_observation_sha256=source_sha)
    except season_budget_contract.SeasonBudgetBlocked as exc:
        raise EnvironmentBuildBlocked(
            "V216_ZERO_HISTORY_V277_G_STANDARDIZATION_INVALID:" + str(exc)
        ) from exc
    need(rounded == expected
         and native_G["standardized_G"] == expected["standardized_G"],
         "V216_ZERO_HISTORY_V277_G_ROUNDING_OR_TARGET_DRIFT")
    candidate = {
        "status": "NATIVE_G_NUMERIC_SOURCE_ONLY_JFO_AND_ADMISSION_PENDING",
        "game_build": catalog["game_build"],
        "simc_revision": catalog["simc_revision"],
        "target_ilevel": target_ilevel,
        "observed_G_total": native_G["observed_G_total"],
        "standardized_G": native_G["standardized_G"],
        "standardization": expected,
        "native_json2_sha256": source_sha,
        "native_receipt_sha256": native_G["native_receipt_sha256"],
        "source_profile_receipt_sha256":
            native_G["source_profile_receipt_sha256"],
        "native_binary_sha256": native_G["native_binary_sha256"],
        "source_admission_performed_here": False,
        "environment_ready": False,
        "network_calls": 0, "native_calls": 0,
    }
    if budget_evidence is None:
        return candidate, None
    need(type(budget_evidence) is dict
         and type(budget_evidence.get("components")) is dict,
         "V216_ZERO_HISTORY_V277_BUDGET_COMPONENTS_REQUIRED")
    components = dict(budget_evidence["components"])
    if components.get("G") is None:
        components["G"] = {
            "game_build": catalog["game_build"],
            "source_catalog_manifest_sha256": catalog["manifest_sha256"],
            "source_sha256": source_sha,
            "source_verification": "EXACT_NATIVE",
            "rating": expected["standardized_G"],
            "standardization": expected,
        }
    else:
        proof = components["G"]
        need(type(proof) is dict
             and proof.get("rating") == expected["standardized_G"]
             and proof.get("source_sha256") == source_sha
             and proof.get("standardization") == expected,
             "V216_ZERO_HISTORY_V277_G_V222_CONFLICT")
    return candidate, {
        **budget_evidence, "components": components,
    }



def _v607_sealed_highest_crafting_quality(*, catalog, original_v191,
                                          physical_v583, v191_sha, v583_sha,
                                          display_item_ids=None,
                                          include_supplemental=False,
                                          rejection_reasons=None):
    """Exact same-crafting-family top rank; never spell strength or DPS proof.

    Both caller-supplied documents MUST first be authenticated against their
    original stage receipts. The v583 join supplies physical Wago ItemID ->
    CraftingDataEnchantQuality -> SimC enchant ID for the same game build.
    Different SimC tokens or class/masks are different choices, even when
    their English names resemble one another. Wago 13/14 and SimC 1/2
    quality scales are compared by order, NEVER by direct integer equality.
    """
    if not (type(original_v191) is dict and type(physical_v583) is dict
            and original_v191.get("game_build")==catalog.get("game_build")
            and original_v191.get("simc_revision")==catalog.get("simc_revision")
            and physical_v583.get("game_build")==catalog.get("game_build")
            and physical_v583.get("simc_revision")==catalog.get("simc_revision")
            and physical_v583.get("status")==
                "PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY"
            and physical_v583.get("source_only") is True
            and physical_v583.get("automatic_ui_promotion") is False
            and type(physical_v583.get("matches")) is list
            and type(v191_sha) is str and auto_admission.HEX64.fullmatch(v191_sha)
            and type(v583_sha) is str and auto_admission.HEX64.fullmatch(v583_sha)):
        return {}
    records=(original_v191.get("enchants",{}).get("permanent",{})
             .get("source_records"))
    if type(records) is not list:
        return {}
    by_id={}
    families={}
    ambiguous_source_ids=set()
    fields=("simc_token","item_class","inventory_type_mask",
            "item_subclass_mask")
    for row in records:
        # The sealed v191 catalog preserves ALL original 1,062 SimC
        # permanent_enchant.inc rows, including legitimate repeated IDs
        # for profession/non-DPS systems. v583's exact physical Wago join
        # covers only enchant_ armor/weapon gear rows (class 4/2).
        # Do not veto every valid user enchant due to unrelated source IDs.
        if type(row) is not dict or type(row.get("simc_token")) is not str:
            return {}
        if ((not include_supplemental and not row["simc_token"].startswith("enchant_"))
                or row.get("item_class") not in (2,4)):
            continue
        if (type(row.get("enchant_id")) is not int or
                type(row.get("quality_rank")) is not int or
                any(key not in row for key in fields)):
            return {}
        eid=row["enchant_id"]
        if eid in by_id:
            # Keep both family memberships, but never choose one source
            # row for an ambiguous ID. Other independent families survive.
            ambiguous_source_ids.add(eid)
        else:
            by_id[eid]=row
        key=tuple(row[key] for key in fields)
        families.setdefault(key,[]).append(row)
    links={}
    ambiguous_link_ids=set()
    physical_families={}
    matches=list(physical_v583["matches"])
    if include_supplemental:
        matches.extend({**r,"simc_rank_rows":r.get("simc_source_rows",[])}
                       for r in physical_v583.get("additional_enchants_unadmitted",[]))
    for match in matches:
        if type(match) is not dict:
            return {}
        eid=match.get("enchant_id")
        if type(eid) is not int or type(match.get("physical_items")) is not list:
            return {}
        if eid in links:
            ambiguous_link_ids.add(eid)
        else:
            links[eid]=match
        # Index all physical family memberships, including ambiguous
        # links. A conflict cannot be hidden by dropping one duplicate.
        for item in match["physical_items"]:
            if (type(item) is dict and item.get("exact_join")==
                    "WAGO_301_CRAFTDATA_QUALITY_TO_SIMC_ID"
                    and type(item.get("crafting_data_id")) is int):
                physical_families.setdefault(item["crafting_data_id"],set()).add(eid)
    ambiguous_ids=ambiguous_source_ids|ambiguous_link_ids
    ready={}
    def rejected(eid,reason):
        if rejection_reasons is not None:
            rejection_reasons[eid]=reason
    for row in catalog["v196_enchant_source"]["rows"]:
        eid=row["enchant_id"]
        source=by_id.get(eid)
        if source is None:
            rejected(eid,"PINNED_SIMC_RANK_SOURCE_MISSING")
            continue
        key=tuple(source[k] for k in fields)
        family=families[key]
        ranks=[r["quality_rank"] for r in family]
        if (any(member["enchant_id"] in ambiguous_ids for member in family)
                or len(set(ranks))!=len(ranks)
                or source["quality_rank"]!=max(ranks)
                or source["simc_token"]!=row["token"]
                or source["inventory_type_mask"]!=row["inventory_type_mask"]
                or source["quality_rank"]!=row["quality_rank"]):
            rejected(eid,"SIMC_RANK_FAMILY_AMBIGUOUS_OR_DRIFT")
            continue
        # Every rank must have the same ORIGINAL Wago CraftingDataID,
        # a unique exact physical scroll and a matching SimC source row.
        rank_links=[]
        for member in sorted(family,key=lambda r:r["quality_rank"]):
            match=links.get(member["enchant_id"])
            if not (type(match) is dict
                    and type(match.get("simc_rank_rows")) is list
                    and len(match["simc_rank_rows"])==1
                    and all(match["simc_rank_rows"][0].get(k)==member[k]
                            for k in ("enchant_id","quality_rank",*fields))
                    and type(match.get("physical_items")) is list):
                break
            eligible=[p for p in match["physical_items"]
                      if type(p) is dict
                      and p.get("exact_join")==
                          "WAGO_301_CRAFTDATA_QUALITY_TO_SIMC_ID"
                      and type(p.get("crafting_data_id")) is int
                      and p["crafting_data_id"]>0
                      and type(p.get("quality_rank_wago")) is int
                      and type(p.get("wago_quality_row_id")) is int
                      and type(p.get("item_id")) is int
                      and p["item_id"]>0
                      and type(p.get("expansion_id")) is int
                      and p["expansion_id"]==
                          physical_v583.get("expansion_id")]
            rank_links.append((member,eligible))
        if len(rank_links)!=len(family):
            rejected(eid,"PHYSICAL_RANK_LINK_MISSING_OR_DRIFT")
            continue
        if any(not options for _,options in rank_links):
            rejected(eid,"EXACT_WAGO_301_CRAFTING_QUALITY_LINK_MISSING")
            continue
        common=set(p["crafting_data_id"] for p in rank_links[0][1])
        for _,options in rank_links[1:]:
            common.intersection_update(p["crafting_data_id"] for p in options)
        if len(common)!=1:
            rejected(eid,"COMMON_CRAFTING_DATA_ID_MISSING_OR_AMBIGUOUS")
            continue
        crafting_id=next(iter(common))
        # The exact Wago crafting family must contain NO additional
        # physical quality rank whose SimC ID is missing or has drifted
        # into another token/class/inventory/subclass family.
        physical_family_ids=physical_families.get(crafting_id,set())
        if physical_family_ids!={member["enchant_id"] for member in family}:
            rejected(eid,"PHYSICAL_CRAFTING_FAMILY_ROSTER_DRIFT")
            continue
        selected=[]
        for member,options in rank_links:
            exact=[p for p in options if p["crafting_data_id"]==crafting_id]
            if len(exact)!=1:
                break
            selected.append({"enchant_id":member["enchant_id"],
                             "simc_rank":member["quality_rank"],
                             "wago_rank":exact[0]["quality_rank_wago"],
                             "physical_item_id":exact[0]["item_id"],
                             "wago_quality_row_id":exact[0]["wago_quality_row_id"]})
        if (len(selected)!=len(family)
                or len(set(p["physical_item_id"] for p in selected))!=len(selected)
                or any(selected[i]["wago_rank"]>=selected[i+1]["wago_rank"]
                       for i in range(len(selected)-1))):
            rejected(eid,"PHYSICAL_RANK_ITEM_OR_WAGO_ORDER_AMBIGUOUS")
            continue
        payload={"source_scope":"SEALED_SAME_BUILD_SAME_CRAFTING_DATA_FAMILY",
                 **({"v584_rank_roster_owner_v583_stage_sha256":v191_sha}
                    if include_supplemental else {"v191_stage_sha256":v191_sha}),
                 "v583_stage_sha256":v583_sha,
                 "simc_token":source["simc_token"],
                 "item_class":source["item_class"],
                 "inventory_type_mask":source["inventory_type_mask"],
                 "item_subclass_mask":source["item_subclass_mask"],
                 "crafting_data_id":crafting_id,"ranks":selected,
                 "highest_enchant_id":eid,
                 "game_build":catalog["game_build"]}
        # Optional read-only display projection from the SAME exact rank
        # witness. Never insert a display field into the sealed proof.
        if display_item_ids is not None:
            display_item_ids[eid]=selected[-1]["physical_item_id"]
        ready[eid]={
            "verified_quality_rank":source["quality_rank"],
            "quality_source_sha256":digest(canonical(payload).encode("utf8")),
            "source_quality_family_verified":True,
            "same_build_physical_join_verified":True,
            "exact_application_scope_verified":True,
            "quality_owner":("SEALED_V584_V583_CRAFTING_FAMILY_NOT_EFFECT_STRENGTH"
                if include_supplemental else "SEALED_V191_V583_CRAFTING_FAMILY_NOT_EFFECT_STRENGTH")}
    return ready


def _v217_policy_A_source_relation_receipts(*, catalog, artifact_sha256,
                                           catalog_path, stage_attestations,
                                           public_rows,
                                           physical_enchant_source=None,
                                           display_item_ids=None):
    """Consume ORIGINAL sealed v241/v217 source joins; no new trust gate.

    This attests only exact source ItemID/token/slot-mask provenance within
    already-sealed v191→v211→v213. It does NOT authenticate game usability,
    same-effect quality, Native acceptance or CHMV fixed E. The remaining
    Policy A receipt families and unresolved physical slots stay pending.
    """
    if stage_attestations is None:
        return {}
    need(type(stage_attestations) is dict and
         set(stage_attestations)=={
             "stage_root","v191_stage","v211_stage","v213_stage"},
         "V216_POLICY_A_ORIGINAL_STAGE_ATTESTATIONS_INVALID")
    if any(stage_attestations[k] is None
           for k in ("v191_stage","v211_stage","v213_stage")):
        return {}
    stage_root=pathlib.Path(stage_attestations["stage_root"]).expanduser()
    partial="optional_permanent_enchants_status" in catalog
    generation=fresh_stage.generation_paths(partial)
    need(stage_root.is_dir() and not stage_root.is_symlink() and
         pathlib.Path(catalog_path).resolve()==
             (stage_root.resolve()/generation["v213"][1]),
         "V216_POLICY_A_V213_ORIGINAL_STAGE_PATH_DRIFT")
    source_provenance=catalog["source_provenance"]
    expected={
        "v191":("candidate",generation["v191"][1],
                source_provenance["v191"]["sha256"]),
        "v211":("classification",generation["v211"][1],
                source_provenance["v211"]["sha256"]),
        "v213":("candidate",generation["v213"][1],
                artifact_sha256),
    }
    stamps={}
    for short,(output_name,relative,expected_sha) in expected.items():
        summary=stage_attestations["v"+short[1:]+"_stage"]
        need(type(summary) is dict and
             summary.get("status") in (
                 "EXECUTED_AND_SEALED","REUSED_VERIFIED",
                 "RECOVERED_VERIFIED") and
             summary.get("stage_id")==generation[short][0],
             "V216_POLICY_A_V217_STAGE_ATTESTATION_MISSING:"+short)
        receipt=stage_engine._read_receipt(
            stage_root/".stage_receipts"/(generation[short][0]+".json"))
        need(receipt.get("stage_id")==generation[short][0] and
             receipt.get("stage_version")=="1" and
             receipt.get("status")=="COMPLETE" and
             receipt.get("receipt_sha256")==summary.get("receipt_sha256") and
             receipt.get("output_paths")=={output_name:relative} and
             type(receipt.get("outputs")) is dict and
             receipt["outputs"].get(output_name,{}).get("sha256")==
                 expected_sha and
             receipt["outputs"][output_name].get("path")==relative,
             "V216_POLICY_A_V217_SOURCE_OUTPUT_SHA_DRIFT:"+short)
        stamps[short]=receipt["receipt_sha256"]
    catalog_items={row["enchant_id"]:row
                   for row in catalog["catalog"]["enchants"]["items"]}
    v196_items={row["enchant_id"]:row
                for row in catalog["v196_enchant_source"]["rows"]}
    need(len(catalog_items)==len(v196_items)==len(public_rows),
         "V216_POLICY_A_SOURCE_RELATION_CANDIDATE_COVERAGE_DRIFT")
    if partial:
        need(not public_rows,"V216_OPTIONAL_SOURCE_PENDING_NO_ITEM_PROOFS")
        return {}
    source_context={"game_build":catalog["game_build"],
                    "simc_revision":catalog["simc_revision"],
                    "manifest_sha256":catalog["manifest_sha256"]}
    # v211 compiled exact permanent_enchant.inc IDs + DBC rows + the
    # original SimC item-enchant processing path; v213 joined their sealed
    # bytes to these same identities. This attests the *input ID/format*
    # only, never Native gameplay, quality dominance, or fixed E.
    v211=catalog.get("enchant_classification") or {}
    pipeline=(source_provenance.get("v211") or {}).get(
        "simc_item_enchant_pipeline")
    classified=v211.get("rows") if type(v211) is dict else None
    input_route_verified=(
        v211.get("status")==
            "SOURCE_CLASSIFIED_NOT_GENERAL_NATIVE_ACCEPTANCE_OR_UI_PROMOTION"
        and type(classified) is list
        and len(classified)==len(catalog_items)
        and type(pipeline) is dict
        and pipeline.get("owner")=="SIMC"
        and pipeline.get("static_stat_path")=="ITEM_ENCHANTMENT_STAT"
        and pipeline.get("spell_effect_path")=="ITEM_ENCHANTMENT_EQUIP_SPELL"
        and pipeline.get("passive_spell_path")=="passive_enchant"
        and pipeline.get("source_file")=="engine/item/enchants.cpp"
        and type(v211.get("source_manifest_sha256")) is str
        and auto_admission.HEX64.fullmatch(
            v211["source_manifest_sha256"]) is not None)
    v211_by_id=({row["enchant_id"]:row for row in classified
                 if type(row) is dict
                 and type(row.get("enchant_id")) is int}
                if input_route_verified else {})
    input_route_verified=(input_route_verified and
                          len(v211_by_id)==len(classified))
    # The v583 physical relation is optional and may be absent in an
    # otherwise valid G/J/F/O Build. Reuse its sealed compact projection:
    # never re-fetch Wago, certify spell mechanics, or block the base budget.
    original_quality={}
    if physical_enchant_source is not None:
        try:
            link=physical_enchant_source
            stage=link["source_stage"]
            rel=stage["output_paths"]["candidate"]
            path=pathlib.Path(link["candidate_path"]).resolve()
            original=stage_root/"fresh_source"/"v191_candidate.json"
            need(type(rel) is str and rel.startswith("source/")
                 and path==stage_root/rel and path.is_file()
                 and not path.is_symlink() and path.stat().st_size<=25_000_000
                 and original.is_file() and not original.is_symlink(),
                 "V607_OPTIONAL_QUALITY_STAGE_PATH_INVALID")
            stage_receipt=stage_engine._read_receipt(
                stage_root/".stage_receipts"/(stage["stage_id"]+".json"))
            raw=path.read_bytes()
            need(stage_receipt.get("receipt_sha256")==stage["receipt_sha256"]
                 and stage_receipt.get("output_paths",{}).get("candidate")==rel
                 and stage_receipt.get("outputs",{}).get("candidate",{})
                     .get("sha256")==digest(raw)
                 and link.get("status")==
                     "PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
                 "V607_OPTIONAL_QUALITY_STAGE_SHA_INVALID")
            v191_original,v191_hash=environment_manifest.read_json(original)
            need(v191_hash==source_provenance["v191"]["sha256"],
                 "V607_OPTIONAL_V191_SOURCE_SHA_INVALID")
            original_quality=_v607_sealed_highest_crafting_quality(
                catalog=catalog,original_v191=v191_original,
                physical_v583=json.loads(raw),
                v191_sha=stamps["v191"],
                v583_sha=stage["receipt_sha256"],
                display_item_ids=display_item_ids)
        except (EnvironmentBuildBlocked,OSError,ValueError,TypeError,
                KeyError,AttributeError,IndexError):
            # Optional item pending; never block verified base G/J/F/O.
            original_quality={}
    proofs={}
    for row in public_rows:
        item=catalog_items.get(row["enchant_id"])
        projected=v196_items.get(row["enchant_id"])
        need(item is not None and projected is not None and
             item["token"]==row["token"]==projected["token"] and
             item["inventory_type_mask"]==
                 projected["inventory_type_mask"],
             "V216_POLICY_A_SOURCE_JOIN_ID_TOKEN_MASK_DRIFT")
        # Source_relation MUST use the same already authenticated v213
        # physical ring-family scope as v196/v220's decision. Otherwise a
        # ring's older SOURCE_SLOT_UNRESOLVED identity would conflict with
        # the later finger1/finger2 family identity even with four receipts.
        candidate=auto_admission.candidate_from_source_enchant(
            source_context,row,original_source_row=item)
        identity=auto_admission._identity(candidate)
        payload={"identity":identity,"v217_source_receipts":stamps,
                 "v213_catalog_manifest_sha256":catalog["manifest_sha256"],
                 "v213_catalog_artifact_sha256":artifact_sha256,
                 "source_inventory_mask":item["inventory_type_mask"],
                 "source_item_subclass_mask":item["item_subclass_mask"],
                 "source_slot_group":item["slot_group"]}
        proofs[row["enchant_id"]]={
            "source_relation":{
                "identity":identity,
                "status":"EXACT_SOURCE_RELATION_VERIFIED",
                "evidence_sha256":digest(canonical(payload).encode("utf8"))}}
        # Exact Wago CraftingData rank family, original SimC ID/masks,
        # and current build are the needed user-option quality facts.
        # Do NOT request spell/proc/effective-stat dominance: SimC owns that.
        family=original_quality.get(row["enchant_id"])
        if family is not None:
            quality_payload={"identity":identity,**family,
                             "v217_source_sha256":
                                 proofs[row["enchant_id"]]["source_relation"]
                                     ["evidence_sha256"]}
            proofs[row["enchant_id"]]["product_input"]={
                "identity":identity,
                "status":auto_admission.PROOF_STATUSES["product_input"],
                "evidence_sha256":digest(canonical(quality_payload).encode("utf8")),
                **family}
        classified_row=v211_by_id.get(row["enchant_id"])
        if (input_route_verified and type(classified_row) is dict
            and classified_row.get("effect_source_status")!=(
                "OPTIONAL_PERMANENT_ENCHANT_DBC_ID_PENDING")
            and item.get("classification")==classified_row
            and all(classified_row.get(k)==item.get(k)
                    for k in ("enchant_id","token","quality_rank",
                              "item_class","inventory_type_mask",
                              "item_subclass_mask"))
            and classified_row.get("simc_effect_owner")=="SIMC"
            and classified_row.get("simc_effect_reimplemented") is False):
            # This is one of v220's existing proof families, not a new
            # authorization Gate. The original profile serializer uses
            # exactly enchant_id=N on a FINAL v098 selected item.
            syntax="enchant_id="+str(item["enchant_id"])
            input_payload={
                "identity":identity,
                "sealed_v211_sha256":source_provenance["v211"]["sha256"],
                "sealed_v213_artifact_sha256":artifact_sha256,
                "simc_source_manifest_sha256":v211["source_manifest_sha256"],
                "input_field":syntax,
                "input_owner":"SimC",
                "input_scope":"EXACT_ID_SYNTAX_ONLY_NO_NATIVE_EFFECT_CERTIFICATION",
                "source_receipts":stamps}
            proofs[row["enchant_id"]]["simc_input"]={
                "identity":identity,
                "status":auto_admission.PROOF_STATUSES["simc_input"],
                "evidence_sha256":digest(
                    canonical(input_payload).encode("utf8")),
                "input_field":syntax,
                "effect_mechanism_reimplemented":False,
                "gameplay_or_native_effect_attested":False}

            # The source-owned E vector covers only permanent static
            # crit/haste/mastery/vers gear rating. ITEM_ENCHANTMENT_EQUIP_SPELL
            # effects (including dynamic CHMV procs) remain wholly SimC-owned
            # and MUST NOT become a reason to reject known static E0.
            # Even a spell-only enchant can have exact static E0. This does
            # not assert that its spell works, deals damage, or is dominant.
            static=classified_row.get("static_components")
            known_nonchmv={
                "PRIMARY_ATTRIBUTE","PRIMARY_ATTRIBUTE_HYBRID",
                "NON_CHMV_STAT","TERTIARY_RATING",
                "NON_CHMV_RESISTANCE"}
            exact_source_E0=(
                classified_row.get("effect_source_status")==
                    "DBC_STAT_AND_SPELLTEXT_SOURCE_CLASSIFIED"
                and classified_row.get("budget_policy")==
                    "NO_STATIC_CHMV_COMPONENT_IN_DBC_ROW; DYNAMIC_EFFECTS_STAY_WITH_SIMC"
                and type(static) is list
                and all(type(component) is dict
                        and component.get("category") in known_nonchmv
                        and type(component.get("item_mod_id")) is int
                        and type(component.get("component_index")) is int
                        and type(component.get("dbc_amount")) is int
                        and type(component.get("coefficient")) in (int,float)
                        for component in static)
                and classified_row.get("static_chmv_rating_present_in_dbc")
                    is False
                and classified_row.get("static_chmv_stats")==[]
                and type(classified_row.get("spell_effects")) is list
                and all(type(component) is dict
                        and type(component.get("component_index")) is int
                        and type(component.get("driver_spell_id")) is int
                        and component["driver_spell_id"]>0
                        for component in classified_row["spell_effects"])
                and classified_row.get("unknown_components")==[]
                and classified_row.get("native_E_evidence")=={
                    "status":"NOT_MEASURED_NEW_BUILD","static_E":None,
                    "ui_selectable":False,"source_file":None}
                and classified_row.get("selection_status")==
                    "LOCKED_PENDING_CURRENT_SEASON_ITEM_EFFECT_PROOF")
            # Reuse the SAME sealed SimC v211 DBC classification for exact
            # *unscaled* positive E. This is not tooltip math or an effect
            # simulator: the original ITEM_ENCHANTMENT_STAT mod IDs and
            # integer base amounts are the only numerical inputs. Scaling,
            # unknown components and non-integral values require a matched
            # SimC static-rating measurement instead of a fabricated zero.
            source_positive_E=None
            stat_mod_ids={32:"crit_rating",36:"haste_rating",
                          49:"mastery_rating",40:"versatility_rating"}
            if (
                classified_row.get("effect_source_status")==
                    "DBC_STAT_AND_SPELLTEXT_SOURCE_CLASSIFIED"
                and classified_row.get("budget_policy")==
                    "STATIC_E_REQUIRES_EXACT_MATCHED_NATIVE_PROFILE_AND_IS_FIXED_INSIDE_G"
                and classified_row.get("static_chmv_rating_present_in_dbc") is True
                and type(static) is list and bool(static)
                and classified_row.get("unknown_components")==[]
                and classified_row.get("native_E_evidence")=={
                    "status":"NOT_MEASURED_NEW_BUILD","static_E":None,
                    "ui_selectable":False,"source_file":None}
                and classified_row.get("selection_status")==
                    "LOCKED_PENDING_CURRENT_SEASON_ITEM_EFFECT_PROOF"
                and all(
                    type(comp) is dict and
                    comp.get("category") in known_nonchmv|
                        {"CHMV_SECONDARY_RATING"} and
                    type(comp.get("item_mod_id")) is int and
                    type(comp.get("component_index")) is int and
                    type(comp.get("dbc_amount")) is int and
                    type(comp.get("coefficient")) in (int,float) and
                    type(comp.get("scaling_id")) is int
                    for comp in static)
                and type(classified_row.get("spell_effects")) is list
                and all(type(comp) is dict
                        and type(comp.get("component_index")) is int
                        and type(comp.get("driver_spell_id")) is int
                        and comp["driver_spell_id"]>0
                        for comp in classified_row["spell_effects"])
            ):
                E_candidate=dict.fromkeys(season_budget_contract.STATS,0)
                stat_components=[comp for comp in static
                    if comp["category"]=="CHMV_SECONDARY_RATING"]
                if (stat_components and all(
                        comp["item_mod_id"] in stat_mod_ids
                        and comp.get("item_mod")==stat_mod_ids[comp["item_mod_id"]]
                        and comp["dbc_amount"]>0
                        and comp["scaling_id"]==0
                        and comp["coefficient"]==0
                        for comp in stat_components)):
                    for comp in stat_components:
                        E_candidate[stat_mod_ids[comp["item_mod_id"]]]+=(
                            comp["dbc_amount"])
                    if (
                        0<sum(E_candidate.values())<=100000
                        and all(n<=100000 for n in E_candidate.values())
                        and classified_row.get("static_chmv_stats")==
                            sorted(k for k,v in E_candidate.items() if v)
                    ):
                        source_positive_E=E_candidate
            if exact_source_E0 or source_positive_E is not None:
                E=(dict.fromkeys(season_budget_contract.STATS,0)
                   if exact_source_E0 else source_positive_E)
                E_owner=("PINNED_SIMC_STATIC_NONCHMV_DBC_COMPONENTS"
                         if exact_source_E0 else
                         "PINNED_SIMC_EXACT_UNSCALED_STATIC_CHMV_DBC_COMPONENTS")
                budget_payload={
                    "identity":identity,
                    "input_source_receipt_sha256":proofs[row["enchant_id"]][
                        "simc_input"]["evidence_sha256"],
                    "sealed_v211_sha256":source_provenance["v211"]["sha256"],
                    "sealed_v213_artifact_sha256":artifact_sha256,
                    "source_manifest_sha256":v211["source_manifest_sha256"],
                    "static_component_evidence":static,
                    "no_unknown_static_components":True,
                    "simc_spell_components_not_in_static_E":
                        len(classified_row["spell_effects"]),
                    "fixed_E":E,
                    "scope":("PINNED_SIMC_NO_STATIC_CHMV_ITEM_MOD_SPELLS_SIMC_OWNED"
                             if exact_source_E0 else
                             "PINNED_SIMC_UNSCALED_STATIC_CHMV_ITEM_MOD_SPELLS_SIMC_OWNED"),
                    "source_receipts":stamps}
                proofs[row["enchant_id"]]["chmv_budget"]={
                    "identity":identity,
                    "status":auto_admission.PROOF_STATUSES["chmv_budget"],
                    "evidence_sha256":digest(
                        canonical(budget_payload).encode("utf8")),
                    "no_double_count":True,
                    "unknown_static_chmv":False,
                    "fixed_E":E,
                    "static_E_evidence_owner":E_owner,
                    "gameplay_or_native_effect_attested":False}
    return proofs


# Read-only preparation index. The existing v196/v220/v212 owners still
# authenticate the selected final item, budget E and actual SimC input.
_COMMON_ENCHANT_VERSION="v1055-common-enchant-preparation-v1"
_COMMON_ENCHANT_MAX_BYTES=512_000
_COMMON_ENCHANT_SLOTS=frozenset(("head","neck","shoulders","back","chest",
    "wrists","hands","waist","legs","feet","finger1/finger2",
    "WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED"))


def _common_enchant_menu_contract(root,doc):
    need(type(doc) is dict and doc.get("schema")==_COMMON_ENCHANT_VERSION
         and root.name=="wago_"+doc["game_build"]
         and re.fullmatch(r"\d+(?:\.\d+){3}",doc["game_build"])
         and re.fullmatch(r"[a-f0-9]{40}",doc["simc_revision"])
         and all(re.fullmatch(r"[a-f0-9]{64}",doc[k]) for k in (
             "source_catalog_manifest_sha256","prepared_options_sha256"))
         and type(doc["items"]) is list and 0<len(doc["items"])<=512,
         "V1055_COMMON_ENCHANT_SOURCE_SCOPE_INVALID")
    seen=set()
    for row in doc["items"]:
        need(type(row) is dict and set(row)=={"enchant_id","slot","simc_token",
             "highest_verified_quality_rank","physical_scroll_item_id",
             "source_effect_display","status","user_selectable"}
             and type(row["enchant_id"]) is int and row["enchant_id"]>0
             and row["enchant_id"] not in seen
             and row["slot"] in _COMMON_ENCHANT_SLOTS
             and type(row["physical_scroll_item_id"]) is int
             and row["physical_scroll_item_id"]>0
             and type(row["highest_verified_quality_rank"]) is int
             and row["highest_verified_quality_rank"]>0
             and re.fullmatch(r"[a-z0-9_]{1,100}",row["simc_token"])
             and type(row["source_effect_display"]) is str
             and len(row["source_effect_display"])<=600
             and row["status"]=="SOURCE_IDENTIFIED_PREPARATION_ONLY"
             and row["user_selectable"] is False,
             "V1055_COMMON_ENCHANT_SOURCE_ROW_INVALID")
        seen.add(row["enchant_id"])
    raw=(stage_engine.canonical(doc)+"\n").encode("utf8")
    need(len(raw)<=_COMMON_ENCHANT_MAX_BYTES,"V1055_COMMON_ENCHANT_TOO_LARGE")
    key=stage_engine.digest(raw)
    return raw,dict(root=root,stage_id="fresh-v1055-enchant-menu-"+key[:24],
        stage_version=_COMMON_ENCHANT_VERSION,
        inputs={"game_build":doc["game_build"],"simc_revision":doc["simc_revision"],
                "cohort_sha256":key},
        outputs={"cohort":"source/v1055_enchant_menu_"+key[:24]+".json"})


def seal_common_enchant_preparation(stage_root,catalog,prepared,display_ids,public_rows):
    """Consume only actual preflight v196 Policy A preparation; no E authority.

    Never callable from browser/user input. The optional compact menu
    cannot authorize a run, mutate source data or block the base budget.
    """
    try:
        root=pathlib.Path(stage_root)
        need(prepared.get("schema")=="v196_fresh_verified_option_install_inputs_v1"
             and prepared.get("game_build")==catalog["game_build"]
             and prepared.get("simc_revision")==catalog["simc_revision"]
             and prepared.get("source_catalog_manifest_sha256")==catalog["manifest_sha256"]
             and prepared.get("prepared_options_sha256")==digest(canonical({
                 k:v for k,v in prepared.items() if k!="prepared_options_sha256"}).encode("utf8"))
             and all(prepared.get(k) is False for k in ("ui_selectable",
                "environment_ready","environment_installed","options_published",
                "selection_mutated")),
             "V1055_PREPARED_ENCHANT_SCOPE_INVALID")
        environment_manifest._validate_fresh_prepared_option_sources(prepared,catalog)
        names={row["enchant_id"]:row for row in public_rows}
        items=[]
        for row in prepared["verified_option_inputs_unpublished"]:
            eid=row["enchant_id"]
            physical=display_ids.get(eid)
            if not physical or row["slot"] not in _COMMON_ENCHANT_SLOTS:
                continue
            effect=names.get(eid,{}).get("effect_description") or ""
            items.append({k:row[k] for k in ("enchant_id","slot","simc_token",
                    "highest_verified_quality_rank")}|
                {"physical_scroll_item_id":physical,
                 "source_effect_display":effect[:600],
                 "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY","user_selectable":False})
        if not items:return "OPTIONAL_SOURCE_PROJECTION_PENDING"
        doc={"schema":_COMMON_ENCHANT_VERSION,"game_build":catalog["game_build"],
             "simc_revision":catalog["simc_revision"],
             "source_catalog_manifest_sha256":catalog["manifest_sha256"],
             "prepared_options_sha256":prepared["prepared_options_sha256"],
             "items":sorted(items,key=lambda x:x["enchant_id"])}
        raw,contract=_common_enchant_menu_contract(root,doc)
        path=root/contract["outputs"]["cohort"]
        def execute():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        return stage_engine.execute_stage(**contract,execute=execute,
            validate=lambda files:files["cohort"].stat().st_size==len(raw)
                and files["cohort"].read_bytes()==raw)["status"]
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return "OPTIONAL_SOURCE_PROJECTION_PENDING"


def common_enchant_preparation_rows(stage_root,game_build):
    root=pathlib.Path(stage_root)
    folder=root/"source"
    if (root.name!="wago_"+game_build or root.is_symlink()
            or folder.is_symlink() or not folder.is_dir()):
        return []
    agreed=None
    for path in sorted(folder.glob("v1055_enchant_menu_*.json")):
        try:
            if (not re.fullmatch(r"v1055_enchant_menu_[a-f0-9]{24}\.json",path.name)
                    or path.is_symlink() or not path.is_file()):
                continue
            with path.open("rb") as stream:
                raw=stream.read(_COMMON_ENCHANT_MAX_BYTES+1)
            if not 0<len(raw)<=_COMMON_ENCHANT_MAX_BYTES:continue
            doc=json.loads(raw.decode("utf8"))
            expected,contract=_common_enchant_menu_contract(root,doc)
            if expected!=raw or path!=root/contract["outputs"]["cohort"]:continue
            stage_engine.verify_stage(**contract)
            rows={r["enchant_id"]:r for r in doc["items"]}
            agreed=rows if agreed is None else {
                k:v for k,v in agreed.items() if rows.get(k)==v}
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            continue
    return [agreed[k] for k in sorted(agreed)] if agreed else []


def original_optional_enchant_source_reference(collected):
    """Compact existing v217 stage locator for v113 saved user profile.

    The installed base G/J/F/O is independent from optional enchants.
    Copy ONLY the already sealed stage locator; do not load the Wago table,
    reparse v230, create proof, approve quality/E, or call SimC.
    Missing/malformed optional source yields None and never blocks base.
    """
    if type(collected) is not dict:
        return None
    item=collected.get("fresh_permanent_enchant_item_source")
    if type(item) is not dict or item.get("status")!=(
            "PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY"):
        return None
    stage=item.get("source_stage")
    if (type(stage) is not dict or
        type(item.get("candidate_path")) is not str or
        type(stage.get("stage_id")) is not str or
        type(stage.get("receipt_sha256")) is not str or
        auto_admission.HEX64.fullmatch(stage["receipt_sha256"]) is None or
        type(stage.get("output_paths")) is not dict or
        type(stage["output_paths"].get("candidate")) is not str):
        return None
    return {"status":item["status"],
            "candidate_path":item["candidate_path"],
            "source_stage":{
                "stage_id":stage["stage_id"],
                "receipt_sha256":stage["receipt_sha256"],
                "output_paths":{"candidate":stage["output_paths"]["candidate"]}}}


def _v216_reuse_sealed_v584_selected_supplemental(join, selected_id,
                                                   simc_revision):
    """One existing v583↔v584 selected DPS gear source; NO new catalog.

    Original physical relation and the v584 classification MUST agree on
    the same SimC enchant ID, Wago physical ItemIDs, token/rank and masks.
    This is input to the old v196/v220 source matcher, NOT effect/quality
    dominance, E=0, Policy A or user publication.
    """
    source=join.get("supplemental_gear_effects_source_only") or {}
    if (source.get("status")!=
            "SUPPLEMENTAL_DPS_ENCHANT_EFFECTS_CLASSIFIED_UNADMITTED"
        or source.get("game_build")!=join.get("game_build")
        or source.get("simc_revision")!=simc_revision
        or type(source.get("rows")) is not list
        or source.get("candidate_count")!=len(source["rows"])
        or source.get("source_only") is not True
        or source.get("ui_selectable") is not False):
        return None
    selected=[r for r in source.get("rows",[])
              if r.get("enchant_id")==selected_id]
    physical=[r for r in join.get("additional_enchants_unadmitted",[])
              if r.get("enchant_id")==selected_id
              and r.get("scope")==
                  "DPS_EQUIPMENT_PERMANENT_CANDIDATE_UNADMITTED"]
    if len(selected)!=1 or len(physical)!=1:
        return None
    row,linked=selected[0],physical[0]
    original=linked.get("simc_source_rows")
    by_physical=linked.get("physical_items")
    if not (type(original) is list and len(original)==1
            and type(by_physical) is list and bool(by_physical)
            and type(row.get("source_class_and_masks")) is dict
            and row.get("simc_token")==original[0].get("simc_token")
            and row.get("quality_rank_simc")==original[0].get("quality_rank")
            and all(row["source_class_and_masks"].get(k)==original[0].get(k)
                    for k in ("item_class","inventory_type_mask",
                              "item_subclass_mask"))
            and sorted(row.get("physical_item_ids",[]))==sorted({
                p["item_id"] for p in by_physical})
            and row.get("selection_status")==
                "SUPPLEMENTAL_SOURCE_ONLY_NOT_USER_PUBLISHED"
            and row.get("ui_selectable") is False):
        # Only physical class/slot/ItemID provenance is relevant here.
        # Same-effect/spell driver/quality dominance belong to UI option
        # deduplication, not a second SimC effect certification gate.
        return None
    return {"enchant_id":selected_id,
            "simc_rank_rows":[{**original[0],"enchant_id":selected_id}],
            "physical_items":by_physical,
            "supplemental_source":row}


class _SelectedEnchantMetadataView:
    """One authenticated v230 scan of exact final IDs per source directory.

    Request-local only. The v216 consumer still validates the representative
    receipt, source SHA/build/revision and each physical item/slot separately.
    Missing IDs remain missing; no default metadata is synthesized.
    """
    def __init__(self,item_ids):
        self.item_ids=tuple(sorted(set(item_ids)))
        self._by_directory={}

    def read(self,directory,selected_ids):
        need(bool(self.item_ids) and set(selected_ids)<=set(self.item_ids),
             "V216_SELECTED_ENCHANT_BATCH_SCOPE_DRIFT")
        key=pathlib.Path(directory).resolve()
        if key not in self._by_directory:
            self._by_directory[key]=simc_item_metadata.from_seed(
                directory=directory,item_ids=list(self.item_ids),allow_missing=True)
        return self._by_directory[key]


def _fresh_first_sealed_representative_enchant_mask_preview(*, collected,
                                                            compilation,
                                                            selected_user_item=None,
                                                            selected_enchant_id=None,
                                                            metadata_view=None):
    """Connect actual sealed v232 + v230 + Wago/SimC v583 into v196/v220.

    Source-only comparison against either the selected G reference or
    (when explicitly supplied by the internal v098 caller) one actual final
    user slot/ItemID. The reference is not user gear. Neither path grants
    Policy A, UI selection, fixed E, SimC effects or Native permission.
    """
    def pending(reason):
        return {"status":"SEALED_REPRESENTATIVE_ENCHANT_SCOPE_PENDING",
                "reason":reason,"ui_selectable":False,
                "policy_A_product_input_verified":False,
                "native_calls":0,"network_calls":0}
    user_selected=selected_user_item is not None
    if (user_selected != (selected_enchant_id is not None) or
        (user_selected and (
            type(selected_user_item) is not dict or
            set(selected_user_item)!={"slot","item_id"} or
            type(selected_user_item["slot"]) is not str or
            type(selected_user_item["item_id"]) is not int or
            selected_user_item["item_id"]<=0 or
            type(selected_enchant_id) is not int or
            selected_enchant_id<=0))):
        return pending("SELECTED_USER_ENCHANT_EXACT_ITEM_SCOPE_INVALID")
    rep=collected.get("fresh_one_spec_simc_representative") or {}
    joined=collected.get("fresh_permanent_enchant_item_source") or {}
    seed=collected.get("fresh_lazy_full_pinned_simc_item_source") or {}
    if (rep.get("status")!=
            "FRESH_ONE_SPEC_SIMC_G_SOURCE_CANDIDATE_PENDING_NATIVE" or
        joined.get("status")!=
            "PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY" or
        not seed.get("source_dir")):
        return pending("SEALED_REPRESENTATIVE_OR_PHYSICAL_ENCHANT_SOURCE_MISSING")
    try:
        root=pathlib.Path(compilation["stage_root"]).resolve()
        def sealed_original(record):
            stage=record["source_stage"]
            relative=stage["output_paths"]["candidate"]
            path=pathlib.Path(record["candidate_path"]).resolve()
            need((relative.startswith("source/") or
                  relative.startswith("fresh_source/")) and
                 path==root/relative and
                 path.is_file() and not path.is_symlink() and
                 0<path.stat().st_size<=25_000_000,
                 "V216_SELECTED_ENCHANT_SEALED_PATH_INVALID")
            receipt=stage_engine._read_receipt(
                root/".stage_receipts"/(stage["stage_id"]+".json"))
            raw=path.read_bytes()
            need(receipt.get("receipt_sha256")==stage["receipt_sha256"] and
                 receipt.get("output_paths",{}).get("candidate")==relative and
                 receipt.get("outputs",{}).get("candidate",{}).get(
                     "sha256")==digest(raw),
                 "V216_SELECTED_ENCHANT_STAGE_SHA_DRIFT")
            return json.loads(raw),stage["receipt_sha256"]
        representative,rep_sha=sealed_original(rep)
        original_join,join_sha=sealed_original(joined)
        build=collected["expected_game_build"]
        revision=compilation["simc_revision"]
        need(representative["game_build"]==build and
             representative["simc_revision"]==revision and
             original_join["game_build"]==build and
             representative["source_seed_receipt_sha256"] and
             original_join["status"]==
                 "PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
             "V216_SELECTED_ENCHANT_SAME_BUILD_SOURCE_REQUIRED")
        # Match exact selected source BEFORE scanning large v230 item_data.
        # Original v213's enchant_ set and v584's verified *additional*
        # physical families remain separate; neither grants a UI choice.
        joined_rows=original_join["matches"]
        if user_selected and not any(
                r.get("enchant_id")==selected_enchant_id
                for r in joined_rows):
            supplemental=_v216_reuse_sealed_v584_selected_supplemental(
                original_join,selected_enchant_id,revision)
            if supplemental is None:
                return pending("SELECTED_USER_ENCHANT_WAGO_SIMC_SOURCE_PENDING")
            joined_rows=[supplemental]
        ids=representative["selected_G_slot_ids"]
        need(type(ids) is dict and 1<=len(ids)<=15 and
             all(type(k) is str and type(v) is int and v>0
                 for k,v in ids.items()) and
             len(set(ids.values()))==len(ids),
             "V216_SELECTED_ENCHANT_EXACT_V232_IDS_REQUIRED")
        # v232 has already selected the physical items. Reuse the same
        # pinned v230 parser once, never expand to the user's whole gear.
        if user_selected:
            # The actual final user slot was read from v098 rows AFTER
            # applying selected gear. The reference G spec may differ.
            ids={selected_user_item["slot"]:selected_user_item["item_id"]}
        if metadata_view is not None:
            need(user_selected and isinstance(metadata_view,_SelectedEnchantMetadataView),
                 "V216_SELECTED_ENCHANT_BATCH_SCOPE_DRIFT")
            metadata=metadata_view.read(seed["source_dir"],ids.values())
        else:
            metadata=simc_item_metadata.from_seed(
                directory=seed["source_dir"],item_ids=sorted(ids.values()))
        need(metadata["game_build"]==build and
             metadata["simc_revision"]==revision and
             metadata["source_sha256"]==
                 representative["item_data_sha256"] and
             metadata["source_receipt_sha256"]==
                 representative["source_seed_receipt_sha256"],
             "V216_SELECTED_ENCHANT_V230_SOURCE_SHA_DRIFT")
        physical_by_id={row["item_id"]:row for row in metadata["items"]}
        need(set(ids.values())<=set(physical_by_id),
             "V230_GENERATED_ITEM_DATA_INCOMPLETE_OR_REQUEST_MISSING")
        source,_=environment_manifest.read_json(
            compilation["source_catalog_path"])
        need(source["game_build"]==build and
             source["simc_revision"]==revision,
             "V216_SELECTED_ENCHANT_CATALOG_BUILD_MISMATCH")
        by_enchant={row["enchant_id"]:row for row in
                    source["v196_enchant_source"]["rows"]}
        # Bounded first positive source-only comparison. v583 guarantees
        # a Wago physical item ↔ SimC enchant ID relationship; it does NOT
        # prove that this enchant is usable/stronger/selected by the user.
        for candidate in sorted(joined_rows,
                                key=lambda row:row["enchant_id"]):
            eid=candidate["enchant_id"]
            if user_selected and eid!=selected_enchant_id:
                continue
            extra=candidate.get("supplemental_source")
            origin=(extra["source_class_and_masks"] if extra is not None
                    else by_enchant.get(eid))
            if origin is None or not candidate.get("physical_items"):
                continue
            if not any(row.get("enchant_id")==eid and
                       all(row.get(k)==origin.get(k) for k in (
                           "item_class","inventory_type_mask",
                           "item_subclass_mask"))
                       for row in candidate.get("simc_rank_rows",[])):
                continue
            wago_item=min(item["item_id"]
                          for item in candidate["physical_items"])
            for slot,item_id in sorted(ids.items()):
                exact=physical_by_id[item_id]
                checked=auto_admission.selected_equipment_source_mask_match(
                    permanent_source={
                        "item_class":origin["item_class"],
                        "inventory_type_mask":origin["inventory_type_mask"],
                        "item_subclass_mask":origin["item_subclass_mask"]},
                    item_metadata=exact,selected_slot=slot)
                if not checked["matched"] and not user_selected:
                    continue
                preview=user_catalog.preview_sealed_representative_enchant_mask(
                    source_catalog=source,scope={
                        "game_build":build,"simc_revision":revision,
                        "enchant_id":eid,"selected_slot":slot,
                        "item_metadata":exact,"wago_item_id":wago_item,
                        "v232_receipt_sha256":rep_sha,
                        "v583_receipt_sha256":join_sha,
                        "v230_item_data_sha256":metadata["source_sha256"]},
                    supplemental_source=extra)
                need(preview["matched"]==checked["matched"] and
                     preview["ui_selectable"] is False and
                     preview["policy_A_product_input_verified"] is False,
                     "V216_SELECTED_ENCHANT_PREVIEW_MUST_NOT_APPROVE")
                if user_selected:
                    # Source comparison is not permission to select an
                    # enchant; actual quality/E/SimC binding is unchanged.
                    return {**preview,
                        "schema":"v216_final_user_equipment_enchant_mask_source_v1",
                        "reference_representative_not_user_equipment":False,
                        "actual_user_item_from_v098_final_rows":True}
                return preview
        return pending("SELECTED_USER_ENCHANT_WAGO_SIMC_OR_MASK_PENDING"
                       if user_selected else
                       "NO_SOURCE_MASK_MATCH_FOR_THIS_REFERENCE_REPRESENTATIVE")
    except (EnvironmentBuildBlocked,simc_item_metadata.ItemMetadataBlocked,
            user_catalog.CatalogBlocked,OSError,ValueError,KeyError,
            TypeError,AttributeError) as exc:
        # An unselected enchant is optional, not a new G/J/F/O blocker.
        return pending(str(exc).split(":",1)[0])


def preflight_new_season_source(*, source_catalog_path, expected_game_build,
                                expected_simc_revision, budget_evidence=None,
                                target_ilevel=None, manual_final_T=None,
                                source_snapshot_folder=None,
                                source_stage_root=None,
                                standard_budget_evidence_by_ilevel=None,
                                standard_budget_reference_track=None,
                                g_native_receipt_paths_by_ilevel=None,
                                simc_effect_snapshot_case=None,
                                gem_layout_receipt=None,
                                gem_rating_by_id=None,
                                nominal_gem_source=None,
                                zero_history_native_G=None,
                                pinned_dbc_gem_source=None,
                                native_gear_gem_source=None,
                                policy_A_v217_stages=None,
                                pinned_gem_simc_source_folder=None,
                                policy_A_v583_physical_source=None):
    """Inspect a freshly assembled v213 artifact in the NORMAL Build path.

    This does not install an environment. Reuse authenticated source
    acquisition facts exactly once; identify only missing item-level G/J/F/O
    values or applicability. Reading a stored hash is not proof of game
    eligibility, and this numeric preflight is not another certification Gate.
    """
    need(type(expected_game_build) is str and bool(expected_game_build)
         and type(expected_simc_revision) is str and
         re.fullmatch(r"[a-f0-9]{40}",expected_simc_revision),
         "V216_FRESH_EXPECTED_BUILD_AND_SOURCE_COMMIT_REQUIRED")
    supplied=pathlib.Path(source_catalog_path)
    need(supplied.is_file() and not supplied.is_symlink(),
         "V216_FRESH_V213_SOURCE_FILE_REQUIRED")
    source,raw_sha=environment_manifest.read_json(supplied)
    try:
        source_to_catalog.verify_catalog(source)
        ui=user_catalog.public_options(supplied)
        # The v241 stage executor has already checked the same bytes. Reuse
        # its sealed original receipts to populate only source_relation,
        # with no fresh HTTP/Native and no standalone admission engine.
        source_relations={}
        enchant_display_ids={}
        if policy_A_v217_stages is not None:
            source_relations=_v217_policy_A_source_relation_receipts(
                catalog=source,artifact_sha256=raw_sha,catalog_path=supplied,
                stage_attestations=policy_A_v217_stages,
                public_rows=ui.get("enchant_candidates",{}).get("items",[]),
                physical_enchant_source=policy_A_v583_physical_source,
                display_item_ids=enchant_display_ids)
        prepared_options=None
        if source_relations:
            prepared_options,projected=(
                user_catalog.prepare_verified_fresh_choices(
                    source,ui,source_relations,
                    return_policy_A_preview=True))
            # Projection changes only diagnostics, not selectable rows.
            ui["automatic_admission"]={
                **ui["automatic_admission"],**projected,
                "status":"V217_SOURCE_RELATION_ONLY_OTHER_PROOFS_PENDING",
                "approved_count":0,"v212_install_or_user_selection_authorized":False}
    except (source_to_catalog.CatalogBlocked,
            user_catalog.CatalogBlocked) as exc:
        raise EnvironmentBuildBlocked(
            "V216_FRESH_SOURCE_OR_UI_CONTRACT_BLOCKED:"+str(exc)) from exc
    need(source.get("game_build")==expected_game_build and
         source.get("simc_revision")==expected_simc_revision and
         ui.get("season_build")==expected_game_build and
         ui.get("simc_revision")==expected_simc_revision,
         "V216_FRESH_SEASON_BUILD_OR_SIMC_REVISION_MISMATCH")
    v191=source.get("source_provenance",{}).get("v191",{})
    v211=source.get("enchant_classification",{})
    inputs=v191.get("sha256_by_input")
    need(type(inputs) is dict and
         inputs.get("budget") is None and
         v211.get("source_manifest_sha256") is not None and
         source.get("catalog",{}).get("consumables",{}).get(
             "flask",{}).get("reference","MISSING") is None and
         source.get("catalog",{}).get("consumables",{}).get(
             "general_gems",{}).get("reference","MISSING") is None,
         "V216_FRESH_NO_HISTORICAL_BUDGET_AND_SOURCE_PROOF_REQUIRED")
    need(ui.get("status")==
             "FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY" and
         ui.get("enchant_candidates",{}).get("selectable_count")==0 and
         ui.get("existing_allowed_input_choices")=={} and
         ui.get("environment_ready") is False and
         all(ui.get(x) is None for x in ("G","J","F","O","B","T")) and
         ui.get("native_calls_now")==0 and
         ui.get("game_db_recollection_now")==0 and
         ui.get("optimizer_or_cache_mutated") is False,
         "V216_FRESH_UNVERIFIED_CHOICE_OR_BUDGET_PROMOTION")
    # Source-qualified enchant intent is independent of G/J/F/O. Publish
    # only the already prepared Policy A rows, never raw rank candidates.
    if prepared_options and enchant_display_ids and policy_A_v217_stages:
        seal_common_enchant_preparation(
            policy_A_v217_stages["stage_root"],source,prepared_options,
            enchant_display_ids,ui.get("enchant_candidates",{}).get("items",[]))
    # Reuse the already sealed v221→v266→v268 source data BEFORE checking J.
    # v268 returns selected item IDs only, not another large gem catalog.
    # Raw EffectPointsMin values are candidates, not SimC-effective ratings.
    need(source_snapshot_folder is not None or source_stage_root is None,
         "V216_FRESH_GEM_SNAPSHOT_AND_STAGE_MUST_BE_PAIRED")
    need(source_stage_root is not None or source_snapshot_folder is None,
         "V216_FRESH_GEM_SNAPSHOT_AND_STAGE_MUST_BE_PAIRED")
    gem_source = None
    gem_enchant = None
    selected_source_ids=(
        gem_layout_receipt.get(physical_gems.SOURCE_IDS_FIELD)
        if type(gem_layout_receipt) is dict else None)
    if source_snapshot_folder is not None:
        gem_source = _fresh_gem_item_source_stage(
            stage_root=source_stage_root,
            wago_folder=source_snapshot_folder,
            source_catalog_path=supplied,
            expected_game_build=expected_game_build)
        if gem_source.get("candidate_path"):
            gem_enchant=gem_enchant_stage.view(
                stage_root=source_stage_root,
                v221_candidate_path=gem_source["candidate_path"],
                build=expected_game_build,
                selected_gem_item_ids=(
                    gem_layout_receipt.get("ordinary_gem_ids")
                    if type(gem_layout_receipt) is dict else None),
                selected_source_gem_item_ids=selected_source_ids,
                selected_special_gem_item_id=(
                    gem_layout_receipt.get("special_gem_id")
                    if selected_source_ids is not None and
                       type(gem_layout_receipt) is dict else None))
    # New-season physical IDs are accepted for a SOURCE-ONLY preview only
    # when the ORIGINAL sealed v221→v266 join actually contains all IDs.
    # An input list or SHA string by itself never certifies a special gem,
    # a legal socket, effect/quality equivalence, or effective J.
    source_item_link=None
    if selected_source_ids is not None:
        need(type(selected_source_ids) is list and
             1<=len(selected_source_ids)<=64 and
             all(type(x) is int and x>0 for x in selected_source_ids) and
             len(set(selected_source_ids))==len(selected_source_ids) and
             type(gem_enchant) is dict and
             gem_enchant.get("selected_gem_v221_same_build_items_all_present") is True and
             gem_enchant.get("selected_gem_v221_item_ids_unadmitted")==
                 sorted(selected_source_ids) and
             type(gem_source) is dict and
             type(gem_source.get("source_stage")) is dict and
             type(gem_source["source_stage"].get("receipt_sha256")) is str,
             "V216_V221_SELECTED_SAME_BUILD_GEM_ITEM_SOURCE_REQUIRED")
        need(gem_enchant.get(
                 "selected_special_gem_two_CHMV_accounting_pending_source_only")
                 is not True,
             "V216_SELECTED_SPECIAL_GEM_TWO_CHMV_ACCOUNTING_PENDING")
        # One-stat or mixed primary/secondary gems must not silently lose
        # positive CHMV because special gems are excluded from ordinary J.
        need(gem_enchant.get(
                 "selected_special_gem_positive_CHMV_accounting_pending_source_only")
                 is not True,
             "V216_SELECTED_SPECIAL_GEM_POSITIVE_CHMV_ACCOUNTING_PENDING")
        source_properties=None
        if gem_enchant.get("selected_gem_v221_source_properties_complete") is True:
            props=gem_enchant.get(
                "selected_gem_v221_source_properties_unadmitted")
            keys={"item_id","gem_property_id","enchant_id","color_mask",
                  "minimum_ilevel","expansion_id"}
            need(type(props) is list and len(props)==len(selected_source_ids)
                 and [row.get("item_id") for row in props
                      if type(row) is dict]==sorted(selected_source_ids)
                 and all(type(row) is dict and set(row)==keys and
                         all(type(v) is int and v>=0
                             for v in row.values()) and
                         row["gem_property_id"]>0 for row in props),
                 "V216_SELECTED_V221_SOURCE_PROPERTY_RECORDS_DRIFT")
            source_properties=[dict(row) for row in props]
        quality_source=None
        if pinned_gem_simc_source_folder is not None:
            quality_source=_fresh_selected_gem_simc_quality_stage(
                stage_root=source_stage_root,
                seed_directory=pinned_gem_simc_source_folder,
                game_build=expected_game_build,
                simc_revision=expected_simc_revision,
                selected_item_ids=sorted(selected_source_ids))
            if quality_source.get("quality_source_authenticated") is True:
                rows=quality_source.get(
                    "selected_item_quality_unadmitted")
                need(quality_source.get("game_build")==expected_game_build
                     and quality_source.get("simc_revision")==
                        expected_simc_revision
                     and quality_source.get("selected_item_ids")==
                         sorted(selected_source_ids)
                     and type(rows) is list and
                     len(rows)==len(selected_source_ids)
                     and [row.get("item_id") for row in rows
                          if type(row) is dict]==sorted(selected_source_ids)
                     and all(type(row) is dict and
                         set(row)=={"item_id","quality","crafting_quality",
                                    "class_id","subclass_id","item_name",
                                    "item_ilevel_unscaled"}
                         and type(row["item_name"]) is str
                         and bool(row["item_name"])
                         and all(type(row[k]) is int and row[k]>=0
                                 for k in ("item_id","quality",
                                           "crafting_quality","class_id",
                                           "subclass_id","item_ilevel_unscaled"))
                         and row["class_id"]==gem_item_join.GEM_CLASS
                         for row in rows),
                     "V216_V230_SELECTED_GEM_QUALITY_SOURCE_SCOPE_DRIFT")
        special_raw=gem_enchant.get(
            "selected_special_gem_raw_effect_unadmitted")
        if special_raw is not None:
            need(type(special_raw) is dict and
                 special_raw.get("item_id")==
                     gem_layout_receipt["special_gem_id"] and
                 special_raw.get("effect_classification") in (
                     "RAW_STATIC_CHMV_POINTS_CANDIDATE_ONLY",
                     "NONSTATIC_SCALED_OR_NON_CHMV_EFFECT_PENDING",
                     "ENCHANT_ID_MISSING_FROM_SAME_BUILD_CSV") and
                 special_raw.get("missing_or_nonstatic_never_assumed_zero")
                     is True and
                 special_raw.get("simc_effective_rating_verified") is False and
                 special_raw.get("J_budget_attribution_verified") is False,
                 "V216_SPECIAL_GEM_RAW_EFFECT_SOURCE_SCOPE_DRIFT")
            vector=special_raw.get(
                "raw_static_CHMV_vector_candidate_unadmitted")
            rating=special_raw.get(
                "raw_static_CHMV_total_candidate_unadmitted")
            if vector is None:
                need(rating is None and
                     special_raw["effect_classification"]!=
                     "RAW_STATIC_CHMV_POINTS_CANDIDATE_ONLY",
                     "V216_SPECIAL_GEM_UNKNOWN_STATIC_NOT_ZERO")
            else:
                need(type(vector) is dict and
                     set(vector)==set(season_budget_contract.STATS) and
                     all(type(n) is int and n>=0 for n in vector.values())
                     and type(rating) is int and rating>0 and
                     sum(vector.values())==rating and
                     special_raw["effect_classification"]==
                         "RAW_STATIC_CHMV_POINTS_CANDIDATE_ONLY",
                     "V216_SPECIAL_GEM_RAW_STATIC_VECTOR_DRIFT")
        source_item_link={
            "selected_special_gem_raw_effect_unadmitted":special_raw,
            "selected_simc_gem_quality_source_unadmitted":quality_source,
            "selected_item_ids":sorted(selected_source_ids),
            "selected_gem_property_records_unadmitted":source_properties,
            "gem_property_source_fields_complete":source_properties is not None,
            "special_gem_source_property_unadmitted":(
                next(row for row in source_properties
                     if row["item_id"]==gem_layout_receipt["special_gem_id"])
                if source_properties is not None and
                   gem_layout_receipt["special_gem_id"] is not None else None),
            "special_gem_item_id":gem_layout_receipt["special_gem_id"],
            "v221_stage_receipt_sha256":
                gem_source["source_stage"]["receipt_sha256"],
            "enchant_source_sha256":gem_enchant["enchant_source_sha256"],
            "same_build_gem_item_join_only":True,
            "special_class_and_quality_verified":False,
            "game_socket_applicability_verified":False,
            # Compatibility diagnostic only; this is NOT a separate
            # admission gate for the nominal ordinary-gem J budget.
            "simc_effective_J_verified":False}
        source_item_link["gem_policy_A_source_and_quality_unadmitted"]=(
            _selected_gem_quality_policy_A_preview(
                source_catalog=source,source_item_link=source_item_link,
                gem_enchant=gem_enchant,
                ordinary_gem_ids=gem_layout_receipt["ordinary_gem_ids"]))
    # A staged physical gem layout is not evidence of legal game sockets.
    need(gem_layout_receipt is not None or gem_rating_by_id is None,
         "V216_GEM_LAYOUT_REQUIRED_BEFORE_RATING_MATCH")
    gem_J=None
    raw_gem_ratings=None
    # Numeric J owns exactly-two-stat ordinary gems, not single-stat
    # activation gems. This never blocks the physical SimC socket layout.
    one_stat_or_ambiguous_J=(
        type(gem_enchant) is dict and gem_enchant.get(
            "selected_ordinary_gem_two_stat_budget_eligible_unadmitted")
        is False)
    if nominal_gem_source is not None:
        # Different numeric owner than v266 raw effect points. Only a
        # matching SAME-BUILD physical v221 link may consume this preview.
        # This is still UNADMITTED until the existing source/quality and
        # v222/v212 install provider accepts it.
        need(type(gem_layout_receipt) is dict and
             type(source_item_link) is dict and
             source_item_link.get("same_build_gem_item_join_only") is True,
             "V216_NOMINAL_J_V221_PHYSICAL_SOURCE_REQUIRED")
        nominal=physical_gems.nominal_four_stat_from_season_source(
            source=nominal_gem_source,game_build=expected_game_build,
            socket_total=gem_layout_receipt["socket_total"],
            special_gem_id=gem_layout_receipt["special_gem_id"],need=need)
        need(gem_rating_by_id==nominal["rating_by_id"] and
             gem_layout_receipt["ordinary_gem_ids"]==
                nominal["ordinary_gem_ids"],
             "V216_NOMINAL_J_PHYSICAL_IDS_OR_TOTALS_DRIFT")
        one_stat_or_ambiguous_J=False
    if pinned_dbc_gem_source is not None:
        # Raw v266 points can be absent while the same-build v275 static
        # two-stat values are present. Preserve exact numeric J separately.
        _fresh_match_pinned_dbc_ordinary_j(
            preview=pinned_dbc_gem_source,layout=gem_layout_receipt,
            ratings=gem_rating_by_id,link=source_item_link,
            game_build=expected_game_build,
            simc_revision=expected_simc_revision)
        one_stat_or_ambiguous_J=False
    if native_gear_gem_source is not None:
        _fresh_match_simc_native_ordinary_j(
            preview=native_gear_gem_source,layout=gem_layout_receipt,
            ratings=gem_rating_by_id,link=source_item_link,
            game_build=expected_game_build,
            simc_revision=expected_simc_revision)
        one_stat_or_ambiguous_J=False
    if gem_layout_receipt is not None:
        if (not one_stat_or_ambiguous_J and gem_enchant is not None
                and gem_enchant.get(
                    "selected_gem_all_raw_points_known") is True):
            raw_gem_ratings=dict(gem_enchant[
                "selected_gem_raw_points_by_id_unadmitted"])
        if gem_rating_by_id is not None and not one_stat_or_ambiguous_J:
            # The four-type source retains all four verified item ratings;
            # only the occupied ordinary sockets contribute to J.
            selected_ratings=gem_rating_by_id
            if (gem_layout_receipt["socket_total"]==4 and
                    gem_layout_receipt["special_gem_id"] is not None and
                    (nominal_gem_source is not None or pinned_dbc_gem_source is not None
                     or native_gear_gem_source is not None)):
                selected_ratings={str(i):gem_rating_by_id[str(i)]
                                  for i in gem_layout_receipt["ordinary_gem_ids"]}
            gem_J=physical_gems.reconcile_observed_J(
                gem_layout_receipt,selected_ratings,need)
        elif raw_gem_ratings is not None:
            gem_J=physical_gems.reconcile_observed_J(
                gem_layout_receipt,raw_gem_ratings,need)
            gem_J={**gem_J,
                   "rating_origin":"V266_RAW_SAME_BUILD_EFFECT_POINTS_ONLY",
                   "simc_effective_rating_verified":False,
                   "highest_quality_verified":False,
                   "source_enchant_sha256":
                       gem_enchant["enchant_source_sha256"],
                   "source_v221_stage_receipt_sha256":
                       (gem_source.get("source_stage") or {}).get(
                           "receipt_sha256")}
        if gem_J is not None and pinned_dbc_gem_source is not None:
            gem_J={**gem_J,
                   "rating_origin":"PINNED_SIMC_DBC_STATIC_TWO_SECONDARY",
                   "source_v275_enchant_sha256":
                       pinned_dbc_gem_source["source_sha256"],
                   "source_v221_stage_receipt_sha256":
                       source_item_link["v221_stage_receipt_sha256"],
                   "highest_quality_verified":False}
        if gem_J is not None and native_gear_gem_source is not None:
            gem_J={**gem_J,
                   "rating_origin":"SIMC_NATIVE_CONTROLLED_TWO_SECONDARY",
                   "source_v296_static_source_sha256":
                       native_gear_gem_source["source_sha256"],
                   "source_v221_stage_receipt_sha256":
                       source_item_link["v221_stage_receipt_sha256"],
                   "highest_quality_verified":False}
        if gem_J is not None and nominal_gem_source is not None:
            gem_J={**gem_J,
                   "rating_origin":"SEASON_NOMINAL_PER_ITEM_TOTAL_SOURCE",
                   "nominal_source_sha256":
                       nominal_gem_source["source_sha256"],
                   "nominal_source_game_build":expected_game_build,
                   "source_v221_stage_receipt_sha256":
                       gem_source["source_stage"]["receipt_sha256"],
                   "v266_effect_points_numeric_required":False,
                   "quality_and_official_admission_verified":False}
        numeric_evidence=(
            ([budget_evidence] if budget_evidence is not None else [])+
            (list(standard_budget_evidence_by_ilevel.values())
             if type(standard_budget_evidence_by_ilevel) is dict else []))
        for row in numeric_evidence:
            proof=(row.get("components",{}).get("J")
                   if type(row) is dict and
                   type(row.get("components")) is dict else None)
            if type(proof) is dict and type(proof.get("rating")) is int:
                need(gem_J is not None,
                     "V216_J_PHYSICAL_ID_RATING_LINK_MISSING")
                # v266 raw points are NOT an exact SimC-effective rating.
                # Do not reject an independently verified J based on them.
                if gem_rating_by_id is not None:
                    need(proof["rating"]==gem_J["J_candidate_unadmitted"],
                         "V216_J_RATING_DISAGREES_WITH_PHYSICAL_GEM_IDS")
    # A caller may supply source-bound numeric evidence before a v098 profile
    # exists. Only arithmetic/identity is tested here: a self-declared
    # "verified" label cannot authenticate Wago/SimC/Native provenance.
    # The top-level G/J/F/O/B/T remain null and installation remains blocked.
    existing_G_rows = None
    if g_native_receipt_paths_by_ilevel is not None:
        existing_G_rows = _reuse_observed_G_native_receipts(
            catalog=source,
            receipt_paths_by_ilevel=g_native_receipt_paths_by_ilevel)
    v277_G_preview, budget_evidence = _reuse_v277_G_in_preprofile(
        catalog=source, target_ilevel=target_ilevel,
        native_G=zero_history_native_G, budget_evidence=budget_evidence)
    # Consume already-measured ilvl rows using v262/v222, not a new engine.
    need((standard_budget_evidence_by_ilevel is None) ==
         (standard_budget_reference_track is None),
         "V216_STANDARD_BUDGET_LEVELS_AND_TRACK_MUST_BE_PAIRED")
    # A normal Environment Build already has the actual v234 observed-G
    # receipt. When J/F/O evidence is present but G was not transcribed,
    # construct that one v222 G component directly from the Native bytes.
    # It is still a candidate arithmetic input, not environment admission.
    native_G_filled_levels=[]
    if (existing_G_rows is not None
            and standard_budget_evidence_by_ilevel is not None):
        # Incremental rows: already supplied source-bound G components
        # need no repeat receipt read. Only missing G needs an observation;
        # any supplied observation must still belong to this exact table.
        need(set(existing_G_rows)<=set(standard_budget_evidence_by_ilevel),
             "V216_G_NATIVE_V262_LEVEL_SET_MISMATCH")
        populated={}
        for level,evidence in standard_budget_evidence_by_ilevel.items():
            need(type(evidence) is dict and
                 type(evidence.get("components")) is dict,
                 "V216_GJFO_EVIDENCE_COMPONENTS_OBJECT_REQUIRED")
            components=evidence["components"]
            observed=existing_G_rows.get(level)
            if observed is not None and standard_budget_reference_track in (
                    "general","fury_dual_2h"):
                # v234 observations identify the exact measured DPS spec.
                # Do not relabel Fury's distinct G as general, or vice versa.
                cls,sp=observed.get("class"),observed.get("spec")
                need(type(cls) is str and type(sp) is str and
                     simc_representative.chooser.contracts.lookup(cls,sp) is not None and
                     (("fury_dual_2h" if (cls,sp)==("warrior","fury")
                       else "general")==standard_budget_reference_track),
                     "V216_G_NATIVE_REFERENCE_TRACK_MISMATCH")
            if components.get("G") is None:
                need(observed is not None,
                     "V216_G_NATIVE_MISSING_LEVEL_OBSERVATION")
                need(observed["generic_G_numeric_reference_usable"] is True,
                     "V216_G_NATIVE_GENERIC_PHYSICAL_CONDITIONS_MISSING")
                rounded=observed["standardization"]
                g_component={
                    "rating":rounded["standardized_G"],
                    "game_build":source["game_build"],
                    "source_catalog_manifest_sha256":source["manifest_sha256"],
                    "source_sha256":observed["native_json2_sha256"],
                    "source_verification":"EXACT_NATIVE",
                    "standardization":rounded,
                    "reference_track":standard_budget_reference_track,
                }
                populated[level]={
                    **evidence,
                    "components":{**components,"G":g_component}}
                native_G_filled_levels.append(level)
            else:
                populated[level]=evidence
        standard_budget_evidence_by_ilevel=populated
    standard_table = None
    if standard_budget_evidence_by_ilevel is not None:
        try:
            standard_table = standardized_budget_rows.build(
                source_catalog=source, source_artifact_sha256=raw_sha,
                evidence_by_ilevel=standard_budget_evidence_by_ilevel,
                reference_track=standard_budget_reference_track)
        except season_budget_contract.SeasonBudgetBlocked as exc:
            raise EnvironmentBuildBlocked(
                "V216_STANDARD_BUDGET_ROWS_INVALID:" + str(exc)) from exc
        if target_ilevel is not None:
            need(target_ilevel in standard_budget_evidence_by_ilevel,
                 "V216_TARGET_ILEVEL_G_OBSERVATION_NOT_PROVIDED")
            target_evidence = standard_budget_evidence_by_ilevel[target_ilevel]
            need(budget_evidence is None or budget_evidence == target_evidence,
                 "V216_STANDARD_BUDGET_TARGET_EVIDENCE_CONFLICT")
            budget_evidence = target_evidence
    if existing_G_rows is not None and standard_table is not None:
        for level,native_row in existing_G_rows.items():
            component=standard_budget_evidence_by_ilevel[level]["components"]["G"]
            need(component.get("source_sha256")==
                     native_row["native_json2_sha256"] and
                 component.get("standardization")==
                     native_row["standardization"],
                 "V216_G_NATIVE_V222_OBSERVATION_DRIFT")
    need(budget_evidence is not None or manual_final_T is None,
         "V216_PREPROFILE_BUDGET_INPUT_INCOMPLETE")
    proposed_budget = None
    if budget_evidence is not None:
        try:
            proposed_budget = season_budget_contract.preprofile_budget(
                source_catalog=source, source_artifact_sha256=raw_sha,
                evidence=budget_evidence, target_ilevel=target_ilevel,
                manual_final_T=manual_final_T)
        except season_budget_contract.SeasonBudgetBlocked as exc:
            raise EnvironmentBuildBlocked(
                "V216_PREPROFILE_GJFO_ARITHMETIC_BLOCKED:" + str(exc)
            ) from exc
    # Existing focused v216 callers can supply a minimal v196 mock
    # without per-item diagnostic detail. Do not reinterpret absent proof
    # data as zero missing items or as approved product choices.
    admission=ui.get("automatic_admission") or {}
    # The normal existing Policy A preview already knows which optional
    # numeric proofs are missing. Convert ONLY those same sealed failures
    # into bounded, source-identity-linked recovery work; never treat a
    # missing E as zero or make all optional enchants a mandatory Build gate.
    E_repair=(auto_admission.plan_optional_permanent_enchant_budget_repair(
        source,source_relations,
        admission.get("per_item_missing_reasons") or {},
        target_ilevel=target_ilevel) if source_relations else None)
    payload={
        "schema":FRESH_SOURCE_PREFLIGHT_SCHEMA,
        "status":"FRESH_SOURCE_CANDIDATES_VALID_GJFO_PENDING_NOT_INSTALLED",
        "game_build":expected_game_build,
        "simc_revision":expected_simc_revision,
        "source_artifact_sha256":raw_sha,
        "source_catalog_manifest_sha256":source["manifest_sha256"],
        "simc_source_manifest_sha256":v211["source_manifest_sha256"],
        "gear_candidates":source["catalog"]["gear"]["count"],
        "tier_pieces":source["catalog"]["tier"]["piece_count"],
        "enchant_candidates":ui["enchant_candidates"]["total"],
        "approved_new_choices":0,
        "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
        "environment_ready":False,
        # Only the base G/J/F/O and executable profile are core Build
        # dependencies. Optional enchants/consumables lacking Policy A
        # proof must be held per item, not block an otherwise verified base.
        "requires":["G/J/F/O_VERIFIED_SOURCE_RECEIPTS",
                    "NEW_SEASON_VERSIONED_ENVIRONMENT_MANIFEST_INSTALL"],
        "optional_choice_requires":[
                    "POLICY_A_EXACT_ITEM_PROOFS_WHEN_SELECTED"],
        "optional_policy_A_evidence_unadmitted":{
            "schema":admission.get("schema"),
            "source_catalog_manifest_sha256":source["manifest_sha256"],
            "source_catalog_artifact_sha256":raw_sha,
            "candidate_count":ui["enchant_candidates"]["total"],
            "pending":admission.get("pending"),
            "per_item_missing_reasons":dict(
                admission.get("per_item_missing_reasons") or {}),
            "per_item_conflict_reasons":dict(
                admission.get("per_item_conflict_reasons") or {}),
            "static_E_repair_plan_unadmitted":E_repair,
            "source_evidence_projection_provided":bool(admission),
            "v217_source_relation_receipt_count":len(source_relations),
            "v217_source_relation_scoped_only":True,
            "original_v217_source_relation_receipts_internal":
                dict(source_relations),
            "prepared_verified_options_unpublished":prepared_options,
            "verified_options_published":False,
            "affects_verified_base_GJFO":False},
        "source_retrieval_authenticated_by_this_stage":False,
        "native_calls":0,"network_calls":0,"cache_mutations":0,
    }
    if gem_source is not None:
        payload["fresh_gem_item_source_candidates"] = gem_source
        payload["requires"].append(
            "GEM_J_HIGHEST_QUALITY_ORDINARY_RATING_AND_REAL_SOCKET_SOURCE_PENDING")
    if gem_enchant is not None:
        payload["fresh_gem_raw_enchant_points_source"] = gem_enchant
    if gem_layout_receipt is not None:
        payload["physical_gem_layout_unadmitted"] = gem_layout_receipt
        if one_stat_or_ambiguous_J:
            payload["ordinary_gem_J_two_stat_requirement_pending"]=True
            payload["requires"].append(
                "ORDINARY_GEM_J_REQUIRES_EXACTLY_TWO_SECONDARY_STATS")
        if source_item_link is not None:
            payload["selected_v221_gem_item_relation_unadmitted"]=source_item_link
            payload["requires"].append(
                "SPECIAL_GEM_EXACT_ROLE_QUALITY_AND_REAL_SOCKET_COUNTS_PENDING")
        if raw_gem_ratings is not None:
            payload["physical_gem_raw_rating_by_id_unadmitted"] = (
                dict(raw_gem_ratings))
            payload["physical_gem_raw_rating_source_only"] = True
        payload["requires"].append(
            "REAL_SOCKET_COUNTS_AND_HIGHEST_QUALITY_GEM_SOURCE_PENDING")
        if gem_J is not None:
            payload["physical_gem_J_arithmetic_unadmitted"] = {
                **gem_J,
                "J_accounting_policy":"SUM_SELECTED_ORDINARY_GEM_RATINGS",
                "special_gem_count_in_J":0,
                "simc_effective_rating_is_budget_gate":False}
        else:
            payload["requires"].append(
                "PHYSICAL_GEM_ITEM_BY_ID_CHMV_RATING_SOURCE_PENDING")
    if v277_G_preview is not None:
        payload["v277_native_G_preprofile_unadmitted"] = v277_G_preview
    if proposed_budget is not None:
        payload["proposed_budget_arithmetic_unadmitted"] = proposed_budget
        # Carry the exact already-consumed v222 G component, including its
        # original source identity. This is a numeric source-only projection:
        # preprofile_budget does not authenticate the source itself.
        payload["v222_G_component_reference_unadmitted"] = dict(
            budget_evidence["components"]["G"])
        # Follow the already-verified original source receipts. Missing
        # applicability/rating facts are resolved per item, not by a second
        # global or independent source-certification engine.
        payload["requires"].append(
            "GJFO_EXISTING_SOURCE_RECEIPT_AND_SELECTED_ITEM_LINK_PENDING")
    if standard_table is not None:
        payload["standardized_ilevel_budget_rows_unadmitted"] = standard_table
    if native_G_filled_levels:
        payload["G_levels_filled_from_existing_v234_native"] = sorted(
            native_G_filled_levels)
    if existing_G_rows is not None:
        payload["measured_ilevel_G_from_existing_native_unadmitted"] = (
            [existing_G_rows[k] for k in sorted(existing_G_rows)])
    if simc_effect_snapshot_case is not None:
        payload["simc_native_effect_rating_delta_unadmitted"] = (
            _existing_simc_native_effect_snapshot(
                candidate=simc_effect_snapshot_case,
                simc_revision=expected_simc_revision))
    return {**payload,"preflight_sha256":
        digest(canonical(payload).encode("utf8"))}



def _join_authenticated_season_source(*,stage_root,output_dir,
                                      expected_game_build,discovered,
                                      wago_stage_receipt,
                                      verified_tables=None,
                                      reuse_sealed_scope=False):
    if not discovered.get("season_join_ready"):
        return {"status":"AUTHENTICATED_SEASON_JOIN_NOT_READY",
                "candidate_path":None,"stage":None,
                "season_membership_verified":False}
    report_path=pathlib.Path(discovered["source_report_path"])
    report=json.loads(report_path.read_text(encoding="utf8"))
    rel="source/v163_unapproved_candidates_token_provenance.json"
    path=pathlib.Path(stage_root)/rel
    code=stage_engine.module_dependency_fingerprint(
        [pathlib.Path(season_join.__file__),
         pathlib.Path(stage_engine.__file__)])
    report_sha=digest(report_path.read_bytes())
    def inputs(scope):
        return {"game_build":expected_game_build,
                "wago_receipt_sha256":wago_stage_receipt,
                "v155_sha256":report_sha,
                "scope":scope,"code_sha256":code["sha256"]}
    def project(stage,scope):
        return {"status":"DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING",
                "candidate_path":str(path.resolve()),
                "stage":{k:v for k,v in stage.items() if k!="result"},
                "source_scope":scope,"season_membership_verified":False,
                "G":None,"J":None,"F":None,"O":None}
    if reuse_sealed_scope:
        try:
            # Prior scope is a locator only. Verify its exact original
            # current v163 input identity and actual sealed output bytes.
            need(not path.is_symlink() and path.is_file()
                 and path.stat().st_size<=25_000_000,
                 "V216_ORIGINAL_SEASON_JOIN_PATH_INVALID")
            doc=json.loads(path.read_text("utf8"))
            scope=doc["auto_source_scope"]
            need(doc.get("schema")==season_join.SCHEMA
                 and doc.get("build")==expected_game_build
                 and doc.get("source_provider")=="WAGO_TOOLS_PINNED_DB2_WCL_LIVE"
                 and doc.get("snapshot_receipt_sha256")==
                     digest((output_dir/"receipt.json").read_bytes())
                 and doc.get("db2_display_season_id")==scope["db2_display_season_id"]
                 and doc.get("full_season_completeness_confirmed") is False
                 and doc.get("old_item_catalog_imported") is False
                 and doc.get("simc_native_calls")==0,
                 "V216_ORIGINAL_SEASON_JOIN_SCOPE_DRIFT")
            stage=stage_engine.verify_stage(root=stage_root,
                stage_id="fresh-v163-token-provenance",
                stage_version="live-unique-scope-token-provenance-1",
                inputs=inputs(scope),outputs={"candidate":rel})
            return {**project(stage,scope),"installed_common_scope_reused":True}
        except (OSError,ValueError,KeyError,TypeError):
            pass
    try:
        scope=season_join.discover_unique_live_scope(output_dir,report)
    except season_join.JoinBlocked as exc:
        return {"status":"LIVE_SEASON_SCOPE_AMBIGUOUS_PENDING",
                "reason":str(exc).split(":",1)[0],
                "candidate_path":None,"stage":None,
                "season_membership_verified":False}
    def execute():
        result=season_join.build_index(
            output_dir,report,raid_zone=scope["raid_zone"],
            mplus_zone=scope["mplus_zone"],
            build=expected_game_build,expansion_id=scope["expansion_id"],
            wcl_expansion_id=scope.get("wcl_expansion_id"),
            verified_tables=verified_tables)
        result["auto_source_scope"]=scope
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(result,sort_keys=True,indent=2,
                        ensure_ascii=False,allow_nan=False)+"\n",encoding="utf8")
    def validate(outputs):
        doc=json.loads(outputs["candidate"].read_text("utf8"))
        return (doc.get("schema")==season_join.SCHEMA
                and doc.get("build")==expected_game_build
                and doc.get("auto_source_scope")==scope
                and doc.get("db2_display_season_id")==scope["db2_display_season_id"]
                and doc.get("full_season_completeness_confirmed") is False
                and doc.get("old_item_catalog_imported") is False
                and doc.get("simc_native_calls")==0)
    try:
        stage=stage_engine.execute_stage(
            root=stage_root,stage_id="fresh-v163-token-provenance",
            stage_version="live-unique-scope-token-provenance-1",
            inputs=inputs(scope),
            outputs={"candidate":rel},execute=execute,validate=validate)
    except stage_engine.StageExecutionBlocked as exc:
        raise EnvironmentBuildBlocked(
            "V216_FRESH_V163_STAGE_BLOCKED:"+str(exc)) from exc
    return project(stage,scope)


def _derived_source_generation(family,inputs):
    """Content-address a derived output, not a new acquisition or admission.

    Only the actual source inputs and compiler policy select a generation.
    Previous output paths/receipts remain immutable for installed profiles.
    Do not use SimC revision, timestamp, user or target ilvl as source keys.
    """
    return family+"-"+digest(canonical(inputs).encode("utf8"))[:24]


def _sealed_season_raw_source(*,root,source_id,build,url,relative,
                              obtain,validate_bytes):
    """Same-build raw acquisition independent of derivative code changes.

    Reuses the existing v217 engine. Failed optional fetches stay RUNNING
    and can recover on a later request; no incomplete payload is promoted.
    The source contract is stable and contains no compiler/revision hash.
    """
    target=pathlib.Path(root)/relative
    def execute():
        raw=obtain()
        need(validate_bytes(raw),"SEASON_RAW_SOURCE_INVALID")
        stage_engine._atomic_write(target,raw)
    def validate(outputs):
        try:return validate_bytes(outputs["raw"].read_bytes()) is True
        except (OSError,ValueError,TypeError,KeyError):return False
    receipt=stage_engine.execute_stage(
        root=root,stage_id=source_id,stage_version="same-build-raw-v1",
        inputs={"game_build":build,"source_url":url},
        outputs={"raw":relative},execute=execute,validate=validate)
    raw=target.read_bytes()
    return target,raw,receipt["receipt_sha256"]


def _fresh_ordinary_gear_source_stage(*, stage_root, wago_folder, build,
                                     linked, transport=None, include_delve=False):
    """Reuse v165->v166->v167 from the authenticated v163 seasonal source.

    One additional same-build Retail ItemXItemEffect relation distinguishes
    a direct effect-record candidate from a plain-gear candidate. This is a
    source classification, not SimC effect certification, season-wide gear
    completeness, target-ilvl G, or an installed representative profile.
    Supplementary Delve is the approved v162 public source, joined only
    to the existing pinned ItemSparse. No legacy J/F or old gear seed.
    """
    if not linked.get("candidate_path"):
        return {"status":"FRESH_GEAR_AUTHENTICATED_RAID_SOURCE_PENDING",
                "candidate_path":None,"network_calls_by_stage":0,
                "season_representative_verified":False}
    root=pathlib.Path(stage_root)
    source_path=pathlib.Path(linked["candidate_path"])
    sparse=pathlib.Path(wago_folder)/"ItemSparse.csv"
    item=pathlib.Path(wago_folder)/"Item.csv"
    need(source_path.is_file() and not source_path.is_symlink()
         and sparse.is_file() and not sparse.is_symlink()
         and item.is_file() and not item.is_symlink(),
         "V216_FRESH_GEAR_SOURCE_FILES_MISSING")
    raw_source=source_path.read_bytes()
    try:
        source=json.loads(raw_source)
    except ValueError as exc:
        raise EnvironmentBuildBlocked("V216_FRESH_GEAR_V163_JSON_INVALID") from exc
    need(source.get("schema")==season_join.SCHEMA
         and source.get("build")==build
         and source.get("source_provider")=="WAGO_TOOLS_PINNED_DB2_WCL_LIVE"
         and source.get("old_item_catalog_imported") is False,
         "V216_FRESH_GEAR_V163_SOURCE_MISMATCH")
    # Keep the old direct fixture / historical route unchanged.
    # Production derives a new immutable generation from raw-source identity.
    rel="source/v254_fresh_ordinary_gear_"
    paths={"effect":rel+"ItemXItemEffect.csv",
           "pool":rel+"v165_pool.json",
           "compact":rel+"v166_compact.json",
           "candidate":rel+"v167_candidates.json"}
    source_identity=stage_engine.module_dependency_fingerprint([
        pathlib.Path(source_gear_pool.__file__),
        pathlib.Path(compact_gear_db.__file__),
        pathlib.Path(product_gear_db.__file__),
        pathlib.Path(stage_engine.__file__),
        *([pathlib.Path(delve_provider.__file__)] if include_delve else [])])
    attempted=[0]
    def previous_effect():
        # Import a previously sealed raw effect relation, not a previous
        # catalog's membership decisions. Older output bytes stay untouched.
        if not include_delve:return None
        for stage_id,old_rel,has_delve in (
            ("fresh-ordinary-gear-source-candidates",
             "source/v254_fresh_ordinary_gear_",False),
            ("fresh-selectable-gear-with-delve-v697","source/v697_gear_",True)):
            old_paths={"effect":old_rel+"ItemXItemEffect.csv",
                       "pool":old_rel+"v165_pool.json",
                       "compact":old_rel+"v166_compact.json",
                       "candidate":old_rel+"v167_candidates.json"}
            if has_delve:old_paths["delve"]=old_rel+"v162_delve.json"
            try:
                old_files,receipt_path=stage_engine._safe_paths(root,stage_id,old_paths)
                receipt=stage_engine._read_receipt(receipt_path)
                if (receipt.get("status")!="COMPLETE" or
                    receipt.get("stage_id")!=stage_id or
                    receipt.get("output_paths")!=old_paths):
                    continue
                stage_engine._verify_outputs(receipt,old_files)
                old_pool=json.loads((root/old_paths["pool"]).read_text("utf8"))
                if old_pool.get("build")!=build:continue
                raw=(root/old_paths["effect"]).read_bytes()
                if (0<len(raw)<=12_000_000 and
                    digest(raw)==old_pool.get("item_x_item_effect_csv_sha256")):
                    return raw
            except (stage_engine.StageExecutionBlocked,OSError,ValueError,TypeError):
                continue
        return None
    url="https://wago.tools/db2/ItemXItemEffect/csv?"+urlencode(
        {"build":build,"locale":"enUS"})
    def obtain_effect():
        raw=previous_effect()
        if raw is not None:return raw
        req=Request(url,headers={
            "User-Agent":"SIMC-Secondary-Environment-Gear/1.0",
            "Accept":"text/csv"})
        attempted[0]+=1
        with (urlopen if transport is None else transport)(
                req,timeout=75) as response:
            need(response.status==200,"V216_FRESH_GEAR_HTTP_NON_200")
            parts=[]
            total=0
            while True:
                chunk=response.read(262144)
                if not chunk:break
                total+=len(chunk)
                need(total<=12_000_000,"V216_FRESH_GEAR_HTTP_SIZE_LIMIT")
                parts.append(chunk)
        need(total>0,"V216_FRESH_GEAR_EMPTY_EFFECT_SOURCE")
        return b"".join(parts)
    def effect_valid(raw):
        # The existing v165 classifier remains the relation parser.
        return bool(0<len(raw)<=12_000_000 and
            b"ItemID" in raw.split(b"\n",1)[0] and
            b"ItemEffectID" in raw.split(b"\n",1)[0])
    def obtain_delve():
        attempted[0]+=1
        return delve_provider.download(
            delve_provider.SOURCE_URL,delve_provider.MAX_SOURCE_BYTES,
            transport=(urlopen if transport is None else transport))
    def delve_valid(raw):
        return bool(delve_provider.source_rows(raw))
    generation_inputs={"game_build":build,"v163_sha256":digest(raw_source),
        "v163_stage_receipt":(linked.get("stage") or {}).get("receipt_sha256"),
        "code_sha256":source_identity["sha256"]}
    raw_delve=None
    wcl_report=None
    effect=None
    effect_receipt=None
    stage_id="fresh-ordinary-gear-source-candidates"
    stage_version="v165-v167-wago-no-legacy-budget-v1"
    if include_delve:
        # Use the existing sealed authenticated WCL report only. No new
        # API search and no scan of unregistered world/field bosses.
        if source.get("auto_source_scope"):
            try:
                f,p=stage_engine._safe_paths(root,"fresh-v155",
                    {"report":"source/season_api_report.json"})
                receipt=stage_engine._read_receipt(p)
                need(receipt.get("stage_id")=="fresh-v155" and
                     receipt.get("status")=="COMPLETE" and
                     receipt.get("output_paths")=={"report":"source/season_api_report.json"},
                     "WCL_SUPPLEMENTARY_SOURCE_NOT_SEALED")
                stage_engine._verify_outputs(receipt,f)
                raw=(root/"source/season_api_report.json").read_bytes()
                report=json.loads(raw)
                need(report.get("schema")=="v155_season_discovery_provider_probe_v1"
                     and report.get("mode")=="LIVE_AUTHENTICATED_BOUNDED",
                     "WCL_SUPPLEMENTARY_SCOPE_INVALID")
                scope=source["auto_source_scope"]
                zones=source["wcl_zone_ids"]
                for key in ("raid","mplus"):
                    zone=season_join.named_zone(report,scope[key+"_zone"],
                        wcl_expansion_id=scope.get("wcl_expansion_id"))
                    need(zone.get("zone_id")==zones[key],"WCL_SUPPLEMENTARY_ZONE_DRIFT")
                wcl_report=report
                generation_inputs["wcl_report_sha256"]=digest(raw)
                generation_inputs["wcl_source_receipt"]=receipt["receipt_sha256"]
            except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
                    OSError,ValueError,KeyError,TypeError):
                wcl_report=None
        try:
            effect,raw,effect_receipt=_sealed_season_raw_source(
                root=root,source_id="season-gear-effect-raw",build=build,url=url,
                relative="source/raw_gear_effect.csv",
                obtain=obtain_effect,validate_bytes=effect_valid)
            generation_inputs["effect_sha256"]=digest(raw)
            generation_inputs["effect_source_receipt"]=effect_receipt
            del raw
        except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
                OSError,ValueError,TypeError) as exc:
            return {"status":"FRESH_GEAR_SOURCE_OR_JOIN_PENDING",
                    "reason":str(exc).split(":",1)[0],"candidate_path":None,
                    "network_calls_by_stage":attempted[0],
                    "season_representative_verified":False}
        try:
            _,raw_delve,delve_receipt=_sealed_season_raw_source(
                root=root,source_id="season-delve-pool-raw",build=build,
                url=delve_provider.SOURCE_URL,relative="source/raw_delve_pool.json",
                obtain=obtain_delve,validate_bytes=delve_valid)
            generation_inputs["delve_sha256"]=digest(raw_delve)
            generation_inputs["delve_source_receipt"]=delve_receipt
        except (stage_engine.StageExecutionBlocked,delve_provider.SourceBlocked,
                EnvironmentBuildBlocked,OSError,ValueError,TypeError,KeyError):
            raw_delve=None
            generation_inputs["delve_sha256"]=None
            generation_inputs["delve_source_receipt"]=None
        # A recovered provider, revised source or changed classification
        # produces a separate generation without rewriting older catalogues.
        stage_id=_derived_source_generation("season-gear-catalog",generation_inputs)
        rel="source/"+stage_id+"/"
        paths={"pool":rel+"v165_pool.json","compact":rel+"v166_compact.json",
               "candidate":rel+"v167_candidates.json","delve":rel+"v162_delve.json"}
        stage_version="derived-gear-catalog-v1"
    extend=include_delve and bool(source.get("snapshot_receipt_sha256"))
    if extend:paths["expanded_source"]=rel+"v163_selectable_extension.json"
    def execute():
        effect_path=effect
        if not include_delve:
            effect_path=root/paths["effect"]
            effect_path.parent.mkdir(parents=True,exist_ok=True)
            effect_path.write_bytes(obtain_effect())
        delve=None
        if include_delve:
            if raw_delve is not None:
                try:
                    delve=delve_provider.assemble(raw_delve,sparse.read_bytes(),
                        build=build,expansion_id=source["db2_expansion_id"])
                except (delve_provider.SourceBlocked,OSError,ValueError,TypeError,KeyError):
                    pass
            note={"status":("SUPPLEMENTARY_SOURCE_PENDING" if delve is None else
                            "SUPPLEMENTARY_SOURCE_PARTIAL" if delve["unresolved_count"]
                            else "SUPPLEMENTARY_SOURCE_OBSERVED"),"report":delve}
            target=root/paths["delve"]
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(note,ensure_ascii=False,
                sort_keys=True,indent=2)+"\n","utf8")
        # No installed J/F numbers are inputs to a catalogue derivation.
        effective_source=source
        if extend:
            effective_source,pool,compact=compact_gear_db.compile_season_catalog(
                source,delve,pathlib.Path(wago_folder),effect_path,wcl_report=wcl_report)
            effective_source["parent_v163_sha256"]=digest(raw_source)
            target=root/paths["expanded_source"]
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(effective_source,sort_keys=True,
                ensure_ascii=False,indent=2,allow_nan=False)+"\n","utf8")
        else:
            pool,compact=compact_gear_db.compile_catalog(
                effective_source,delve,item,sparse,effect_path,
                delve_selectable_only=include_delve)
        candidate=product_gear_db.from_v166(compact)
        for name,payload in (("pool",pool),("compact",compact),
                             ("candidate",candidate)):
            target=root/paths[name]
            target.write_text(json.dumps(payload,ensure_ascii=False,
                sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf8")
    def validate(outputs):
        pool=json.loads(outputs["pool"].read_text(encoding="utf8"))
        compact=json.loads(outputs["compact"].read_text(encoding="utf8"))
        candidate=json.loads(outputs["candidate"].read_text(encoding="utf8"))
        note=(json.loads(outputs["delve"].read_text("utf8"))
              if include_delve else {})
        delve=note.get("report")
        supplementary_ok=(
            (delve is None and pool.get("supplementary_localbots_status")==
                "OPTIONAL_SOURCE_NOT_COLLECTED") or
            (type(delve) is dict and delve.get("db2_build")==build and
             delve.get("db2_expansion_id")==source["db2_expansion_id"] and
             pool.get("supplementary_localbots_status")==
                "SAME_BUILD_SUPPLEMENTARY_SOURCE"))
        return (pool.get("build")==build
                and pool.get("item_x_item_effect_csv_sha256")==
                    (generation_inputs["effect_sha256"] if include_delve
                     else digest(outputs["effect"].read_bytes()))
                and supplementary_ok
                and pool.get("consumable_budget_reference") is None
                and pool.get("consumable_budget_source_mode")==
                    "NEW_SEASON_J_F_BUDGET_EVIDENCE_PENDING"
                and pool.get("G") is None and pool.get("B") is None
                and pool.get("T") is None
                and compact.get("season_build")==build
                and compact.get("no_old_catalog_seed") is True
                and candidate.get("season_build")==build
                and candidate.get("item_count")==compact.get(
                    "current_candidate_count")
                and product_gear_db.validate(candidate) is candidate)
    try:
        stage=stage_engine.execute_stage(
            root=root,stage_id=stage_id,stage_version=stage_version,
            inputs=generation_inputs,
            outputs=paths,execute=execute,validate=validate)
    except (stage_engine.StageExecutionBlocked,
            source_gear_pool.CatalogBlocked,
            compact_gear_db.GearDbBlocked,
            product_gear_db.GearBlocked,
            EnvironmentBuildBlocked,OSError,ValueError) as exc:
        return {"status":"FRESH_GEAR_SOURCE_OR_JOIN_PENDING",
                "reason":str(exc).split(":",1)[0],
                "candidate_path":None,
                "network_calls_by_stage":attempted[0],
                "season_representative_verified":False}
    candidate_bytes=(root/paths["candidate"]).read_bytes()
    result=json.loads(candidate_bytes)
    # The original v254 source and its public rows must agree item-by-item
    # before declaring the automatic A7 user-choice source join reviewed.
    # This is a separate small v217 stage: it NEVER refetches 62MB Wago or
    # asks an AI to select item IDs. Missing optional sources remain pending
    # without blocking unrelated G/J/F/O representative construction.
    delve_note=(json.loads((root/paths["delve"]).read_text("utf8"))
                if include_delve else {})
    delve=delve_note.get("report")
    effective_source_raw=((root/paths["expanded_source"]).read_bytes()
                          if extend else raw_source)
    effective_source=json.loads(effective_source_raw) if extend else source
    if extend:
        need(effective_source.get("parent_v163_sha256")==digest(raw_source),
             "SELECTABLE_EXTENSION_PARENT_DRIFT")
    source_sha=digest(effective_source_raw)
    candidate_sha=digest(candidate_bytes)
    a7_code=stage_engine.module_dependency_fingerprint([
        pathlib.Path(a7_source_contract.__file__),
        pathlib.Path(source_gear_pool.__file__),
        pathlib.Path(product_gear_db.__file__),
        pathlib.Path(stage_engine.__file__)])
    audit_inputs={"game_build":build,"v163_sha256":source_sha,
        "v167_sha256":candidate_sha,"v254_receipt_sha256":stage["receipt_sha256"],
        "code_sha256":a7_code["sha256"]}
    audit_stage_id=(_derived_source_generation("season-gear-provenance",audit_inputs)
                    if include_delve else "fresh-a7-auto-public-choice-provenance")
    a7_path=("source/"+audit_stage_id+".json" if include_delve else
             "source/v405_a7_auto_public_choice_provenance.json")
    a7_target=root/a7_path
    def audit_execute():
        report=a7_source_contract.assess(
            source=effective_source,catalog=result,expected_game_build=build,
            source_report_sha256=source_sha,candidate_sha256=candidate_sha,
            delve=delve)
        a7_target.parent.mkdir(parents=True,exist_ok=True)
        a7_target.write_text(json.dumps(
            report,sort_keys=True,indent=2,ensure_ascii=False,
            allow_nan=False)+"\n",encoding="utf8")
    def audit_validate(outputs):
        doc=json.loads(outputs["a7_provenance"].read_text(encoding="utf8"))
        return (doc.get("schema")==a7_source_contract.SCHEMA
                and doc.get("status")==
                    "A7_PUBLIC_CANDIDATE_ORIGINS_AUTO_RECONCILED_SOURCE_ONLY"
                and doc.get("game_build")==build
                and doc.get("original_v163_sha256")==source_sha
                and doc.get("v167_candidate_sha256")==candidate_sha
                and doc.get("item_eligibility_requires_wse") is False
                and doc.get("manually_selected_item_ids") is False
                and doc.get("effect_or_simc_certification") is False
                and doc.get("final_product_e2e") is False
                and doc.get("additional_api_calls")==0
                and doc.get("native_calls")==0)
    try:
        a7_stage=stage_engine.execute_stage(
            root=root,stage_id=audit_stage_id,
            stage_version="v405-source-choice-proof-v1",inputs=audit_inputs,
            outputs={"a7_provenance":a7_path},
            execute=audit_execute,validate=audit_validate)
        a7_info={
            "status":"A7_AUTO_SOURCE_CHOICE_PROVENANCE_SEALED_ONLY",
            "candidate_provenance_verified":True,
            "receipt_path":str(a7_target.resolve()),
            "source_stage":{k:v for k,v in a7_stage.items() if k!="result"},
            "additional_network_calls":0,"native_calls":0,
            "final_user_e2e_verified":False}
    except (stage_engine.StageExecutionBlocked,
            a7_source_contract.SourceContractBlocked,
            product_gear_db.GearBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        a7_info={
            "status":"A7_SOURCE_CHOICE_PROVENANCE_PENDING",
            "candidate_provenance_verified":False,
            "reason":str(exc).split(":",1)[0],
            "receipt_path":None,
            "additional_network_calls":0,"native_calls":0,
            "final_user_e2e_verified":False}
    extension=effective_source.get("selectable_source_extension")
    coverage=None
    if extension is not None:
        public_trinkets={r["item_id"] for r in result["items"]
                         if r["category"]=="trinket"}
        coverage=[]
        for row in extension.get("mplus_dungeon_review",[]):
            current=set(row["current_trinket_ids"])
            eligible=current|set(row.get("rotation_unscoped_admitted_trinket_ids",[]))
            coverage.append({**row,
                "registered_current_trinket_ids":sorted(current&public_trinkets),
                "missing_current_trinket_ids":sorted(current-public_trinkets),
                "unscoped_only_trinket_ids":sorted(
                    set(row["unscoped_trinket_ids"])-current),
                "rotation_eligible_trinket_ids":sorted(eligible),
                "registered_rotation_trinket_ids":sorted(eligible&public_trinkets),
                "missing_rotation_trinket_ids":sorted(eligible-public_trinkets),
                "unscoped_unresolved_trinket_ids":sorted(
                    set(row["unscoped_trinket_ids"])-eligible)})
    plain=[r for r in result["items"]
           if r["category"]=="plain_representative_candidate"]
    internal=result.get("internal_conditional_mplus_plain_candidates",[])
    # The legacy INTERNAL_ONLY plain candidate remains source-only and
    # never becomes a public option or an installed representative by itself.
    # Opaque WSE is *not* an admission gate.
    # A source containing only trinkets/special-effect items is not a usable
    # ordinary gear/weapon pool. Preserve its sealed evidence as PENDING.
    return {"status":("FRESH_GEAR_PLAIN_CANDIDATES_SOURCE_ONLY"
                      if plain or internal
                      else "FRESH_GEAR_PLAIN_CANDIDATES_NOT_FOUND_PENDING"),
            "candidate_path":str((root/paths["candidate"]).resolve()),
            "item_count":result["item_count"],
            "plain_candidate_count":len(plain),
            "internal_wse_conditional_plain_count":len(internal),
            "plain_armor_candidate_count":sum(x["class_id"]==4
                for x in plain+internal),
            "plain_weapon_candidate_count":sum(x["class_id"]==2
                for x in plain+internal),
            "network_calls_by_stage":attempted[0],
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            # Raw relation ownership was split from the derived gear
            # catalog. Export its actual receipt, not a fake output path
            # on the catalog seal. Legacy combined stages retain effect.
            **({"item_effect_relation_source_receipt_sha256":effect_receipt}
               if include_delve else {}),
            "a7_auto_source_choice_provenance":a7_info,
            "selectable_source_extension":extension,
            "mplus_trinket_coverage":coverage,
            "supplementary_delve_status":delve_note.get("status","NOT_REQUESTED"),
            "supplementary_delve_resolved_count":(
                delve.get("resolved_count") if delve is not None else None),
            "supplementary_delve_unresolved_count":(
                delve.get("unresolved_count") if delve is not None else None),
            "season_representative_verified":False,
            "seasonal_G_verified":False,"native_calls":0}


def refresh_trinket_loot_spec_sources(*,stage_root,build,transport=None):
    """Optional role metadata only; reuse tier ChrSpecialization and v217.

    Without a verified tier source do not start unrelated extra downloads.
    No role result changes gear registration, G/J/F/O, or Native execution.
    """
    root=pathlib.Path(stage_root)
    attempted=0
    def pending(reason):
        return {"status":"TRINKET_LOOT_SPEC_SOURCE_PENDING","reason":reason,
                "network_calls_by_stage":attempted,"native_calls":0}
    try:
        need(type(build) is str and re.fullmatch(r"\d+(?:\.\d+){3}",build),
             "ROLE_SOURCE_BUILD_INVALID")
        if loot_spec_source.read_tier_specialization(root,build) is None:
            return pending("VERIFIED_TIER_SPECIALIZATION_UNAVAILABLE")
        table="ItemSpecOverride"
        url=loot_spec_source.source_url(table,build)
        def obtain():
            nonlocal attempted
            attempted+=1
            req=Request(url,headers={"User-Agent":"SIMC-Secondary-DB2-Role/1.0",
                                     "Accept":"text/csv"})
            data=bytearray()
            with (urlopen if transport is None else transport)(req,timeout=60) as response:
                need(response.status==200,"ROLE_SOURCE_HTTP_NON_200")
                while True:
                    chunk=response.read(262144)
                    if not chunk:break
                    data.extend(chunk)
                    need(len(data)<=loot_spec_source.TABLES[table][0],
                         "ROLE_SOURCE_SIZE_LIMIT")
            return bytes(data)
        _,_,receipt=_sealed_season_raw_source(
            root=root,source_id=loot_spec_source.OVERRIDE_STAGE_ID,build=build,
            url=url,relative=loot_spec_source.OVERRIDE_RELATIVE,obtain=obtain,
            validate_bytes=lambda raw:loot_spec_source.valid_raw(raw,table))
        return {"status":"TRINKET_LOOT_SPEC_SOURCE_OBSERVED",
                "override_receipt_sha256":receipt,"tier_source_reused":True,
                "network_calls_by_stage":attempted,"native_calls":0}
    except (OSError,ValueError,TypeError,KeyError) as exc:
        return pending(str(exc).split(":",1)[0] if re.fullmatch(
            r"[A-Z][A-Z0-9_]{1,119}",str(exc).split(":",1)[0])
            else "ROLE_SOURCE_UNAVAILABLE")


def _season_bonus_raw_table(*,root,build,table,transport,attempted):
    """Shared acquisition owner for tier and effect discovery.

    Raw bytes depend on the game build and URL, not on the derived tier
    roster, compiler, user, SimC revision or target ilvl.
    """
    need(table in bonus_effect_review.COLUMNS,"BONUS_SOURCE_TABLE_INVALID")
    url="https://wago.tools/db2/"+table+"/csv?"+urlencode(
        {"build":build,"locale":"enUS"})
    def obtain():
        req=Request(url,headers={"User-Agent":"SIMC-Secondary-Bonus/1.0",
                                 "Accept":"text/csv"})
        attempted[0]+=1
        data=bytearray()
        with (urlopen if transport is None else transport)(req,timeout=75) as response:
            need(response.status==200,"BONUS_SOURCE_HTTP_NON_200")
            while True:
                chunk=response.read(262144)
                if not chunk:break
                data.extend(chunk)
                need(len(data)<=bonus_effect_review.MAX_BYTES[table],
                     "BONUS_SOURCE_HTTP_SIZE_LIMIT")
        return bytes(data)
    return _sealed_season_raw_source(
        root=root,source_id="season-bonus-raw-"+table,
        build=build,url=url,relative="source/raw_"+table+".csv",
        obtain=obtain,validate_bytes=lambda raw:bonus_effect_review.valid_raw_table(raw,table))


def _fresh_embellishment_source(*,stage_root,build,expansion_id,wago_stage,
                                 spell_stage,simc_stage,transport=None):
    """Optional normal Build source stage; reuse original same-build owners."""
    root=pathlib.Path(stage_root)
    calls=[0]
    def crafting_table(table):
        url="https://wago.tools/db2/"+table+"/csv?"+urlencode(
            {"build":build,"locale":"enUS"})
        def obtain():
            calls[0]+=1
            req=Request(url,headers={"User-Agent":"SIMC-Secondary-CraftingSource/1.0",
                                    "Accept":"text/csv"})
            with (urlopen if transport is None else transport)(req,timeout=75) as response:
                need(response.status==200,"CRAFTING_SOURCE_HTTP_NON_200")
                raw=response.read(embellishment_source.MAX_RAW+1)
            need(embellishment_source.valid_raw(raw,table),"CRAFTING_SOURCE_INVALID")
            return raw
        path,_,stamp=_sealed_season_raw_source(root=root,
            source_id="season-crafting-raw-"+table,build=build,url=url,
            relative="source/raw_"+table+".csv",obtain=obtain,
            validate_bytes=lambda raw:embellishment_source.valid_raw(raw,table))
        return path,stamp
    def bonus_table(table):
        # The older v250 node source is still valid for the same build.
        shared=root/".stage_receipts"/("season-bonus-raw-"+table+".json")
        legacy=root/".stage_receipts"/"fresh-v250-raid-bonus-corroboration.json"
        if table=="ItemBonusTreeNode" and not shared.exists() and legacy.is_file():
            receipt=stage_engine._read_receipt(legacy)
            if receipt.get("status")=="COMPLETE":
                expected={name:"source/v250_bonus_"+name+".csv" for name in raid_bonus.TABLES}
                expected["result"]="source/v250_raid_bonus_corroboration.json"
                paths,_=stage_engine._safe_paths(root,
                    "fresh-v250-raid-bonus-corroboration",expected)
                need(receipt.get("output_paths")==expected,"CRAFTING_V250_SCOPE_DRIFT")
                subset={k:paths[k] for k in (table,"result")}
                actual,_=stage_engine._snapshot(subset)
                info=json.loads(paths["result"][1].read_text("utf8"))
                need(all(receipt["outputs"].get(k)==v for k,v in actual.items())
                     and info.get("game_build")==build
                     and info.get("source_evidence",{}).get(table+"_sha256")==
                         actual[table]["sha256"],"CRAFTING_V250_SOURCE_DRIFT")
                return paths[table][1],receipt["receipt_sha256"]
        path,_,stamp=_season_bonus_raw_table(root=root,build=build,table=table,
            transport=transport,attempted=calls)
        return path,stamp
    return embellishment_source.collect(stage_root=root,build=build,
        expansion_id=expansion_id,wago_stage=wago_stage,spell_stage=spell_stage,
        simc_stage=simc_stage,crafting_table=crafting_table,bonus_table=bonus_table,
        transport=transport,calls=calls)


def read_selected_crafted_stat_sources(*,stage_root,game_build,item_ids):
    """Explicit joint-allocation preparation only. Reuse existing source owners.

    The selected-preparation caller supplies its authenticated installed
    build and exact selected crafted items. Source relation is not numeric
    admission; this helper is not used by legacy fixed preparation.
    """
    from joint_static_recipe_source import read_existing
    return read_existing(stage_root,game_build,item_ids)


def read_joint_flask_owner_rows(*,sessions_root,game_build,target_ilevel,manifest_shas):
    """Exact requested v212 F owners, verified by existing v217/v212.
    No inference of compatible effects from names or equal F totals.
    """
    need(type(manifest_shas) in (list,tuple) and 1<=len(manifest_shas)<=128
         and len(set(manifest_shas))==len(manifest_shas)
         and all(type(x) is str and season_budget_contract.SHA.fullmatch(x)
                 for x in manifest_shas),"JOINT_F_EXACT_INSTALL_SET")
    by_token={};pending=[]
    for key in manifest_shas:
        verified=find_verified_installed_season_environment(
            sessions_root,target_ilevel,expected_game_build=game_build,
            expected_installed_manifest_sha256=key,exact_catalog_documents=True)
        if verified is None:
            pending.append({"manifest_sha256":key,"reason":"JOINT_F_INSTALL_SOURCE_PENDING"})
            continue
        doc,_=verified
        need(doc["manifest_sha256"]==key and doc["game_build"]==game_build
             and doc["target_ilevel"]==target_ilevel,"JOINT_F_VERIFIED_INSTALL_SCOPE")
        f=doc.get("official_F_physical_source")
        if type(f) is not dict:
            pending.append({"manifest_sha256":key,"reason":"JOINT_F_PHYSICAL_SOURCE_PENDING"})
            continue
        original=(doc.get("trusted_budget_component_source_identities") or {}).get("F")
        need(environment_manifest._installed_F_source_consistent(doc)
             and original=={"source_sha256":f["original_F_source_sha256"],
                            "source_verification":"EXACT_NATIVE"},
             "JOINT_F_ORIGINAL_OWNER_DRIFT")
        row={"token":f["simc_input_token"],"rating":dict(f["static_CHMV_vector"]),
             "evidence_sha256":f["original_F_source_sha256"]}
        prior=by_token.get(row["token"])
        need(prior is None or prior==row,"JOINT_F_CONFLICTING_EXACT_OWNER")
        by_token[row["token"]]=row
    return {"rows":[by_token[k] for k in sorted(by_token)],"pending":pending,
            "game_build":game_build,"manifest_shas":sorted(manifest_shas),
            "compatible_group_inferred":False}



def _recover_joint_F_relation(root,doc):
    """Find only the original v281 source named by the installed F identity.

    The previous Build result need not remain in memory. No new Build,
    table download, or guessed current source. The normal v281 loader will
    verify the selected candidate bytes/build/revision after recovery.
    """
    anchor=doc["official_F_physical_source"]
    for sid,version,relative in (
            ("fresh-consumable-simc-spell-effect-source-other",
             "v281-real-other-consumables-v2","source/v284_simc_consumable_relations.json"),
            ("fresh-consumable-simc-spell-effect-source",
             "v281-same-build-db2-simc-source-join-v1","source/v281_simc_consumable_relations.json")):
        path=root/".stage_receipts"/(sid+".json")
        if not path.exists():continue
        receipt=stage_engine._read_receipt(path)
        need(receipt.get("stage_id")==sid and receipt.get("stage_version")==version and
             receipt.get("status")=="COMPLETE" and
             receipt.get("output_paths",{}).get("candidate")==relative,
             "JOINT_F_RECOVERED_V281_STAGE_DRIFT")
        candidate=receipt["outputs"]["candidate"]
        identity=_selected_F_source_identity(build=doc["game_build"],revision=doc["simc_revision"],
            item_id=anchor["physical_item_id"],quality=anchor["crafting_quality"],
            token=anchor["simc_input_token"],candidate_sha=candidate["sha256"],
            receipts=anchor["v278_native_pair_receipt_sha256"],vector=anchor["static_CHMV_vector"])
        if digest(canonical(identity).encode("utf8"))!=anchor["original_F_source_sha256"]:
            continue
        if not (root/relative).exists():return None
        return {"candidate_path":str(root/relative),
                "source_stage":stage_engine._summary(receipt,"REUSED_VERIFIED",False,False,0,
                    sum(row["size"] for row in receipt["outputs"].values()))}
    return None


# Existing v484 direct rating aura mask semantics. These are DB2 stat
# identifiers, not seasonal spells, item IDs, or rating magnitudes.
_JOINT_F_RATING_MASKS={"crit_rating":0x00000700,"haste_rating":0x000e0000,
                       "mastery_rating":0x02000000,"versatility_rating":0x70000000}


def _joint_flask_source_scope(root,relation,loaded,sources,anchor_id):
    """Project a narrow stat-only replacement scope from original v280/v281.

    Compare actual ItemEffect use fields, and distinguish direct CHMV aura
    sources from mixed/conditional/non-rating shapes. Do not calculate aura
    values, proc behavior, or DPS; original SimC observations own F. Distinct
    on-use IDs remain distinct options. Read the sealed raw owners only
    once for this cohort, never for a DPS candidate.
    """
    from joint_static_recipe_source import _subset, rows, _FLASK_SCOPE_PROJECTIONS
    source,items,relation_sha,_,_=loaded
    possible={}
    anchor_scope=sources[anchor_id]["flask_use_source_scope"]
    keys=("item_class","item_subclass","inventory_type","expansion_id")
    for iid,src in sorted(sources.items()):
        matches=items.get(iid,[])
        if len(matches)!=1:continue
        item=matches[0];link=item.get("item_effect_source") or {}
        observed=link.get("observed_effects",[])
        compact=(item.get("spell_effect_source") or {}).get("observed_spell_effects",[])
        scope=src["flask_use_source_scope"]
        if (any(scope.get(k)!=anchor_scope.get(k) for k in keys) or
                len(observed)!=1 or link.get("missing_item_effect_ids")!=[] or
                len(link.get("item_effect_ids",[]))!=1 or
                len(scope.get("on_use_spell_ids",[]))!=1 or
                not compact or any(r.get("effect")!=6 or r.get("difficulty_id")!=0
                                   for r in compact)):
            continue
        hit=observed[0];sid=scope["on_use_spell_ids"][0];eid=link["item_effect_ids"][0]
        if (hit.get("item_effect_id"),hit.get("spell_id"),hit.get("trigger_type"))==(eid,sid,0):
            possible[iid]=(eid,sid)
    def result(status,verified=(),**proof):
        accepted=list(verified);ids={r["physical_item_id"] for r in accepted}
        return {"status":status,"items":accepted,
                "pending":[{"physical_item_id":iid,"reason":"F_USE_EFFECT_COMPATIBILITY_PENDING"}
                           for iid in sorted(sources) if iid not in ids],**proof}
    if anchor_id not in possible or len(possible)<2:
        return result("JOINT_F_DIRECT_SOURCE_SCOPE_PENDING")
    stage=relation["source_stage"]
    corrected=stage["stage_id"]=="fresh-consumable-simc-spell-effect-source-other"
    use_sid="fresh-consumable-item-use-spell-source"+("-other" if corrected else "")
    use_version="v280-real-other-consumables-v2" if corrected else "v280-first-party-itemeffect-db2-v1"
    use_rel="source/v283_ItemEffect.csv" if corrected else "source/v280_ItemEffect.csv"
    spell_rel=stage["output_paths"]["spell_effect"]
    if not all(p.exists() for p in (root/use_rel,root/spell_rel,
                 root/".stage_receipts"/(use_sid+".json"))):
        return result("JOINT_F_ORIGINAL_RAW_SCOPE_PENDING")
    up,ur,us=_subset(root,use_sid,use_version,{"item_effect":use_rel})
    sp,sr,ss=_subset(root,stage["stage_id"],stage["stage_version"],
                     {"spell_effect":spell_rel})
    need(sr["receipt_sha256"]==relation_sha and
         us["item_effect"]["sha256"]==source["item_use_spell_join"]["item_effect_sha256"],
         "JOINT_F_ORIGINAL_RAW_SCOPE_DRIFT")
    # Compare all physical-use fields other than identity and driver spell.
    # No missing restriction column is interpreted as zero.
    use_fields=("SpellID","TriggerType","Charges","CoolDownMSec","CategoryCoolDownMSec",
                "SpellCategoryID","ChrSpecializationID","PlayerConditionID","LegacySlotIndex")
    spell_fields=("SpellID","DifficultyID","EffectIndex","Effect","EffectAura","EffectAuraPeriod",
                  "EffectMiscValue_0","EffectMiscValue_1","ImplicitTarget_0","ImplicitTarget_1")
    # Like the recipe/geometry projections, reuse only pure selected rows
    # after authenticating the actual raw files and receipts on every call.
    # No installed, Native, quality or budget authority is memoized.
    key=(str(root.resolve()),ur["receipt_sha256"],relation_sha,
         us["item_effect"]["sha256"],ss["spell_effect"]["sha256"],
         anchor_id,tuple(sorted(sources)),tuple(sorted(possible.items())))
    def project_scope():
        eids={v[0] for v in possible.values()};sids={v[1] for v in possible.values()}
        try:
            uses={int(r["ID"]):r for r in rows(up["item_effect"],use_fields,
                                                lambda r:int(r["ID"]) in eids,
                                                _expected_raw_sha=us["item_effect"]["sha256"],
                                                _first_filter=("ID",eids))}
            effects={}
            for r in rows(sp["spell_effect"],spell_fields,lambda r:int(r["SpellID"]) in sids,
                          large=True,_expected_raw_sha=ss["spell_effect"]["sha256"],
                          _first_filter=("SpellID",sids)):
                effects.setdefault(int(r["SpellID"]),[]).append(r)
        except ValueError as exc:
            if not str(exc).startswith("JOINT_CRAFT_SOURCE_COLUMNS:"):raise
            return result("JOINT_F_RAW_SCOPE_COLUMNS_PENDING")
        def project(iid):
            eid,sid=possible[iid];use=uses.get(eid);direct=effects.get(sid,[])
            if (not use or int(use["SpellID"])!=sid or int(use["TriggerType"])!=0 or
                    any(type(v) is not str or v=="" for v in use.values()) or
                    ("ParentItemID" in use and int(use["ParentItemID"]) not in (0,iid)) or
                    not direct or len({r["EffectIndex"] for r in direct})!=len(direct)):
                return None
            stats=set();shape=set()
            mask_all=optional_source_join._QUALITY_RATING_MASK
            for row in direct:
                mask=int(row["EffectMiscValue_0"])
                if (any(type(v) is not str or v=="" for v in row.values()) or
                        tuple(int(row[k]) for k in ("DifficultyID","Effect","EffectAura","EffectAuraPeriod",
                                                    "EffectMiscValue_1"))!=(0,6,189,0,0) or
                        int(row["ImplicitTarget_0"]) not in (0,1) or int(row["ImplicitTarget_1"])!=0 or
                        not 0<mask or mask&~mask_all or
                        any(int(v)!=0 for k,v in row.items() if k.startswith("EffectSpellClassMask"))):
                    return None
                stats.update(k for k,v in _JOINT_F_RATING_MASKS.items() if mask&v)
                shape.add((row["ImplicitTarget_0"],row["ImplicitTarget_1"],row.get("EffectAttributes")))
            signature={k:v for k,v in use.items() if k not in ("ID","SpellID","ParentItemID")}
            return {"signature":signature,"shape":sorted(shape,key=str),"stats":sorted(stats),
                    "effect_ids":sorted(int(r["ID"]) for r in direct)}
        anchor=project(anchor_id)
        if anchor is None:return result("JOINT_F_ANCHOR_DIRECT_SCOPE_PENDING")
        accepted=[]
        for iid in sorted(possible):
            p=project(iid)
            if p is None or p["signature"]!=anchor["signature"] or p["shape"]!=anchor["shape"]:continue
            proof={"physical_item_id":iid,"on_use_spell_id":possible[iid][1],
                   "item_effect_id":possible[iid][0],"stats":p["stats"],
                   "spell_effect_ids":p["effect_ids"],"use_signature_sha256":digest(canonical(p["signature"]).encode("utf8")),
                   "v280_receipt_sha256":ur["receipt_sha256"],"v281_receipt_sha256":relation_sha,
                   "spell_effect_sha256":ss["spell_effect"]["sha256"]}
            accepted.append({**proof,"source_scope_sha256":digest(canonical(proof).encode("utf8"))})
        return result("JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED",accepted)
    return _FLASK_SCOPE_PROJECTIONS.get_or_compute(key,project_scope)


def prepare_joint_flask_cohort(*,sessions_root,game_build,target_ilevel,
                               manifest_sha,environment_result,binary,
                               max_new_native_calls=0,source_owned=False):
    """One installed F anchor; other F numbers from the original v281/v278.

    Explicit joint preparation, not a separate environment install, F
    equivalence assertion or public admission. Reuse the anchor's exact
    precombat source and original Native receipt machinery. Additional
    measurement is opt-in and bounded; cache miss is the only reason to
    launch, never a failed/tampered immutable attempt. No DB2 acquisition.
    """
    need(type(max_new_native_calls) is int and 0<=max_new_native_calls<=8,
         "JOINT_F_NATIVE_BUDGET")

    need(type(source_owned) is bool,"JOINT_F_SOURCE_OWNED_MODE")
    recovering=source_owned and environment_result is None
    expected=pathlib.Path(sessions_root).resolve()/"_fresh_season_sources"/("wago_"+game_build)
    if recovering:
        need(expected.is_dir(),"JOINT_F_RECOVERY_SOURCE_PENDING")
        root=expected.resolve(strict=True)
        need(root==expected and not expected.is_symlink() and not root.parent.is_symlink(),
             "JOINT_F_STAGE_ROOT_SCOPE")
    else:
        need(type(environment_result) is dict and
             environment_result.get("expected_game_build")==game_build,
             "JOINT_F_ENVIRONMENT_BUILD_SCOPE")
        compilation=environment_result["source_compilation"]
        revision=compilation["simc_revision"]
        root=pathlib.Path(compilation["stage_root"]).resolve(strict=True)
        need(root==expected and not pathlib.Path(compilation["stage_root"]).is_symlink()
             and not root.parent.is_symlink(),"JOINT_F_STAGE_ROOT_SCOPE")
    verified=find_verified_installed_season_environment(
        sessions_root,target_ilevel,expected_game_build=game_build,
        expected_installed_manifest_sha256=manifest_sha,exact_catalog_documents=True)
    need(verified is not None,"JOINT_F_ANCHOR_INSTALL_PENDING")
    doc,_=verified

    anchor=doc.get("official_F_physical_source")
    if recovering:revision=doc["simc_revision"]
    need(doc["manifest_sha256"]==manifest_sha and doc["game_build"]==game_build
         and doc["target_ilevel"]==target_ilevel and doc["simc_revision"]==revision
         and type(anchor) is dict and environment_manifest._installed_F_source_consistent(doc)
         and (doc.get("trusted_budget_component_source_identities") or {}).get("F")=={
             "source_sha256":anchor["original_F_source_sha256"],"source_verification":"EXACT_NATIVE"},
         "JOINT_F_ANCHOR_SOURCE_DRIFT")

    if recovering:
        relation=_recover_joint_F_relation(root,doc)
        need(relation is not None,"JOINT_F_RECOVERY_SOURCE_PENDING")
        plan=consumable_simc_relation.plan_physical_native_measurements(
            stage_root=root,relation=relation,build=game_build,simc_revision=revision)
        environment_result={}
    else:
        relation=environment_result.get("fresh_consumable_simc_effect_relation")
        plan=compilation["automatic_F_O_measurement_candidates_unadmitted"]
    loaded=consumable_simc_relation._load_native_item_source(
        stage_root=root,relation=relation,build=game_build,simc_revision=revision)
    need(loaded is not None,"JOINT_F_ORIGINAL_V281_PENDING")
    need(plan.get("status")=="MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED"
         and type(plan.get("flask")) is list and 1<=len(plan["flask"])<=128,
         "JOINT_F_ORIGINAL_WORKLIST_PENDING")
    by_id={}
    for item in plan["flask"]:
        iid=item["physical_item_id"]
        need(iid not in by_id,"JOINT_F_DUPLICATE_WORKLIST_ITEM")
        src=consumable_simc_relation._resolve_loaded_native_item(
            loaded=loaded,build=game_build,simc_revision=revision,
            kind="flask",item_id=iid,hand=None)
        need(src is not None and all(src.get(k)==item.get(k) for k in
             ("physical_item_id","simc_input_token","crafting_quality",
              "source_candidate_sha256","source_stage_receipt_sha256",
              "flask_use_source_scope")),"JOINT_F_WORKLIST_SOURCE_DRIFT")
        by_id[iid]=src
    aid=anchor["physical_item_id"]
    need(aid in by_id,"JOINT_F_ANCHOR_NOT_IN_SOURCE")
    asrc=by_id[aid]
    origin=_selected_F_source_identity(build=game_build,revision=revision,
        item_id=aid,quality=asrc["crafting_quality"],token=asrc["simc_input_token"],
        candidate_sha=asrc["source_candidate_sha256"],
        receipts=anchor["v278_native_pair_receipt_sha256"],
        vector=anchor["static_CHMV_vector"])
    need(asrc["simc_input_token"]==anchor["simc_input_token"] and
         asrc["crafting_quality"]==anchor["crafting_quality"] and
         digest(canonical(origin).encode("utf8"))==anchor["original_F_source_sha256"],
         "JOINT_F_ANCHOR_V281_V278_IDENTITY_DRIFT")
    # Locate the anchor's already sealed source profile, once. Prefer the
    # returned observation's receipt locator, then exact original digest.
    source_root=root/"source"
    need(source_root.is_dir() and not source_root.is_symlink(),
         "JOINT_F_ORIGINAL_SOURCE_DIRECTORY")
    baseline_sha=anchor["v278_native_pair_receipt_sha256"][0]
    locators=[]
    for row in environment_result.get("native_effect_numeric_sources_unadmitted",[]):
        for rec in row.get("native_case_receipts",[]):
            if rec.get("variant")=="baseline" and rec.get("receipt_sha256")==baseline_sha:
                locators.append(pathlib.Path(rec["receipt_path"]))
    def match_receipt(path):
        if (path.name!="receipt.json" or not path.is_file() or path.is_symlink()
                or path.parent.is_symlink() or path.parent.parent.resolve()!=source_root
                or not path.parent.name.startswith("v278_baseline_")
                or not 0<path.stat().st_size<=native_effect_pair.MAX_RECEIPT):
            return None
        raw=path.read_bytes()
        return json.loads(raw) if digest(raw)==baseline_sha else None
    original=None
    for path in locators:
        original=match_receipt(path)
        if original is not None:break
    if original is None:
        for path in sorted(source_root.glob("v278_baseline_*/receipt.json")):
            original=match_receipt(path)
            if original is not None:break
    need(type(original) is dict and original.get("schema")==native_effect_pair.SCHEMA
         and original.get("status")=="NATIVE_JSON2_CAPTURED"
         and original["identity"].get("simc_revision")==revision
         and original["identity"].get("variant")=="baseline",
         "JOINT_F_ORIGINAL_BASELINE_PENDING")
    psha=original["identity"]["source_profile_sha256"]
    profile=None
    for path in sorted(source_root.glob("v278_v233_precombat_*.simc")):
        if (not path.is_symlink() and path.is_file() and
                0<path.stat().st_size<=native_effect_pair.MAX_PROFILE and
                native_effect_pair.file_sha(path)==psha):
            profile=path
            break
    need(profile is not None,"JOINT_F_ORIGINAL_PRECOMBAT_PROFILE_PENDING")
    # Start and Worker both begin with read-only exact-cache probes.
    # Reuse the existing bounded digest scope even when Start allows
    # Native, but close and verify it BEFORE the first actual execution.
    # After a miss requiring Native, all remaining probes use the original
    # independent hash path; a borrowed digest never authorizes execution.
    binary_scope=native_effect_pair.CacheOnlyBinaryScope()
    def observe(src,cache_only):
        return native_effect_pair.measure(stage_root=root,source_profile_path=profile,
            binary=binary,simc_revision=revision,kind="flask",
            token=src["simc_input_token"],cache_only=cache_only,
            **({"_binary_scope":binary_scope}
               if cache_only and binary_scope is not None else {}))
    # The original v278 cache path verifies input, binary, receipt, raw
    # output and recomputes the v269 delta. Do not treat a JSON summary
    # (including the installed document) alone as a new numeric witness.
    first=observe(asrc,True)
    need(first.get("new_native_calls")==0 and
         first.get("status")=="SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED" and
         first["static_CHMV_candidate"]==anchor["static_CHMV_vector"] and
         [r["receipt_sha256"] for r in first["native_case_receipts"]]==
            anchor["v278_native_pair_receipt_sha256"],
         "JOINT_F_ORIGINAL_ANCHOR_REPLAY_DRIFT")

    observations=[{**first,"physical_item_native_source_unadmitted":asrc}]
    scope_proof=None;direct={}
    if source_owned:
        scope_proof=_joint_flask_source_scope(root,relation,loaded,by_id,aid)
        direct={r["physical_item_id"]:r for r in scope_proof["items"]}
        def support(v):return sorted(k for k,n in v.items() if n>0)
        if aid not in direct or direct[aid]["stats"]!=support(first["static_CHMV_candidate"]):
            direct={}
    # Existing source-priority is measurement ordering, not proof that
    # lower ranks are interchangeable. Keep unmeasured options explicit.
    priority=_prioritize_highest_source_quality_F(plan["flask"])
    top={r["physical_item_id"] for r in priority["selected"]}
    pending=[];new_calls=0;attempted=0;cache_hits=1;stopped=False
    scope_keys=("item_class","item_subclass","inventory_type","expansion_id")
    base_scope=asrc["flask_use_source_scope"]
    need(all(type(base_scope.get(k)) is int for k in scope_keys)
         and bool(base_scope.get("on_use_spell_ids")),"JOINT_F_ANCHOR_USE_SOURCE_PENDING")
    # Restrict to same source-use class/expansion. Different stat directions
    # have different on-use spells; never merge their effect identities.
    for iid,src in sorted(by_id.items(),key=lambda x:(x[0] not in top,x[0])):

        if iid==aid:continue
        if source_owned and iid not in direct:
            pending.append({"physical_item_id":iid,"reason":"F_USE_EFFECT_COMPATIBILITY_PENDING"})
            continue
        scope=src["flask_use_source_scope"]
        if any(scope.get(k)!=base_scope[k] for k in scope_keys) or not scope.get("on_use_spell_ids"):
            pending.append({"physical_item_id":iid,"reason":"DIFFERENT_SOURCE_USE_SCOPE"})
            continue
        if stopped:
            pending.append({"physical_item_id":iid,"reason":"EARLIER_NATIVE_FAILURE_NO_RETRY"})
            continue
        # Already cached lower ranks may supply the original quality
        # comparison without new calls. Never probe a deferred lower rank.
        try:
            row=observe(src,True)
            need(row.get("new_native_calls")==0,"JOINT_F_CACHE_ONLY_EXECUTED")
            cache_hits+=1
        except native_effect_pair.NativePairBlocked as exc:
            if str(exc)!="V278_CACHED_NATIVE_REQUIRED_NO_EXECUTION":raise
            if iid not in top or new_calls+2>max_new_native_calls:
                pending.append({"physical_item_id":iid,"reason":
                    "LOWER_SOURCE_PRIORITY_PENDING" if iid not in top else "NATIVE_BUDGET_PENDING"})
                continue
            if binary_scope is not None:
                binary_scope.finish()
                binary_scope=None
            row=observe(src,False)
            count=row.get("new_native_calls")
            need(type(count) is int and 0<=count<=2 and new_calls+count<=max_new_native_calls,
                 "JOINT_F_NATIVE_CALL_BUDGET_DRIFT")
            new_calls+=count;attempted+=1
        observations.append({**row,"physical_item_native_source_unadmitted":src})
        if row.get("status")=="SIMC_CONSUMABLE_NATIVE_FAILED_NO_AUTO_RETRY":
            pending.append({"physical_item_id":iid,"reason":row["status"],
                "native_error":row.get("native_error"),"native_log_excerpt":row.get("native_log_excerpt")})
            stopped=True
    if binary_scope is not None:
        binary_scope.finish()
    numeric=_zero_history_F_O_native_component_candidates(
        observations=observations,game_build=game_build,simc_revision=revision)
    groups=_zero_history_quality_weapon_candidate_join(
        numeric=numeric,weapon_source=None,game_build=game_build,simc_revision=revision)
    best={g["highest_observed_quality_item_id_unadmitted"]
          for g in groups["flask_quality_groups_observed_unadmitted"]
          if g["observed_strongest_effect_sufficient_quality_policy"] is True}
    rows=[];evidence=[];compatible=[]
    for r in numeric["flask"]:
        iid=r["physical_item_id"]
        v=r["static_CHMV_vector_unadmitted"]
        if r["status"]!="SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY" or iid not in best:
            if not any(p["physical_item_id"]==iid for p in pending):
                pending.append({"physical_item_id":iid,"reason":"ORIGINAL_F_QUALITY_OR_NUMERIC_PENDING"})
            continue
        if sum(v.values())!=doc["official_F"]:
            pending.append({"physical_item_id":iid,"reason":"UNEQUAL_F_TOTAL"})
            continue
        s=_selected_F_source_identity(build=game_build,revision=revision,item_id=iid,
            quality=r["crafting_quality"],token=r["simc_input_token"],
            candidate_sha=r["physical_item_source_candidate_sha256"],
            receipts=r["simc_native_receipt_sha256"],vector=v)
        rows.append({"token":r["simc_input_token"],"rating":dict(v),
                     "evidence_sha256":digest(canonical(s).encode("utf8"))})

        evidence.append({"physical_item_id":iid,"source":s,
                         "use_scope":r["flask_use_source_scope"]})
        if source_owned and iid in direct:
            if direct[iid]["stats"]==support(v):
                compatible.append(r["simc_input_token"])
            else:
                pending.append({"physical_item_id":iid,"reason":"F_STATIC_DIRECTION_SOURCE_DRIFT"})
    need(any(r["token"]==anchor["simc_input_token"] and
             r["evidence_sha256"]==anchor["original_F_source_sha256"] for r in rows),
         "JOINT_F_ANCHOR_NOT_COMPARABLE_IN_OBSERVED_QUALITY")
    if source_owned and anchor["simc_input_token"] not in compatible:compatible=[]
    identity={"game_build":game_build,"simc_revision":revision,
              "manifest_sha256":manifest_sha,"source_profile_sha256":psha,
              **({"compatible_tokens":sorted(compatible),"compatibility_source":scope_proof}
                 if source_owned else {}),
              "rows":sorted(rows,key=lambda r:r["token"]),
              "physical_sources":sorted(evidence,key=lambda r:r["physical_item_id"]),
              "pending":sorted(pending,key=lambda r:r["physical_item_id"])}
    return {"schema":"joint_single_environment_F_sources_v1",**identity,
            "source_identity_sha256":digest(canonical(identity).encode("utf8")),
            "new_native_calls":new_calls,"cache_replays":cache_hits,
            "measurement_attempts":attempted,"network_calls":0,
            "compatible_group_inferred":False,"runtime_native_authorized":False,
            "other_installations_required":False}


def _discover_equipment_limit_sources(item_ids,paths):
    """Observe DB2 item-limit links, not variant legality or quantity.

    Type 35 assigns an item-limit category; Type 50 links another bonus
    list. Preserve possible group/tree/nested links separately from exact
    context-free direct root leaves. Never infer no limit from no match.
    Reuse the existing v706 bounded CSV readers and context contract.
    """
    from collections import defaultdict,deque
    review=bonus_effect_review
    wanted=set(item_ids)
    need(0<len(wanted)<=review.MAX_ITEMS and
         all(type(i) is int and i>0 for i in wanted),
         "LIMIT_SOURCE_ITEM_SCOPE_INVALID")
    need(set(paths)==set(review.COLUMNS),"LIMIT_SOURCE_TABLE_SCOPE_INVALID")
    num=review.positive
    def propagate(values,parents):
        queue=deque((key,value) for key,vs in values.items() for value in vs)
        count=len(queue)
        need(count<=review.MAX_PROPAGATED_LINKS,"LIMIT_SOURCE_LINK_LIMIT")
        while queue:
            child,value=queue.popleft()
            for parent in parents.get(child,()):
                if value in values[parent]:continue
                values[parent].add(value)
                count+=1
                need(count<=review.MAX_PROPAGATED_LINKS,"LIMIT_SOURCE_LINK_LIMIT")
                queue.append((parent,value))
    # Track the original assigning bonus even when another list applies it.
    assignments=defaultdict(set); nested=defaultdict(set)
    for r in review.rows(paths["ItemBonus"],"ItemBonus"):
        bonus=num(r["ParentItemBonusListID"]);kind=num(r["Type"])
        if not bonus or kind not in (35,50):continue
        value=num(r["Value_0"])
        if not value:continue
        if kind==35:assignments[bonus].add((bonus,value))
        else:nested[value].add(bonus)
    propagate(assignments,nested)
    groups=defaultdict(set)
    for r in review.rows(paths["ItemBonusListGroupEntry"],"ItemBonusListGroupEntry"):
        bonus=num(r["ItemBonusListID"]);group=num(r["ItemBonusListGroupID"])
        if group and bonus in assignments:groups[group].add(bonus)
    tree_links=defaultdict(set);parents=defaultdict(set);direct=defaultdict(set)
    for r in review.rows(paths["ItemBonusTreeNode"],"ItemBonusTreeNode"):
        tree=num(r["ParentItemBonusTreeID"]);child=num(r["ChildItemBonusTreeID"])
        bonus=num(r["ChildItemBonusListID"]);group=num(r["ChildItemBonusListGroupID"])
        if not tree:continue
        if child:parents[child].add(tree)
        for b in ({bonus} if bonus in assignments else set())|groups.get(group,set()):
            tree_links[tree].update((b,source,category)
                                    for source,category in assignments[b])
        node=r.get("ID","")
        if (bonus in assignments and not child and not group and
                isinstance(node,str) and node.isdigit() and int(node)>0 and
                r.get("ChildItemBonusTreeID")=="0" and
                r.get("ChildItemBonusListGroupID")=="0" and
                all(r.get(k)=="0" for k in review.NODE_CONTEXT_FIELDS)):
            direct[tree].update((bonus,category,int(node))
                for source,category in assignments[bonus] if source==bonus)
    propagate(tree_links,parents)
    found=defaultdict(set);proof=defaultdict(set)
    item_link_count=0
    for r in review.rows(paths["ItemXBonusTree"],"ItemXBonusTree"):
        iid=num(r["ItemID"])
        if iid not in wanted:continue
        tree=num(r["ItemBonusTreeID"])
        if tree not in tree_links:continue
        before=len(found[iid])+len(proof[iid])
        found[iid].update(tree_links[tree])
        proof[iid].update((tree,bonus,category,node)
                           for bonus,category,node in direct.get(tree,()))
        item_link_count+=len(found[iid])+len(proof[iid])-before
        need(item_link_count<=review.MAX_PROPAGATED_LINKS,
             "LIMIT_SOURCE_ITEM_LINK_LIMIT")
    return {"schema":"equipment_limit_bonus_source_v1",
        "status":"POTENTIAL_EQUIPMENT_LIMIT_LINKS_OBSERVED",
        "reviewed_item_count":len(wanted),
        "reviewed_item_ids":sorted(wanted),
        "items":[{"item_id":iid,
            "potential_links":[{"entry_bonus_id":b,"assigning_bonus_id":s,
                                 "limit_category_id":c}
                                for b,s,c in sorted(links)],
            "direct_context_free_root_leaves":[{"root_tree_id":t,"bonus_id":b,
                "limit_category_id":c,"node_id":n}
                for t,b,c,n in sorted(proof.get(iid,()))]}
                 for iid,links in sorted(found.items())],
        "category_quantity_verified":False,"variant_applicability_verified":False,
        "absence_proves_unlimited":False,"automatic_admission":False,
        "native_calls":0}


def _review_equipment_limit_sources(*,root,build,ids,table_paths,bonus_receipt):
    """Independent optional derived attachment; old effect/A7 seals unchanged."""
    import inspect
    try:
        identity={"game_build":build,"bonus_review_receipt_sha256":bonus_receipt,
            "review_ids_sha256":digest(canonical(sorted(ids)).encode("utf8")),
            "projection_sha256":digest(inspect.getsource(
                _discover_equipment_limit_sources).encode("utf8"))}
        generation=_derived_source_generation("season-equipment-limit-review",identity)
        relative="source/"+generation+".json"
        def execute():
            result=_discover_equipment_limit_sources(ids,table_paths)
            result["source_identity"]=identity
            stage_engine._atomic_write(root/relative,
                (canonical(result)+"\n").encode("utf8"))
        def validate(outputs):
            result=json.loads(outputs["review"].read_text("utf8"))
            return (result.get("schema")=="equipment_limit_bonus_source_v1"
                    and result.get("source_identity")==identity
                    and result.get("automatic_admission") is False
                    and result.get("native_calls")==0)
        stage=stage_engine.execute_stage(root=root,stage_id=generation,
            stage_version="equipment-limit-bonus-source-v1",inputs=identity,
            outputs={"review":relative},execute=execute,validate=validate)
        result=json.loads((root/relative).read_text("utf8"))
        return {"status":result["status"],"reviewed_item_count":result["reviewed_item_count"],
            "candidate_item_count":len(result["items"]),
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "network_calls_by_stage":0,"native_calls":0}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            bonus_effect_review.BonusReviewBlocked,OSError,ValueError,
            KeyError,TypeError,AttributeError) as exc:
        reason=str(exc).split(":",1)[0]
        return {"status":"EQUIPMENT_LIMIT_SOURCE_PENDING",
            "reason":reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                else "EQUIPMENT_LIMIT_SOURCE_UNAVAILABLE",
            "network_calls_by_stage":0,"native_calls":0}


_LIMIT_CATEGORY_COLUMNS={
    "ItemLimitCategory":("ID","Quantity","Flags"),
    "ItemLimitCategoryCondition":("ID","ParentItemLimitCategoryID",
                                  "AddQuantity","PlayerConditionID")}


def _equipment_limit_table_rows(raw,table):
    """Bounded same-build table decoder. No category name or ID policy."""
    import csv,io
    need(type(raw) is bytes and 0<len(raw)<=4_000_000,
         "EQUIPMENT_LIMIT_TABLE_SIZE_INVALID:"+table)
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    fields=_LIMIT_CATEGORY_COLUMNS[table]
    need(set(fields)<=set(reader.fieldnames or ()),
         "EQUIPMENT_LIMIT_TABLE_COLUMNS_INVALID:"+table)
    result={};seen=set()
    for i,row in enumerate(reader):
        need(i<100000,"EQUIPMENT_LIMIT_TABLE_ROW_LIMIT:"+table)
        values={k:int(row[k]) for k in fields}
        iid=values["ID"]
        need(iid>=0 and iid not in seen,
             "EQUIPMENT_LIMIT_TABLE_DUPLICATE_OR_INVALID_ID:"+table)
        seen.add(iid)
        need(all(-2**31<=v<2**32 for v in values.values()) and
             all(v>=0 for k,v in values.items() if k not in ("AddQuantity","Flags")),
             "EQUIPMENT_LIMIT_TABLE_VALUE_INVALID:"+table)
        if table=="ItemLimitCategory":
            name=row.get("Name_lang")
            values["name_enUS"]=name if isinstance(name,str) and 0<len(name)<=256 else None
        result[iid]=values
    need(table!="ItemLimitCategory" or bool(result),
         "EQUIPMENT_LIMIT_CATEGORY_TABLE_EMPTY")
    return result


def _equipment_limit_base_rows(ids,path):
    """Distinguish explicit zero from unobserved ItemSparse rows/fields."""
    import csv
    wanted=set(ids);found={}
    need(path.is_file() and not path.is_symlink() and
         0<path.stat().st_size<=season_join.MAX_CSV_BYTES,
         "EQUIPMENT_LIMIT_BASE_SOURCE_SIZE_INVALID")
    with path.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        need({"ID","LimitCategory"}<=set(reader.fieldnames or ()),
             "EQUIPMENT_LIMIT_BASE_COLUMNS_MISSING")
        for i,row in enumerate(reader):
            need(i<season_join.MAX_ROWS,"EQUIPMENT_LIMIT_BASE_ROW_LIMIT")
            iid=int(row["ID"])
            if iid not in wanted:continue
            need(iid not in found,"EQUIPMENT_LIMIT_BASE_DUPLICATE_ITEM")
            raw=row.get("LimitCategory")
            try:value=int(raw)
            except (ValueError,TypeError):value=None
            found[iid]=value if value is not None and 0<=value<2**32 else None
    return [{"item_id":iid,"base_limit_category_id":found.get(iid),
             "base_limit_observed":found.get(iid) is not None}
            for iid in sorted(wanted)]


def _equipment_limit_category_facts(category_ids,category_rows,condition_rows):
    """Observed base quantities; conditional/unknown rules are not caps."""
    conditions={}
    for row in condition_rows.values():
        cid=row["ParentItemLimitCategoryID"]
        if cid in category_ids:conditions.setdefault(cid,[]).append(row)
    result=[]
    for cid in sorted(category_ids):
        row=category_rows.get(cid)
        mods=sorted(conditions.get(cid,[]),key=lambda r:r["ID"])
        quantity=row["Quantity"] if row is not None else None
        flags=row["Flags"] if row is not None else None
        if row is None:status="CATEGORY_ROW_MISSING"
        elif flags==0:status="INVENTORY_LIMIT_NOT_EQUIPMENT_CAP"
        elif flags!=1:status="CATEGORY_MODE_UNRESOLVED"
        elif mods:status="CONDITIONAL_QUANTITY_UNRESOLVED"
        elif quantity<=0:status="CATEGORY_QUANTITY_UNRESOLVED"
        else:status="UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED"
        result.append({"limit_category_id":cid,"base_quantity":quantity,
            "name_enUS":row.get("name_enUS") if row is not None else None,
            "flags":flags,"conditions":mods,"status":status,
            "unconditional_equipment_quantity":quantity if status==
                "UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED" else None})
    return result


def refresh_equipment_limit_categories(*,root,build,limit_review,transport=None):
    """Normal Build/explicit refresh optional source join, never admission.

    Reuse the prior graph seal and original v161 ItemSparse. Only two small
    missing same-build tables can require HTTP. No large source reread on a
    verified base projection hit; missing evidence never means unlimited.
    """
    import inspect,csv
    root=pathlib.Path(root)
    attempted=[0];base_stage=None
    try:
        graph_stage=limit_review["source_stage"]
        sid=graph_stage["stage_id"]
        rel="source/"+sid+".json"
        need(sid.startswith("season-equipment-limit-review-") and
             graph_stage["output_paths"]=={"review":rel},
             "EQUIPMENT_LIMIT_GRAPH_SCOPE_DRIFT")
        files,p=stage_engine._safe_paths(root,sid,{"review":rel})
        receipt=stage_engine._read_receipt(p)
        need(receipt["status"]=="COMPLETE" and
             receipt["stage_version"]=="equipment-limit-bonus-source-v1" and
             receipt["receipt_sha256"]==graph_stage["receipt_sha256"],
             "EQUIPMENT_LIMIT_GRAPH_RECEIPT_DRIFT")
        stage_engine._verify_outputs(receipt,files)
        graph=json.loads((root/rel).read_text("utf8"))
        ids=set(graph["reviewed_item_ids"])
        need(graph.get("schema")=="equipment_limit_bonus_source_v1" and
             graph["source_identity"]["game_build"]==build and
             len(ids)==graph["reviewed_item_count"] and
             0<len(ids)<=bonus_effect_review.MAX_ITEMS,
             "EQUIPMENT_LIMIT_GRAPH_BUILD_OR_SCOPE_DRIFT")
        # Read the existing v161 receipt only; verify its consumed sparse
        # bytes on a new base projection, not on every category retry.
        expected={"receipt":"wago/receipt.json","ItemSparse":"wago/ItemSparse.csv"}
        sparse_files,p=stage_engine._safe_paths(root,"fresh-wago-db2",expected)
        wago=stage_engine._read_receipt(p)
        need(wago["status"]=="COMPLETE" and
             wago["stage_version"]=="v161-normal-collector-1" and
             all(wago["output_paths"].get(k)==v for k,v in expected.items()),
             "EQUIPMENT_LIMIT_BASE_STAGE_UNAVAILABLE")
        raw_record,_=stage_engine._snapshot({"receipt":sparse_files["receipt"]})
        need(raw_record["receipt"]==wago["outputs"]["receipt"],
             "EQUIPMENT_LIMIT_BASE_RECEIPT_DRIFT")
        raw=json.loads((root/expected["receipt"]).read_text("utf8"))
        sparse_meta=wago["outputs"]["ItemSparse"]
        need(raw.get("schema")=="v161_wago_zero_seed_csv_snapshot_v1" and
             raw.get("build")==build and raw.get("locale")=="enUS" and
             raw["tables"]["ItemSparse"]["sha256"]==sparse_meta["sha256"] and
             raw["tables"]["ItemSparse"]["bytes"]==sparse_meta["size"],
             "EQUIPMENT_LIMIT_BASE_BUILD_OR_SHA_DRIFT")
        base_identity={"game_build":build,
            "graph_receipt_sha256":receipt["receipt_sha256"],
            "wago_receipt_sha256":wago["receipt_sha256"],
            "item_sparse_sha256":sparse_meta["sha256"],
            "projection_sha256":digest(inspect.getsource(
                _equipment_limit_base_rows).encode("utf8"))}
        base_id=_derived_source_generation("season-equipment-limit-base",base_identity)
        base_rel="source/"+base_id+".json"
        def base_execute():
            actual,_=stage_engine._snapshot({"ItemSparse":sparse_files["ItemSparse"]})
            need(actual["ItemSparse"]==sparse_meta,"EQUIPMENT_LIMIT_BASE_BYTES_DRIFT")
            items=_equipment_limit_base_rows(ids,root/expected["ItemSparse"])
            categories={r["base_limit_category_id"] for r in items
                        if r["base_limit_observed"] and r["base_limit_category_id"]>0}
            categories.update(link["limit_category_id"] for row in graph["items"]
                              for link in row["potential_links"])
            doc={"schema":"equipment_limit_base_source_v1","source_identity":base_identity,
                "items":items,"category_ids":sorted(categories),"absence_proves_unlimited":False}
            stage_engine._atomic_write(root/base_rel,(canonical(doc)+"\n").encode("utf8"))
        def base_validate(files):
            doc=json.loads(files["base"].read_text("utf8"))
            return (doc.get("schema")=="equipment_limit_base_source_v1" and
                    doc.get("source_identity")==base_identity and
                    doc.get("absence_proves_unlimited") is False and
                    {r["item_id"] for r in doc["items"]}==ids)
        base_stage=stage_engine.execute_stage(root=root,stage_id=base_id,
            stage_version="equipment-limit-base-v1",inputs=base_identity,
            outputs={"base":base_rel},execute=base_execute,validate=base_validate)
        base=json.loads((root/base_rel).read_text("utf8"))
        category_ids=set(base["category_ids"])
        if not category_ids:
            return {"status":"NO_REFERENCED_EQUIPMENT_LIMIT_CATEGORIES",
                "base_source_stage":base_stage,"candidate_category_count":0,
                "network_calls_by_stage":0,"native_calls":0,
                "automatic_admission":False}
        tables={};stamps={}
        for table in _LIMIT_CATEGORY_COLUMNS:
            url="https://wago.tools/db2/"+table+"/csv?"+urlencode(
                {"build":build,"locale":"enUS"})
            def obtain():
                attempted[0]+=1
                req=Request(url,headers={"User-Agent":"SIMC-Secondary-Limit/1.0",
                                         "Accept":"text/csv"})
                data=bytearray()
                with (urlopen if transport is None else transport)(req,timeout=60) as response:
                    need(response.status==200,"EQUIPMENT_LIMIT_HTTP_NON_200")
                    while True:
                        chunk=response.read(65536)
                        if not chunk:break
                        data.extend(chunk)
                        need(len(data)<=4_000_000,"EQUIPMENT_LIMIT_HTTP_SIZE_LIMIT")
                return bytes(data)
            def valid(data):
                try:_equipment_limit_table_rows(data,table);return True
                except (ValueError,TypeError,KeyError,UnicodeError,csv.Error):return False
            _,data,stamp=_sealed_season_raw_source(root=root,
                source_id="season-limit-raw-"+table,build=build,url=url,
                relative="source/raw_"+table+".csv",obtain=obtain,validate_bytes=valid)
            tables[table]=data;stamps[table]=stamp
        identity={"game_build":build,"base_receipt_sha256":base_stage["receipt_sha256"],
            "raw_receipts":stamps,"projection_sha256":digest(
                (inspect.getsource(_equipment_limit_category_facts)+
                 inspect.getsource(_equipment_limit_table_rows)).encode("utf8"))}
        stage_id=_derived_source_generation("season-equipment-limit-quantity",identity)
        relative="source/"+stage_id+".json"
        def execute():
            facts=_equipment_limit_category_facts(category_ids,
                _equipment_limit_table_rows(tables["ItemLimitCategory"],"ItemLimitCategory"),
                _equipment_limit_table_rows(tables["ItemLimitCategoryCondition"],
                                            "ItemLimitCategoryCondition"))
            doc={"schema":"equipment_limit_category_source_v1","source_identity":identity,
                "categories":facts,"variant_applicability_verified":False,
                "automatic_admission":False}
            stage_engine._atomic_write(root/relative,(canonical(doc)+"\n").encode("utf8"))
        def validate(files):
            doc=json.loads(files["categories"].read_text("utf8"))
            return (doc.get("schema")=="equipment_limit_category_source_v1" and
                    doc.get("source_identity")==identity and
                    doc.get("automatic_admission") is False and
                    doc.get("variant_applicability_verified") is False and
                    {r["limit_category_id"] for r in doc["categories"]}==category_ids)
        stage=stage_engine.execute_stage(root=root,stage_id=stage_id,
            stage_version="equipment-limit-quantity-v1",inputs=identity,
            outputs={"categories":relative},execute=execute,validate=validate)
        doc=json.loads((root/relative).read_text("utf8"))
        return {"status":"EQUIPMENT_LIMIT_CATEGORY_SOURCE_OBSERVED",
            "base_source_stage":base_stage,"category_source_stage":stage,
            "candidate_category_count":len(category_ids),
            "unconditional_equipment_quantity_count":sum(
                r["unconditional_equipment_quantity"] is not None for r in doc["categories"]),
            "network_calls_by_stage":attempted[0],"native_calls":0,
            "automatic_admission":False}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,TypeError,KeyError,AttributeError,csv.Error) as exc:
        reason=str(exc).split(":",1)[0]
        return {"status":"EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING",
            "reason":reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                else "EQUIPMENT_LIMIT_CATEGORY_SOURCE_UNAVAILABLE",
            "base_source_stage":base_stage,"network_calls_by_stage":attempted[0],
            "native_calls":0,"automatic_admission":False}


def _crafted_effect_scope(pool,review):
    """Only scoped effect-bearing crafted output candidates, not all recipes."""
    indirect={r["item_id"] for r in review.get("items",[])}
    return {r["item_id"]:r for r in pool["items"]
            if r.get("season_selection")=="CURRENT_CANDIDATE"
            and any(s.get("source") in ("crafted_fixed_gear","selectable_stat_craft")
                    for s in r.get("acquisition_sources",[]))
            and (r.get("direct_item_effect_record") is True or r["item_id"] in indirect)}


def _project_crafted_variant_sources(scope,craft_path,sparse_path,table_paths,graph):
    """Retain exact recipe output and variant constraints without inventing a variant."""
    from collections import defaultdict
    review=bonus_effect_review
    def observed(row,field):
        value=row.get(field)
        return None if value is None or value=="" else int(value)
    def fields(row,names):
        return {k:observed(row,k) for k in names}
    need(0<len(scope)<=review.MAX_ITEMS,"CRAFT_VARIANT_SCOPE_INVALID")
    need(all(p.is_file() and not p.is_symlink() and
             0<p.stat().st_size<=season_join.MAX_CSV_BYTES
             for p in (craft_path,sparse_path)),"CRAFT_VARIANT_SOURCE_SIZE_INVALID")
    outputs=defaultdict(list);seen=set()
    for r in embellishment_source.rows(craft_path,
            ("ID","Type","CraftedItemID","ItemBonusTreeID")):
        iid=int(r["CraftedItemID"])
        if iid not in scope:continue
        row=fields(r,("ID","Type","CraftedItemID","ItemBonusTreeID",
                      "CraftingDifficultyID","CraftingDifficulty"))
        need(row["ID"]>0 and row["ID"] not in seen,"CRAFT_VARIANT_OUTPUT_ID_INVALID")
        seen.add(row["ID"]);outputs[iid].append(row)
    stats=tuple("StatModifier_bonusStat_"+str(i) for i in range(10))
    physical={}
    for r in embellishment_source.rows(sparse_path,("ID","InventoryType","ExpansionID")):
        iid=int(r["ID"])
        if iid not in scope:continue
        need(iid not in physical,"CRAFT_VARIANT_PHYSICAL_DUPLICATE")
        physical[iid]=fields(r,("InventoryType","ExpansionID","RequiredSkill",
            "RequiredSkillRank","LimitCategory","ItemSet","ItemLevel",*stats))
    roots={r["ItemBonusTreeID"] for rows in outputs.values() for r in rows
           if r["Type"]==embellishment_source.EQUIPMENT_CRAFT_TYPE and r["ItemBonusTreeID"]>0}
    item_roots=defaultdict(set)
    for r in review.rows(table_paths["ItemXBonusTree"],"ItemXBonusTree"):
        iid=review.positive(r["ItemID"]);root=review.positive(r["ItemBonusTreeID"])
        if iid in scope and root:item_roots[iid].add(root)
    all_roots=roots|{t for ts in item_roots.values() for t in ts}
    # Shared tree index once, walk only exact recipe/item roots, then retain
    # only referenced groups and lists. Unknown numeric context stays None.
    by_tree=defaultdict(list)
    node_fields=("ID","ParentItemBonusTreeID","ChildItemBonusTreeID",
                 "ChildItemBonusListID","ChildItemBonusListGroupID",*review.NODE_CONTEXT_FIELDS)
    for r in review.rows(table_paths["ItemBonusTreeNode"],"ItemBonusTreeNode"):
        tree=review.positive(r["ParentItemBonusTreeID"])
        if tree:by_tree[tree].append(fields(r,node_fields))
    visited=set();pending=list(all_roots);nodes={};group_ids=set();bonus_ids=set()
    while pending:
        tree=pending.pop()
        if tree in visited:continue
        visited.add(tree)
        need(len(visited)<=review.MAX_PROPAGATED_LINKS,"CRAFT_VARIANT_TREE_LIMIT")
        rows=by_tree.get(tree,[])
        nodes[tree]=sorted(rows,key=lambda r:(r["ID"] is None,r["ID"] or 0))
        for row in rows:
            if (row["ChildItemBonusTreeID"] or 0)>0:pending.append(row["ChildItemBonusTreeID"])
            if (row["ChildItemBonusListID"] or 0)>0:bonus_ids.add(row["ChildItemBonusListID"])
            if (row["ChildItemBonusListGroupID"] or 0)>0:group_ids.add(row["ChildItemBonusListGroupID"])
    del by_tree
    groups=defaultdict(list)
    group_fields=("ID","ItemBonusListGroupID","ItemBonusListID","ItemLevelSelectorID",
                  "SequenceValue","ItemExtendedCostID","PlayerConditionID","Flags",
                  "ItemLogicalCostGroupID")
    for r in review.rows(table_paths["ItemBonusListGroupEntry"],"ItemBonusListGroupEntry"):
        group=review.positive(r["ItemBonusListGroupID"])
        if group in group_ids:
            row=fields(r,group_fields);groups[group].append(row)
            if row["ItemBonusListID"]>0:bonus_ids.add(row["ItemBonusListID"])
    bonuses=defaultdict(list)
    for r in review.rows(table_paths["ItemBonus"],"ItemBonus"):
        bonus=review.positive(r["ParentItemBonusListID"])
        if bonus in bonus_ids:
            bonuses[bonus].append(fields(r,("ID","ParentItemBonusListID","Type",
                                           "Value_0","Value_1","Value_2","Value_3","OrderIndex")))
    # Keep recipe-root reachability distinct from the ItemXBonusTree
    # limit graph. A recipe may add a different category or nested list.
    recipe_scope={}
    for root_tree in sorted(roots):
        reachable=set();todo=[root_tree];lists=set();group_refs=set()
        while todo:
            tree=todo.pop()
            if tree in reachable:continue
            reachable.add(tree)
            for node in nodes.get(tree,[]):
                if (node["ChildItemBonusTreeID"] or 0)>0:todo.append(node["ChildItemBonusTreeID"])
                if (node["ChildItemBonusListID"] or 0)>0:lists.add(node["ChildItemBonusListID"])
                if (node["ChildItemBonusListGroupID"] or 0)>0:group_refs.add(node["ChildItemBonusListGroupID"])
        lists.update(r["ItemBonusListID"] for group in group_refs
                     for r in groups.get(group,[]) if r["ItemBonusListID"]>0)
        observed_rows=[r for b in lists for r in bonuses.get(b,[])]
        recipe_scope[root_tree]={"tree_id":root_tree,"reachable_tree_ids":sorted(reachable),
            "group_ids":sorted(group_refs),"candidate_bonus_list_ids":sorted(lists),
            "observed_bonus_types":sorted({r["Type"] for r in observed_rows}),
            "potential_recipe_limit_category_ids":sorted({
                r["Value_0"] for r in observed_rows if r["Type"]==35 and (r["Value_0"] or 0)>0}),
            "nested_bonus_ids_requiring_resolution":sorted({
                r["Value_0"] for r in observed_rows if r["Type"]==50 and (r["Value_0"] or 0)>0}),
            "missing_tree_ids":sorted(t for t in reachable if not nodes.get(t)),
            "missing_group_ids":sorted(g for g in group_refs if not groups.get(g)),
            "missing_bonus_list_ids":sorted(b for b in lists if not bonuses.get(b))}
    limit_rows={r["item_id"]:r for r in graph.get("items",[])}
    reviewed=set(graph["reviewed_item_ids"])
    items=[]
    for iid,pool_row in sorted(scope.items()):
        sp=physical.get(iid);cr=sorted(outputs[iid],key=lambda r:r["ID"])
        valid=[r for r in cr if r["Type"]==embellishment_source.EQUIPMENT_CRAFT_TYPE]
        raw_stats=[sp[k] for k in stats] if sp else []
        mode=("VARIABLE_STAT_PLACEHOLDERS" if {24,25}<=set(raw_stats) else
              "FIXED_STAT_SOURCE" if raw_stats and None not in raw_stats
                   and not ({24,25}&set(raw_stats)) else "STAT_SOURCE_UNRESOLVED")
        links=limit_rows.get(iid,{})
        potential=links.get("potential_links",[])
        direct=links.get("direct_context_free_root_leaves",[])
        base=sp["LimitCategory"] if sp else None
        categories=sorted({r["limit_category_id"] for r in potential}|
                          ({base} if base is not None and base>0 else set()))
        # A direct context-free assignment is evidence, not a full legal
        # equipped variant. Do not upgrade conditional/unknown assignments.
        direct_pairs={(r["bonus_id"],r["limit_category_id"]) for r in direct}
        inherited_direct=bool(potential) and all(
            r["entry_bonus_id"]==r["assigning_bonus_id"] and
            (r["assigning_bonus_id"],r["limit_category_id"]) in direct_pairs
            for r in potential)
        if iid not in reviewed or base is None:limit_status="LIMIT_SOURCE_UNRESOLVED"
        elif len(categories)>1:limit_status="MULTIPLE_LIMIT_CATEGORIES_UNRESOLVED"
        elif potential and not inherited_direct:limit_status="CONDITIONAL_LIMIT_SOURCE"
        elif categories:limit_status="SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED"
        else:limit_status="NO_LIMIT_CATEGORY_OBSERVED_NOT_UNLIMITED"
        if sp is None or sp["InventoryType"]!=pool_row["inventory_type"] or \
                sp["ExpansionID"]!=pool_row["expansion_id"]:
            reason="CRAFT_PHYSICAL_SCOPE_UNRESOLVED"
        elif sp["RequiredSkill"] is None or sp["RequiredSkillRank"] is None:
            reason="CRAFT_SKILL_SOURCE_UNRESOLVED"
        elif sp["RequiredSkill"]!=0 or sp["RequiredSkillRank"]!=0:
            reason="CRAFT_SKILL_REQUIREMENT_REQUIRES_RESOLUTION"
        elif sp["ItemSet"] is None or sp["ItemSet"]!=0:
            reason="CRAFT_SET_MEMBERSHIP_REQUIRES_RESOLUTION"
        elif not valid:reason="CRAFT_EQUIPMENT_OUTPUT_NOT_PROVEN"
        elif len(valid)!=1:reason="CRAFT_OUTPUT_VARIANTS_REQUIRE_RESOLUTION"
        elif mode=="STAT_SOURCE_UNRESOLVED":reason="CRAFT_STAT_MODE_UNRESOLVED"
        elif valid[0]["ItemBonusTreeID"] not in nodes or not nodes[valid[0]["ItemBonusTreeID"]]:
            reason="CRAFT_RECIPE_BONUS_TREE_UNRESOLVED"
        else:reason="CRAFT_EXACT_LEVEL_AND_OPTION_APPLICABILITY_PENDING"
        own_roots=sorted(item_roots.get(iid,()))
        # Resolve unconditional child trees without dropping scaling.
        # Ambiguous/contextual branches, cycles and repeated lists stay pending.
        simple_lists=set();scaling_lists=set();seen_trees=set()
        simple=bool(own_roots);todo=list(own_roots)
        while simple and todo:
            t=todo.pop()
            if t in seen_trees or not nodes.get(t) or len(seen_trees)>=256:
                simple=False;break
            seen_trees.add(t)
            for node in nodes[t]:
                child=node["ChildItemBonusTreeID"];b=node["ChildItemBonusListID"]
                if (node["ChildItemBonusListGroupID"]!=0 or
                        any(node[k]!=0 for k in review.NODE_CONTEXT_FIELDS) or
                        type(child) is not int or type(b) is not int or
                        child<0 or b<0 or bool(child)==bool(b)):
                    simple=False;break
                if child:
                    todo.append(child);continue
                if b in simple_lists or not bonuses.get(b):
                    simple=False;break
                simple_lists.add(b)
                for raw in bonuses[b]:
                    kind=raw["Type"]
                    if kind==0 and all(raw[k]==0 for k in
                            ("Value_0","Value_1","Value_2","Value_3")):
                        continue
                    if kind==4:continue
                    if kind==35 and type(raw["Value_0"]) is int and raw["Value_0"]>0:
                        continue
                    if (kind==49 and not scaling_lists and
                            all(type(raw[k]) is int for k in
                                ("Value_0","Value_1","Value_2","Value_3","OrderIndex")) and
                            raw["Value_0"]>0):
                        scaling_lists.add(b);continue
                    simple=False;break
                if not simple:break
        items.append({"item_id":iid,"source_category":pool_row["category"],
            "source_kinds":sorted({s["source"] for s in pool_row["acquisition_sources"]}),
            "direct_item_effect_record":pool_row.get("direct_item_effect_record") is True,
            "simple_item_root_options_observed":simple,
            "item_root_ids":own_roots,"item_root_bonus_ids":sorted(simple_lists),
            "item_root_scaling_bonus_id":next(iter(scaling_lists)) if simple and scaling_lists else None,
            "physical_source":sp,"crafting_data_outputs":cr,"stat_mode":mode,
            "potential_limit_category_ids":categories,"limit_source_status":limit_status,
            "limit_source_scope":"BASE_AND_ITEM_ROOT_ONLY",
            "direct_limit_root_leaves":direct,
            "recipe_root_ids":sorted({r["ItemBonusTreeID"] for r in valid
                                      if r["ItemBonusTreeID"] in recipe_scope}),
            "reason":reason,
            "variant_applicability_verified":False})
    return {"schema":"crafted_effect_variant_source_v1","items":items,
        "recipe_root_scopes":[r for _,r in sorted(recipe_scope.items())],
        "recipe_trees":[{"tree_id":t,"nodes":rows} for t,rows in sorted(nodes.items())],
        "recipe_groups":[{"group_id":g,"entries":groups[g]} for g in sorted(group_ids)],
        "recipe_bonus_lists":[{"bonus_id":b,"rows":bonuses[b]} for b in sorted(bonus_ids)],
        "automatic_admission":False,"native_calls":0}


def _review_crafted_effect_variants(*,root,build,pool,review,limit_review,table_paths):
    """Optional derived source attachment; no new raw acquisition."""
    import inspect
    try:
        scope=_crafted_effect_scope(pool,review)
        if not scope:return {"status":"NO_SCOPED_CRAFTED_EFFECT_CANDIDATES",
                             "candidate_item_count":0,"native_calls":0}
        graph_stage=limit_review["source_stage"];sid=graph_stage["stage_id"]
        rel="source/"+sid+".json"
        files,p=stage_engine._safe_paths(root,sid,{"review":rel})
        receipt=stage_engine._read_receipt(p)
        need(sid.startswith("season-equipment-limit-review-") and
             receipt["status"]=="COMPLETE" and
             receipt["stage_version"]=="equipment-limit-bonus-source-v1" and
             receipt["output_paths"]=={"review":rel} and
             receipt["receipt_sha256"]==graph_stage["receipt_sha256"],
             "CRAFT_VARIANT_GRAPH_RECEIPT_DRIFT")
        stage_engine._verify_outputs(receipt,files)
        graph=json.loads((root/rel).read_text("utf8"))
        need(graph["schema"]=="equipment_limit_bonus_source_v1" and
             graph["source_identity"]["game_build"]==build,"CRAFT_VARIANT_GRAPH_BUILD_DRIFT")
        expected={"receipt":"wago/receipt.json","CraftingData":"wago/CraftingData.csv",
                  "ItemSparse":"wago/ItemSparse.csv"}
        source,p=stage_engine._safe_paths(root,"fresh-wago-db2",expected)
        original=stage_engine._read_receipt(p)
        need(original["status"]=="COMPLETE" and
             original["stage_version"]=="v161-normal-collector-1" and
             all(original["output_paths"].get(k)==v for k,v in expected.items()),
             "CRAFT_VARIANT_WAGO_STAGE_UNAVAILABLE")
        checked,_=stage_engine._snapshot({"receipt":source["receipt"]})
        need(checked["receipt"]==original["outputs"]["receipt"],
             "CRAFT_VARIANT_WAGO_RECEIPT_DRIFT")
        raw=json.loads((root/expected["receipt"]).read_text("utf8"))
        need(raw["schema"]=="v161_wago_zero_seed_csv_snapshot_v1" and
             raw["build"]==build and raw["locale"]=="enUS" and all(
             raw["tables"][k]["sha256"]==original["outputs"][k]["sha256"] and
             raw["tables"][k]["bytes"]==original["outputs"][k]["size"]
             for k in ("CraftingData","ItemSparse")),"CRAFT_VARIANT_WAGO_BUILD_DRIFT")
        identity={"game_build":build,"graph_receipt_sha256":receipt["receipt_sha256"],
            "wago_receipt_sha256":original["receipt_sha256"],
            "scope_sha256":digest(canonical([scope[i] for i in sorted(scope)]).encode("utf8")),
            "projection_sha256":digest((inspect.getsource(_crafted_effect_scope)+
                inspect.getsource(_project_crafted_variant_sources)).encode("utf8"))}
        stage_id=_derived_source_generation("season-crafted-effect-variant",identity)
        relative="source/"+stage_id+".json"
        def execute():
            actual,_=stage_engine._snapshot({k:source[k] for k in ("CraftingData","ItemSparse")})
            need(all(actual[k]==original["outputs"][k] for k in actual),
                 "CRAFT_VARIANT_WAGO_BYTES_DRIFT")
            result=_project_crafted_variant_sources(scope,root/expected["CraftingData"],
                root/expected["ItemSparse"],table_paths,graph)
            result["source_identity"]=identity
            stage_engine._atomic_write(root/relative,(canonical(result)+"\n").encode("utf8"))
        def validate(files):
            doc=json.loads(files["variants"].read_text("utf8"))
            return (doc.get("schema")=="crafted_effect_variant_source_v1" and
                    doc.get("source_identity")==identity and doc.get("automatic_admission") is False
                    and {r["item_id"] for r in doc["items"]}==set(scope))
        stage=stage_engine.execute_stage(root=root,stage_id=stage_id,
            stage_version="crafted-effect-variant-source-v1",inputs=identity,
            outputs={"variants":relative},execute=execute,validate=validate)
        return {"status":"CRAFTED_EFFECT_VARIANT_SOURCES_OBSERVED",
                "candidate_item_count":len(scope),"source_stage":stage,"native_calls":0}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            bonus_effect_review.BonusReviewBlocked,OSError,ValueError,KeyError,TypeError) as exc:
        reason=str(exc).split(":",1)[0]
        return {"status":"CRAFTED_EFFECT_VARIANT_SOURCE_PENDING",
                "reason":reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                    else "CRAFTED_EFFECT_VARIANT_SOURCE_UNAVAILABLE","native_calls":0}


def _project_inherent_fixed_craft_inputs(craft,categories):
    """One deliberately narrow input contract; no acquisition simulator.

    Pinned SimC accepts an explicit ilevel, reads the base direct effect,
    and Type52 only changes level/crafting quality. Item-root Type4/35
    lists carry description/limit metadata, not a new SimC effect.
    Unconditional child trees and a zero-valued Type0 leaf are accepted;
    an exact Type49 scaling list is preserved as a required input option.
    Other shapes remain pending, not silently stripped or normalized.
    """
    roots={r["tree_id"]:r for r in craft["recipe_root_scopes"]}
    facts={r["limit_category_id"]:r for r in categories["categories"]}
    semantic=[r for r in facts.values() if r.get("name_enUS")=="Embellished" and
              r.get("status")=="UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED" and
              type(r.get("unconditional_equipment_quantity")) is int and
              1<=r["unconditional_equipment_quantity"]<=255]
    out=[];pending=[]
    for row in craft["items"]:
        iid=row["item_id"]
        reason=row["reason"]
        if reason!="CRAFT_EXACT_LEVEL_AND_OPTION_APPLICABILITY_PENDING":
            pass
        elif (row["source_category"]!="special_effect_gear_candidate" or
              not row.get("direct_item_effect_record") or
              not row.get("source_kinds") or
              not set(row["source_kinds"])<={"crafted_fixed_gear","selectable_stat_craft"}):
            reason="CRAFT_DIRECT_FIXED_EFFECT_SCOPE_PENDING"
        elif row["stat_mode"]!="FIXED_STAT_SOURCE":
            reason="CRAFT_VARIABLE_STAT_INPUT_PENDING"
        elif not row.get("simple_item_root_options_observed"):
            reason="CRAFT_ITEM_ROOT_OPTIONS_UNRESOLVED"
        elif (row["limit_source_status"]!="SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED" or
              len(row["potential_limit_category_ids"])!=1 or len(semantic)!=1 or
              row["potential_limit_category_ids"][0]!=semantic[0]["limit_category_id"]):
            reason="CRAFT_EMBELLISHED_CATEGORY_OWNERSHIP_PENDING"
        elif len(row["recipe_root_ids"])!=1:
            reason="CRAFT_RECIPE_ROOT_UNRESOLVED"
        else:
            root=roots.get(row["recipe_root_ids"][0],{})
            types=set(root.get("observed_bonus_types",[]))
            if (52 not in types or not types<={4,52} or
                any(root.get(k) for k in ("missing_tree_ids","missing_group_ids",
                    "missing_bonus_list_ids","nested_bonus_ids_requiring_resolution",
                    "potential_recipe_limit_category_ids"))):
                reason="CRAFT_RECIPE_OPTIONS_NOT_QUALITY_ONLY"
            else:
                marker={"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
                    "limit_category_id":semantic[0]["limit_category_id"],
                    "equipment_quantity":semantic[0]["unconditional_equipment_quantity"]}
                scaling=row.get("item_root_scaling_bonus_id")
                if scaling is not None:
                    if (type(scaling) is not int or not 0<scaling<10**10 or
                            scaling not in row.get("item_root_bonus_ids",[])):
                        pending.append({"item_id":iid,"reason":"CRAFT_SCALING_OPTION_UNRESOLVED"})
                        continue
                    marker["required_bonus_id"]=str(scaling)
                out.append({"item_id":iid,"inherent_crafted_input":marker})
                continue
        pending.append({"item_id":iid,"reason":reason})
    return {"rows":out,"pending":pending}


def _project_trinket_equipment_limits(ids,graph,base,quantity,craft=None,*,crafted_ids=()):
    """Exact category observations for default physical trinket inputs.

    Base and item-root assignments cannot disagree. A bonus-only crafted
    case must meet the existing fixed-craft source contract; a mere
    crafted item, direct leaf or quantity of two is not an embellishment.
    No explicit user bonus variant is admitted by this display projection.
    """
    reviewed=set(graph["reviewed_item_ids"])
    bases={r["item_id"]:r for r in base["items"]}
    links={r["item_id"]:r["potential_links"] for r in graph["items"]}
    facts={r["limit_category_id"]:r for r in quantity["categories"]}
    crafted={}
    if craft is not None:
        rows=[{**row,"source_category":"special_effect_gear_candidate"}
              for row in craft["items"] if row["source_category"]=="trinket"
              and row["item_id"] in ids]
        crafted={r["item_id"]:r["inherent_crafted_input"] for r in
                 _project_inherent_fixed_craft_inputs({**craft,"items":rows},quantity)["rows"]}
    craft_rows={r["item_id"]:r for r in (craft or {}).get("items",[])}
    roots={r["tree_id"]:r for r in (craft or {}).get("recipe_root_scopes",[])}
    out={}
    for iid in sorted(set(ids)&reviewed):
        row=bases.get(iid,{})
        if row.get("base_limit_observed") is not True:continue
        cid=row.get("base_limit_category_id")
        if type(cid) is not int or cid<0:continue
        potential={r["limit_category_id"] for r in links.get(iid,[])}
        # Recipe roots can assign a category independently of ItemXBonusTree.
        variant=craft_rows.get(iid)
        if iid in crafted_ids and variant is None:continue
        if variant is not None:
            recipe=[roots.get(k,{}) for k in variant.get("recipe_root_ids",[])]
            if not recipe or any(not root or any(root.get(k) for k in
                ("missing_tree_ids","missing_group_ids","missing_bonus_list_ids",
                 "nested_bonus_ids_requiring_resolution")) for root in recipe):
                continue
            potential.update(c for root in recipe
                for c in root.get("potential_recipe_limit_category_ids",[]))
        if iid in crafted and (not cid or cid==crafted[iid]["limit_category_id"]):
            cid=crafted[iid]["limit_category_id"]
        if not cid or potential-{cid}:continue
        # A crafted item with an unresolved variant cannot be inferred from
        # a category name; the existing source contract is needed for that
        # bonus-only assignment. Positive base with no competing assignment
        # is a separate observation.
        fact=facts.get(cid,{})
        cap=fact.get("unconditional_equipment_quantity")
        if (fact.get("status")!="UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED" or
                type(cap) is not int or not 1<=cap<=255 or
                not isinstance(fact.get("name_enUS"),str) or not fact["name_enUS"].strip()):continue
        out[iid]={"limit_category_id":cid,"equipment_quantity":cap,
                  "kind":"embellishment" if fact.get("name_enUS")=="Embellished"
                         else "unique_equipped"}
    return out


def read_trinket_equipment_limits(*,stage_root,build,item_ids,crafted_ids=()):
    """Consume existing sealed compact DB2 derivatives, without HTTP/Native.

    Join quantity -> base -> graph by original receipt SHA. Only the
    requested already-selectable physical IDs are returned. Ambiguous or
    missing records remain unknown rather than zero/unlimited.
    """
    root=pathlib.Path(stage_root)
    receipts=root/".stage_receipts"
    ids=set(item_ids)
    if (not ids or len(ids)>2048 or not all(type(i) is int and i>0 for i in ids)
            or not receipts.is_dir() or receipts.is_symlink()):return {}
    specs={
        "graph":("season-equipment-limit-review","review",
                 "equipment-limit-bonus-source-v1","equipment_limit_bonus_source_v1"),
        "base":("season-equipment-limit-base","base",
                "equipment-limit-base-v1","equipment_limit_base_source_v1"),
        "quantity":("season-equipment-limit-quantity","categories",
                    "equipment-limit-quantity-v1","equipment_limit_category_source_v1"),
        "craft":("season-crafted-effect-variant","variants",
                 "crafted-effect-variant-source-v1","crafted_effect_variant_source_v1")}
    def records(kind):
        family,key,version,schema=specs[kind]
        paths=sorted(receipts.glob(family+"-*.json"))
        if len(paths)>64:return {}
        result={}
        for path in paths:
            try:
                stage=stage_engine._read_receipt(path)
                sid=path.stem
                rel="source/"+sid+".json"
                if (stage.get("stage_id")!=sid or stage.get("status")!="COMPLETE"
                    or stage.get("stage_version")!=version or
                    stage.get("output_paths")!={key:rel}):continue
                files,_=stage_engine._safe_paths(root,sid,{key:rel})
                doc=_read_verified_compact_gear_json(stage,key,files[key])
                identity=doc.get("source_identity",{})
                if (doc.get("schema")!=schema or identity.get("game_build")!=build
                    or sid!=_derived_source_generation(family,identity) or
                    stage.get("input_fingerprint")!=stage_engine._input_sha(sid,version,identity)):
                    continue
                # Retain only the compact subset needed for this UI/selection.
                # The full original bytes were authenticated before projection.
                if kind in ("graph","base","craft"):
                    doc={"source_identity":identity,
                         "items":[row for row in doc["items"] if row["item_id"] in ids],
                         **({"reviewed_item_ids":sorted(ids.intersection(doc["reviewed_item_ids"]))}
                            if kind=="graph" else {}),
                         **({"recipe_root_scopes":doc["recipe_root_scopes"]} if kind=="craft" else {})}
                    if kind=="graph" and not doc["reviewed_item_ids"]:continue
                result[stage["receipt_sha256"]]=doc
            except (OSError,ValueError,TypeError,KeyError,AttributeError,
                    stage_engine.StageExecutionBlocked):
                continue
        return result
    graphs,bases,quantities,crafts=(records(k) for k in ("graph","base","quantity","craft"))
    found={};conflicts=set()
    for quantity in quantities.values():
        base=bases.get(quantity["source_identity"].get("base_receipt_sha256"))
        if base is None:continue
        gid=base["source_identity"].get("graph_receipt_sha256")
        graph=graphs.get(gid)
        if graph is None:continue
        variants=[c for c in crafts.values() if
            c["source_identity"].get("graph_receipt_sha256")==gid and
            c["source_identity"].get("wago_receipt_sha256")==
                base["source_identity"].get("wago_receipt_sha256")]
        # A missing crafted attachment never invalidates the observed
        # physical base category, but cannot prove a bonus-only assignment.
        try:
            for variant in variants or [None]:
                for iid,proof in _project_trinket_equipment_limits(
                        ids,graph,base,quantity,variant,crafted_ids=crafted_ids).items():
                    if iid in found and found[iid]!=proof:conflicts.add(iid)
                    else:found[iid]=proof
        except (ValueError,TypeError,KeyError,AttributeError):
            continue
    return {iid:proof for iid,proof in found.items() if iid not in conflicts}


def _project_inherent_variable_craft_inputs(craft,categories):
    """Same direct-effect/quantity/root proof, but retain variable stat ownership.

    Keep the fixed projector bytes and its existing session pins unchanged.
    Only proven current selectable-stat recipe rows are considered here.
    """
    rows=[{**r,"source_category":"special_effect_gear_candidate",
           "stat_mode":"FIXED_STAT_SOURCE"} for r in craft["items"]
          if r["source_category"]=="selectable_stat_craft" and
             r["stat_mode"]=="VARIABLE_STAT_PLACEHOLDERS" and
             set(r.get("source_kinds",[]))=={"selectable_stat_craft"}]
    projected=_project_inherent_fixed_craft_inputs(
        {**craft,"items":rows},categories)
    return {"rows":[{**r,"inherent_crafted_input":{
        **r["inherent_crafted_input"],"basis":"SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL"}}
        for r in projected["rows"]],"pending":projected["pending"]}


def _crafted_set_scope(pool):
    """Only same-expansion direct-effect crafted set members, including
    the tier-slot rows provisionally withheld by v165. No class-tier change."""
    return {r["item_id"]:r for r in pool["items"]
            if type(r.get("item_set_id")) is int and r["item_set_id"]>0
            and r.get("expansion_id")==pool["expansion_id"]
            and r.get("direct_item_effect_record") is True
            and r.get("inventory_type") in source_gear_pool.SPECIAL_INVENTORY_TYPES
            and {x.get("source") for x in r.get("acquisition_sources",[])}==
                {"crafted_fixed_gear"}}


def _project_crafted_set_membership(scope,set_bytes,spell_bytes):
    """Consume exact v245 relations, not set names or guessed thresholds.
    SimC retains all set-effect evaluation; this is physical membership."""
    member_fields=[f"ItemID_{i}" for i in range(17)]
    wanted={r["item_set_id"] for r in scope.values()}
    sets={};spells={}
    for r in tier_db.rows(set_bytes,("ID","Name_lang","RequiredSkill",
                           "RequiredSkillRank",*member_fields),"ItemSet"):
        sid=int(r["ID"])
        if sid not in wanted:continue
        need(sid not in sets,"CRAFT_SET_SOURCE_DUPLICATE")
        ids=[int(r[k]) for k in member_fields if int(r[k])>0]
        if (not ids or len(ids)!=len(set(ids)) or
                int(r["RequiredSkill"])!=0 or int(r["RequiredSkillRank"])!=0):
            continue
        sets[sid]={"item_set_id":sid,"name":r["Name_lang"],"member_ids":sorted(ids)}
    for r in tier_db.rows(spell_bytes,("ItemSetID","ChrSpecID","SpellID","Threshold"),
                          "ItemSetSpell"):
        sid=int(r["ItemSetID"])
        if sid not in wanted:continue
        spells.setdefault(sid,[]).append(r)
    approved={}
    for sid,entry in sets.items():
        ids=entry["member_ids"]
        # Keep exact distinct supported members of this combat craft family.
        # No promotion of missing or noncraft class-tier pieces.
        if any(i not in scope or scope[i]["item_set_id"]!=sid for i in ids):
            continue
        if {r["item_id"] for r in scope.values() if r["item_set_id"]==sid}!=set(ids):
            continue
        if len({scope[i]["inventory_type"] for i in ids})!=len(ids):continue
        bonuses=spells.get(sid,[])
        if not bonuses or any(int(r["ChrSpecID"])!=0 or
             int(r.get("TraitSubTreeID","0"))!=0 or int(r["SpellID"])<=0 or
             not 1<=int(r["Threshold"])<=len(ids) for r in bonuses):
            continue
        # Store all observed unconditional threshold/spell relations, not a
        # reimplementation of their DPS mechanics.
        pairs=sorted({(int(r["Threshold"]),int(r["SpellID"])) for r in bonuses})
        if len(pairs)!=len(bonuses):continue
        entry={**entry,"bonuses":[{"threshold":n,"spell_id":spell} for n,spell in pairs]}
        approved.update({iid:entry for iid in ids})
    return approved


def _project_crafted_set_fixed_inputs(craft,quantity,membership):
    """Reuse the fixed source contract after resolving only the set reason."""
    usable=[]
    roots={r["tree_id"]:r for r in craft["recipe_root_scopes"]}
    for r in craft["items"]:
        entry=membership.get(r["item_id"])
        if entry is None or r["reason"]!="CRAFT_SET_MEMBERSHIP_REQUIRES_RESOLUTION":
            continue
        physical=r.get("physical_source") or {}
        outputs=[x for x in r["crafting_data_outputs"]
                 if x["Type"]==embellishment_source.EQUIPMENT_CRAFT_TYPE]
        if (physical.get("ItemSet")!=entry["item_set_id"] or
            physical.get("RequiredSkill")!=0 or physical.get("RequiredSkillRank")!=0 or
            r["stat_mode"]!="FIXED_STAT_SOURCE" or len(outputs)!=1 or
            outputs[0]["ItemBonusTreeID"] not in roots):
            continue
        usable.append({**r,"source_category":"special_effect_gear_candidate",
                       "reason":"CRAFT_EXACT_LEVEL_AND_OPTION_APPLICABILITY_PENDING"})
    result=_project_inherent_fixed_craft_inputs({**craft,"items":usable},quantity)
    marks={r["item_id"]:r["inherent_crafted_input"] for r in result["rows"]}
    selected=[]
    for iid,entry in sorted(membership.items()):
        if iid not in marks:continue
        # Require an achievable set threshold within the original common
        # embellishment cap; do not recommend any particular pair.
        peers=[marks[i] for i in entry["member_ids"] if i in marks]
        cap=min([2,*[x["equipment_quantity"] for x in peers]])
        if (len({x["limit_category_id"] for x in peers})!=1 or
            not any(b["threshold"]<=min(cap,len(peers)) for b in entry["bonuses"])):
            continue
        selected.append({"item_id":iid,"inherent_crafted_input":marks[iid],
                         "crafted_set_input":entry})
    return selected


def _read_craft_input_stage(root,stage,key,family,version,schema,build):
    sid=stage["stage_id"];rel="source/"+sid+".json"
    need(sid.startswith(family+"-") and stage["output_paths"]=={key:rel},
         "CRAFT_INPUT_SOURCE_SCOPE_DRIFT")
    files,p=stage_engine._safe_paths(root,sid,{key:rel})
    receipt=stage_engine._read_receipt(p)
    need(receipt["status"]=="COMPLETE" and receipt["stage_version"]==version and
         receipt["receipt_sha256"]==stage["receipt_sha256"],
         "CRAFT_INPUT_SOURCE_RECEIPT_DRIFT")
    stage_engine._verify_outputs(receipt,files)
    doc=json.loads((root/rel).read_text("utf8"))
    need(doc["schema"]==schema and doc["source_identity"]["game_build"]==build and
         sid==_derived_source_generation(family,doc["source_identity"]),
         "CRAFT_INPUT_SOURCE_IDENTITY_DRIFT")
    return doc


def _seal_inherent_fixed_craft_inputs(*,root,build,gear_receipt,craft_review,category_review):
    if craft_review.get("candidate_item_count")==0:
        return {"status":"NO_SCOPED_INHERENT_CRAFTED_INPUTS","selected_count":0}
    if category_review.get("status")=="NO_REFERENCED_EQUIPMENT_LIMIT_CATEGORIES":
        return {"status":"INHERENT_FIXED_CRAFT_INPUTS_REVIEWED",
                "reason":"NO_REFERENCED_EQUIPMENT_LIMIT_CATEGORIES",
                "selected_count":0}
    try:
        cs=craft_review["source_stage"];qs=category_review["category_source_stage"]
        craft=_read_craft_input_stage(root,cs,"variants","season-crafted-effect-variant",
            "crafted-effect-variant-source-v1","crafted_effect_variant_source_v1",build)
        quantity=_read_craft_input_stage(root,qs,"categories","season-equipment-limit-quantity",
            "equipment-limit-quantity-v1","equipment_limit_category_source_v1",build)
        base=_read_craft_input_stage(root,category_review["base_source_stage"],"base",
            "season-equipment-limit-base","equipment-limit-base-v1",
            "equipment_limit_base_source_v1",build)
        need(base["source_identity"]["graph_receipt_sha256"]==
             craft["source_identity"]["graph_receipt_sha256"] and
             quantity["source_identity"]["base_receipt_sha256"]==
             category_review["base_source_stage"]["receipt_sha256"],
             "CRAFT_INPUT_SOURCE_LINEAGE_DRIFT")
        import inspect
        identity={"game_build":build,"gear_receipt_sha256":gear_receipt,
            "craft_receipt_sha256":cs["receipt_sha256"],
            "category_receipt_sha256":qs["receipt_sha256"],
            "projection_sha256":digest(inspect.getsource(
                _project_inherent_fixed_craft_inputs).encode("utf8"))}
        sid=_derived_source_generation("season-inherent-crafted-input",identity)
        rel="source/"+sid+".json"
        def execute():
            doc={"schema":"inherent_fixed_craft_input_v1","source_identity":identity,
                 **_project_inherent_fixed_craft_inputs(craft,quantity)}
            stage_engine._atomic_write(root/rel,(canonical(doc)+"\n").encode("utf8"))
        def validate(files):
            doc=json.loads(files["inputs"].read_text("utf8"))
            return (doc.get("schema")=="inherent_fixed_craft_input_v1" and
                    doc.get("source_identity")==identity and
                    type(doc.get("rows")) is list and type(doc.get("pending")) is list)
        stage=stage_engine.execute_stage(root=root,stage_id=sid,
            stage_version="inherent-fixed-craft-input-v1",inputs=identity,
            outputs={"inputs":rel},execute=execute,validate=validate)
        doc=json.loads((root/rel).read_text("utf8"))
        # Independently sealed variable proof; no mutation of the fixed
        # projector, its stage identity, or installed numeric source.
        variable=_seal_variable_craft_inputs(root,build,identity,craft,quantity)
        # The exact sealed projection already owns pending reasons. Expose
        # only compact classification facts from the authenticated variant
        # rows already in memory; never re-open raw CSVs or change the seal.
        facts={r["item_id"]:r for r in craft["items"]}
        pending_items=[{"item_id":r["item_id"],"reason":r["reason"],
            "source_category":facts[r["item_id"]]["source_category"],
            "stat_mode":facts[r["item_id"]]["stat_mode"]} for r in doc["pending"]]
        return {"status":"INHERENT_FIXED_CRAFT_INPUTS_REVIEWED",
                "selected_count":len(doc["rows"]),"pending_count":len(pending_items),
                "pending_items":pending_items,"source_stage":stage,
                "variable_craft_input_review":variable}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        reason=str(exc).split(":",1)[0]
        return {"status":"INHERENT_FIXED_CRAFT_INPUT_SOURCE_PENDING",
            "reason":reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                     else "INHERENT_FIXED_CRAFT_INPUT_SOURCE_UNAVAILABLE",
            "selected_count":0}


def _variable_craft_projection_sha():
    import inspect
    return digest(canonical([inspect.getsource(_project_inherent_variable_craft_inputs),
                             inspect.getsource(_project_inherent_fixed_craft_inputs)]).encode("utf8"))


def _seal_variable_craft_inputs(root,build,fixed_identity,craft,quantity):
    """Small additive source attachment, never a new A7 or G generation."""
    identity={**fixed_identity,"projection_sha256":_variable_craft_projection_sha()}
    sid=_derived_source_generation("season-variable-crafted-input",identity)
    rel="source/"+sid+".json"
    def execute():
        doc={"schema":"inherent_variable_craft_input_v1","source_identity":identity,
             **_project_inherent_variable_craft_inputs(craft,quantity)}
        stage_engine._atomic_write(root/rel,(canonical(doc)+"\n").encode("utf8"))
    def validate(files):
        doc=json.loads(files["inputs"].read_text("utf8"))
        return (doc.get("schema")=="inherent_variable_craft_input_v1" and
                doc.get("source_identity")==identity and
                type(doc.get("rows")) is list and type(doc.get("pending")) is list)
    try:
        stage=stage_engine.execute_stage(root=root,stage_id=sid,
            stage_version="inherent-variable-craft-input-v1",inputs=identity,
            outputs={"inputs":rel},execute=execute,validate=validate)
        doc=json.loads((root/rel).read_text("utf8"))
        return {"status":"INHERENT_VARIABLE_CRAFT_INPUTS_REVIEWED",
                "selected_count":len(doc["rows"]),"pending_count":len(doc["pending"]),
                "source_stage":stage}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,KeyError,TypeError,AttributeError):
        return {"status":"INHERENT_VARIABLE_CRAFT_INPUT_SOURCE_PENDING","selected_count":0}


def _read_sealed_variable_craft_overlay(root,build,stage,candidate,base_generation,
                                       generation_sha256=None):
    """Read only independently sealed variable proofs for the exact A7 parent.

    The catalogue role stays selectable_stat_craft; this is not a fixed-L
    special and does not enter the representative equipment source.
    """
    import v101_common_representative_equipment as common
    paths=sorted((root/".stage_receipts").glob("season-variable-crafted-input-*.json"))
    if len(paths)>64:return None
    found={};code=_variable_craft_projection_sha()
    for path in paths:
        try:
            sid=path.stem;rel="source/"+sid+".json";target=root/rel
            if not target.is_file() or target.is_symlink() or target.stat().st_size>1_000_000:continue
            doc=json.loads(target.read_text("utf8"));identity=doc["source_identity"]
            if (doc["schema"]!="inherent_variable_craft_input_v1" or
                identity["game_build"]!=build or
                identity["gear_receipt_sha256"]!=stage["receipt_sha256"] or
                identity["projection_sha256"]!=code or
                sid!=_derived_source_generation("season-variable-crafted-input",identity)):
                continue
            receipt=stage_engine.verify_stage(root=root,stage_id=sid,
                stage_version="inherent-variable-craft-input-v1",inputs=identity,
                outputs={"inputs":rel})
            generation=digest(canonical({"base":base_generation,
                "variable_craft":receipt["receipt_sha256"]}).encode("utf8"))
            if generation_sha256 is not None and generation!=generation_sha256:continue
            marks={r["item_id"]:r["inherent_crafted_input"] for r in doc["rows"]}
            if not marks or len(marks)!=len(doc["rows"]):continue
            merged=copy.deepcopy(candidate);seen=set()
            for row in merged["items"]:
                iid=row["item_id"]
                if iid not in marks:continue
                row["inherent_crafted_input"]=marks[iid]
                need(common.inherent_variable_crafted_input(row) is not None,
                     "INHERENT_VARIABLE_CRAFTED_INPUT_ROW_DRIFT")
                seen.add(iid)
            need(seen==set(marks),"INHERENT_VARIABLE_CRAFTED_INPUT_ITEM_MISSING")
            product_gear_db.validate(merged)
            if generation_sha256 is not None:return merged,generation
            key=digest(canonical(merged).encode("utf8"))
            old=found.get(key)
            if old is None or generation<old[1]:found[key]=(merged,generation)
        except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
                OSError,ValueError,TypeError,KeyError):
            continue
    return next(iter(found.values())) if len(found)==1 else None


def _crafted_set_projection_sha():
    import inspect
    return digest(canonical([inspect.getsource(fn) for fn in (
        _crafted_set_scope,_project_crafted_set_membership,
        _project_crafted_set_fixed_inputs,_project_crafted_variant_sources,
        _project_inherent_fixed_craft_inputs)]).encode("utf8"))


def _review_crafted_set_inputs(*,root,build,pool,gear_stage,bonus_stage,category_review,
                               table_paths,candidate):
    """Optional same-build selection attachment. Reuse tier/raw owners."""
    scope=_crafted_set_scope(pool)
    if not scope:return {"status":"NO_SCOPED_CRAFTED_SET_INPUTS","selected_count":0}
    try:
        tier_id="fresh-db2-class-tier-candidates-ilvl"
        expected={t:"source/db2_tier_ilvl_"+t+".csv" for t in tier_db.TABLES}
        expected["candidates"]="source/v245_db2_tier_candidates_ilvl.json"
        wago=stage_engine._read_receipt(root/".stage_receipts/fresh-wago-db2.json")
        scoped_root=_tier_scope_generation_root(root,build,pool["expansion_id"],
                                                 wago["receipt_sha256"])
        tier_root=scoped_root if scoped_root is not None and scoped_root.exists() else root
        files,receipt_path=stage_engine._safe_paths(tier_root,tier_id,expected)
        tier=stage_engine._read_receipt(receipt_path)
        need(tier["status"]=="COMPLETE" and tier["stage_id"]==tier_id and
             tier["output_paths"]==expected,"CRAFT_SET_TIER_SOURCE_PENDING")
        qs=category_review["category_source_stage"]
        # Bind the exact current non-set parent once; old pins keep their
        # existing parent, and a later parent can get its own attachment.
        parent=gear_stage["receipt_sha256"]
        view=_read_sealed_effect_option_overlay(root,build,gear_stage,candidate)
        if view is not None:candidate,parent=view
        for reader in (_read_sealed_inherent_craft_overlay,
                       _read_sealed_variable_craft_overlay):
            view=reader(root,build,gear_stage,candidate,parent)
            if view is not None:candidate,parent=view
        identity={"game_build":build,"gear_receipt_sha256":gear_stage["receipt_sha256"],
            "parent_generation_sha256":parent,"tier_receipt_sha256":tier["receipt_sha256"],
            "wago_receipt_sha256":wago["receipt_sha256"],
            "bonus_receipt_sha256":bonus_stage["receipt_sha256"],
            "category_receipt_sha256":qs["receipt_sha256"],
            "projection_sha256":_crafted_set_projection_sha()}
        sid=_derived_source_generation("season-crafted-set-input",identity)
        rel="source/"+sid+".json"
        def execute():
            subset={k:files[k] for k in ("ItemSet","ItemSetSpell","candidates")}
            actual,_=stage_engine._snapshot(subset)
            need(all(actual[k]==tier["outputs"][k] for k in actual),
                 "CRAFT_SET_TIER_SOURCE_DRIFT")
            td=json.loads(files["candidates"][1].read_text("utf8"))
            need(td["schema"]==tier_db.SCHEMA and td["game_build"]==build and
                 td["expansion_id"]==pool["expansion_id"],"CRAFT_SET_TIER_BUILD_DRIFT")
            names={"Item":"wago/Item.csv","ItemSparse":"wago/ItemSparse.csv",
                   "CraftingData":"wago/CraftingData.csv","receipt":"wago/receipt.json"}
            wf,_=stage_engine._safe_paths(root,"fresh-wago-db2",names)
            actual,_=stage_engine._snapshot(wf)
            need(wago["status"]=="COMPLETE" and all(actual[k]==wago["outputs"][k] for k in actual),
                 "CRAFT_SET_WAGO_SOURCE_DRIFT")
            wd=json.loads((root/names["receipt"]).read_text("utf8"))
            need(wd["build"]==build and wd["locale"]=="enUS","CRAFT_SET_WAGO_BUILD_DRIFT")
            membership=_project_crafted_set_membership(scope,
                files["ItemSet"][1].read_bytes(),files["ItemSetSpell"][1].read_bytes())
            selected=[]
            if membership:
                chosen={i:scope[i] for i in membership}
                graph=_discover_equipment_limit_sources(set(chosen),table_paths)
                craft=_project_crafted_variant_sources(chosen,root/names["CraftingData"],
                    root/names["ItemSparse"],table_paths,graph)
                quantity=_read_craft_input_stage(root,qs,"categories","season-equipment-limit-quantity",
                    "equipment-limit-quantity-v1","equipment_limit_category_source_v1",build)
                marks=_project_crafted_set_fixed_inputs(craft,quantity,membership)
                if marks:
                    by_id={m["item_id"]:m for m in marks}
                    projected_pool={**pool,"items":[{**scope[i],
                        "category":"special_effect_gear_candidate",
                        "season_selection":"CURRENT_CANDIDATE","user_selectable_candidate":True}
                        for i in sorted(by_id)]}
                    compact=compact_gear_db.build(projected_pool,root/names["Item"],root/names["ItemSparse"])
                    selected=[{**row,**by_id[row["item_id"]]} for row in
                              product_gear_db.from_v166(compact)["items"]]
            doc={"schema":"crafted_set_input_v1","source_identity":identity,
                 "rows":selected,"pending_ids":sorted(set(scope)-{r["item_id"] for r in selected})}
            stage_engine._atomic_write(root/rel,(canonical(doc)+"\n").encode("utf8"))
        def validate(files):
            doc=json.loads(files["inputs"].read_text("utf8"))
            return doc.get("schema")=="crafted_set_input_v1" and doc.get("source_identity")==identity
        stage=stage_engine.execute_stage(root=root,stage_id=sid,
            stage_version="crafted-set-input-v1",inputs=identity,
            outputs={"inputs":rel},execute=execute,validate=validate)
        doc=json.loads((root/rel).read_text("utf8"))
        return {"status":"CRAFTED_SET_INPUTS_REVIEWED","selected_count":len(doc["rows"]),
                "pending_count":len(doc["pending_ids"]),"source_stage":stage}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,KeyError,TypeError,AttributeError):
        return {"status":"CRAFTED_SET_INPUT_SOURCE_PENDING","selected_count":0}


def _read_sealed_crafted_set_overlay(root,build,stage,candidate,parent,
                                     generation_sha256=None):
    """Add selection-only fixed crafts. Exact older non-set pins are untouched."""
    import v101_common_representative_equipment as common
    paths=sorted((root/".stage_receipts").glob("season-crafted-set-input-*.json"))
    if len(paths)>64:return None
    found={};code=_crafted_set_projection_sha()
    for path in paths:
        try:
            sid=path.stem;rel="source/"+sid+".json";target=root/rel
            if not target.is_file() or target.is_symlink() or target.stat().st_size>1_000_000:continue
            doc=json.loads(target.read_text("utf8"));identity=doc["source_identity"]
            if (doc["schema"]!="crafted_set_input_v1" or identity["game_build"]!=build or
                identity["gear_receipt_sha256"]!=stage["receipt_sha256"] or
                identity["projection_sha256"]!=code or
                sid!=_derived_source_generation("season-crafted-set-input",identity)):
                continue
            receipt=stage_engine.verify_stage(root=root,stage_id=sid,
                stage_version="crafted-set-input-v1",inputs=identity,outputs={"inputs":rel})
            exact_parent=identity["parent_generation_sha256"]
            generation=digest(canonical({"base":exact_parent,
                "crafted_set":receipt["receipt_sha256"]}).encode("utf8"))
            if generation_sha256 is not None and generation!=generation_sha256:continue
            base=candidate
            if exact_parent!=parent:
                if generation_sha256 is None:continue
                prior=read_sealed_selectable_gear_generation(stage_root=root,build=build,
                    generation_sha256=exact_parent,_allow_crafted_sets=False)
                if prior is None:continue
                base=prior["candidate"]
            if not doc["rows"]:continue
            merged=copy.deepcopy(base);indexed={r["item_id"]:r for r in merged["items"]}
            for row in doc["rows"]:
                iid=row["item_id"];old=indexed.get(iid)
                need(common.inherent_crafted_input(row) is not None and
                     row.get("item_set_id")==row["crafted_set_input"]["item_set_id"] and
                     iid in row["crafted_set_input"]["member_ids"],
                     "CRAFT_SET_INPUT_ROW_DRIFT")
                if old is not None:
                    need(all(old.get(k)==row.get(k) for k in (
                        "category","class_id","subclass_id","inventory_type","item_set_id",
                        "allowed_class_mask","stat_modifier_codes","source_kinds","source_evidence"))
                        and old.get("inherent_crafted_input",row["inherent_crafted_input"])==
                            row["inherent_crafted_input"],"CRAFT_SET_EXISTING_ITEM_DRIFT")
                    row={**old,"inherent_crafted_input":row["inherent_crafted_input"],
                         "crafted_set_input":row["crafted_set_input"]}
                indexed[iid]=row
            merged["items"]=sorted(indexed.values(),key=lambda r:r["item_id"])
            from collections import Counter
            merged["item_count"]=len(indexed)
            merged["role_counts"]=dict(sorted(Counter(r["category"] for r in indexed.values()).items()))
            product_gear_db.validate(merged)
            if generation_sha256 is not None:return merged,generation
            key=digest(canonical(merged).encode("utf8"))
            old=found.get(key)
            if old is None or generation<old[1]:found[key]=(merged,generation)
        except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
                OSError,ValueError,TypeError,KeyError):continue
    return next(iter(found.values())) if len(found)==1 else None


def _read_sealed_inherent_craft_overlay(root,build,stage,candidate,base_generation,
                                       generation_sha256=None,original_candidate=None,
                                       _effect_code_provider=None):
    """Selection-only proof marker on existing A7 rows; old pins unchanged."""
    import inspect
    import v101_common_representative_equipment as common
    paths=sorted((root/".stage_receipts").glob("season-inherent-crafted-input-*.json"))
    if len(paths)>64:return None
    code=digest(inspect.getsource(_project_inherent_fixed_craft_inputs).encode("utf8"))
    found={}
    for path in paths:
        try:
            sid=path.stem;rel="source/"+sid+".json";target=root/rel
            if not target.is_file() or target.is_symlink() or target.stat().st_size>1_000_000:continue
            doc=json.loads(target.read_text("utf8"));identity=doc["source_identity"]
            if (doc["schema"]!="inherent_fixed_craft_input_v1" or
                    identity["game_build"]!=build or
                    identity["gear_receipt_sha256"]!=stage["receipt_sha256"] or
                    identity["projection_sha256"]!=code or
                    sid!=_derived_source_generation("season-inherent-crafted-input",identity)):
                continue
            receipt=stage_engine.verify_stage(root=root,stage_id=sid,
                stage_version="inherent-fixed-craft-input-v1",inputs=identity,
                outputs={"inputs":rel})
            def combined(parent):
                return digest(canonical({"base":parent,
                    "inherent_craft":receipt["receipt_sha256"]}).encode("utf8"))
            generation=combined(base_generation)
            selected_candidate=candidate
            if generation_sha256 is not None and generation_sha256!=generation:
                # New pins encode the exact parent effect view, not whichever
                # equivalent/default view happens to be preferred later.
                if original_candidate is None:continue
                parent=stage["receipt_sha256"]
                if combined(parent)==generation_sha256:
                    selected_candidate=original_candidate
                else:
                    effect_receipts=sorted((root/".stage_receipts").glob(
                        "season-bonus-effect-review-*.json"))
                    if len(effect_receipts)>64:continue
                    matched=None
                    for effect_path in effect_receipts:
                        try:
                            effect_receipt=stage_engine._read_receipt(effect_path)
                            parent=digest(canonical({"gear":stage["receipt_sha256"],
                                "effect_review":effect_receipt["receipt_sha256"]}).encode("utf8"))
                            if combined(parent)==generation_sha256:
                                matched=_read_sealed_effect_option_overlay(
                                    root,build,stage,original_candidate,generation_sha256=parent,
                                    _effect_code_provider=_effect_code_provider)
                                if matched is not None:break
                        except (OSError,ValueError,TypeError,KeyError):continue
                    if matched is None:continue
                    selected_candidate=matched[0]
                generation=generation_sha256
            marks={r["item_id"]:r["inherent_crafted_input"] for r in doc["rows"]}
            if not marks or len(marks)!=len(doc["rows"]):continue
            merged=copy.deepcopy(selected_candidate);seen=set()
            for row in merged["items"]:
                iid=row["item_id"]
                if iid not in marks:continue
                row["inherent_crafted_input"]=marks[iid]
                need(common.inherent_crafted_input(row) is not None,
                     "INHERENT_CRAFTED_INPUT_ROW_DRIFT")
                seen.add(iid)
            need(seen==set(marks),"INHERENT_CRAFTED_INPUT_ITEM_MISSING")
            product_gear_db.validate(merged)
            if generation_sha256 is not None:return merged,generation
            key=digest(canonical(merged).encode("utf8"))
            old=found.get(key)
            if old is None or generation<old[1]:found[key]=(merged,generation)
        except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
                OSError,ValueError,TypeError,KeyError):
            continue
    return next(iter(found.values())) if len(found)==1 else None


def _review_selectable_bonus_effects(*,stage_root,build,gear,transport=None):
    """Review authenticated equipment using shared same-build bonus raw.

    Existing sealed tier relations are reusable, but a completed tier
    cohort is not a prerequisite for optional effect discovery.
    """
    root=pathlib.Path(stage_root)
    attempted=[0]
    source_table=None
    def pending(reason):
        return {"status":"BONUS_EFFECT_SOURCE_PENDING","reason":reason,
                **({"source_table":source_table} if source_table is not None else {}),
                "candidate_item_count":None,"network_calls_by_stage":attempted[0],
                "native_calls":0,"automatic_bonus_attachment":False}
    if not gear.get("candidate_path"):return pending("GEAR_SOURCE_NOT_READY")
    try:
        # Gear stage outputs have already been sealed/verified by v217.
        gear_stage=gear["source_stage"]
        out=gear_stage["output_paths"]
        paths,gear_receipt_path=stage_engine._safe_paths(
            root,gear_stage["stage_id"],out)
        gear_receipt=stage_engine._read_receipt(gear_receipt_path)
        need(gear_receipt.get("receipt_sha256")==gear_stage["receipt_sha256"]
             and gear_receipt.get("status")=="COMPLETE"
             and gear_receipt.get("output_paths")==out,
             "BONUS_GEAR_SOURCE_DRIFT")
        # Recheck only small inputs used here, not any large CSV.
        subset={k:paths[k] for k in ("pool","delve","expanded_source","candidate") if k in paths}
        actual,_=stage_engine._snapshot(subset)
        need(all(gear_receipt["outputs"].get(k)==v for k,v in actual.items()),
             "BONUS_GEAR_OUTPUT_DRIFT")
        pool=json.loads((root/out["pool"]).read_text("utf8"))
        need(pool.get("build")==build,"BONUS_GEAR_BUILD_DRIFT")
        ids={x["item_id"] for x in pool["items"]
             if x["season_selection"]=="CURRENT_CANDIDATE"}
        extension={}
        if "expanded_source" in out:
            expanded=json.loads((root/out["expanded_source"]).read_text("utf8"))
            need(expanded.get("build")==build and
                 expanded.get("db2_display_season_id")==pool.get("db2_display_season_id"),
                 "BONUS_EXPANDED_SOURCE_SCOPE_DRIFT")
            extension=expanded.get("selectable_source_extension") or {}
        ids.update(extension.get("indirect_review_item_ids",[]))
        if "delve" in out:
            delve=json.loads((root/out["delve"]).read_text("utf8")).get("report")
            if delve is not None:ids.update(x["item_id"] for x in delve["items"])
        if not ids:return pending("NO_SOURCE_SCOPED_ITEM_IDS")
        # Prefer independently sealed raw once established. A later tier
        # result must not change the effect review identity for the same
        # bytes. Legacy v250 is a fallback for existing installations.
        stage_id="fresh-v250-raid-bonus-corroboration"
        expected={name:"source/v250_bonus_"+name+".csv" for name in raid_bonus.TABLES}
        expected["result"]="source/v250_raid_bonus_corroboration.json"
        files,receipt_path=stage_engine._safe_paths(root,stage_id,expected)
        receipt=stage_engine._read_receipt(receipt_path) if receipt_path.is_file() else None
        table_paths={}
        raw_identity={}
        def shared_complete(table):
            path=root/".stage_receipts"/("season-bonus-raw-"+table+".json")
            return path.is_file() and stage_engine._read_receipt(path).get("status")=="COMPLETE"
        shared_ready=all(shared_complete(table) for table in raid_bonus.TABLES)
        if not shared_ready and receipt is not None and receipt.get("status")=="COMPLETE":
            need(receipt.get("stage_id")==stage_id and
                 receipt.get("output_paths")==expected,"BONUS_V250_SCOPE_DRIFT")
            stage_engine._verify_outputs(receipt,files)
            v250_doc=json.loads((root/expected["result"]).read_text("utf8"))
            need(v250_doc.get("game_build")==build and
                 v250_doc.get("schema")==raid_bonus.SCHEMA and all(
                 v250_doc.get("source_evidence",{}).get(t+"_sha256")==
                     receipt["outputs"][t]["sha256"] for t in raid_bonus.TABLES),
                 "BONUS_V250_BUILD_OR_SHA_DRIFT")
            table_paths={t:root/expected[t] for t in raid_bonus.TABLES}
            raw_identity["v250_receipt_sha256"]=receipt["receipt_sha256"]
        else:
            for table in raid_bonus.TABLES:
                source_table=table
                target,raw,sealed=_season_bonus_raw_table(
                    root=root,build=build,table=table,transport=transport,attempted=attempted)
                table_paths[table]=target
                raw_identity[table+"_receipt_sha256"]=sealed
                del raw
            source_table=None
        inputs={"game_build":build,**raw_identity,
            "gear_receipt_sha256":gear_stage["receipt_sha256"],
            "review_ids_sha256":digest(canonical(sorted(ids)).encode("utf8")),
            "code_sha256":stage_engine.module_dependency_fingerprint(
                [pathlib.Path(bonus_effect_review.__file__),
                 pathlib.Path(product_gear_db.__file__),
                 pathlib.Path(source_gear_pool.__file__),
                 pathlib.Path(stage_engine.__file__)])["sha256"]}
        for table in ("ItemBonusListGroupEntry","ItemBonus"):
            source_table=table
            target,raw,sealed=_season_bonus_raw_table(
                root=root,build=build,table=table,transport=transport,attempted=attempted)
            table_paths[table]=target
            inputs[table+"_sha256"]=digest(raw)
            inputs[table+"_receipt_sha256"]=sealed
            del raw
        source_table=None
        generation=_derived_source_generation("season-bonus-effect-review",inputs)
        relative="source/"+generation+".json"
        def execute():
            result=bonus_effect_review.discover(ids,table_paths)
            result["game_build"]=build
            result["source_identity"]=inputs
            result.update(bonus_effect_review.reconcile_effect_options(
                result,extension.get("effect_review_rows",[]),
                season_id=pool["db2_display_season_id"]))
            base=json.loads((root/out["candidate"]).read_text("utf8"))
            pending_options=[]
            result["selected_effect_option_rows"]=product_gear_db.effect_option_rows(
                base,result,extension.get("effect_review_rows",[]),pending=pending_options,
                direct_source_items=pool["items"])
            result["selected_effect_option_pending"]=pending_options
            stage_engine._atomic_write(root/relative,
                (canonical(result)+"\n").encode("utf8"))
        def validate(outputs):
            result=json.loads(outputs["review"].read_text("utf8"))
            return (result.get("schema")==bonus_effect_review.SCHEMA
                    and result.get("game_build")==build
                    and result.get("source_identity")==inputs
                    and result.get("automatic_bonus_attachment") is False
                    and result.get("native_calls")==0)
        stage=stage_engine.execute_stage(root=root,stage_id=generation,
            stage_version="bonus-effect-source-only-v1",inputs=inputs,
            outputs={"review":relative},execute=execute,validate=validate)
        result=json.loads((root/relative).read_text("utf8"))
        limit_review=_review_equipment_limit_sources(root=root,build=build,
            ids=ids,table_paths=table_paths,bonus_receipt=stage["receipt_sha256"])
        category_review=refresh_equipment_limit_categories(root=root,build=build,
            limit_review=limit_review,transport=transport)
        attempted[0]+=category_review["network_calls_by_stage"]
        craft_review=_review_crafted_effect_variants(root=root,build=build,pool=pool,
            review=result,limit_review=limit_review,table_paths=table_paths)
        craft_inputs=_seal_inherent_fixed_craft_inputs(root=root,build=build,
            gear_receipt=gear_stage["receipt_sha256"],craft_review=craft_review,
            category_review=category_review)
        set_inputs=_review_crafted_set_inputs(root=root,build=build,pool=pool,
            gear_stage=gear_stage,bonus_stage=stage,category_review=category_review,
            table_paths=table_paths,candidate=json.loads((root/out["candidate"]).read_text("utf8")))
        return {"status":result["status"],"candidate_item_count":result["candidate_item_count"],
                "crafted_set_input_review":set_inputs,
                "equipment_limit_source_review":limit_review,
                "equipment_limit_category_review":category_review,
                "crafted_effect_variant_review":craft_review,
                "inherent_fixed_craft_input_review":craft_inputs,
                "reviewed_item_count":result["reviewed_item_count"],
                "context_free_effect_bonus_candidate_count":result.get("context_free_effect_bonus_candidate_count",0),
                "conditional_or_mixed_bonus_candidate_count":result.get("conditional_or_mixed_bonus_candidate_count",0),
                "effect_option_candidate_count":result.get("effect_option_candidate_count",0),
                "selected_effect_option_count":len(result.get("selected_effect_option_rows",[])),
                "socket_bonus_source_item_count":len((result.get("socket_bonus_source_only") or {}).get("items",[])),
                "candidate_path":str((root/relative).resolve()),
                "source_stage":{k:v for k,v in stage.items() if k!="result"},
                "network_calls_by_stage":attempted[0],"native_calls":0,
                "automatic_bonus_attachment":False}
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            bonus_effect_review.BonusReviewBlocked,OSError,ValueError,
            KeyError,TypeError) as exc:
        return pending(str(exc).split(":",1)[0])


def _effect_review_code_sha(*, _fingerprint=None):
    fingerprint=stage_engine.module_dependency_fingerprint if _fingerprint is None else _fingerprint
    return fingerprint([
        pathlib.Path(bonus_effect_review.__file__),
        pathlib.Path(product_gear_db.__file__),
        pathlib.Path(source_gear_pool.__file__),
        pathlib.Path(stage_engine.__file__)])["sha256"]


def _read_sealed_effect_option_overlay(root,build,stage,candidate,*,diagnostics=None,
                                       generation_sha256=None,_effect_code_provider=None):
    """Read selected-only rows for this exact authenticated gear generation."""
    code=(_effect_review_code_sha() if _effect_code_provider is None
          else _effect_code_provider())
    found={}
    receipts=sorted((root/".stage_receipts").glob("season-bonus-effect-review-*.json"))
    if len(receipts)>64:return None
    def report(sid,reason):
        if diagnostics is not None:diagnostics.append({"review_stage":sid,"reason":reason})
    for path in receipts:
        try:
            sid=path.stem
            rel="source/"+sid+".json"
            target=root/rel
            if not target.is_file() or target.is_symlink() or target.stat().st_size>12_000_000:continue
            # A sealed receipt's lineage can rule out a pinned generation
            # before reading its potentially large review. It cannot admit
            # a matching review: that still requires exact output bytes,
            # source identity and compiler/lineage checks below.
            files,receipt_path=stage_engine._safe_paths(root,sid,{"review":rel})
            receipt=stage_engine._read_receipt(receipt_path)
            stage_engine.need(receipt.get("status")=="COMPLETE","STAGE_NOT_COMPLETE")
            identity=digest(canonical({"gear":stage["receipt_sha256"],
                "effect_review":receipt["receipt_sha256"]}).encode("utf8"))
            if generation_sha256 is not None and identity!=generation_sha256 and diagnostics is None:
                continue
            stage_engine.need(type(receipt.get("outputs")) is dict and
                set(receipt["outputs"])=={"review"},"STAGE_OUTPUT_RECEIPT_SET_INVALID")
            # Parse the very bytes that match the existing receipt, instead
            # of parsing one read and authenticating another.
            review=_read_verified_compact_gear_json(receipt,"review",files["review"])
            inputs=review.get("source_identity") or {}
            if (review.get("schema")!=bonus_effect_review.SCHEMA or
                    review.get("game_build")!=build or inputs.get("game_build")!=build or
                    inputs.get("gear_receipt_sha256")!=stage["receipt_sha256"] or
                    not re.fullmatch(r"[0-9a-f]{64}",str(inputs.get("code_sha256",""))) or
                    (generation_sha256 is None and inputs.get("code_sha256")!=code) or
                    sid!=_derived_source_generation("season-bonus-effect-review",inputs)):
                report(sid,"REVIEW_IDENTITY_MISMATCH");continue
            version="bonus-effect-source-only-v1"
            stage_engine._check_identity(receipt,sid,version,
                stage_engine._input_sha(sid,version,inputs),files)
            # An older compiler is only acceptable for the exact pinned
            # receipt lineage, never for a fresh/default option projection.
            if generation_sha256 is not None and identity!=generation_sha256:continue
            rows=review.get("selected_effect_option_rows",[])
            if not rows:
                report(sid,"NO_SELECTED_EFFECT_OPTION_ROWS");continue
            merged=product_gear_db.merge_effect_option_rows(candidate,rows)
            if generation_sha256 is not None:
                report(sid,"MERGED_PINNED" if inputs["code_sha256"]==code
                       else "MERGED_PINNED_HISTORICAL_COMPILER")
                return merged,identity
            # Different receipt lineage can produce the exact same public
            # catalogue (e.g. legacy tier raw vs shared raw). Equivalent
            # results are not ambiguous; actual differing rows still are.
            key=digest(canonical(merged).encode("utf8"))
            prior=found.get(key)
            if prior is None or identity<prior[1]:found[key]=(merged,identity)
            report(sid,"MERGED")
        except (OSError,ValueError,TypeError,KeyError) as exc:
            reason=str(exc)
            report(path.stem,reason if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason)
                   else type(exc).__name__)
            continue
    return next(iter(found.values())) if len(found)==1 else None


def _resolve_selectable_generation(found):
    """Only prefer an independently verified recovery of a pending optional
    source. Never merge generations or choose by file date/order.

    This is a selection-only view; all shared item rows must be identical.
    Numeric G/profile consumers retain their original installed source.
    """
    if len(found)==1:return next(iter(found.values()))
    if not found:return None
    rows=list(found.values())
    def scope(candidate):
        return tuple(candidate.get(k) for k in
                     ("schema","season_build","db2_display_season_id","expansion_id"))
    def recovers(new,old):
        if old.get("supplementary_delve_status")!="SUPPLEMENTARY_SOURCE_PENDING":
            return False
        if new.get("supplementary_delve_status") not in (
                "SUPPLEMENTARY_SOURCE_OBSERVED","SUPPLEMENTARY_SOURCE_PARTIAL"):
            return False
        a,b=new["candidate"],old["candidate"]
        if scope(a)!=scope(b):return False
        newer={r["item_id"]:r for r in a["items"]}
        return all(newer.get(r["item_id"])==r for r in b["items"])
    preferred=[new for new in rows if all(new is old or recovers(new,old) for old in rows)]
    return preferred[0] if len(preferred)==1 else None


def _saved_recovered_enchant_E_context(*,root,installed,profile_context):
    """Locate the original v232/v233 input of the restored installed profile.

    The caller has restored the exact v113 snapshot. Do not choose a newer
    representative or a different character when more than one original
    profile matches. Authenticate small existing stage outputs, not raw DB2.
    """
    root=pathlib.Path(root).resolve(strict=True)
    need(type(profile_context) is dict and
         profile_context.get("expected_game_build")==installed["game_build"] and
         profile_context.get("verified_target_ilevel")==installed["target_ilevel"] and
         profile_context["source_compilation"]["verified_environment_install"][
             "manifest_sha256"]==installed["manifest_sha256"],
         "RECOVERED_E_SAVED_PROFILE_INSTALL_SCOPE_DRIFT")
    representative=profile_context["fresh_one_spec_simc_representative"]
    summary=representative["source_stage"]
    relative=summary["output_paths"]["candidate"]
    sid=summary["stage_id"]
    paths,stamp_path=stage_engine._safe_paths(root,sid,{"candidate":relative})
    stamp=stage_engine._read_receipt(stamp_path)
    need(stamp["status"]=="COMPLETE" and stamp["stage_id"]==sid and
         stamp["receipt_sha256"]==summary["receipt_sha256"] and
         stamp["output_paths"]=={"candidate":relative} and
         pathlib.Path(representative["candidate_path"]).resolve()==paths["candidate"][1],
         "RECOVERED_E_SAVED_REPRESENTATIVE_STAGE_DRIFT")
    stage_engine._verify_outputs(stamp,paths)
    rep,_=environment_manifest.read_json(paths["candidate"][1])
    need(rep["schema"]==simc_representative.SCHEMA and
         rep["game_build"]==installed["game_build"] and
         rep["simc_revision"]==installed["simc_revision"] and
         rep["target_ilevel"]==installed["target_ilevel"] and
         rep["receipt_sha256"]==simc_source.digest(simc_source.canonical({
             k:v for k,v in rep.items() if k!="receipt_sha256"}).encode("utf8")),
         "RECOVERED_E_SAVED_REPRESENTATIVE_IDENTITY_DRIFT")
    # Only exact existing v233 outputs linked to this representative.
    # Legacy v113 snapshots did not retain the G-probe locator.
    matches={}
    for receipt in sorted((root/".stage_receipts").glob(
            "fresh-one-spec-physical-G-probe-*.json")):
        key=receipt.stem.rsplit("-",1)[-1]
        if not re.fullmatch(r"[a-f0-9]{16}",key):continue
        outputs={"input":"source/v257_one_spec_G_probe_"+key+".simc",
                 "receipt":"source/v257_one_spec_G_probe_receipt_"+key+".json"}
        try:
            probe_paths,stamp_file=stage_engine._safe_paths(root,receipt.stem,outputs)
            probe_stamp=stage_engine._read_receipt(stamp_file)
            if (probe_stamp["status"]!="COMPLETE" or
                probe_stamp["stage_id"]!=receipt.stem or
                probe_stamp["stage_version"]!="v232-v233-source-profile-v3" or
                probe_stamp["output_paths"]!=outputs):
                continue
            proof,_=environment_manifest.read_json(probe_paths["receipt"][1],200_000)
            if (proof.get("source_candidate_receipt_sha256")!=rep["receipt_sha256"] or
                proof.get("schema")!=g_probe_profile.SCHEMA or
                proof.get("status")!="EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED" or
                proof.get("game_build_declared_by_simc_source")!=installed["game_build"] or
                proof.get("target_ilevel")!=installed["target_ilevel"] or
                proof.get("selected_G_slot_ids")!=rep["selected_G_slot_ids"] or
                proof.get("receipt_sha256")!=simc_source.digest(simc_source.canonical({
                    k:v for k,v in proof.items() if k!="receipt_sha256"}).encode("utf8"))):
                continue
            stage_engine._verify_outputs(probe_stamp,probe_paths)
            if (proof["physical_profile_sha256"]!=
                    probe_stamp["outputs"]["input"]["sha256"]):
                continue
            matches.setdefault(proof["receipt_sha256"],{
                "profile_path":str(probe_paths["input"][1]),
                "profile_receipt_path":str(probe_paths["receipt"][1])})
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue
    need(len(matches)==1,"RECOVERED_E_ORIGINAL_PROFILE_MISSING_OR_AMBIGUOUS")
    seed=profile_context["fresh_lazy_full_pinned_simc_item_source"]
    seed_dir=pathlib.Path(seed["source_dir"])
    need(not seed_dir.is_symlink() and seed_dir.resolve(strict=True).is_relative_to(root),
         "RECOVERED_E_ORIGINAL_PINNED_ITEM_SOURCE_OUTSIDE_ROOT")
    return {"fresh_one_spec_simc_representative":representative,
            "fresh_one_spec_physical_G_probe":next(iter(matches.values())),
            "fresh_lazy_full_pinned_simc_item_source":seed}


def _recover_recovered_enchant_E(*,root,full,source_path,artifact_sha256,
                                 installed,profile_context,binary,proofs,prepared,
                                 registered_ids=()):
    """Use the normal scaled-E owner for only exact remaining numeric gaps."""
    target_ilevel=installed["target_ilevel"]
    plan=auto_admission.plan_optional_permanent_enchant_budget_repair(
        full,proofs,prepared["other_proofs_pending_by_item_id"],
        target_ilevel=target_ilevel)
    targets=[item for item in plan["items"]
             if item["next_action"]=="REUSE_EXACT_NATIVE_PAIR_OR_MEASURE_SELECTED_ITEM"
             and item["enchant_id"] not in registered_ids
             and prepared["other_proofs_pending_by_item_id"].get(
                 str(item["enchant_id"]))==["EVIDENCE_MISSING:chmv_budget"]
             and set(proofs.get(item["enchant_id"],{}))==
                 {"source_relation","simc_input","product_input"}]
    preflight={"game_build":full["game_build"],"simc_revision":full["simc_revision"],
        "source_artifact_sha256":artifact_sha256,
        "source_catalog_manifest_sha256":full["manifest_sha256"],
        "enchant_candidates":full["catalog"]["enchants"]["count"],
        "optional_policy_A_evidence_unadmitted":{
            "static_E_repair_plan_unadmitted":{**plan,"items":targets}}}
    collected={}
    if targets and binary is not None:
        try:
            import v193_simc_local_updater as updater
            collected=_saved_recovered_enchant_E_context(
                root=root,installed=installed,profile_context=profile_context)
            exe=pathlib.Path(binary).expanduser()
            need(not exe.is_symlink() and exe.is_file(),
                 "RECOVERED_E_SIMC_BINARY_UNAVAILABLE")
            # Same existing CLI check as other current-source preparation;
            # v632 verifies the actual JSON2 revision and changed item.
            updater.probe_cli(exe.resolve(),expected_build=full["game_build"])
            binary=exe.resolve()
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            return proofs,{"status":"RECOVERED_E_ORIGINAL_INPUT_PENDING",
                "new_native_calls":0,"native_E_registered":0,
                "native_E_pending":[{"enchant_id":item["enchant_id"],
                    "reason":str(exc).split(":",1)[0]} for item in targets]}
    return _fresh_source_owner_recover_permanent_enchant_scaled_E(
        preflight=preflight,compilation={"stage_root":str(root),
            "source_catalog_path":str(source_path)},
        collected=collected,original_receipts=proofs,binary=binary,
        target_ilevel=target_ilevel)


def _prepare_recovered_permanent_enchant_options(*,root,full,quality_transport=None,
                                                  installed=None,base=None,
                                                  profile_context=None,binary=None,
                                                  registered_ids=()):
    """Reconnect recovered compiler output to original physical/Policy A owners.

    No new G/J/F/O, installed manifest, session, or publication. All lookups
    are fixed original stage names and exact recovered build/source identities.
    Reuse v583's existing sealed projection, then v196/v220 preparation.
    """
    root=pathlib.Path(root)
    build=full["game_build"]
    rev=full["simc_revision"]
    calls=0
    E_recovery=None
    def pending(reason,physical=None):
        return {"status":"RECOVERED_ENCHANT_POLICY_A_PREPARATION_PENDING",
                "reason":reason,"physical_source":physical,
                "prepared_option_count":0,"network_calls":calls,
                **({"scaled_E_recovery":E_recovery,
                    "native_calls":E_recovery["new_native_calls"]}
                   if E_recovery is not None else {})}
    def locate(sid,keys):
        stamp=stage_engine._read_receipt(root/".stage_receipts"/(sid+".json"))
        need(stamp.get("status")=="COMPLETE" and stamp.get("stage_id")==sid,
             "RECOVERED_ENCHANT_ORIGINAL_STAGE_NOT_COMPLETE")
        outputs={key:stamp["output_paths"][key] for key in keys}
        paths,_=stage_engine._safe_paths(root,sid,outputs)
        need(all(path.is_file() and path.stat().st_size==stamp["outputs"][key]["size"]
                 and stamp["outputs"][key]["path"]==rel
                 for key,(rel,path) in paths.items()),
             "RECOVERED_ENCHANT_ORIGINAL_OUTPUT_MISSING_OR_SIZE_DRIFT")
        return {**stamp,"status":"REUSED_VERIFIED"}
    def compact(stamp,key):
        path=root/stamp["output_paths"][key]
        doc,sha=environment_manifest.read_json(path)
        need(sha==stamp["outputs"][key]["sha256"],
             "RECOVERED_ENCHANT_ORIGINAL_COMPACT_SHA_DRIFT")
        return doc
    try:
        wago=locate("fresh-wago-db2",("receipt","Item","ItemSparse","CraftingData"))
        snapshot=compact(wago,"receipt")
        need(snapshot.get("build")==build and snapshot.get("source")=="wago.tools/db2"
             and all(snapshot.get("tables",{}).get(key,{}).get("sha256")==
                     wago["outputs"][key]["sha256"] for key in
                     ("Item","ItemSparse","CraftingData")),
             "RECOVERED_ENCHANT_WAGO_BUILD_OR_SOURCE_DRIFT")
        # The v280/v281 compact documents share the original physical
        # ItemXItemEffect relation and Wago build. Do not mix generations.
        pair=None
        registration=full["source_provenance"]["v191"]["source_artifacts"]["v189"]["source_sha256"]
        for suffix in ("-other",""):
            item_id="fresh-consumable-item-use-spell-source"+suffix
            spell_id="fresh-consumable-simc-spell-effect-source"+suffix
            if not all((root/".stage_receipts"/(sid+".json")).is_file()
                       for sid in (item_id,spell_id)):
                continue
            item=locate(item_id,("item_effect","candidate"))
            spell=locate(spell_id,("spell_effect","candidate"))
            item_doc=compact(item,"candidate")
            spell_doc=compact(spell,"candidate")
            info=item_doc.get("item_use_spell_join",{})
            if (info.get("schema")!=item_spell_bridge.SCHEMA
                or info.get("game_build")!=build
                or item_doc.get("source",{}).get("wago_snapshot_build")!=build
                or item_doc["source"].get("simc_revision")!=rev
                or item_doc["source"].get("simc_registration_sha256")!=registration
                or spell_doc.get("source")!=item_doc.get("source")
                or spell_doc.get("item_use_spell_join")!=info
                or spell_doc.get("simc_relation_source",{}).get("schema")!=
                    consumable_simc_relation.SCHEMA
                or spell_doc["simc_relation_source"].get("game_build")!=build
                or info.get("item_effect_sha256")!=item["outputs"]["item_effect"]["sha256"]):
                continue
            pair=(item,spell,info)
            break
        need(pair is not None,"RECOVERED_ENCHANT_ORIGINAL_ITEM_SPELL_PAIR_PENDING")
        item,spell,info=pair
        gear=None
        for sid,key in (("season-gear-effect-raw","raw"),
                        ("fresh-ordinary-gear-source-candidates","effect")):
            if not (root/".stage_receipts"/(sid+".json")).is_file():continue
            owner=locate(sid,(key,))
            if owner["outputs"][key]["sha256"]!=info.get("relation_sha256"):continue
            gear={"source_stage":owner}
            if key=="raw":
                gear["item_effect_relation_source_receipt_sha256"]=owner["receipt_sha256"]
            break
        need(gear is not None,"RECOVERED_ENCHANT_ORIGINAL_RELATION_OWNER_PENDING")
        compiler=None
        expected=full["source_provenance"]["v191"]["simc_generated_sources"]["permanent_enchant"]["sha256"]
        for sid in ("fresh-pinned-v211-from-other-consumables",
                    "fresh-pinned-v211-from-four-subclass-consumables",
                    "fresh-pinned-v211-and-permanent-inputs"):
            path=root/".stage_receipts"/(sid+".json")
            if not path.is_file():continue
            if stage_engine._read_receipt(path).get("status")!="COMPLETE":continue
            owner=locate(sid,("permanent_enchant.inc","manifest"))
            if (owner["output_paths"]!=pinned_compiler_source.OUTPUTS or
                owner["outputs"]["permanent_enchant.inc"]["sha256"]!=expected):
                continue
            manifest=compact(owner,"manifest")
            need(manifest.get("game_build")==build and manifest.get("simc_revision")==rev,
                 "RECOVERED_ENCHANT_COMPILER_BUILD_OR_REVISION_DRIFT")
            compiler={"source_stage":owner,"simc_revision":rev,
                      "source_dir":str(root/pinned_compiler_source.OUTPUT_DIR),
                      "manifest_path":str(root/owner["output_paths"]["manifest"])}
            break
        need(compiler is not None,"RECOVERED_ENCHANT_ORIGINAL_COMPILER_OWNER_PENDING")
        physical=permanent_enchant_source.collect(
            stage_root=root,build=build,expansion_id=full["expansion_id"],
            wago_stage=wago,fresh_gear=gear,item_spells={"source_stage":item},
            simc_effects={"source_stage":spell},pinned_simc=compiler,
            transport=quality_transport,verify_recovered_inputs=True)
        calls=physical["network_calls_by_stage"]
        if physical["status"]!="PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY":
            return pending(physical.get("reason"),physical["status"])
        generation=fresh_stage.generation_paths(False)
        att={"stage_root":str(root)}
        for short,key in (("v191","candidate"),("v211","classification"),("v213","candidate")):
            att[short+"_stage"]=locate(generation[short][0],(key,))
        path=root/generation["v213"][1]
        ui=user_catalog.public_options(path)
        proofs=_v217_policy_A_source_relation_receipts(
            catalog=full,artifact_sha256=att["v213_stage"]["outputs"]["candidate"]["sha256"],
            catalog_path=path,stage_attestations=att,
            public_rows=ui["enchant_candidates"]["items"],
            physical_enchant_source=physical)
        prepared=user_catalog.prepare_verified_fresh_choices(full,ui,proofs)
        if installed is not None and binary is not None and profile_context is not None:
            updated,E_recovery=_recover_recovered_enchant_E(
                root=root,full=full,source_path=path,
                artifact_sha256=att["v213_stage"]["outputs"]["candidate"]["sha256"],
                installed=installed,profile_context=profile_context,binary=binary,
                proofs=proofs,prepared=prepared,registered_ids=registered_ids)
            if updated!=proofs:
                prepared=user_catalog.prepare_verified_fresh_choices(full,ui,updated)
        environment_manifest._validate_fresh_prepared_option_sources(prepared,full)
        if registered_ids:
            prepared=environment_manifest.recovered_enchant_addition_prepared(
                prepared,registered_ids)
        count=len(prepared["verified_option_inputs_unpublished"])
        registered=0
        if count and installed is not None:
            original,_=environment_manifest.read_json(root/generation["v191"][1])
            physical_doc,_=environment_manifest.read_json(physical["candidate_path"])
            display={}
            quality=_v607_sealed_highest_crafting_quality(
                catalog=full,original_v191=original,physical_v583=physical_doc,
                v191_sha=att["v191_stage"]["receipt_sha256"],
                v583_sha=physical["source_stage"]["receipt_sha256"],display_item_ids=display)
            for row in prepared["verified_option_inputs_unpublished"]:
                eid=row["enchant_id"]
                need(quality[eid]["quality_source_sha256"]==row["quality_source_sha256"],
                     "RECOVERED_ENCHANT_REGISTER_QUALITY_DRIFT")
            registration=environment_manifest.attach_recovered_enchant_registration(
                root,installed,base,full,prepared=prepared,source_stage=att["v213_stage"],
                physical_source=physical,scroll_item_ids={
                    row["enchant_id"]:display[row["enchant_id"]]
                    for row in prepared["verified_option_inputs_unpublished"]},
                **({"extension":True} if registered_ids else {}))
            registered=len(registration["rows"])
        return {"status":("RECOVERED_ENCHANT_POLICY_A_REGISTERED" if registered else
                          "RECOVERED_ENCHANT_POLICY_A_PREPARED_NOT_INSTALLED" if count
                          else "RECOVERED_ENCHANT_POLICY_A_PREPARATION_PENDING"),
                "new_options_registered":registered,
                "reason":None if count else "POLICY_A_ITEM_PROOFS_PENDING",
                "physical_source":physical["status"],
                "prepared_option_count":count,
                "prepared_options_sha256":prepared["prepared_options_sha256"],
                **({"scaled_E_recovery":E_recovery,
                    "native_calls":E_recovery["new_native_calls"]}
                   if E_recovery is not None else {}),
                "network_calls":calls}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,
            stage_engine.StageExecutionBlocked,environment_manifest.EnvironmentBlocked) as exc:
        reason=str(exc).split(":",1)[0]
        return pending(reason if re.fullmatch(r"[A-Z][A-Z0-9_]{1,119}",reason)
                       else "RECOVERED_ENCHANT_PHYSICAL_INPUT_UNAVAILABLE")


def refresh_existing_permanent_enchant_source(*,sessions_root,game_build,
        target_ilevel,installed_manifest_sha256,transport=None,
        quality_transport=None,profile_context=None,binary=None):
    """Retry only the original optional compiler bundle for a partial install.

    The installed v212 identity remains the budget owner. Full v213 is a
    separate source-only generation; recovering it is not Policy A admission.
    Resolve original v191 inputs by their sealed byte SHA, not newest file,
    guessed game IDs, or a new collection of the mandatory game tables.
    """
    calls=0
    def result(status,reason=None,full=None,preparation=None):
        return {"status":status,"reason":reason,
                **({"policy_A_preparation":preparation} if preparation is not None else {}),
                "candidate_count":full["catalog"]["enchants"]["count"] if full else None,
                "source_catalog_manifest_sha256":full["manifest_sha256"] if full else None,
                "network_calls":calls,
                "native_calls":(preparation or {}).get("native_calls",0),"budget_rebuilt":False,
                "new_options_registered":(preparation or {}).get("new_options_registered",0)}
    try:
        matched=find_verified_installed_season_environment(
            sessions_root,target_ilevel,expected_game_build=game_build,
            expected_installed_manifest_sha256=installed_manifest_sha256,
            exact_catalog_documents=True)
        if matched is None:return result("PERMANENT_ENCHANT_SOURCE_PENDING","ORIGINAL_INSTALL_UNAVAILABLE")
        installed,base=matched
        if "optional_permanent_enchants_status" not in base:
            return result("PERMANENT_ENCHANT_SOURCE_ALREADY_COMPLETE",full=base)
        root=pathlib.Path(sessions_root).resolve()/"_fresh_season_sources"/("wago_"+game_build)
        registration=environment_manifest.read_recovered_enchant_registration(
            root,installed,retry_incomplete=True)
        registered_ids=set()
        if registration is not None:
            extensions=environment_manifest.read_recovered_enchant_extensions(root,installed,registration)
            registered_ids={r["enchant_id"] for batch in [registration]+extensions
                            for r in batch["rows"]}
            pending=registration["registry"]["prepared"]["other_proofs_pending_by_item_id"]
            if (binary is None or profile_context is None or not any(
                    int(eid) not in registered_ids and reasons==["EVIDENCE_MISSING:chmv_budget"]
                    for eid,reasons in pending.items())):
                return result("PERMANENT_ENCHANT_RECOVERED_OPTIONS_REUSED",full=registration["catalog"],
                    preparation={"status":"RECOVERED_ENCHANT_POLICY_A_REGISTERED",
                        "prepared_option_count":len(registered_ids),
                        "prepared_options_sha256":registration["registry"]["prepared"]["prepared_options_sha256"],
                        "new_options_registered":0,"network_calls":0})
        receipts=root/".stage_receipts"
        need(receipts.is_dir() and not receipts.is_symlink(),
             "OPTIONAL_ENCHANT_ORIGINAL_STAGE_ROOT_REQUIRED")
        rev=base["simc_revision"]
        def sealed(stage_id,keys,*,receipt=None):
            doc=receipt if receipt is not None else stage_engine._read_receipt(receipts/(stage_id+".json"))
            need(doc.get("status")=="COMPLETE" and doc.get("stage_id")==stage_id,
                 "OPTIONAL_ENCHANT_ORIGINAL_STAGE_NOT_COMPLETE")
            outputs={k:doc["output_paths"][k] for k in keys}
            paths,_=stage_engine._safe_paths(root,stage_id,outputs)
            need(all(0<path.stat().st_size<=enchant_classifier.MAX_SOURCE
                     for _,path in paths.values()),"OPTIONAL_ENCHANT_ORIGINAL_SOURCE_SIZE")
            actual,_=stage_engine._snapshot(paths)
            need(all(doc["outputs"].get(k)==value for k,value in actual.items()),
                 "OPTIONAL_ENCHANT_ORIGINAL_OUTPUT_SHA_DRIFT")
            return {k:path for k,(_,path) in paths.items()}, {**doc,"status":"REUSED_VERIFIED"}
        old_id,old_rel=fresh_stage.generation_paths(True)["v191"]
        original_paths,old_stamp=sealed(old_id,("candidate",))
        need(original_paths["candidate"]==root/old_rel and
             old_stamp["receipt_sha256"]==installed["original_v217_stage_receipts"]["v191_stage"] and
             old_stamp["outputs"]["candidate"]["sha256"]==base["source_provenance"]["v191"]["sha256"],
             "OPTIONAL_ENCHANT_ORIGINAL_V191_IDENTITY_DRIFT")
        original,_=environment_manifest.read_json(original_paths["candidate"])
        expected=original["sha256_by_input"]
        need(expected==base["source_provenance"]["v191"]["sha256_by_input"] and
             original["game_build"]==game_build and original["simc_revision"]==rev and
             expected["budget"] is None,
             "OPTIONAL_ENCHANT_ORIGINAL_COMPILER_INPUT_DRIFT")
        # The exact recovered full generation may already be available
        # after a previous retry. Verify only compact source artifacts;
        # no repeated Git fetch, raw DB2 hashing or classifier execution.
        def recovered():
            generation=fresh_stage.generation_paths(False)
            path=root/generation["v213"][1]
            if not path.exists():return None
            stamps={}
            for name,key in (("v191","candidate"),("v211","classification"),("v213","candidate")):
                sid,rel=generation[name]
                files,stamp=sealed(sid,(key,))
                need(files[key]==root/rel and stamp["stage_version"]=="1",
                     "OPTIONAL_ENCHANT_RECOVERED_STAGE_PATH_DRIFT")
                stamps[name]=stamp["outputs"][key]["sha256"]
            full,raw_sha=environment_manifest.read_json(path)
            source_to_catalog.verify_catalog(full)
            need(raw_sha==stamps["v213"] and
                 full["source_provenance"]["v191"]["sha256"]==stamps["v191"] and
                 full["source_provenance"]["v211"]["sha256"]==stamps["v211"] and
                 full["game_build"]==game_build and full["simc_revision"]==rev and
                 "optional_permanent_enchants_status" not in full and
                 full["source_provenance"]["v191"]["sha256_by_input"]==expected and
                 all(full["source_provenance"]["v191"]["simc_generated_sources"][k]==v
                     for k,v in base["source_provenance"]["v191"]["simc_generated_sources"].items()) and
                 all(full["catalog"][k]==base["catalog"][k]
                     for k in ("gear","tier","consumables","embellishments","temporary_enchants","gem_properties")),
                 "OPTIONAL_ENCHANT_RECOVERED_CORE_SCOPE_DRIFT")
            return full
        def prepare(full):
            nonlocal calls
            # Injected SimC transport must never silently enable live Wago.
            def no_live_quality(*args,**kwargs):
                raise OSError("RECOVERED_ENCHANT_INJECTED_QUALITY_TRANSPORT_REQUIRED")
            preparation=_prepare_recovered_permanent_enchant_options(
                root=root,full=full,installed=installed,base=base,
                **({"profile_context":profile_context,"binary":binary}
                   if profile_context is not None and binary is not None else {}),
                **({"registered_ids":registered_ids} if registered_ids else {}),
                quality_transport=(
                    no_live_quality if transport is not None and quality_transport is None
                    else quality_transport))
            calls+=preparation["network_calls"]
            return result(("PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED"
                           if preparation.get("new_options_registered",0) else
                           "PERMANENT_ENCHANT_SOURCE_RECOVERED_POLICY_A_PENDING"),
                          full=full,preparation=preparation)
        full=registration["catalog"] if registration is not None else recovered()
        if full is not None:
            return prepare(full)
        # Read only receipt metadata until a matching original input SHA
        # is found. Verify only those exact small source outputs.
        paths={}
        for file in sorted(receipts.glob("*.json")):
            if file.is_symlink():continue
            try:doc=stage_engine._read_receipt(file)
            except (OSError,ValueError,TypeError):continue
            if doc.get("status")!="COMPLETE" or doc.get("stage_id")!=file.stem:continue
            for field in ("gear","tier","v190"):
                if field in paths:continue
                meta=doc.get("outputs",{}).get("candidate",{})
                if meta.get("sha256")!=expected[field]:continue
                actual,_=sealed(file.stem,("candidate",),receipt=doc)
                paths[field]=actual["candidate"]
            if len(paths)==3:break
        need(set(paths)=={"gear","tier","v190"},
             "OPTIONAL_ENCHANT_ORIGINAL_COMPILER_INPUT_PENDING")
        seed_paths,seed_stage=sealed("fresh-v229-pinned-simc-generated",
            (simc_source.RECEIPT,"temporary_enchant.inc","gem_data.inc"))
        seed_doc,_=environment_manifest.read_json(seed_paths[simc_source.RECEIPT])
        need(seed_doc.get("simc_revision")==rev and seed_doc.get("simc_generated_build")==game_build,
             "OPTIONAL_ENCHANT_ORIGINAL_SEED_SCOPE_DRIFT")
        pinned={"source_dir":str(seed_paths[simc_source.RECEIPT].parent),
                "simc_receipt_sha256":seed_doc["receipt_sha256"],"source_stage":seed_stage}
        consumables=None
        # Use the exact v189 owner of the interrupted v275 stage. Never
        # relabel a different RUNNING fingerprint or mutate its receipt.
        for sid,compiler_id in (
            ("fresh-v189-v190-consumable-physical-other","fresh-pinned-v211-from-other-consumables"),
            ("fresh-v189-v190-consumable-physical-four-class","fresh-pinned-v211-from-four-subclass-consumables"),
            ("fresh-v189-v190-consumable-source","fresh-pinned-v211-and-permanent-inputs")):
            if not (receipts/(compiler_id+".json")).is_file():continue
            if not (receipts/(sid+".json")).is_file():continue
            doc=stage_engine._read_receipt(receipts/(sid+".json"))
            if doc.get("outputs",{}).get("v189",{}).get("sha256")!=expected["v189"]:continue
            original_files,stamp=sealed(sid,("v189","simc_source","candidate"),receipt=doc)
            paths["v189"]=original_files["v189"]
            consumables={"candidate_path":str(original_files["candidate"]),"source_stage":stamp}
            break
        need(consumables is not None,"OPTIONAL_ENCHANT_ORIGINAL_HANDLER_STAGE_PENDING")
        def fetch(req,timeout):
            nonlocal calls
            calls+=1
            return (simc_source.urlopen if transport is None else transport)(req,timeout=timeout)
        recovered_source=pinned_compiler_source.collect(stage_root=root,build=game_build,
            pinned_simc=pinned,consumables=consumables,transport=fetch)
        if recovered_source.get("status")!="PINNED_V211_AND_GENERATED_SOURCES_SEALED":
            return result("PERMANENT_ENCHANT_SOURCE_PENDING",recovered_source.get("reason"))
        fresh_stage.compile_fresh_candidate(stage_root=root,
            simc_source_dir=recovered_source["source_dir"],
            simc_manifest_path=recovered_source["manifest_path"],
            expected_game_build=game_build,expected_simc_revision=rev,
            fresh_v191_inputs={**paths,"event":original["update_event"],
                "simc_generated_folder":recovered_source["source_dir"]})
        full=recovered()
        need(full is not None,"OPTIONAL_ENCHANT_RECOVERED_CATALOG_PENDING")
        return prepare(full)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,
            stage_engine.StageExecutionBlocked,environment_manifest.EnvironmentBlocked) as exc:
        reason=str(exc).split(":",1)[0]
        return result("PERMANENT_ENCHANT_SOURCE_PENDING",reason if
            re.fullmatch(r"[A-Z][A-Z0-9_]{1,119}",reason) else "OPTIONAL_ENCHANT_SOURCE_UNAVAILABLE")


def refresh_existing_embellishments(*,stage_root,installed_manifest_sha256,transport=None,
                                    include_options=False):
    """An optional extension of an already verified installed source scope.
    Reuse compact attachment first; then sealed v848; only then consume the
    necessary original v161/v281/v229 outputs and missing small source tables.
    No G/J/F/O, profile, SimC process, new v212 manifest or session writes.
    """
    root=pathlib.Path(stage_root)
    calls=0
    def result(status,registry=None,reason=None):
        return {"status":status,"reason":reason,
            "option_count":len(registry["options"]) if registry is not None else None,
            **({"options":registry["options"]} if include_options and registry is not None else {}),
            "network_calls":calls,"native_calls":0,"budget_rebuilt":False}
    try:
        need(type(installed_manifest_sha256) is str and
             re.fullmatch(r"[a-f0-9]{64}",installed_manifest_sha256),
             "EMBELLISHMENT_EXISTING_INSTALL_SHA_REQUIRED")
        installed_path=root/"fresh_source"/(
            "v212_installed_"+installed_manifest_sha256[:20]+".json")
        if not installed_path.is_file():return result("EMBELLISHMENT_SOURCE_PENDING")
        installed,_=environment_manifest.read_json(installed_path)
        environment_manifest.verify_fresh_installed_environment(installed)
        need(installed["manifest_sha256"]==installed_manifest_sha256 and
             root.name=="wago_"+installed["game_build"],
             "EMBELLISHMENT_EXISTING_INSTALL_SCOPE_DRIFT")
        if "installed_embellishments" in installed:
            return result("EMBELLISHMENT_INSTALLED_OPTIONS_REUSED",
                          installed["installed_embellishments"])
        old=embellishment_source.read_installed_attachment(root,installed)
        if old is not None:return result("EMBELLISHMENT_ATTACHMENT_REUSED",old)
        exact=_read_exact_installed_source_catalog(root,installed)
        need(exact is not None,"EMBELLISHMENT_EXISTING_CATALOG_DRIFT")
        catalog,raw_sha=exact
        build=installed["game_build"];rev=installed["simc_revision"]
        need(raw_sha==installed["source_catalog_artifact_sha256"] and
             catalog["manifest_sha256"]==installed["source_catalog_manifest_sha256"] and
             catalog["game_build"]==build and catalog["simc_revision"]==rev,
             "EMBELLISHMENT_EXISTING_CATALOG_DRIFT")
        source=embellishment_source.read_sealed_projection(root,catalog)
        if source is None:
            def verified_subset(sid,expected,version):
                files,path=stage_engine._safe_paths(root,sid,expected)
                receipt=stage_engine._read_receipt(path)
                need(receipt.get("status")=="COMPLETE" and receipt.get("stage_id")==sid
                     and receipt.get("stage_version")==version and
                     all(receipt.get("output_paths",{}).get(k)==v for k,v in expected.items()),
                     "EMBELLISHMENT_ORIGINAL_STAGE_SCOPE_DRIFT")
                actual,_=stage_engine._snapshot(files)
                need(all(receipt["outputs"].get(k)==v for k,v in actual.items()),
                     "EMBELLISHMENT_ORIGINAL_STAGE_OUTPUT_DRIFT")
                return {**receipt,"status":"REUSED_VERIFIED"},actual
            wago,records=verified_subset("fresh-wago-db2",{
                "receipt":"wago/receipt.json","Item":"wago/Item.csv",
                "ItemSparse":"wago/ItemSparse.csv","CraftingData":"wago/CraftingData.csv"},
                "v161-normal-collector-1")
            raw=json.loads((root/"wago/receipt.json").read_text("utf8"))
            need(raw.get("schema")=="v161_wago_zero_seed_csv_snapshot_v1" and
                 raw.get("build")==build and raw.get("locale")=="enUS" and
                 all(raw.get("tables",{}).get(k,{}).get("sha256")==records[k]["sha256"]
                     and raw["tables"][k].get("bytes")==records[k]["size"]
                     for k in ("Item","ItemSparse","CraftingData")),
                 "EMBELLISHMENT_ORIGINAL_WAGO_SCOPE_DRIFT")
            # Prefer the corrected existing v281 source. Both versions own
            # the same-build raw SpellEffect; never fetch it again here.
            spell=None
            for sid,version,paths in (
                ("fresh-consumable-simc-spell-effect-source-other",
                 "v281-real-other-consumables-v2",
                 {"spell_effect":"source/v284_SpellEffect.csv",
                  "candidate":"source/v284_simc_consumable_relations.json"}),
                ("fresh-consumable-simc-spell-effect-source",
                 "v281-same-build-db2-simc-source-join-v1",
                 consumable_simc_relation.OUT)):
                if not (root/".stage_receipts"/(sid+".json")).exists():continue
                spell,_=verified_subset(sid,paths,version)
                break
            need(spell is not None,"EMBELLISHMENT_ORIGINAL_SPELL_SOURCE_PENDING")
            simc,_=verified_subset("fresh-v229-pinned-simc-generated",
                {simc_source.RECEIPT:"source/v229_pinned_generated/"+simc_source.RECEIPT},
                "source-three-small-files-no-native-v1")
            simc_doc=json.loads((root/simc["output_paths"][simc_source.RECEIPT]).read_text("utf8"))
            need(simc_doc.get("simc_revision")==rev,
                 "EMBELLISHMENT_ORIGINAL_SIMC_REVISION_DRIFT")
            observed=_fresh_embellishment_source(stage_root=root,build=build,
                expansion_id=catalog["expansion_id"],wago_stage=wago,
                spell_stage=spell,simc_stage=simc,transport=transport)
            calls=observed["network_calls_by_stage"]
            if observed["status"]!="RECIPE_OUTPUT_SOURCE_PROJECTED":
                return result("EMBELLISHMENT_SOURCE_PENDING",reason=observed.get("reason"))
            source=embellishment_source.read_sealed_projection(root,catalog)
        need(source is not None,"EMBELLISHMENT_SEALED_PROJECTION_PENDING")
        doc,stamp,sha=source
        registry=embellishment_source.attach_installed_options(root,installed,catalog,doc,
            source_receipt_sha256=stamp,source_candidate_sha256=sha)
        return result("EMBELLISHMENT_ATTACHMENT_READY",registry)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,
            stage_engine.StageExecutionBlocked,environment_manifest.EnvironmentBlocked) as exc:
        reason=str(exc).split(":",1)[0]
        return result("EMBELLISHMENT_SOURCE_PENDING",reason=reason if
            re.fullmatch(r"[A-Z][A-Z0-9_]{1,119}",reason) else "EMBELLISHMENT_SOURCE_UNAVAILABLE")


def _read_verified_compact_gear_json(stage, name, entry):
    """Parse exactly the bounded bytes authenticated by the existing receipt.

    Keep the v217 streaming owner unchanged for large DB2 artifacts.
    """
    relative,path=entry
    stage_engine.need(path.is_file() and not path.is_symlink(),
                      "STAGE_OUTPUT_MISSING_OR_INVALID:"+name)
    stage_engine.need(path.stat().st_size<=12_000_000,
                      "SELECTABLE_COMPACT_SOURCE_TOO_LARGE:"+name)
    with path.open("rb") as stream:
        raw=stream.read(12_000_001)
    stage_engine.need(len(raw)<=12_000_000,
                      "SELECTABLE_COMPACT_SOURCE_TOO_LARGE:"+name)
    stage_engine.need(stage["outputs"].get(name)=={
        "path":relative,"size":len(raw),"sha256":digest(raw)},
        "STAGE_OUTPUT_HASH_MISMATCH:"+name)
    return json.loads(raw.decode("utf8"))


def _recheck_pinned_a7_original(*,root,build,stage,source,candidate,delve,parent_sha):
    """Recheck compact source semantics for a historical pinned generation.

    Legacy A7 receipts store a one-way input fingerprint, not the original
    compiler hash. Do not pretend to reconstruct it. Require an intact old
    sealed report AND exact equality with a new independent A7 assessment
    of the same authenticated original bytes. This is read-only replay, not
    permission to publish a new/default catalogue.
    """
    source_sha=stage["outputs"]["expanded_source"]["sha256"]
    candidate_sha=stage["outputs"]["candidate"]["sha256"]
    expected=a7_source_contract.assess(
        source=source,catalog=candidate,expected_game_build=build,
        source_report_sha256=source_sha,candidate_sha256=candidate_sha,
        delve=delve.get("report"))
    need(expected.get("parent_v163_sha256")==parent_sha,
         "PINNED_A7_ORIGINAL_PARENT_DRIFT")
    receipts=sorted((root/".stage_receipts").glob("season-gear-provenance-*.json"))
    need(len(receipts)<=64,"PINNED_A7_ORIGINAL_RECEIPTS_LIMIT")
    for path in receipts:
        try:
            sid=path.stem
            if not re.fullmatch(r"season-gear-provenance-[0-9a-f]{24}",sid):continue
            rel="source/"+sid+".json"
            files,stamp_path=stage_engine._safe_paths(root,sid,{"a7_provenance":rel})
            stamp=stage_engine._read_receipt(stamp_path)
            if (stamp.get("status")!="COMPLETE" or stamp.get("stage_id")!=sid or
                    stamp.get("stage_version")!="v405-source-choice-proof-v1" or
                    stamp.get("output_paths")!={"a7_provenance":rel} or
                    not re.fullmatch(r"[0-9a-f]{64}",str(stamp.get("input_fingerprint","")))):
                continue
            report=_read_verified_compact_gear_json(stamp,"a7_provenance",files["a7_provenance"])
            if report==expected:
                # The old opaque input fingerprint is not re-derived.
                # Both compact input hashes and every semantic report field
                # have instead been independently checked by current A7.
                return {"receipt_sha256":stamp["receipt_sha256"],
                        "historical_input_fingerprint_rederived":False}
        except (stage_engine.StageExecutionBlocked,OSError,ValueError,TypeError,KeyError):
            continue
    return None


def read_sealed_selectable_gear_generation(*,stage_root,build,generation_sha256=None,
                                           _allow_crafted_sets=True):
    """Read an existing derived source plus its A7 proof; no HTTP or writes.

    Never choose among conflicting generations; a verified recovery of a
    previously pending optional source can supersede its unchanged rows.
    Fresh choices require the current compiler identity. Historical exact
    pins can recheck original compact A7 evidence without rewriting receipts.
    Original numeric installation is authenticated separately by the caller.
    Return None for optional gaps.
    """
    if generation_sha256 is not None and (type(generation_sha256) is not str or
            not re.fullmatch(r"[0-9a-f]{64}",generation_sha256)):return None
    root=pathlib.Path(stage_root)
    receipts=root/".stage_receipts"
    if not receipts.is_dir() or receipts.is_symlink():return None
    try:
        parent_rel="source/v163_unapproved_candidates_token_provenance.json"
        files,p=stage_engine._safe_paths(root,"fresh-v163-token-provenance",
                                         {"candidate":parent_rel})
        parent=stage_engine._read_receipt(p)
        need(parent.get("stage_id")=="fresh-v163-token-provenance" and
             parent.get("status")=="COMPLETE" and
             parent.get("output_paths")=={"candidate":parent_rel},
             "SELECTABLE_REUSE_PARENT_STAGE_INVALID")
        stage_engine._verify_outputs(parent,files)
        parent_sha=parent["outputs"]["candidate"]["sha256"]
        parent_doc=json.loads((root/parent_rel).read_text("utf8"))
        need(parent_doc.get("schema")==season_join.SCHEMA and
             parent_doc.get("build")==build,"SELECTABLE_REUSE_PARENT_BUILD_DRIFT")
        # A7 and effect overlay share parsed imports of exact bytes. Inside
        # one v098 profile preview the following v218 identity can use those
        # same imports; standalone readers retain a fresh local memo.
        # All original source reads, hashes, and generation checks still run.
        from ssfindout_code_fingerprint import (module_dependency_fingerprint,
                                               reader_parsed_imports)
        parsed_imports=reader_parsed_imports()
        def fingerprint(entries):
            return module_dependency_fingerprint(entries,parsed_imports=parsed_imports)
        a7_code=fingerprint([
            pathlib.Path(a7_source_contract.__file__),
            pathlib.Path(source_gear_pool.__file__),
            pathlib.Path(product_gear_db.__file__),
            pathlib.Path(stage_engine.__file__)])["sha256"]
        # Same executable code closure may be needed for an exact effect
        # pin, its default parent and multiple candidate generations.
        # Keep it local to this ONE reader call; a new request or worker
        # recomputes it and still authenticates every consumed source.
        effect_code=None
        def effect_code_for_this_read():
            nonlocal effect_code
            if effect_code is None:
                effect_code=_effect_review_code_sha(_fingerprint=fingerprint)
            return effect_code
        found={}
        candidates=sorted(receipts.glob("season-gear-catalog-*.json"))
        if len(candidates)>64:return None
        for path in candidates:
            try:
                stage=stage_engine._read_receipt(path)
                sid=path.stem
                if (stage.get("stage_id")!=sid or stage.get("status")!="COMPLETE"
                        or stage.get("stage_version")!="derived-gear-catalog-v1"):continue
                rel="source/"+sid+"/"
                expected={"candidate":rel+"v167_candidates.json",
                          "expanded_source":rel+"v163_selectable_extension.json",
                          "delve":rel+"v162_delve.json"}
                out=stage.get("output_paths",{})
                if any(out.get(k)!=v for k,v in expected.items()):continue
                files,_=stage_engine._safe_paths(root,sid,expected)
                # Check A7 first, then authenticate and parse each consumed
                # compact output from the same bounded byte buffer.
                source_sha=stage["outputs"]["expanded_source"]["sha256"]
                candidate_sha=stage["outputs"]["candidate"]["sha256"]
                audit_inputs={"game_build":build,"v163_sha256":source_sha,
                    "v167_sha256":candidate_sha,"v254_receipt_sha256":stage["receipt_sha256"],
                    "code_sha256":a7_code}
                audit_id=_derived_source_generation("season-gear-provenance",audit_inputs)
                audit_rel="source/"+audit_id+".json"
                historical_a7=False
                delve=None
                try:
                    audit=stage_engine.verify_stage(root=root,stage_id=audit_id,
                        stage_version="v405-source-choice-proof-v1",inputs=audit_inputs,
                        outputs={"a7_provenance":audit_rel})
                    proof=json.loads((root/audit_rel).read_text("utf8"))
                    if (proof.get("schema")!=a7_source_contract.SCHEMA or
                        proof.get("status")!="A7_PUBLIC_CANDIDATE_ORIGINS_AUTO_RECONCILED_SOURCE_ONLY" or
                        proof.get("game_build")!=build or
                        proof.get("parent_v163_sha256")!=parent_sha or
                        proof.get("original_v163_sha256")!=source_sha or
                        proof.get("v167_candidate_sha256")!=candidate_sha):continue
                except stage_engine.StageExecutionBlocked:
                    if generation_sha256 is None:continue
                    audit=None
                source=_read_verified_compact_gear_json(stage,"expanded_source",files["expanded_source"])
                if source.get("parent_v163_sha256")!=parent_sha or source.get("build")!=build:continue
                candidate=_read_verified_compact_gear_json(stage,"candidate",files["candidate"])
                if candidate.get("season_build")!=build:continue
                product_gear_db.validate(candidate)
                if audit is None:
                    delve=_read_verified_compact_gear_json(stage,"delve",files["delve"])
                    audit=_recheck_pinned_a7_original(root=root,build=build,stage=stage,
                        source=source,candidate=candidate,delve=delve,parent_sha=parent_sha)
                    if audit is None:continue
                    historical_a7=True
                original_candidate=candidate
                generation=stage["receipt_sha256"]
                # Explicit old pinned sessions retain their original generation.
                if generation_sha256!=generation:
                    overlay=_read_sealed_effect_option_overlay(root,build,stage,candidate,
                        generation_sha256=generation_sha256,
                        _effect_code_provider=effect_code_for_this_read)
                    if overlay is not None:
                        candidate,generation=overlay
                if generation_sha256!=generation:
                    # A newly pinned crafted overlay composes with the
                    # existing default effect view; old direct/effect pins
                    # already matched above and stay byte-identical.
                    if generation_sha256 is not None and overlay is None:
                        effect=_read_sealed_effect_option_overlay(root,build,stage,candidate,
                            _effect_code_provider=effect_code_for_this_read)
                        if effect is not None:candidate,generation=effect
                    crafted=_read_sealed_inherent_craft_overlay(root,build,stage,candidate,
                        generation,generation_sha256=generation_sha256,
                        original_candidate=original_candidate,
                        _effect_code_provider=effect_code_for_this_read)
                    if crafted is not None:candidate,generation=crafted
                if generation_sha256!=generation:
                    # A variable pin composes with the exact fixed parent.
                    # Explicit older pins matched above and never take this path.
                    if generation_sha256 is not None and crafted is None:
                        fixed=_read_sealed_inherent_craft_overlay(
                            root,build,stage,candidate,generation,
                            _effect_code_provider=effect_code_for_this_read)
                        if fixed is not None:candidate,generation=fixed
                    variable=_read_sealed_variable_craft_overlay(
                        root,build,stage,candidate,generation,
                        generation_sha256=generation_sha256)
                    if variable is not None:candidate,generation=variable
                if _allow_crafted_sets and generation_sha256!=generation:
                    if generation_sha256 is not None and variable is None:
                        default_variable=_read_sealed_variable_craft_overlay(
                            root,build,stage,candidate,generation)
                        if default_variable is not None:candidate,generation=default_variable
                    sets=_read_sealed_crafted_set_overlay(root,build,stage,candidate,generation,
                        generation_sha256=generation_sha256)
                    if sets is not None:candidate,generation=sets
                if generation_sha256 is not None and generation_sha256!=generation:continue
                if delve is None:
                    delve=_read_verified_compact_gear_json(stage,"delve",files["delve"])
                report=delve.get("report") or {}
                record={"candidate":candidate,
                    **({"a7_historical_compact_semantics_rechecked":True,
                        "a7_historical_input_fingerprint_rederived":False}
                       if historical_a7 else {}),
                    "source_generation_sha256":generation,
                    "a7_source_receipt_sha256":audit["receipt_sha256"],
                    "supplementary_delve_status":delve.get("status"),
                    "supplementary_delve_unresolved_count":report.get("unresolved_count"),
                    "selectable_source_extension":source.get("selectable_source_extension"),
                    "network_calls":0,"native_calls":0}
                if generation_sha256 is not None:return record
                candidate_sha=digest(canonical(candidate).encode("utf8"))
                prior=found.get(candidate_sha)
                if (prior is None or
                    (prior.get("supplementary_delve_status")=="SUPPLEMENTARY_SOURCE_PENDING"
                     and record.get("supplementary_delve_status") in (
                        "SUPPLEMENTARY_SOURCE_OBSERVED","SUPPLEMENTARY_SOURCE_PARTIAL"))):
                    found[candidate_sha]=record
            except (stage_engine.StageExecutionBlocked,OSError,ValueError,TypeError,KeyError):
                continue
        return _resolve_selectable_generation(found)
    except (stage_engine.StageExecutionBlocked,OSError,ValueError,TypeError,KeyError):
        return None


def refresh_existing_season_gear_source(*,stage_root,build,transport=None):
    """Recompile selectable loot from the original authenticated local source.

    This is NOT Environment Build. Only the two consumed Wago tables and
    original v163 membership are read. No budget, representative, profile,
    SimC revision or installed-catalog output is created or rewritten.
    """
    need(type(build) is str and re.fullmatch(r"\d+(?:\.\d+){3}",build),
         "SEASON_GEAR_REFRESH_BUILD_INVALID")
    root=pathlib.Path(stage_root)
    def verified_subset(stage_id,expected):
        files,receipt_path=stage_engine._safe_paths(root,stage_id,expected)
        receipt=stage_engine._read_receipt(receipt_path)
        need(receipt.get("stage_id")==stage_id and
             receipt.get("status")=="COMPLETE" and
             all(receipt.get("output_paths",{}).get(k)==v
                 for k,v in expected.items()),
             "SEASON_GEAR_REFRESH_ORIGINAL_STAGE_REQUIRED")
        actual,_=stage_engine._snapshot(files)
        need(all(receipt.get("outputs",{}).get(k)==v for k,v in actual.items()),
             "SEASON_GEAR_REFRESH_ORIGINAL_SOURCE_DRIFT")
        return receipt,actual
    wago,records=verified_subset("fresh-wago-db2",{
        "receipt":"wago/receipt.json","Item":"wago/Item.csv",
        "ItemSparse":"wago/ItemSparse.csv"})
    raw=json.loads((root/"wago/receipt.json").read_text("utf8"))
    need(raw.get("schema")=="v161_wago_zero_seed_csv_snapshot_v1" and
         raw.get("build")==build and raw.get("locale")=="enUS" and
         all(raw.get("tables",{}).get(k,{}).get("sha256")==records[k]["sha256"]
             and raw["tables"][k].get("bytes")==records[k]["size"]
             for k in ("Item","ItemSparse")),
         "SEASON_GEAR_REFRESH_WAGO_SCOPE_DRIFT")
    rel="source/v163_unapproved_candidates_token_provenance.json"
    linked_receipt,_=verified_subset("fresh-v163-token-provenance",{"candidate":rel})
    result=_fresh_ordinary_gear_source_stage(
        stage_root=root,wago_folder=root/"wago",build=build,
        linked={"candidate_path":str(root/rel),
                "stage":{"receipt_sha256":linked_receipt["receipt_sha256"]}},
        transport=transport,include_delve=True)
    provenance=result.get("a7_auto_source_choice_provenance",{})
    if not result.get("candidate_path") or not provenance.get("candidate_provenance_verified"):
        # Retain the actual existing source/contract failure, not a
        # generic PENDING that obscures the first blocker.
        reason=result.get("reason") or provenance.get("reason") or "UNCLASSIFIED"
        if not isinstance(reason,str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",reason):
            reason="UNCLASSIFIED"
        raise EnvironmentBuildBlocked("SEASON_GEAR_REFRESH_SOURCE_PENDING:"+reason)
    candidate=json.loads(pathlib.Path(result["candidate_path"]).read_text("utf8"))
    need(candidate.get("season_build")==build,
         "SEASON_GEAR_REFRESH_CANDIDATE_BUILD_DRIFT")
    product_gear_db.validate(candidate)
    bonus_review=_review_selectable_bonus_effects(
        stage_root=root,build=build,gear=result,transport=transport)
    generation=result["source_stage"]["receipt_sha256"]
    overlay=_read_sealed_effect_option_overlay(root,build,result["source_stage"],candidate)
    if overlay is not None:candidate,generation=overlay
    crafted=_read_sealed_inherent_craft_overlay(root,build,result["source_stage"],
        candidate,generation)
    if crafted is not None:candidate,generation=crafted
    variable=_read_sealed_variable_craft_overlay(root,build,result["source_stage"],
        candidate,generation)
    if variable is not None:candidate,generation=variable
    sets=_read_sealed_crafted_set_overlay(root,build,result["source_stage"],candidate,generation)
    if sets is not None:candidate,generation=sets
    return {"candidate":candidate,"bonus_effect_review":bonus_review,"source_generation_sha256":
                generation,
            "selectable_source_extension":result.get("selectable_source_extension"),
            "mplus_trinket_coverage":result.get("mplus_trinket_coverage"),
            "supplementary_delve_status":result.get("supplementary_delve_status"),
            "supplementary_delve_unresolved_count":
                result.get("supplementary_delve_unresolved_count"),
            "network_calls":result["network_calls_by_stage"]+
                bonus_review["network_calls_by_stage"],"native_calls":0}


def _tier_scope_generation_root(root,build,expansion_id,wago_receipt_sha256):
    """Separate a later authenticated scope from a legacy unscoped derivation.

    Same-build raw DB2 ownership stays at the original root. v245/v217 still
    verify the exact scoped inputs and outputs; no old receipt is relabeled.
    """
    if type(expansion_id) is not int or expansion_id<=0:return None
    root=pathlib.Path(root)
    sid=_derived_source_generation("season-tier-scope",{
        "game_build":build,"expansion_id":expansion_id,
        "wago_receipt_sha256":wago_receipt_sha256})
    target=root/"source"/sid
    need(not (root/"source").is_symlink() and not target.is_symlink(),
         "V216_TIER_SCOPE_GENERATION_PATH_UNSAFE")
    return target


def _db2_first_tier_stage(*,stage_root,wago_folder,build,linked,
                         wago_receipt_sha256,transport=None):
    """Same Build: ItemSet + ItemSetSpell + ChrSpecialization, NO title seed.

    The exact class/2pc/4pc/5-slot structure is a CANDIDATE. Season 1 and
    2 both qualify, so this stage NEVER selects a current-season roster.
    v168 remains the original physical 13x5 verifier after season proof.
    """
    # Tier structure is discoverable directly from the pinned DB2 snapshot,
    # independent of WCL/Blizzard auth and independent of season selection.
    # Missing live scope means ALL observed expansions are candidate-only.
    scope=linked.get("source_scope") or {}
    # Keep the original v245 output/receipt identity. Its transport is only
    # invoked on a cache miss or incomplete stage. Seal each acquired raw
    # table independently so failure of the next one does not lose it.
    import csv
    import io
    attempted=[0]
    root=pathlib.Path(stage_root)
    urls={"https://wago.tools/db2/"+table+"/csv?"+urlencode(
        {"build":build,"locale":"enUS"}):table for table in tier_db.TABLES}
    columns={"ItemSet":{"ID","Name_lang",*[f"ItemID_{i}" for i in range(17)]},
             "ItemSetSpell":{"ItemSetID","ChrSpecID","SpellID","Threshold"},
             "ChrSpecialization":{"ID","ClassID"}}
    class SealedRawReader(io.BytesIO):
        status=200
    def shared_reader(req,timeout):
        table=urls.get(req.full_url)
        need(table is not None,"TIER_DB2_RAW_REQUEST_SCOPE_INVALID")
        def tracked_transport(request,timeout):
            attempted[0]+=1
            return (tier_db.urlopen if transport is None else transport)(
                request,timeout=timeout)
        def valid_raw(raw):
            # Only raw-source schema, not tier admission. The original v245
            # parser still checks the complete table, joins and roster.
            if not 0<len(raw)<=tier_db.MAX_SOURCE_BYTES[table]:return False
            try:
                header=raw.split(b"\n",1)[0].decode("utf-8-sig")
                return columns[table]<=set(next(csv.reader([header]),[]))
            except (UnicodeError,csv.Error):return False
        _,raw,_=_sealed_season_raw_source(
            root=root,source_id="season-tier-raw-"+table,build=build,
            url=req.full_url,relative="source/raw_"+table+".csv",
            obtain=lambda:tier_db.fetch_table(table,build,transport=tracked_transport),
            validate_bytes=valid_raw)
        return SealedRawReader(raw)
    expansion_id=scope.get("expansion_id")
    def collect(candidate_root):
        return tier_db.build_stage(
            stage_root=candidate_root,wago_folder=wago_folder,build=build,
            expansion_id=expansion_id,wago_receipt_sha256=wago_receipt_sha256,
            transport=shared_reader)
    try:
        scoped_root=_tier_scope_generation_root(root,build,expansion_id,
                                                 wago_receipt_sha256)
        if scoped_root is not None and scoped_root.exists():
            # v245 verifies the scoped generation itself on every reuse.
            result=collect(scoped_root)
        else:
            try:
                result=collect(root)
            except tier_db.TierDBBlocked as exc:
                if (scoped_root is None or
                    not isinstance(exc.__cause__,stage_engine.StageExecutionBlocked) or
                    str(exc.__cause__)!="STAGE_INPUT_FINGERPRINT_MISMATCH"):
                    raise
                # Only recover the proven None -> authenticated expansion
                # transition with the SAME Wago receipt and producer code.
                # Other input drift or damaged receipts remain fail-closed.
                sid="fresh-db2-class-tier-candidates-ilvl"
                version="v245-physical-base-ilvl-roster-1"
                outputs={t:"source/db2_tier_ilvl_"+t+".csv" for t in tier_db.TABLES}
                outputs["candidates"]="source/v245_db2_tier_candidates_ilvl.json"
                paths,receipt_path=stage_engine._safe_paths(root,sid,outputs)
                original=stage_engine._read_receipt(receipt_path)
                code=stage_engine.module_dependency_fingerprint([
                    pathlib.Path(tier_db.__file__),pathlib.Path(stage_engine.__file__)])
                legacy_sha=stage_engine._input_sha(sid,version,{
                    "game_build":build,"expansion_id":None,
                    "v161_receipt_sha256":wago_receipt_sha256,
                    "wago_extra_tables":list(tier_db.TABLES),
                    "code_sha256":code["sha256"]})
                if original.get("input_fingerprint")!=legacy_sha:raise
                stage_engine._check_identity(original,sid,version,legacy_sha,paths)
                need(original.get("status") in ("COMPLETE","RUNNING"),
                     "V216_TIER_UNSCOPED_STAGE_STATUS_INVALID")
                # Preserve the original intent/outputs at their exact paths.
                # Recompute only the scoped derivation from shared raw owners.
                scoped_root.mkdir(parents=True,exist_ok=True)
                result=collect(scoped_root)
        return {**result,"network_calls_by_stage":attempted[0]}
    except (tier_db.TierDBBlocked,tier_db.physical.TierBlocked,
            stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked) as exc:
        return {"status":"TIER_DB2_STRUCTURAL_CANDIDATES_PENDING",
                "reason":str(exc).split(":",1)[0],
                "candidate_path":None,
                "network_calls_by_stage":attempted[0],
                "network_attempts_recorded":True,
                "source_season_verified":False,
                "environment_installed":False}

def _raid_correlated_tier_stage(*,stage_root,build,linked,fresh_tier,
                                transport=None):
    """Optional corroboration after both source stages, NEVER a new Gate.

    No live authenticated raid scope or complete 13-class/5-item cohorts:
    skip extra DB2 requests rather than blocking standalone tier discovery.
    """
    if not linked.get("candidate_path") or not fresh_tier.get("candidate_path"):
        return {"status":"RAID_BONUS_SOURCE_SCOPE_PENDING",
                "network_calls_by_stage":0,"source_season_verified":False}
    tier_path=pathlib.Path(fresh_tier["candidate_path"])
    tier_doc=json.loads(tier_path.read_text("utf8"))
    if not any(x.get("exact_13_class_5piece_structural_roster") is True
               for x in tier_doc.get("observed_base_ilvl_roster_groups",[])):
        return {"status":"RAID_BONUS_FULL_13_CLASS_BASE_ILVL_ROSTER_PENDING",
                "network_calls_by_stage":0,"source_season_verified":False}
    # Keep the original v250 derived-stage identity and historical output
    # paths. Its existing injectable reader receives the shared sealed
    # bytes; only the raw owner counts actual network acquisitions.
    import io
    attempted=[0]
    urls={"https://wago.tools/db2/"+table+"/csv?"+urlencode(
        {"build":build,"locale":"enUS"}):table for table in raid_bonus.TABLES}
    class SealedRawReader(io.BytesIO):
        status=200
    def shared_reader(req,timeout):
        table=urls.get(req.full_url)
        need(table is not None,"TIER_BONUS_RAW_REQUEST_SCOPE_INVALID")
        _,raw,_=_season_bonus_raw_table(
            root=pathlib.Path(stage_root),build=build,table=table,
            transport=transport,attempted=attempted)
        return SealedRawReader(raw)
    try:
        result=raid_bonus.build_stage(
            stage_root=stage_root,build=build,
            tier_candidate_path=tier_path,
            raid_candidate_path=linked["candidate_path"],
            tier_stage_receipt=fresh_tier["source_stage"]["receipt_sha256"],
            raid_stage_receipt=linked["stage"]["receipt_sha256"],
            transport=shared_reader)
        return {**result,"network_calls_by_stage":attempted[0]}
    except (raid_bonus.BonusSourceBlocked,stage_engine.StageExecutionBlocked,
            EnvironmentBuildBlocked,bonus_effect_review.BonusReviewBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"RAID_BONUS_CORROBORATION_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":attempted[0],
                "source_season_verified":False}


def _tier_revalidation_allowed(exc):
    # Only an actual v217 identity mismatch may enter this narrow recovery.
    return (isinstance(exc.__cause__,stage_engine.StageExecutionBlocked) and
            str(exc.__cause__)=="STAGE_INPUT_FINGERPRINT_MISMATCH")


def _tier_stage_reason(exc):
    # Preserve the real bounded machine code instead of the outer wrapper.
    for error in (exc.__cause__,exc):
        if isinstance(error,(stage_engine.StageExecutionBlocked,
                             tier_simc_bridge.BridgeBlocked,EnvironmentBuildBlocked,
                             tier_simc_bridge.simc_tier.TierCandidateBlocked,
                             tier_simc_bridge.simc_tier.seed.SimCSourceBlocked)):
            code=str(error).split(":",1)[0]
            if re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",code):return code
    return "V983_TIER_SOURCE_REVALIDATION_FAILED"


def _revalidate_completed_tier_json(*,stage_root,stage_id,stage_version,
                                    output_key,relative,current_document):
    """Verify the original seal and compare the ENTIRE current result.

    Only small deterministic v251 JSON outputs use this path. No old input
    fingerprint is renamed, no receipt/output is rewritten, no raw/Native
    stage is bypassed. Caller recomputes with today's verified upstream data.
    """
    paths,receipt_path=stage_engine._safe_paths(
        stage_root,stage_id,{output_key:relative})
    original=stage_engine._read_receipt(receipt_path)
    fp=original.get("input_fingerprint")
    need(type(fp) is str and re.fullmatch(r"[0-9a-f]{64}",fp) is not None,
         "V983_TIER_ORIGINAL_FINGERPRINT_INVALID")
    stage_engine._check_identity(original,stage_id,stage_version,fp,paths)
    need(original.get("status")=="COMPLETE","V983_TIER_ORIGINAL_NOT_COMPLETE")
    total=stage_engine._verify_outputs(original,paths)
    path=paths[output_key][1]
    stored=json.loads(tier_simc_bridge.raw_report(path))
    need(canonical(stored)==canonical(current_document),
         "V983_TIER_REVALIDATION_RESULT_DIFFERS")
    return path,{**stage_engine._summary(original,"REUSED_VERIFIED",False,False,0,total),
                 "current_result_revalidated":True,
                 "receipt_input_fingerprint_matches_current":False}


def _physical_tier_to_simc_candidate(*,stage_root,fresh_tier,tier_bonus):
    """Source-only 13x5 piece bridge; no Native, option inference or Gate.

    If raid correlation is not unique, the Wago candidate discovery remains
    usable and this optional stage stays pending with zero extra HTTP.
    """
    if (tier_bonus.get("status")!=
          "UNIQUE_RAID_BONUS_CORRELATED_TIER_COHORT_SEASON_PENDING"
        or not fresh_tier.get("candidate_path")
        or not tier_bonus.get("candidate_path")):
        return {"status":"TIER_SIMC_BRIDGE_RAID_CORROBORATION_PENDING",
                "source_season_verified":False,
                "simc_source_verified":False,
                "network_calls_by_stage":0}
    try:
        return tier_simc_bridge.build_stage(
            stage_root=stage_root,
            db2_candidate_path=fresh_tier["candidate_path"],
            bonus_candidate_path=tier_bonus["candidate_path"],
            db2_receipt=fresh_tier["source_stage"]["receipt_sha256"],
            bonus_receipt=tier_bonus["source_stage"]["receipt_sha256"])
    except tier_simc_bridge.BridgeBlocked as exc:
        if _tier_revalidation_allowed(exc):
            try:
                current=tier_simc_bridge.preview(
                    db2=tier_simc_bridge.load(fresh_tier["candidate_path"]),
                    corroboration=tier_simc_bridge.load(tier_bonus["candidate_path"]))
                path,stage=_revalidate_completed_tier_json(
                    stage_root=stage_root,
                    stage_id="fresh-v251-db2-raid-tier-candidate",
                    stage_version="exact-13x5-no-season-promotion-1",
                    output_key="candidate",
                    relative="source/v251_raid_correlated_tier_65_piece_candidate.json",
                    current_document=current)
                return {"schema":tier_simc_bridge.SCHEMA,"status":current["status"],
                        "candidate_path":str(path.resolve()),
                        "class_count":13,"piece_count":65,
                        "season_membership_verified":False,"simc_source_verified":False,
                        "environment_ready":False,"native_calls":0,"network_calls_by_stage":0,
                        "source_stage":stage}
            except (stage_engine.StageExecutionBlocked,tier_simc_bridge.BridgeBlocked,
                    EnvironmentBuildBlocked,OSError,ValueError,KeyError,TypeError) as error:
                exc=error
        return {"status":"TIER_SIMC_PHYSICAL_CANDIDATE_PENDING",
                "reason":_tier_stage_reason(exc),
                "source_season_verified":False,
                "simc_source_verified":False,
                "network_calls_by_stage":0}


def _collect_first_party_simc_seed_stage(*,stage_root,build,
                                          revision=None,
                                          previous_game_build=None,
                                          season_event="season_change",
                                          transport=None):
    """Use existing verified v229 source collector, not a parallel collector.

    Exact immutable SimC revision and previous build are internal runtime
    inputs, never filled from historical season guesses. Only the three
    SMALL generated source tables; defer item_data.inc to actual G work.
    """
    if revision is None:
        return {"status":"SIMC_PINNED_REVISION_NOT_AVAILABLE_PENDING",
                "source_dir":None,"network_calls_by_stage":0}
    need(type(revision) is str and
         simc_source.REV.fullmatch(revision) is not None and
         season_event in ("season_change","expansion_change","mid_patch",
                          "cold_start"),
         "V216_SIMC_FIRST_PARTY_REVISION_OR_EVENT_INVALID")
    rel="source/v229_pinned_generated"
    outputs={name:rel+"/"+name for name in
             (*simc_source.SOURCE_FILES,simc_source.RECEIPT)}
    directory=pathlib.Path(stage_root)/rel
    code=stage_engine.module_dependency_fingerprint(
        [pathlib.Path(simc_source.__file__),
         pathlib.Path(simc_source.generated_parser.__file__),
         pathlib.Path(stage_engine.__file__)])
    calls=[0]
    def fetch(req,timeout):
        calls[0]+=1
        return (simc_source.urlopen if transport is None else transport)(
            req,timeout=timeout)
    def execute():
        need(not directory.parent.is_symlink(),
             "V216_SIMC_GENERATED_PARENT_SYMLINK_BLOCKED")
        directory.parent.mkdir(parents=True,exist_ok=True)
        simc_source.collect(
            revision=revision,expected_build=build,
            previous_game_build=previous_game_build,
            season_event=season_event,include_item_data=False,
            dest=directory,transport=fetch)
    def validate(paths):
        doc=json.loads(paths[simc_source.RECEIPT].read_text("utf8"))
        return (doc.get("schema")==simc_source.SCHEMA
                and doc.get("simc_generated_build")==build
                and doc.get("simc_revision")==revision
                and doc.get("previous_game_build")==previous_game_build
                and doc.get("provenance_tree_blob_authenticated") is True
                and doc.get("item_data_present") is False
                and doc.get("environment_ready") is False
                and doc.get("native_calls")==0
                and set(doc.get("source_files",{}))==
                    set(simc_source.SOURCE_FILES)
                and all(doc["source_files"][name].get("sha256")==
                        simc_source.digest(paths[name].read_bytes())
                        for name in simc_source.SOURCE_FILES))
    stage_id="fresh-v229-pinned-simc-generated"
    version="source-three-small-files-no-native-v1"
    inputs={"game_build":build,"revision":revision,
            "previous_game_build":previous_game_build,
            "season_event":season_event,"include_item_data":False,
            "code_sha256":code["sha256"]}
    def verify_original_inventory(paths):
        receipt_rel,receipt_file=paths[simc_source.RECEIPT]
        receipt_raw=simc_source.bounded_read(receipt_file,2_000_000)
        doc=json.loads(receipt_raw)
        need(type(doc) is dict and doc.get("schema")==simc_source.SCHEMA and
             doc.get("simc_revision")==revision and
             doc.get("simc_generated_build")==build and
             doc.get("item_data_present") is False and
             doc.get("provenance_tree_blob_authenticated") is True and
             type(doc.get("source_files")) is dict and
             set(doc["source_files"])==set(simc_source.SOURCE_FILES),
             "V960_ORIGINAL_SIMC_SOURCE_SCOPE_DRIFT")
        raws={name:simc_source.bounded_read(paths[name][1],limit)
              for name,limit in simc_source.SOURCE_FILES.items()}
        # The original acquisition context is provenance, not the
        # current season decision. Reconstruct with that exact context.
        reconstructed=simc_source.inventory(
            raws,simc_revision=revision,expected_build=build,
            previous_game_build=doc["previous_game_build"],
            season_event=doc["season_event"],
            expected_git_blob={name:doc["source_files"][name]["git_blob_sha1"]
                               for name in raws})
        need(reconstructed==doc,"V960_ORIGINAL_SIMC_SOURCE_INVENTORY_DRIFT")
        records={name:{"path":paths[name][0],
                       "size":doc["source_files"][name]["bytes"],
                       "sha256":doc["source_files"][name]["sha256"]}
                 for name in raws}
        records[simc_source.RECEIPT]={"path":receipt_rel,"size":len(receipt_raw),
                                    "sha256":digest(receipt_raw)}
        return records

    def preserve_unfinished_intent(paths,receipt_path,original,*,keep_output):
        # The original v229 destination is atomic. An interrupted RUNNING
        # intent either has no published files, or has a complete inventory.
        # Preserve even unexpected partial declared files before retrying.
        # Called under the existing season source lock in the normal API.
        archive_parent=receipt_path.parent/"abandoned-v229"
        archive=archive_parent/original["receipt_sha256"]
        need(not archive_parent.is_symlink() and not archive.is_symlink(),
             "V962_INTERRUPTED_SOURCE_ARCHIVE_PATH_INVALID")
        archive.mkdir(parents=True,exist_ok=True)
        saved_intent=archive/"intent.json"
        saved_output=archive/"source"
        need(not saved_intent.is_symlink() and not saved_output.is_symlink(),
             "V962_INTERRUPTED_SOURCE_ARCHIVE_PATH_INVALID")
        raw=receipt_path.read_bytes()
        if saved_intent.exists():
            need(saved_intent.is_file() and saved_intent.read_bytes()==raw,
                 "V962_INTERRUPTED_SOURCE_ARCHIVE_COLLISION")
        else:
            stage_engine._atomic_write(saved_intent,raw)
        if not keep_output and directory.exists():
            need(directory.is_dir() and not directory.is_symlink() and
                 all(p.name in outputs and p.is_file() and not p.is_symlink()
                     for p in directory.iterdir()) and not saved_output.exists(),
                 "V962_INTERRUPTED_SOURCE_UNEXPECTED_OUTPUT")
            os.rename(directory,saved_output)
        # Old intent is durably preserved before clearing the active pointer.
        # Never touch Wago, installed environments, or other stage receipts.
        if not keep_output:
            receipt_path.unlink()

    def retry_or_recover_unfinished(paths,receipt_path,original):
        need(original.get("outputs") is None,
             "V962_INTERRUPTED_SOURCE_INTENT_HAS_OUTPUT_SEAL")
        records=None
        if directory.is_dir() and all(path.is_file() for _,path in paths.values()):
            try:
                records=verify_original_inventory(paths)
            except (stage_engine.StageExecutionBlocked,simc_source.SimCSourceBlocked,
                    ValueError,OSError,KeyError,TypeError):
                # Not a recoverable current-revision inventory. Preserve it,
                # then collect exact requested bytes rather than accepting it.
                pass
        preserve_unfinished_intent(paths,receipt_path,original,
                                   keep_output=records is not None)
        if records is None:
            return stage_engine.execute_stage(
                root=stage_root,stage_id=stage_id,stage_version=version,
                inputs=inputs,outputs=outputs,execute=execute,validate=validate)
        sealed=stage_engine._seal({"schema":stage_engine.SCHEMA,
            "stage_id":stage_id,"stage_version":version,
            "input_fingerprint":original["input_fingerprint"],
            "output_paths":original["output_paths"],"outputs":records,
            "status":"COMPLETE","recovered_from_interruption":True})
        stage_engine._atomic_write(receipt_path,
            (stage_engine.canonical(sealed)+"\n").encode("utf8"))
        return stage_engine._summary(sealed,"RECOVERED_VERIFIED",False,True,1,
                                     sum(row["size"] for row in records.values()))

    try:
        try:
            stage=stage_engine.execute_stage(
                root=stage_root,stage_id=stage_id,stage_version=version,
                inputs=inputs,outputs=outputs,execute=execute,validate=validate)
        except stage_engine.StageExecutionBlocked as exc:
            if str(exc)!="STAGE_INPUT_FINGERPRINT_MISMATCH":
                raise
            # A same-build workspace can outlive a product update or the
            # user's local acquisition history. Like v766, authenticate the
            # ORIGINAL completed raw-source receipt, not a new fingerprint.
            # Derived stages retain their normal identity checks.
            paths,receipt_path=stage_engine._safe_paths(stage_root,stage_id,outputs)
            original=stage_engine._read_receipt(receipt_path)
            fingerprint=original.get("input_fingerprint")
            need(type(fingerprint) is str and
                 season_budget_contract.SHA.fullmatch(fingerprint) is not None,
                 "V960_ORIGINAL_SIMC_SOURCE_FINGERPRINT_INVALID")
            stage_engine._check_identity(original,stage_id,version,fingerprint,paths)
            need(original.get("status") in ("COMPLETE","RUNNING"),
                 "V960_ORIGINAL_SIMC_SOURCE_INCOMPLETE")
            need(previous_game_build is None or (
                 type(previous_game_build) is str and
                 simc_source.BUILD.fullmatch(previous_game_build) is not None),
                 "V229_PREVIOUS_GAME_BUILD_RECORD_INVALID")
            need(season_event!="cold_start" or previous_game_build is None,
                 "V229_COLD_START_MUST_HAVE_NO_PRIOR_BUILD")
            if original["status"]=="RUNNING":
                stage=retry_or_recover_unfinished(paths,receipt_path,original)
            else:
                records=verify_original_inventory(paths)
                need(original.get("outputs")==records,
                     "V960_ORIGINAL_SIMC_SOURCE_OUTPUT_SEAL_DRIFT")
                stage=stage_engine._summary(original,"REUSED_VERIFIED",False,False,0,
                                             sum(row["size"] for row in records.values()))
    except (stage_engine.StageExecutionBlocked,
            simc_source.SimCSourceBlocked,
            ValueError,OSError,KeyError,TypeError) as exc:
        return {"status":"SIMC_FIRST_PARTY_SOURCE_COLLECTION_PENDING",
                "reason":str(exc).split(":",1)[0],
                "source_dir":None,
                "network_calls_by_stage":calls[0]}
    doc=json.loads((directory/simc_source.RECEIPT).read_text("utf8"))
    return {"status":"SIMC_PINNED_SET_SOURCE_RECEIPT_READY",
            "source_dir":str(directory.resolve()),
            "simc_receipt_sha256":doc["receipt_sha256"],
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "network_calls_by_stage":calls[0],
            "native_calls":0,"source_season_verified":False}



def _fresh_consumable_item_source_stage(*, stage_root, wago_folder,
                                        build, linked, pinned_simc,
                                        transport=None, verified_tables=None):
    """Reuse original v189 and v190 to join same-season consumable IDs.

    Exactly one small pinned SimC source fetch at the already resolved
    revision; zero duplicate Wago requests, Native or UI admission.
    The source ID set includes food, potions, subclass-3 flasks and broad
    subclass-6 item enhancements. The latter are NOT necessarily weapon oils;
    no flask token, quality/effect, physical hands or F/O is approved.
    """
    pending={"status":"FRESH_CONSUMABLE_SAME_BUILD_SOURCE_PENDING",
             "candidate_path":None,"source_stage":None,
             "network_calls_by_stage":0,"native_calls":0,
             "J":None,"F":None,"O":None,
             "highest_quality_verified":False,
             "environment_ready":False}
    scope=linked.get("source_scope") or {}
    expansion=scope.get("expansion_id")
    directory=pinned_simc.get("source_dir")
    if (not linked.get("candidate_path") or
            linked.get("status")!=
                "DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING" or
            type(expansion) is not int or expansion<=0 or
            not directory):
        return pending
    seed_dir=pathlib.Path(directory)
    receipt_path=seed_dir/simc_source.RECEIPT
    need(seed_dir.is_dir() and not seed_dir.is_symlink()
         and receipt_path.is_file() and not receipt_path.is_symlink(),
         "V216_CONSUMABLE_PINNED_SIMC_RECEIPT_MISSING")
    receipt_raw=receipt_path.read_bytes()
    receipt=json.loads(receipt_raw)
    revision=receipt.get("simc_revision")
    need(receipt.get("schema")==simc_source.SCHEMA
         and receipt.get("simc_generated_build")==build
         and receipt.get("provenance_tree_blob_authenticated") is True
         and type(revision) is str
         and simc_source.REV.fullmatch(revision) is not None
         and receipt.get("receipt_sha256")==simc_source.digest(
             simc_source.canonical({k:v for k,v in receipt.items()
                 if k!="receipt_sha256"}).encode("utf8"))
         and pinned_simc.get("simc_receipt_sha256")==
             receipt["receipt_sha256"],
         "V216_CONSUMABLE_PINNED_SOURCE_IDENTITY_INVALID")
    db2root=pathlib.Path(wago_folder)
    wago_doc=json.loads((db2root/"receipt.json").read_text("utf8"))
    tables=wago_doc.get("tables",{})
    need(wago_doc.get("build")==build
         and all(type(tables.get(name)) is dict and
                 type(tables[name].get("sha256")) is str
                 and len(tables[name]["sha256"])==64
                 for name in ("Item","ItemSparse")),
         "V216_CONSUMABLE_WAGO_SOURCE_IDENTITY_INVALID")
    # v217 checked these bytes at collection/reuse; compare identities only.
    # A direct standalone call without this proof retains v190 SHA scans.
    if verified_tables is not None:
        need(type(verified_tables) is dict and
             set(verified_tables)==set(wago_snapshot.TABLES) and
             all(verified_tables[t]=={"sha256":tables[t]["sha256"],
                                      "bytes":tables[t]["bytes"]}
                 for t in wago_snapshot.TABLES),
             "V216_CONSUMABLE_V217_SOURCE_SEAL_MISMATCH")
    trusted_pair=({t:verified_tables[t] for t in ("Item","ItemSparse")}
                  if verified_tables is not None else None)
    scope_file=pathlib.Path(linked["candidate_path"])
    need(scope_file.is_file() and not scope_file.is_symlink(),
         "V216_CONSUMABLE_V163_ORIGIN_FILE_REQUIRED")
    scope_raw=scope_file.read_bytes()
    need(0<len(scope_raw)<=25_000_000,
         "V216_CONSUMABLE_V163_ORIGIN_SIZE_INVALID")
    scope_doc=json.loads(scope_raw)
    need(scope_doc.get("schema")==season_join.SCHEMA
         and scope_doc.get("build")==build
         and scope_doc.get("source_provider")==
             "WAGO_TOOLS_PINNED_DB2_WCL_LIVE"
         and scope_doc.get("auto_source_scope")==scope,
         "V216_CONSUMABLE_V163_SEASON_SCOPE_DRIFT")
    root=pathlib.Path(stage_root)
    # Successor source stage: preserve historical v258 sealed bytes; the
    # A real Wago-confirmed (0,8) Other consumable contains oils. Preserve
    # earlier v258/v279 receipts; successor v282 seals the corrected scope
    # without a new Item/Sparse download or additional SimC source HTTP.
    prefix="source/v282_same_season_consumable_"
    outputs={
        "simc_source":prefix+"unique_gear_midnight.cpp",
        "v189":prefix+"v189_handlers.json",
        "candidate":prefix+"v190_items.json"}
    files={k:root/v for k,v in outputs.items()}
    # Preserve the existing Midnight receipt inputs and one-fetch path.
    # A different game major selects its actual registered SimC source;
    # the legacy output filename is only a local compatibility alias.
    dynamic_expansion=build.split(".")[0]!="12"
    code=stage_engine.module_dependency_fingerprint([
        pathlib.Path(simc_effect_candidates.__file__),
        pathlib.Path(consumable_item_candidates.__file__),
        pathlib.Path(stage_engine.__file__),
        *([pathlib.Path(pinned_compiler_source.__file__)] if dynamic_expansion else [])])
    calls=[0]
    def execute():
        def fetch(req,timeout):
            calls[0]+=1
            return (simc_effect_candidates.urlopen
                    if transport is None else transport)(req,timeout=timeout)
        if dynamic_expansion:
            raw,first=pinned_compiler_source.discover_expansion_handlers(
                revision=revision,build=build,transport=fetch)
        else:
            raw=simc_effect_candidates.read_source(
                commit=revision,transport=fetch)
            first=simc_effect_candidates.discover(raw,revision)
        second=consumable_item_candidates.build(
            first,db2root,expected_build=build,expansion_id=expansion,
            verified_tables=trusted_pair)
        files["simc_source"].parent.mkdir(parents=True,exist_ok=True)
        files["simc_source"].write_bytes(raw)
        for key,document in (("v189",first),("candidate",second)):
            files[key].write_text(json.dumps(document,sort_keys=True,
                ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                encoding="utf8")
    def validate(checked):
        # A RUNNING dynamic stage lacks the completed dispatcher/blob proof.
        # Only that unfinished source request is replayed; COMPLETE receipts
        # still reuse through v217 with zero HTTP.
        if dynamic_expansion and not calls[0]:return False
        first=json.loads(checked["v189"].read_text("utf8"))
        second=json.loads(checked["candidate"].read_text("utf8"))
        source_raw=checked["simc_source"].read_bytes()
        if dynamic_expansion:
            path=first.get("source",{}).get("path")
            if (type(path) is not str or first!=pinned_compiler_source._discover_versioned_handlers(
                    source_raw,path,revision,build)):
                return False
        return (
            first.get("schema")==simc_effect_candidates.SCHEMA
            and first.get("source",{}).get("commit")==revision
            and first["source"].get("sha256")==
                digest(source_raw)
            and first["source"].get("bytes")==
                checked["simc_source"].stat().st_size
            and first.get("auto_promote_to_user_ui") is False
            and first.get("new_native_calls")==0
            and second.get("schema")==consumable_item_candidates.SCHEMA
            and second.get("source",{}).get("simc_revision")==revision
            and second["source"].get("simc_registration_sha256")==
                first["source"]["sha256"]
            and second["source"].get("wago_snapshot_build")==build
            and second["source"].get("expansion_id")==expansion
            and all(second["source"].get("tables",{}).get(t,{}).get(
                "sha256")==tables[t]["sha256"]
                for t in ("Item","ItemSparse"))
            and second.get("automatic_ui_promotion") is False
            and second.get("simc_native_calls")==0
            and second.get("counts",{}).get("food_items")==
                sum(x.get("kind")=="food" for x in second.get("items",[]))
            and second.get("counts",{}).get("potion_items")==
                sum(x.get("kind")=="potion" for x in second.get("items",[]))
            and second.get("counts",{}).get("flask_items")==
                sum(x.get("kind")=="flask" for x in second.get("items",[]))
            and second.get("counts",{}).get("item_enhancement_items")==
                sum(x.get("kind")=="item_enhancement"
                    for x in second.get("items",[]))
            and all(item.get("ui_selectable") is False and
                    item.get("simc_token")=="UNRESOLVED"
                    for item in second.get("items",[])))
    try:
        stage=stage_engine.execute_stage(
            root=root,stage_id="fresh-v189-v190-consumable-physical-other",
            stage_version="same-build-real-other-consumable-v3",
            inputs={"game_build":build,"expansion_id":expansion,
                    "simc_revision":revision,
                    "simc_seed_receipt_sha256":digest(receipt_raw),
                    "v163_stage_sha256":(linked.get("stage") or {}).get(
                        "receipt_sha256"),
                    "v163_candidate_sha256":digest(scope_raw),
                    "wago_item_sha256":tables["Item"]["sha256"],
                    "wago_sparse_sha256":tables["ItemSparse"]["sha256"],
                    "code_sha256":code["sha256"]},
            outputs=outputs,execute=execute,validate=validate)
    except (stage_engine.StageExecutionBlocked,
            simc_effect_candidates.DiscoveryBlocked,
            pinned_compiler_source.SimCCompilerInputBlocked,
            simc_source.SimCSourceBlocked,
            consumable_item_candidates.ConsumableJoinBlocked,
            ValueError,KeyError,TypeError,OSError) as exc:
        return {**pending,"status":"FRESH_CONSUMABLE_HANDLER_OR_DB2_JOIN_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":calls[0]}
    observed=json.loads(files["candidate"].read_text(encoding="utf8"))
    return {**pending,
        "status":"FRESH_FOOD_POTION_FLASK_ENHANCEMENT_DB2_CANDIDATES_NOT_USER_ADMITTED",
        "candidate_path":str(files["candidate"].resolve()),
        "simc_effect_source_receipt_path":str(files["v189"].resolve()),
        "food_item_count":observed["counts"]["food_items"],
        "potion_item_count":observed["counts"]["potion_items"],
        "flask_physical_item_count":observed["counts"]["flask_items"],
        "item_enhancement_candidate_count":
            observed["counts"]["item_enhancement_items"],
        "simc_handler_registrations":
            observed["counts"]["simc_effect_food_registrations"]+
            observed["counts"]["simc_effect_potion_registrations"],
        "network_calls_by_stage":calls[0],
        "source_stage":{k:v for k,v in stage.items() if k!="result"}}


def _verified_first_party_tier_options_stage(*,stage_root,tier_bridge,
                                             simc_seed_directory=None):
    """Use existing pinned v229 SimC bytes when available, never redownload.

    The stage authenticates and exact-matches SimC set option for 13 classes,
    not the actual target season and not full item_data/Native/G.
    """
    if not tier_bridge.get("candidate_path"):
        return {"status":"FIRST_PARTY_SIMC_TIER_PHYSICAL_CANDIDATE_PENDING",
                "network_calls_by_stage":0,"source_season_verified":False}
    if simc_seed_directory is None:
        return {"status":"FIRST_PARTY_SIMC_PINNED_SOURCE_PENDING",
                "network_calls_by_stage":0,"source_season_verified":False}
    try:
        return tier_simc_bridge.build_first_party_match_stage(
            stage_root=stage_root,
            physical_candidate_path=tier_bridge["candidate_path"],
            physical_stage_receipt=tier_bridge["source_stage"]["receipt_sha256"],
            seed_directory=simc_seed_directory)
    except (tier_simc_bridge.BridgeBlocked,
            tier_simc_bridge.simc_tier.TierCandidateBlocked,
            tier_simc_bridge.simc_tier.seed.SimCSourceBlocked) as exc:
        if _tier_revalidation_allowed(exc):
            try:
                receipt,groups=tier_simc_bridge.simc_tier.read_receipt(simc_seed_directory)
                current=tier_simc_bridge.match_first_party_roster(
                    candidate=tier_simc_bridge.load(tier_bridge["candidate_path"]),
                    simc_receipt=receipt,simc_set_groups=groups)
                path,stage=_revalidate_completed_tier_json(
                    stage_root=stage_root,
                    stage_id="fresh-v251-exact-first-party-simc-options",
                    stage_version="same-build-exact-class-65-source-1",
                    output_key="result",
                    relative="source/v251_exact_first_party_13_class_simc_options.json",
                    current_document=current)
                return {"schema":tier_simc_bridge.SCHEMA,"status":current["status"],
                        "candidate_path":str(path.resolve()),
                        "simc_seed_receipt_sha256":receipt["receipt_sha256"],
                        "class_count":13,"piece_count":65,
                        "season_membership_verified":False,"environment_ready":False,
                        "native_calls":0,"network_calls_by_stage":0,"source_stage":stage}
            except (stage_engine.StageExecutionBlocked,tier_simc_bridge.BridgeBlocked,
                    tier_simc_bridge.simc_tier.TierCandidateBlocked,
                    tier_simc_bridge.simc_tier.seed.SimCSourceBlocked,
                    EnvironmentBuildBlocked,OSError,ValueError,KeyError,TypeError) as error:
                exc=error
        return {"status":"FIRST_PARTY_SIMC_EXACT_OPTION_PENDING",
                "reason":_tier_stage_reason(exc),
                "network_calls_by_stage":0,"source_season_verified":False}





def _reuse_existing_tier_source_stage(*,build,tier_bridge,first_party,
                                      request=None):
    """Consume the v217-sealed v251 raid+SimC receipts once, no new Gate.

    A selected tier source is distinct from a fully authenticated season
    environment or a measured secondary rating budget G.
    """
    pending={"status":"TIER_EXISTING_SOURCE_REUSE_PENDING",
             "source_evidence_reused":False,
             "season_membership_verified":False,
             "environment_ready":False,
             "network_calls_by_stage":0,"native_calls":0}
    if (not tier_bridge.get("candidate_path")
            or not first_party.get("candidate_path")):
        return pending
    try:
        paths=[pathlib.Path(tier_bridge["candidate_path"]),
               pathlib.Path(first_party["candidate_path"])]
        need(all(p.is_file() and not p.is_symlink() for p in paths),
             "V216_TIER_REUSE_SEALED_PATH_UNSAFE")
        # Bind only the original v251 stage outputs; refuse a caller-chosen
        # alternate JSON path without rehashing or re-certifying the sources.
        need(paths[0].parent==paths[1].parent and
             paths[0].name=="v251_raid_correlated_tier_65_piece_candidate.json" and
             paths[1].name=="v251_exact_first_party_13_class_simc_options.json",
             "V216_TIER_REUSE_SEALED_STAGE_OUTPUT_PATH_DRIFT")
        need(all(type(s.get("source_stage")) is dict and
                 s["source_stage"].get("stage_id")==name and
                 type(s["source_stage"].get("receipt_sha256")) is str and
                 len(s["source_stage"]["receipt_sha256"])==64
                 for s,name in ((tier_bridge,"fresh-v251-db2-raid-tier-candidate"),
                                (first_party,"fresh-v251-exact-first-party-simc-options"))),
             "V216_TIER_REUSE_UPSTREAM_STAGE_RECEIPTS_REQUIRED")
        physical=json.loads(paths[0].read_text("utf8"))
        matched=json.loads(paths[1].read_text("utf8"))
        chosen=tier_evidence_reuse.reuse_existing_tier_source(
            physical_candidate=physical,exact_match=matched,
            cls=request["class"] if request is not None else None,
            spec=request["spec"] if request is not None else None)
        need(chosen["game_build"]==build,
             "V216_TIER_REUSE_GAME_BUILD_DRIFT")
    except (tier_simc_bridge.BridgeBlocked,
            EnvironmentBuildBlocked,ValueError,KeyError,TypeError,OSError) as exc:
        return {**pending,"reason":str(exc).split(":",1)[0]}
    return {**chosen,
            "source_stage_receipts":{
                "raid_correlated_physical":
                    tier_bridge["source_stage"]["receipt_sha256"],
                "simc_exact_13_class":
                    first_party["source_stage"]["receipt_sha256"]},
            "network_calls_by_stage":0}


def _resolve_one_spec_simc_commit_stage(*, stage_root, build, gear, tier,
                                       revision_hint=None, transport=None):
    """Pin a supplied SimC source revision independently of gear and tier.

    The exact Git commit is an input provenance, NOT game-build, current-
    season, binary, or representative-item certification. Downstream source
    and representative stages still enforce their original prerequisites.
    """
    waiting={"status":"SIMC_SOURCE_COMMIT_NOT_YET_RESOLVABLE_PENDING",
             "simc_revision":None,"network_calls_by_stage":0,
             "environment_ready":False,"binary_attested":False}
    if revision_hint is None:
        return waiting
    need(type(revision_hint) is str and
         re.fullmatch(r"[a-f0-9]{7,12}|[a-f0-9]{40}",
                      revision_hint) is not None,
         "V216_SOURCE_REVISION_HINT_INVALID")
    root=pathlib.Path(stage_root)
    # A changed installed/source revision is a new source identity, not
    # a conflicting replacement of the earlier sealed immutable receipt.
    out="source/v257_exact_simc_commit_"+revision_hint+".json"
    calls=[0]
    def lookup(req,timeout):
        calls[0]+=1
        return (simc_source.urlopen if transport is None else transport)(
            req,timeout=timeout)
    def execute():
        exact=simc_source.resolve_exact_commit(revision_hint,transport=lookup)
        payload={"schema":"v257_one_spec_exact_simc_git_commit_v1",
                 "source_repo":"simulationcraft/simc",
                 "game_build_requested":build,
                 "revision_hint":revision_hint,"resolved_revision":exact,
                 "immutable_git_source_only":True,
                 "binary_attested":False,"season_verified":False,
                 "G":None,"environment_ready":False}
        dest=root/out
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(json.dumps(payload,sort_keys=True,ensure_ascii=False,
                          indent=2)+"\n",encoding="utf8")
    def validate(paths):
        row=json.loads(paths["resolved"].read_text("utf8"))
        return (row.get("schema")=="v257_one_spec_exact_simc_git_commit_v1"
                and row.get("source_repo")=="simulationcraft/simc"
                and row.get("game_build_requested")==build
                and row.get("revision_hint")==revision_hint
                and type(row.get("resolved_revision")) is str
                and simc_source.REV.fullmatch(row["resolved_revision"]) is not None
                and row["resolved_revision"].startswith(revision_hint)
                and row.get("immutable_git_source_only") is True
                and row.get("binary_attested") is False
                and row.get("season_verified") is False
                and row.get("G") is None
                and row.get("environment_ready") is False)
    try:
        sid="fresh-v257-exact-simc-commit-"+revision_hint
        version="source-only-revision-prefix-v1"
        outputs={"resolved":out}
        paths,receipt_path=stage_engine._safe_paths(root,sid,outputs)
        prior=(stage_engine._read_receipt(receipt_path)
               if receipt_path.is_file() else None)
        if prior is not None and prior.get("status")=="COMPLETE":
            # Same principle as the existing immutable v256 Git source
            # reader: a COMPLETE prefix -> exact Git commit is a source
            # fact, not a derived result of today's Python version.
            # Check original receipt/path/output bytes and exact payload
            # scope; never overwrite it, or recover RUNNING by this route.
            fingerprint=prior.get("input_fingerprint")
            need(type(fingerprint) is str and
                 season_budget_contract.SHA.fullmatch(fingerprint) is not None,
                 "V257_ORIGINAL_PIN_FINGERPRINT_INVALID")
            stage_engine._check_identity(prior,sid,version,fingerprint,paths)
            total=stage_engine._verify_outputs(prior,paths)
            need(total<=16_384 and validate({k:p for k,(_,p) in paths.items()}),
                 "V257_ORIGINAL_PIN_SCOPE_OR_PAYLOAD_DRIFT")
            stage=stage_engine._summary(prior,"REUSED_VERIFIED",False,False,0,total)
        else:
            code=stage_engine.module_dependency_fingerprint([
                pathlib.Path(simc_source.__file__),
                pathlib.Path(stage_engine.__file__)])
            stage=stage_engine.execute_stage(
                root=root,stage_id=sid,stage_version=version,
                inputs={"requested_build":build,"revision_hint":revision_hint,
                        "code_sha256":code["sha256"]},
                outputs=outputs,execute=execute,validate=validate)
    except (simc_source.SimCSourceBlocked,
            stage_engine.StageExecutionBlocked,
            OSError,ValueError) as exc:
        return {**waiting,
                "status":"SIMC_SOURCE_COMMIT_RESOLUTION_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":calls[0]}
    row=json.loads((root/out).read_text("utf8"))
    return {"status":"SIMC_SOURCE_COMMIT_EXACT_PIN_CANDIDATE",
            "simc_revision":row["resolved_revision"],
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "network_calls_by_stage":calls[0],"environment_ready":False,
            "binary_attested":False,"season_verified":False}


def _reuse_complete_full_pinned_item_source(*, root, outputs, small_receipt,
                                           small_raws, pinned):
    """Read the ORIGINAL sealed v256 raw Git blobs, independent of code edits.

    v217's normal derived-stage input fingerprint is deliberately unchanged.
    For this one immutable raw-source owner the exact source identity is the
    authenticated build/revision/Git blobs and original output bytes, not the
    current version of the entire v216 coordinator. Never recover RUNNING
    or modify any old receipt via this read-only path.
    """
    stage_id="fresh-v229-full-item-data-for-one-spec"
    version="v229-reuse-three-download-one-v1"
    paths,receipt_path=stage_engine._safe_paths(root,stage_id,outputs)
    if not receipt_path.is_file():
        return None
    stage=stage_engine._read_receipt(receipt_path)
    if stage.get("status")!="COMPLETE":
        return None
    fingerprint=stage.get("input_fingerprint")
    need(type(fingerprint) is str and
         season_budget_contract.SHA.fullmatch(fingerprint) is not None,
         "V766_ORIGINAL_FULL_SOURCE_STAGE_FINGERPRINT_INVALID")
    # Keep original stage/path identity. Do not pretend the old producer's
    # code fingerprint equals today's or authorize derived results with it.
    stage_engine._check_identity(stage,stage_id,version,fingerprint,paths)
    receipt_rel,receipt_file=paths[simc_source.RECEIPT]
    receipt_raw=simc_source.bounded_read(receipt_file,2_000_000)
    full=json.loads(receipt_raw)
    names=tuple((*simc_source.SOURCE_FILES,simc_source.OPTIONAL_ITEM_FILE))
    need(type(full) is dict and
         full.get("schema")==simc_source.SCHEMA and
         full.get("simc_revision")==small_receipt["simc_revision"] and
         full.get("simc_generated_build")==
             small_receipt["simc_generated_build"] and
         full.get("previous_game_build")==small_receipt["previous_game_build"] and
         full.get("season_event")==small_receipt["season_event"] and
         full.get("item_data_present") is True and
         full.get("provenance_tree_blob_authenticated") is True and
         type(full.get("source_files")) is dict and
         set(full["source_files"])==set(names),
         "V766_ORIGINAL_FULL_SOURCE_SCOPE_DRIFT")
    merged={}
    for name in names:
        _,path=paths[name]
        data=simc_source.bounded_read(path,simc_source.SOURCE_FILES.get(
            name,simc_source.MAX_ITEM_FILE))
        if name in small_raws:
            need(data==small_raws[name] and
                 full["source_files"][name]["git_blob_sha1"]==pinned[name],
                 "V766_ORIGINAL_FULL_SOURCE_SMALL_BLOB_DRIFT")
        merged[name]=data
    # Original v229 validates build headers, blob hashes and the complete
    # raw source inventory. The original v217 COMPLETE seal is checked using
    # the same bytes, rather than reading/hashing item_data.inc a second time.
    reconstructed=simc_source.inventory(
        merged,simc_revision=small_receipt["simc_revision"],
        expected_build=small_receipt["simc_generated_build"],
        previous_game_build=small_receipt["previous_game_build"],
        season_event=small_receipt["season_event"],
        expected_git_blob={name:full["source_files"][name]["git_blob_sha1"]
                           for name in names})
    need(reconstructed==full,"V766_ORIGINAL_FULL_SOURCE_INVENTORY_DRIFT")
    records={name:{"path":paths[name][0],
                   "size":full["source_files"][name]["bytes"],
                   "sha256":full["source_files"][name]["sha256"]}
             for name in names}
    records[simc_source.RECEIPT]={"path":receipt_rel,"size":len(receipt_raw),
                                  "sha256":digest(receipt_raw)}
    need(stage.get("outputs")==records,
         "V766_ORIGINAL_FULL_SOURCE_OUTPUT_SEAL_DRIFT")
    return (stage_engine._summary(stage,"REUSED_VERIFIED",False,False,0,
                                   sum(row["size"] for row in records.values())),
            full)


def _lazy_full_pinned_simc_item_stage(*, stage_root, build, small_seed_dir,
                                      gear_candidate, tier_bridge, request,
                                      transport=None):
    """Extend existing v229 source with ONE exact item_data download.

    v229 is the only Git tree/blob authority; no duplicate small downloads,
    no season inference, no Native. v217 seals a separate complete directory
    and the original three-file receipt is never mutated.
    """
    pending={"status":"FRESH_ONE_SPEC_FULL_PINNED_SIMC_ITEM_DATA_PENDING",
             "source_dir":None,"network_calls_by_stage":0,"native_calls":0,
             "environment_ready":False}
    if (request is None or small_seed_dir is None or
            not gear_candidate.get("candidate_path") or
            not tier_bridge.get("candidate_path")):
        return pending
    root=pathlib.Path(stage_root)
    source=pathlib.Path(small_seed_dir)
    need(source.is_dir() and not source.is_symlink(),
         "V216_FULL_SIMC_SMALL_SOURCE_DIRECTORY_REQUIRED")
    receipt_file=source/simc_source.RECEIPT
    need(receipt_file.is_file() and not receipt_file.is_symlink(),
         "V216_FULL_SIMC_SMALL_SOURCE_RECEIPT_REQUIRED")
    try:
        receipt=json.loads(receipt_file.read_text("utf8"))
    except (ValueError,UnicodeError) as exc:
        raise EnvironmentBuildBlocked("V216_FULL_SIMC_SMALL_RECEIPT_INVALID") from exc
    names=tuple(simc_source.SOURCE_FILES)
    need(receipt.get("schema")==simc_source.SCHEMA
         and receipt.get("simc_generated_build")==build
         and receipt.get("item_data_present") is False
         and receipt.get("provenance_tree_blob_authenticated") is True
         and set(receipt.get("source_files",{}))==set(names)
         and type(receipt.get("simc_revision")) is str
         and simc_source.REV.fullmatch(receipt["simc_revision"]) is not None,
         "V216_FULL_SIMC_SMALL_RECEIPT_PROVENANCE_INVALID")
    raws={}
    pinned={}
    for name in names:
        data=simc_source.bounded_read(source/name,simc_source.SOURCE_FILES[name])
        row=receipt["source_files"][name]
        need(row.get("sha256")==simc_source.digest(data)
             and row.get("git_blob_sha1")==simc_source.git_blob(data),
             "V216_FULL_SIMC_SMALL_SOURCE_CHANGED:"+name)
        raws[name]=data
        pinned[name]=row["git_blob_sha1"]
    baseline=simc_source.inventory(
        raws,simc_revision=receipt["simc_revision"],
        expected_build=build,previous_game_build=receipt["previous_game_build"],
        season_event=receipt["season_event"],expected_git_blob=pinned)
    need(baseline==receipt,
         "V216_FULL_SIMC_SMALL_RECEIPT_INCONSISTENT")
    revision=receipt["simc_revision"]
    rel="source/v256_full_pinned_simc"
    output={name:rel+"/"+name for name in
            (*names,simc_source.OPTIONAL_ITEM_FILE,simc_source.RECEIPT)}
    folder=root/rel
    need(not folder.is_symlink(),"V216_FULL_SIMC_OUTPUT_SYMLINK_BLOCKED")
    calls=[0]
    # Target ilvl/spec changes and unrelated product code edits must not
    # invalidate exact same-build raw Git source. No network or code-closure
    # scan on this verified reuse path; derived stages still own their inputs.
    try:
        reused=_reuse_complete_full_pinned_item_source(
            root=root,outputs=output,small_receipt=receipt,
            small_raws=raws,pinned=pinned)
        if reused is not None:
            stage,full=reused
            return {"status":"FRESH_FULL_PINNED_SIMC_ITEM_DATA_SOURCE_ONLY",
                    "source_dir":str(folder.resolve()),
                    "receipt_sha256":full["receipt_sha256"],
                    "source_stage":stage,"network_calls_by_stage":0,
                    "native_calls":0,"environment_ready":False,"G":None}
    except (simc_source.SimCSourceBlocked,stage_engine.StageExecutionBlocked,
            EnvironmentBuildBlocked,ValueError,OSError,TypeError,KeyError) as exc:
        return {**pending,"status":"FRESH_FULL_PINNED_SIMC_SOURCE_PENDING",
                "reason":str(exc).split(":",1)[0]}
    def fetch(req,timeout):
        calls[0]+=1
        return (simc_source.urlopen if transport is None else transport)(
            req,timeout=timeout)
    code=stage_engine.module_dependency_fingerprint([
        pathlib.Path(__file__),
        pathlib.Path(simc_source.__file__),
        pathlib.Path(simc_source.generated_parser.__file__),
        pathlib.Path(stage_engine.__file__)])
    def execute():
        # v229 walks the immutable Git tree. The previously verified 3 blobs
        # must still match, otherwise never fetch the large fourth file.
        tree=simc_source.discover_generated_tree(revision,transport=fetch)
        need(all(tree[name]["sha"]==pinned[name] and
                 tree[name]["size"]==len(raws[name]) for name in names),
             "V216_FULL_SIMC_PINNED_SMALL_TREE_DRIFT")
        item=simc_source.OPTIONAL_ITEM_FILE
        expected=tree[item]
        limit=simc_source.MAX_ITEM_FILE
        need(type(expected["size"]) is int and
             0<expected["size"]<=limit,
             "V216_FULL_SIMC_ITEM_DATA_TREE_SIZE_INVALID")
        data=simc_source.fetch_generated_blob(
            revision=revision,name=item,expected_sha=expected["sha"],
            expected_size=expected["size"],transport=fetch,timeout=90)
        need(len(data)==expected["size"] and len(data)<=limit and
             simc_source.git_blob(data)==expected["sha"],
             "V216_FULL_SIMC_ITEM_DATA_GIT_BLOB_MISMATCH")
        merged={**raws,item:data}
        proof=simc_source.inventory(
            merged,simc_revision=revision,expected_build=build,
            previous_game_build=receipt["previous_game_build"],
            season_event=receipt["season_event"],
            expected_git_blob={**pinned,item:expected["sha"]})
        need(proof["item_data_present"] is True and
             proof["environment_ready"] is False and proof["G"] is None,
             "V216_FULL_SIMC_SOURCE_NOT_PROVISIONAL")
        folder.mkdir(parents=True,exist_ok=True)
        for name,raw in merged.items():
            (folder/name).write_bytes(raw)
        (folder/simc_source.RECEIPT).write_text(
            json.dumps(proof,sort_keys=True,ensure_ascii=False,
                       indent=2,allow_nan=False)+"\n",encoding="utf8")
    def validate(paths):
        try:
            document=json.loads(paths[simc_source.RECEIPT].read_text("utf8"))
        except (ValueError,UnicodeError):
            return False
        return (document.get("schema")==simc_source.SCHEMA and
                document.get("simc_revision")==revision and
                document.get("simc_generated_build")==build and
                document.get("item_data_present") is True and
                document.get("provenance_tree_blob_authenticated") is True and
                document.get("environment_ready") is False and
                document.get("G") is None and
                document.get("native_calls")==0 and
                set(document.get("source_files",{}))==
                     set((*names,simc_source.OPTIONAL_ITEM_FILE)) and
                all(document["source_files"][name].get("sha256")==
                    simc_source.digest(paths[name].read_bytes())
                    for name in (*names,simc_source.OPTIONAL_ITEM_FILE)))
    try:
        stage=stage_engine.execute_stage(
            root=root,stage_id="fresh-v229-full-item-data-for-one-spec",
            stage_version="v229-reuse-three-download-one-v1",
            inputs={"build":build,"revision":revision,
                    "small_seed_receipt_sha256":digest(
                        receipt_file.read_bytes()),
                    "item_data_required_for_one_spec":True,
                    "code_sha256":code["sha256"]},
            outputs=output,execute=execute,validate=validate)
    except (simc_source.SimCSourceBlocked,
            stage_engine.StageExecutionBlocked,
            EnvironmentBuildBlocked,ValueError,OSError) as exc:
        return {**pending,"status":"FRESH_FULL_PINNED_SIMC_SOURCE_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":calls[0]}
    full=json.loads((folder/simc_source.RECEIPT).read_text("utf8"))
    return {"status":"FRESH_FULL_PINNED_SIMC_ITEM_DATA_SOURCE_ONLY",
            "source_dir":str(folder.resolve()),
            "receipt_sha256":full["receipt_sha256"],
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "network_calls_by_stage":calls[0],"native_calls":0,
            "environment_ready":False,"G":None}


def _immutable_G_derived_stage_contract(root,contract):
    """A changed derived input gets its own generation, not a stale hit.

    Preserve the existing v217 identities and paths for unchanged inputs
    and legacy installations. Only a COMPLETE, intact prior generation
    with different inputs permits a new generation. No raw acquisition,
    receipt rewrite, interrupted-stage bypass or Native approval here.
    """
    stage_id=contract["stage_id"]
    version=contract["stage_version"]
    inputs=contract["inputs"]
    outputs=contract["outputs"]
    paths,receipt_path=stage_engine._safe_paths(root,stage_id,outputs)
    if not receipt_path.exists():
        # execute_stage owns unreceipted-output and incomplete-write checks.
        return contract
    prior=stage_engine._read_receipt(receipt_path)
    fingerprint=stage_engine._input_sha(stage_id,version,inputs)
    if prior.get("input_fingerprint")==fingerprint:
        return contract
    old_fingerprint=prior.get("input_fingerprint")
    need(type(old_fingerprint) is str and
         season_budget_contract.SHA.fullmatch(old_fingerprint) is not None,
         "V767_G_DERIVED_ORIGINAL_FINGERPRINT_INVALID")
    stage_engine._check_identity(prior,stage_id,version,old_fingerprint,paths)
    need(prior.get("status")=="COMPLETE",
         "V767_G_DERIVED_PREVIOUS_GENERATION_INCOMPLETE")
    stage_engine._verify_outputs(prior,paths)
    suffix="-g"+fingerprint[:20]
    return {**contract,"stage_id":stage_id+suffix,
            "outputs":{name:str(pathlib.PurePosixPath(relative).with_name(
                pathlib.PurePosixPath(relative).stem+suffix+
                pathlib.PurePosixPath(relative).suffix))
                for name,relative in outputs.items()}}


def _physical_G_stage_code_sha256(*, probe=False):
    """Scope code identity to actual local stage owners and imported engines.

    Include the producer contract in the probe closure: the consumer
    reconstructs it to verify the original producer. Keep explicit local
    helper dependencies here when changing these stages. The transitive
    module fingerprint still owns all imported compiler dependencies.
    """
    import inspect
    owners=[EnvironmentBuildBlocked,need,canonical,digest,
            _immutable_G_derived_stage_contract,_physical_G_stage_code_sha256,
            _one_spec_representative_stage_contract,_one_spec_ordinary_simc_stage]
    modules=[tier_simc_bridge,tier_simc_bridge.simc_tier,simc_source,
             simc_representative,simc_representative.metadata,
             simc_representative.chooser,product_gear_db,stage_engine,
             season_budget_contract]
    if probe:
        owners.append(_one_spec_source_G_probe_stage)
        modules.append(g_probe_profile)
    imported=stage_engine.module_dependency_fingerprint(
        [pathlib.Path(module.__file__) for module in modules])
    return digest(canonical({
        "schema":"physical_G_stage_code_identity_v1",
        "owner_functions":{fn.__name__:digest(inspect.getsource(fn).encode("utf8"))
                           for fn in owners},
        "imported_modules_sha256":imported["sha256"]}).encode("utf8"))


def _one_spec_representative_stage_contract(*, root, build, request, gear_bytes,
        tier_bytes, source_receipt_bytes, item_data):
    """Same exact v217 input identity for producer and downstream consumer."""
    need(item_data.is_file() and not item_data.is_symlink(),
         "V216_ONE_SPEC_ITEM_DATA_MISSING_OR_UNSAFE")
    item_digest=hashlib.sha256()
    with item_data.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            item_digest.update(chunk)
    item_sha=item_digest.hexdigest()
    one_spec_key=digest(canonical({"game_build":build,
        "request":request}).encode("utf8"))[:16]
    output="source/v265_one_spec_generic_G_representative_"+one_spec_key+".json"
    # Include the exact stage owners and transitive parser/chooser, not
    # unrelated environment/UI/optional-source orchestration.
    code_sha256=_physical_G_stage_code_sha256()
    return _immutable_G_derived_stage_contract(root,{
            "stage_id":"fresh-one-spec-generic-G-representative-"+one_spec_key,
            "stage_version":"v251-v232-generic-G-physical-v1",
            "inputs":{"game_build":build,"request":request,
                    "gear_sha256":digest(gear_bytes),
                    "tier_sha256":digest(tier_bytes),
                    "seed_receipt_sha256":digest(source_receipt_bytes),
                    "simc_item_data_sha256":item_sha,
                    "code_sha256":code_sha256},
            "outputs":{"candidate":output}})


def _one_spec_ordinary_simc_stage(*, stage_root, build, fresh_gear,
                                  tier_bridge, seed_directory=None,
                                  request=None):
    """Reuse v251 + v232 for ONE requested DPS; only source candidates.

    Never fetch item_data.inc implicitly or substitute the small v229 seed.
    Real Native static G remains necessary for a numeric G reference.
    Acquisition-season membership is separate from generic G eligibility;
    actual product-profile/option installation stays with the normal Build.
    """
    if request is None:
        return {"status":"FRESH_ONE_SPEC_REPRESENTATIVE_NOT_REQUESTED",
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    base_fields={"class","spec","target_ilevel"}
    need(type(request) is dict and set(request) in (
        base_fields,base_fields|{"weapon_form"}) and
        type(request["class"]) is str and
        type(request["spec"]) is str and
        type(request["target_ilevel"]) is int and
        1<=request["target_ilevel"]<=1000 and
        simc_representative.chooser.contracts.lookup(
            request["class"],request["spec"]) is not None,
        "V216_ONE_SPEC_26_DPS_REQUEST_REQUIRED")
    contracts=simc_representative.chooser.contracts
    default=contracts.lookup(request["class"],request["spec"])
    need("weapon_form" not in request or type(request["weapon_form"]) is str,
         "V216_ONE_SPEC_WEAPON_FORM_INVALID")
    effective=contracts.resolve_weapon_contract(
        request["class"],request["spec"],request.get("weapon_form"))
    need(effective is not None,"V216_ONE_SPEC_WEAPON_FORM_INVALID")
    if request.get("weapon_form")==default["weapon_form"]:
        request={k:v for k,v in request.items() if k!="weapon_form"}
    if not (fresh_gear.get("candidate_path") and
            tier_bridge.get("candidate_path")):
        return {"status":"FRESH_ONE_SPEC_GEAR_OR_TIER_SOURCE_PENDING",
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    if seed_directory is None:
        return {"status":"FRESH_ONE_SPEC_FULL_PINNED_SIMC_ITEM_DATA_PENDING",
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    root=pathlib.Path(stage_root)
    seed_dir=pathlib.Path(seed_directory)
    item_data=seed_dir/"item_data.inc"
    if not item_data.is_file() or item_data.is_symlink():
        return {"status":"FRESH_ONE_SPEC_FULL_PINNED_SIMC_ITEM_DATA_PENDING",
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    gear_path=pathlib.Path(fresh_gear["candidate_path"])
    tier_path=pathlib.Path(tier_bridge["candidate_path"])
    need(gear_path.is_file() and not gear_path.is_symlink() and
         tier_path.is_file() and not tier_path.is_symlink() and
         not seed_dir.is_symlink(),
         "V216_ONE_SPEC_SOURCE_PATH_MISSING_OR_UNSAFE")
    gear_bytes=gear_path.read_bytes()
    tier_bytes=tier_path.read_bytes()
    gear=json.loads(gear_bytes)
    tier=json.loads(tier_bytes)
    need(gear.get("schema")==product_gear_db.SCHEMA and
         gear.get("season_build")==build and
         gear.get("no_old_catalog_seed") is True and
         tier.get("schema")==tier_simc_bridge.SCHEMA and
         tier.get("game_build")==build and
         tier.get("season_membership_verified") is False and
         tier.get("environment_ready") is False,
         "V216_ONE_SPEC_SOURCE_BUILD_OR_PROVENANCE_MISMATCH")
    # The SHA is a stage identity, not proof of the file's Git provenance.
    # v251/v231/v229 recheck the immutable Git tree/blob inside execute().
    receipt_path=seed_dir/simc_source.RECEIPT
    need(receipt_path.is_file() and not receipt_path.is_symlink(),
         "V216_ONE_SPEC_SIMC_RECEIPT_REQUIRED")
    source_receipt_bytes=receipt_path.read_bytes()
    try:
        contract=_one_spec_representative_stage_contract(
            root=root,build=build,request=request,
            gear_bytes=gear_bytes,tier_bytes=tier_bytes,
            source_receipt_bytes=source_receipt_bytes,item_data=item_data)
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"FRESH_ONE_SPEC_PHYSICAL_SOURCE_OR_COVERAGE_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    path=root/contract["outputs"]["candidate"]
    def execute():
        source_tier=tier_simc_bridge.select_for_simc(
            candidate=tier,seed_directory=seed_dir,
            cls=request["class"],spec=request["spec"])
        result=simc_representative.find_candidate(
            seed_directory=seed_dir,
            tier_candidate=source_tier["v231_candidate"],
            target_ilevel=request["target_ilevel"],
            season_gear_db=gear,
            **({"weapon_form":request["weapon_form"]}
                if "weapon_form" in request else {}))
        need(result["game_build"]==build and
             result["G"] is None and
             result["environment_ready"] is False,
             "V216_ONE_SPEC_SOURCE_NOT_PROVISIONAL")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(result,ensure_ascii=False,
            sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf8")
    def validate(outputs):
        row=json.loads(outputs["candidate"].read_text(encoding="utf8"))
        return (row.get("schema")==simc_representative.SCHEMA and
                row.get("status")==
                    "SIMC_SOURCE_PHYSICAL_CANDIDATE_NOT_ACTUAL_SEASON_PROOF"
                and row.get("game_build")==build and
                row.get("character",{}).get("class")==request["class"] and
                row.get("character",{}).get("spec")==request["spec"] and
                row.get("character",{}).get("weapon_form")==effective["weapon_form"] and
                row.get("target_ilevel")==request["target_ilevel"] and
                row.get("season_candidate_provider")==
                    "EXPLICIT_SAME_BUILD_WAGO_DB2_V167_CANDIDATES" and
                row.get("season_gear_db_digest_sha256")==
                    simc_source.digest(simc_source.canonical(gear).encode("utf8"))
                and row.get("same_season_membership_not_proven") is True
                and row.get("tier_active_season_membership_not_authenticated") is True
                and row.get("selected_G_source_candidate_not_approved") is True
                and row.get("generic_G_physical_conditions_verified") is True
                and row.get("generic_G_current_season_membership_required") is False
                and type(row.get("selected_non_tier_season_condition_pending_slots"))
                    is list
                and type(row.get(
                    "selected_intrinsic_socket_count_by_slot_source_only")) is dict
                and set(row["selected_intrinsic_socket_count_by_slot_source_only"])==
                    set(row.get("selected_G_slot_ids",{}))
                and all(type(count) is int and 0<=count<=3 for count in
                    row["selected_intrinsic_socket_count_by_slot_source_only"].values())
                and row.get("selected_intrinsic_socket_total_source_only")==sum(
                    row["selected_intrinsic_socket_count_by_slot_source_only"].values())
                and row.get("added_socket_bonus_and_game_permission_not_proven") is True
                and row.get("native_physical_and_static_G_still_required") is True and
                row.get("G") is None and row.get("B") is None
                and row.get("T") is None and
                row.get("native_calls")==0 and
                row.get("environment_ready") is False and
                row.get("receipt_sha256")==simc_source.digest(
                    simc_source.canonical({
                        k:v for k,v in row.items()
                        if k!="receipt_sha256"}).encode("utf8")))
    try:
        staged=stage_engine.execute_stage(
            root=root,**contract,execute=execute,validate=validate)
    except (stage_engine.StageExecutionBlocked,
            tier_simc_bridge.BridgeBlocked,
            simc_representative.SourceRepresentativeBlocked,
            EnvironmentBuildBlocked,ValueError,KeyError,OSError) as exc:
        reason,_,detail=str(exc).partition(":")
        slot_detail, _, coverage_json = detail.partition("|")
        coverage=None
        if coverage_json and reason=="V232_COMMON_SLOT_WITHOUT_SIMC_CANDIDATE":
            try:
                observed=json.loads(coverage_json)
                fields={"db2_plain_neck_count","simc_exact_id_seen",
                    "simc_inventory_mismatch",
                    "simc_class_or_subclass_rejected",
                    "simc_class_mask_rejected","simc_item_set_rejected",
                    "simc_plain_neck_accepted","upstream_neck_total",
                    "upstream_plain_conditional"}
                ring_fields={"db2_plain_ring_count","simc_exact_id_seen",
                    "simc_class_mask_rejected","simc_item_set_rejected",
                    "simc_plain_ring_accepted","selected_ring_count",
                    "upstream_ring_total","upstream_plain_conditional"}
                if (type(observed) is dict and
                    set(observed) in (fields,ring_fields) and
                    all(type(v) is int and 0<=v<=100000 for v in observed.values())):
                    coverage=observed
            except (ValueError,TypeError):
                pass
        # Preserve actionable missing slot without exposing source paths,
        # copying gear from old seasons, or granting a G success.
        slot=(slot_detail if reason in (
            "V232_ORDINARY_SLOT_WITHOUT_SIMC_CANDIDATE",
            "V232_COMMON_SLOT_WITHOUT_SIMC_CANDIDATE")
            and slot_detail in simc_representative.chooser.contracts.SLOT_ORDER
            else None)
        return {"status":"FRESH_ONE_SPEC_PHYSICAL_SOURCE_OR_COVERAGE_PENDING",
                "reason":reason,"missing_slot":slot,
                "neck_candidate_source_coverage":(
                    coverage if slot=="neck" else None),
                "ring_candidate_source_coverage":(
                    coverage if slot in ("finger1","finger2") else None),
                "network_calls_by_stage":0,"native_calls":0,
                "environment_ready":False}
    # v217 checked this source-only file's hash even on receipt reuse.
    # Present just the selected source provenance, NOT a verified G or
    # newly authenticated season-membership verdict.
    observed=json.loads(path.read_text(encoding="utf8"))
    return {"status":"FRESH_ONE_SPEC_SIMC_G_SOURCE_CANDIDATE_PENDING_NATIVE",
            "candidate_path":str(path.resolve()),
            "source_stage":{k:v for k,v in staged.items() if k!="result"},
            "selected_slot_count":len(observed["selected_G_slot_ids"]),
            **({"alternate_representative_scope":contracts.representative_scope_key(
                    request["class"],request["spec"],request["weapon_form"])}
               if "weapon_form" in request else {}),
            "intrinsic_socket_counts_by_selected_slot_source_only":
                dict(observed["selected_intrinsic_socket_count_by_slot_source_only"]),
            "intrinsic_socket_total_source_only":
                observed["selected_intrinsic_socket_total_source_only"],
            "added_socket_bonus_and_game_permission_not_proven":True,
            "source_kinds_by_selected_slot":
                observed["selected_gear_season_source_kinds"],
            "selected_non_tier_source_provenance":
                observed["selected_ordinary_source_provenance"],
            "pending_non_tier_season_source_slots":
                observed["selected_non_tier_season_condition_pending_slots"],
            "explicit_db2_season_matched_non_tier_count":
                observed["selected_non_tier_explicit_db2_match_count"],
            "tier_active_season_membership_not_authenticated":True,
            "G_source_approved":False,
            "generic_G_physical_conditions_verified":
                observed["generic_G_physical_conditions_verified"],
            "generic_G_current_season_membership_required":False,
            "mplus_world_state_pending":(
                observed.get("season_gear_db_mplus_worldstate_pending")
                if "mplus_season_candidate_inclusion" in gear else None),
            "network_calls_by_stage":0,"native_calls":0,
            "season_membership_verified":False,"G":None,
            "environment_ready":False}



def _one_spec_source_G_probe_stage(*, stage_root, build, one_spec,
                                   fresh_gear, tier_bridge,
                                   seed_directory=None, character=None):
    """Same original source Build -> v233 profile, only when asked.

    This is a physical G *measurement input* (not G or an approved
    production user profile). A verified v217 producer can reuse its v232
    output; standalone candidates still require full v233 source replay.
    Seal the small input+receipt with v217;
    never call Native or duplicate the Wago/SimC source downloader.
    """
    if character is None:
        return {"status":"FRESH_G_PROBE_CHARACTER_NOT_REQUESTED",
                "network_calls_by_stage":0,"native_calls":0,
                "G":None,"environment_ready":False}
    if (not one_spec.get("candidate_path") or
            not fresh_gear.get("candidate_path") or
            not tier_bridge.get("candidate_path") or
            seed_directory is None):
        return {"status":"FRESH_G_PROBE_REPRESENTATIVE_SOURCE_PENDING",
                "network_calls_by_stage":0,"native_calls":0,
                "G":None,"environment_ready":False}
    root=pathlib.Path(stage_root)
    seed_dir=pathlib.Path(seed_directory)
    paths=[pathlib.Path(one_spec["candidate_path"]),
           pathlib.Path(fresh_gear["candidate_path"]),
           pathlib.Path(tier_bridge["candidate_path"]),
           seed_dir/simc_source.RECEIPT]
    need(all(p.is_file() and not p.is_symlink() for p in paths)
         and seed_dir.is_dir() and not seed_dir.is_symlink(),
         "V216_G_PROBE_SOURCE_PATH_MISSING_OR_UNSAFE")
    rep_raw,gear_raw,tier_raw,receipt_raw=[p.read_bytes() for p in paths]
    rep=json.loads(rep_raw)
    gear=json.loads(gear_raw)
    tier=json.loads(tier_raw)
    need(rep.get("schema")==simc_representative.SCHEMA
         and rep.get("game_build")==build
         and rep.get("G") is None
         and rep.get("environment_ready") is False
         and rep.get("receipt_sha256")==simc_source.digest(
             simc_source.canonical({k:v for k,v in rep.items()
                 if k!="receipt_sha256"}).encode("utf8"))
         and gear.get("schema")==product_gear_db.SCHEMA
         and gear.get("season_build")==build
         and tier.get("schema")==tier_simc_bridge.SCHEMA
         and tier.get("game_build")==build,
         "V216_G_PROBE_SOURCE_IDENTITY_INVALID")
    # A different character reuses the same v232 source IDs, while its
    # character-specific profile is independently sealed and never overwrites
    # the previous user's measurement input.
    probe_key=digest(canonical({
        "source_candidate_receipt":rep["receipt_sha256"],
        "game_build":build,"character":character}).encode("utf8"))[:16]
    outputs={"input":"source/v257_one_spec_G_probe_"+probe_key+".simc",
             "receipt":"source/v257_one_spec_G_probe_receipt_"+
                       probe_key+".json"}
    code_sha256=_physical_G_stage_code_sha256(probe=True)
    try:
        contract=_immutable_G_derived_stage_contract(root,{
            "stage_id":"fresh-one-spec-physical-G-probe-"+probe_key,
            "stage_version":"v232-v233-source-profile-v3",
            "inputs":{"game_build":build,
                    "candidate_sha256":digest(rep_raw),
                    "gear_sha256":digest(gear_raw),
                    "tier_sha256":digest(tier_raw),
                    "simc_seed_receipt_sha256":digest(receipt_raw),
                    "source_stage_sha256":one_spec.get(
                        "source_stage",{}).get("receipt_sha256"),
                    "character":character,
                    "level_policy":"SIMC_COMPILED_DEFAULT_MAX_LEVEL",
                    "code_sha256":code_sha256},
            "outputs":outputs})
    except (stage_engine.StageExecutionBlocked,EnvironmentBuildBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"FRESH_G_PROBE_SOURCE_OR_CHARACTER_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":0,"native_calls":0,
                "G":None,"environment_ready":False}
    profile_path=root/contract["outputs"]["input"]
    receipt_path=root/contract["outputs"]["receipt"]
    def execute():
        source_stage=one_spec.get("source_stage")
        if source_stage is not None:
            # Never accept a candidate's self-hash or a supplied summary as
            # authority. Reconstruct the exact upstream v217 contract from
            # current bytes and code, check the on-disk COMPLETE receipt,
            # then bind the very bytes that will be serialized.
            request={"class":rep["character"]["class"],
                     "spec":rep["character"]["spec"],
                     "target_ilevel":rep["target_ilevel"]}
            contracts=simc_representative.chooser.contracts
            default=contracts.lookup(request["class"],request["spec"])
            form=rep["character"].get("weapon_form")
            need(default is not None and form in contracts.weapon_forms_for_spec(
                request["class"],request["spec"]),
                "V216_G_PROBE_UPSTREAM_WEAPON_FORM_INVALID")
            if form!=default["weapon_form"]:
                request["weapon_form"]=form
            source_contract=_one_spec_representative_stage_contract(
                root=root,build=build,request=request,gear_bytes=gear_raw,
                tier_bytes=tier_raw,source_receipt_bytes=receipt_raw,
                item_data=seed_dir/"item_data.inc")
            checked=stage_engine.verify_stage(root=root,**source_contract)
            expected=root/source_contract["outputs"]["candidate"]
            need(type(source_stage) is dict and
                 checked["receipt_sha256"]==source_stage.get("receipt_sha256") and
                 paths[0].resolve()==expected.resolve() and
                 expected.read_bytes()==rep_raw,
                 "V216_G_PROBE_UPSTREAM_STAGE_IDENTITY_DRIFT")
            # v231's small set source is not part of the large item hash.
            # Check the exact pinned set blob and receipt; no item parsing.
            seed_doc,_=tier_simc_bridge.simc_tier.read_receipt(seed_dir)
            need(seed_doc["receipt_sha256"]==rep["source_seed_receipt_sha256"] and
                 seed_doc["simc_revision"]==rep["simc_revision"] and
                 seed_doc["simc_generated_build"]==build and
                 source_contract["inputs"]["simc_item_data_sha256"]==
                    rep["item_data_sha256"]==
                    seed_doc["source_files"]["item_data.inc"]["sha256"] and
                 rep["season_gear_db_digest_sha256"]==
                    simc_source.digest(simc_source.canonical(gear).encode("utf8")),
                 "V216_G_PROBE_UPSTREAM_RAW_SOURCE_DRIFT")
            profile,proof=g_probe_profile._render_verified_candidate(
                rep,race=character["race"],level=character.get("level"),
                talents=character.get("talents"))
        else:
            physical=tier_simc_bridge.select_for_simc(
                candidate=tier,seed_directory=seed_dir,
                cls=rep["character"]["class"],
                spec=rep["character"]["spec"])
            profile,proof=g_probe_profile.build(
                source_directory=seed_dir,
                tier_candidate=physical["v231_candidate"],
                representative_candidate=rep,
                race=character["race"],level=character.get("level"),
                talents=character.get("talents"),season_gear_db=gear)
        profile_path.parent.mkdir(parents=True,exist_ok=True)
        profile_path.write_bytes(profile.encode("utf8"))
        receipt_path.write_text(json.dumps(
            proof,sort_keys=True,ensure_ascii=False,indent=2,
            allow_nan=False)+"\n",encoding="utf8")
    def validate(out):
        observed=json.loads(out["receipt"].read_text(encoding="utf8"))
        return (
            observed.get("schema")==g_probe_profile.SCHEMA
            and observed.get("status")==
                "EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED"
            and observed.get("source_candidate_receipt_sha256")==
                rep["receipt_sha256"]
            and observed.get("game_build_declared_by_simc_source")==build
            and observed.get("class")==rep["character"]["class"]
            and observed.get("spec")==rep["character"]["spec"]
            and observed.get("race")==character["race"]
            and observed.get("level")==character.get("level")
            and observed.get("level_mode")==(
                "SIMC_COMPILED_MAX_LEVEL" if character.get("level") is None
                else "EXPLICIT_INTERNAL_OVERRIDE")
            and observed.get("target_ilevel")==rep["target_ilevel"]
            and observed.get("selected_G_slot_ids")==
                rep["selected_G_slot_ids"]
            and observed.get("current_season_membership_certified") is False
            and observed.get("generic_G_physical_conditions_verified")==
                rep.get("generic_G_physical_conditions_verified",False)
            and observed.get("generic_G_current_season_membership_required")
                is False
            and observed.get("G") is None
            and observed.get("environment_ready") is False
            and observed.get("native_calls")==0
            and observed.get("physical_profile_sha256")==
                digest(out["input"].read_bytes())
            and observed.get("receipt_sha256")==simc_source.digest(
                simc_source.canonical({k:v for k,v in observed.items()
                    if k!="receipt_sha256"}).encode("utf8")))
    try:
        stage=stage_engine.execute_stage(
            root=root,**contract,execute=execute,validate=validate)
    except (stage_engine.StageExecutionBlocked,
            tier_simc_bridge.BridgeBlocked,
            simc_representative.SourceRepresentativeBlocked,
            g_probe_profile.ProbeBlocked,ValueError,KeyError,
            TypeError,OSError) as exc:
        # A source-only proposal can fail without blocking a verified core
        # season environment or making up an exact G.
        return {"status":"FRESH_G_PROBE_SOURCE_OR_CHARACTER_PENDING",
                "reason":str(exc).split(":",1)[0],
                "network_calls_by_stage":0,"native_calls":0,
                "G":None,"environment_ready":False}
    proof=json.loads(receipt_path.read_text(encoding="utf8"))
    return {"status":"FRESH_ONE_SPEC_PHYSICAL_G_PROFILE_PREPARED_NATIVE_PENDING",
            "profile_path":str(profile_path.resolve()),
            "profile_receipt_path":str(receipt_path.resolve()),
            "physical_profile_sha256":proof["physical_profile_sha256"],
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "level_mode":proof["level_mode"],
            "native_calls":0,"network_calls_by_stage":0,
            "generic_G_physical_conditions_verified":
                proof["generic_G_physical_conditions_verified"],
            "generic_G_current_season_membership_required":False,
            "G":None,"environment_ready":False,
            "season_membership_verified":False}


def _simc_source_collection_context(*, requested_event, previous_game_build):
    """Keep the actual game event separate from local acquisition history.

    'cold_start' is a v229 source collection compatibility mode, NOT an
    expansion or proof that the game lacks a previous build. No history
    must not force discovery of a former build or old season statistics.
    """
    need(requested_event in ("season_change","expansion_change","mid_patch"),
         "V216_GAME_EVENT_INVALID")
    need(previous_game_build is None or (
        type(previous_game_build) is str and
        simc_source.BUILD.fullmatch(previous_game_build) is not None),
        "V216_PREVIOUS_GAME_BUILD_RECORD_INVALID")
    unknown=previous_game_build is None
    source_mode=("cold_start" if unknown and requested_event in (
        "season_change","expansion_change") else requested_event)
    return {"requested_game_event":requested_event,
            "source_collection_mode":source_mode,
            "previous_build_record_status":("NOT_RECORDED" if unknown
                                            else "RECORDED"),
            "previous_game_build":previous_game_build,
            "previous_game_build_is_not_a_season_proof":True}


def _original_v163_enchant_expansion_id(linked):
    """Reuse v163's authenticated outward source_scope, not its inner JSON.

    The sealed v163 candidate file stores auto_source_scope internally, but
    _join_authenticated_season_source exposes that exact validated scope as
    source_scope. v190 already consumes that external key. No guessed ID.
    """
    scope=linked.get("source_scope") if type(linked) is dict else None
    return scope.get("expansion_id") if type(scope) is dict else None


def _collect_consumable_relation_from_existing_temp_source(*,stage_root,build,
        consumables,pinned_generated,compiler_source,full_simc_item_source,
        transport=None):
    """v281 needs temporary_enchant.inc, not the entire optional v275 bundle.

    Use original v229 bytes for new stages. Keep legacy v275-bound v281
    receipts reusable; on a fingerprint mismatch alone, try the other
    actual authenticated upstream receipt, never bypass v217 validation.
    No alternate output, new collector, or duplicate SpellEffect fetch.
    """
    root=pathlib.Path(stage_root).resolve()
    args={"stage_root":root,"build":build,"consumables":consumables,
          "full_simc_item_source":full_simc_item_source,"transport":transport}
    def collect(owner):
        # v281's historical internal fingerprint field is named
        # v275_receipt; it contains the actual supplied source receipt SHA,
        # not a claim that v275 owned the v229 original bytes.
        return consumable_simc_relation.collect(**args,compiler_source=owner)
    full=compiler_source or {}
    full_available=(full.get("source_dir") and
        (full.get("source_stage") or {}).get("status") in
            consumable_simc_relation.STAGED)
    corrected=((consumables or {}).get("source_stage",{}).get("stage_id")==
               "fresh-consumable-item-use-spell-source-other")
    sid=("fresh-consumable-simc-spell-effect-source-other" if corrected
         else "fresh-consumable-simc-spell-effect-source")
    # Existing v275-bound receipts keep the original fast path.
    legacy=None
    if full_available and (root/".stage_receipts"/(sid+".json")).is_file():
        legacy=collect(full)
        if legacy.get("reason")!="STAGE_INPUT_FINGERPRINT_MISMATCH":
            return legacy
    pinned=pinned_generated or {}
    stage=pinned.get("source_stage") or {}
    if stage.get("status") not in consumable_simc_relation.STAGED:
        # Do not repeat a rejected legacy attempt when neither source can
        # reproduce the existing stage identity.
        if legacy is not None:
            return legacy
        return collect(full) if full_available else consumable_simc_relation.pending(
            "V281_ORIGINAL_TEMP_ENCHANT_SOURCE_PENDING")
    try:
        source_id="fresh-v229-pinned-simc-generated"
        rel="source/v229_pinned_generated/"
        outputs={name:rel+name for name in
                 ("temporary_enchant.inc",simc_source.RECEIPT)}
        paths,receipt_path=stage_engine._safe_paths(root,source_id,outputs)
        receipt=stage_engine._read_receipt(receipt_path)
        need(stage.get("stage_id")==source_id
             and receipt.get("stage_id")==source_id
             and receipt.get("status")=="COMPLETE"
             and receipt.get("stage_version")=="source-three-small-files-no-native-v1"
             and receipt.get("receipt_sha256")==stage.get("receipt_sha256")
             and all(receipt.get("output_paths",{}).get(k)==v
                     for k,v in outputs.items()),
             "V906_ORIGINAL_TEMP_STAGE_IDENTITY_DRIFT")
        actual,_=stage_engine._snapshot(paths)
        need(all(receipt["outputs"].get(k)==v for k,v in actual.items()),
             "V906_ORIGINAL_TEMP_STAGE_OUTPUT_DRIFT")
        doc=json.loads(paths[simc_source.RECEIPT][1].read_text("utf8"))
        meta=doc.get("source_files",{}).get("temporary_enchant.inc",{})
        need(doc.get("schema")==simc_source.SCHEMA
             and doc.get("simc_generated_build")==build
             and type(doc.get("simc_revision")) is str
             and simc_source.REV.fullmatch(doc["simc_revision"])
             and doc.get("provenance_tree_blob_authenticated") is True
             and doc.get("receipt_sha256")==pinned.get("simc_receipt_sha256")
             and doc["receipt_sha256"]==simc_source.digest(
                 simc_source.canonical({k:v for k,v in doc.items()
                     if k!="receipt_sha256"}).encode("utf8"))
             and meta.get("source_build")==build
             and meta.get("sha256")==actual["temporary_enchant.inc"]["sha256"],
             "V906_ORIGINAL_TEMP_SOURCE_BUILD_OR_SHA_DRIFT")
        direct={"source_dir":str(paths["temporary_enchant.inc"][1].parent),
                "source_stage":stage}
    except (EnvironmentBuildBlocked,stage_engine.StageExecutionBlocked,
            OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        return consumable_simc_relation.pending(str(exc).split(":",1)[0])
    return collect(direct)


def _reuse_complete_wago_snapshot(*,root,outputs,validate):
    """Reuse original immutable v161 bytes after existing scope validation.

    Keep the sealed original fingerprint for raw same-build acquisition;
    verify actual output hashes and the existing downloader receipt contract.
    The generic v217 behavior, interrupted stages and all derived producers
    remain unchanged.
    """
    try:
        sid="fresh-wago-db2"
        version="v161-normal-collector-1"
        paths,receipt_path=stage_engine._safe_paths(root,sid,outputs)
        prior=stage_engine._read_receipt(receipt_path)
        fingerprint=prior.get("input_fingerprint")
        if (prior.get("status")!="COMPLETE" or type(fingerprint) is not str
                or not season_budget_contract.SHA.fullmatch(fingerprint)):
            return None
        stage_engine._check_identity(prior,sid,version,fingerprint,paths)
        total=stage_engine._verify_outputs(prior,paths)
        if validate({k:p for k,(_,p) in paths.items()}) is not True:
            return None
        return stage_engine._summary(prior,"REUSED_VERIFIED",False,False,0,total)
    except (OSError,ValueError,TypeError,KeyError):
        return None


def collect_wago_new_season_source(*, sessions_root, expected_game_build,
                                   fetch=None, credentials=None,
                                   discovery_transport=None,
                                   tier_transport=None,
                                   bonus_transport=None,
                                   gear_transport=None,
                                   item_effect_transport=None,
                                   spell_effect_transport=None,
                                   spell_equipped_transport=None,
                                   permanent_enchant_quality_transport=None,
                                   simc_seed_directory=None,
                                   simc_revision=None,
                                   previous_game_build=None,
                                   simc_season_event="season_change",
                                   simc_transport=None,
                                   representative_request=None,
                                   simc_revision_hint=None,
                                   g_probe_character=None,
                                   gem_enchant_transport=None,
                                   simc_compiler_transport=None,
                                   auto_four_stat_gems=False,
                                   myth_target_source_only=False,
                                   embellishment_transport=None, stage_observer=None,
                                   installed_common_source_reuse=False):
    """First real normal-source acquisition inside the SAME Environment Build.

    Explicit build is only a request identity, not independent season or tier
    proof. Use original v161 Wago collector and v217 receipt stage. Neither
    existing season references, sessions nor optimizer caches are inputs.
    Missing other independent sources must not be marked READY or installed.
    """
    notify=stage_observer if stage_observer is not None else lambda phase: None
    need(type(expected_game_build) is str and
         re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",
                      expected_game_build) is not None,
         "V216_EXPLICIT_NEW_SEASON_BUILD_REQUIRED")
    # Validate a requested specialization before collecting expensive DB2.
    if representative_request is not None:
        need(type(representative_request) is dict and
             set(representative_request) in (
                 {"class","spec","target_ilevel"},
                 {"class","spec","target_ilevel","weapon_form"}) and
             type(representative_request["class"]) is str and
             type(representative_request["spec"]) is str and
             type(representative_request["target_ilevel"]) is int and
             1<=representative_request["target_ilevel"]<=1000 and
             ("weapon_form" not in representative_request or
              type(representative_request["weapon_form"]) is str) and
             simc_representative.chooser.contracts.resolve_weapon_contract(
                representative_request["class"],
                representative_request["spec"],
                representative_request.get("weapon_form")) is not None,
             "V216_ONE_SPEC_26_DPS_REQUEST_REQUIRED")
    if g_probe_character is not None:
        need(representative_request is not None and
             type(g_probe_character) is dict and
             set(g_probe_character) in (
                 {"race"},{"race","talents"},
                 {"race","level"},{"race","level","talents"}) and
             type(g_probe_character.get("race")) is str and
             g_probe_profile.RACE.fullmatch(g_probe_character["race"])
                 is not None and
             ("level" not in g_probe_character or
              type(g_probe_character["level"]) is int and
              1<=g_probe_character["level"]<=100) and
             (g_probe_character.get("talents") is None or
              type(g_probe_character["talents"]) is str and
              g_probe_profile.TALENTS.fullmatch(
                  g_probe_character["talents"]) is not None),
             "V216_G_PROBE_CHARACTER_CONTEXT_INVALID")
        allowed=simc_representative.chooser.contracts.lookup(
            representative_request["class"],representative_request["spec"]
        )["allowed_races"]
        need(allowed is None or g_probe_character["race"] in allowed,
             "V216_G_PROBE_RACE_NOT_ALLOWED")
    need(not (simc_revision is not None and
              simc_revision_hint is not None),
         "V216_DUPLICATE_SIMC_REVISION_SOURCES")
    if simc_revision_hint is not None:
        need(type(simc_revision_hint) is str and
             re.fullmatch(r"[a-f0-9]{7,12}|[a-f0-9]{40}",
                          simc_revision_hint) is not None,
             "V216_SOURCE_REVISION_HINT_INVALID")
    supplied=pathlib.Path(sessions_root).expanduser()
    need(not supplied.is_symlink(),
         "V216_SEASON_SOURCE_SESSION_ROOT_SYMLINK_BLOCKED")
    root=supplied.resolve()
    root.mkdir(parents=True,exist_ok=True)
    workspace=root/"_fresh_season_sources"
    need(not workspace.is_symlink(),
         "V216_FRESH_SOURCE_WORKSPACE_SYMLINK_BLOCKED")
    workspace.mkdir(exist_ok=True)
    stage_root=workspace/("wago_"+expected_game_build)
    need(not stage_root.is_symlink(),
         "V216_FRESH_SOURCE_BUILD_SYMLINK_BLOCKED")
    stage_root.mkdir(exist_ok=True)
    need(type(installed_common_source_reuse) is bool,
         "V216_INSTALLED_COMMON_SOURCE_REUSE_BOOL_REQUIRED")
    # Authenticated Blizzard/WCL discovery is attempted BEFORE the large
    # Wago snapshot whenever both credential pairs are configured.
    # Missing credentials do not imply an empty season or block raw Wago.
    if credentials is None:
        credentials={k:os.environ.get(k,"") for k in discovery_stage.FIELDS}
    notify("DISCOVER_SEASON")
    try:
        discovered=(discovery_stage.reuse_complete(
            stage_root=stage_root,expected_game_build=expected_game_build)
            if installed_common_source_reuse else None)
        common_discovery_reused=discovered is not None
        if discovered is None:
            discovered=discovery_stage.collect(
                stage_root=stage_root,expected_game_build=expected_game_build,
                credentials=credentials,transport=discovery_transport)
    except discovery_stage.DiscoveryBlocked as exc:
        raise EnvironmentBuildBlocked(str(exc).split(":",1)[0]) from exc
    except TimeoutError as exc:
        # Retain the first failed source owner without leaking credentials.
        # Existing v155/v217 receipts and data remain untouched.
        raise EnvironmentBuildBlocked(
            "V216_AUTHENTICATED_SEASON_DISCOVERY_TIMEOUT") from exc
    notify("WAGO_SOURCE")
    output_dir=stage_root/"wago"
    need(not output_dir.is_symlink(),
         "V216_FRESH_SOURCE_OUTPUT_SYMLINK_BLOCKED")
    outputs={"receipt":"wago/receipt.json"}
    outputs.update({t:"wago/"+t+".csv" for t in wago_snapshot.TABLES})
    # Fetch identity depends on collector and stage implementation only.
    # A v216 UI/profile change must not invalidate unchanged DB2 bytes.
    code=stage_engine.module_dependency_fingerprint(
        [pathlib.Path(wago_snapshot.__file__),
         pathlib.Path(stage_engine.__file__)])
    def execute():
        opts={"build":expected_game_build,"make_archive":False}
        if fetch is not None:
            opts["fetch"]=fetch
        wago_snapshot.snapshot(output_dir,**opts)
    def validate(_paths):
        # v217 streams all declared bytes and seals their SHA exactly once
        # per run; defer cross-table SHA equality to its sealed output record
        # instead of reading hundreds of MB a second time here.
        receipt=json.loads((output_dir/"receipt.json").read_text("utf8"))
        entries=receipt.get("tables",{})
        return (receipt.get("schema")==
                "v161_wago_zero_seed_csv_snapshot_v1" and
                receipt.get("status")==
                "ALL_CSV_DOWNLOADED_NOT_YET_INTERPRETED" and
                receipt.get("build")==expected_game_build and
                receipt.get("locale")=="enUS" and
                receipt.get("simc_native_calls")==0 and
                receipt.get("legacy_item_ids_imported") is False and
                isinstance(receipt.get("fetched_at_utc"),str) and
                set(entries)==set(wago_snapshot.TABLES) and
                all(isinstance(entries[t],dict) and
                    entries[t].get("source_url") ==
                        ("https://wago.tools/db2/"+t+"/csv?"+
                         wago_snapshot.urlencode({
                             "build":expected_game_build,"locale":"enUS"}))
                    and entries[t].get("bytes") ==
                        (output_dir/(t+".csv")).stat().st_size
                    for t in wago_snapshot.TABLES) and
                receipt.get("total_csv_bytes") ==
                    sum(entries[t]["bytes"] for t in wago_snapshot.TABLES))
    try:
        stage=(_reuse_complete_wago_snapshot(root=stage_root,
                    outputs=outputs,validate=validate)
               if installed_common_source_reuse else None)
        common_wago_reused=stage is not None
        if stage is None:
            stage=stage_engine.execute_stage(
                root=stage_root,stage_id="fresh-wago-db2",
                stage_version="v161-normal-collector-1",
                inputs={"game_build":expected_game_build,"locale":"enUS",
                        "tables":list(wago_snapshot.TABLES),
                        "source":"https://wago.tools/db2",
                        "code_sha256":code["sha256"]},
                outputs=outputs,execute=execute,validate=validate)
    except stage_engine.StageExecutionBlocked as exc:
        raise EnvironmentBuildBlocked(
            "V216_FRESH_WAGO_STAGE_BLOCKED:"+str(exc)) from exc
    except TimeoutError as exc:
        # No second download or changed v161/v217 fingerprint: next receipt
        # can distinguish Wago source transport from authenticated discovery.
        raise EnvironmentBuildBlocked(
            "V216_FRESH_WAGO_SOURCE_TIMEOUT") from exc
    except (OSError,ValueError) as exc:
        # Wago returns status/transport/size errors before all ten tables
        # are sealed. Report a stable, safe source error instead of exposing
        # transport internals through the generic web 409. The original
        # v217 RUNNING receipt remains recoverable on the next attempt.
        code=("V216_FRESH_WAGO_SOURCE_SIZE_LIMIT"
              if str(exc)=="CSV_DOWNLOAD_LIMIT_EXCEEDED"
              else "V216_FRESH_WAGO_SOURCE_FETCH_UNAVAILABLE")
        raise EnvironmentBuildBlocked(code) from exc
    # Cross-check the original downloader's per-table SHA with the hashes
    # actually sealed by v217. No extra full CSV read.
    receipts=stage_root/".stage_receipts"/"fresh-wago-db2.json"
    stage_doc=json.loads(receipts.read_text(encoding="utf8"))
    source_doc=json.loads((output_dir/"receipt.json").read_text(encoding="utf8"))
    need(all(
        stage_doc["outputs"][table]["sha256"] ==
            source_doc["tables"][table]["sha256"] and
        stage_doc["outputs"][table]["size"] ==
            source_doc["tables"][table]["bytes"]
        for table in wago_snapshot.TABLES),
        "V216_WAGO_SOURCE_AND_STAGE_SHA_MISMATCH")
    getattr(notify,"evidence",lambda phase,status:None)(
        "WAGO_SOURCE","REUSED" if stage["status"] in (
            "REUSED_VERIFIED","RECOVERED_VERIFIED") else "VERIFIED")
    # Reuse the source authentication already performed by v217; no second
    # whole-file SHA pass in v163 or v190. Eligibility checks remain distinct.
    verified_wago_tables={t:{"sha256":stage_doc["outputs"][t]["sha256"],
                             "bytes":stage_doc["outputs"][t]["size"]}
                          for t in wago_snapshot.TABLES}
    # Optional forensic fallback only: SimC's measured rating is the
    # preferred numerical owner. Do not download another DB2 table during
    # every ordinary season Build when the raw enchant-point rows are not
    # needed. Existing sealed CSV remains readable by the local preflight.
    # Fetch the existing one CSV only for the requested four-stat default.
    # An injected collector must never silently mix in a live Wago source.
    need(type(auto_four_stat_gems) is bool,
         "V216_FOUR_STAT_SOURCE_REQUEST_BOOL_REQUIRED")
    if gem_enchant_transport is None and (
            fetch is not None or not auto_four_stat_gems):
        gem_enchant_csv={
            "status":("GEM_ENCHANT_INJECTED_TRANSPORT_PENDING"
                      if fetch is not None else
                      "GEM_ENCHANT_OPTIONAL_DBC_SOURCE_NOT_REQUESTED"),
            "candidate_path":None,"network_calls_by_stage":0,
            "J":None,"native_calls":0,"environment_ready":False}
    else:
        gem_enchant_csv=gem_enchant_stage.collect(
            stage_root=stage_root,build=expected_game_build,
            transport=gem_enchant_transport)
    notify("JOIN_SEASON_SOURCE")
    linked=_join_authenticated_season_source(
        stage_root=stage_root,output_dir=output_dir,
        expected_game_build=expected_game_build,
        discovered=discovered,
        wago_stage_receipt=stage["receipt_sha256"],
        verified_tables=verified_wago_tables,
        **({"reuse_sealed_scope":True}
           if installed_common_source_reuse and common_discovery_reused and common_wago_reused else {}))
    # Season default target discovery only needs the already authenticated
    # active raid + same-build v161 CSV receipt. Do not spend extra tier,
    # SimC source, effect, gem, profile or Native work before a target ilvl
    # can be chosen. A subsequent normal Build REUSES original v217 receipts.
    need(type(myth_target_source_only) is bool,
         "V216_MYTH_TARGET_SOURCE_ONLY_FLAG_INVALID")
    if myth_target_source_only:
        return {
            "schema":"v216_myth_target_preprofile_source_v1",
            "expected_game_build":expected_game_build,
            "snapshot_receipt_path":str((output_dir/"receipt.json").resolve()),
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "season_join":linked,
            "network_calls_by_stage":(
                (len(wago_snapshot.TABLES) if stage["executed"] else 0)
                +discovered["network_calls_by_stage"]),
            "native_calls":0,"environment_ready":False,
            "environment_installed":False,
            "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
            "no_new_season_target_ilevel_assumed":True}
    # A caller-injected Wago transport cannot be mixed with a LIVE effect
    # relation unless its exact same-build transport is explicitly supplied.
    # Production with the ordinary v161 collector uses the live URL.
    if fetch is not None and gear_transport is None:
        fresh_gear={"status":"FRESH_GEAR_INJECTED_SOURCE_EFFECT_TRANSPORT_PENDING",
                    "candidate_path":None,"network_calls_by_stage":0,
                    "season_representative_verified":False}
    else:
        fresh_gear=_fresh_ordinary_gear_source_stage(
            stage_root=stage_root,wago_folder=output_dir,
            build=expected_game_build,linked=linked,transport=gear_transport,
            include_delve=(fetch is None and gear_transport is None))
    notify("TIER_SOURCE")
    fresh_tier=_db2_first_tier_stage(
        stage_root=stage_root,wago_folder=output_dir,
        build=expected_game_build,linked=linked,
        wago_receipt_sha256=stage["receipt_sha256"],
        transport=tier_transport)
    # Optional live role metadata does not mix fixture/injected transports
    # or make the numeric environment dependent on an extra DB2 table.
    role_review=(refresh_trinket_loot_spec_sources(
        stage_root=stage_root,build=expected_game_build)
        if (fetch is None and gear_transport is None and tier_transport is None
            and fresh_gear.get("candidate_path") and fresh_tier.get("candidate_path"))
        else {"status":"TRINKET_LOOT_SPEC_SOURCE_NOT_REQUESTED",
              "network_calls_by_stage":0,"native_calls":0})
    tier_bonus=_raid_correlated_tier_stage(
        stage_root=stage_root,build=expected_game_build,
        linked=linked,fresh_tier=fresh_tier,transport=bonus_transport)
    bonus_review=(_review_selectable_bonus_effects(
        stage_root=stage_root,build=expected_game_build,gear=fresh_gear)
        if fetch is None and gear_transport is None and bonus_transport is None
        else {"status":"BONUS_EFFECT_INJECTED_SOURCE_NOT_REQUESTED",
              "network_calls_by_stage":0,"native_calls":0})
    tier_bridge=_physical_tier_to_simc_candidate(
        stage_root=stage_root,fresh_tier=fresh_tier,tier_bonus=tier_bonus)
    notify("SIMC_SOURCE")
    resolved_simc=_resolve_one_spec_simc_commit_stage(
        stage_root=stage_root,build=expected_game_build,
        gear=fresh_gear,tier=tier_bridge,
        revision_hint=simc_revision_hint,transport=simc_transport)
    pinned_revision=simc_revision or resolved_simc.get("simc_revision")
    need(not (simc_seed_directory is not None and pinned_revision is not None),
         "V216_DUPLICATE_PINNED_SIMC_SOURCE_INPUTS")
    # Game event and local history are independent. v229's legacy
    # 'cold_start' is only a source-collection mode when no prior build is
    # *recorded*; this is equally possible on a new season/expansion.
    source_context=_simc_source_collection_context(
        requested_event=simc_season_event,
        previous_game_build=previous_game_build)
    effective_source_event=source_context["source_collection_mode"]
    pinned_simc=_collect_first_party_simc_seed_stage(
        stage_root=stage_root,build=expected_game_build,
        revision=pinned_revision,
        previous_game_build=previous_game_build,
        season_event=effective_source_event,transport=simc_transport)
    effective_seed=simc_seed_directory or pinned_simc.get("source_dir")
    first_party=_verified_first_party_tier_options_stage(
        stage_root=stage_root,tier_bridge=tier_bridge,
        simc_seed_directory=effective_seed)
    # The existing active-raid tier selection AND first-party 13x5 SimC
    # match are already sealed; reuse them as a representative source rather
    # than re-identifying/re-certifying the tier in a separate engine.
    selected_tier=_reuse_existing_tier_source_stage(
        build=expected_game_build,tier_bridge=tier_bridge,
        first_party=first_party,request=representative_request)
    # Preserve the v251 CANDIDATE status while deriving the original v191
    # physical tier input from the already sealed Wago Item/ItemSparse bytes.
    # This costs one pair of CSV scans on a new build, zero on v217 reuse.
    try:
        compiler_tier=compiler_tier_source.collect(
            stage_root=stage_root,wago_folder=output_dir,
            build=expected_game_build,tier_bridge=tier_bridge,
            first_party=first_party,selected_tier=selected_tier,
            verified_wago_tables=verified_wago_tables)
    except compiler_tier_source.TierCompilerSourceBlocked as exc:
        raise EnvironmentBuildBlocked(str(exc).split(":",1)[0]) from exc
    # Optional seasonal consumables join reuses exactly the existing Wago
    # snapshot and the pinned v229 revision; missing evidence stays PENDING.
    # Injected snapshot tests must supply an explicit SimC transport and
    # never fall through into the public network.
    notify("CONSUMABLE_SOURCE")
    if fetch is not None and simc_transport is None:
        fresh_consumables={
            "status":"FRESH_CONSUMABLE_INJECTED_TRANSPORT_PENDING",
            "candidate_path":None,"network_calls_by_stage":0,
            "native_calls":0,"J":None,"F":None,"O":None,
            "environment_ready":False}
    else:
        fresh_consumables=_fresh_consumable_item_source_stage(
            stage_root=stage_root,wago_folder=output_dir,
            build=expected_game_build,linked=linked,
            pinned_simc=pinned_simc,transport=simc_transport,
            verified_tables=verified_wago_tables)
    # Reuse the sealed v254 ItemXItemEffect: fetch only the missing DB2
    # ItemEffect source. This is still unadmitted F/O provenance, not READY.
    if fetch is not None and item_effect_transport is None:
        fresh_item_spell=item_spell_bridge.pending(
            "V280_INJECTED_ITEM_EFFECT_TRANSPORT_NOT_SUPPLIED")
    else:
        fresh_item_spell=item_spell_bridge.collect(
            stage_root=stage_root,build=expected_game_build,
            fresh_gear=fresh_gear,consumables=fresh_consumables,
            transport=item_effect_transport)
    # v680: the original v280 already fetched the same-build Wago ItemEffect
    # data. Extend its Wago FK join to food/potion with Native0 and HTTP0.
    fresh_optional_food_effects=(
        item_spell_bridge.collect_optional_food_potion_from_existing(
            stage_root=stage_root,build=expected_game_build,
            fresh_gear=fresh_gear,consumables=fresh_consumables,
            item_effect_stage=fresh_item_spell))
    # Reuse the v229 generated gem/temp bytes and v189 unique_gear bytes;
    # only still-missing first-party v211/permanent files are fetched.
    # When upstream v189 is pending (e.g. injected CSV without exact SimC
    # transport), avoid implicit public requests or invented source proofs.
    try:
        if simc_transport is not None and simc_compiler_transport is None:
            # A fixture transports ONLY the original v229/v189 URL set.
            # Do not silently expand its contract or fall through to LIVE
            # GitHub for v275. Production (no injection) still auto-fetches.
            pinned_classifier=pinned_compiler_source.pending(
                "V275_INJECTED_SIMC_COMPILER_TRANSPORT_NOT_SUPPLIED")
        else:
            pinned_classifier=pinned_compiler_source.collect(
                stage_root=stage_root,build=expected_game_build,
                pinned_simc=pinned_simc,consumables=fresh_consumables,
                transport=simc_compiler_transport)
    except pinned_compiler_source.SimCCompilerInputBlocked as exc:
        raise EnvironmentBuildBlocked(str(exc).split(":",1)[0]) from exc
    full_seed={"status":"FRESH_FULL_SIMC_NOT_REQUESTED",
               "source_dir":None,"network_calls_by_stage":0,"native_calls":0}
    if (representative_request is not None and
            pinned_simc.get("source_dir") and
            fresh_gear.get("candidate_path") and
            tier_bridge.get("candidate_path")):
        full_seed=_lazy_full_pinned_simc_item_stage(
            stage_root=stage_root,build=expected_game_build,
            small_seed_dir=pinned_simc["source_dir"],
            gear_candidate=fresh_gear,tier_bridge=tier_bridge,
            request=representative_request,transport=simc_transport)
    # Same normal Build: exact SpellEffect 54 -> SimC temporary enchant ID
    # and exact Flask DBC item candidate, without F/O or UI promotion.
    if fetch is not None and spell_effect_transport is None:
        simc_consumable_relation=consumable_simc_relation.pending(
            "V281_INJECTED_SPELL_EFFECT_TRANSPORT_NOT_SUPPLIED")
    else:
        simc_consumable_relation=_collect_consumable_relation_from_existing_temp_source(
            stage_root=stage_root,build=expected_game_build,
            consumables=fresh_item_spell,pinned_generated=pinned_simc,
            compiler_source=pinned_classifier,full_simc_item_source=full_seed,
            transport=spell_effect_transport)
    # Source-only, OPTIONAL permanent-enchant ItemID → Wago crafting quality
    # → exact SimC enchant ID. Reuses sealed v161/v254/v280/v281/v275 inputs.
    # Only CraftingDataEnchantQuality is missing from the existing DB2 stages;
    # its independent v217 receipt is keyed by game build (not SimC revision).
    # Do not run a surprise LIVE fetch with caller-injected DB2 transports.
    notify("ENCHANT_EMBELLISHMENT_SOURCE")
    if fetch is not None and permanent_enchant_quality_transport is None:
        permanent_source=permanent_enchant_source.pending(
            "V583_INJECTED_QUALITY_TRANSPORT_NOT_SUPPLIED")
    else:
        permanent_source=permanent_enchant_source.collect(
            stage_root=stage_root,build=expected_game_build,
            expansion_id=_original_v163_enchant_expansion_id(linked),
            wago_stage=stage,fresh_gear=fresh_gear,
            item_spells=fresh_item_spell,simc_effects=simc_consumable_relation,
            pinned_simc=pinned_classifier,
            transport=permanent_enchant_quality_transport)
    # Optional source stage; injected collectors never silently use LIVE.
    if (embellishment_transport is None and any(x is not None for x in
            (fetch,simc_transport,bonus_transport,spell_effect_transport,
             simc_compiler_transport))):
        embellishments=embellishment_source.pending("EMBELLISHMENT_INJECTED_TRANSPORT_PENDING")
    else:
        embellishments=_fresh_embellishment_source(stage_root=stage_root,
            build=expected_game_build,expansion_id=_original_v163_enchant_expansion_id(linked),
            wago_stage=stage,spell_stage=simc_consumable_relation.get("source_stage"),
            simc_stage=pinned_simc.get("source_stage"),transport=embellishment_transport)
    # Same-build source class/inventory masks for exact SimC-linked oils.
    # No item/weapon approval and no calls when upstream remains PENDING.
    if fetch is not None and spell_equipped_transport is None:
        weapon_source=consumable_weapon_source.pending(
            "V285_INJECTED_WEAPON_TRANSPORT_NOT_SUPPLIED")
    else:
        weapon_source=consumable_weapon_source.collect(
            stage_root=stage_root,build=expected_game_build,
            consumables=simc_consumable_relation,
            transport=spell_equipped_transport)
    notify("REPRESENTATIVE_GEAR")
    one_spec=_one_spec_ordinary_simc_stage(
        stage_root=stage_root,build=expected_game_build,
        fresh_gear=fresh_gear,tier_bridge=tier_bridge,
        seed_directory=full_seed.get("source_dir") or effective_seed,
        request=representative_request)
    # Preserve the difference between a selected, provenance-backed tier and
    # still-unmeasured G. This doesn't modify the v232 source-stage artifact.
    if selected_tier.get("selected_for_request") is not None:
        one_spec["tier_selected_from_existing_source_evidence"]=(
            selected_tier["selected_for_request"])
    # SimC player_t::default_level == MAX_LEVEL for the matched binary.
    # A source-only G probe does not hardcode expansion/game cap or add
    # user-level conditions. Explicit levels remain internal test overrides.
    physical_probe=_one_spec_source_G_probe_stage(
        stage_root=stage_root,build=expected_game_build,
        one_spec=one_spec,fresh_gear=fresh_gear,tier_bridge=tier_bridge,
        seed_directory=full_seed.get("source_dir") or effective_seed,
        character=g_probe_character)
    return {
        "schema":"v216_fresh_source_stage_v1",
        "status":"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
        "expected_game_build":expected_game_build,
        "source":"https://wago.tools/db2",
        "fetched_at_utc":source_doc["fetched_at_utc"],
        "snapshot_receipt_path":str((output_dir/"receipt.json").resolve()),
        "source_stage":{k:v for k,v in stage.items() if k!="result"},
        "season_discovery":discovered,
        "season_join":linked,
        "fresh_ordinary_gear":fresh_gear,
        "fresh_one_spec_simc_representative":one_spec,
        "fresh_one_spec_physical_G_probe":physical_probe,
        "fresh_food_potion_item_sources":fresh_consumables,
        "fresh_optional_food_potion_wago_effects":fresh_optional_food_effects,
        "fresh_consumable_item_spell_source":fresh_item_spell,
        "fresh_consumable_simc_effect_relation":simc_consumable_relation,
        "fresh_permanent_enchant_item_source":permanent_source,
        "fresh_embellishment_recipe_source":embellishments,
        "fresh_consumable_weapon_source":weapon_source,
        "fresh_gem_enchant_raw_source":gem_enchant_csv,
        "fresh_one_spec_character_level_policy":
            "SIMC_COMPILED_DEFAULT_MAX_LEVEL",
        "fresh_tier":fresh_tier,
        "fresh_tier_raid_bonus_corroboration":tier_bonus,
        "fresh_selectable_bonus_effect_review":bonus_review,
        "fresh_trinket_loot_spec_source":role_review,
        "fresh_tier_simc_candidate_bridge":tier_bridge,
        "fresh_tier_first_party_simc_options":first_party,
        "fresh_tier_selected_from_existing_evidence":selected_tier,
        "fresh_compiler_tier_source":compiler_tier,
        "fresh_pinned_first_party_simc_source":pinned_simc,
        "fresh_pinned_v211_source":pinned_classifier,
        "fresh_pinned_simc_commit_resolution":resolved_simc,
        "simc_source_event":effective_source_event,
        "simc_source_collection_context":source_context,
        "fresh_lazy_full_pinned_simc_item_source":full_seed,
        "tier_discovery_mode":"DB2_FIRST_NO_PUBLISHER_NAME_LOOKUP",
        **({"installed_common_source_prefix_reuse":{
            "discovery":common_discovery_reused,"wago":common_wago_reused,
            "season_scope":linked.get("installed_common_scope_reused") is True}}
            if installed_common_source_reuse else {}),
        "network_calls_by_stage":(len(wago_snapshot.TABLES)
            if stage["executed"] else 0)+discovered["network_calls_by_stage"]+
            fresh_gear["network_calls_by_stage"]+
            fresh_tier["network_calls_by_stage"]+
            tier_bonus["network_calls_by_stage"]+
            bonus_review["network_calls_by_stage"]+
            role_review["network_calls_by_stage"]+
            pinned_simc["network_calls_by_stage"]+
            resolved_simc["network_calls_by_stage"]+
            full_seed["network_calls_by_stage"]+
            fresh_consumables["network_calls_by_stage"]+
            fresh_item_spell["network_calls_by_stage"]+
            simc_consumable_relation["network_calls_by_stage"]+
            permanent_source["network_calls_by_stage"]+
            embellishments["network_calls_by_stage"]+
            weapon_source["network_calls_by_stage"]+
            pinned_classifier["network_calls_by_stage"]+
            compiler_tier["network_calls_by_stage"]+
            gem_enchant_csv["network_calls_by_stage"],
        "native_calls":0,
        "environment_installed":False,
        "environment_ready":False,
        "source_season_verified":False,
        "simc_source_verified":False,
        "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
        "requires":["CURRENT_EXPANSION_AND_SEASON_WCL_BLIZZARD_JOIN"]+
            ([] if selected_tier["source_evidence_reused"] else
             ["TIER_SELECTION_FROM_EXISTING_RAID_SIMC_EVIDENCE_PENDING"])+[
                    "SOURCE_FIRST_GEAR_AND_CONSUMABLE_JOINS",
                    "SIMC_EXACT_SOURCE_MANIFEST",
                    "G_J_F_O_B_T_AND_POLICY_A",
                    "NEW_SEASON_V212_PROFILE_INSTALL"],
        "existing_session_or_cache_mutated":False,
    }


def _fresh_required_information_scope(*, representative_request=None,
                                     selected_budget_items=None,
                                     selected_gem_roles=None):
    """Describe only facts CONSUMED by this product request, not all loot.

    A source requirement is NOT a source proof. The existing v217 source
    receipts, G/J/F/O owners, v220 item proof and v222/v212 verifier remain
    authoritative. This inventory is reusable for fresh-season collecting,
    reporting, and choosing which optional owner is actually needed.
    """
    target=(representative_request.get("target_ilevel")
            if type(representative_request) is dict else None)
    chosen=(selected_budget_items if type(selected_budget_items) is dict
            else None)
    oils=(chosen.get("oil_item_ids_by_hand") if chosen is not None else None)
    flask=(chosen.get("flask_item_id") if chosen is not None else None)
    roles=(selected_gem_roles if type(selected_gem_roles) is dict else {})
    oil_mode=("UNSELECTED_PENDING_CHOICE" if oils is None
              else "SELECTED_OIL_ITEM_AND_HAND_EVIDENCE" if oils
              else "EXPLICIT_NO_OIL_PROOF")
    # The same four budget owners are always needed; O=0 has an explicit
    # absence proof, and must NOT require a physical oil/weapon source.
    return {
        "schema":"v216_product_required_information_scope_v1",
        "target_ilevel":target,
        "core_required_facts":[
            "SAME_BUILD_REPRESENTATIVE_GENERAL_GEAR_AND_WEAPON",
            "REPRESENTATIVE_TIER_FIVE_SLOT_SOURCE",
            "G_AT_TARGET_ILEVEL","J_SELECTED_GEM_CONFIGURATION",
            "F_MAX_QUALITY_STATIC_CHMV_NUMERIC_BY_EFFECT",
            "O_MAX_QUALITY_STATIC_CHMV_NUMERIC_BY_EFFECT_AND_HAND",
            "B_T_ACCOUNTING_AND_VERSIONED_INSTALL"],
        "tier_source_requirement":{
            "all_five_slots":["head","shoulders","chest","hands","legs"],
            "source_piece_count":5,
            "four_piece_bonus_threshold":4,
            "equip_subset_depends_on_special_gear_and_embellishments":True,
            "four_piece_source_only_is_not_enough":True},
        "consumable_numeric_requirement":{
            # Stat overrides need the selected effect's exact highest-quality
            # rating vector, NOT a full collection of alternative item IDs.
            # Identical numbers may be reused ONLY if source-proven.
            "flask":"MAX_QUALITY_VERIFIED_CHMV_VECTOR_PER_EFFECT_FAMILY",
            "oil":"MAX_QUALITY_VERIFIED_STATIC_CHMV_VECTOR_PER_EFFECT_AND_HAND",
            "same_quality_numbers_reusable_only_when_source_proven":True,
            "oil_static_override_owns_O_once":True,
            "flask_effect_not_reimplemented":True,
            "source_numeric_verified_here":False},
        "selected_physical_sources":{
            "flask_item_id":flask,
            "oil_item_ids_by_hand":(dict(oils) if oils is not None else None),
            "ordinary_gem_ids":roles.get("ordinary_gem_ids"),
            "special_gem_id":roles.get("special_gem_id")},
        "oil_source_mode":oil_mode,
        "selected_oil_item_and_hand_proof_needed":bool(oils),
        "unselected_oil_item_proofs_not_needed":oils=={},
        "season_wide_item_membership_not_required":True,
        "unselected_optional_item_proofs_not_required":True,
        "nonselected_WSE_and_unrelated_loot_may_remain_unknown":True,
        "source_scope_is_not_verification":True,
        "environment_ready":False}



def _fresh_compiled_core_inputs_available(compilation):
    """A sealed partial compiler generation can feed the ORIGINAL budget owners.

    The v241 partial compiler already authenticated the shared DBC and the
    v191/v211/v213 source; only those two optional inputs may be absent.
    This predicate does not authenticate a source, budget or install. It is
    used AFTER the original staged source and G/J/F/O owners have executed.
    """
    if compilation.get("status")!="FRESH_V191_V211_V213_COMPILED_UNADMITTED":
        return False
    missing=compilation.get("missing")
    if missing==[]:
        return True
    if (type(missing) is not list or len(missing)!=2 or set(missing)!={
            "GENERATED_PERMANENT","SIMC_V211_SIX_SOURCE_FILES_AND_MANIFEST"}):
        return False
    generation=fresh_stage.generation_paths(True)
    root=pathlib.Path(compilation["stage_root"]).resolve()
    if pathlib.Path(compilation["source_catalog_path"]).resolve()!=root/generation["v213"][1]:
        return False
    for name,key in (("v191","candidate"),("v211","classification"),("v213","candidate")):
        stage=compilation.get(name+"_stage") or {}
        sid,relative=generation[name]
        if (stage.get("stage_id")!=sid or stage.get("status") not in (
                "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED") or
                stage.get("output_paths",{}).get(key)!=relative or
                not re.fullmatch(r"[a-f0-9]{64}",str(stage.get("receipt_sha256","")))):
            return False
    return True


def _fresh_required_core_source_owner_report(*, compilation, selected):
    """Read existing original G/J/F/O owner outputs, not their substitutes.

    Reports the required facts for an actual selected environment request.
    Only v212's verified install can report READY. No fresh authentication,
    Native execution, source collection, or item-list-wide proof happens here.
    """
    need(type(compilation) is dict and type(compilation.get("missing")) is list,
         "V216_CORE_OWNER_REPORT_COMPILATION_REQUIRED")
    owners=compilation.get("original_J_F_verified_components_not_full_environment")
    if type(owners) is not dict:
        owners={}
    original={
        "G":compilation.get("native_G_source_owner_component_not_full_environment"),
        "J":owners.get("J"),
        "F":owners.get("F"),
        "O":compilation.get("original_selected_O_verified_component_not_full_environment"),
    }
    numeric_verified={
        name:type(value) is dict and
        value.get("source_verification") in (
            "EXACT_NATIVE","VALID_SAME_SEASON_SOURCE")
        for name,value in original.items()}
    chosen_oil=(selected.get("oil_item_ids_by_hand")
                if type(selected) is dict else None)
    oil_explicit_none=(type(selected) is dict and chosen_oil=={})
    # O=0 has no physical oil source to verify. Its separate, definitive
    # explicit-none evidence is created by v222 at the installation boundary,
    # not by treating absent oil observations as measured zero.
    mode=("EXPLICIT_NO_OIL_AWAITING_V222"
          if oil_explicit_none else
          "SELECTED_OIL_SOURCE_REQUIRED" if chosen_oil else
          "OIL_SELECTION_PENDING")
    installed=compilation.get("verified_environment_install")
    installed_ready=(type(installed) is dict and
                     installed.get("status")==
                         "FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY" and
                     installed.get("environment_ready") is True and
                     installed.get("environment_installed") is True)
    if installed_ready:
        numeric_verified={key:True for key in ("G","J","F","O")}
        mode=("EXPLICIT_NO_OIL_VERIFIED_V222"
              if oil_explicit_none else
              "SELECTED_OIL_VERIFIED" if chosen_oil else
              "INSTALLED_SELECTION_VERIFIED")
    missing=[
        name for name in ("G","J","F","O")
        if not numeric_verified[name] and
        not (name=="O" and oil_explicit_none)]
    return {
        "schema":"v216_request_scoped_original_budget_owners_v1",
        "catalog_compiler_status":compilation.get("status"),
        "catalog_input_missing":list(compilation["missing"]),
        "original_source_owner_numeric_present":dict(numeric_verified),
        "original_source_owner_missing_for_selected_request":missing,
        "explicit_no_oil_awaits_v222":oil_explicit_none and not installed_ready,
        "oil_selection_status":mode,
        "full_environment_installed_verified_by_v212":installed_ready,
        "numeric_owner_report_is_not_source_authentication":True,
        "unknown_unselected_items_are_not_required":True,
        "native_calls_by_report":0,"network_calls_by_report":0,
    }


def _zero_history_source_progress(source):
    """Report the real one-engine source stage without inventing G/J/F/O.

    This has no additional fetch, old-season lookup, cache or session writes.
    The v217 receipts from the same normal collector remain the resume keys.
    """
    need(type(source) is dict and source.get("schema")==
         "v216_fresh_source_stage_v1" and
         type(source.get("source_stage")) is dict and
         source["source_stage"].get("status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED"),
         "V216_ZERO_HISTORY_SOURCE_STAGE_NOT_SEALED")
    need(source.get("environment_installed") is False and
         source.get("environment_ready") is False and
         source.get("native_calls")==0 and
         all(source.get(name) is None for name in ("G","J","F","O","B","T")),
         "V216_ZERO_HISTORY_PREMATURE_BUDGET_OR_READY")
    # Only completed source stage receipts indicate reuse. PENDING fields are
    # not proof that the season has no matching items. A sealed v163 source
    # join may have unresolved OPTIONAL WSE/loot rows. Its candidate status
    # is not itself a required whole-season approval gate: actual v212
    # installation remains owned by exact selected G/J/F/O/tier evidence.
    joined=source.get("season_join")
    scoped_candidates_joined=(
        type(joined) is dict and
        joined.get("status")==
            "DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING" and
        joined.get("season_membership_verified") is False and
        type(joined.get("candidate_path")) is str and
        bool(joined["candidate_path"]) and
        type(joined.get("stage")) is dict and
        joined["stage"].get("status") in (
            "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED"))
    pending=[]
    components=(
        ("season_source","season_join","SOURCE_SEASON_JOIN_PENDING"),
        ("representative_tier","fresh_tier_selected_from_existing_evidence",
         "REPRESENTATIVE_TIER_SOURCE_PENDING"),
        ("representative_gear","fresh_one_spec_simc_representative",
         "REPRESENTATIVE_GEAR_SOURCE_PENDING"),
        ("G_native","fresh_one_spec_physical_G_probe",
         "G_NATIVE_RATING_OBSERVATION_PENDING"),
        ("J_gems","fresh_gem_enchant_raw_source",
         "HIGHEST_QUALITY_GEM_J_SOURCE_PENDING"),
        ("F_flask","fresh_food_potion_item_sources",
         "HIGHEST_QUALITY_FLASK_F_SOURCE_PENDING"),
    )
    for label,key,reason in components:
        row=source.get(key)
        if type(row) is not dict:
            pending.append(reason)
        elif label=="G_native" and row.get("G") is None:
            pending.append(reason)
        elif label in ("J_gems","F_flask"):
            # A source candidate or raw effect table does not certify J/F.
            pending.append(reason)
        elif label=="season_source":
            # Do not report a missing season CONTENT join when its original
            # candidate source is already sealed. Unscoped individual loot
            # remains unapproved, but cannot become a global prerequisite.
            if not scoped_candidates_joined:
                pending.append(reason)
        elif label=="representative_tier" and not row.get(
                "source_evidence_reused",False):
            pending.append(reason)
        elif label=="representative_gear" and not row.get(
                "candidate_path"):
            pending.append(reason)
    pending.extend((
        "WEAPON_OIL_O_EXACT_APPLICATION_AND_RATING_PENDING",
        "SAME_SEASON_GJFO_B_T_AND_VERSIONED_INSTALL_PENDING",
        "SAME_BUILD_V191_V211_V213_V212_INSTALL_PENDING",
    ))
    return {
        "schema":"v216_zero_history_normal_build_progress_v1",
        "status":"SOURCE_COLLECTED_GJFO_PENDING_NOT_INSTALLED",
        "entrypoint":"v216.build_environment",
        "source_pipeline":"v216.collect_wago_new_season_source",
        "stage_engine":"v217.execute_stage",
        "history_dependency_required":False,
        "resume_from_sealed_source_stage":True,
        "source_stage_status":source["source_stage"]["status"],
        "same_build_cache_reuse":source["source_stage"].get("reused",False),
        "no_historical_budget_defaults":True,
        "season_content_candidate_join_sealed":bool(scoped_candidates_joined),
        "season_item_membership_completely_verified":False,
        "unresolved_unselected_item_conditions_not_base_gate":True,
        "requires":pending,
        "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
        "environment_ready":False,"environment_installed":False,
        "new_native_calls":0,
        "additional_network_calls":0,
        "user_session_created":False,
    }



def _zero_history_F_O_native_component_candidates(*, observations,
                                                 game_build, simc_revision):
    """Project existing v281 exact physical ID + v278 Native observation.

    This is a READ-ONLY source-only view for the existing v222 Build, not
    selection, quality/weapon certification or an independent effect model.
    Preserve each option separately: neither multiple flask qualities nor
    two oils may be summed/selected without their own validated conditions.
    """
    # v281 already bounds the entire sealed physical F/O worklist to 128.
    # Cached v278 measurements may return >4 rows with ZERO new subprocesses.
    need(type(observations) is list and len(observations) <= 128,
         "V216_ZERO_HISTORY_FO_OBSERVATION_COUNT_INVALID")
    candidates = []
    stats = season_budget_contract.STATS
    for row in observations:
        need(type(row) is dict and row.get("kind") in (
                 "flask", "food", "temporary_enchant"),
             "V216_ZERO_HISTORY_FO_NATIVE_RECORD_INVALID")
        source = row.get("physical_item_native_source_unadmitted")
        # Legacy developer token probes and mocks without a real v278 status
        # are not physical Native rating evidence. Do not reclassify them.
        if (source is None or row.get("status") not in (
                "SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED",
                "SIMC_CONDITIONAL_OR_NONSTATIC_EFFECT_PENDING",
                "SIMC_CONSUMABLE_SOURCE_OR_BINARY_PENDING",
                "SIMC_CONSUMABLE_NATIVE_FAILED_NO_AUTO_RETRY")):
            continue
        need(type(source) is dict and source.get("schema") ==
                 consumable_simc_relation.MEASUREMENT_BINDING_SCHEMA
             and source.get("source_only") is True
             and source.get("environment_ready") is False
             and source.get("game_build") == game_build
             and source.get("simc_revision") == simc_revision
             and source.get("kind") == row["kind"]
             and source.get("simc_input_token") == row.get("token")
             and type(source.get("physical_item_id")) is int
             and source["physical_item_id"] > 0
             and type(source.get("crafting_quality")) is int
             and source["crafting_quality"] >= 0
             and all(type(source.get(k)) is str
                     and season_budget_contract.SHA.fullmatch(source[k])
                     for k in ("source_stage_receipt_sha256",
                               "source_candidate_sha256")),
             "V216_ZERO_HISTORY_FO_PHYSICAL_NATIVE_IDENTITY_DRIFT")
        # This makes NO claim that an item named oil is a valid weapon oil.
        if row["kind"] == "temporary_enchant":
            need(source.get("selected_hand") in ("main_hand", "off_hand")
                 and type(source.get("simc_enchant_id")) is int
                 and source["simc_enchant_id"] > 0,
                 "V216_ZERO_HISTORY_O_PHYSICAL_HAND_OR_ENCHANT_INVALID")
        else:
            need(source.get("selected_hand") is None,
                 "V216_ZERO_HISTORY_F_PHYSICAL_HAND_INVALID")
        observed = row.get("observed")
        candidate = {
            "kind": row["kind"],
            "physical_item_id": source["physical_item_id"],
            "crafting_quality": source["crafting_quality"],
            "simc_input_token": source["simc_input_token"],
            "simc_enchant_id": source.get("simc_enchant_id"),
            "selected_hand": source.get("selected_hand"),
            **({"flask_use_source_scope":source["flask_use_source_scope"]}
               if row["kind"]=="flask" and
                  "flask_use_source_scope" in source else {}),
            "game_build": game_build, "simc_revision": simc_revision,
            "physical_item_source_stage_sha256":
                source["source_stage_receipt_sha256"],
            "physical_item_source_candidate_sha256":
                source["source_candidate_sha256"],
            "status": "SOURCE_ONLY_NATIVE_STATIC_RATING_PENDING",
            "rating_candidate_unadmitted": None,
            "static_CHMV_vector_unadmitted": None,
            "simc_native_receipt_sha256": [],
            "same_effect_quality_group_verified": False,
            "weapon_and_hand_applicability_verified": False,
            "budget_ownership_verified": False,
            "source_admitted": False,
            "environment_ready": False,
        }
        if row.get("status") == "SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED":
            need(type(observed) is dict
                 and observed.get("schema") == simc_snapshot_delta.SCHEMA
                 and observed.get("kind") == row["kind"]
                 and observed.get("token") == row.get("token")
                 and observed.get("simc_revision") == simc_revision
                 and observed.get("binary_sha256") == row.get("binary_sha256")
                 and observed.get("source_profile_sha256") ==
                     row.get("source_profile_sha256")
                 and row.get("simc_revision") == simc_revision
                 and type(row.get("native_case_receipts")) is list
                 and len(row["native_case_receipts"]) == 2
                 and all(type(rec) is dict and
                         rec.get("variant") == variant and
                         type(rec.get("receipt_sha256")) is str and
                         season_budget_contract.SHA.fullmatch(
                             rec["receipt_sha256"])
                         for variant,rec in zip(
                             ("baseline","active"),
                             row["native_case_receipts"])),
                 "V216_ZERO_HISTORY_FO_SIMC_NATIVE_IDENTITY_DRIFT")
            vector = observed.get("static_CHMV_candidate")
            need(type(vector) is dict and set(vector) == set(stats)
                 and all(type(vector[k]) is int and vector[k] >= 0
                         for k in stats)
                 and sum(vector.values()) > 0
                 and vector == row.get("static_CHMV_candidate"),
                 "V216_ZERO_HISTORY_FO_STATIC_VECTOR_DRIFT")
            if row["kind"] == "flask":
                candidate["static_CHMV_vector_unadmitted"] = dict(vector)
                need(row.get("F_candidate_unadmitted") ==
                         sum(vector.values()),
                     "V216_ZERO_HISTORY_F_NATIVE_TOTAL_DRIFT")
                candidate["rating_candidate_unadmitted"] = sum(
                    vector.values())
                candidate["status"] = "SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY"
            elif row["kind"] == "temporary_enchant":
                need(row.get("O_candidate_unadmitted") == vector,
                     "V216_ZERO_HISTORY_O_NATIVE_VECTOR_DRIFT")
                # v269's buffed rating includes talent rounding. It cannot
                # authorize a static unbuffed O value, even if it is integer.
                candidate["buffed_CHMV_observation_unadmitted"] = dict(vector)
                candidate["status"] = "SIMC_BUFFED_O_OBSERVED_NOT_STATIC_SOURCE"
            candidate["simc_native_receipt_sha256"] = [
                rec["receipt_sha256"]
                for rec in row["native_case_receipts"]]
        candidates.append(candidate)
    return {
        "status": "PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
        "flask": [x for x in candidates if x["kind"] == "flask"],
        "oil": [x for x in candidates
                if x["kind"] == "temporary_enchant"],
        "source_only": True,
        "quality_or_effect_equivalence_verified": False,
        "game_weapon_applicability_verified": False,
        "no_multi_option_summing_or_quality_promotion": True,
        "F": None, "O": None, "environment_ready": False,
        "new_native_calls": 0, "network_calls": 0,
    }



def _oil_weapon_source_rows(*,weapon_source,game_build,simc_revision):
    """Reuse the original v286 source identity checks before and after Native."""
    source = weapon_source or {}
    stage_status = source.get("status")
    if stage_status in ("REPRESENTATIVE_OIL_MASK_MATCH_SOURCE_ONLY",
                        "REPRESENTATIVE_OIL_MASK_MATCH_PENDING"):
        need(source.get("schema") ==
                 "v286_representative_oil_source_compatibility_v1"
             and source.get("same_build_source_only") is True
             and source.get("game_build") == game_build
             and source.get("simc_revision") == simc_revision
             and source.get("environment_ready") is False
             and type(source.get("candidate_options")) is list
             and len(source["candidate_options"]) <= 10000,
             "V216_FO_V286_WEAPON_SOURCE_IDENTITY_DRIFT")
        weapon_rows = source["candidate_options"]
    else:
        weapon_rows = []
    return stage_status,weapon_rows


def _oil_exact_weapon_match(option,weapon_rows):
    """The same physical ID, rank, token, enchant and hand must match."""
    hand = option["selected_hand"]
    token = option["simc_input_token"]
    # v281 constructs precisely this hand-qualified SimC option.
    prefix = ("main_hand:" if hand == "main_hand" else
              "main_hand:disabled/off_hand:")
    stripped = token[len(prefix):] if token.startswith(prefix) else None
    matching = [w for w in weapon_rows
                if w.get("oil_item_id") == option["physical_item_id"]
                and w.get("quality_rank") == option["crafting_quality"]
                and w.get("simc_enchant_id") == option["simc_enchant_id"]
                and stripped==(
                    w.get("simc_token")+"_"+str(option["crafting_quality"])
                    if option["crafting_quality"]>0 else
                    w.get("simc_token"))
                and w.get("hand") == hand
                and w.get("matched_same_build_spell_equipped_masks") is True
                and w.get("user_selectable") is False]
    need(len(matching) <= 1, "V216_FO_V286_DUPLICATE_WEAPON_MATCH")
    selected = matching[0] if matching else None
    return selected


def _oil_source_ilevel_allowed(raw,target_ilevel):
    low,high=raw.get("source_min_ilevel"),raw.get("source_max_ilevel")
    need(type(low) is int and type(high) is int and low>=0 and high>=0,
         "V216_SELECTED_O_ILVL_RESTRICTIONS_INVALID")
    return (low==0 or target_ilevel>=low) and (high==0 or target_ilevel<=high)


def _selected_oil_measurement_scope(option,raw,weapon_rows,target_ilevel):
    """No subprocess can repair missing applicability or known level conflict."""
    if not _oil_source_ilevel_allowed(raw,target_ilevel):
        return "OIL_TARGET_ILEVEL_OUTSIDE_SOURCE_RANGE"
    if _oil_exact_weapon_match(option,weapon_rows) is None:
        return "OIL_REPRESENTATIVE_WEAPON_MASK_NOT_MATCHED_OR_PENDING"
    return None


def _zero_history_quality_weapon_candidate_join(*, numeric, weapon_source,
                                                game_build, simc_revision):
    """Reuse v281/v278 physical Native rows and the original v286 mask match.

    Strongest comparable observed effect is enough for the quality POLICY,
    without an exhaustive market scan or separate item-use certification.
    Weapon eligibility uses only
    the existing same-build v286 representative join; absence is not false
    proof of ineligibility. Do not calculate F/O/B/T or publish user options.
    """
    need(type(numeric) is dict and numeric.get("status") ==
         "PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED"
         and type(numeric.get("flask")) is list
         and type(numeric.get("oil")) is list,
         "V216_FO_JOIN_NUMERIC_SOURCE_REQUIRED")
    groups = {}
    for option in numeric["flask"]:
        token = option["simc_input_token"]
        quality = option["crafting_quality"]
        suffix = "_" + str(quality)
        # v281 flask token comes from the exact SimC ItemID DBC relation.
        # Do not merge different stat kinds or unfamiliar naming formats.
        family = (token[:-len(suffix)]
                  if quality>0 and token.endswith(suffix) else
                  "item_" + str(option["physical_item_id"]))
        # Do not group different original on-use identities or source
        # conditions just because their normalized names share a stem.
        # Legacy observations without this field retain their old diagnostic
        # grouping, not an equivalence or UI suppression certificate.
        scope=option.get("flask_use_source_scope")
        scope_key=canonical(scope) if scope is not None else ""
        groups.setdefault((family,scope_key), []).append(option)
    flasks = []
    for (family,scope_key), rows in sorted(groups.items()):
        ranked = sorted(rows, key=lambda x:(
            -x["crafting_quality"], x["physical_item_id"]))
        measured = [x for x in ranked
                    if x["status"] == "SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY"
                    and type(x.get("static_CHMV_vector_unadmitted")) is dict]
        # The approved quality rule is strongest actually observed effect,
        # not exhaustive measurement of every catalog quality.
        best = (max(measured,key=lambda x:(
            sum(x["static_CHMV_vector_unadmitted"].values()),
            x["crafting_quality"],-x["physical_item_id"]))
            if measured else None)
        best_vector = (best["static_CHMV_vector_unadmitted"]
                       if best is not None else None)
        kinds = [frozenset(k for k,v in
                            x["static_CHMV_vector_unadmitted"].items()
                            if v > 0) for x in measured]
        comparable = (bool(measured) and bool(kinds[0])
                      and all(k == kinds[0] for k in kinds)
                      and all(all(best_vector[k]>=
                                  x["static_CHMV_vector_unadmitted"][k]
                                  for k in season_budget_contract.STATS)
                              for x in measured))
        flasks.append({
            "simc_family_stem_source_only":family,
            **({"flask_use_source_scope":rows[0]["flask_use_source_scope"]}
               if scope_key else {}),
            "observed_item_ids":[x["physical_item_id"] for x in measured],
            "observed_qualities":[x["crafting_quality"] for x in measured],
            "source_unmeasured_item_ids_unadmitted":[
                x["physical_item_id"] for x in ranked if x not in measured],
            "status":("TOP_QUALITY_AMONG_OBSERVED_ONLY"
                      if comparable and len(measured)>1 else
                      "ONLY_ONE_QUALITY_OBSERVED" if comparable else
                      "QUALITY_STATIC_STATS_NOT_COMPARABLE"),
            "highest_observed_quality_item_id_unadmitted":
                best["physical_item_id"] if comparable else None,
            "highest_observed_rating_unadmitted":
                best["rating_candidate_unadmitted"] if comparable else None,
            "observed_strongest_effect_sufficient_quality_policy":
                bool(comparable),
            # Historical diagnostic, NOT a prerequisite for selection.
            "all_market_qualities_verified":False,
            "user_selectable":False,
        })
    source=weapon_source or {}
    stage_status,weapon_rows=_oil_weapon_source_rows(
        weapon_source=weapon_source,game_build=game_build,
        simc_revision=simc_revision)
    oils = []
    for option in numeric["oil"]:
        hand=option["selected_hand"]
        token=option["simc_input_token"]
        selected=_oil_exact_weapon_match(option,weapon_rows)
        oils.append({
            "physical_item_id":option["physical_item_id"],
            "crafting_quality":option["crafting_quality"],
            "simc_input_token":token,
            "hand":hand,
            "status":("SAME_BUILD_REPRESENTATIVE_WEAPON_MASK_MATCH_SOURCE_ONLY"
                      if selected is not None else
                      "REPRESENTATIVE_WEAPON_MASK_NOT_MATCHED_OR_PENDING"),
            "selected_representative_weapon_id_unadmitted":
                selected["representative_weapon_id"]
                if selected is not None else None,
            **({"weapon_use_masks_source_only":
                    dict(selected["weapon_use_masks_source_only"])}
               if selected is not None and
                  type(selected.get("weapon_use_masks_source_only")) is dict
               else {}),
            "static_O_for_hand_unadmitted":(
                dict(option["rating_candidate_unadmitted"])
                if selected is not None and
                   option["status"] in (
                     "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY",
                     "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY")
                else None),
            "weapon_min_ilevel_and_use_conditions_verified":False,
            "official_budget_ownership_verified":False,
            "user_selectable":False,
        })
    return {
        "schema":"v216_existing_flask_quality_and_weapon_mask_join_v1",
        "status":"SOURCE_ONLY_OBSERVED_CHOICES_NOT_SEASON_ADMITTED",
        "game_build":game_build,"simc_revision":simc_revision,
        "flask_quality_groups_observed_unadmitted":flasks,
        "oil_representative_weapon_matches_unadmitted":oils,
        "oil_source_status":stage_status or "REPRESENTATIVE_SOURCE_NOT_PROVIDED",
        "oil_source_stage_identities":source.get("source_stage_identities")
            if stage_status in ("REPRESENTATIVE_OIL_MASK_MATCH_SOURCE_ONLY",
                                "REPRESENTATIVE_OIL_MASK_MATCH_PENDING")
            else None,
        "highest_available_quality_verified":False,
        "quality_only_compared_when_same_simc_family_and_static_stat_kind":True,
        "weapon_min_ilevel_and_use_conditions_verified":False,
        "F":None,"O":None,"B":None,"T":None,
        "environment_ready":False,"user_selectable":False,
        "new_native_calls":0,"network_calls":0,
    }




def _reuse_installed_reference_G(*,sessions_root,compilation,game_build,
                                 target_ilevel,reference_track):
    """Read an already authenticated common G, not a selected physical probe.

    Require the exact same compiled catalogue bytes and build/level/track.
    The original v212/v217 installed owner is authoritative; the current
    v277 probe remains separate evidence for selected socket/gem comparisons.
    Never relabel a prior revision, borrow a Fury track or choose between
    conflicting observed reference amounts. No new source collection.
    """
    if (compilation.get("status")!="FRESH_V191_V211_V213_COMPILED_UNADMITTED"
            or reference_track not in ("general","fury_dual_2h")):
        return None
    try:
        root=pathlib.Path(sessions_root)/"_fresh_season_sources"/("wago_"+game_build)
        docs=root/"fresh_source"
        path=pathlib.Path(compilation["source_catalog_path"])
        if (root.is_symlink() or root.parent.is_symlink() or docs.is_symlink()
                or not docs.is_dir() or path.is_symlink()
                or not path.is_file() or not path.resolve().is_relative_to(root.resolve())):
            return None
        catalog,artifact=environment_manifest.read_json(path)
        source_to_catalog.verify_catalog(catalog)
        if (catalog.get("game_build")!=game_build or
                catalog.get("simc_revision")!=compilation.get("simc_revision")):
            return None
    except (OSError,ValueError,TypeError,KeyError):
        return None
    owners={}
    for path in sorted(docs.glob("v212_installed_*.json")):
        try:
            if (path.is_symlink() or not path.is_file()
                    or path.stat().st_size>MAX_RECEIPT_BYTES):
                continue
            doc,_=environment_manifest.read_json(path,MAX_RECEIPT_BYTES)
            key=doc.get("manifest_sha256")
            if (type(key) is not str or not season_budget_contract.SHA.fullmatch(key)
                    or path.name!="v212_installed_"+key[:20]+".json"
                    or doc.get("game_build")!=game_build
                    or doc.get("simc_revision")!=catalog["simc_revision"]
                    or doc.get("target_ilevel")!=target_ilevel
                    or doc.get("official_G_reference_track","general")!=reference_track
                    or doc.get("source_catalog_manifest_sha256")!=catalog["manifest_sha256"]
                    or doc.get("source_catalog_artifact_sha256")!=artifact):
                continue
            budget=doc["v222_reconciled_budget"]
            source=doc["trusted_budget_component_source_identities"]["G"]
            standard=budget.get("G_standardization")
            if (source.get("source_verification")!="EXACT_NATIVE"
                    or type(standard) is not dict
                    or type(doc.get("official_G")) is not int
                    or budget.get("reference_G")!=doc["official_G"]
                    or budget.get("G_reference_excludes_selected_E") is not True
                    or standard!=season_budget_contract.standardize_representative_G(
                        observed_G_total=standard["observed_G_total"],
                        target_ilevel=target_ilevel,
                        source_observation_sha256=source["source_sha256"])
                    or standard["standardized_G"]!=doc["official_G"]):
                continue
            component={"rating":doc["official_G"],"game_build":game_build,
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "source_sha256":source["source_sha256"],
                "source_verification":"EXACT_NATIVE","standardization":dict(standard)}
            if reference_track=="fury_dual_2h":
                profile=doc.get("official_G_profile_receipt_sha256")
                if type(profile) is not str or not season_budget_contract.SHA.fullmatch(profile):
                    continue
                component.update(reference_G_track=reference_track,
                                 reference_G_profile_receipt_sha256=profile)
            identity=canonical(component)
            if identity in owners:
                continue
            verified=find_verified_installed_season_environment(
                sessions_root,target_ilevel,expected_game_build=game_build,
                expected_installed_manifest_sha256=key,exact_catalog_documents=True)
            if verified is None or verified[0]!=doc or verified[1]!=catalog:
                continue
            owners[identity]={"component":component,
                              "source_catalog_artifact_sha256":artifact}
        except (OSError,ValueError,TypeError,KeyError,
                environment_manifest.EnvironmentBlocked):
            continue
    if not owners or len({v["component"]["rating"] for v in owners.values()})!=1:
        return None
    # Equal rounded reference amounts are interchangeable for G arithmetic,
    # not for full runtime layouts; retain one original verified provenance.
    return owners[min(owners)]


# Optional preparation locators in the existing sealed v113 snapshot.
_COMMON_SOURCE_FIELDS=(
    "schema","status","expected_game_build","source","fetched_at_utc",
    "snapshot_receipt_path","source_stage","season_discovery","season_join",
    "fresh_ordinary_gear","fresh_food_potion_item_sources",
    "fresh_optional_food_potion_wago_effects","fresh_consumable_item_spell_source",
    "fresh_consumable_simc_effect_relation","fresh_permanent_enchant_item_source",
    "fresh_embellishment_recipe_source","fresh_consumable_weapon_source",
    "fresh_gem_enchant_raw_source","fresh_one_spec_character_level_policy",
    "fresh_tier","fresh_tier_raid_bonus_corroboration",
    "fresh_selectable_bonus_effect_review","fresh_trinket_loot_spec_source",
    "fresh_tier_simc_candidate_bridge","fresh_tier_first_party_simc_options",
    "fresh_compiler_tier_source","fresh_pinned_first_party_simc_source",
    "fresh_pinned_v211_source","fresh_pinned_simc_commit_resolution",
    "simc_source_event","simc_source_collection_context",
    "fresh_lazy_full_pinned_simc_item_source","tier_discovery_mode")
_COMMON_REQUIRED_STAGE_ROWS=(
    "fresh_ordinary_gear","fresh_food_potion_item_sources",
    "fresh_consumable_item_spell_source","fresh_consumable_simc_effect_relation",
    "fresh_tier_simc_candidate_bridge","fresh_tier_first_party_simc_options",
    "fresh_compiler_tier_source","fresh_pinned_first_party_simc_source",
    "fresh_pinned_v211_source","fresh_lazy_full_pinned_simc_item_source")


def common_preparation_source_projection(result,installed):
    """Save source locators, not old physical selections, GJFO or raw DB2."""
    if type(result) is not dict or type(installed) is not dict:return None
    scope={"game_build":installed.get("game_build"),
           "simc_revision":installed.get("simc_revision"),
           "catalog_artifact_sha256":installed.get("source_catalog_artifact_sha256")}
    previous=result.get("common_preparation_sources")
    if type(previous) is dict:
        return previous if all(previous.get(k)==v for k,v in scope.items()) else None
    if (result.get("environment_ready") is not True or
            result.get("environment_installed") is not True or
            result.get("schema")!="v216_fresh_source_stage_v1" or
            not all(type(result.get(k)) is dict and
                    type(result[k].get("source_stage")) is dict
                    for k in _COMMON_REQUIRED_STAGE_ROWS)):
        return None
    def stable(value):
        if type(value) is list:return [stable(x) for x in value]
        if type(value) is not dict:return value
        out={k:stable(v) for k,v in value.items()}
        if "network_calls_by_stage" in out:out["network_calls_by_stage"]=0
        if (out.get("schema")==stage_engine.SCHEMA and
                out.get("status") in source_wiring.STAGED):
            out.update(status="REUSED_VERIFIED",executed=False,reused=True,
                       recovered=False,receipt_writes=0)
        return out
    payload={"schema":"v216_common_preparation_source_references_v1",**scope,
        "sources":stable({k:result[k] for k in _COMMON_SOURCE_FIELDS if k in result})}
    try:
        if len(canonical(payload).encode("utf8"))>2_000_000:return None
    except (ValueError,TypeError):return None
    return payload


def prepare_selected_from_saved_common_sources(*,sessions_root,reference,
                                               context,request,character,notify):
    """Authenticate original source seals; rebuild only current v232/v233.

    The existing v113 snapshot supplies locators, v217 authenticates files,
    and v274/v241 checks exact installed compiler inputs. Missing evidence
    returns None before any Native; the original source path remains intact.
    """
    if type(context) is not dict or context.get("schema")!=(
            "v216_common_preparation_source_references_v1"):return None
    try:
        build=context["game_build"];revision=context["simc_revision"]
        owner=reference.get("owner")
        anchor=(reference.get("source_anchor") if owner is None else {
            "game_build":owner["component"]["game_build"],
            "source_catalog_artifact_sha256":owner["source_catalog_artifact_sha256"]})
        root=pathlib.Path(sessions_root).resolve()/"_fresh_season_sources"/("wago_"+build)
        need(type(anchor) is dict and build==anchor["game_build"] and revision==reference["revision"]
             and context["catalog_artifact_sha256"]==anchor["source_catalog_artifact_sha256"]
             and not root.is_symlink() and not root.parent.is_symlink() and root.is_dir(),
             "V216_COMMON_PREPARATION_SCOPE_DRIFT")
        source=copy.deepcopy(context["sources"])
        need(type(source) is dict and set(source)<=set(_COMMON_SOURCE_FIELDS)
             and source.get("schema")=="v216_fresh_source_stage_v1"
             and source.get("expected_game_build")==build
             and pathlib.Path(source["snapshot_receipt_path"]).resolve()==root/"wago/receipt.json",
             "V216_COMMON_PREPARATION_SOURCE_LOCATOR_DRIFT")
        checked={}
        def walk(value):
            if type(value) is list:
                for x in value:walk(x)
            elif type(value) is dict:
                if (value.get("schema")==stage_engine.SCHEMA and
                        value.get("status") in source_wiring.STAGED):
                    sid=value["stage_id"];identity=value["receipt_sha256"]
                    if sid in checked:
                        need(checked[sid]==identity,"V216_COMMON_PREPARATION_STAGE_CONFLICT")
                    else:
                        paths,stamp_path=stage_engine._safe_paths(root,sid,value["output_paths"])
                        stamp=stage_engine._read_receipt(stamp_path)
                        fingerprint=value["input_fingerprint"]
                        need(type(fingerprint) is str and season_budget_contract.SHA.fullmatch(fingerprint)
                             and stamp.get("status")=="COMPLETE" and stamp.get("receipt_sha256")==identity,
                             "V216_COMMON_PREPARATION_STAGE_NOT_AUTHENTICATED")
                        stage_engine._check_identity(stamp,sid,value["stage_version"],fingerprint,paths)
                        stage_engine._verify_outputs(stamp,paths)
                        checked[sid]=identity
                for x in value.values():walk(x)
        walk(source)
        need(source["source_stage"]["stage_id"]=="fresh-wago-db2"
             and "fresh-wago-db2" in checked
             and all(source[name]["source_stage"]["stage_id"] in checked
                     and source[name]["source_stage"]["receipt_sha256"]==
                         checked[source[name]["source_stage"]["stage_id"]]
                     for name in _COMMON_REQUIRED_STAGE_ROWS),
             "V216_COMMON_PREPARATION_REQUIRED_SEALS_MISSING")
        source.update(environment_ready=False,environment_installed=False,
            source_season_verified=False,simc_source_verified=False,
            G=None,J=None,F=None,O=None,B=None,T=None,native_calls=0,
            network_calls_by_stage=0,existing_session_or_cache_mutated=False)
        notify("REPRESENTATIVE_GEAR")
        gear=source["fresh_ordinary_gear"];tier=source["fresh_tier_simc_candidate_bridge"]
        first=source["fresh_tier_first_party_simc_options"]
        seed=source["fresh_lazy_full_pinned_simc_item_source"]["source_dir"]
        selected=_reuse_existing_tier_source_stage(
            build=build,tier_bridge=tier,first_party=first,request=request)
        if selected.get("selected_for_request") is None:return None
        representative=_one_spec_ordinary_simc_stage(
            stage_root=root,build=build,fresh_gear=gear,tier_bridge=tier,
            seed_directory=seed,request=request)
        if not representative.get("candidate_path"):return None
        representative["tier_selected_from_existing_source_evidence"]=selected["selected_for_request"]
        physical=_one_spec_source_G_probe_stage(
            stage_root=root,build=build,one_spec=representative,fresh_gear=gear,
            tier_bridge=tier,seed_directory=seed,character=character)
        if not physical.get("profile_path"):return None
        source.update(fresh_tier_selected_from_existing_evidence=selected,
            fresh_one_spec_simc_representative=representative,
            fresh_one_spec_physical_G_probe=physical)
        def exact_compiler(**inputs):
            compiled=source_wiring.reuse_installed_compiler_outputs(
                **inputs,verified_catalog_artifact_sha256=context["catalog_artifact_sha256"])
            need(compiled is not None,"V216_COMMON_PREPARATION_COMPILER_SOURCE_DRIFT")
            return compiled
        compilation=source_wiring.compile_collected(source,compiler=exact_compiler)
        if (compilation.get("installed_common_compiler_outputs_reused") is not True
                or compilation.get("source_catalog_path")!=reference["catalog_path"]):
            return None
        return source,compilation
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return None


def _selected_installed_common_reference(*,sessions_root,game_build,request,
                                         revision_hint,allow_source_only=False):
    """Resolve exact G separately from a reusable source-catalogue locator.

    An exact target/track G owner is preferred. If absent, a unique verified
    catalogue of this build/revision may locate an older sealed source
    snapshot regardless of its target level or G track. This locator has no
    numeric authority: the provider must authenticate the original install
    and source seals before compiler reuse; current G still needs its own
    exact owner or physical probe. Competing generations remain ambiguous.
    """
    if (type(revision_hint) is not str or
            not re.fullmatch(r"[a-f0-9]{7,12}|[a-f0-9]{40}",revision_hint)
            or type(game_build) is not str
            or not re.fullmatch(r"\d+(?:\.\d+){3}",game_build)
            or type(request) is not dict):
        return None
    root=pathlib.Path(sessions_root)/"_fresh_season_sources"/("wago_"+game_build)
    if root.is_symlink() or root.parent.is_symlink():
        return None
    track=("fury_dual_2h" if (request.get("class"),request.get("spec"))==
           ("warrior","fury") else "general")
    found=[]
    source_only=[]
    for partial in (False,True):
        path=root/fresh_stage.generation_paths(partial)["v213"][1]
        try:
            if path.is_symlink() or not path.is_file():
                continue
            catalog,artifact=environment_manifest.read_json(path)
            revision=catalog.get("simc_revision")
            if (catalog.get("game_build")!=game_build or
                    type(revision) is not str or
                    not simc_source.REV.fullmatch(revision) or
                    not revision.startswith(revision_hint)):
                continue
            owner=_reuse_installed_reference_G(
                sessions_root=sessions_root,
                compilation={"status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                             "source_catalog_path":str(path),"simc_revision":revision},
                game_build=game_build,target_ilevel=request["target_ilevel"],
                reference_track=track)
            if owner is not None:
                found.append({"owner":owner,"catalog_path":str(path.resolve()),
                              "revision":revision})
            elif allow_source_only:
                source_to_catalog.verify_catalog(catalog)
                source_only.append({"owner":None,"catalog_path":str(path.resolve()),
                    "revision":revision,"source_anchor":{"game_build":game_build,
                        "source_catalog_artifact_sha256":artifact}})
        except (OSError,ValueError,TypeError,KeyError):
            continue
    if found:
        return found[0] if len(found)==1 else None
    return source_only[0] if len(source_only)==1 else None


def _reference_G_numeric_input(*,reference,preflight,target_ilevel):
    """Use common G only for arithmetic, never for the physical v277 proof."""
    component=reference["component"]
    standard=component["standardization"]
    need(component["game_build"]==preflight["game_build"]
         and component["source_catalog_manifest_sha256"]==
             preflight["source_catalog_manifest_sha256"]
         and reference["source_catalog_artifact_sha256"]==preflight["source_artifact_sha256"]
         and standard["target_ilevel"]==target_ilevel,
         "V216_REUSED_REFERENCE_G_PREFLIGHT_SCOPE_DRIFT")
    return {"status":"V222_SAME_SEASON_REFERENCE_G_NUMERIC_UNADMITTED",
            "standardized_G":component["rating"],
            "native_json2_sha256":component["source_sha256"],
            "standardization":standard,"target_ilevel":target_ilevel}


def _zero_history_G_numeric_input_from_preflight(*, preflight,
                                                 target_ilevel=None):
    """Reuse Native G or a previously reconciled same-season v222 G source.

    The latter is NOT authenticated here; the normal Build's source-stage
    owner is responsible for validating original G provenance before READY.
    """
    if type(preflight) is not dict:
        return None
    native = preflight.get("v277_native_G_preprofile_unadmitted")
    if native is not None:
        return native
    g = preflight.get("v222_G_component_reference_unadmitted")
    calc = preflight.get("proposed_budget_arithmetic_unadmitted")
    if type(g) is not dict or type(calc) is not dict:
        return None
    if (g.get("source_verification") not in
            ("EXACT_NATIVE","VALID_SAME_SEASON_REFERENCE",
             "VALID_SAME_SEASON_SOURCE")
        or g.get("game_build") != preflight.get("game_build")
        or g.get("source_catalog_manifest_sha256") !=
            preflight.get("source_catalog_manifest_sha256")
        or calc.get("game_build") != preflight.get("game_build")
        or calc.get("simc_revision") != preflight.get("simc_revision")
        or calc.get("source_catalog_manifest_sha256") !=
            preflight.get("source_catalog_manifest_sha256")
        or calc.get("source_catalog_artifact_sha256") !=
            preflight.get("source_artifact_sha256")
        or (target_ilevel is not None and
            calc.get("target_ilevel") != target_ilevel)
        or calc.get("reference_G") != g.get("rating")
        or calc.get("source_authentication_performed_here") is not False
        or type(g.get("rating")) is not int
        or g["rating"] <= 0
        or type(g.get("source_sha256")) is not str
        or season_budget_contract.SHA.fullmatch(g["source_sha256"]) is None):
        return None
    return {
        "status":"V222_SAME_SEASON_REFERENCE_G_NUMERIC_UNADMITTED",
        "standardized_G":g["rating"],
        "native_json2_sha256":g["source_sha256"],
        "standardization":g.get("standardization"),
        "target_ilevel":calc["target_ilevel"],
        "source_origin":"V222_ALREADY_RECONCILED_G_COMPONENT",
        "source_authentication_performed_here":False,
    }


def _source_only_one_flask_budget_preview(*, preflight, worklist,
                                          native_numeric, source_choices):
    """Choose a single observed F family ONLY for an unadmitted no-oil preview.

    This reuses v281's exact measured population, v278's static deltas and
    v216's existing observed-quality comparison. It never asserts market
    coverage, gameplay effect equivalence or official oil selection.
    Multiple independent flask families are intentionally not guessed.
    """
    out={"schema":"v216_source_only_observed_flask_budget_preview_v1",
         "status":"AUTO_F_PREVIEW_PENDING",
         "requires":[],"selected_physical_items_unadmitted":None,
         "oil_zero_is_preview_assumption_only":True,
         "highest_available_quality_verified":False,
         "quality_or_effect_equivalence_verified":False,
         "user_selectable":False,"environment_ready":False,
         "native_calls":0,"network_calls":0}
    # Selecting a measured physical F item does not depend on G or J.
    # Only B/T preview computation does; keep missing core data pending.
    missing_G_J=(type(preflight) is not dict or
        _zero_history_G_numeric_input_from_preflight(
            preflight=preflight) is None or
        preflight.get("physical_gem_J_arithmetic_unadmitted") is None)
    if (type(worklist) is not dict or worklist.get("status")!=
            "MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED" or
            type(worklist.get("flask")) is not list or
            not worklist["flask"]):
        out["requires"].append("COMPLETE_SEALED_V281_FLASK_WORKLIST_REQUIRED")
        return out
    if (type(native_numeric) is not dict or
            type(native_numeric.get("flask")) is not list or
            type(source_choices) is not dict):
        out["requires"].append("EXACT_NATIVE_FLASK_OBSERVATIONS_REQUIRED")
        return out
    planned=worklist["flask"]
    measured=native_numeric["flask"]
    planned_by_id={x.get("physical_item_id"):x for x in planned}
    measured_by_id={x.get("physical_item_id"):x for x in measured}
    need(len(planned_by_id)==len(planned) and
         len(measured_by_id)==len(measured),
         "V216_F_PREVIEW_DUPLICATE_PHYSICAL_ITEMS")
    if (not measured_by_id or
            not set(measured_by_id)<=set(planned_by_id) or
            any(measured_by_id[item_id].get("status")!=
                    "SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY" or
                measured_by_id[item_id].get("simc_input_token")!=
                    planned_by_id[item_id].get("simc_input_token") or
                measured_by_id[item_id].get("crafting_quality")!=
                    planned_by_id[item_id].get("crafting_quality")
                for item_id in measured_by_id)):
        out["requires"].append("ORIGINAL_OBSERVED_FLASK_SOURCE_PENDING")
        return out
    # Different effects are separate options, not a numerical competition:
    # never pick one family just because another is not yet measured.
    families=set()
    for row in planned:
        token=row["simc_input_token"]
        suffix="_"+str(row["crafting_quality"])
        families.add(token[:-len(suffix)] if token.endswith(suffix) else
                     "item_"+str(row["physical_item_id"]))
    if len(families)!=1:
        out["requires"].append("FLASK_EFFECT_FAMILY_NOT_UNAMBIGUOUS")
        return out
    groups=source_choices.get("flask_quality_groups_observed_unadmitted")
    if type(groups) is not list or len(groups)!=1:
        out["requires"].append("FLASK_EFFECT_FAMILY_NOT_UNAMBIGUOUS")
        return out
    group=groups[0]
    chosen=group.get("highest_observed_quality_item_id_unadmitted")
    if (group.get("status") not in (
            "TOP_QUALITY_AMONG_OBSERVED_ONLY",
            "ONLY_ONE_QUALITY_OBSERVED") or
            chosen not in measured_by_id or
            set(group.get("observed_item_ids",[]))!=set(measured_by_id)):
        out["requires"].append("FLASK_STATIC_RATING_QUALITY_COMPARISON_PENDING")
        return out
    return {**out,
            "status":"ONE_OBSERVED_FLASK_NO_OIL_NUMERIC_PREVIEW_UNADMITTED",
            "selected_physical_items_unadmitted":{
                "flask_item_id":chosen,"oil_item_ids_by_hand":{}},
            "requires":(["G_AND_PHYSICAL_J_PREVIEW_REQUIRED"]
                        if missing_G_J else [])+
                       ["F_ORIGINAL_NATIVE_RECEIPTS_REQUIRED",
                        "O_EXPLICIT_NONE_NOT_IMPLIED"]}


def _zero_history_selected_F_O_v222_reconcile(*, selected, numeric,
                                             choices, existing_budget,
                                             budget_evidence):
    """Check selected exact physical F/O against ORIGINAL v222 arithmetic.

    A successful comparison is numeric/source-only; it never authenticates
    quality coverage, socket legality, weapon minimum ilvl or product READY.
    Missing physical Native facts remain PENDING, not zero. Selected no-oil
    is an explicit empty hand mapping and legitimately has fixed O=0.
    """
    out={
        "status":"SELECTED_PHYSICAL_F_O_SOURCE_PENDING",
        "selected_physical_items":selected,
        "missing":[],"matched_f":None,"matched_o_by_hand":{},
        "v222_numbers_reconciled":False,
        "source_admission_performed_here":False,
        "environment_ready":False,"user_selectable":False,
        "new_native_calls":0,"network_calls":0}
    need(type(numeric) is dict and type(choices) is dict,
         "V216_SELECTED_PHYSICAL_NUMERIC_AND_MASK_REQUIRED")
    found=[x for x in numeric.get("flask",[])
           if x["physical_item_id"]==selected["flask_item_id"]]
    need(len(found)<=1,"V216_SELECTED_FLASK_DUPLICATE_OBSERVATION")
    flask=found[0] if found else None
    if flask is None or flask["status"]!=(
            "SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY"):
        out["missing"].append("SELECTED_FLASK_STATIC_NATIVE_PENDING")
    else:
        # The selected F scalar is only the sum of the SAME original
        # v281 physical item and v278 SimC static CHMV vector. No effect
        # mechanism reimplementation, historical constants or extra Native.
        fvec=flask.get("static_CHMV_vector_unadmitted")
        need(type(fvec) is dict and
             set(fvec)==set(season_budget_contract.STATS) and
             all(type(fvec[s]) is int and fvec[s]>=0
                 for s in season_budget_contract.STATS) and
             sum(fvec.values())>0 and
             sum(fvec.values())==flask.get("rating_candidate_unadmitted") and
             type(flask.get("crafting_quality")) is int and
             flask["crafting_quality"]>=0 and
             type(flask.get("simc_input_token")) is str and
             type(flask.get("physical_item_source_candidate_sha256")) is str and
             season_budget_contract.SHA.fullmatch(
                 flask["physical_item_source_candidate_sha256"]) is not None,
             "V216_SELECTED_F_SIMC_NUMBER_OR_EXACT_SOURCE_DRIFT")
        out["matched_f"]={
            "physical_item_id":flask["physical_item_id"],
            "crafting_quality":flask["crafting_quality"],
            "simc_input_token":flask["simc_input_token"],
            "static_CHMV_vector":dict(fvec),
            "source_candidate_sha256":
                flask["physical_item_source_candidate_sha256"],
            "rating":flask["rating_candidate_unadmitted"],
            "simc_native_receipt_sha256":flask["simc_native_receipt_sha256"],
            "F_numeric_source_owner":"EXISTING_V281_V278_SIMC_DELTA_ONLY"}
    for hand,item_id in sorted(selected["oil_item_ids_by_hand"].items()):
        observed=[x for x in numeric.get("oil",[])
                  if x["physical_item_id"]==item_id and
                  x["selected_hand"]==hand]
        matched=[x for x in choices.get(
            "oil_representative_weapon_matches_unadmitted",[])
            if x.get("physical_item_id")==item_id and
            x.get("hand")==hand and
            x.get("status")==(
                "SAME_BUILD_REPRESENTATIVE_WEAPON_MASK_MATCH_SOURCE_ONLY")]
        need(len(observed)<=1 and len(matched)<=1,
             "V216_SELECTED_OIL_DUPLICATE_PHYSICAL_HAND_OBSERVATION")
        if (len(observed)!=1 or len(matched)!=1 or
                observed[0]["status"] not in (
                    "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY",
                    "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY") or
                observed[0]["rating_candidate_unadmitted"]!=
                    matched[0]["static_O_for_hand_unadmitted"]):
            out["missing"].append("SELECTED_OIL_"+hand.upper()+
                                  "_STATIC_OR_WEAPON_MASK_PENDING")
        else:
            out["matched_o_by_hand"][hand]={
                "physical_item_id":item_id,
                "representative_weapon_id":
                    matched[0]["selected_representative_weapon_id_unadmitted"],
                "rating":dict(observed[0]["rating_candidate_unadmitted"]),
                "simc_native_receipt_sha256":
                    observed[0]["simc_native_receipt_sha256"]}
    if out["missing"]:
        return out
    if existing_budget is None:
        out["status"]="SELECTED_PHYSICAL_F_O_OBSERVED_V222_PROOF_PENDING"
        out["missing"].append("V222_EXISTING_BUDGET_EVIDENCE_PENDING")
        return out
    need(type(existing_budget) is dict and
         type(budget_evidence) is dict and
         type(budget_evidence.get("components")) is dict and
         type(budget_evidence["components"].get("O")) is dict,
         "V216_SELECTED_V222_EXISTING_BUDGET_CONTRACT_REQUIRED")
    summed={key:0 for key in season_budget_contract.STATS}
    for candidate in out["matched_o_by_hand"].values():
        for key in summed:
            summed[key]+=candidate["rating"][key]
    need(existing_budget["F"]==out["matched_f"]["rating"] and
         existing_budget["fixed_O"]==summed and
         sorted(budget_evidence["components"]["O"].get("applied_hands",[]))==
             sorted(selected["oil_item_ids_by_hand"]),
         "V216_SELECTED_F_O_V222_PHYSICAL_RATING_OR_HANDS_CONFLICT")
    out["status"]="SELECTED_PHYSICAL_F_O_V222_ARITHMETIC_RECONCILED_UNADMITTED"
    out["v222_numbers_reconciled"]=True
    out["v222_arithmetic_unadmitted"]={
        "F":existing_budget["F"],
        "fixed_O":existing_budget["fixed_O"],
        "base_B":existing_budget["base_B"],
        "final_T":existing_budget["final_T"],
        "manual_final_T_authoritative":
            existing_budget["manual_final_T_authoritative"]}
    return out



def _zero_history_auto_v222_numeric_preview(*, preflight, native_numeric,
                                           source_choices, selected, gem_ratings,
                                           target_ilevel, manual_final_T,
                                           no_oil_is_preview_assumption=False,
                                           reference_G=None):
    """Original v222 B/T over already observed G/J/selected physical F/O.

    Deliberately unadmitted and not executable by v098/v094. It reuses
    original v277 G or an already reconciled same-season v222 G reference,
    plus v271, v281/v278 and v286 outputs. No old-season defaults. Only
    upstream source owners authenticate evidence; not this numeric adapter.
    """
    out = {"schema":"v216_zero_history_selected_v222_numeric_preview_v1",
           "status":"GJFO_SELECTED_NUMERIC_OBSERVATIONS_PENDING",
           "requires":[],"calculation":None,"selected_physical_items":selected,
           "numeric_preview_only":True,"source_authenticated":False,
           "policy_A_registered":False,"user_session_created":False,
           "environment_ready":False,"native_calls":0,"network_calls":0,
           "oil_zero_is_preview_assumption_only":no_oil_is_preview_assumption}
    need(type(selected) is dict and type(native_numeric) is dict
         and type(source_choices) is dict,
         "V216_AUTO_NUMERIC_SELECTED_SOURCES_INVALID")
    need(type(no_oil_is_preview_assumption) is bool
         and (not no_oil_is_preview_assumption
              or not selected.get("oil_item_ids_by_hand")),
         "V216_NO_OIL_PREVIEW_SCOPE_INVALID")
    if preflight is None:
        out["requires"].append("CURRENT_V213_PREFLIGHT_PENDING")
        return out
    g = (_reference_G_numeric_input(reference=reference_G,
             preflight=preflight,target_ilevel=target_ilevel)
         if reference_G is not None else
         _zero_history_G_numeric_input_from_preflight(
             preflight=preflight,target_ilevel=target_ilevel))
    j = preflight.get("physical_gem_J_arithmetic_unadmitted")
    # Policy: J is the ordinary-gem NOMINAL secondary-rating budget.
    # No special is needed for the four ordinary gem default.
    # An optional special's raw-static observation is NOT an extra J component or
    # a reason to block J arithmetic. Native candidate reconciliation still
    # owns the final 4-stat vector; do not reimplement the special effect.
    out["J_accounting_policy"]="ORDINARY_GEM_NOMINAL_SECONDARY_SUM_ONLY"
    out["special_gem_effect_owner"]="SIMC_PROFILE"
    if g is None:
        # Native G is optional when a valid same-season G reference exists.
        out["requires"].append("SAME_SEASON_G_BUDGET_SOURCE_PENDING")
    if j is None:
        out["requires"].append("V271_PHYSICAL_GEM_J_NUMERIC_PENDING")
    flask_rows=[x for x in native_numeric.get("flask",[])
                if x["physical_item_id"]==selected["flask_item_id"]]
    need(len(flask_rows)<=1,"V216_AUTO_SELECTED_FLASK_DUPLICATED")
    f=flask_rows[0] if flask_rows else None
    if f is None or f["status"]!="SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY":
        out["requires"].append("SELECTED_FLASK_NATIVE_RATING_PENDING")
    oils={}
    for hand,item_id in sorted(selected["oil_item_ids_by_hand"].items()):
        observed=[x for x in native_numeric.get("oil",[])
                  if x["physical_item_id"]==item_id and
                  x["selected_hand"]==hand]
        matched=[x for x in source_choices.get(
            "oil_representative_weapon_matches_unadmitted",[])
                 if x.get("physical_item_id")==item_id and
                 x.get("hand")==hand and x.get("status")==(
                     "SAME_BUILD_REPRESENTATIVE_WEAPON_MASK_MATCH_SOURCE_ONLY")]
        need(len(observed)<=1 and len(matched)<=1,
             "V216_AUTO_SELECTED_OIL_DUPLICATED")
        if (len(observed)!=1 or len(matched)!=1 or
            observed[0]["status"] not in (
                "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY",
                "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY")
            or observed[0]["rating_candidate_unadmitted"]!=
               matched[0]["static_O_for_hand_unadmitted"]):
            out["requires"].append("SELECTED_OIL_"+hand.upper()+
                                    "_NATIVE_OR_WEAPON_MASK_PENDING")
        else:
            oils[hand]={"native":observed[0],"mask":matched[0]}
    if out["requires"]:
        return out
    need(type(g) is dict and type(j) is dict
         and type(gem_ratings) is dict
         and g.get("status") in (
             "NATIVE_G_NUMERIC_SOURCE_ONLY_JFO_AND_ADMISSION_PENDING",
             "V222_SAME_SEASON_REFERENCE_G_NUMERIC_UNADMITTED")
         and j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
         and j.get("game_socket_legality_verified_here") is False,
         "V216_AUTO_G_J_SOURCE_ONLY_IDENTITY_REQUIRED")
    stats=season_budget_contract.STATS
    oil_vector={stat:sum(row["native"]["rating_candidate_unadmitted"][stat]
                          for row in oils.values()) for stat in stats}
    catalog={"game_build":preflight["game_build"],
             "simc_revision":preflight["simc_revision"],
             "manifest_sha256":
                 preflight["source_catalog_manifest_sha256"]}
    manifest_sha=catalog["manifest_sha256"]
    def comp(rating,sha):
        return {"rating":rating,"game_build":catalog["game_build"],
                "source_catalog_manifest_sha256":manifest_sha,
                "source_sha256":sha,
                "source_verification":"UNADMITTED_NUMERIC_OBSERVATION"}
    def source_sha(*,kind,items):
        return digest(canonical({"kind":kind,"items":items}).encode("utf8"))
    j_identity={"layout":preflight["physical_gem_layout_unadmitted"],
                "rating_by_id":gem_ratings}
    # Only the NEW raw-source fallback carries v266/v221 origin. Preserve
    # the exact historical explicit-gem SHA and its existing cache identity.
    if j.get("rating_origin")== "V266_RAW_SAME_BUILD_EFFECT_POINTS_ONLY":
        j_identity["raw_points_source_sha256"]=j["source_enchant_sha256"]
        j_identity["source_v221_stage_receipt_sha256"]=j.get(
            "source_v221_stage_receipt_sha256")
    if j.get("rating_origin")=="SEASON_NOMINAL_PER_ITEM_TOTAL_SOURCE":
        j_identity["season_nominal_source_sha256"]=j[
            "nominal_source_sha256"]
        j_identity["source_v221_stage_receipt_sha256"]=j.get(
            "source_v221_stage_receipt_sha256")
    j_sha=source_sha(kind="physical_gem_layout_and_ratings",
                    items=j_identity)
    f_sha=source_sha(kind="selected_flask_original_v278_receipts",
                    items={"item_id":f["physical_item_id"],
                           "candidate_sha256":
                               f["physical_item_source_candidate_sha256"],
                           "native_receipts":
                               f["simc_native_receipt_sha256"],
                           "static_vector":
                               f["static_CHMV_vector_unadmitted"]})
    oil_receipts=[{
        "hand":hand,
        "item_id":part["native"]["physical_item_id"],
        "native_receipts":part["native"]["simc_native_receipt_sha256"],
        "candidate_sha256":
            part["native"]["physical_item_source_candidate_sha256"],
        "representative_weapon_id":
            part["mask"]["selected_representative_weapon_id_unadmitted"]}
        for hand,part in sorted(oils.items())]
    oil_sha=source_sha(kind="selected_oil_hands_and_v286_mask",
                      items=oil_receipts)
    evidence={
        "schema":season_budget_contract.SCHEMA,
        "game_build":catalog["game_build"],
        "simc_revision":catalog["simc_revision"],
        "source_catalog_manifest_sha256":manifest_sha,
        "source_catalog_artifact_sha256":
            preflight["source_artifact_sha256"],
        "target_ilevel":target_ilevel,
        "components":{
            "G":{**comp(g["standardized_G"],g["native_json2_sha256"]),
                 **({"standardization":g["standardization"]}
                    if g.get("standardization") is not None else {})},
            "J":comp(j["J_candidate_unadmitted"],j_sha),
            "F":comp(f["rating_candidate_unadmitted"],f_sha),
            "O":(season_budget_contract.explicit_no_oil_component(
                game_build=catalog["game_build"],
                source_catalog_manifest_sha256=manifest_sha,
                selected_oil_item_ids_by_hand=selected["oil_item_ids_by_hand"])
                if (not selected["oil_item_ids_by_hand"] and
                    not no_oil_is_preview_assumption) else
                {**comp(oil_vector,oil_sha),
                 "applied_hands":sorted(oils),
                 "weapon_applicability_verified":False,
                 "source_mask_matches_all_selected_only":True})},
        "fixed_L":{k:0 for k in stats},
        "fixed_E":{k:0 for k in stats},
        "G_reference_excludes_selected_E":True}
    if (not selected["oil_item_ids_by_hand"] and
            not no_oil_is_preview_assumption):
        # An actual explicit NONE is O=0. An automatic fallback is only
        # a preview assumption and must not claim the user's selection.
        oil_sha=evidence["components"]["O"]["source_sha256"]
    try:
        calculation=season_budget_contract.preprofile_budget(
            source_catalog=catalog,
            source_artifact_sha256=preflight["source_artifact_sha256"],
            evidence=evidence,target_ilevel=target_ilevel,
            manual_final_T=manual_final_T,numeric_preview_only=True)
    except season_budget_contract.SeasonBudgetBlocked as exc:
        raise EnvironmentBuildBlocked(
            "V216_AUTO_SELECTED_V222_NUMERIC_INVALID:"+str(exc)) from exc
    out.update({
        "status":"SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED",
        "calculation":calculation,
        "numeric_receipt_identities":{
            **({"G_native_json2_sha256":g["native_json2_sha256"]}
               if g["status"] ==
               "NATIVE_G_NUMERIC_SOURCE_ONLY_JFO_AND_ADMISSION_PENDING"
               else {"G_same_season_reference_source_sha256":
                     g["native_json2_sha256"]}),
            "J_physical_layout_rating_sha256":j_sha,
            "F_selected_item_native_sha256":f_sha,
            "O_selected_hands_native_mask_sha256":oil_sha},
        "L_E_unselected_plain_representative_only":True,
        "unknown_oil_not_treated_as_zero":True})
    return out



def _automatic_environment_numeric_preview(numeric):
    """Separate a reusable source reference from one user's manual target.

    Retain the original diagnostic and exact F/O/source ownership. Only the
    installation-facing B/T projection changes; this is not new evidence.
    """
    if (type(numeric) is not dict or
            type(numeric.get("calculation")) is not dict or
            numeric["calculation"].get("manual_final_T_authoritative") is not True):
        return numeric
    calc=numeric["calculation"]
    B,T=season_budget_contract._target_total(
        calc["reference_B"],calc["J"],calc["F"],
        calc["fixed_L"],calc["fixed_E"],sum(calc["fixed_O"].values()),None)
    return {**numeric,"calculation":{**calc,"base_B":B,"final_T":T,
            "manual_final_T_authoritative":False}}


def _zero_history_v098_profile_source_inputs(*, numeric_preview,
                                             physical_sources,weapon_source=None):
    """Direct v216 observed ItemID/token/O -> existing v098 source-only path.

    This is JSON plumbing of the already selected v281/v278/v286 receipts,
    not independently authenticated options or a runnable product manifest.
    """
    need(type(numeric_preview) is dict and
         type(physical_sources) is dict,
         "V216_V098_SELECTED_PROFILE_INPUT_OBJECTS_REQUIRED")
    if numeric_preview.get("status")!=(
            "SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED"):
        return None
    selected=numeric_preview["selected_physical_items"]
    flasks=[x for x in physical_sources.get("flask",[])
            if x.get("physical_item_id")==selected["flask_item_id"]]
    need(len(flasks)==1 and flasks[0].get("status")==(
             "SIMC_NATIVE_STATIC_NUMBER_SOURCE_ONLY"),
         "V216_V098_SELECTED_FLASK_SOURCE_DRIFT")
    flask=flasks[0]
    by_hand={}
    weapon_scope={}
    for hand,item_id in selected["oil_item_ids_by_hand"].items():
        options=[row for row in physical_sources.get("oil",[])
                 if row.get("physical_item_id")==item_id and
                 row.get("selected_hand")==hand]
        need(len(options)==1 and options[0].get("status") in (
                 "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY",
                 "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY"),
             "V216_V098_SELECTED_OIL_SOURCE_DRIFT")
        row=options[0]
        by_hand[hand]={
            "physical_item_id":item_id,
            "simc_input_token":row["simc_input_token"],
            "static_CHMV_vector":dict(row["static_CHMV_vector_unadmitted"])}
        # Carry the existing v286/v296 evidence into the exact saved
        # runtime snapshot, not a second oil catalogue or budget owner.
        if weapon_source is not None:
            calc=numeric_preview["calculation"]
            _,weapon_rows=_oil_weapon_source_rows(
                weapon_source=weapon_source,game_build=calc["game_build"],
                simc_revision=calc["simc_revision"])
            matched=_oil_exact_weapon_match(row,weapon_rows)
            masks=matched.get("weapon_use_masks_source_only") if matched else None
            if type(masks) is dict:
                weapon_scope[hand]={
                    "physical_item_id":item_id,
                    "simc_input_token":row["simc_input_token"],
                    "masks":dict(masks),
                    "source_min_ilevel":row["source_min_ilevel"],
                    "source_max_ilevel":row["source_max_ilevel"],
                    "scaled_rating_ilevel":(
                        calc["target_ilevel"] if row["status"]==
                        "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY" else None)}
    return {
        "schema":"v098_internal_season_profile_inputs_v1",
        **({"oil_weapon_scope_source_only":weapon_scope}
           if weapon_scope and set(weapon_scope)==set(by_hand) else {}),
        "v216_numeric_preview":numeric_preview,
        "flask":{"physical_item_id":flask["physical_item_id"],
                 "simc_input_token":flask["simc_input_token"],
                 "static_CHMV_vector":dict(
                     flask["static_CHMV_vector_unadmitted"])},
        "oil_by_hand":by_hand}



def _sealed_v233_precombat_F_O_profile(*,stage_root,source_profile_path):
    """Reuse the verified G gear but supply v269's precombat snapshot APL.

    v233's input remains pristine for static G, while v278 pairs are keyed
    by an immutable derived profile and original v217 source identity.
    This is an APL input connection, NOT a consumable effect implementation.
    """
    root=pathlib.Path(stage_root).resolve(strict=True)
    path=pathlib.Path(source_profile_path)
    need(root.is_dir() and not root.is_symlink() and
         path.is_file() and not path.is_symlink() and
         path.resolve().is_relative_to(root) and
         0<path.stat().st_size<=4_000_000,
         "V216_AUTO_F_O_V233_SOURCE_PROFILE_REQUIRED")
    original=path.read_bytes()
    try:
        raw=original.decode("utf8")
    except UnicodeError as exc:
        raise EnvironmentBuildBlocked(
            "V216_AUTO_F_O_V233_PROFILE_UTF8_INVALID") from exc
    lines=raw.splitlines()
    need(not any(line.strip().startswith("actions.precombat") for line in lines)
         and not any(line.partition("=")[0].strip() in
             ("flask","food","potion","augmentation","temporary_enchant",
              "iterations","json2","profileset.") for line in lines),
         "V216_AUTO_F_O_G_SOURCE_PROFILE_ALREADY_HAS_APL_OR_OPTIONS")
    prepared=(raw.rstrip()+"\n"+
              "actions.precombat=flask\n"+
              "actions.precombat+=/snapshot_stats\n")
    encoded=prepared.encode("utf8")
    key=simc_source.digest(original)[:24]
    output="source/v278_v233_precombat_"+key+".simc"
    saved=root/output
    receipt=stage_engine.execute_stage(
        root=root,stage_id="fresh-v278-precombat-"+key,
        stage_version="v233-v269-flask-before-snapshot-v1",
        inputs={"source_profile_sha256":simc_source.digest(original),
                "derived_profile_sha256":simc_source.digest(encoded),
                "connection":"v269-flask-snapshot-precombat"},
        outputs={"profile":output},
        execute=lambda: (saved.parent.mkdir(parents=True,exist_ok=True),
                         saved.write_bytes(encoded)),
        validate=lambda files:(
            not files["profile"].is_symlink() and
            files["profile"].read_bytes()==encoded))
    need(receipt.get("status") in
         ("EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED"),
         "V216_AUTO_F_O_PRECOMBAT_PROFILE_SEAL_INVALID")
    return str(saved.resolve())



def _prioritize_highest_source_quality_F(worklist):
    """Top source quality per SimC token stem for measurement ONLY.

    No independent same-effect proof, quality admission, or stat mechanism.
    Ambiguous unmatched names and top-quality ties remain distinct.
    """
    need(type(worklist) is list and len(worklist)<=128,
         "V216_F_SOURCE_QUALITY_WORKLIST_INVALID")
    groups={}
    for row in worklist:
        need(type(row) is dict and type(row.get("physical_item_id")) is int
             and row["physical_item_id"]>0
             and type(row.get("simc_input_token")) is str
             and bool(row["simc_input_token"])
             and type(row.get("crafting_quality")) is int
             and row["crafting_quality"]>=0,
             "V216_F_SOURCE_QUALITY_ROW_INVALID")
        token,quality=row["simc_input_token"],row["crafting_quality"]
        suffix="_"+str(quality)
        key=(("stem",token[:-len(suffix)])
             if token.endswith(suffix) and len(token)>len(suffix)
             else ("item",row["physical_item_id"]))
        groups.setdefault(key,[]).append(row)
    top={id(row) for rows in groups.values()
         for row in rows if row["crafting_quality"]==
         max(x["crafting_quality"] for x in rows)}
    selected=[row for row in worklist if id(row) in top]
    need(len(selected)==len(top),"V216_F_QUALITY_ROW_IDENTITY_DRIFT")
    return {"selected":selected,"all_source_candidates":len(worklist),
            "deferred_lower_source_qualities":len(worklist)-len(selected),
            "distinct_source_token_families":len(groups),
            "effect_equivalence_verified":False,
            "quality_and_use_admitted":False,
            "new_native_calls":0,"network_calls":0}



def _auto_default_F_from_sealed_v281_worklist(plan):
    """Pick one representative source-quality F before any Native subprocess.

    Default for the environment B/T baseline, NOT a class preference,
    effect equivalence assertion, or registration of other F variants.
    The original v281 binding and v278 Native remain authoritative.
    """
    out={"status":"AUTO_DEFAULT_F_PHYSICAL_SOURCE_PENDING",
         "selected_physical_items_unadmitted":None,"requires":[],
         "selection_basis":"CANONICAL_HIGHEST_SOURCE_QUALITY_FLASK_FAMILY",
         "not_spec_default_or_stat_optimization":True,
         "simc_quality_effect_unverified":True,
         "environment_ready":False,"new_native_calls":0,"network_calls":0}
    if (type(plan) is not dict or plan.get("status")!=
            "MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED"
            or type(plan.get("flask")) is not list or not plan["flask"]):
        out["requires"].append("AUTO_F_SEALED_PHYSICAL_WORKLIST_PENDING")
        return out
    prioritized=_prioritize_highest_source_quality_F(plan["flask"])
    by_family={}
    for item in prioritized["selected"]:
        token,quality=item["simc_input_token"],item["crafting_quality"]
        suffix="_"+str(quality)
        # v281 emits the exact unranked token for crafting_quality=0.
        # A genuine unranked item can be the season baseline too. Keep
        # these independent from ranked stems, and reject token collisions.
        if quality==0:
            if not consumable_simc_relation.TOKEN_CHARS.fullmatch(token):
                continue
            by_family.setdefault(("unranked",token),[]).append(item)
        elif token.endswith(suffix) and len(token)>len(suffix):
            by_family.setdefault(("ranked",token[:-len(suffix)]),[]).append(item)
    # A tied physical product with the same highest-quality SimC token
    # requires an explicit selection rather than an arbitrary ItemID.
    token_counts={}
    for item in plan["flask"]:
        token=item["simc_input_token"]
        token_counts[token]=token_counts.get(token,0)+1
    eligible=[item for group in by_family.values() if len(group)==1
              for item in group if token_counts[item["simc_input_token"]]==1]
    if not eligible:
        out["requires"].append("AUTO_F_HIGHEST_SOURCE_QUALITY_UNAMBIGUOUS_ITEM_PENDING")
        return out
    selected=min(eligible,key=lambda item:(
        item["simc_input_token"],item["physical_item_id"]))
    out.update({
        "status":"AUTO_DEFAULT_F_SOURCE_ITEM_SELECTED_UNADMITTED",
        "selected_physical_items_unadmitted":{
            "flask_item_id":selected["physical_item_id"],
            "oil_item_ids_by_hand":{}},
        "selected_source_quality":selected["crafting_quality"],
        "selected_source_token":selected["simc_input_token"],
        "all_source_candidates":len(plan["flask"]),
        "highest_source_quality_candidates":
            prioritized["all_source_candidates"]-
            prioritized["deferred_lower_source_qualities"],
        "distinct_flask_families":len(by_family)})
    return out


def _reuse_installed_selected_F_native(*,compilation,source,binary,target_ilevel):
    """Replay an installed F owner independent of the newly requested profile.

    Exact current v281 identity + authenticated installed v212 source +
    original v278 pair only. Cache-only replay uses original v269 comparison;
    no new numerical owner, READY authority, source cache or subprocess.
    """
    root=pathlib.Path(compilation["stage_root"])
    build=source.get("game_build")
    rev=compilation.get("simc_revision")
    if (binary is None or type(target_ilevel) is not int
            or type(build) is not str or not re.fullmatch(r"\d+(?:\.\d+){3}",build)
            or root.name!="wago_"+build or root.parent.name!="_fresh_season_sources"
            or root.is_symlink() or root.parent.is_symlink()
            or source.get("simc_revision")!=rev):
        return None
    root=root.resolve()
    docs,cache=root/"fresh_source",root/"source"
    if any(p.is_symlink() or not p.is_dir() for p in (docs,cache)):
        return None
    candidates={}
    for path in docs.glob("v212_installed_*.json"):
        try:
            if (path.is_symlink() or not path.is_file()
                    or path.stat().st_size>MAX_RECEIPT_BYTES):
                continue
            preview,_=environment_manifest.read_json(path,MAX_RECEIPT_BYTES)
            key=preview.get("manifest_sha256")
            meta=preview.get("official_F_physical_source")
            if (type(key) is not str or not season_budget_contract.SHA.fullmatch(key)
                    or path.name!="v212_installed_"+key[:20]+".json"
                    or preview.get("game_build")!=build
                    or preview.get("simc_revision")!=rev
                    or preview.get("target_ilevel")!=target_ilevel
                    or type(meta) is not dict
                    or meta.get("physical_item_id")!=source["physical_item_id"]
                    or meta.get("simc_input_token")!=source["simc_input_token"]
                    or meta.get("crafting_quality")!=source["crafting_quality"]):
                continue
            pair=meta.get("v278_native_pair_receipt_sha256")
            vec=meta.get("static_CHMV_vector")
            if (type(pair) is not list or len(pair)!=2
                    or not all(type(v) is str and season_budget_contract.SHA.fullmatch(v)
                               for v in pair)
                    or type(vec) is not dict or set(vec)!=set(season_budget_contract.STATS)
                    or not all(type(v) is int and v>=0 for v in vec.values())
                    or sum(vec.values())<=0):
                continue
            original=_selected_F_source_identity(
                build=build,revision=rev,item_id=source["physical_item_id"],
                quality=source["crafting_quality"],token=source["simc_input_token"],
                candidate_sha=source["source_candidate_sha256"],receipts=pair,vector=vec)
            original_sha=digest(canonical(original).encode("utf8"))
            if (meta.get("original_F_source_sha256")!=original_sha
                    or meta.get("source_verification")!="EXACT_NATIVE"):
                continue
            if candidates.get(tuple(pair))==vec:
                # The same already authenticated F owner is sufficient.
                continue
            verified=find_verified_installed_season_environment(
                root.parent.parent,target_ilevel,expected_game_build=build,
                expected_installed_manifest_sha256=key,exact_catalog_documents=True)
            if verified is None:
                continue
            doc,_=verified
            if (doc.get("manifest_sha256")!=key
                    or doc.get("game_build")!=build
                    or doc.get("simc_revision")!=rev
                    or doc.get("target_ilevel")!=target_ilevel
                    or doc.get("official_F_physical_source")!=meta
                    or doc.get("official_F")!=sum(vec.values())
                    or (doc.get("trusted_budget_component_source_identities") or {}).get("F")!={
                        "source_sha256":original_sha,"source_verification":"EXACT_NATIVE"}):
                continue
            if tuple(pair) in candidates and candidates[tuple(pair)]!=vec:
                return None
            candidates[tuple(pair)]=dict(vec)
        except (OSError,ValueError,TypeError,KeyError,
                environment_manifest.EnvironmentBlocked):
            continue
    if not candidates or any(v!=next(iter(candidates.values())) for v in candidates.values()):
        return None
    wanted={p[0] for p in candidates}
    for folder in sorted(cache.glob("v278_baseline_*")):
        try:
            receipt=folder/"receipt.json"
            if (folder.is_symlink() or not folder.is_dir()
                    or receipt.is_symlink() or not receipt.is_file()
                    or not 0<receipt.stat().st_size<=native_effect_pair.MAX_RECEIPT):
                continue
            raw=receipt.read_bytes()
            baseline_sha=digest(raw)
            if baseline_sha not in wanted:
                continue
            identity=json.loads(raw)["identity"]
            profile_sha=identity["source_profile_sha256"]
            if (identity.get("simc_revision")!=rev or type(profile_sha) is not str
                    or not season_budget_contract.SHA.fullmatch(profile_sha)):
                continue
            for profile in sorted(cache.glob("v278_v233_precombat_*.simc")):
                if (profile.is_symlink() or not profile.is_file()
                        or not 0<profile.stat().st_size<=native_effect_pair.MAX_PROFILE
                        or native_effect_pair.file_sha(profile)!=profile_sha):
                    continue
                observation=native_effect_pair.measure(
                    stage_root=root,source_profile_path=profile,binary=binary,
                    simc_revision=rev,kind="flask",token=source["simc_input_token"],
                    cache_only=True)
                actual=tuple(r["receipt_sha256"] for r in
                             observation.get("native_case_receipts",[]))
                if (actual in candidates and actual[0]==baseline_sha
                        and observation.get("new_native_calls")==0
                        and observation.get("status")==
                            "SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED"
                        and observation.get("static_CHMV_candidate")==candidates[actual]):
                    return observation
        except (OSError,ValueError,TypeError,KeyError):
            # Unusable historical proof does not authorize skipping the
            # current original measurement or mutating the old attempt.
            continue
    return None


def _selected_F_source_identity(*,build,revision,item_id,quality,token,
                                candidate_sha,receipts,vector):
    """The original F owner identity, shared by observation and replay."""
    return {"kind":"selected_flask_SimC_static_F",
            "game_build":build,"simc_revision":revision,"physical_item_id":item_id,
            "crafting_quality":quality,"simc_input_token":token,
            "source_candidate_sha256":candidate_sha,
            "native_pair_receipt_sha256":list(receipts),
            "static_CHMV_vector":dict(vector)}


def _auto_F_native_from_sealed_v281(*,collected,compilation,binary,
                                      kind="flask",max_new_native_calls=8,
                                      selected_item_id=None,
                                      reuse_installed_F_at_ilevel=None):
    """Shared sealed F/O Native opt-in; original F entry point is preserved.

    v281 owns exact physical ID/hand/source evidence and v278 owns immutable
    SimC attempts and cache. Measurement is never product admission.
    """
    need(kind in ("flask","temporary_enchant") and
         type(max_new_native_calls) is int and
         0<=max_new_native_calls<=8 and
         (selected_item_id is None or
          (kind=="flask" and type(selected_item_id) is int and
           selected_item_id>0)),
         "V216_AUTO_F_O_NATIVE_BUDGET_OR_KIND_INVALID")
    oil=(kind=="temporary_enchant")
    label="O" if oil else "F"
    family="oil" if oil else "flask"
    out={"status":"AUTO_"+label+"_SOURCE_OR_PROFILE_PENDING","requires":[],
         "per_item":[],"new_native_calls":0,label+"_approved":False,
         "environment_ready":False}
    work=compilation.get("automatic_F_O_measurement_candidates_unadmitted")
    probe=collected.get("fresh_one_spec_physical_G_probe") or {}
    source_profile=(probe.get("profile_path") if type(probe) is dict and
                    type(probe.get("source_stage")) is dict and
                    probe["source_stage"].get("status") in (
                        "EXECUTED_AND_SEALED","REUSED_VERIFIED",
                        "RECOVERED_VERIFIED") else None)
    if compilation.get("status")!=(
            "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
        out["requires"].append("AUTO_"+label+"_SAME_BUILD_COMPILER_PENDING")
    elif not source_profile:
        out["requires"].append("AUTO_"+label+"_ORIGINAL_V233_PROFILE_PENDING")
    elif type(work) is not dict or not work.get(family):
        out["requires"].append("AUTO_"+label+"_EXACT_PHYSICAL_ITEM_PENDING")
    if out["requires"]:return [],out
    worklist=work[family]
    quality_priority=None
    if not oil and selected_item_id is None:
        quality_priority=_prioritize_highest_source_quality_F(worklist)
        worklist=quality_priority["selected"]
    if selected_item_id is not None:
        # The existing v281 same-build item relation owns exact ID lookup.
        # Do not spend Native calls on unrelated flask effects or quality.
        matches=[row for row in worklist
                 if row["physical_item_id"]==selected_item_id]
        need(len(matches)<=1,"V216_SELECTED_F_DUPLICATE_V281_ITEM_ID")
        if not matches:
            out["requires"].append(
                "AUTO_F_SELECTED_EXACT_ITEM_NOT_IN_V281_SOURCE")
            return [],out
        chosen=matches[0]
        token=chosen["simc_input_token"]
        rank=chosen["crafting_quality"]
        need(type(token) is str and bool(token) and
             type(rank) is int and rank>=0,
             "V216_SELECTED_F_V281_TOKEN_QUALITY_INVALID")
        # A source rank is measurement priority, not proof that another
        # physical item dominates this explicit choice. The existing v278
        # numeric owner and selected F admission still decide its budget.
        if sum(row["simc_input_token"]==token for row in worklist)!=1:
            out["requires"].append("AUTO_F_SELECTED_PHYSICAL_TOKEN_AMBIGUOUS")
            return [],out
        worklist=matches
    # Only create a derived profile when at least one physical item will be
    # measured, never for missing IDs / ambiguous-token selections.
    # The original v233 G input and Native G receipts remain unchanged.
    prepared_profile=None
    rows=[];receipts=[];new=0
    for item in worklist:
        # A v278 paired measurement may launch 2 new subprocesses. Reserve
        # both slots; already-sealed cache hits can be revisited next Build.
        if new+2>max_new_native_calls:break
        item_id=item["physical_item_id"]
        hand=item["selected_hand"] if oil else None
        try:
            source=consumable_simc_relation.resolve_native_input(
                stage_root=compilation["stage_root"],
                relation=collected.get(
                    "fresh_consumable_simc_effect_relation"),
                build=collected["expected_game_build"],
                simc_revision=compilation["simc_revision"],
                kind=kind,item_id=item_id,hand=hand)
            need(type(source) is dict and
                 source.get("simc_input_token")==item["simc_input_token"] and
                 source.get("selected_hand")==hand and
                 all(source.get(key)==item[key] for key in
                     ("source_candidate_sha256","source_stage_receipt_sha256",
                      "flask_use_source_scope") if key in item),
                 "AUTO_"+label+"_EXACT_ITEM_SOURCE_DRIFT")
            native=(_reuse_installed_selected_F_native(
                compilation=compilation,source=source,binary=binary,
                target_ilevel=reuse_installed_F_at_ilevel)
                if not oil and selected_item_id is not None and
                   reuse_installed_F_at_ilevel is not None else None)
            reused_installed_F=native is not None
            if native is None:
                if prepared_profile is None:
                    prepared_profile=_sealed_v233_precombat_F_O_profile(
                        stage_root=compilation["stage_root"],
                        source_profile_path=source_profile)
                native=native_effect_pair.measure(
                    stage_root=compilation["stage_root"],
                    source_profile_path=prepared_profile,binary=binary,
                    simc_revision=compilation["simc_revision"],
                    kind=kind,token=source["simc_input_token"])
        except (consumable_simc_relation.SimCRelationBlocked,
                native_effect_pair.NativePairBlocked,
                OSError,KeyError,ValueError,TypeError) as exc:
            # A subprocess may already have started: never report zero calls
            # after a failure or continue launching further candidates.
            raise EnvironmentBuildBlocked(
                "V216_AUTO_"+label+"_NATIVE_OR_SOURCE_FAILED:"
                +str(exc).split(":",1)[0]) from exc
        count=native.get("new_native_calls")
        need(type(count) is int and 0<=count<=2,
             "AUTO_"+label+"_NATIVE_CALL_COUNT_INVALID")
        new+=count
        rows.append({**native,"physical_item_native_source_unadmitted":source})
        receipts.append({"physical_item_id":item_id,"selected_hand":hand,
                         "status":native["status"],"new_native_calls":count,
                         "cache_hit":count==0,
                         **({"reused_installed_F_original_pair":True}
                            if reused_installed_F else {}),
                         label+"_candidate_unadmitted":
                             native.get(label+"_candidate_unadmitted"),
                         **({"native_error":native.get("native_error"),
                             "native_log_excerpt":
                                 native.get("native_log_excerpt")}
                            if native.get("native_error") else {})})
    out.update({"status":"AUTO_"+label+"_NATIVE_MEASURED_SOURCE_ONLY",
                "total_source_candidates":len(worklist),
                 **({"all_source_candidate_count":quality_priority["all_source_candidates"],
                     "deferred_lower_quality_measurements":quality_priority["deferred_lower_source_qualities"],
                     "distinct_F_source_token_families":quality_priority["distinct_source_token_families"],
                     "source_quality_priority_only_not_policy_A":True}
                    if quality_priority is not None else {}),
                "attempted":len(receipts),
                "remaining":len(worklist)-len(receipts),
                **({"selected_exact_item_id":selected_item_id,
                    "all_source_candidate_count":len(work[family])}
                   if selected_item_id is not None else {}),
                "new_native_calls":new,"per_item":receipts,
                "requires":[("AUTO_O_QUALITY_WEAPON_HAND_AND_BUDGET_PROOF_PENDING"
                             if oil else
                             "AUTO_F_HIGHEST_QUALITY_ITEM_AND_NUMERIC_BUDGET_SOURCE_PENDING")]+
                    (["AUTO_"+label+"_NEXT_MEASUREMENT_BATCH_PENDING"]
                     if len(receipts)<len(worklist) else [])})
    return rows,out


def _stage_source_environment_only(*, compilation, preflight,
                                   target_ilevel, selected_numeric=None):
    """Seal a versioned environment UNIT with original v217; no DPS plan.

    All original same-build v191/v211/v213 and v216 preflight authentication
    already ran before this call. The artifact is always NOT INSTALLED.
    Different numeric source receipts get different content-addressed paths,
    never silently overwrite an earlier build stage or its cache.
    """
    source=pathlib.Path(compilation["source_catalog_path"]).resolve()
    stage_root=pathlib.Path(compilation["stage_root"]).resolve()
    need(source.is_file() and not source.is_symlink() and
         stage_root.is_dir() and source.is_relative_to(stage_root),
         "V216_ENVIRONMENT_STAGE_SOURCE_OUTSIDE_SEALED_WORKSPACE")
    catalog,catalog_sha=environment_manifest.read_json(source)
    document=environment_manifest.compile_fresh_source_environment(
        source_catalog=catalog,source_artifact_sha256=catalog_sha,
        preflight=preflight,compilation=compilation,
        target_ilevel=target_ilevel,selected_numeric=selected_numeric)
    key=document["manifest_sha256"][:20]
    stage_id="fresh-v212-environment-"+key
    output="fresh_source/v212_environment_"+key+".json"
    path=stage_root/output
    encoded=environment_manifest.canonical(document)+"\n"
    def execute():
        path.parent.mkdir(parents=True,exist_ok=True)
        need(not path.is_symlink(),"V216_ENVIRONMENT_STAGE_OUTPUT_SYMLINK")
        need(not path.exists(),"V216_ENVIRONMENT_STAGE_OUTPUT_UNRECEIPTED")
        path.write_text(encoded,encoding="utf8")
    def validate(files):
        saved=files["environment"]
        if saved.is_symlink() or saved.read_text(encoding="utf8")!=encoded:
            return False
        return environment_manifest.verify_fresh_source_environment(
            json.loads(saved.read_text(encoding="utf8")))
    sealed=stage_engine.execute_stage(
        root=stage_root,stage_id=stage_id,
        stage_version="v212-fresh-source-environment-1",
        inputs={"manifest_sha256":document["manifest_sha256"],
                "v216_preflight_sha256":preflight["preflight_sha256"]},
        outputs={"environment":output},execute=execute,validate=validate)
    return {"schema":environment_manifest.FRESH_SEASON_STAGE_SCHEMA,
            "status":document["status"],
            "manifest_sha256":document["manifest_sha256"],
            "original_v216_preflight_sha256":preflight["preflight_sha256"],
            "stage_status":sealed["status"],
            "stage_receipt_sha256":sealed["receipt_sha256"],
            "stage_output_path":str(path),
            "environment_ready":False,"environment_installed":False,
            "dps_optimization_required":False,
            "new_native_calls":0,"network_calls":0}



def _future_target_five_socket_plan(intrinsic_counts):
    """Propose target sockets; NEVER authenticate added sockets as intrinsic."""
    if (type(intrinsic_counts) is not dict or not intrinsic_counts or
            any(type(k) is not str or type(v) is not int or v<0 or v>3
                for k,v in intrinsic_counts.items())):
        return {"status":"J_ORIGINAL_INTRINSIC_SOCKET_SOURCE_PENDING",
                "can_place_four":False,"planned_socket_counts":None,
                "provisional_added_by_slot":{},
                "additional_source_verified":False,
                "new_native_calls":0,"network_calls":0}
    original=dict(intrinsic_counts)
    planned=dict(original)
    missing=max(0,5-sum(original.values()))
    additions={}
    # Slot feasibility is ONLY a proposal. Current-season item/use source
    # has to verify additions separately; original v232 counts remain exact.
    for slot in ("wrists","waist","head"):
        if missing<=0:break
        if slot in planned and planned[slot]==0:
            planned[slot]=1
            additions[slot]=1
            missing-=1
    can_place=missing==0
    return {
        "status":("FUTURE_FIVE_SOCKET_LAYOUT_SOURCE_ONLY"
                  if can_place else "FUTURE_FIVE_SOCKET_LAYOUT_INSUFFICIENT"),
        "can_place_four":can_place,
        "original_intrinsic_total":sum(original.values()),
        "planned_socket_total":sum(planned.values()),
        "planned_socket_counts":planned if can_place else None,
        "provisional_added_by_slot":additions,
        "additional_source_verified":not bool(additions),
        "new_native_calls":0,"network_calls":0}


def _existing_v280_season_socket_item_source(collected, compilation):
    """Read the SAME sealed item-use join for socket-item discovery hints.

    No extra CSV/HTTP, Native, separate effect interpreter, or J admission.
    Names and on-use spell links only narrow the existing source inspection;
    they cannot establish season-specific use rights or bonus-slot ownership.
    """
    out={"schema":"v216_existing_v280_socket_item_source_v1",
         "status":"SAME_BUILD_SOCKET_ITEM_SOURCE_PENDING",
         "physical_candidates_unadmitted":[],"candidate_count":0,
         "source_sha256":None,"v280_stage_receipt_sha256":None,
         "same_build_source":False,"slot_application_verified":False,
         "j_budget_admitted":False,"environment_ready":False,
         "new_native_calls":0,"network_calls":0}
    if type(collected) is not dict or type(compilation) is not dict:
        return out
    entry=collected.get("fresh_consumable_item_spell_source") or {}
    stage=entry.get("source_stage") or {}
    if (entry.get("status")!="ITEM_USE_SPELL_SOURCE_JOINED_UNADMITTED"
            or stage.get("status") not in
                ("EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
            or type(stage.get("receipt_sha256")) is not str or
            season_budget_contract.SHA.fullmatch(
                stage["receipt_sha256"]) is None):
        return out
    root=pathlib.Path(compilation.get("stage_root") or "").resolve()
    filename=entry.get("candidate_path")
    need(type(filename) is str and bool(filename) and root.is_dir() and
         not root.is_symlink(),"V216_SOCKET_V280_STAGE_ROOT_REQUIRED")
    candidate=pathlib.Path(filename)
    need(candidate.is_file() and not candidate.is_symlink() and
         candidate.resolve().is_relative_to(root) and
         candidate.resolve().parent==root/"source" and
         0<candidate.stat().st_size<=10_000_000,
         "V216_SOCKET_V280_SEALED_CANDIDATE_REQUIRED")
    # A stage summary alone is not content authentication: recheck the
    # original v217 receipt and candidate output SHA before using its
    # item→on-use spell hints in the selected B10 source preview.
    stage_id=stage.get("stage_id")
    need(stage_id in ("fresh-consumable-item-use-spell-source",
                      "fresh-consumable-item-use-spell-source-other"),
         "V216_SOCKET_V280_STAGE_ID_DRIFT")
    receipt=stage_engine._read_receipt(
        root/".stage_receipts"/(stage_id+".json"))
    relative=(stage.get("output_paths") or {}).get("candidate")
    need(type(relative) is str and
         receipt.get("stage_id")==stage_id and
         receipt.get("stage_version")==stage.get("stage_version") and
         receipt.get("receipt_sha256")==stage["receipt_sha256"] and
         receipt.get("status")=="COMPLETE" and
         receipt.get("output_paths",{}).get("candidate")==relative and
         (root/relative).resolve()==candidate.resolve(),
         "V216_SOCKET_V280_ORIGINAL_RECEIPT_DRIFT")
    raw=candidate.read_bytes()
    need(receipt.get("outputs",{}).get("candidate",{}).get("sha256")==
         digest(raw),"V216_SOCKET_V280_ORIGINAL_OUTPUT_SHA_DRIFT")
    doc=json.loads(raw)
    build=collected.get("expected_game_build")
    meta=doc.get("item_use_spell_join") or {}
    source=doc.get("source") or {}
    need(doc.get("schema")==consumable_item_candidates.SCHEMA and
         source.get("wago_snapshot_build")==build and
         meta.get("schema")==item_spell_bridge.SCHEMA and
         meta.get("game_build")==build and meta.get("source_only") is True
         and doc.get("automatic_ui_promotion") is False and
         type(doc.get("items")) is list and len(doc["items"])<=50000,
         "V216_SOCKET_V280_SAME_BUILD_ITEM_JOIN_DRIFT")
    candidates=[]
    for item in doc["items"]:
        if type(item) is not dict:
            continue
        name=item.get("name_enUS")
        effect=item.get("item_effect_source") or {}
        # Name hints do not establish a socket-adding spell or game-legal
        # use. Preserve both PvE and PvP items as unadmitted candidates.
        label=(name.casefold().replace("’","'")
               if type(name) is str else "")
        hint=any(token in label for token in
                 ("jewelbinder","jeweler's setting","jewelers setting"))
        if (hint and item.get("kind")=="item_enhancement"
                and item.get("ui_selectable") is False
                and type(item.get("item_id")) is int and item["item_id"]>0
                and effect.get("status")==
                    "EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"
                and type(effect.get("on_use_spell_ids")) is list
                and bool(effect["on_use_spell_ids"])
                and all(type(i) is int and i>0
                        for i in effect["on_use_spell_ids"])):
            candidates.append({
                "physical_item_id":item["item_id"],
                "name_from_same_build":name,
                "observed_on_use_spell_ids":
                    sorted(set(effect["on_use_spell_ids"])),
                "expansion_id":item.get("expansion_id"),
                "source_only":True,
                "game_socket_legal_verified":False,
                "same_season_item_applicability_verified":False,
                "pvp_or_pve_not_inferred_from_name":True})
    candidates.sort(key=lambda x:(x["physical_item_id"],
                                  x["name_from_same_build"]))
    return {**out,
        "status":("SAME_BUILD_SOCKET_ITEM_USE_CANDIDATES_UNADMITTED"
                  if candidates else
                  "NO_MATCH_IN_EXISTING_V280_CONSUMABLE_SCOPE"),
        "physical_candidates_unadmitted":candidates,
        "candidate_count":len(candidates),
        "source_sha256":digest(raw),
        "v280_stage_receipt_sha256":stage["receipt_sha256"],
        "same_build_source":True}


def _existing_v281_season_socket_spell_effect_source(
        collected, compilation, v280_preview):
    """Join the already-sealed ORIGINAL v281 SpellEffect rows to v280 hints.

    The v281 producer watches exact *on-use* SpellIDs. A separate spell with
    the same name (e.g. 1297709) is not silently declared to be triggered by
    Miasmic on-use 1309820. Effects remain source data, not gameplay logic.
    """
    out={"schema":"v216_existing_v281_socket_spell_effect_source_v1",
         "status":"SAME_BUILD_SOCKET_SPELL_EFFECT_SOURCE_PENDING",
         "spell_effect_candidates_unadmitted":[],"candidate_count":0,
         "source_sha256":None,"v281_stage_receipt_sha256":None,
         "same_build_source":False,"effect_chain_verified":False,
         "slot_application_verified":False,"j_budget_admitted":False,
         "environment_ready":False,"new_native_calls":0,"network_calls":0}
    if (type(collected) is not dict or type(compilation) is not dict or
        type(v280_preview) is not dict or
        v280_preview.get("same_build_source") is not True or
        v280_preview.get("candidate_count",0)==0):
        return out
    entry=collected.get("fresh_consumable_simc_effect_relation") or {}
    stage=entry.get("source_stage") or {}
    if (entry.get("status")!="SIMC_CONSUMABLE_RELATIONS_SOURCE_ONLY"
        or stage.get("status") not in
            ("EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
        or type(stage.get("receipt_sha256")) is not str or
        season_budget_contract.SHA.fullmatch(
            stage["receipt_sha256"]) is None):
        return out
    root=pathlib.Path(compilation.get("stage_root") or "").resolve()
    filename=entry.get("candidate_path")
    need(type(filename) is str and bool(filename) and root.is_dir() and
         not root.is_symlink(),"V216_SOCKET_V281_STAGE_ROOT_REQUIRED")
    candidate=pathlib.Path(filename)
    need(candidate.is_file() and not candidate.is_symlink()
         and candidate.resolve().is_relative_to(root)
         and candidate.resolve().parent==root/"source"
         and 0<candidate.stat().st_size<=5_000_000,
         "V216_SOCKET_V281_SEALED_CANDIDATE_REQUIRED")
    stage_id=stage.get("stage_id")
    need(stage_id in ("fresh-consumable-simc-spell-effect-source",
                      "fresh-consumable-simc-spell-effect-source-other"),
         "V216_SOCKET_V281_STAGE_ID_DRIFT")
    receipt=stage_engine._read_receipt(
        root/".stage_receipts"/(stage_id+".json"))
    relative=(stage.get("output_paths") or {}).get("candidate")
    need(type(relative) is str and
         receipt.get("stage_id")==stage_id
         and receipt.get("stage_version")==stage.get("stage_version")
         and receipt.get("receipt_sha256")==stage["receipt_sha256"]
         and receipt.get("status")=="COMPLETE"
         and receipt.get("output_paths",{}).get("candidate")==relative
         and (root/relative).resolve()==candidate.resolve(),
         "V216_SOCKET_V281_ORIGINAL_RECEIPT_DRIFT")
    raw=candidate.read_bytes()
    need(receipt.get("outputs",{}).get("candidate",{}).get("sha256")==
         digest(raw),"V216_SOCKET_V281_ORIGINAL_OUTPUT_SHA_DRIFT")
    doc=json.loads(raw)
    build=collected.get("expected_game_build")
    meta=doc.get("simc_relation_source") or {}
    need(doc.get("schema")==consumable_item_candidates.SCHEMA
         and doc.get("source",{}).get("wago_snapshot_build")==build
         and doc.get("item_use_spell_join",{}).get("schema")==
             item_spell_bridge.SCHEMA
         and doc.get("item_use_spell_join",{}).get("game_build")==build
         and meta.get("schema")==consumable_simc_relation.SCHEMA
         and meta.get("game_build")==build
         and doc.get("automatic_ui_promotion") is False
         and type(doc.get("items")) is list
         and len(doc["items"])<=50000,
         "V216_SOCKET_V281_SAME_BUILD_RELATION_DRIFT")
    by_id={row["item_id"]:row for row in doc["items"]
           if type(row) is dict and type(row.get("item_id")) is int}
    hints=v280_preview["physical_candidates_unadmitted"]
    need(len(by_id)==len(doc["items"])
         and type(hints) is list
         and len(hints)==v280_preview["candidate_count"],
         "V216_SOCKET_V281_ITEM_COVERAGE_DRIFT")
    results=[]
    for hint in hints:
        iid=hint["physical_item_id"]
        item=by_id.get(iid)
        need(item is not None
             and item.get("kind")=="item_enhancement"
             and item.get("ui_selectable") is False
             and item.get("name_enUS")==hint["name_from_same_build"]
             and item.get("item_effect_source",{}).get(
                 "on_use_spell_ids")==hint["observed_on_use_spell_ids"],
             "V216_SOCKET_V281_V280_ITEM_USE_DRIFT")
        effect=item.get("spell_effect_source") or {}
        rows=effect.get("observed_spell_effects")
        need(type(rows) is list and
             effect.get("on_use_spell_ids")==hint["observed_on_use_spell_ids"]
             and all(type(row) is dict
                     and type(row.get("spell_id")) is int
                     and row["spell_id"] in hint["observed_on_use_spell_ids"]
                     and type(row.get("effect")) is int
                     and type(row.get("enchant_id")) is int
                     and type(row.get("effect_index")) is int
                     and type(row.get("difficulty_id")) is int
                     for row in rows),
             "V216_SOCKET_V281_SPELL_EFFECT_ROWS_DRIFT")
        results.append({
            "physical_item_id":iid,
            "on_use_spell_ids":list(hint["observed_on_use_spell_ids"]),
            "observed_source_effect_rows":[{
                "spell_id":row["spell_id"],"effect":row["effect"],
                "effect_misc_value_0":row["enchant_id"],
                "effect_index":row["effect_index"],
                "difficulty_id":row["difficulty_id"]}
                for row in rows],
            "source_only":True,
            "game_socket_legal_verified":False,
            "triggered_effect_spell_link_verified":False})
    return {**out,"status":"SAME_BUILD_V281_SOCKET_SPELL_EFFECTS_UNADMITTED",
            "spell_effect_candidates_unadmitted":results,
            "candidate_count":len(results),
            "source_sha256":digest(raw),
            "v281_stage_receipt_sha256":stage["receipt_sha256"],
            "same_build_source":True}


def _fresh_attach_existing_v280_socket_preview(*, collected,
                                               compilation, progress,
                                               selected_roles, socket_total):
    """Attach original same-build item→spell hints only for selected 5+ gems.

    This does not alter the original v232 socket counts, authoritatively
    grant bonus sockets, or promote a v280 candidate into J/Policy A.
    """
    if (selected_roles is None or
            (socket_total<=4 and selected_roles["special_gem_id"] is None) or
            compilation.get("status")!=
                "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
        return None
    preview=_existing_v280_season_socket_item_source(
        collected,compilation)
    progress["existing_v280_socket_item_source_unadmitted"]=preview
    compilation["existing_v280_socket_item_source_unadmitted"]=preview
    # v281 is already collected as part of the same normal Build for F/O.
    # Read only its sealed candidate; never start another Wago or Native
    # job for B10. Missing evidence remains PENDING.
    effects=_existing_v281_season_socket_spell_effect_source(
        collected,compilation,preview)
    progress["existing_v281_socket_spell_source_unadmitted"]=effects
    compilation["existing_v281_socket_spell_source_unadmitted"]=effects
    return preview


def _fresh_default_intrinsic_gem_layout_from_source(*, collected,
                                                    selected_roles,
                                                    target_ilevel,
                                                    candidate_socket_counts=None,
                                                    simc_declared_socket_counts=None,
                                                    source_socket_bonus_by_slot=None):
    """Stage one existing special + ordinary gems on original v232 slots.

    A separate prospective slot plan can add *unadmitted* bonus slots.
    Original v232 intrinsic counts remain unchanged, and the existing
    downstream J socket owner detects these extra slots and keeps
    authoritative J pending until applicable same-season proof is available.
    No new Native, gem effect engine or assumed physical sockets.
    """
    source=collected.get("fresh_one_spec_simc_representative") or {}
    stage=source.get("source_stage") or {}
    need(type(selected_roles) is dict and set(selected_roles)=={
        "special_gem_id","ordinary_gem_ids"} and
         (selected_roles["special_gem_id"] is None or
          (type(selected_roles["special_gem_id"]) is int and
           selected_roles["special_gem_id"]>0)) and
         type(selected_roles["ordinary_gem_ids"]) is list and
         source.get("status")==
             "FRESH_ONE_SPEC_SIMC_G_SOURCE_CANDIDATE_PENDING_NATIVE"
         and stage.get("status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
         and type(stage.get("receipt_sha256")) is str and
         season_budget_contract.SHA.fullmatch(
             stage["receipt_sha256"]) is not None,
         "V216_DEFAULT_GEM_ORIGINAL_V232_SEALED_SOURCE_REQUIRED")
    path=pathlib.Path(source.get("candidate_path") or "")
    declared=(stage.get("output_paths") or {}).get("candidate")
    need(type(declared) is str and
         declared.startswith("source/") and
         path.is_file() and not path.is_symlink() and
         path.parent.name=="source" and
         path.resolve()==(path.parent.parent/declared).resolve() and
         0<path.stat().st_size<=10_000_000,
         "V216_DEFAULT_GEM_ORIGINAL_V232_CANDIDATE_REQUIRED")
    original=json.loads(path.read_text("utf8"))
    receipt=original.get("receipt_sha256")
    need(original.get("schema")==simc_representative.SCHEMA and
         original.get("game_build")==collected.get("expected_game_build") and
         original.get("target_ilevel")==target_ilevel and
         original.get("environment_ready") is False and
         type(receipt) is str and
         receipt==simc_source.digest(simc_source.canonical({
             k:v for k,v in original.items()
             if k!="receipt_sha256"}).encode("utf8")),
         "V216_DEFAULT_GEM_ORIGINAL_V232_CANDIDATE_IDENTITY_DRIFT")
    ids=original.get("selected_G_slot_ids")
    counts=original.get(
        "selected_intrinsic_socket_count_by_slot_source_only")
    need(type(ids) is dict and bool(ids) and
         type(counts) is dict and set(ids)==set(counts) and
         counts==source.get(
             "intrinsic_socket_counts_by_selected_slot_source_only") and
         sum(counts.values())==
             source.get("intrinsic_socket_total_source_only") and
         len(counts)==source.get("selected_slot_count") and
         all(type(i) is int and i>0 for i in ids.values()) and
         type(target_ilevel) is int and 1<=target_ilevel<=1000,
         "V216_DEFAULT_GEM_V232_PHYSICAL_SLOTS_DRIFT")
    selected=selected_roles["ordinary_gem_ids"]
    special=selected_roles["special_gem_id"]
    need(candidate_socket_counts is None or
         simc_declared_socket_counts is None,
         "V216_SOCKET_SOURCE_SIMC_INTENT_CONFLICT")
    proposed=(simc_declared_socket_counts if
              simc_declared_socket_counts is not None else
              counts if candidate_socket_counts is None else
              candidate_socket_counts)
    if simc_declared_socket_counts is not None:
        need(type(proposed) is dict and set(proposed)==set(ids) and
             all(type(n) is int and 0<=n<=3 for n in proposed.values()) and
             sum(proposed.values())>=4,
             "V216_SIMC_DECLARED_FULL_SOCKET_PLAN_INVALID")
    if candidate_socket_counts is not None:
        # Never mutate the original v232 source: these are only prospective
        # slots, and _fresh_selected_J_intrinsic_socket_source will see
        # additions and keep official J pending.
        need(type(proposed) is dict and set(proposed)==set(counts) and
             all(type(v) is int and counts[k]<=v<=3
                 for k,v in proposed.items()) and
             all(proposed[k]==counts[k] or
                 (k in ("head","waist","wrists") and
                  counts[k]==0 and proposed[k]==1)
                 for k in counts) and sum(proposed.values())>=5,
             "V216_FUTURE_SOCKET_PLAN_ORIGINAL_V232_DRIFT")
    plan=physical_gems.intrinsic_source_plan(
        intrinsic_socket_counts=proposed,
        special_gem_id=special,ordinary_gem_ids=selected,
        source_observed_gem_item_ids=sorted(
            set(selected)|({special} if special is not None else set())),
        need=need)
    rows={slot:{"slot":slot,"item_id":ids[slot],
                "ilevel":target_ilevel,"options":{}}
          for slot in sorted(ids)}
    if source_socket_bonus_by_slot:
        plan[physical_gems.SOCKET_BONUS_FIELD]=source_socket_bonus_by_slot
    _,layout=physical_gems.arrange(rows,plan,need)
    # Compare the staged physical layout against the proposed target counts,
    # NOT the smaller original intrinsic counts. The downstream source owner
    # independently compares to original v232 and flags bonus-slot proof.
    need(layout["socket_total"]==sum(proposed.values()) and
         layout["ordinary_count"]==sum(proposed.values())-int(
             special is not None) and
         layout["special_gem_id"]==special and
         layout["environment_ready"] is False,
         "V216_DEFAULT_GEM_V271_INTRINSIC_LAYOUT_DRIFT")
    if simc_declared_socket_counts is not None:
        layout["simc_declared_full_socket_policy"]=(
            "FULL_GEM_ID_PROFILE_SIMC_OWNS")
    return layout


def _fresh_declared_four_ordinary_base_compatibility(*, layout, extra):
    """Preserve the established four-ordinary BASE, never approve extra USER J.

    The SimC-declared profile is not physical socket legality evidence.
    Only the existing four distinct ordinary-gem default may reuse this
    compatibility path when v232 intrinsic sockets are insufficient.
    Any special gem or fifth+ socket needs an original source proof.
    """
    if type(layout) is not dict or type(extra) is not dict:
        return False
    ordinary=layout.get("ordinary_gem_ids")
    counts=layout.get("socket_counts")
    return (layout.get("simc_declared_full_socket_policy")==
                "FULL_GEM_ID_PROFILE_SIMC_OWNS"
            and layout.get("special_gem_id") is None
            and layout.get("special_slot") is None
            and layout.get("socket_total")==4
            and layout.get("ordinary_count")==4
            and type(ordinary) is list and len(ordinary)==4
            and len(set(ordinary))==4
            and all(type(i) is int and i>0 for i in ordinary)
            and type(counts) is dict
            and sum(counts.values())==4
            and bool(extra)
            and all(type(n) is int and n>0 for n in extra.values()))


def _fresh_socket_bonus_source_projection(*,collected,compilation,final_rows=None,
                                          installed_socket_scope=None):
    """Reuse the authenticated original v824/v706 review for selected IDs.

    Final v098 rows may come from a compact v113 runtime snapshot, which
    does not retain the top-level bonus review. Its verified v212 J scope
    already pins the exact original review receipt when bonuses were used.
    Recover that receipt only; never select by recency or rerun collection.
    """
    source=collected.get("fresh_one_spec_simc_representative") or {}
    counts=source.get("intrinsic_socket_counts_by_selected_slot_source_only")
    if type(counts) is not dict or not counts:return None
    try:
        review=collected.get("fresh_selectable_bonus_effect_review") or {}
        stage_root=pathlib.Path(compilation["stage_root"]).resolve()
        expected_review=None
        if final_rows is not None and installed_socket_scope is not None:
            scope=installed_socket_scope
            need(scope.get("game_build")==collected.get("expected_game_build")
                 and scope.get("simc_revision")==compilation.get("simc_revision")
                 and scope.get("v232_stage_receipt_sha256")==
                     source.get("source_stage",{}).get("receipt_sha256"),
                 "FINAL_SOCKET_REVIEW_INSTALLED_SCOPE_DRIFT")
            expected_review=scope.get("source_review_sha256")
            if not review.get("candidate_path"):
                context=collected.get("common_preparation_sources") or {}
                review=(context.get("sources") or {}).get(
                    "fresh_selectable_bonus_effect_review") or {}
            if expected_review is not None and (
                    (review.get("source_stage") or {}).get("receipt_sha256")!=expected_review):
                # Legacy v113 snapshots omitted the locator. The original
                # installed J proof, not a guessed path, selects the seal.
                review={}
                receipts=sorted((stage_root/".stage_receipts").glob(
                    "season-bonus-effect-review-*.json"))
                need(len(receipts)<=64,"FINAL_SOCKET_REVIEW_RECEIPTS_LIMIT")
                for receipt_path in receipts:
                    try:
                        stamp=stage_engine._read_receipt(receipt_path)
                    except (OSError,ValueError,TypeError):
                        continue
                    if (stamp.get("status")=="COMPLETE" and
                            stamp.get("receipt_sha256")==expected_review):
                        review={"source_stage":stamp,"candidate_path":str(
                            stage_root/"source"/(receipt_path.stem+".json"))}
                        break
        if not review.get("candidate_path"):return None
        ref=review["source_stage"]
        sid=ref["stage_id"]
        rel="source/"+sid+".json"
        path=pathlib.Path(review["candidate_path"])
        need(path.resolve()==(stage_root/rel).resolve() and path.is_file()
             and not path.is_symlink() and path.stat().st_size<=12_000_000,
             "V824_SOCKET_REVIEW_PATH_INVALID")
        doc=json.loads(path.read_text("utf8"))
        inputs=doc["source_identity"]
        need(doc["schema"]==bonus_effect_review.SCHEMA and
             doc["game_build"]==collected["expected_game_build"] and
             inputs["game_build"]==collected["expected_game_build"] and
             sid==_derived_source_generation("season-bonus-effect-review",inputs),
             "V824_SOCKET_REVIEW_SCOPE_DRIFT")
        if final_rows is not None and installed_socket_scope is not None:
            need((expected_review is None or ref["receipt_sha256"]==expected_review)
                 and inputs.get("gear_receipt_sha256")==
                    (collected.get("fresh_ordinary_gear") or {}).get(
                        "source_stage",{}).get("receipt_sha256")
                 and isinstance(inputs.get("gear_receipt_sha256"),str),
                 "FINAL_SOCKET_REVIEW_ORIGINAL_GEAR_SCOPE_DRIFT")
        verified=stage_engine.verify_stage(root=stage_root,stage_id=sid,
            stage_version="bonus-effect-source-only-v1",inputs=inputs,outputs={"review":rel})
        need(verified["receipt_sha256"]==ref["receipt_sha256"],
             "V824_SOCKET_REVIEW_RECEIPT_DRIFT")
        original=json.loads(pathlib.Path(source["candidate_path"]).read_text("utf8"))
        need(original["receipt_sha256"]==simc_source.digest(simc_source.canonical({
            k:v for k,v in original.items() if k!="receipt_sha256"}).encode("utf8")) and
            original["game_build"]==collected["expected_game_build"] and
            original["simc_revision"]==compilation["simc_revision"] and
            original["selected_intrinsic_socket_count_by_slot_source_only"]==counts,
            "V824_SOCKET_PHYSICAL_SOURCE_DRIFT")
        selected=original["selected_G_slot_ids"]
        if final_rows is not None:
            need(type(final_rows) is dict and bool(final_rows) and
                 all(type(s) is str and type(r.get("item_id")) is int
                     and r["item_id"]>0 for s,r in final_rows.items()),
                 "FINAL_SOCKET_REVIEW_ITEM_SCOPE_INVALID")
            selected={s:r["item_id"] for s,r in final_rows.items()
                      if not s.startswith("trinket")}
        character=original["character"]
        representative_spec=simc_representative.chooser.contracts.representative_scope_key(
            character["class"],character["spec"],character.get("weapon_form"))
        need(simc_representative.chooser.contracts.lookup(
            character["class"],character["spec"]) is not None,
            "V831_SOCKET_REPRESENTATIVE_SPEC_UNSUPPORTED")
        projection=doc["socket_bonus_source_only"]
        by_id={r["item_id"]:r for r in projection["items"]}
        by_bonus={r["bonus_id"]:r for r in projection["bonus_lists"]}
        bonus_source={"status":"SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY",
            "review_receipt_sha256":verified["receipt_sha256"],
            "v232_stage_receipt_sha256":source["source_stage"]["receipt_sha256"],
            "game_build":collected["expected_game_build"],
            "simc_revision":compilation["simc_revision"],
            "intrinsic_socket_counts_by_slot":dict(counts),
            "representative_spec":representative_spec,
            "selected_rows":[{"slot":slot,"item_id":selected[slot],
                "candidate_bonus_lists":[by_bonus[b] for b in
                    by_id.get(selected[slot],{}).get("candidate_bonus_list_ids",[])]}
                for slot in sorted(selected)],
            "game_socket_legal_verified":False}
    except (EnvironmentBuildBlocked,stage_engine.StageExecutionBlocked,
            OSError,ValueError,KeyError,TypeError):
        return {"status":"SELECTED_SOCKET_BONUS_SOURCE_PENDING",
                "game_socket_legal_verified":False}
    return bonus_source


def recover_final_socket_bonus_rows(*,stage_root,build,item_ids,diagnostic=None):
    """On actual capacity failure, reproject only final IDs from sealed raw.
    
    The original effect review's roster is not the final selected gear roster.
    Never attach an unproven option, collect HTTP, or change an installed seal.
    v271 retains its existing pure-list and conflicting-option restrictions.
    """
    root=pathlib.Path(stage_root)
    wanted=set(item_ids)
    if diagnostic is not None:diagnostic.update(status="NO_ELIGIBLE_ITEMS")
    if not wanted:return {}
    table=None
    try:
        paths={}
        legacy=None
        for table in bonus_effect_review.COLUMNS:
            sid="season-bonus-raw-"+table
            rel="source/raw_"+table+".csv"
            endpoint="https://wago.tools/db2/"+table+"/csv?"+urlencode(
                {"build":build,"locale":"enUS"})
            # Read the exact same raw contract as the original acquisition.
            # Older installations may have only the sealed v250 pair.
            files,receipt_path=stage_engine._safe_paths(root,sid,{"raw":rel})
            if receipt_path.is_file():
                stage_engine.verify_stage(root=root,stage_id=sid,
                    stage_version="same-build-raw-v1",
                    inputs={"game_build":build,"source_url":endpoint},
                    outputs={"raw":rel})
                paths[table]=files["raw"][1]
            elif table in raid_bonus.TABLES:
                if legacy is None:
                    old_id="fresh-v250-raid-bonus-corroboration"
                    outputs={name:"source/v250_bonus_"+name+".csv"
                             for name in raid_bonus.TABLES}
                    outputs["result"]="source/v250_raid_bonus_corroboration.json"
                    old_files,old_receipt=stage_engine._safe_paths(root,old_id,outputs)
                    stamp=stage_engine._read_receipt(old_receipt)
                    need(stamp.get("stage_id")==old_id and
                         stamp.get("status")=="COMPLETE" and
                         stamp.get("output_paths")==outputs,
                         "FINAL_SOCKET_LEGACY_RAW_SCOPE_DRIFT")
                    stage_engine._verify_outputs(stamp,old_files)
                    info=json.loads(old_files["result"][1].read_text("utf8"))
                    need(info.get("game_build")==build and
                         info.get("schema")==raid_bonus.SCHEMA and all(
                         info.get("source_evidence",{}).get(t+"_sha256")==
                         stamp["outputs"][t]["sha256"] for t in raid_bonus.TABLES),
                         "FINAL_SOCKET_LEGACY_RAW_BUILD_OR_SHA_DRIFT")
                    legacy=old_files
                paths[table]=legacy[table][1]
            else:
                if diagnostic is not None:diagnostic.update(status="RAW_SOURCE_MISSING",table=table)
                return {}
        table=None
        projection=bonus_effect_review.discover(wanted,paths)["socket_bonus_source_only"]
        by_bonus={r["bonus_id"]:r for r in projection["bonus_lists"]}
        result={r["item_id"]:[by_bonus[b] for b in r["candidate_bonus_list_ids"]]
                for r in projection["items"]}
        if diagnostic is not None:diagnostic.update(
            status="RAW_REPROJECTED" if result else "NO_RAW_CANDIDATES")
        return result
    except (EnvironmentBuildBlocked,stage_engine.StageExecutionBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        if diagnostic is not None:
            code=str(exc).split(":",1)[0]
            diagnostic.update(status="RAW_SOURCE_UNAVAILABLE",
                **({"table":table} if table is not None else {}),
                **({"reason":code} if re.fullmatch(r"[A-Z][A-Z0-9_]{2,100}",code)
                   else {"reason":type(exc).__name__}))
        return {}


def _fresh_selected_J_intrinsic_socket_source(*, collected, preflight,
                                               compilation):
    """Join already sealed v232 intrinsic sockets to v271, never approve J."""
    layout=preflight.get("physical_gem_layout_unadmitted")
    if layout is None:
        return None
    need(type(layout) is dict and layout.get("schema")==physical_gems.SCHEMA
         and layout.get("status")==
             "PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING"
         and type(layout.get("ordinary_gem_ids")) is list
         and type(layout.get("socket_counts")) is dict
         and layout.get("ordinary_count")==len(layout["ordinary_gem_ids"])
         and layout.get("socket_total")==len(layout["ordinary_gem_ids"])+int(
             layout.get("special_gem_id") is not None)
         and sum(layout["socket_counts"].values())==layout["socket_total"]
         and (layout.get("special_gem_id") is None and
              layout.get("special_slot") is None or
              layout["socket_counts"].get(layout["special_slot"],0)>0),
         "V216_J_ORIGINAL_V271_LAYOUT_REQUIRED")
    out={"schema":"v216_selected_J_intrinsic_source_v1",
         "status":"J_V232_INTRINSIC_SOURCE_PENDING",
         "selected_socket_counts":dict(layout["socket_counts"]),
         "intrinsic_socket_counts_by_slot":None,
         "additional_socket_proof_required_by_slot":None,
         "v232_stage_receipt_sha256":None,"observed_J_unadmitted":None,
         "game_socket_legal_verified":False,"J_quality_and_effect_verified":False,
         "J_approved":False,"environment_ready":False,
         "new_native_calls":0,"network_calls":0}
    source=collected.get("fresh_one_spec_simc_representative") or {}
    stage=source.get("source_stage") or {}
    if (source.get("status")!=
            "FRESH_ONE_SPEC_SIMC_G_SOURCE_CANDIDATE_PENDING_NATIVE"
        or stage.get("status") not in (
            "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")):
        return out
    counts=source.get("intrinsic_socket_counts_by_selected_slot_source_only")
    need(preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA
         and preflight.get("game_build")==collected.get("expected_game_build")
         and preflight.get("simc_revision")==compilation.get("simc_revision")
         and preflight.get("environment_ready") is False
         and type(stage.get("receipt_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             stage["receipt_sha256"]) is not None
         and type(counts) is dict and bool(counts)
         and all(type(slot) is str and type(n) is int and 0<=n<=3
                 for slot,n in counts.items())
         and source.get("selected_slot_count")==len(counts)
         and source.get("intrinsic_socket_total_source_only")==sum(counts.values())
         and source.get("added_socket_bonus_and_game_permission_not_proven")
             is True,
         "V216_J_V232_ORIGINAL_SEALED_SOURCE_DRIFT")
    # A user-declared gem slot must belong to the same sealed representative
    # inventory. SimC can apply gem_id to an invented slot; that is NOT a
    # game socket or J source. Existing intrinsic/bonus counts are unchanged.
    need(set(layout["socket_counts"]).issubset(counts) and
         all(type(n) is int and 0<=n<=3
             for n in layout["socket_counts"].values()),
         "V216_J_V232_SELECTED_SOCKET_SLOT_OUTSIDE_ORIGINAL")
    extra={slot:n-counts.get(slot,0)
           for slot,n in sorted(layout["socket_counts"].items())
           if n>counts.get(slot,0)}
    j=preflight.get("physical_gem_J_arithmetic_unadmitted")
    if j is not None:
        need(j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
             and j.get("physical_gem_item_ids")==layout["ordinary_gem_ids"]
             and type(j.get("J_candidate_unadmitted")) is int
             and j.get("environment_ready") is False,
             "V216_J_V271_NUMERIC_SOURCE_DRIFT")
    declared=layout.get("simc_declared_full_socket_policy")
    need(declared in (None,"FULL_GEM_ID_PROFILE_SIMC_OWNS"),
         "V216_J_SIMC_DECLARED_SOCKET_POLICY_INVALID")
    base_compat=_fresh_declared_four_ordinary_base_compatibility(
        layout=layout,extra=extra)
    hints=compilation.get("existing_v280_socket_item_source_unadmitted")
    spells=compilation.get("existing_v281_socket_spell_source_unadmitted")
    # Connect the existing item→use spell source to the precise J pending
    # boundary, without treating it as same-season in-game applicability.
    bonus_source=None
    if extra:
        projection=compilation.get("selected_representative_socket_bonus_source_only")
        if projection is None:
            projection=_fresh_socket_bonus_source_projection(
                collected=collected,compilation=compilation)
        if type(projection) is dict and projection.get("status")==(
                "SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY"):
            bonus_source={**projection,"selected_rows":[
                {**row,"additional_socket_count_requested":extra[row["slot"]]}
                for row in projection["selected_rows"] if row["slot"] in extra]}
        elif projection is not None:
            bonus_source=projection
    socket_source=(
        {"status":hints.get("status"),
         "v280_stage_receipt_sha256":hints.get(
             "v280_stage_receipt_sha256"),
         "candidate_count":hints.get("candidate_count"),
         "same_build_source":hints.get("same_build_source"),
         "game_socket_legal_verified":False}
        if extra and type(hints) is dict else None)
    spell_source=(
        {"status":spells.get("status"),
         "v281_stage_receipt_sha256":spells.get(
             "v281_stage_receipt_sha256"),
         "candidate_count":spells.get("candidate_count"),
         "same_build_source":spells.get("same_build_source"),
         "effect_chain_verified":False,
         "game_socket_legal_verified":False}
        if extra and type(spells) is dict else None)
    return {**out,
            "socket_item_source_only_for_unverified_additions":socket_source,
            **({"socket_bonus_source_only_for_unverified_additions":bonus_source}
                if bonus_source is not None else {}),
            "socket_spell_effect_source_only_for_unverified_additions":
                spell_source,
            "status":("J_ADDITIONAL_SOCKET_SOURCE_PROOF_PENDING"
                      if extra and not base_compat else
                      "J_SIMC_DECLARED_FULL_GEM_PROFILE_SOURCE_ONLY"
                      if declared else
                      "J_INTRINSIC_COUNTS_BOUND_SOURCE_ONLY"),
            "intrinsic_socket_counts_by_slot":dict(counts),
            "additional_socket_proof_required_by_slot":extra,
            "v232_stage_receipt_sha256":stage["receipt_sha256"],
            **({"alternate_representative_scope":source["alternate_representative_scope"]}
               if "alternate_representative_scope" in source else {}),
            "observed_J_unadmitted":(
                j["J_candidate_unadmitted"] if j is not None else None)}


def _compare_native_socket_bonus_static(*,baseline,active,bonuses,
                                       game_build,revision):
    """Reuse v046 resolved physical identities and static vectors."""
    import v046_static_item_cache as static
    from v234_source_only_one_native_G import SLOT_REMAP
    def records(raw):
        rows=static.native_records(raw,season="simc_"+game_build.replace(".","_"))
        need(all(revision.startswith(row["metadata"]["native_revision"])
                 for row in rows),"V829_SOCKET_NATIVE_REVISION_DRIFT")
        result={SLOT_REMAP.get(row["observed_slot"],row["observed_slot"]):row
                for row in rows}
        need(len(result)==len(rows),"V829_SOCKET_NATIVE_DUPLICATE_SLOT")
        return result
    before,after=records(baseline),records(active)
    need(set(before)==set(after) and set(bonuses)<=set(before),
         "V829_SOCKET_NATIVE_SLOT_DRIFT")
    for slot,left in before.items():
        right=after[slot]
        identity=copy.deepcopy(left["identity"])
        if slot in bonuses:
            proof=bonuses[slot]
            need(identity["item_id"]==proof["item_id"] and
                 not identity["options"],"V829_SOCKET_NATIVE_BASE_ITEM_DRIFT")
            identity["options"]["bonus_id"]=str(proof["bonus_id"])
        need(right["identity"]==identity and right["static"]==left["static"]
             and left["metadata"]["item_db_source"]==right["metadata"]["item_db_source"],
             "V829_SOCKET_NATIVE_PHYSICAL_OR_STATIC_DRIFT:"+slot)
    return {"physical_slots":len(before),"static_gear_unchanged":True,
            "exact_bonus_options_observed":True}


def _linked_special_gem_pair_profiles(socket_profile,layout):
    """Same ordinary gems and socket bonuses; only selected special differs."""
    counts=layout["socket_counts"];special=layout["special_gem_id"]
    where=layout["special_slot"]
    need(type(special) is int and special>0 and where in counts,
         "V833_LINKED_GEM_LAYOUT_REQUIRED")
    ordinary=iter(layout["ordinary_gem_ids"])
    by_slot={s:[next(ordinary) for _ in range(n-int(s==where))]
             for s,n in sorted(counts.items())}
    need(next(ordinary,None) is None,"V833_LINKED_GEM_ORDINARY_COUNT_DRIFT")
    before=[];after=[];seen=set()
    for line in socket_profile.splitlines():
        slot,_,tail=line.partition("=")
        if slot not in by_slot:
            before.append(line);after.append(line);continue
        need(slot not in seen and ",gem_id=" not in tail,
             "V833_LINKED_GEM_ORIGINAL_PROFILE_DRIFT")
        seen.add(slot)
        ids=by_slot[slot]
        live=([special]+ids if slot==where else ids)
        before.append(line+(",gem_id="+"/".join(map(str,ids)) if ids else ""))
        after.append(line+(",gem_id="+"/".join(map(str,live)) if live else ""))
    need(seen==set(counts),"V833_LINKED_GEM_SLOT_MISSING")
    return "\n".join(before)+"\n","\n".join(after)+"\n",by_slot


def _compare_linked_special_gem_static(*,baseline,active,layout,ordinary_by_slot,revision):
    """v269 player CHMV delta; verify physical tokens, not spell activation."""
    import v046_static_item_cache as static
    from v234_source_only_one_native_G import SLOT_REMAP
    left,b,bs=simc_snapshot_delta._gem_native_player(baseline,revision)
    right,a,ats=simc_snapshot_delta._gem_native_player(active,revision)
    need(type(left) is str and left==right and set(b)==set(a),
         "V833_LINKED_GEM_NATIVE_PLAYER_DRIFT")
    seen=set()
    for raw_slot in b:
        slot=SLOT_REMAP.get(raw_slot,raw_slot)
        bn,bo=static.parse_encoded(b[raw_slot]["encoded_item"])
        an,ao=static.parse_encoded(a[raw_slot]["encoded_item"])
        bg=bo.pop("gem_id",None);ag=ao.pop("gem_id",None)
        expected=ordinary_by_slot.get(slot,[])
        actual=([layout["special_gem_id"]]+expected
                if slot==layout["special_slot"] else expected)
        need(bn==an and bo==ao and
             bg==("/".join(map(str,expected)) if expected else None) and
             ag==("/".join(map(str,actual)) if actual else None),
             "V833_LINKED_GEM_NATIVE_INPUT_DRIFT:"+slot)
        if slot in ordinary_by_slot:seen.add(slot)
    need(seen==set(ordinary_by_slot),"V833_LINKED_GEM_NATIVE_SLOT_MISSING")
    delta={s:round(ats[s]-bs[s],6) for s in season_budget_contract.STATS}
    return {"buffed_CHMV_delta":delta,"static_CHMV_zero":all(v==0 for v in delta.values()),
            "exact_physical_gem_options_observed":True}


def _linked_special_gem_native(*,root,socket_profile,layout,special,binary,binary_sha,
                               revision,game_build,original_G_sha):
    """Only a selected linked candidate incurs a matched static pair."""
    calls=0
    try:
        b,a,ordinary=_linked_special_gem_pair_profiles(socket_profile,layout)
        identity=digest(canonical({"layout":layout,"source":special,
                    "original_G_native_sha256":original_G_sha}).encode("utf8"))
        # The no-special baseline does not depend on the selected linked
        # gem source. The immutable v278 key already binds the exact profile
        # bytes, binary, revision and iterations; keep the same build and
        # original G evidence boundary. Preserve existing exact-pair receipts
        # and only fall through on a genuinely absent legacy attempt.
        baseline_identity=digest(canonical({
            "kind":"linked_special_gem_shared_baseline_v1",
            "game_build":game_build,
            "original_G_native_sha256":original_G_sha}).encode("utf8"))
        raws=[]
        for variant,profile in (("baseline",b),("active",a)):
            inputs=dict(stage_root=root,profile=profile,source_identity=identity,
                binary=binary,binary_sha256=binary_sha,revision=revision,
                variant=variant,timeout_seconds=180)
            if variant=="baseline":
                try:
                    case=native_effect_pair.run_case(**inputs,cache_only=True)
                except native_effect_pair.NativePairBlocked as exc:
                    if str(exc)!="V278_CACHED_NATIVE_REQUIRED_NO_EXECUTION":
                        raise
                    inputs["source_identity"]=baseline_identity
                    case=native_effect_pair.run_case(**inputs)
            else:
                case=native_effect_pair.run_case(**inputs)
            calls+=case["new_native_calls"]
            receipt=case["receipt"]
            need(receipt["status"]=="NATIVE_JSON2_CAPTURED",
                 "V833_LINKED_GEM_NATIVE_"+receipt["status"])
            raw=(case["folder"]/"native.json").read_bytes()
            need(digest(raw)==receipt["native_json2_sha256"],
                 "V833_LINKED_GEM_NATIVE_SHA_DRIFT")
            raws.append(raw)
        proof=_compare_linked_special_gem_static(baseline=raws[0],active=raws[1],
            layout=layout,ordinary_by_slot=ordinary,revision=revision)
        return {"status":"EXACT_LINKED_SPECIAL_STATIC_ZERO" if proof["static_CHMV_zero"]
                    else "LINKED_SPECIAL_STATIC_CHMV_NONZERO_PENDING",
                "new_native_calls":calls,"item_id":special["item_id"],
                "enchant_id":special["enchant_id"],
                "game_build":game_build,"simc_revision":revision,
                "layout_sha256":digest(canonical(layout).encode("utf8")),
                "original_G_native_sha256":original_G_sha,
                "native_binary_sha256":binary_sha,
                "baseline_native_sha256":digest(raws[0]),
                "active_native_sha256":digest(raws[1]),**proof}
    except (EnvironmentBuildBlocked,ValueError,KeyError,TypeError,OSError,StopIteration) as exc:
        return {"status":"LINKED_SPECIAL_STATIC_ACCOUNTING_PENDING",
                "new_native_calls":calls,"reason":str(exc).split("\n",1)[0][:240]}


def _fresh_native_socket_bonus_application(*,collected,compilation,
                                           preflight,native_G,binary,j_socket):
    """One active Native, reusing verified v277 G baseline; not game legality."""
    pending={"status":"SELECTED_SOCKET_BONUS_NATIVE_PENDING",
             "new_native_calls":0,"network_calls":0,
             "game_socket_legal_verified":False}
    layout=preflight.get("physical_gem_layout_unadmitted") or {}
    bonuses=layout.get(physical_gems.SOCKET_BONUS_FIELD) or {}
    if not binary:return pending
    linked=False
    if layout.get("special_gem_id") is not None:
        special=compilation.get("selected_special_gem_direct_CHMV_source_only") or {}
        vector=special.get("direct_static_CHMV_vector_source_only")
        linked=(bool(special.get("linked_equip_spell_ids_source_only")) and
                special.get("item_id") in (compilation.get(
                    "primary_gem_rank_source_unadmitted") or {}).get(
                        "preferred_rank_item_ids_source_only",[]))
        if (special.get("item_id")!=layout["special_gem_id"]
                or special.get("game_build")!=preflight["game_build"]
                or special.get("simc_revision")!=preflight["simc_revision"]
                or (not linked and (type(vector) is not dict
                or set(vector)!=set(season_budget_contract.STATS)
                or any(type(v) is not int or v!=0 for v in vector.values())))):
            return {**pending,"reason":"SELECTED_SPECIAL_DIRECT_CHMV_ACCOUNTING_PENDING"}
    extra=j_socket.get("additional_socket_proof_required_by_slot")
    source=compilation.get("selected_representative_socket_bonus_source_only") or {}
    if (native_G.get("status")!="G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"
            or type(extra) is not dict or set(extra)!=set(bonuses)):
        return pending
    if bonuses:
        if (source.get("status")!="SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY"
                or source.get("game_build")!=preflight["game_build"]
                or source.get("simc_revision")!=preflight["simc_revision"]
                or source.get("v232_stage_receipt_sha256")!=j_socket.get(
                    "v232_stage_receipt_sha256")):
            return pending
    elif (not linked or j_socket.get("status") not in (
                "J_INTRINSIC_COUNTS_BOUND_SOURCE_ONLY",
                "J_SIMC_DECLARED_FULL_GEM_PROFILE_SOURCE_ONLY")
            or j_socket.get("selected_socket_counts")!=layout["socket_counts"]):
        return pending
    calls=0
    try:
        if bonuses:
            proposed=physical_gems.source_supported_socket_candidate(
                intrinsic_counts=source["intrinsic_socket_counts_by_slot"],
                selected_rows=source["selected_rows"],socket_total=layout["socket_total"],
                need=need)
            need(proposed[physical_gems.SOCKET_BONUS_FIELD]==bonuses
                 and {s:n for s,n in proposed["socket_counts"].items() if n>0}==
                    {s:n for s,n in layout["socket_counts"].items() if n>0}
                 and all(bonuses[s]["added_socket_count"]==extra[s] for s in extra),
                 "V829_EXACT_SOCKET_SOURCE_PLAN_DRIFT")
        root=pathlib.Path(compilation["stage_root"]).resolve()
        probe=collected["fresh_one_spec_physical_G_probe"]
        profile=pathlib.Path(probe["profile_path"]).resolve()
        saved=pathlib.Path(native_G["native_run_folder"]).resolve()
        receipt_path=pathlib.Path(probe["profile_receipt_path"]).resolve()
        need(profile.is_relative_to(root) and saved.is_relative_to(root)
             and receipt_path.is_relative_to(root)
             and profile.is_file() and not profile.is_symlink(),
             "V829_SOCKET_ORIGINAL_G_PROFILE_PATH_DRIFT")
        original=profile.read_bytes()
        receipt=json.loads(receipt_path.read_text("utf8"))
        need(receipt["receipt_sha256"]==native_G["source_profile_receipt_sha256"]
             and receipt["physical_profile_sha256"]==digest(original)
             and receipt["simc_revision"]==preflight["simc_revision"]
             and receipt["game_build_declared_by_simc_source"]==preflight["game_build"],
             "V829_SOCKET_ORIGINAL_G_PROFILE_SHA_DRIFT")
        baseline=(saved/"native.json").read_bytes()
        need(digest(baseline)==native_G["native_json2_sha256"],
             "V829_SOCKET_ORIGINAL_G_NATIVE_SHA_DRIFT")
        active_lines=[]
        seen=set()
        for line in original.decode("utf8").splitlines():
            slot,_,tail=line.partition("=")
            if slot in bonuses:
                proof=bonuses[slot]
                need(slot not in seen and ",id="+str(proof["item_id"])+"," in tail
                     and ",bonus_id=" not in tail and ",gem_id=" not in tail,
                     "V829_SOCKET_ORIGINAL_G_ITEM_OR_OPTIONS_DRIFT")
                line+=",bonus_id="+str(proof["bonus_id"])
                seen.add(slot)
            active_lines.append(line)
        need(seen==set(bonuses),"V829_SOCKET_ORIGINAL_G_SLOT_MISSING")
        active="\n".join(active_lines)+"\n"
        binfile=pathlib.Path(binary).resolve(strict=True)
        binary_sha=native_effect_pair.file_sha(binfile)
        need(binary_sha==native_G["native_binary_sha256"],
             "V829_SOCKET_NATIVE_BINARY_CHANGED")
        if not bonuses:
            # No bonus-only comparison is needed. Bind the original sealed
            # representative to the same G profile before comparing the gem.
            rep_source=collected["fresh_one_spec_simc_representative"]
            stage=rep_source["source_stage"]
            rep_path=pathlib.Path(rep_source["candidate_path"]).resolve(strict=True)
            stage_receipt=stage_engine._read_receipt(
                root/".stage_receipts"/(stage["stage_id"]+".json"))
            relative=stage_receipt["output_paths"]["candidate"]
            rep_raw=rep_path.read_bytes()
            need(rep_path==root/relative and rep_path.is_relative_to(root)
                 and stage_receipt["receipt_sha256"]==stage["receipt_sha256"]==
                     j_socket["v232_stage_receipt_sha256"]
                 and stage_receipt["outputs"]["candidate"]["sha256"]==digest(rep_raw),
                 "V834_INTRINSIC_REPRESENTATIVE_STAGE_DRIFT")
            rep=json.loads(rep_raw)
            counts=rep["selected_intrinsic_socket_count_by_slot_source_only"]
            ids=rep["selected_G_slot_ids"]
            need(rep["receipt_sha256"]==receipt["source_candidate_receipt_sha256"]
                 and ids==receipt["selected_G_slot_ids"]
                 and rep["game_build"]==preflight["game_build"]
                 and rep["simc_revision"]==preflight["simc_revision"]
                 and rep["target_ilevel"]==native_G["target_ilevel"]
                 and counts==j_socket["intrinsic_socket_counts_by_slot"]
                 and all(s in ids and 0<n<=counts.get(s,0)
                         for s,n in layout["socket_counts"].items()),
                 "V834_INTRINSIC_REPRESENTATIVE_PROFILE_DRIFT")
            representative=simc_representative.chooser.contracts.representative_scope_key(
                rep["character"]["class"],rep["character"]["spec"],
                rep["character"].get("weapon_form"))
            need(simc_representative.chooser.contracts.lookup(
                rep["character"]["class"],rep["character"]["spec"]) is not None,
                "V834_INTRINSIC_REPRESENTATIVE_SPEC_UNSUPPORTED")
            linked_result=_linked_special_gem_native(root=root,socket_profile=active,
                layout=layout,special=special,binary=binfile,binary_sha=binary_sha,
                revision=preflight["simc_revision"],game_build=preflight["game_build"],
                original_G_sha=digest(baseline))
            calls+=linked_result["new_native_calls"]
            return {**pending,"status":"EXACT_INTRINSIC_LINKED_SPECIAL_STATIC_BOUND",
                    "linked_special_static":linked_result,"new_native_calls":calls,
                    "bonus_plan":{},"representative_spec":representative,
                    "physical_item_ids_by_slot":{s:ids[s] for s in layout["socket_counts"]},
                    "v232_stage_receipt_sha256":stage["receipt_sha256"],
                    "game_build":preflight["game_build"],"simc_revision":preflight["simc_revision"],
                    "native_binary_sha256":binary_sha,
                    "original_G_native_sha256":digest(baseline)}
        case=native_effect_pair.run_case(
            stage_root=root,profile=active,source_identity=digest(original),
            binary=binfile,binary_sha256=binary_sha,
            revision=preflight["simc_revision"],variant="active",timeout_seconds=180)
        calls=case["new_native_calls"]
        native_receipt=case["receipt"]
        if native_receipt["status"]!="NATIVE_JSON2_CAPTURED":
            return {**pending,"status":"SELECTED_SOCKET_BONUS_NATIVE_FAILED",
                "new_native_calls":calls,"native_status":native_receipt["status"],
                "native_log_excerpt":native_effect_pair.log_excerpt(case["folder"])}
        raw=(case["folder"]/"native.json").read_bytes()
        need(digest(raw)==native_receipt["native_json2_sha256"],
             "V829_SOCKET_NATIVE_OUTPUT_SHA_DRIFT")
        proof=_compare_native_socket_bonus_static(
            baseline=baseline,active=raw,bonuses=bonuses,
            game_build=preflight["game_build"],revision=preflight["simc_revision"])
        linked_result=None
        if linked:
            linked_result=_linked_special_gem_native(root=root,socket_profile=active,
                layout=layout,special=special,binary=binfile,binary_sha=binary_sha,
                revision=preflight["simc_revision"],game_build=preflight["game_build"],
                original_G_sha=digest(baseline))
            calls+=linked_result["new_native_calls"]
        return {**pending,"status":"EXACT_SIMC_SOCKET_BONUS_STATIC_BOUND",
                **({"linked_special_static":linked_result} if linked else {}),
                "new_native_calls":calls,"bonus_plan":bonuses,
                "source_review_sha256":source["review_receipt_sha256"],
                "v232_stage_receipt_sha256":source["v232_stage_receipt_sha256"],
                "game_build":preflight["game_build"],"simc_revision":preflight["simc_revision"],
                "native_binary_sha256":binary_sha,
                "original_G_native_sha256":digest(baseline),
                "active_native_sha256":digest(raw),"static_comparison":proof}
    except (EnvironmentBuildBlocked,ValueError,KeyError,TypeError,OSError) as exc:
        return {**pending,"new_native_calls":calls,
                "reason":str(exc).split("\n",1)[0][:300]}


def _fresh_source_owner_packaged_nominal_J(*, preflight, layout, link, j):
    """Bind the same package bytes already selected by v113 to v221/v271.

    Source-only; the original v230 quality and v232 socket owners must still
    establish admission. Do not read a historical fallback or infer zero.
    """
    if j.get("rating_origin")!="SEASON_NOMINAL_PER_ITEM_TOTAL_SOURCE":
        return None
    build=preflight["game_build"]
    stored=physical_gems.load_packaged_season_nominal_source(
        game_build=build,need=need)
    if stored is None:
        return None
    need(j.get("nominal_source_sha256")==stored["source_sha256"] and
         j.get("nominal_source_game_build")==build and
         type(layout.get("ordinary_gem_ids")) is list and
         (layout.get("special_gem_id") is None or
          type(layout.get("special_gem_id")) is int),
         "V216_NOMINAL_J_PACKAGED_SOURCE_SHA_OR_BUILD_DRIFT")
    matched=physical_gems.nominal_four_stat_from_season_source(
        source=stored,game_build=build,
        socket_total=layout["socket_total"],
        special_gem_id=layout["special_gem_id"],need=need)
    ids=layout["ordinary_gem_ids"]
    special=layout["special_gem_id"]
    needs=set(ids+([special] if special is not None else []))
    need(ids==matched["ordinary_gem_ids"] and
         j.get("J_candidate_unadmitted")==matched["J_candidate_unadmitted"]
         and j.get("physical_gem_item_ids")==ids and
         j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
         and j.get("J_accounting_policy")==
             "SUM_SELECTED_ORDINARY_GEM_RATINGS"
         and j.get("special_gem_count_in_J")==0
         and j.get("source_v221_stage_receipt_sha256")==
             link.get("v221_stage_receipt_sha256")
         and link.get("same_build_gem_item_join_only") is True
         and link.get("special_gem_item_id")==special
         and link.get("selected_item_ids")==sorted(needs)
         and type(link.get("v221_stage_receipt_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             link["v221_stage_receipt_sha256"]) is not None,
         "V216_NOMINAL_J_PACKAGED_V221_LAYOUT_OR_VALUE_DRIFT")
    original={
        "kind":"nominal_ordinary_gem_J",
        "game_build":build,
        "source_catalog_manifest_sha256":
            preflight["source_catalog_manifest_sha256"],
        "v221_stage_receipt_sha256":link["v221_stage_receipt_sha256"],
        "season_nominal_source_sha256":stored["source_sha256"],
        "special_gem_item_id":special,
        "ordinary_gem_item_ids":list(ids),
        "per_item_nominal_rating":dict(matched["rating_by_id"]),
        "observed_quality_rank_by_id":{
            str(i):stored["observed_quality_rank_by_id"][str(i)]
            for i in sorted(set(ids))}}
    return {
        "rating":matched["J_candidate_unadmitted"],
        "source_identity_sha256":digest(canonical(original).encode("utf8")),
        **original,
        "numeric_source_owner":"PACKAGED_SEASON_NOMINAL_PER_ITEM",
        "special_gem_contributes_to_J":False,
        "highest_available_quality_verified":False,
        "real_socket_source_verified":False,
        "nominal_J_not_simc_effective_delta":True}


def _fresh_source_owner_selected_J_F_numeric(*, preflight, compilation,
                                             selected_physical_items):
    """Bind original J/F numerics for an INTERNAL quality/source owner.

    J is the nominal sum of ordinary gem ratings from the original sealed
    v266 join. F is the selected physical v281 item + v278 SimC paired
    static rating. Neither a source-only observation nor a self-computed
    digest proves highest available quality, use conditions or user READY.
    A provider must still authenticate those facts before returning v222
    trusted components. No additional Native, DB read or effect engine.
    """
    out={"schema":"v216_original_selected_J_F_numeric_owner_inputs_v1",
         "status":"SELECTED_J_F_NUMERIC_SOURCE_PENDING",
         "J":None,"F":None,"missing":[],
         "quality_and_use_scope_verified":False,
         "v222_components_admitted":False,
         "environment_ready":False,"new_native_calls":0,
         "network_calls":0}
    if (type(preflight) is not dict or
            preflight.get("schema")!=FRESH_SOURCE_PREFLIGHT_SCHEMA or
            type(compilation) is not dict or
            compilation.get("status")!=
                "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
        out["missing"].append("ORIGINAL_V216_SOURCE_COMPILATION_PENDING")
        return out
    need(preflight.get("simc_revision")==compilation.get("simc_revision") and
         preflight.get("environment_ready") is False,
         "V216_JF_OWNER_ORIGINAL_COMPILATION_IDENTITY_DRIFT")
    j=preflight.get("physical_gem_J_arithmetic_unadmitted")
    layout=preflight.get("physical_gem_layout_unadmitted")
    link=preflight.get("selected_v221_gem_item_relation_unadmitted")
    original=preflight.get("physical_gem_raw_rating_by_id_unadmitted")
    if (type(j) is dict and type(layout) is dict and
            type(link) is dict and type(original) is dict and
            j.get("rating_origin")=="V266_RAW_SAME_BUILD_EFFECT_POINTS_ONLY"):
        ids=layout.get("ordinary_gem_ids")
        special=layout.get("special_gem_id")
        need(type(ids) is list and bool(ids) and len(ids)<=64
             and all(type(x) is int and x>0 for x in ids)
             and (special is None or
                  type(special) is int and special>0 and special not in ids)
             and j.get("physical_gem_item_ids")==ids
             and j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
             and j.get("J_accounting_policy")==
                 "SUM_SELECTED_ORDINARY_GEM_RATINGS"
             and j.get("special_gem_count_in_J")==0
             and set(original)==set(str(x) for x in ids)
             and all(type(x) is int and x>0 for x in original.values())
             and sum(original[str(x)] for x in ids)==
                 j.get("J_candidate_unadmitted")
             and link.get("same_build_gem_item_join_only") is True
             and link.get("special_gem_item_id")==special
             and link.get("selected_item_ids")==sorted(set(
                 ids+([special] if special is not None else [])))
             and type(link.get("enchant_source_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 link["enchant_source_sha256"]) is not None
             and j.get("source_enchant_sha256")==
                 link["enchant_source_sha256"]
             and type(link.get("v221_stage_receipt_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 link["v221_stage_receipt_sha256"]) is not None
             and j.get("source_v221_stage_receipt_sha256")==
                 link["v221_stage_receipt_sha256"],
             "V216_JF_OWNER_ORIGINAL_V266_ORDINARY_NUMERIC_DRIFT")
        src={"kind":"nominal_ordinary_gem_J",
             "game_build":preflight["game_build"],
             "source_catalog_manifest_sha256":
                 preflight["source_catalog_manifest_sha256"],
             "v221_stage_receipt_sha256":link["v221_stage_receipt_sha256"],
             "v266_enchant_source_sha256":link["enchant_source_sha256"],
             "special_gem_item_id":special,"ordinary_gem_item_ids":list(ids),
             "per_item_nominal_rating":dict(original)}
        out["J"]={"rating":j["J_candidate_unadmitted"],
                  "source_identity_sha256":
                      digest(canonical(src).encode("utf8")),
                  **src,"special_gem_contributes_to_J":False,
                  "highest_available_quality_verified":False,
                  "real_socket_source_verified":False,
                  "nominal_J_not_simc_effective_delta":True}
    elif (type(j) is dict and type(layout) is dict and
          type(link) is dict and
          j.get("rating_origin")=="SEASON_NOMINAL_PER_ITEM_TOTAL_SOURCE"):
        nominal=_fresh_source_owner_packaged_nominal_J(
            preflight=preflight,layout=layout,link=link,j=j)
        if nominal is None:
            out["missing"].append(
                "J_PACKAGED_SAME_BUILD_NOMINAL_SOURCE_PENDING")
        else:
            out["J"]=nominal
    elif (type(j) is dict and type(layout) is dict and
          type(link) is dict and j.get("rating_origin")==
              "PINNED_SIMC_DBC_STATIC_TWO_SECONDARY"):
        preview=compilation.get("four_stat_pinned_dbc_j_source_unadmitted")
        candidate=compilation.get(
            "ordinary_gem_v221_v230_source_candidates_unadmitted")
        ids=_fresh_match_pinned_dbc_ordinary_j(
            preview=preview,layout=layout,
            ratings=(preview.get("rating_by_id")
                     if type(preview) is dict else None),
            link=link,game_build=preflight["game_build"],
            simc_revision=preflight["simc_revision"])
        need(type(candidate) is dict and candidate.get("status")==
             "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"
             and candidate.get("game_build")==preflight["game_build"]
             and candidate.get("simc_revision")==preflight["simc_revision"]
             and candidate.get("v221_stage_receipt_sha256")==
                 link["v221_stage_receipt_sha256"]
             and type(candidate.get("v230_stage_receipt_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 candidate["v230_stage_receipt_sha256"]) is not None
             and type(candidate.get("v230_original_item_data_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 candidate["v230_original_item_data_sha256"]) is not None
             and j.get("source_v275_enchant_sha256")==
                 preview["source_sha256"]
             and j.get("source_v221_stage_receipt_sha256")==
                 link["v221_stage_receipt_sha256"]
             and j.get("physical_gem_item_ids")==ids
             and j.get("J_accounting_policy")==
                 "SUM_SELECTED_ORDINARY_GEM_RATINGS"
             and j.get("special_gem_count_in_J")==0
             and j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
             and j.get("J_candidate_unadmitted")==
                 sum(preview["rating_by_id"][str(i)] for i in ids),
             "V216_JF_OWNER_PINNED_DBC_SAME_BUILD_J_DRIFT")
        source={"kind":"nominal_ordinary_gem_J",
                "numeric_source_owner":"PINNED_SIMC_DBC_STATIC_TWO_SECONDARY",
                "game_build":preflight["game_build"],
                "source_catalog_manifest_sha256":
                    preflight["source_catalog_manifest_sha256"],
                "v221_stage_receipt_sha256":
                    link["v221_stage_receipt_sha256"],
                "v230_stage_receipt_sha256":
                    candidate["v230_stage_receipt_sha256"],
                "v230_original_item_data_sha256":
                    candidate["v230_original_item_data_sha256"],
                "v275_static_enchant_source_sha256":preview["source_sha256"],
                "ordinary_gem_item_ids":list(ids),
                "special_gem_item_id":layout.get("special_gem_id"),
                "per_item_nominal_rating":dict(preview["rating_by_id"])}
        out["J"]={"rating":j["J_candidate_unadmitted"],
                  "source_identity_sha256":
                      digest(canonical(source).encode("utf8")),
                  **source,"special_gem_contributes_to_J":False,
                  "highest_available_quality_verified":False,
                  "real_socket_source_verified":False,
                  "nominal_J_not_simc_effective_delta":True}
    elif (type(j) is dict and type(layout) is dict and
          type(link) is dict and j.get("rating_origin")==
              "SIMC_NATIVE_CONTROLLED_TWO_SECONDARY"):
        # Original v269/v278 controlled physical gem_id stat deltas, and
        # v230/v296 identical scaling signatures for source-equivalent
        # unmeasured selected IDs. Do not forge per-item Native receipts.
        preview=compilation.get("four_stat_simc_native_j_source_unadmitted")
        candidate=compilation.get(
            "ordinary_gem_v221_v230_source_candidates_unadmitted")
        ids=_fresh_match_simc_native_ordinary_j(
            preview=preview,layout=layout,
            ratings=(preview.get("rating_by_id")
                     if type(preview) is dict else None),
            link=link,game_build=preflight["game_build"],
            simc_revision=preflight["simc_revision"])
        need(type(candidate) is dict and candidate.get("status")==
             "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"
             and candidate.get("game_build")==preflight["game_build"]
             and candidate.get("simc_revision")==preflight["simc_revision"]
             and candidate.get("v221_stage_receipt_sha256")==
                 link["v221_stage_receipt_sha256"]
             and candidate.get("v230_stage_receipt_sha256")==
                 preview["v230_stage_receipt_sha256"]
             and candidate.get("v230_original_item_data_sha256")==
                 preview["v230_original_item_data_sha256"]
             and j.get("source_v296_static_source_sha256")==
                 preview["source_sha256"]
             and j.get("source_v221_stage_receipt_sha256")==
                 link["v221_stage_receipt_sha256"]
             and j.get("physical_gem_item_ids")==ids
             and j.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
             and j.get("J_accounting_policy")==
                 "SUM_SELECTED_ORDINARY_GEM_RATINGS"
             and j.get("special_gem_count_in_J")==0
             and j.get("J_candidate_unadmitted")==
                 sum(preview["rating_by_id"][str(i)] for i in ids),
             "V216_JF_OWNER_PINNED_SIMC_NATIVE_GEM_J_DRIFT")
        original_quality={row["item_id"]:row["crafting_quality"]
                          for row in candidate["candidates_unadmitted"]}
        selected_quality={
            str(i):original_quality[i] for i in sorted(set(ids))}
        source_proofs=preview["selected_numeric_source_proofs_by_item_id"]
        # Receipts refer ONLY to the actual representative Native sample.
        # Each selected ID keeps its own source-equivalence proof separately.
        receipts={str(i):{
            "physical_item_id":i,
            "actual_native_representative_item_id":
                source_proofs[str(i)]["representative_item_id"],
            "source_coefficient_signature":
                source_proofs[str(i)]["source_coefficient_signature"],
            "numeric_origin":source_proofs[str(i)]["numeric_source"],
            "actual_representative_receipt_sha256":[
                receipt["receipt_sha256"] for receipt in
                preview["native_case_receipts_by_id"].get(
                    str(source_proofs[str(i)]["representative_item_id"]),[])]
            } for i in sorted(set(ids))}
        source={"kind":"nominal_ordinary_gem_J",
                "numeric_source_owner":
                    "SIMC_NATIVE_CONTROLLED_GEM_DELTA",
                "game_build":preflight["game_build"],
                "simc_revision":preflight["simc_revision"],
                "source_catalog_manifest_sha256":
                    preflight["source_catalog_manifest_sha256"],
                "v221_stage_receipt_sha256":
                    link["v221_stage_receipt_sha256"],
                "v230_stage_receipt_sha256":
                    candidate["v230_stage_receipt_sha256"],
                "v230_original_item_data_sha256":
                    candidate["v230_original_item_data_sha256"],
                "v296_sealed_dbc_source_sha256":preview["source_sha256"],
                "source_measured_highest_quality_candidate_ids":
                    list(preview["measured_candidate_ids"]),
                "sample_and_source_equivalence_by_selected_item_id":receipts,
                "ordinary_gem_item_ids":list(ids),
                "special_gem_item_id":layout.get("special_gem_id"),
                "per_item_nominal_rating":dict(preview["rating_by_id"])}
        out["J"]={"rating":j["J_candidate_unadmitted"],
                  "source_identity_sha256":
                      digest(canonical(source).encode("utf8")),
                  **source,
                  "observed_quality_rank_by_id":selected_quality,
                  "special_gem_contributes_to_J":False,
                  "highest_available_quality_verified":False,
                  "real_socket_source_verified":False,
                  "nominal_J_not_simc_effective_delta":True}
    else:
        out["missing"].append(
            "J_ORIGINAL_NOMINAL_NUMERIC_OR_HIGHEST_QUALITY_SOURCE_PENDING")
    if type(selected_physical_items) is dict:
        chosen=selected_physical_items.get("flask_item_id")
        linked=compilation.get(
            "selected_physical_F_O_budget_link_unadmitted")
        observed=(linked.get("matched_f")
                  if type(linked) is dict and
                     linked.get("selected_physical_items")==
                         selected_physical_items else None)
        if type(observed) is dict and observed.get("physical_item_id")==chosen:
            vec=observed.get("static_CHMV_vector")
            receipts=observed.get("simc_native_receipt_sha256")
            need(type(chosen) is int and chosen>0
                 and type(vec) is dict and
                 set(vec)==set(season_budget_contract.STATS)
                 and all(type(x) is int and x>=0 for x in vec.values())
                 and sum(vec.values())>0
                 and observed.get("rating")==sum(vec.values())
                 and type(observed.get("crafting_quality")) is int
                 and observed["crafting_quality"]>=0
                 and type(observed.get("simc_input_token")) is str
                 and bool(observed["simc_input_token"])
                 and type(observed.get("source_candidate_sha256")) is str
                 and season_budget_contract.SHA.fullmatch(
                     observed["source_candidate_sha256"]) is not None
                 and type(receipts) is list and len(receipts)==2
                 and all(type(x) is str and
                         season_budget_contract.SHA.fullmatch(x) is not None
                         for x in receipts),
                 "V216_JF_OWNER_SELECTED_V278_SIMC_NUMBER_OR_ID_DRIFT")
            source=_selected_F_source_identity(
                build=preflight["game_build"],revision=preflight["simc_revision"],
                item_id=chosen,quality=observed["crafting_quality"],
                token=observed["simc_input_token"],
                candidate_sha=observed["source_candidate_sha256"],
                receipts=receipts,vector=vec)
            out["F"]={"rating":sum(vec.values()),
                      "source_identity_sha256":
                          digest(canonical(source).encode("utf8")),
                      **source,"highest_available_quality_verified":False,
                      "source_owner_admitted":False}
        else:
            out["missing"].append("F_SELECTED_PHYSICAL_V281_V278_NUMERIC_PENDING")
    else:
        out["missing"].append("F_EXPLICIT_SELECTED_PHYSICAL_ITEM_PENDING")
    if out["J"] is not None and out["F"] is not None:
        out["status"]="SELECTED_J_F_NUMERIC_SOURCES_BOUND_UNADMITTED"
    return out



def _fresh_source_owner_observed_J_F_quality(*, preflight, compilation,
                                             owner_numeric):
    """Expose bounded observed-effect maximum to the original source owner.

    Highest comparable effect DISCOVERED is enough as a quality preference,
    not proof of an exhaustive market or a new v220 admission receipt.
    Selected item IDs, original source receipts and exact numerical budget
    still need to match. No extra Native, DB scan or use-condition Gate.
    """
    result={
        "schema":"v216_original_selected_J_F_quality_observations_v1",
        "status":"SELECTED_J_F_QUALITY_SCOPE_PENDING",
        "J":None,"F":None,
        "missing":[],
        "highest_available_quality_verified":False,
        "same_effect_and_use_conditions_verified":False,
        "official_budget_admitted":False,
        "environment_ready":False,
        "new_native_calls":0,"network_calls":0}
    if type(owner_numeric) is not dict or (
            type(preflight) is not dict or type(compilation) is not dict):
        result["missing"].append("ORIGINAL_J_F_NUMERIC_AND_SEASON_SOURCE_PENDING")
        return result
    j=owner_numeric.get("J")
    link=preflight.get("selected_v221_gem_item_relation_unadmitted")
    if type(j) is dict and type(link) is dict:
        original=link.get("selected_simc_gem_quality_source_unadmitted")
        comparison=link.get("gem_policy_A_source_and_quality_unadmitted")
        if (type(original) is dict and
                original.get("quality_source_authenticated") is True and
                type(original.get("v230_stage_receipt_sha256")) is str and
                season_budget_contract.SHA.fullmatch(
                    original["v230_stage_receipt_sha256"]) is not None and
                type(comparison) is dict and
                comparison.get("schema")==
                    "v216_selected_gem_quality_policy_A_preview_v1"):
            all_ids=link["selected_item_ids"]
            rows=original.get("selected_item_quality_unadmitted")
            need(original.get("game_build")==preflight.get("game_build") and
                 original.get("simc_revision")==preflight.get("simc_revision") and
                 original.get("selected_item_ids")==all_ids and
                 type(rows) is list and len(rows)==len(all_ids) and
                 [r.get("item_id") for r in rows]==all_ids and
                 all(type(r.get("crafting_quality")) is int and
                     r["crafting_quality"]>=0 for r in rows) and
                 comparison.get("game_build")==preflight.get("game_build") and
                 comparison.get("simc_revision")==preflight.get("simc_revision"),
                 "V216_JF_QUALITY_ORIGINAL_V230_IDENTITY_DRIFT")
            by_id={r["item_id"]:r["crafting_quality"] for r in rows}
            ordinary=j["ordinary_gem_item_ids"]
            groups=comparison.get("quality_source_groups_unadmitted")
            need(type(groups) is list,
                 "V216_JF_QUALITY_ORIGINAL_V220_GROUPS_REQUIRED")
            bounded=[]
            for group in groups:
                ids=group.get("observed_item_ids")
                ranks=group.get("observed_crafting_quality_ranks")
                need(type(ids) is list and type(ranks) is list and
                     len(ids)==len(ranks) and len(set(ids))==len(ids) and
                     all(i in by_id and by_id[i]==q
                         for i,q in zip(ids,ranks)) and
                     (group.get("highest_observed_quality_item_id_unadmitted")
                         in ids or
                      group.get("highest_observed_quality_item_id_unadmitted")
                         is None),
                     "V216_JF_QUALITY_ORIGINAL_V220_OBSERVED_RANK_DRIFT")
                if any(i in ordinary for i in ids):
                    bounded.append({
                        "observed_item_ids":list(ids),
                        "observed_crafting_quality_ranks":list(ranks),
                        "highest_observed_item_id_source_only":
                            group.get(
                                "highest_observed_quality_item_id_unadmitted"),
                        "same_raw_four_stat_vector_source_only":
                            group.get("same_raw_four_stat_vector_source_only")
                                is True,
                        "best_discovered_effect_item_id_source_only":
                            group.get("highest_observed_effect_item_id_source_only",
                                      group.get("highest_observed_quality_item_id_unadmitted")),
                        "comparable_effect_source_only":
                            group.get("observed_effect_vectors_comparable_source_only")
                                is True})
            # When v266 EffectPointsMin is scaled, v220 can have no
            # comparable raw vectors. Reuse the same original selected v230
            # quality rows and ALL source-ranked highest-quality actual
            # v269/v278 candidate observations instead; no separate Gate.
            native_bound=(j.get("numeric_source_owner")==
                          "SIMC_NATIVE_CONTROLLED_GEM_DELTA")
            native_preview=compilation.get(
                "four_stat_simc_native_j_source_unadmitted")
            native_candidate=compilation.get(
                "ordinary_gem_v221_v230_source_candidates_unadmitted")
            if native_bound:
                need(type(native_preview) is dict and
                     native_preview.get("status")==
                         "FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED"
                     and type(native_candidate) is dict
                     and native_candidate.get("status")==
                         "SAME_BUILD_GEM_ITEM_QUALITY_CANDIDATES_UNADMITTED"
                     and native_preview.get("game_build")==
                         preflight["game_build"]
                     and native_preview.get("simc_revision")==
                         preflight["simc_revision"]
                     and native_preview.get("v221_stage_receipt_sha256")==
                         link["v221_stage_receipt_sha256"]
                     and native_preview.get("v230_stage_receipt_sha256")==
                         native_candidate.get("v230_stage_receipt_sha256")
                     and native_preview.get("measured_candidate_ids")==
                         sorted(set(native_preview["measured_candidate_ids"]))
                     and len(native_preview["measured_candidate_ids"])==
                         len(native_preview["native_observations_unadmitted"])
                     and len(native_preview[
                         "source_selected_tier_candidate_ids"])==
                         native_preview["highest_quality_candidate_count"]
                     and set(ordinary)<=set(
                         native_preview["source_selected_tier_candidate_ids"])
                     and set(str(i) for i in ordinary)<=set(
                         native_preview[
                         "selected_numeric_source_proofs_by_item_id"])
                     and all(j["per_item_nominal_rating"][str(i)]==
                             native_preview["rating_by_id"][str(i)]
                             for i in ordinary),
                     "V216_NATIVE_GEM_QUALITY_ORIGINAL_FULL_SOURCE_REQUIRED")
                # These are winning measured candidates, not a claim that
                # a different partner effect is numerically equivalent.
                # The bounded source shortlist and resolved numeric samples
                # support the nominal representative, not UI equivalence.
                bounded=[{
                    "observed_item_ids":[item],
                    "observed_crafting_quality_ranks":[by_id[item]],
                    "highest_observed_item_id_source_only":item,
                    "same_raw_four_stat_vector_source_only":False,
                    "best_discovered_effect_item_id_source_only":item,
                    "comparable_effect_source_only":True,
                    "comparison_basis":
                        "SOURCE_SCOPE_COMPONENT_ORDER_WITH_SAMPLED_SIMC_SIGNATURE"
                } for item in sorted(set(ordinary))]
            nominal_ranks=j.get("observed_quality_rank_by_id")
            nominal_bound=(j.get("numeric_source_owner")==
                           "PACKAGED_SEASON_NOMINAL_PER_ITEM")
            # The original v230 sealed item metadata supplies the quality
            # value. The curated same-build highest-observed reference
            # supplies the expected rank; raw v266 effect points are not used.
            quality_matched=(
                nominal_bound and
                type(nominal_ranks) is dict and
                set(nominal_ranks)==set(str(i) for i in ordinary) and
                all(by_id[i]==nominal_ranks[str(i)] for i in ordinary))
            result["J"]={
                "ordinary_gem_item_ids":list(ordinary),
                "selected_nominal_quality_matches_v230":quality_matched,
                "season_nominal_source_sha256":(
                    j.get("season_nominal_source_sha256")
                    if nominal_bound else None),
                "observed_crafting_quality_by_item_id":{
                    str(item_id):by_id[item_id] for item_id in sorted(set(ordinary))},
                "v230_stage_receipt_sha256":
                    original["v230_stage_receipt_sha256"],
                "v221_stage_receipt_sha256":link["v221_stage_receipt_sha256"],
                "same_enchant_quality_groups_source_only":bounded,
                "ranked_only_within_selected_source_items":True,
                "highest_available_quality_verified":False,
                "same_effect_and_use_conditions_verified":False,
                "real_socket_proof_required":True}
        else:
            result["missing"].append(
                "J_SELECTED_V230_SEALED_QUALITY_SOURCE_PENDING")
    else:
        result["missing"].append("J_SELECTED_NOMINAL_SOURCE_PENDING")
    f=owner_numeric.get("F")
    choices=compilation.get(
        "observed_quality_weapon_choices_unadmitted")
    if type(f) is dict and type(choices) is dict:
        if choices.get("schema")==(
                "v216_existing_flask_quality_and_weapon_mask_join_v1"):
            need(choices.get("game_build")==preflight.get("game_build") and
                 choices.get("simc_revision")==preflight.get("simc_revision") and
                 type(choices.get(
                     "flask_quality_groups_observed_unadmitted")) is list,
                 "V216_JF_QUALITY_ORIGINAL_F_SAME_BUILD_DRIFT")
            found=[]
            for group in choices["flask_quality_groups_observed_unadmitted"]:
                ids=group.get("observed_item_ids")
                ranks=group.get("observed_qualities")
                need(type(ids) is list and type(ranks) is list and
                     len(ids)==len(ranks) and len(set(ids))==len(ids) and
                     all(type(i) is int and i>0 and
                         type(q) is int and q>=0
                         for i,q in zip(ids,ranks)) and
                     (group.get("highest_observed_quality_item_id_unadmitted")
                         in ids or
                      group.get("highest_observed_quality_item_id_unadmitted")
                         is None),
                     "V216_JF_QUALITY_ORIGINAL_F_RANK_GROUP_INVALID")
                if f["physical_item_id"] in ids:
                    need(ranks[ids.index(f["physical_item_id"])]==
                             f["crafting_quality"],
                         "V216_JF_QUALITY_SELECTED_F_ITEM_RANK_DRIFT")
                    found.append(group)
            need(len(found)<=1,
                 "V216_JF_QUALITY_SELECTED_F_DUPLICATE_GROUPS")
            if found:
                g=found[0]
                result["F"]={
                    "selected_item_id":f["physical_item_id"],
                    "selected_crafting_quality":f["crafting_quality"],
                    "observed_item_ids":list(g["observed_item_ids"]),
                    "observed_qualities":list(g["observed_qualities"]),
                    "comparison_status_source_only":g["status"],
                    "highest_observed_quality_item_id_unadmitted":
                        g.get("highest_observed_quality_item_id_unadmitted"),
                    "selected_is_highest_observed_source_only":(
                        g.get("highest_observed_quality_item_id_unadmitted")==
                            f["physical_item_id"]),
                    "discovered_best_effect_accepted_as_quality_policy":(
                        g.get("highest_observed_quality_item_id_unadmitted")==
                            f["physical_item_id"] and
                        g.get("status") in (
                            "TOP_QUALITY_AMONG_OBSERVED_ONLY",
                            "ONLY_ONE_QUALITY_OBSERVED")),
                    "same_effect_and_use_conditions_verified":False,
                    "all_available_quality_ranks_verified":False,
                    "selected_simc_numeric_sha256":
                        f["source_identity_sha256"],
                    "highest_available_quality_verified":False}
            else:
                result["missing"].append(
                    "F_SELECTED_ITEM_OBSERVED_QUALITY_GROUP_PENDING")
        else:
            result["missing"].append(
                "F_ORIGINAL_QUALITY_COMPARISON_PENDING")
    else:
        result["missing"].append(
            "F_SELECTED_SIMC_NUMERIC_OR_QUALITY_SOURCE_PENDING")
    if result["J"] is not None and result["F"] is not None:
        result["status"]="SELECTED_J_F_OBSERVED_QUALITY_BOUND_UNADMITTED"
    return result


def _fresh_source_owner_crosscheck_selected_J_F(*, owner_numeric,
                                               trusted_budget_evidence):
    """Reject a claimed source match with a different J/F amount.

    A real authenticated J source may differ from raw v266 candidates;
    only a provider explicitly reusing the SAME raw-J source identity is
    compared. A selected F must match the measured SimC numeric F. Neither
    check authenticates highest-quality conditions.
    """
    if type(owner_numeric) is not dict:
        return trusted_budget_evidence
    need(type(trusted_budget_evidence) is dict and
         type(trusted_budget_evidence.get("components")) is dict,
         "V216_JF_OWNER_TRUSTED_GJFO_COMPONENTS_REQUIRED")
    proofs=trusted_budget_evidence["components"]
    source_j=owner_numeric.get("J")
    provider_j=proofs.get("J")
    if (type(source_j) is dict and type(provider_j) is dict and
            provider_j.get("source_sha256")==
                source_j["source_identity_sha256"]):
        need(provider_j.get("rating")==source_j["rating"],
             "V216_JF_OWNER_SAME_SOURCE_NOMINAL_J_CONFLICT")
    source_f=owner_numeric.get("F")
    if type(source_f) is dict:
        provider_f=proofs.get("F")
        need(type(provider_f) is dict and
             provider_f.get("rating")==source_f["rating"],
             "V216_JF_OWNER_SELECTED_SIMC_F_NUMBER_CONFLICT")
    return trusted_budget_evidence



def _fresh_special_gem_J_exclusion_source(*, preflight, compilation, j):
    """Return the existing exact direct-zero source for selected special J.

    The physical special gem is excluded from ordinary J only in the source
    scope where direct CHMV is known zero. No effect/proc or socket legality
    certification is implied; SimC remains the owner of nonstatic effects.
    Ordinary-only J retains its original identity.
    """
    layout=preflight.get("physical_gem_layout_unadmitted") or {}
    special=layout.get("special_gem_id")
    if special is None and j.get("special_gem_item_id") is None:
        return {"status":"ORDINARY_ONLY"}
    if (type(special) is not int or special<=0
            or j.get("special_gem_item_id")!=special
            or special in (j.get("ordinary_gem_item_ids") or [])):
        return {"status":"SPECIAL_GEM_LAYOUT_OR_J_IDENTITY_PENDING"}
    rank=compilation.get("primary_gem_rank_source_unadmitted") or {}
    selected=compilation.get("selected_special_gem_direct_CHMV_source_only") or {}
    exact=(rank.get("direct_static_CHMV_source_by_item_id") or {}).get(str(special))
    if (rank.get("status")!="PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED"
            or type(exact) is not dict or exact.get("item_id")!=special
            or type(exact.get("enchant_id")) is not int
            or exact["enchant_id"]<=0
            or rank.get("game_build")!=preflight.get("game_build")
            or rank.get("simc_revision")!=preflight.get("simc_revision")
            or rank.get("v221_stage_receipt_sha256")!=j.get("v221_stage_receipt_sha256")
            or any(type(rank.get(k)) is not str or
                   season_budget_contract.SHA.fullmatch(rank[k]) is None
                   for k in ("v221_stage_receipt_sha256","enchant_source_sha256"))
            or any(selected.get(k)!=v for k,v in exact.items())
            or any(selected.get(k)!=rank.get(k) for k in (
                "game_build","simc_revision","v221_stage_receipt_sha256",
                "enchant_source_sha256"))
            or selected.get("ordinary_J_includes_selected_special") is not False):
        return {"status":"SPECIAL_GEM_EXACT_SAME_BUILD_SOURCE_PENDING"}
    vector=exact.get("direct_static_CHMV_vector_source_only")
    if exact.get("linked_equip_spell_ids_source_only"):
        socket=compilation.get("selected_socket_bonus_native") or {}
        proof=socket.get("linked_special_static") or {}
        g=preflight.get("v277_native_G_preprofile_unadmitted") or {}
        delta=proof.get("buffed_CHMV_delta")
        expected_status=("EXACT_SIMC_SOCKET_BONUS_STATIC_BOUND"
            if layout.get(physical_gems.SOCKET_BONUS_FIELD) else
            "EXACT_INTRINSIC_LINKED_SPECIAL_STATIC_BOUND")
        if (special not in rank.get("preferred_rank_item_ids_source_only",[])
                or socket.get("status")!=expected_status
                or (expected_status=="EXACT_INTRINSIC_LINKED_SPECIAL_STATIC_BOUND"
                    and (socket.get("native_binary_sha256")!=g.get("native_binary_sha256")
                         or socket.get("v232_stage_receipt_sha256")!=(compilation.get(
                            "selected_J_intrinsic_socket_origin_unadmitted") or {}).get(
                                "v232_stage_receipt_sha256")))
                or proof.get("status")!="EXACT_LINKED_SPECIAL_STATIC_ZERO"
                or proof.get("item_id")!=special or proof.get("enchant_id")!=exact["enchant_id"]
                or any(proof.get(k)!=preflight.get(k) for k in ("game_build","simc_revision"))
                or proof.get("layout_sha256")!=digest(canonical(layout).encode("utf8"))
                or proof.get("original_G_native_sha256")!=g.get("native_json2_sha256")
                or proof.get("native_binary_sha256")!=socket.get("native_binary_sha256")
                or proof.get("exact_physical_gem_options_observed") is not True
                or proof.get("static_CHMV_zero") is not True
                or type(delta) is not dict or set(delta)!=set(season_budget_contract.STATS)
                or any(type(v) not in (int,float) or v!=0 for v in delta.values())
                or not all(type(proof.get(k)) is str and season_budget_contract.SHA.fullmatch(proof[k])
                    for k in ("baseline_native_sha256","active_native_sha256",
                              "original_G_native_sha256","native_binary_sha256"))):
            return {"status":"SPECIAL_GEM_DIRECT_CHMV_ACCOUNTING_PENDING"}
        return {"status":"SPECIAL_GEM_DIRECT_ZERO_SOURCE_BOUND",
                "item_id":special,"enchant_id":exact["enchant_id"],
                "game_build":rank["game_build"],"simc_revision":rank["simc_revision"],
                "v221_stage_receipt_sha256":rank["v221_stage_receipt_sha256"],
                "enchant_source_sha256":rank["enchant_source_sha256"],
                "direct_static_CHMV_vector":{s:0 for s in season_budget_contract.STATS},
                "linked_special_static_proof":{k:v for k,v in proof.items()
                    if k!="new_native_calls"}}
    if (exact.get("source_basis")!=
            "EXACT_PRIMARY_OR_ARMOR_COMPONENTS_NO_LINKED_SPELL"
            or type(vector) is not dict
            or set(vector)!=set(season_budget_contract.STATS)
            or any(type(v) is not int or v!=0 for v in vector.values())):
        return {"status":"SPECIAL_GEM_DIRECT_CHMV_ACCOUNTING_PENDING"}
    return {"status":"SPECIAL_GEM_DIRECT_ZERO_SOURCE_BOUND",
            "item_id":special,"enchant_id":exact["enchant_id"],
            "game_build":rank["game_build"],
            "simc_revision":rank["simc_revision"],
            "v221_stage_receipt_sha256":rank["v221_stage_receipt_sha256"],
            "enchant_source_sha256":rank["enchant_source_sha256"],
            "direct_static_CHMV_vector":dict(vector)}


def _fresh_original_J_socket_bonus_scope(*,preflight,compilation,j,socket):
    """Consume exact selected source+Native static proof, not game legality.

    The original v829 comparison already authenticated the execution and
    original v277 G bytes. Bind only its exact layout to the installed J
    component; a different physical item/bonus/level requires its own scope.
    """
    layout=preflight.get("physical_gem_layout_unadmitted") or {}
    proof=compilation.get("selected_socket_bonus_native") or {}
    source=compilation.get("selected_representative_socket_bonus_source_only") or {}
    g=preflight.get("v277_native_G_preprofile_unadmitted") or {}
    bonus=layout.get(physical_gems.SOCKET_BONUS_FIELD)
    extra=socket.get("additional_socket_proof_required_by_slot")
    counts=layout.get("socket_counts")
    if not bonus and proof.get("status")=="EXACT_INTRINSIC_LINKED_SPECIAL_STATIC_BOUND":
        linked=proof.get("linked_special_static") or {}
        ids=proof.get("physical_item_ids_by_slot")
        if (extra!={} or type(counts) is not dict or not counts
                or counts!=socket.get("selected_socket_counts")
                or layout!=compilation.get("physical_gem_layout_unadmitted")
                or layout.get("ordinary_gem_ids")!=j.get("ordinary_gem_item_ids")
                or layout.get("special_gem_id")!=j.get("special_gem_item_id")
                or proof.get("bonus_plan")!={}
                or proof.get("v232_stage_receipt_sha256")!=socket.get("v232_stage_receipt_sha256")
                or any(x.get(k)!=preflight.get(k) for x in (proof,g)
                       for k in ("game_build","simc_revision"))
                or proof.get("original_G_native_sha256")!=g.get("native_json2_sha256")
                or proof.get("native_binary_sha256")!=g.get("native_binary_sha256")
                or type(g.get("target_ilevel")) is not int
                or type(ids) is not dict or set(ids)!=set(counts)
                or any(type(i) is not int or i<=0 for i in ids.values())
                or _fresh_special_gem_J_exclusion_source(
                    preflight=preflight,compilation=compilation,j=j)["status"]!=
                    "SPECIAL_GEM_DIRECT_ZERO_SOURCE_BOUND"
                or not all(type(v) is str and season_budget_contract.SHA.fullmatch(v)
                    for v in (proof.get("v232_stage_receipt_sha256"),
                              proof.get("original_G_native_sha256"),
                              proof.get("native_binary_sha256"),
                              linked.get("active_native_sha256")))):
            return None
        return {"schema":"v830_exact_representative_socket_J_source_v1",
                "intrinsic_socket_source_only":True,
                "game_build":preflight["game_build"],"simc_revision":preflight["simc_revision"],
                "target_ilevel":g["target_ilevel"],
                "representative_spec":proof["representative_spec"],
                "J":j["rating"],"socket_counts":dict(counts),
                "socket_total":layout["socket_total"],
                "ordinary_gem_ids":list(layout["ordinary_gem_ids"]),
                "special_gem_id":layout["special_gem_id"],"special_slot":layout["special_slot"],
                "physical_item_ids_by_slot":dict(ids),"source_socket_bonus_by_slot":{},
                "v232_stage_receipt_sha256":proof["v232_stage_receipt_sha256"],
                "original_G_native_sha256":proof["original_G_native_sha256"],
                "active_native_sha256":linked["active_native_sha256"],
                "native_binary_sha256":proof["native_binary_sha256"],
                "game_socket_legal_verified":False}
    if (not bonus or type(bonus) is not dict or type(extra) is not dict
            or set(bonus)!=set(extra) or type(counts) is not dict
            or counts!=socket.get("selected_socket_counts")
            or layout!=compilation.get("physical_gem_layout_unadmitted")
            or layout.get("ordinary_gem_ids")!=j.get("ordinary_gem_item_ids")
            or layout.get("special_gem_id")!=j.get("special_gem_item_id")
            or proof.get("status")!="EXACT_SIMC_SOCKET_BONUS_STATIC_BOUND"
            or proof.get("bonus_plan")!=bonus
            or source.get("status")!="SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY"
            or proof.get("source_review_sha256")!=source.get("review_receipt_sha256")
            or proof.get("v232_stage_receipt_sha256")!=socket.get("v232_stage_receipt_sha256")
            or source.get("v232_stage_receipt_sha256")!=socket.get("v232_stage_receipt_sha256")
            or any(x.get(k)!=preflight.get(k) for x in (proof,source,g)
                   for k in ("game_build","simc_revision"))
            or proof.get("original_G_native_sha256")!=g.get("native_json2_sha256")
            or type(g.get("target_ilevel")) is not int
            or any(type(proof.get(k)) is not str or
                   season_budget_contract.SHA.fullmatch(proof[k]) is None
                   for k in ("source_review_sha256","v232_stage_receipt_sha256",
                             "original_G_native_sha256","active_native_sha256",
                             "native_binary_sha256"))
            or (proof.get("static_comparison") or {}).get("static_gear_unchanged") is not True
            or (proof.get("static_comparison") or {}).get("exact_bonus_options_observed") is not True):
        return None
    special=layout.get("special_gem_id")
    if special is not None and special not in (
            compilation.get("primary_gem_rank_source_unadmitted") or {}).get(
                "preferred_rank_item_ids_source_only",[]):
        return None
    try:
        proposed=physical_gems.source_supported_socket_candidate(
            intrinsic_counts=source["intrinsic_socket_counts_by_slot"],
            selected_rows=source["selected_rows"],socket_total=layout["socket_total"],need=need)
        if (proposed[physical_gems.SOCKET_BONUS_FIELD]!=bonus
                or {s:n for s,n in proposed["socket_counts"].items() if n>0}!=counts
                or any(bonus[s]["added_socket_count"]!=extra[s] for s in extra)):
            return None
        ids={row["slot"]:row["item_id"] for row in source["selected_rows"]}
        return {"schema":"v830_exact_representative_socket_J_source_v1",
                "game_build":preflight["game_build"],
                "simc_revision":preflight["simc_revision"],
                "target_ilevel":g["target_ilevel"],
                **({"representative_spec":source["representative_spec"]}
                   if source.get("representative_spec") is not None else {}),
                "J":j["rating"],"socket_counts":dict(counts),
                "socket_total":layout["socket_total"],
                "ordinary_gem_ids":list(layout["ordinary_gem_ids"]),
                "special_gem_id":special,"special_slot":layout["special_slot"],
                "physical_item_ids_by_slot":{s:ids[s] for s in counts},
                "source_socket_bonus_by_slot":copy.deepcopy(bonus),
                **{k:proof[k] for k in ("source_review_sha256","v232_stage_receipt_sha256",
                        "original_G_native_sha256","active_native_sha256","native_binary_sha256")},
                "game_socket_legal_verified":False}
    except (EnvironmentBuildBlocked,ValueError,KeyError,TypeError):
        return None


def _fresh_source_owner_original_J_F_components(*, preflight, compilation,
                                                 staged, owner_numeric,
                                                 quality_scope,
                                                 effect_observations):
    """Promote only original already-verified J/F sources into v222 components.

    The live Build has authenticated the v221/v266/v230/v232 source stages
    and v281/v278 paired Native attempts. A J claim needs original ordinary
    gem numeric IDs, an observed-best comparable effect, and intrinsic
    sockets covering its exact selected layout. F additionally needs the
    original selected Native case files and SHA receipts rechecked in place.
    Missing evidence leaves an individual component pending; this is NOT
    a new source collector, effect validator or standalone READY decision.
    """
    out={}
    if (type(staged) is not dict or
            staged.get("status")!="FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED"
            or staged.get("stage_status") not in
                ("EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
            or type(staged.get("stage_receipt_sha256")) is not str or
            season_budget_contract.SHA.fullmatch(
                staged["stage_receipt_sha256"]) is None or
            type(preflight) is not dict or type(compilation) is not dict or
            type(owner_numeric) is not dict or
            type(quality_scope) is not dict):
        return out
    build=preflight.get("game_build")
    manifest=preflight.get("source_catalog_manifest_sha256")
    need(preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA
         and preflight.get("environment_ready") is False
         and preflight.get("simc_revision")==compilation.get("simc_revision")
         and type(build) is str and bool(build)
         and type(manifest) is str and
         season_budget_contract.SHA.fullmatch(manifest) is not None,
         "V216_JF_OWNER_VERIFIED_SAME_BUILD_STAGE_REQUIRED")
    j=owner_numeric.get("J")
    jq=quality_scope.get("J")
    socket=compilation.get("selected_J_intrinsic_socket_origin_unadmitted")
    special_J=(_fresh_special_gem_J_exclusion_source(
        preflight=preflight,compilation=compilation,j=j)
        if type(j) is dict else None)
    bonus_scope=(_fresh_original_J_socket_bonus_scope(
        preflight=preflight,compilation=compilation,j=j,socket=socket)
        if type(j) is dict and type(socket) is dict else None)
    if (type(j) is dict and type(jq) is dict and type(socket) is dict and
            special_J["status"] in (
                "ORDINARY_ONLY","SPECIAL_GEM_DIRECT_ZERO_SOURCE_BOUND") and
            (bonus_scope is not None or
             ((compilation.get("selected_socket_bonus_native") or {}).get("status")!=
                "EXACT_INTRINSIC_LINKED_SPECIAL_STATIC_BOUND"
             and socket.get("status") in (
                "J_INTRINSIC_COUNTS_BOUND_SOURCE_ONLY",
                "J_SIMC_DECLARED_FULL_GEM_PROFILE_SOURCE_ONLY")
             and (socket.get("additional_socket_proof_required_by_slot")=={}
                 or (socket.get("status")==
                     "J_SIMC_DECLARED_FULL_GEM_PROFILE_SOURCE_ONLY" and
                     _fresh_declared_four_ordinary_base_compatibility(
                         layout=compilation.get(
                             "physical_gem_layout_unadmitted"),
                         extra=socket.get(
                             "additional_socket_proof_required_by_slot"))))))
            and socket.get("observed_J_unadmitted")==j.get("rating")
            and type(socket.get("v232_stage_receipt_sha256")) is str and
            season_budget_contract.SHA.fullmatch(
                socket["v232_stage_receipt_sha256"]) is not None):
        ids=j.get("ordinary_gem_item_ids")
        groups=jq.get("same_enchant_quality_groups_source_only")
        need(type(ids) is list and bool(ids) and
             type(groups) is list and
             type(j.get("rating")) is int and j["rating"]>0 and
             jq.get("ordinary_gem_item_ids")==ids and
             type(jq.get("v230_stage_receipt_sha256")) is str and
             season_budget_contract.SHA.fullmatch(
                 jq["v230_stage_receipt_sha256"]) is not None and
             jq.get("v221_stage_receipt_sha256")==
                 j["v221_stage_receipt_sha256"] and
             sum(j["per_item_nominal_rating"][str(i)] for i in ids)==
                 j["rating"] and
             jq.get("real_socket_proof_required") is True,
             "V216_JF_OWNER_ORIGINAL_J_NUMERIC_QUALITY_SOCKET_DRIFT")
        valid=(
            jq.get("selected_nominal_quality_matches_v230") is True and
            jq.get("season_nominal_source_sha256")==
                j.get("season_nominal_source_sha256")
            if j.get("numeric_source_owner")==
               "PACKAGED_SEASON_NOMINAL_PER_ITEM" else True)
        for group in groups:
            seen=group.get("observed_item_ids")
            winner=group.get("best_discovered_effect_item_id_source_only")
            if not any(i in ids for i in (seen or [])):
                continue
            if (type(seen) is not list or
                    group.get("comparable_effect_source_only") is not True
                    or winner not in seen
                    or any(i!=winner for i in ids if i in seen)):
                valid=False
        if valid:
            src={"owner":j["source_identity_sha256"],
                 "v230_stage_receipt_sha256":jq["v230_stage_receipt_sha256"],
                 "v232_stage_receipt_sha256":
                     socket["v232_stage_receipt_sha256"],
                 "socket_counts":dict(socket["selected_socket_counts"])}
            if special_J["status"]!="ORDINARY_ONLY":
                src["special_gem_direct_zero_source"]=special_J
            if bonus_scope is not None:
                src["exact_representative_socket_source"]=bonus_scope
            # Bind the existing four-ordinary J compatibility to this sealed
            # alternate representative, not to an unproved physical socket.
            # The default source path and its identity remain byte-identical.
            alternate=socket.get("alternate_representative_scope")
            alternate_four=None
            layout=compilation.get("physical_gem_layout_unadmitted") or {}
            if (bonus_scope is None and alternate is not None
                    and special_J["status"]=="ORDINARY_ONLY"
                    and layout==preflight.get("physical_gem_layout_unadmitted")
                    and layout.get("special_gem_id") is None
                    and layout.get("special_slot") is None
                    and layout.get("socket_total")==4
                    and layout.get("ordinary_gem_ids")==ids
                    and layout.get("socket_counts")==socket["selected_socket_counts"]
                    and len(ids)==len(set(ids))==4
                    and (socket["additional_socket_proof_required_by_slot"]=={}
                         or _fresh_declared_four_ordinary_base_compatibility(
                             layout=layout,
                             extra=socket["additional_socket_proof_required_by_slot"]))):
                alternate_four={"schema":"alternate_four_ordinary_J_scope_v1",
                    "representative_spec":alternate,"game_build":build,
                    "simc_revision":preflight["simc_revision"],"J":j["rating"],
                    "socket_total":4,"special_gem_id":None,
                    "ordinary_gem_ids":list(ids),
                    "v232_stage_receipt_sha256":socket["v232_stage_receipt_sha256"],
                    "game_socket_legal_verified":False}
                environment_manifest.verify_alternate_four_ordinary_J_scope(
                    alternate_four,game_build=build,simc_revision=preflight["simc_revision"],
                    J=j["rating"])
                src["alternate_four_ordinary_source"]=alternate_four
            out["J"]={
                "rating":j["rating"],"game_build":build,
                **({"exact_representative_socket_source":bonus_scope}
                   if bonus_scope is not None else {}),
                **({"alternate_four_ordinary_source":alternate_four}
                   if alternate_four is not None else {}),
                "source_catalog_manifest_sha256":manifest,
                "source_sha256":digest(canonical(src).encode("utf8")),
                "source_verification":"VALID_SAME_SEASON_SOURCE",
                "budget_policy":"NOMINAL_ORDINARY_GEMS_ONLY",
                "effect_quality_policy":(
                    "BEST_OBSERVED_NOMINAL_SEASON_SOURCE"
                    if j.get("numeric_source_owner")==
                        "PACKAGED_SEASON_NOMINAL_PER_ITEM"
                    else "BEST_DISCOVERED_COMPARABLE"),
                "original_J_source_sha256":j["source_identity_sha256"],
                "intrinsic_socket_receipt_sha256":
                    socket["v232_stage_receipt_sha256"]}
    f=owner_numeric.get("F")
    fq=quality_scope.get("F")
    if (type(f) is dict and type(fq) is dict and
            fq.get("selected_item_id")==f.get("physical_item_id") and
            fq.get("discovered_best_effect_accepted_as_quality_policy")
                is True and
            type(effect_observations) is list):
        physical=[row for row in effect_observations
                  if type(row) is dict and row.get("kind")=="flask"
                  and type(row.get("physical_item_native_source_unadmitted"))
                      is dict and
                  row["physical_item_native_source_unadmitted"].get(
                      "physical_item_id")==f["physical_item_id"]]
        if len(physical)==1:
            row=physical[0]
            src=row["physical_item_native_source_unadmitted"]
            recs=row.get("native_case_receipts")
            need(row.get("status")==
                 "SIMC_STATIC_CHMV_EFFECT_OBSERVED_NOT_ADMITTED"
                 and row.get("F_candidate_unadmitted")==f["rating"]
                 and row.get("static_CHMV_candidate")==
                     f["static_CHMV_vector"]
                 and src.get("schema")==
                     consumable_simc_relation.MEASUREMENT_BINDING_SCHEMA
                 and src.get("source_only") is True
                 and src.get("game_build")==build
                 and src.get("simc_revision")==compilation["simc_revision"]
                 and src.get("physical_item_id")==f["physical_item_id"]
                 and src.get("crafting_quality")==f["crafting_quality"]
                 and src.get("simc_input_token")==f["simc_input_token"]
                 and src.get("source_candidate_sha256")==
                     f["source_candidate_sha256"]
                 and type(recs) is list and len(recs)==2 and
                 [r.get("receipt_sha256") for r in recs]==
                     f["native_pair_receipt_sha256"]
                 and type(row.get("observed")) is dict,
                 "V216_JF_OWNER_SELECTED_ORIGINAL_F_SOURCE_DRIFT")
            root=pathlib.Path(compilation["stage_root"]).resolve()
            need(root.is_dir() and not root.is_symlink(),
                 "V216_JF_OWNER_NATIVE_STAGE_ROOT_REQUIRED")
            observed=row["observed"]
            for variant, rec in zip(("baseline","active"),recs):
                path=pathlib.Path(rec.get("receipt_path",""))
                folder=path.parent
                need(path.is_file() and not path.is_symlink()
                     and folder.is_dir() and not folder.is_symlink()
                     and folder.resolve().parent==root/"source"
                     and folder.name.startswith("v278_"+variant+"_")
                     and path.name=="receipt.json"
                     and 0<path.stat().st_size<=native_effect_pair.MAX_RECEIPT,
                     "V216_JF_OWNER_F_ORIGINAL_NATIVE_RECEIPT_LOCATION")
                raw=path.read_bytes()
                need(digest(raw)==rec["receipt_sha256"],
                     "V216_JF_OWNER_F_ORIGINAL_NATIVE_RECEIPT_SHA_DRIFT")
                try:
                    sealed=json.loads(raw)
                    identity=sealed["identity"]
                    profile_sha=observed[variant+"_profile_sha256"]
                except (ValueError,TypeError,KeyError) as exc:
                    raise EnvironmentBuildBlocked(
                        "V216_JF_OWNER_F_ORIGINAL_NATIVE_RECEIPT_INVALID"
                    ) from exc
                need(sealed.get("schema")==native_effect_pair.SCHEMA
                     and sealed.get("status")=="NATIVE_JSON2_CAPTURED"
                     and identity.get("variant")==variant
                     and identity.get("simc_revision")==
                         compilation["simc_revision"]
                     and identity.get("binary_sha256")==
                         row.get("binary_sha256")
                     and identity.get("source_profile_sha256")==
                         row.get("source_profile_sha256")
                     and identity.get("profile_sha256")==profile_sha
                     and identity.get("iterations")==1
                     and type(sealed.get("native_json2_sha256")) is str
                     and season_budget_contract.SHA.fullmatch(
                         sealed["native_json2_sha256"]) is not None,
                     "V216_JF_OWNER_F_ORIGINAL_NATIVE_CASE_IDENTITY_DRIFT")
                native=folder/"native.json"
                need(native.is_file() and not native.is_symlink()
                     and native_effect_pair.file_sha(native)==
                         sealed["native_json2_sha256"],
                     "V216_JF_OWNER_F_ORIGINAL_NATIVE_JSON2_SHA_DRIFT")
            out["F"]={
                "rating":f["rating"],"game_build":build,
                "source_catalog_manifest_sha256":manifest,
                "source_sha256":f["source_identity_sha256"],
                "source_verification":"EXACT_NATIVE",
                "selected_flask_item_id":f["physical_item_id"],
                "simc_input_token":f["simc_input_token"],
                "crafting_quality":f["crafting_quality"],
                "static_CHMV_vector":dict(f["static_CHMV_vector"]),
                "native_pair_receipt_sha256":
                    list(f["native_pair_receipt_sha256"]),
                "effect_quality_policy":"BEST_DISCOVERED_COMPARABLE"}
    return out


def _fresh_source_owner_merge_original_J_F(*, trusted_budget_evidence,
                                           owner_components):
    """Attach authenticated existing J/F once; never override other proofs."""
    if not owner_components:
        return trusted_budget_evidence
    need(type(trusted_budget_evidence) is dict and
         type(trusted_budget_evidence.get("components")) is dict and
         type(owner_components) is dict and
         set(owner_components)<={"J","F"},
         "V216_JF_OWNER_COMPLETE_BUDGET_EVIDENCE_REQUIRED")
    parts=trusted_budget_evidence["components"]
    for name,verified in owner_components.items():
        previous=parts.get(name)
        need(previous is None or
             (type(previous) is dict and all(
                 previous.get(k)==v for k,v in verified.items())),
             "V216_JF_OWNER_PROVIDER_"+name+"_CONFLICT")
    return {**trusted_budget_evidence,
            "components":{**parts,**{
                key:parts.get(key) or val
                for key,val in owner_components.items()}}}


def _fresh_source_owner_native_G_component(*, native_G, preflight,
                                           compilation, staged, target_ilevel,
                                           physical_G_probe=None):
    """Reuse the ORIGINAL v277-verified Native G as one source-owner component.

    This is called only after v277.collect and the same v216/v217 source
    compilation. Recheck its small sealed receipt and exact catalog scope,
    without another SimC subprocess, JSON2 parse, binary hash or source fetch.
    It authenticates only generic physical G, NEVER J/F/O, Policy A or READY.
    """
    if (type(native_G) is not dict or native_G.get("status")!=
            "G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING" or
            not native_G.get("native_run_folder")):
        # Legacy synthetic/source-only rows cannot be owner evidence.
        return None
    need(type(preflight) is dict and type(compilation) is dict and
         type(staged) is dict and
         staged.get("status")=="FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED" and
         staged.get("original_v216_preflight_sha256")==
             preflight.get("preflight_sha256") and
         preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA and
         preflight.get("environment_ready") is False and
         preflight.get("simc_revision")==compilation.get("simc_revision") and
         type(preflight.get("game_build")) is str and
         type(preflight.get("source_catalog_manifest_sha256")) is str and
         season_budget_contract.SHA.fullmatch(
             preflight["source_catalog_manifest_sha256"]) is not None and
         type(target_ilevel) is int and target_ilevel>0,
         "V216_NATIVE_G_OWNER_ORIGINAL_SOURCE_SCOPE_REQUIRED")
    root=pathlib.Path(compilation["stage_root"]).resolve()
    folder=pathlib.Path(native_G["native_run_folder"])
    need(root.is_dir() and not root.is_symlink() and
         folder.is_dir() and not folder.is_symlink() and
         folder.resolve().parent==root/"source" and
         folder.name.startswith("v277_native_G_") and
         len(folder.name)==len("v277_native_G_")+24,
         "V216_NATIVE_G_OWNER_SEALED_STAGE_LOCATION_REQUIRED")
    receipt_file=folder/"receipt.json"
    need(receipt_file.is_file() and not receipt_file.is_symlink() and
         0<receipt_file.stat().st_size<=zero_history_G_native.MAX_RECEIPT,
         "V216_NATIVE_G_OWNER_RECEIPT_REQUIRED")
    raw=receipt_file.read_bytes()
    need(digest(raw)==native_G.get("native_receipt_sha256"),
         "V216_NATIVE_G_OWNER_RECEIPT_SHA_DRIFT")
    try:
        receipt=json.loads(raw)
        identity=receipt["identity"]
        observed=receipt["observed_G"]
        expected=season_budget_contract.standardize_representative_G(
            observed_G_total=observed["observed_G_total"],
            target_ilevel=target_ilevel,
            source_observation_sha256=observed["native_json2_sha256"])
    except (ValueError,TypeError,KeyError,
            season_budget_contract.SeasonBudgetBlocked) as exc:
        raise EnvironmentBuildBlocked(
            "V216_NATIVE_G_OWNER_ORIGINAL_NATIVE_RECORD_INVALID") from exc
    v277=preflight.get("v277_native_G_preprofile_unadmitted")
    need(type(v277) is dict and
         v277.get("status")==
             "NATIVE_G_NUMERIC_SOURCE_ONLY_JFO_AND_ADMISSION_PENDING" and
         v277.get("game_build")==preflight["game_build"] and
         v277.get("simc_revision")==preflight["simc_revision"] and
         v277.get("target_ilevel")==target_ilevel and
         v277.get("native_receipt_sha256")==digest(raw) and
         v277.get("native_json2_sha256")==observed["native_json2_sha256"] and
         v277.get("standardization")==expected and
         v277.get("standardized_G")==expected["standardized_G"] and
         v277.get("source_profile_receipt_sha256")==
             native_G.get("source_profile_receipt_sha256") and
         receipt.get("status")=="PASS_NATIVE_OBSERVED_G_UNPROMOTED" and
         receipt.get("returncode")==0 and
         receipt.get("new_native_calls")==1 and
         receipt.get("native_json2_sha256")==observed["native_json2_sha256"] and
         identity.get("source_game_build")==preflight["game_build"] and
         identity.get("simc_source_revision")==preflight["simc_revision"] and
         identity.get("target_ilevel")==target_ilevel and
         identity.get("source_receipt_sha256")==
             native_G.get("source_profile_receipt_sha256") and
         identity.get("executable_sha256")==
             native_G.get("native_binary_sha256") and
         identity.get("compiled_game_build_not_proven") is True and
         observed.get("generic_G_numeric_reference_usable") is True and
         observed.get("generic_G_current_season_membership_required") is False and
         observed.get("full_G_approved") is False and
         observed.get("source_profile_receipt_sha256")==
             native_G.get("source_profile_receipt_sha256") and
         observed.get("target_ilevel")==target_ilevel and
         observed.get("standardized_G_preview_unapproved")==expected and
         native_G.get("standardization")==expected and
         native_G.get("standardized_G")==expected["standardized_G"] and
         native_G.get("full_G_approved") is False and
         native_G.get("environment_ready") is False,
         "V216_NATIVE_G_OWNER_ORIGINAL_PROOF_OR_PROFILE_DRIFT")
    # Only the original v233 profile may identify the separate Fury
    # dual-twohand G track. An unsealed spec label or bare number cannot.
    track={}
    if type(physical_G_probe) is dict and physical_G_probe.get(
            "profile_receipt_path"):
        p=pathlib.Path(physical_G_probe["profile_receipt_path"]).resolve()
        need(p.is_file() and not p.is_symlink() and
             p.is_relative_to(root) and p.stat().st_size<=200_000,
             "V216_G_REFERENCE_TRACK_SOURCE_RECEIPT_MISSING")
        try:
            prepared=json.loads(p.read_text("utf8"))
        except (OSError,ValueError,TypeError) as exc:
            raise EnvironmentBuildBlocked(
                "V216_G_REFERENCE_TRACK_SOURCE_RECEIPT_INVALID") from exc
        need(prepared.get("receipt_sha256")==simc_source.digest(
                simc_source.canonical({k:v for k,v in prepared.items()
                    if k!="receipt_sha256"}).encode("utf8")) and
             prepared.get("schema")==g_probe_profile.SCHEMA and
             prepared.get("status")==
                "EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED" and
             prepared.get("receipt_sha256")==
                native_G["source_profile_receipt_sha256"] and
             prepared.get("game_build_declared_by_simc_source")==
                preflight["game_build"] and
             prepared.get("target_ilevel")==target_ilevel and
             prepared.get("generic_G_physical_conditions_verified") is True,
             "V216_G_REFERENCE_TRACK_NATIVE_SOURCE_MISMATCH")
        if (prepared.get("class"),prepared.get("spec"))==("warrior","fury"):
            slots=prepared.get("selected_G_slot_ids")
            need(type(slots) is dict and
                 set(("main_hand","off_hand"))<=set(slots) and
                 slots["main_hand"]!=slots["off_hand"],
                 "V216_FURY_DUAL_TWOHAND_SOURCE_REQUIRED")
            track={"reference_G_track":"fury_dual_2h",
                   "reference_G_profile_receipt_sha256":
                       prepared["receipt_sha256"]}
    return {"rating":expected["standardized_G"],
            "game_build":preflight["game_build"],
            "source_catalog_manifest_sha256":
                preflight["source_catalog_manifest_sha256"],
            "source_sha256":observed["native_json2_sha256"],
            "source_verification":"EXACT_NATIVE",
            "standardization":expected,**track}


def _fresh_source_owner_merge_native_G(*, trusted_budget_evidence,
                                       owner_G):
    """Attach one already verified native component, not a second G budget."""
    if owner_G is None:
        return trusted_budget_evidence
    need(type(trusted_budget_evidence) is dict and
         type(trusted_budget_evidence.get("components")) is dict and
         type(owner_G) is dict,
         "V216_NATIVE_G_OWNER_COMPLETE_EVIDENCE_REQUIRED")
    components=trusted_budget_evidence["components"]
    current=components.get("G")
    need(current is None or (type(current) is dict and
         all(current.get(k)==owner_G[k] for k in owner_G)),
         "V216_NATIVE_G_OWNER_PROVIDER_COMPONENT_CONFLICT")
    return {**trusted_budget_evidence,
            "components":{**components,"G":(current or owner_G)}}




def _fresh_source_owner_selected_O_component(*, preflight, staged,
                                             compilation, selected,
                                             original_oil, numeric, choices,
                                             scaled_native_gear,
                                             target_ilevel):
    """Use existing exact SimC/DB2/weapon owners for selected physical O.

    This is the normal source-owner connection into v222/v212, not an effect
    simulator or an independent certification Gate. No new Native/network:
    the original v296 raw static source or v297 measured SimC precombat
    stat is already in the same v216 execution. An unmatched selection
    remains pending rather than being interpreted as O=0.
    """
    oils=(selected or {}).get("oil_item_ids_by_hand") or {}
    if not oils:
        return None
    if not (type(preflight) is dict and type(staged) is dict
            and staged.get("status")==
                "FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED"
            and type(compilation) is dict
            and type(original_oil) is dict
            and original_oil.get("schema")==oil_raw_source.SCHEMA
            and original_oil.get("source_unbuffed") is True
            and type(numeric) is dict and type(choices) is dict
            and type(scaled_native_gear) is list):
        return None
    build=preflight.get("game_build")
    revision=preflight.get("simc_revision")
    manifest=preflight.get("source_catalog_manifest_sha256")
    need(original_oil.get("game_build")==build
         and original_oil.get("simc_revision")==revision
         and choices.get("game_build")==build
         and choices.get("simc_revision")==revision
         and compilation.get("simc_revision")==revision
         and type(manifest) is str
         and season_budget_contract.SHA.fullmatch(manifest) is not None,
         "V216_SELECTED_O_ORIGINAL_SEASON_DRIFT")
    by_enchant={r["enchant_id"]:r for r in original_oil["items"]}
    need(len(by_enchant)==len(original_oil["items"]),
         "V216_SELECTED_O_ORIGINAL_ENCHANT_DUPLICATE")
    matches=choices.get("oil_representative_weapon_matches_unadmitted",[])
    need(type(matches) is list,
         "V216_SELECTED_O_WEAPON_MASK_SOURCE_INVALID")
    rows=numeric.get("oil",[])
    need(type(rows) is list,"V216_SELECTED_O_NUMERIC_SOURCE_INVALID")
    measured={(x["physical_item_id"],x["selected_hand"]):x["measurement"]
              for x in scaled_native_gear}
    need(len(measured)==len(scaled_native_gear),
         "V216_SELECTED_O_DUPLICATE_SIMC_GEAR_MEASUREMENT")
    by_hand={}
    identities=[]
    reusable_scopes={}
    for hand,item_id in sorted(oils.items()):
        candidates=[r for r in rows
                    if r.get("physical_item_id")==item_id and
                    r.get("selected_hand")==hand]
        weapons=[r for r in matches
                 if r.get("physical_item_id")==item_id
                 and r.get("hand")==hand
                 and r.get("status")==(
                    "SAME_BUILD_REPRESENTATIVE_WEAPON_MASK_MATCH_SOURCE_ONLY")]
        need(len(candidates)<=1 and len(weapons)<=1,
             "V216_SELECTED_O_ORIGINAL_ITEM_OR_HAND_DUPLICATE")
        if len(candidates)!=1 or len(weapons)!=1:
            return None
        row,weapon=candidates[0],weapons[0]
        origin=by_enchant.get(row.get("simc_enchant_id"))
        if origin is None or row.get("status") not in (
                "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY",
                "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY"):
            return None
        if not _oil_source_ilevel_allowed(row,target_ilevel):
            return None
        vec=row.get("static_CHMV_vector_unadmitted")
        need(type(vec) is dict
             and set(vec)==set(season_budget_contract.STATS)
             and all(type(v) is int and v>=0 for v in vec.values())
             and sum(vec.values())>0
             and vec==weapon.get("static_O_for_hand_unadmitted")
             and row.get("static_O_unbuffed_source_sha256")==
                 original_oil["source_sha256"]
             and row.get("game_build")==build
             and row.get("simc_revision")==revision
             and type(row.get("physical_item_source_candidate_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 row["physical_item_source_candidate_sha256"]) is not None,
             "V216_SELECTED_O_STATIC_SOURCE_OR_MASK_DRIFT")
        actual_weapon=weapon.get(
            "selected_representative_weapon_id_unadmitted")
        need(type(actual_weapon) is int and actual_weapon>0,
             "V216_SELECTED_O_REPRESENTATIVE_WEAPON_MISSING")
        pair=measured.get((item_id,hand))
        if row["status"]=="SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY":
            need(type(pair) is dict
                 and pair.get("status")==(
                     "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY")
                 and pair.get("simc_input_token")==row["simc_input_token"]
                 and pair.get("enchant_id")==row["simc_enchant_id"]
                 and pair.get("game_build")==build
                 and pair.get("simc_revision")==revision
                 and pair.get("selected_hand")==hand
                 and pair.get("representative_weapon_id")==actual_weapon
                 and pair.get("target_ilevel")==target_ilevel
                 and pair.get("talent_buffed_stats_not_used") is True
                 and pair.get("static_CHMV_vector_unadmitted")==vec,
                 "V216_SELECTED_O_SIMC_WEAPON_PROFILE_OR_STATIC_DRIFT")
        else:
            # A direct integer DBC stat needs no SimC scaling process,
            # but still uses the same v281 physical identity + v286 masks.
            need(origin.get("static_CHMV_vector")==vec,
                 "V216_SELECTED_O_RAW_STATIC_SOURCE_DRIFT")
        by_hand[hand]={
            "physical_item_id":item_id,
            "simc_input_token":row["simc_input_token"],
            "static_CHMV_vector":dict(vec)}
        if pair is not None and row["status"]=="SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY":
            proof=oil_raw_source.measured_player_scaled_scope(
                source=original_oil,measurement=pair,oil=by_hand[hand])
            if proof is not None:
                reusable_scopes[hand]=proof
        identities.append({
            **({"reusable_static_scope":reusable_scopes[hand]}
               if hand in reusable_scopes else {}),
            "hand":hand,"physical_item_id":item_id,
            "crafting_quality":row["crafting_quality"],
            "simc_enchant_id":row["simc_enchant_id"],
            "candidate_sha256":row[
                "physical_item_source_candidate_sha256"],
            "representative_weapon_id":actual_weapon,
            # New positive-O installs own a distinct identity when the
            # final-weapon scope is present. Do not collide with an old
            # immutable v113 profile under the same installed manifest.
            **({"weapon_use_masks_source_only":
                    weapon["weapon_use_masks_source_only"],
                "source_min_ilevel":row["source_min_ilevel"],
                "source_max_ilevel":row["source_max_ilevel"],
                "scaled_rating_ilevel":(
                    target_ilevel if row["status"]==
                    "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY" else None)}
               if type(weapon.get("weapon_use_masks_source_only")) is dict
               else {}),
            "native_receipts":list(row.get(
                "simc_native_receipt_sha256",[])),
            "vector":dict(vec)})
    total={stat:sum(row["static_CHMV_vector"][stat]
                    for row in by_hand.values())
           for stat in season_budget_contract.STATS}
    identity={
        "source_sha256":original_oil["source_sha256"],
        "weapon_mask_stage_identities":
            choices.get("oil_source_stage_identities"),
        "selected_original_physical_items":identities}
    return {
        "rating":total,"game_build":build,
        "source_catalog_manifest_sha256":manifest,
        "source_sha256":digest(canonical(identity).encode("utf8")),
        "source_verification":"VALID_SAME_SEASON_SOURCE",
        "selected_oil_item_ids_by_hand":dict(oils),
        "applied_hands":sorted(oils),
        "weapon_applicability_verified":True,
        "oil_by_hand":by_hand,
        **({"reusable_static_scopes_by_hand":reusable_scopes} if reusable_scopes else {}),
        "source_owner":"ORIGINAL_V281_V286_V296_AND_OPTIONAL_V297"}


def _fresh_source_owner_merge_selected_O(*,trusted_budget_evidence,
                                         original_O):
    """Attach exactly the same internally verified O owner, once."""
    if original_O is None:return trusted_budget_evidence
    need(type(trusted_budget_evidence) is dict
         and type(trusted_budget_evidence.get("components")) is dict
         and type(original_O) is dict,
         "V216_SELECTED_O_OWNER_BUDGET_INPUT_REQUIRED")
    existing=trusted_budget_evidence["components"].get("O")
    need(existing is None or (type(existing) is dict
         and all(existing.get(k)==v for k,v in original_O.items())),
         "V216_SELECTED_O_PROVIDER_SOURCE_CONFLICT")
    return {**trusted_budget_evidence,
            "components":{**trusted_budget_evidence["components"],
                          "O":existing or dict(original_O)}}


def _fresh_original_default_base_install_inputs(*, preflight, staged,
                                                 original_G, original_J_F,
                                                 selected_budget_items,
                                                 target_ilevel, user,
                                                 original_O=None):
    """Build v222 input from already verified G/J/F/selected O source owners.

    The normal season-wide local web call cannot supply Python callbacks.
    A positive selected oil requires an authenticated original O component;
    unmeasured/static source-only previews cannot install. No user-supplied
    numbers, new effect engine, or special gear L/E enter this baseline.
    """
    if (user is not None or type(selected_budget_items) is not dict
            or (bool(selected_budget_items.get("oil_item_ids_by_hand"))
                and type(original_O) is not dict)
            or type(original_G) is not dict
            or type(original_J_F) is not dict
            or set(original_J_F)!={"J","F"}):
        return None
    need(type(preflight) is dict and
         preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA
         and preflight.get("environment_ready") is False
         and type(staged) is dict
         and staged.get("status")=="FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED"
         and staged.get("stage_status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
         and staged.get("original_v216_preflight_sha256")==
             preflight.get("preflight_sha256")
         and type(target_ilevel) is int and target_ilevel>0
         and type(preflight.get("source_artifact_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preflight["source_artifact_sha256"]) is not None
         and type(preflight.get("source_catalog_manifest_sha256")) is str
         and season_budget_contract.SHA.fullmatch(
             preflight["source_catalog_manifest_sha256"]) is not None,
         "V216_DEFAULT_BASE_ORIGINAL_STAGE_REQUIRED")
    selected_flask=selected_budget_items.get("flask_item_id")
    need(type(selected_flask) is int and selected_flask>0
         and original_J_F["F"].get("selected_flask_item_id")==
             selected_flask
         and original_G.get("source_verification")=="EXACT_NATIVE"
         and original_J_F["J"].get("source_verification")==
             "VALID_SAME_SEASON_SOURCE"
         and original_J_F["F"].get("source_verification")=="EXACT_NATIVE",
         "V216_DEFAULT_BASE_SELECTED_FLASK_OR_SOURCE_DRIFT")
    game_build=preflight["game_build"]
    manifest=preflight["source_catalog_manifest_sha256"]
    for name,component in (
            ("G",original_G),("J",original_J_F["J"]),
            ("F",original_J_F["F"])):
        need(component.get("game_build")==game_build
             and component.get("source_catalog_manifest_sha256")==manifest
             and type(component.get("rating")) is int
             and component["rating"]>0
             and type(component.get("source_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 component["source_sha256"]) is not None,
             "V216_DEFAULT_BASE_"+name+"_SAME_BUILD_PROVENANCE_DRIFT")
    standard=original_G.get("standardization")
    need(type(standard) is dict and
         standard.get("target_ilevel")==target_ilevel,
         "V216_DEFAULT_BASE_G_TARGET_ILEVEL_DRIFT")
    # v233's base has no selected enchant or optional SPECIAL EQUIPMENT.
    # Therefore fixed L/E=0 applies only to this season-wide baseline.
    # An optional existing special remains excluded from J.
    zero={k:0 for k in season_budget_contract.STATS}
    selected_oils=selected_budget_items["oil_item_ids_by_hand"]
    selected_O=(dict(original_O) if selected_oils else
        season_budget_contract.explicit_no_oil_component(
            game_build=game_build,
            source_catalog_manifest_sha256=manifest,
            selected_oil_item_ids_by_hand={}))
    if selected_oils:
        need(selected_O.get("selected_oil_item_ids_by_hand")==selected_oils
             and selected_O.get("weapon_applicability_verified") is True
             and selected_O.get("game_build")==game_build
             and selected_O.get("source_catalog_manifest_sha256")==manifest,
             "V216_DEFAULT_SELECTED_O_AUTHENTICATED_SOURCE_DRIFT")
    evidence={
        "schema":season_budget_contract.SCHEMA,
        "game_build":game_build,
        "simc_revision":preflight["simc_revision"],
        "source_catalog_manifest_sha256":manifest,
        "source_catalog_artifact_sha256":
            preflight["source_artifact_sha256"],
        "target_ilevel":target_ilevel,
        "components":{"G":dict(original_G),
                      "J":dict(original_J_F["J"]),
                      "F":dict(original_J_F["F"]),"O":selected_O},
        "fixed_L":dict(zero),"fixed_E":dict(zero),
        "G_reference_excludes_selected_E":True,
        "scope":("REPRESENTATIVE_WITH_SOURCE_VERIFIED_SELECTED_O"
                 if selected_oils else
                 "UNENCHANTED_REPRESENTATIVE_EXPLICIT_NO_OIL")}
    # Existing v222 owns arithmetic and source identity; no new budget.
    season_budget_contract.preprofile_budget(
        source_catalog={"game_build":game_build,
            "simc_revision":preflight["simc_revision"],
            "manifest_sha256":manifest},
        source_artifact_sha256=preflight["source_artifact_sha256"],
        evidence=evidence,target_ilevel=target_ilevel)
    return {"trusted_budget_evidence":evidence,
            "trusted_policy_A_receipts_by_id":{}}


def _fresh_source_owner_merge_policy_A_original_source_relation(
        *,preflight,staged,trusted_policy_A_receipts_by_id):
    """Reuse sealed v217 source + SimC syntax + narrowly proven static E0.

    Product/quality and Native gameplay remain unproved here. Unknown or
    spell-driven E is NEVER inferred as zero.
    """
    need(type(trusted_policy_A_receipts_by_id) is dict,
         "V216_POLICY_A_INTERNAL_PROVIDER_RECEIPTS_REQUIRED")
    meta=(preflight.get("optional_policy_A_evidence_unadmitted")
          if type(preflight) is dict else None)
    source=(meta.get("original_v217_source_relation_receipts_internal")
            if type(meta) is dict else None)
    if not source:
        return trusted_policy_A_receipts_by_id
    need(type(source) is dict and type(staged) is dict
         and staged.get("status")==
             "FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED"
         and staged.get("original_v216_preflight_sha256")==
             preflight.get("preflight_sha256")
         and staged.get("stage_status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
         and meta.get("v217_source_relation_scoped_only") is True
         and meta.get("v217_source_relation_receipt_count")==len(source)
         and meta.get("source_catalog_manifest_sha256")==
             preflight.get("source_catalog_manifest_sha256")
         and meta.get("source_catalog_artifact_sha256")==
             preflight.get("source_artifact_sha256")
         and preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA
         and preflight.get("environment_ready") is False,
         "V216_POLICY_A_ORIGINAL_V217_SEALED_SCOPE_REQUIRED")
    need(all(type(k) is int and k>0 and type(v) is dict
             for k,v in trusted_policy_A_receipts_by_id.items()),
         "V216_POLICY_A_PROVIDER_ITEM_MAP_INVALID")
    merged={k:dict(v) for k,v in trusted_policy_A_receipts_by_id.items()}
    for item_id,parts in source.items():
        need(type(item_id) is int and item_id>0
             and type(parts) is dict
             and set(parts) in ({"source_relation"},
                                {"source_relation","simc_input"},
                                {"source_relation","product_input"},
                                {"source_relation","simc_input","product_input"},
                                {"source_relation","simc_input",
                                 "chmv_budget"},
                                {"source_relation","simc_input","product_input",
                                 "chmv_budget"})
             and type(parts["source_relation"]) is dict,
             "V216_POLICY_A_V217_SOURCE_RELATION_SHAPE_DRIFT")
        proof=parts["source_relation"]
        ident=proof.get("identity")
        need(type(ident) is dict and
             ident.get("kind")=="permanent_enchant" and
             ident.get("exact_id")==item_id and
             ident.get("game_build")==preflight.get("game_build") and
             ident.get("simc_revision")==preflight.get("simc_revision") and
             ident.get("catalog_sha256")==
                 preflight.get("source_catalog_manifest_sha256") and
             type(ident.get("slot")) is str and bool(ident["slot"]) and
             type(ident.get("simc_token")) is str
             and bool(ident["simc_token"]) and
             proof.get("status")==
                 auto_admission.PROOF_STATUSES["source_relation"] and
             type(proof.get("evidence_sha256")) is str
             and season_budget_contract.SHA.fullmatch(
                 proof["evidence_sha256"]) is not None,
             "V216_POLICY_A_V217_ORIGINAL_SOURCE_PROOF_DRIFT")
        existing=merged.get(item_id,{})
        need("source_relation" not in existing or
             existing["source_relation"]==proof,
             "V216_POLICY_A_PROVIDER_SOURCE_RELATION_CONFLICT")
        incoming=dict(existing)
        incoming["source_relation"]=dict(proof)
        if "simc_input" in parts:
            simc=parts["simc_input"]
            need(type(simc) is dict and
                 simc.get("identity")==ident and
                 simc.get("status")==auto_admission.PROOF_STATUSES[
                     "simc_input"] and
                 type(simc.get("evidence_sha256")) is str and
                 season_budget_contract.SHA.fullmatch(
                     simc["evidence_sha256"]) is not None and
                 simc.get("input_field")=="enchant_id="+str(item_id) and
                 simc.get("effect_mechanism_reimplemented") is False and
                 simc.get("gameplay_or_native_effect_attested") is False,
                 "V216_POLICY_A_ORIGINAL_SIMC_INPUT_SYNTAX_PROOF_DRIFT")
            need("simc_input" not in existing or
                 existing["simc_input"]==simc,
                 "V216_POLICY_A_PROVIDER_SIMC_INPUT_CONFLICT")
            incoming["simc_input"]=dict(simc)
        if "product_input" in parts:
            product=parts["product_input"]
            need(type(product) is dict
                 and product.get("identity")==ident
                 and product.get("status")==auto_admission.PROOF_STATUSES[
                     "product_input"]
                 and type(product.get("evidence_sha256")) is str
                 and season_budget_contract.SHA.fullmatch(
                     product["evidence_sha256"]) is not None
                 and product.get("source_quality_family_verified") is True
                 and product.get("same_build_physical_join_verified") is True
                 and product.get("exact_application_scope_verified") is True
                 and product.get("quality_owner")==
                     "SEALED_V191_V583_CRAFTING_FAMILY_NOT_EFFECT_STRENGTH"
                 and type(product.get("verified_quality_rank")) is int
                 and type(product.get("quality_source_sha256")) is str
                 and season_budget_contract.SHA.fullmatch(
                     product["quality_source_sha256"]) is not None,
                 "V607_POLICY_A_SOURCE_QUALITY_IDENTITY_OR_OWNER_INVALID")
            need("product_input" not in existing or
                 existing["product_input"]==product,
                 "V607_POLICY_A_PROVIDER_PRODUCT_QUALITY_CONFLICT")
            incoming["product_input"]=dict(product)
        if "chmv_budget" in parts:
            owner=parts["chmv_budget"]
            zero=dict.fromkeys(season_budget_contract.STATS,0)
            need(type(owner) is dict and
                 owner.get("identity")==ident and
                 owner.get("status")==auto_admission.PROOF_STATUSES[
                     "chmv_budget"] and
                 type(owner.get("evidence_sha256")) is str and
                 season_budget_contract.SHA.fullmatch(
                     owner["evidence_sha256"]) is not None and
                 owner.get("no_double_count") is True and
                 owner.get("unknown_static_chmv") is False and
                 type(owner.get("fixed_E")) is dict and
                 set(owner["fixed_E"])==set(zero) and
                 all(type(owner["fixed_E"][stat]) is int and
                     0<=owner["fixed_E"][stat]<=100000
                     for stat in zero) and
                 ((owner["fixed_E"]==zero and
                   owner.get("static_E_evidence_owner")==
                     "PINNED_SIMC_STATIC_NONCHMV_DBC_COMPONENTS") or
                  (sum(owner["fixed_E"].values())>0 and
                   owner.get("static_E_evidence_owner")==
                     "PINNED_SIMC_EXACT_UNSCALED_STATIC_CHMV_DBC_COMPONENTS")) and
                 owner.get("gameplay_or_native_effect_attested") is False,
                 ("V216_POLICY_A_ORIGINAL_STATIC_E0_SOURCE_PROOF_DRIFT"
                  if owner.get("static_E_evidence_owner")==
                      "PINNED_SIMC_STATIC_NONCHMV_DBC_COMPONENTS" else
                  "V216_POLICY_A_ORIGINAL_STATIC_E_SOURCE_PROOF_DRIFT"))
            need("chmv_budget" not in existing or
                 existing["chmv_budget"]==owner,
                 "V216_POLICY_A_PROVIDER_CHMV_E0_CONFLICT")
            incoming["chmv_budget"]=dict(owner)
        merged[item_id]=incoming
    return merged


def _fresh_source_owner_recover_permanent_enchant_scaled_E(
        *,preflight,compilation,collected,original_receipts,binary,
        target_ilevel):
    """Target only Policy A E gaps, reusing actual SimC initial gear Native.

    No item-ID whitelist, effect model, extra optimizer, or user-provided
    receipts. The original v233/v232/v230/v213 and source-bound binary
    must agree. Native cases are the existing v278 immutable cache, with
    v297 reading SimC's unbuffed total gear. Uncertain observations remain
    per-item pending without blocking a verified G/J/F/O base environment.
    """
    result={"schema":"v632_v216_original_scaled_enchant_E_repair_v1",
            "status":"NO_SCALED_E_MEASUREMENT_NEEDED",
            "new_native_calls":0,"native_E_registered":0,
            "native_E_pending":[],"attempted_enchant_ids":[],
            "original_source_candidates":None,
            "full_product_e2e":"PENDING",
            "effect_proc_dps_not_reimplemented":True,
            "base_GJFO_not_blocked_by_optional_E":True}
    need(type(original_receipts) is dict and
         type(preflight) is dict and type(compilation) is dict
         and type(collected) is dict,
         "V632_POLICY_A_ORIGINAL_INTERNAL_CONTEXT_REQUIRED")
    planned=(preflight.get("optional_policy_A_evidence_unadmitted") or {}).get(
        "static_E_repair_plan_unadmitted")
    if type(planned) is not dict:
        return original_receipts,result
    targets=[item for item in planned.get("items",[])
             if item.get("next_action")==
                "REUSE_EXACT_NATIVE_PAIR_OR_MEASURE_SELECTED_ITEM"]
    result["original_source_candidates"]=(preflight.get("enchant_candidates"))
    if not targets:
        return original_receipts,result
    # Inspect *all* discovered options each new season, but Native is
    # only for the exact rating gaps. Any source-proven E0 or integral
    # unscaled E is already in original_receipts and never remeasured.
    if binary is None:
        result["status"]="OPTIONAL_ENCHANT_SIMC_BINARY_NOT_CONFIGURED"
        result["native_E_pending"]=[
            {"enchant_id":item["enchant_id"],
             "reason":"SIMC_BINARY_REQUIRED"} for item in targets]
        return original_receipts,result
    # Preserve the existing bounded optional Native work policy. Exceeding
    # that bound is not missing G/J/F/O evidence: defer the unresolved E
    # worklist, without dropping any already verified option receipts.
    if len(targets)>128:
        result["status"]="OPTIONAL_ENCHANT_WORKLIST_LIMIT_PENDING"
        result["native_E_pending"]=[{
            "enchant_id":item["enchant_id"],
            "reason":"V632_OPTIONAL_ENCHANT_WORKLIST_UNBOUNDED"}
            for item in targets]
        return original_receipts,result
    try:
        root=pathlib.Path(compilation["stage_root"]).resolve(strict=True)
        source,sha=environment_manifest.read_json(
            compilation["source_catalog_path"])
        need(sha==preflight["source_artifact_sha256"] and
             source["manifest_sha256"]==
                preflight["source_catalog_manifest_sha256"] and
             source["game_build"]==preflight["game_build"] and
             source["simc_revision"]==preflight["simc_revision"],
             "V632_ORIGINAL_V213_SOURCE_SHA_DRIFT")
        representative=collected.get("fresh_one_spec_simc_representative") or {}
        stage=representative["source_stage"]
        relative=stage["output_paths"]["candidate"]
        rep_path=pathlib.Path(representative["candidate_path"]).resolve(strict=True)
        need(type(relative) is str
             and relative.startswith("source/")
             and rep_path==root/relative
             and rep_path.is_file() and not rep_path.is_symlink(),
             "V632_ORIGINAL_V232_REPRESENTATIVE_PATH_DRIFT")
        receipt=stage_engine._read_receipt(
            root/".stage_receipts"/(stage["stage_id"]+".json"))
        raw=rep_path.read_bytes()
        need(receipt.get("receipt_sha256")==stage["receipt_sha256"]
             and receipt.get("output_paths",{}).get("candidate")==relative
             and receipt.get("outputs",{}).get("candidate",{}).get(
                 "sha256")==digest(raw),
             "V632_ORIGINAL_V232_REPRESENTATIVE_RECEIPT_DRIFT")
        rep=json.loads(raw)
        ids=rep["selected_G_slot_ids"]
        need(rep["game_build"]==source["game_build"]
             and rep["simc_revision"]==source["simc_revision"]
             and rep["target_ilevel"]==target_ilevel
             and type(ids) is dict and 1<=len(ids)<=15
             and len(set(ids.values()))==len(ids),
             "V632_ORIGINAL_V232_ITEM_IDENTITY_DRIFT")
        probe=collected["fresh_one_spec_physical_G_probe"]
        profile=pathlib.Path(probe["profile_path"]).resolve(strict=True)
        profile_receipt_path=pathlib.Path(
            probe["profile_receipt_path"]).resolve(strict=True)
        need(profile.is_relative_to(root)
             and profile_receipt_path.is_relative_to(root)
             and not profile.is_symlink()
             and profile.is_file()
             and not profile_receipt_path.is_symlink()
             and profile_receipt_path.is_file(),
             "V632_ORIGINAL_V233_PROFILE_STAGE_REQUIRED")
        profile_receipt=json.loads(profile_receipt_path.read_text("utf8"))
        need(profile_receipt["status"]==
                "EXACT_SIMC_SOURCE_PROFILE_PREPARED_NOT_EXECUTED"
             and profile_receipt["physical_profile_sha256"]==
                digest(profile.read_bytes())
             and profile_receipt["selected_G_slot_ids"]==ids
             and profile_receipt["source_candidate_receipt_sha256"]==
                rep["receipt_sha256"]
             and profile_receipt["game_build_declared_by_simc_source"]==
                source["game_build"]
             and profile_receipt["target_ilevel"]==target_ilevel,
             "V632_ORIGINAL_V233_PROFILE_RECEIPT_DRIFT")
        seed=collected.get("fresh_lazy_full_pinned_simc_item_source") or {}
        metadata=simc_item_metadata.from_seed(
            directory=seed["source_dir"],item_ids=sorted(ids.values()))
        need(metadata["game_build"]==source["game_build"]
             and metadata["simc_revision"]==source["simc_revision"]
             and metadata["source_sha256"]==rep["item_data_sha256"]
             and metadata["source_receipt_sha256"]==
                rep["source_seed_receipt_sha256"],
             "V632_ORIGINAL_V230_ITEM_DATA_SHA_DRIFT")
        by_item={row["item_id"]:row for row in metadata["items"]}
        originals={item["enchant_id"]:item for item in
                   source["catalog"]["enchants"]["items"]}
        classified={item["enchant_id"]:item for item in
                    source["enchant_classification"]["rows"]}
        need(len(originals)==len(classified)==preflight[
            "enchant_candidates"],
            "V632_ALL_SEASON_ENCHANT_SOURCE_COVERAGE_DRIFT")
    except (EnvironmentBuildBlocked,KeyError,ValueError,TypeError,OSError,
            AttributeError,stage_engine.StageExecutionBlocked,
            simc_item_metadata.ItemMetadataBlocked) as exc:
        result["status"]="OPTIONAL_ENCHANT_ORIGINAL_SOURCE_NOT_REUSABLE"
        result["native_E_pending"]=[{
            "enchant_id":item["enchant_id"],
            "reason":str(exc).split(":",1)[0]} for item in targets]
        return original_receipts,result
    merged={key:dict(value) for key,value in original_receipts.items()}
    for item in targets:
        eid=item["enchant_id"]
        result["attempted_enchant_ids"].append(eid)
        existing=merged.get(eid,{})
        original=originals.get(eid)
        cls=classified.get(eid)
        if (type(original) is not dict or type(cls) is not dict
            or set(existing)!={"source_relation","simc_input","product_input"}
            or cls.get("unknown_components")!=[]
            or cls.get("static_chmv_rating_present_in_dbc") is not True
            or cls.get("budget_policy")!=(
                "STATIC_E_REQUIRES_EXACT_MATCHED_NATIVE_PROFILE_AND_IS_FIXED_INSIDE_G")
            or type(cls.get("static_chmv_stats")) is not list
            or not cls["static_chmv_stats"]):
            result["native_E_pending"].append({
                "enchant_id":eid,"reason":"SOURCE_PROOF_OR_STATIC_SCOPE_PENDING"})
            continue
        origin_mask={key:original[key] for key in (
            "item_class","inventory_type_mask","item_subclass_mask")}
        match=None
        for slot,item_id in sorted(ids.items()):
            try:
                scope=auto_admission.selected_equipment_source_mask_match(
                    permanent_source=origin_mask,
                    item_metadata=by_item[item_id],selected_slot=slot)
                if scope["matched"]:
                    match=(slot,item_id)
                    break
            except (ValueError,KeyError,TypeError):
                continue
        if match is None:
            result["native_E_pending"].append({
                "enchant_id":eid,
                "reason":"NO_EXACT_REFERENCE_ITEM_MATCHES_SIMC_ENCHANT_MASK"})
            continue
        slot,item_id=match
        try:
            observed=permanent_enchant_native_E.measure(
                stage_root=root,source_profile_path=profile,
                binary=binary,simc_revision=source["simc_revision"],
                game_build=source["game_build"],
                target_ilevel=target_ilevel,
                slot=slot,item_id=item_id,enchant_id=eid)
        except (permanent_enchant_native_E.EnchantEBlocked,
                native_effect_pair.NativePairBlocked,
                oil_precombat_gear.OilGearBlocked,
                ValueError,TypeError,OSError,KeyError) as exc:
            result["native_E_pending"].append({
                "enchant_id":eid,"reason":str(exc).split(":",1)[0]})
            continue
        result["new_native_calls"]+=observed["new_native_calls"]
        E=observed.get("fixed_E_unadmitted")
        if (observed["status"]!=
             "SIMC_PERMANENT_ENCHANT_EXACT_INITIAL_GEAR_E_UNADMITTED"
            or type(E) is not dict
            or set(E)!=set(season_budget_contract.STATS)
            or any(type(E[k]) is not int or not 0<=E[k]<=100000
                   for k in E)
            or sorted(k for k,v in E.items() if v)!=
                cls["static_chmv_stats"]):
            result["native_E_pending"].append({
                "enchant_id":eid,
                "reason":observed.get("reason",observed["status"])})
            continue
        try:
            identity=existing["source_relation"]["identity"]
            need(existing["simc_input"].get("identity")==identity
                 and existing["product_input"].get("identity")==identity
                 and identity.get("exact_id")==eid
                 and identity.get("game_build")==source["game_build"]
                 and identity.get("simc_revision")==source["simc_revision"]
                 and identity.get("catalog_sha256")==source["manifest_sha256"]
                 and observed["enchant_id"]==eid
                 and observed["item_id"]==item_id
                 and observed["slot"]==slot
                 and observed["target_ilevel"]==target_ilevel
                 and observed["game_build"]==source["game_build"]
                 and observed["simc_revision"]==source["simc_revision"]
                 and observed["source_profile_sha256"]==
                    profile_receipt["physical_profile_sha256"]
                 and observed["unbuffed_initial_gear_stats_from_simc"] is True
                 and observed["gear_override_used"] is False
                 and observed["only_selected_item_enchant_changed"] is True,
                 "V632_INTERNAL_EXACT_SCOPED_NATIVE_PROOF_DRIFT")
            payload={
                "identity":identity,
                "source_artifact_sha256":preflight["source_artifact_sha256"],
                "source_catalog_sha256":source["manifest_sha256"],
                "v232_source_receipt_sha256":stage["receipt_sha256"],
                "v233_profile_receipt_sha256":profile_receipt["receipt_sha256"],
                "v230_item_data_sha256":metadata["source_sha256"],
                "original_simc_binary_sha256":observed["binary_sha256"],
                "original_simc_profile_sha256":observed["source_profile_sha256"],
                "original_native_pair_receipt_sha256":
                    observed["native_case_receipt_sha256"],
                "scope":{"slot":slot,"item_id":item_id,
                         "target_ilevel":target_ilevel},
                "static_E":E}
            budget={
                "identity":identity,
                "status":auto_admission.PROOF_STATUSES["chmv_budget"],
                "evidence_sha256":digest(canonical(payload).encode("utf8")),
                "no_double_count":True,
                "unknown_static_chmv":False,
                "fixed_E":dict(E),
                "static_E_evidence_owner":
                    "SIMC_EXACT_INITIAL_GEAR_NATIVE_TWO_CASE_STATIC_RATING",
                "gameplay_or_native_effect_attested":False}
            # Existing v220 and v196 must still check all four exact receipt
            # families before v212 can atomically publish the option.
            need(auto_admission.decide({
                "kind":"permanent_enchant",
                "exact_id":eid,
                "simc_token":identity["simc_token"],
                "slot":identity["slot"],
                "slot_status":("SOURCE_MASK_RESOLVED"
                               if "/" not in identity["slot"] and
                               not identity["slot"].startswith("WEAPON_SUBCLASS_")
                               else
                               "RING_HAND_SELECTED_BY_FINAL_USER_EQUIPMENT"
                               if identity["slot"]=="finger1/finger2" else
                               "WEAPON_HAND_SELECTED_BY_FINAL_USER_EQUIPMENT"),
                "game_build":identity["game_build"],
                "simc_revision":identity["simc_revision"],
                "catalog_sha256":identity["catalog_sha256"]},
                {**existing,"chmv_budget":budget})["eligible"],
                "V632_EXACT_NATIVE_POLICY_A_DECISION_NOT_ELIGIBLE")
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            result["native_E_pending"].append({
                "enchant_id":eid,"reason":str(exc).split(":",1)[0]})
            continue
        merged[eid]={**existing,"chmv_budget":budget}
        result["native_E_registered"]+=1
    result["status"]=(
        "OPTIONAL_ENCHANT_SCALED_E_ALL_TARGETS_VERIFIED"
        if result["native_E_registered"]==len(targets)
        else "OPTIONAL_ENCHANT_SCALED_E_PARTIAL_PENDING")
    return merged,result


def _fresh_source_owner_exact_no_oil(*, preflight, selected_budget_items,
                                     trusted_budget_evidence):
    """Reuse v222's original O=0 proof ONLY for explicitly selected no oil.

    Neither missing selections nor source-only numeric previews grant O
    ownership. G/J/F and selected actual oils still need their source owners.
    """
    if (selected_budget_items is None or
            selected_budget_items.get("oil_item_ids_by_hand") != {}):
        return trusted_budget_evidence
    need(type(preflight) is dict and
         preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA and
         preflight.get("environment_ready") is False and
         type(preflight.get("game_build")) is str and
         type(preflight.get("source_catalog_manifest_sha256")) is str and
         season_budget_contract.SHA.fullmatch(
             preflight["source_catalog_manifest_sha256"]) is not None,
         "V216_SOURCE_OWNER_NO_OIL_ORIGINAL_PREFLIGHT_REQUIRED")
    need(type(trusted_budget_evidence) is dict and
         type(trusted_budget_evidence.get("components")) is dict,
         "V216_SOURCE_OWNER_NO_OIL_BUDGET_COMPONENTS_REQUIRED")
    exact=season_budget_contract.explicit_no_oil_component(
        game_build=preflight["game_build"],
        source_catalog_manifest_sha256=preflight[
            "source_catalog_manifest_sha256"],
        selected_oil_item_ids_by_hand={})
    components=trusted_budget_evidence["components"]
    need("O" not in components or components["O"]==exact,
         "V216_SOURCE_OWNER_NO_OIL_PROOF_CONFLICT")
    return {**trusted_budget_evidence,
            "components":{**components,"O":exact}}



def _v788_profile_default_code_sha256():
    """Fingerprint the common observation owner, not the whole coordinator.

    Like the existing physical G stage, include the local producer and its
    helpers plus the actual imported source/serialization/CLI dependencies.
    The session controller contributes only the consumed roster/race values,
    which are separately bound to the input identity.
    """
    import inspect
    import v193_simc_local_updater as updater
    import v143_specialization_contracts as contracts
    import v055_simc_item_selection as item_serializer
    owners=[EnvironmentBuildBlocked,need,canonical,digest,
            zero_history_G_native.sha_file,
            _v788_profile_default_code_sha256,
            _fresh_v788_profile_default_observation]
    modules=[optional_source_join,simc_item_metadata,simc_representative,
             simc_representative.chooser,contracts,item_serializer,updater,
             stage_engine]
    imported=stage_engine.module_dependency_fingerprint(
        [pathlib.Path(module.__file__) for module in modules])
    return digest(canonical({
        "schema":"v788_profile_default_code_identity_v2",
        "owner_functions":{fn.__name__:digest(inspect.getsource(fn).encode("utf8"))
                           for fn in owners},
        "imported_modules_sha256":imported["sha256"]}).encode("utf8"))


def _fresh_v788_profile_default_observation(*, collected, compilation,
                                            binary, target_ilevel,
                                            allow_new=True):
    """One optional profile-generation stage within normal environment Build.
    Selected layouts may reuse the exact common observation, but must not
    launch a new all-spec profile generation on an observation cache miss.
    Cache hits do not parse weapons or launch SimC. Optional failures never
    prevent the base environment from installing.
    """
    import v193_simc_local_updater as updater
    import v106_user_session_controller as sessions
    import subprocess

    if binary is None:
        return None
    gear=collected.get("fresh_ordinary_gear") or {}
    seed=collected.get("fresh_lazy_full_pinned_simc_item_source") or {}
    try:
        root=pathlib.Path(compilation["stage_root"]).resolve()
        # A cold selected-layout build needs no binary hash or code scan
        # just to establish that no common observation has been saved.
        if not allow_new:
            receipts=root/".stage_receipts"
            if (receipts.is_symlink() or not receipts.is_dir() or
                    not any(p.is_file() and not p.is_symlink()
                            for p in receipts.glob(
                                "fresh-v788-simc-defaults-*.json"))):
                return None
        build=collected["expected_game_build"]
        revision=compilation["simc_revision"]
        path=pathlib.Path(gear["candidate_path"])
        exe=pathlib.Path(binary).resolve()
        need(path.is_file() and not path.is_symlink() and
             path.resolve().is_relative_to(root) and exe.is_file() and
             type(seed.get("receipt_sha256")) is str and
             re.fullmatch(r"[a-f0-9]{64}",seed["receipt_sha256"]) is not None,
             "V788_CURRENT_WEAPON_OR_BINARY_SOURCE_PENDING")
        gear_raw=path.read_bytes()
        # The v484 default observer consumes only the supported roster and
        # race from session controls. Capture those values once, use the
        # exact same snapshot for generation, and exclude unrelated session
        # controls, cache/optimizer code and starter talents from identity.
        supported_specs=tuple(sessions.SUPPORTED)
        race_by_spec={"/".join(k):sessions.standard_controls(k)["race"]
                      for k in supported_specs}
        inputs={"game_build":build,"simc_revision":revision,
                "binary_sha256":zero_history_G_native.sha_file(exe),
                "gear_sha256":digest(gear_raw),
                "item_source_receipt_sha256":seed["receipt_sha256"],
                "target_ilevel":target_ilevel,
                "character_level_policy":"SIMC_COMPILED_DEFAULT_MAX_LEVEL",
                "race_by_spec":race_by_spec,
                "code_sha256":_v788_profile_default_code_sha256()}
        key=digest(canonical(inputs).encode("utf8"))[:24]
        outputs={"defaults":"source/v788_simc_defaults_"+key+".json"}
        dest=root/outputs["defaults"]
        def execute():
            receipt={}
            try:
                weapons=optional_source_join.current_source_profile_default_weapons(
                    gear=json.loads(gear_raw),seed_directory=seed["source_dir"],
                    game_build=build,simc_revision=revision)
                need(weapons["specializations"],"V788_NO_CURRENT_SOURCE_WEAPONS")
                updater.probe_cli(exe,expected_build=build)
                season={"character_level":None,"target_ilevel":target_ilevel,
                        "specializations":weapons["specializations"]}
                observed=optional_source_join.extract_simc_profile_defaults(
                    binary=exe,season=season,receipt=receipt,
                    supported_specs=supported_specs,
                    standard_controls=lambda key:{"race":race_by_spec["/".join(key)]},
                    allow_partial=True)
                doc={"schema":"v788_simc_default_observation_v1",
                     "game_build":build,"simc_revision":revision,
                     "binary_sha256":inputs["binary_sha256"],
                     "compiled_game_build_verified":True,
                     "weapon_source_receipt_sha256":weapons["source_receipt_sha256"],
                     "initialization_sha256":digest(canonical(season).encode("utf8")),
                     "character_level":receipt["character_level"],
                     "observed_defaults":observed}
                optional_source_join.verify_default_observation(
                    doc,game_build=build,simc_revision=revision)
                result={"status":"OBSERVED","observation":doc,
                        "missing_specializations":weapons["missing_specializations"],
                        "profile_generation_processes":1}
            except (ValueError,KeyError,TypeError,OSError,RuntimeError,
                    subprocess.SubprocessError) as exc:
                result={"status":"OPTIONAL_DEFAULTS_PENDING",
                        "reason":str(exc)[:400],
                        "diagnostic_tail":receipt.get("diagnostic_tail",""),
                        "profile_generation_processes":receipt.get(
                            "profile_generation_processes",0)}
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(canonical(result)+"\n",encoding="utf8")
        def valid_result(found):
            if found.get("status")=="OPTIONAL_DEFAULTS_PENDING":
                return type(found.get("reason")) is str
            doc=found.get("observation")
            return (found.get("status")=="OBSERVED" and
                    optional_source_join.verify_default_observation(
                        doc,game_build=build,simc_revision=revision) and
                    doc["binary_sha256"]==inputs["binary_sha256"])
        stage_args=dict(root=root,stage_id="fresh-v788-simc-defaults-"+key,
            stage_version="v788-profile-defaults-v1",inputs=inputs,
            outputs=outputs)
        if allow_new:
            stage=stage_engine.execute_stage(**stage_args,execute=execute,
                validate=lambda files:valid_result(
                    json.loads(files["defaults"].read_text("utf8"))))
        else:
            # Only the original COMPLETE receipt and exact input fingerprint
            # can authorize a hit. No RUNNING recovery, cache writes, or
            # execution is permitted on this optional read-only path.
            receipt=root/".stage_receipts"/(stage_args["stage_id"]+".json")
            if not receipt.is_file() or receipt.is_symlink():
                return None
            stage=stage_engine.verify_stage(**stage_args)
        result=json.loads(dest.read_text("utf8"))
        if not allow_new and not valid_result(result):
            return None
        return {**result,"stage_status":stage["status"],
                "stage_receipt_sha256":stage["receipt_sha256"],
                "new_profile_generation_processes":(
                    result.get("profile_generation_processes",0)
                    if stage["status"]=="EXECUTED_AND_SEALED" else 0)}
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        return {"status":"OPTIONAL_DEFAULTS_PENDING","reason":str(exc)[:400]}


# The existing v484 source owner now owns the projection and its cache.
# Retain the coordinator's internal entry points for callers.
_fresh_v680_source_owned_food_potion_uncached = optional_source_join._fresh_v680_source_owned_food_potion_uncached
_fresh_v680_source_owned_food_potion = optional_source_join._fresh_v680_source_owned_food_potion


def _attach_compiled_optional_consumable_source(collected, compilation):
    """A sealed physical candidate is not a completed compiler identity.
    Keep original missing compiler inputs observable instead of accessing
    fields absent from a legitimate PENDING result (including old installs).
    """
    if compilation.get("status")!="FRESH_V191_V211_V213_COMPILED_UNADMITTED":
        return
    revision=compilation.get("simc_revision")
    build=collected.get("expected_game_build")
    if (type(revision) is not str or not simc_source.REV.fullmatch(revision)
            or type(build) is not str):
        return
    observed=collected.get("fresh_food_potion_item_sources")
    if (type(observed) is dict and observed.get("status")==
            "FRESH_FOOD_POTION_FLASK_ENHANCEMENT_DB2_CANDIDATES_NOT_USER_ADMITTED"):
        stage=observed.get("source_stage") or {}
        sha=stage.get("receipt_sha256")
        if (stage.get("status") in (
                "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED") and
                type(sha) is str and re.fullmatch(r"[a-f0-9]{64}",sha)):
            compilation.setdefault("source_owned_optional_consumables",{
                "game_build":build,"simc_revision":revision,
                "source_receipt_sha256":sha,"rows":[]})


def _install_verified_fresh_environment_only(*, compilation, staged,
                                             trusted_budget_evidence,
                                             target_ilevel, manual_final_T=None,
                                             trusted_policy_A_receipts_by_id=None):
    """Finish the SAME v216/v217 Environment Build after source verification.

    This INTERNAL boundary takes only source-owner-authenticated v222 GJFO
    evidence and existing v220 exact item receipts. Source-only previews,
    user-submitted JSON, or catalog stage SHA by itself MUST NOT call it.
    No new data collector, Native, cache, separate season DB or DPS run.
    """
    need(type(compilation) is dict and type(staged) is dict and
         type(trusted_budget_evidence) is dict and
         type(trusted_policy_A_receipts_by_id) is dict and
         staged.get("schema")==environment_manifest.FRESH_SEASON_STAGE_SCHEMA and
         staged.get("status")==
             "FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED" and
         staged.get("stage_status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED") and
         type(staged.get("stage_receipt_sha256")) is str,
         "V216_FRESH_INSTALL_TRUSTED_STAGE_AND_BUDGET_REQUIRED")
    source_path=pathlib.Path(compilation["source_catalog_path"])
    stage_root=pathlib.Path(compilation["stage_root"])
    staged_path=pathlib.Path(staged["stage_output_path"])
    need(source_path.is_file() and not source_path.is_symlink() and
         stage_root.is_dir() and not stage_root.is_symlink() and
         staged_path.is_file() and not staged_path.is_symlink() and
         source_path.resolve().is_relative_to(stage_root.resolve()) and
         staged_path.resolve().is_relative_to(stage_root.resolve()),
         "V216_FRESH_INSTALL_SOURCE_OR_STAGE_OUTSIDE_WORKSPACE")
    catalog,catalog_sha=environment_manifest.read_json(source_path)
    sealed, _ = environment_manifest.read_json(staged_path)
    environment_manifest.verify_fresh_source_environment(sealed)
    need(sealed["manifest_sha256"]==staged["manifest_sha256"] and
         sealed["original_v216_preflight_sha256"]==
             staged["original_v216_preflight_sha256"],
         "V216_FRESH_INSTALL_STAGED_SOURCE_RECEIPT_DRIFT")
    # Same original v196 normal product catalog and v220 Policy A pipeline.
    ui=user_catalog.public_options(source_path)
    # DK permanent runes originate ONLY from the current pinned SimC class
    # module collected within this Build. No user JSON or previous-season ID.
    dk_stage=compilation.get("dk_runeforge_source_options")
    verified_dk=None
    if (type(dk_stage) is dict and dk_stage.get("status")==
            "PINNED_SIMC_DK_RUNEFORGE_OPTIONS_SEALED"):
        dk_path=pathlib.Path(dk_stage["catalog_path"]).resolve()
        need(dk_path.is_relative_to(stage_root.resolve()) and
             dk_path.is_file() and not dk_path.is_symlink(),
             "V216_DK_PINNED_SOURCE_OUTSIDE_ORIGINAL_BUILD")
        doc=json.loads(dk_path.read_text(encoding="utf8"))
        dk_rune_source.verify(doc,game_build=catalog["game_build"],
                              simc_revision=catalog["simc_revision"])
        need(doc["manifest_sha256"]==dk_stage["manifest_sha256"] and
             type(dk_stage.get("source_stage_receipt_sha256")) is str and
             len(dk_stage["source_stage_receipt_sha256"])==64,
             "V216_DK_PINNED_SOURCE_OR_STAGE_SHA_DRIFT")
        verified_dk={**doc,"source_stage_receipt_sha256":
                    dk_stage["source_stage_receipt_sha256"]}
    installed=environment_manifest.compile_fresh_installed_environment(
        source_catalog=catalog,source_artifact_sha256=catalog_sha,
        staged_source_environment=sealed,
        trusted_budget_evidence=trusted_budget_evidence,
        source_ui=ui,
        trusted_policy_A_receipts_by_id=trusted_policy_A_receipts_by_id,
        target_ilevel=target_ilevel,manual_final_T=manual_final_T,
        verified_DK_runeforge_source=verified_dk,
        source_optional_consumables=compilation.get(
            "source_owned_optional_consumables"),
        source_embellishments=compilation.get("source_owned_embellishments"),
        embellishment_source_checked=compilation.get(
            "embellishment_source_checked") is True)
    key=installed["manifest_sha256"][:20]
    stage_id="fresh-v212-installed-"+key
    output="fresh_source/v212_installed_"+key+".json"
    path=stage_root/output
    encoded=environment_manifest.canonical(installed)+"\n"
    def execute():
        path.parent.mkdir(parents=True,exist_ok=True)
        need(not path.exists() and not path.is_symlink(),
             "V216_FRESH_INSTALL_OUTPUT_ALREADY_EXISTS_UNRECEIPTED")
        path.write_text(encoded,encoding="utf8")
    def validate(files):
        saved=files["environment"]
        if saved.is_symlink() or saved.read_text(encoding="utf8")!=encoded:
            return False
        return environment_manifest.verify_fresh_installed_environment(
            json.loads(saved.read_text(encoding="utf8")))
    receipt=stage_engine.execute_stage(
        root=stage_root,stage_id=stage_id,
        stage_version="v212-fresh-installed-environment-1",
        inputs={"manifest_sha256":installed["manifest_sha256"],
                "source_stage_sha256":sealed["manifest_sha256"],
                "trusted_budget_evidence_sha256":
                    installed["trusted_budget_evidence_sha256"],
                "policy_A_prepared_sha256":
                    installed["original_v196_prepared_options_sha256"]},
        outputs={"environment":output},execute=execute,validate=validate)
    return {"schema":environment_manifest.FRESH_SEASON_INSTALLED_SCHEMA,
            "status":installed["status"],
            "manifest_sha256":installed["manifest_sha256"],
            "source_stage_sha256":sealed["manifest_sha256"],
            "stage_status":receipt["status"],
            "stage_receipt_sha256":receipt["receipt_sha256"],
            "stage_output_path":str(path),
            "environment_ready":True,"environment_installed":True,
            "options_published":True,
            "published_verified_option_count":
                installed["published_verified_option_count"],
            "official_G":installed["official_G"],
            "official_J":installed["official_J"],
            "official_F":installed["official_F"],
            "official_O":dict(installed["official_O"]),
            "official_B":installed["official_B"],
            "official_T":installed["official_T"],
            "new_native_calls":0,"network_calls":0}


def build_environment(*, sessions_root, session_folder, user, binary, revision,
                      static_cache, source_catalog_path, bootstrap_result,
                      v208_start_receipt_path=None, package_manifest_path=None,
                      profile_stage_receipt=None, season_budget_evidence=None,
                      season_budget_source_paths=None,
                      expected_new_season_build=None,
                      fresh_source_stage_inputs=None,
                      fresh_standard_budget_evidence_by_ilevel=None,
                      fresh_standard_budget_reference_track=None,
                      fresh_g_native_receipt_paths_by_ilevel=None,
                      fresh_simc_effect_snapshot_case=None,
                      fresh_gem_layout_receipt=None,
                      fresh_gem_rating_by_id=None,
                      fresh_gjfo_evidence=None,
                      fresh_collection_inputs=None, stage_observer=None):
    """Reconcile existing inputs and seal one incremental, auditable build.

    Source acquisition is intentionally outside this local coordinator:
    v191/v211/v213 are consumed from the exact installed package artifact.
    A new season/source refresh must first install a separately verified
    versioned source package. The coordinator never silently relabels stale
    source bytes as current.
    """
    # ZERO-HISTORY is an input mode of the SAME normal Build, not a parallel
    # compiler or a SimC-only fixture. The real v161/v217/v216 source chain
    # collects in its own receipt-backed workspace and returns PENDING until
    # the actual new-season G/J/F/O and source compiler can be admitted.
    notify=stage_observer if stage_observer is not None else lambda phase: None
    if fresh_collection_inputs is not None:
        need(type(fresh_collection_inputs) is dict and
             {"expected_game_build","representative_request",
              "g_probe_character","simc_revision_hint"} <=
                 set(fresh_collection_inputs) and
             set(fresh_collection_inputs) <= {
                 "expected_game_build","representative_request",
                 "g_probe_character","simc_revision_hint",
                 "fetch","credentials","discovery_transport",
                 "tier_transport","bonus_transport","gear_transport",
                  "item_effect_transport","spell_effect_transport",
                  "spell_equipped_transport",
                  "permanent_enchant_quality_transport",
                 "simc_transport","simc_compiler_transport",
                 "gem_enchant_transport","effect_probe_requests",
                  "same_build_budget_evidence",
                  "gem_layout_receipt","gem_rating_by_id",
                  "selected_budget_items","auto_native_F_requested",
                  "auto_native_O_requested",
                  "auto_native_G_requested",
                   "verified_install_input_provider",
                   "auto_select_observed_F_no_oil",
                   "source_selected_gem_roles",
                   "source_target_socket_count",
                   "auto_four_stat_source_requested",
                   "source_ordinary_nominal_by_stat",
                 "default_auto_core_build_requested",
                 "reuse_installed_reference_G",
                 "common_preparation_source_provider",
                 "source_only_reference_enchant_scope_requested"},
             "V216_ZERO_HISTORY_SOURCE_INPUT_FIELDS")
        # A trusted internal source-owner adapter can provide independently
        # verified GJFO/Policy A input. JSON or HTTP cannot supply a callable.
        verified_install_provider=fresh_collection_inputs.get(
            "verified_install_input_provider")
        need(verified_install_provider is None or
             callable(verified_install_provider),
             "V216_VERIFIED_INSTALL_PROVIDER_INTERNAL_CALLABLE_REQUIRED")
        need(type(fresh_collection_inputs.get(
                "source_only_reference_enchant_scope_requested",False)) is bool,
             "V216_REFERENCE_ENCHANT_SOURCE_ONLY_OPT_IN_BOOL_REQUIRED")
        # The UI default mode is an efficiency hint, not permission to
        # suppress a developer's explicit G measurement with F.
        default_auto_core=fresh_collection_inputs.get(
            "default_auto_core_build_requested",False)
        need(type(default_auto_core) is bool,
             "V216_DEFAULT_AUTO_CORE_MODE_BOOL_REQUIRED")
        # G Native is optional when an existing same-build v222 budget
        # receipt was supplied. Do not spend a Native call merely because
        # the same SimC binary is also available for F/O. The original
        # preflight still checks the supplied G scope before any admission;
        # bad evidence fails closed instead of silently replacing the source.
        # With no supplied budget, retain the legacy binary=>G default.
        # Explicit G opt-in always overrides this efficiency default.
        auto_native_G=fresh_collection_inputs.get(
            "auto_native_G_requested",
            binary is not None and
            fresh_collection_inputs.get("same_build_budget_evidence") is None)
        need(type(auto_native_G) is bool and
             (not auto_native_G or binary is not None),
             "V216_AUTO_G_NATIVE_EXPLICIT_BINARY_REQUIRED")
        auto_native_F=fresh_collection_inputs.get("auto_native_F_requested",False)
        need(type(auto_native_F) is bool and
             (not auto_native_F or binary is not None) and
             (not auto_native_F or
              fresh_collection_inputs.get("effect_probe_requests") is None),
             "V216_AUTO_F_NATIVE_EXPLICIT_BINARY_REQUIRED")
        auto_native_O=fresh_collection_inputs.get("auto_native_O_requested",False)
        # O now uses existing pinned SimC stat source (v296), without the
        # talent-buffed v278 Native. This flag is a source-inspection opt-in
        # retained for API compatibility; no binary is required for O alone.
        need(type(auto_native_O) is bool and
             (not auto_native_O or
              fresh_collection_inputs.get("effect_probe_requests") is None),
             "V216_AUTO_O_SOURCE_ONLY_NO_EXPLICIT_PROBES")
        effect_probe_requests=fresh_collection_inputs.get("effect_probe_requests")
        # Same-build evidence is internal. The ORIGINAL catalog preflight
        # audits the source and v222 arithmetic only after v191/v211/v213.
        zero_history_budget_evidence=fresh_collection_inputs.get(
            "same_build_budget_evidence")
        zero_history_gem_layout=fresh_collection_inputs.get(
            "gem_layout_receipt")
        source_selected_gem_roles=fresh_collection_inputs.get(
            "source_selected_gem_roles")
        need(source_selected_gem_roles is None or
             (type(source_selected_gem_roles) is dict and
              set(source_selected_gem_roles)=={
                  "special_gem_id","ordinary_gem_ids"} and
              (source_selected_gem_roles["special_gem_id"] is None or
               (type(source_selected_gem_roles["special_gem_id"]) is int and
                source_selected_gem_roles["special_gem_id"]>0)) and
              (source_selected_gem_roles["ordinary_gem_ids"] is None or
               type(source_selected_gem_roles["ordinary_gem_ids"]) is list)
              and user is None and zero_history_gem_layout is None),
             "V216_DEFAULT_GEM_INTERNAL_ROLE_SELECTION_SCOPE_REQUIRED")
        default_sockets=(4 if source_selected_gem_roles is not None and
                         source_selected_gem_roles["special_gem_id"] is None
                         else 5)
        target_sockets=fresh_collection_inputs.get(
            "source_target_socket_count",default_sockets)
        need(type(target_sockets) is int and
             (4 if source_selected_gem_roles is not None else default_sockets)<=target_sockets<=64 and
             (source_selected_gem_roles is not None or
              "source_target_socket_count" not in fresh_collection_inputs),
             "V216_DECLARED_FULL_SOCKET_COUNT_REQUIRED")
        # None ordinary IDs => use four types from sealed nominal CHMV source.
        # The existing special ID is consumed, never rediscovered/probed.
        auto_four_stat_default=(
            source_selected_gem_roles is not None and
            source_selected_gem_roles["ordinary_gem_ids"] is None)
        nominal_four_stat_source=fresh_collection_inputs.get(
            "source_ordinary_nominal_by_stat")
        need(nominal_four_stat_source is None or
             (auto_four_stat_default and user is None and
              "gem_rating_by_id" not in fresh_collection_inputs),
             "V216_NOMINAL_J_ONLY_INTERNAL_FOUR_STAT_SOURCE")
        # A cold-start may collect the same-build raw DBC source without
        # inventing either special or ordinary ItemIDs. Source acquisition
        # and role selection/installation are independent contracts.
        auto_four_stat_source_requested=fresh_collection_inputs.get(
            "auto_four_stat_source_requested",False)
        need(type(auto_four_stat_source_requested) is bool,
             "V216_FOUR_STAT_SOURCE_OPT_IN_BOOL_REQUIRED")
        zero_history_gem_ratings=fresh_collection_inputs.get(
            "gem_rating_by_id")
        selected_budget_items=fresh_collection_inputs.get(
            "selected_budget_items")
        auto_select_default_F=fresh_collection_inputs.get(
            "auto_select_observed_F_no_oil",False)
        need(type(auto_select_default_F) is bool and
             (not auto_select_default_F or
              (user is None and selected_budget_items is None
               and auto_native_F and not auto_native_O)),
             "V216_AUTO_F_NO_OIL_EXPLICIT_SCOPE_REQUIRED")
        need(selected_budget_items is None or
             (type(selected_budget_items) is dict and
              set(selected_budget_items)=={
                  "flask_item_id","oil_item_ids_by_hand"} and
              type(selected_budget_items["flask_item_id"]) is int and
              selected_budget_items["flask_item_id"]>0 and
              type(selected_budget_items["oil_item_ids_by_hand"]) is dict and
              set(selected_budget_items["oil_item_ids_by_hand"]) <= {
                  "main_hand","off_hand"} and
              all(type(item_id) is int and item_id>0 for item_id in
                  selected_budget_items["oil_item_ids_by_hand"].values())),
             "V216_SELECTED_PHYSICAL_BUDGET_ITEM_FIELDS_INVALID")
        # Any physical/role selection depends on a real target-ilvl
        # representative. A pure source-only discovery may omit it, but
        # do not defer a selected-item request to a later NoneType crash.
        if (selected_budget_items is not None or
                source_selected_gem_roles is not None or
                auto_select_default_F):
            representative=fresh_collection_inputs["representative_request"]
            need(type(representative) is dict and
                 type(representative.get("target_ilevel")) is int and
                 1<=representative["target_ilevel"]<=1000,
                 "V216_REQUIRED_SELECTION_TARGET_REPRESENTATIVE_REQUIRED")
        need(zero_history_budget_evidence is None or
             (type(zero_history_budget_evidence) is dict and
              type(fresh_collection_inputs["representative_request"]) is dict
              and type(fresh_collection_inputs[
                  "representative_request"].get("target_ilevel")) is int
              and 1<=fresh_collection_inputs[
                  "representative_request"]["target_ilevel"]<=1000),
             "V216_ZERO_HISTORY_BUDGET_TARGET_REPRESENTATIVE_REQUIRED")
        manual_T=None
        if user is not None:
            need(type(user) is dict and type(user.get("target")) is dict
                 and set(user["target"])=={"ilevel","final_T"}
                 and type(user["target"]["ilevel"]) is int
                 and (user["target"]["final_T"] is None or
                      type(user["target"]["final_T"]) is int
                      and 1<=user["target"]["final_T"]<=100000),
                 "V216_ZERO_HISTORY_USER_TARGET_REQUIRED")
            requested=fresh_collection_inputs["representative_request"]
            need(type(requested) is dict
                 and requested.get("target_ilevel")==user["target"]["ilevel"],
                 "V216_ZERO_HISTORY_USER_REPRESENTATIVE_ILEVEL_MISMATCH")
            manual_T=user["target"]["final_T"]
        need(effect_probe_requests is None or
             (type(effect_probe_requests) is list
              and len(effect_probe_requests)<=4
              and all(type(r) is dict and
                  type(r.get("source_profile_path")) is str and
                  ((set(r)=={"source_profile_path","kind","token"}
                    and type(r["token"]) is str
                    and r["kind"] in ("flask","food","temporary_enchant"))
                   or (set(r)=={"source_profile_path","kind","item_id"}
                       and r["kind"]=="flask"
                       and type(r["item_id"]) is int and r["item_id"]>0)
                   or (set(r)=={"source_profile_path","kind","item_id","hand"}
                       and r["kind"]=="temporary_enchant"
                       and type(r["item_id"]) is int and r["item_id"]>0
                       and r["hand"] in ("main_hand","off_hand")))
                  for r in effect_probe_requests)),
             "V216_ZERO_HISTORY_NATIVE_EFFECT_REQUEST_FIELDS")
        need(source_catalog_path is None and
             fresh_source_stage_inputs is None and
             fresh_gjfo_evidence is None and
             fresh_standard_budget_evidence_by_ilevel is None and
             session_folder is None and
             bootstrap_result is None,
             "V216_ZERO_HISTORY_MUST_NOT_USE_INSTALLED_SESSION_OR_BUDGET")
        reuse_reference=fresh_collection_inputs.get("reuse_installed_reference_G",False)
        need(type(reuse_reference) is bool and
             (not reuse_reference or (user is None and auto_native_G
                 and selected_budget_items is not None and source_selected_gem_roles is not None
                 and not default_auto_core and verified_install_provider is None
                 and zero_history_budget_evidence is None and effect_probe_requests is None)),
             "V216_REUSE_REFERENCE_G_SELECTED_PREPARATION_SCOPE_REQUIRED")
        common_provider=fresh_collection_inputs.get("common_preparation_source_provider")
        need(common_provider is None or (callable(common_provider) and
             user is None and auto_native_G and source_selected_gem_roles is not None
             and verified_install_provider is None and zero_history_budget_evidence is None
             and effect_probe_requests is None and
             (reuse_reference or default_auto_core or auto_four_stat_source_requested)),
             "V216_COMMON_PREPARATION_PROVIDER_INTERNAL_ONLY")
        source_inputs={
            k:v for k,v in fresh_collection_inputs.items()
            if k not in ("effect_probe_requests",
                         "same_build_budget_evidence",
                         "gem_layout_receipt","gem_rating_by_id",
                         "selected_budget_items","auto_native_F_requested",
                         "auto_native_O_requested",
                         "auto_native_G_requested",
                         "auto_select_observed_F_no_oil",
                         "source_selected_gem_roles",
                         "source_target_socket_count",
                         "auto_four_stat_source_requested",
                         "source_ordinary_nominal_by_stat",
                         "verified_install_input_provider",
                         "reuse_installed_reference_G",
                         "common_preparation_source_provider",
                         "default_auto_core_build_requested")}
        if auto_four_stat_default or auto_four_stat_source_requested:
            source_inputs["auto_four_stat_gems"]=True
        # A normal user preparation may reuse sources even without an exact G
        # owner or an explicit flask. The trusted web adapter opts in; injected
        # transports and explicit source refresh retain their original paths.
        common_reference=(_selected_installed_common_reference(
            sessions_root=sessions_root,
            game_build=fresh_collection_inputs["expected_game_build"],
            request=fresh_collection_inputs["representative_request"],
            revision_hint=fresh_collection_inputs["simc_revision_hint"],
            allow_source_only=common_provider is not None)
            if (reuse_reference or common_provider is not None) and not any(
                (k=="fetch" or k.endswith("_transport")) and v is not None
                for k,v in source_inputs.items()) else None)
        saved_preparation=None
        if common_reference is not None and common_provider is not None:
            context=common_provider(common_reference,fresh_collection_inputs["representative_request"])
            saved_preparation=prepare_selected_from_saved_common_sources(
                sessions_root=sessions_root,reference=common_reference,context=context,
                request=fresh_collection_inputs["representative_request"],
                character=fresh_collection_inputs["g_probe_character"],notify=notify)
        if saved_preparation is not None:
            collected,saved_compilation=saved_preparation
        else:
            collected=collect_wago_new_season_source(
                sessions_root=sessions_root,**source_inputs,
                **({"installed_common_source_reuse":True}
                   if reuse_reference and common_reference is not None and
                      common_reference.get("owner") is not None else {}),
                **({"stage_observer":stage_observer} if stage_observer is not None else {}))
            saved_compilation=None
        progress=_zero_history_source_progress(collected)
        if saved_compilation is not None:
            progress["selected_preparation_reused_common_sources"]=True
        if common_reference is not None:
            progress["installed_common_source_prefix_reuse"]=collected.get(
                "installed_common_source_prefix_reuse",{})
        # A consumer-defined scope, not every raw loot/quality/WSE row,
        # controls the remaining *needed* work. This is a collection plan
        # only; no evidence is authenticated by computing it.
        required_scope=_fresh_required_information_scope(
            representative_request=fresh_collection_inputs[
                "representative_request"],
            selected_budget_items=selected_budget_items,
            selected_gem_roles=source_selected_gem_roles)
        progress["required_information_scope"]=required_scope
        if source_selected_gem_roles is not None and not auto_four_stat_default:
            zero_history_gem_layout=(
                _fresh_default_intrinsic_gem_layout_from_source(
                    collected=collected,
                    selected_roles=source_selected_gem_roles,
                    target_ilevel=fresh_collection_inputs[
                        "representative_request"]["target_ilevel"]))
            progress["default_intrinsic_gem_layout_unadmitted"]=(
                zero_history_gem_layout)
        # Explicit NONE is an actual user selection, not the O=0 preview
        # assumption. The old physical-weapon applicability task is then
        # irrelevant; incomplete F/G/J evidence stays pending as before.
        if required_scope["unselected_oil_item_proofs_not_needed"]:
            progress["requires"]=[
                requirement for requirement in progress["requires"]
                if requirement!="WEAPON_OIL_O_EXACT_APPLICATION_AND_RATING_PENDING"]
        # The default USER auto-G+F path cannot install until the ORIGINAL
        # v191/v211/v213 inputs are present. Test those already-collected
        # source filenames before paying for its G Native. Explicit G-only
        # diagnostics keep their historical one-Native behavior.
        skip_default_G_native=False
        if default_auto_core and auto_native_G and auto_select_default_F:
            compiler_plan=source_wiring.discover(collected)
            if compiler_plan.get("inputs") is None:
                skip_default_G_native=True
                progress["default_G_native_skipped_missing_compiler_inputs"]=list(
                    compiler_plan.get("missing",[]))
        # Reuse the original v236/v234 source-profile Native parser. Only a
        # configured local binary and existing v233 source profile may trigger
        # one real G probe. The content-addressed v236 output folder forbids
        # repeat executions on cache hits, failures and interrupted runs.
        reference_G=(common_reference["owner"]
                     if reuse_reference and saved_compilation is not None else None)
        native_G={"schema":zero_history_G_native.SCHEMA,
                  "status":"G_NATIVE_SOURCE_PROFILE_OR_BINARY_PENDING",
                  "observed_G_total":None,"standardized_G":None,
                  "new_native_calls":0,"environment_ready":False}
        physical_G_attempted=False
        progress["new_native_calls"]=0
        progress["native_G_status"]=native_G["status"]
        def ensure_physical_G():
            nonlocal native_G,physical_G_attempted
            if physical_G_attempted:
                return
            physical_G_attempted=True
            notify("VERIFY_G")
            try:
                native_G=zero_history_G_native.collect(
                    sessions_root=sessions_root,collected=collected,
                    binary=(binary if auto_native_G and
                            not skip_default_G_native else None))
            except (zero_history_G_native.GNativeStageBlocked,
                    OSError,ValueError,KeyError,TypeError) as exc:
                raise EnvironmentBuildBlocked(
                    "V216_ZERO_HISTORY_NATIVE_G_INVALID:"
                    +str(exc).split(":",1)[0]) from exc
            progress["native_G_status"]=native_G["status"]
            progress["new_native_calls"]+=native_G["new_native_calls"]
            getattr(notify,"evidence",lambda phase,status:None)(
                "VERIFY_G","OBSERVED" if native_G.get("standardized_G") is not None else "PENDING")
            if native_G.get("standardized_G") is not None:
                progress["G_numeric_reference_observed_unadmitted"]=(
                    native_G["standardized_G"])
                progress["requires"]=[
                    x for x in progress["requires"]
                    if x!="G_NATIVE_RATING_OBSERVATION_PENDING"]
                progress["requires"].append(
                    "G_NATIVE_NUMERIC_REFERENCE_REUSE_REQUIRES_J_F_O")
            elif native_G.get("native_log_excerpt") is not None:
                progress["requires"].append(
                    "G_NATIVE_SIMC_ERROR_INSPECT_OR_CHANGE_SOURCE_BINARY")
        if not reuse_reference:
            ensure_physical_G()
        preflight=None
        # Reuse v241's already tested v191 -> v211 -> v213 compilers, not
        # another source builder. A missing original input is a specific
        # source-work item rather than a fake legacy file or J/F default.
        notify("COMPILE_ENVIRONMENT")
        compiler_phase="SOURCE_COMPILER"
        try:
            def compile_selected_common(**inputs):
                nonlocal reference_G
                # Ordinary selected-variant preparation can consume its
                # original installed compiler generation without replay.
                # Fresh/refresh/explicit compiler callers keep v241 behavior.
                if inputs.get("partial_shared_dbc_receipt") is None:
                    request=fresh_collection_inputs["representative_request"]
                    track=("fury_dual_2h" if (request["class"],request["spec"])==
                           ("warrior","fury") else "general")
                    original_path=pathlib.Path(inputs["stage_root"])/(
                        fresh_stage.generation_paths(False)["v213"][1])
                    owner=(common_reference["owner"]
                           if common_reference is not None
                           and common_reference.get("owner") is not None
                           and common_reference["catalog_path"]==str(original_path.resolve())
                           and common_reference["revision"]==inputs["expected_simc_revision"]
                           else _reuse_installed_reference_G(
                            sessions_root=sessions_root,
                            compilation={"status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                                         "source_catalog_path":str(original_path),
                                         "simc_revision":inputs["expected_simc_revision"]},
                            game_build=collected["expected_game_build"],
                            target_ilevel=request["target_ilevel"],reference_track=track))
                    if owner is not None:
                        compiled=source_wiring.reuse_installed_compiler_outputs(
                            **inputs,verified_catalog_artifact_sha256=
                                owner["source_catalog_artifact_sha256"])
                        if compiled is not None:
                            reference_G=owner
                            return compiled
                return fresh_stage.compile_fresh_candidate(**inputs)
            source_compilation=(saved_compilation if saved_compilation is not None else
                source_wiring.compile_collected(
                    collected,compiler=(compile_selected_common if reuse_reference
                                        else fresh_stage.compile_fresh_candidate)))
            if source_compilation.get("installed_common_compiler_outputs_reused") is True:
                progress["installed_common_compiler_outputs_reused"]=True
            if reuse_reference and source_compilation.get("status")==(
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                request=fresh_collection_inputs["representative_request"]
                track=("fury_dual_2h" if (request["class"],request["spec"])==
                       ("warrior","fury") else "general")
                if reference_G is None:
                    reference_G=_reuse_installed_reference_G(
                        sessions_root=sessions_root,compilation=source_compilation,
                        game_build=collected["expected_game_build"],
                        target_ilevel=request["target_ilevel"],reference_track=track)
                if reference_G is None:
                    ensure_physical_G()
                else:
                    progress["reused_installed_reference_G"]=reference_G["component"]
                    progress["requires"]=[x for x in progress["requires"]
                                         if x!="G_NATIVE_RATING_OBSERVATION_PENDING"]
                    getattr(notify,"evidence",lambda phase,status:None)("VERIFY_G","REUSED")
            if (default_auto_core and source_compilation.get("status")==
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                try:
                    from v991_selected_catalyst_source import collect_for_build
                    tier_path=source_compilation["v191_original_gear_tier_source_paths"]["tier"]
                    tier_doc=json.loads(pathlib.Path(tier_path).read_text("utf8"))
                    seed_dir=(collected.get("fresh_pinned_first_party_simc_source") or {}).get("source_dir")
                    catalyst_source=collect_for_build(
                        root=source_compilation["stage_root"],tier=tier_doc,
                        build=collected["expected_game_build"],
                        revision=source_compilation["simc_revision"],
                        seed_directory=seed_dir,transport=source_inputs.get("simc_transport"))
                except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError) as exc:
                    catalyst_source={"status":"OPTIONAL_CATALYST_SOURCE_PENDING",
                        "reason":type(exc).__name__,"network_calls":0,"native_calls":0}
                progress["optional_catalyst_source"]=catalyst_source
                source_compilation["optional_catalyst_source"]=catalyst_source
            compiler_phase="DEFAULT_CONSUMABLES"
            default_observation=None
            if ((default_auto_core or source_selected_gem_roles is not None
                    or selected_budget_items is not None)
                    and binary is not None and source_compilation.get("status")==
                        "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                optional_defaults=_fresh_v788_profile_default_observation(
                    collected=collected,compilation=source_compilation,
                    binary=binary,target_ilevel=fresh_collection_inputs[
                        "representative_request"]["target_ilevel"],
                    allow_new=default_auto_core)
                if optional_defaults is not None:
                    progress["optional_profile_defaults"]=optional_defaults
                    default_observation=optional_defaults.get("observation")
            notify("REGISTER_CONSUMABLES")
            source_owned_v680=_fresh_v680_source_owned_food_potion(
                collected=collected,compilation=source_compilation,
                **({"default_observation":default_observation}
                   if default_observation is not None else {}))
            if source_owned_v680 is not None:
                source_compilation["source_owned_optional_consumables"]=(
                    source_owned_v680)
            elif (collected.get("fresh_optional_food_potion_wago_effects") or {}).get(
                    "status")=="FOOD_POTION_WAGO_USE_SPELLS_SOURCE_READY":
                progress["optional_food_potion_source_status"]="SOURCE_PROJECTION_PENDING"
            # Consume the already verified same-invocation v848 source.
            # Optional errors must not block G/J/F/O or base installation.
            # Only a normal collection/compile invocation establishes a
            # checked-or-pending state. Existing installer callers without
            # this source stage preserve their original manifest contract.
            if (source_compilation.get("status")=="FRESH_V191_V211_V213_COMPILED_UNADMITTED"
                    and "fresh_embellishment_recipe_source" in collected):
                source_compilation["embellishment_source_checked"]=True
            try:
                emb=collected.get("fresh_embellishment_recipe_source") or {}
                if (source_compilation.get("status")=="FRESH_V191_V211_V213_COMPILED_UNADMITTED"
                    and emb.get("status")=="RECIPE_OUTPUT_SOURCE_PROJECTED"):
                    root=pathlib.Path(source_compilation["stage_root"]).resolve()
                    paths,stamp=embellishment_source.upstream(
                        root,emb["source_stage"],("candidate",))
                    emb_doc,emb_sha=environment_manifest.read_json(paths["candidate"])
                    catalog_doc,_=environment_manifest.read_json(
                        source_compilation["source_catalog_path"])
                    source_compilation["source_owned_embellishments"]=(
                        embellishment_source.project_installed_options(
                            emb_doc,catalog_doc,source_receipt_sha256=stamp,
                            source_candidate_sha256=emb_sha))
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                progress["optional_embellishment_status"]="EXACT_INSTALL_PROJECTION_PENDING"
            # v680: the ONE ordinary build carries the exact pinned
            # Wago/SimC consumable source identity into the installed v212
            # owner. Source candidates alone are not valid SimC input
            # strings: no guessed name-to-token conversion and no
            # independent item-effect Gate. Later exact joined rows must be
            # produced by this same v216 source owner, not by v113 UI.
            _attach_compiled_optional_consumable_source(collected,source_compilation)
            compiler_phase="SOCKET_SOURCE"
            _fresh_attach_existing_v280_socket_preview(
                collected=collected,compilation=source_compilation,
                progress=progress,selected_roles=source_selected_gem_roles,
                socket_total=target_sockets)
            if source_compilation["status"]==(
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                # Optional one-source-v217 collector. Missing DK source must
                # not invalidate a correctly verified normal G/J/F/O Build.
                # Exact byte identity is pinned to this current SimC revision.
                try:
                    rune_options=dk_rune_source.collect(
                        stage_root=source_compilation["stage_root"],
                        game_build=collected["expected_game_build"],
                        pinned_source=collected.get(
                            "fresh_pinned_v211_source"))
                except (dk_rune_source.RuneforgeSourceBlocked,
                        stage_engine.StageExecutionBlocked,
                        OSError,ValueError,KeyError,TypeError) as exc:
                    rune_options={
                        "status":"DK_RUNEFORGE_PINNED_SOURCE_PENDING",
                        "reason":type(exc).__name__+":"+str(exc).split(":",1)[0],
                        "items":[],"native_calls":0,"network_calls":0}
                source_compilation["dk_runeforge_source_options"]=rune_options
                progress["dk_runeforge_source_options"]=rune_options
            if source_compilation["status"]==(
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                notify("VERIFY_J")
                compiler_phase="GEM_SOURCE"
                if auto_four_stat_default:
                    # Reuse the original v221/v266 receipts; the normal
                    # preflight reads their same-build source again by cache.
                    src=_fresh_gem_item_source_stage(
                        stage_root=source_compilation["stage_root"],
                        wago_folder=pathlib.Path(
                            collected["snapshot_receipt_path"]).parent,
                        source_catalog_path=source_compilation[
                            "source_catalog_path"],
                        expected_game_build=collected["expected_game_build"])
                    special_id=source_selected_gem_roles["special_gem_id"]
                    reference_ids=(
                        {r["item_id"] for r in nominal_four_stat_source["by_stat"].values()}
                        if nominal_four_stat_source is not None else set())
                    scope_ids=sorted(reference_ids|({special_id}
                                     if special_id is not None else set()))
                    observed=gem_enchant_stage.view(
                        stage_root=source_compilation["stage_root"],
                        v221_candidate_path=src["candidate_path"],
                        build=collected["expected_game_build"],
                        selected_source_gem_item_ids=scope_ids or None,
                        excluded_ordinary_item_id=
                            source_selected_gem_roles["special_gem_id"],
                        target_ilevel=fresh_collection_inputs[
                            "representative_request"]["target_ilevel"])
                    missing_ids=set(observed.get(
                        "selected_gem_v221_missing_item_ids") or [])
                    if reference_ids & missing_ids:
                        # Known invalid packaged IDs: use the existing
                        # current-build ordinary selection instead.
                        progress["nominal_gem_reference_scope_conflict_ids"]=sorted(
                            reference_ids & missing_ids)
                        nominal_four_stat_source=None
                    special_invalid=(special_id is not None and
                        (special_id in reference_ids or
                         observed.get(
                             "selected_special_gem_two_CHMV_accounting_pending_source_only")
                             is True or
                         observed.get(
                             "selected_special_gem_positive_CHMV_accounting_pending_source_only")
                             is True))
                    if special_invalid:
                        progress["requires"].append(
                            "SELECTED_SPECIAL_GEM_ACCOUNTING_OR_TARGET_ILEVEL_PENDING")
                    if special_id is not None:
                        progress["selected_special_gem_source_role_unadmitted"]={
                            "item_id":special_id,
                            "primary_attribute_observed":observed.get(
                                "selected_special_gem_primary_role_observed_source_only") is True,
                            "positive_CHMV_accounting_pending":observed.get(
                                "selected_special_gem_positive_CHMV_accounting_pending_source_only") is True,
                            "source_only":True}
                    j_owner_diagnostic=(
                        _existing_v268_four_stat_source_diagnostic(
                            observed=observed,csv_source=src))
                    # Existing source result only: never an extra quality,
                    # effect, socket or J admission gate.
                    progress["four_stat_source_owner_diagnostic_unadmitted"]=(
                        j_owner_diagnostic)
                    source_compilation[
                        "four_stat_source_owner_diagnostic_unadmitted"]=(
                            j_owner_diagnostic)
                    # Ordinary J uses the same numeric basis regardless of
                    # the separately selected special. No special effect or
                    # socket approval follows from this numeric projection.
                    raw_j_complete=_raw_four_stat_j_can_finish(observed)
                    special_source_present=(special_id is None or special_id in
                        (observed.get("selected_gem_v221_item_ids_unadmitted") or []))
                    unresolved_j_source=(
                        nominal_four_stat_source is None and not raw_j_complete
                        and not special_invalid and special_source_present)
                    gem_candidates=None
                    if unresolved_j_source or observed.get(
                            "primary_attribute_special_gem_ids_source_only"):
                        # Raw EffectPointsMin may be unobserved (70783: 0/75).
                        # Reuse the exact v221 IDs and already collected v230
                        # item_data once, without attempting gem Native/DPS.
                        gem_candidates=(
                            _fresh_same_build_ordinary_gem_metadata_candidates(
                                compiled=source_compilation,gem_source=src,
                                collected=collected))
                        source_compilation[
                            "ordinary_gem_v221_v230_source_candidates_unadmitted"
                        ]=gem_candidates
                        progress["ordinary_gem_source_candidate_count_unadmitted"]=(
                            gem_candidates["candidate_count"])
                        progress["ordinary_gem_source_candidate_status_unadmitted"]=(
                            gem_candidates["status"])
                    pinned_dbc_j_preview=None
                    # Both J branches consume the same immutable source
                    # projection within this Build, not another DBC scan.
                    read_gem_dbc=_one_build_gem_dbc_reader()
                    if observed.get("primary_attribute_special_gem_ids_source_only"):
                        # Same exact enchant ID batch as J. Optional source
                        # projection is not a prerequisite of base G/J/F/O.
                        rank_source=_fresh_primary_gem_rank_source(
                            candidates=gem_candidates,observed=observed,
                            collected=collected,compilation=source_compilation,
                            read_dbc=read_gem_dbc)
                        source_compilation["primary_gem_rank_source_unadmitted"]=rank_source
                        progress["primary_gem_rank_source_status"]=rank_source["status"]
                        if rank_source["status"]=="PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED":
                            progress["primary_gem_common_source_status"]=seal_primary_gem_preparation_source(
                                source_compilation["stage_root"],rank_source)
                        # Bind selected direct-static accounting to the exact
                        # already-authenticated source cohort, not a historic
                        # item list or a guessed zero for a spell effect.
                        if special_id is not None:
                            selected_static=(rank_source.get(
                                "direct_static_CHMV_source_by_item_id") or {}).get(
                                    str(special_id))
                            if selected_static is not None:
                                selected_static={
                                    **selected_static,
                                    "game_build":rank_source["game_build"],
                                    "simc_revision":rank_source["simc_revision"],
                                    "enchant_source_sha256":rank_source["enchant_source_sha256"],
                                    "v221_stage_receipt_sha256":rank_source["v221_stage_receipt_sha256"],
                                    "ordinary_J_includes_selected_special":False,
                                    "user_selectable":False}
                                source_compilation[
                                    "selected_special_gem_direct_CHMV_source_only"]=selected_static
                                progress["selected_special_gem_direct_CHMV_source_only"]=selected_static
                    if unresolved_j_source:
                        # The ORIGINAL v275/v211/v296 generated DBC is
                        # already sealed and includes unbuffed static effects.
                        # Try exact source points before any new v269 Native.
                        pinned_dbc_j_preview=(
                            _fresh_pinned_dbc_ordinary_gem_j_source(
                                candidates=source_compilation.get(
                                    "ordinary_gem_v221_v230_source_candidates_unadmitted"),
                                collected=collected,
                                stage_root=source_compilation["stage_root"],
                                simc_revision=source_compilation["simc_revision"],
                                _read_dbc=read_gem_dbc,
                                **({"excluded_special_gem_id":special_id}
                                   if special_id is not None else {}),
                                target_ilevel=fresh_collection_inputs[
                                    "representative_request"]["target_ilevel"]))
                        progress["four_stat_pinned_dbc_j_status_unadmitted"]=(
                            pinned_dbc_j_preview["status"])
                        source_compilation[
                            "four_stat_pinned_dbc_j_source_unadmitted"
                        ]=pinned_dbc_j_preview
                    native_j_preview=None
                    if (unresolved_j_source and
                            (pinned_dbc_j_preview is None or
                             pinned_dbc_j_preview["status"]!=
                              "PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED")):
                        # v548 remains a bounded fallback, never all-gem
                        # Native fanout when stat families are ambiguous.
                        if reference_G is not None:
                            ensure_physical_G()
                        native_j_preview=_fresh_four_stat_simc_observed_j_preview(
                            candidates=source_compilation.get(
                                "ordinary_gem_v221_v230_source_candidates_unadmitted"),
                            collected=collected,
                            stage_root=source_compilation["stage_root"],
                            binary=binary,
                            simc_revision=source_compilation["simc_revision"],
                            native_G_status=native_G["status"],
                            _read_dbc=read_gem_dbc,
                            **({"excluded_special_gem_id":special_id}
                               if special_id is not None else {}),
                            target_ilevel=fresh_collection_inputs[
                                "representative_request"]["target_ilevel"])
                        progress["new_native_calls"]+=native_j_preview[
                            "new_native_calls"]
                        progress["four_stat_native_j_status_unadmitted"]=(
                            native_j_preview["status"])
                        source_compilation[
                            "four_stat_simc_native_j_source_unadmitted"
                        ]=native_j_preview
                    # Declarative SimC gem_id layout, not game socket unlock.
                    # Uses the same v232 sealed gear IDs. No v280 item/spell
                    # lookup and no separate bonus socket eligibility Gate.
                    selected_slots=(collected.get(
                        "fresh_one_spec_simc_representative") or {}).get(
                            "intrinsic_socket_counts_by_selected_slot_source_only")
                    source_bonus_by_slot=None
                    if type(selected_slots) is not dict or not selected_slots:
                        progress["requires"].append(
                            "SIMC_REPRESENTATIVE_GEAR_SLOT_NAMES_PENDING")
                        declared_counts=None
                    else:
                        declared_counts=physical_gems.declared_full_socket_counts(
                            available_slots=sorted(selected_slots),
                            socket_total=target_sockets,need=need,
                            intrinsic_socket_counts=(selected_slots
                                if special_id is not None else None))
                        if special_id is not None or target_sockets>4:
                            projection=_fresh_socket_bonus_source_projection(
                                collected=collected,compilation=source_compilation)
                            if projection is not None:
                                source_compilation[
                                    "selected_representative_socket_bonus_source_only"]=projection
                            if type(projection) is dict and projection.get("status")==(
                                    "SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY"):
                                proposed=physical_gems.source_supported_socket_candidate(
                                    intrinsic_counts=selected_slots,
                                    selected_rows=projection["selected_rows"],
                                    socket_total=target_sockets,need=need)
                                progress["source_supported_socket_candidate"]=proposed
                                if proposed["socket_counts"] is not None:
                                    declared_counts=proposed["socket_counts"]
                                    source_bonus_by_slot=proposed[physical_gems.SOCKET_BONUS_FIELD]
                                else:
                                    declared_counts=None
                                    progress["requires"].append(
                                        "EXACT_SELECTED_SOCKET_SOURCE_CAPACITY_PENDING")
                        if declared_counts is not None:
                            progress["simc_declared_full_socket_counts_source_only"]=(
                                dict(declared_counts))
                            source_compilation[
                                "simc_declared_full_socket_counts_source_only"]=(
                                    dict(declared_counts))
                    ordinary=None
                    if declared_counts is not None and not special_invalid and (
                            special_id is None or special_id in
                                (observed.get(
                                    "selected_gem_v221_item_ids_unadmitted") or [])):
                        if nominal_four_stat_source is not None:
                            # Reuse independently sourced per-gem nominal
                            # totals. Raw EffectPointsMin interpretation is
                            # not the budget owner for this selected season.
                            nominal=physical_gems.nominal_four_stat_from_season_source(
                                source=nominal_four_stat_source,
                                game_build=collected["expected_game_build"],
                                socket_total=target_sockets,
                                special_gem_id=source_selected_gem_roles[
                                    "special_gem_id"],need=need)
                            ordinary=nominal["ordinary_gem_ids"]
                            zero_history_gem_ratings=nominal["rating_by_id"]
                            progress["four_stat_ordinary_nominal_source_unadmitted"]=(
                                nominal)
                            j_owner_diagnostic["original_v266_raw_gate_bypassed"]=True
                            j_owner_diagnostic["J_numeric_next_owner"]=(
                                "SEASON_NOMINAL_PER_ITEM_TOTAL_SUPPLIED_UNADMITTED")
                        elif (type(pinned_dbc_j_preview) is dict and
                              pinned_dbc_j_preview.get("status")==
                              "PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED"):
                            # Source-only J from authenticated v275/v296 raw
                            # stat points. Quality, same-effect applicability,
                            # user READY and official v222/v212 remain distinct.
                            ordinary=physical_gems.ordinary_four_stat_default(
                                observed_by_stat=pinned_dbc_j_preview["by_stat"],
                                socket_total=target_sockets,
                                special_gem_id=special_id,need=need)
                            zero_history_gem_ratings=dict(
                                pinned_dbc_j_preview["rating_by_id"])
                        elif (type(native_j_preview) is dict and
                              native_j_preview.get("status")==
                              "FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED"):
                            # One sealed v269 delta per source-derived item.
                            # v271 computes nominal J arithmetic; v216 still
                            # requires original quality/socket ownership for
                            # any official J or v212 installation.
                            ordinary=physical_gems.ordinary_four_stat_default(
                                observed_by_stat=native_j_preview["by_stat"],
                                socket_total=target_sockets,
                                special_gem_id=special_id,need=need)
                            zero_history_gem_ratings=dict(
                                native_j_preview["rating_by_id"])
                        elif raw_j_complete:
                            ordinary=physical_gems.ordinary_four_stat_default(
                                observed_by_stat=observed[
                                    "four_stat_ordinary_best_observed_unadmitted"],
                                socket_total=target_sockets,
                                special_gem_id=source_selected_gem_roles[
                                    "special_gem_id"],need=need)
                    if declared_counts is not None and ordinary is None:
                        progress["requires"].append(
                            "FOUR_ORDINARY_TYPES_SAME_BUILD_SOURCE_PENDING")
                        progress["four_stat_ordinary_source_status_unadmitted"]=(
                            observed.get("status"))
                    if ordinary is not None:
                        zero_history_gem_layout=(
                            _fresh_default_intrinsic_gem_layout_from_source(
                                collected=collected,
                                selected_roles={
                                    "special_gem_id":source_selected_gem_roles[
                                        "special_gem_id"],
                                    "ordinary_gem_ids":ordinary},
                                target_ilevel=fresh_collection_inputs[
                                    "representative_request"]["target_ilevel"],
                                simc_declared_socket_counts=declared_counts,
                                source_socket_bonus_by_slot=source_bonus_by_slot))
                        progress["default_intrinsic_gem_layout_unadmitted"]=(
                            zero_history_gem_layout)
                        progress["four_stat_ordinary_source_selection_unadmitted"]=(
                            nominal_four_stat_source["by_stat"]
                            if nominal_four_stat_source is not None else
                            pinned_dbc_j_preview["by_stat"]
                            if type(pinned_dbc_j_preview) is dict and
                            pinned_dbc_j_preview.get("status")==
                                "PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED"
                            else native_j_preview["by_stat"]
                            if type(native_j_preview) is dict and
                            native_j_preview.get("status")==
                                "FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED"
                            else observed[
                                "four_stat_ordinary_best_observed_unadmitted"])
                # Only an explicit source-only developer probe may re-read
                # v230 item_data; never do it for an UNSELECTED enchant in
                # the normal G/J/F/O baseline build.
                if fresh_collection_inputs.get(
                        "source_only_reference_enchant_scope_requested",False):
                    enchant_mask_preview=(
                        _fresh_first_sealed_representative_enchant_mask_preview(
                            collected=collected,compilation=source_compilation))
                    source_compilation[
                        "sealed_reference_enchant_mask_source_only"]=(
                            enchant_mask_preview)
                    progress["sealed_reference_enchant_mask_status"]=(
                        enchant_mask_preview["status"])
                # A common budget G is not a v277 baseline for a new
                # physical socket or linked special-gem comparison.
                if reference_G is not None and type(zero_history_gem_layout) is dict and (
                        zero_history_gem_layout.get(physical_gems.SOCKET_BONUS_FIELD)
                        or (zero_history_gem_layout.get("special_gem_id") is not None
                            and (source_compilation.get(
                                "selected_special_gem_direct_CHMV_source_only") or {}).get(
                                    "linked_equip_spell_ids_source_only"))):
                    ensure_physical_G()
                compiler_phase="SOURCE_PREFLIGHT"
                preflight=preflight_new_season_source(
                    source_catalog_path=source_compilation["source_catalog_path"],
                    expected_game_build=collected["expected_game_build"],
                    expected_simc_revision=source_compilation["simc_revision"],
                    source_snapshot_folder=pathlib.Path(
                        collected["snapshot_receipt_path"]).parent,
                    source_stage_root=source_compilation["stage_root"],
                    policy_A_v217_stages={
                        "stage_root":source_compilation["stage_root"],
                        "v191_stage":source_compilation.get("v191_stage"),
                        "v211_stage":source_compilation.get("v211_stage"),
                        "v213_stage":source_compilation.get("v213_stage")},
                    policy_A_v583_physical_source=collected.get(
                        "fresh_permanent_enchant_item_source"),
                    budget_evidence=zero_history_budget_evidence,
                    gem_layout_receipt=zero_history_gem_layout,
                    gem_rating_by_id=zero_history_gem_ratings,
                    nominal_gem_source=(
                        nominal_four_stat_source if
                        auto_four_stat_default and
                        zero_history_gem_layout is not None else None),
                    pinned_dbc_gem_source=(
                        pinned_dbc_j_preview if
                        auto_four_stat_default and
                        zero_history_gem_layout is not None and
                        type(pinned_dbc_j_preview) is dict and
                        pinned_dbc_j_preview.get("status")==
                            "PINNED_SIMC_DBC_FOUR_STAT_J_STATIC_UNADMITTED"
                        else None),
                    zero_history_native_G=native_G,
                    native_gear_gem_source=(
                        native_j_preview if
                        auto_four_stat_default and
                        zero_history_gem_layout is not None and
                        type(native_j_preview) is dict and
                        native_j_preview.get("status")==
                            "FOUR_STAT_SIMC_NATIVE_RATINGS_OBSERVED_UNADMITTED"
                        else None),
                    pinned_gem_simc_source_folder=collected.get(
                        "fresh_lazy_full_pinned_simc_item_source",{}).get(
                            "source_dir"),
                    target_ilevel=(
                        fresh_collection_inputs[
                            "representative_request"]["target_ilevel"]
                        if (zero_history_budget_evidence is not None or
                            reference_G is not None or native_G.get("status")==
                            "G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING")
                        else None),
                    manual_final_T=(
                        manual_T if zero_history_budget_evidence is not None
                        else None))
                compiler_phase="PREFLIGHT_RESULT"
                if "physical_gem_layout_unadmitted" in preflight:
                    source_compilation["physical_gem_layout_unadmitted"]=(
                        preflight["physical_gem_layout_unadmitted"])
                    # Existing sealed v232 + original v271; no new J gate.
                    j_socket=_fresh_selected_J_intrinsic_socket_source(
                        collected=collected,preflight=preflight,
                        compilation=source_compilation)
                    if (zero_history_gem_layout.get(physical_gems.SOCKET_BONUS_FIELD)
                            or (zero_history_gem_layout.get("special_gem_id") is not None
                                and (source_compilation.get(
                                    "selected_special_gem_direct_CHMV_source_only") or {}).get(
                                        "linked_equip_spell_ids_source_only"))):
                        socket_native=_fresh_native_socket_bonus_application(
                            collected=collected,compilation=source_compilation,
                            preflight=preflight,native_G=native_G,binary=binary,
                            j_socket=j_socket)
                        progress["new_native_calls"]+=socket_native["new_native_calls"]
                        progress["selected_socket_bonus_native"]=socket_native
                        source_compilation["selected_socket_bonus_native"]=socket_native
                    source_compilation[
                        "selected_J_intrinsic_socket_origin_unadmitted"]=j_socket
                    progress[
                        "selected_J_intrinsic_socket_origin_unadmitted"]=j_socket
                if "selected_v221_gem_item_relation_unadmitted" in preflight:
                    source_compilation["selected_v221_gem_item_relation_unadmitted"]=(
                        preflight["selected_v221_gem_item_relation_unadmitted"])
                if "physical_gem_raw_rating_by_id_unadmitted" in preflight:
                    source_compilation["physical_gem_raw_rating_by_id_unadmitted"]=(
                        preflight["physical_gem_raw_rating_by_id_unadmitted"])
                if "physical_gem_J_arithmetic_unadmitted" in preflight:
                    gem_J=preflight["physical_gem_J_arithmetic_unadmitted"]
                    source_compilation["physical_gem_J_arithmetic_unadmitted"]=gem_J
                    progress["physical_gem_J_arithmetic_unadmitted"]=gem_J
                if "v277_native_G_preprofile_unadmitted" in preflight:
                    observed=preflight["v277_native_G_preprofile_unadmitted"]
                    source_compilation["v277_native_G_preprofile_unadmitted"]=observed
                    progress["v277_native_G_preprofile_unadmitted"]=observed
                if "v222_G_component_reference_unadmitted" in preflight:
                    # The same source-scoped G must reach BOTH the automatic
                    # numeric input and the Build's inspectable source summary.
                    # It remains a source-only candidate, not certified G.
                    source_compilation[
                        "v222_G_component_reference_unadmitted"]=dict(
                            preflight["v222_G_component_reference_unadmitted"])
                    # The existing v222 same-season reference is an
                    # alternative to Native G, not another required Native
                    # measurement. Report the actual remaining source
                    # authentication work without fabricating G approval.
                    referenced_G=_zero_history_G_numeric_input_from_preflight(
                        preflight=preflight,target_ilevel=fresh_collection_inputs[
                            "representative_request"]["target_ilevel"])
                    if (type(referenced_G) is dict and
                            referenced_G.get("status")==
                            "V222_SAME_SEASON_REFERENCE_G_NUMERIC_UNADMITTED"):
                        progress["requires"]=[
                            requirement for requirement in progress["requires"]
                            if requirement!="G_NATIVE_RATING_OBSERVATION_PENDING"]
                        progress["requires"].append(
                            "G_SAME_SEASON_REFERENCE_SOURCE_AUTHENTICATION_PENDING")
                if "proposed_budget_arithmetic_unadmitted" in preflight:
                    # The original v222 calculator owns B/T and manual T;
                    # source trust / user session admission remains pending.
                    arithmetic=preflight[
                        "proposed_budget_arithmetic_unadmitted"]
                    source_compilation[
                        "preprofile_budget_arithmetic_unadmitted"]=arithmetic
                    progress[
                        "preprofile_budget_arithmetic_unadmitted"]=arithmetic
                    progress["requires"].append(
                        "V222_GJFO_SOURCE_ADMISSION_AND_V098_PROFILE_PENDING")
                E_repair=(preflight.get(
                    "optional_policy_A_evidence_unadmitted") or {}).get(
                    "static_E_repair_plan_unadmitted")
                if E_repair is not None:
                    source_compilation[
                        "optional_enchant_E_repair_plan_unadmitted"]=E_repair
                source_compilation["preflight_sha256"]=preflight[
                    "preflight_sha256"]
                source_compilation["preflight_status"]=preflight["status"]
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise SourceCompilerBlocked(compiler_phase,exc) from exc
        notify("VERIFY_F_O")
        # Build the exact original v281 measurement *worklist* from the
        # sealed same-build physical item relation. This does not select
        # F/O on the user's behalf, run Native or approve the candidate.
        if source_compilation["status"]==(
                "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
            try:
                measurement_plan=consumable_simc_relation.plan_physical_native_measurements(
                    stage_root=source_compilation["stage_root"],
                    relation=collected.get(
                        "fresh_consumable_simc_effect_relation"),
                    build=collected["expected_game_build"],
                    simc_revision=source_compilation["simc_revision"])
            except (consumable_simc_relation.SimCRelationBlocked,
                    OSError,ValueError,KeyError,TypeError) as exc:
                raise EnvironmentBuildBlocked(
                    "V216_AUTO_PHYSICAL_MEASUREMENT_SOURCE_INVALID:"
                    +str(exc).split(":",1)[0]) from exc
            progress["automatic_F_O_measurement_candidates_unadmitted"]=measurement_plan
            source_compilation["automatic_F_O_measurement_candidates_unadmitted"]=measurement_plan
            # Exact static O comes from the v275 pinned DBC, not buffed JSON2.
            oil_work=measurement_plan.get("oil",[])
            if oil_work:
                upstream=collected.get("fresh_pinned_v211_source")
                if oil_raw_source.has_pinned_dbc(upstream):
                    try:
                        original_oil=oil_raw_source.from_v275(
                            pinned_source=upstream,
                            stage_root=source_compilation["stage_root"],
                            game_build=collected["expected_game_build"],
                            simc_revision=source_compilation["simc_revision"],
                            enchant_ids={r["simc_enchant_id"]
                                         for r in oil_work},
                            oil_application=True,
                            include_source_rows=(source_compilation["simc_revision"]
                                in oil_raw_source.AUDITED_PLAYER_SCALING_REVISIONS))
                    except (oil_raw_source.OilSourceBlocked,
                            OSError,ValueError,KeyError,TypeError) as exc:
                        raise EnvironmentBuildBlocked(
                            "V216_ORIGINAL_OIL_SOURCE_DRIFT:"
                            +str(exc).split(":",1)[0]) from exc
                    source_compilation[
                        "unbuffed_oil_original_simc_source_unadmitted"]=original_oil
                    progress[
                        "unbuffed_oil_original_simc_source_unadmitted"]=original_oil
                else:
                    progress["requires"].append(
                        "SAME_BUILD_PINNED_SIMC_OIL_STATIC_SOURCE_PENDING")
            if auto_select_default_F and selected_budget_items is None:
                # Select a deterministic top-quality physical F from the
                # COMPLETE sealed v281 source before opening any v278 case.
                # Other distinct flask effects remain independent options.
                default_F=_auto_default_F_from_sealed_v281_worklist(
                    measurement_plan)
                progress["automatic_default_F_source_selection_unadmitted"]=default_F
                source_compilation[
                    "automatic_default_F_source_selection_unadmitted"]=default_F
                selected_budget_items=default_F[
                    "selected_physical_items_unadmitted"]
                if selected_budget_items is None:
                    progress["requires"].extend(default_F["requires"])
                else:
                    # The source owner has selected F and explicit NO OIL.
                    # Refresh the same request-scoped requirement inventory:
                    # unknown/other oils are not required for this base.
                    required_scope=_fresh_required_information_scope(
                        representative_request=fresh_collection_inputs[
                            "representative_request"],
                        selected_budget_items=selected_budget_items,
                        selected_gem_roles=source_selected_gem_roles)
                    progress["required_information_scope"]=required_scope
                    if required_scope["unselected_oil_item_proofs_not_needed"]:
                        progress["requires"]=[
                            reason for reason in progress["requires"]
                            if reason!=
                            "WEAPON_OIL_O_EXACT_APPLICATION_AND_RATING_PENDING"]
        # Source-selected consumables are tested through the original
        # v269 JSON2 before/after comparer, with an immutable shared baseline.
        # No blanket item-quality or weapon-eligibility certification: the
        # product must first have a complete same-build source compilation
        # and an internal local profile with precombat snapshot_stats.
        effect_observations=[]
        auto_F_calls=0
        if auto_native_F:
            # The buffed v278 oil measurement is no longer an O budget
            # source, so no F Native calls need to be reserved for it.
            oil_reserved=0
            if (auto_select_default_F and selected_budget_items is None):
                auto_rows=[]
                auto_state={
                    "status":"AUTO_F_SOURCE_SELECTION_PENDING",
                    "requires":["AUTO_F_DEFAULT_EXACT_ITEM_SOURCE_PENDING"],
                    "per_item":[],"new_native_calls":0,
                    "F_approved":False,"environment_ready":False}
            else:
                auto_rows,auto_state=_auto_F_native_from_sealed_v281(
                    collected=collected,compilation=source_compilation,
                    binary=binary,max_new_native_calls=8-oil_reserved,
                    # Measure only the selected physical flask when
                    # known; all other qualities remain source candidates.
                    selected_item_id=required_scope[
                        "selected_physical_sources"]["flask_item_id"],
                    **({"reuse_installed_F_at_ilevel":fresh_collection_inputs[
                        "representative_request"]["target_ilevel"]}
                       if user is None and selected_budget_items is not None else {}))
            effect_observations.extend(auto_rows)
            auto_F_calls=auto_state["new_native_calls"]
            progress["automatic_F_native_measurements_unadmitted"]=auto_state
            source_compilation[
                "automatic_F_native_measurements_unadmitted"]=auto_state
            progress["requires"].extend(auto_state["requires"])
        scaled_native_gear=[]
        if auto_native_O:
            # A selected v281 physical oil may resolve its v296 scaled stat
            # using the same SimC Native's *precombat* total gear stats.
            # The old talent-buffed v269/v278 delta is NEVER budget O.
            original=source_compilation.get(
                "unbuffed_oil_original_simc_source_unadmitted")
            selected_oils=(selected_budget_items or {}).get(
                "oil_item_ids_by_hand",{})
            pending_hands=[]
            measured=[]
            scope_pending={}
            if selected_oils and type(original) is dict:
                _,weapon_rows=_oil_weapon_source_rows(
                    weapon_source=source_compilation.get(
                        "representative_oil_source_options_unadmitted"),
                    game_build=collected["expected_game_build"],
                    simc_revision=source_compilation["simc_revision"])
                target_oil_ilevel=fresh_collection_inputs[
                    "representative_request"]["target_ilevel"]
                planned=source_compilation[
                    "automatic_F_O_measurement_candidates_unadmitted"]["oil"]
                by_id={r["enchant_id"]:r for r in original["items"]}
                probe=collected.get("fresh_one_spec_physical_G_probe")
                profile=(probe.get("profile_path")
                         if type(probe) is dict else None)
                for hand,item_id in sorted(selected_oils.items()):
                    order=[r for r in planned
                           if r.get("physical_item_id")==item_id
                           and r.get("selected_hand")==hand]
                    need(len(order)<=1,
                         "V216_SELECTED_OIL_DUPLICATE_SOURCE_WORK_ORDER")
                    chosen=order[0] if order else None
                    raw=(by_id.get(chosen["simc_enchant_id"])
                         if chosen is not None else None)
                    if raw is None:
                        pending_hands.append(hand)
                        continue
                    reason=_selected_oil_measurement_scope(
                        chosen,raw,weapon_rows,target_oil_ilevel)
                    if reason is not None:
                        pending_hands.append(hand)
                        scope_pending[hand]=reason
                        continue
                    if raw.get("static_CHMV_vector") is not None:
                        continue
                    if (raw.get("source_reason_codes")!=[
                            "SIMC_ITEM_ENCHANT_SCALING_REQUIRED"] or
                            binary is None or profile is None):
                        pending_hands.append(hand)
                        continue
                    try:
                        observation=oil_precombat_gear.measure(
                            stage_root=source_compilation["stage_root"],
                            source_profile_path=profile,
                            binary=binary,
                            simc_revision=source_compilation["simc_revision"],
                            game_build=collected["expected_game_build"],
                            target_ilevel=fresh_collection_inputs[
                                "representative_request"]["target_ilevel"],
                            oil_token=chosen["simc_input_token"],
                            enchant_id=chosen["simc_enchant_id"],
                            expected_weapon_id=_oil_exact_weapon_match(
                                chosen,weapon_rows)["representative_weapon_id"],
                            capture_player_level_scope=(source_compilation["simc_revision"]
                                in oil_raw_source.AUDITED_PLAYER_SCALING_REVISIONS))
                    except (oil_precombat_gear.OilGearBlocked,
                            OSError,ValueError,KeyError,TypeError) as exc:
                        pending_hands.append(hand)
                        progress["requires"].append(
                            "SELECTED_OIL_"+hand.upper()+
                            "_SIMC_GEAR_SOURCE_PENDING:"+
                            str(exc).split(":",1)[0])
                        continue
                    progress["new_native_calls"]+=observation["new_native_calls"]
                    measured.append({
                        "physical_item_id":item_id,"hand":hand,
                        "status":observation["status"],
                        **({"reason":observation["reason"]}
                           if observation.get("reason") else {}),
                        "new_native_calls":observation["new_native_calls"]})
                    if observation["status"]!=(
                            "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY"):
                        pending_hands.append(hand)
                        continue
                    scaled_native_gear.append({
                        "physical_item_id":item_id,
                        "selected_hand":hand,"measurement":observation})
            elif selected_oils:
                pending_hands.extend(selected_oils)
            unresolved=(bool(pending_hands) if selected_oils else
                False if selected_budget_items is not None else
                type(original) is not dict or
                any(r.get("static_CHMV_vector") is None
                    for r in original.get("items",[])))
            oil_state={
                "status":("O_SIMC_PRECOMBAT_GEAR_SOURCE_REUSED"
                          if scaled_native_gear else
                          "O_BUFFED_NATIVE_SKIPPED_STATIC_SOURCE_ONLY"),
                "requires":(["O_SIMC_SCALED_STATIC_RATING_PENDING"]
                            if unresolved else []),
                "per_item":measured,
                "selected_oil_scope_pending_by_hand":scope_pending,
                "new_native_calls":sum(r["new_native_calls"] for r in measured),
                "legacy_buffed_native_not_used_as_static_O":True,
                "O_approved":False,"environment_ready":False}
            progress["automatic_O_native_measurements_unadmitted"]=oil_state
            source_compilation[
                "automatic_O_native_measurements_unadmitted"]=oil_state
            progress["requires"].extend(oil_state["requires"])
        # Count all F/O effect observations ONCE in the shared block below.
        if effect_probe_requests:
            if source_compilation["status"]!=(
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED"):
                progress["requires"].append(
                    "F_O_SIMC_EFFECT_PROBES_WAIT_FOR_SAME_BUILD_CATALOG")
            else:
                for request in effect_probe_requests:
                    bound_item=None
                    native_token=request.get("token")
                    if "item_id" in request:
                        # An internal physical item selection must use the
                        # sealed same-build v281 item→SimC join; its source
                        # status grants measurement only, not F/O approval.
                        try:
                            bound_item=consumable_simc_relation.resolve_native_input(
                                stage_root=source_compilation["stage_root"],
                                relation=collected.get(
                                    "fresh_consumable_simc_effect_relation"),
                                build=collected["expected_game_build"],
                                simc_revision=source_compilation["simc_revision"],
                                kind=request["kind"],item_id=request["item_id"],
                                hand=request.get("hand"))
                        except (consumable_simc_relation.SimCRelationBlocked,
                                OSError,ValueError,KeyError,TypeError) as exc:
                            raise EnvironmentBuildBlocked(
                                "V216_ZERO_HISTORY_PHYSICAL_EFFECT_SOURCE_INVALID:"
                                +str(exc).split(":",1)[0]) from exc
                        if bound_item is None:
                            progress["requires"].append(
                                "F_O_EXACT_ITEM_SIMC_SOURCE_PENDING")
                            continue
                        native_token=bound_item["simc_input_token"]
                    try:
                        observation=native_effect_pair.measure(
                            stage_root=source_compilation["stage_root"],
                            source_profile_path=request["source_profile_path"],
                            binary=binary,
                            simc_revision=source_compilation["simc_revision"],
                            kind=request["kind"],token=native_token)
                    except (native_effect_pair.NativePairBlocked,
                            OSError,ValueError,KeyError,TypeError) as exc:
                        raise EnvironmentBuildBlocked(
                            "V216_ZERO_HISTORY_NATIVE_EFFECT_INVALID:"
                            +str(exc).split(":",1)[0]) from exc
                    if bound_item is not None:
                        observation={
                            **observation,
                            "physical_item_native_source_unadmitted":bound_item}
                    effect_observations.append(observation)
        if effect_observations or type(source_compilation.get(
                "unbuffed_oil_original_simc_source_unadmitted")) is dict:
            # Count automatic and explicit v278 measurements exactly once.
            # This block also runs without manual effect_probe_requests.
            progress["new_native_calls"]+=sum(
                x["new_native_calls"] for x in effect_observations)
            progress["F_O_effect_numeric_candidates_unadmitted"]={
                "F":[x.get("F_candidate_unadmitted")
                     for x in effect_observations if x["kind"]=="flask"],
                "O":[x.get("O_candidate_unadmitted")
                     for x in effect_observations
                     if x["kind"]=="temporary_enchant"]}
            progress["requires"].append(
                "F_O_HIGHEST_QUALITY_AND_WEAPON_APPLICABILITY_PENDING")
            native_F_O=_zero_history_F_O_native_component_candidates(
                observations=effect_observations,
                game_build=collected["expected_game_build"],
                simc_revision=source_compilation["simc_revision"])
            unbuffed=source_compilation.get(
                "unbuffed_oil_original_simc_source_unadmitted")
            if unbuffed is not None:
                native_F_O=oil_raw_source.project_source_oils(
                    source=unbuffed,
                    worklist=source_compilation[
                        "automatic_F_O_measurement_candidates_unadmitted"],
                    native_numeric=native_F_O,
                    scaled_simc_gear_measurements=scaled_native_gear)
            progress["physical_F_O_native_source_candidates_unadmitted"]=native_F_O
            source_compilation["physical_F_O_native_source_candidates_unadmitted"]=native_F_O
            quality_weapon=_zero_history_quality_weapon_candidate_join(
                numeric=native_F_O,
                weapon_source=source_compilation.get(
                    "representative_oil_source_options_unadmitted"),
                game_build=collected["expected_game_build"],
                simc_revision=source_compilation["simc_revision"])
            progress["observed_quality_weapon_choices_unadmitted"]=quality_weapon
            source_compilation["observed_quality_weapon_choices_unadmitted"]=quality_weapon
            if selected_budget_items is not None:
                selected_check=_zero_history_selected_F_O_v222_reconcile(
                    selected=selected_budget_items,numeric=native_F_O,
                    choices=quality_weapon,
                    existing_budget=source_compilation.get(
                        "preprofile_budget_arithmetic_unadmitted"),
                    budget_evidence=zero_history_budget_evidence)
                progress["selected_physical_F_O_budget_link_unadmitted"]=selected_check
                source_compilation["selected_physical_F_O_budget_link_unadmitted"]=selected_check
        # For a web Build with no internal physical selection, a uniquely
        # measured flask family may supply a *source-only* B/T preview.
        # No oil is assumed only in that preview; do not turn this into a
        # default oil choice or product admission.
        numeric_selection=selected_budget_items
        if numeric_selection is None and effect_observations:
            auto_preview=_source_only_one_flask_budget_preview(
                preflight=preflight,
                worklist=source_compilation.get(
                    "automatic_F_O_measurement_candidates_unadmitted"),
                native_numeric=native_F_O,source_choices=quality_weapon)
            progress["auto_observed_flask_budget_preview_unadmitted"]=auto_preview
            source_compilation[
                "auto_observed_flask_budget_preview_unadmitted"]=auto_preview
            numeric_selection=auto_preview["selected_physical_items_unadmitted"]
            if auto_select_default_F and numeric_selection is not None:
                # The season user explicitly chose best observed same-effect
                # flask and no oil. The preview gives an ItemID ONLY;
                # actual F requires the original v278 sealed Native cases.
                selected_budget_items=dict(numeric_selection)
                selected_check=_zero_history_selected_F_O_v222_reconcile(
                    selected=selected_budget_items,numeric=native_F_O,
                    choices=quality_weapon,
                    existing_budget=source_compilation.get(
                        "preprofile_budget_arithmetic_unadmitted"),
                    budget_evidence=zero_history_budget_evidence)
                progress["selected_physical_F_O_budget_link_unadmitted"]=selected_check
                source_compilation["selected_physical_F_O_budget_link_unadmitted"]=selected_check
                progress["automatic_observed_F_explicit_no_oil_selected_item_id"]=(
                    selected_budget_items["flask_item_id"])
        if numeric_selection is not None:
            selected_numeric=_zero_history_auto_v222_numeric_preview(
                preflight=preflight,
                native_numeric=(
                    native_F_O if effect_observations else
                    {"flask":[],"oil":[]}),
                source_choices=(
                    quality_weapon if effect_observations else
                    {"oil_representative_weapon_matches_unadmitted":[]}),
                selected=numeric_selection,
                gem_ratings=(zero_history_gem_ratings
                    if zero_history_gem_ratings is not None else
                    (preflight or {}).get(
                        "physical_gem_raw_rating_by_id_unadmitted")),
                target_ilevel=fresh_collection_inputs[
                    "representative_request"]["target_ilevel"],
                manual_final_T=manual_T,
                no_oil_is_preview_assumption=(
                    selected_budget_items is None),
                **({"reference_G":reference_G} if reference_G is not None else {}))
            progress["selected_auto_v222_numeric_preview_unadmitted"]=selected_numeric
            source_compilation["selected_auto_v222_numeric_preview_unadmitted"]=selected_numeric
            if selected_numeric["calculation"] is None:
                # Missing physical G/J/F/O is a core *data* PENDING,
                # not a reason to discard already sealed v191/v211/v213.
                # Do not feed an incomplete preview into v212's strict
                # complete-numeric contract.
                progress["requires"].extend(
                    "SELECTED_AUTO_GJFO_"+reason
                    for reason in selected_numeric["requires"])
            else:
                profile_inputs=_zero_history_v098_profile_source_inputs(
                    numeric_preview=selected_numeric,
                    physical_sources=native_F_O,
                    weapon_source=source_compilation.get(
                        "representative_oil_source_options_unadmitted"))
                # A source-only v098 profile can now reuse the same exact
                # ItemID/SimC receipt without manually assembling payloads.
                # Never invoke v098 build/session from this unadmitted stage.
                source_compilation[
                    "v098_source_only_profile_inputs_unadmitted"]=profile_inputs
        if (selected_budget_items is not None and
                "selected_physical_F_O_budget_link_unadmitted" not in progress):
            waiting={
                "status":"SELECTED_PHYSICAL_F_O_SOURCE_PENDING",
                "selected_physical_items":selected_budget_items,
                "missing":["PHYSICAL_F_O_NATIVE_OBSERVATIONS_OR_CATALOG_PENDING"],
                "v222_numbers_reconciled":False,
                "source_admission_performed_here":False,
                "environment_ready":False,"user_selectable":False,
                "new_native_calls":0,"network_calls":0}
            progress["selected_physical_F_O_budget_link_unadmitted"]=waiting
            source_compilation["selected_physical_F_O_budget_link_unadmitted"]=waiting
        # Reuse original v266/v271 nominal J and v281/v278 selected SimC
        # numeric F in one compact source-owner input. Quality/use/sockets
        # still belong to the internal verifier, NOT this preview.
        jf_numeric=_fresh_source_owner_selected_J_F_numeric(
            preflight=preflight,compilation=source_compilation,
            selected_physical_items=selected_budget_items)
        source_compilation[
            "selected_J_F_source_owner_numeric_unadmitted"]=jf_numeric
        progress["selected_J_F_source_owner_numeric_unadmitted"]=jf_numeric
        # Reuse existing selected v230/v220 and v281/v278 observed quality
        # comparisons. The highest COMPARABLE OBSERVED effect now satisfies
        # quality preference; it does not replace v220's source/input/budget
        # proofs or itself install the new season.
        quality_scope=_fresh_source_owner_observed_J_F_quality(
            preflight=preflight,compilation=source_compilation,
            owner_numeric=jf_numeric)
        source_compilation[
            "selected_J_F_source_owner_quality_unadmitted"]=quality_scope
        progress["selected_J_F_source_owner_quality_unadmitted"]=quality_scope
        # The new season's exact source stage is now a versioned Environment
        # unit, independent of v098/optimizer sessions. It is not an install.
        if (preflight is not None and
                preflight.get("schema")==FRESH_SOURCE_PREFLIGHT_SCHEMA and
                source_compilation["status"]==
                    "FRESH_V191_V211_V213_COMPILED_UNADMITTED" and
                all(type(source_compilation.get(key)) is dict and
                    type(source_compilation[key].get("receipt_sha256")) is str
                    for key in ("v191_stage","v211_stage","v213_stage"))):
            # Only the original v217 COMPLETE stage receipts can authorize
            # a versioned source manifest. An old/synthetic compiler summary
            # without sealed receipts remains a source-only diagnostic.
            # Keep per-user numeric diagnostics outside the reusable
            # environment seal. Physical F/O/gem/level variants remain scoped.
            notify("RECONCILE_BUDGET")
            staged_numeric=_automatic_environment_numeric_preview(
                source_compilation.get(
                    "selected_auto_v222_numeric_preview_unadmitted"))
            staged=_stage_source_environment_only(
                compilation=source_compilation,preflight=preflight,
                target_ilevel=fresh_collection_inputs[
                    "representative_request"]["target_ilevel"],
                selected_numeric=(
                    staged_numeric
                    if type(staged_numeric) is dict and
                    staged_numeric.get("status")==(
                        "SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED")
                    and type(staged_numeric.get("calculation")) is dict
                    else None))
            progress["versioned_environment_source_stage"]=staged
            source_compilation["versioned_environment_source_stage"]=staged
            # G owner reuses the SAME original v277 sealed Native result.
            # A source-only preview or mock without its original receipt
            # stays pending, and none of this implies complete G/J/F/O.
            if reference_G is not None:
                _reference_G_numeric_input(reference=reference_G,preflight=preflight,
                    target_ilevel=fresh_collection_inputs["representative_request"]["target_ilevel"])
                owner_G=reference_G["component"]
            else:
                owner_G=_fresh_source_owner_native_G_component(
                    native_G=native_G,preflight=preflight,
                    compilation=source_compilation,staged=staged,
                    target_ilevel=fresh_collection_inputs[
                        "representative_request"]["target_ilevel"],
                    physical_G_probe=collected.get("fresh_one_spec_physical_G_probe"))
            if owner_G is not None:
                source_compilation[
                    "native_G_source_owner_component_not_full_environment"]=owner_G
                progress["native_G_source_owner_status"]=(
                    "EXACT_INSTALLED_REFERENCE_G_REUSED_J_F_O_PENDING"
                    if reference_G is not None else
                    "EXACT_GENERIC_G_NATIVE_PROVENANCE_REUSED_J_F_O_PENDING")
            # Original source owner may now supply J from v221/v230/v232
            # nominal/socket evidence and F from exact verified v278 JSON2
            # cases. An incomplete component never blocks valid G/O reuse.
            owner_J_F=_fresh_source_owner_original_J_F_components(
                preflight=preflight,compilation=source_compilation,
                staged=staged,owner_numeric=jf_numeric,
                quality_scope=quality_scope,
                effect_observations=effect_observations)
            source_compilation[
                "original_J_F_verified_components_not_full_environment"]=owner_J_F
            progress["original_J_F_verified_component_names"]=sorted(owner_J_F)
            if type(jf_numeric.get("J")) is dict and (
                    preflight.get("physical_gem_layout_unadmitted") or {}).get(
                        "special_gem_id") is not None:
                progress["selected_special_gem_J_accounting_status"]=(
                    _fresh_special_gem_J_exclusion_source(
                        preflight=preflight,compilation=source_compilation,
                        j=jf_numeric["J"])["status"])
            # No selected oil hand has NO physical item to authenticate.
            # The v222 exact explicit-none proof is created later; do not
            # perform optional source-owner O verification to install base.
            # Automatic source-owner flask selection can happen BEFORE
            # the optional later measurement preview. Re-evaluate the same
            # requested scope at the point where its owners are consumed.
            required_scope=_fresh_required_information_scope(
                representative_request=fresh_collection_inputs[
                    "representative_request"],
                selected_budget_items=selected_budget_items,
                selected_gem_roles=source_selected_gem_roles)
            progress["required_information_scope"]=required_scope
            if required_scope["unselected_oil_item_proofs_not_needed"]:
                progress["requires"]=[
                    x for x in progress["requires"]
                    if x!="WEAPON_OIL_O_EXACT_APPLICATION_AND_RATING_PENDING"]
            owner_O=(None if required_scope[
                "unselected_oil_item_proofs_not_needed"] else
                _fresh_source_owner_selected_O_component(
                preflight=preflight,staged=staged,
                compilation=source_compilation,
                selected=selected_budget_items,
                original_oil=source_compilation.get(
                    "unbuffed_oil_original_simc_source_unadmitted"),
                numeric=source_compilation.get(
                    "physical_F_O_native_source_candidates_unadmitted"),
                choices=source_compilation.get(
                    "observed_quality_weapon_choices_unadmitted"),
                scaled_native_gear=scaled_native_gear,
                target_ilevel=fresh_collection_inputs[
                    "representative_request"]["target_ilevel"]))
            if owner_O is not None:
                source_compilation[
                    "original_selected_O_verified_component_not_full_environment"]=owner_O
                progress["original_selected_O_source_owner_status"]=(
                    "SELECTED_PHYSICAL_O_SAME_BUILD_SOURCE_VERIFIED")
            requested_rep=fresh_collection_inputs["representative_request"] or {}
            requested_scope=None
            if requested_rep.get("weapon_form") is not None:
                scope=simc_representative.chooser.contracts.representative_scope_key(
                    requested_rep["class"],requested_rep["spec"],requested_rep["weapon_form"])
                if simc_representative.chooser.contracts.parse_representative_scope_key(scope)[2]:
                    requested_scope=scope
            j_owner=owner_J_F.get("J",{})
            exact_J_scope=(j_owner.get("exact_representative_socket_source") or
                j_owner.get("alternate_four_ordinary_source") or {}).get("representative_spec")
            scoped_install_ready=(requested_scope is None or exact_J_scope==requested_scope)
            if not scoped_install_ready:
                progress["requires"].append("ALTERNATE_WEAPON_FORM_EXACT_SOCKET_SCOPE_PENDING")
            if _fresh_compiled_core_inputs_available(source_compilation) and scoped_install_ready:
                # Default web Build can directly consume the ORIGINAL
                # four source-owned budget components without a Python
                # callback; the optional independent provider still wins.
                if verified_install_provider is None:
                    confirmed=_fresh_original_default_base_install_inputs(
                        preflight=preflight,staged=staged,
                        original_G=owner_G,original_J_F=owner_J_F,
                        original_O=owner_O,
                        selected_budget_items=selected_budget_items,
                        target_ilevel=fresh_collection_inputs[
                            "representative_request"]["target_ilevel"],
                        user=user)
                else:
                    confirmed=verified_install_provider(
                        compilation=source_compilation,preflight=preflight,
                        staged=staged,selected_numeric=staged_numeric,
                        selected_physical_items=selected_budget_items,
                        target_ilevel=fresh_collection_inputs[
                            "representative_request"]["target_ilevel"])
                if confirmed is not None:
                    need(type(confirmed) is dict and set(confirmed)=={
                        "trusted_budget_evidence",
                        "trusted_policy_A_receipts_by_id"} and
                         type(confirmed["trusted_budget_evidence"]) is dict and
                         type(confirmed["trusted_policy_A_receipts_by_id"]) is dict,
                         "V216_INSTALL_PROVIDER_VERIFIED_OUTPUT_FIELDS")
                    # Only an explicit, empty oil-hand selection owns O=0.
                    # Attach the existing v222 receipt, not a preview or an
                    # invented season constant. Conflicting provider O blocks.
                    trusted_budget=_fresh_source_owner_merge_native_G(
                        trusted_budget_evidence=confirmed["trusted_budget_evidence"],
                        owner_G=owner_G)
                    trusted_budget=_fresh_source_owner_merge_original_J_F(
                        trusted_budget_evidence=trusted_budget,
                        owner_components=owner_J_F)
                    trusted_budget=_fresh_source_owner_merge_selected_O(
                        trusted_budget_evidence=trusted_budget,
                        original_O=owner_O)
                    trusted_budget=_fresh_source_owner_exact_no_oil(
                        preflight=preflight,
                        selected_budget_items=selected_budget_items,
                        trusted_budget_evidence=trusted_budget)
                    trusted_budget=_fresh_source_owner_crosscheck_selected_J_F(
                        owner_numeric=jf_numeric,
                        trusted_budget_evidence=trusted_budget)
                    policy_A_receipts=(
                        _fresh_source_owner_merge_policy_A_original_source_relation(
                            preflight=preflight,staged=staged,
                            trusted_policy_A_receipts_by_id=confirmed[
                                "trusted_policy_A_receipts_by_id"]))
                    # New-season permanent E coverage: no E0 remeasurement,
                    # only evidence-missing items with exact scaled CHMV.
                    # v278 caches each single-profile Native case; v297
                    # supplies SimC's unbuffed initial gear delta.
                    policy_A_receipts,E_recovery=(
                        _fresh_source_owner_recover_permanent_enchant_scaled_E(
                            preflight=preflight,
                            compilation=source_compilation,
                            collected=collected,
                            original_receipts=policy_A_receipts,
                            binary=binary,
                            target_ilevel=fresh_collection_inputs[
                                "representative_request"]["target_ilevel"]))
                    progress["new_native_calls"]+=E_recovery[
                        "new_native_calls"]
                    source_compilation[
                        "optional_permanent_enchant_E_native_repair"]=E_recovery
                    installed=_install_verified_fresh_environment_only(
                        compilation=source_compilation,staged=staged,
                        trusted_budget_evidence=trusted_budget,
                        trusted_policy_A_receipts_by_id=policy_A_receipts,
                        target_ilevel=fresh_collection_inputs[
                            "representative_request"]["target_ilevel"],
                        manual_final_T=None)
                    source_compilation["verified_environment_install"]=installed
                    # The persisted v098 input must match the installed
                    # reference, not the requesting user's diagnostic T.
                    # v098/v096 retarget the actual session independently.
                    profile_inputs=source_compilation.get(
                        "v098_source_only_profile_inputs_unadmitted")
                    if type(profile_inputs) is dict:
                        source_compilation[
                            "v098_source_only_profile_inputs_unadmitted"]={
                            **profile_inputs,"v216_numeric_preview":
                                _automatic_environment_numeric_preview(
                                    profile_inputs["v216_numeric_preview"])}
                    progress["source_only_pending_before_install"]=list(
                        progress["requires"])
                    progress.update({
                        "status":installed["status"],"requires":[],
                        "environment_ready":True,
                        "environment_installed":True,"options_published":True,
                        "G":installed["official_G"],"J":installed["official_J"],
                        "F":installed["official_F"],
                        "O":dict(installed["official_O"]),
                        "B":installed["official_B"],"T":installed["official_T"],
                        "versioned_environment_installed":installed})
                    getattr(notify,"evidence",lambda phase,status:None)(
                        "RECONCILE_BUDGET","VERIFIED")
        progress["required_core_source_owner_report"]=(
            _fresh_required_core_source_owner_report(
                compilation=source_compilation,selected=selected_budget_items))
        source_compilation["required_core_source_owner_report"]=(
            progress["required_core_source_owner_report"])
        progress["source_compilation_status"]=source_compilation["status"]
        progress["source_compilation_missing"]=source_compilation["missing"]
        if source_compilation["missing"]:
            pending=["FRESH_COMPILER_INPUT_"+name+"_PENDING"
                     for name in source_compilation["missing"]]
            if _fresh_compiled_core_inputs_available(source_compilation):
                # Optional source pending is visible, not a mandatory
                # readiness requirement or a reason to rebuild G/J/F/O.
                progress["optional_compiler_inputs_pending"]=pending
                source_compilation["optional_compiler_inputs_pending"]=pending
            else:
                progress["requires"].extend(pending)
        # Source-proven official ko_KR item names are an Environment Build
        # derivative, not a separate web feature or an admission gate.
        # The already-verified v212 install remains the one numeric authority.
        official_ko=None
        if progress.get("environment_ready") is True:
            notify("LOCALIZE_ENVIRONMENT")
            try:
                import v335_environment_official_ko_localization as locale
                official_ko=locale.build_for_environment(
                    sessions_root,fresh_collection_inputs[
                        "expected_game_build"],{
                        "environment_ready":True,
                        "environment_installed":True,
                        "source_compilation":source_compilation},
                    target_ilevel=fresh_collection_inputs[
                        "representative_request"]["target_ilevel"],
                    credentials=fresh_collection_inputs.get("credentials"))
            except Exception:
                # Missing network credentials or optional label source cannot
                # revoke G/J/F/O, v212, or start unwanted Native retries.
                official_ko={
                    "schema":"v335_incremental_environment_ko_KR_names_v1",
                    "status":"OFFICIAL_KO_SOURCE_OR_CACHE_REQUIRES_REVIEW",
                    "native_calls_now":0,"network_calls_now":0}
            progress["official_ko_localization"]=official_ko
            # Display terms have a different source lifecycle than item names.
            # Official en_US/ko_KR indices are cross-joined by Blizzard IDs;
            # SimC tokens, DPS, B/T and installed manifests remain unchanged.
            try:
                import v336_environment_ko_playable_terms as playable_ko
                official_terms=playable_ko.build_for_environment(
                    sessions_root,fresh_collection_inputs["expected_game_build"])
            except Exception:
                official_terms={
                    "schema":"v336_verified_official_playable_terms_ko_KR_v1",
                    "status":"OFFICIAL_TERMS_SOURCE_REQUIRES_REVIEW",
                    "network_calls_now":0,"native_calls_now":0}
            progress["official_ko_terms"]=official_terms
        return {**collected,
                **({key:progress[key] for key in (
                    "G","J","F","O","B","T","environment_ready",
                    "environment_installed")} if progress["environment_ready"] else {}),
                "source_compilation":source_compilation,
                "native_G_numeric_source":native_G,
                "native_effect_numeric_sources_unadmitted":effect_observations,
                "native_calls":progress["new_native_calls"],
                "zero_history_build":progress,
                **({"official_ko_localization":official_ko,
                    "official_ko_terms":official_terms}
                   if official_ko is not None else {}),
                "normal_build_entry":True}
    # Existing v217 stages assemble the same v211/v213 source candidate
    # inside this original Build request. No session is created before the
    # ensuing preflight/required-budget barrier; never imply installation.
    fresh_snapshot_folder = None
    fresh_stage_root = None
    if fresh_source_stage_inputs is not None:
        valid_keys = (
            frozenset(("stage_root", "v191_path",
                        "simc_source_dir", "simc_manifest_path")),
            frozenset(("stage_root", "fresh_v191_inputs",
                        "simc_source_dir", "simc_manifest_path")))
        input_keys = set(fresh_source_stage_inputs) if type(
            fresh_source_stage_inputs) is dict else set()
        need(source_catalog_path is None and
             (frozenset(input_keys) in valid_keys or
              frozenset(input_keys - {"wago_snapshot_folder"}) in valid_keys
              and "wago_snapshot_folder" in input_keys),
             "V216_FRESH_STAGE_INPUT_CONTRACT_INVALID")
        need(type(expected_new_season_build) is str,
             "V216_EXPLICIT_NEW_SEASON_BUILD_REQUIRED")
        compile_inputs = dict(fresh_source_stage_inputs)
        fresh_snapshot_folder = compile_inputs.pop(
            "wago_snapshot_folder", None)
        fresh_stage_root = (compile_inputs["stage_root"]
                            if fresh_snapshot_folder is not None else None)
        prepared = fresh_stage.compile_fresh_candidate(
            **compile_inputs,
            expected_game_build=expected_new_season_build,
            expected_simc_revision=revision)
        source_catalog_path = prepared["source_catalog_path"]
    # A freshly collected v213 source must first pass the shared source
    # preflight. With G/J/F/O incomplete it must NOT be fed to the legacy
    # v212 manifest, which requires old exact 7967/8025 approval and v098.
    # Fail before any session file creation or historical cache access.
    if source_catalog_path is not None:
        candidate_path=pathlib.Path(source_catalog_path)
        if candidate_path.is_file() and not candidate_path.is_symlink():
            candidate,_=environment_manifest.read_json(candidate_path)
            if candidate.get("enchant_classification",{}).get(
                    "source_manifest_sha256") is not None:
                need(type(expected_new_season_build) is str and
                     re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",
                                  expected_new_season_build) is not None,
                     "V216_EXPLICIT_NEW_SEASON_BUILD_REQUIRED")
                selected_gem_layout=(
                    fresh_gem_layout_receipt if
                    fresh_gem_layout_receipt is not None else
                    (profile_stage_receipt.get("socket_layout") if
                     type(profile_stage_receipt) is dict else None))
                preflight=preflight_new_season_source(
                    source_catalog_path=candidate_path,
                    expected_game_build=expected_new_season_build,
                    expected_simc_revision=revision,
                    source_snapshot_folder=fresh_snapshot_folder,
                    source_stage_root=fresh_stage_root,
                    budget_evidence=fresh_gjfo_evidence,
                    gem_layout_receipt=selected_gem_layout,
                    gem_rating_by_id=fresh_gem_rating_by_id,
                    standard_budget_evidence_by_ilevel=(
                        fresh_standard_budget_evidence_by_ilevel),
                    standard_budget_reference_track=(
                        fresh_standard_budget_reference_track),
                    g_native_receipt_paths_by_ilevel=(
                        fresh_g_native_receipt_paths_by_ilevel),
                    simc_effect_snapshot_case=(
                        fresh_simc_effect_snapshot_case),
                    target_ilevel=(
                        user["target"]["ilevel"]
                        if (fresh_standard_budget_evidence_by_ilevel is not None
                            or fresh_gjfo_evidence is not None)
                        and type(user) is dict
                        and type(user.get("target")) is dict else None),
                    manual_final_T=(
                        user["target"].get("final_T")
                        if (fresh_standard_budget_evidence_by_ilevel is not None
                            or fresh_gjfo_evidence is not None)
                        and type(user) is dict
                        and type(user.get("target")) is dict else None))
                raise EnvironmentBuildBlocked(
                    "V216_FRESH_SOURCE_PROVENANCE_PASS_GJFO_NOT_READY:"
                    +preflight["preflight_sha256"])
    root = pathlib.Path(sessions_root).expanduser().resolve()
    folder = pathlib.Path(session_folder).expanduser().resolve()
    need(SESSION_KEY.fullmatch(folder.name) is not None and
         folder.parent == root and folder.is_dir() and
         not folder.is_symlink(),
         "V216_SESSION_FOLDER_OUTSIDE_ROOT")
    generated = folder / "generated"
    need(not generated.is_symlink(), "V216_GENERATED_DIRECTORY_SYMLINK_BLOCKED")
    generated.mkdir(parents=True, exist_ok=True)
    bootstrap_path = generated / "v098_bootstrap_result.json"
    bootstrap_encoded = json.dumps(
        bootstrap_result, sort_keys=True, ensure_ascii=False,
        indent=2, allow_nan=False) + "\n"
    if bootstrap_path.is_file():
        need(not bootstrap_path.is_symlink() and
             bootstrap_path.read_text(encoding="utf8") == bootstrap_encoded,
             "EXISTING_BOOTSTRAP_FILE_CHANGED")
    else:
        _atomic_write(bootstrap_path, bootstrap_encoded)

    source_input = (pathlib.Path(source_catalog_path).expanduser()
                    if source_catalog_path is not None else None)
    need(source_input is not None and not source_input.is_symlink(),
         "V213_SOURCE_CATALOG_SYMLINK_BLOCKED")
    source_path = source_input.resolve() if source_input is not None else None
    need(source_path is not None and source_path.is_file(),
         "V213_SOURCE_CATALOG_NOT_PACKAGED")
    source_document, source_raw_sha = environment_manifest.read_json(source_path)
    # Product's installed v213 file is a fixed app-local source, not an HTTP
    # parameter. Existing v106 already keys its sessions on v213/gear/tier/
    # consumables bytes; do not introduce a new session fingerprint and
    # invalidate historical Native caches for an accounting-only audit.
    package_root = pathlib.Path(__file__).resolve().parents[1]
    installed_catalog = (package_root / "data" /
                         "current_season_source_to_catalog.json")
    installed_source_proof = (season_budget_source_paths is None and
            season_budget_evidence is None and
            source_path == installed_catalog and
            not user.get("special_items") and
            not user.get("embellishments") and
            not user.get("verified_enchant"))
    if installed_source_proof:
        season_budget_source_paths = {
            "gear": package_root / "data" /
                    "current_season_product_gear_db.json",
            "tier": package_root / "data" /
                    "current_season_tier_itemsets.json",
            "budget": package_root / "data" /
                      "current_season_chmv_consumables.json",
            "reference": package_root / "integration_probes" / "data" /
                         "midnight_s2_ilvl_chmv_reference_v1.json",
        }
    # Optional installed same-season source proof; never a browser argument.
    # The pure arithmetic contract alone cannot validate source provenance.
    need(not (season_budget_evidence is not None and
              season_budget_source_paths is not None),
         "V216_SEASON_BUDGET_TWO_EVIDENCE_MODES")
    linked_source_proof = None
    if season_budget_source_paths is not None:
        source_scenario_path = generated / "scenario.json"
        if source_scenario_path.is_file():
            need(not source_scenario_path.is_symlink(),
                 "V216_SOURCE_SCENARIO_SYMLINK_BLOCKED")
            pre_oil_scenario, _ = environment_manifest.read_json(
                source_scenario_path)
        else:
            need(not installed_source_proof,
                 "V216_INSTALLED_SOURCE_SCENARIO_NOT_GENERATED")
            pre_oil_scenario = None
        try:
            linked_source_proof = season_source_proof.produce(
                catalog=source_document, catalog_sha=source_raw_sha,
                source_paths=season_budget_source_paths, user=user,
                bootstrap=bootstrap_result,
                physical_profile=(generated / "profile.simc").read_text(
                    encoding="utf8"),
                pre_oil_scenario=pre_oil_scenario)
            season_budget_evidence = linked_source_proof["evidence"]
        except (season_source_proof.SourceBudgetBlocked, OSError) as exc:
            raise EnvironmentBuildBlocked(
                "V216_SEASON_SOURCE_PROOF_BLOCKED:" + str(exc)) from exc
    if season_budget_evidence is None:
        season_budget = {
            "schema": season_budget_contract.SCHEMA,
            "status": "INSTALLED_REFERENCE_ONLY_GJFO_REFRESH_NOT_VERIFIED",
            "source_authentication_performed_here": False,
            "native_calls": 0, "network_calls": 0,
        }
    else:
        try:
            target = user.get("target") if type(user) is dict else None
            manual_T = target.get("final_T") if type(target) is dict else None
            season_budget = season_budget_contract.reconcile(
                source_catalog=source_document,
                source_artifact_sha256=source_raw_sha,
                evidence=season_budget_evidence,
                plan=bootstrap_result.get("plan"),
                target_ilevel=bootstrap_result.get("target_ilevel"),
                manual_final_T=manual_T)
            if linked_source_proof is not None:
                season_budget = {
                    **season_budget,
                    "status": linked_source_proof["status"],
                    "source_links_verified_by_v223": True,
                    "source_input_sha256":
                        linked_source_proof["source_input_sha256"],
                    "reference_rounded":
                        linked_source_proof["reference_rounded"],
                    "profile_oil_serialization":
                        linked_source_proof["profile_oil_serialization"],
                }
        except season_budget_contract.SeasonBudgetBlocked as exc:
            raise EnvironmentBuildBlocked(
                "V216_SEASON_BUDGET_PROOF_OR_ARITHMETIC_BLOCKED:" + str(exc)
            ) from exc
    # Verify the previous sealed source before compiling or writing ANY
    # new manifest/receipt. A source drift must not alter historical session
    # bytes, even if the numeric B/T happens to remain equal.
    prior_receipt = generated / "environment_build_receipt.json"
    if prior_receipt.is_file():
        previous_receipt = read_receipt(prior_receipt, folder.name)
        previous_budget = previous_receipt.get("season_budget") or {}
        previous_source_sha = previous_budget.get("source_input_sha256")
        current_source_sha = season_budget.get("source_input_sha256")
        # A sealed G/J/F/O source proof cannot be silently replaced inside
        # a pre-existing session, regardless of unchanged B/T arithmetic.
        if previous_source_sha is not None:
            need(previous_source_sha == current_source_sha,
                 "V216_SEALED_SESSION_GJFO_SOURCE_CHANGED")
    scope = environment_scope_identity(user)
    previous = find_previous_environment(root, folder, scope["scope_sha256"])
    previous_manifest = previous["manifest"] if previous else None
    previous_path = previous["manifest_path"] if previous else None

    manifest_path = generated / "environment_manifest.json"
    result = environment_manifest.compile_from_paths(
        source_path, bootstrap_path, generated,
        v208_start_receipt_path, package_manifest_path, previous_path)
    result_payload = {key: value for key, value in result.items()
                      if key != "manifest_sha256"}
    need(result.get("manifest_sha256") ==
         digest(canonical(result_payload).encode("utf8")),
         "V216_V212_MANIFEST_DIGEST_INVALID")
    manifest_encoded = json.dumps(
        result, sort_keys=True, ensure_ascii=False,
        indent=2, allow_nan=False) + "\n"
    manifest_reused = (manifest_path.is_file() and
                       not manifest_path.is_symlink() and
                       manifest_path.read_text(encoding="utf8") ==
                       manifest_encoded)
    if not manifest_reused:
        _atomic_write(manifest_path, manifest_encoded)

    source_provenance = result["source_catalog"]
    v191 = source_provenance["v191"]
    v211 = source_provenance["v211"]
    ui = result["approved_ui_catalog"]
    profile = result["target_profile"]
    previous_profile = (previous_manifest or {}).get("target_profile", {})
    previous_ui = (previous_manifest or {}).get("approved_ui_catalog", {})
    static_sha = ((profile.get("static_cache") or {}).get("sha256"))
    previous_static_sha = ((previous_profile.get("static_cache") or {}).get("sha256"))
    same_static_cache = static_sha is not None and static_sha == previous_static_sha
    same_profile = (
        previous_profile.get("normalized_result_sha256") ==
            profile.get("normalized_result_sha256") and
        previous_profile.get("profile_files") == profile.get("profile_files"))
    same_ui = previous_ui.get("normalized_sha256") == ui.get("normalized_sha256")
    steps = [
        _step("v191_source_collection", "REUSED_EMBEDDED",
              source_sha256=v191.get("sha256"),
              source_inputs_sha256=v191.get("sha256_by_input")),
        _step("v211_simc_effect_classification", "REUSED_EMBEDDED",
              source_sha256=v211.get("sha256")),
        _step("v213_source_to_catalog", "REUSED_PACKAGED_ARTIFACT",
              artifact_sha256=source_raw_sha,
              manifest_sha256=source_document.get("manifest_sha256")),
        _step("v196_user_catalog_projection",
              "COMPUTED_IDENTICAL" if same_ui else "COMPUTED_CHANGED",
              normalized_sha256=ui.get("normalized_sha256")),
        _step("v098_target_profile",
              ("REUSED_VERIFIED_ARTIFACTS" if (profile_stage_receipt or {}).get("reused")
               else "RECOVERED_VERIFIED_ARTIFACTS" if (profile_stage_receipt or {}).get("recovered")
               else "EXECUTED_AND_SEALED" if (profile_stage_receipt or {}).get("executed")
               else "COMPUTED_IDENTICAL" if same_profile else "COMPUTED_CHANGED"),
              normalized_result_sha256=profile.get("normalized_result_sha256"),
              profile_files=profile.get("profile_files"),
              stage_receipt_sha256=(profile_stage_receipt or {}).get("receipt_sha256")),
        _step("v212_environment_manifest",
              "COMPILED_IDENTICAL_NO_WRITE" if manifest_reused else
              "COMPILED_CHANGED_WRITTEN",
              manifest_sha256=result.get("manifest_sha256")),
    ]
    dependency_change = result.get("dependency_change") or {}
    changed_inputs = list(dependency_change.get("changed_inputs", []))
    invalidated = list(dependency_change.get("invalidated_components", []))
    reused_components = [row["component"] for row in steps
                         if row["status"].startswith("REUSED")]
    rebuilt_components = [row["component"] for row in steps
                          if row["status"] in
                          ("COMPUTED_CHANGED","COMPILED_CHANGED_WRITTEN",
                           "EXECUTED_AND_SEALED")]
    computed_components = [row["component"] for row in steps
                           if row["status"].startswith(("COMPUTED_","COMPILED_"))]
    computed_identical_components = [row["component"] for row in steps
                                     if row["status"] in
                                     ("COMPUTED_IDENTICAL",
                                      "COMPILED_IDENTICAL_NO_WRITE")]
    verified_read_only_components = [row["component"] for row in steps
                                      if row["status"] == "VERIFIED_READ_ONLY"]
    cache_reuse = {
        "installed_v213_artifact_hits": 1,
        "static_item_cache_snapshot_sha256": static_sha,
        "same_static_item_cache_as_previous_environment": same_static_cache,
        "static_item_cache_preserved": True,
        "dps_cache_touched": False,
    }
    payload = {
        "schema": SCHEMA,
        "status": result["status"],
        "session_id": folder.name,
        "environment_scope_sha256": scope["scope_sha256"],
        "environment_manifest_sha256": result["manifest_sha256"],
        "source": {
            "mode": "INSTALLED_VERSIONED_ARTIFACT_ONLY",
            "refresh_performed": False,
            "artifact_sha256": source_raw_sha,
            "manifest_sha256": source_document.get("manifest_sha256"),
            "game_build": source_document.get("game_build"),
            "simc_revision": source_document.get("simc_revision"),
            "refresh_boundary":
                "v191_v211_v213_refresh_requires_a_separately_verified_source_package",
        },
        "steps": steps,
        "season_budget": season_budget,
        "profile_stage": profile_stage_receipt,
        "dependency_change": {
            "status": dependency_change.get("status", "INITIAL_ENVIRONMENT"),
            "previous_session_id": previous.get("session_id") if previous else None,
            "changed_inputs": changed_inputs,
            "invalidated_components": invalidated,
            "reused_components": reused_components,
            "rebuilt_components": rebuilt_components,
            "verified_read_only_components": verified_read_only_components,
            "computed_components": computed_components,
            "computed_identical_components": computed_identical_components,
            "planned_execution_order": list(
                dependency_change.get("planned_execution_order", [])),
            "reusable_candidates": list(
                dependency_change.get("reusable_candidates", [])),
            "dependency_rules_changed": dependency_change.get(
                "dependency_rules_changed", False),
            "season_static_source_unchanged_candidate":
                dependency_change.get("season_static_source_unchanged_candidate",False),
            "season_static_source_identity_scope":
                dependency_change.get("season_static_source_identity_scope"),
            "simc_runtime_only_change":
                dependency_change.get("simc_runtime_only_change",False),
            "season_source_refresh_triggered_by_simc_only":False,
        },
        "cache_reuse": cache_reuse,
        "readiness": {
            "status": result["status"],
            "limitations": list(result.get("readiness_limitations", [])) +
                ["SEASON_GJFO_AUTO_REFRESH_NOT_VERIFIED"],
            "unresolved_dependencies": list(
                result.get("unresolved_dependencies", [])),
            "source_join_audit":
                result.get("source_catalog", {}).get("source_join_audit"),
            "profile_plan_suppliers": {
                "verified": profile.get("profile_supplier_coverage_sha256") is not None,
                "count": result["product_scope"]["profile_supplier_coverage"].get(
                    "current_season_profile_supplier_count"),
                "total": result["product_scope"]["profile_supplier_coverage"].get(
                    "contract_count"),
                "adaptive_native_evidence_complete":
                    result["product_scope"]["profile_supplier_coverage"].get(
                        "adaptive_native_evidence_complete"),
            },
        },
        "native_calls": 0,
        "network_calls": 0,
        "cache_mutations": 0,
        "historical_sessions_preserved": True,
    }
    receipt = {**payload, "receipt_sha256":
               digest(canonical(payload).encode("utf8"))}
    verify_receipt(receipt)
    receipt_path = generated / "environment_build_receipt.json"
    receipt_encoded = json.dumps(
        receipt, sort_keys=True, ensure_ascii=False,
        indent=2, allow_nan=False) + "\n"
    _atomic_write(receipt_path, receipt_encoded)
    return {"manifest": result, "receipt": receipt,
            "manifest_reused": manifest_reused,
            "previous_session_id": previous.get("session_id") if previous else None}


def read_receipt(path, session_id=None):
    path = pathlib.Path(path)
    need(path.is_file() and not path.is_symlink() and
         path.stat().st_size <= MAX_RECEIPT_BYTES,
         "V216_BUILD_RECEIPT_NOT_FOUND_OR_TOO_LARGE")
    try:
        document = json.loads(path.read_text(encoding="utf8"))
        verify_receipt(document)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise EnvironmentBuildBlocked(
            "V216_BUILD_RECEIPT_INVALID:" + type(exc).__name__) from exc
    if session_id is not None:
        need(document.get("session_id") == session_id,
             "V216_BUILD_RECEIPT_SESSION_MISMATCH")
    return document


def public_summary(receipt):
    verify_receipt(receipt)
    return {
        "schema": receipt["schema"],
        "status": receipt["status"],
        "receipt_sha256": receipt["receipt_sha256"],
        "environment_manifest_sha256": receipt["environment_manifest_sha256"],
        "source": {
            "mode": receipt["source"]["mode"],
            "refresh_performed": receipt["source"]["refresh_performed"],
            "artifact_sha256": receipt["source"]["artifact_sha256"],
            "game_build": receipt["source"]["game_build"],
            "simc_revision": receipt["source"]["simc_revision"],
        },
        "steps": receipt["steps"],
        "season_budget": receipt.get("season_budget"),
        "profile_stage": receipt.get("profile_stage"),
        "dependency_change": receipt["dependency_change"],
        "cache_reuse": receipt["cache_reuse"],
        "readiness": receipt["readiness"],
        "native_calls": receipt["native_calls"],
        "network_calls": receipt["network_calls"],
        "cache_mutations": receipt["cache_mutations"],
        "historical_sessions_preserved":
            receipt["historical_sessions_preserved"],
    }
