#!/usr/bin/env python3
"""v096 single manifest -> existing v091/093/094/095 source-locked product path.

No new solver, simulation mechanics, gear selection or Native gate.
Reference B is explicitly opt-in. Inclusive user manual T uses approved v092
conversion to legacy B. Exact Native G remains open.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,pathlib,re,sys
import v046_static_item_cache as item_cache
import v061_scenario_contract as contract
import v065_v015_scheduler_adapter as scheduler
import v091_weapon_oil_external_adapter as oil_adapter
import v093_inclusive_adaptive_scheduler_bridge as adaptive
import v094_durable_inclusive_adaptive_runner as durable
import v141_verified_pure_native_pilot as pure_pilot
import v202_one_enchant_admission as verified_enchant
import v204_selected_enchant_reference_budget as enchant_reference
import v206_nonchmv_eagle_selection as nonchmv_enchant
import v529_current_season_eagle_E0_bridge as fresh_eagle
import v531_current_season_positive_E_bridge as positive_enchant
import v222_season_budget_contract as budget_contract
import v055_simc_item_selection as gear_slots

SCHEMA="v096_user_scenario_unified_entry_v1"
FIELDS={"schema","profile_simc","scenario_json","fillers_json",
        "static_cache_json","weapon_layout","oil_hands","flask_F",
        "seed_targets_B","native_binary","native_revision","output_dir",
        "scouts","material_scouts","native_limit","step","cancel_file"}
MANUAL_FIELD="manual_final_T"
JOINT_FIELD="joint_static_intent"
JOINT_SOURCE_FIELD="joint_static_source_sha256"
EXPLORATION_FIELD="exploration_policy"
EXTERNAL_R_FIELD="external_rating_policy"
NATIVE_ENCHANT_FIELD="v202_verified_enchant_choice"
NONCHMV_ENCHANT_FIELD="v206_source_classified_nonchmv_enchant_choice"
SEASON_FIELD="admitted_season_budget_source"
SEASON_SCHEMA="v096_internal_admitted_season_budget_source_v1"
FRESH_SEASON_FIELD="installed_fresh_season_budget_source"
FRESH_SEASON_SCHEMA="v096_internal_installed_fresh_v212_source_v1"
# Each source-verified permanent enchant occupies one actual equipment slot.
# Weapon subclass and exact hand are checked by existing v216 physical mask.
SIGNED_E0_SINGLE_SLOTS=frozenset(
    gear_slots.SLOTS-{"trinket1","trinket2"})
SELECTED_FRESH_SEASON_FIELD="installed_selected_fresh_v212_source"
SELECTED_FRESH_SEASON_SCHEMA="v096_internal_selected_fresh_v212_replay_v1"
# Optional internal stage seal: no Native until physical SimC acceptance.
STAGE_FIELD="unverified_pure_profile_plan_only"
class EntryBlocked(ValueError):pass
def need(ok,reason):
    if not ok:raise EntryBlocked(reason)
def path_for(base,value,nullable=False):
    if nullable and value is None:return None
    need(type(value) is str and bool(value.strip()),"ENTRY_PATH_REQUIRED")
    p=pathlib.Path(value).expanduser()
    return (p if p.is_absolute() else base/p).resolve()
def read_object(path):
    need(path.is_file(),"ENTRY_INPUT_NOT_FOUND:"+path.name)
    return json.loads(path.read_text(encoding="utf8"))


def _admitted_season_source(*, manifest_path, season, revision,
                            user_scenario, flask_F, oil_hands):
    """Reuse v216's exact already-sealed v223-backed budget receipt.

    Internal season package path only. v222 labels or numeric preview alone
    never authorize a session. The v216-v223 source provenance remains the
    authority; this is the original v096 execution adapter, not a new effect
    or separate season certification engine.
    """
    need(type(season) is dict and
         set(season)=={
             "schema","environment_receipt_path",
             "environment_receipt_sha256","oil_by_hand"}
         and season["schema"]==SEASON_SCHEMA,
         "SEASON_BUDGET_INTERNAL_SOURCE_FIELDS")
    receipt_path=path_for(pathlib.Path(manifest_path).parent,
                          season["environment_receipt_path"])
    need(not receipt_path.is_symlink(),
         "SEASON_ENVIRONMENT_RECEIPT_SYMLINK_BLOCKED")
    import v216_environment_build_coordinator as environment
    try:
        receipt=environment.read_receipt(receipt_path)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise EntryBlocked("SEASON_V216_EXISTING_RECEIPT_INVALID:"+
                           type(exc).__name__) from exc
    need(receipt.get("receipt_sha256")==season["environment_receipt_sha256"],
         "SEASON_ENVIRONMENT_RECEIPT_IDENTITY_MISMATCH")
    b=receipt.get("season_budget",{})
    src=receipt.get("source",{})
    need(type(b) is dict and type(src) is dict
         and b.get("source_links_verified_by_v223") is True
         and b.get("source_authentication_performed_here") is False
         and type(b.get("source_input_sha256")) is dict
         and all(type(v) is str and contract.HASH_RE.fullmatch(v) is not None
                 for v in b["source_input_sha256"].values())
         and set(b["source_input_sha256"])=={
             "gear","tier","budget","reference"}
         and b.get("source_catalog_manifest_sha256")==
             src.get("manifest_sha256")
         and b.get("source_catalog_artifact_sha256")==
             src.get("artifact_sha256")
         and b.get("game_build")==src.get("game_build")
         and b.get("simc_revision")==src.get("simc_revision"),
         "SEASON_V223_ACTUAL_SOURCE_LINKS_NOT_VERIFIED")
    normalized=contract.normalize(user_scenario)
    budget=normalized["budget"]
    final=b.get("base_B")
    oil=b.get("fixed_O")
    need(type(final) is int and final>0 and
         type(oil) is dict and
         b.get("final_T")==final+sum(oil.values())
         and b.get("target_ilevel")==normalized["scenario"]["target"]["ilevel"]
         and normalized["scenario"]["target"]["mode"]=="manual_total"
         and normalized["scenario"]["target"]["manual_total"]==final
         and budget["T"]==final and budget["J"]==b.get("J")
         and budget["F"]==b.get("F")
         and budget["external_temporary_rating"] in (
             oil,{stat:0 for stat in contract.STATS})
         and sum(flask_F.values())==b.get("F")
         and all(b.get(k)=={stat:0 for stat in contract.STATS}
                 for k in ("fixed_L","fixed_E")),
         "SEASON_V222_TYPED_GJFO_B_T_F_O_DRIFT")
    by_hand=season["oil_by_hand"]
    need(type(by_hand) is dict and set(by_hand)==set(oil_hands)
         and all(type(v) is dict
                 and set(v)=={
                     "physical_item_id","simc_input_token",
                     "static_CHMV_vector"}
                 and type(v["physical_item_id"]) is int
                 and v["physical_item_id"]>0
                 for v in by_hand.values()),
         "SEASON_SELECTED_PHYSICAL_OIL_HANDS_DRIFT")
    exact_o={stat:0 for stat in contract.STATS}
    for hand,info in by_hand.items():
        vector=contract.vector(
            info["static_CHMV_vector"],"SEASON_V223_FIXED_O")
        for stat in contract.STATS:
            exact_o[stat]+=vector[stat]
    need(exact_o==oil,
         "SEASON_V223_PHYSICAL_OIL_STATIC_VECTOR_DRIFT")
    # Distinguish same-B profiles from different seasons and sources in
    # v093/v094 durable case keys. Do not invalidate old legacy identities.
    source_identity=hashlib.sha256(json.dumps(
        b["source_input_sha256"],sort_keys=True,
        separators=(",",":")).encode("utf8")).hexdigest()
    return {"season_budget":b,
            "season_source_identity":{
                "environment_build_receipt_sha256":receipt["receipt_sha256"],
                "environment_manifest_sha256":
                    receipt["environment_manifest_sha256"],
                "source_catalog_artifact_sha256":
                    src["artifact_sha256"],
                "source_input_sha256":source_identity},
            "oil_by_hand":by_hand}


def _verified_installed_fresh_v217(*,manifest_path,season):
    """Reuse original v212 and v217 stage-owner authentication once."""
    path=path_for(pathlib.Path(manifest_path).parent,
                  season["installed_environment_path"])
    need(not path.is_symlink() and path.is_file() and len(path.parents)>=4
         and path.parent.name=="fresh_source"
         and path.parents[2].name=="_fresh_season_sources"
         and path.name.startswith("v212_installed_"),
         "FRESH_SEASON_INSTALLED_PATH_REQUIRED")
    import v212_environment_manifest as installed_manifest
    import v216_environment_build_coordinator as environment
    try:
        # Read only for the exact locator; the v217 lookup below validates
        # the same raw bytes, all semantic fields and both source-stage seals.
        # Never return this document if its bytes changed between reads.
        doc,raw_sha=installed_manifest.read_json(path,environment.MAX_RECEIPT_BYTES)
        need(path.parent.parent.name=="wago_"+doc["game_build"] and
             path.name=="v212_installed_"+doc["manifest_sha256"][:20]+".json"
             and season["installed_manifest_sha256"]==doc["manifest_sha256"],
             "FRESH_SEASON_INSTALLED_MANIFEST_IDENTITY_DRIFT")
        # v217's default lookup intentionally means O=0. For a sealed
        # positive-O plan, select the exact physical item map from the
        # authenticated v212 document, never the newest same-build install.
        physical_o=doc.get("official_O_physical_source")
        selected_ids=(physical_o["selected_oil_item_ids_by_hand"]
                      if type(physical_o) is dict else {})
        bound=environment.find_verified_installed_season_environment(
            path.parents[3],doc["target_ilevel"],
            expected_game_build=doc["game_build"],
            expected_installed_manifest_sha256=doc["manifest_sha256"],
            _expected_installed_raw_sha256=raw_sha,
            **({"selected_oil_item_ids_by_hand":selected_ids}
               if selected_ids else {}))
    except (OSError,ValueError,TypeError,KeyError) as exc:
        if isinstance(exc,EntryBlocked):
            raise
        raise EntryBlocked("FRESH_SEASON_ORIGINAL_V217_V212_VERIFICATION_FAILED:"
                           +type(exc).__name__) from exc
    need(type(bound) is dict and bound.get("environment_ready") is True
         and bound.get("environment_installed") is True
         and bound.get("installed_manifest_sha256")==doc["manifest_sha256"],
         "FRESH_SEASON_V217_INSTALLED_PROOF_NOT_FOUND")
    return doc,bound


def _signed_installed_user_E0_profile(*,doc,selected,profile,user_final_T,
                                      expected_same_id_count=1,installed_path=None):
    """Exact v212 CHMV owner + final SimC item input, no effect certification.

    SimC owns activation/procs/DPS. The validated selected source's E=0 is
    normal and NEVER means the enchant is absent or ineffective. The SOURCE
    must already have been installed through original v217/v212.
    """
    import v212_environment_manifest as installed
    need(type(selected) is dict and set(selected)=={
            "identity_sha256","slot","item_id","enchant_id"}
         and type(selected["identity_sha256"]) is str and
             contract.HASH_RE.fullmatch(selected["identity_sha256"])
                 is not None
         and selected["slot"] in SIGNED_E0_SINGLE_SLOTS and
         type(selected["item_id"]) is int and
             selected["item_id"]>0 and
         type(selected["enchant_id"]) is int and
             selected["enchant_id"]>0,
         "FRESH_SELECTED_E0_EXACT_USER_OPTION_REQUIRED")
    source=installed.preview_installed_selected_enchant_budget(
        document=doc,slot=selected["slot"],
        item_id=selected["item_id"],enchant_id=selected["enchant_id"],
        manual_final_T=user_final_T,installed_path=installed_path)
    need(source.get("selected_identity_sha256")==selected["identity_sha256"]
         and type(source.get("fixed_E")) is dict
         and source.get("fixed_E_in_G_once") is True
         and source.get("runtime_selectable") is False,
         "FRESH_SELECTED_SIGNED_E_SOURCE_OR_BUDGET_MISMATCH")
    equipment=[line for line in profile.splitlines()
               if line.startswith(selected["slot"]+"=")]
    need(len(equipment)==1 and
         len([line for line in profile.splitlines()
              if line.startswith("finger1=") or
                 line.startswith("finger2=")])==2,
         "FRESH_SELECTED_E0_TWO_PHYSICAL_RINGS_REQUIRED")
    # The initial token is "finger1=id=..." (or finger2), so split
    # the assignment name once before comparing exact item/enchant fields.
    fields=equipment[0].split("=",1)[1].split(",")
    eid="enchant_id="+str(selected["enchant_id"])
    item="id="+str(selected["item_id"])
    # One per slot, but both ring/weapon hands may use the SAME ID.
    need(type(expected_same_id_count) is int and
         1<=expected_same_id_count<=len(SIGNED_E0_SINGLE_SLOTS)
         and fields.count(eid)==1 and fields.count(item)==1
         and sum(line.split(",").count(eid)
                 for line in profile.splitlines())==expected_same_id_count,
         "FRESH_SELECTED_E0_EXACT_ONCE_SIMC_INPUT_REQUIRED")
    return source


def _assert_installed_J_socket_profile(*,doc,profile,final_layout=None):
    """Match exact original J or a recomputed selected physical layout."""
    scope=doc.get("official_J_physical_socket_source")
    alternate=doc.get("official_J_alternate_four_ordinary_source")
    if alternate is not None:
        # The original four ordinary gem rule does not prove game socket
        # legality. Check the actual serialized gem multiset and hands, not
        # a new item/simulation gate or a guessed physical socket mapping.
        import v143_specialization_contracts as specs
        form=specs.parse_representative_scope_key(alternate["representative_spec"])[2]
        need(form is not None and scope is None and final_layout is None,
             "FRESH_J_ALTERNATE_FOUR_REPLAY_SCOPE_DRIFT")
        actual=[];hands=set()
        for line in profile.splitlines():
            slot,sep,tail=line.partition("=")
            if not sep or slot not in gear_slots.SLOTS or slot.startswith("trinket"):
                continue
            if slot in specs.WEAPON_SLOTS:hands.add(slot)
            for field in tail.split(","):
                if field.startswith("gem_id="):
                    ids=field[7:].split("/")
                    need(all(i.isdecimal() and int(i)>0 for i in ids),
                         "FRESH_J_ALTERNATE_FOUR_GEM_INPUT_INVALID")
                    actual.extend(map(int,ids))
        need(hands==set(specs.WEAPON_FORMS[form]) and
             sorted(actual)==sorted(alternate["ordinary_gem_ids"]),
             "FRESH_J_ALTERNATE_FOUR_PROFILE_DRIFT")
    if final_layout is not None:
        need(type(scope) is dict and type(final_layout) is dict and
             final_layout.get("installed_manifest_sha256")==doc["manifest_sha256"] and
             final_layout.get("J")==doc["official_J"] and
             final_layout.get("ordinary_gem_ids")==scope["ordinary_gem_ids"] and
             final_layout.get("special_gem_id")==scope["special_gem_id"] and
             sum(final_layout["socket_counts"].values())==scope["socket_total"] and
             set(final_layout["ilevel_by_slot"])==
                 set(final_layout["physical_item_ids_by_slot"])==
                 set(final_layout["socket_counts"]),
             "FINAL_SOCKET_REPLAY_INSTALLED_J_DRIFT")
        scope={**final_layout,"target_ilevel":doc["target_ilevel"],
               "source_socket_bonus_by_slot":final_layout.get("source_socket_bonus_by_slot",{})}
    if scope is None:return
    counts=scope["socket_counts"]
    effects=(scope.get("source_effect_bonus_by_slot",{}) if final_layout is not None else {})
    need(type(effects) is dict and set(effects)<=set(counts) and
         (not effects or (type(scope.get("effect_socket_composition_version")) is int
                          and scope["effect_socket_composition_version"]==1)),
         "FRESH_J_SOCKET_EFFECT_PROOF_SCOPE_DRIFT")
    if effects:
        import v271_user_socket_gem_layout as socket_layout
    ordinary=iter(scope["ordinary_gem_ids"])
    expected={}
    for slot,n in sorted(counts.items()):
        gems=[scope["special_gem_id"]] if slot==scope["special_slot"] else []
        gems.extend(next(ordinary) for _ in range(n-len(gems)))
        expected[slot]="/".join(map(str,gems))
    seen=set()
    for line in profile.splitlines():
        slot,sep,tail=line.partition("=")
        if not sep or slot not in gear_slots.SLOTS or slot.startswith("trinket"):
            continue
        fields=tail.split(",")
        gem=[x for x in fields if x.startswith("gem_id=")]
        if slot not in expected:
            need(not gem,"FRESH_J_SOCKET_UNEXPECTED_GEM_SLOT:"+slot)
            continue
        need(slot not in seen and gem==["gem_id="+expected[slot]]
             and fields.count("id="+str(scope["physical_item_ids_by_slot"][slot]))==1
             and fields.count("ilevel="+str(
                 scope.get("ilevel_by_slot",{}).get(slot,scope["target_ilevel"])))==1,
             "FRESH_J_SOCKET_FINAL_PHYSICAL_GEM_DRIFT:"+slot)
        bonus=scope["source_socket_bonus_by_slot"].get(slot)
        effect=(socket_layout.source_effect_bonus_token(effects[slot],
                    item_id=scope["physical_item_ids_by_slot"][slot],
                    ilevel=scope["ilevel_by_slot"][slot],need=need)
                if slot in effects else None)
        if bonus is not None or effect is not None:
            token=(str(bonus["bonus_id"]) if bonus is not None else None)
            if effect is not None:
                token=socket_layout.compose_source_bonus_token(token,effect,need)
            need([x for x in fields if x.startswith("bonus_id=")]==["bonus_id="+token],
                 "FRESH_J_SOCKET_FINAL_BONUS_DRIFT:"+slot)
            if effect is not None:
                need(not any(x.startswith("redirected_base_stats=") for x in fields),
                     "FRESH_J_SOCKET_EFFECT_REDIRECT_CONFLICT:"+slot)
        if effect is None and (scope.get("intrinsic_socket_source_only") is True or
                (final_layout is not None and bonus is None)):
            need(not any(x.startswith("bonus_id=") for x in fields),
                 "FRESH_J_INTRINSIC_UNEXPECTED_BONUS:"+slot)
        seen.add(slot)
    need(seen==set(expected),"FRESH_J_SOCKET_FINAL_SLOT_MISSING")


def _admitted_fresh_season_source(*, manifest_path, season, revision,
                                  user_scenario, flask_F, oil_hands, profile):
    """Reuse ORIGINAL exact-build v216/v217/v212 installed source, never a preview.

    The caller does not authenticate source data or SimC effects. The existing
    v216 reusable installer lookup rechecks catalog bytes, stage hashes and
    both v217 stage receipts before any v094 runtime source is prepared.
    This first bridge supports the proven O=0 base; physical oils stay pending.
    """
    fields={"schema","installed_environment_path",
            "installed_manifest_sha256","oil_by_hand"}
    optional=("user_final_T","verified_user_positive_E_enchant_id",
              "selected_user_installed_E0","selected_user_installed_E0_multi")
    need(type(season) is dict and
         fields<=set(season)<=fields|set(optional) and
         sum(k in season for k in ("verified_user_positive_E_enchant_id",
                                   "selected_user_installed_E0",
                                   "selected_user_installed_E0_multi"))<=1 and
         season.get("schema")==FRESH_SEASON_SCHEMA,
         "FRESH_SEASON_INTERNAL_SOURCE_FIELDS")
    doc,bound=_verified_installed_fresh_v217(
        manifest_path=manifest_path,season=season)
    _assert_installed_J_socket_profile(doc=doc,profile=profile)
    normalized=contract.normalize(user_scenario)
    oil=doc["official_O"]
    zeros={stat:0 for stat in contract.STATS}
    user_final_T=season.get("user_final_T")
    positive_id=season.get("verified_user_positive_E_enchant_id")
    selected_E0=season.get("selected_user_installed_E0")
    selected_multi=season.get("selected_user_installed_E0_multi")
    bound_E0=(_signed_installed_user_E0_profile(
        doc=doc,selected=selected_E0,profile=profile,
        user_final_T=user_final_T,installed_path=season["installed_environment_path"])
        if selected_E0 is not None else None)
    bound_multi=None
    if selected_multi is not None:
        need(type(selected_multi) is list and
             2<=len(selected_multi)<=len(SIGNED_E0_SINGLE_SLOTS) and
             all(type(x) is dict and x.get("slot") in
                 SIGNED_E0_SINGLE_SLOTS for x in selected_multi) and
             [x["slot"] for x in selected_multi]==sorted(
                 set(x["slot"] for x in selected_multi)),
             "FRESH_MULTI_E0_SORTED_DISTINCT_PHYSICAL_SLOTS_REQUIRED")
        bound_multi=[_signed_installed_user_E0_profile(
            doc=doc,selected=x,profile=profile,user_final_T=user_final_T,
            installed_path=season["installed_environment_path"],
            expected_same_id_count=sum(
                row["enchant_id"]==x["enchant_id"] for row in selected_multi))
            for x in selected_multi]
        need(all(x["fixed_E_in_G_once"] is True
                 for x in bound_multi),
             "FRESH_MULTI_SIGNED_E_SOURCE_NOT_OWNED")
    signed=None
    if bound_E0 is not None or bound_multi is not None:
        import v212_environment_manifest as installed_environment
        selected_rows=([selected_E0] if bound_E0 is not None
                       else selected_multi)
        actual_installed=installed_environment.preview_installed_selected_enchants_budget(
            document=doc,
            selected=[{"slot":x["slot"],"item_id":x["item_id"],
                       "enchant_id":x["enchant_id"]}
                      for x in selected_rows],
            manual_final_T=user_final_T,installed_path=season["installed_environment_path"])
        expected=[bound_E0] if bound_E0 is not None else bound_multi
        need(actual_installed["selected"]==[
             {"slot":item["slot"],"item_id":item["item_id"],
              "enchant_id":item["enchant_id"],
              "selected_identity_sha256":proof["selected_identity_sha256"],
              "chmv_budget_receipt_sha256":proof["selected_identity"][
                  "chmv_budget_receipt_sha256"]}
             for item,proof in sorted(
                zip(selected_rows,expected),key=lambda x:x[0]["slot"])],
             "FRESH_MULTI_SIGNED_SOURCE_IDENTITIES_CHANGED")
        signed=actual_installed
        approved_B=signed["base_B"]
        approved_T=signed["final_T"]
    elif positive_id is not None:
        need(type(positive_id) is int and
             positive_id in positive_enchant.ENCHANTS,
             "FRESH_POSITIVE_E_ITEM_ID_INVALID")
        # Legacy exactly scoped E+ user witness; never a new-season
        # default or an alternative to a signed v212 installation.
        actual=positive_enchant.project(
            doc,{"finger1":positive_id},manual_final_T=user_final_T)
        approved_B=actual["base_B"]
        approved_T=actual["final_T"]
    elif (user_final_T is not None or
          doc.get("manual_final_T_authoritative") is True):
        # A prior manual-target install is valid source evidence, not the
        # next automatic user's budget. Reconstruct the original reference B.
        try:
            adjusted=budget_contract.retarget_verified_install(
                document=doc,manual_final_T=user_final_T)
        except budget_contract.SeasonBudgetBlocked as exc:
            raise EntryBlocked("FRESH_SEASON_USER_BUDGET_INVALID:"+str(exc)) from exc
        approved_B=adjusted["base_B"]
        approved_T=adjusted["final_T"]
    else:
        approved_B=doc["official_B"]
        approved_T=doc["official_T"]
    physical_f=doc.get("official_F_physical_source")
    need(type(physical_f) is dict
         and physical_f.get("static_CHMV_vector")==flask_F
         and physical_f.get("F_rating")==doc["official_F"]
         and type(physical_f.get("simc_input_token")) is str
         and ("flask="+physical_f["simc_input_token"]) in
             profile.splitlines(),
         "FRESH_SEASON_SELECTED_PHYSICAL_F_PROFILE_DRIFT")
    selected_oil=season["oil_by_hand"]
    sealed_o=doc.get("official_O_physical_source")
    if oil==zeros:
        # Identical previous signed no-oil admission contract.
        need(selected_oil=={} and oil_hands==[] and sealed_o is None,
             "FRESH_SEASON_TYPED_GJFO_B_T_O_DRIFT")
    else:
        # v212 projected the ORIGINAL v216 verified O source, not a
        # source-only v286 mask or an unverified user-selected token.
        need(type(selected_oil) is dict and
             type(sealed_o) is dict and
             selected_oil==sealed_o.get("oil_by_hand") and
             set(selected_oil)==set(oil_hands) and bool(oil_hands),
             "FRESH_SEASON_POSITIVE_O_VERIFIED_PHYSICAL_SOURCE_DRIFT")
        selected_tokens=[]
        for hand in ("main_hand","off_hand"):
            if hand in selected_oil:
                token=selected_oil[hand]["simc_input_token"].split(":")[-1]
                selected_tokens.append(hand+":"+token)
        expected_token="/".join(selected_tokens)
        need("temporary_enchant="+expected_token in profile.splitlines()
             and normalized["scenario"]["consumables"][
                 "weapon_temporary"]==expected_token,
             "FRESH_SEASON_POSITIVE_O_SIMC_PROFILE_DRIFT")
    need(normalized["scenario"]["target"]["mode"]=="manual_total"
         and normalized["scenario"]["target"]["ilevel"]==
             doc["target_ilevel"]
         and normalized["scenario"]["target"]["manual_total"]==
             approved_B
         and normalized["budget"]["T"]==approved_B
         and normalized["budget"]["J"]==doc["official_J"]
         and normalized["budget"]["F"]==doc["official_F"]
         and normalized["budget"]["external_temporary_rating"]==oil
         and approved_B+sum(oil.values())==approved_T
         and (user_final_T is None or user_final_T==approved_T),
         "FRESH_SEASON_TYPED_GJFO_B_T_O_DRIFT")
    # Preserve v093/v094's exact durable session/cache identity shape.
    # The fresh installed v212 SHA occupies the former v216 receipt slot;
    # include the authenticated v217 stage receipt in source_input_sha256.
    identity={
        "environment_build_receipt_sha256":doc["manifest_sha256"],
        "environment_manifest_sha256":doc["manifest_sha256"],
        "source_catalog_artifact_sha256":
            doc["source_catalog_artifact_sha256"],
        "source_input_sha256":hashlib.sha256(json.dumps({
            "original_budget_source_identities":
                doc["trusted_budget_component_source_identities"],
            "original_v217_installed_stage_receipt_sha256":
                bound["stage_receipt_sha256"],
            **({"user_final_T":user_final_T,"derived_base_B":approved_B}
                if user_final_T is not None else {}),
            **({"auto_reference_restored_from_manual_install":True,
                "derived_auto_base_B":approved_B}
               if user_final_T is None and
                  doc.get("manual_final_T_authoritative") is True else {}),
            **({"verified_user_positive_E_enchant_id":positive_id,
                "fixed_E":actual["fixed_E"],
                "original_native_before_json2_sha256":
                    positive_enchant.ENCHANTS[positive_id]["before"],
                "original_native_after_json2_sha256":
                    positive_enchant.ENCHANTS[positive_id]["after"]}
               if positive_id is not None else {}),
            **({"selected_user_installed_E0_identity_sha256":
                   bound_E0["selected_identity_sha256"],
                "selected_user_installed_E0_chmv_owner":
                   bound_E0["selected_identity"][
                       "chmv_budget_receipt_sha256"]}
               if bound_E0 is not None else {}),
            **({"selected_user_installed_E0_multi_identities":[
                   {"slot":item["slot"],
                    "identity_sha256":proof["selected_identity_sha256"],
                    "chmv_owner":proof["selected_identity"][
                        "chmv_budget_receipt_sha256"]}
                   for item,proof in zip(selected_multi,bound_multi)]}
               if bound_multi is not None else {}),
            **({"v634_signed_E_total":signed["fixed_E"],
                "v634_signed_multi_identity":signed["selected_identity_sha256"]}
               if signed is not None else {})},
            sort_keys=True,separators=(",",":")).encode("utf8")).hexdigest()}
    budget={"game_build":doc["game_build"],
            "simc_revision":doc["simc_revision"],
            "target_ilevel":doc["target_ilevel"],
            "base_B":approved_B,"final_T":approved_T,
            "fixed_O":dict(oil),"J":doc["official_J"],"F":doc["official_F"],
            "source_catalog_manifest_sha256":
                doc["source_catalog_manifest_sha256"],
            "source_catalog_artifact_sha256":
                doc["source_catalog_artifact_sha256"]}
    return {"season_budget":budget,"season_source_identity":identity,
            "oil_by_hand":selected_oil,"fresh_v212_installed":True,
            "user_manual_final_T":user_final_T,
            **({"signed_installed_E":dict(signed["fixed_E"]),
                "signed_installed_E_identity_sha256":
                    signed["selected_identity_sha256"]}
               if signed is not None else {}),
            **({"positive_user_E":actual["fixed_E"],
                "positive_user_enchant_id":positive_id}
               if positive_id is not None else {}),
            **({"selected_user_installed_E0":{
                    "status":"EXACT_INSTALLED_USER_E0_PROFILE_BOUND",
                    "choice":{selected_E0["slot"]:
                                  selected_E0["enchant_id"]},
                    "identity_sha256":bound_E0["selected_identity_sha256"],
                    "slot":selected_E0["slot"],
                    "item_id":selected_E0["item_id"],
                    "enchant_id":selected_E0["enchant_id"],
                    "fixed_E":dict(bound_E0["fixed_E"]),
                    "effect_proc_dps_owner":"SimC"}}
               if bound_E0 is not None else {}),
            **({"selected_user_installed_E0_multi":{
                    "status":"EXACT_INSTALLED_MULTI_SLOT_E0_PROFILE_BOUND",
                    "choice":{item["slot"]:item["enchant_id"]
                              for item in selected_multi},
                    "selected_identity_sha256":[
                        proof["selected_identity_sha256"]
                        for proof in bound_multi],
                    "fixed_E":dict(signed["fixed_E"]),
                    "effect_proc_dps_owner":"SimC"}}
               if bound_multi is not None else {})}



def _assert_joint_signed_enchant_profile(profile,signed):
    """Exact physical tokens from the recomputed v212 proof; no effect gate."""
    selected=signed["selected"]
    lines=profile.splitlines()
    for row in selected:
        slot=row["slot"]
        equipment=[line for line in lines if line.startswith(slot+"=")]
        need(len(equipment)==1,"B8_JOINT_ENCHANT_FINAL_PROFILE_SLOT_REQUIRED")
        fields=equipment[0].split("=",1)[1].split(",")
        eid="enchant_id="+str(row["enchant_id"])
        need(fields.count("id="+str(row["item_id"]))==1 and
             [x for x in fields if x.startswith(("enchant=","enchant_id="))]==[eid] and
             sum(line.split(",").count(eid) for line in lines)==
             sum(x["enchant_id"]==row["enchant_id"] for x in selected),
             "B8_JOINT_ENCHANT_FINAL_PROFILE_TOKEN_DRIFT")


def preflight_selected_fresh_source_only(*, selected, composed, fillers,
                                         native_cache, native_cache_raw,
                                         installed_document,
                                         season_profile_inputs, weapon_layout,
                                         oil_hands, _joint_preparation=False):
    """v434: reuse v091/v090/v065 on an exact selected v098 profile, Native0.

    This is NOT _admitted_fresh_season_source: the v217 installed owner seals
    the baseline G, not a replaced-gear G. Never convert this result into
    a v096 manifest or DPS/cache identity without a separate admitted source.
    """
    import v212_environment_manifest as installed
    need(type(selected) is dict and
         selected.get("schema")==
             "v433_v098_selected_user_physical_budget_preflight_v1"
         and selected.get("status")==
             "B8_SELECTED_PROFILE_BUDGET_RECONCILED_NOT_ADMITTED"
         and selected.get("runtime_manifest_created") is False
         and selected.get("native_execution_authorized") is False,
         "B8_V096_SELECTED_NONADMITTED_V433_SOURCE_REQUIRED")
    installed.verify_fresh_installed_environment(installed_document)
    proof=selected.get("budget_preflight")
    bound=selected.get("bound_source_identity")
    need(type(proof) is dict and type(bound) is dict
         and proof.get("status")==
             "B8_SELECTED_PHYSICAL_G_L_RECONCILED_NOT_ADMITTED"
         and proof.get("missing_exact_native_variants")==[]
         and bound.get("schema")==
             "v433_b8_selected_profile_budget_source_binding_v1"
         and bound.get("installed_v212_manifest_sha256")==
             installed_document["manifest_sha256"]
         and proof.get("installed_v212_manifest_sha256")==
             installed_document["manifest_sha256"]
         and bound.get("selected_budget_identity_sha256")==
             proof.get("selected_budget_identity_sha256")
         and selected.get("bound_source_identity_sha256")==
             item_cache.digest(bound)
         and type(bound.get("static_cache_content_sha256")) is str
         and contract.HASH_RE.fullmatch(
             bound["static_cache_content_sha256"]) is not None
         and type(proof.get("base_B")) is int and
             type(proof.get("final_T")) is int,
         "B8_V096_SELECTED_PROOF_INSTALLED_OR_SHA_DRIFT")
    need(type(composed) is dict and
         composed.get("schema")==
             "v098_source_only_season_profile_plan_v1"
         and composed.get("status")==
             "SEASON_PROFILE_COMPOSED_NOT_ADMITTED_NO_NATIVE"
         and type(composed.get("v096_typed_input_unadmitted")) is dict
         and type(composed.get("profile_simc")) is str
         and type(composed.get("scenario")) is dict and
         type(fillers) is list and type(native_cache) is dict,
         "B8_V096_SELECTED_FULL_SEASON_PROFILE_REQUIRED")
    item_cache.check_cache(native_cache)
    # v435: verify the EXACT byte stream v433 originally bound, and the
    # parsed in-memory object supplied to the v090 static evaluator. A
    # matching season label or valid v046 schema alone is insufficient.
    need(type(native_cache_raw) is bytes
         and 0<len(native_cache_raw)<=item_cache.MAX_NATIVE_BYTES,
         "B8_V096_SELECTED_EXACT_CACHE_RAW_BYTES_REQUIRED")
    try:
        restored=json.loads(native_cache_raw.decode("utf8"))
    except (UnicodeError,ValueError,TypeError) as exc:
        raise EntryBlocked(
            "B8_V096_SELECTED_STATIC_CACHE_RAW_JSON_INVALID:"+
            type(exc).__name__) from exc
    need(restored==native_cache and
         hashlib.sha256(native_cache_raw).hexdigest()==
             bound["static_cache_content_sha256"] and
         bound.get("original_v191_raw_gear_tier_sha256")==
             proof.get("original_v191_raw_gear_tier_sha256") and
         bound.get("selected_profile_sha256")==
             selected.get("source_profile_sha256")==
             hashlib.sha256(selected.get("profile_simc","").encode(
                 "utf8")).hexdigest() and
         bound.get("physical_equipment_sha256")==
             item_cache.digest(selected.get("selected_equipment")),
         "B8_V096_SELECTED_CACHE_OR_ORIGINAL_PROFILE_SOURCE_SHA_DRIFT")
    need(proof.get("static_cache_season")==native_cache["season"]
         and native_cache["season"]==item_cache.SEASON,
         "B8_V096_SELECTED_STATIC_CACHE_SEASON_DRIFT")
    typed=composed["v096_typed_input_unadmitted"]
    profile=composed["profile_simc"]
    raw_scenario=typed["scenario"]
    normalized=contract.normalize(raw_scenario)
    B=proof["base_B"]
    O=contract.vector(proof["fixed_O"],"B8_V096_FIXED_O")
    L=contract.vector(proof["fixed_L_in_G_once"],"B8_V096_L")
    E=contract.vector(proof["fixed_E"],"B8_V096_E")
    F=contract.vector(typed["flask_F"],"B8_V096_NATIVE_F")
    signed=proof.get("selected_signed_enchants")
    if signed is not None:
        need(composed.get("budget_preview_unadmitted",{}).get("fixed_E")==E,
             "B8_SELECTED_COMPOSED_SIGNED_E_DRIFT")
        _assert_joint_signed_enchant_profile(profile,signed)
    need(hashlib.sha256(profile.encode("utf8")).hexdigest()==
             composed["source_profile_sha256"]==
             raw_scenario["source"]["profile_sha256"]==
             typed["source_profile_sha256"]
         and typed["scenario_digest"]==normalized["scenario_digest"]
         and typed["base_B"]==B and typed["final_T"]==
             proof["final_T"]
         and typed["fixed_O"]==O
         and sum(F.values())==proof["F"]
         and normalized["budget"]["T"]==B
         and normalized["budget"]["J"]==proof["J"]
         and normalized["budget"]["F"]==proof["F"]
         and normalized["budget"]["external_temporary_rating"]==O
         and normalized["scenario"]["target"]["mode"]=="manual_total"
         and normalized["scenario"]["target"]["manual_total"]==B
         and B+sum(O.values())==proof["final_T"]
         and installed_document["official_J"]==proof["J"]
         and installed_document["official_F"]==proof["F"]
         and (proof.get("selected_measured_oil_by_hand") is not None or
              installed_document["official_O"]==O)
         and installed_document["game_build"]==proof["game_build"]
         and installed_document["target_ilevel"]==proof["target_ilevel"],
         "B8_V096_SELECTED_PROFILE_J_F_O_B_T_OR_SHA_DRIFT")
    # The native physical F source and per-hand O must match v212, not a
    # user-invented token with the same arithmetic total.
    physical_f=installed_document.get("official_F_physical_source")
    physical_o=installed_document.get("official_O_physical_source")
    sources=season_profile_inputs
    need(type(sources) is dict and
         type(sources.get("flask")) is dict and
         type(sources.get("oil_by_hand")) is dict and
         type(physical_f) is dict and
         sources["flask"]["physical_item_id"]==
             physical_f.get("physical_item_id") and
         sources["flask"]["static_CHMV_vector"]==F==
             physical_f.get("static_CHMV_vector") and
         sources["flask"]["simc_input_token"]==
             physical_f.get("simc_input_token") and
         "flask="+physical_f["simc_input_token"] in profile.splitlines(),
         "B8_V096_SELECTED_INSTALLED_F_ITEM_OR_TOKEN_DRIFT")
    by_hand=sources["oil_by_hand"]
    expected_oil=proof.get("selected_measured_oil_by_hand")
    if expected_oil is not None:
        original=physical_o.get("oil_by_hand") if type(physical_o) is dict else None
        measured=proof.get("final_measured_oil_binding")
        need(type(original) is dict and type(expected_oil) is dict and
             type(measured) is dict and bool(measured) and
             set(measured)<=set(original)==set(expected_oil) and
             all(original[h]["physical_item_id"]==expected_oil[h]["physical_item_id"] and
                 original[h]["simc_input_token"]==expected_oil[h]["simc_input_token"] and
                 expected_oil[h]["static_CHMV_vector"]==(
                     measured[h]["static_CHMV_vector_unadmitted"] if h in measured
                     else original[h]["static_CHMV_vector"]) for h in original) and
             all(sum(row["static_CHMV_vector"][stat] for row in expected_oil.values())==O[stat]
                 for stat in contract.STATS),
             "B8_V096_SELECTED_MEASURED_OIL_SOURCE_OR_SUM_DRIFT")
    else:
        expected_oil=(physical_o.get("oil_by_hand") if type(physical_o) is dict else {})
    need(type(oil_hands) is list and set(by_hand)==set(oil_hands)
         and by_hand==expected_oil and
         (physical_o is not None or by_hand=={}),
         "B8_V096_SELECTED_INSTALLED_O_PHYSICAL_HAND_DRIFT")
    need(normalized["scenario"]["equipment"]==
             selected["selected_equipment"]==
             composed["scenario"]["equipment"],
         "B8_V096_SELECTED_PHYSICAL_EQUIPMENT_DRIFT")
    # This is the ORIGINAL v091 -> v090 -> v062 profile/static bridge,
    # with v065's existing L/F/O/E floor policy. No new optimizer or SimC.
    prepared=oil_adapter.prepare(
        profile,raw_scenario,fillers,native_cache,weapon_layout,oil_hands,
        season_oil_by_hand=by_hand,season_base_B=B)
    native_budget=prepared["prepared"]["static_budget"]
    locked=native_budget["locked_L_when_all_specials_observed"]
    need(locked==L and
         prepared["oil"]["profile_sha256"]==
             composed["source_profile_sha256"] and
         prepared["oil"]["declared_O"]==O and
         prepared["approved_total"]["base_B"]==B and
         prepared["approved_total"]["final_T"]==proof["final_T"] and
         prepared["prepared"]["T"]==B,
         "B8_V096_SELECTED_EXACT_L_OR_PREPARED_TOTAL_DRIFT")
    need(type(_joint_preparation) is bool,"JOINT_PREPARATION_MODE_BOOL")
    # The installed F remains authenticated above, but is not a floor
    # of the auto-allocation union. E/P are reserved by the joint domain.
    feasible=(native_budget if _joint_preparation else scheduler.budget_with_fixed_components(
        prepared["prepared"]["scenario"],native_budget,F,O,
        **({"fixed_enchant_E":E} if sum(E.values()) else {})))
    total,lower,upper=scheduler.bounds(
        prepared["prepared"]["scenario"],feasible)
    need(total==B,"B8_V096_SELECTED_ADAPTIVE_B_DRIFT")
    return {
        "schema":"v434_v096_selected_fresh_nonadmitted_preflight_v1",
        "status":"B8_V096_SOURCE_ONLY_PROFILE_AND_STATIC_BOUNDS_VALIDATED",
        **({"joint_preparation_unadmitted":True} if _joint_preparation else {}),
        "base_B":B,"final_T":proof["final_T"],
        "fixed_L_once":dict(L),"fixed_E":dict(E),
        "fixed_O":dict(O),"flask_F":dict(F),
        "lower_B":dict(zip(contract.STATS,lower)),
        "upper_B":dict(zip(contract.STATS,upper)),
        "selected_budget_identity_sha256":
            proof["selected_budget_identity_sha256"],
        "installed_v212_manifest_sha256":
            installed_document["manifest_sha256"],
        "source_profile_sha256":composed["source_profile_sha256"],
        "scenario_digest":normalized["scenario_digest"],
        "static_cache_content_sha256":
            bound["static_cache_content_sha256"],
        "v433_preconsumable_profile_sha256":
            selected["source_profile_sha256"],
        "v433_bound_source_identity_sha256":
            selected["bound_source_identity_sha256"],
        "old_season_reference_not_used":True,
        "physical_variant_native_receipts_reused":True,
        "runtime_manifest_created":False,
        "native_execution_authorized":False,
        "user_session_created":False,
        "native_calls":0,"network_calls":0}



def _selected_replay_origin(manifest_path, season, user_scenario,*,source_field=SELECTED_FRESH_SEASON_FIELD):
    """Resolve the original v436 owner for a normal v291 runtime fork.

    A longrun stage changes ONLY max_native_calls. It is not a different
    selected physical session. Reuse the parent's sealed replay bytes instead
    of copying them or relaxing the v435 session identity.
    """
    directory=pathlib.Path(manifest_path).parent
    match=re.fullmatch(r"v291_longrun_([1-9][0-9]*)",directory.name)
    if match is None:
        return directory,user_scenario
    owner=directory.parent
    need(owner.name=="generated" and not owner.is_symlink() and
         not directory.is_symlink() and
         pathlib.Path(manifest_path).name=="manifest.json",
         "B8_SELECTED_LONGRUN_ORIGINAL_OWNER_REQUIRED")
    parent_manifest=owner/"manifest.json"
    parent_scenario=owner/"scenario.json"
    need(all(path.is_file() and not path.is_symlink()
             for path in (parent_manifest,parent_scenario)),
         "B8_SELECTED_LONGRUN_ORIGINAL_INPUT_REQUIRED")
    original=read_object(parent_manifest)
    staged=read_object(pathlib.Path(manifest_path))
    need(type(original) is dict and type(staged) is dict and
         original.get(source_field)==season and
         original.get("scenario_json")=="scenario.json",
         "B8_SELECTED_LONGRUN_ORIGINAL_SOURCE_DRIFT")
    expected=dict(original)
    expected.update(profile_simc="profile.simc",scenario_json="scenario.json",
        fillers_json="fillers.json",
        static_cache_json=(str(path_for(owner,original["static_cache_json"]))
                           if original.get("static_cache_json") is not None else None),
        native_binary=str(path_for(owner,original.get("native_binary"))),
        output_dir="simc_results",cancel_file="CANCEL")
    need(staged==expected,"B8_SELECTED_LONGRUN_MANIFEST_SOURCE_DRIFT")
    baseline=read_object(parent_scenario)
    need(type(baseline) is dict and type(baseline.get("runtime")) is dict and
         type(user_scenario) is dict and type(user_scenario.get("runtime")) is dict,
         "B8_SELECTED_LONGRUN_RUNTIME_REQUIRED")
    cap=baseline["runtime"].get("max_native_calls")
    expanded=user_scenario["runtime"].get("max_native_calls")
    need(type(cap) is int and type(expanded) is int and
         6<=cap<expanded<=100000 and str(expanded)==match.group(1),
         "B8_SELECTED_LONGRUN_RUNTIME_BUDGET_DRIFT")
    expected_scenario=copy.deepcopy(baseline)
    expected_scenario["runtime"]["max_native_calls"]=expanded
    need(user_scenario==expected_scenario,
         "B8_SELECTED_LONGRUN_ONLY_RUNTIME_CAP_MAY_CHANGE")
    return owner,baseline


def _selected_replay_session_identity(owner, future, expected_sha):
    """Keep an original seal only when recomputed effective proof is equal.

    v435 includes the v218 transitive code fingerprint. Replaying the same
    actual source with newer code must not require rewriting an old session.
    All fields other than the historical profile_stage code fingerprint
    (and its derived hashes) must still reproduce exactly.
    """
    if future.get("identity_sha256")==expected_sha:
        return future
    import v106_user_session_controller as sessions
    from v218_v098_profile_stage_adapter import SCHEMA as stage_schema
    path=owner.parent/"V106_SESSION_IDENTITY.json"
    need(owner.name=="generated" and not owner.is_symlink() and
         not owner.parent.is_symlink() and path.is_file() and
         not path.is_symlink() and 0<path.stat().st_size<=1_000_000,
         "B8_SELECTED_HISTORICAL_SESSION_IDENTITY_REQUIRED")
    old=read_object(path)
    new=future.get("full_session_identity")
    def digest(obj):
        return sessions.sha(sessions.canonical(obj).encode("utf8"))
    need(type(old) is dict and type(new) is dict and
         digest(old)==expected_sha and owner.parent.name==expected_sha[:20] and
         digest(new)==future.get("identity_sha256") and
         future.get("session_key_preview")==digest(new)[:20],
         "B8_SELECTED_HISTORICAL_SESSION_SHA_DRIFT")
    def effective(full):
        base=dict(full)
        proof=base.pop("v435_selected_source_identity",None)
        need(type(proof) is dict and
             proof.get("v106_original_session_identity_sha256")==digest(base),
             "B8_SELECTED_HISTORICAL_BASE_IDENTITY_DRIFT")
        stage=base.get("profile_stage")
        need(type(stage) is dict and stage.get("schema")==stage_schema and
             stage.get("identity_sha256")==digest({
                 k:v for k,v in stage.items() if k!="identity_sha256"}) and
             type(stage.get("code_module_count")) is int and
             stage["code_module_count"]>0 and
             type(stage.get("code_sha256")) is str and
             re.fullmatch(r"[a-f0-9]{64}",stage["code_sha256"]) is not None,
             "B8_SELECTED_HISTORICAL_PROFILE_STAGE_DRIFT")
        base["profile_stage"]={k:v for k,v in stage.items()
            if k not in ("code_sha256","code_module_count","identity_sha256")}
        proof={k:v for k,v in proof.items()
               if k!="v106_original_session_identity_sha256"}
        return {**base,"v435_selected_source_identity":proof}
    need(effective(old)==effective(new),
         "B8_SELECTED_RECOMPUTED_EFFECTIVE_SESSION_DRIFT")
    # Historical provenance is retained in the admitted source hash. Do
    # not save the recomputed new identity or change any original file.
    return {**future,"full_session_identity":old,
            "identity_components":old["v435_selected_source_identity"],
            "identity_sha256":expected_sha,"session_key_preview":owner.parent.name}


def _admitted_selected_fresh_source(*, manifest_path, season, revision,
                                   user_scenario, flask_F, oil_hands,
                                   profile, fillers, cache_path, binary,
                                   seed_targets,weapon_layout,
                                   _reuse_verified_cache=False,
                                   _joint_intent=None,
                                   _prepare_timing=None,
                                   _plan_replay_item_metadata=None,
                                   _selected_item_observation_consumer=None):
    """Selected v212 runtime source: re-run actual v098/v432/v434/v435.

    A copied SHA-filled numeric preview is never sufficient. Re-read the
    original v191/v232 files, current v046 static variants and installed
    v217/v212 authority before giving the existing v094 engine a budget.
    """
    need(type(season) is dict and set(season)=={
         "schema","installed_environment_path","installed_manifest_sha256",
         "selected_replay_file","selected_replay_sha256","oil_by_hand",
         "selected_v435_identity_sha256"} and
         season.get("schema")==SELECTED_FRESH_SEASON_SCHEMA,
         "B8_SELECTED_V096_MANIFEST_EXACT_SOURCE_FIELDS")
    need(isinstance(cache_path,pathlib.Path) and cache_path.is_file()
         and not cache_path.is_symlink() and
         type(fillers) is list and type(profile) is str,
         "B8_SELECTED_V096_EXACT_CACHE_AND_FILLERS_REQUIRED")
    if _prepare_timing is not None:_prepare_timing("V217_INSTALLED_VERIFY_BEGIN")
    doc,bound=_verified_installed_fresh_v217(
        manifest_path=manifest_path,season=season)
    if _prepare_timing is not None:_prepare_timing("V217_INSTALLED_VERIFY_END")
    # Selected J layouts may differ from the representative receipt.
    # Validate only after recomputing the exact final source below.
    need(season["selected_replay_file"]=="v436_selected_source_replay.json",
         "B8_SELECTED_V096_REPLAY_FILENAME_FIXED")
    replay_owner,original_scenario=_selected_replay_origin(
        manifest_path,season,user_scenario)
    replay_path=replay_owner/season["selected_replay_file"]
    need(replay_path.is_file() and not replay_path.is_symlink()
         and 0<replay_path.stat().st_size<=12_000_000,
         "B8_SELECTED_V096_REPLAY_BYTES_REQUIRED")
    raw=replay_path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==season["selected_replay_sha256"],
         "B8_SELECTED_V096_REPLAY_BYTES_SHA_CHANGED")
    try:
        replay=json.loads(raw)
    except (ValueError,UnicodeError) as exc:
        raise EntryBlocked("B8_SELECTED_V096_REPLAY_JSON_INVALID") from exc
    need(type(replay) is dict and
         set(replay)=={"schema","user","environment_result",
                       "season_controls","selected_final_source_sha256",
                       "selected_v435_identity_sha256"} and
         replay["schema"]=="v436_selected_fresh_v098_replay_v1" and
         type(replay["user"]) is dict and
         type(replay["environment_result"]) is dict and
         type(replay["selected_final_source_sha256"]) is str and
         replay["selected_v435_identity_sha256"]==
             season["selected_v435_identity_sha256"],
         "B8_SELECTED_V096_REPLAY_FIELDS_OR_IDENTITY")
    need(type(replay["user"].get("target")) is dict and
         bool(replay["user"].get("special_items") or
              replay["user"].get("embellishments")) and
         replay["user"]["target"].get("ilevel")==doc["target_ilevel"],
         "B8_SELECTED_V096_USER_LAYOUT_OR_LEVEL_REQUIRED")
    need((JOINT_FIELD in replay["user"])==(_joint_intent is not None) and
         (_joint_intent is None or replay["user"][JOINT_FIELD]==_joint_intent),
         "JOINT_SELECTED_REPLAY_INTENT_DRIFT")
    import v098_target_user_scenario_bootstrap as bootstrap
    cache_snapshot=[]
    def capture_cache(path,sha,parsed):
        need(not cache_snapshot and path==cache_path.resolve() and
             type(sha) is str and re.fullmatch(r"[a-f0-9]{64}",sha) is not None
             and type(parsed) is dict,
             "SELECTED_REPLAY_CACHE_SNAPSHOT_DRIFT")
        cache_snapshot.append((sha,parsed))
    # This original installed v212 document was independently verified above.
    # Only the transient independent joint-replay consumer may try reusing
    # its exact representative producer seal; no new stored authority.
    projection_anchor=(doc.get("official_J_physical_socket_source") or {}).get(
        "v232_stage_receipt_sha256") if _selected_item_observation_consumer is not None else None
    if _prepare_timing is not None:_prepare_timing("V098_SELECTED_PREVIEW_BEGIN")
    computed=bootstrap.preview_from_environment_build(
        replay["user"],replay_owner,binary,revision,
        environment_result=replay["environment_result"],
        season_controls=replay["season_controls"],
        selected_static_cache_path=cache_path,
        allow_existing_effect_refresh=False,
        **({"_selected_cache_consumer":capture_cache}
           if _reuse_verified_cache else {}),
        **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
           if _plan_replay_item_metadata is not None else {}),
        **({"_selected_item_observation_consumer":_selected_item_observation_consumer}
           if _selected_item_observation_consumer is not None else {}),
        **({"_selected_item_projection_anchor":projection_anchor}
           if projection_anchor is not None else {}),
        **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
    if _prepare_timing is not None:_prepare_timing("V098_SELECTED_PREVIEW_END")
    need(computed.get("status")==
             "B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED"
         and computed.get("fresh_installed_v212_source_reused") is True
         and computed.get("final_source_identity_sha256")==
             replay["selected_final_source_sha256"]
         and computed.get("source_profile_sha256")==
             hashlib.sha256(profile.encode("utf8")).hexdigest()
         and computed.get("profile_simc")==profile
         and computed.get("selected_fillers_source_only")==fillers
         and computed.get("v096_typed_input_unadmitted",{}).get("scenario")==
             contract.normalize(original_scenario)["scenario"]
         and computed.get("seed_targets_B_unadmitted")==seed_targets
         and computed.get("selected_weapon_layout_source_only")==
             weapon_layout
         and computed["budget_preflight"]["installed_v212_manifest_sha256"]==
             doc["manifest_sha256"],
         "B8_SELECTED_V096_RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET_DRIFT")
    _assert_installed_J_socket_profile(doc=doc,profile=profile,
        final_layout=computed.get("final_J_socket_layout"))
    future=_selected_replay_session_identity(
        replay_owner,computed["v435_future_v106_session_key_unadmitted"],
        season["selected_v435_identity_sha256"])
    need(type(future.get("session_key_preview")) is str and
         replay_owner.name=="generated" and
         replay_owner.parent.name==future["session_key_preview"],
         "B8_SELECTED_V096_SEPARATE_FUTURE_SESSION_FOLDER_REQUIRED")
    # The just-recomputed v435/v106 proof already streamed the exact
    # executable bytes in THIS invocation. Its original/historical seal
    # comparison above retains binary and revision identity. Bind the
    # digest to the runtime context instead of reading the binary twice.
    session_identity=future.get("full_session_identity")
    components=future.get("identity_components")
    binary_sha=(session_identity.get("simc_binary_sha256")
                if type(session_identity) is dict else None)
    need(type(binary_sha) is str and
         re.fullmatch(r"[a-f0-9]{64}",binary_sha) is not None and
         type(components) is dict and
         components.get("native_binary_sha256")==binary_sha and
         session_identity.get("simc_revision")==revision and
         components.get("simc_revision")==revision,
         "SELECTED_REPLAY_BINARY_IDENTITY_DRIFT")
    preflight=computed["v096_selected_source_only_preflight"]
    if _reuse_verified_cache:
        # v433 binds the exact file bytes, v434 checks raw/parsed equality,
        # and v435 independently hashes the current cache path. The parsed
        # object is request-local, not a persisted or caller-supplied proof.
        need(len(cache_snapshot)==1 and
             cache_snapshot[0][0]==
                 computed["bound_source_identity"]["static_cache_content_sha256"]==
                 preflight["static_cache_content_sha256"]==
                 session_identity.get("static_cache_sha256")==
                 components.get("selected_static_cache_content_sha256"),
             "SELECTED_REPLAY_CACHE_IDENTITY_DRIFT")
    budget=computed["budget_preflight"]
    inputs=replay["environment_result"]["source_compilation"][
        "v098_source_only_profile_inputs_unadmitted"]
    need(preflight["base_B"]==budget["base_B"] and
         preflight["final_T"]==budget["final_T"] and
         preflight["flask_F"]==flask_F and
         preflight["fixed_O"]==budget["fixed_O"] and
         season["oil_by_hand"]==budget.get("selected_measured_oil_by_hand",inputs["oil_by_hand"]) and
         set(season["oil_by_hand"])==set(oil_hands),
         "B8_SELECTED_V096_SAME_INSTALLED_F_O_B_T_REQUIRED")
    approved={"game_build":doc["game_build"],
        "simc_revision":doc["simc_revision"],
        "target_ilevel":doc["target_ilevel"],
        "base_B":budget["base_B"],"final_T":budget["final_T"],
        "fixed_O":dict(budget["fixed_O"]),
        "J":doc["official_J"],"F":doc["official_F"],
        "source_catalog_manifest_sha256":
            doc["source_catalog_manifest_sha256"],
        "source_catalog_artifact_sha256":
            doc["source_catalog_artifact_sha256"]}
    identity={
        "environment_build_receipt_sha256":doc["manifest_sha256"],
        "environment_manifest_sha256":doc["manifest_sha256"],
        "source_catalog_artifact_sha256":
            doc["source_catalog_artifact_sha256"],
        "source_input_sha256":hashlib.sha256(json.dumps({
            "original_budget_source_identities":
                doc["trusted_budget_component_source_identities"],
            "original_v217_installed_stage_receipt_sha256":
                bound["stage_receipt_sha256"],
            "selected_physical_budget_sha256":
                budget["selected_budget_identity_sha256"],
            "v434_final_source_identity_sha256":
                computed["final_source_identity_sha256"],
            "v435_future_session_identity_sha256":
                future["identity_sha256"],
            "v436_exact_replay_sha256":
                season["selected_replay_sha256"],
        },sort_keys=True,separators=(",",":")).encode("utf8")).hexdigest()}
    signed=budget.get("selected_signed_enchants")
    choices=replay["user"].get("selected_season_enchants")
    need((signed is None)==(choices is None),
         "B8_JOINT_ENCHANT_REPLAY_PROOF_REQUIRED")
    if signed is not None:
        need(type(choices) is dict and
             choices=={r["slot"]:r["enchant_id"] for r in signed["selected"]} and
             preflight.get("fixed_E")==budget.get("fixed_E"),
             "B8_JOINT_ENCHANT_REPLAY_SELECTION_OR_E_DRIFT")
        _assert_joint_signed_enchant_profile(profile,signed)
    return {"season_budget":approved,
            "season_source_identity":identity,
            "oil_by_hand":dict(season["oil_by_hand"]),
            "fresh_v212_installed":True,
            "fresh_selected_v436_admitted":True,
            "selected_session_identity_sha256":future["identity_sha256"],
            "selected_native_binary_sha256":binary_sha,
            **({"_joint_selected_preflight":computed,
                "_joint_original_scenario":original_scenario}
               if _joint_intent is not None else {}),
            **({"_selected_runtime_cache":cache_snapshot[0][1]}
               if _reuse_verified_cache else {}),
            "user_manual_final_T":replay["user"]["target"]["final_T"],
            **({"signed_installed_E":dict(budget["fixed_E"]),
                "signed_installed_E_identity_sha256":signed["identity_sha256"],
                "joint_signed_enchants":{
                    "status":"EXACT_SELECTED_GEAR_SIGNED_ENCHANT_PROFILE_BOUND",
                    "choice":choices,"selected":signed["selected"],
                    "fixed_E":dict(budget["fixed_E"]),
                    "effect_proc_dps_owner":"SimC"}}
               if signed is not None else {})}


def _joint_session_user(manifest_path,manifest,scenario_doc):
    """New explicit intent must live in the original v106 identity.
    No old folder/manifest may be relabeled as a joint session.
    """
    import v106_user_session_controller as sessions
    import joint_static_options as joint
    directory=pathlib.Path(manifest_path).parent
    owner=directory.parent if re.fullmatch(r"v291_longrun_[1-9][0-9]*",directory.name) else directory
    need(owner.name=="generated" and not owner.is_symlink(),"JOINT_SESSION_OWNER")
    folder=owner.parent
    identity_path=folder/"V106_SESSION_IDENTITY.json";user_path=folder/"user.json"
    need(all(p.is_file() and not p.is_symlink() for p in (identity_path,user_path)),
         "JOINT_SESSION_OWNER_BYTES_REQUIRED")
    identity=read_object(identity_path)
    saved_user=read_object(user_path)
    need(identity.get("schema")==sessions.SCHEMA and identity.get("user")==saved_user and
         sessions.sha(sessions.canonical(identity).encode("utf8"))[:20]==folder.name and
         JOINT_FIELD in saved_user and saved_user[JOINT_FIELD]==manifest[JOINT_FIELD] and
         saved_user.get("combat",{}).get("research_cubic24") is True and
         identity.get("simc_revision")==manifest["native_revision"] and
         (FRESH_SEASON_FIELD in manifest or SELECTED_FRESH_SEASON_FIELD in manifest),
         "JOINT_SESSION_INTENT_IDENTITY_DRIFT")
    slots=[r["slot"] for r in scenario_doc["equipment"]["crafted"] if "crafted_stats" in r["options"]]
    intent=joint.checked_intent(manifest[JOINT_FIELD],slots)
    # Validate the original manifest and cap-only fork for plain mode too.
    if directory!=owner and FRESH_SEASON_FIELD in manifest:
        _selected_replay_origin(manifest_path,manifest[FRESH_SEASON_FIELD],scenario_doc,
                                source_field=FRESH_SEASON_FIELD)
    return intent,identity


def source(manifest_path, *, _prepare_timing=None,_plan_replay_item_metadata=None):
    """Build the existing typed and SHA-locked Native context; zero SimC calls."""
    if _prepare_timing is not None:_prepare_timing("V096_SOURCE_BEGIN")
    manifest_path=pathlib.Path(manifest_path).resolve()
    user=read_object(manifest_path)
    base_allowed=(FIELDS,FIELDS|{MANUAL_FIELD},FIELDS|{STAGE_FIELD},
                  FIELDS|{MANUAL_FIELD,STAGE_FIELD})
    allowed=(base_allowed+
             tuple(x|{NATIVE_ENCHANT_FIELD} for x in base_allowed)+
             tuple(x|{NONCHMV_ENCHANT_FIELD} for x in base_allowed)+
             tuple(x|{SEASON_FIELD} for x in (FIELDS,))+
             tuple(x|{FRESH_SEASON_FIELD} for x in (FIELDS,))+
             # Only one original-v528 scoped E=0 ring proof can coexist
             # with the unchanged v212 B/T; positive E is not admitted.
             (FIELDS|{FRESH_SEASON_FIELD,NONCHMV_ENCHANT_FIELD},)+
             tuple(x|{SELECTED_FRESH_SEASON_FIELD} for x in (FIELDS,)))
    # Opt-in exact search ordering is an additional immutable session input.
    # Existing manifests are unchanged and continue to accept old semantics.
    allowed+=tuple(x|{EXPLORATION_FIELD} for x in allowed)
    allowed+=tuple(x|{EXTERNAL_R_FIELD} for x in allowed)
    allowed+=tuple(x|{JOINT_FIELD} for x in allowed
                   if FRESH_SEASON_FIELD in x or SELECTED_FRESH_SEASON_FIELD in x)
    need(type(user) is dict and set(user) in allowed
         and user.get("schema")==SCHEMA,"ENTRY_SCHEMA_OR_FIELDS")
    if EXTERNAL_R_FIELD in user:
        need(user[EXTERNAL_R_FIELD]==oil_adapter.EXTERNAL_R_POLICY,
             "UNKNOWN_EXTERNAL_RATING_POLICY")
    if STAGE_FIELD in user:
        need(user[STAGE_FIELD] is True,"STAGED_PROFILE_SEAL_INVALID")
    need(user.get(EXPLORATION_FIELD,"legacy_v015") in
         ("legacy_v015","axis_coverage_v1"),
         "UNKNOWN_ADAPTIVE_EXPLORATION_POLICY")
    manual_T=user.get(MANUAL_FIELD)
    if MANUAL_FIELD in user:
        need(type(manual_T) is int and 1<=manual_T<=100000,
             "MANUAL_FINAL_T_REQUIRED")
    paths={k:path_for(manifest_path.parent,user[k],
                     nullable=k in ("static_cache_json","cancel_file"))
           for k in ("profile_simc","scenario_json","fillers_json",
                     "static_cache_json","native_binary","output_dir",
                     "cancel_file")}
    profile=paths["profile_simc"].read_text(encoding="utf8")
    doc=read_object(paths["scenario_json"])
    fillers=read_object(paths["fillers_json"])
    need(type(fillers) is list,"EXACT_FILLER_ROWS_LIST")
    selected_fresh=(SELECTED_FRESH_SEASON_FIELD in user)
    joint_mode=JOINT_FIELD in user
    joint_intent,joint_user_identity=(_joint_session_user(manifest_path,user,doc)
                                     if joint_mode else (None,None))
    need(_plan_replay_item_metadata is None or selected_fresh,
         "B8_PLAN_REPLAY_ITEM_METADATA_SCOPE")
    if not selected_fresh:
        if joint_mode:
            cache_path=paths["static_cache_json"]
            if cache_path is None:
                need(joint_user_identity.get("static_cache_sha256") is None,
                     "JOINT_SESSION_STATIC_CACHE_IDENTITY_DRIFT")
                cache=item_cache.empty_cache()
            else:
                need(cache_path.is_file() and not cache_path.is_symlink() and
                     0<cache_path.stat().st_size<=item_cache.MAX_NATIVE_BYTES,
                     "JOINT_SESSION_STATIC_CACHE_BYTES_REQUIRED")
                raw_cache=cache_path.read_bytes()
                need(hashlib.sha256(raw_cache).hexdigest()==joint_user_identity.get("static_cache_sha256"),
                     "JOINT_SESSION_STATIC_CACHE_IDENTITY_DRIFT")
                cache=item_cache.check_cache(json.loads(raw_cache))
        else:
            cache=(item_cache.empty_cache() if paths["static_cache_json"] is None
                   else item_cache.load(paths["static_cache_json"]))
    contract.vector(user["flask_F"],"DECLARED_FLASK_VECTOR")
    need(type(user["oil_hands"]) is list,"OIL_HANDS_LIST")
    need(type(user["seed_targets_B"]) is list
         and len(user["seed_targets_B"])==(0 if joint_mode else 2),
         "TWO_SEED_B_VECTORS_REQUIRED")
    seeds=[contract.vector(v,"EXACT_INITIAL_BASE_VECTOR")
           for v in user["seed_targets_B"]]
    need(type(user["scouts"]) is int and 0<=user["scouts"]<=2
         and type(user["material_scouts"]) is int
         and 0<=user["material_scouts"]<=2
         and type(user["native_limit"]) is int and user["native_limit"]>=1
         and type(user["step"]) is int and user["step"]>0,"RUN_BOUNDS_INVALID")
    need(paths["native_binary"].is_file(),"SIMC_BINARY_NOT_PRESENT")
    # The selected replay below recomputes v435, which owns the exact
    # same binary hash. Every other source keeps its original direct read.
    # Independent worker execution/replay binary verification is unchanged.
    if not selected_fresh:
        with paths["native_binary"].open("rb") as executable:
            binary_sha=hashlib.file_digest(executable,"sha256").hexdigest()
    selected_fixed_E=(verified_enchant.read()[0]["static_enchant_E"]
                      if NATIVE_ENCHANT_FIELD in user else None)
    need(not selected_fresh or (
         paths["static_cache_json"] is not None and
         user["scouts"]==1 and user["material_scouts"]==1 and
         user["native_limit"]==6 and user["step"]==100 and
         user.get(EXPLORATION_FIELD,"legacy_v015")=="legacy_v015" and
         MANUAL_FIELD not in user and
         NATIVE_ENCHANT_FIELD not in user and
         NONCHMV_ENCHANT_FIELD not in user and
         STAGE_FIELD not in user),
         "B8_SELECTED_NO_LEGACY_OR_UNVERIFIED_ENCHANT_ENTRY")
    # Only an independent selected joint replay with auto crafted stats can
    # consume this transient observation. It never enters a session seal,
    # cache identity, or the parent/child process arguments.
    item_observation=None
    if (selected_fresh and joint_mode and type(joint_intent) is dict and
            _plan_replay_item_metadata is None and "auto" in joint_intent["crafted"].values()):
        import joint_static_recipe_source as joint_recipe
        item_observation=joint_recipe._AuthenticatedItemObservation()
    season_source=(
        _admitted_selected_fresh_source(
            manifest_path=manifest_path,
            season=user[SELECTED_FRESH_SEASON_FIELD],
            revision=user["native_revision"],user_scenario=doc,
            flask_F=user["flask_F"],oil_hands=user["oil_hands"],
            profile=profile,fillers=fillers,
            cache_path=paths["static_cache_json"],
            binary=paths["native_binary"],
            seed_targets=user["seed_targets_B"],
            weapon_layout=user["weapon_layout"],
            _reuse_verified_cache=True,
            **({"_joint_intent":joint_intent} if joint_mode else {}),
            **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
               if _plan_replay_item_metadata is not None else {}),
            **({"_selected_item_observation_consumer":item_observation.capture}
               if item_observation is not None else {}),
            **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
        if selected_fresh else
        _admitted_season_source(
            manifest_path=manifest_path,season=user[SEASON_FIELD],
            revision=user["native_revision"],user_scenario=doc,
            flask_F=user["flask_F"],oil_hands=user["oil_hands"])
        if SEASON_FIELD in user else
        _admitted_fresh_season_source(
            manifest_path=manifest_path,season=user[FRESH_SEASON_FIELD],
            revision=user["native_revision"],user_scenario=doc,
            flask_F=user["flask_F"],oil_hands=user["oil_hands"],
            profile=profile)
        if FRESH_SEASON_FIELD in user else None)
    if selected_fresh:
        binary_sha=season_source["selected_native_binary_sha256"]
        cache=season_source.pop("_selected_runtime_cache")
    if season_source is not None and "signed_installed_E" in season_source:
        need(selected_fixed_E is None,
             "FRESH_SIGNED_E_CONFLICTS_WITH_LEGACY_E")
        selected_fixed_E=dict(season_source["signed_installed_E"])
    if _prepare_timing is not None:_prepare_timing("V091_RUNTIME_PREPARE_BEGIN")
    prepared=oil_adapter.prepare(
        profile,doc,fillers,cache,
        user["weapon_layout"],user["oil_hands"],
        manual_final_T=manual_T,
        # A signed v212 season B already contains the summed E once.
        # Do not send it to v091's legacy v202 reference-plus-E path:
        # that path accepts only its original single-profile witness.
        verified_enchant_E=(None if season_source is not None and
                            "signed_installed_E" in season_source
                            else selected_fixed_E),
        season_oil_by_hand=(
            season_source["oil_by_hand"] if season_source else None),
        season_base_B=(
            season_source["season_budget"]["base_B"]
            if season_source else None),
        external_rating_policy=user.get(EXTERNAL_R_FIELD))
    if season_source is not None:
        need(prepared["approved_total"]["base_B"]==
                 season_source["season_budget"]["base_B"]
             and prepared["approved_total"]["final_T"]==
                 season_source["season_budget"]["final_T"]
             and prepared["oil"]["declared_O"]==
                 season_source["season_budget"]["fixed_O"],
             "SEASON_PHYSICAL_OIL_AND_V092_TOTAL_DRIFT")
        prepared["admitted_season_environment_identity"]=(
            season_source["season_source_identity"])
    if NONCHMV_ENCHANT_FIELD in user:
        # Installed Policy A E0 is normal. Exact signed v212 CHMV ownership
        # and one physical SimC enchant_id have ALREADY been rechecked in
        # _admitted_fresh_season_source; no extra Native effect/proc Gate.
        if (season_source is not None and
                ("selected_user_installed_E0" in season_source or
                 "selected_user_installed_E0_multi" in season_source)):
            bound=(season_source.get("selected_user_installed_E0") or
                   season_source["selected_user_installed_E0_multi"])
            need(user[NONCHMV_ENCHANT_FIELD]==bound["choice"] and
                 bound["fixed_E"]==season_source["signed_installed_E"],
                 "FRESH_SELECTED_SIGNED_E_USER_CHOICE_AND_BUDGET_DRIFT")
            approved_nonchmv=bound
        # The previous exact v528 one-profile E0 and positive-E cases
        # retain their original scope/binary proofs and old identities.
        elif (FRESH_SEASON_FIELD in user and
                "positive_user_E" in season_source):
            approved_nonchmv=positive_enchant.admit(
                user[NONCHMV_ENCHANT_FIELD],prepared["oil"]["profile"],
                prepared["prepared"]["scenario"],binary_sha,
                user["native_revision"])
            need(approved_nonchmv["fixed_E"]==
                     season_source["positive_user_E"],
                 "FRESH_POSITIVE_E_V212_SOURCE_AND_NATIVE_PROOF_DRIFT")
            prepared["oil"]["v531_verified_positive_E"]=approved_nonchmv
        else:
            approved_nonchmv=(
                fresh_eagle.admit(
                    user[NONCHMV_ENCHANT_FIELD],prepared["oil"]["profile"],
                    prepared["prepared"]["scenario"],binary_sha,
                    user["native_revision"])
                if FRESH_SEASON_FIELD in user else
                nonchmv_enchant.admit(
                    user[NONCHMV_ENCHANT_FIELD],prepared["oil"]["profile"],
                    prepared["prepared"]["scenario"]))
    else:
        approved_nonchmv=(season_source or {}).get("joint_signed_enchants")
    if NATIVE_ENCHANT_FIELD in user:
        # Internal-only opt-in, exact item/revision/binary and immutable v200/
        # v201 witness; no new numeric gear_* contribution is injected.
        verified=verified_enchant.admit(user[NATIVE_ENCHANT_FIELD],
                  prepared["oil"]["profile"],prepared["prepared"]["scenario"],
                  binary_sha,user["native_revision"])
        prepared["oil"]["v202_verified_enchant"]=verified
    if season_source is not None and "signed_installed_E" in season_source:
        # v094 repeatedly asks v093 for feasible candidates, not just
        # the initial seeds. Bind exact signed E identity into the original
        # reusable adaptive context so ALL subsequent candidates/resumes
        # retain the fixed stat floors, with no change to season B/T.
        prepared["oil"]["v634_signed_installed_E"]={
            "fixed_E":dict(season_source["signed_installed_E"]),
            "selected_identity_sha256":
                season_source["signed_installed_E_identity_sha256"],
            "environment_manifest_sha256":
                season_source["season_source_identity"][
                    "environment_manifest_sha256"]}
    if _prepare_timing is not None:_prepare_timing("V093_ADAPTIVE_CONTEXT_BEGIN")
    context=adaptive.prepare(prepared,binary_sha,user["native_revision"])
    if _prepare_timing is not None:_prepare_timing("V093_ADAPTIVE_CONTEXT_END")
    normalized=prepared["prepared"]["scenario"]
    if joint_mode:
        import joint_static_options as joint_options
        import joint_static_runtime as joint_runtime
        installed=user[SELECTED_FRESH_SEASON_FIELD if selected_fresh else FRESH_SEASON_FIELD]
        installed_path=path_for(manifest_path.parent,installed["installed_environment_path"])
        need(joint_user_identity.get("simc_binary_sha256")==binary_sha and
             joint_user_identity.get("fresh_v212_installed_manifest_sha256")==
                 installed["installed_manifest_sha256"],"JOINT_SESSION_BINARY_OR_ENVIRONMENT_DRIFT")
        if _prepare_timing is not None:_prepare_timing("JOINT_ALLOCATION_BEGIN")
        if selected_fresh:
            selected=season_source.pop("_joint_selected_preflight")
            original=season_source.pop("_joint_original_scenario")
            allocation=joint_options.prepare_from_selected(selected=selected,checked_cache=cache,
                stage_root=installed_path.parents[1],sessions_root=installed_path.parents[3],
                intent=joint_intent,joint_flask_binary=paths["native_binary"],
                **({"_item_observation":item_observation} if item_observation is not None else {}),
                **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
            if _prepare_timing is not None:_prepare_timing("JOINT_ALLOCATION_END")
            context=joint_runtime.bind_for_proposals(context,allocation,
                verified_original_scenario=original)
        else:
            allocation=joint_options.prepare_from_plain_admitted(context=context,
                season_source={**season_source,"joint_anchor_F":user["flask_F"]},
                sessions_root=installed_path.parents[3],intent=joint_intent,binary=paths["native_binary"])
            if _prepare_timing is not None:_prepare_timing("JOINT_ALLOCATION_END")
            context=joint_runtime.bind_for_proposals(context,allocation)
        if _prepare_timing is not None:_prepare_timing("JOINT_BIND_END")
        # New web sessions pin F evidence before deriving their folder.
        # Changed evidence must use a new session, never change its journal.
        pinned=joint_user_identity["user"].get(JOINT_SOURCE_FIELD)
        if pinned is not None:
            need(allocation["flask_source_scope_sha256"]==pinned,
                 "JOINT_SESSION_FLASK_SOURCE_SCOPE_CHANGED")
        B=context["joint_proposal"]["domain"].total
    # The same identity-owned v093 E floor is reused by v094 seed/scout,
    # confirm, cache and cancel/resume, never a one-time preflight rule.
    if not joint_mode:
        B,lo,hi=scheduler.bounds(normalized,
                              adaptive.feasible_budget(context,user["flask_F"]))
        need(all(scheduler.eligible(tuple(x[s] for s in contract.STATS),
                                    B,lo,hi) for x in seeds)
             and seeds[0]!=seeds[1],"SEEDS_FAIL_BASE_B_L_BOUNDS")
    max_calls=normalized["scenario"]["runtime"]["max_native_calls"]
    minimum_calls=2+user["scouts"]+user["material_scouts"]+2
    need(minimum_calls<=user["native_limit"]<=max_calls,
         "SCENARIO_NATIVE_LIMIT_PRECHECK")
    need(sum(user["flask_F"].values())==normalized["budget"]["F"],
         "FLASK_F_TOTAL_MISMATCH")
    provenance=prepared["prepared"]["static_budget"]["reference_budget_provenance"]
    need(provenance["schema"]=="v090_reference_budget_provenance_v1",
         "SOURCE_BUDGET_PROVENANCE_REQUIRED")
    if season_source is not None:
        need(provenance["source"]=="user_manual_total"
             and provenance["total_T"]==
                 season_source["season_budget"]["base_B"]
             and context["identity"]["approved_final_T"]==
                 season_source["season_budget"]["final_T"]
             and context["identity"].get(
                 "admitted_season_environment_identity")==
                 season_source["season_source_identity"],
             "SEASON_ADMITTED_V090_V093_SOURCE_DRIFT")
    elif manual_T is None:
        need(provenance["source"]=="reference_rounded_opt_in",
             "REFERENCE_B_ONLY_UNTIL_EXACT_G_MERGE")
        if NATIVE_ENCHANT_FIELD in user:
            need(provenance.get(enchant_reference.KEY,{}).get("additional_B")
                 ==sum(selected_fixed_E.values()),
                 "VERIFIED_ENCHANT_REFERENCE_ADDITION_MISSING")
    else:
        need(provenance["source"]=="user_manual_total"
             and provenance["budget_entry_mode"]=="USER_MANUAL_FINAL_T_CONVERTED_TO_B"
             and context["identity"]["approved_final_T"]==manual_T
             and enchant_reference.KEY not in provenance,
             "MANUAL_FINAL_T_SOURCE_OR_TOTAL_DRIFT")
    plan={"schema":SCHEMA,
          "status":"READY_SOURCE_LOCKED_NATIVE_ENTRY_NOT_EXECUTED",
          "official_formula":"T=G+J+F+O","base_B":B,
          "fixed_O":context["identity"]["oil_vector"],
          "final_T":context["identity"]["approved_final_T"],
          "class":normalized["scenario"]["character"]["class"],
          "spec":normalized["scenario"]["character"]["spec"],
          "item_slots":len(prepared["prepared"]["static_budget"]
                            ["reference_exact_slot_identity"]),
          "source_profile_sha256":context["identity"]["source_profile_sha256"],
          "binary_sha256":binary_sha,
          "scenario_digest":context["identity"]["scenario_digest"],
          "native_min_calls":minimum_calls,
          "native_limit":user["native_limit"],
          "scouts":user["scouts"],"material_scouts":user["material_scouts"],
          "native_called":False,
          "original_product_v015_v016_merged":False,
          "budget_source":("ADMITTED_FRESH_SEASON_GJFO_V212_V217"
                          if season_source.get("fresh_v212_installed") else
                          "ADMITTED_SEASON_GJFO_V216_V223") if season_source
                          else "USER_MANUAL_FINAL_INCLUDING_OIL" if manual_T is not None
                          else ("OPT_IN_ILVL_REFERENCE_PLUS_VERIFIED_FIXED_E"
                                if NATIVE_ENCHANT_FIELD in user
                                else "OPT_IN_ILVL_REFERENCE_BASE_B")}
    if season_source is not None and season_source.get(
            "fresh_selected_v436_admitted"):
        plan["budget_source"]="ADMITTED_SELECTED_FRESH_SEASON_B8_V436"
        plan["selected_source_replay_recomputed_at_native_entry"]=True
        plan["selected_v435_identity_sha256"]=(
            season_source["selected_session_identity_sha256"])
    if season_source is not None:
        plan["season_source_receipt_sha256"]=(
            season_source["season_source_identity"][
                "environment_build_receipt_sha256"])
        if season_source.get("fresh_v212_installed"):
            plan["source_links_verified_by_v217_v212"]=True
        else:
            plan["source_links_verified_by_v223"]=True
        plan["season_source_same_game_build"]=(
            season_source["season_budget"]["game_build"])
        plan["season_gjfo_source_is_NOT_policy_A_coverage"]=True
    if approved_nonchmv is not None:
        need(enchant_reference.KEY not in provenance,
             "NONCHMV_EFFECT_MUST_NOT_ADD_REFERENCE_B")
        if "signed_installed_E" in (season_source or {}):
            plan["selected_signed_enchants"]=approved_nonchmv
            plan["selected_fixed_enchant_E"]=dict(
                season_source["signed_installed_E"])
            plan["selected_enchant_budget_policy"]=(
                "V634_MANUAL_FINAL_T_AUTHORITATIVE_MULTI_E_FIXED_FLOOR"
                if season_source["user_manual_final_T"] is not None else
                "V634_AUTO_G_PLUS_SUM_SELECTED_SIGNED_E_ONCE")
        elif "positive_user_E" in (season_source or {}):
            plan["selected_positive_enchant"]=approved_nonchmv
            plan["selected_fixed_enchant_E"]=dict(
                season_source["positive_user_E"])
            plan["selected_enchant_budget_policy"]=(
                "V212_MANUAL_FINAL_T_UNCHANGED_E_FIXED_FLOOR" if
                season_source["user_manual_final_T"] is not None else
                "V212_USER_ONLY_INCREMENTAL_E_ONCE_IN_G_AND_B")
        else:
            plan["selected_nonchmv_enchant"]=approved_nonchmv
    if NATIVE_ENCHANT_FIELD in user:
        plan["selected_fixed_enchant_E"]=dict(selected_fixed_E)
        plan["selected_enchant_budget_policy"]=(
            "MANUAL_FINAL_T_UNCHANGED_FIXED_E" if manual_T is not None
            else "DERIVED_REFERENCE_B_PLUS_E_ONCE")
    if season_source is not None and season_source.get(
            "user_manual_final_T") is not None:
        plan["user_manual_final_T"]=season_source["user_manual_final_T"]
        plan["legacy_v061_base_B"]=B
    elif manual_T is not None:
        plan["user_manual_final_T"]=manual_T
        plan["legacy_v061_base_B"]=B
    if joint_mode:
        plan["joint_static_allocation"]={"intent":joint_intent,
            "domain_sha256":context["joint_proposal"]["domain"].identity,
            "compatibility":allocation["source_owned_compatibility"],
            "runtime_requires_cubic64":True}
    if _prepare_timing is not None:_prepare_timing("V096_SOURCE_END")
    return {"manifest":user,"context":context,"seeds":seeds,
            "flask":user["flask_F"],"paths":paths,"plan":plan}


def user_facing_result(report):
    """Expose existing v094 observations and 95%-only decisions; zero SimC."""
    need(type(report) is dict and report.get("status","").startswith("PASS")
         and report.get("official_formula")=="T=G+J+F+O",
         "NATIVE_RESULT_NOT_ACCEPTED")
    B=report["B"];T=report["official_final_T"]
    fixed=contract.vector(report["fixed_O"],"RESULT_FIXED_O")
    summary=report["alternatives"]
    confidence=report["confirmation"]
    need(type(B) is int and B>0 and T==B+sum(fixed.values())
         and summary["confidence_for_decision_and_display"]==0.95
         and summary["underlying_B"]==B
         and summary["final_T"]==T and summary["fixed_O"]==fixed,
         "RESULT_B_T_OR_CONFIDENCE_DRIFT")
    def candidate(base,final):
        b=contract.vector(base,"RESULT_BASE_TARGET")
        f=contract.vector(final,"RESULT_FINAL_TARGET")
        need(sum(b.values())==B and sum(f.values())==T
             and all(f[s]==b[s]+fixed[s] for s in contract.STATS),
             "RESULT_BASE_O_FINAL_RATING_DRIFT")
        return {"absolute_rating_T":f,
                "base_rating_B":b,
                "percent_of_final_T":{s:round(100*f[s]/T,2) for s in contract.STATS}}
    first=candidate(summary["observed_best_B"],summary["observed_best_T"])
    first.update({"observed_dps_mean":summary["observed_best_dps"],
                  "simc_sem":summary["observed_best_sem"],
                  "rank_basis":"HIGHEST_OBSERVED_MEAN_NOT_GLOBAL_OPTIMUM"})
    alternatives=[]
    for row in summary["material_alternatives"]:
        item=candidate(row["B"],row["T"])
        item.update({"observed_dps_mean":row["dps_mean"],
                     "simc_sem":row["dps_sem"],
                     "observed_dps_loss_pct":round(
                         100*row["observed_relative_dps_loss"],3),
                     "rating_moved_fraction_B":row["fraction_B_moved"],
                     "pairwise_95_label":row["label"]})
        alternatives.append(item)
    need(type(confidence["pairwise_direction_supported"]) is bool,
         "RESULT_95_PAIRWISE_STATUS_REQUIRED")
    return {"confidence_level":0.95,"official_formula":"T=G+J+F+O",
            "base_B":B,"fixed_O":fixed,"final_T":T,
            "observed_first_choice":first,
            "material_near_alternatives":alternatives,
            "observed_unique_candidates":summary["observed_unique_targets"],
            "confirmation_pair_direction_supported_at_95":
                confidence["pairwise_direction_supported"],
            "confirmation_scope":"TWO_FRESH_SELECTED_CANDIDATES_ONLY_NOT_GLOBAL",
            "global_optimum_proven":False}

def run_manifest(manifest_path,*,plan_only=False,cache_only=False,
                 physical_acceptance_root=None,open_folder=True,_prepare_timing=None,
                 _plan_replay_item_metadata=None):
    need(_plan_replay_item_metadata is None or (plan_only and not cache_only),
         "B8_PLAN_REPLAY_ITEM_METADATA_SCOPE")
    ready=source(manifest_path,**({"_prepare_timing":_prepare_timing}
        if _prepare_timing is not None else {}),
        **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
           if _plan_replay_item_metadata is not None else {}))
    if plan_only:return ready["plan"]
    need(JOINT_FIELD not in ready["manifest"],"JOINT_REQUIRES_V293_CUBIC64")
    staged=ready["manifest"].get(STAGE_FIELD) is True
    witness=None
    if staged:
        need(physical_acceptance_root is not None,
             "UNVERIFIED_PURE_PROFILE_NATIVE_EXECUTION_BLOCKED")
        witness=pure_pilot.verify(
            ready["paths"]["profile_simc"].read_text(encoding="utf8"),
            ready["plan"]["binary_sha256"],
            ready["manifest"]["native_revision"],
            ready["plan"]["class"]+"/"+ready["plan"]["spec"],
            physical_acceptance_root)
    else:
        need(physical_acceptance_root is None,
             "PURE_PHYSICAL_ACCEPTANCE_NOT_FOR_DEFAULT_PROFILES")
    user=ready["manifest"];paths=ready["paths"]
    result=durable.run(ready["context"],ready["seeds"],ready["flask"],
           paths["native_binary"],paths["output_dir"],
           scouts=user["scouts"],material_scouts=user["material_scouts"],
           step=user["step"],native_limit=user["native_limit"],
           cache_only=cache_only,cancel_file=paths["cancel_file"],
           open_folder=open_folder,
           recover_verified_partial=bool(witness),
           exploration_policy=user.get(EXPLORATION_FIELD,"legacy_v015"))
    return {"schema":SCHEMA,"status":result["status"],
        **({"internal_pure_physical_acceptance":witness} if witness else {}),
        "result_path":str(paths["output_dir"]/"V094_RESULT.json"),
        "native_calls_cumulative":result["new_native_attempts_cumulative"],
        "cache_hits_this_run":result["verified_cache_hits_this_run"],
        "base_B":result["B"],"final_T":result["official_final_T"],
        "budget_source":ready["plan"]["budget_source"],
        "user_result":user_facing_result(result),
        "original_product_v015_v016_merged":False}

def main(argv=None):
    p=argparse.ArgumentParser(description="Source-locked CHMV scenario → existing Native solver")
    p.add_argument("--manifest",required=True)
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--cache-only",action="store_true")
    p.add_argument("--physical-acceptance-root",type=pathlib.Path,
                   help="Internal v140 exact physical acceptance reuse; staged profiles only")
    a=p.parse_args(argv)
    try:
        print(json.dumps(run_manifest(a.manifest,plan_only=a.plan_only,
                         cache_only=a.cache_only,
                         physical_acceptance_root=a.physical_acceptance_root),ensure_ascii=False,
                         sort_keys=True,indent=2))
        return 0
    except Exception as e:
        print("V096_BLOCKED:",type(e).__name__,str(e),file=sys.stderr)
        return 3
if __name__=="__main__":sys.exit(main())
