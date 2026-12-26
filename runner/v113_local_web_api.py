#!/usr/bin/env python3
"""v113 P1-WEB-1: loopback-only HTTP adapter to EXISTING user/SimC worker.

Thin adapter; no optimizer, SimC mechanics, HTML app, or cloud execution.
The browser loads its per-process token from same-origin /api/v1/bootstrap.
Server listens on 127.0.0.1 only. File paths are never accepted as session IDs.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import pathlib
import re
import secrets
import subprocess
import sys
import threading
import tempfile
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

import v143_specialization_contracts as weapon_contracts
import v106_user_session_controller as sessions
import v970_local_workspace as local_workspace
import v958_simc_default_talents as default_talents
import v098_target_user_scenario_bootstrap as bootstrap
import v108_native_consumable_inputs as consumables
import v188_user_choice_metadata as choice_labels
import v196_current_season_user_catalog as ui_catalog
import v529_current_season_eagle_E0_bridge as exact_e0_enchant
import v531_current_season_positive_E_bridge as exact_positive_enchant
import v193_simc_local_updater as simc_updates
import v660_simc_one_click_provision as simc_one_click
import v1000_local_simc_source_build as simc_local_build
import season_source_inventory as season_inventory
import season_source_research as season_research
import season_module_inputs as season_modules
import season_module_registration as season_registration
import v645_simc_connection_prefs as simc_connection
import v148_local_batch_results as batch_view
import v167_product_season_gear_adapter as season_gear
import v208_internal_exact_special_L_hydrator as exact_L
import v212_environment_manifest as environment_manifest
import v213_source_to_catalog as source_to_catalog
import v216_environment_build_coordinator as environment_build
import v286_representative_oil_source_binding as oil_preparation
import v289_retail_live_build_source as retail_build_source
import v522_myth_target_currency_source as myth_target_source
import v348_windows_user_source_credentials as local_source_keys
import v271_user_socket_gem_layout as physical_gems
import v218_v098_profile_stage_adapter as profile_stage
import v217_stage_execution_engine as stage_engine
import v293_local_longrun_session as longrun_sessions
import v335_environment_official_ko_localization as official_ko_env
import v336_environment_ko_playable_terms as official_playable_terms
import v665_official_item_icons as official_item_icons

SCHEMA = "v113_local_web_api_p1_v1"
KEY = re.compile(r"[a-f0-9]{20}\Z")
LOCAL_HOST = "127.0.0.1"
WEB_ASSETS = pathlib.Path(__file__).resolve().parent / "webui"
PUBLIC_STATIC = frozenset(("/", "/assets/app.js", "/assets/styles.css"))


def _season_gear_review_needs_replay(review):
    """Retry a failed dependent projection through its existing sealed owners.

    Category-only recovery has its own narrow path below; completed reviews
    with permanently withheld individual items do not require a replay.
    """
    fixed=review.get("inherent_fixed_craft_input_review",{})
    return (review.get("status")!="POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED" or
            review.get("equipment_limit_source_review",{}).get("status")==
                "EQUIPMENT_LIMIT_SOURCE_PENDING" or
            review.get("crafted_effect_variant_review",{}).get("status")==
                "CRAFTED_EFFECT_VARIANT_SOURCE_PENDING" or
            review.get("crafted_set_input_review",{}).get("status")==
                "CRAFTED_SET_INPUT_SOURCE_PENDING" or
            fixed.get("status")=="INHERENT_FIXED_CRAFT_INPUT_SOURCE_PENDING" or
            fixed.get("variable_craft_input_review",{}).get("status")==
                "INHERENT_VARIABLE_CRAFT_INPUT_SOURCE_PENDING")


def _primary_enchant_display_specs(classified):
    """Advisory only: an exact static-only enchant's explicit primary codes."""
    import v143_specialization_contracts as specs
    import v169_source_first_representative_stage as representative
    if (type(classified) is not dict or classified.get("unknown_components")!=[]
            or classified.get("spell_effects")!=[]):
        return None
    components=classified.get("static_components")
    if type(components) is not list or any(type(x) is not dict for x in components):
        return None
    known=set().union(*representative.PRIMARY_STAT_CODES.values())
    observed={x.get("item_mod_id") for x in components if
              type(x.get("item_mod_id")) is int and x["item_mod_id"] in known}
    if not observed:return None
    return sorted(k for k,v in specs.CONTRACTS.items()
                  if observed&representative.PRIMARY_STAT_CODES[v["primary"]])


def _annotate_trinket_primary_loot(choices):
    """Source-designation advisory, NOT mechanical eligibility or DPS."""
    import v143_specialization_contracts as specs
    from ssfindout_talent_conversion import ACTORS
    by_id={row[1]:specs.CONTRACTS["/".join(key)]["primary"]
           for key,row in ACTORS.items() if "/".join(key) in specs.CONTRACTS}
    for row in choices:
        metadata=row.get("loot_spec_metadata") or {}
        ids=metadata.get("spec_ids")
        if (metadata.get("source")!="SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE"
            or metadata.get("status") not in ("EXPLICIT_DPS_ROLE_ONLY","EXPLICIT_SHARED_WITH_DPS")
            or metadata.get("unknown_spec_ids")!=[]
            or type(ids) is not list or not ids
            or any(type(i) is not int for i in ids)):
            continue
        primary={by_id[i] for i in ids if i in by_id}
        if not primary:continue
        metadata["primary_loot_dps_specs"]=sorted(
            k for k,v in specs.CONTRACTS.items() if v["primary"] in primary)


def _project_user_equipment_compatibility(public, source_rows):
    """Reproject only public choice metadata, never the sealed season DB.

    v167 owns class/armor/primary and known subclass compatibility. Match
    its special choices to the same supported slot inventory exposed to
    the browser, and carry bounded source evidence for explicit diagnostics.
    Keeping this projection outside v167 preserves existing A7 receipts.
    """
    import v169_source_first_representative_stage as representative
    known_primary=set().union(*representative.PRIMARY_STAT_CODES.values())
    import v101_common_representative_equipment as common
    choices=public["choices"]
    visible={row["item_id"] for role in choices
             for row in choices[role]}
    origin={row["item_id"]:row for row in source_rows if row["item_id"] in visible}
    # Installed provisional craft rows must not appear as ordinary specials.
    # The same source marker accepted by the runtime is the menu authority.
    choices["special_effect_gear_candidate"]=[
        r for r in choices["special_effect_gear_candidate"]
        if not common.crafted_only_special_source(origin[r["item_id"]]) or
           common.inherent_crafted_input(origin[r["item_id"]]) is not None]
    forms=public["weapon_forms"]
    # The class/primary/subclass eligibility was already projected by v167.
    # Keep every supported topology candidate, then let the consumer apply
    # the actual selected form's existing slot inventory. No new source read.
    form_choices={spec:list(weapon_contracts.weapon_forms_for_spec(*spec.split("/")))
                  for spec in forms}
    public["weapon_form_choices"]=form_choices
    inventory=public["selected_slot_inventory"]
    for role in ("trinket","special_effect_gear_candidate"):
        for row in choices[role]:
            raw=origin[row["item_id"]]
            codes=raw.get("stat_modifier_codes")
            row["source_primary_codes"]=(sorted(set(codes)&known_primary)
                if type(codes) is list and all(type(x) is int for x in codes)
                else None)
            mask=raw.get("allowed_class_mask")
            row["source_allowed_class_mask"]=mask if type(mask) is int else None
            # Display-only projection of the already installed source; no new
            # acquisition collection, approval or numeric budget dependency.
            source_kinds=raw.get("source_kinds")
            kinds={k for k in source_kinds if type(k) is str} if type(source_kinds) is list else set()
            categories=(("raid",{"raid_journal"}),("mplus",{"mplus_journal"}),
                        ("delve",{"localbots_delve_pool"}),
                        ("crafted",{"crafted_fixed_gear","selectable_stat_craft"}))
            row["acquisition_categories"]=[key for key,origins in categories if kinds&origins]
            if role=="trinket":
                row["source_crafted_equipment"]=bool(
                    {"crafted_fixed_gear","selectable_stat_craft"}.intersection(
                        set(raw.get("source_kinds",[]))|
                        {r.get("source") for r in raw.get("source_evidence",[])}))
            if role=="special_effect_gear_candidate":
                proof=common.inherent_crafted_input(raw)
                if proof is not None:
                    row["inherent_crafted_input"]=dict(proof)
                    if isinstance(raw.get("crafted_set_input"),dict):
                        row["crafted_set_input"]=raw["crafted_set_input"]
                slot=row["inventory_type"]
                allowed_forms={form for form,rules in inventory.items()
                               if any(slot in types for types in rules.values())}
                row["compatible_dps_specs"]=[
                    spec for spec in row["compatible_dps_specs"]
                    if allowed_forms.intersection(form_choices.get(spec,()))]
    for row in choices.get("selectable_stat_craft",[]):
        proof=common.inherent_variable_crafted_input(origin[row["item_id"]])
        if proof is not None:row["inherent_crafted_input"]=dict(proof)
    return public


def _merge_verified_variable_craft_choices(base,candidate,rows):
    """Only attach proof to an exact existing physical craft choice."""
    import v101_common_representative_equipment as common
    approved={r["item_id"] for r in candidate["items"]
              if common.inherent_variable_crafted_input(r) is not None}
    previous={r["item_id"]:r for r in base["choices"].get("selectable_stat_craft",[])}
    out=[]
    for row in rows.get("selectable_stat_craft",[]):
        old=previous.get(row["item_id"])
        if (old is not None and row["item_id"] in approved and
            all(old.get(k)==row.get(k) for k in ("inventory_type","class_id","subclass_id"))):
            out.append({**old,"inherent_crafted_input":dict(row["inherent_crafted_input"])})
    return out


def _static_cache_bytes_equal(stored, requested):
    """Preserve exact cache-alias identity with bounded read memory.

    v106 already hashes the selected cache in chunks for its session key;
    the existing sealed manifest path needs an independent byte comparison
    before it can be reused instead of rewriting an immutable session.
    """
    with pathlib.Path(stored).open("rb") as source, \
         pathlib.Path(requested).open("rb") as candidate:
        return (hashlib.file_digest(source,"sha256").digest()==
                hashlib.file_digest(candidate,"sha256").digest())

def _special_gem_source_display(enc,direct):
    """Display-only description of already classified exact source components.

    Do not resolve coefficients or spell variables into in-game amounts.
    For linked spell gems, only a literal, fully matched source description
    pattern is translated; otherwise retain the verified primary stat and
    explicitly mark the additional description as incomplete.
    """
    primary={3:"민첩성",4:"힘",5:"지능",71:"주능력치",
             72:"힘 또는 민첩성",73:"민첩성 또는 지능",74:"힘 또는 지능"}
    labels=[]
    for typ,arg,amount,coefficient in zip(enc["ench_type"],enc["ench_prop"],
                                         enc["ench_amount"],enc["ench_coeff"]):
        label=(primary.get(arg) if typ==5 else "방어도" if typ==4 and arg==0 else None)
        if label and (amount>0 or coefficient>0) and label not in labels:
            labels.append(label)
    if not labels:return {}
    detail=" 및 ".join(labels)+" 증가"
    linked=direct.get("linked_equip_spell_ids_source_only") or []
    if linked:
        # Translate source text, not effect behavior. The literal percent
        # in the first pattern is retained as written; no coefficient math.
        raw=enc.get("dbc_name","")
        match=re.fullmatch(r"\+\$k1 Primary Stat and \+(\d+(?:\.\d+)?)% critical strike effectiveness per unique Midnight gem color",raw)
        mana=re.fullmatch(r"\+\$k1 Primary Stat and \+\$(\d+)s1% Maximum Mana per unique Midnight gem color",raw)
        if match:
            detail+=" · 장착한 한밤 보석의 서로 다른 색상 하나당 치명타 효과 "+match.group(1)+"% 증가"
        elif mana and int(mana.group(1)) in linked:
            detail+=" · 장착한 한밤 보석의 서로 다른 색상 하나당 최대 마나 증가"
        else:
            detail+=" · 추가 효과 상세 원본 미확인"
    return {"source_effect_display":detail,
            "source_effect_display_basis":"SIMC_EXACT_GEM_ENCHANT_SOURCE_UNSCALED"}


def _special_gem_preparation_rows(rank,*,game_build,simc_revision,target_ilevel):
    """Source names and preferred direct-zero candidates, never runtime admission."""
    if (type(rank) is not dict or rank.get("status")!=
            "PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED"
            or rank.get("game_build")!=game_build
            or rank.get("simc_revision")!=simc_revision
            or not all(type(rank.get(k)) is str and
                re.fullmatch(r"[a-f0-9]{64}",rank[k]) for k in (
                    "v221_stage_receipt_sha256","v230_stage_receipt_sha256",
                    "enchant_source_sha256"))):
        return []
    out=[]
    try:
        # Reproject the same small sealed cohort. An older v832 snapshot
        # need not be rewritten merely to expose the newly supported linked
        # preparation candidates; neither source data nor installed J changes.
        projected=environment_build.enchant_classifier.primary_gem_quality_projection(
            rank["candidate_rows"])
        preferred=set(projected["preferred_rank_item_ids_source_only"])
        for row in rank["candidate_rows"]:
            i=row["item_id"];meta=row["metadata"];enc=row["enchant_source_row"]
            direct=projected["direct_static_CHMV_source_by_item_id"].get(str(i),{})
            vector=direct.get("direct_static_CHMV_vector_source_only")
            linked=bool(direct.get("linked_equip_spell_ids_source_only"))
            if (i not in preferred or type(i) is not int or i<=0
                    or meta["item_id"]!=i or enc["id_gem"]!=i
                    or direct.get("item_id")!=i or direct.get("enchant_id")!=enc["id"]
                    or row["physical_property"]["enchant_id"]!=enc["id"]
                    or (not linked and (
                        direct.get("source_basis")!="EXACT_PRIMARY_OR_ARMOR_COMPONENTS_NO_LINKED_SPELL"
                        or type(vector) is not dict or set(vector)!=set(
                            environment_build.season_budget_contract.STATS)
                        or any(type(v) is not int or v!=0 for v in vector.values())))
                    or not enc["min_ilevel"]<=target_ilevel
                    or (enc["max_ilevel"] and target_ilevel>enc["max_ilevel"])
                    or type(meta["item_name"]) is not str or not meta["item_name"].strip()
                    or type(meta["crafting_quality"]) is not int or meta["crafting_quality"]<=0):
                continue
            out.append({"physical_item_id":i,"source_name":meta["item_name"],
                        "crafting_quality":meta["crafting_quality"],
                        **_special_gem_source_display(enc,direct),
                        **({"selected_static_pair_required":True} if linked else {}),
                        "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
                        "user_selectable":False})
        if len({x["physical_item_id"] for x in out})!=len(out):return []
        return sorted(out,key=lambda x:(x["source_name"],x["physical_item_id"]))
    except (KeyError,TypeError,ValueError):
        return []


def _verified_snapshot_gem_layout_matches(result, *, special_gem_id,
                                          socket_total,representative_spec=None):
    """Reject a verified-budget cache hit for a different SimC gem profile."""
    compilation=(result.get("source_compilation")
                 if type(result) is dict else None)
    layout=(compilation.get("physical_gem_layout_unadmitted")
            if type(compilation) is dict else None)
    if (type(layout) is not dict or
            layout.get("schema")!="v271_user_socket_gem_layout_stage_v1"):
        return False
    ordinary=layout.get("ordinary_gem_ids")
    installed_spec=result.get("verified_socket_profile_spec")
    return (
        weapon_contracts.representative_scope_matches(
            representative_spec,installed_spec)
        and layout.get("status")==
            "PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING"
        and layout.get("special_gem_id")==special_gem_id
        and layout.get("socket_total")==socket_total
        and type(ordinary) is list and socket_total>=4
        and len(ordinary)>=4-int(special_gem_id is not None)
        and len(set(ordinary[:4]))==min(4,len(ordinary))
        and len(ordinary)+int(special_gem_id is not None)==socket_total)



def _v670_sealed_fj_difference_proofs(doc, gem_layout):
    """Fingerprint allowlisted existing source evidence; no hashes leave this process.

    The caller separately verifies original v212/v113 and exact installed SHA.
    These comparisons confer no READY or session admission authority.
    """
    owners=doc.get("trusted_budget_component_source_identities")
    owners=owners if type(owners) is dict else {}
    stage_receipts=doc.get("original_v217_stage_receipts")
    stage_receipts=stage_receipts if type(stage_receipts) is dict else {}
    groups={
        "SIMC_REVISION":doc.get("simc_revision"),
        "G_REFERENCE":(
            doc.get("official_G_reference_track","general"),
            doc.get("official_G"),doc.get("official_effective_G"),
            doc.get("official_G_profile_receipt_sha256")),
        "B_T_ACCOUNTING":(
            doc.get("official_B"),doc.get("official_T"),
            doc.get("manual_final_T_authoritative")),
        "G_SOURCE":owners.get("G"),
        "J_SOURCE":owners.get("J"),
        "F_SOURCE":owners.get("F"),
        "O_SOURCE":owners.get("O"),
        "F_NATIVE_PROOF":doc.get("official_F_physical_source"),
        "O_FIXED_VECTOR":doc.get("official_O"),
        "SOURCE_CATALOG":(
            doc.get("source_catalog_manifest_sha256"),
            doc.get("source_catalog_artifact_sha256")),
        "SOURCE_STAGES":(
            doc.get("staged_source_environment_sha256"),
            doc.get("original_v216_preflight_sha256"),
            doc.get("original_v217_stage_receipts")),
        # v671: decompose the sole observed collision class without
        # comparing source values by eye or choosing a manifest by order.
        "STAGED_SOURCE_MANIFEST":doc.get("staged_source_environment_sha256"),
        "V216_PREFLIGHT_SEAL":doc.get("original_v216_preflight_sha256"),
        "V217_V191_RECEIPT":stage_receipts.get("v191_stage"),
        "V217_V211_RECEIPT":stage_receipts.get("v211_stage"),
        "V217_V213_RECEIPT":stage_receipts.get("v213_stage"),
        "V217_OTHER_RECEIPTS":{
            key:value for key,value in stage_receipts.items()
            if key not in ("v191_stage","v211_stage","v213_stage")},
        "TRUSTED_BUDGET_EVIDENCE":doc.get("trusted_budget_evidence_sha256"),
        "V222_BUDGET_OWNER":doc.get("v222_reconciled_budget"),
        "POLICY_A_OPTIONS":(
            doc.get("original_v196_prepared_options_sha256"),
            doc.get("published_verified_options"),
            doc.get("optional_quality_pending_item_ids"),
            doc.get("optional_other_proof_pending_by_id")),
        "DK_OPTIONAL_MODULE":doc.get("verified_DK_runeforges"),
        "GEM_LAYOUT_PROOF":gem_layout}
    return {name:hashlib.sha256(json.dumps(value,sort_keys=True,
        ensure_ascii=True,separators=(",",":")).encode("utf8")).hexdigest()
        for name,value in groups.items()}


def _v670_colliding_fj_diagnostics(proofs):
    """Describe differences without exposing installed SHA, paths or source data."""
    buckets={}
    for physical,proof in proofs:
        buckets.setdefault(physical,[]).append(proof)
    reports=[]
    for physical,entries in sorted(buckets.items()):
        if len(entries)<2:
            continue
        differences=sorted(name for name in entries[0]
                           if len({entry[name] for entry in entries})>1)
        if not differences:
            differences=["OTHER_SEALED_IDENTITY"]
        flask_id,quality,F,J,sockets,gem_ids=physical
        reports.append({
            "flask_item_id":flask_id,"flask_quality":quality,
            "F":F,"J":J,"socket_total":sockets,
            "ordinary_gem_item_ids":list(gem_ids),
            "installed_count":len(entries),
            "difference_codes":differences})
    return reports


def _v675_runtime_input_field_digests(snapshot_clean):
    """Hash *every* sealed runtime field under fixed, non-secret UI codes.

    The original v212/v113 stages have already been independently checked by
    the caller. No raw fields, paths or hash values are returned to the UI.
    An unknown/new field is included in OTHER_* so it remains fail-closed.
    """
    if type(snapshot_clean) is not dict:
        return None
    runtime=snapshot_clean.get("environment_result")
    if type(runtime) is not dict:
        return None
    compilation=runtime.get("source_compilation")
    if type(compilation) is not dict:
        return None
    keys={
        "snapshot":(
            ("SNAPSHOT_SCHEMA","schema"),
            ("SNAPSHOT_CATALOG","source_catalog_artifact_sha256")),
        "runtime":(
            ("RUNTIME_ENTRY","normal_build_entry"),
            ("RUNTIME_READY","zero_history_build"),
            ("RUNTIME_REPRESENTATIVE","fresh_one_spec_simc_representative"),
            ("RUNTIME_ORDINARY_GEAR","fresh_ordinary_gear"),
            ("RUNTIME_TIER_BRIDGE","fresh_tier_simc_candidate_bridge"),
            ("RUNTIME_PINNED_ITEM_SOURCE","fresh_lazy_full_pinned_simc_item_source"),
            ("RUNTIME_GAME_BUILD","expected_game_build"),
            ("RUNTIME_PERMANENT_ENCHANT","fresh_permanent_enchant_item_source"),
            ("RUNTIME_TARGET_ILEVEL","verified_target_ilevel"),
            ("RUNTIME_OIL_IDS","verified_oil_item_ids_by_hand")),
        "compilation":(
            ("COMPILATION_STATUS","status"),
            ("COMPILATION_SOURCE_CATALOG_PATH","source_catalog_path"),
            ("COMPILATION_STAGE_ROOT","stage_root"),
            ("COMPILATION_SIMC_REVISION","simc_revision"),
            ("COMPILATION_TIER_SOURCE_PATHS","v191_original_gear_tier_source_paths"),
            ("COMPILATION_V098_PROFILE","v098_source_only_profile_inputs_unadmitted"),
            ("COMPILATION_GEM_LAYOUT","physical_gem_layout_unadmitted"),
            ("COMPILATION_GEM_BUDGET","physical_gem_J_arithmetic_unadmitted"),
            ("COMPILATION_GEM_ITEM_RELATION","selected_v221_gem_item_relation_unadmitted"))
    }
    holders={"snapshot":snapshot_clean,"runtime":runtime,
             "compilation":compilation}
    result={}
    for group,owner in holders.items():
        fields=keys[group]
        for code,name in fields:
            # Missing differs from a present explicit null; missing is
            # never silently treated as zero or an approved default.
            present=name in owner
            comparison={"present":present,
                        "value":owner[name] if present else None}
            result[code]=stage_engine.digest(
                stage_engine.canonical(comparison).encode("utf8"))
        known={field for _,field in fields}
        if group=="snapshot":
            known.add("environment_result")
        elif group=="runtime":
            known.add("source_compilation")
        other={k:v for k,v in owner.items() if k not in known}
        result["OTHER_"+group.upper()+"_FIELDS"]=stage_engine.digest(
            stage_engine.canonical(other).encode("utf8"))
    return result


def _verified_saved_profile_snapshot(docs, installed, snapshot, *, candidate_bytes=None):
    """Read the exact v113 profile after original v212 install verification.

    Return the already authenticated bytes' decoded payload, not an
    equivalence digest. No new stage, cache, or live-season assertion.
    """
    try:
        digest=installed["manifest_sha256"]
        if (docs.is_symlink() or docs.parent.is_symlink() or
                not re.fullmatch(r"[a-f0-9]{64}",digest)):
            return None
        if (snapshot.is_symlink() or not snapshot.is_file() or
                snapshot.stat().st_size>8_000_000 or
                snapshot!=docs/("v113_profile_"+digest[:20]+".json")):
            return None
        # A source-only locator may already have read these bounded bytes.
        # They are still untrusted until the original identity and stage
        # verify below (including the actual on-disk output hash).
        raw=snapshot.read_bytes() if candidate_bytes is None else candidate_bytes
        if type(raw) is not bytes or not 0<len(raw)<=8_000_000:
            return None
        snap=json.loads(raw.decode("utf8"))
        if (type(snap) is not dict or
                snap.get("schema")!=
                    "v113_verified_v212_profile_source_snapshot_v1" or
                snap.get("installed_manifest_sha256")!=digest or
                snap.get("source_catalog_artifact_sha256")!=
                    installed.get("source_catalog_artifact_sha256") or
                raw!=(stage_engine.canonical(snap)+"\n").encode("utf8")):
            return None
        stage_engine.verify_stage(
            root=docs.parent,
            stage_id="fresh-v113-profile-"+digest[:20],
            stage_version="v113-fresh-v212-profile-snapshot-1",
            inputs={"installed_manifest_sha256":digest,
                    "source_catalog_artifact_sha256":
                        installed["source_catalog_artifact_sha256"],
                    "snapshot_sha256":stage_engine.digest(raw)},
            outputs={"snapshot":"fresh_source/"+snapshot.name})
        runtime=snap.get("environment_result")
        compilation=runtime.get("source_compilation") if type(runtime) is dict else None
        linked=(compilation.get("verified_environment_install")
                if type(compilation) is dict else None)
        if (type(compilation) is not dict or type(linked) is not dict or
                compilation.get("preflight_sha256")!=
                    installed.get("original_v216_preflight_sha256") or
                linked.get("manifest_sha256")!=digest):
            return None
        return snap
    except (ValueError,TypeError,KeyError,UnicodeError,OSError,
            stage_engine.StageExecutionBlocked,
            environment_manifest.EnvironmentBlocked):
        return None


def _common_preparation_extension_contract(docs,installed,snapshot):
    """One optional metadata extension to an exact immutable v113 snapshot."""
    key=installed["manifest_sha256"]
    relative="fresh_source/v113_common_sources_"+key[:20]+".json"
    sid="fresh-v113-common-sources-"+key[:20]
    identity={"installed_manifest_sha256":key,
              "source_catalog_artifact_sha256":installed["source_catalog_artifact_sha256"],
              "original_profile_snapshot_sha256":stage_engine.digest(
                  (stage_engine.canonical(snapshot)+"\n").encode("utf8"))}
    return sid,relative,identity


def _common_preparation_context_matches(context,installed):
    return (type(context) is dict and context.get("schema")==
            "v216_common_preparation_source_references_v1" and
            context.get("game_build")==installed["game_build"] and
            context.get("simc_revision")==installed["simc_revision"] and
            context.get("catalog_artifact_sha256")==installed["source_catalog_artifact_sha256"] and
            type(context.get("sources")) is dict)


def _read_common_preparation_extension(docs,installed,snapshot):
    """Read only sealed optional metadata linked to the original snapshot.

    Caller has authenticated v212 and the exact v113 snapshot. v216 still
    verifies all source owners before use. This is not a new budget owner.
    """
    try:
        sid,relative,identity=_common_preparation_extension_contract(docs,installed,snapshot)
        path=docs.parent/relative
        if path.is_symlink() or not path.is_file() or path.stat().st_size>2_100_000:return None
        raw=path.read_bytes()
        payload=json.loads(raw)
        context=payload.get("common_preparation_sources")
        if (payload!={"schema":"v113_common_preparation_metadata_extension_v1",
                     **identity,"common_preparation_sources":context}
                or raw!=(stage_engine.canonical(payload)+"\n").encode("utf8")
                or not _common_preparation_context_matches(context,installed)):
            return None
        stage_engine.verify_stage(root=docs.parent,stage_id=sid,
            stage_version="v113-common-preparation-metadata-1",
            inputs={**identity,"metadata_sha256":stage_engine.digest(raw)},
            outputs={"metadata":relative})
        return context
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return None


def _persist_common_preparation_extension(docs,installed,snapshot,context):
    """Preserve old profile bytes; attach only freshly prepared source locators.

    No legacy-path guessing or provider/Native invocation. An existing
    valid extension is immutable; incomplete/corrupt optional metadata
    never blocks the original profile or overwrites its proof.
    """
    if not _common_preparation_context_matches(context,installed):return False
    try:
        if _read_common_preparation_extension(docs,installed,snapshot) is not None:return True
        sid,relative,identity=_common_preparation_extension_contract(docs,installed,snapshot)
        payload={"schema":"v113_common_preparation_metadata_extension_v1",
                 **identity,"common_preparation_sources":context}
        raw=(stage_engine.canonical(payload)+"\n").encode("utf8")
        if len(raw)>2_100_000:return False
        path=docs.parent/relative
        def emit():
            if path.exists() or path.is_symlink():
                raise environment_manifest.EnvironmentBlocked("WEB_COMMON_METADATA_ALREADY_EXISTS")
            path.write_bytes(raw)
        stage_engine.execute_stage(root=docs.parent,stage_id=sid,
            stage_version="v113-common-preparation-metadata-1",
            inputs={**identity,"metadata_sha256":stage_engine.digest(raw)},
            outputs={"metadata":relative},execute=emit,
            validate=lambda files:files["metadata"].read_bytes()==raw)
        return True
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return False


def _verified_common_preparation_sources(root,reference,request):
    """Authenticate the existing v212/v113 source metadata, not old user state."""
    try:
        owner=reference.get("owner")
        source_only=owner is None
        anchor=(reference["source_anchor"] if source_only else {
            "game_build":owner["component"]["game_build"],
            "source_catalog_artifact_sha256":owner["source_catalog_artifact_sha256"]})
        build=anchor["game_build"]
        docs=pathlib.Path(root)/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        if docs.is_symlink() or docs.parent.is_symlink() or not docs.is_dir():return None
        for snap_path in sorted(docs.glob("v113_profile_*.json")):
            if (snap_path.is_symlink() or not snap_path.is_file() or
                    snap_path.stat().st_size>8_000_000):continue
            try:
                preview=json.loads(snap_path.read_text("utf8"))
                context=(preview.get("environment_result") or {}).get("common_preparation_sources")
                key=preview.get("installed_manifest_sha256")
                if (type(key) is not str or not re.fullmatch(r"[a-f0-9]{64}",key)
                        or preview.get("source_catalog_artifact_sha256")!=anchor["source_catalog_artifact_sha256"]):
                    continue
                # Source locators are independent of G, even if an exact
                # current G owner is also known. Authenticate the original
                # source snapshot at its original level and never copy G here.
                level=(preview.get("environment_result") or {}).get("verified_target_ilevel")
                # Legacy snapshots without embedded metadata only need
                # authentication if their exact optional extension exists.
                extension=docs/("v113_common_sources_"+key[:20]+".json")
                if type(context) is not dict and not extension.is_file():continue
                if level is None:
                    # Older sealed profiles may omit the level. Discover
                    # the original install's level, never the new request's.
                    # This is only a locator; the exact owner below still
                    # authenticates the receipt and original profile bytes.
                    path=docs/("v212_installed_"+key[:20]+".json")
                    if path.is_symlink() or not path.is_file():continue
                    receipt,_=environment_manifest.read_json(
                        path,environment_build.MAX_RECEIPT_BYTES)
                    if (receipt.get("manifest_sha256")!=key or
                            receipt.get("game_build")!=build):continue
                    level=receipt.get("target_ilevel")
                if type(level) is not int or not 1<=level<=1000:continue
                verified=environment_build.find_verified_installed_season_environment(
                    root,level,expected_game_build=build,
                    expected_installed_manifest_sha256=key,exact_catalog_documents=True)
                if verified is None:continue
                installed,_=verified
                if (installed.get("source_catalog_artifact_sha256")!=anchor["source_catalog_artifact_sha256"]
                        or installed.get("simc_revision")!=reference["revision"]):continue
                snap=_verified_saved_profile_snapshot(docs,installed,snap_path)
                if snap is None:continue
                context=snap["environment_result"].get("common_preparation_sources")
                if _common_preparation_context_matches(context,installed):return context
                context=_read_common_preparation_extension(docs,installed,snap)
                if context is not None:return context
            except (OSError,ValueError,TypeError,KeyError,AttributeError):continue
    except (OSError,ValueError,TypeError,KeyError,AttributeError):pass
    return None


def _verified_runtime_inputs_snapshot(docs, installed, snapshot, *,
                                      verified_profile=None):
    """Return the same verified staged source and decoded profile bytes.

    Called only after exact original v216/v212 installed receipt verification.
    Retain both original stage checks; no equivalence comparison, cache,
    or second unverified snapshot read is needed for a single installation.
    """
    try:
        if (type(installed) is not dict or
                docs.is_symlink() or not docs.is_dir() or
                docs.parent.is_symlink() or not docs.parent.is_dir()):
            return None
        digest=installed["manifest_sha256"]
        staged_sha=installed["staged_source_environment_sha256"]
        if not (re.fullmatch(r"[a-f0-9]{64}",digest) and
                re.fullmatch(r"[a-f0-9]{64}",staged_sha)):
            return None
        stage_path=docs/("v212_environment_"+staged_sha[:20]+".json")
        if (stage_path.is_symlink() or not stage_path.is_file() or
                stage_path.stat().st_size>environment_build.MAX_RECEIPT_BYTES):
            return None
        stage_doc,_=environment_manifest.read_json(
            stage_path,environment_build.MAX_RECEIPT_BYTES)
        environment_manifest.verify_fresh_source_environment(stage_doc)
        if (stage_doc.get("manifest_sha256")!=staged_sha or
                stage_doc.get("original_v216_preflight_sha256")!=
                    installed.get("original_v216_preflight_sha256") or
                stage_doc.get("original_v217_stage_receipts")!=
                    installed.get("original_v217_stage_receipts") or
                stage_doc.get("game_build")!=installed.get("game_build") or
                stage_doc.get("target_ilevel")!=installed.get("target_ilevel") or
                stage_doc.get("source_catalog_artifact_sha256")!=
                    installed.get("source_catalog_artifact_sha256")):
            return None
        stage_engine.verify_stage(
            root=docs.parent,
            stage_id="fresh-v212-environment-"+staged_sha[:20],
            stage_version="v212-fresh-source-environment-1",
            inputs={"manifest_sha256":staged_sha,
                    "v216_preflight_sha256":
                        stage_doc["original_v216_preflight_sha256"]},
            outputs={"environment":"fresh_source/"+stage_path.name})
        # Only an internal caller that has already authenticated these
        # exact profile bytes in THIS lookup may supply the decoded snapshot.
        # The source-stage seal still needs its original independent check.
        snap=(_verified_saved_profile_snapshot(docs,installed,snapshot)
              if verified_profile is None else verified_profile)
        if (type(snap) is not dict or
                snap.get("installed_manifest_sha256")!=digest or
                snap.get("source_catalog_artifact_sha256")!=
                    installed.get("source_catalog_artifact_sha256")):
            return None
        return stage_doc,snap
    except (ValueError,TypeError,KeyError,UnicodeError,OSError,
            stage_engine.StageExecutionBlocked,
            environment_manifest.EnvironmentBlocked):
        return None


def _v672_verified_runtime_inputs_digest(docs, installed, snapshot, *,
                                        return_component_digests=False,
                                        verified_profile=None):
    """Historical equivalence diagnostic; not single-install admission."""
    verified=(_verified_runtime_inputs_snapshot(docs,installed,snapshot)
              if verified_profile is None else
              _verified_runtime_inputs_snapshot(docs,installed,snapshot,
                  verified_profile=verified_profile))
    if verified is None:
        return None
    stage_doc,snap=verified
    try:
        runtime=snap["environment_result"]
        compilation=runtime["source_compilation"]
        # Compare all other sealed fields without reinterpreting values.
        # Only two preflight-derived *non-executable* status lists may
        # differ after two independent READY installations have each passed
        # original stage+profile verification. Keep all numeric, Policy A,
        # source owner, code and profile inputs in the comparison.
        # Unqualified v216 source stages remain NOT INSTALLED and cannot
        # authorize a selection on their own.
        stage_clean={k:v for k,v in stage_doc.items()
                     if k not in ("manifest_sha256",
                                  "original_v216_preflight_sha256",
                                  "pending_core_requirements",
                                  "optional_item_missing")}
        installed_clean={k:v for k,v in installed.items()
                         if k not in ("manifest_sha256",
                                      "staged_source_environment_sha256",
                                      "original_v216_preflight_sha256")}
        runtime_clean={k:v for k,v in runtime.items()
                       # Common preparation locators are not inputs to an
                       # already installed exact runtime.
                       if k not in ("source_compilation","common_preparation_sources")}
        runtime_clean["source_compilation"]={
            k:v for k,v in compilation.items()
            if k not in ("preflight_sha256","verified_environment_install")}
        snapshot_clean={k:v for k,v in snap.items()
                        if k not in ("installed_manifest_sha256",
                                     "environment_result")}
        snapshot_clean["environment_result"]=runtime_clean
        compared={"installed":installed_clean,"source_stage":stage_clean,
                  "runtime_snapshot":snapshot_clean}
        # Separate hashes remain internal; only fixed reason codes may be
        # exposed to the browser. Never leak receipt hashes/source values.
        if return_component_digests:
            hashes={key:stage_engine.digest(
                stage_engine.canonical(value).encode("utf8"))
                for key,value in compared.items()}
            hashes["runtime_fields"]=_v675_runtime_input_field_digests(
                snapshot_clean)
            if hashes["runtime_fields"] is None:
                return None
            return hashes
        return stage_engine.digest(stage_engine.canonical(compared).encode("utf8"))
    except (ValueError,TypeError,KeyError,UnicodeError,OSError,
            stage_engine.StageExecutionBlocked,
            environment_manifest.EnvironmentBlocked):
        return None



def _flask_preparation_rows(compilation):
    """Names from the authenticated v113 snapshot's original v281 worklist.
    This is user intent only, not F ownership, quality or runtime admission.
    """
    plan=(compilation or {}).get("automatic_F_O_measurement_candidates_unadmitted")
    if (type(plan) is not dict or plan.get("schema")!=
            "v281_source_selected_physical_measurement_plan_v1" or
            plan.get("status")!="MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED" or
            plan.get("source_only") is not True or plan.get("user_selectable") is not False):
        return []
    rows=plan.get("flask")
    if type(rows) is not list or len(rows)>128:return []
    out=[]
    for row in rows:
        if type(row) is not dict:continue
        item_id,token,quality=(row.get("physical_item_id"),
            row.get("simc_input_token"),row.get("crafting_quality"))
        if (row.get("kind")!="flask" or row.get("selected_hand") is not None or
                row.get("user_selectable") is not False or
                type(item_id) is not int or item_id<=0 or
                type(quality) is not int or quality<0 or
                type(token) is not str or not re.fullmatch(r"[a-z0-9_]{1,90}",token) or
                not all(type(row.get(k)) is str and re.fullmatch(r"[a-f0-9]{64}",row[k])
                        for k in ("source_candidate_sha256","source_stage_receipt_sha256"))):
            continue
        out.append({"physical_item_id":item_id,"simc_input_token":token,
                    "crafting_quality":quality,
                    "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
                    "user_selectable":False})
    if len({r["physical_item_id"] for r in out})!=len(out):return []
    return out


def _flask_preparation_from_sealed_sources(stage_root, game_build):
    """Browse original v281/v284 source independently of any v113 install.

    Read only the bounded sealed candidate and the existing exact worklist
    owner. No new collection, Native, quality admission, snapshot rewrite
    or F/B/T authority. Both historical stage names can exist; disagreement
    is withheld rather than resolved by timestamp or filename preference.
    """
    relation=environment_build.consumable_simc_relation
    root=pathlib.Path(stage_root)
    rows={}; conflicts=set(); use_scopes={}; baseline_candidates=[]
    if not root.is_dir() or root.is_symlink():return rows,conflicts,None
    for stage_id,version,relative in (
            ("fresh-consumable-simc-spell-effect-source-other",
             "v281-real-other-consumables-v2",
             "source/v284_simc_consumable_relations.json"),
            ("fresh-consumable-simc-spell-effect-source",
             "v281-same-build-db2-simc-source-join-v1",
             relation.OUT["candidate"])):
        path=root/".stage_receipts"/(stage_id+".json")
        if path.is_symlink() or not path.is_file():continue
        try:
            receipt=stage_engine._read_receipt(path)
            if (receipt.get("status")!="COMPLETE" or
                    receipt.get("stage_id")!=stage_id or
                    receipt.get("stage_version")!=version or
                    receipt.get("output_paths",{}).get("candidate")!=relative):
                continue
            locator={"candidate_path":str(root/relative),
                     "source_stage":{**receipt,"status":"REUSED_VERIFIED"}}
            # The pinned revision is inside the already sealed candidate,
            # not the currently selected executable or a guessed revision.
            source,_,_=oil_preparation._verified_candidate(
                root.resolve(),locator,"FLASK")
            origin=source.get("source") or {}
            rev=origin.get("simc_revision")
            if origin.get("wago_snapshot_build")!=game_build:continue
            plan=relation.plan_physical_native_measurements(
                stage_root=root,relation=locator,build=game_build,
                simc_revision=rev)
            conflicts.update(plan.get("ambiguous_flask_token_item_ids_source_only",[]))
            names={item["item_id"]:item.get("name_enUS") for item in source["items"]
                   if type(item) is dict and type(item.get("item_id")) is int}
            scopes={r["physical_item_id"]:r.get("flask_use_source_scope")
                    for r in plan["flask"]}
            # Same already authenticated worklist and canonical representative
            # F policy as the ordinary automatic environment Build. This is
            # a physical preparation preference, NOT a spec DPS default.
            baseline=environment_build._auto_default_F_from_sealed_v281_worklist(plan)
            choice=baseline.get("selected_physical_items_unadmitted")
            candidate=None
            if choice is not None:
                i=choice["flask_item_id"]
                candidate=(i,baseline["selected_source_token"],
                           baseline["selected_source_quality"],scopes.get(i))
            for row in _flask_preparation_rows(
                    {"automatic_F_O_measurement_candidates_unadmitted":plan}):
                i=row["physical_item_id"]
                old=rows.get(i)
                if old is not None and (any(old[k]!=row[k] for k in
                        ("simc_input_token","crafting_quality")) or
                        use_scopes[i]!=scopes[i]):
                    conflicts.add(i)
                else:
                    use_scopes[i]=scopes[i]
                    name=names.get(i)
                    rows[i]={**row,**({"source_name":name}
                        if type(name) is str and name.strip() else {})}
            baseline_candidates.append(candidate)
        except (OSError,ValueError,KeyError,TypeError,
                stage_engine.StageExecutionBlocked):
            continue
    tokens={}
    for i,row in rows.items():tokens.setdefault(row["simc_input_token"],set()).add(i)
    conflicts.update(i for ids in tokens.values() if len(ids)>1 for i in ids)
    valid={i:row for i,row in rows.items() if i not in conflicts}
    # All readable authenticated cohorts must agree, including the use
    # scope. No newest-file preference and no F number from old installs.
    default=None
    if baseline_candidates and baseline_candidates[0] is not None and all(
            candidate==baseline_candidates[0] for candidate in baseline_candidates):
        i,token,quality,_=baseline_candidates[0]
        row=valid.get(i)
        if row is not None and (row["simc_input_token"],row["crafting_quality"])==(token,quality):
            default=i
    return valid,conflicts,default


def _annotate_equivalent_installed_layouts(result, verified, docs):
    """Compare ONLY duplicate gameplay layouts using the existing v672 proof.

    A matching F/J total is not equivalence. All independently admitted
    candidates must have identical sealed runtime-input comparison digests.
    Return an already-known SHA as a group label, never the comparison hash.
    A missing or conflicting proof is not permission to choose a receipt.
    """
    groups={}
    for row in result["verified_gem_installs"]:
        key=(row["flask_item_id"],row["socket_total"],row["special_gem_id"],
             row["reference_G_track"],row.get("socket_profile_spec"),
             tuple(sorted(row["selected_oil_item_ids_by_hand"].items())))
        groups.setdefault(key,[]).append(row)
    annotations={}
    for rows in groups.values():
        if len(rows)<2:continue
        shas=[r["installed_manifest_sha256"] for r in rows]
        digests=[_v672_verified_runtime_inputs_digest(
            docs,*verified[sha]) if sha in verified else None for sha in shas]
        if len(set(shas))==len(shas) and all(digests) and len(set(digests))==1:
            # Stable representative only AFTER equivalence; UI prefers
            # its already active exact SHA within this proven cohort.
            annotation={"automatic_reuse_group":min(shas)}
        else:
            annotation={"automatic_reuse_status":
                "RUNTIME_INPUT_PROOF_UNAVAILABLE" if not all(digests) else
                "DIFFERENT_VERIFIED_RUNTIME_INPUTS"}
        for sha in shas:annotations[sha]=annotation
    projections=[result["verified_gem_installs"],result["verified_base_flask_installs"]]
    projections.extend(item["verified_variants"] for item in result["items"])
    for rows in projections:
        for row in rows:
            row.update(annotations.get(row["installed_manifest_sha256"],{}))


def _resolve_unqualified_installed_layout(root, build, level, track, sockets, *,
                                         selected_flask_item_id=None,
                                         selected_oils=None, special_gem_id=None,
                                         representative_spec=None):
    """Resolve ordinary ambiguity or an explicitly selected F/J/O layout.

    Resolve the actual requested layout, not the newest receipt. Every
    relevant v212 candidate must have an authenticated v113 profile;
    compare the complete existing v672 runtime proof for duplicate intent.
    Return an exact original v216 result, or a bounded non-secret reason.
    No source edits, additional admission gate, Native or network.
    """
    selected_variant=selected_flask_item_id is not None
    oils=selected_oils or {}
    docs=root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
    def unresolved(reason, fields=()):
        return None,{"status":reason,"difference_codes":list(fields)}
    if docs.is_symlink() or docs.parent.is_symlink():
        return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
    if not docs.is_dir():
        return unresolved("NO_REQUESTED_LAYOUT" if selected_variant else
                          "INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
    matching=[]
    authenticated_count=0
    # Keep at most the first matched decoded profile until a duplicate
    # exists. Thereafter retain only the comparison digests, not a growing
    # list of multi-MB profiles or a cross-request cache.
    first_profile=None
    proof=[]
    distinct_flasks=False
    for path in docs.glob("v212_installed_*.json"):
        if (path.is_symlink() or not path.is_file() or
                re.fullmatch(r"v212_installed_[a-f0-9]{20}\.json",path.name) is None):
            continue
        try:
            if path.stat().st_size>environment_build.MAX_RECEIPT_BYTES:continue
            try:
                preview,_=environment_manifest.read_json(
                    path,environment_build.MAX_RECEIPT_BYTES)
            except (OSError,ValueError,TypeError,KeyError,
                    environment_manifest.EnvironmentBlocked):
                # An unreadable historical locator cannot identify the
                # explicit requested F/J/O. It is not an exact pinned
                # install, and cannot authorize any data. Continue looking
                # for a fully authenticated match; ordinary ambiguous
                # default resolution retains its conservative behavior.
                if selected_variant:
                    continue
                raise
            if type(preview) is not dict:
                if selected_variant:
                    continue
                return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            key=preview.get("manifest_sha256")
            if (type(key) is not str or not re.fullmatch(r"[a-f0-9]{64}",key)
                    or path.name!="v212_installed_"+key[:20]+".json"
                    or preview.get("game_build")!=build
                    or preview.get("target_ilevel")!=level
                    or preview.get("official_G_reference_track","general")!=track):
                continue
            # Explicit F/O is a locator filter only; a selected candidate
            # must still pass original v216 authentication of all linked bytes.
            if selected_variant:
                preview_f=preview.get("official_F_physical_source")
                preview_o=preview.get("official_O_physical_source")
                if (type(preview_f) is not dict or
                        preview_f.get("physical_item_id")!=selected_flask_item_id or
                        (preview_o.get("selected_oil_item_ids_by_hand",{})
                         if type(preview_o) is dict else {})!=oils):
                    continue
                # Like F/O and build/level above, explicit J is only a
                # negative locator filter. Never authenticate a different
                # socket layout's catalog/stages just to discard it.
                # Legacy/unknown J cannot establish a mismatch: it still
                # takes the original verified manifest + snapshot path.
                preview_j=environment_manifest.installed_J_layout_scope(preview)
                if type(preview_j) is dict:
                    count=preview_j.get("socket_total")
                    gem=preview_j.get("special_gem_id")
                    spec=preview_j.get("representative_spec")
                    if (type(count) is int and 4<=count<=64 and
                            (gem is None or (type(gem) is int and gem>0)) and
                            (spec is None or type(spec) is str) and
                            (count!=sockets or gem!=special_gem_id or
                             not weapon_contracts.representative_scope_matches(
                                 representative_spec,spec))):
                        continue
            matched=environment_build.find_verified_installed_season_environment(
                root,level,expected_game_build=build,
                expected_installed_manifest_sha256=key,exact_catalog_documents=True)
            if matched is None:continue
            doc,_=matched
            if (doc.get("manifest_sha256")!=key or doc.get("game_build")!=build
                    or doc.get("target_ilevel")!=level
                    or doc.get("official_G_reference_track","general")!=track):
                return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            oil=doc.get("official_O_physical_source")
            actual_oils=(oil.get("selected_oil_item_ids_by_hand",{})
                         if type(oil) is dict else {})
            if actual_oils!=oils:continue
            flask=doc.get("official_F_physical_source")
            if selected_variant and (type(flask) is not dict or
                    flask.get("physical_item_id")!=selected_flask_item_id):
                continue
            authenticated_count+=1
            # v212 already verified this optional exact J source. A
            # different physical layout cannot compete for the requested
            # ordinary sockets, even if its v113 snapshot is unavailable.
            physical_J=environment_manifest.installed_J_layout_scope(doc)
            if (type(physical_J) is dict and
                    (physical_J.get("socket_total")!=sockets or
                     physical_J.get("special_gem_id")!=special_gem_id or
                     not weapon_contracts.representative_scope_matches(
                         representative_spec,physical_J.get("representative_spec")))):
                continue
            snapshot=docs/("v113_profile_"+key[:20]+".json")
            profile=_verified_saved_profile_snapshot(docs,doc,snapshot)
            if profile is None:
                return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            runtime=profile["environment_result"]
            compilation=runtime["source_compilation"]
            layout=compilation.get("physical_gem_layout_unadmitted")
            if (type(layout) is not dict or
                    not _verified_snapshot_gem_layout_matches(runtime,
                        special_gem_id=layout.get("special_gem_id"),
                        socket_total=layout.get("socket_total"),
                        representative_spec=runtime.get("verified_socket_profile_spec"))):
                return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            if not _verified_snapshot_gem_layout_matches(runtime,
                    special_gem_id=special_gem_id,socket_total=sockets,
                    representative_spec=representative_spec):
                # Independently authenticated different socket intent.
                continue
            flask=doc.get("official_F_physical_source")
            if type(flask) is not dict or type(flask.get("physical_item_id")) is not int:
                return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            flask_id=flask["physical_item_id"]
            if not matching:
                first_profile=profile
            elif flask_id!=matching[0][3]:
                # Different physical F is a user choice, not equivalence.
                distinct_flasks=True
                first_profile=None
                proof.clear()
            elif not distinct_flasks:
                if len(matching)==1:
                    _,first_doc,first_path,_=matching[0]
                    proof.append(_v672_verified_runtime_inputs_digest(
                        docs,first_doc,first_path,return_component_digests=True,
                        verified_profile=first_profile))
                    first_profile=None
                proof.append(_v672_verified_runtime_inputs_digest(
                    docs,doc,snapshot,return_component_digests=True,
                    verified_profile=profile))
            matching.append((key,doc,snapshot,flask_id))
        except (OSError,ValueError,TypeError,KeyError,
                stage_engine.StageExecutionBlocked,
                environment_manifest.EnvironmentBlocked,
                environment_build.EnvironmentBuildBlocked):
            return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
    if not selected_variant and authenticated_count<2:
        return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
    if not matching:
        return unresolved("NO_REQUESTED_LAYOUT")
    if distinct_flasks:
        return unresolved("DISTINCT_FLASK_CHOICES")
    if len(matching)>1:
        if len(proof)!=len(matching) or any(p is None for p in proof):
            return unresolved("RUNTIME_INPUT_PROOF_UNAVAILABLE")
        if any(p!=proof[0] for p in proof[1:]):
            fields=sorted(k.upper() for k in ("installed","source_stage","runtime_snapshot")
                          if any(p.get(k)!=proof[0].get(k) for p in proof[1:]))
            runtime_fields=proof[0].get("runtime_fields",{})
            fields.extend(sorted(k for k,v in runtime_fields.items()
                                 if any(p.get("runtime_fields",{}).get(k)!=v for p in proof[1:])))
            return unresolved("DIFFERENT_VERIFIED_RUNTIME_INPUTS",fields)
    # A deterministic SHA is used only after full equivalence or after
    # authenticated layout filtering leaves exactly one physical variant.
    key=min(row[0] for row in matching)
    found=environment_build.find_verified_installed_season_environment(
        root,level,expected_game_build=build,selected_oil_item_ids_by_hand=oils,
        expected_installed_manifest_sha256=key,required_reference_G_track=track)
    if found is None or found.get("installed_manifest_sha256")!=key:
        return unresolved("INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
    return found,{"status":("EQUIVALENT_RUNTIME_INPUTS" if len(matching)>1 else
                           "UNIQUE_REQUESTED_LAYOUT"),
                  "matched_install_count":len(matching),
                  "difference_codes":[]}


def _v677_verified_existing_budget(jobs, *, game_build, target_ilevel,
                                  installed_manifest_sha256,
                                  selected_flask_item_id,
                                  required_reference_G_track,
                                  failure_stage=None):
    """Read-only budget from ONE independently admitted v212/v113 install.

    No new season build, Wago fetch, SimC/native process, cache write,
    user-profile mutation, or cross-installation equality requirement.
    Return values are evidence for this exact *historical build*, never a
    claim of current KR Retail compatibility or DPS optimization success.
    """
    # Stages name the first failing existing check without disclosing source
    # paths or creating any new certification requirement.
    def check(name):
        if failure_stage is not None:
            failure_stage[:] = [name]

    check("SCOPE_INPUT")
    if (type(game_build) is not str or
            re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
            type(target_ilevel) is not int or not 1<=target_ilevel<=1000 or
            type(installed_manifest_sha256) is not str or
            re.fullmatch(r"[a-f0-9]{64}",installed_manifest_sha256) is None or
            type(selected_flask_item_id) is not int or
            not 1<=selected_flask_item_id<=999999999 or
            required_reference_G_track not in ("general","fury_dual_2h")):
        return None
    check("INSTALLED_SOURCE_DIRECTORY")
    docs=(jobs.root/"_fresh_season_sources"/
          ("wago_"+game_build)/"fresh_source")
    if (docs.is_symlink() or not docs.is_dir() or
            docs.parent.is_symlink()):
        return None
    with jobs.season_source_lock:
        check("INSTALLED_ENVIRONMENT")
        found=environment_build.find_verified_installed_season_environment(
            jobs.root,target_ilevel,expected_game_build=game_build,
            selected_oil_item_ids_by_hand={},
            expected_installed_manifest_sha256=installed_manifest_sha256,
            required_reference_G_track=required_reference_G_track)
        if (type(found) is not dict or
                found.get("installed_manifest_sha256")!=
                    installed_manifest_sha256 or
                found.get("environment_ready") is not True or
                found.get("environment_installed") is not True):
            return None
        check("INSTALL_OR_PROFILE_RECEIPT")
        path=docs/("v212_installed_"+
                   installed_manifest_sha256[:20]+".json")
        snapshot=docs/("v113_profile_"+
                       installed_manifest_sha256[:20]+".json")
        if (path.is_symlink() or not path.is_file() or
                path.stat().st_size>environment_build.MAX_RECEIPT_BYTES or
                snapshot.is_symlink() or not snapshot.is_file() or
                not 0<snapshot.stat().st_size<=8_000_000):
            return None
        check("INSTALL_MANIFEST_IDENTITY")
        doc,_=environment_manifest.read_json(
            path,environment_build.MAX_RECEIPT_BYTES)
        environment_manifest.verify_fresh_installed_environment(doc)
        if (doc.get("manifest_sha256")!=installed_manifest_sha256 or
                doc.get("game_build")!=game_build or
                doc.get("target_ilevel")!=target_ilevel or
                doc.get("official_G_reference_track","general")!=
                    required_reference_G_track):
            return None
        check("FLASK_OR_OIL_PHYSICAL_IDENTITY")
        physical=doc.get("official_F_physical_source")
        if (type(physical) is not dict or
                physical.get("physical_item_id")!=selected_flask_item_id or
                physical.get("F_rating")!=doc.get("official_F") or
                doc.get("official_O_physical_source") is not None or
                found.get("selected_oil_item_ids_by_hand")!={}):
            return None
        check("SAVED_PROFILE_INPUTS")
        verified=_verified_runtime_inputs_snapshot(docs,doc,snapshot)
        if verified is None:
            return None
        _,payload=verified
        original=payload.get("environment_result")
        check("FOUR_GEM_LAYOUT")
        if not _verified_snapshot_gem_layout_matches(
                original,special_gem_id=None,socket_total=4):
            return None
        # The original installed manifest verifies owner identities and
        # B/T; the matched v216 receipt is a separate original attestation.
        stats=environment_manifest.season_budget.STATS
        check("OIL_FIXED_BUDGET")
        oil=doc.get("official_O")
        if (type(oil) is not dict or set(oil)!=set(stats) or
                any(type(oil[x]) is not int or oil[x]!=0 for x in stats)):
            return None
        check("GJFO_TOTAL_CONSISTENCY")
        g,j,f,b,t=(doc.get("official_"+name)
                   for name in ("G","J","F","B","T"))
        if (any(type(x) is not int or x<0 for x in (g,j,f,b,t)) or
                b!=g+j+f or t!=b+sum(oil.values()) or
                any(found.get(name)!=value for name,value in
                    (("G",g),("J",j),("F",f),("B",b),("T",t))) or
                found.get("O")!=oil):
            return None
        if failure_stage is not None:
            failure_stage.clear()
        return {
            "schema":"v677_verified_existing_installed_budget_v1",
            "status":"VERIFIED_EXISTING_INSTALLED_BUDGET",
            "game_build":game_build,
            "target_ilevel":target_ilevel,
            "installed_manifest_sha256":installed_manifest_sha256,
            "selected_flask_item_id":selected_flask_item_id,
            "reference_G_track":required_reference_G_track,
            "G":g,"J":j,"F":f,"O":dict(oil),"B":b,"T":t,
            "verified_saved_v113_profile":True,
            "source_scope":"EXACT_V212_V113_INSTALLED_REUSE",
            "installed_optional_consumable_choices":
                _v680_public_installed_optional_choices(doc,root=jobs.root),
            "current_retail_build_verified":False,
            "native_calls_now":0,"network_calls_now":0,
            "dps_optimization_started":False
        }


class UpdateInstallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=12,max_length=140)

class UpdateLocalArchiveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    archive_path: str = Field(min_length=8,max_length=4096)

class UpdateSelfBuiltZipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_path: str = Field(min_length=8,max_length=4096)

class SimCAutoPrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allow_local_build: bool = False
    allow_tool_install: bool = False
    approved_live_update_sha: str | None = Field(default=None,pattern=r"^[a-f0-9]{40}$")

class SeasonSourceInvestigationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern=r"^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$")
    game_build: str = Field(pattern=r"^\d+(?:\.\d+){3}$", max_length=32)
    baseline_revision: str | None = Field(default=None, pattern=r"^[a-f0-9]{40}$")

class SeasonSourceContentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    game_build: str = Field(pattern=r"^\d+(?:\.\d+){3}$", max_length=32)
    baseline_revision: str | None = Field(default=None, pattern=r"^[a-f0-9]{40}$")
    paths: list[str] | None = Field(default=None, max_length=6)
    profile_paths: list[str] = Field(default_factory=list, max_length=6)
    offset: int = Field(default=0, ge=0)
    module_option_groups: list[list[str]] | None = Field(default=None, max_length=4)
    auto_discover: bool = False

class SeasonLocalInputField(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    key: str = Field(min_length=1,max_length=120)
    label: str = Field(min_length=1,max_length=160)
    separator: str = Field(default="",max_length=1)
    source_path: str | None = Field(default=None,max_length=512)

class SeasonLocalInputRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    game_build: str = Field(pattern=r"^\d+(?:\.\d+){3}$",max_length=32)
    label: str = Field(min_length=1,max_length=160)
    fields: list[SeasonLocalInputField] = Field(min_length=1,max_length=16)

class SeasonModuleImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    game_build: str = Field(pattern=r"^\d+(?:\.\d+){3}$",max_length=32)
    definition_id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,95}$")
    definition_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    profile_text: str = Field(min_length=1,max_length=65536)
    allow_manual: bool = False

class SimCConnectionConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    binary: str = Field(min_length=1,max_length=4096)
    revision: str = Field(pattern=r"^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$")
    static_cache: str = Field(default="",max_length=4096)


class LocalSourceCredentialsRequest(BaseModel):
    """Never echoed, written into a session, or accepted as season evidence."""
    model_config = ConfigDict(extra="forbid")
    blizzard_client_id: str = Field(min_length=1,max_length=500)
    blizzard_client_secret: str = Field(min_length=1,max_length=500)
    wcl_client_id: str = Field(min_length=1,max_length=500)
    wcl_client_secret: str = Field(min_length=1,max_length=500)

class SeasonMythTargetRequest(BaseModel):
    """A source-only request, never a new DPS/gear optimizer."""
    model_config = ConfigDict(extra="forbid")
    observed_simc_build: str | None = Field(default=None,pattern=r"^\d+(?:\.\d+){3}$",max_length=32)
    game_build: str | None = Field(
        default=None,pattern=r"^\d+(?:\.\d+){3}$",
        min_length=7,max_length=32)


class SelectedOptionalRepairRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    game_build: str = Field(pattern=r"^\d+(?:\.\d+){3}$",max_length=32)
    target_ilevel: int = Field(ge=1,le=1000)
    installed_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    selected_tokens: dict[str,str] = Field(min_length=1,max_length=3)


class SeasonEnvironmentBuildRequest(BaseModel):
    """Season-wide Build, independent of DPS scenario/trinket/target optimization."""
    model_config = ConfigDict(extra="forbid")
    # Blank/omitted means live Retail KR build discovery, not legacy defaults.
    game_build: str | None = Field(
        default=None,pattern=r"^\d+(?:\.\d+){3}$",
        min_length=7,max_length=32)
    target_ilevel: int = Field(default=334,ge=1,le=1000)
    reference_G_track: str = Field(
        default="general",pattern=r"^(?:general|fury_dual_2h)$")
    observed_simc_build: str | None = Field(default=None,pattern=r"^\d+(?:\.\d+){3}$",max_length=32)
    # Guard the live Retail build after the separate Myth source preflight:
    # a patch between two requests must never carry the old target forward.
    auto_myth_target_source_build: str | None = Field(
        default=None,pattern=r"^\d+(?:\.\d+){3}$",
        min_length=7,max_length=32)
    # Optional exact source pin ONLY for auto-selected Myth default ilvl.
    # Does not change the independent G/J/F/O or v212 approval contract.
    auto_myth_target_source_sha256: str | None = Field(
        default=None,pattern=r"^[a-f0-9]{64}$")
    # Explicit opt-in to the EXISTING single v277/v236 Native G probe.
    native_G_binary: str | None = Field(default=None,min_length=1,max_length=4096)
    # Same optional SimC executable may measure F/O with no G subprocess.
    consumable_native_binary: str | None = Field(default=None,min_length=1,max_length=4096)
    auto_native_F_requested: bool = False
    auto_native_O_requested: bool = False
    # The user's selected flask is an exact physical ID, NOT trusted F
    # evidence. A missing selection leaves the normal Build pending.
    selected_flask_item_id: int | None = Field(default=None,ge=1,le=999999999)
    # Exact physical item IDs by selected weapon hand, NEVER user O ratings.
    # Absent/empty retains the existing explicit no-oil behavior.
    selected_oil_item_ids_by_hand: dict[str,int] = Field(default_factory=dict)
    auto_select_observed_F_no_oil: bool = False
    # Existing v216 G/F measurement sources on first Build; off for legacy clients.
    auto_initial_core_build: bool = False
    # Selected user layout preparation, not an explicit remeasurement.
    prefer_installed_variant: bool = False
    auto_initial_core_simc_binary: str | None = Field(
        default=None,min_length=1,max_length=4096)
    # Optional existing selection; never identify or measure the special effect.
    existing_special_gem_id: int | None = Field(default=None,ge=1,le=999999999)
    # Declared final gem sockets; the v216 source must still validate gem IDs.
    source_target_socket_count: int | None = Field(default=None,ge=4,le=64)
    # Only a selected expanded socket profile needs its actual representative.
    # This is class/spec syntax, not an item list or user-supplied proof.
    socket_profile_spec: str | None = Field(
        default=None,pattern=r"^[a-z_]+/[a-z_]+(?:/[a-z_]+)?$",max_length=96)
    simc_revision_hint: str | None = Field(
        default=None,pattern=r"^(?:[a-f0-9]{7,12}|[a-f0-9]{40})$")
    refresh_reason: str | None = Field(
        default=None,pattern=r"^(?:season_change|expansion_change|item_content_change)$")


class LongRunBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    continuous: bool = False
    max_new_native_this_invocation: int = Field(default=4,ge=0,le=32)
    max_elapsed_seconds: int = Field(default=900,ge=60,le=3600)


class LongRunStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    continuous: bool = False
    controls: dict
    binary: str = Field(min_length=1,max_length=4096)
    revision: str = Field(min_length=7,max_length=40)
    static_cache: str | None = Field(default=None,max_length=4096)
    current_season_product: bool = True
    # Exact IDs are optional; legacy hand-only sessions remain supported.
    selected_oil_item_ids_by_hand: dict[str,int] = Field(default_factory=dict)
    # Per-user final socket/consumable selections; never season DB identities.
    user_socket_total: int | None = Field(default=None,ge=4,le=64)
    user_special_gem_id: int | None = Field(default=None,ge=1,le=999999999)
    selected_flask_item_id: int | None = Field(default=None,ge=1,le=999999999)
    # Select an ALREADY INSTALLED/VERIFIED environment, not fresh collection.
    installed_season_game_build: str | None = Field(
        default=None,max_length=32,pattern=r"^\d+(?:\.\d+){3}$")
    # Exact v212 installation selected by the same UI gear/F/J/O source.
    installed_manifest_sha256: str | None = Field(
        default=None,pattern=r"^[a-f0-9]{64}$")
    max_native_calls: int = Field(default=12,ge=12,le=2000)
    max_new_native_this_invocation: int = Field(default=4,ge=1,le=32)
    max_elapsed_seconds: int = Field(default=900,ge=60,le=3600)


class LongRunImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    archive_path: str = Field(min_length=1,max_length=4096)
    archive_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    max_elapsed_seconds: int = Field(default=900,ge=60,le=3600)


class UserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    controls: dict
    binary: str = Field(min_length=1, max_length=4096)
    revision: str = Field(min_length=7, max_length=40)
    static_cache: str | None = Field(default=None, max_length=4096)
    current_season_product: bool = False
    # Optional exact physical IDs, matched only against sealed v212 installs.
    selected_oil_item_ids_by_hand: dict[str,int] = Field(default_factory=dict)
    user_socket_total: int | None = Field(default=None,ge=4,le=64)
    user_special_gem_id: int | None = Field(default=None,ge=1,le=999999999)
    selected_flask_item_id: int | None = Field(default=None,ge=1,le=999999999)
    installed_season_game_build: str | None = Field(
        default=None,max_length=32,pattern=r"^\d+(?:\.\d+){3}$")
    # Exact v212 installation selected by the same UI gear/F/J/O source.
    installed_manifest_sha256: str | None = Field(
        default=None,pattern=r"^[a-f0-9]{64}$")
    # Opt-in normal-source collection only; never grants new environment READY.
    fresh_season_build: str | None = Field(
        default=None,max_length=32,pattern=r"^\d+(?:\.\d+){3}$")
    # Explicit user-scoped source-only Fury G observation. Never a GJFO
    # install, DPS admission or ordinary season Build default.
    measure_fury_G_source_only: bool = False

def _v680_exact_installed_optional_document(root,params,user):
    """One original installed v212, not a browser-supplied token list.

    This is a cheap lookup and same-scope read before possible Native work.
    v113 plan still resolves/validates the exact original v217 install later.
    Absent exact selection retains historical source_default-only behavior.
    """
    sha=params.installed_manifest_sha256
    build=params.installed_season_game_build
    if sha is None or build is None:
        return None
    level=user["target"]["ilevel"]
    path=(pathlib.Path(root)/"_fresh_season_sources"/("wago_"+build)/
          "fresh_source"/("v212_installed_"+sha[:20]+".json"))
    if path.is_symlink() or not path.is_file():
        raise environment_manifest.EnvironmentBlocked(
            "WEB_SELECTED_SEASON_OPTION_INSTALL_MISSING")
    doc,_=environment_manifest.read_json(path)
    environment_manifest.verify_fresh_installed_environment(doc)
    if (doc["manifest_sha256"]!=sha or doc["game_build"]!=build or
            doc["target_ilevel"]!=level):
        raise environment_manifest.EnvironmentBlocked(
            "WEB_SELECTED_SEASON_OPTION_INSTALL_CHANGED")
    return doc


def _v775_source_optional_defaults(doc,approved,*,optional_registry=None):
    """Preference over the verified installed menu, never new admission."""
    source=optional_registry if optional_registry is not None else (doc.get("installed_optional_consumables") or {})
    observation=source.get("native_default_observation")
    groups=(environment_build.optional_source_join.observed_default_groups(observation)
            if observation is not None else
            environment_build.optional_source_join.reviewed_apl_default_groups(
                doc.get("game_build"),doc.get("simc_revision")))
    defaults={}
    for kind,tokens in groups.items():
        for token,specs in tokens.items():
            # The installed v212 projection owns the proof of dominance.
            # Only automatic source defaults may follow its unique winner.
            # No rank suffix guessing, explicit choice migration, or fallback
            # when the winner was removed by the exact parser checks.
            if token not in approved[kind]:
                replacements=source.get("categories",{}).get(kind,{}).get(
                    "dominated_default_token_replacements",{})
                token=replacements.get(token)
                if token not in approved[kind]:
                    continue
            for spec in specs.split():
                defaults.setdefault(spec,{})[kind]=token
    return defaults


def _v1054_common_optional_preparation(stage_root,game_build):
    """Read existing v680 source cohorts; never grant installed authority.

    The original v680 owner seals exact same-build Wago/SimC source and
    quality/parser evidence. Consume its compact original output, not a
    historical v212 installation or a second collection/projection cache.
    """
    from v995_optional_consumable_refresh import iter_sealed_optional_registries
    common=None
    defaults=None
    for registry in iter_sealed_optional_registries(stage_root,game_build):
        try:
            choices=profile_stage._optional_choices_from_verified_registry(registry)
            rows={(kind,row["simc_token"]):{"kind":kind,**row}
                  for kind in ("food","potion")
                  for row in registry["categories"][kind]["options"]}
            recommendations=_v775_source_optional_defaults(
                registry,choices,optional_registry=registry)
            # Never choose a newer file by timestamp. Agreement includes
            # the complete item/effect/use identity, not just a token/name.
            common=rows if common is None else {
                k:v for k,v in common.items() if rows.get(k)==v}
            pairs={(spec,kind):token for spec,group in recommendations.items()
                   for kind,token in group.items() if kind in ("food","potion")}
            defaults=pairs if defaults is None else {
                k:v for k,v in defaults.items() if pairs.get(k)==v}
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue
    if common is None:return None
    recommended={}
    for (spec,kind),token in (defaults or {}).items():
        if (kind,token) in common:
            recommended.setdefault(spec,{})[kind]=token
    return {"schema":"v113_common_optional_preparation_v1",
            "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
            "game_build":game_build,"user_selectable":False,
            "items":[common[k] for k in sorted(common)],
            "recommended_tokens_by_spec":recommended}


def _v680_public_installed_optional_choices(doc,*,root=None):
    """Project display metadata from a v212 document authenticated by the caller.

    Both internal callers verify the exact installed document before this
    read-only projection. The optional attachment retains its own proof.
    This helper is not a runtime admission or independent document reader.
    """
    from v995_optional_consumable_refresh import effective_registry
    installed_path=(pathlib.Path(root)/"_fresh_season_sources"/("wago_"+doc["game_build"])/
                    "fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
                    if root is not None else None)
    source=effective_registry(installed_path,doc)
    approved=profile_stage._optional_choices_from_verified_registry(source)
    items=([{"kind":name,**row}
            for name in ("food","potion","augmentation")
            for row in source["categories"][name]["options"]]
           if type(source) is dict else [])
    # GETs stay read-only. Do not mutate any sealed v212 row, token,
    # recommendation, cache identity or selected effect.
    if root is not None and items:
        display=official_ko_env.read_display(root,doc["game_build"],
                                          {row["item_id"] for row in items})
        for row in items:
            row.update(display.get(row["item_id"],{}))
    return {"schema":"v113_current_season_optional_consumables_v1",
            **approved,"source_default_simc_token":"disabled",
            "recommended_tokens_by_spec":_v775_source_optional_defaults(doc,approved,optional_registry=source),
            "diamond_id":[0],"omnium_talents":["source_default"],
            "installed_manifest_sha256":doc["manifest_sha256"],
            "items":items}


def _v680_preflight_optional_consumables(root,params,user):
    """Only an ACTUAL selected optional item needs the installed registry.

    Disabled/source_default is the old BASE path: no extra manifest read,
    no new validation and no extra I/O in a normal product session.
    """
    selected=user.get(bootstrap.CONSUME_FIELD) or {}
    needs_installed=any(selected.get(name) not in
                        (None,"source_default","disabled")
                        for name in ("food","potion","augmentation"))
    doc=(_v680_exact_installed_optional_document(root,params,user)
         if needs_installed else None)
    path=(pathlib.Path(root)/"_fresh_season_sources"/("wago_"+doc["game_build"])/
          "fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
          if doc is not None else None)
    return profile_stage._verified_fresh_season_consumables(
        user,installed_environment=doc,installed_path=path)


class InstalledFjSelectionRequired(environment_manifest.EnvironmentBlocked):
    """A verified live build may be known before a budget is selected."""
    def __init__(self, game_build, source_sha256, target_ilevel, resolution=None):
        super().__init__("V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")
        self.game_build=game_build
        self.source_sha256=source_sha256
        self.target_ilevel=target_ilevel
        self.resolution=resolution


class SimcLiveBuildMismatch(environment_manifest.EnvironmentBlocked):
    def __init__(self,simc_build,game_build):
        super().__init__("SIMC_CURRENT_GAME_BUILD_MISMATCH")
        self.simc_build=simc_build
        self.game_build=game_build


def blocked(exc, *, stage=None):
    """Return stable codes, not private absolute paths, talent strings, or tracebacks.

    A fixed stage is diagnostic only. It does not change admission, receipts,
    or reveal the actual exception message on a generic HTTP 409.
    """
    if isinstance(exc, SimcLiveBuildMismatch):
        return HTTPException(422,detail={"code":str(exc),"stage":"SEASON_ENVIRONMENT_BUILD",
            "observed_simc_build":exc.simc_build,"current_game_build":exc.game_build,
            "environment_ready":False})
    if isinstance(exc, environment_build.SourceCompilerBlocked):
        return HTTPException(422,detail={
            "code":"V216_ZERO_HISTORY_SOURCE_COMPILER_INVALID",
            "stage":"SEASON_ENVIRONMENT_BUILD",
            "compiler_phase":exc.phase,
            "kind":exc.error_kind,
            "cause_codes":exc.cause_codes[:8],
            "environment_ready":False})
    if isinstance(exc, InstalledFjSelectionRequired):
        # Only the already-discovered public build, never a source path,
        # session identity or permission to use an unselected environment.
        return HTTPException(422,detail={
            "code":str(exc),"stage":"SEASON_ENVIRONMENT_BUILD",
            **({"verified_retail_game_build":exc.game_build,
                "retail_build_source_sha256":exc.source_sha256}
               if exc.source_sha256 is not None else {}),
            "target_ilevel":exc.target_ilevel,
            **({"check":exc.resolution["status"],
                "difference_codes":exc.resolution.get("difference_codes",[])}
               if exc.resolution is not None else {}),
            "environment_ready":False})
    if isinstance(exc, (longrun_sessions.LocalLongRunBlocked,
                         sessions.SessionBlocked, bootstrap.UserScenarioBlocked,
                        sessions.nonchmv_enchant.EnchantChoiceBlocked,
                        bootstrap.fresh_eagle.SourceBlocked,
                        bootstrap.positive_enchant.PositiveEnchantBlocked,
                        exact_L.StaticLBlocked,
                        environment_manifest.EnvironmentBlocked,
                        local_source_keys.CredentialBlocked)):
        code = str(exc).split(":", 1)[0].split("\n", 1)[0]
        detail={"code":code}
        # v098 wraps the v432 first failing check. Preserve only its fixed
        # enum, never an arbitrary exception suffix, path or input value.
        if (isinstance(exc,bootstrap.UserScenarioBlocked) and
                code=="B8_SELECTED_G_L_PREFLIGHT_BLOCKED" and
                isinstance(exc.__cause__,bootstrap.selected_budget.SelectedBudgetBlocked)):
            check=str(exc.__cause__).split(":",1)[0]
            if re.fullmatch(r"B8_[A-Z0-9_]{2,60}",check):
                detail["check"]=check
        # The producer builds this request-local record from bounded numeric
        # fields/public item IDs, never profile strings, paths or raw errors.
        if isinstance(exc,bootstrap.UserScenarioBlocked) and code=="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING":
            diagnostic=getattr(exc,"socket_diagnostic",None)
            if type(diagnostic) is dict and diagnostic.get("schema")=="final_socket_capacity_diagnostic_v1":
                detail["socket_capacity"]=diagnostic
        return HTTPException(422, detail=detail)
    # Exact special L is a user-actionable, pre-Native input mismatch.
    # Only these fixed codes escape; arbitrary exception text can expose
    # private paths, options or SimC content and must remain generic.
    reference = bootstrap.oil_mod.reference_path
    if isinstance(exc, reference.ReferenceNativeBlocked):
        if str(exc) in ("SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT",
                        "REFERENCE_FIXED_L_CONSTRAINT_UNRESOLVED"):
            return HTTPException(422, detail={"code": str(exc)})
    if isinstance(exc, reference.statics.BudgetBlocked):
        if str(exc) == "SELECTED_SPECIAL_FLOOR_UNFEASIBLE":
            return HTTPException(422, detail={"code": str(exc)})
    # Controlled joint diagnostic tokens only; no raw paths or logs.
    if isinstance(exc,ValueError):
        code=str(exc).split(":",1)[0]
        if re.fullmatch(r"JOINT_[A-Z0-9_]{2,100}",code):
            return HTTPException(422,detail={"code":code})
    detail={"code":"LOCAL_SESSION_PRECHECK_BLOCKED",
            "kind":type(exc).__name__}
    if stage in ("SEASON_ENVIRONMENT_BUILD",):
        detail["stage"]=stage
    return HTTPException(409, detail=detail)

class LocalJobs:
    def __init__(self, root, source_credential_store=None):
        self.root = pathlib.Path(root).expanduser().resolve()
        self.source_credential_store=(
            source_credential_store if source_credential_store is not None
            else local_source_keys.WindowsSourceCredentialStore())
        self.lock = threading.Lock()
        self.children = {}
        # Optional combined addon app uses the same one-worker lane.
        # Ordinary-only and existing A-only apps retain previous behavior.
        self.shared_calculation_lane = False
        self.static_lock = threading.Lock()
        self.profile_stage_lock = threading.Lock()
        self.season_source_lock = threading.Lock()
        self.default_talents=default_talents.DefaultTalentCache(self.root.parent/"simc-default-talents")
        self.locale_cache_lock = threading.Lock()
        self.equipment_icon_lock = threading.Lock()
        self.equipment_icon_cache = {}
        self.season_gear_refresh_cache = {}
        self._verified_fresh_profile_result = None
        self._current_fresh_game_build = None

    def remember_verified_fresh_environment(self, result, *,
                                           required_reference_G_track=None,
                                           _verified_install=None,
                                           _restored_document=None):
        """Reuse only original v216/v212 installed READY, never user-supplied JSON.

        Restore may pass its own validated document and raw-byte SHA in this
        call. Recheck the actual file bytes, not a second semantic decode.
        """
        compilation=(result.get("source_compilation")
                     if type(result) is dict else None)
        progress=(result.get("zero_history_build")
                  if type(result) is dict else None)
        installed=(compilation.get("verified_environment_install")
                   if type(compilation) is dict else None)
        if (result.get("normal_build_entry") is not True
            or type(progress) is not dict
            or progress.get("environment_ready") is not True
            or type(installed) is not dict
            or installed.get("environment_ready") is not True
            or type(installed.get("stage_output_path")) is not str):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_ORIGINAL_V216_INSTALLED_RESULT_REQUIRED")
        path=pathlib.Path(installed["stage_output_path"])
        if path.is_symlink() or not path.is_file():
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V212_INSTALLED_FILE_MISSING")
        if _restored_document is None:
            doc,_=environment_manifest.read_json(path)
            environment_manifest.verify_fresh_installed_environment(doc)
        else:
            restored_path,doc,raw_sha=_restored_document
            # The internal restore just validated this object against v216
            # and the selected snapshot. File bytes must still be identical.
            # No persistent memo, mtime shortcut or browser-provided proof.
            if (_verified_install is None or
                    path.resolve()!=restored_path or
                    not environment_manifest.valid_sha(raw_sha) or
                    environment_manifest.sha_file(path)["sha256"]!=raw_sha):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_PROFILE_INSTALLED_DOCUMENT_DRIFT")
        if (required_reference_G_track is not None and
                doc.get("official_G_reference_track","general")!=
                    required_reference_G_track):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_INSTALLED_G_REFERENCE_TRACK_CHANGED")
        physical_O=doc.get("official_O_physical_source")
        installed_oils=(physical_O.get("selected_oil_item_ids_by_hand")
                        if type(physical_O) is dict else {})
        # A restore may carry the exact v216 verification performed earlier
        # in this request. Never retain that proof across requests; still
        # verify current v212/v213 bytes and the authenticated snapshot.
        verified=_verified_install
        if verified is None:
            verified=environment_build.find_verified_installed_season_environment(
                self.root,doc["target_ilevel"],
                expected_game_build=doc["game_build"],
                selected_oil_item_ids_by_hand=installed_oils,
                expected_installed_manifest_sha256=doc["manifest_sha256"])
        else:
            expected=(self.root/"_fresh_season_sources"/("wago_"+doc["game_build"])/
                      "fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json"))
            if (path.resolve()!=expected.resolve() or
                    verified.get("status")!="VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED" or
                    verified.get("environment_ready") is not True or
                    verified.get("environment_installed") is not True or
                    verified.get("installed_source_game_build")!=doc["game_build"] or
                    verified.get("target_ilevel")!=doc["target_ilevel"] or
                    verified.get("selected_oil_item_ids_by_hand")!=installed_oils):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_V217_ORIGINAL_RECEIPT_MISMATCH")
        if (verified is None or
            verified["installed_manifest_sha256"]!=doc["manifest_sha256"] or
            installed.get("manifest_sha256")!=doc["manifest_sha256"]):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V217_ORIGINAL_RECEIPT_MISMATCH")
        source=pathlib.Path(compilation["source_catalog_path"])
        if source.is_symlink() or not source.is_file():
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V213_CATALOG_MISSING")
        catalog,actual_sha=environment_manifest.read_json(source)
        if (actual_sha!=doc["source_catalog_artifact_sha256"] or
            catalog.get("manifest_sha256")!=
                doc["source_catalog_manifest_sha256"] or
            catalog.get("game_build")!=doc["game_build"]):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V213_INSTALLED_CATALOG_DRIFT")
        names=("status","source_catalog_path","stage_root","simc_revision",
               "v191_original_gear_tier_source_paths",
               "v098_source_only_profile_inputs_unadmitted",
               "physical_gem_layout_unadmitted",
               "physical_gem_J_arithmetic_unadmitted",
               "selected_v221_gem_item_relation_unadmitted",
               "preflight_sha256","verified_environment_install")
        if any(k not in compilation for k in names):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V098_ORIGINAL_PROFILE_INPUT_MISSING")
        # Persist the small existing rank projection only when it comes
        # from this Build or its authenticated saved snapshot. It is
        # preparation metadata, not a second budget or effect owner.
        if (type(compilation.get("primary_gem_rank_source_unadmitted")) is dict
                and _special_gem_preparation_rows(
                    compilation["primary_gem_rank_source_unadmitted"],
                    game_build=doc["game_build"],simc_revision=doc.get("simc_revision"),
                    target_ilevel=doc["target_ilevel"])):
            names+=("primary_gem_rank_source_unadmitted",)
        socket_scope=doc.get("official_J_physical_socket_source")
        if socket_scope is not None:
            layout=compilation["physical_gem_layout_unadmitted"]
            if (any(layout.get(k)!=socket_scope.get(k) for k in (
                    "socket_counts","socket_total","ordinary_gem_ids","special_gem_id",
                    "special_slot"))
                    or (layout.get("source_socket_bonus_by_slot") or {})!=
                        socket_scope.get("source_socket_bonus_by_slot")):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_INSTALLED_J_SOCKET_LAYOUT_DRIFT")
        alternate_scope=doc.get("official_J_alternate_four_ordinary_source")
        if alternate_scope is not None:
            layout=compilation["physical_gem_layout_unadmitted"]
            representative=result.get("fresh_one_spec_simc_representative") or {}
            if (any(layout.get(k)!=alternate_scope.get(k) for k in (
                    "socket_total","ordinary_gem_ids","special_gem_id")) or
                    representative.get("alternate_representative_scope")!=
                        alternate_scope["representative_spec"] or
                    (representative.get("source_stage") or {}).get("receipt_sha256")!=
                        alternate_scope["v232_stage_receipt_sha256"]):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_ALTERNATE_FOUR_J_SOURCE_DRIFT")
            socket_scope=alternate_scope
        common_sources=environment_build.common_preparation_source_projection(result,doc)
        self._verified_fresh_profile_result={
            "normal_build_entry":True,
            **({"common_preparation_sources":common_sources}
               if common_sources is not None else {}),
            "zero_history_build":{"environment_ready":True},
            "source_compilation":{k:compilation[k] for k in names},
            "fresh_one_spec_simc_representative":
                result.get("fresh_one_spec_simc_representative"),
            # Reuse the ORIGINAL v216 pinned same-build source for
            # a different user's physical representative, never the old
            # measured representative's gear. Source-only v251/v232 can
            # generate a second spec in the same stage at ZERO new Native.
            "fresh_ordinary_gear":result.get("fresh_ordinary_gear"),
            "fresh_tier_simc_candidate_bridge":
                result.get("fresh_tier_simc_candidate_bridge"),
            "fresh_lazy_full_pinned_simc_item_source":
                result.get("fresh_lazy_full_pinned_simc_item_source"),
            # v589/v590 user-selected source checks require the exact
            # v217-sealed Wago stage locator plus SAME installed build.
            # The old v113 compact snapshot discarded both. Reuse only
            # the original tiny stage reference; do not copy optional DB
            # payload, fetch Wago, run Native, or change base G/J/F/O.
            "expected_game_build":doc["game_build"],
            "fresh_permanent_enchant_item_source":
                environment_build.original_optional_enchant_source_reference(
                    result),
            "verified_target_ilevel":doc["target_ilevel"],
            **({"verified_socket_profile_spec":socket_scope["representative_spec"]}
               if socket_scope is not None and socket_scope.get("representative_spec")
               is not None else {}),
            "verified_oil_item_ids_by_hand":dict(installed_oils)}
        return doc["manifest_sha256"]


    def _verified_profile_stage(self, document):
        """Fixed local v217 stage location, derived from v212 only, never HTTP."""
        build=document["game_build"]
        digest=document["manifest_sha256"]
        if (type(build) is not str or
            re.fullmatch(r"\d+(?:\.\d+){3}",build) is None or
            type(digest) is not str or
            re.fullmatch(r"[a-f0-9]{64}",digest) is None):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V212_STAGE_IDENTITY_INVALID")
        root=self.root/"_fresh_season_sources"/("wago_"+build)
        key=digest[:20]
        return (root,"fresh-v113-profile-"+key,
                "fresh_source/v113_profile_"+key+".json")

    def persist_verified_fresh_profile(self):
        """One compact v217-sealed source-owner snapshot; NO Native/network."""
        result=self._verified_fresh_profile_result
        if type(result) is not dict:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_RESULT_NOT_VERIFIED")
        installed=result["source_compilation"]["verified_environment_install"]
        doc,_=environment_manifest.read_json(installed["stage_output_path"])
        environment_manifest.verify_fresh_installed_environment(doc)
        root,stage_id,out=self._verified_profile_stage(doc)
        expected=root/"fresh_source"/("v212_installed_"+
                                     doc["manifest_sha256"][:20]+".json")
        if (expected.resolve()!=pathlib.Path(
            installed["stage_output_path"]).resolve() or
            not root.is_dir() or root.is_symlink()):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_INSTALLED_LOCATION_CHANGED")
        new_common_sources=result.get("common_preparation_sources")
        payload={"schema":"v113_verified_v212_profile_source_snapshot_v1",
                 "installed_manifest_sha256":doc["manifest_sha256"],
                 "source_catalog_artifact_sha256":
                     doc["source_catalog_artifact_sha256"],
                 "environment_result":result}
        # A pre-v832 immutable snapshot may lack only the optional rank
        # projection. Retain its authenticated bytes instead of attempting
        # to overwrite a receipt, or turning a label into a core Build blocker.
        dest=root/out
        if dest.is_file() and not dest.is_symlink():
            previous=_verified_saved_profile_snapshot(dest.parent,doc,dest)
            if previous is not None and previous!=payload:
                # Never rewrite original snapshots for optional locator drift.
                if ("common_preparation_sources" in payload["environment_result"] or
                        "common_preparation_sources" in previous["environment_result"]):
                    old_context=previous["environment_result"].get("common_preparation_sources")
                    runtime={k:v for k,v in payload["environment_result"].items()
                             if k!="common_preparation_sources"}
                    if old_context is not None:runtime["common_preparation_sources"]=old_context
                    payload={**payload,"environment_result":runtime}
                prior=previous["environment_result"]["source_compilation"]
                current=payload["environment_result"]["source_compilation"]
                old_rank=prior.get("primary_gem_rank_source_unadmitted")
                new_rank=current.get("primary_gem_rank_source_unadmitted")
                same_cohort=(type(old_rank) is dict and type(new_rank) is dict and
                    all(old_rank.get(k)==new_rank.get(k) for k in (
                        "game_build","simc_revision","v221_stage_receipt_sha256",
                        "v230_stage_receipt_sha256","enchant_source_sha256","candidate_rows")))
                if type(new_rank) is dict and (old_rank is None or same_cohort):
                    without_rank={**payload,"environment_result":{
                        **payload["environment_result"],"source_compilation":{
                            **{k:v for k,v in current.items()
                               if k!="primary_gem_rank_source_unadmitted"},
                            **({"primary_gem_rank_source_unadmitted":old_rank}
                               if old_rank is not None else {})}}}
                    if without_rank==previous:
                        payload=previous
                        self._verified_fresh_profile_result=previous["environment_result"]
        raw=(stage_engine.canonical(payload)+"\n").encode("utf8")
        if len(raw)>8_000_000 and "common_preparation_sources" in payload["environment_result"]:
            payload={**payload,"environment_result":{
                k:v for k,v in payload["environment_result"].items()
                if k!="common_preparation_sources"}}
            raw=(stage_engine.canonical(payload)+"\n").encode("utf8")
        self._verified_fresh_profile_result=payload["environment_result"]
        if not 0<len(raw)<=8_000_000:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_SNAPSHOT_SIZE_INVALID")
        inputs={"installed_manifest_sha256":doc["manifest_sha256"],
                "source_catalog_artifact_sha256":
                    doc["source_catalog_artifact_sha256"],
                "snapshot_sha256":stage_engine.digest(raw)}
        def write():
            dest=root/out
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists() or dest.is_symlink():
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_PROFILE_SNAPSHOT_EXISTS_UNRECEIPTED")
            dest.write_bytes(raw)
        def validate(files):
            return files["snapshot"].read_bytes()==raw
        receipt=stage_engine.execute_stage(
            root=root,stage_id=stage_id,
            stage_version="v113-fresh-v212-profile-snapshot-1",
            inputs=inputs,outputs={"snapshot":out},
            execute=write,validate=validate)
        # A legacy immutable profile may have discarded the fresh locator
        # projection above. After the original v113 seal is verified, retain
        # only that optional metadata in a linked extension, not a new
        # runtime snapshot or rewritten source/installed receipt.
        common_extension=False
        if (type(new_common_sources) is dict and
                "common_preparation_sources" not in payload["environment_result"]):
            common_extension=_persist_common_preparation_extension(
                dest.parent,doc,payload,new_common_sources)
        self._current_fresh_game_build=doc["game_build"]
        return {"status":receipt["status"],
                "installed_manifest_sha256":doc["manifest_sha256"],
                **({"common_preparation_metadata_extension_saved":True}
                   if common_extension else {}),
                "new_native_calls":0}

    def _read_verified_fresh_profile_snapshot(self,doc,*,_candidate_snapshot=None,
                                               _reuse_proof=None):
        """Authenticate one snapshot; reuse only this lookup's candidate bytes.

        Candidate data is not authority. Canonical bytes, exact manifest/source
        identity and the original v217 on-disk output hash remain mandatory.
        """
        digest=doc["manifest_sha256"]
        root,stage_id,out=self._verified_profile_stage(doc)
        file=root/out
        if not file.exists():
            return None
        if (file.is_symlink() or not file.is_file() or
            file.stat().st_size>8_000_000):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_SNAPSHOT_FILE_INVALID")
        if _candidate_snapshot is None:
            raw=file.read_bytes()
            try:
                payload=json.loads(raw)
            except (ValueError,UnicodeError) as exc:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_PROFILE_SNAPSHOT_JSON_INVALID") from exc
        else:
            raw,payload=_candidate_snapshot
        if (type(raw) is not bytes or not 0<len(raw)<=8_000_000 or
            type(payload) is not dict or
            payload.get("schema")!=
                "v113_verified_v212_profile_source_snapshot_v1" or
            payload.get("installed_manifest_sha256")!=digest or
            payload.get("source_catalog_artifact_sha256")!=
                doc["source_catalog_artifact_sha256"] or
            not raw.endswith(b"\n") or
            raw!=(stage_engine.canonical(payload)+"\n").encode("utf8")):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_SNAPSHOT_CONTENT_INVALID")
        verification=dict(root=root,stage_id=stage_id,
            stage_version="v113-fresh-v212-profile-snapshot-1",
            inputs={"installed_manifest_sha256":digest,
                    "source_catalog_artifact_sha256":
                        doc["source_catalog_artifact_sha256"],
                    "snapshot_sha256":stage_engine.digest(raw)},
            outputs={"snapshot":out})
        receipt=stage_engine.verify_stage(**verification)
        if _reuse_proof is not None:
            _reuse_proof.update(snapshot_verification=verification,
                                snapshot_receipt_sha256=receipt["receipt_sha256"])
        original=payload.get("environment_result")
        if type(original) is not dict:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_SNAPSHOT_RESULT_INVALID")
        return original

    def restore_verified_fresh_profile(
            self, *, target_ilevel, game_build,
            selected_oil_item_ids_by_hand=None, required_gem_layout=None,
            expected_installed_manifest_sha256=None,
            required_reference_G_track="general", _verified_install=None,
            _candidate_snapshot=None, _reuse_proof=None):
        """Recover only the exact selected installed environment, no Native.

        Internal candidate selection can pass its just-verified v216 result
        and candidate snapshot bytes. The original stage is still verified.
        Public calls without those inputs always authenticate the original.
        """
        found=_verified_install
        if found is None:
            found=environment_build.find_verified_installed_season_environment(
                self.root,target_ilevel,expected_game_build=game_build,
                selected_oil_item_ids_by_hand=selected_oil_item_ids_by_hand,
                expected_installed_manifest_sha256=expected_installed_manifest_sha256,
                **({"required_reference_G_track":required_reference_G_track}
                   if required_reference_G_track is not None else {}))
        elif (expected_installed_manifest_sha256 is None or
              found.get("installed_manifest_sha256")!=expected_installed_manifest_sha256 or
              found.get("installed_source_game_build")!=game_build or
              found.get("target_ilevel")!=target_ilevel or
              found.get("selected_oil_item_ids_by_hand")!=(selected_oil_item_ids_by_hand or {})):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_INSTALLED_DOCUMENT_DRIFT")
        if found is None:
            return None
        digest=found["installed_manifest_sha256"]
        root=self.root/"_fresh_season_sources"/("wago_"+game_build)
        installed_path=(root/"fresh_source"/
                        ("v212_installed_"+digest[:20]+".json"))
        if installed_path.is_symlink() or not installed_path.is_file():
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_INSTALLED_FILE_MISSING")
        doc,raw_sha=environment_manifest.read_json(installed_path)
        environment_manifest.verify_fresh_installed_environment(doc)
        if (doc["manifest_sha256"]!=digest or
            doc["target_ilevel"]!=target_ilevel or
            doc["game_build"]!=game_build or
            (required_reference_G_track is not None and
             doc.get("official_G_reference_track","general")!=required_reference_G_track)):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_INSTALLED_DOCUMENT_DRIFT")
        original=self._read_verified_fresh_profile_snapshot(doc,**(
            {"_candidate_snapshot":_candidate_snapshot}
            if _candidate_snapshot is not None else {}),
            **({"_reuse_proof":_reuse_proof} if _reuse_proof is not None else {}))
        if original is None:return None
        if required_gem_layout is None and not weapon_contracts.representative_scope_matches(
                None,(environment_manifest.installed_J_layout_scope(doc) or {}).get(
                    "representative_spec")):
            return None
        if required_gem_layout is not None:
            if (type(required_gem_layout) is not dict or
                    set(required_gem_layout) not in (
                        {"special_gem_id","socket_total"},
                        {"special_gem_id","socket_total","representative_spec"})):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_REQUIRED_GEM_LAYOUT_INVALID")
            if not _verified_snapshot_gem_layout_matches(
                    original,**required_gem_layout):
                # Reject mismatched legacy/special sockets without mutating
                # this process's verified user profile.
                return None
        self.remember_verified_fresh_environment(
            original,required_reference_G_track=required_reference_G_track,
            _verified_install=found,
            _restored_document=(installed_path.resolve(),doc,raw_sha))
        if self._verified_fresh_profile_result["verified_target_ilevel"]!=target_ilevel:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_PROFILE_TARGET_CHANGED")
        self._current_fresh_game_build=game_build
        if _reuse_proof is not None:
            fresh=self._verified_fresh_profile_result
            _reuse_proof.update(installed_path=installed_path.resolve(),
                installed_raw_sha256=raw_sha, fresh=fresh,
                fresh_sha256=stage_engine.digest(stage_engine.canonical(fresh).encode("utf8")))
        return self._verified_fresh_profile_result

    def load_fresh_profile_for_user(
            self, target_ilevel, explicit_build=None,
            selected_oil_hands=None, selected_oil_item_ids_by_hand=None,
            required_gem_layout=None, selected_flask_item_id=None,
            expected_installed_manifest_sha256=None,
            required_reference_G_track="general", _reuse_proof=None):
        """Find the exact verified oil variant, never a newest-file guess."""
        # No installed v113 snapshot means the original packaged/legacy
        # current-season route must remain unchanged. Do not fetch a retail
        # build or automatically collect/Native for each ordinary web plan.
        workspace=self.root/"_fresh_season_sources"
        if not workspace.is_dir() or workspace.is_symlink():
            return None
        if not any(p.is_file() and not p.is_symlink() for p in
                   workspace.glob("wago_*/fresh_source/v113_profile_*.json")):
            return None
        if (expected_installed_manifest_sha256 is not None and
                explicit_build is None):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_INSTALLED_SHA_REQUIRES_EXACT_SEASON_BUILD")
        game_build=explicit_build or self._current_fresh_game_build
        if game_build is None:
            # One cheap current-build discovery per first restarted user plan.
            try:
                observed=retail_build_source.discover(region="KR")
            except retail_build_source.RetailVersionBlocked as exc:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_CURRENT_GAME_BUILD_UNAVAILABLE") from exc
            game_build=observed["game_build"]
            self._current_fresh_game_build=game_build
        selected_ids=None
        if selected_oil_item_ids_by_hand:
            # Prefer a user's exact physical item/hand identity. v216
            # authenticates the matching installed v212 source and SHA.
            if (selected_oil_hands is not None and
                    set(selected_oil_hands)!=set(selected_oil_item_ids_by_hand)):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_EXACT_OIL_HAND_ID_SELECTION_INVALID")
            # A physical hand-ID map does not identify a unique F/gem
            # installation. Defer the v216 verification to the per-receipt
            # SHA selection below; checking the first same-oil receipt here
            # caused redundant I/O and could choose the wrong F/J variant.
            selected_ids=dict(selected_oil_item_ids_by_hand)
        elif selected_oil_hands is not None:
            # Explicit no-oil does not need a prior hand-only search. That
            # search could pick a newer F/J installation before the exact
            # per-receipt variant check, doubling local SHA verification.
            if not selected_oil_hands:
                selected_ids={}
            else:
                # Without physical item IDs, identify only a unique hand map.
                selected=environment_build.find_verified_installed_season_environment(
                    self.root,target_ilevel,expected_game_build=game_build,
                    selected_oil_hands=selected_oil_hands,
                    **({"expected_installed_manifest_sha256":
                         expected_installed_manifest_sha256}
                       if expected_installed_manifest_sha256 is not None else {}))
                if selected is None:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_SELECTED_OIL_HANDS_NOT_INSTALLED")
                selected_ids=selected["selected_oil_item_ids_by_hand"]
        if (required_gem_layout is not None or
                selected_flask_item_id is not None or
                selected_oil_item_ids_by_hand is not None or
                selected_oil_hands is not None or
                expected_installed_manifest_sha256 is not None):
            # A hand-only (including O=0) API request cannot guess the
            # newest F/J receipt when multiple v212 variants are installed.
            # Require one authentic manifest SHA, just like explicit F/J/O.
            # A selected O hand-ID map still permits multiple verified
            # F/gem installations. Use the exact same one-receipt selection
            # as user F/socket variants; never choose the newest F/J budget.
            # Per-receipt v216 SHA verification is the existing admission.
            candidates=[]
            directory=workspace/("wago_"+game_build)/"fresh_source"
            if directory.is_dir() and not directory.is_symlink():
                # User-selected flask/gem variants are not limited to
                # the first 64 installation filenames.
                paths=((directory/("v212_installed_"+
                           expected_installed_manifest_sha256[:20]+".json"),)
                       if expected_installed_manifest_sha256 is not None
                       else directory.glob("v212_installed_*.json"))
                for path in paths:
                    if (path.is_symlink() or not path.is_file() or
                            path.stat().st_size>environment_build.MAX_RECEIPT_BYTES):
                        continue
                    try:
                        installed,_=environment_manifest.read_json(
                            path,environment_build.MAX_RECEIPT_BYTES)
                        environment_manifest.verify_fresh_installed_environment(
                            installed)
                        digest=installed["manifest_sha256"]
                        if (path.name!="v212_installed_"+digest[:20]+".json"
                                or (expected_installed_manifest_sha256 is not None
                                    and digest!=expected_installed_manifest_sha256)
                                or installed["game_build"]!=game_build or
                                installed["target_ilevel"]!=target_ilevel
                                or (required_reference_G_track is not None
                                    and installed.get(
                                        "official_G_reference_track","general")
                                        !=required_reference_G_track)):
                            continue
                        if not weapon_contracts.representative_scope_matches(
                                (required_gem_layout or {}).get("representative_spec"),
                                (environment_manifest.installed_J_layout_scope(installed) or {}).get(
                                    "representative_spec")):
                            continue
                        oils=installed.get("official_O_physical_source")
                        actual_oils=(oils.get("selected_oil_item_ids_by_hand")
                                     if type(oils) is dict else {})
                        if actual_oils!=(selected_ids or {}):
                            continue
                        if selected_flask_item_id is not None:
                            flask=installed.get("official_F_physical_source")
                            if (type(flask) is not dict or
                                    flask.get("physical_item_id")!=
                                        selected_flask_item_id):
                                continue
                        source=directory/("v113_profile_"+digest[:20]+".json")
                        if (source.is_symlink() or not source.is_file() or
                                not 0<source.stat().st_size<=8_000_000):
                            continue
                        # Keep the exact bounded bytes used for selection.
                        # Restore authenticates this payload against the live
                        # stage output rather than reading/parsing it again.
                        candidate_raw=source.read_bytes()
                        if not 0<len(candidate_raw)<=8_000_000:
                            continue
                        snapshot=json.loads(candidate_raw.decode("utf8"))
                        if type(snapshot) is not dict:
                            continue
                        original=snapshot.get("environment_result")
                        if (required_gem_layout is not None and
                                not _verified_snapshot_gem_layout_matches(
                                    original,**required_gem_layout)):
                            continue
                        verified=environment_build.find_verified_installed_season_environment(
                            self.root,target_ilevel,expected_game_build=game_build,
                            selected_oil_item_ids_by_hand=(selected_ids or {}),
                            expected_installed_manifest_sha256=digest)
                        if verified is not None:
                            candidates.append((digest,verified,
                                (candidate_raw,snapshot) if not candidates else None))
                            # Two authentic matches already prove ambiguity.
                            # No need to retain more source summaries or scan
                            # further installations in this read-only lookup.
                            if len(candidates)>1:
                                break
                    except (OSError,ValueError,TypeError,KeyError,
                            environment_manifest.EnvironmentBlocked):
                        continue
            if not candidates and selected_oil_item_ids_by_hand and (
                    selected_flask_item_id is None and
                    required_gem_layout is None):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED")
            if len(candidates)!=1:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS")
            restored=self.restore_verified_fresh_profile(
                target_ilevel=target_ilevel,game_build=game_build,
                selected_oil_item_ids_by_hand=selected_ids,
                expected_installed_manifest_sha256=candidates[0][0],
                required_gem_layout=required_gem_layout,
                _verified_install=candidates[0][1],
                _candidate_snapshot=candidates[0][2],
                **({"_reuse_proof":_reuse_proof} if _reuse_proof is not None else {}),
                **({"required_reference_G_track":required_reference_G_track}
                   if required_reference_G_track!="general" else {}))
        else:
            restored=self.restore_verified_fresh_profile(
                target_ilevel=target_ilevel,game_build=game_build,
                selected_oil_item_ids_by_hand=selected_ids,
                **({"required_reference_G_track":required_reference_G_track}
                   if required_reference_G_track!="general" else {}))
        # When a fresh v113 snapshot exists, do not silently fall back to
        # an old packaged profile for a different current build or target.
        # The no-snapshot legacy path returned early above without network.
        if restored is None:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_TARGET_BUILD_NOT_INSTALLED_RUN_SEASON_BUILD")
        return restored

    def _fresh_environment_summary(self, folder, result):
        installed=result["source_compilation"]["verified_environment_install"]
        doc,_=environment_manifest.read_json(
            pathlib.Path(installed["stage_output_path"]))
        environment_manifest.verify_fresh_installed_environment(doc)
        manifest=json.loads((pathlib.Path(folder)/"generated"/"manifest.json")
                            .read_text(encoding="utf8"))
        seal=(manifest.get(bootstrap.entry.FRESH_SEASON_FIELD) or
              manifest.get(bootstrap.entry.SELECTED_FRESH_SEASON_FIELD))
        if (type(seal) is not dict or
            seal.get("installed_manifest_sha256")!=doc["manifest_sha256"] or
            seal.get("installed_environment_path")!=installed["stage_output_path"]):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_FRESH_V096_INSTALLED_MANIFEST_MISMATCH")
        return {"schema":"v113_web_fresh_v212_installed_session_v1",
                "status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
                "fresh_v212_installed_manifest_sha256":doc["manifest_sha256"],
                "game_build":doc["game_build"],
                "target_ilevel":doc["target_ilevel"],
                "native_calls":0,"network_calls":0}

    def default_static_cache(self, user, requested):
        """Reuse an existing same-PC static cache; never create L or call SimC.

        Optional user-specified paths retain prior behavior and identity.
        The stable app-local file is used only for selected specials; normal
        sessions and old sealed caches are unchanged.
        """
        if requested is not None or not user.get("special_items"):
            return requested
        candidate=exact_L.source_cache(self.root,None)
        return str(candidate) if candidate is not None else None

    def _with_verified_ko_localization(self, game_build, target_ilevel, outcome,
                                       *, verified_profile_compilation=None):
        # Distinct source families: exact physical item names (v335) and
        # English/Korean Blizzard playable terminology (v336). Both are
        # dependent read-only display metadata; neither changes item admission.
        terms=outcome.get("official_ko_terms")
        if type(terms) is not dict or terms.get("schema")!=official_playable_terms.SCHEMA:
            try:
                with self.locale_cache_lock:
                    try:
                        credentials=self.source_credential_store.load()
                    except (local_source_keys.CredentialBlocked,OSError):
                        credentials=None
                    terms=official_playable_terms.build_for_environment(
                        self.root,game_build,**({"credentials":credentials} if credentials else {}))
            except Exception:
                terms={"schema":official_playable_terms.SCHEMA,
                       "status":"OFFICIAL_TERMS_SOURCE_REQUIRES_REVIEW",
                       "network_calls_now":0,"native_calls_now":0}
            outcome={**outcome,"official_ko_terms":terms}
        # Reuse v216's exact Environment Build result. The web adapter must
        # never re-fetch these names or create a parallel source of truth.
        already=outcome.get("official_ko_localization")
        has_localization=(type(already) is dict and already.get("schema")==official_ko_env.SCHEMA)
        # The same user-facing F/J/O choice projection includes preparation-only
        # items omitted from a single installed manifest. It is read-only.
        prep_roles={}
        if (outcome.get("environment_ready") is True and
                outcome.get("environment_installed") is True and
                type(outcome.get("installed_manifest_sha256")) is str):
            try:
                prep_roles=official_ko_env.preparation_display_roles(
                    self.installed_oil_loadouts(target_ilevel,game_build),
                    game_build,target_ilevel)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                pass
        if has_localization:
            if not prep_roles:return outcome
            try:
                with self.locale_cache_lock:
                    credentials=self.source_credential_store.load()
                    additional=official_ko_env._build_for_roles(
                        self.root,game_build,prep_roles,credentials=credentials)
                return {**outcome,"official_preparation_localization":additional}
            except (local_source_keys.CredentialBlocked,official_ko_env.LocalizationBlocked,
                    OSError,ValueError,TypeError,KeyError):
                return outcome
        # Verified v212 installed-season reuse has no fresh v216 invocation.
        try:
            # Serializes same-process incremental label cache updates and
            # avoids duplicate official requests for concurrent Build calls.
            with self.locale_cache_lock:
                # Reused v212 numeric receipts omit physical gem layout.
                # Supply it only from the already restored, sealed v113
                # source-owner profile snapshot; never guess IDs from the
                # existing name cache or silently narrow the worklist.
                localization_source=outcome
                if verified_profile_compilation is not None:
                    localization_source={**outcome,
                        "source_compilation":verified_profile_compilation}
                credentials=None
                if (localization_source.get("environment_ready") is True and
                        localization_source.get("environment_installed") is True):
                    try:
                        credentials=self.source_credential_store.load()
                    except (local_source_keys.CredentialBlocked,OSError):
                        pass
                localization=official_ko_env.build_for_environment(
                    self.root,game_build,localization_source,
                    target_ilevel=target_ilevel,
                    **({"preparation_roles":prep_roles} if prep_roles else {}),
                    **({"credentials":credentials} if credentials else {}))
        except (official_ko_env.LocalizationBlocked,
                environment_manifest.EnvironmentBlocked,
                OSError,ValueError,TypeError,KeyError):
            localization={
                "schema":official_ko_env.SCHEMA,
                "game_build":game_build,
                "status":"OFFICIAL_KO_SOURCE_OR_CACHE_REQUIRES_REVIEW",
                "native_calls_now":0,"network_calls_now":0}
        return {**outcome,"official_ko_localization":localization}

    def discover_season_myth_target(self, game_build=None, observed_simc_build=None):
        """Source-only: existing v216/v163 active raid + ONE optional Wago CSV.

        The returned level is a candidate for the user's *default*, not an
        installed G/J/F/O/B/T environment. The normal Build must still verify.
        A missing source requires user ilvl input instead of an old 334 guess.
        """
        requested_build=game_build
        discovered=None
        if game_build is None:
            try:
                discovered=retail_build_source.discover(region="KR")
                game_build=discovered["game_build"]
            except retail_build_source.RetailVersionBlocked:
                return {
                    "schema":"v113_myth_default_source_discovery_v1",
                    "status":"MYTH_TARGET_SOURCE_PENDING",
                    "reason_code":"RETAIL_LIVE_GAME_BUILD_UNAVAILABLE",
                    "game_build":None,"target_ilevel":None,
                    "manual_target_ilevel_allowed":True,
                    "environment_ready":False,"native_calls":0}
        if observed_simc_build is not None and observed_simc_build!=game_build:
            return {"schema":"v113_myth_default_source_discovery_v1",
                    "status":"SIMC_CURRENT_GAME_BUILD_MISMATCH",
                    "game_build":game_build,"observed_simc_build":observed_simc_build,
                    "retail_build_reverified":discovered is not None,
                    "environment_ready":False,"native_calls":0}
        def pending(reason):
            return {
                "schema":"v113_myth_default_source_discovery_v1",
                "status":"MYTH_TARGET_SOURCE_PENDING",
                "reason_code":reason,"game_build":game_build,
                "retail_build_reverified":discovered is not None,
                "target_ilevel":None,"manual_target_ilevel_allowed":True,
                "environment_ready":False,"native_calls":0}
        try:
            credentials=self.source_credential_store.load()
        except (local_source_keys.CredentialBlocked,OSError):
            return pending("MYTH_TARGET_AUTHENTICATED_SOURCE_CREDENTIALS_UNAVAILABLE")
        # The v163 active raid comes from authenticated source discovery.
        # Do not collect ten large CSV files when that join cannot be run.
        if not credentials:
            return pending("MYTH_TARGET_ACTIVE_RAID_SOURCE_CREDENTIALS_MISSING")
        try:
            with self.season_source_lock:
                collected=environment_build.collect_wago_new_season_source(
                    sessions_root=self.root,expected_game_build=game_build,
                    credentials=credentials,representative_request=None,
                    g_probe_character=None,myth_target_source_only=True)
                joined=collected.get("season_join") or {}
                if (joined.get("status")!=
                    "DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING"
                    or type(joined.get("source_scope")) is not dict
                    or not joined.get("candidate_path")):
                    return pending("MYTH_TARGET_V163_ACTIVE_RAID_JOIN_PENDING")
                # Original v217 Wago receipt/stage is reused. Do not append
                # CurrencyTypes to the ten immutable v161 mandatory tables.
                folder=pathlib.Path(collected["snapshot_receipt_path"]).parent
                expected=(self.root/"_fresh_season_sources"/
                          ("wago_"+game_build)/"wago").resolve()
                if folder.resolve()!=expected or folder.is_symlink():
                    return pending("MYTH_TARGET_ORIGINAL_WAGO_SCOPE_MISMATCH")
                source=myth_target_source.collect(folder,game_build)
                target=myth_target_source.myth_target_candidate(
                    folder,game_build,
                    active_season_scope=joined["source_scope"])
        except (environment_build.EnvironmentBuildBlocked,
                myth_target_source.TargetSourceBlocked,
                OSError,ValueError,KeyError,TypeError) as exc:
            code=str(exc).split(":",1)[0]
            return pending(code if re.fullmatch(r"[A-Z][A-Z0-9_]{0,100}",code)
                           else "MYTH_TARGET_SOURCE_COLLECTION_PENDING")
        return {
            **target,
            "schema":"v113_myth_default_source_discovery_v1",
            "status":(
                "MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE"
                if target.get("status")==
                    "MYTH_TRACK_TARGET_SOURCE_MATCH_UNADMITTED"
                else "MYTH_TARGET_SOURCE_PENDING"),
            "game_build":game_build,
            "retail_build_reverified":discovered is not None,
            "retail_build_source_sha256":(
                discovered["source_sha256"] if discovered else None),
            "optional_currency_network_calls_now":source["network_calls_now"],
            "manual_target_ilevel_allowed":True,
            "environment_ready":False,"native_calls":0}

    def build_season_environment(self, game_build=None, target_ilevel=334,
                                 native_G_binary=None, simc_revision_hint=None,
                                 auto_native_F_requested=False,
                                 auto_native_O_requested=False,
                                 consumable_native_binary=None,
                                 selected_flask_item_id=None,
                                 selected_oil_item_ids_by_hand=None,
                                 auto_select_observed_F_no_oil=False,
                                 auto_initial_core_build=False,
                                 auto_initial_core_simc_binary=None,
                                 prefer_installed_variant=False,
                                 existing_special_gem_id=None,
                                 source_target_socket_count=None,
                                 socket_profile_spec=None,
                                 refresh_reason=None,
                                 auto_myth_target_source_build=None,
                                 auto_myth_target_source_sha256=None,
                                 reference_G_track="general", progress=None, observed_simc_build=None):
        """Run original v216 with season inputs, never a user DPS scenario.

        One deterministic one-spec reference G probe is NOT season-level
        validation, Fury-TG proof or a user character/profile input.
        """
        # Presentation-only observer; never participates in input/cache identity.
        notify=progress if progress is not None else lambda phase: None
        if reference_G_track not in ("general","fury_dual_2h"):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_G_REFERENCE_TRACK_INVALID")
        # One normal user Build: first try verified v212 reuse; only on a
        # cache miss invoke existing receipt-backed G/F stages. Explicit
        # advanced selections remain separate and require their own proof.
        if (type(auto_initial_core_build) is not bool or
                (not auto_initial_core_build and
                 auto_initial_core_simc_binary is not None) or
                (auto_initial_core_build and (
                    native_G_binary is not None or
                    consumable_native_binary is not None or
                    auto_native_F_requested or auto_native_O_requested or
                    auto_select_observed_F_no_oil or
                    selected_flask_item_id is not None or
                    bool(selected_oil_item_ids_by_hand)))):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_INITIAL_CORE_ADVANCED_SELECTION_CONFLICT")
        binary=None
        for label,requested in (
                ("SEASON_NATIVE_G_BINARY_INVALID",native_G_binary),
                ("SEASON_NATIVE_F_O_BINARY_INVALID",consumable_native_binary)):
            if requested is None:
                continue
            supplied=pathlib.Path(requested).expanduser()
            if supplied.is_symlink() or not supplied.is_file():
                raise environment_manifest.EnvironmentBlocked(label)
            resolved=supplied.resolve()
            if binary is not None and resolved!=binary:
                raise environment_manifest.EnvironmentBlocked(
                    "SEASON_NATIVE_G_F_O_BINARY_MISMATCH")
            binary=resolved
        # Source-bound oil selection, not a backdoor for CHMV numbers.
        # An absent oil map is an explicit NONE for a selected F, while a
        # positive map must be reconciled to physical v281/v286 originals.
        selected_oils=(
            {} if selected_oil_item_ids_by_hand is None
            else selected_oil_item_ids_by_hand)
        if (type(selected_oils) is not dict or len(selected_oils)>2
                or not set(selected_oils)<={"main_hand","off_hand"}
                or any(type(v) is not int or v<=0 or v>999999999
                       for v in selected_oils.values())
                or (selected_oils and selected_flask_item_id is None)):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_SELECTED_OIL_PHYSICAL_IDS_AND_FLASK_REQUIRED")
        if auto_select_observed_F_no_oil and (
                selected_flask_item_id is not None or selected_oils
                or not auto_native_F_requested or auto_native_O_requested):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_AUTO_F_REQUIRES_EXPLICIT_F_NATIVE_AND_NO_OIL")
        if consumable_native_binary is not None and not (
                auto_native_F_requested or auto_native_O_requested):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_F_O_BINARY_WITHOUT_MEASUREMENT_SELECTION")
        # Prefer verified original installation on an unchanged season.
        # Explicit selected items, Native requests and season/content changes
        # still use original fresh v216 validation; no automatic reapproval.
        if refresh_reason not in (None,"season_change","expansion_change",
                                  "item_content_change"):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_REFRESH_REASON_INVALID")
        if (source_target_socket_count is not None and
                (type(source_target_socket_count) is not int or
                 not 4<=source_target_socket_count<=64)):
            raise environment_manifest.EnvironmentBlocked(
                "SEASON_DECLARED_SOCKET_COUNT_INVALID")
        reference_key=("warrior","fury") if reference_G_track=="fury_dual_2h" else (
            "paladin","retribution")
        probe_race="dwarf"
        selected_weapon_form=None
        if socket_profile_spec is not None:
            try:
                cls,spec,selected_weapon_form=weapon_contracts.parse_representative_scope_key(
                    socket_profile_spec)
                key=(cls,spec)
            except ValueError:
                key=()
            if (key not in sessions.SUPPORTED
                    or (existing_special_gem_id is None and
                        (source_target_socket_count is None or
                         (source_target_socket_count<=4 and selected_weapon_form is None)))
                    or (key==("warrior","fury"))!=(reference_G_track=="fury_dual_2h")):
                raise environment_manifest.EnvironmentBlocked(
                    "SEASON_SOCKET_PROFILE_SPEC_OR_TRACK_INVALID")
            reference_key=key
            # Existing legal starter race; never assume dwarf can be every class.
            probe_race=sessions.source_defaults(key)["race"]
        # Resolve the requested build BEFORE any installed source reuse.
        # Without an explicit build, recheck Blizzard's inexpensive version
        # endpoint once. Never silently treat the newest installed *past*
        # build as the currently active Retail season after a patch.
        notify("CHECK_BUILD")
        requested_game_build=game_build
        discovered_build=None
        if game_build is None:
            try:
                discovered_build=retail_build_source.discover(region="KR")
            except retail_build_source.RetailVersionBlocked as exc:
                raise environment_manifest.EnvironmentBlocked(str(exc)) from exc
            game_build=discovered_build["game_build"]
        version_network_calls=1 if discovered_build is not None else 0
        if observed_simc_build is not None and observed_simc_build!=game_build:
            raise SimcLiveBuildMismatch(observed_simc_build,game_build)
        # Validation-only provenance guard; does not authorize G/J/F/O,
        # install a source or create a new cache key.
        if (auto_myth_target_source_build is not None and
                auto_myth_target_source_build!=game_build):
            raise environment_manifest.EnvironmentBlocked(
                "MYTH_TARGET_LIVE_GAME_BUILD_CHANGED_REDISCOVER")
        # The preflight's observed CSV SHA previously stopped at the browser.
        # Pin it to the unchanged same-build original BEFORE an installed
        # v212 cache hit or a new G/J/F/O source collection is considered.
        # A manual ilvl has no such source pin or new dependency.
        if auto_myth_target_source_sha256 is not None:
            if auto_myth_target_source_build is None:
                raise environment_manifest.EnvironmentBlocked(
                    "MYTH_TARGET_SOURCE_SHA_REQUIRES_VERIFIED_BUILD")
            candidate_folder=(self.root/"_fresh_season_sources"/
                              ("wago_"+game_build)/"wago")
            try:
                with self.season_source_lock:
                    source_doc=myth_target_source.verify(
                        candidate_folder,game_build)
            except (myth_target_source.TargetSourceBlocked,
                    OSError,ValueError,KeyError,TypeError) as exc:
                raise environment_manifest.EnvironmentBlocked(
                    "MYTH_TARGET_SOURCE_IDENTITY_CHANGED_REDISCOVER") from exc
            if source_doc["sha256"]!=auto_myth_target_source_sha256:
                raise environment_manifest.EnvironmentBlocked(
                    "MYTH_TARGET_SOURCE_IDENTITY_CHANGED_REDISCOVER")
        evidence=getattr(notify,"evidence",lambda phase,status:None)
        evidence("CHECK_BUILD","VERIFIED")
        notify("CHECK_EXISTING")
        automatic_layout_rebuild=None
        # Only a selected user preparation request may reuse before its
        # requested measurement. No refresh or default flask is inferred.
        selected_reuse=(prefer_installed_variant is True and
            refresh_reason is None and selected_flask_item_id is not None and
            not auto_initial_core_build)
        selected_layout={"special_gem_id":existing_special_gem_id,
                         "socket_total":(source_target_socket_count
                            if source_target_socket_count is not None else
                            (5 if existing_special_gem_id is not None else 4)),
                         **({"representative_spec":socket_profile_spec}
                            if socket_profile_spec is not None else {})}
        if selected_reuse or (refresh_reason is None and native_G_binary is None and
            consumable_native_binary is None and
            not auto_native_F_requested and not auto_native_O_requested and
            selected_flask_item_id is None and not selected_oils and
            not auto_select_observed_F_no_oil and
            existing_special_gem_id is None and socket_profile_spec is None):
            resolution=None
            if selected_reuse:
                with self.season_source_lock:
                    prior,resolution=_resolve_unqualified_installed_layout(
                        self.root,game_build,target_ilevel,reference_G_track,
                        selected_layout["socket_total"],
                        selected_flask_item_id=selected_flask_item_id,
                        selected_oils=selected_oils,
                        special_gem_id=existing_special_gem_id,
                        representative_spec=socket_profile_spec)
                if prior is None:
                    if resolution["status"] in ("DIFFERENT_VERIFIED_RUNTIME_INPUTS",
                                                "DISTINCT_FLASK_CHOICES"):
                        raise InstalledFjSelectionRequired(
                            game_build,(discovered_build or {}).get("source_sha256"),
                            target_ilevel,resolution)
                    automatic_layout_rebuild={
                        **resolution,"fallback":"ORIGINAL_SOURCE_BUILD"}
            else:
                try:
                    with self.season_source_lock:
                        prior=environment_build.find_verified_installed_season_environment(
                            self.root,target_ilevel,expected_game_build=game_build,
                            require_unique_unqualified=True,
                            required_reference_G_track=reference_G_track,
                            required_ordinary_socket_total=(
                                source_target_socket_count
                                if source_target_socket_count is not None else 4))
                except environment_build.EnvironmentBuildBlocked as exc:
                    if str(exc)!="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA":
                        raise
                    with self.season_source_lock:
                        prior,resolution=_resolve_unqualified_installed_layout(
                            self.root,game_build,target_ilevel,reference_G_track,
                            source_target_socket_count if source_target_socket_count is not None else 4)
                    if prior is None:
                        # Preserve the original public live-build evidence and
                        # add only fixed diagnostic codes; no receipt selection.
                        live_sha=(discovered_build or {}).get("source_sha256")
                        if (discovered_build is not None and not
                                re.fullmatch(r"[a-f0-9]{64}",live_sha or "")):
                            raise
                        # The ordinary automatic preparation already authorizes
                        # the original source-owned default build on a cache miss.
                        # Missing proof is not a usable installation: recover from
                        # independently verified sources, not an arbitrary SHA.
                        # Keep real gameplay choices and proven runtime conflicts
                        # blocked; never weaken receipt verification or rewrite it.
                        if (auto_initial_core_build and
                                auto_initial_core_simc_binary is not None and
                                resolution.get("status") in (
                                    "NO_REQUESTED_LAYOUT",
                                    "INSTALLED_LAYOUT_PROOF_UNAVAILABLE",
                                    "RUNTIME_INPUT_PROOF_UNAVAILABLE")):
                            automatic_layout_rebuild={
                                **resolution,"fallback":"ORIGINAL_SOURCE_BUILD"}
                        else:
                            raise InstalledFjSelectionRequired(
                                game_build,live_sha,target_ilevel,resolution) from exc
            if prior is not None:
                # Carry this request's exact verified v216 result through
                # profile restoration for both single and resolved installs.
                # Never scan again and accidentally restore a different SHA.
                snapshot=(self.restore_verified_fresh_profile(
                    target_ilevel=target_ilevel,game_build=game_build,
                    **({"required_reference_G_track":reference_G_track}
                       if reference_G_track=="fury_dual_2h" else {}),
                    expected_installed_manifest_sha256=prior["installed_manifest_sha256"],
                    _verified_install=prior,
                    **({"selected_oil_item_ids_by_hand":selected_oils}
                       if selected_reuse else {}),
                    required_gem_layout=selected_layout)
                    if type(prior.get("installed_manifest_sha256")) is str
                    else None)
                if resolution is not None and snapshot is None:
                    # A proof accepted moments ago cannot authorize a new
                    # measurement when the selected snapshot disappears.
                    raise InstalledFjSelectionRequired(
                        game_build,(discovered_build or {}).get("source_sha256"),
                        target_ilevel,{"status":"INSTALLED_LAYOUT_PROOF_UNAVAILABLE",
                                       "difference_codes":[]})
                # A sealed profile must match its gems. A verified v212
                # budget without a saved v113 profile is budget-READY only.
                # A user-requested automatic core Build must not get stuck
                # returning budget-only READY forever: continue into the
                # ORIGINAL v216 Build to recover the missing profile using
                # existing sealed sources/cache where possible.
                digest=prior.get("installed_manifest_sha256")
                has_profile=(type(digest) is str and
                    (self.root/"_fresh_season_sources"/("wago_"+game_build)/
                     "fresh_source"/("v113_profile_"+digest[:20]+".json")).exists())
                if snapshot is not None or (
                        not has_profile and not auto_initial_core_build):
                    evidence("CHECK_EXISTING","REUSED")
                    evidence("RECONCILE_BUDGET","REUSED")
                    # An exact selected-user layout with its sealed runtime
                    # profile is preparation, not a common-season update.
                    # Keep optional maintenance on the ordinary explicit Build
                    # and the dedicated equipment/option recovery paths.
                    selected_profile_reuse=selected_reuse and snapshot is not None
                    optional_emb={}
                    optional_enchants={}
                    optional_consumables={}
                    supplemental_enchants={}
                    if type(digest) is str and not selected_profile_reuse:
                        notify("WAIT_SOURCE_LOCK")
                        with self.season_source_lock:
                            notify("UPDATE_EXISTING_OPTIONS")
                            if snapshot is not None:
                                from v995_optional_consumable_refresh import refresh_for_snapshot
                                optional_consumables=refresh_for_snapshot(
                                    self.root,game_build,digest,target_ilevel,snapshot)
                            optional_emb=environment_build.refresh_existing_embellishments(
                                stage_root=self.root/"_fresh_season_sources"/("wago_"+game_build),
                                installed_manifest_sha256=digest)
                            if prior.get("optional_permanent_enchants_status"):
                                optional_enchants=environment_build.refresh_existing_permanent_enchant_source(
                                    sessions_root=self.root,game_build=game_build,target_ilevel=target_ilevel,
                                    installed_manifest_sha256=digest,
                                    **({"profile_context":snapshot,
                                        "binary":auto_initial_core_simc_binary}
                                       if (snapshot is not None and
                                           auto_initial_core_build and
                                           auto_initial_core_simc_binary is not None) else {}))
                        if snapshot is not None:
                            from v996_supplemental_enchant_registration import refresh_snapshot
                            supplemental_enchants=refresh_snapshot(self.root,game_build,digest,snapshot)
                    optional_native=optional_enchants.get("native_calls",0)
                    total_network=(version_network_calls+optional_emb.get("network_calls",0)
                                   +optional_enchants.get("network_calls",0)
                                   +optional_consumables.get("network_calls",0))
                    notify("FINALIZE_ENVIRONMENT")
                    return self._with_verified_ko_localization(
                        game_build,target_ilevel,{**prior,
                    **({"automatic_installed_layout_resolution":resolution}
                       if resolution is not None else {}),
                    "verified_v113_profile_source_restored":snapshot is not None,
                    **({"optional_consumable_refresh":optional_consumables} if optional_consumables else {}),
                    **({"supplemental_enchant_refresh":supplemental_enchants} if supplemental_enchants else {}),
                    **({"optional_embellishment_refresh":optional_emb} if optional_emb else {}),
                    **({"optional_permanent_enchant_refresh":optional_enchants} if optional_enchants else {}),
                    "network_calls":total_network,
                    **({"new_native_calls":optional_native} if optional_native else {}),
                    "web_environment_scope":{
                    "schema":"v113_web_season_environment_build_scope_v1",
                    "game_build":game_build,
                    "game_build_source":"PREVIOUS_V217_VERIFIED_INSTALL",
                    "game_build_resolution":(
                        "BLIZZARD_PUBLIC_RETAIL_KR"
                        if discovered_build is not None
                        else "EXPLICIT_GAME_BUILD"),
                    "requested_game_build":requested_game_build,
                    "active_season_reverified_in_this_lookup":
                        discovered_build is not None,
                    "retail_build_source_sha256":(
                        discovered_build["source_sha256"]
                        if discovered_build is not None else None),
                    "retail_version_network_calls":version_network_calls,
                    "target_ilevel":target_ilevel,
                    "reference_G_track":reference_G_track,
                    "reference_G_track_requested":reference_G_track,
                    **({"selected_flask_item_id":selected_flask_item_id,
                        "selected_oil_item_ids_by_hand":dict(selected_oils),
                        "source_target_socket_count":selected_layout["socket_total"],
                        "existing_special_gem_id":existing_special_gem_id,
                        "socket_profile_spec":socket_profile_spec}
                       if selected_reuse else {}),
                    "environment_ready":True,"environment_installed":True,
                    "native_calls":optional_native,"network_calls":total_network,
                    "dps_optimization_started":False,
                    "reused_verified_installed_season":True,
                    **({"selected_variant_reused":True,
                        "selected_profile_reused_without_optional_refresh":selected_profile_reuse}
                       if selected_reuse else {}),
                    "auto_initial_core_build_requested":
                        auto_initial_core_build,
                    "auto_initial_core_native_skipped_existing_ready":
                        auto_initial_core_build,
                    "refresh_reason":None}},
                        verified_profile_compilation=(
                            snapshot.get("source_compilation")
                            if snapshot is not None else None))
        # Immutable by-build Wago stage cannot be silently replayed to
        # claim new item content at the exact same game build. The existing
        # targeted static correction path must handle a confirmed hotfix.
        # An explicit season/expansion event must never read a pre-event
        # same-build v217 Wago source receipt as though freshly observed.
        # The original stage identity is build-scoped, not season-event-
        # scoped. Preserve the immutable source/cache and fail closed until
        # an exact source correction/refresh identity is supplied.
        if refresh_reason is not None:
            prior=(self.root/"_fresh_season_sources"/("wago_"+game_build)/
                   ".stage_receipts"/"fresh-wago-db2.json")
            if prior.exists() or prior.is_symlink():
                if refresh_reason=="item_content_change":
                    raise environment_manifest.EnvironmentBlocked(
                        "SAME_BUILD_CONTENT_CHANGE_EXACT_SOURCE_CORRECTION_REQUIRED")
                raise environment_manifest.EnvironmentBlocked(
                    "SAME_BUILD_SEASON_EVENT_EXACT_SOURCE_REFRESH_REQUIRED")
        if auto_initial_core_build:
            # Resolve an executable only on a cache miss. A verified READY
            # install does not need its original SimC binary to be present.
            if auto_initial_core_simc_binary is None:
                raise environment_manifest.EnvironmentBlocked(
                    "SEASON_INITIAL_CORE_SIMC_BINARY_REQUIRED")
            supplied=pathlib.Path(auto_initial_core_simc_binary).expanduser()
            if supplied.is_symlink() or not supplied.is_file():
                raise environment_manifest.EnvironmentBlocked(
                    "SEASON_INITIAL_CORE_SIMC_BINARY_INVALID")
            binary=supplied.resolve()
            native_G_binary=binary
            consumable_native_binary=binary
            auto_native_F_requested=True
            auto_select_observed_F_no_oil=True
        notify("WAIT_SOURCE_LOCK")
        with self.season_source_lock:
            notify("BUILD_ENVIRONMENT")
            # Only on a season cache miss, read the Windows user's
            # Credential Manager. No environment-variable mutation, process
            # spawning, receipt writing or API response contains these keys.
            # A missing local entry preserves the original optional v216
            # environment-variable path for developer CI and legacy uses.
            source_credentials=self.source_credential_store.load()
            # Internal packaged season source: no user numbers or new Native
            # probes. Missing exact-build data stays PENDING in original v216.
            nominal_source=(
                physical_gems.load_packaged_season_nominal_source(
                    game_build=game_build,need=environment_build.need))
            observed=environment_build.build_environment(
                sessions_root=self.root,session_folder=None,user=None,
                binary=binary,revision=None,static_cache=None,
                source_catalog_path=None,bootstrap_result=None,
                **({"stage_observer":progress} if progress is not None else {}),
                fresh_collection_inputs={
                    "expected_game_build":game_build,
                    "representative_request":{
                        "class":reference_key[0],"spec":reference_key[1],
                        "target_ilevel":target_ilevel,
                        **({"weapon_form":selected_weapon_form}
                           if selected_weapon_form is not None else {})},
                    "g_probe_character":{"race":probe_race},
                    "simc_revision_hint":simc_revision_hint,
                    **({"credentials":source_credentials}
                       if source_credentials is not None else {}),
                    "auto_native_F_requested":auto_native_F_requested,
                    "auto_native_O_requested":auto_native_O_requested,
                    "auto_native_G_requested":native_G_binary is not None,
                    **({"reuse_installed_reference_G":True}
                       if selected_reuse and native_G_binary is not None else {}),
                    **({"common_preparation_source_provider":lambda reference,request:
                            _verified_common_preparation_sources(self.root,reference,request)}
                       if refresh_reason is None and native_G_binary is not None and
                          (selected_reuse or auto_initial_core_build or
                           (prefer_installed_variant and auto_select_observed_F_no_oil))
                       else {}),
                    # Only this ordinary USER default mode may defer G
                    # Native if the original source compiler is incomplete.
                    # Advanced explicit G+F probes retain their authority.
                    **({"default_auto_core_build_requested":True}
                       if auto_initial_core_build else {}),
                    # Cold-start always collects the same-build ordinary
                    # four-stat source, even without an optional special
                    # gem ID. This does not place gems or approve J; the
                    # original v221/v266/v230/v232 owner retains that gate.
                    "auto_four_stat_source_requested":True,
                    # Explicit flask choice + no selected oil. Normal v216
                    # checks the same-build physical F and original Native
                    # receipts BEFORE any official v222 install. Do not
                    # pass an unverified F amount or a receipt from HTTP.
                    **({"selected_budget_items":{
                        "flask_item_id":selected_flask_item_id,
                        "oil_item_ids_by_hand":dict(selected_oils)}}
                       if selected_flask_item_id is not None else {}),
                    **({"auto_select_observed_F_no_oil":True}
                       if auto_select_observed_F_no_oil else {}),
                    # Default: four source-observed ordinary gems and no
                    # required special. A chosen existing special remains
                    # optional; all effects are delegated to SimC.
                    "source_selected_gem_roles":{
                        "special_gem_id":existing_special_gem_id,
                        "ordinary_gem_ids":None},
                    "source_target_socket_count":(
                        (5 if existing_special_gem_id is not None else 4)
                        if source_target_socket_count is None
                        else source_target_socket_count),
                    **({"source_ordinary_nominal_by_stat":nominal_source}
                       if nominal_source is not None else {})})
        notify("FINALIZE_ENVIRONMENT")
        if observed.get("environment_ready") is True:
            self.remember_verified_fresh_environment(
                observed,required_reference_G_track=reference_G_track)
            self.persist_verified_fresh_profile()
            from v996_supplemental_enchant_registration import refresh_snapshot
            snapshot=self._verified_fresh_profile_result or {}
            install=(snapshot.get("source_compilation") or {}).get("verified_environment_install") or {}
            digest=install.get("manifest_sha256")
            if type(digest) is str:
                supplemental=refresh_snapshot(self.root,game_build,digest,snapshot)
                if supplemental:observed={**observed,"supplemental_enchant_refresh":supplemental}
        if ((observed.get("zero_history_build") or {}).get(
                "selected_preparation_reused_common_sources") is True
                and automatic_layout_rebuild is not None):
            automatic_layout_rebuild={**automatic_layout_rebuild,
                                      "fallback":"VERIFIED_COMMON_SOURCE_PREPARATION"}
        return self._with_verified_ko_localization(
            game_build,target_ilevel,{**observed,
            **({"automatic_installed_layout_resolution":automatic_layout_rebuild}
               if automatic_layout_rebuild is not None else {}),
            "web_environment_scope":{
            "schema":"v113_web_season_environment_build_scope_v1",
            "game_build":game_build,"target_ilevel":target_ilevel,
            "game_build_source":(
                "BLIZZARD_PUBLIC_RETAIL_KR" if discovered_build is not None
                else "EXPLICIT_GAME_BUILD"),
            "retail_build_source_sha256":(
                discovered_build["source_sha256"]
                if discovered_build is not None else None),
            "retail_version_network_calls":version_network_calls,
            "active_season_reverified_in_this_lookup":
                discovered_build is not None,
            "internal_numeric_probe":"/".join(reference_key),
            **({"socket_profile_spec":socket_profile_spec}
               if socket_profile_spec is not None else {}),
            "reference_G_track_requested":reference_G_track,
            "numeric_probe_not_whole_season_G_certification":True,
            "local_native_G_requested":native_G_binary is not None,
            "F_O_native_binary_configured":consumable_native_binary is not None,
            "auto_native_F_requested":auto_native_F_requested,
            "auto_native_O_requested":auto_native_O_requested,
            "selected_flask_item_id":selected_flask_item_id,
            "selected_oil_item_ids_by_hand":dict(selected_oils),
            "existing_special_gem_id":existing_special_gem_id,
            "explicit_no_oil_with_selected_flask":
                selected_flask_item_id is not None and not selected_oils,
            "auto_select_observed_F_no_oil":
                auto_select_observed_F_no_oil,
            "auto_initial_core_build_requested":auto_initial_core_build,
            "auto_initial_core_native_requested_on_cache_miss":
                auto_initial_core_build,
            "four_stat_ordinary_default_requested":True,
            "four_stat_ordinary_source_requested":True,
            "ordinary_nominal_source_sha256":(
                nominal_source["source_sha256"]
                if nominal_source is not None else None),
            "ordinary_nominal_source_only_not_approved":
                nominal_source is not None,
            "source_target_socket_count":(
                (5 if existing_special_gem_id is not None else 4)
                if source_target_socket_count is None else
                source_target_socket_count),
            "declared_gem_profile_native_verified_here":False,
            "special_gem_effect_verified_here":False,
            "dps_optimization_started":False,
            "user_character_or_trinkets_required":False,
            "environment_installed":observed.get("environment_installed") is True,
            "environment_ready":observed.get("environment_ready") is True}})

    def collect_fresh_source(self, build, controls, revision_hint=None, *,
                             measure_fury_G_source_only=False, binary=None):
        # Reuse the product's existing user validator; never ask users for
        # internal source filenames, SHA, tier IDs or G seed vectors.
        # Prevalidate the requested DPS/ilvl BEFORE expensive HTTP.
        user=sessions.user_scenario(controls)
        character=user["character"]
        requested={"class":character["class"],"spec":character["spec"],
                   "target_ilevel":user["target"]["ilevel"],
                   **({"weapon_form":user["weapon_form"]} if "weapon_form" in user else {})}
        if measure_fury_G_source_only:
            # One *explicit* existing v277/v236 measurement for the
            # different dual-twohand G track, never F/O or user DPS.
            # Its numerical receipt is not a v212 user budget/install.
            if ((character["class"],character["spec"])!=("warrior","fury")
                    or user["target"]["final_T"] is not None or
                    type(binary) is not str or not binary):
                raise environment_manifest.EnvironmentBlocked(
                    "FRESH_FURY_G_SOURCE_ONLY_EXACT_USER_BINARY_REQUIRED")
            source_binary=pathlib.Path(binary).expanduser()
            if source_binary.is_symlink() or not source_binary.is_file():
                raise environment_manifest.EnvironmentBlocked(
                    "FRESH_FURY_G_SOURCE_ONLY_SIMC_BINARY_INVALID")
            source_binary=source_binary.resolve()
            with self.season_source_lock:
                result=environment_build.build_environment(
                    sessions_root=self.root,session_folder=None,user=None,
                    binary=source_binary,revision=None,static_cache=None,
                    source_catalog_path=None,bootstrap_result=None,
                    fresh_collection_inputs={
                        "expected_game_build":build,
                        "representative_request":requested,
                        "g_probe_character":{"race":character["race"]},
                        "simc_revision_hint":revision_hint,
                        "auto_native_G_requested":True,
                        "auto_native_F_requested":False,
                        "auto_native_O_requested":False})
            if (result.get("environment_ready") is True or
                    result.get("environment_installed") is True):
                raise environment_manifest.EnvironmentBlocked(
                    "FRESH_FURY_G_PROBE_MUST_NOT_INSTALL_ENVIRONMENT")
            observed_G=result.get("native_G_numeric_source")
            return {**result,
                    "fury_G_source_only_requested":True,
                    "fury_G_numeric_observed_source_only":(
                        type(observed_G) is dict and
                        observed_G.get("status")==
                            "G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"),
                    "fury_G_budget_admitted":False,
                    "fury_G_native_new_calls":result.get("native_calls",0),
                    "fury_G_user_dps_started":False}
        if binary is not None:
            raise environment_manifest.EnvironmentBlocked(
                "FRESH_SOURCE_NATIVE_NOT_EXPLICITLY_REQUESTED")
        # One request per exact build at a time. v217 reuses source bytes.
        # With no full pinned SimC item_data, one-spec stays PENDING/Native0.
        with self.season_source_lock:
            return environment_build.build_environment(
                sessions_root=self.root,session_folder=None,user=user,
                binary=None,revision=None,static_cache=None,
                source_catalog_path=None,bootstrap_result=None,
                fresh_collection_inputs={
                    "expected_game_build":build,
                    "representative_request":requested,
                    "g_probe_character":{
                        "race":character["race"],
                        "talents":character["talents"]},
                    "simc_revision_hint":revision_hint})

    def source_catalog_path(self):
        """Use the packaged v213 artifact when present; legacy source remains fallback."""
        candidate=pathlib.Path(__file__).resolve().parents[1]/"data"/"current_season_source_to_catalog.json"
        return candidate if candidate.is_file() else None


    def installed_oil_loadouts(self, ilevel, game_build=None):
        """List complete, sealed local oil combinations; no new approval/Native."""
        if type(ilevel) is not int or not 1<=ilevel<=1000 or (
            game_build is not None and
            re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_OIL_CHOICES_SCOPE_INVALID")
        base=self.root/"_fresh_season_sources"
        build=game_build or self._current_fresh_game_build
        if build is None and base.is_dir() and not base.is_symlink():
            # One stored build is NOT evidence that Retail is still on it.
            folders=[p.name[5:] for p in base.iterdir()
                     if p.is_dir() and not p.is_symlink() and
                     re.fullmatch(r"wago_\d+(?:\.\d+){3}",p.name)]
            if len(folders)==1:
                build=folders[0]
        result={"schema":"v113_verified_installed_oil_loadouts_v1",
                "status":"NO_VERIFIED_OIL_LOADOUTS",
                "game_build":build,"target_ilevel":ilevel,
                "items":[],"verified_flasks":[],
                "verified_base_flask_installs":[],
                "verified_gem_installs":[],
                "gem_preparation_source":{"items":[],"status":"SOURCE_PREPARATION_PENDING"},
                "verified_base_fj_collision_diagnostics":[],
                "native_calls":0,"network_calls":0}
        if build is None:
            result["status"]="SELECT_LOCAL_INSTALLED_BUILD"
            return result
        stage_root=base/("wago_"+build)
        common_optional=_v1054_common_optional_preparation(stage_root,build)
        common_enchants=environment_build.common_enchant_preparation_rows(stage_root,build)
        # Source preparation choices are NOT installed/runtime oil options.
        # Reuse the original candidate receipt once, independently of F/J/O.
        preparation=oil_preparation.preparation_options_from_sealed_stage(
            stage_root=stage_root,game_build=build)
        result["oil_preparation_source"]=preparation
        flask_preparation_by_id,conflicting_flask_preparation,default_F_item=(
            _flask_preparation_from_sealed_sources(stage_root,build))
        docs=stage_root/"fresh_source"
        candidates=[]
        # Browse every local install receipt: arbitrary first-64 truncation
        # hid valid F/O variants. Exact per-receipt SHA and v113 profile
        # verification below keep this read-only, without fresh Native/HTTP.
        for path in (docs.glob("v212_installed_*.json")
                     if docs.is_dir() and not docs.is_symlink() else ()):
            if (path.is_symlink() or not path.is_file() or
                re.fullmatch(r"v212_installed_[a-f0-9]{20}\.json",path.name)
                    is None):continue
            try:candidates.append((path.stat().st_mtime,path))
            except OSError:continue
        seen=set()
        flasks_by_id={}
        conflicting_flasks=set()
        prep_by_id={}
        conflicting_gems=set()
        # The compact source cohort is produced before installation. Use
        # the existing rank policy and current target bounds, independent
        # of all prior target-level F/J/O and runtime profile receipts.
        direct_gem_source=False
        common_rows={}
        for rank in environment_build.iter_primary_gem_preparation_sources(stage_root,build):
            raw_rows={row["item_id"]:row for row in rank["candidate_rows"]
                      if type(row) is dict and type(row.get("item_id")) is int}
            rows={row["physical_item_id"]:(row,raw_rows[row["physical_item_id"]])
                  for row in _special_gem_preparation_rows(rank,game_build=build,
                      simc_revision=rank["simc_revision"],target_ilevel=ilevel)}
            if not direct_gem_source:
                common_rows=rows
                direct_gem_source=True
            else:
                # Different verified cohorts are not interchangeable just
                # because their display names match. Withhold disagreements
                # (including changed preferred-rank membership) per ID.
                common_rows={i:row for i,row in common_rows.items()
                             if rows.get(i)==row}
        if direct_gem_source:
            prep_by_id={i:row[0] for i,row in common_rows.items()}
        other_level_gem_locators=[]
        verified_layout_inputs={}

        def project_gem_preparation(doc,profile_doc):
            runtime=profile_doc.get("environment_result")
            compilation=(runtime.get("source_compilation")
                         if type(runtime) is dict else None)
            for row in _special_gem_preparation_rows(
                    (compilation or {}).get("primary_gem_rank_source_unadmitted"),
                    game_build=build,simc_revision=doc.get("simc_revision"),
                    target_ilevel=ilevel):
                i=row["physical_item_id"]
                if i in conflicting_gems:continue
                prior=prep_by_id.get(i)
                if prior is not None and prior!=row:
                    prep_by_id.pop(i,None);conflicting_gems.add(i)
                else:prep_by_id[i]=row

        # Each receipt is admitted independently, never by comparison
        # against another installation with the same F/J.
        for _,path in sorted(candidates,key=lambda p:(-p[0],str(p[1]))):
            try:
                if path.stat().st_size>environment_build.MAX_RECEIPT_BYTES:
                    continue
                # The initial read is only a locator/scope filter. The
                # exact v216 owner verifies the installation and returns
                # the very documents it authenticated; never project the
                # unverified preview or repeat its full manifest checks.
                preview,_=environment_manifest.read_json(
                    path,environment_build.MAX_RECEIPT_BYTES)
                key=preview.get("manifest_sha256") if type(preview) is dict else None
                if (type(key) is not str or not re.fullmatch(r"[a-f0-9]{64}",key)
                    or preview.get("game_build")!=build
                    or path.name!="v212_installed_"+key[:20]+".json"):
                    continue
                origin_level=preview.get("target_ilevel")
                if type(origin_level) is not int or not 1<=origin_level<=1000:
                    continue
                # Without a saved v113 profile the user's plan cannot resume.
                snapshot=docs/("v113_profile_"+key[:20]+".json")
                if (snapshot.is_symlink() or not snapshot.is_file() or
                    not 0<snapshot.stat().st_size<=8_000_000):continue
                if origin_level!=ilevel:
                    # Locate optional SAME-BUILD gem source only. No old
                    # level supplies an install, budget, oil or flask here.
                    if not direct_gem_source:
                        other_level_gem_locators.append((origin_level,key,snapshot))
                    continue
                matched=environment_build.find_verified_installed_season_environment(
                    self.root,ilevel,expected_game_build=build,
                    expected_installed_manifest_sha256=key,
                    exact_catalog_documents=True)
                if matched is None:continue
                doc,_=matched
                if doc["manifest_sha256"]!=key:continue
                # O=0 and positive O are both browseable, but only from
                # the exact authenticated receipt, never the locator read.
                positive=doc.get("official_O_physical_source")
                ids=(positive["selected_oil_item_ids_by_hand"]
                     if type(positive) is dict else {})
                # Authenticate the exact saved profile once for all F/J/O
                # projections. Each request still verifies original files.
                profile_doc=_verified_saved_profile_snapshot(docs,doc,snapshot)
                if profile_doc is None:
                    continue
                ordinary_4_gems=_verified_snapshot_gem_layout_matches(
                    profile_doc.get("environment_result"),
                    special_gem_id=None,socket_total=4)
                flask=doc.get("official_F_physical_source")
                # Project exact installed gem layouts from the SAME verified
                # snapshot. No raw source candidate becomes selectable here.
                runtime=profile_doc.get("environment_result")
                compilation=(runtime.get("source_compilation")
                             if type(runtime) is dict else None)
                layout=(compilation.get("physical_gem_layout_unadmitted")
                        if type(compilation) is dict else None)
                if not direct_gem_source:
                    project_gem_preparation(doc,profile_doc)
                if type(layout) is dict and type(flask) is dict:
                    special=layout.get("special_gem_id")
                    sockets=layout.get("socket_total")
                    ordinary=layout.get("ordinary_gem_ids")
                    if ((special is None or
                         type(special) is int and special>0) and
                        type(sockets) is int and 4<=sockets<=64 and
                        type(ordinary) is list and
                        all(type(g) is int and g>0 and g!=special
                            for g in ordinary) and
                        _verified_snapshot_gem_layout_matches(
                            runtime,special_gem_id=special,
                            socket_total=sockets,
                            representative_spec=runtime.get("verified_socket_profile_spec"))):
                        verified_layout_inputs[key]=(doc,snapshot)
                        result["verified_gem_installs"].append({
                            "installed_manifest_sha256":doc["manifest_sha256"],
                            "special_gem_id":special,
                            "socket_total":sockets,
                            **({"socket_profile_spec":environment_manifest.installed_J_layout_scope(doc)["representative_spec"]}
                               if (environment_manifest.installed_J_layout_scope(doc) or {}).get(
                                   "representative_spec") is not None else {}),
                            "flask_item_id":flask["physical_item_id"],
                            # Display metadata from the SAME authenticated
                            # v212/v113 pair; never another receipt or read.
                            "ordinary_gem_item_ids":list(ordinary),
                            **{key:doc["official_"+key] for key in ("J","F")
                               if "official_"+key in doc},
                            **({"simc_revision":doc["simc_revision"]}
                               if "simc_revision" in doc else {}),
                            "selected_oil_item_ids_by_hand":dict(ids),
                            "reference_G_track":doc.get(
                                "official_G_reference_track","general")})
                if type(flask) is dict and not ids and ordinary_4_gems:
                    layout=profile_doc["environment_result"][
                        "source_compilation"]["physical_gem_layout_unadmitted"]
                    gem_ids=layout["ordinary_gem_ids"][:4]
                    quality=flask.get("crafting_quality")
                    if (all(type(item_id) is int and item_id>0
                            for item_id in gem_ids) and
                            type(quality) is int and quality>=0):
                        result["verified_base_flask_installs"].append({
                            "installed_manifest_sha256":doc["manifest_sha256"],
                            "flask_item_id":flask["physical_item_id"],
                            "flask_quality":quality,
                            "ordinary_gem_item_ids":list(gem_ids),
                            "J":doc["official_J"],
                            "F":doc["official_F"],
                            "socket_total":4,
                            "reference_G_track":doc.get(
                                "official_G_reference_track","general"),
                            "simc_revision":doc["simc_revision"],
                            "individually_verified":True})
                if type(flask) is dict:
                    physical=flask["physical_item_id"]
                    if physical not in conflicting_flasks:
                        row={"physical_item_id":physical,
                             "simc_input_token":flask["simc_input_token"],
                             "crafting_quality":flask["crafting_quality"],
                             "F_rating":flask["F_rating"]}
                        prior=flasks_by_id.get(physical)
                        if prior is not None and prior!=row:
                            # One physical ID with inconsistent authenticated
                            # projections is not a user-selectable option.
                            flasks_by_id.pop(physical,None)
                            conflicting_flasks.add(physical)
                        else:
                            flasks_by_id[physical]=row
                if not ids:continue
                # Keep exact independently authenticated installations inside
                # one physical oil menu entry. A user-selected F/G scope can
                # resolve a unique variant without a fresh environment Build.
                variant={
                    "installed_manifest_sha256":doc["manifest_sha256"],
                    "ordinary_four_gem_profile":ordinary_4_gems,
                    "verified_flask_item_id":(
                        flask.get("physical_item_id")
                        if type(flask) is dict else None),
                    "reference_G_track":doc.get("official_G_reference_track",
                                                "general")}
                key=tuple(sorted(ids.items()))
                if key in seen:
                    # Same physical oil hands may have different sealed F/J
                    # budgets. Preserve the legacy one-row oil choice, but
                    # forbid an auto-bind to whichever receipt was newest.
                    for existing in result["items"]:
                        if tuple(sorted(existing[
                                "selected_oil_item_ids_by_hand"].items()))==key:
                            existing["verified_variant_count"]+=1
                            existing["verified_variants"].append(variant)
                            break
                    continue
                seen.add(key)
                description=[]
                for hand,row in sorted(positive["oil_by_hand"].items()):
                    token=row["simc_input_token"].rsplit(":",1)[-1]
                    description.append(
                        ("주무기" if hand=="main_hand" else "보조무기")+
                        " · "+token.replace("_"," ")+
                        " (#"+str(row["physical_item_id"])+")")
                result["items"].append({
                    "installed_manifest_sha256":doc["manifest_sha256"],
                    "selected_oil_item_ids_by_hand":dict(ids),
                    "display_name":" / ".join(description),
                    "oil_item_names_by_id":{
                        str(row["physical_item_id"]):
                            row["simc_input_token"].rsplit(":",1)[-1].replace("_"," ")
                        for row in positive["oil_by_hand"].values()},
                    "verified_variant_count":1,
                    "verified_variants":[variant],
                    "ordinary_four_gem_profile":ordinary_4_gems,
                    "verified_flask_item_id":(
                        flask.get("physical_item_id")
                        if type(flask) is dict else None),
                    "game_build":build,"target_ilevel":ilevel})
            except (OSError,ValueError,TypeError,KeyError,
                    environment_manifest.EnvironmentBlocked):
                continue
        # Only when current-level source choices are absent, recover the
        # existing same-build source cohort from its own authenticated level.
        # Compare all usable fallback projections; never pick a conflicting
        # item by receipt recency. No other-level runtime variant is published.
        if not direct_gem_source and not prep_by_id and not conflicting_gems:
            for origin_level,key,snapshot in other_level_gem_locators:
                try:
                    # Only a locator hint, never approval: an old profile
                    # without the rank field cannot supply this menu.
                    # Canonical v113 JSON uses the literal key spelling.
                    # Avoid full install/catalog/stage authentication for
                    # irrelevant old layouts. Keep at most one bounded
                    # snapshot, reuse its bytes for the real proof.
                    if snapshot.is_symlink() or not snapshot.is_file():
                        continue
                    with snapshot.open("rb") as stream:
                        candidate=stream.read(8_000_001)
                    if (len(candidate)>8_000_000 or
                            b'"primary_gem_rank_source_unadmitted"' not in candidate):
                        continue
                    matched=environment_build.find_verified_installed_season_environment(
                        self.root,origin_level,expected_game_build=build,
                        expected_installed_manifest_sha256=key,
                        exact_catalog_documents=True)
                    if matched is None:continue
                    doc,_=matched
                    if (doc.get("manifest_sha256")!=key or
                            doc.get("game_build")!=build or
                            doc.get("target_ilevel")!=origin_level):
                        continue
                    profile_doc=_verified_saved_profile_snapshot(
                        docs,doc,snapshot,candidate_bytes=candidate)
                    if profile_doc is not None:
                        # Reproject with the REQUESTED level's enchant bounds,
                        # not the level in the original install receipt.
                        project_gem_preparation(doc,profile_doc)
                except (OSError,ValueError,TypeError,KeyError,
                        environment_manifest.EnvironmentBlocked,
                        environment_build.EnvironmentBuildBlocked,
                        stage_engine.StageExecutionBlocked):
                    continue
        _annotate_equivalent_installed_layouts(result,verified_layout_inputs,docs)
        # An original source disagreement is not a static cache correction.
        # Keep all receipts, withhold only the affected new calculation choice.
        conflicting_flasks.update(conflicting_flask_preparation)
        for i,row in flask_preparation_by_id.items():
            installed=flasks_by_id.get(i)
            if installed is not None and any(installed.get(k)!=row[k] for k in
                    ("simc_input_token","crafting_quality")):
                conflicting_flasks.add(i)
        if conflicting_flasks:
            result["conflicting_flask_item_ids"]=sorted(conflicting_flasks)
        for i in conflicting_flasks:flasks_by_id.pop(i,None)
        for i in set(flasks_by_id)|conflicting_flasks:
            flask_preparation_by_id.pop(i,None)
        # One source-sealed cache read for all visible flask/oil IDs.
        # Missing official names retain the historical SimC-token labels.
        oil_ids={item_id for entry in result["items"]
                 for item_id in
                 entry["selected_oil_item_ids_by_hand"].values()}
        special_ids={entry["special_gem_id"]
                     for entry in result["verified_gem_installs"]
                     if entry["special_gem_id"] is not None}
        preparation_ids={row["physical_item_id"] for row in preparation["items"]}
        official_display=official_ko_env.read_display(
            self.root,build,set(flasks_by_id)|oil_ids|special_ids|preparation_ids|
            set(prep_by_id)|set(flask_preparation_by_id)|
            {row["item_id"] for row in (common_optional or {}).get("items",[])}|
            {row["physical_scroll_item_id"] for row in common_enchants})
        if common_enchants:
            result["enchant_preparation_source"]={
                "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
                "game_build":build,"runtime_selectable":False,
                "items":[{**row,**official_display.get(row["physical_scroll_item_id"],{})}
                         for row in common_enchants]}
        if common_optional is not None:
            for row in common_optional["items"]:
                row.update(official_display.get(row["item_id"],{}))
            result["optional_preparation_source"]=common_optional
        official_names={i:r["official_name_ko"] for i,r in official_display.items()}
        # The source default is still only a physical choice even if its
        # exact current-level item also appears in the verified install list.
        if (default_F_item in conflicting_flasks or
                default_F_item not in (set(flask_preparation_by_id)|set(flasks_by_id))):
            default_F_item=None
        if flask_preparation_by_id or default_F_item is not None:
            result["flask_preparation_source"]={
                "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
                "items":[{**row,**official_display.get(i,{})}
                         for i,row in sorted(flask_preparation_by_id.items())],
                **({"automatic_baseline_item_id":default_F_item,
                    "automatic_baseline_basis":"CANONICAL_HIGHEST_SOURCE_QUALITY_FLASK_FAMILY"}
                   if default_F_item is not None else {})}
        result["gem_preparation_source"]={
            "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY" if prep_by_id else
                     "SOURCE_PREPARATION_PENDING",
            "items":[{**row,**official_display.get(i,{})}
                     for i,row in sorted(prep_by_id.items())]}
        for row in preparation["items"]:
            row.update(official_display.get(row["physical_item_id"],{}))
        for entry in result["verified_gem_installs"]:
            i=entry["special_gem_id"]
            preparation_row=prep_by_id.get(i,{})
            if "source_effect_display" in preparation_row:
                entry.update({k:preparation_row[k] for k in
                              ("source_effect_display","source_effect_display_basis")})
            entry.update(official_display.get(i,{}))
        result["verified_gem_installs"].sort(
            key=lambda x:(x["special_gem_id"] or 0,x["socket_total"],
                          x["installed_manifest_sha256"]))
        # v676: multiple independently admitted installations are separate
        # exact-SHA choices, without cross-SHA equality requirements.
        # Session creation and cache/resume must reverify the selected SHA.
        result["verified_base_flask_installs"].sort(
            key=lambda x:(x["flask_item_id"],x["J"],
                          x["installed_manifest_sha256"]))
        result["verified_flasks"]=[
            {**flasks_by_id[k],**official_display.get(k,{})}
            for k in sorted(flasks_by_id)]
        for entry in result["items"]:
            items=entry["selected_oil_item_ids_by_hand"]
            for item_id in items.values():
                if item_id in official_names:
                    entry["oil_item_names_by_id"][str(item_id)]=official_names[item_id]
            entry["oil_item_display_by_id"]={str(i):official_display[i]
                for i in items.values() if i in official_display}
            if items and all(item_id in official_names
                             for item_id in items.values()):
                entry["display_name"]=" / ".join(
                    ("주무기" if hand=="main_hand" else "보조무기")+
                    " · "+official_names[item_id]
                    for hand,item_id in sorted(items.items()))
        if result["items"]:
            result["status"]="VERIFIED_INSTALLED_OIL_LOADOUTS"
        return result

    def package_manifest_path(self):
        """Return the exact package-root manifest, never infer from a ZIP filename."""
        candidate=pathlib.Path(__file__).resolve().parents[1]/"V181_PACKAGE_MANIFEST.json"
        return candidate if candidate.is_file() and not candidate.is_symlink() else None

    @staticmethod
    def _write_atomic(path, encoded):
        path=pathlib.Path(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.is_file() and path.read_text(encoding="utf8")==encoded:
            return path
        fd,temp=tempfile.mkstemp(prefix=".environment-manifest-",dir=path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf8") as stream:
                stream.write(encoded);stream.flush();os.fsync(stream.fileno())
            os.replace(temp,path)
        finally:
            if os.path.exists(temp):os.unlink(temp)
        return path

    @staticmethod
    def _environment_summary(document):
        payload={k:v for k,v in document.items() if k!="manifest_sha256"}
        digest=environment_manifest.sha(
            environment_manifest.canonical(payload).encode("utf8"))
        if digest!=document.get("manifest_sha256"):
            raise environment_manifest.EnvironmentBlocked(
                "ENVIRONMENT_MANIFEST_DIGEST_MISMATCH")
        source=document.get("source_catalog") or {}
        package=document.get("windows_package") or {}
        scope=document.get("product_scope") or {}
        receipt=document.get("v208_start_receipt") or {}
        return {
            "schema":document.get("schema"),
            "status":document.get("status"),
            "manifest_sha256":digest,
            "source_catalog_sha256":source.get("artifact_sha256"),
            "source_catalog_manifest_sha256":source.get("manifest_sha256"),
            "windows_package_status":package.get("status","NOT_PROVIDED"),
            "windows_package_manifest_sha256":package.get("manifest_sha256"),
            "all_specs_ready":scope.get("all_specs_ready"),
            "profile_supplier_coverage":scope.get("profile_supplier_coverage"),
            "dependency_change":document.get("dependency_change"),
            "v208_start_receipt_status":receipt.get("status"),
            "unresolved_dependencies":list(document.get(
                "unresolved_dependencies",[])),
            "native_calls":document.get("native_calls"),
            "network_calls":document.get("network_calls"),
        }

    def _read_environment_summary(self, folder):
        path=pathlib.Path(folder)/"generated"/"environment_manifest.json"
        if not path.is_file():
            # Fresh v212 admission lives in the original v096 manifest,
            # not in the legacy v216 environment_manifest.json.
            manifest=pathlib.Path(folder)/"generated"/"manifest.json"
            if not manifest.is_file():
                return None
            try:
                data=json.loads(manifest.read_text(encoding="utf8"))
                # v438: selected v436 manifests use the separate installed
                # field but MUST receive the same v212/v217 pre-start
                # verification as baseline fresh sessions. A missing summary
                # used to silently skip _verify_environment_dependencies.
                selected=data.get(
                    bootstrap.entry.SELECTED_FRESH_SEASON_FIELD)
                normal=data.get(bootstrap.entry.FRESH_SEASON_FIELD)
                if selected is not None and normal is not None:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_MULTIPLE_INSTALLED_SOURCE_FIELDS")
                fresh=selected if selected is not None else normal
                if fresh is None:
                    return None
                if type(fresh) is not dict:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_INSTALLED_SOURCE_MUST_BE_OBJECT")
                if selected is not None:
                    identity_path=pathlib.Path(folder)/"V106_SESSION_IDENTITY.json"
                    if identity_path.is_symlink() or not identity_path.is_file():
                        raise environment_manifest.EnvironmentBlocked(
                            "WEB_B8_SELECTED_V435_SESSION_IDENTITY_MISSING")
                    identity=json.loads(identity_path.read_text(encoding="utf8"))
                    selected_bound=identity.get("v435_selected_source_identity")
                    if (type(selected_bound) is not dict
                        or fresh.get("schema")!=
                           bootstrap.entry.SELECTED_FRESH_SEASON_SCHEMA
                        or fresh.get("selected_v435_identity_sha256")!=
                           sessions.sha(sessions.canonical(identity).encode(
                               "utf8"))
                        or sessions.sha(sessions.canonical(identity).encode(
                               "utf8"))[:20]!=pathlib.Path(folder).name):
                        raise environment_manifest.EnvironmentBlocked(
                            "WEB_B8_SELECTED_SOURCE_OR_SESSION_SHA_DRIFT")
                installed=pathlib.Path(fresh["installed_environment_path"])
                if installed.is_symlink() or not installed.is_file():
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_V212_INSTALLED_FILE_MISSING")
                doc,_=environment_manifest.read_json(installed)
                environment_manifest.verify_fresh_installed_environment(doc)
                if doc["manifest_sha256"]!=fresh.get("installed_manifest_sha256"):
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_V212_SEALED_MANIFEST_CHANGED")
                return {"schema":"v113_web_fresh_v212_installed_session_v1",
                        "status":doc["status"],"game_build":doc["game_build"],
                        "target_ilevel":doc["target_ilevel"],
                        "fresh_v212_installed_manifest_sha256":
                            doc["manifest_sha256"],
                        "native_calls":0,"network_calls":0}
            except (OSError,ValueError,TypeError,KeyError) as exc:
                # Do not erase selected B8 source/identity fail-closed
                # reasons while preserving old baseline error semantics.
                if (isinstance(exc,environment_manifest.EnvironmentBlocked)
                    and str(exc).startswith((
                        "WEB_B8_SELECTED_",
                        "WEB_FRESH_MULTIPLE_INSTALLED_SOURCE_FIELDS"))):
                    raise
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_ENVIRONMENT_MANIFEST_INVALID") from exc
        try:
            document=json.loads(path.read_text(encoding="utf8"))
            if type(document) is not dict:
                raise ValueError("ENVIRONMENT_MANIFEST_OBJECT_REQUIRED")
            return self._environment_summary(document)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            raise environment_manifest.EnvironmentBlocked(
                "ENVIRONMENT_MANIFEST_INVALID:"+type(exc).__name__) from exc

    def _verify_environment_dependencies(self, summary, folder=None):
        if not summary:
            return
        if summary.get("fresh_v212_installed_manifest_sha256") is not None:
            if folder is None:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_V212_SESSION_FOLDER_REQUIRED")
            # A session is bound to a specific v212 manifest, not merely
            # season+ilevel. Derive the oil selection from that sealed
            # manifest before looking up the corresponding cached variant.
            digest=summary["fresh_v212_installed_manifest_sha256"]
            if (type(digest) is not str or
                    re.fullmatch(r"[a-f0-9]{64}",digest) is None):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SESSION_INSTALL_SHA_INVALID")
            root=self.root/"_fresh_season_sources"/(
                "wago_"+summary["game_build"])/"fresh_source"
            selected_file=root/("v212_installed_"+digest[:20]+".json")
            if selected_file.is_symlink() or not selected_file.is_file():
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SESSION_INSTALL_MISSING")
            selected_doc,_=environment_manifest.read_json(selected_file)
            environment_manifest.verify_fresh_installed_environment(
                selected_doc)
            if (selected_doc["manifest_sha256"]!=digest or
                selected_doc["game_build"]!=summary["game_build"] or
                selected_doc["target_ilevel"]!=summary["target_ilevel"]):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SESSION_INSTALL_DOCUMENT_DRIFT")
            physical_O=selected_doc.get("official_O_physical_source")
            selected_oils=(physical_O.get("selected_oil_item_ids_by_hand")
                           if type(physical_O) is dict else {})
            # Session already carries its exact v212 installation SHA.
            # Selecting by oil alone can pick another valid F/gem variant,
            # blocking resume or reusing unrelated product conditions.
            verified=environment_build.find_verified_installed_season_environment(
                self.root,summary["target_ilevel"],
                expected_game_build=summary["game_build"],
                selected_oil_item_ids_by_hand=selected_oils,
                expected_installed_manifest_sha256=digest)
            if (verified is None or
                verified["installed_manifest_sha256"]!=
                    summary["fresh_v212_installed_manifest_sha256"]):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_V217_INSTALLED_RECEIPT_CHANGED")
            identity=json.loads((pathlib.Path(folder)/
                "V106_SESSION_IDENTITY.json").read_text(encoding="utf8"))
            if (identity.get("fresh_v212_installed_manifest_sha256")!=
                summary["fresh_v212_installed_manifest_sha256"]):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SESSION_INSTALL_SHA_DRIFT")
            # Pre-spawn/resume: the exact installed v212 may be authentic
            # yet belong to a DIFFERENT representative G track. Reuse
            # existing sealed session user/manifest; no second source read,
            # Native, profile recomposition or new runtime approval gate.
            bound_user=identity.get("user")
            if type(bound_user) is dict:
                character=bound_user.get("character")
                target=bound_user.get("target")
                if type(character) is dict and type(target) is dict:
                    fury=(character.get("class"),character.get("spec"))==(
                        "warrior","fury")
                    track=selected_doc.get(
                        "official_G_reference_track","general")
                    if ((track=="fury_dual_2h" and not fury) or
                            (fury and target.get("final_T") is None
                             and track!="fury_dual_2h")):
                        raise environment_manifest.EnvironmentBlocked(
                            "WEB_FRESH_SESSION_G_REFERENCE_TRACK_MISMATCH")
            # Reuse the already authenticated source identity when a
            # saved user form is restored. No additional SimC or collection.
            return dict(selected_oils)
        source_path=self.source_catalog_path()
        if summary.get("source_catalog_sha256"):
            if source_path is None or folder is None:
                raise environment_manifest.EnvironmentBlocked(
                    "V213_PACKAGED_SOURCE_REMOVED_AFTER_PLAN")
            source_doc,source_sha=environment_manifest.read_json(source_path)
            if source_sha!=summary.get("source_catalog_sha256"):
                raise environment_manifest.EnvironmentBlocked(
                    "V213_SOURCE_CATALOG_CHANGED_AFTER_PLAN")
            try:
                session_identity=json.loads(
                    (pathlib.Path(folder)/"V106_SESSION_IDENTITY.json")
                    .read_text(encoding="utf8"))
            except (OSError,ValueError,TypeError) as exc:
                raise environment_manifest.EnvironmentBlocked(
                    "V213_SESSION_SOURCE_IDENTITY_MISSING") from exc
            bound=session_identity.get("current_season_source_catalog")
            if (type(bound) is not dict or
                bound.get("artifact_sha256")!=source_sha or
                bound.get("manifest_sha256")!=summary.get(
                    "source_catalog_manifest_sha256") or
                bound.get("game_build")!=source_doc.get("game_build") or
                bound.get("simc_revision")!=source_doc.get("simc_revision")):
                raise environment_manifest.EnvironmentBlocked(
                    "V213_SESSION_SOURCE_IDENTITY_MISMATCH")
            package_path=self.package_manifest_path()
            if summary.get("windows_package_status")=="VERIFIED":
                if package_path is None:
                    raise environment_manifest.EnvironmentBlocked(
                        "V213_PACKAGED_SOURCE_REMOVED_AFTER_PLAN")
                package_raw=package_path.read_bytes()
                if bound.get("package_manifest_sha256")!=sessions.sha(package_raw):
                    raise environment_manifest.EnvironmentBlocked(
                        "V181_SESSION_PACKAGE_IDENTITY_MISMATCH")
                package=environment_manifest.verify_windows_package_manifest(
                    package_path,source_path,source_doc,source_sha)
                if package.get("manifest_sha256")!=summary.get(
                        "windows_package_manifest_sha256"):
                    raise environment_manifest.EnvironmentBlocked(
                        "V181_PACKAGE_MANIFEST_CHANGED_AFTER_PLAN")

    def _latest_v208_receipt_path(self, folder):
        pointer=pathlib.Path(folder)/"V208_START_RECEIPT_REF.json"
        if not pointer.is_file():
            return None
        try:
            record=json.loads(pointer.read_text(encoding="utf8"))
            relative=record.get("path")
            if (record.get("schema")!="v113_v208_start_receipt_pointer_v1" or
                type(relative) is not str or not relative or
                pathlib.Path(relative).is_absolute() or
                ".." in pathlib.PurePosixPath(relative.replace("\\","/")).parts):
                raise ValueError("V208_RECEIPT_POINTER_INVALID")
            root=pathlib.Path(folder).resolve()
            target=(root/relative).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError("V208_RECEIPT_POINTER_TARGET_INVALID")
            receipt=json.loads(target.read_text(encoding="utf8"))
            if receipt.get("receipt_sha256")!=record.get("receipt_sha256"):
                raise ValueError("V208_RECEIPT_POINTER_DIGEST_MISMATCH")
            return target
        except (OSError,ValueError,TypeError,KeyError) as exc:
            raise environment_manifest.EnvironmentBlocked(
                "V208_RECEIPT_POINTER_INVALID:"+type(exc).__name__) from exc

    def _record_v208_receipt(self, folder, receipt_info):
        relative=receipt_info.get("path")
        if type(relative) is not str or not relative:
            raise environment_manifest.EnvironmentBlocked(
                "V208_RECEIPT_RELATIVE_PATH_REQUIRED")
        pointer={
            "schema":"v113_v208_start_receipt_pointer_v1",
            "path":relative,
            "receipt_sha256":receipt_info.get("receipt_sha256"),
        }
        encoded=json.dumps(pointer,sort_keys=True,ensure_ascii=False,
                           indent=2,allow_nan=False)+"\n"
        self._write_atomic(pathlib.Path(folder)/"V208_START_RECEIPT_REF.json",encoded)

    def _seal_environment_manifest(self, folder, bootstrap_result,
                                   receipt_path=None, profile_stage_receipt=None):
        generated=pathlib.Path(folder)/"generated"
        bootstrap_path=generated/"v098_bootstrap_result.json"
        encoded_bootstrap=json.dumps(bootstrap_result,sort_keys=True,
            ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        bootstrap.put_once(bootstrap_path,encoded_bootstrap)
        source_path=self.source_catalog_path()
        if source_path is None:
            return {"status":"SOURCE_CATALOG_NOT_PACKAGED",
                    "windows_package_status":"NOT_VERIFIED",
                    "all_specs_ready":bootstrap_result.get("all_specs_ready"),
                    "profile_supplier_coverage":bootstrap_result.get(
                        "profile_supplier_coverage"),
                    "v208_start_receipt_status":"NOT_VERIFIED",
                    "unresolved_dependencies":[
                        "V213_SOURCE_CATALOG_NOT_PACKAGED"],
                    "native_calls":0,"network_calls":0}
        if receipt_path is None:
            receipt_path=self._latest_v208_receipt_path(folder)
        try:
            user=json.loads((pathlib.Path(folder)/"user.json").read_text("utf8"))
            target_manifest=json.loads(
                (generated/"manifest.json").read_text("utf8"))
        except (OSError,ValueError,TypeError) as exc:
            raise environment_manifest.EnvironmentBlocked(
                "V216_BUILD_INPUT_IDENTITY_INVALID:"+type(exc).__name__) from exc
        built=environment_build.build_environment(
            sessions_root=self.root,session_folder=folder,user=user,
            binary=target_manifest.get("native_binary"),
            revision=target_manifest.get("native_revision"),
            static_cache=target_manifest.get("static_cache_json"),
            source_catalog_path=source_path,bootstrap_result=bootstrap_result,
            v208_start_receipt_path=receipt_path,
            package_manifest_path=self.package_manifest_path(),
            profile_stage_receipt=profile_stage_receipt)
        return self._environment_summary(built["manifest"])

    def _read_environment_build_summary(self, folder):
        path=pathlib.Path(folder)/"generated"/"environment_build_receipt.json"
        if not path.is_file():
            return None
        receipt=environment_build.read_receipt(path,folder.name)
        return environment_build.public_summary(receipt)

    @staticmethod
    def history_selection_preview(user):
        """Only sealed request intent; never assert that a token was applied."""
        def missing():
            return {"state":"UNKNOWN"}
        def token(value):
            if type(value) is not str or re.fullmatch(r"[A-Za-z0-9_]{1,90}",value) is None:
                return missing()
            return {"state":("REQUESTED_DISABLED" if value=="disabled" else
                             "REQUESTED_DEFAULT" if value=="source_default" else
                             "REQUESTED"),"token":value}
        def item(value):
            if type(value) is int and 0<value<=999999999:
                return {"state":"REQUESTED","item_id":value}
            return missing()
        choices=user.get("consumable_choices")
        choices=choices if type(choices) is dict else {}
        result={key:token(choices.get(key)) for key in ("flask","potion")}
        trinkets=user.get("trinkets")
        for slot in ("trinket1","trinket2"):
            rows=([r for r in trinkets if type(r) is dict and r.get("slot")==slot]
                  if type(trinkets) is list and len(trinkets)<=2 else [])
            result[slot]=item(rows[0].get("item_id")) if len(rows)==1 else missing()
        crafted=user.get("embellishments")
        gear_slots={"head","neck","shoulders","back","chest","wrists","hands",
                    "waist","legs","feet","finger1","finger2","main_hand","off_hand"}
        # These slots describe explicit crafted rows only. Inherent effects
        # on other selected equipment cannot be inferred from user intent.
        for i in range(2):
            key="embellishment"+str(i+1)
            result[key]=missing()
            if type(crafted) is list and len(crafted)<=2:
                if i>=len(crafted):
                    result[key]={"state":"NO_REQUESTED_CRAFTED_ROW"}
                elif type(crafted[i]) is dict:
                    opts=crafted[i].get("options")
                    if type(opts) is dict:
                        result[key]=token(opts.get("embellishment"))
                        slot=crafted[i].get("slot")
                        if type(slot) is str and slot in gear_slots:
                            result[key]["slot"]=slot
        preview={"source":"SEALED_USER_INTENT",
                 "embellishment_scope":"EXPLICIT_CRAFTED_ROWS_ONLY",
                 "choices":result}
        # Project only sealed slot/ID pairs, not the full gear options.
        # Missing or malformed historical lists are not evidence of no gear.
        special=user.get("special_items")
        if type(special) is list and len(special)<=len(gear_slots):
            selected=[];seen=set()
            for row in special:
                if type(row) is not dict:
                    break
                slot=row.get("slot");item_id=row.get("item_id")
                if (type(slot) is not str or slot not in gear_slots or slot in seen
                        or type(item_id) is not int or not 0<item_id<=999999999):
                    break
                seen.add(slot);selected.append({"slot":slot,"item_id":item_id})
            else:
                preview["special_items"]=selected
        return preview

    @staticmethod
    def history_allocation_preview(first, ratings):
        """Advisory compact projection of already recorded accepted options.

        Omit absent/inconsistent option evidence without hiding the existing
        observation. Do not expose full crafted input strings or source paths.
        This is not replay admission and performs no new I/O or calculation.
        """
        joint=first.get("joint")
        if type(joint) is not dict:
            return None
        w=joint.get("allocation")
        native=joint.get("native_options")
        if type(w) is not dict or type(native) is not dict:
            return None
        digest=w.get("allocation_sha256")
        if (type(digest) is not str or re.fullmatch(r"[0-9a-f]{64}",digest) is None or
                native.get("allocation_sha256")!=digest):
            return None
        keys=("crit_rating","haste_rating","mastery_rating","versatility_rating")
        target=[ratings[k] for k in keys]
        if w.get("final")!=target:
            return None
        opts=w.get("options");reported=native.get("reported_options")
        if type(opts) is not list or not 1<=len(opts)<=3 or type(reported) is not dict:
            return None
        allowed={"flask","head","neck","shoulders","back","chest","wrists","hands",
                 "waist","legs","feet","finger1","finger2","main_hand","off_hand"}
        seen=set();items=[];sums=[0]*4
        for o in opts:
            if type(o) is not dict:
                return None
            owner=o.get("owner");token=o.get("token");v=o.get("rating")
            if (type(owner) is not str or owner not in allowed or owner in seen or
                    type(token) is not str or not token or type(reported.get(owner)) is not str or
                    not reported[owner] or type(v) is not list or len(v)!=4 or
                    any(type(x) is not int or x<0 for x in v)):
                return None
            if owner=="flask" and (reported[owner]!=token or w.get("flask")!=v or
                                   (token=="disabled" and any(v))):
                return None
            seen.add(owner);sums=[a+b for a,b in zip(sums,v)]
            items.append({"owner":owner,"rating":v,**({"disabled":token=="disabled",**({"token":token} if re.fullmatch(r"[A-Za-z0-9_]{1,90}",token) else {})} if owner=="flask" else {})})
        if "flask" not in seen or set(reported)!=seen or any(a>b for a,b in zip(sums,target)):
            return None
        return {"source":"RECORDED_JOINT_OPTIONS","options":items}

    def history_result_preview(self, folder, status, longrun):
        """Advisory, bounded read of a stored report, not a replay admission."""
        try:
            if self.is_active(folder):
                return {"state":"ACTIVE_NOT_READ"}
            if longrun is None:
                path=folder/"V106_USER_RESULT.json"
            else:
                path=(longrun_sessions.stage_path(folder,longrun["native_budget"])/
                      "simc_results"/"V291_RESULT.json")
            if not path.is_file():
                return {"state":"NOT_RECORDED"}
            if path.is_symlink() or path.resolve()!=path or path.stat().st_size>524288:
                return {"state":"DETAIL_REQUIRED"}
            # Limit bytes even if an external process replaces/grows the file.
            with path.open("rb") as stream:
                raw=stream.read(524289)
            if len(raw)>524288:
                return {"state":"DETAIL_REQUIRED"}
            report=json.loads(raw)
            if type(report) is not dict:
                raise ValueError("HISTORY_REPORT_INVALID")
            recorded=report.get("status")
            if type(recorded) is not str or re.fullmatch(r"[A-Z0-9_]{1,90}",recorded) is None:
                raise ValueError("HISTORY_REPORT_STATUS")
            if longrun is None:
                if not recorded.startswith("PASS"):
                    raise ValueError("HISTORY_LEGACY_REPORT_STATUS")
                projected=report["user_result"]
                matched=status.startswith("PASS")
                count=None
            else:
                count=report.get("completed_cases")
                if (report.get("schema")!=longrun_sessions.durable.SCHEMA or
                        type(count) is not int or not 0<=count<=longrun["native_budget"]):
                    raise ValueError("HISTORY_REPORT_COUNT")
                if count==0 and report.get("summary") is None:
                    return {"state":"NO_OBSERVATIONS"}
                if count==0:
                    raise ValueError("HISTORY_REPORT_COUNT")
                projected=longrun_sessions.user_result(report)
                matched=(status in ("BUDGET_EXHAUSTED","PAUSED_USER_CANCEL",
                    "PAUSED_ELAPSED_BUDGET","PAUSED_INVOCATION_NATIVE_BUDGET",
                    "PAUSED_CACHE_ONLY","PASS") and recorded==status and
                    longrun["result_ready"] and count==longrun["progress"]["completed_jobs"])
            first=projected["observed_first_choice"]
            ratings=first["absolute_rating_T"]
            total=projected["final_T"]
            dps=first["observed_dps_mean"]
            sem=first["simc_sem"]
            keys=("crit_rating","haste_rating","mastery_rating","versatility_rating")
            if (projected.get("confidence_level")!=0.95 or
                    projected.get("global_optimum_proven") is not False or
                    type(total) is not int or not 0<total<=100000 or
                    type(ratings) is not dict or set(ratings)!=set(keys) or
                    any(type(x) is not int or x<0 for x in ratings.values()) or
                    sum(ratings.values())!=total or
                    type(dps) not in (int,float) or not math.isfinite(dps) or dps<0 or
                    type(sem) not in (int,float) or not math.isfinite(sem) or sem<0):
                raise ValueError("HISTORY_REPORT_OBSERVATION")
            if self.is_active(folder):
                return {"state":"ACTIVE_NOT_READ"}
            return {"state":("MATCHING_RECORDED_STATE" if matched else
                             "PREVIOUS_SAVED_OBSERVATION"),
                    "source":"V106_USER_RESULT" if longrun is None else "V291_RESULT",
                    "report_status":recorded,"completed_cases":count,
                    "final_T":total,"absolute_rating_T":ratings,
                    "observed_dps_mean":dps,"simc_sem":sem,
                    **({"allocation_preview":allocation} if
                       (allocation:=self.history_allocation_preview(first,ratings)) is not None else {})}
        except (OSError,ValueError,TypeError,KeyError,ArithmeticError,AttributeError,
                RuntimeError):
            return {"state":"DETAIL_REQUIRED"}

    def recent_sessions(self, limit=48, *, include_summary=False):
        """Read-only local session index; no binary hashing, Native or writes.

        A session is listed only when its copied user bytes and sealed v106
        identity agree with its directory hash. Default response is unchanged;
        opt-in summary exposes bounded request tokens/IDs and saved observations.
        No talents, paths or full options; list is advisory, not authorization.
        Start/resume still performs complete current-binary/cache verification.
        """
        if not self.root.is_dir():
            return {"sessions":[],"read_only":True,"native_calls_now":0}
        candidates=[]
        for folder in self.root.iterdir():
            if (not KEY.fullmatch(folder.name) or folder.is_symlink()
                    or not folder.is_dir()):
                continue
            try:
                seal=folder/"V106_SESSION_IDENTITY.json"
                user_file=folder/"user.json"
                if not seal.is_file() or not user_file.is_file():
                    continue
                # An adversarial or corrupted local file must not force
                # unbounded parsing on a frequently visited UI screen.
                if seal.stat().st_size>524288 or user_file.stat().st_size>524288:
                    continue
                identity=json.loads(seal.read_text(encoding="utf8"))
                user=json.loads(user_file.read_text(encoding="utf8"))
                if (type(identity) is not dict or type(user) is not dict
                        or identity.get("schema")!=sessions.SCHEMA
                        or identity.get("user")!=user
                        or sessions.sha(sessions.canonical(identity).encode("utf8"))[:20]
                           !=folder.name):
                    continue
                character=user.get("character")
                target=user.get("target")
                if (type(character) is not dict or type(target) is not dict
                        or type(character.get("class")) is not str
                        or type(character.get("spec")) is not str
                        or (character["class"],character["spec"]) not in
                           sessions.SUPPORTED
                        or type(target.get("ilevel")) is not int
                        or type(identity.get("simc_revision")) is not str
                        or re.fullmatch(r"[0-9a-fA-F]{7,40}",
                                        identity["simc_revision"]) is None
                        or type(identity.get("independent_334",False)) is not bool):
                    continue
                state_file=folder/"V106_WORKER_STATE.json"
                result_file=folder/"V106_USER_RESULT.json"
                status="NOT_STARTED"
                if state_file.is_file():
                    if state_file.stat().st_size>16384:
                        continue
                    recorded=json.loads(state_file.read_text(encoding="utf8"))
                    if (type(recorded) is not dict or
                            recorded.get("schema")!=sessions.SCHEMA or
                            type(recorded.get("status")) is not str):
                        continue
                    status=recorded["status"]
                source=(state_file if state_file.is_file() else seal)
                result_saved=result_file.is_file()
                latest=None
                # Normal web Start uses v293/v291, not V106_USER_RESULT.
                # Use the existing sealed, zero-Native status reader; only a
                # fully exhausted run is a completed saved result. A paused
                # run may keep V291_RESULT.json observations for resume.
                if longrun_sessions.config_path(folder).is_file():
                    latest=longrun_sessions.read_status(folder,active=False)
                    worker=latest["progress"].get("worker",{})
                    if type(worker) is not dict:
                        continue
                    status=worker.get("status") or latest["progress"]["status"]
                    result_saved=(status=="BUDGET_EXHAUSTED" and
                                  latest["result_ready"] and
                                  latest["progress"]["completed_jobs"]==
                                  latest["progress"]["planned_jobs"])
                    longrun_state=longrun_sessions.worker_state_path(folder)
                    if (longrun_state.is_file() and
                            not longrun_state.is_symlink()):
                        source=longrun_state
                # Already authenticated by the v106 seal above. Expose
                # only bounded scalar user intent for distinguishing runs.
                # Missing/invalid historical fields remain unknown, not
                # defaults. These values are never an execution approval.
                summary={}
                requested_T=target.get("final_T")
                if "final_T" in target and (requested_T is None or
                        (type(requested_T) is int and 1<=requested_T<=100000)):
                    summary["requested_final_T"]=requested_T
                combat=user.get("combat")
                if type(combat) is dict:
                    for name,maximum in (("targets",40),("duration_seconds",3600)):
                        value=combat.get(name)
                        if type(value) is int and 1<=value<=maximum:
                            summary["combat_"+name]=value
                    if type(combat.get("vary_combat_length_pct")) in (int,float) and 0<=combat["vary_combat_length_pct"]<=100:
                        summary["combat_vary_combat_length_pct"]=combat["vary_combat_length_pct"]
                    if type(combat.get("fixed_time")) is bool:
                        summary["combat_fixed_time"]=combat["fixed_time"]
                if include_summary:
                    summary["selection_preview"]=self.history_selection_preview(user)
                    summary["simc_revision"]=identity["simc_revision"]
                    source_scope=identity.get("current_season_source_catalog")
                    game_build=(source_scope.get("game_build")
                                if type(source_scope) is dict else None)
                    if type(game_build) is str and re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",game_build):
                        summary["game_build"]=game_build
                    # Keep only the scalar status fields needed after sorting.
                    if latest is not None:
                        latest={"native_budget":latest["native_budget"],
                                "result_ready":latest["result_ready"],
                                "progress":{"completed_jobs":latest["progress"]["completed_jobs"]}}
                candidates.append((source.stat().st_mtime,{
                    **summary,
                    "session_id":folder.name,
                    "class":character["class"],"spec":character["spec"],
                    "target_ilevel":target["ilevel"],
                    "recorded_status":status,
                    "result_saved":result_saved,
                    "independent_target334_profile":
                        identity.get("independent_334",False),
                    "updated_unix":int(source.stat().st_mtime)},latest if include_summary else None))
            except (OSError,ValueError,TypeError,KeyError,OverflowError):
                # Corrupt single session is ignored; other sessions survive.
                continue
        candidates.sort(key=lambda item:(-item[0],item[1]["session_id"]))
        selected=candidates[:max(0,min(limit,48))]
        if include_summary:
            for _,item,latest in selected:
                # Only returned records may read a report; no journal/JSON2.
                item["result_preview"]=self.history_result_preview(
                    self.root/item["session_id"],item["recorded_status"],latest)
        return {"sessions":[item for _,item,_ in selected],
                "read_only":True,"native_calls_now":0}

    def folder(self, key):
        if not KEY.fullmatch(key):
            raise HTTPException(404, detail={"code":"SESSION_ID_INVALID"})
        # A key alone is not a user-supplied filesystem path.
        folder = (self.root / key).resolve()
        if not folder.is_relative_to(self.root) or not folder.is_dir():
            raise HTTPException(404, detail={"code":"SESSION_NOT_FOUND"})
        if not (folder / "V106_SESSION_IDENTITY.json").is_file():
            raise HTTPException(404, detail={"code":"SESSION_NOT_FOUND"})
        return folder

    def _effective_user(self,params):
        user=sessions.user_scenario(params.controls,
            allow_inherent_variable=params.current_season_product,
            default_ordinary_combat=(params.current_season_product and
                                     params.installed_manifest_sha256 is not None))
        if "weapon_form" in user:
            sessions.need(params.current_season_product and
                params.installed_manifest_sha256 is not None and
                params.installed_season_game_build is not None and
                params.user_socket_total is not None,
                "ALTERNATE_WEAPON_FORM_REQUIRES_EXACT_INSTALLED_SOCKET_SCOPE")
        if bootstrap.entry.JOINT_FIELD in user:
            sessions.need(params.current_season_product and
                params.installed_manifest_sha256 is not None and
                params.installed_season_game_build is not None and
                re.fullmatch(r"[a-fA-F0-9]{40}",params.revision) is not None,
                "JOINT_USER_INSTALLED_FULL_REVISION_REQUIRED")
        if user.get(season_modules.FIELD):
            sessions.need(params.current_season_product and
                params.installed_manifest_sha256 is not None and
                params.installed_season_game_build is not None,
                "SEASON_MODULE_REQUIRES_EXACT_INSTALLED_PROFILE")
            try:
                season_modules.verify_scope(user[season_modules.FIELD],
                    params.installed_season_game_build,params.revision)
            except season_modules.ModuleBlocked as exc:
                raise sessions.SessionBlocked("V106_"+str(exc)) from exc
        # Normalize blank crafted levels before any new current-season
        # session/cache identity, without modifying explicit user levels.
        if (params.current_season_product and params.installed_manifest_sha256
                and params.installed_season_game_build and
                any("ilevel" not in r for r in user["embellishments"])):
            craft=myth_target_source.installed_crafting_default(
                self.root,params.installed_season_game_build)
            level=(craft or {}).get("crafted_default_ilevel")
            sessions.need(type(level) is int and 1<=level<=1000,
                          "SEASON_CRAFTED_DEFAULT_ILEVEL_UNCONFIRMED_ENTER_EXPLICIT")
            user["embellishments"]=[{**r,"ilevel":r.get("ilevel",level)}
                                     for r in user["embellishments"]]
            params=params.model_copy(update={"controls":{**params.controls,
                "embellishments":[{**r,"ilevel":r.get("ilevel",level)}
                                  for r in params.controls.get("embellishments",[])]}})
        # Only normal installed-season new calculations. The historical
        # source-backed API/CLI paths and explicit/saved talents keep their
        # original contract. No source IO for an explicit code.
        if (params.current_season_product and params.installed_manifest_sha256
                and not (params.controls.get("talents") or "").strip()):
            sessions.need(pathlib.Path(params.binary).expanduser().is_file(),
                          "SIMC_BINARY_NOT_FOUND")
            ch=user["character"]
            try:
                code=self.default_talents.resolve(params.revision.lower(),
                                                  (ch["class"],ch["spec"]))
            except default_talents.TalentSourceUnavailable as exc:
                raise sessions.SessionBlocked("V958_DEFAULT_TALENTS_SOURCE_UNAVAILABLE") from exc
            ch["talents"]=code
            # Carry the resolved effective input into the existing plan;
            # special L hydration and plan must see exactly the same code.
            params=params.model_copy(update={"controls":{**params.controls,"talents":code}})
        return user,params

    @staticmethod
    def _selected_preparation_scope(params,user):
        # Static hydration can change the cache path, not the actual input.
        return stage_engine.digest(stage_engine.canonical({
            "request":params.model_dump(mode="json",exclude={"static_cache"}),
            "user":user}).encode("utf8"))

    def _reuse_selected_preparation(self, proof, params, user):
        """Re-use one exact lookup inside the same selected Start only.

        No process-wide source cache or timestamp shortcut. Recheck the
        original snapshot seal/bytes and installed document. The final
        v436 materialization still runs independent v096/v217 admission
        and reconstructs the selected profile from original source files.
        """
        fresh=proof["fresh"]
        path=proof["installed_path"]
        if (proof["scope"]!=self._selected_preparation_scope(params,user)
                or params.installed_manifest_sha256 is None
                or params.installed_season_game_build is None
                or not (user["special_items"] or user["embellishments"])
                or stage_engine.digest(stage_engine.canonical(fresh).encode("utf8"))!=proof["fresh_sha256"]
                or path.is_symlink() or not path.is_file()
                or environment_manifest.sha_file(path)["sha256"]!=proof["installed_raw_sha256"]):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_SELECTED_PREPARATION_SOURCE_DRIFT")
        receipt=stage_engine.verify_stage(**proof["snapshot_verification"])
        if receipt["receipt_sha256"]!=proof["snapshot_receipt_sha256"]:
            raise environment_manifest.EnvironmentBlocked(
                "WEB_SELECTED_PREPARATION_SNAPSHOT_DRIFT")
        return fresh

    def plan(self, params, *, plain_trinket_preparation=None, progress=None,
             _selected_preparation=None, detail_timing=None,_joint_prepare_native=False):
        try:
            if detail_timing is not None:detail_timing("PREP_FINAL_INPUT")
            user,params = self._effective_user(params)
            # Reuse the same current-season approval as /options BEFORE
            # creating sessions or resolving any exact-static-L Native.
            # A historical v108 SimC token is not a registered item.
            # Carry the ONE verified v212 optional-choice result into the
            # selected special/embellishment preview. Previously this result
            # was discarded and the preview revalidated without its registry,
            # rejecting an option already approved for this same installation.
            if detail_timing is not None:detail_timing("PREP_FINAL_OPTIONAL")
            season_optional_controls=(
                _v680_preflight_optional_consumables(self.root,params,user)
                if params.current_season_product else None)
            exact_oils=params.selected_oil_item_ids_by_hand
            sockets=params.user_socket_total
            special=params.user_special_gem_id
            flask_id=params.selected_flask_item_id
            if ((special is not None and
                    (sockets is None or sockets<4)) or
                    (sockets is not None and not 4<=sockets<=64)):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_USER_TOTAL_SOCKETS_INCLUDE_SPECIAL_INVALID")
            if (not params.current_season_product and
                    (sockets not in (None,4) or special is not None or
                     flask_id is not None)):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_USER_VARIANT_VERIFIED_SEASON_ONLY")
            gem_choice=(None if sockets is None else
                        {"socket_total":sockets,"special_gem_id":special})
            if exact_oils and (
                not params.current_season_product or
                set(exact_oils)!=set(user["oil_hands"]) or
                len(exact_oils)>2 or
                any(type(value) is not int or value<=0
                    for value in exact_oils.values())):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_EXACT_OIL_HAND_ID_SELECTION_INVALID")
            # The executable SHA, not the path spelling, identifies a SimC run.
            binary=pathlib.Path(params.binary).expanduser().resolve()
            resolved_static=self.default_static_cache(user,params.static_cache)
            # 24 source-independent v147-proven representative archetypes:
            # user-selected target334 gets its own sealed product identity.
            # Legacy sessions and non-334 plans keep the original route.
            ch=user["character"]
            key=(ch["class"],ch["spec"])
            if "weapon_form" in user and (not params.current_season_product or
                    gem_choice is None):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_ALTERNATE_WEAPON_FORM_EXACT_SOCKET_SCOPE_REQUIRED")
            if gem_choice is not None and (
                    sockets>4 or special is not None or "weapon_form" in user):
                gem_choice["representative_spec"]=weapon_contracts.representative_scope_key(
                    *key,user.get("weapon_form"))
            current_season=params.current_season_product
            pinned_build=params.installed_season_game_build
            if pinned_build is not None and not current_season:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_INSTALLED_SEASON_SELECTION_REQUIRES_CURRENT_PRODUCT")
            if (params.installed_manifest_sha256 is not None and
                    (not current_season or pinned_build is None)):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_INSTALLED_SHA_REQUIRES_EXACT_SEASON_BUILD")
            # A successful previous Build pins a v212 profile in process
            # memory, but does NOT reverify the active Retail version for a
            # later, unpinned plan. The modern UI always sends the exact
            # installed build after a successful verified Build. Do not run
            # an older in-memory G/J/F/O just because its ilvl, F, gems and
            # O happen to match. Existing source-free legacy plans remain.
            if (current_season and pinned_build is None and
                    (self._verified_fresh_profile_result is not None or
                     self._current_fresh_game_build is not None)):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_INSTALLED_GAME_BUILD_PIN_REQUIRED")
            independent=(not current_season and user["target"]["ilevel"]==334 and
                         key in bootstrap.ARCHETYPES)
            independent_level=(not current_season and user["target"]["ilevel"]!=334 and
                               key in sessions.SUPPORTED)
            fresh=self._verified_fresh_profile_result if current_season else None
            # The user-facing controls currently select O by hand, not by
            # arbitrary rating. Resolve that selection against exactly one
            # verified physical oil map before binding a v212 manifest.
            # On O=0, keep the prior in-memory fast path when it matches.
            # The in-memory source identity was verified and retained at
            # environment installation/restore; avoid per-plan disk reads.
            remembered_hands=(
                sorted(fresh.get("verified_oil_item_ids_by_hand",{}))
                if type(fresh) is dict else [])
            requested_G_track=(
                "fury_dual_2h" if key==("warrior","fury") and
                user["target"]["final_T"] is None else
                None if key==("warrior","fury") else "general")
            gem_matches=(weapon_contracts.representative_scope_matches(
                              None,(fresh or {}).get("verified_socket_profile_spec"))
                         if gem_choice is None else
                         _verified_snapshot_gem_layout_matches(fresh,**gem_choice))
            flask_matches=True
            # An explicitly pinned season always resolves its own exact
            # v212 SHA/F/J/O via load_fresh_profile_for_user below. Do not
            # first read an unrelated in-memory *previous* season's flask
            # receipt: that older file can be absent after a refresh and
            # must not block a valid new-season selection.
            if (fresh is not None and flask_id is not None and
                    pinned_build is None):
                # An unpinned legacy in-memory selection still checks F
                # before reusing that installed profile.
                original=fresh["source_compilation"][
                    "verified_environment_install"]["stage_output_path"]
                doc,_=environment_manifest.read_json(pathlib.Path(original))
                environment_manifest.verify_fresh_installed_environment(doc)
                selected_F=doc.get("official_F_physical_source")
                flask_matches=(type(selected_F) is dict and
                               selected_F.get("physical_item_id")==flask_id)
            variant_args={}
            if gem_choice is not None:
                variant_args["required_gem_layout"]=gem_choice
            if flask_id is not None:
                variant_args["selected_flask_item_id"]=flask_id
            if params.installed_manifest_sha256 is not None:
                variant_args["expected_installed_manifest_sha256"]=(
                    params.installed_manifest_sha256)
            if requested_G_track!="general":
                variant_args["required_reference_G_track"]=requested_G_track
            if detail_timing is not None:detail_timing("PREP_FINAL_SOURCE")
            if current_season and (
                pinned_build is not None or
                fresh is None or
                user["target"]["ilevel"]!=fresh["verified_target_ilevel"] or
                sorted(user["oil_hands"])!=remembered_hands or
                bool(user["oil_hands"]) or
                not gem_matches or not flask_matches or
                (params.fresh_season_build is not None and
                 params.fresh_season_build!=
                     fresh["source_compilation"]["verified_environment_install"]
                         .get("installed_source_game_build",
                              self._current_fresh_game_build))):
                if _selected_preparation is not None:
                    if progress is not None:progress("OPTIMIZER_REUSE_SELECTED_SOURCE")
                    fresh=self._reuse_selected_preparation(_selected_preparation,params,user)
                else:
                    fresh=self.load_fresh_profile_for_user(
                        user["target"]["ilevel"],
                        pinned_build or params.fresh_season_build,
                        selected_oil_hands=user["oil_hands"],
                        selected_oil_item_ids_by_hand=exact_oils or None,
                        **variant_args)
            if current_season and fresh is None and (
                    special is not None or sockets not in (None,4) or
                    flask_id is not None):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL")
            if pinned_build is not None and fresh is None:
                # An explicit installed build never falls back to another
                # season or G track. Tell an automatic Fury user which
                # missing representative budget actually prevents planning.
                if requested_G_track=="fury_dual_2h":
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED")
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
            if exact_oils and fresh is None:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED")
            if params.installed_manifest_sha256 is not None and (
                    fresh is None or fresh["source_compilation"][
                        "verified_environment_install"]["manifest_sha256"]!=
                        params.installed_manifest_sha256):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_SELECTED_INSTALLED_SEASON_SHA_MISMATCH")
            if fresh is not None and (
                    (gem_choice is not None and
                     not _verified_snapshot_gem_layout_matches(
                         fresh,**gem_choice))):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_USER_GEM_LAYOUT_NOT_VERIFIED")
            # A generic v212 G reference cannot be silently reused as
            # Fury Titan's Grip dual-2H automatic B/T. User manual final T
            # remains authoritative; avoid creating a wrong DPS session.
            if (fresh is not None and key==("warrior","fury") and
                    user["target"]["final_T"] is None):
                installed_path=pathlib.Path(
                    fresh["source_compilation"][
                        "verified_environment_install"]["stage_output_path"])
                installed_doc,_=environment_manifest.read_json(installed_path)
                if installed_doc.get("official_G_reference_track")!=(
                        "fury_dual_2h"):
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED")
                environment_manifest.verify_fresh_installed_environment(
                    installed_doc)
            joint_preparation=None
            if bootstrap.entry.JOINT_FIELD in user:
                import joint_static_options as joint
                sessions.need(fresh is not None and type(_joint_prepare_native) is bool,
                              "JOINT_USER_VERIFIED_INSTALL_REQUIRED")
                intent=user[bootstrap.entry.JOINT_FIELD]
                install=fresh["source_compilation"]["verified_environment_install"]
                proof={"game_build":pinned_build,"target_ilevel":user["target"]["ilevel"],
                       "installed_v212_manifest_sha256":install["manifest_sha256"]}
                if progress is not None and _joint_prepare_native:progress("OPTIMIZER_STATIC")
                # Explicit Start only: existing cache-first F pair owner,
                # bounded maximum eight actual Native calls.
                with self.static_lock:
                    fsource=joint.source_owned_flasks(sessions_root=self.root,proof=proof,intent=intent,
                        binary=binary,native_budget=8 if _joint_prepare_native else 0)
                user[bootstrap.entry.JOINT_SOURCE_FIELD]=joint.flask_source_scope_sha256(fsource)
                joint_preparation={"new_native_calls":fsource.get("new_native_calls",0),
                    "compatible_flask_count":len(fsource.get("compatible_tokens",[])),
                    "pending_count":len(fsource.get("pending",[]))}
                if _joint_prepare_native and intent["flask"]=="auto":
                    sessions.need(len(fsource.get("compatible_tokens",[]))>1,"JOINT_GROUP_AUTO_SCOPE_PENDING")
            # A legacy/packaged product with no installed v113 snapshot
            # retains its historical v098 oil path. A *verified fresh*
            # snapshot already rejects missing or ambiguous physical O
            # above, so do not block unrelated legacy sessions here.
            source_catalog_path=(pathlib.Path(
                fresh["source_compilation"]["source_catalog_path"])
                if fresh is not None else self.source_catalog_path())
            package_manifest_path=(None if fresh is not None
                                   else self.package_manifest_path())
            selected_fresh=bool(fresh is not None and (
                user["special_items"] or user["embellishments"]))
            # Explicit Start only, after the original installed G/J/F/O and
            # option checks. /plan stays zero Native and never hydrates.
            if (plain_trinket_preparation is not None and fresh is not None
                    and not selected_fresh):
                if progress is not None:progress("OPTIMIZER_STATIC")
                if detail_timing is not None:detail_timing("PREP_PLAIN_STATIC")
                with self.static_lock:
                    acquired=exact_L.hydrate_plain_trinkets(
                        user,self.root,binary,params.revision,
                        existing=resolved_static,environment_result=fresh,
                        season_controls=season_optional_controls)
                plain_trinket_preparation.update(acquired)
                resolved_static=acquired["static_cache_path"]
                if progress is not None:progress("OPTIMIZER_PROFILE")
            if selected_fresh:
                # A crafted-only user may reuse the existing same-season
                # v046 cache without invoking the special-only v208 probe.
                if resolved_static is None:
                    candidate=exact_L.source_cache(self.root,None)
                    resolved_static=(str(candidate) if candidate is not None
                                     else None)
                # Selected replacement of G/L must be calculated and
                # source-bound BEFORE any persistent folder is created.
                # No old unselected v106 key may hold a selected profile.
                if resolved_static is None:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_SELECTED_B8_EXACT_STATIC_CACHE_REQUIRED")
                controls=season_optional_controls
                if detail_timing is not None:detail_timing("PREP_SELECTED_PROFILE")
                preview=bootstrap.preview_from_environment_build(
                    user,self.root/"_b8_unwritten_preview",
                    binary,params.revision,environment_result=fresh,
                    season_controls=controls,
                    selected_static_cache_path=resolved_static,
                    _defer_selected_session_key=True,
                    **({"_preparation_item_metadata":_selected_preparation["item_metadata"]}
                       if _selected_preparation is not None and
                       "item_metadata" in _selected_preparation else {}),
                    **({"_prepare_timing":lambda name:detail_timing("SELECTED_"+name)}
                       if detail_timing is not None else {}))
                if preview.get("status")!=(
                        "B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED"):
                    # Oil-off and selected physical variants are independent.
                    # Expose only source-approved bounded reason codes; never
                    # echo original profile, cache paths or exact user inputs.
                    observed=preview.get("status")
                    reason=(
                        "WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING"
                        if observed=="B8_SELECTED_PROFILE_STATIC_VARIANTS_PENDING_NO_NATIVE"
                        else "WEB_SELECTED_B8_PROFILE_SOURCE_PENDING"
                        if observed=="V216_TO_V098_SOURCE_PROFILE_PENDING"
                        else "WEB_SELECTED_B8_PROFILE_OR_STATIC_VARIANTS_PENDING")
                    raise environment_manifest.EnvironmentBlocked(reason)
                # Derive v435 once, at the store's full validation boundary.
                # v436/v096 independently reconstruct it after writing.
                if detail_timing is not None:detail_timing("PREP_SELECTED_IDENTITY")
                folder,selected_v435=sessions.store_selected_fresh_session(
                    user,self.root,binary,params.revision,resolved_static,
                    selected_source=preview,
                    source_catalog_path=source_catalog_path,
                    installed_manifest_sha256=fresh[
                        "source_compilation"]["verified_environment_install"][
                            "manifest_sha256"],_return_preview=True)
                preview=bootstrap._bind_selected_future_session_identity_unadmitted(
                    preview,selected_v435)
                if selected_v435.get("session_key_preview")!=folder.name:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_SELECTED_B8_SEPARATE_SESSION_KEY_REQUIRED")
                if detail_timing is not None:detail_timing("PREP_SELECTED_REPLAY")
                with self.profile_stage_lock:
                    bootstrap_result=(
                        bootstrap.materialize_selected_verified_environment(
                            user=user,folder=folder/"generated",
                            binary=binary,revision=params.revision,
                            environment_result=fresh,
                            selected_static_cache_path=resolved_static,
                            season_controls=controls,
                            preview_result=preview,
                            **({"_plan_replay_item_metadata":_selected_preparation["item_metadata"]}
                               if _selected_preparation is not None and
                               "item_metadata" in _selected_preparation else {}),
                            **({"_prepare_timing":lambda name:detail_timing("REPLAY_"+name)}
                               if detail_timing is not None else {})))
                profile_stage_receipt={
                    "schema":"v436_selected_v096_replay_stage_v1",
                    "status":"SELECTED_FRESH_SOURCE_REPLAY_VERIFIED_NO_NATIVE",
                    "stage_id":"v436_selected_fresh_v096",
                    "native_calls":0,"network_calls":0,
                    "session_key":folder.name}
            else:
                if detail_timing is not None:detail_timing("PREP_PLAIN_IDENTITY")
                folder = sessions.store_session(user,self.root,binary,params.revision,
                                                resolved_static,
                                                independent_334=independent,
                                                independent_target_level=independent_level,
                                                current_season_product=current_season,
                                                source_catalog_path=(source_catalog_path
                                                    if current_season else None),
                                                package_manifest_path=(package_manifest_path
                                                    if current_season and source_catalog_path
                                                    else None),
                                                fresh_installed_manifest_sha256=(
                                                    fresh["source_compilation"][
                                                        "verified_environment_install"][
                                                            "manifest_sha256"]
                                                    if fresh is not None else None))
                # Session identity binds CACHE CONTENT, not its user-visible
                # path. If the same bytes are passed via a different path later,
                # honor the already-sealed manifest path rather than rewriting
                # immutable generated files or causing a needless new session.
                prior=folder/"generated"/"manifest.json"
                if resolved_static and prior.is_file():
                    previous=json.loads(prior.read_text(encoding="utf8"))
                    saved=previous.get("static_cache_json")
                    if (type(saved) is str and saved!=str(
                            pathlib.Path(resolved_static).resolve())):
                        old=pathlib.Path(saved)
                        if (old.is_file() and _static_cache_bytes_equal(
                                old, pathlib.Path(resolved_static))):
                            resolved_static=saved
                if detail_timing is not None:detail_timing("PREP_PLAIN_PROFILE")
                with self.profile_stage_lock:
                    bootstrap_result, profile_stage_receipt = profile_stage.build_or_reuse(
                        user=user,session_folder=folder,binary=binary,
                        revision=params.revision,static_cache=resolved_static,
                        independent_334=independent,
                        independent_target_level=independent_level,
                        current_season_product=current_season,
                        source_catalog_path=source_catalog_path,
                        verified_fresh_environment_result=fresh)
            if detail_timing is not None:detail_timing("PREP_ENVIRONMENT_SUMMARY")
            plan=bootstrap_result["plan"]
            environment=(self._fresh_environment_summary(folder,fresh)
                         if fresh is not None else
                         self._seal_environment_manifest(
                             folder,bootstrap_result,
                             profile_stage_receipt=profile_stage_receipt)
                         if current_season else None)
            environment_build_receipt=(
                self._read_environment_build_summary(folder)
                if current_season else None)
            return {"session_id":folder.name,"status":"READY_ZERO_NATIVE",
                    "environment_manifest":environment,
                    "environment_build":environment_build_receipt,
                    "profile_stage":profile_stage_receipt,
                    "native_calls":0,
                    **({"joint_static_preparation":joint_preparation,
                        "joint_static_allocation":{
                            "intent":plan["joint_static_allocation"]["intent"],
                            "domain_sha256":plan["joint_static_allocation"]["domain_sha256"],
                            "compatible_tuple_count":len(plan["joint_static_allocation"]["compatibility"]["allowed_tokens"]),
                            "pending_count":len(plan["joint_static_allocation"]["compatibility"]["pending"]),
                            "auto_flask_scope_resolved":plan["joint_static_allocation"]["compatibility"]["auto_flask_scope_resolved"]}}
                       if joint_preparation is not None else {}),
                    "static_cache_auto_used":bool(
                        resolved_static and params.static_cache is None),
                    "plan":{
                      "class":plan["class"],"spec":plan["spec"],
                      "base_B":plan["base_B"],
                      "fixed_O":plan["fixed_O"],"final_T":plan["final_T"],
                      "native_limit":plan["native_limit"],
                      "native_called":False,
                      "independent_target334_profile":independent,
                      "independent_non334_profile":independent_level,
                      "non334_physical_native_not_yet_observed":(
                          independent_level or
                          (current_season and user["target"]["ilevel"]!=334)),
                      "current_season_product":current_season,
                      # v176 is a historical BASE physical-acceptance
                      # receipt, not a certification of every DPS profile
                      # in a newly installed v212 season at the same ilvl.
                      "v176_26_of_26_base_physical_native":(
                          current_season and fresh is None and
                          user["target"]["ilevel"]==334)}}
        except Exception as exc:
            raise blocked(exc) from None

    def _catalog_for_selected_special_L(self, user, params, *, with_environment=False,
                                        _reuse_proof=None):
        """Reuse the same installed v212 catalog as normal user planning.

        This executes only for an explicitly selected special item. An
        uninstalled/legacy session retains its packaged catalog path; an
        explicitly pinned installed build never falls back to that package.
        No SimC/Native or independent authentication is added here.
        """
        gems=(None if params.user_socket_total is None else {
            "socket_total":params.user_socket_total,
            "special_gem_id":params.user_special_gem_id,
            **({"representative_spec":weapon_contracts.representative_scope_key(
                   user["character"]["class"],user["character"]["spec"],user.get("weapon_form"))}
               if (params.user_socket_total>4 or params.user_special_gem_id is not None or
                   "weapon_form" in user) else {})})
        if (params.user_special_gem_id is not None and
                (params.user_socket_total is None or
                 params.user_socket_total<4)):
            raise environment_manifest.EnvironmentBlocked(
                "WEB_USER_TOTAL_SOCKETS_INCLUDE_SPECIAL_INVALID")
        verified=self.load_fresh_profile_for_user(
            user["target"]["ilevel"],
            params.installed_season_game_build or params.fresh_season_build,
            selected_oil_hands=user["oil_hands"],
            selected_oil_item_ids_by_hand=(
                params.selected_oil_item_ids_by_hand or None),
            required_gem_layout=gems,
            selected_flask_item_id=params.selected_flask_item_id,
            **({"_reuse_proof":_reuse_proof} if _reuse_proof is not None else {}),
            **({"required_reference_G_track":
                 ("fury_dual_2h" if user["target"]["final_T"] is None else None)}
               if (user["character"]["class"],user["character"]["spec"])==
                  ("warrior","fury") else {}),
            **({"expected_installed_manifest_sha256":
                 params.installed_manifest_sha256}
               if params.installed_manifest_sha256 is not None else {}))
        if verified is not None and params.installed_manifest_sha256 is not None:
            if verified["source_compilation"][
                    "verified_environment_install"]["manifest_sha256"]!=(
                    params.installed_manifest_sha256):
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_SELECTED_INSTALLED_SEASON_SHA_MISMATCH")
        if verified is None:
            if params.installed_season_game_build is not None:
                raise environment_manifest.EnvironmentBlocked(
                    "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
            path=self.source_catalog_path()
        else:
            path=pathlib.Path(verified["source_compilation"]["source_catalog_path"])
        return (path,verified) if with_environment else path

    def prepare_with_internal_special_L(self, params, *, progress=None,detail_timing=None,
                                        _campaign_item_metadata=None):
        """Share the existing exact static-L hydration for both explicit starts.

        Never measure special item effects; SimC owns those. Only static L is
        recorded by the pre-existing exact Native cache/receipt path.
        """
        season_controls=None
        if progress is not None:progress("OPTIMIZER_INPUT")
        if detail_timing is not None:detail_timing("PREP_INITIAL_INPUT")
        try:
            user,params=self._effective_user(params)
            needs_hydration=bool(params.current_season_product and (
                user["special_items"] or
                (user["embellishments"] and
                 params.installed_season_game_build is not None)))
            needs_plain_trinkets=bool(params.current_season_product and
                params.installed_season_game_build is not None and
                not user["special_items"] and not user["embellishments"])
            if needs_hydration:
                # Before possible static Native, approve the exact optional
                # choices. A plain start has no work before plan(), which
                # already performs this preflight itself.
                if detail_timing is not None:detail_timing("PREP_INITIAL_OPTIONAL")
                season_controls=_v680_preflight_optional_consumables(
                    self.root,params,user)
        except Exception as exc:
            raise blocked(exc) from None
        hydrated=None
        prepared_params=params
        reuse_proof=None
        if needs_hydration:
            if progress is not None:progress("OPTIMIZER_STATIC")
            # v475 must apply BEFORE optional exact-L Native/cache hydration,
            # not only in the later plan() call. On a restarted server the
            # saved v113 snapshot is also evidence that a stale installed
            # season could be selected by an unpinned special-gear request.
            # Legacy packaged special-L starts without a saved fresh v113
            # snapshot retain their original path.
            if params.installed_season_game_build is None:
                workspace=self.root/"_fresh_season_sources"
                saved_fresh=(workspace.is_dir() and not workspace.is_symlink()
                    and any(p.is_file() and not p.is_symlink() for p in
                            workspace.glob(
                                "wago_*/fresh_source/v113_profile_*.json")))
                if (self._verified_fresh_profile_result is not None or
                        self._current_fresh_game_build is not None or
                        saved_fresh):
                    raise blocked(environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_INSTALLED_GAME_BUILD_PIN_REQUIRED"))
            binary=pathlib.Path(params.binary).expanduser().resolve()
            with self.static_lock:
                try:
                    if params.installed_season_game_build and params.installed_manifest_sha256:
                        reuse_proof={"scope":self._selected_preparation_scope(params,user)}
                    if detail_timing is not None:detail_timing("PREP_INITIAL_SOURCE")
                    selected_catalog,verified=self._catalog_for_selected_special_L(
                        user,params,with_environment=True,
                        **({"_reuse_proof":reuse_proof} if reuse_proof is not None else {}))
                    # Legacy and synthetic lookup paths may not supply a
                    # verified proof. Keep the original plan path then.
                    if reuse_proof is not None and "fresh" not in reuse_proof:
                        reuse_proof=None
                    if reuse_proof is not None and verified is not None:
                        reuse_proof["item_metadata"]=(
                            _campaign_item_metadata if type(_campaign_item_metadata) is
                            bootstrap._SelectedPreparationItemMetadata else
                            bootstrap._SelectedPreparationItemMetadata())
                    hydrated=exact_L.hydrate(
                        user,self.root,binary,params.revision,
                        existing=params.static_cache,
                        discover_existing=params.static_cache is None,
                        source_catalog_path=selected_catalog,
                        **({"environment_result":verified,
                            "season_controls":season_controls}
                           if verified is not None else {}),
                        **({"_preparation_item_metadata":reuse_proof["item_metadata"]}
                           if reuse_proof is not None and "item_metadata" in reuse_proof else {}),
                        **({"detail_timing":detail_timing} if detail_timing is not None else {}))
                except Exception as exc:
                    raise blocked(exc) from None
                prepared_params=params.model_copy(update={
                    "static_cache":hydrated["static_cache_path"]})
        if progress is not None:progress("OPTIMIZER_PROFILE")
        joint_args=({"_joint_prepare_native":True} if bootstrap.entry.JOINT_FIELD in user else {})
        if needs_plain_trinkets:
            plain_preparation={}
            prepared=self.plan(prepared_params,plain_trinket_preparation=plain_preparation,
                               progress=progress,**joint_args,**({"detail_timing":detail_timing}
                                                   if detail_timing is not None else {}))
            hydrated=plain_preparation or None
        else:
            prepared=self.plan(prepared_params,**joint_args,**(
                {"_selected_preparation":reuse_proof,
                 **({"progress":progress} if progress is not None else {})}
                if reuse_proof is not None else {}),
                **({"detail_timing":detail_timing} if detail_timing is not None else {}))
        if detail_timing is not None:detail_timing("PREP_START_RECEIPT_PERSIST")
        folder=self.folder(prepared["session_id"])
        if prepared.get("joint_static_preparation") is not None:
            hydrated={"native_new_calls":0,"cache_reused":0} if hydrated is None else hydrated
            hydrated["joint_static_preparation"]=prepared["joint_static_preparation"]
            hydrated["joint_static_allocation"]=prepared["joint_static_allocation"]
        receipt_info=None
        if hydrated and "start_receipt" in hydrated:
            receipt_info=exact_L.write_start_receipt(
                folder,hydrated["start_receipt"])
            self._record_v208_receipt(folder,receipt_info)
            # Fresh v212 session is already source-bound by v098/v096.
            # Re-running the legacy packaged v216 manifest here can reject
            # a correct new-season L variant and mix previous-season sources.
            environment=prepared.get("environment_manifest")
            if (type(environment) is not dict or
                    environment.get(
                        "fresh_v212_installed_manifest_sha256") is None):
                bootstrap_path=folder/"generated"/"v098_bootstrap_result.json"
                bootstrap_result=json.loads(
                    bootstrap_path.read_text(encoding="utf8"))
                environment=self._seal_environment_manifest(
                    folder,bootstrap_result,folder/receipt_info["path"],
                    prepared.get("profile_stage"))
        else:
            environment=prepared.get("environment_manifest")
        # The environment manifest is sealed before the optimizer worker is
        # launched, so Start never outruns its exact v213/v208 provenance.
        return folder,hydrated,environment,(
            receipt_info)

    def start_with_internal_special_L(self, params):
        """Existing six-case start, unchanged execution and L contract."""
        if bootstrap.entry.JOINT_FIELD in params.controls:
            raise HTTPException(422,detail={"code":"JOINT_REQUIRES_V293_CUBIC64"})
        folder,hydrated,environment,receipt_info=(
            self.prepare_with_internal_special_L(params))
        response=self.launch(folder)
        if hydrated:
            if receipt_info is not None:
                response["static_L_start_receipt"]=receipt_info
            if "selected_trinket_static" in hydrated:
                response["selected_trinket_static"]=hydrated["selected_trinket_static"]
            if "selected_static_native_calls" in hydrated:
                response["selected_static_native_calls_this_start"]=(
                    hydrated["selected_static_native_calls"])
                response["selected_G_delta_native_calls_this_start"]=(
                    hydrated["selected_G_delta_native_calls"])
            if "selected_oil_native_calls" in hydrated:
                response["selected_oil_native_calls_this_start"]=hydrated["selected_oil_native_calls"]
        response["environment_manifest"]=environment
        response["static_L_native_calls_this_start"]=(
            hydrated["native_new_calls"] if hydrated else 0)
        response["static_L_reused_exact_variants"]=(
            hydrated["cache_reused"] if hydrated else 0)
        return response

    def args_for_existing(self, folder, *, environment_summary=None):
        """Verify persisted environment and v106 identity once per precheck.

        An internal caller may pass the summary it just read from the same
        folder; it is not an authorization or a cross-request cache.
        """
        m = folder / "generated" / "manifest.json"
        if not m.is_file():
            raise HTTPException(409,detail={"code":"SESSION_MANIFEST_MISSING"})
        try:
            manifest = json.loads(m.read_text(encoding="utf8"))
            user = json.loads((folder / "user.json").read_text(encoding="utf8"))
            recorded = json.loads((folder / "V106_SESSION_IDENTITY.json").read_text(
                encoding="utf8"))
            # Use original v106 SHA identity; an alias to identical bytes
            # does not invalidate an existing saved result/session.
            binary=pathlib.Path(manifest["native_binary"]).expanduser().resolve()
            rev = manifest["native_revision"]
            static = manifest["static_cache_json"]
            # A manually staged, internal ordinary-gear variant may be
            # resumed under its own sealed identity. Browser planning still
            # creates DEFAULT variants only; never infer one from user gear.
            variant = recorded.get("ordinary_variant")
            current_season=bool(recorded.get("current_season_product",False))
            has_source=("current_season_source_catalog" in recorded)
            source_record=recorded.get("current_season_source_catalog") or {}
            fresh_sha=recorded.get("fresh_v212_installed_manifest_sha256")
            if fresh_sha is not None:
                # Original exact build path, never a path supplied by the UI
                # or an unchecked filename from an old session.
                build=source_record.get("game_build")
                if (type(build) is not str or
                    re.fullmatch(r"\d+(?:\.\d+){3}",build) is None):
                    raise sessions.SessionBlocked(
                        "FRESH_V212_SESSION_BUILD_INVALID")
                # Resolve and authenticate the exact installed v213 once
                # inside session_key, after the independent v217 precheck.
                source_path,package_path=None,None
                if environment_summary is None:
                    environment_summary=self._read_environment_summary(folder)
                if (type(environment_summary) is not dict or
                        environment_summary.get("fresh_v212_installed_manifest_sha256")!=fresh_sha or
                        environment_summary.get("game_build")!=build):
                    raise sessions.SessionBlocked(
                        "WEB_FRESH_SESSION_INSTALL_SHA_DRIFT")
            else:
                source_path=(self.source_catalog_path()
                             if current_season and has_source else None)
                package_path=(self.package_manifest_path()
                              if type(source_record) is dict and
                                 source_record.get("package_manifest_sha256")
                              else None)
            self._verify_environment_dependencies(environment_summary,folder)
            key, check = sessions.session_key(
                user,binary,rev,static,ordinary_variant=variant,
                independent_334=recorded.get("independent_334",False),
                independent_target_level=recorded.get("independent_target_level",False),
                current_season_product=current_season,
                source_catalog_path=source_path,
                package_manifest_path=package_path,
                fresh_installed_manifest_sha256=fresh_sha,
                **({"_installed_source_owner":(recorded,folder)}
                   if fresh_sha is not None else {}))
            selected_seal=("v435_selected_source_identity" in recorded)
            recorded_base={k:v for k,v in recorded.items()
                           if k not in ("profile_stage",
                                        "v435_selected_source_identity")}
            current_base={k:v for k,v in check.items() if k!="profile_stage"}
            recorded_key=sessions.sha(
                sessions.canonical(recorded).encode("utf8"))[:20]
            if recorded_key != folder.name or current_base != recorded_base:
                raise sessions.SessionBlocked("SESSION_BINARY_REVISION_OR_CACHE_DRIFT")
            if "profile_stage" in recorded and not selected_seal:
                profile_stage.verify_existing(folder,recorded)
            if selected_seal:
                # Parent checks binary/cache and complete sealed user key.
                # The child v096 validates v217 and recomputes v098 before
                # any Native; this is not an early source authorization.
                if manifest.get(
                      bootstrap.entry.SELECTED_FRESH_SEASON_FIELD) is None:
                    raise sessions.SessionBlocked(
                        "B8_SELECTED_REPLAY_MANIFEST_REQUIRED")
            return binary,rev,static
        except HTTPException:
            raise
        except Exception as exc:
            raise blocked(exc) from None

    def assert_calculation_idle(self, *, except_session=None):
        """Existing active child/worker-lock evidence, including restart survivors."""
        folders={self.root/sid for sid in tuple(self.children)}
        if self.root.is_dir():
            folders.update(p for p in self.root.iterdir()
                           if KEY.fullmatch(p.name) and p.is_dir() and not p.is_symlink())
        if any(p.name!=except_session and self.is_active(p) for p in folders):
            raise HTTPException(409,detail={"code":"LOCAL_CALCULATION_LANE_BUSY"})

    def is_active(self, folder):
        key = folder.name
        child = self.children.get(key)
        if child is not None and child.poll() is None:
            return True
        # Never CREATE lock files during GET/status; status is read-only.
        # A worker can survive an HTTP server restart: check an existing
        # OS lock rather than trusting the persisted RUNNING status.
        if not (folder / "V106_WORKER.lock").is_file():
            return False
        try:
            with sessions.worker_lock(folder):
                return False
        except sessions.SessionBlocked:
            return True

    def status(self, folder):
        item = sessions.progress(folder)
        p = sessions.paths(folder)
        return {"session_id":folder.name,"active":self.is_active(folder),
                "cancel_requested":p["cancel"].exists(),
                "progress":item,
                "result_ready":p["final"].is_file(),
                "environment_manifest":self._read_environment_summary(folder),
                "environment_build":self._read_environment_build_summary(folder)}

    def inputs(self, folder):
        """Restore locally sealed user form/SimC paths, read-only and without Native.

        No binary hashing on every page refresh: actual identity and executable
        checks still belong to start/resume and the v106 session controller.
        """
        try:
            recorded = json.loads((folder / "V106_SESSION_IDENTITY.json").read_text(
                encoding="utf8"))
            user = json.loads((folder / "user.json").read_text(encoding="utf8"))
            manifest = json.loads((folder / "generated" / "manifest.json").read_text(
                encoding="utf8"))
            if (recorded.get("schema") != sessions.SCHEMA or
                user != recorded.get("user") or
                manifest.get("native_revision") != recorded.get("simc_revision") or
                not isinstance(manifest.get("native_binary"), str) or
                not manifest["native_binary"] or
                not isinstance(manifest.get("static_cache_json"), (str, type(None)))):
                raise sessions.SessionBlocked("SESSION_INPUTS_OR_MANIFEST_DRIFT")
            restored_oils={}
            verified_build=None
            restored_manifest_sha=None
            verified_user_variant=None
            if recorded.get("fresh_v212_installed_manifest_sha256") is not None:
                # The existing start/resume proof validates the original
                # v212 SHA, source, chosen hand+physical IDs and session.
                # Reusing it on a read-only restore avoids a second selector.
                summary=self._read_environment_summary(folder)
                restored_oils=self._verify_environment_dependencies(
                    summary,folder)
                if type(restored_oils) is not dict:
                    raise environment_manifest.EnvironmentBlocked(
                        "WEB_FRESH_SESSION_INSTALL_SHA_DRIFT")
                # Historic sealed/mocked session summaries may omit the
                # display build; existing exact v212 validation still owns
                # authority. Do not fail read-only restore on optional UI data.
                verified_build=summary.get("game_build")
                # Restore only already-sealed v113/v212 source identity. No
                # new source acquisition, budget recalculation or Native.
                digest=recorded["fresh_v212_installed_manifest_sha256"]
                # The original session/install identity was already checked
                # against its immutable v212 source; expose only its digest.
                # No source discovery or new approval on a read-only GET.
                if type(verified_build) is str and type(digest) is str:
                    restored_manifest_sha=digest
                if verified_build and type(digest) is str:
                    directory=(self.root/"_fresh_season_sources"/
                               ("wago_"+verified_build)/"fresh_source")
                    snapshot_file=directory/("v113_profile_"+digest[:20]+".json")
                    installed_file=directory/("v212_installed_"+digest[:20]+".json")
                    if (snapshot_file.is_file() and
                            not snapshot_file.is_symlink() and
                            installed_file.is_file() and
                            not installed_file.is_symlink()):
                        try:
                            raw=snapshot_file.read_bytes()
                            snapshot=json.loads(raw.decode("utf8"))
                            installed,_=environment_manifest.read_json(installed_file)
                            environment_manifest.verify_fresh_installed_environment(
                                installed)
                            stage_root,stage_id,out=self._verified_profile_stage(
                                installed)
                            if (snapshot_file!=stage_root/out or
                                snapshot.get("installed_manifest_sha256")!=digest or
                                raw!=(stage_engine.canonical(snapshot)+"\n").encode("utf8")):
                                raise environment_manifest.EnvironmentBlocked(
                                    "WEB_USER_VARIANT_SAVED_SNAPSHOT_INVALID")
                            stage_engine.verify_stage(
                                root=stage_root,stage_id=stage_id,
                                stage_version="v113-fresh-v212-profile-snapshot-1",
                                inputs={"installed_manifest_sha256":digest,
                                        "source_catalog_artifact_sha256":
                                            installed["source_catalog_artifact_sha256"],
                                        "snapshot_sha256":stage_engine.digest(raw)},
                                outputs={"snapshot":out})
                            if installed["manifest_sha256"]==digest:
                                original=snapshot.get("environment_result") or {}
                                compilation=original.get("source_compilation") or {}
                                gem=compilation.get(
                                    "physical_gem_layout_unadmitted") or {}
                                sockets=gem.get("socket_total")
                                special=gem.get("special_gem_id")
                                flask=installed.get("official_F_physical_source")
                                if (type(sockets) is int and
                                        4<=sockets<=64 and
                                        type(flask) is dict):
                                    verified_user_variant={
                                        "socket_total":sockets,
                                        "special_gem_id":special,
                                        "flask_item_id":flask.get(
                                            "physical_item_id")}
                        except (OSError,ValueError,TypeError,KeyError,
                                stage_engine.StageExecutionBlocked,
                                environment_manifest.EnvironmentBlocked):
                            pass
            return {"schema": "v116_local_session_inputs_read_only_v1",
                    "session_id": folder.name, "user": user,
                    "binary": manifest["native_binary"],
                    "revision": recorded["simc_revision"],
                    "static_cache": manifest["static_cache_json"],
                    "current_season_product":bool(
                        recorded.get("current_season_product",False)),
                    "verified_oil_item_ids_by_hand":restored_oils,
                    "installed_season_game_build":verified_build,
                    "installed_manifest_sha256":restored_manifest_sha,
                    "verified_user_variant":verified_user_variant,
                    "native_called": False}
        except Exception as exc:
            raise blocked(exc) from None

    def launch(self, folder, *, cache_only=False):
        with self.lock:
            if self.shared_calculation_lane:self.assert_calculation_idle(except_session=folder.name)
            if self.is_active(folder):
                raise HTTPException(409,detail={"code":"SESSION_ALREADY_RUNNING"})
            try:
                # Verify the sealed package/source identity before spawning a worker.
                environment=self._read_environment_summary(folder)
                binary, rev, static = self.args_for_existing(
                    folder,environment_summary=environment)
                if cache_only:
                    sessions.cache_only_preflight(folder)
                else:
                    # Already-resolved identical manifest/user: real worker
                    # owns preparing/running without creating a new identity.
                    sessions.clear_cancel(folder)
                cmd = [sys.executable,
                       str(pathlib.Path(sessions.__file__).resolve()),
                       "--session",str(folder),"--binary",str(binary),
                       "--revision",rev]
                if static: cmd.extend(["--static-cache",str(static)])
                if cache_only: cmd.append("--cache-only")
                log = sessions.paths(folder)["log"]
                with log.open("a",encoding="utf8",buffering=1) as stream:
                    stream.write("\n=== V113 LOCAL API CACHE_ONLY ===\n"
                                 if cache_only else
                                 "\n=== V113 LOCAL API START / RESUME ===\n")
                    stream.flush()
                    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name=="nt" else 0
                    process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                             stdout=stream, stderr=subprocess.STDOUT,
                             creationflags=flags,
                             env={**os.environ,"PYTHONIOENCODING":"utf-8"})
                self.children[folder.name] = process
            except HTTPException:
                raise
            except Exception as exc:
                raise blocked(exc) from None
        return {"session_id":folder.name,
                "status":"CACHE_ONLY_WORKER_STARTED" if cache_only else "WORKER_STARTED",
                "native_attempt_ceiling_cumulative":6,
                "new_native_execution_permitted":not cache_only,
                "environment_manifest":environment,
                "environment_build":self._read_environment_build_summary(folder)}

    @staticmethod
    def _check_prepared_environment(expected, persisted):
        # Internal preparation summary is only a scope comparison, never
        # authority to skip the persisted environment/identity precheck.
        if (type(expected) is dict and
                expected.get("fresh_v212_installed_manifest_sha256") is not None):
            if (type(persisted) is not dict or any(
                    persisted.get(key)!=expected.get(key) for key in (
                        "fresh_v212_installed_manifest_sha256",
                        "game_build","target_ilevel"))):
                raise sessions.SessionBlocked(
                    "WEB_FRESH_SESSION_INSTALL_SHA_DRIFT")

    def longrun_launch(self, folder, *, budget=None, batch=4, elapsed=900,
                       cache_only=False, archive=None, sha=None, continuous=False,
                       expected_environment=None, progress=None,detail_timing=None,
                       _campaign_item_metadata=None):
        with self.lock:
            if self.shared_calculation_lane:self.assert_calculation_idle(except_session=folder.name)
            if self.is_active(folder):
                raise HTTPException(409,detail={"code":"SESSION_ALREADY_RUNNING"})
            queued_for_spawn=False
            try:
                environment=self._read_environment_summary(folder)
                self._check_prepared_environment(expected_environment,environment)
                previous=longrun_sessions.config(folder)
                requested_budget=(previous["native_budget"]
                                  if previous is not None else budget)
                # The default user 64-case run must never be launched or
                # resumed from the packaged, historically pinned v213
                # source-only catalog.  Existing 12-case legacy sessions and
                # read-only cache/report access remain unchanged.
                if (not cache_only and
                    (continuous or (type(requested_budget) is int and
                                   requested_budget>=64)) and
                    (type(environment) is not dict or
                     not environment.get(
                         "fresh_v212_installed_manifest_sha256"))):
                    raise HTTPException(422,detail={"code":
                        "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED"})
                if progress is not None:progress("OPTIMIZER_LAUNCH_VERIFY")
                self.args_for_existing(folder,environment_summary=environment)
                if progress is not None:progress("OPTIMIZER_WORKER_ESTABLISH")
                if previous is None:
                    if budget is None:
                        raise longrun_sessions.LocalLongRunBlocked(
                            "V293_LONGRUN_START_REQUIRED")
                    # The existing fresh ordinary A campaign checkpoint has
                    # already prepared and independently replayed its v436
                    # source. Keep the parent session/environment precheck
                    # above, then let the locked worker own the identical
                    # extended-source admission instead of repeating it here.
                    # No change to established, restart, cache or import paths.
                    defer_joint_worker=(
                        _campaign_item_metadata is not None and budget==64 and
                        not cache_only and archive is None and
                        longrun_sessions.fresh_unestablished(folder,budget))
                    longrun_sessions.establish(folder,budget,
                        **({"_defer_fresh_joint_worker":True} if defer_joint_worker else {}),
                        **({"_plan_replay_item_metadata":_campaign_item_metadata}
                           if _campaign_item_metadata is not None and
                           not cache_only and archive is None else {}),
                        **({"_prepare_timing":lambda name:detail_timing("ESTABLISH_"+name)}
                           if detail_timing is not None else {}))
                else:
                    if budget is not None and budget!=previous["native_budget"]:
                        raise longrun_sessions.LocalLongRunBlocked(
                            "V293_EXISTING_SESSION_BUDGET_CANNOT_CHANGE")
                    budget=previous["native_budget"]
                    longrun_sessions.prepare(folder,budget,
                        **({"_prepare_timing":lambda name:detail_timing("RESUME_"+name)}
                           if detail_timing is not None else {}))
                if archive is not None and longrun_sessions.requested_group_size(folder) is not None:
                    raise longrun_sessions.LocalLongRunBlocked(
                        "LAB153_GROUP_PORTABLE_IMPORT_UNSUPPORTED")
                if archive is not None and (
                     not sha or batch!=0 or not cache_only):
                    raise longrun_sessions.LocalLongRunBlocked(
                        "V293_IMPORT_MUST_BE_CACHE_ONLY")
                if cache_only and archive is None:
                    staged=longrun_sessions.stage_path(folder,budget)
                    if not (staged/"simc_results"/"V291_JOURNAL.jsonl").is_file():
                        raise longrun_sessions.LocalLongRunBlocked(
                            "V293_CACHE_ONLY_REQUIRES_EXISTING_CASES")
                if progress is not None:progress("OPTIMIZER_LAUNCH")
                cancel=longrun_sessions.stage_path(folder,budget)/"CANCEL"
                if cancel.exists():cancel.unlink()
                longrun_sessions.state(folder,"QUEUED")
                queued_for_spawn=True
                cmd=[sys.executable,
                     str(pathlib.Path(longrun_sessions.__file__).resolve()),
                     "--session",str(folder),
                     "--max-native-calls",str(budget),
                     "--batch",str(batch),
                     "--max-elapsed-seconds",str(elapsed)]
                if continuous:cmd.append("--continuous")
                if cache_only:cmd.append("--cache-only")
                if archive is not None:
                    cmd.extend(["--portable-archive",archive,
                                "--portable-sha256",sha])
                log=folder/"V293_WORKER.log"
                with log.open("a",encoding="utf8",buffering=1) as stream:
                    stream.write("\n=== V293 LONGRUN OPT-IN ===\n")
                    stream.flush()
                    flags=getattr(subprocess,"CREATE_NO_WINDOW",0) if os.name=="nt" else 0
                    child=subprocess.Popen(
                        cmd,stdin=subprocess.DEVNULL,
                        stdout=stream,stderr=subprocess.STDOUT,
                        creationflags=flags,
                        env={**os.environ,"PYTHONIOENCODING":"utf-8"})
                self.children[folder.name]=child
                queued_for_spawn=False
            except HTTPException:
                raise
            except Exception as exc:
                # The queued state was written, but no OS worker was
                # successfully launched. The prior V291_RESULT/journal
                # remains durable; never leave a phantom QUEUED worker.
                # Do not expose the local executable/log path in status.
                if queued_for_spawn:
                    try:
                        longrun_sessions.state(
                            folder,"BLOCKED_OR_PARTIAL",
                            reason="V293_WORKER_LAUNCH_FAILED_BEFORE_NATIVE")
                    except (OSError,ValueError):
                        pass  # Keep the original launch exception.
                raise blocked(exc) from None
        return {"session_id":folder.name,
                "status":"LONGRUN_IMPORT_STARTED" if archive is not None
                    else "LONGRUN_CACHE_ONLY_STARTED" if cache_only
                    else "LONGRUN_WORKER_STARTED",
                "native_attempt_ceiling_cumulative":budget,
                "max_new_native_this_invocation":(0 if cache_only else batch),
                "new_native_execution_permitted":not cache_only,
                **({"environment_manifest":environment}
                   if type(expected_environment) is dict and
                   expected_environment.get(
                       "fresh_v212_installed_manifest_sha256") is not None
                   else {})}

    def _longrun_stage(self, request, *, progress=None,detail_timing=None,
                       _campaign_item_metadata=None):
        """Common source/profile preparation; no long-run replay or spawn."""
        if request.current_season_product is not True:
            raise HTTPException(422,detail={"code":"V293_VERIFIED_SEASON_REQUIRED"})
        if bootstrap.entry.JOINT_FIELD in request.controls and (
                request.max_native_calls!=64 or
                request.controls.get("research_cubic24") is not True or
                request.installed_manifest_sha256 is None):
            raise HTTPException(422,detail={"code":"JOINT_REQUIRES_V293_CUBIC64"})
        # Older Windows source ZIPs can still create historical v213 plans.
        # The default 64/continuous product run is different: require an
        # explicitly selected same-build v212 installed READY environment.
        # Refuse before profile staging, L Native, or any DPS subprocess.
        if ((request.continuous or request.max_native_calls>=64) and
                request.installed_season_game_build is None):
            raise HTTPException(422,detail={"code":
                "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED"})
        # New experimental mode uses the actual Native wave contract, not a
        # revision allowlist. Require a full declared commit before preparation.
        if "research_parallel_workers" in request.controls:
            import parallel_native_contract as parallel
            try:parallel.checked_revision(request.revision)
            except ValueError as exc:
                raise HTTPException(422,detail={"code":str(exc)}) from None
        params=UserRequest(
            controls=request.controls,binary=request.binary,
            revision=request.revision,static_cache=request.static_cache,
            current_season_product=True,
            selected_oil_item_ids_by_hand=request.selected_oil_item_ids_by_hand,
            user_socket_total=request.user_socket_total,
            user_special_gem_id=request.user_special_gem_id,
            selected_flask_item_id=request.selected_flask_item_id,
            installed_season_game_build=request.installed_season_game_build,
            installed_manifest_sha256=request.installed_manifest_sha256)
        folder,hydrated,environment,receipt_info=(
            self.prepare_with_internal_special_L(params,**(
                {"progress":progress} if progress is not None else {}),
                **({"detail_timing":detail_timing} if detail_timing is not None else {}),
                **({"_campaign_item_metadata":_campaign_item_metadata}
                   if _campaign_item_metadata is not None else {})))
        if progress is not None:progress("OPTIMIZER_SESSION")
        response={"session_id":folder.name,
                  "status":"LONGRUN_SOURCE_PREPARED_NO_DPS_NATIVE",
                  "native_attempt_ceiling_cumulative":request.max_native_calls,
                  "new_dps_native_calls":0,
                  "environment_manifest":environment,
                  "static_L_native_calls_this_start":(
                      hydrated["native_new_calls"] if hydrated else 0),
                  "static_L_reused_exact_variants":(
                      hydrated["cache_reused"] if hydrated else 0)}
        if hydrated:
            if "joint_static_preparation" in hydrated:
                response["joint_static_preparation"]=hydrated["joint_static_preparation"]
                response["joint_static_allocation"]=hydrated["joint_static_allocation"]
            if receipt_info is not None:
                response["static_L_start_receipt"]=receipt_info
            if "selected_trinket_static" in hydrated:
                response["selected_trinket_static"]=hydrated["selected_trinket_static"]
            if "selected_static_native_calls" in hydrated:
                response["selected_static_native_calls_this_start"]=(
                    hydrated["selected_static_native_calls"])
                response["selected_G_delta_native_calls_this_start"]=(
                    hydrated["selected_G_delta_native_calls"])
            if "selected_oil_native_calls" in hydrated:
                response["selected_oil_native_calls_this_start"]=hydrated["selected_oil_native_calls"]
        return folder,response

    def longrun_prepare(self, request, *, progress=None,
                        defer_worker_validation=False,detail_timing=None,
                        _campaign_item_metadata=None):
        """Explicit source-bound session setup; no optimization DPS Native.

        Internal Addon A only: on a fresh unestablished worker, leave the
        verified source/profile checkpoint for the existing launch preflight
        instead of authenticating the same extended manifest twice in the
        parent. Ordinary /prepare and all established sessions keep their
        original semantics. No validation or lock is removed from launch.
        """
        folder,response=self._longrun_stage(request,progress=progress,
            **({"detail_timing":detail_timing} if detail_timing is not None else {}),
            **({"_campaign_item_metadata":_campaign_item_metadata}
               if _campaign_item_metadata is not None else {}))
        if detail_timing is not None:detail_timing("PREP_PARENT_CHECKPOINT")
        with self.lock:
            if self.is_active(folder):
                raise HTTPException(409,detail={"code":"SESSION_ALREADY_RUNNING"})
            try:
                environment=response["environment_manifest"]
                if (type(environment) is dict and
                        environment.get("fresh_v212_installed_manifest_sha256") is not None):
                    persisted=self._read_environment_summary(folder)
                    self._check_prepared_environment(environment,persisted)
                    environment=persisted
                response["environment_manifest"]=environment
                if (defer_worker_validation and
                        longrun_sessions.fresh_unestablished(folder,request.max_native_calls)):
                    response["status"]="LONGRUN_SOURCE_STAGED_NO_DPS_NATIVE"
                    response["worker_validation_deferred"]=True
                    return response
                if progress is not None:progress("OPTIMIZER_PREPARE_VERIFY")
                self.args_for_existing(folder,environment_summary=environment)
                if progress is not None:progress("OPTIMIZER_WORKER_ESTABLISH")
                longrun_sessions.establish(folder,request.max_native_calls)
            except HTTPException:
                raise
            except Exception as exc:
                raise blocked(exc) from None
        return response

    def longrun_start(self, request, *, progress=None):
        # Combined Start stages the source once and performs the persisted
        # launch precheck/long-run preparation once under the launch lock.
        # Explicit /prepare and later /resume remain independent prechecks.
        # The child still independently verifies its complete inputs.
        folder,prepared=self._longrun_stage(request,progress=progress)
        launched=self.longrun_launch(
            folder,budget=request.max_native_calls,
            batch=request.max_new_native_this_invocation,
            elapsed=request.max_elapsed_seconds,continuous=request.continuous,
            expected_environment=prepared["environment_manifest"],progress=progress)
        # Preserve the freshly read persisted summary when the combined
        # launch verified a current-season environment, as /prepare did.
        if "environment_manifest" in launched:
            prepared["environment_manifest"]=launched["environment_manifest"]
        launched.update({k:v for k,v in prepared.items()
                         if k not in ("status","new_dps_native_calls")})
        return launched

    def longrun_status(self, folder):
        try:
            return longrun_sessions.read_status(
                folder,active=self.is_active(folder))
        except Exception as exc:
            raise blocked(exc) from None

    def longrun_cancel(self, folder):
        with self.lock:
            try:
                saved=longrun_sessions.config(folder)
            except Exception as exc:
                raise blocked(exc) from None
            if saved is None or not self.is_active(folder):
                raise HTTPException(409,detail={"code":"LONGRUN_NOT_RUNNING"})
            worker=longrun_sessions.worker_state_path(folder)
            doc=(json.loads(worker.read_text(encoding="utf8"))
                 if worker.is_file() else {})
            if doc.get("status") not in ("QUEUED","RUNNING"):
                raise HTTPException(409,detail={"code":"LONGRUN_NOT_RUNNING"})
            flag=longrun_sessions.stage_path(
                folder,saved["native_budget"])/"CANCEL"
            flag.touch(exist_ok=True)
            return {"session_id":folder.name,
                    "status":"LONGRUN_CANCEL_REQUESTED_AFTER_CURRENT_NATIVE",
                    **({"cancel_boundary":"candidate_or_group"}
                       if "research_profileset_group_size" in saved else {})}

    def longrun_result(self, folder):
        try:
            return longrun_sessions.read_result(folder)
        except Exception as exc:
            raise blocked(exc) from None

    def longrun_result_context(self, folder, *, include_result=False):
        # This optional view must not delay the normal result polling path.
        # Share the existing launch/resume lock; no new worker or disk write.
        with self.lock:
            if self.is_active(folder):
                raise HTTPException(409,detail={"code":"V959_RESULT_CONTEXT_CHANGED"})
            try:
                return longrun_sessions.result_context(folder, **(
                    {"include_result":True} if include_result else {}))
            except Exception as exc:
                code=str(exc)
                if code not in ("V959_RESULT_CONTEXT_CHANGED","V959_RESULT_CONTEXT_NOT_RECORDED"):
                    code="V959_RESULT_CONTEXT_NOT_RECORDED"
                raise HTTPException(409,detail={"code":code}) from None

    def longrun_export_best(self,folder,case_key,native_calls):
        # Same owner lock as saved result context / launch. Snapshot verified
        # bytes before releasing it, not a live path streamed after resume.
        with self.lock:
            if self.is_active(folder):
                raise HTTPException(409,detail={"code":"RESULT_EXPORT_RUNNING"})
            try:
                return longrun_sessions.export_best(folder,case_key,native_calls)
            except Exception as exc:
                code=str(exc)
                if code not in ("V959_RESULT_CONTEXT_CHANGED","RESULT_EXPORT_NATIVE_MISSING",
                                "RESULT_EXPORT_SIZE_LIMIT","RESULT_EXPORT_NATIVE_HASH_MISMATCH"):
                    code="RESULT_EXPORT_NOT_RECORDED"
                raise HTTPException(409,detail={"code":code}) from None

    def cancel(self, folder):
        with self.lock:
            if not self.is_active(folder):
                raise HTTPException(409,detail={"code":"SESSION_NOT_RUNNING"})
            sessions.request_cancel(folder)
            return {"session_id":folder.name,
                    "status":"CANCEL_REQUESTED_AFTER_CURRENT_NATIVE"}

    def result(self, folder):
        path = sessions.paths(folder)["final"]
        if not path.is_file():
            raise HTTPException(404,detail={"code":"RESULT_NOT_READY"})
        try:
            data=json.loads(path.read_text(encoding="utf8"))
            text=sessions.format_result(data)
            return {"session_id":folder.name,
                    "status":data["status"],
                    "native_calls_cumulative":data["native_calls_cumulative"],
                    "cache_hits_this_run":data["cache_hits_this_run"],
                    "base_B":data["base_B"],"final_T":data["final_T"],
                    "user_result":data["user_result"],
                    "display_text":text}
        except Exception as exc:
            raise blocked(exc) from None

def create_app(*,root=None, token=None, batch_root=None, update_root=None,
               update_platform=None, source_credential_store=None,
               workspace_manager=None, simc_root=None, workspace_restart=None,
               optional_web_extension=None):
    jobs=LocalJobs(root or sessions.DEFAULT_ROOT,
                   source_credential_store=source_credential_store)
    simc_root=pathlib.Path(simc_root) if simc_root is not None else jobs.root.parent
    updater=simc_updates.SimCManager(
        update_root or (simc_root/"simc-managed"),platform=update_platform)
    snapshots=(pathlib.Path(batch_root).expanduser().resolve() if batch_root
               else pathlib.Path.home()/"SIMC_Secondary_Optimizer"/"v147_batch")
    key=token or secrets.token_urlsafe(32)
    app=FastAPI(title="SIMC Secondary Optimizer LOCAL API",
                version="113.0",openapi_url=None,docs_url=None,redoc_url=None)
    app.state.jobs=jobs
    app.state.simc_updates=updater
    # Trusted, explicitly installed local extension only. Default core has no
    # addon import, dependency, routes or extra startup reads.
    extension_script=(optional_web_extension.script_path
                      if optional_web_extension is not None else None)
    if extension_script is not None and not re.fullmatch(
            r"/assets/[a-z][a-z0-9-]{0,63}\.js",extension_script):
        raise ValueError("LOCAL_EXTENSION_SCRIPT_PATH_INVALID")
    simc_prefs=simc_connection.LocalSimCConnectionPrefs(simc_root)
    local_builder=simc_local_build.LocalBuilder(updater)
    season_inventory_lock=threading.Lock()
    season_discovery_report=None
    simc_prepare_progress={}
    simc_prepare_progress_lock=threading.Lock()
    # Only the real local launcher enables switching its own data workspace.
    # Tests/embedded callers have no implicit authority over the home directory.
    workspace_lock=threading.Lock()
    workspace_mutations=0
    workspace_reserved=False
    workspace_pending=False
    workspace_route="/api/v1/environment/workspace-change"

    @app.post(workspace_route)
    def change_workspace(request: dict):
        nonlocal workspace_pending
        if workspace_manager is None:
            raise HTTPException(404,detail={"code":"WORKSPACE_CHANGE_UNAVAILABLE"})
        if (set(request)!={"action","confirm"} or request["confirm"] is not True or
                request["action"] not in ("reset","restore")):
            raise HTTPException(422,detail={"code":"WORKSPACE_CONFIRMATION_REQUIRED"})
        try:
            # Existing worker locks cover orphan workers from earlier servers.
            # The middleware reservation prevents a concurrent local launch/build.
            folders={jobs.root/sid for sid in tuple(jobs.children)}
            if jobs.root.is_dir():
                folders.update(path for path in jobs.root.iterdir()
                    if KEY.fullmatch(path.name) and not path.is_symlink() and path.is_dir())
            if any(jobs.is_active(folder) for folder in folders):
                raise local_workspace.WorkspaceBlocked("WORKSPACE_ACTIVE_CALCULATION")
            result=workspace_manager.change(jobs.root.parent,request["action"])
            with workspace_lock:
                workspace_pending=True
            if workspace_restart is not None:
                # Uvicorn drains this response and all in-flight requests before
                # the launcher constructs the next app with fresh local state.
                workspace_restart()
                result={**result,"automatic_restart":True}
            return result
        except local_workspace.WorkspaceBlocked as exc:
            raise HTTPException(409,detail={"code":str(exc)}) from None
        except OSError:
            raise HTTPException(409,detail={"code":"WORKSPACE_CHANGE_IO_FAILED"}) from None

    @app.exception_handler(RequestValidationError)
    async def redact_source_credential_validation(request: Request, exc):
        # FastAPI's normal validation body includes a copy of the submitted
        # input. Never echo any part of Client ID/Secret on this one route.
        if request.url.path in ("/api/v1/source-credentials/save",
                                "/api/v1/simc-connection/confirm"):
            code=("SOURCE_API_CREDENTIAL_FIELDS_INVALID"
                  if request.url.path.endswith("source-credentials/save")
                  else "SIMC_CONNECTION_INPUTS_INVALID")
            return JSONResponse(
                {"detail":{"code":code}},
                status_code=422)
        return await request_validation_exception_handler(request,exc)

    @app.middleware("http")
    async def localhost_firewall(request: Request, call_next):
        nonlocal workspace_mutations,workspace_reserved
        raw_host=request.headers.get("host","")
        try:
            parsed=urlsplit("http://" + raw_host)
            valid_host=(parsed.hostname==LOCAL_HOST and
                        parsed.username is None and parsed.password is None and
                        parsed.path=="" and parsed.query=="" and parsed.fragment=="")
            port=parsed.port
        except ValueError:
            valid_host=False;port=None
        peer=request.client.host if request.client else None
        # 127.0.0.1 binding is enforced again in main(); this is a separate
        # DNS rebinding / non-loopback client defense.
        if not valid_host or peer not in ("127.0.0.1","::1","testclient"):
            return JSONResponse({"detail":{"code":"LOOPBACK_ONLY"}},403)
        expected_origin="http://" + raw_host
        origin=request.headers.get("origin")
        if origin is not None and origin != expected_origin:
            return JSONResponse({"detail":{"code":"FOREIGN_ORIGIN_BLOCKED"}},403)
        if request.headers.get("sec-fetch-site")=="cross-site":
            return JSONResponse({"detail":{"code":"CROSS_SITE_BLOCKED"}},403)
        if request.url.path not in ("/api/v1/health","/api/v1/bootstrap") and request.url.path not in PUBLIC_STATIC and request.url.path!=extension_script:
            if not secrets.compare_digest(
                request.headers.get("x-simc-local-token",""), key):
                return JSONResponse({"detail":{"code":"LOCAL_TOKEN_REQUIRED"}},403)
        if request.method in ("POST","PUT","PATCH","DELETE"):
            ct=request.headers.get("content-type","").split(";",1)[0].strip().lower()
            if ct!="application/json":
                return JSONResponse({"detail":{"code":"JSON_CONTENT_TYPE_REQUIRED"}},415)
            length=request.headers.get("content-length")
            if length:
                try:
                    large=int(length)>131072
                except ValueError:
                    return JSONResponse({"detail":{"code":"CONTENT_LENGTH_INVALID"}},400)
                if large:
                    return JSONResponse({"detail":{"code":"PAYLOAD_TOO_LARGE"}},413)
        mutation=request.method in ("POST","PUT","PATCH","DELETE")
        is_workspace=mutation and workspace_manager is not None and request.url.path==workspace_route
        is_prepare=mutation and request.url.path=="/api/v1/simc-updates/prepare-auto"
        # Opt-in combined app: serialize calculation-mutating HTTP operations
        # against each other and workspace switching. GET and cancel stay usable.
        # No new scheduler or separate worker lock.
        lane_mutation=(mutation and jobs.shared_calculation_lane and
            (request.url.path.startswith(("/api/v1/addon-a/","/api/v1/addon-b/",
                                          "/api/v1/longrun/","/api/v1/sessions/")))
            and not request.url.path.endswith("/cancel"))
        exclusive=is_workspace or is_prepare or lane_mutation
        if mutation:
            with workspace_lock:
                if workspace_pending:
                    return JSONResponse({"detail":{"code":"WORKSPACE_RESTART_REQUIRED"}},409)
                if workspace_reserved or (exclusive and workspace_mutations):
                    # Ordinary workspace/installation reservation retains its
                    # existing semantics; simultaneous calculation requests
                    # must retry rather than launch another worker.
                    return JSONResponse({"detail":{"code":"WORKSPACE_CHANGE_BUSY"}},409)
                if exclusive:
                    workspace_reserved=True
                else:
                    workspace_mutations+=1
        try:
            response = await call_next(request)
        finally:
            if mutation:
                with workspace_lock:
                    if exclusive:
                        workspace_reserved=False
                    else:
                        workspace_mutations-=1
        # No inline scripts, remote resources, or browser-side file/network APIs.
        # Token and local user output should not be cached by browser/proxy.
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; img-src 'self' data: https://render.worldofwarcraft.com; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        return response

    @app.get("/")
    def index():
        if extension_script is not None:
            html=(WEB_ASSETS/"index.html").read_text("utf8")
            html=html.replace("</head>",f'<script src="{extension_script}" defer></script></head>',1)
            return Response(html,media_type="text/html")
        return FileResponse(WEB_ASSETS / "index.html",media_type="text/html")

    @app.get("/assets/app.js")
    def browser_js():
        return FileResponse(WEB_ASSETS / "app.js",media_type="text/javascript")

    @app.get("/assets/styles.css")
    def browser_styles():
        return FileResponse(WEB_ASSETS / "styles.css",media_type="text/css")

    def updates_action(operation,*,read_only=False):
        # Never switch managed binaries during a running SimC worker.
        # Authenticated read-only status is safe and must remain available.
        if not read_only and any(jobs.is_active(jobs.root/sid) for sid in tuple(jobs.children)):
            raise HTTPException(409,detail={"code":"ACTIVE_SIMC_JOB_UPDATE_BLOCKED"})
        try:
            return operation()
        except simc_local_build.LocalBuildFailed as exc:
            raise HTTPException(exc.http_status,detail=exc.detail) from None
        except (simc_updates.UpdateBlocked,
                simc_one_click.ProvisionBlocked) as exc:
            raise HTTPException(422,detail={"code":str(exc)}) from None
        except (OSError,TimeoutError,ValueError,subprocess.SubprocessError) as exc:
            raise HTTPException(409,detail={"code":"OFFICIAL_SIMC_UPDATE_UNAVAILABLE",
                                           "kind":type(exc).__name__}) from None

    def remember_managed_selection(result):
        # Only call after an explicitly successful activation. Keep the manual
        # connection document as a fallback; the updater owns the active path.
        if result.get("active_binary") and result.get("installed"):
            try:
                simc_prefs.prefer_managed()
                result["connection_preference_saved"]=True
            except (simc_connection.SimCConnectionBlocked,OSError):
                # Installation already succeeded; report preference failure
                # separately, without pretending it rolled back.
                result["connection_preference_saved"]=False
        return result

    @app.get("/api/v1/simc-updates/status")
    def simc_update_status():
        return updates_action(updater.status,read_only=True)

    @app.post("/api/v1/simc-updates/check")
    def simc_update_check():
        # Preserve the historical raw offer contract for existing callers.
        return updates_action(updater.check)

    @app.get("/api/v1/simc-updates/local-build-progress")
    def simc_local_build_progress():
        return local_builder.progress()

    @app.get("/api/v1/simc-updates/prepare-progress")
    def simc_prepare_progress_status(request_id: str):
        with simc_prepare_progress_lock:
            phase=simc_prepare_progress.get(request_id)
        if phase=="LOCAL_BUILD":
            local=local_builder.progress()
            if local["active"] and local["stage"]:
                phase=local["stage"]
        return {"phase":phase}

    @app.post("/api/v1/simc-updates/prepare-auto")
    def simc_update_prepare_auto(http_request: Request, request: SimCAutoPrepareRequest | None = None):
        # One explicit user action, zero personal GitHub credentials. Only
        # authenticated local requests can change the managed binary pointer.
        # No automatic CI dispatch, no season changes, no DPS Native.
        tracked=http_request.headers.get("x-simc-season-progress","")
        tracked=tracked if re.fullmatch(r"[a-f0-9]{32}",tracked) else None
        def observe(phase):
            if tracked:
                with simc_prepare_progress_lock:
                    simc_prepare_progress[tracked]=phase
        def run():
            observe("CHECK_EXISTING")
            try:
                saved=simc_prefs.status()
            except (simc_connection.SimCConnectionBlocked,OSError):
                saved=None
            def confirm_saved(entry,managed,live_build):
                return simc_prefs.confirm(binary=entry["binary"],revision=entry["revision"],
                    static_cache=entry["static_cache"],managed=managed,
                    expected_game_build=live_build,expected_binary_sha256=entry["binary_sha256"])
            result=simc_one_click.prepare_one_click(updater,
                **({"saved_connection":saved,"confirm_saved":confirm_saved}
                   if (saved or {}).get("saved") else {}),
                **({"progress":observe} if tracked else {}),
                **({"local_builder":lambda source,build:local_builder.build(source,build,
                    allow_tool_install=request.allow_tool_install)}
                   if request is not None and request.allow_local_build else {}),
                **({"approved_live_update_sha":request.approved_live_update_sha}
                   if request is not None and request.approved_live_update_sha else {}))
            if result.get("status") in ("ALREADY_COMPATIBLE_MANAGED",
                    "OFFICIAL_BINARY_INSTALLED","PUBLIC_SELF_BUILT_BINARY_INSTALLED",
                    "LOCAL_SOURCE_BUILT_INSTALLED"):
                observe("SAVE_CONNECTION")
                return remember_managed_selection(result)
            return result
        try:
            return updates_action(run)
        finally:
            if tracked:
                with simc_prepare_progress_lock:
                    simc_prepare_progress.pop(tracked,None)

    @app.post("/api/v1/season-content/investigate-source")
    def season_content_investigate_source(request: SeasonSourceInvestigationRequest):
        # Explicit optional research action only. No install, core environment,
        # automatic invocation, binary attestation or module admission.
        with season_inventory_lock:
            return season_inventory.investigate(
                updater, revision=request.revision, game_build=request.game_build,
                baseline_revision=request.baseline_revision)

    @app.post("/api/v1/season-content/inspect-source")
    def season_content_inspect_source(request: SeasonSourceContentRequest):
        nonlocal season_discovery_report
        with season_inventory_lock:
            try:
                if request.auto_discover:
                    if request.paths is not None or request.profile_paths or request.module_option_groups is not None:
                        raise ValueError("AUTOMATIC_DISCOVERY_SCOPE_CONFLICT")
                    report=season_research.discover(updater, revision=request.revision,
                        game_build=request.game_build,baseline_revision=request.baseline_revision,
                        offset=request.offset,supported_specs=sessions.SUPPORTED)
                    season_discovery_report=report
                    return report
                args=request.model_dump(exclude={"module_option_groups","auto_discover"})
                if request.module_option_groups is not None:
                    args.update(module_option_groups=request.module_option_groups,
                                actor_keys={cl for cl,_ in sessions.SUPPORTED})
                return season_research.investigate(updater, **args)
            except (ValueError, OSError):
                raise HTTPException(422, detail={"code":"SEASON_SOURCE_RESEARCH_SCOPE_INVALID"}) from None

    @app.post("/api/v1/season-content/prepare-models")
    def season_content_prepare_models(request: SeasonSourceInvestigationRequest):
        # Optional source-only preparation, separate from G/J/F/O readiness.
        # Never selects a value or starts SimC. Exact scope cache owns reuse.
        with season_inventory_lock:
            try:
                return season_registration.prepare_source_inputs(updater,
                    revision=request.revision,game_build=request.game_build,
                    supported_specs=sessions.SUPPORTED)
            except (ValueError,OSError,season_modules.ModuleBlocked):
                return {"status":"SOURCE_DISCOVERY_UNRESOLVED","models":[],
                        "native_calls_now":0,"source_scope_complete":False}

    @app.post("/api/v1/season-content/register-local")
    def season_content_register_local(request: SeasonLocalInputRequest):
        # Only a server-observed exact scope is usable. No client-supplied
        # source proof, executable, filesystem location or arbitrary option key.
        with season_inventory_lock:
            try:
                args=request.model_dump()
                report,fields=season_research.resolve_manual_scopes(updater,
                    revision=request.revision,game_build=request.game_build,
                    fields=args["fields"],report=season_discovery_report)
                args["fields"]=fields
                return season_registration.register_local(report,**args)
            except (season_modules.ModuleBlocked,OSError) as exc:
                raise HTTPException(422,detail={"code":str(exc) if isinstance(exc,season_modules.ModuleBlocked)
                    else "SEASON_LOCAL_REGISTRY_WRITE_FAILED"}) from None

    @app.get("/api/v1/season-content/modules")
    def season_content_modules(game_build: str, revision: str):
        try:
            return season_modules.catalog(game_build,revision)
        except season_modules.ModuleBlocked as exc:
            raise HTTPException(422,detail={"code":str(exc)}) from None

    @app.post("/api/v1/season-content/import-module")
    def season_content_import_module(request: SeasonModuleImportRequest):
        try:
            return season_modules.import_choice(**request.model_dump(),
                actor_keys={cl for cl,_ in sessions.SUPPORTED})
        except season_modules.ModuleBlocked as exc:
            raise HTTPException(422,detail={"code":str(exc)}) from None

    @app.post("/api/v1/simc-updates/check-compatible")
    def simc_update_check_compatible():
        # Explicit user-click only; no Native DPS or season build. Do not
        # conflate a saved SimC header observation with a fresh CLI check.
        def run():
            result=updater.check_for_retail_compatibility()
            try:
                saved=(simc_prefs.status().get("saved") or {})
                observed=saved.get("observed_game_build")
                if observed and re.fullmatch(r"\d+(?:\.\d+){3}",observed):
                    comp=result["retail_compatibility"]
                    comp["saved_simc_observed_build"]=observed
                    comp["saved_simc_observation_fresh"]=False
                    comp["saved_simc_matches_kr_build"]=(
                        observed==comp.get("kr_game_build")
                        if comp.get("kr_game_build") else None)
            except (ValueError,OSError,TypeError,KeyError):
                pass
            return result
        return updates_action(run)

    @app.post("/api/v1/simc-updates/install")
    def simc_update_install(request:UpdateInstallRequest):
        return updates_action(lambda:remember_managed_selection(updater.install(request.filename)))

    @app.post("/api/v1/simc-updates/install-local")
    def simc_update_install_local(request:UpdateLocalArchiveRequest):
        return updates_action(lambda:remember_managed_selection(updater.install_local(request.archive_path)))

    @app.post("/api/v1/simc-updates/install-self-built")
    def simc_update_install_self_built(request:UpdateSelfBuiltZipRequest):
        # User-picked local artifact only. No GitHub token, remote URL,
        # automatic compilation, official-distribution claim or DPS Native.
        return updates_action(
            lambda:remember_managed_selection(updater.install_self_built(request.artifact_path)))

    @app.post("/api/v1/simc-updates/rollback")
    def simc_update_rollback():
        return updates_action(lambda:remember_managed_selection(updater.rollback()))


    @app.get("/api/v1/verified-oil-loadouts")
    def verified_oil_loadouts(ilevel: int = 334, game_build: str | None = None):
        try:
            return jobs.installed_oil_loadouts(ilevel,game_build)
        except environment_manifest.EnvironmentBlocked as exc:
            raise blocked(exc) from None

    @app.post("/api/v1/season-option-catalog")
    def repair_selected_optional_choices(request: SelectedOptionalRepairRequest):
        """Repair only missing selected consumables on the exact installed scope."""
        from v995_optional_consumable_refresh import (
            contains_selected,effective_registry,refresh)
        build,level,sha=(request.game_build,request.target_ilevel,
                         request.installed_manifest_sha256)
        selected=request.selected_tokens
        if (not selected or not set(selected)<={"food","potion","augmentation"} or
                any(not re.fullmatch(r"[a-z0-9_]{1,100}",token) or
                    token in ("source_default","disabled") for token in selected.values())):
            raise HTTPException(422,detail={"code":"SEASON_OPTIONAL_REPAIR_SELECTION_INVALID"})
        with jobs.season_source_lock:
            matched=environment_build.find_verified_installed_season_environment(
                jobs.root,level,expected_game_build=build,
                expected_installed_manifest_sha256=sha,exact_catalog_documents=True)
            if matched is None:
                raise HTTPException(422,detail={"code":"SEASON_OPTIONS_EXACT_INSTALLED_SCOPE_REQUIRED"})
            installed,_=matched
            if (installed.get("manifest_sha256")!=sha or installed.get("game_build")!=build
                    or installed.get("target_ilevel")!=level):
                raise HTTPException(422,detail={"code":"SEASON_OPTIONS_EXACT_INSTALLED_SCOPE_REQUIRED"})
            docs=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
            path=docs/("v212_installed_"+sha[:20]+".json")
            registry=effective_registry(path,installed)
            if contains_selected(registry,selected):
                result={"status":"OPTIONAL_CONSUMABLE_REFRESH_REUSED",
                        "native_calls":0,"network_calls":0,"budget_rebuilt":False}
            else:
                snapshot=_verified_saved_profile_snapshot(
                    docs,installed,docs/("v113_profile_"+sha[:20]+".json"))
                result=refresh(path,installed,
                    snapshot.get("environment_result") if snapshot is not None else None,
                    selected=selected)
            # Same effective v995 registry used by v218 preflight/runtime.
            choices=_v680_public_installed_optional_choices(installed,root=jobs.root)
        return {"schema":"v1060_selected_optional_repair_v1",
                "source_scope":"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
                "season_build":build,"target_ilevel":level,
                "installed_manifest_sha256":sha,
                "installed_optional_consumable_choices":choices,
                "optional_consumable_refresh":result}

    @app.get("/api/v1/season-option-catalog")
    def season_option_catalog(game_build: str | None = None,
                              target_ilevel: int = 334,
                              installed_manifest_sha256: str | None = None,
                              include_enchant_diagnostic: bool = False):
        """Read-only option scope; an explicit v212 SHA cannot use old sources."""
        exact=(game_build is not None or
               installed_manifest_sha256 is not None)
        if exact and (
                type(game_build) is not str or
                re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                type(installed_manifest_sha256) is not str or
                re.fullmatch(r"[a-f0-9]{64}",
                             installed_manifest_sha256) is None or
                not 1<=target_ilevel<=1000):
            raise HTTPException(422,detail={
                "code":"SEASON_OPTIONS_EXACT_INSTALLED_SCOPE_REQUIRED"})
        try:
            fresh=jobs._verified_fresh_profile_result
            compilation=(fresh.get("source_compilation")
                         if type(fresh) is dict else None)
            sealed=None
            if exact:
                docs=(jobs.root/"_fresh_season_sources"/
                      ("wago_"+game_build)/"fresh_source")
                installed_path=docs/("v212_installed_"+
                                     installed_manifest_sha256[:20]+".json")
                if (docs.is_symlink() or
                    installed_path.is_symlink() or
                    not installed_path.is_file()):
                    raise environment_manifest.EnvironmentBlocked(
                        "INSTALLED_SEASON_OPTION_SOURCE_MISSING")
                # The exact v216 owner reads and authenticates the original
                # installed document, catalog and both v217 stage receipts.
                # Consume that SAME verified document instead of separately
                # reading/verifying the installed manifest before the owner.
                matched=environment_build.find_verified_installed_season_environment(
                    jobs.root,target_ilevel,expected_game_build=game_build,
                    expected_installed_manifest_sha256=installed_manifest_sha256,
                    exact_catalog_documents=True)
                if matched is None:
                    raise environment_manifest.EnvironmentBlocked(
                        "INSTALLED_SEASON_OPTION_STAGE_RECEIPT_CHANGED")
                sealed,source=matched
                if (sealed["manifest_sha256"]!=installed_manifest_sha256 or
                    sealed["game_build"]!=game_build or
                    sealed["target_ilevel"]!=target_ilevel):
                    raise environment_manifest.EnvironmentBlocked(
                        "INSTALLED_SEASON_OPTION_IDENTITY_MISMATCH")
                source_path=environment_build.installed_source_catalog_path(
                    docs.parent,source)
            else:
                source_path=(pathlib.Path(compilation["source_catalog_path"])
                             if type(compilation) is dict and
                             type(compilation.get("source_catalog_path")) is str
                             else jobs.source_catalog_path())
            published=(ui_catalog.public_options(source_path)
                       if source_path else ui_catalog.public_options())
            if exact and (
                published.get("source_catalog",{}).get("manifest_sha256")!=
                    sealed["source_catalog_manifest_sha256"] or
                published.get("season_build")!=game_build):
                raise environment_manifest.EnvironmentBlocked(
                    "INSTALLED_SEASON_OPTION_PROJECTION_SOURCE_CHANGED")
            # Only the actual verified installed v212 environment can expose
            # new-season runeforges. A v213 source-only candidate is not a
            # selectable item. Never fall back to hardcoded web IDs.
            choices={"status":"DK_RUNEFORGE_NOT_INSTALLED","items":[]}
            oil={"status":"NO_POSITIVE_O_INSTALLED","items":[]}
            # v212 may have completed policy-A registration while v196/v098
            # still lack a general user-selected static E vector and final
            # SimC profile binding. Publish its EXACT installed identity as
            # read-only registration, not an executable enchant choice.
            supplemental_diagnostic=None
            registered={"status":"NO_VERIFIED_INSTALLED_ENCHANTS",
                        "items":[],"runtime_selectable":False,
                        "new_approval_granted":False}
            if exact:
                doc=sealed
                installation={"manifest_sha256":installed_manifest_sha256}
                option_source_verified=True
            else:
                installation=(compilation.get("verified_environment_install")
                              if type(compilation) is dict else None)
                option_source_verified=False
                if type(installation) is dict:
                    path=pathlib.Path(installation["stage_output_path"])
                    if path.is_file() and not path.is_symlink():
                        doc,_=environment_manifest.read_json(path)
                        environment_manifest.verify_fresh_installed_environment(doc)
                        option_source_verified=(
                            doc["manifest_sha256"]==installation["manifest_sha256"]
                            and doc["source_catalog_manifest_sha256"]==
                            published.get("source_catalog",{}).get(
                                "manifest_sha256"))
            if option_source_verified:
                if exact:
                    confirmed=doc["published_verified_options"]
                    scroll_ids=official_ko_env.verified_enchant_scroll_ids(
                        source_path.parent.parent,doc,source)
                    # A corrupt optional attachment does not break the
                    # already verified base options or consumables.
                    try:
                        attachment=environment_manifest.read_recovered_enchant_registration(
                            source_path.parent.parent,doc)
                        if attachment is not None:
                            attachments=[attachment]+environment_manifest.read_recovered_enchant_extensions(
                                source_path.parent.parent,doc,attachment)
                            for item in attachments:
                                confirmed=confirmed+item["rows"]
                                scroll_ids.update({int(k):v for k,v in
                                    item["registry"]["scroll_item_ids"].items()})
                            # The original v213 candidate list remains
                            # scoped to its exact installed catalog. Only
                            # the separate verified registration supplies
                            # recovered choices; JS already reads that list.
                    except (OSError,ValueError,TypeError,KeyError,AttributeError):
                        pass
                    from v996_supplemental_enchant_registration import optional_registrations,diagnose
                    additions=optional_registrations(source_path.parent.parent,doc)
                    if include_enchant_diagnostic:
                        snapshot=None
                        if not additions:
                            try:snapshot=jobs._read_verified_fresh_profile_snapshot(doc)
                            except (OSError,ValueError,TypeError,KeyError,environment_manifest.EnvironmentBlocked):
                                pass
                        supplemental_diagnostic=diagnose(source_path.parent.parent,doc,
                            (snapshot or {}).get("fresh_permanent_enchant_item_source"),
                            existing_registrations=additions)
                    for additional in additions:
                        confirmed=confirmed+additional["rows"]
                        scroll_ids.update({int(k):v for k,v in additional["registry"]["scroll_item_ids"].items()})
                    scroll_display=(official_ko_env.read_display(jobs.root,game_build,
                                    set(scroll_ids.values())) if scroll_ids else {})
                    # Read exact original classification for display only. The
                    # immutable registration, runtime eligibility and E stay untouched.
                    primary_display={}
                    for item in source.get("enchant_classification",{}).get("rows",[]):
                        allowed=_primary_enchant_display_specs(item)
                        if allowed is not None:primary_display[item["enchant_id"]]=allowed
                    # Leg kits/thread are supplementary rows. Reuse the authenticated
                    # v583 compact owner, once per distinct physical source.
                    if any(r.get("slot")=="legs" for a in additions for r in a["rows"]):
                        from v996_supplemental_enchant_registration import _physical
                        checked_refs=set()
                        for addition in additions:
                            ref=addition["registry"]["physical_source"]
                            key=ref["receipt_sha256"]
                            if key in checked_refs:continue
                            checked_refs.add(key)
                            try:
                                raw=_physical(source_path.parent.parent,ref)
                                for item in raw.get("supplemental_gear_effects_source_only",{}).get("rows",[]):
                                    allowed=_primary_enchant_display_specs(item)
                                    if allowed is not None:primary_display[item["enchant_id"]]=allowed
                            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                                pass
                    registered={"status":(
                        "INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING"
                        if confirmed else "NO_VERIFIED_INSTALLED_ENCHANTS"),
                        "items":[{
                            "enchant_id":entry["enchant_id"],
                            "slot":entry["slot"],
                            "simc_token":entry["simc_token"],
                            **({"primary_display_dps_specs":primary_display[entry["enchant_id"]]}
                               if entry["enchant_id"] in primary_display else {}),
                            "highest_verified_quality_rank":
                                entry["highest_verified_quality_rank"],
                            **({"physical_scroll_item_id":scroll_ids[entry["enchant_id"]],
                                **scroll_display.get(scroll_ids[entry["enchant_id"]],{})}
                               if entry["enchant_id"] in scroll_ids else {}),
                            **({"verified_fixed_E":
                                    dict(entry["verified_fixed_E"]),
                                "chmv_budget_receipt_sha256":
                                    entry["chmv_budget_receipt_sha256"]}
                               if "verified_fixed_E" in entry else {})}
                            for entry in confirmed],
                        "installed_manifest_sha256":doc["manifest_sha256"],
                        # A signed Policy A item with a verified E0 vector
                        # may use the exact-user v098/v096 profile route.
                        # This is not an effect/proc proof and does not
                        # make unrelated E+/unknown options selectable.
                        "installed_E0_final_finger_candidates":[{
                            "enchant_id":entry["enchant_id"],
                            "simc_token":entry["simc_token"],
                            "slot":entry["slot"],
                            "highest_verified_quality_rank":
                                entry["highest_verified_quality_rank"],
                            "chmv_budget_receipt_sha256":
                                entry["chmv_budget_receipt_sha256"]}
                            for entry in confirmed
                            if entry.get("slot")=="finger1/finger2"
                            and type(entry.get("verified_fixed_E")) is dict
                            and set(entry["verified_fixed_E"])==
                                set(environment_manifest.season_budget.STATS)
                            and all(type(entry["verified_fixed_E"][stat])
                                    is int and
                                    0<=entry["verified_fixed_E"][stat]<=100000
                                    for stat in environment_manifest.
                                        season_budget.STATS)
                            and environment_manifest.valid_sha(
                                entry.get("chmv_budget_receipt_sha256"))],
                        "runtime_selectable":False,
                        "unresolved":"FINAL_USER_ITEM_AND_SIMC_MASK_STILL_VERIFIED_AT_START",
                        "new_approval_granted":False}
                source=doc.get("verified_DK_runeforges")
                if type(source) is dict:
                    choices={"status":"PINNED_DK_RUNES_INSTALLED",
                             "items":source["items"],
                             "source_sha256":source["source_sha256"],
                             "source_manifest_sha256":
                                 source["manifest_sha256"],
                             "game_build":source["game_build"]}
                positive=doc.get("official_O_physical_source")
                if type(positive) is dict:
                    oil={"status":"VERIFIED_INSTALLED_O_HAND_SET_ONLY",
                         "items":[{"hand":hand,**row}
                             for hand,row in sorted(
                                 positive["oil_by_hand"].items())],
                         "source_sha256":
                             positive["original_O_source_sha256"],
                         "user_selectable_individually":False}
            # v535: source-bound per-user runtime *candidates*, separate
            # from the general unapproved season catalogue. Do not mark
            # unverified source rows or other character/loadouts selectable.
            exact_runtime={"status":"EXACT_USER_RUNTIME_SCOPE_UNAVAILABLE",
                           "items":[],"general_selectable":False}
            if exact and doc.get("game_build")==exact_e0_enchant.BUILD:
                try:
                    projected=exact_positive_enchant.project(
                        doc,{"finger1":8025},manual_final_T=None)
                    if (projected["base_B"]==3137 and
                        doc["target_ilevel"]==334):
                        exact_e0_enchant.source(
                            exact_e0_enchant.CHOICE,source_path)
                        items=[{"enchant_id":7967,
                                "name":"독수리의 눈",
                                "fixed_E":dict(exact_e0_enchant.ZERO),
                                "status":"EXACT_RUNTIME_NATIVE_WITNESSED"}]
                        for eid,name in ((8025,"실버문의 기민함"),
                                         (7965,"아마니의 특화")):
                            _,E=exact_positive_enchant.source(
                                {"finger1":eid},source_path)
                            items.append({
                                "enchant_id":eid,"name":name,
                                "fixed_E":E,
                                "status":"EXACT_RUNTIME_NATIVE_WITNESSED"})
                        exact_runtime={
                            "status":"EXACT_V528_V530_V532_V533_USER_ONLY",
                            "items":items,"general_selectable":False,
                            "game_build":doc["game_build"],
                            "target_ilevel":334,
                            "installed_manifest_sha256":
                                doc["manifest_sha256"],
                            "scope":{"class":"hunter","spec":"survival",
                                     "race":"human",
                                     "finger1_item_id":268266,
                                     "trinket_ids":[270175,270173],
                                     "oil_hands":[],"special_items":[],
                                     "embellishments":[]}}
                except (exact_e0_enchant.SourceBlocked,
                        exact_positive_enchant.PositiveEnchantBlocked,
                        ui_catalog.CatalogBlocked,
                        environment_manifest.EnvironmentBlocked,
                        KeyError,ValueError,TypeError):
                    pass
            # v665: display-only same-effect family for an EXACT signed
            # installed 70961 ring E pair. No effect or budget approval.
            if exact and game_build=="12.1.5.70961":
                import v197_enchant_effect_families as ring_families
                signed={row["enchant_id"]:row for row in
                        registered.get("items",[])
                        if row.get("slot")=="finger1/finger2" and
                        type(row.get("verified_fixed_E")) is dict}
                for entry in published.get("enchant_candidates",{}).get("items",[]):
                    row=signed.get(entry.get("enchant_id"))
                    if (not row or row.get("simc_token")!=entry.get("token")
                        or not entry["token"].startswith("enchant_ring__")):
                        continue
                    family=ring_families.RING_EFFECTS.get(
                        entry["token"].split("__",1)[1])
                    if family is None or family[1] not in ("regular","stronger"):
                        continue
                    stat,rank=family
                    E=row["verified_fixed_E"]
                    if (type(E.get(stat)) is not int or E[stat]<=0 or
                        any(type(value) is not int or value!=0
                            for key,value in E.items() if key!=stat)):
                        continue
                    entry["effect_family"]=stat
                    entry["preferred_if_same_effect_source"]=(
                        "STRONGER_VARIANT_REPORTED" if rank=="stronger"
                        else "WEAKER_VARIANT_REPORTED")
            # Exact installed v212 choices are one owner for web and
            # profile. The old uninstalled route remains source_default-only.
            optional=(_v680_public_installed_optional_choices(doc,root=jobs.root)
                      if option_source_verified else
                      {"schema":"v113_current_season_optional_consumables_v1",
                       **profile_stage.current_season_approved_optional_choices(),
                       "source_default_simc_token":"disabled",
                       "diamond_id":[0],"omnium_talents":["source_default"],
                       "installed_manifest_sha256":None,"items":[]})
            return {**published,
                    "installed_optional_consumable_choices":optional,
                    "verified_exact_user_enchant_runtime":exact_runtime,
                    **({"source_scope":"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
                        "installed_manifest_sha256":installed_manifest_sha256}
                       if exact else {}),
                    "verified_installed_enchant_registrations":registered,
                    **({"supplemental_enchant_diagnostic":supplemental_diagnostic}
                       if supplemental_diagnostic is not None else {}),
                    "verified_weapon_enhancements":{
                "dk_runeforges":choices,"weapon_oils":oil}}
        except (ui_catalog.CatalogBlocked, OSError, ValueError, KeyError,
                TypeError, AssertionError,
                environment_manifest.EnvironmentBlocked) as exc:
            return {"schema":ui_catalog.SCHEMA,
                    "status":"SOURCE_OPTION_CATALOG_UNAVAILABLE",
                    "detail_code":type(exc).__name__,
                    "proven_native_input_choices":{},
                    "enchant_candidates":{"total":0,"groups":{},
                                          "items":[],"selectable_count":0},
                    "native_calls_now":0,"new_approval_granted":False}

    @app.get("/api/v1/options")
    def options():
        # v108 SUPPORTED contains historical SimC-recognized tokens. These
        # are NOT current-season item/quality/selection approvals. The web
        # product always requests current_season_product=True. Its normal
        # v216/v113 Build binds no optional food/potion/augmentation, so only
        # source_default (resolved to disabled by v218) is newly selectable.
        # Keep the legacy token catalogue for existing saved-session display,
        # without silently converting it into a new season registration.
        approved_optional=profile_stage.current_season_approved_optional_choices()
        return {
            "current_season_product_choices":{
                "schema":"v113_current_season_optional_consumables_v1",
                "status":"NONDEFAULT_UNADMITTED_UNTIL_VERIFIED_SEASON_BINDING",
                **approved_optional,
                # Current v218 admits no new historical diamond or Folio rows.
                "diamond_id":[0],"omnium_talents":["source_default"],
                "source_default_simc_token":"disabled",
                "nondefault_user_selectable":False},
            "food":["source_default",*sorted(consumables.SUPPORTED["food"])],
            "potion":["source_default",*sorted(consumables.SUPPORTED["potion"])],
            "augmentation":["source_default",*sorted(consumables.SUPPORTED["augmentation"])],
            "diamond_id":[0,*sorted(consumables.DIAMONDS)],
            "omnium_talents":["source_default",*sorted(consumables.OMNIUM_PRESETS)],
            "display_labels":choice_labels.labels(),
            "embellishments":choice_labels.public_embellishments()
        }



    @app.get("/api/v1/environment/official-game-terms")
    def official_game_terms(game_build: str | None = None):
        """Read-only validated Blizzard ko_KR playable labels, no network."""
        if game_build is not None and (
            re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None):
            raise HTTPException(422,detail={"code":"GAME_BUILD_FORMAT_INVALID"})
        build=game_build or jobs._current_fresh_game_build
        if build is None:
            return {"schema":official_playable_terms.SCHEMA,
                    "status":"SEASON_BUILD_NOT_SELECTED",
                    "names":{"class":{},"spec":{},"race":{}},
                    "native_calls_now":0,"network_calls_now":0}
        return official_playable_terms.public(jobs.root,build)

    @app.get("/api/v1/environment/official-ko-localization")
    def official_ko_localization_status(game_build: str | None = None):
        """Read-only verified Korean label cache; no network or new Native."""
        import re as _re
        if game_build is not None and (
            _re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None):
            raise HTTPException(422,detail={"code":"GAME_BUILD_FORMAT_INVALID"})
        build=game_build or jobs._current_fresh_game_build
        if not build:
            return {"schema":official_ko_env.SCHEMA,
                    "status":"SEASON_BUILD_NOT_SELECTED",
                    "native_calls_now":0,"network_calls_now":0}
        return official_ko_env.cache_status(jobs.root,build)

    @app.get("/api/v1/environment/installed-budget")
    def exact_installed_budget(game_build: str,
                               target_ilevel: int,
                               installed_manifest_sha256: str,
                               selected_flask_item_id: int,
                               reference_G_track: str = "general"):
        """User-selected exact installed source only. No Native or rebuild."""
        if (re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                not 1<=target_ilevel<=1000 or
                re.fullmatch(r"[a-f0-9]{64}",
                             installed_manifest_sha256) is None or
                not 1<=selected_flask_item_id<=999999999 or
                reference_G_track not in ("general","fury_dual_2h")):
            raise HTTPException(422,detail={
                "code":"EXISTING_INSTALLED_BUDGET_SCOPE_INVALID",
                "check":"SCOPE_INPUT"})
        failure_stage=[]
        try:
            report=_v677_verified_existing_budget(
                jobs,game_build=game_build,target_ilevel=target_ilevel,
                installed_manifest_sha256=installed_manifest_sha256,
                selected_flask_item_id=selected_flask_item_id,
                required_reference_G_track=reference_G_track,
                failure_stage=failure_stage)
        except (OSError,ValueError,TypeError,KeyError,
                stage_engine.StageExecutionBlocked,
                environment_manifest.EnvironmentBlocked):
            report=None
        if report is None:
            raise HTTPException(409,detail={
                "code":"EXISTING_INSTALLED_BUDGET_SOURCE_NOT_VERIFIED",
                "check":failure_stage[0] if failure_stage else "UNCLASSIFIED_ORIGINAL"})
        return report

    @app.get("/api/v1/season-gear")
    def current_season_gear(game_build: str | None = None,
                            target_ilevel: int = 334,
                            installed_manifest_sha256: str | None = None):
        """Read-only source-bound candidate choices, never item approval."""
        return _current_season_gear(game_build,target_ilevel,installed_manifest_sha256,
                                    include_refresh=True)

    def _annotate_current_trinket_roles(base,root,build):
        # Read-only optional metadata; failure must not hide any choices.
        try:
            import v737_trinket_loot_spec_source as roles
            role_sources=roles.read_sources(root,build)
            if role_sources is not None:
                roles.annotate_trinkets(base["choices"]["trinket"],build,role_sources)
                _annotate_trinket_primary_loot(base["choices"]["trinket"])
        except (OSError,ValueError,TypeError,KeyError):
            pass
        try:
            rows=base["choices"]["trinket"]
            limits=environment_build.read_trinket_equipment_limits(
                stage_root=root,build=build,item_ids={r["item_id"] for r in rows},
                crafted_ids={r["item_id"] for r in rows if r.get("source_crafted_equipment")})
            for row in rows:
                if row["item_id"] in limits:
                    row["equipment_limit"]=limits[row["item_id"]]
        except (OSError,ValueError,TypeError,KeyError):
            pass
        return base

    def _current_season_gear(game_build,target_ilevel,installed_manifest_sha256,
                             *,include_refresh):
        if game_build is not None or installed_manifest_sha256 is not None:
            if (type(game_build) is not str or
                    re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                    type(installed_manifest_sha256) is not str or
                    re.fullmatch(r"[a-f0-9]{64}",
                                 installed_manifest_sha256) is None or
                    not 1<=target_ilevel<=1000):
                raise HTTPException(422,detail={
                    "code":"SEASON_GEAR_EXACT_INSTALLED_SCOPE_REQUIRED"})
            empty={"schema":season_gear.SCHEMA,
                   "status":"SEASON_GEAR_INSTALLED_SOURCE_UNAVAILABLE",
                   "season_build":game_build,
                   "source_scope":"EXACT_INSTALLED_V212_REQUIRED",
                   "choices":{k:[] for k in ("trinket",
                     "special_effect_gear_candidate","selectable_stat_craft")},
                   "count":0,"native_calls_now":0,
                   "ordinary_equipment_user_selectable":False,
                   "full_season_completeness_confirmed":False}
            try:
                docs=(jobs.root/"_fresh_season_sources"/
                      ("wago_"+game_build)/"fresh_source")
                receipt=docs/("v212_installed_"+
                              installed_manifest_sha256[:20]+".json")
                matched=environment_build.find_verified_installed_season_environment(
                    jobs.root,target_ilevel,expected_game_build=game_build,
                    expected_installed_manifest_sha256=installed_manifest_sha256,
                    exact_catalog_documents=True)
                if matched is None:
                    return empty
                # The original v216 owner has already checked the exact
                # v212, linked v213 bytes/revision and v217 receipts.
                installed,source=matched
                groups=source["catalog"]["gear"]["slot_groups"]
                ids={item["item_id"] for rows in groups.values()
                     for item in rows if item.get("category") in (
                         "trinket","special_effect_gear_candidate",
                         "selectable_stat_craft")}
                import v848_embellishment_recipe_source as embellishment_source
                emb=embellishment_source.effective_installed_options(receipt,installed)
                material_ids={row["material_item_id"] for row in (emb or {}).values()}
                display=official_ko_env.read_display(jobs.root,game_build,ids|material_ids)
                names={i:display[i]["official_name_ko"] for i in ids if i in display}
                base=_project_user_equipment_compatibility(
                    season_gear.public_installed_v213_candidates(
                        source,installed_manifest_sha256=installed_manifest_sha256,
                        official_names=names),
                    (row for group in groups.values() for row in group))
                for role in ("trinket","special_effect_gear_candidate"):
                    for row in base["choices"][role]:
                        preview=display.get(row["item_id"],{}).get(official_ko_env.PREVIEW_FIELD)
                        if preview is not None:row[official_ko_env.PREVIEW_FIELD]=preview
                if emb is not None:
                    # Presentation copy only; never rename the sealed SimC effect.
                    base["embellishments"]={token:{**row,
                        **display.get(row["material_item_id"],{})}
                        for token,row in emb.items()}
                    if not emb and installed.get("installed_embellishments_pending") is True:
                        base["embellishments_source_pending"]=True
                # Gear source selection is also a specific G budget track.
                # This is the already verified v212 receipt, not a new read.
                base["reference_G_track"]=installed.get(
                    "official_G_reference_track","general")
                layout=environment_manifest.installed_J_layout_scope(installed) or {}
                if layout.get("representative_spec") is not None:
                    base["socket_profile_spec"]=layout["representative_spec"]
                # Read-only presentation metadata, independent of target ilvl.
                crafted_default=myth_target_source.installed_crafting_default(
                    jobs.root,game_build)
                if crafted_default is not None:
                    base["season_crafting_default"]=crafted_default
                if not include_refresh:return base
                # Restore verified source-only selectable additions on GET,
                # including after server restart. Never mutate v213/v212.
                # A missing or ambiguous derived source leaves base intact.
                try:
                    with jobs.season_source_lock:
                        refreshed=jobs.season_gear_refresh_cache.get(game_build)
                        if refreshed is None:
                            refreshed=environment_build.read_sealed_selectable_gear_generation(
                                stage_root=docs.parent,build=game_build)
                            if refreshed is not None:
                                refreshed={**refreshed,"special_generation_verified":True,
                                           "explicit_refresh_complete":False}
                                jobs.season_gear_refresh_cache[game_build]=refreshed
                    if refreshed is None:return _annotate_current_trinket_roles(base,docs.parent,game_build)
                    candidate=refreshed["candidate"]
                    if candidate.get("season_build")!=game_build:return _annotate_current_trinket_roles(base,docs.parent,game_build)
                    old_ids={r["item_id"] for rows in groups.values() for r in rows}
                    additions={r["item_id"] for r in candidate["items"]
                        if r["category"]=="trinket" and r["item_id"] not in old_ids}
                    old_special_rows={r["item_id"]:r for r in base["choices"]["special_effect_gear_candidate"]}
                    special_ids=_refreshed_special_ids(refreshed,old_ids,
                        existing_special_ids=set(old_special_rows),
                        existing_special_rows=old_special_rows)
                    new_display=official_ko_env.read_display(jobs.root,game_build,
                                                         additions|special_ids)
                    new_names={i:r["official_name_ko"] for i,r in new_display.items()}
                    rows=_project_user_equipment_compatibility(
                        season_gear.public_options(candidate,official_names=new_names),
                        candidate["items"])["choices"]
                    for role,ids,count_key in (
                        ("trinket",additions,"refreshed_trinket_count"),
                        ("special_effect_gear_candidate",special_ids,"refreshed_special_count")):
                        new=[r for r in rows[role] if r["item_id"] in ids]
                        for row in new:
                            preview=new_display.get(row["item_id"],{}).get(official_ko_env.PREVIEW_FIELD)
                            if preview is not None:row[official_ko_env.PREVIEW_FIELD]=preview
                        prior={r["item_id"]:r for r in base["choices"][role]}
                        added=[r for r in new if r["item_id"] not in prior]
                        if role=="special_effect_gear_candidate":
                            for row in new:
                                old=prior.get(row["item_id"])
                                if _public_effect_option_extension(old,row):
                                    prior[row["item_id"]]={**old,
                                        "required_options":dict(row["required_options"]),
                                        "season_list_basis":row["season_list_basis"]}
                        base["choices"][role]=sorted(
                            list(prior.values())+added,
                            key=lambda r:(r["name"].casefold(),r["item_id"]))
                        base["count"]+=len(added)
                        base[count_key]=len(added)
                        base["verified_ko_item_names"]+=sum("name_ko" in r for r in added)
                    variable=_merge_verified_variable_craft_choices(base,candidate,rows)
                    if variable:
                        by_id={r["item_id"]:r for r in variable}
                        base["choices"]["selectable_stat_craft"]=[
                            by_id.get(r["item_id"],r) for r in base["choices"]["selectable_stat_craft"]]
                    base["source_generation_sha256"]=refreshed["source_generation_sha256"]
                except (OSError,ValueError,TypeError,KeyError):
                    pass
                return _annotate_current_trinket_roles(base,docs.parent,game_build)
            except (OSError,ValueError,KeyError,TypeError):
                return empty
        # Historical browsing fallback only. It is NOT an installed v212
        # environment and is never used when an installed SHA was supplied.
        try:
            catalog=season_gear.read()
            ids={row["item_id"] for row in catalog["items"]
                 if row["category"] in ("trinket",
                      "special_effect_gear_candidate","selectable_stat_craft")}
            names=official_ko_env.read_names(
                jobs.root,catalog["season_build"],ids)
            return _project_user_equipment_compatibility(
                season_gear.public_options(catalog,official_names=names),
                catalog["items"])
        except (season_gear.GearBlocked, ValueError, OSError, KeyError):
            return {"schema":season_gear.SCHEMA,
                    "status":"SEASON_GEAR_CATALOG_UNAVAILABLE",
                    "choices":{k:[] for k in ("trinket","special_effect_gear_candidate","selectable_stat_craft")},
                    "count":0,"manual_exact_id_allowed":False,
                    "manual_exact_id_exception":"CRAFTED_EQUIPMENT_VARIANTS_ONLY",
                    "ordinary_equipment_user_selectable":False,
                    "full_season_completeness_confirmed":False,
                    "native_calls_now":0}

    def _public_effect_option_extension(old,new):
        # Presentation only; v098/v101 independently check the exact
        # selected physical row and sealed generation before profile use.
        if (type(old) is not dict or old.get("required_options") is not None or
                new.get("season_list_basis")!="SEALED_CONTEXT_FREE_EFFECT_OPTION" or
                not all(old.get(k)==new.get(k) for k in
                        ("item_id","inventory_type","class_id","subclass_id"))):
            return False
        required=new.get("required_options")
        return (type(required) is dict and set(required)=={"bonus_id"} and
                type(required["bonus_id"]) is str and
                re.fullmatch(r"[1-9][0-9]{0,9}",required["bonus_id"]) is not None)

    def _refreshed_special_ids(refreshed,old_ids,*,existing_special_ids=None,
                               existing_special_rows=None):
        if not refreshed.get("special_generation_verified"):return set()
        candidate=refreshed["candidate"]
        import v101_common_representative_equipment as common
        # An installed candidate can exist without being selectable. Admit a
        # newly proven variant through the same predicate as the profile owner,
        # rather than treating every previously stored ID as already visible.
        return {r["item_id"] for r in candidate["items"]
                if (r["item_id"] not in old_ids or
                    (existing_special_ids is not None and r["item_id"] not in existing_special_ids and
                     (r.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION" or
                      common.inherent_crafted_input(r) is not None)) or
                    _public_effect_option_extension((existing_special_rows or {}).get(r["item_id"]),r)) and
                bootstrap.refreshed_special_source_eligible(
                    r,candidate.get("db2_display_season_id"))}

    @app.post("/api/v1/season-gear/refresh")
    def refresh_installed_season_gear(game_build: str,target_ilevel: int,
                                      installed_manifest_sha256: str,
                                      refresh_embellishments: bool=True,
                                      crafting_default_only: bool=False):
        """Refresh choices without re-installing the verified numeric scope.

        Trinkets use the existing exact-ID profile path. Special choices
        require the same unique sealed generation used by v098's selected
        source connection; no provisional crafted/bonus-only promotion.
        """
        result={"schema":"season_selectable_gear_refresh_v1",
                "status":"SEASON_SELECTABLE_GEAR_REFRESH_PENDING",
                "season_build":game_build,"target_ilevel":target_ilevel,
                "installed_manifest_sha256":installed_manifest_sha256,
                "source_catalog_manifest_sha256":None,
                "new_trinkets":[],"new_special_items":[],"new_special_pending_count":None,
                "native_calls_now":0,"network_calls_now":0,
                "budget_rebuilt":False,"full_season_completeness_confirmed":False}
        # A ready exact variant may bypass the normal Build POST, including
        # its optional CurrencyTypes collection. Verify the original v212
        # and linked v213 once, but do not construct the unrelated gear UI
        # projection (localization, gear rows, enchant/embellishment options).
        if crafting_default_only:
            if (re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                    re.fullmatch(r"[a-f0-9]{64}",installed_manifest_sha256) is None or
                    not 1<=target_ilevel<=1000):
                raise HTTPException(422,detail={
                    "code":"SEASON_GEAR_EXACT_INSTALLED_SCOPE_REQUIRED"})
            matched=environment_build.find_verified_installed_season_environment(
                jobs.root,target_ilevel,expected_game_build=game_build,
                expected_installed_manifest_sha256=installed_manifest_sha256,
                exact_catalog_documents=True)
            if matched is None:return result
            installed,catalog=matched
            catalog_sha=installed.get("source_catalog_manifest_sha256")
            if (installed.get("manifest_sha256")!=installed_manifest_sha256 or
                    installed.get("game_build")!=game_build or
                    installed.get("target_ilevel")!=target_ilevel or
                    type(catalog_sha) is not str or
                    re.fullmatch(r"[a-f0-9]{64}",catalog_sha) is None or
                    catalog.get("manifest_sha256")!=catalog_sha):
                return result
            with jobs.season_source_lock:
                proof=myth_target_source.installed_crafting_default(
                    jobs.root,game_build,allow_collect=True)
            result["status"]="SEASON_CRAFTING_DEFAULT_SOURCE_CHECKED"
            result["source_catalog_manifest_sha256"]=catalog_sha
            result["season_crafting_default"]=proof
            if proof is not None:
                result["network_calls_now"]=proof.get("network_calls_now",0)
            return result
        base=_current_season_gear(game_build,target_ilevel,installed_manifest_sha256,
                                  include_refresh=False)
        result["source_catalog_manifest_sha256"]=base.get("source_catalog_manifest_sha256")
        if (base.get("source_scope")!="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES"
            or base.get("installed_manifest_sha256")!=installed_manifest_sha256):
            return result
        # Existing variant preparation may not invoke normal Build at all.
        # Use the same optional source owner; a failed trinket refresh must
        # not suppress an already verified embellishment attachment.
        if refresh_embellishments and (
                "embellishments" not in base or base.get("embellishments_source_pending")):
            with jobs.season_source_lock:
                optional=environment_build.refresh_existing_embellishments(
                    stage_root=jobs.root/"_fresh_season_sources"/("wago_"+game_build),
                    installed_manifest_sha256=installed_manifest_sha256,include_options=True)
            result["embellishment_source_status"]=optional["status"]
            result["network_calls_now"]+=optional["network_calls"]
            if "options" in optional:
                result["embellishments"]=optional["options"]
        try:
            with jobs.season_source_lock:
                refreshed=jobs.season_gear_refresh_cache.get(game_build)
                # GET restoration and a completed explicit refresh are
                # different: the former need not have attempted bonus raw,
                # and an optional source failure must be retryable.
                if (refreshed is None or not refreshed.get("explicit_refresh_complete") or
                        _season_gear_review_needs_replay(
                            refreshed.get("bonus_effect_review",{}))):
                    root=jobs.root/"_fresh_season_sources"/("wago_"+game_build)
                    refreshed=environment_build.refresh_existing_season_gear_source(
                        stage_root=root,build=game_build)
                    # Confirm the same unambiguous generation v098 will
                    # resolve on selection. Only small sealed files, not
                    # another raw acquisition or numeric environment Build.
                    sealed=None
                    needs_special_seal=any(bootstrap.refreshed_special_source_eligible(
                            r,refreshed["candidate"].get("db2_display_season_id"))
                           for r in refreshed["candidate"]["items"])
                    if not needs_special_seal:
                        import v101_common_representative_equipment as common
                        needs_special_seal=any(common.inherent_variable_crafted_input(r) is not None
                                               for r in refreshed["candidate"]["items"])
                    if needs_special_seal:
                        sealed=environment_build.read_sealed_selectable_gear_generation(
                            stage_root=root,build=game_build)
                    # The reader can select a different authenticated receipt
                    # for an identical catalogue. Use its identity, exactly as
                    # v098 will, only when the complete candidate is equal.
                    if (sealed is not None and
                            sealed["source_generation_sha256"]!=refreshed["source_generation_sha256"] and
                            sealed["candidate"]==refreshed["candidate"]):
                        refreshed={**refreshed,"source_generation_sha256":
                                   sealed["source_generation_sha256"]}
                    review_count=refreshed.get("bonus_effect_review",{}).get(
                        "selected_effect_option_count")
                    # A completed raw review with selected options is not a
                    # completed overlay when the options never reached the
                    # candidate. Keep this optional work retryable.
                    overlay_pending=(type(review_count) is int and review_count>0 and
                        review_count!=sum(
                            r.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION"
                            for r in refreshed["candidate"]["items"]))
                    refreshed={**refreshed,"bonus_effect_overlay_pending":overlay_pending,
                        "special_generation_verified":(
                        sealed is not None and
                        sealed["source_generation_sha256"]==refreshed["source_generation_sha256"])}
                    # Display can reuse a partial result, but an explicit
                    # refresh must retry failed optional acquisition. The
                    # raw owner already reuses successful same-build bytes.
                    jobs.season_gear_refresh_cache.pop(game_build,None)
                    # Raw bonus observation is not proof that v098 can
                    # resolve the selectable generation. Keep incomplete
                    # refreshes retryable without admitting unsealed rows.
                    if (refreshed.get("supplementary_delve_status") in (
                            "SUPPLEMENTARY_SOURCE_OBSERVED",
                            "SUPPLEMENTARY_SOURCE_PARTIAL") and
                            refreshed.get("bonus_effect_review",{}).get("status")==
                                "POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED" and
                            not refreshed["bonus_effect_overlay_pending"] and
                            (not needs_special_seal or refreshed["special_generation_verified"])):
                        jobs.season_gear_refresh_cache[game_build]={
                            **refreshed,"network_calls":0,"explicit_refresh_complete":True}
                else:
                    # Retry only the optional limit-category owner after a
                    # verified cached equipment refresh, never recompile G/gear.
                    bonus=refreshed.get("bonus_effect_review",{})
                    graph=bonus.get("equipment_limit_source_review")
                    if (graph is not None and bonus.get(
                            "equipment_limit_category_review",{}).get("status")==
                            "EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING"):
                        limits=environment_build.refresh_equipment_limit_categories(
                            root=jobs.root/"_fresh_season_sources"/("wago_"+game_build),
                            build=game_build,limit_review=graph)
                        refreshed={**refreshed,"bonus_effect_review":{
                            **bonus,"equipment_limit_category_review":limits},
                            "network_calls":limits["network_calls_by_stage"]}
                        jobs.season_gear_refresh_cache[game_build]={
                            **refreshed,"network_calls":0}
                # A partial display cache is not a declaration of complete
                # optional acquisition. Keep the browser's retry decision in
                # sync with the same owner decisions, including category-only
                # recovery and a nested variable-craft failure.
                bonus=refreshed.get("bonus_effect_review",{})
                retry_pending=(
                    not jobs.season_gear_refresh_cache.get(game_build,{}).get(
                        "explicit_refresh_complete") or
                    _season_gear_review_needs_replay(bonus) or
                    bonus.get("equipment_limit_category_review",{}).get("status")==
                        "EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING")
                # Independent optional retry: do not repeat gear refresh
                # merely because loot-spec metadata is missing.
                role_review=environment_build.refresh_trinket_loot_spec_sources(
                    stage_root=jobs.root/"_fresh_season_sources"/("wago_"+game_build),
                    build=game_build)
            result["network_calls_now"]+=refreshed["network_calls"]+role_review["network_calls_by_stage"]
            result["loot_spec_source_status"]=role_review["status"]
            source=refreshed["candidate"]
            prior_ids={r["item_id"] for rows in base["choices"].values() for r in rows}
            new_ids={r["item_id"] for r in source["items"]
                     if r["category"]=="trinket" and r["item_id"] not in prior_ids}
            old_special_rows={r["item_id"]:r for r in base["choices"]["special_effect_gear_candidate"]}
            special_ids=_refreshed_special_ids(refreshed,prior_ids,
                existing_special_ids=set(old_special_rows),existing_special_rows=old_special_rows)
            names=official_ko_env.read_names(jobs.root,game_build,new_ids|special_ids)
            rows=_project_user_equipment_compatibility(
                season_gear.public_options(source,official_names=names),
                source["items"])["choices"]
            # Metadata may change even when no new equipment is admitted.
            # Project once over the union of the installed and new IDs.
            union=base["choices"]["trinket"]+[
                r for r in rows["trinket"] if r["item_id"] in new_ids]
            enriched=_annotate_current_trinket_roles(
                {"choices":{"trinket":union}},
                jobs.root/"_fresh_season_sources"/("wago_"+game_build),game_build)
            # Existing GET and refresh use the same projection. Carry only
            # already-visible IDs, retaining all observed categories.
            result["equipment_acquisition_categories"]={}
            for role in ("trinket","special_effect_gear_candidate"):
                current={r["item_id"]:r for r in rows[role]}
                admitted=new_ids if role=="trinket" else special_ids
                for r in base["choices"][role]+[x for x in rows[role] if x["item_id"] in admitted]:
                    categories=set(r["acquisition_categories"])
                    same=current.get(r["item_id"])
                    if same is not None and all(r.get(k)==same.get(k) for k in
                            ("inventory_type","class_id","subclass_id")):
                        categories.update(same["acquisition_categories"])
                    result["equipment_acquisition_categories"][str(r["item_id"])]=[
                        key for key in ("raid","mplus","delve","crafted") if key in categories]
            result["trinket_equipment_limits"]={str(r["item_id"]):r.get("equipment_limit")
                for r in enriched["choices"]["trinket"]}
            if role_review["status"]=="TRINKET_LOOT_SPEC_SOURCE_OBSERVED":
                _annotate_trinket_primary_loot(enriched["choices"]["trinket"])
                metadata={str(r["item_id"]):r["loot_spec_metadata"]
                    for r in enriched["choices"]["trinket"] if "loot_spec_metadata" in r}
                if metadata:result["trinket_loot_spec_metadata"]=metadata
                else:result["loot_spec_source_status"]="TRINKET_LOOT_SPEC_SOURCE_PENDING"
            # Preserve the exact same pending population as the old count,
            # using the already loaded source rows, never another source scan.
            from v165_current_season_gear_pool import SPECIAL_INVENTORY_TYPES
            pending_specials=[]
            craft_review=refreshed.get("bonus_effect_review",{}).get(
                "inherent_fixed_craft_input_review",{})
            variable_choices=(_merge_verified_variable_craft_choices(base,source,rows)
                if refreshed.get("special_generation_verified") else [])
            variable_ids={r["item_id"] for r in variable_choices}
            pending=craft_review.get("pending_items")
            craft_pending=([r for r in pending if r["item_id"] not in variable_ids]
                           if pending is not None else None)
            craft_reasons={r["item_id"]:r["reason"] for r in (craft_pending or [])}
            # Hidden installed candidates are not admitted choices. Retain
            # their exact pending reasons instead of losing them from diagnostics.
            known_ids={r["item_id"] for r in base["choices"]["special_effect_gear_candidate"]}|special_ids
            for r in source["items"]:
                if r["category"]!="special_effect_gear_candidate" or r["item_id"] in known_ids:
                    continue
                kinds=sorted({e["source"] for e in r.get("source_evidence",[])})
                if not refreshed.get("special_generation_verified"):
                    reason="SELECTABLE_GENERATION_UNVERIFIED"
                elif r["inventory_type"] not in SPECIAL_INVENTORY_TYPES:
                    reason="UNSUPPORTED_SPECIAL_INVENTORY"
                elif kinds and set(kinds)<={"crafted_fixed_gear","selectable_stat_craft"}:
                    reason="CRAFTED_ONLY_SOURCE_NOT_ADMITTED"
                else:
                    reason="CURRENT_LOOT_ORIGIN_NOT_ADMITTED"
                pending_specials.append({"item_id":r["item_id"],
                    "inventory_type":r["inventory_type"],"source_kinds":kinds,
                    "reason":reason,
                    **({"source_reason":craft_reasons[r["item_id"]]}
                       if reason=="CRAFTED_ONLY_SOURCE_NOT_ADMITTED" and
                       r["item_id"] in craft_reasons else {})})
            pending_specials.sort(key=lambda r:r["item_id"])
            bonus_reason=bonus.get("reason")
            bonus_table=bonus.get("source_table")
            result.update(status="SEASON_TRINKET_SOURCE_REFRESHED",
                equipment_source_retry_pending=retry_pending,
                bonus_effect_reason=bonus_reason if isinstance(bonus_reason,str) and
                    re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",bonus_reason) else None,
                bonus_effect_source_table=bonus_table if isinstance(bonus_table,str) and
                    bonus_table in environment_build.bonus_effect_review.COLUMNS else None,
                source_generation_sha256=refreshed["source_generation_sha256"],
                supplementary_delve_status=refreshed["supplementary_delve_status"],
                bonus_effect_source_status=refreshed.get("bonus_effect_review",{}).get("status"),
                equipment_limit_category_source_status=refreshed.get(
                    "bonus_effect_review",{}).get("equipment_limit_category_review",{}).get("status"),
                crafted_effect_variant_source_status=refreshed.get(
                    "bonus_effect_review",{}).get("crafted_effect_variant_review",{}).get("status"),
                inherent_fixed_craft_input_source_status=refreshed.get(
                    "bonus_effect_review",{}).get("inherent_fixed_craft_input_review",{}).get("status"),
                crafted_set_input_source_status=refreshed.get(
                    "bonus_effect_review",{}).get("crafted_set_input_review",{}).get("status"),
                inherent_variable_craft_input_source_status=bonus.get(
                    "inherent_fixed_craft_input_review",{}).get(
                    "variable_craft_input_review",{}).get("status"),
                special_generation_verified=refreshed.get("special_generation_verified") is True,
                bonus_effect_overlay_pending=refreshed.get("bonus_effect_overlay_pending") is True,
                supplementary_delve_unresolved_count=refreshed.get(
                    "supplementary_delve_unresolved_count"),
                new_trinkets=[r for r in rows["trinket"] if r["item_id"] in new_ids],
                mplus_trinket_coverage=refreshed.get("mplus_trinket_coverage"),
                new_special_items=[r for r in rows["special_effect_gear_candidate"]
                                   if r["item_id"] in special_ids],
                new_special_pending_count=len(pending_specials),
                new_special_pending_items=pending_specials,
                inherent_crafted_pending_items=craft_pending,
                inherent_variable_craft_items=variable_choices)
        except (stage_engine.StageExecutionBlocked,environment_build.EnvironmentBuildBlocked,
                OSError,ValueError,TypeError,KeyError) as exc:
            # Optional choices are not a numeric environment requirement.
            # Export only stable internal codes, never local paths or data.
            code=str(exc)
            if isinstance(exc,(stage_engine.StageExecutionBlocked,
                               environment_build.EnvironmentBuildBlocked)) and re.fullmatch(
                    r"[A-Z][A-Z0-9_]{0,119}(?::[A-Z][A-Z0-9_]{0,119})?",code):
                result["reason"]=code
            else:
                result["reason"]="SEASON_GEAR_REFRESH_SOURCE_UNAVAILABLE"
        # User-requested incremental equipment refresh is also the
        # migration path for name-only caches from previous releases.
        try:
            with jobs.locale_cache_lock:
                credentials=jobs.source_credential_store.load()
                display_scope={**base,"choices":{**base["choices"],
                    "trinket":base["choices"]["trinket"]+result["new_trinkets"],
                    "special_effect_gear_candidate":base["choices"]["special_effect_gear_candidate"]+
                        result["new_special_items"]},
                    "embellishments":result.get("embellishments",base.get("embellishments",{}))}
                display_result=official_ko_env.build_for_verified_gear(
                    jobs.root,game_build,display_scope,credentials=credentials)
                result["network_calls_now"]+=display_result["network_calls_now"]
                result["official_display_refresh"]=display_result
                materials=display_scope["embellishments"] or {}
                visible_ids={row["item_id"] for role in ("trinket","special_effect_gear_candidate")
                             for row in display_scope["choices"][role]}
                display=official_ko_env.read_display(jobs.root,game_build,visible_ids|
                    {row["material_item_id"] for row in materials.values()})
                result["official_equipment_display"]={str(i):display[i] for i in visible_ids if i in display}
                if materials:
                    result["embellishments"]={token:{**row,**display.get(row["material_item_id"],{})}
                                              for token,row in materials.items()}
                    result.setdefault("embellishment_source_status","EMBELLISHMENT_INSTALLED_OPTIONS_REUSED")
        except (local_source_keys.CredentialBlocked,official_ko_env.LocalizationBlocked,
                OSError,ValueError,TypeError,KeyError,AttributeError):
            pass
        return result

    # One bounded negative-detail retry per build/item during this local
    # server lifetime. No recurring poll and no new persistent cache.
    display_detail_retries={}
    linked_display_cache={}
    @app.get("/api/v1/season-item-icons")
    def installed_season_item_icons(game_build: str,
                                    target_ilevel: int,
                                    installed_manifest_sha256: str,
                                    include_choices: bool = False,
                                    complete_worklist: bool = False):
        """Display-only official media for exact installed candidate IDs.

        This endpoint uses an already verified season/gear scope and local
        Windows credentials. No newly submitted arbitrary item IDs, no Native,
        no DB mutation, no season admission or source cache invalidation.
        """
        if (re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                not 1<=target_ilevel<=1000 or
                re.fullmatch(r"[a-f0-9]{64}",
                             installed_manifest_sha256) is None):
            raise HTTPException(422,detail={
                "code":"ITEM_ICONS_VERIFIED_SEASON_SCOPE_REQUIRED"})
        gear=current_season_gear(game_build,target_ilevel,
                                 installed_manifest_sha256)
        if (gear.get("status")!="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" or
            gear.get("source_scope")!=
                "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" or
            gear.get("installed_manifest_sha256")!=installed_manifest_sha256):
            return {"schema":official_item_icons.SCHEMA,
                    "status":"VERIFIED_SEASON_GEAR_UNAVAILABLE",
                    "icons":{},"requested":0,"network_calls_now":0,
                    "native_calls":0,"display_only":True}
        visible=gear.get("choices") or {}
        ids=sorted({x["item_id"] for kind in
                    ("trinket","special_effect_gear_candidate")
                    for x in visible.get(kind,[])
                    if type(x) is dict and type(x.get("item_id")) is int})
        if (not ids and not include_choices) or len(ids)>official_item_icons.MAX_VISIBLE_ITEMS:
            return {"schema":official_item_icons.SCHEMA,
                    "status":"MEDIA_SOURCE_SIZE_OUT_OF_SCOPE",
                    "icons":{},"requested":len(ids),"network_calls_now":0,
                    "native_calls":0,"display_only":True}
        choice_ids=set()
        choice_roles={}
        option_scope_observed=False
        preparation_scope_observed=False
        def add_choice(item_id,role):
            if type(item_id) is int and 0<item_id<=999999999:
                choice_ids.add(item_id)
                choice_roles.setdefault(item_id,set()).add(role)
        enchant_ids=set()
        terms=None
        locale_network=0
        terms_network=0
        if include_choices:
            # Use the same exact server projections as the actual menus,
            # never client-supplied arbitrary media IDs or guessed enchant IDs.
            try:
                options=season_option_catalog(game_build,target_ilevel,installed_manifest_sha256)
                if (options.get("source_scope")=="VERIFIED_INSTALLED_V212_OPTION_CATALOG"
                        and options.get("installed_manifest_sha256")==installed_manifest_sha256):
                    option_scope_observed=True
                    optional=options.get("installed_optional_consumable_choices") or {}
                    if optional.get("installed_manifest_sha256")==installed_manifest_sha256:
                        for row in optional.get("items",[]):
                            if row.get("kind") in ("food","potion","augmentation"):
                                add_choice(row.get("item_id"),row["kind"])
                    registration=options.get("verified_installed_enchant_registrations") or {}
                    if registration.get("installed_manifest_sha256")==installed_manifest_sha256:
                        enchant_ids.update(row["physical_scroll_item_id"]
                            for row in registration.get("items",[])
                            if type(row.get("physical_scroll_item_id")) is int)
                        for i in enchant_ids:add_choice(i,"verified_enchant")
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                pass
            try:
                loadouts=jobs.installed_oil_loadouts(target_ilevel,game_build)
                preparation_scope_observed=(
                    loadouts.get("schema")=="v113_verified_installed_oil_loadouts_v1"
                    and loadouts.get("game_build")==game_build
                    and loadouts.get("target_ilevel")==target_ilevel)
                for i,roles in official_ko_env.preparation_display_roles(
                    loadouts,game_build,target_ilevel).items():
                    for role in roles:add_choice(i,role)
                # Exact source-identified optional choices already shown in the
                # menus also need their media, even before installed admission.
                optional_source=loadouts.get("optional_preparation_source") or {}
                if (preparation_scope_observed
                        and optional_source.get("schema")=="v113_common_optional_preparation_v1"
                        and optional_source.get("game_build")==game_build
                        and optional_source.get("status")=="SOURCE_IDENTIFIED_PREPARATION_ONLY"
                        and optional_source.get("user_selectable") is False):
                    for row in optional_source.get("items",[]):
                        if row.get("kind") in ("food","potion"):
                            add_choice(row.get("item_id"),row["kind"])
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                pass
            for row in (gear.get("embellishments") or {}).values():
                add_choice(row.get("material_item_id"),"embellishment_material")
            for row in visible.get("selectable_stat_craft",[]):
                if (row.get("inherent_crafted_input") or {}).get("basis")==\
                        "SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL":
                    add_choice(row.get("item_id"),"selectable_stat_craft")
            terms=official_playable_terms.read(jobs.root,game_build)
        try:
            credentials=jobs.source_credential_store.load()
        except (local_source_keys.CredentialBlocked,OSError):
            credentials=None
        if include_choices:
            # Display refresh for existing installations: no environment
            # rebuild or Native. Fetch only missing exact display metadata.
            try:
                with jobs.locale_cache_lock:
                    if terms is None:
                        outcome=official_playable_terms.build_for_environment(
                            jobs.root,game_build,credentials=credentials)
                        terms_network=outcome.get("network_calls_now",0)
                        terms=official_playable_terms.read(jobs.root,game_build)
                    display_roles={i:set(roles) for i,roles in choice_roles.items()}
                    if complete_worklist:
                        for role in ("trinket","special_effect_gear_candidate"):
                            for item in visible.get(role,[]):
                                if item.get("item_id") in ids:
                                    display_roles.setdefault(item["item_id"],set()).add(role)
                    display_ids=set(display_roles)
                    if display_ids and len(display_ids)<=official_ko_env.MAX_IDS:
                        known=official_ko_env.read_display(jobs.root,game_build,display_ids)
                        attempted=display_detail_retries.setdefault(game_build,set())
                        if len(display_detail_retries)>8:
                            oldest=next(iter(display_detail_retries))
                            if oldest!=game_build:display_detail_retries.pop(oldest)
                        retry={i for i in display_ids if i in known and i not in attempted and
                               official_ko_env.DETAIL_ROLES.intersection(display_roles[i]) and
                               official_ko_env.DETAIL_FIELDS<=set(known[i]) and
                               official_ko_env.effect_display_status(known[i])!="KOREAN_TEXT_AVAILABLE"}
                        missing={i:sorted(display_roles[i]) for i in sorted(display_ids)
                                 if i not in known or
                                 (official_ko_env.DETAIL_ROLES.intersection(display_roles[i]) and
                                  not official_ko_env.DETAIL_FIELDS<=set(known[i])) or
                                 (complete_worklist and
                                  official_ko_env.PREVIEW_ROLES.intersection(display_roles[i]) and
                                  official_ko_env.PREVIEW_FIELD not in known[i])}
                        # First acquire missing observations, then retry older
                        # incomplete ones without starving new items.
                        missing.update({i:sorted(display_roles[i]) for i in sorted(retry)})
                        # Ordinary binds remain bounded batches. Explicit
                        # builds attempt all missing display rows once.
                        if not complete_worklist:
                            missing=dict(list(missing.items())[:official_ko_env.MAX_FETCH])
                        if missing:
                            chosen_retry=retry&set(missing)
                            outcome=official_ko_env._build_for_roles(jobs.root,game_build,
                                missing,credentials=credentials,retry_incomplete_ids=chosen_retry)
                            locale_network=outcome.get("network_calls_now",0)
                            if locale_network>0:
                                attempted.update(chosen_retry)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                pass
        with jobs.equipment_icon_lock:
            # Persist only successful optional media observations, not the
            # numeric install SHA or SimC version. Reopen without refetching.
            if game_build not in jobs.equipment_icon_cache:
                jobs.equipment_icon_cache[game_build]=official_item_icons.read_media_cache(
                    jobs.root,game_build)
            cache=jobs.equipment_icon_cache[game_build]
            if include_choices and len(set(ids)|choice_ids)<=official_item_icons.MAX_VISIBLE_ITEMS:
                prior_count=len(cache)
                doc=official_item_icons.collect_menu_media(ids,choice_ids,terms,credentials,cache,
                    **({"complete_worklist":True} if complete_worklist else {}))
                if len(cache)>prior_count:
                    official_item_icons.store_media_cache(jobs.root,game_build,cache)
            elif ids:
                doc=official_item_icons.collect_display(ids,credentials,cache)
            else:
                doc={"schema":official_item_icons.SCHEMA,"status":"PARTIAL","icons":{},
                     "requested":len(choice_ids),"pending":len(choice_ids),
                     "network_calls_now":0,"native_calls":0,"display_only":True}
        # Names are independent of media availability and include already
        # admitted refreshed gear. Use the original v335 store and lock.
        display=official_ko_env.read_display(jobs.root,game_build,ids)
        choice_display=official_ko_env.read_display(jobs.root,game_build,choice_ids) if choice_ids else {}
        linked_details={}
        if include_choices:
            wanted={i for i in choice_ids
                if "embellishment_material" in choice_roles[i] and
                official_ko_env.effect_display_status(choice_display.get(i,{}))!="KOREAN_TEXT_AVAILABLE"}
            if wanted:
                # Same exact installed source per server process. One read
                # of the original sealed spelltext for unresolved materials;
                # no hover requests or new persistent cache.
                key=(game_build,installed_manifest_sha256)
                with jobs.locale_cache_lock:
                    if key not in linked_display_cache:
                        if len(linked_display_cache)>=8:
                            linked_display_cache.pop(next(iter(linked_display_cache)))
                        linked_display_cache[key]=official_ko_env.linked_embellishment_display(
                            jobs.root,game_build,installed_manifest_sha256,wanted)
                    linked_details={str(i):v for i,v in linked_display_cache[key].items() if i in wanted}
        # Coverage is for the exact observed current menu, not a claim
        # about every seasonal item or a new gameplay admission authority.
        effect_ids={i for i in choice_ids
                    if official_ko_env.DETAIL_ROLES.intersection(choice_roles[i])}
        names={**display,**choice_display}
        icon_items={int(i) for i in set(doc.get("icons",{}))|set(doc.get("choice_icons",{}))}
        roster=set(ids)|choice_ids
        coverage={"schema":"v1042_observed_menu_presentation_v1",
            "game_build":game_build,"target_ilevel":target_ilevel,
            "installed_manifest_sha256":installed_manifest_sha256,
            "choice_scope_observed":bool(include_choices and option_scope_observed and
                preparation_scope_observed and not gear.get("embellishments_source_pending")),
            "icons":{"requested":len(roster),"available":len(roster&icon_items)},
            "names":{"requested":len(roster),"available":len(roster&set(names))},
            "effects":{"requested":len(effect_ids),"available":sum(
                official_ko_env.effect_display_status(choice_display.get(i,{}))==
                "KOREAN_TEXT_AVAILABLE" for i in effect_ids)},
            "gear_previews":{"requested":len(ids),"available":sum(
                official_ko_env.PREVIEW_FIELD in display.get(i,{}) for i in ids)},
            "playable_media_pending":max(0,doc.get("pending",0)-
                (len(roster)-len(roster&icon_items))),
            "linked_effect_fallback_count":len(linked_details),
            "media_status":doc.get("status"),
            "media_provider_status":doc.get("provider_status",doc.get("status")),
            "complete_worklist_requested":complete_worklist,
            "display_only":True,"native_calls":0}
        return {**doc,"presentation_coverage":coverage,
                "choice_linked_effect_details":linked_details,"names_ko":{str(i):row["official_name_ko"] for i,row in display.items()},
                "choice_names_ko":{str(i):row["official_name_ko"] for i,row in choice_display.items()},
                "choice_details":{str(i):row["official_effect_ko"] for i,row in choice_display.items()
                                  if official_ko_env.effect_display_status(row)=="KOREAN_TEXT_AVAILABLE"},
                "choice_effect_status":{str(i):official_ko_env.effect_display_status(choice_display.get(i,{}))
                                       for i in sorted(choice_ids)
                                       if official_ko_env.DETAIL_ROLES.intersection(choice_roles[i])},
                "item_previews":{str(i):row[official_ko_env.PREVIEW_FIELD]
                                 for i,row in display.items() if official_ko_env.PREVIEW_FIELD in row},
                "localization_network_calls_now":locale_network,
                "playable_terms_network_calls_now":terms_network}

    @app.get("/api/v1/season-item-preview")
    def installed_season_item_preview(game_build: str, target_ilevel: int,
                                      installed_manifest_sha256: str, item_id: int):
        # Display-only and only exact installed selectable IDs. No arbitrary
        # remote URL, no input supplied to the simulator, no source writes.
        if (re.fullmatch(r"\d+(?:\.\d+){3}",game_build) is None or
                not 1<=target_ilevel<=1000 or not 1<=item_id<=999999999 or
                re.fullmatch(r"[a-f0-9]{64}",installed_manifest_sha256) is None):
            raise HTTPException(422,detail={"code":"ITEM_PREVIEW_SCOPE_INVALID"})
        gear=current_season_gear(game_build,target_ilevel,installed_manifest_sha256)
        if (gear.get("status")!="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" or
            gear.get("source_scope")!="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" or
            gear.get("installed_manifest_sha256")!=installed_manifest_sha256 or
            not any(row.get("item_id")==item_id for kind in
                    ("trinket","special_effect_gear_candidate")
                    for row in gear.get("choices",{}).get(kind,[]))):
            raise HTTPException(404,detail={"code":"ITEM_PREVIEW_NOT_IN_VERIFIED_CATALOG"})
        row=official_ko_env.read_display(jobs.root,game_build,{item_id}).get(item_id,{})
        preview=row.get(official_ko_env.PREVIEW_FIELD)
        return {"schema":official_item_icons.DETAIL_SCHEMA,"item_id":item_id,
                "status":"COMPLETE" if preview is not None else "DETAIL_CACHE_PENDING",
                **({"preview":preview} if preview is not None else {}),
                "display_only":True,"native_calls":0,"network_calls_now":0}

    @app.get("/api/v1/native-batches")
    def native_batches():
        return {"schema":batch_view.SCHEMA,
                "batches":batch_view.find_batches(snapshots),
                "native_calls_now":0,
                "mode":"LOCAL_COPIED_REPORT_READ_ONLY"}

    @app.get("/api/v1/native-batches/{batch_id}/results")
    def native_batch_results(batch_id: str):
        try:
            return batch_view.view_batch(snapshots,batch_id)
        except batch_view.BatchViewBlocked as exc:
            # Do not return original path, source profile or raw SimC JSON.
            raise HTTPException(422,detail={"code":str(exc).split(":",1)[0]}) from None

    @app.get("/api/v1/sessions")
    def recent_sessions(include_summary: bool=False):
        return jobs.recent_sessions(include_summary=include_summary)

    @app.get("/api/v1/health")
    def health():
        return {"schema":SCHEMA,"mode":"LOCAL_ONLY",
                "native_called_by_health":False,"supported_dps":len(sessions.SUPPORTED)}

    @app.get("/api/v1/bootstrap")
    def browser_bootstrap():
        import parallel_native_contract as parallel
        import parallel_cpu_topology as topology
        from parallel_extended_contract import SUPPORTED_WORKERS
        capacity=parallel.available_cpu_count()
        return {"schema":SCHEMA,"session_token":key,
                "parallel_cpu_capacity":capacity,
                "parallel_cpu_topology":topology.describe(capacity),
                "parallel_contract":parallel.CONTRACT,
                "parallel_supported_workers":list(SUPPORTED_WORKERS),
                "supported":[{"class":cl,"spec":spec}
                             for cl,spec in sessions.SUPPORTED],
                "local_only":True,
                **({"environment_workspace":workspace_manager.status(jobs.root.parent)}
                   if workspace_manager is not None else {})}

    @app.get("/api/v1/defaults")
    def defaults():
        # Compact v146 starters and season representative catalog now serve
        # all 26 DPS without legacy complete source .simc fixtures.
        # A plan for the 24 new cases selects the independent path only at
        # target334; non-334 retains a separate historical source-backed route.
        archetypes=[]
        for pair in sessions.SUPPORTED:
            controls=sessions.standard_controls(pair)
            # The default season environment installs no weapon oil (O=0).
            # The browser must not silently request the legacy main-hand oil.
            # User-selected oil remains explicit and source-bound at prepare.
            controls["oil_hands"]=[]
            scope=("SOURCE_INDEPENDENT_SEASON_CATALOG"
                   if pair in bootstrap.PURE_PRODUCT_SPECS else
                   "SOURCE_INDEPENDENT_TARGET334_VALIDATED_BATCH")
            archetypes.append({"class":pair[0],"spec":pair[1],**controls,
                               "representative_scope":scope})
        # Metadata is not part of reusable /plan user controls.
        known_races={"/".join(pair):list(info["allowed_races"])
                     for pair in sessions.SUPPORTED
                     if (info:=bootstrap.pure.contracts.lookup(*pair)) is not None
                     and info["allowed_races"] is not None}
        return {"archetypes":archetypes,
                "allowed_races_by_spec":known_races,
                "unavailable_missing_legacy_fixtures":[]}

    @app.get("/api/v1/simc-connection/status")
    def simc_connection_status():
        try:
            return simc_prefs.status()
        except simc_connection.SimCConnectionBlocked as exc:
            raise HTTPException(422,detail={"code":str(exc)}) from None

    @app.post("/api/v1/simc-connection/confirm")
    def simc_connection_confirm(request: SimCConnectionConfirmRequest):
        # Explicit user click only. A tiny display_build=2 CLI call is not DPS.
        if any(jobs.is_active(jobs.root/sid) for sid in tuple(jobs.children)):
            raise HTTPException(409,detail={
                "code":"ACTIVE_SIMC_JOB_CONNECTION_CHECK_BLOCKED"})
        try:
            return simc_prefs.confirm(
                binary=request.binary,revision=request.revision,
                static_cache=request.static_cache,managed=updater.status())
        except simc_connection.SimCConnectionBlocked as exc:
            raise HTTPException(422,detail={"code":str(exc)}) from None

    @app.get("/api/v1/source-credentials/status")
    def source_credentials_status():
        """No identifiers, secret values, credential path, or external IO."""
        try:
            return jobs.source_credential_store.status()
        except local_source_keys.CredentialBlocked as exc:
            raise blocked(exc) from None

    @app.post("/api/v1/source-credentials/save")
    def source_credentials_save(request: LocalSourceCredentialsRequest):
        """User opt-in. Windows Credential Manager only; no secret echo."""
        try:
            values={
                "BLIZZARD_CLIENT_ID":request.blizzard_client_id,
                "BLIZZARD_CLIENT_SECRET":request.blizzard_client_secret,
                "WCL_CLIENT_ID":request.wcl_client_id,
                "WCL_CLIENT_SECRET":request.wcl_client_secret}
            return jobs.source_credential_store.save(values)
        except local_source_keys.CredentialBlocked as exc:
            raise blocked(exc) from None

    @app.post("/api/v1/source-credentials/clear")
    def source_credentials_clear():
        """User-requested clear; no season/candidate/session cache deletion."""
        try:
            return jobs.source_credential_store.clear()
        except local_source_keys.CredentialBlocked as exc:
            raise blocked(exc) from None

    @app.post("/api/v1/environment/myth-target")
    def season_myth_target(request: SeasonMythTargetRequest):
        # This never invokes the adaptive optimizer or a SimC binary.
        return jobs.discover_season_myth_target(request.game_build,
            **({"observed_simc_build":request.observed_simc_build}
               if request.observed_simc_build is not None else {}))

    # Active request observations only: no files, network calls, cache keys,
    # persistent jobs, or admission changes. The ordinary POST owns execution.
    season_progress={}
    season_progress_lock=threading.Lock()
    # Bounded, process-local receipts: opaque request ID and outcome only.
    # No payload, credentials, profile, or persistent optimizer state.
    start_receipts={}

    @app.get("/api/v1/longrun/start-receipt")
    async def longrun_start_receipt(request_id: str):
        if not re.fullmatch(r"[a-f0-9]{32}",request_id):
            raise HTTPException(422,detail={"code":"START_REQUEST_ID_INVALID"})
        with season_progress_lock:
            return dict(start_receipts.get(request_id,{"state":"UNKNOWN"}))

    @app.get("/api/v1/environment/season-build-progress")
    async def season_build_progress(request_id: str):
        with season_progress_lock:
            progress=season_progress.get(request_id)
            if progress is None:return {"phase":None}
            return {"phase":progress["phase"],"evidence":dict(progress["evidence"])}

    @app.post("/api/v1/environment/season-build")
    def season_environment_build(request: SeasonEnvironmentBuildRequest, http_request: Request):
        """Web-app Environment Build only: no DPS inputs or optimizer."""
        tracked_id=http_request.headers.get("x-simc-season-progress","")
        # The POST owns its evidence even without a polling ID. The polling
        # table only references it while the request is active.
        request_progress={"phase":"CHECK_REQUEST","evidence":{}}
        phases={"CHECK_REQUEST","CHECK_BUILD","CHECK_EXISTING","WAIT_SOURCE_LOCK",
                "UPDATE_EXISTING_OPTIONS","BUILD_ENVIRONMENT","DISCOVER_SEASON",
                "WAGO_SOURCE","JOIN_SEASON_SOURCE","TIER_SOURCE","SIMC_SOURCE",
                "CONSUMABLE_SOURCE","ENCHANT_EMBELLISHMENT_SOURCE","REPRESENTATIVE_GEAR",
                "VERIFY_G","COMPILE_ENVIRONMENT","REGISTER_CONSUMABLES","VERIFY_J",
                "VERIFY_F_O","RECONCILE_BUDGET","LOCALIZE_ENVIRONMENT","FINALIZE_ENVIRONMENT"}
        with season_progress_lock:
            if (re.fullmatch(r"[a-f0-9]{32}",tracked_id) and
                    tracked_id not in season_progress):
                season_progress[tracked_id]=request_progress
            else:
                tracked_id=None

        def observe(phase):
            with season_progress_lock:
                # Unknown future producer phases must not be mistaken for the
                # earlier known phase or expose arbitrary exception text.
                request_progress["phase"]=phase if isinstance(phase,str) and phase in phases else None
        def observe_evidence(phase,status):
            # Only fixed phase/status observations; never raw receipts,
            # paths, exception text or invented completion from ordering.
            if phase not in ("CHECK_BUILD","CHECK_EXISTING","WAGO_SOURCE",
                             "VERIFY_G","RECONCILE_BUDGET") or status not in (
                                 "VERIFIED","REUSED","OBSERVED","PENDING"):
                return
            with season_progress_lock:
                request_progress["evidence"][phase]=status
        observe.evidence=observe_evidence

        try:
            result=jobs.build_season_environment(
                request.game_build,request.target_ilevel,
                native_G_binary=request.native_G_binary,
                consumable_native_binary=request.consumable_native_binary,
                simc_revision_hint=request.simc_revision_hint,
                auto_native_F_requested=request.auto_native_F_requested,
                auto_native_O_requested=request.auto_native_O_requested,
                selected_flask_item_id=request.selected_flask_item_id,
                selected_oil_item_ids_by_hand=
                    request.selected_oil_item_ids_by_hand,
                auto_select_observed_F_no_oil=
                    request.auto_select_observed_F_no_oil,
                auto_initial_core_build=request.auto_initial_core_build,
                auto_initial_core_simc_binary=
                    request.auto_initial_core_simc_binary,
                prefer_installed_variant=request.prefer_installed_variant,
                reference_G_track=request.reference_G_track,
                existing_special_gem_id=request.existing_special_gem_id,
                source_target_socket_count=request.source_target_socket_count,
                **({"socket_profile_spec":request.socket_profile_spec}
                   if request.socket_profile_spec is not None else {}),
                refresh_reason=request.refresh_reason,
                **({"auto_myth_target_source_build":
                        request.auto_myth_target_source_build}
                   if request.auto_myth_target_source_build is not None else {}),
                **({"auto_myth_target_source_sha256":
                        request.auto_myth_target_source_sha256}
                   if request.auto_myth_target_source_sha256 is not None else {}),
                **({"observed_simc_build":request.observed_simc_build}
                   if request.observed_simc_build is not None else {}),
                progress=observe)
            # An audit field only: the M1 currency cap is NOT evidence for
            # G/J/F/O, B/T or v212. Leave source owner admission unchanged.
            if request.auto_myth_target_source_sha256 is not None:
                scope=result.get("web_environment_scope")
                if type(scope) is dict:
                    result={**result,"web_environment_scope":{
                        **scope,"auto_myth_target_source_csv_sha256":
                        request.auto_myth_target_source_sha256,
                        "auto_myth_target_source_sha_verified":True}}
            # The explicit season preparation owns consent for the optional
            # one CurrencyTypes fetch. Existing verified source is reused.
            # Missing crafting metadata does not block G/J/F/O or DPS.
            scope=result.get("web_environment_scope") or {}
            build=scope.get("game_build")
            if type(build) is str and result.get("environment_ready") is True:
                with jobs.season_source_lock:
                    observe("FINALIZE_ENVIRONMENT")
                    craft=myth_target_source.installed_crafting_default(
                        jobs.root,build,allow_collect=True)
                if craft is not None:result={**result,"season_crafting_default":craft}
            # Short requests may finish between polls. Preserve only the
            # bounded request-local observations on the POST response.
            if tracked_id is not None:
                with season_progress_lock:
                    result={**result,"web_progress_evidence":
                            dict(season_progress[tracked_id]["evidence"])}
            return result
        except Exception as exc:
            error=blocked(exc,stage="SEASON_ENVIRONMENT_BUILD")
            with season_progress_lock:
                snapshot={"last_phase":request_progress["phase"],
                          "evidence":dict(request_progress["evidence"])}
            # Diagnostic only: a last reported phase is not proof of the
            # underlying cause, and no failed POST grants READY authority.
            detail={**error.detail,"stage":"SEASON_ENVIRONMENT_BUILD",
                    "season_request_observation":snapshot}
            raise HTTPException(error.status_code,detail=detail) from None
        finally:
            if tracked_id is not None:
                with season_progress_lock:
                    season_progress.pop(tracked_id,None)

    @app.post("/api/v1/environment/build")
    def build_environment(request: UserRequest):
        # Backward compatible installed-season plan. The separate seasonal
        # Environment Build UI uses /environment/season-build.
        # New season source collection is not an installed current-season plan.
        if request.fresh_season_build is not None:
            try:
                return jobs.collect_fresh_source(
                    request.fresh_season_build,request.controls,
                    request.revision,
                    **({"measure_fury_G_source_only":True,
                        "binary":request.binary}
                       if request.measure_fury_G_source_only else {}))
            except Exception as exc:
                raise blocked(exc) from None
        if request.measure_fury_G_source_only:
            raise HTTPException(422,detail={
                "code":"FURY_G_SOURCE_PROBE_REQUIRES_FRESH_SEASON_BUILD"})
        if not request.current_season_product:
            raise HTTPException(422,detail={"code":"ENVIRONMENT_BUILD_CURRENT_SEASON_ONLY"})
        return jobs.plan(request)

    @app.get("/api/v1/environment/{session_id}")
    def environment_status(session_id: str):
        folder=jobs.folder(session_id)
        return {"session_id":session_id,
                "environment_manifest":jobs._read_environment_summary(folder),
                "environment_build":jobs._read_environment_build_summary(folder),
                "native_calls":0,"network_calls":0}

    @app.post("/api/v1/longrun/prepare")
    def longrun_prepare(request: LongRunStartRequest):
        return jobs.longrun_prepare(request)

    @app.post("/api/v1/longrun/start")
    def longrun_start(request: LongRunStartRequest, http_request: Request):
        # Reuse the existing request-scoped authenticated progress registry.
        # The phase describes actual work; it is not readiness or completion.
        tracked_id=http_request.headers.get("x-simc-season-progress","")
        with season_progress_lock:
            if re.fullmatch(r"[a-f0-9]{32}",tracked_id):
                if tracked_id in start_receipts or tracked_id in season_progress:
                    raise HTTPException(409,detail={"code":"START_REQUEST_ALREADY_RECORDED"})
                # Never evict in-flight requests; completed receipts are bounded.
                while len(start_receipts)>=128:
                    oldest=next((key for key,value in start_receipts.items()
                                 if value["state"]!="PENDING"),None)
                    if oldest is None:
                        raise HTTPException(503,detail={"code":"START_RECEIPTS_BUSY"})
                    del start_receipts[oldest]
                start_receipts[tracked_id]={"state":"PENDING"}
                season_progress[tracked_id]={"phase":"OPTIMIZER_INPUT","evidence":{}}
            else:
                tracked_id=None
        def observe(phase):
            if phase not in ("OPTIMIZER_INPUT","OPTIMIZER_STATIC",
                             "OPTIMIZER_PROFILE","OPTIMIZER_SESSION","OPTIMIZER_LAUNCH"):
                return
            with season_progress_lock:
                entry=season_progress.get(tracked_id)
                if entry is not None:entry["phase"]=phase
        outcome={"state":"UNKNOWN"}
        try:
            response=jobs.longrun_start(request,**(
                {"progress":observe} if tracked_id is not None else {}))
            sid=response.get("session_id")
            if isinstance(sid,str) and KEY.fullmatch(sid):
                outcome={"state":"ACCEPTED","session_id":sid}
            return response
        except HTTPException as exc:
            code=exc.detail.get("code") if isinstance(exc.detail,dict) else None
            if 400<=exc.status_code<500:
                outcome={"state":"REJECTED","code":code if isinstance(code,str) and
                         re.fullmatch(r"[A-Z][A-Z0-9_]{0,119}",code) else "START_REJECTED"}
                if tracked_id is not None:
                    with season_progress_lock:
                        entry=season_progress.get(tracked_id)
                        phase=entry["phase"] if entry is not None else None
                    diagnostic={"http_status":exc.status_code,"last_phase":phase}
                    if isinstance(exc.detail,dict):
                        for key,pattern in (("check",r"[A-Z][A-Z0-9_]{2,60}"),
                                            ("kind",r"[A-Za-z][A-Za-z0-9_]{1,90}")):
                            value=exc.detail.get(key)
                            if isinstance(value,str) and re.fullmatch(pattern,value):
                                diagnostic[key]=value
                    outcome["diagnostic"]=diagnostic
            raise
        finally:
            if tracked_id is not None:
                with season_progress_lock:
                    start_receipts[tracked_id]=outcome
                    season_progress.pop(tracked_id,None)

    @app.post("/api/v1/sessions/{session_id}/longrun/resume")
    def longrun_resume(session_id: str, request: LongRunBatchRequest):
        return jobs.longrun_launch(
            jobs.folder(session_id),
            batch=request.max_new_native_this_invocation,
            elapsed=request.max_elapsed_seconds,continuous=request.continuous)

    @app.post("/api/v1/sessions/{session_id}/longrun/cache-only")
    def longrun_cache_only(session_id: str):
        return jobs.longrun_launch(jobs.folder(session_id),
                                   batch=0,cache_only=True)

    @app.post("/api/v1/sessions/{session_id}/longrun/import")
    def longrun_import(session_id: str, request: LongRunImportRequest):
        return jobs.longrun_launch(
            jobs.folder(session_id),batch=0,cache_only=True,
            archive=request.archive_path,sha=request.archive_sha256,
            elapsed=request.max_elapsed_seconds)

    @app.post("/api/v1/sessions/{session_id}/longrun/cancel")
    def longrun_cancel(session_id: str):
        return jobs.longrun_cancel(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/longrun/status")
    def longrun_status(session_id: str):
        return jobs.longrun_status(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/longrun/result")
    def longrun_result(session_id: str):
        return jobs.longrun_result(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/longrun/result-context")
    def longrun_result_context(session_id: str):
        return jobs.longrun_result_context(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/longrun/export-best")
    def longrun_export_best(session_id: str, case_key: str, native_calls: int):
        if not re.fullmatch(r"[a-f0-9]{64}",case_key) or not 0<=native_calls<=100000:
            raise HTTPException(422,detail={"code":"RESULT_EXPORT_SELECTION_INVALID"})
        folder=jobs.folder(session_id)
        raw=jobs.longrun_export_best(folder,case_key,native_calls)
        return Response(raw,media_type="application/zip",headers={
            "Content-Disposition":'attachment; filename="SSfindout-'+session_id+'-best.zip"'})

    @app.post("/api/v1/sessions/plan")
    def plan(request: UserRequest):
        if request.fresh_season_build is not None:
            raise HTTPException(422,detail={"code":"FRESH_SOURCE_NOT_INSTALLED"})
        return jobs.plan(request)

    @app.post("/api/v1/sessions/start")
    def start(request: UserRequest):
        if request.fresh_season_build is not None:
            raise HTTPException(422,detail={"code":"FRESH_SOURCE_NOT_INSTALLED"})
        return jobs.start_with_internal_special_L(request)

    @app.post("/api/v1/sessions/{session_id}/resume")
    def resume(session_id: str):
        return jobs.launch(jobs.folder(session_id))

    @app.post("/api/v1/sessions/{session_id}/cache-only")
    def cache_only(session_id: str):
        return jobs.launch(jobs.folder(session_id),cache_only=True)

    @app.post("/api/v1/sessions/{session_id}/cancel")
    def cancel(session_id: str):
        return jobs.cancel(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/status")
    def status(session_id: str):
        return jobs.status(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/inputs")
    def inputs(session_id: str):
        return jobs.inputs(jobs.folder(session_id))

    @app.get("/api/v1/sessions/{session_id}/result")
    def result(session_id: str):
        return jobs.result(jobs.folder(session_id))
    if optional_web_extension is not None:
        jobs.shared_calculation_lane=getattr(optional_web_extension,"shared_calculation_lane",False) is True
        optional_web_extension.mount(app,jobs)
    return app

def main(argv=None, *, optional_web_extension=None):
    import argparse
    p=argparse.ArgumentParser(description="P1-WEB-2 local HTML webapp with existing SimC engine")
    p.add_argument("--host",default=LOCAL_HOST,choices=[LOCAL_HOST])
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--batch-root",type=pathlib.Path,
                   help="Optional relocated v147_batch directory; read-only Native results, never cache relocation")
    p.add_argument("--open-browser",action="store_true",
                   help="Open local browser only after this own Uvicorn server starts")
    args=p.parse_args(argv)
    if not 1024<=args.port<=65535:
        p.error("PORT_MUST_BE_1024_TO_65535")
    import uvicorn
    url=f"http://{LOCAL_HOST}:{args.port}/"
    print("SIMC_LOCAL_WEB "+url,flush=True)
    manager=local_workspace.WorkspaceManager(sessions.DEFAULT_ROOT.parent.parent)
    import time
    import webbrowser
    first=True
    try:
        shared_simc=manager.common_simc_root()
        while True:
            selected=manager.current()
            # An isolated workspace never discovers old developer batches.
            batch_root=(args.batch_root if selected.name==local_workspace.DEFAULT_NAME
                        else selected/"v147_batch")
            restart_requested=False
            def request_restart():
                nonlocal restart_requested
                restart_requested=True
                server.should_exit=True
            app=create_app(root=selected/"runs",batch_root=batch_root,
                           workspace_manager=manager,simc_root=shared_simc,
                           workspace_restart=request_restart,
                           optional_web_extension=optional_web_extension)
            server=uvicorn.Server(uvicorn.Config(
                app,host=LOCAL_HOST,port=args.port,
                proxy_headers=False,access_log=False))
            if first and args.open_browser:
                # Only open a browser after THIS server binds. Never open an
                # extra tab on reset/restore; the existing tab reconnects.
                def open_when_started(server=server):
                    for _ in range(150):
                        if server.started:
                            webbrowser.open(url,new=2)
                            return
                        if server.should_exit:
                            return
                        time.sleep(0.1)
                threading.Thread(target=open_when_started,daemon=True).start()
            first=False
            server.run()
            if not restart_requested:
                break
    except local_workspace.WorkspaceBlocked as exc:
        p.error(str(exc))

if __name__=="__main__":
    main()
