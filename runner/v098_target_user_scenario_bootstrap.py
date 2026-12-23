#!/usr/bin/env python3
"""v098 target-level USER inputs -> internally generated v096 source-locked manifest.

Bounded source-backed archetypes: Fury, Frost Mage, Retribution, Beast Mastery,
Subtlety Rogue, and Elemental Shaman.
Not a new item DB, equipment optimizer, SimC effect evaluator or general class
coverage claim. Planning invokes ZERO Native SimC calls.
"""
from __future__ import annotations
import argparse,copy,functools,hashlib,json,pathlib,sys
import v046_static_item_cache as cache_mod
import v055_simc_item_selection as item_mod
import v061_scenario_contract as scenario
import v065_v015_scheduler_adapter as scheduler
import v062_static_budget_bridge as static_budget
import v101_common_representative_equipment as common
import v091_weapon_oil_external_adapter as oil_mod
import v096_unified_product_entry as entry
import v108_native_consumable_inputs as consumer
import v122_common_profile_format as profile_format
import v139_pure_target_profile_composer as pure
import v169_source_first_representative_stage as source_first
import v213_source_to_catalog as original_catalog
import v202_one_enchant_admission as verified_enchant
import v206_nonchmv_eagle_selection as nonchmv_enchant
import v529_current_season_eagle_E0_bridge as fresh_eagle
import v531_current_season_positive_E_bridge as positive_enchant
import v212_environment_manifest as installed_manifest
import v222_season_budget_contract as budget_contract
import v432_selected_4pc_budget_bridge as selected_budget
import v294_dk_runeforge_selection as runeforge_mod
import season_module_inputs as season_modules
from ssfindout_code_fingerprint import preparation_import_scope

SCHEMA="v098_target_ilevel_user_scenario_v1"
FIELDS={"schema","character","target","trinkets","special_items",
        "embellishments","oil_hands","combat"}
# Backward-compatible public source metadata; ownership moved to v101.
ARCHETYPES=common.ARCHETYPES
# Two source-independent specs now have real Windows adaptive Native 6/6
# receipts each. Do not infer readiness for arbitrary catalog additions.
PURE_PRODUCT_SPECS=frozenset((("druid","balance"),("evoker","devastation")))
FIXTURES=common.FIXTURES
IMPORT_FIELD="import_simc_profile"
CONSUME_FIELD="consumable_choices"
ENCHANT_FIELD="verified_enchant"
SEASON_ENCHANT_FIELD=nonchmv_enchant.FIELD
SIGNED_E0_SINGLE_SLOTS=entry.SIGNED_E0_SINGLE_SLOTS
RUNEFORGE_FIELD="runeforge_by_hand"
STAT_CAP_FIELD="max_single_stat_percent"
TIER_FIVE=common.TIER_FIVE
FIFTH_TIER=common.FIFTH_TIER

def checked_parallel_workers(value,cubic,group_size):
    """Explicit opt-in CPU cap only; absence keeps the legacy identity."""
    scenario.checked_cubic24(cubic,group_size)
    scenario.need(type(value) is int and value in (2,3,4,8,16),"LAB179_PARALLEL_WORKERS_2_3_4_8_16_REQUIRED")
    return value

@functools.lru_cache(maxsize=1)
def _profile_supplier_registry():
    """Historical packaged source path: preserve old receipts/identity."""
    return _profile_supplier_registry_from_source_bytes(
        source_first.gear.DEFAULT.read_bytes(),
        source_first.TIER_PATH.read_bytes(),
        source_first.BUDGET_PATH.read_bytes())


def _profile_supplier_registry_from_source_bytes(gear_raw,tier_raw,budget_raw):
    """Historical raw-byte identities, unchanged for packaged sources."""
    return _profile_supplier_registry_from_documents(
        json.loads(gear_raw.decode("utf8")),json.loads(tier_raw.decode("utf8")),
        {name:hashlib.sha256(raw).hexdigest() for name,raw in
         (("gear",gear_raw),("tier",tier_raw),("budget",budget_raw))})


def _profile_supplier_registry_from_documents(gear_doc,tier_doc,source_hashes):
    """Same 26-spec contract; use already decoded original source documents."""
    import v106_user_session_controller as sessions
    contracts=tuple(sorted(source_first.contracts.CONTRACTS))
    legacy=tuple(sorted("/".join(x) for x in ARCHETYPES))
    independent=tuple(sorted("/".join(x) for x in PURE_PRODUCT_SPECS))
    supported=tuple(sorted("/".join(x) for x in sessions.SUPPORTED))
    starters=tuple(sorted(
        set(sessions.starter_examples()) |
        {"/".join(x) for x in sessions.PURE_STARTERS}))
    season_catalog=tuple(sorted(pure.catalog()["specializations"]))
    digest=lambda raw:hashlib.sha256(raw).hexdigest()
    code_hashes={
        "contracts":digest(pathlib.Path(source_first.contracts.__file__).read_bytes()),
        "profile_composer":digest(pathlib.Path(pure.__file__).read_bytes()),
        "user_session":digest(pathlib.Path(sessions.__file__).read_bytes()),
        "season_stage":digest(pathlib.Path(source_first.__file__).read_bytes()),
    }
    return {"contracts":contracts,"legacy_source_backed":legacy,
            "source_independent":independent,"user_input":supported,
            "starter_defaults":starters,"season_catalog":season_catalog,
            "season_build":gear_doc["season_build"],
            "tier_build":tier_doc["retail_build"],
            "source_input_sha256":source_hashes,
            "supplier_code_sha256":code_hashes}


def _current_season_profile_supplier_coverage(season_override, selected_key, *,
                                              one_spec_only=False,
                                              original_source_bundle=None):
    need(type(season_override) is dict and
         type(season_override.get("specializations")) is dict,
         "CURRENT_SEASON_PROFILE_SUPPLIER_CATALOG_MISSING")
    if original_source_bundle is None:
        registry=_profile_supplier_registry()
    else:
        need(type(original_source_bundle) is dict
             and all(type(original_source_bundle.get(k)) is dict
                     for k in ("gear","tier","budget"))
             and type(original_source_bundle["gear"].get("season_build")) is str
             and original_source_bundle["tier"].get("retail_build")==
                 original_source_bundle["gear"]["season_build"],
             "CURRENT_SEASON_SUPPLIER_ORIGINAL_BUILD_SOURCE_REQUIRED")
        # Fresh documents already passed original-byte verification in build.
        # The coverage receipt uses canonical document identities, not raw
        # v191 file identities; preserve both separate contracts.
        hashes={name:hashlib.sha256(canonical(
            original_source_bundle[name]).encode("utf8")).hexdigest()
                for name in ("gear","tier","budget")}
        if "settings" in original_source_bundle:
            hashes["settings"]=hashlib.sha256(canonical(
                original_source_bundle["settings"]).encode("utf8")).hexdigest()
        registry=_profile_supplier_registry_from_documents(
            original_source_bundle["gear"],original_source_bundle["tier"],hashes)
    expected=registry["contracts"]
    supplied=tuple(sorted(season_override["specializations"]))
    need(set(registry["legacy_source_backed"]) |
         set(registry["source_independent"]) == set(expected) and
         set(registry["legacy_source_backed"]).isdisjoint(
             registry["source_independent"]),
         "PROFILE_SUPPLIER_LEGACY_AND_PURE_COVERAGE_DRIFT")
    for name in ("user_input","starter_defaults","season_catalog"):
        need(registry[name] == expected,
             "PROFILE_SUPPLIER_REGISTRY_DRIFT:"+name)
    need((supplied == (selected_key,) if one_spec_only else
          supplied == expected),
         "CURRENT_SEASON_PROFILE_SUPPLIER_SET_DRIFT")
    need(selected_key in supplied,
         "SELECTED_SPEC_HAS_NO_CURRENT_SEASON_PROFILE_SUPPLIER")
    need(registry["season_build"]==registry["tier_build"],
         "PROFILE_SUPPLIER_GEAR_TIER_BUILD_MISMATCH")
    return {
        "schema":"v215_profile_supplier_coverage_v1",
        "status":"CURRENT_SEASON_PLAN_SUPPLIERS_26_OF_26",
        "supported_specializations":list(expected),
        "contract_count":len(registry["contracts"]),
        "legacy_source_backed_count":len(registry["legacy_source_backed"]),
        "source_independent_count":len(registry["source_independent"]),
        "user_input_default_count":len(registry["user_input"]),
        "starter_default_count":len(registry["starter_defaults"]),
        "season_catalog_count":len(registry["season_catalog"]),
        "current_season_profile_supplier_count":len(supplied),
        "selected_specialization":selected_key,
        "selected_specialization_plan_supplier":True,
        "season_build":registry["season_build"],
        "source_input_sha256":registry["source_input_sha256"],
        "supplier_code_sha256":registry["supplier_code_sha256"],
        # Supplier/plan coverage is not full adaptive DPS acceptance.
        "all_specs_ready":False,
        "adaptive_native_evidence_complete":False,
        "native_calls":0,
        "network_calls":0,
    }


def reconcile_four_tier(key,rows,groups,taken,ilevel):
    return common.reconcile_four_tier(key,rows,groups,taken,ilevel,need)

def character_from_uploaded_simc(text):
    """Only four character fields are imported; ALL worn-gear rows are ignored.

    Duplicate/ambiguous SimC character assignments fail closed. This is a
    narrow selector, not a generic SimC parser or profile-equipment import.
    """
    need(type(text) is str and bool(text.strip()),"SIMC_IMPORT_TEXT_REQUIRED")
    found={name:[] for name in ("spec","race","talents")}
    classes=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith("#") or "=" not in line:continue
        key,_,value=line.partition("=")
        if key in scenario.CLASSES:
            need(bool(value.strip()),"SIMC_IMPORT_EMPTY_CLASS_DECLARATION")
            classes.append(key)
        if key in found:found[key].append(value)
    need(len(classes)==1 and all(len(found[k])==1 for k in found),
         "SIMC_IMPORT_CHARACTER_INCOMPLETE_OR_AMBIGUOUS")
    for name,rows in found.items():
        scenario.text_token(rows[0],"IMPORTED_"+name.upper())
    return {"class":classes[0],"spec":found["spec"][0],
            "race":found["race"][0],"talents":found["talents"][0]}

class UserScenarioBlocked(ValueError):pass
def need(ok,why):
    if not ok:raise UserScenarioBlocked(why)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False)
def put_once(path,content):
    data=content.encode("utf8") if isinstance(content,str) else content
    if path.exists():
        need(path.read_bytes()==data,"EXISTING_BOOTSTRAP_FILE_CHANGED:"+path.name)
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)

def replace_assignments(profile,settings,slots,*,resolve_item_names=False):
    result=[];seen=set();gear=set()
    for line in profile.splitlines():
        key,sep,_=line.partition("=")
        if sep and key in item_mod.SLOTS:
            need(key not in gear,"TEMPLATE_DUPLICATE_SLOT:"+key)
            gear.add(key)
            continue
        if sep and key in settings:
            need(key not in seen,"TEMPLATE_DUPLICATE_SETTING:"+key)
            seen.add(key)
            result.append(key+"="+settings[key])
            continue
        result.append(line)
    need(gear==set(slots),"TEMPLATE_GEAR_SLOT_DRIFT")
    need({"spec","race","talents","role","fight_style","desired_targets",
          "max_time","optimal_raid"}<=seen,"TEMPLATE_REQUIRED_SETTINGS_MISSING")
    # Some historical source templates omit one of these SimC options.
    # Only a new explicit combat contract supplies missing assignments.
    for key in ("vary_combat_length","fixed_time"):
        if key in settings and key not in seen:
            result.append(key+"="+settings[key])
    for slot,row in slots.items():
        result.append(item_mod.equipment_line(slot,row["item_id"],
                      row["ilevel"],row["options"],resolve_name=resolve_item_names))
    return "\n".join(result).rstrip()+"\n"

def apply_runtime_report_options(profile,cfg,options):
    """Apply an explicit pair before profile seal, after static probes.
    
    An omitted pair is handled by the caller without changing historical bytes.
    Keep existing positions, reject duplicate source assignments, append missing
    SimC options deterministically. No effect or numerical model here.
    """
    options=scenario.checked_report_options(options)
    lines=[]; seen=set()
    for line in profile.splitlines():
        key,sep,_=line.partition("=")
        if sep and key.strip() in options:
            key=key.strip()
            need(key not in seen,"TEMPLATE_DUPLICATE_SETTING:"+key)
            seen.add(key)
            line=key+"="+str(int(options[key]))
        lines.append(line)
    for key in ("report_details","collect_action_sequence"):
        if key not in seen:
            lines.append(key+"="+str(int(options[key])))
    result="\n".join(lines)+"\n"
    cfg["combat"]["report_options"]=options
    cfg["source"]["profile_sha256"]=hashlib.sha256(result.encode("utf8")).hexdigest()
    return result

def preserve_existing_v104_gear_order(key,rows,folder):
    """Read-only replay compatibility for a previously sealed v104 plan.

    Earlier v104 used tuple(set_of_slots); separately spawned Python workers
    could emit the SAME item lines in a different order. The existing profile
    is never edited or trusted as replacement content: only slot order is
    recovered, and put_once still requires the complete bytes to match.
    """
    if key not in (("rogue","subtlety"),("shaman","elemental")):
        return rows
    prior=folder/"profile.simc"
    if not prior.is_file():
        return rows
    order=[]
    for line in prior.read_text(encoding="utf8").splitlines():
        slot,sep,_=line.partition("=")
        if sep and slot in item_mod.SLOTS:
            order.append(slot)
    need(len(order)==len(rows) and set(order)==set(rows),
         "EXISTING_BOOTSTRAP_GEAR_SLOT_ORDER_INVALID")
    return {slot:rows[slot] for slot in order}

def initial_seeds(B,lower,upper):
    """Only two feasible deterministic start vectors for existing scheduler."""
    need(type(B) is int and all(type(n) is int for n in lower+upper),
         "BAD_SEED_BOUNDS")
    need(sum(lower)<=B<=sum(upper),"B_SEED_UNFEASIBLE")
    def fill(order):
        a=list(lower);left=B-sum(a)
        while left:
            moved=False
            for k in order:
                if left and a[k]<upper[k]:
                    a[k]+=1;left-=1;moved=True
            need(moved,"SEED_CAP_EXHAUSTED")
        return tuple(a)
    first=fill((0,1,2,3))
    # Start meaningfully apart where allowed (about 10% of B moved).
    # This is only seed diversification, NOT a new search/optimizer.
    second=first
    desired=max(1,(B+9)//10)
    for i in range(4):
        if second!=first:break
        for j in range(4):
            if i==j:continue
            transferable=min(desired,first[i]-lower[i],upper[j]-first[j])
            if transferable>0:
                a=list(first);a[i]-=transferable;a[j]+=transferable
                second=tuple(a)
                break
    need(first!=second and all(scheduler.eligible(x,B,lower,upper)
                             for x in (first,second)),
         "TWO_DISTINCT_ELIGIBLE_SEEDS_UNAVAILABLE")
    return [dict(zip(scenario.STATS,v)) for v in (first,second)]


def _v191_raw_gear_tier_link(bundle, originals, revision):
    """Read-only original v191/v213 gear/tier SHA binding for source preview.

    The source compiler already sealed these original bytes. This verifies
    that the replaceable v098 documents are precisely those same raw inputs.
    It never grants environment READY, policy A, or Native admission.
    """
    need(type(originals) is dict and
         set(originals)=={"catalog","gear","tier"},
         "SEASON_V191_ORIGINAL_SOURCE_PATHS_REQUIRED")
    files={}; raw={}
    for name in ("catalog","gear","tier"):
        value=originals[name]
        need(isinstance(value,(str,pathlib.Path)),
             "SEASON_V191_ORIGINAL_SOURCE_PATH_INVALID")
        path=pathlib.Path(value).expanduser()
        need(path.is_file() and not path.is_symlink() and
             0<path.stat().st_size<=12_000_000,
             "SEASON_V191_ORIGINAL_SOURCE_UNSAFE_OR_MISSING")
        files[name]=path.resolve()
    root=files["catalog"].parent.parent
    # v241 owns both immutable catalog generations. The installed partial
    # catalog is the original gear/tier authority, even after an optional
    # full-source recovery. Never substitute the latest full catalog.
    from v241_fresh_source_stage_adapter import generation_paths
    generations={root/generation_paths(partial)["v213"][1]:partial
                 for partial in (False,True)}
    need(files["catalog"] in generations and
         all(files[k].is_relative_to(root) for k in ("gear","tier")),
         "SEASON_V191_SOURCES_OUTSIDE_ORIGINAL_STAGE")
    try:
        for name,path in files.items():
            raw[name]=path.read_bytes()
        catalog=json.loads(raw["catalog"])
        original_catalog.verify_catalog(catalog)
        need(generations[files["catalog"]]==
             ("optional_permanent_enchants_status" in catalog),
             "SEASON_V191_ORIGINAL_CATALOG_GENERATION_DRIFT")
        expected=catalog["source_provenance"]["v191"]["sha256_by_input"]
        need(type(expected) is dict and expected.get("budget") is None,
             "SEASON_V191_FRESH_BUDGET_SOURCE_REQUIRED")
        need(catalog["game_build"]==bundle["gear"]["season_build"]==
             bundle["tier"]["retail_build"] and
             catalog["simc_revision"]==revision,
             "SEASON_V191_ORIGINAL_BUILD_OR_REVISION_DRIFT")
        sha={}
        for name in ("gear","tier"):
            sha[name]=hashlib.sha256(raw[name]).hexdigest()
            need(sha[name]==expected.get(name) and
                 json.loads(raw[name])==bundle[name],
                 "SEASON_V191_"+name.upper()+"_RAW_SHA_OR_BYTES_DRIFT")
    except (OSError,ValueError,KeyError,TypeError,
            original_catalog.CatalogBlocked) as exc:
        if isinstance(exc,UserScenarioBlocked):
            raise
        raise UserScenarioBlocked(
            "SEASON_V191_ORIGINAL_SOURCE_NOT_VERIFIED") from exc
    return {"schema":"v098_v191_original_gear_tier_link_v1",
            "status":"ORIGINAL_GEAR_TIER_RAW_SHA_LINKED_PREVIEW_ONLY",
            "source_catalog_artifact_sha256":hashlib.sha256(
                raw["catalog"]).hexdigest(),
            "source_catalog_manifest_sha256":catalog["manifest_sha256"],
            "raw_source_sha256":sha,
            "environment_ready":False,"native_authorized":False}




def _selected_season_profile_budget_preflight(*, user, profile, cfg, rows,
                                              groups, catalyst, baseline_rows,
                                              candidate, class_tier_five, original_v191_link,
                                              installed_path, cache_path,
                                              season_profile_inputs=None,
                                              weapon_layout=None,fillers=None,
                                              final_direct_oil_binding=None,
                                              final_measured_oil_binding=None,
                                              selected_enchant_budget=None,
                                              _selected_cache_consumer=None,
                                              _joint_preparation=False):
    """Bind actual v101 overlaid user profile to v432 G/L: NO session/Native.

    This is deliberately separate from v096. Existing v212 installed G is a
    representative reference, not the selected user G. A v432 delta cannot
    be silently passed to the old unselected v096 source admission contract.
    """
    need(type(candidate) is dict and
         type(candidate.get("selected_G_slot_ids")) is dict and
         type(original_v191_link) is dict and
         type(baseline_rows) is dict,
         "B8_SELECTED_PROFILE_ORIGINAL_V232_V191_SOURCES_REQUIRED")
    cache_file=pathlib.Path(cache_path).expanduser()
    need(cache_file.is_file() and not cache_file.is_symlink() and
         0<cache_file.stat().st_size<=25_000_000,
         "B8_SELECTED_STATIC_CACHE_SOURCE_FILE_REQUIRED")
    raw=cache_file.read_bytes()
    need(0<len(raw)<=25_000_000,
         "B8_SELECTED_STATIC_CACHE_SOURCE_BYTES_INVALID")
    try:
        cached=json.loads(raw)
        cache_mod.check_cache(cached)
    except (ValueError,TypeError,KeyError,UnicodeError) as exc:
        raise UserScenarioBlocked(
            "B8_SELECTED_EXACT_STATIC_CACHE_INVALID:"+type(exc).__name__) from exc
    # Same-season v046 static entries are independent of the SimC revision.
    # A different cache season needs an explicit verified owner migration;
    # never assume its identically named item IDs are equivalent.
    need(cached["season"]==cache_mod.SEASON,
         "B8_SELECTED_CACHE_SEASON_NOT_VERIFIED_FOR_CURRENT_BUILD")
    install=pathlib.Path(installed_path).expanduser()
    need(install.is_file() and not install.is_symlink(),
         "B8_SELECTED_VERIFIED_INSTALL_FILE_REQUIRED")
    doc,_=installed_manifest.read_json(install)
    # v432.reconcile verifies the immutable v212 document exactly once.
    # Avoid duplicate full validation; its source SHA check is authoritative.
    need(type(doc) is dict and
         doc.get("game_build")==candidate.get("game_build") and
         doc.get("target_ilevel")==user["target"]["ilevel"] and
         doc.get("simc_revision")==candidate.get("simc_revision"),
         "B8_SELECTED_INSTALLED_BUILD_REVISION_OR_ILEVEL_DRIFT")
    selected_equipment,_=common.physical_gear_groups(
        rows,groups,catalyst)
    need(cfg.get("equipment")==selected_equipment and
         cfg.get("source",{}).get("profile_sha256")==
             hashlib.sha256(profile.encode("utf8")).hexdigest(),
         "B8_SELECTED_PHYSICAL_PROFILE_EQUIPMENT_OR_SHA_DRIFT")
    try:
        proof=selected_budget.reconcile(
            baseline_rows=baseline_rows,
            final_rows=rows,final_groups=groups,user=user,
            class_tier_five=class_tier_five,
            baseline_slot_ids=candidate["selected_G_slot_ids"],
            installed_document=doc,
            original_v191_link=original_v191_link,
            native_cache=cached,
            expected_cache_season=cache_mod.SEASON,
            final_direct_oil_binding=final_direct_oil_binding,
            final_measured_oil_binding=final_measured_oil_binding,
            **({"selected_enchant_budget":selected_enchant_budget}
               if selected_enchant_budget is not None else {}))
    except selected_budget.SelectedBudgetBlocked as exc:
        raise UserScenarioBlocked(
            "B8_SELECTED_G_L_PREFLIGHT_BLOCKED:"+str(exc)) from exc
    profile_sha=cfg["source"]["profile_sha256"]
    budget_identity=proof.get("selected_budget_identity_sha256")
    bound={
        "schema":"v433_b8_selected_profile_budget_source_binding_v1",
        "installed_v212_manifest_sha256":doc["manifest_sha256"],
        "original_v191_raw_gear_tier_sha256":
            original_v191_link["raw_source_sha256"],
        **({"selected_refresh_binding":original_v191_link["selected_refresh_binding"]}
           if "selected_refresh_binding" in original_v191_link else {}),
        "selected_v232_receipt_sha256":candidate["receipt_sha256"],
        "selected_profile_sha256":profile_sha,
        "static_cache_content_sha256":hashlib.sha256(raw).hexdigest(),
        "selected_budget_identity_sha256":budget_identity,
        "physical_equipment_sha256":hashlib.sha256(
            canonical(selected_equipment).encode("utf8")).hexdigest(),
    }
    bind_sha=hashlib.sha256(canonical(bound).encode("utf8")).hexdigest()
    result={
        "schema":"v433_v098_selected_user_physical_budget_preflight_v1",
        "status":("B8_SELECTED_PROFILE_STATIC_VARIANTS_PENDING_NO_NATIVE"
                  if proof["missing_exact_native_variants"] else
                  "B8_SELECTED_PROFILE_BUDGET_RECONCILED_NOT_ADMITTED"),
        "source_profile_sha256":profile_sha,
        "profile_simc":profile,
        "scenario_source_only":cfg,
        "selected_equipment":selected_equipment,
        "budget_preflight":proof,
        "selected_fillers_source_only":copy.deepcopy(fillers) if fillers is not None else None,
        "selected_weapon_layout_source_only":weapon_layout,
        "bound_source_identity":bound,
        "bound_source_identity_sha256":bind_sha,
        "original_v191_gear_tier_source_unadmitted":
            copy.deepcopy(original_v191_link),
        "runtime_manifest_created":False,
        "native_execution_authorized":False,
        "environment_ready_for_selected_user":False,
        "user_session_created":False,
        "static_cache_modified":False,
        "native_calls":0,
        "network_calls":0,
    }
    # Preserve the old v433 introspection when no source-only v216
    # consumable inputs were supplied. Runtime v216 passes the exact
    # signed F/O source: compose it BEFORE v096 validates the typed B.
    if proof["missing_exact_native_variants"] or season_profile_inputs is None:
        return result
    need(type(fillers) is list and type(weapon_layout) is str,
         "B8_SELECTED_V096_EXACT_FILLERS_AND_WEAPON_REQUIRED")
    adjusted=copy.deepcopy(season_profile_inputs)
    calc=adjusted["v216_numeric_preview"]["calculation"]
    need(calc.get("game_build")==doc["game_build"]
         and calc.get("target_ilevel")==doc["target_ilevel"]
         and calc.get("source_catalog_manifest_sha256")==
             doc["source_catalog_manifest_sha256"]
         and calc.get("source_catalog_artifact_sha256")==
             doc["source_catalog_artifact_sha256"]
         and calc.get("J")==proof["J"] and calc.get("F")==proof["F"]
         and calc.get("fixed_O")==doc["official_O"],
         "B8_SELECTED_BASELINE_V216_J_F_O_SOURCE_DRIFT")
    if "selected_measured_oil_by_hand" in proof:
        adjusted["oil_by_hand"]=copy.deepcopy(proof["selected_measured_oil_by_hand"])
    # The existing serializer adds signed E to the automatic total.
    # Supply pre-E B/T here; v432's final proof already includes E once.
    signed_E=(proof["fixed_E"] if selected_enchant_budget is not None else None)
    increment=(sum(signed_E.values()) if signed_E is not None and
               not proof["manual_final_T_authoritative"] else 0)
    calc.update({
        "fixed_O":proof["fixed_O"],
        "base_B":proof["base_B"]-increment,"final_T":proof["final_T"]-increment,
        "manual_final_T_authoritative":
            proof["manual_final_T_authoritative"]})
    composed=season_profile_source_only(
        profile=profile,cfg=cfg,weapon_layout=weapon_layout,user=user,
        season_profile_inputs=adjusted,
        season_build=doc["game_build"],
        simc_revision=doc["simc_revision"],fillers=None,
        **({"signed_installed_E":signed_E} if signed_E is not None else {}))
    verified=entry.preflight_selected_fresh_source_only(
        selected=result,composed=composed,fillers=fillers,
        native_cache=cached,native_cache_raw=raw,
        installed_document=doc,
        season_profile_inputs=adjusted,weapon_layout=weapon_layout,
        oil_hands=user["oil_hands"],
        **({"_joint_preparation":True} if _joint_preparation else {}))
    B=verified["base_B"]
    lo=tuple(verified["lower_B"][stat] for stat in scenario.STATS)
    hi=tuple(verified["upper_B"][stat] for stat in scenario.STATS)
    # Joint Cubic64 generates its first wave from the actual union,
    # not two historical fixed-F seeds. This empty seed list cannot
    # serve as an admitted legacy fixed-F session.
    seeds=[] if _joint_preparation else initial_seeds(B,lo,hi)
    if not _joint_preparation:
        need(len(seeds)==2 and seeds[0]!=seeds[1] and
             all(scheduler.eligible(
                 tuple(row[stat] for stat in scenario.STATS),B,lo,hi)
                 for row in seeds),
             "B8_SELECTED_V096_EXISTING_ADAPTIVE_SEED_FEASIBILITY_DRIFT")
    final_identity={
        "schema":"v434_b8_selected_full_native_profile_source_binding_v1",
        "v433_preconsumable_source_sha256":bind_sha,
        "verified_v096_preflight_sha256":hashlib.sha256(
            canonical(verified).encode("utf8")).hexdigest(),
        "final_profile_sha256":composed["source_profile_sha256"],
        "final_scenario_digest":
            composed["v096_typed_input_unadmitted"]["scenario_digest"],
        "seed_targets_B":seeds,
        "installed_v212_manifest_sha256":doc["manifest_sha256"],
        "selected_budget_identity_sha256":
            proof["selected_budget_identity_sha256"]}
    # The current runtime entry can consume the exact parsed cache that
    # v432 and v434 just validated. Never serialize it into the preview or
    # use it as authority for another request.
    if _selected_cache_consumer is not None:
        _selected_cache_consumer(cache_file.resolve(),
                                 bound["static_cache_content_sha256"],cached)
    return {**result,
        "status":"B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
        "profile_simc":composed["profile_simc"],
        "source_profile_sha256":composed["source_profile_sha256"],
        "scenario_source_only":composed["scenario"],
        "v096_typed_input_unadmitted":
            composed["v096_typed_input_unadmitted"],
        "v096_selected_source_only_preflight":verified,
        "seed_targets_B_unadmitted":seeds,
        "final_source_identity":final_identity,
        "final_source_identity_sha256":hashlib.sha256(
            canonical(final_identity).encode("utf8")).hexdigest(),
        "runtime_manifest_created":False,
        "native_execution_authorized":False}


def prepare_joint_selected_profile_source_only(*, intent, sessions_root, stage_root,
                                               allowed_tokens=None,flask_manifest_shas=None,
                                               joint_environment_result=None,
                                               joint_flask_binary=None,joint_flask_native_budget=0,
                                               **selected_kwargs):
    """Reuse the actual selected preparation's already checked parsed cache.
    Internal opt-in only; no manifest, public UI or Native authorization.
    """
    import joint_static_options as joint
    cache_view=[]
    original=selected_kwargs.pop("_selected_cache_consumer",None)
    def consume(path,sha,parsed):
        cache_view.append(parsed)
        if original is not None:original(path,sha,parsed)
    selected=_selected_season_profile_budget_preflight(
        **selected_kwargs,_selected_cache_consumer=consume,
        **({"_joint_preparation":True} if allowed_tokens is None else {}))
    need(len(cache_view)==1,"JOINT_SELECTED_COMPLETE_CACHE_REQUIRED")
    return joint.prepare_from_selected(selected=selected,checked_cache=cache_view[0],
        stage_root=stage_root,sessions_root=sessions_root,intent=intent,
        flask_manifest_shas=flask_manifest_shas,allowed_tokens=allowed_tokens,
        joint_environment_result=joint_environment_result,joint_flask_binary=joint_flask_binary,
        joint_flask_native_budget=joint_flask_native_budget)


def _verified_one_spec_G_profile_scope(*, source_bundle, candidate,
                                      selected_key, target_ilevel, source_revision,
                                      selected_weapon_form=None):
    """Build the selected v139 physical profile from ORIGINAL v232 G items.

    The actual v216/v217/v212 READY path is required by the calling
    v098 writer. Do not use v169's unrelated all-26 plain-neck selection,
    copy historical gear, infer same-season membership or redo Native G.
    """
    import v232_simc_only_ordinary_representative as physical
    need(type(candidate) is dict and
         candidate.get("schema")==physical.SCHEMA and
         candidate.get("status")==
             "SIMC_SOURCE_PHYSICAL_CANDIDATE_NOT_ACTUAL_SEASON_PROOF" and
         candidate.get("receipt_sha256")==physical.seed.digest(
             physical.seed.canonical({
                 k:v for k,v in candidate.items()
                 if k!="receipt_sha256"}).encode("utf8")) and
         type(candidate.get("selected_G_slot_ids")) is dict,
         "FRESH_V232_ORIGINAL_G_PROFILE_SOURCE_RECEIPT_INVALID")
    cls,spec=selected_key
    key=cls+"/"+spec
    form=source_first.contracts.resolve_weapon_contract(
        cls,spec,selected_weapon_form)
    default=source_first.contracts.lookup(cls,spec)
    need(form is not None and
         candidate.get("character",{}).get("weapon_form",default["weapon_form"])
             ==form["weapon_form"] and
         set(candidate.get("selected_weapons",{}))==set(
             source_first.contracts.WEAPON_FORMS[form["weapon_form"]]),
         "FRESH_V232_SELECTED_G_WEAPON_FORM_DRIFT")
    gear=source_bundle["gear"]
    tier=source_bundle["tier"]
    need(candidate.get("game_build")==gear["season_build"]==
             tier["retail_build"] and
         candidate.get("simc_revision")==source_revision and
         candidate.get("target_ilevel")==target_ilevel and
         candidate.get("character",{}).get("class")==cls and
         candidate.get("character",{}).get("spec")==spec,
         "FRESH_V232_SELECTED_G_BUILD_SPEC_OR_ILEVEL_DRIFT")
    tier_ids=tier["classes"][cls]["pieces"]
    ordinary_slots=set(candidate["selected_ordinary"])
    tier_slots=set(source_first.contracts.TIER_SLOTS)
    fifth=ordinary_slots & tier_slots
    need(len(fifth)==1 and ordinary_slots==
         fifth | source_first.contracts.NON_TIER_ORDINARY,
         "FRESH_V232_USER_PHYSICAL_G_SLOT_DRIFT")
    four=[slot for slot in source_first.contracts.TIER_SLOTS if slot not in fifth]
    selected={**{slot:tier_ids[slot] for slot in four},
              **candidate["selected_ordinary"],
              **candidate["selected_common"],
              **candidate["selected_weapons"]}
    need(selected==candidate["selected_G_slot_ids"] and
         set(candidate["selected_common"])==set(source_first.COMMON),
         "FRESH_V232_USER_PHYSICAL_G_SLOT_DRIFT")
    config=source_bundle["settings"]
    original=pure.validate_season(config)
    scope={name:copy.deepcopy(original[name]) for name in
           ("schema","season","target_ilevel","character_level",
            "gems","default_consumables")}
    if original.get("simc_item_db_source") is not None:
        scope["simc_item_db_source"]=original["simc_item_db_source"]
    scope["common_gear"]=dict(candidate["selected_common"])
    scope["specializations"]={key:{
        "tier_ids":dict(tier_ids),
        "four_tier_slots":list(four),
        "ordinary":dict(candidate["selected_ordinary"]),
        "weapons":dict(candidate["selected_weapons"])}}
    need(scope["target_ilevel"]==target_ilevel,
         "FRESH_V232_PROFILE_SETTINGS_TARGET_DRIFT")
    pure.validate_season(scope)
    return scope



def _assert_final_season_oil_weapon_scope(*, inputs, rows, gear,
                                           refreshed_rows=(),changed_hands=()):
    """Reuse original source masks on the final user physical weapon rows.

    Historical inputs lack this additional scope and are left unchanged.
    Newly observed scope is not a second game-effect or numeric owner.
    A scaled rating measured at a different level must not be reused.
    """
    if inputs is None or "oil_weapon_scope_source_only" not in inputs:
        return {}
    scopes=inputs["oil_weapon_scope_source_only"]
    by_hand=inputs["oil_by_hand"]
    need(type(scopes) is dict and set(scopes)==set(by_hand),
         "SEASON_FINAL_OIL_WEAPON_SCOPE_HAND_DRIFT")
    need(type(gear) is dict,"SEASON_FINAL_OIL_WEAPON_SOURCE_MISSING")
    wanted={rows[hand]["item_id"] for hand in scopes if hand in rows}
    provider={}
    for meta in (gear.get("items") or [])+(
            gear.get("internal_conditional_mplus_plain_candidates") or [])+list(refreshed_rows or []):
        if type(meta) is dict and meta.get("item_id") in wanted:
            provider.setdefault(meta["item_id"],set()).add((
                meta.get("class_id"),meta.get("subclass_id"),
                meta.get("inventory_type")))
    direct={}
    for hand,scope in scopes.items():
        need(type(scope) is dict and hand in rows and
             scope.get("physical_item_id")==by_hand[hand]["physical_item_id"] and
             scope.get("simc_input_token")==by_hand[hand]["simc_input_token"],
             "SEASON_FINAL_OIL_WEAPON_SCOPE_ITEM_DRIFT:"+hand)
        row=rows[hand]
        meta=provider.get(row["item_id"],set())
        need(len(meta)==1,"SEASON_FINAL_OIL_WEAPON_METADATA_PENDING:"+hand)
        cls,sub,inv=next(iter(meta))
        from v286_representative_oil_source_binding import weapon_metadata_matches_masks
        need(weapon_metadata_matches_masks(cls,sub,inv,scope.get("masks")),
             "SEASON_FINAL_OIL_WEAPON_MASK_MISMATCH:"+hand)
        level=row.get("ilevel")
        low,high=scope.get("source_min_ilevel"),scope.get("source_max_ilevel")
        need(type(level) is int and level>0 and
             type(low) is int and low>=0 and type(high) is int and high>=0 and
             (low==0 or level>=low) and (high==0 or level<=high),
             "SEASON_FINAL_OIL_WEAPON_ILEVEL_OUTSIDE_SOURCE:"+hand)
        measured=scope.get("scaled_rating_ilevel")
        need("scaled_rating_ilevel" in scope and
             (measured is None or (type(measured) is int and
              (measured==level or hand in changed_hands))),
             "SEASON_FINAL_OIL_SCALED_RATING_REMEASUREMENT_REQUIRED:"+hand)
        if measured is None:
            # v216 only emits None for its original direct static O owner.
            # Do not extend a measured representative weapon receipt here.
            direct[hand]={"weapon_id":row["item_id"],"ilevel":level,
                          "oil":copy.deepcopy(by_hand[hand])}
        elif hand in changed_hands:
            direct[hand]={"weapon_id":row["item_id"],"ilevel":level,
                          "oil":copy.deepcopy(by_hand[hand]),
                          "requires_measurement":True}
    return direct


def _reuse_installed_static_oil(*,physical_o,bindings,measured_hands,profile,
                                binary,game_build,revision):
    """Use the existing direct binding only for a verified sealed O scope.

    The caller has already authenticated v212 and checked each weapon mask.
    Return diagnostics only; never alter the installed document or vector.
    """
    scoped=physical_o.get("reusable_static_scopes_by_hand",{})
    candidates=[hand for hand in measured_hands if hand in scoped]
    if not candidates:
        return {}
    from v296_pinned_oil_static_rating_source import reusable_player_scaled_scope_reason
    from v278_sealed_simc_consumable_native_pair import file_sha
    # Hash once, only when an eligible installed proof exists.
    try:
        actual_binary_sha=file_sha(pathlib.Path(binary).resolve())
    except (OSError,TypeError,ValueError):
        return {hand:"SCOPED_BINARY_UNAVAILABLE" for hand in candidates}
    diagnostics={}
    for hand in candidates:
        reason=reusable_player_scaled_scope_reason(
            scoped[hand],physical_o["oil_by_hand"][hand],profile=profile,
            binary_sha256=actual_binary_sha,game_build=game_build,revision=revision)
        diagnostics[hand]=reason
        if reason=="REUSE_VERIFIED_STATIC_SCOPE":
            bindings[hand].pop("requires_measurement")
            measured_hands.remove(hand)
    return diagnostics


def resolve_selected_oil_measurements(request,binary,revision,*,cache_only):
    """Original v297/v278 pair; Start may execute, plan/replay never may."""
    import v297_sealed_simc_oil_gear_delta as owner
    bindings={};calls=0
    for hand,source in sorted(request["hands"].items()):
        result=owner.measure_final_weapon(stage_root=request["stage_root"],
            profile=request["profile"],weapon=source["weapon"],oil=source["oil"],
            binary=binary,simc_revision=revision,game_build=request["game_build"],
            cache_only=cache_only)
        calls+=result["new_native_calls"]
        need(result["status"]=="SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY",
             "B8_SELECTED_OIL_NATIVE_PENDING:"+str(result.get("reason") or
                 result.get("native_log_excerpt") or result["status"])[:400])
        need(not cache_only or result["new_native_calls"]==0,
             "B8_SELECTED_OIL_REPLAY_MUST_NOT_EXECUTE")
        # Exclude attempt counts/log text from durable selected identity.
        bindings[hand]={k:result[k] for k in (
            "physical_oil_item_id","simc_input_token","selected_hand",
            "representative_weapon_id","target_ilevel","game_build",
            "simc_revision","binary_sha256","source_profile_sha256",
            "static_CHMV_vector_unadmitted","native_case_receipt_sha256")}
    return bindings,calls


def season_profile_source_only(*, profile, cfg, weapon_layout, user,
                               season_profile_inputs, season_build,
                               simc_revision, fillers=None,
                               signed_installed_E=None):
    """Season-neutral v098 profile composition from v216 numeric preview.

    This route reuses v108 J/F and v091 O serializers. It is purposely
    not executable: v216 source-only ratings and the pinned gear supplier
    cannot be promoted into the old v096/v094 runtime or Policy A.
    """
    need(type(season_profile_inputs) is dict and
         set(season_profile_inputs) in ({
             "schema","v216_numeric_preview","flask","oil_by_hand"},{
             "schema","v216_numeric_preview","flask","oil_by_hand",
             "oil_weapon_scope_source_only"})
         and season_profile_inputs["schema"]==
             "v098_internal_season_profile_inputs_v1",
         "SEASON_PROFILE_INPUT_SCHEMA_REQUIRED")
    v216=season_profile_inputs["v216_numeric_preview"]
    need(type(v216) is dict and v216.get("schema")==(
             "v216_zero_history_selected_v222_numeric_preview_v1")
         and v216.get("status")==(
             "SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED")
         and v216.get("numeric_preview_only") is True
         and v216.get("source_authenticated") is False
         and v216.get("environment_ready") is False
         and type(v216.get("calculation")) is dict,
         "SEASON_PROFILE_REQUIRES_UNADMITTED_V216_PREVIEW")
    # v634: the baseline v216 numeric G/J/F/O remains unchanged.
    # A later signed v212 installed E may add its SUM once to an auto
    # ilvl reference, or impose a fixed floor inside an authoritative
    # manual T. This numeric draft is still NOT an admission receipt.
    budget=dict(v216["calculation"])
    if signed_installed_E is not None:
        need(type(signed_installed_E) is dict and
             set(signed_installed_E)==set(scenario.STATS)
             and all(type(v) is int and 0<=v<=100000
                     for v in signed_installed_E.values()),
             "SEASON_SIGNED_INSTALLED_E_SOURCE_REQUIRED")
        extra=sum(signed_installed_E.values())
        budget["fixed_E"]=dict(signed_installed_E)
        budget["unenchanted_reference_B"]=budget["base_B"]
        if user["target"]["final_T"] is None:
            budget["base_B"]+=extra
            budget["final_T"]+=extra
    selected=v216.get("selected_physical_items")
    need(type(selected) is dict and type(user) is dict
         and type(season_build) is str
         and budget.get("game_build")==season_build
         and budget.get("simc_revision")==simc_revision
         and budget.get("target_ilevel")==user["target"]["ilevel"]
         and budget.get("numeric_preview_only") is True
         and budget.get("source_authentication_performed_here") is False
         and type(budget.get("J")) is int
         and type(budget.get("F")) is int,
         "SEASON_PROFILE_GEAR_BUILD_OR_BUDGET_DRIFT")
    flask=season_profile_inputs["flask"]
    need(type(flask) is dict and
         set(flask)=={"physical_item_id","simc_input_token",
                      "static_CHMV_vector"}
         and flask.get("physical_item_id")==selected.get("flask_item_id"),
         "SEASON_PROFILE_FLASK_ITEM_ID_DRIFT")
    # v096/v094 require the exact per-stat F vector, not just scalar F.
    # Reuse original v278 Native baseline/active static CHMV observations.
    native_flask_vector=scenario.vector(
        flask["static_CHMV_vector"],"SEASON_SELECTED_FLASK_NATIVE_F")
    need(sum(native_flask_vector.values())==budget["F"],
         "SEASON_PROFILE_FLASK_NATIVE_VECTOR_SUM_DRIFT")
    by_hand=season_profile_inputs["oil_by_hand"]
    need(type(by_hand) is dict
         and type(selected.get("oil_item_ids_by_hand")) is dict
         and set(by_hand)==set(selected["oil_item_ids_by_hand"])
         and sorted(by_hand)==sorted(user["oil_hands"])
         and all(type(row) is dict and
                 row.get("physical_item_id")==
                     selected["oil_item_ids_by_hand"][hand]
                 for hand,row in by_hand.items()),
         "SEASON_PROFILE_OIL_PHYSICAL_ITEMS_OR_HANDS_DRIFT")
    if user["target"]["final_T"] is not None:
        need(budget.get("final_T")==user["target"]["final_T"]
             and budget.get("manual_final_T_authoritative") is True,
             "SEASON_PROFILE_MANUAL_FINAL_T_DRIFT")
    else:
        need(budget.get("manual_final_T_authoritative") is False,
             "SEASON_PROFILE_AUTO_TARGET_DRIFT")
    fixed_o=budget.get("fixed_O")
    need(type(fixed_o) is dict and
         type(budget.get("base_B")) is int
         and type(budget.get("final_T")) is int
         and budget["base_B"]+sum(fixed_o.values())==
             budget["final_T"],
         "SEASON_PROFILE_B_PLUS_O_DRIFT")
    consumed=consumer.season_static_consumables_source_only(
        profile,cfg,gem_budget_J=budget["J"],
        flask_budget_F=budget["F"],
        flask_item_id=flask["physical_item_id"],
        flask_simc_token=flask["simc_input_token"])
    configured=oil_mod.configure(
        consumed["profile"],consumed["scenario"],
        weapon_layout,user["oil_hands"],
        season_oil_by_hand={
            hand:{"physical_item_id":row["physical_item_id"],
                  "simc_input_token":row["simc_input_token"],
                  "static_CHMV_vector":row["static_CHMV_vector"]}
            for hand,row in by_hand.items()})
    need(configured["declared_O"]==fixed_o
         and configured["scenario"]["consumables"]["gem_budget_J"]==
             budget["J"]
         and configured["scenario"]["consumables"]["flask_budget_F"]==
             budget["F"]
         and configured["applied_hands"]==[
             hand for hand in ("main_hand","off_hand") if hand in by_hand],
         "SEASON_PROFILE_FIXED_J_F_O_OR_SERIALIZATION_DRIFT")
    # v061's legacy "T" is officially the free B and explicitly EXCLUDES
    # external O. Bind original v222 B as a typed manual_total regardless of
    # whether the user selected an automatic ilevel target or manual final T.
    # This is a scenario draft ONLY: no v089 old-season 79x2 reference and
    # no new session/Native/cache are permitted from unadmitted source data.
    typed=copy.deepcopy(configured["scenario"])
    typed["target"]={
        "mode":"manual_total","ilevel":budget["target_ilevel"],
        "manual_total":budget["base_B"],
        "manual_total_scope":scenario.MANUAL_TOTAL_SCOPE}
    typed_plan=scenario.normalize(typed)
    need(typed_plan["budget"]["T"]==budget["base_B"]
         and typed_plan["budget"]["J"]==budget["J"]
         and typed_plan["budget"]["F"]==budget["F"]
         and typed_plan["budget"]["external_temporary_rating"]==fixed_o
         and typed_plan["scenario"]["source"]["profile_sha256"]==
             configured["profile_sha256"]
         and typed_plan["scenario"]["equipment"]==
             scenario.normalize(configured["scenario"])["scenario"]["equipment"],
         "SEASON_PROFILE_TYPED_BASE_B_OR_SOURCE_DRIFT")
    # Existing v222 E ownership: derived user B contains ONLY a
    # separately proven increment from the unenchanted reference.
    positive_E=(dict(signed_installed_E)
                if signed_installed_E is not None else
                positive_enchant.check_choice(user[SEASON_ENCHANT_FIELD])[1]
                if user.get(SEASON_ENCHANT_FIELD) in
                   positive_enchant.CHOICES and
                   _historical_exact_enchant_user_scope(
                       user,game_build=season_build,
                       revision=simc_revision) else None)
    if positive_E is not None:
        user_T=user["target"]["final_T"]
        if signed_installed_E is not None:
            need(budget.get("fixed_E")==positive_E and
                 budget.get("unenchanted_reference_B") is not None and
                 budget["base_B"]==(
                     budget["unenchanted_reference_B"]+
                     sum(positive_E.values()) if user_T is None
                     else user_T-sum(fixed_o.values())) and
                 budget["final_T"]==budget["base_B"]+
                     sum(fixed_o.values()),
                 "FRESH_SIGNED_MULTI_E_BUDGET_NOT_PROJECTED")
        else:
            expected_B=(3107+sum(positive_E.values()) if user_T is None
                        else user_T-sum(fixed_o.values()))
            need(budget.get("fixed_E")==positive_E and
                 budget.get("reference_B")==3107+sum(positive_E.values()) and
                 budget.get("base_B")==expected_B and
                 budget.get("final_T")==expected_B+sum(fixed_o.values()) and
                 budget.get("manual_final_T_authoritative")==(
                     user_T is not None),
                 "FRESH_USER_POSITIVE_E_SOURCE_BUDGET_NOT_PROJECTED")
    # Reuse the actual v062 static-L budget and v065 feasibility floors
    # with the typed B and exact F/O vectors. This is the same deterministic
    # seed planning policy the existing runnable v098/v096 path uses; a
    # source-only plan is NEVER a Native or Policy A authorization.
    seed_plan=None
    if fillers is not None:
        need(type(fillers) is list,
             "SEASON_PROFILE_EXACT_FILLERS_REQUIRED")
        compiled=static_budget.compile_static_budget(
            typed_plan,fillers,cache_mod.empty_cache())
        joint_mode=entry.JOINT_FIELD in user
        feasible=(compiled if joint_mode else scheduler.budget_with_fixed_components(
            typed_plan,compiled,native_flask_vector,fixed_o,
            **({"fixed_enchant_E":positive_E}
               if positive_E is not None else {})))
        planned_B,lower,upper=scheduler.bounds(typed_plan,feasible)
        need(planned_B==budget["base_B"],
             "SEASON_PROFILE_ADAPTIVE_BASE_B_DRIFT")
        seeds=[] if joint_mode else initial_seeds(planned_B,lower,upper)
        seed_plan={
            "schema":"v098_v065_unadmitted_seed_plan_v1",
            "status":"EXISTING_ADAPTIVE_SEEDS_SOURCE_ONLY",
            "seed_targets_B":seeds,
            "base_B":planned_B,
            "lower_B":dict(zip(scenario.STATS,lower)),
            "upper_B":dict(zip(scenario.STATS,upper)),
            "source_profile_sha256":configured["profile_sha256"],
            "scenario_digest":typed_plan["scenario_digest"],
            "runtime_native_authorized":False}
    typed_input={
        "schema":"v098_unadmitted_v096_typed_input_v1",
        "scenario":typed_plan["scenario"],
        "scenario_digest":typed_plan["scenario_digest"],
        "base_B":budget["base_B"],"final_T":budget["final_T"],
        "fixed_O":dict(fixed_o),"flask_F":dict(native_flask_vector),
        "source_profile_sha256":configured["profile_sha256"],
        "adaptive_seed_plan_unadmitted":seed_plan,
        "source_status":"UNADMITTED_NUMERIC_PREVIEW_ONLY",
        "runtime_manifest_created":False,
        "native_execution_authorized":False}
    return {
        "schema":"v098_source_only_season_profile_plan_v1",
        "status":"SEASON_PROFILE_COMPOSED_NOT_ADMITTED_NO_NATIVE",
        "profile_simc":configured["profile"],
        "scenario":configured["scenario"],
        "source_profile_sha256":configured["profile_sha256"],
        "v096_typed_input_unadmitted":typed_input,
        "budget_preview_unadmitted":budget,
        "same_season_build":season_build,
        "official_B_T_formula":"B=G+J+F;T=B+O",
        "user_does_not_choose_all_gear":True,
        "source_data_never_promoted_to_runtime":True,
        "source_authentication_performed_here":False,
        "policy_A_options_registered":False,
        "environment_ready":False,"user_session_created":False,
        "adaptive_v094_started":False,
        "new_native_calls":0,"network_calls":0}



def _bind_external_rating_policy(manifest,folder,*,current_product):
    """New current session policy is separate from profile name formatting.

    Existing manifests, including unmarked V1112 canonical and older alias
    inputs, are reconstructed unchanged. A partial old write without a
    manifest retains the historical interpretation. The existing exact-byte
    checks are still the authority for replay, not this marker.
    """
    if not current_product:
        return
    prior=folder/"manifest.json"
    if prior.is_file():
        old=json.loads(prior.read_text(encoding="utf8"))
        if entry.EXTERNAL_R_FIELD not in old:
            return
    elif (folder/"profile.simc").is_file():
        return
    manifest[entry.EXTERNAL_R_FIELD]=oil_mod.EXTERNAL_R_POLICY


def _materialize_admitted_season_v096(*, source_only,season_profile_inputs,
                                     season_environment_receipt_path,folder,
                                     binary,revision,static_cache_path,
                                     weapon_layout,fillers,user,ilevel,rows,key,
                                     fresh_installed_environment_path=None,
                                     original_v191_link=None,
                                     exploration_policy=None,
                                     selected_installed_E0=None,
                                     current_product=False):
    """Reuse the ORIGINAL v096 manifest+durable v094 route for an admitted season.

    A non-admitted v216 numeric draft can never reach this writer. The
    existing v216/v223 receipt and original v096's own source checks remain
    authoritative. No new season quality, proc or item-effect certification.
    """
    need(type(source_only) is dict and
         source_only.get("status")==(
             "SEASON_PROFILE_COMPOSED_NOT_ADMITTED_NO_NATIVE")
         and type(source_only.get("v096_typed_input_unadmitted")) is dict
         and (static_cache_path is None or
              (fresh_installed_environment_path is not None and
               not user["special_items"] and not user["embellishments"])),
         "SEASON_WRITER_PLAIN_SOURCE_ONLY_PROFILE_REQUIRED")
    draft=source_only["v096_typed_input_unadmitted"]
    seed=draft.get("adaptive_seed_plan_unadmitted")
    need(type(seed) is dict and seed.get("schema")==(
             "v098_v065_unadmitted_seed_plan_v1")
         and seed.get("runtime_native_authorized") is False
         and len(seed.get("seed_targets_B",[]))==(0 if entry.JOINT_FIELD in user else 2),
         "SEASON_WRITER_ORIGINAL_SEED_PLAN_REQUIRED")
    receipt_path=pathlib.Path(
        fresh_installed_environment_path if
        fresh_installed_environment_path is not None else
        season_environment_receipt_path).resolve()
    need(receipt_path.is_file() and not receipt_path.is_symlink(),
         "SEASON_WRITER_INSTALLED_RECEIPT_REQUIRED")
    if fresh_installed_environment_path is None:
        import v216_environment_build_coordinator as existing_environment
        original_receipt=existing_environment.read_receipt(receipt_path)
        source_sha=original_receipt["receipt_sha256"]
        manifest_source={
            "schema":entry.SEASON_SCHEMA,
            "environment_receipt_path":str(receipt_path),
            "environment_receipt_sha256":source_sha,
            "oil_by_hand":copy.deepcopy(
                season_profile_inputs["oil_by_hand"])}
        source=entry._admitted_season_source(
            manifest_path=folder/"manifest.json",season=manifest_source,
            revision=revision,user_scenario=draft["scenario"],
            flask_F=draft["flask_F"],oil_hands=user["oil_hands"])
        source_field=entry.SEASON_FIELD
    else:
        import v212_environment_manifest as installed_manifest
        doc,_=installed_manifest.read_json(receipt_path)
        installed_manifest.verify_fresh_installed_environment(doc)
        need(type(original_v191_link) is dict and
             original_v191_link.get("source_catalog_artifact_sha256")==
                 doc["source_catalog_artifact_sha256"] and
             original_v191_link.get("source_catalog_manifest_sha256")==
                 doc["source_catalog_manifest_sha256"] and
             doc["target_ilevel"]==ilevel,
             "FRESH_SEASON_V191_GEAR_TIER_AND_INSTALLED_CATALOG_DRIFT")
        source_sha=doc["manifest_sha256"]
        manifest_source={
            "schema":entry.FRESH_SEASON_SCHEMA,
            "installed_environment_path":str(receipt_path),
            "installed_manifest_sha256":source_sha,
            "oil_by_hand":copy.deepcopy(
                season_profile_inputs["oil_by_hand"]),
            **({"user_final_T":user["target"]["final_T"]}
               if user["target"]["final_T"] is not None else {}),
            **({"verified_user_positive_E_enchant_id":
                   user[SEASON_ENCHANT_FIELD]["finger1"]}
               if selected_installed_E0 is None and
                  user.get(SEASON_ENCHANT_FIELD) in
                  positive_enchant.CHOICES else {}),
            **({"selected_user_installed_E0":{
                   "identity_sha256":
                       selected_installed_E0["selected_identity_sha256"],
                   "slot":selected_installed_E0[
                       "selected_identity"]["selected_slot"],
                   "item_id":selected_installed_E0[
                       "selected_identity"]["selected_item_id"],
                   "enchant_id":selected_installed_E0[
                       "selected_identity"]["selected_enchant_id"]}}
               if type(selected_installed_E0) is dict else {}),
            **({"selected_user_installed_E0_multi":[{
                   "identity_sha256":proof["selected_identity_sha256"],
                   "slot":proof["selected_identity"]["selected_slot"],
                   "item_id":proof["selected_identity"]["selected_item_id"],
                   "enchant_id":proof["selected_identity"]["selected_enchant_id"]}
                   for proof in selected_installed_E0]}
               if type(selected_installed_E0) is list else {})}
        source=entry._admitted_fresh_season_source(
            manifest_path=folder/"manifest.json",season=manifest_source,
            revision=revision,user_scenario=draft["scenario"],
            flask_F=draft["flask_F"],oil_hands=user["oil_hands"],
            profile=source_only["profile_simc"])
        source_field=entry.FRESH_SEASON_FIELD
    # Original v096 source and all v217/v212 seals are checked before
    # writing mutable user session files or planning Native execution.
    approved=source["season_budget"]
    draft_budget=source_only["budget_preview_unadmitted"]
    need(all(draft_budget.get(k)==approved.get(k)
             for k in ("game_build","simc_revision",
                       "source_catalog_manifest_sha256",
                       "source_catalog_artifact_sha256",
                       "target_ilevel","base_B","final_T",
                       "J","F","fixed_O"))
         and draft["base_B"]==approved["base_B"]
         and draft["final_T"]==approved["final_T"]
         and draft["fixed_O"]==approved["fixed_O"]
         and source_only["same_season_build"]==
             approved["game_build"]
         and draft["source_profile_sha256"]==
             source_only["source_profile_sha256"]
         and seed["base_B"]==draft["base_B"],
         "SEASON_WRITER_V216_V098_SOURCE_ACCOUNTING_DRIFT")
    manifest={"schema":entry.SCHEMA,
              "profile_simc":"profile.simc",
              "scenario_json":"scenario.json",
              "fillers_json":"fillers.json",
              "static_cache_json":(str(pathlib.Path(static_cache_path).resolve())
                                   if static_cache_path is not None else None),
              "weapon_layout":weapon_layout,
              "oil_hands":user["oil_hands"],
              "flask_F":draft["flask_F"],
              "seed_targets_B":seed["seed_targets_B"],
              "native_binary":str(binary),
              "native_revision":revision,
              "output_dir":"simc_results",
              "scouts":1,"material_scouts":1,
              "native_limit":6,"step":100,
              "cancel_file":"CANCEL",
              source_field:manifest_source,
              **({entry.JOINT_FIELD:copy.deepcopy(user[entry.JOINT_FIELD])}
                 if entry.JOINT_FIELD in user else {}),
              **({entry.NONCHMV_ENCHANT_FIELD:
                       dict(user[SEASON_ENCHANT_FIELD])}
                 if fresh_installed_environment_path is not None and
                    SEASON_ENCHANT_FIELD in user else {}),
              **({entry.EXPLORATION_FIELD:exploration_policy}
                 if exploration_policy is not None else {})}
    _bind_external_rating_policy(manifest,folder,current_product=current_product)
    files={
        "profile.simc":source_only["profile_simc"],
        "scenario.json":canonical(draft["scenario"])+"\n",
        "fillers.json":canonical(fillers)+"\n",
        "manifest.json":canonical(manifest)+"\n"}
    # Precheck ALL existing bytes before writing any new file. The original
    # V094_SESSION_IDENTITY is never replaced, even if B/T happen to match.
    for name,content in files.items():
        dest=folder/name
        need(not dest.is_symlink() and
             (not dest.exists() or
              dest.is_file() and dest.read_bytes()==content.encode("utf8")),
             "SEASON_WRITER_EXISTING_SESSION_SOURCE_CHANGED:"+name)
    for name,content in files.items():
        put_once(folder/name,content)
    plan=entry.run_manifest(folder/"manifest.json",plan_only=True)
    need(plan.get("budget_source")==(
             "ADMITTED_FRESH_SEASON_GJFO_V212_V217" if
             fresh_installed_environment_path is not None else
             "ADMITTED_SEASON_GJFO_V216_V223")
         and plan["base_B"]==draft["base_B"]
         and plan["final_T"]==draft["final_T"]
         and plan["fixed_O"]==draft["fixed_O"]
         and plan.get("season_source_receipt_sha256")==
             source_sha
         and plan["item_slots"]==len(rows),
         "SEASON_WRITER_V096_ORIGINAL_PLAN_DRIFT")
    return {
        "schema":SCHEMA,
        "status":"READY_SOURCE_BOUND_SEASON_MANIFEST_ZERO_NATIVE",
        "generated_manifest":str(folder/"manifest.json"),
        "output_dir":str(folder/"simc_results"),
        "plan":plan,
        "season_environment_receipt_sha256":source_sha,
        **({"original_v191_gear_tier_source_unadmitted":original_v191_link}
           if original_v191_link is not None else {}),
        "user_does_not_supply_full_gear_or_simc_profile":True,
        "season_source_not_full_policy_A_option_coverage":True,
        "fresh_v212_installed_proof_reused":
            fresh_installed_environment_path is not None,
        "existing_v096_v094_execution_reused":True,
        "native_calls":0,
        "source_authentication_created_here":False}


def _assert_season_gem_tokens_unchanged_by_selected_equipment(expected,
                                                             rows, need):
    """Reject user equipment gem overrides after the v216/J snapshot.

    User-crafted and special replacements may inherit the same gem_id, but
    cannot silently change a source-verified J layout after preflight.
    Physical socket *eligibility* remains a separate B10 source requirement.
    """
    actual={slot:row["options"].get("gem_id","")
            for slot,row in rows.items()
            if slot not in ("trinket1","trinket2")}
    need(type(expected) is dict and
         set(expected)==set(actual) and
         all(type(value) is str and actual[slot]==value
             for slot,value in expected.items()),
         "SEASON_V271_USER_EQUIPMENT_GEM_IDS_CHANGED_AFTER_J")


def _assert_season_extra_socket_items_unchanged_by_selected_equipment(
        expected, rows, need):
    """Preserve the physical item IDs owning a selected 5+ socket J plan.

    v446 checks only gem_id. A selected replacement can retain all gem_id
    tokens yet no longer have the original intrinsic/bonus sockets. Until
    independent same-build proof of that replacement is consumed, J cannot
    transfer from the v232 representative item to a different item_id.
    The established four-ordinary BASE remains a separate compatibility
    path, and trinkets are never socket budget owners here.
    """
    need(type(expected) is dict and bool(expected) and
         all(type(slot) is str and type(item_id) is int and item_id>0
             and slot not in ("trinket1","trinket2")
             for slot,item_id in expected.items()) and
         all(slot in rows and type(rows[slot].get("item_id")) is int
             and rows[slot]["item_id"]==item_id
             for slot,item_id in expected.items()),
         "SEASON_V271_USER_EQUIPMENT_SOCKET_ITEM_CHANGED_AFTER_J")


def _selected_context_free_effect_socket_proofs(*,user,rows,gear,refresh_rows):
    """Project only authenticated v167 selected effect-only rows, not arbitrary user bonus IDs."""
    if gear is None or not user["special_items"]:return {}
    import v167_product_season_gear_adapter as product_gear
    ids={r["item_id"] for r in user["special_items"]}
    indexed={r["item_id"]:r for r in gear["items"] if r["item_id"] in ids}
    indexed.update({r["item_id"]:r for r in (refresh_rows or []) if r["item_id"] in ids})
    proofs={}
    for raw in user["special_items"]:
        slot,iid=raw["slot"],raw["item_id"]
        row=rows[slot]
        if row["item_id"]!=iid or "redirected_base_stats" in row["options"]:continue
        required=product_gear.required_effect_options(indexed.get(iid,{}))
        if required and row["options"].get("bonus_id")==required["bonus_id"]:
            proofs[slot]={"item_id":iid,"ilevel":row["ilevel"],
                          "bonus_id":int(required["bonus_id"])}
    return proofs


def _replan_selected_J_socket_layout(*,rows,baseline,plan,owners,gem_tokens,
                                     user,installed_path,source_consumer,
                                     source_recovery_consumer=None,
                                     effect_bonus_by_slot=None):
    """One production boundary between selected gear and final J/SimC input.

    No source lookup on unchanged owners. The original installed J and
    baseline remain immutable; callers still own exact G deltas and replay.
    """
    if (owners is None or baseline is None or source_consumer is None or
            not any(selected_budget._bare(baseline[s],cache_mod.SEASON)!=
                    selected_budget._bare(rows[s],cache_mod.SEASON)
                    for s in owners)):
        return rows,plan,None
    _assert_season_gem_tokens_unchanged_by_selected_equipment(
        gem_tokens,rows,need)
    import v271_user_socket_gem_layout as socket_layout
    install,_=installed_manifest.read_json(installed_path)
    installed_manifest.verify_fresh_installed_environment(install)
    scope=install.get("official_J_physical_socket_source")
    need(type(scope) is dict,"FINAL_SOCKET_INSTALLED_EXACT_J_SOURCE_REQUIRED")
    metadata,bonus_rows=source_consumer(rows,scope)
    selected_slots={r["slot"] for r in user["special_items"]+user["embellishments"]}
    candidates=bonus_rows
    attempts=[]
    recovery={"status":"NOT_ATTEMPTED"}
    for attempt in range(2):
        diagnostic={}
        try:
            final,layout=socket_layout.replan_final_equipment(
                rows=rows,baseline=baseline,plan=plan,scope=scope,metadata=metadata,
                bonus_rows=candidates,selected_slots=selected_slots,need=need,
                diagnostic=diagnostic,
                effect_bonus_by_slot=effect_bonus_by_slot)
            break
        except UserScenarioBlocked as exc:
            if str(exc)!="FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING":
                raise
            attempts.append(diagnostic)
            if attempt==0 and source_recovery_consumer is not None:
                # Only actual capacity failure warrants one sealed raw retry.
                outcome=source_recovery_consumer(rows,scope)
                if isinstance(outcome,tuple):
                    recovered,recovery=outcome
                else:
                    recovered=outcome
                    recovery={"status":"RAW_REPROJECTED" if recovered else "NO_RAW_CANDIDATES"}
                if recovered:
                    candidates={**bonus_rows,**recovered}
                    continue
            exc.socket_diagnostic={"schema":"final_socket_capacity_diagnostic_v1",
                "attempts":attempts,"recovery":recovery,
                "evidence_only_no_ready_authority":True}
            raise
    counts=layout["socket_counts"]
    return final,layout,{**layout,
        **({"effect_socket_composition_version":1,
            "source_effect_bonus_by_slot":{s:p for s,p in effect_bonus_by_slot.items()
                                          if s in counts}}
           if effect_bonus_by_slot else {}),
        "physical_item_ids_by_slot":{s:final[s]["item_id"] for s in counts},
        "ilevel_by_slot":{s:final[s]["ilevel"] for s in counts},
        "J":install["official_J"],
        "installed_manifest_sha256":install["manifest_sha256"]}


def _v232_final_socket_item_source_comparison(*, candidate, plan,
                                              rows, game_build, ilevel):
    """Classify each selected socket against the ORIGINAL source ItemID.

    The representative v232 item/socket counts are a source observation.
    The final USER item can have the same gem_id but different sockets.
    Never use this inspection to grant missing bonus sockets or J.
    """
    if plan is None:
        return None
    out={"schema":"v451_v232_final_user_socket_item_comparison_v1",
         "status":"ORIGINAL_V232_SOCKET_ITEM_SOURCE_PENDING",
         "original_same_build_source":False,
         "by_slot":{},"unverified_extra_by_slot":{},
         "user_changed_item_by_slot":{},
         "game_socket_legality_verified":False,
         "bonus_socket_application_verified":False,
         "J_approved_here":False,
         "new_native_calls":0,"network_calls":0}
    if type(candidate) is not dict:
        return out
    source_ids=candidate.get("selected_G_slot_ids")
    intrinsic=candidate.get(
        "selected_intrinsic_socket_count_by_slot_source_only")
    if (candidate.get("schema")!=
            "v232_simc_only_one_dps_representative_source_candidate_v1"
        or candidate.get("game_build")!=game_build
        or candidate.get("target_ilevel")!=ilevel
        or type(source_ids) is not dict or type(intrinsic) is not dict
        or set(source_ids)!=set(intrinsic)
        or not all(type(i) is int and i>0 for i in source_ids.values())
        or not all(type(n) is int and 0<=n<=3
                   for n in intrinsic.values())):
        return out
    requested=plan.get("socket_counts") if type(plan) is dict else None
    if (type(requested) is not dict or
            not set(requested).issubset(source_ids) or
            not all(type(n) is int and 0<=n<=16
                    for n in requested.values())):
        return out
    by_slot={}
    changes={}
    extras={}
    for slot in sorted(requested):
        count=requested[slot]
        original_id=source_ids[slot]
        current=rows.get(slot) if type(rows) is dict else None
        actual_id=(current.get("item_id") if type(current) is dict
                   else None)
        same=type(actual_id) is int and actual_id==original_id
        extra=(max(0,count-intrinsic[slot]) if same else None)
        if not same:
            changes[slot]={"v232_item_id":original_id,
                           "final_user_item_id":actual_id}
        if extra is not None and extra>0:
            extras[slot]=extra
        by_slot[slot]={
            "v232_item_id":original_id,
            "final_user_item_id":actual_id,
            "v232_intrinsic_count_source_only":intrinsic[slot],
            "declared_profile_socket_count":count,
            "item_id_unchanged_after_user_selection":same,
            "additional_socket_count_without_game_proof":extra,
            "status":("FINAL_USER_ITEM_SOCKET_SOURCE_UNVERIFIED"
                      if not same else
                      "DECLARED_ADDITIONAL_SOCKET_UNVERIFIED"
                      if extra else
                      "V232_INTRINSIC_COUNTS_ONLY")}
    return {**out,
            "status":"ORIGINAL_V232_V271_FINAL_USER_ITEMS_COMPARED_SOURCE_ONLY",
            "original_same_build_source":True,
            "by_slot":by_slot,
            "unverified_extra_by_slot":extras,
            "user_changed_item_by_slot":changes}


def _final_user_enchant_source_mask(*,user,rows,consumer):
    """Check final v098 gear against sealed same-build source, not approval."""
    if consumer is None:
        return None
    # Reuse the original physical source-mask comparison for EACH final item.
    choice=user.get(SEASON_ENCHANT_FIELD) if type(user) is dict else None
    if type(choice) is dict and len(choice)>1:
        need(2<=len(choice)<=len(SIGNED_E0_SINGLE_SLOTS) and
             set(choice)<=SIGNED_E0_SINGLE_SLOTS,
             "FRESH_MULTI_ENCHANT_ONLY_PHYSICAL_GEAR_SLOTS")
        if isinstance(consumer,_RequestSelectedEnchantSourceConsumer):
            consumer.prepare_final_rows(rows,choice)
        by_slot={}
        for slot in sorted(choice):
            single=dict(user)
            single[SEASON_ENCHANT_FIELD]={slot:choice[slot]}
            proof=_final_user_enchant_source_mask(
                user=single,rows=rows,consumer=consumer)
            need(proof["status"]==
                 "EXACT_SELECTED_ITEM_SOURCE_MASK_MATCH_UNADMITTED",
                 "FRESH_MULTI_E0_EACH_PHYSICAL_MASK_MUST_MATCH")
            by_slot[slot]=proof
        return {"status":"EXACT_MULTI_SLOT_SOURCE_MASK_MATCH_UNADMITTED",
                "by_slot":by_slot}
    need(type(user) is dict and type(rows) is dict and callable(consumer)
         and type(user.get(SEASON_ENCHANT_FIELD)) is dict and
         len(user[SEASON_ENCHANT_FIELD])==1,
         "FRESH_FINAL_USER_ENCHANT_SOURCE_SCOPE_REQUIRED")
    slot,eid=next(iter(user[SEASON_ENCHANT_FIELD].items()))
    item=rows.get(slot)
    need(type(slot) is str and type(eid) is int and eid>0
         and type(item) is dict and type(item.get("item_id")) is int
         and item["item_id"]>0,
         "FRESH_FINAL_USER_ENCHANT_PHYSICAL_ITEM_REQUIRED")
    source=consumer(slot,item["item_id"],eid)
    need(type(source) is dict and source.get("status") in (
             "SEALED_REPRESENTATIVE_ENCHANT_SCOPE_PENDING",
             "SOURCE_MASK_OR_HAND_NOT_MATCHED",
             "EXACT_SELECTED_ITEM_SOURCE_MASK_MATCH_UNADMITTED")
         and source.get("ui_selectable") is False
         and source.get("policy_A_product_input_verified") is False
         and source.get("native_calls")==0
         and source.get("network_calls")==0,
         "FRESH_FINAL_USER_ENCHANT_SOURCE_MUST_NOT_ADMIT")
    need(source["status"]!="SOURCE_MASK_OR_HAND_NOT_MATCHED",
         "FRESH_FINAL_USER_ENCHANT_SOURCE_MASK_AND_HAND_MISMATCH")
    if source["status"]=="EXACT_SELECTED_ITEM_SOURCE_MASK_MATCH_UNADMITTED":
        need(source.get("actual_user_item_from_v098_final_rows") is True
             and source.get("selected_representative_item_id")==item["item_id"]
             and source.get("selected_slot")==slot
             and source.get("enchant_id")==eid,
             "FRESH_FINAL_USER_ENCHANT_SOURCE_ITEM_OR_SLOT_DRIFT")
    # The old exact v528 Native-witnessed path owns quality/E and remains
    # intact when optional v583 source is missing; this adds no new choice.
    return source


def _historical_exact_enchant_user_scope(user, *,game_build=None,
                                         revision=None):
    """Preserve exact v528 scope, but never make its ID a global ban.

    A different user/spec or future season may select the SAME enchant ID
    through the signed v212 Policy A E0 path. This checks only the old
    bounded witness user input; no new effect/Native proof.
    """
    if (game_build is not None and game_build!=fresh_eagle.BUILD or
        revision is not None and revision!=fresh_eagle.REVISION):
        return False
    choice=user.get(SEASON_ENCHANT_FIELD)
    try:
        if choice==fresh_eagle.CHOICE:
            fresh_eagle.user_scope(user)
            return True
        if choice in positive_enchant.CHOICES:
            positive_enchant.user_scope(user)
            return True
    except (fresh_eagle.SourceBlocked,
            positive_enchant.PositiveEnchantBlocked):
        return False
    return False


def _selected_installed_E0_on_final_user_item(*,user,rows,mask,installed_path,
                                               installed_document=None):
    """Join existing signed v212 E0 to v101's ACTUAL final item, not a proc Gate.

    Exact v216 physical source-mask comparison is mandatory. The original
    v212 Policy A registration and existing CHMV owner certify only static
    E=0 and SimC ID/quality. Actual effects/APL/DPS remain SimC-owned.
    """
    need(type(user) is dict and
         type(user.get(SEASON_ENCHANT_FIELD)) is dict and
         len(user[SEASON_ENCHANT_FIELD])==1 and
         type(rows) is dict and type(mask) is dict and
         mask.get("status")=="EXACT_SELECTED_ITEM_SOURCE_MASK_MATCH_UNADMITTED"
         and mask.get("actual_user_item_from_v098_final_rows") is True
         and isinstance(installed_path,(str,pathlib.Path)),
         "FRESH_USER_E0_FINAL_ITEM_PHYSICAL_SOURCE_REQUIRED")
    slot,eid=next(iter(user[SEASON_ENCHANT_FIELD].items()))
    need(slot in SIGNED_E0_SINGLE_SLOTS and
         type(eid) is int and eid>0 and
         type(rows.get(slot)) is dict and
         type(rows[slot].get("item_id")) is int and
         rows[slot]["item_id"]>0 and
         mask.get("selected_slot")==slot and
         mask.get("enchant_id")==eid and
         mask.get("selected_representative_item_id")==rows[slot]["item_id"],
         "FRESH_USER_E0_FINAL_SLOT_ITEM_ENCHANT_MISMATCH")
    path=pathlib.Path(installed_path).resolve()
    need(path.is_file() and not path.is_symlink(),
         "FRESH_USER_E0_INSTALLED_V212_FILE_REQUIRED")
    # A multi-slot session reads the SAME immutable v212 once. The original
    # preview still verifies its seal and exact per-slot ID before admission.
    if installed_document is None:
        doc,_=installed_manifest.read_json(path)
    else:
        need(type(installed_document) is dict,
             "FRESH_MULTI_E0_INSTALLED_DOCUMENT_REQUIRED")
        doc=installed_document
    result=installed_manifest.preview_installed_selected_enchant_budget(
        document=doc,slot=slot,item_id=rows[slot]["item_id"],
        enchant_id=eid,manual_final_T=user["target"]["final_T"],
        installed_path=path)
    need(result["selected_identity"]["installed_manifest_sha256"]==
             doc["manifest_sha256"] and
         doc["target_ilevel"]==user["target"]["ilevel"] and
         result["base_B"]>=result["J"]+result["F"]+
             sum(result["fixed_L"].values()) and
         type(rows[slot].get("options")) is dict and
         not set(rows[slot]["options"]).intersection(
             {"enchant","enchant_id"}),
         "FRESH_USER_E0_BUDGET_OR_EXISTING_ENCHANT_CONFLICT")
    rows[slot]["options"]["enchant_id"]=str(eid)
    return result

def _selected_installed_E0_multi_on_final_user_items(*,user,rows,mask,
                                                      installed_path):
    """Reuse signed E0 proof on each distinct actual gear slot."""
    choices=user.get(SEASON_ENCHANT_FIELD)
    need(type(choices) is dict and
         2<=len(choices)<=len(SIGNED_E0_SINGLE_SLOTS) and
         set(choices)<=SIGNED_E0_SINGLE_SLOTS and
         type(mask) is dict and
         mask.get("status")=="EXACT_MULTI_SLOT_SOURCE_MASK_MATCH_UNADMITTED"
         and set(mask.get("by_slot",{}))==set(choices),
         "FRESH_MULTI_E0_ALL_FINAL_ITEM_MASKS_REQUIRED")
    # The previous loop performed one identical v212 JSON read PER slot.
    # Read once, then retain v212.preview's per-item sealed validation.
    source=pathlib.Path(installed_path).resolve()
    need(source.is_file() and not source.is_symlink(),
         "FRESH_MULTI_E0_INSTALLED_V212_FILE_REQUIRED")
    document,_=installed_manifest.read_json(source)
    installed_manifest.verify_fresh_installed_environment(document)
    selected=[]
    for slot in sorted(choices):
        single=dict(user)
        single[SEASON_ENCHANT_FIELD]={slot:choices[slot]}
        result=_selected_installed_E0_on_final_user_item(
            user=single,rows=rows,mask=mask["by_slot"][slot],
            installed_path=source,installed_document=document)
        need(type(result["fixed_E"]) is dict and
             set(result["fixed_E"])==set(scenario.STATS),
             "FRESH_MULTI_SIGNED_E_VECTOR_REQUIRED")
        selected.append(result)
    # Repeating an ID is valid on distinct slots, e.g. both rings.
    # Physical slot keys remain unique and independently attested.
    return selected


def _bind_joint_selected_enchants(*,user,rows,mask,installed_path):
    """Bind current installed registrations to actual final items once.

    The v212 auto reference proof supplies E provenance, NOT the selected
    user's total. v432 owns joint G/L/E/O and manual T calculation.
    """
    choices=user[SEASON_ENCHANT_FIELD]
    proofs=(mask.get("by_slot") if len(choices)>1 and type(mask) is dict
            else {next(iter(choices)):mask})
    need(type(proofs) is dict and set(proofs)==set(choices),
         "B8_JOINT_ENCHANT_FINAL_MASKS_REQUIRED")
    selected=[]
    for slot,eid in sorted(choices.items()):
        row=rows.get(slot)
        witness=proofs[slot]
        need(type(row) is dict and type(witness) is dict and
             witness.get("status")=="EXACT_SELECTED_ITEM_SOURCE_MASK_MATCH_UNADMITTED"
             and witness.get("actual_user_item_from_v098_final_rows") is True
             and witness.get("selected_slot")==slot
             and witness.get("selected_representative_item_id")==row["item_id"]
             and witness.get("enchant_id")==eid
             and not set(row["options"]).intersection({"enchant","enchant_id"}),
             "B8_JOINT_ENCHANT_FINAL_MASK_OR_EXISTING_ENCHANT_CONFLICT")
        selected.append({"slot":slot,"item_id":row["item_id"],"enchant_id":eid})
    path=pathlib.Path(installed_path).resolve()
    need(path.is_file() and not path.is_symlink(),
         "B8_JOINT_ENCHANT_INSTALLED_SOURCE_REQUIRED")
    doc,_=installed_manifest.read_json(path)
    need(doc["target_ilevel"]==user["target"]["ilevel"],
         "B8_JOINT_ENCHANT_INSTALLED_LEVEL_DRIFT")
    proof=installed_manifest.preview_installed_selected_enchants_budget(
        document=doc,selected=selected,installed_path=path)
    for item in selected:
        rows[item["slot"]]["options"]["enchant_id"]=str(item["enchant_id"])
    return proof


def build(user,folder,binary,revision,static_cache_path=None,
          imported_profile_text=None,*,ordinary_variant=None,pure_stage=False,
          independent_334=False,independent_target_level=False,
          source_first_stage=False,current_season_product=False,
          static_special_probe_only=False,source_catalog_path=None,
          plain_trinket_probe_only=False,
          season_profile_inputs=None,season_environment_receipt_path=None,
          season_source_bundle=None,season_original_source_paths=None,
          season_socket_plan=None,fresh_installed_environment_path=None,
          season_physical_one_spec_candidate=None,
          season_selected_static_cache_path=None,
          exploration_policy=None,
          selected_user_enchant_source_consumer=None,
          selected_refresh_rows=None,selected_refresh_binding=None,
          final_socket_source_consumer=None,
          final_socket_source_recovery_consumer=None,
          allow_effect_socket_composition=False,
          _selected_cache_consumer=None):
    """Return an already validated internal manifest and v096 plan; no Native."""
    base_accepted=(FIELDS,FIELDS|{IMPORT_FIELD},FIELDS|{CONSUME_FIELD},
                   FIELDS|{IMPORT_FIELD,CONSUME_FIELD})
    # Existing Linux-pinned fixed-E pilot and one source-classified nonCHMV
    # user choice are separate; never combine them in one stage.
    accepted=(base_accepted+
              tuple(x|{ENCHANT_FIELD} for x in base_accepted)+
              tuple(x|{SEASON_ENCHANT_FIELD} for x in base_accepted))
    accepted=accepted+tuple(x|{RUNEFORGE_FIELD} for x in accepted)
    accepted=accepted+tuple(x|{STAT_CAP_FIELD} for x in accepted)
    accepted=accepted+tuple(x|{season_modules.FIELD} for x in accepted)
    accepted=accepted+tuple(x|{entry.JOINT_FIELD} for x in accepted)
    accepted=accepted+tuple(x|{entry.JOINT_SOURCE_FIELD} for x in accepted
                            if entry.JOINT_FIELD in x)
    accepted=accepted+tuple(x|{"weapon_form"} for x in accepted)
    need(type(user) is dict and set(user) in accepted
         and user.get("schema")==SCHEMA,"USER_SCENARIO_FIELDS")
    joint_mode=entry.JOINT_FIELD in user
    if joint_mode:
        need(current_season_product and fresh_installed_environment_path is not None and
             not pure_stage and user.get("combat",{}).get("research_cubic24") is True,
             "JOINT_USER_INSTALLED_CUBIC64_REQUIRED")
    module_choices=user.get(season_modules.FIELD,[])
    need(type(module_choices) is list and (not module_choices or (
         current_season_product and fresh_installed_environment_path is not None
         and season_source_bundle is not None and season_profile_inputs is not None)),
         "SEASON_MODULE_REQUIRES_EXACT_INSTALLED_PROFILE")
    if STAT_CAP_FIELD in user:
        need(type(user[STAT_CAP_FIELD]) is int and
             25<=user[STAT_CAP_FIELD]<=100,
             "MAX_SINGLE_STAT_PERCENT_25_TO_100")
    using_import=IMPORT_FIELD in user
    if using_import:
        need(type(user[IMPORT_FIELD]) is str and bool(user[IMPORT_FIELD].strip()),
             "SIMC_IMPORT_PATH_REQUIRED")
        need(user["character"] is None,"SIMC_IMPORT_AND_MANUAL_CHARACTER_AMBIGUOUS")
        ch=character_from_uploaded_simc(imported_profile_text)
    else:
        need(imported_profile_text is None,"UNREQUESTED_IMPORTED_PROFILE")
        ch=user["character"]
    need(type(ch) is dict and set(ch)=={"class","spec","race","talents"},
         "USER_CHARACTER_FIELDS")
    key=(ch["class"],ch["spec"])
    selected_weapon_form=user.get("weapon_form")
    if "weapon_form" in user:
        forms=pure.contracts.weapon_forms_for_spec(*key)
        need(type(selected_weapon_form) is str and selected_weapon_form in forms[1:]
             and current_season_product and not using_import
             and season_physical_one_spec_candidate is not None
             and fresh_installed_environment_path is not None,
             "ALTERNATE_WEAPON_FORM_REQUIRES_EXACT_INSTALLED_PROFILE")
        # Never let the older default-layout physical J proof fund an explicitly
        # different layout. This is the original v212 installed proof, not a UI flag.
        doc,_=installed_manifest.read_json(pathlib.Path(fresh_installed_environment_path))
        installed_manifest.verify_fresh_installed_environment(doc)
        scope=installed_manifest.installed_J_layout_scope(doc) or {}
        need(scope.get("representative_spec")==pure.contracts.representative_scope_key(
            *key,selected_weapon_form),
             "ALTERNATE_WEAPON_FORM_REQUIRES_EXACT_INSTALLED_SOCKET_SCOPE")
    tgt=user["target"]
    need(type(tgt) is dict and set(tgt)=={"ilevel","final_T"},
         "USER_TARGET_FIELDS")
    ilvl=tgt["ilevel"];final_T=tgt["final_T"]
    # Explicit v106 session identity selects the independently compiled 24-DPS
    # production route at ilvl 334 only. Historic v147/v145 probes remain
    # unpromoted and their unchanged pure_stage semantics are preserved.
    need(type(source_first_stage) is bool,"SOURCE_FIRST_STAGE_BOOL_REQUIRED")
    need(season_source_bundle is None or
         (season_profile_inputs is not None
          and current_season_product
          and type(season_source_bundle) is dict
          and set(season_source_bundle)=={
             "schema","gear","tier","budget","settings"}
          and season_source_bundle["schema"]==
             "v098_internal_season_source_bundle_v1"),
         "SEASON_SOURCE_BUNDLE_INTERNAL_PREVIEW_ONLY")
    need(season_original_source_paths is None or
         season_source_bundle is not None,
         "SEASON_V191_ORIGINALS_REQUIRE_SOURCE_BUNDLE")
    # v271 plan is an INTERNAL source-only preview, never a public
    # socket selector or runnable admission bypass.
    need(season_socket_plan is None or
         (type(season_socket_plan) is dict and
          season_source_bundle is not None and
          season_profile_inputs is not None and
          season_environment_receipt_path is None),
         "SEASON_V271_SOCKET_PLAN_SOURCE_ONLY_REQUIRED")
    # v216/v223 verifies previous-season installed source links; the
    # replaceable season bundle has not yet been joined to those exact
    # raw source bytes. A same build label is never sufficient for Native.
    need(season_source_bundle is None or
         season_environment_receipt_path is None,
         "SEASON_SOURCE_BUNDLE_ORIGINAL_GEAR_TIER_SHA_ADMISSION_PENDING")
    need(fresh_installed_environment_path is None or (
         season_source_bundle is not None and
         season_original_source_paths is not None and
         season_profile_inputs is not None and
         season_environment_receipt_path is None and
         current_season_product and (static_cache_path is None or
             (not user["special_items"] and not user["embellishments"] and
              not static_special_probe_only))),
         "FRESH_SEASON_INSTALLED_REQUIRES_ORIGINAL_SOURCE_LINKS")
    # Explicit DK runes in a newly constructed season must be selected from
    # the exact installed, SimC-pinned v212 rune registry. The historical
    # RUNE_IDS fallback remains for pre-v212 legacy sessions only; never use
    # it when the user requested a fresh/current-season product.
    if current_season_product and RUNEFORGE_FIELD in user:
        need(fresh_installed_environment_path is not None,
             "FRESH_DK_RUNEFORGE_SOURCE_NOT_INSTALLED")
    need(selected_user_enchant_source_consumer is None or
         (callable(selected_user_enchant_source_consumer)
          and fresh_installed_environment_path is not None
          and season_profile_inputs is not None
          and SEASON_ENCHANT_FIELD in user),
         "FRESH_FINAL_USER_ENCHANT_CONSUMER_INTERNAL_SELECTED_ONLY")
    # The ordinary reference G cannot fund Fury's dual-twohand automatic
    # B/T. Only a v216 source-owned Fury v277 Native G, bound into the
    # exact installed v212 and same spec physical candidate, may do that.
    # A user-authoritative manual final T remains independently supported.
    if (fresh_installed_environment_path is not None and
            key==("warrior","fury") and final_T is None):
        candidate=season_physical_one_spec_candidate
        target=pathlib.Path(fresh_installed_environment_path).resolve()
        need(type(candidate) is dict and
             candidate.get("character",{}).get("class")=="warrior" and
             candidate.get("character",{}).get("spec")=="fury" and
             candidate.get("character",{}).get("weapon_form")==
                 "dual_two_hand" and target.is_file() and
             not target.is_symlink(),
             "FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED")
        doc,_=installed_manifest.read_json(target)
        installed_manifest.verify_fresh_installed_environment(doc)
        need(doc.get("official_G_reference_track")=="fury_dual_2h"
             and doc.get("target_ilevel")==ilvl
             and type(doc.get("official_G_profile_receipt_sha256")) is str
             and type(season_profile_inputs) is dict
             and season_profile_inputs.get(
                 "v216_numeric_preview",{}).get(
                     "calculation",{}).get("reference_G")==doc["official_G"],
             "FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED")
    need(season_physical_one_spec_candidate is None or (
         fresh_installed_environment_path is not None and
         type(season_physical_one_spec_candidate) is dict and
         season_source_bundle is not None and
         season_original_source_paths is not None),
         "FRESH_V232_ONE_SPEC_ONLY_WITH_VERIFIED_INSTALLED_SOURCE")
    need(season_environment_receipt_path is None or
         (season_profile_inputs is not None
          and static_cache_path is None),
         "SEASON_WRITER_INTERNAL_SOURCE_AND_NO_STATIC_CACHE_REQUIRED")
    selected_season_items=bool(user["special_items"] or user["embellishments"])
    need(type(plain_trinket_probe_only) is bool and
         (not plain_trinket_probe_only or (static_special_probe_only and
          fresh_installed_environment_path is not None and not selected_season_items)),
         "PLAIN_TRINKET_PROBE_REQUIRES_INSTALLED_PLAIN_PROFILE")
    # Mixed physical levels need the installed G baseline + exact selected
    # delta owner. The legacy target-level reference must not silently absorb
    # an explicit different item level without that reconciliation.
    need(not any(row.get("ilevel",ilvl)!=ilvl for row in
                 user["special_items"]+user["embellishments"]) or
         (fresh_installed_environment_path is not None and
          (static_special_probe_only or season_selected_static_cache_path is not None)),
         "MIXED_SELECTED_ILEVEL_REQUIRES_INSTALLED_EXACT_G_DELTA")
    # B8 selected profile is intentionally NON-executable. Do not weaken
    # the ordinary v212/v096 user session or accept uninstalled v216 previews.
    need(season_selected_static_cache_path is None or (
         season_profile_inputs is not None and selected_season_items
         and fresh_installed_environment_path is not None
         and season_physical_one_spec_candidate is not None
         and season_original_source_paths is not None),
         "B8_SELECTED_INTERNAL_CACHE_ONLY_WITH_VERIFIED_V232_INSTALL")
    need(_selected_cache_consumer is None or
         (callable(_selected_cache_consumer) and
          season_selected_static_cache_path is not None and
          not static_special_probe_only),
         "B8_SELECTED_CACHE_CONSUMER_SCOPE")
    # Joint selections require exact installed final-item masks and signed
    # registration, never the historical single-item pilot.
    joint_selected_enchants=(season_profile_inputs is not None and
                             selected_season_items and SEASON_ENCHANT_FIELD in user)
    need(not joint_selected_enchants or (
         fresh_installed_environment_path is not None and
         selected_user_enchant_source_consumer is not None and
         (static_special_probe_only or season_selected_static_cache_path is not None)),
         "B8_JOINT_ENCHANT_REQUIRES_INSTALLED_FINAL_ITEM_SOURCE")
    need(season_profile_inputs is None or
         (type(season_profile_inputs) is dict and current_season_product
          and not source_first_stage and not pure_stage
          and (not static_special_probe_only or
               (fresh_installed_environment_path is not None and
                (selected_season_items or plain_trinket_probe_only) and
                season_selected_static_cache_path is None))
          and ENCHANT_FIELD not in user
          and (SEASON_ENCHANT_FIELD not in user or
               (fresh_installed_environment_path is not None
                and type(user[SEASON_ENCHANT_FIELD]) is dict
                and 1<=len(user[SEASON_ENCHANT_FIELD])<=len(
                    SIGNED_E0_SINGLE_SLOTS)
                and all(type(id_) is int and id_>0
                        for id_ in user[SEASON_ENCHANT_FIELD].values())
                and set(user[SEASON_ENCHANT_FIELD])<=
                    SIGNED_E0_SINGLE_SLOTS))
          and (not selected_season_items or static_special_probe_only or
               season_selected_static_cache_path is not None)),
         "SEASON_PROFILE_INTERNAL_SOURCE_ONLY_MODE_REQUIRED")
    # Search policy is an explicitly new session opt-in, never inherited from
    # an old sealed manifest or a source-only budget preview.
    need(exploration_policy is None or
         (exploration_policy=="axis_coverage_v1" and
          fresh_installed_environment_path is not None),
         "ADAPTIVE_EXPLORATION_REQUIRES_NEW_INSTALLED_SESSION")
    need(type(current_season_product) is bool,"CURRENT_SEASON_PRODUCT_BOOL_REQUIRED")
    # Separate opt-in product session: NO physical-proof-only stage seal.
    # v176 physically accepted all 26 source-first archetypes. Different
    # user-selected talents/trinkets are evaluated by actual SimC at runtime.
    need(not (current_season_product and source_first_stage),
         "SOURCE_FIRST_STAGE_AND_PRODUCT_ARE_EXCLUSIVE")
    need(not current_season_product or
         (not pure_stage and not independent_334 and
          not independent_target_level and ordinary_variant is None and
          type(ilvl) is int and
          (266<=ilvl<=344 or
           (fresh_installed_environment_path is not None and
            1<=ilvl<=1000)) and
          key in (set(ARCHETYPES)|PURE_PRODUCT_SPECS)),
         "CURRENT_SEASON_PRODUCT_SCOPE_TARGET_RANGE")
    # Developer-only v171+v168 representative equipment. Never activate in
    # ordinary web/v106 sessions or reuse existing v098 production receipts.
    need(not source_first_stage or
         (pure_stage and not independent_334 and
          not independent_target_level and ordinary_variant is None and
          ilvl==334),
         "SOURCE_FIRST_STAGE_ONLY_334_PURE_PLAN")
    need(type(independent_334) is bool,"INDEPENDENT_334_MODE_BOOL_REQUIRED")
    need(type(independent_target_level) is bool,
         "INDEPENDENT_TARGET_LEVEL_MODE_BOOL_REQUIRED")
    need(not (independent_334 and independent_target_level),
         "ONLY_ONE_INDEPENDENT_PROFILE_MODE")
    need(not independent_334 or
         (key in ARCHETYPES and ilvl==334 and ordinary_variant is None and
          not pure_stage),
         "INDEPENDENT_334_USER_SCOPE_NOT_SUPPORTED")
    need(not independent_target_level or
         (key in (set(ARCHETYPES)|PURE_PRODUCT_SPECS) and
          type(ilvl) is int and 266<=ilvl<=344 and ilvl!=334 and
          ordinary_variant is None and not pure_stage),
         "INDEPENDENT_NON334_USER_SCOPE_NOT_SUPPORTED")
    source_free=((key in PURE_PRODUCT_SPECS or independent_334 or
                  independent_target_level or current_season_product) and
                 "/".join(key) in pure.catalog()["specializations"])
    need(key in ARCHETYPES or source_free,
         "REPRESENTATIVE_ARCHETYPE_NOT_READY:"+"/".join(key))
    for name in ("race","talents"):
        scenario.text_token(ch[name],"USER_"+name.upper())
    # Only the exact installed new-season source may expand the historical
    # 266..344 reference range. v212/gear/tier/source SHA are checked by
    # the existing fresh writer before any runnable v096 manifest is sealed.
    need(type(ilvl) is int and
         (266<=ilvl<=344 or
          (current_season_product and
           fresh_installed_environment_path is not None and
           1<=ilvl<=1000)),
         "TARGET_ILVL_OUTSIDE_VERIFIED_REFERENCE")
    need(final_T is None or
         (type(final_T) is int and 1<=final_T<=100000),"MANUAL_FINAL_T_INVALID")
    combat=user["combat"]
    required_combat={"targets","duration_seconds","raid_buffs"}
    need(type(combat) is dict and required_combat<=set(combat)<=
         required_combat|{"power_infusion","vary_combat_length_pct","fixed_time","report_options","research_profileset_group_size","research_cubic24","research_parallel_workers"},
         "USER_COMBAT_FIELDS")
    need(type(combat["targets"]) is int and 1<=combat["targets"]<=40
         and type(combat["duration_seconds"]) is int
         and 1<=combat["duration_seconds"]<=3600
         and type(combat["raid_buffs"]) is bool
         and type(combat.get("power_infusion",False)) is bool,"USER_COMBAT_INVALID")
    power_infusion=combat.get("power_infusion",False)
    report_options=None
    if "report_options" in combat:
        try:
            report_options=scenario.checked_report_options(combat["report_options"])
        except scenario.ScenarioInvalid as exc:
            raise UserScenarioBlocked(str(exc)) from exc
    if "research_profileset_group_size" in combat:
        try:
            scenario.checked_research_group_size(combat["research_profileset_group_size"],report_options)
        except scenario.ScenarioInvalid as exc:
            raise UserScenarioBlocked(str(exc)) from exc
    if "research_cubic24" in combat:
        try:
            scenario.checked_cubic24(combat["research_cubic24"],combat.get("research_profileset_group_size"))
        except scenario.ScenarioInvalid as exc:
            raise UserScenarioBlocked(str(exc)) from exc
    if "research_parallel_workers" in combat:
        try:
            checked_parallel_workers(combat["research_parallel_workers"],
                combat.get("research_cubic24"),combat.get("research_profileset_group_size"))
        except scenario.ScenarioInvalid as exc:
            raise UserScenarioBlocked(str(exc)) from exc
    execution_combat={}
    if "vary_combat_length_pct" in combat or "fixed_time" in combat:
        variation=combat.get("vary_combat_length_pct",0)
        fixed=combat.get("fixed_time",True)
        need(type(variation) in (int,float) and 0<=variation<=100 and
             type(fixed) is bool,"USER_COMBAT_EXECUTION_SETTING_INVALID")
        execution_combat={"vary_combat_length_pct":variation,"fixed_time":fixed}
    # Keep the representative composer source contract unchanged. Apply the
    # explicit execution options to the final typed profile only.
    combat={k:combat[k] for k in required_combat}
    need(type(user["oil_hands"]) is list,"USER_OIL_HANDS_LIST")
    need(type(user["trinkets"]) is list and len(user["trinkets"])==2,
         "TWO_USER_TRINKETS_REQUIRED")
    need(type(user["special_items"]) is list and len(user["special_items"])<=8
         and type(user["embellishments"]) is list
         and len(user["embellishments"])<=2,"USER_SELECTED_GEAR_LISTS")
    if ENCHANT_FIELD in user:
        verified_enchant.reject_selected_L_overlap(user,need)
    folder=pathlib.Path(folder).resolve()
    binary=pathlib.Path(binary).resolve()
    need(binary.is_file(),"SIMC_BINARY_NOT_PRESENT")
    need(type(revision) is str and len(revision)>=7,"SIMC_REVISION_REQUIRED")
    linked_originals=(_v191_raw_gear_tier_link(
        season_source_bundle,season_original_source_paths,revision)
        if season_original_source_paths is not None else None)
    if selected_refresh_rows:
        need(linked_originals is not None and
             fresh_installed_environment_path is not None and
             type(selected_refresh_binding) is dict and
             selected_refresh_binding.get("selected_rows_sha256")==
                 hashlib.sha256(canonical(selected_refresh_rows).encode("utf8")).hexdigest(),
             "SELECTED_REFRESH_REQUIRES_ORIGINAL_INSTALLED_SOURCE")
        linked_originals["selected_refresh_binding"]=copy.deepcopy(selected_refresh_binding)
    else:
        need(selected_refresh_binding is None,"SELECTED_REFRESH_BINDING_WITHOUT_ROWS")
    # Source-independent P1 production specs compile from the season catalog.
    # Existing 24 source-backed default paths remain unchanged; explicit
    # pure_stage=True preserves the older v140 witness-only pilot contract.
    season_override=None
    profile_supplier_coverage=None
    if source_first_stage or current_season_product:
        if season_source_bundle is None:
            season_override=source_first.season_scope()
            actual_season_build=_profile_supplier_registry()["season_build"]
        else:
            season_override=(
                _verified_one_spec_G_profile_scope(
                    source_bundle=season_source_bundle,
                    candidate=season_physical_one_spec_candidate,
                    selected_key=key,target_ilevel=ilvl,
                    source_revision=season_profile_inputs[
                        "v216_numeric_preview"]["calculation"]["simc_revision"],
                    **({"selected_weapon_form":selected_weapon_form}
                       if selected_weapon_form is not None else {}))
                if season_physical_one_spec_candidate is not None else
                source_first.season_scope(
                    db=season_source_bundle["gear"],
                    tier=season_source_bundle["tier"],
                    settings=season_source_bundle["settings"],
                    budget=season_source_bundle["budget"]))
            actual_season_build=season_source_bundle["gear"]["season_build"]
            observed=season_profile_inputs["v216_numeric_preview"]
            candidate=observed.get("calculation")
            need(type(candidate) is dict
                 and candidate.get("game_build")==actual_season_build
                 and candidate.get("target_ilevel")==ilvl,
                 "SEASON_SOURCE_BUNDLE_V216_BUILD_OR_TARGET_DRIFT")
            # v222 is the single authority for season J/F arithmetic. A
            # replaceable profile/settings file cannot silently overwrite
            # source-observed rating, even in a non-executable preview.
            need(candidate.get("J")==season_source_bundle["budget"][
                     "ordinary_gem"]["total_J"] and
                 candidate.get("F")==season_source_bundle["budget"][
                     "flasks"]["total_F"],
                 "SEASON_SOURCE_BUNDLE_V222_J_F_RATING_DRIFT")
        if current_season_product:
            profile_supplier_coverage=_current_season_profile_supplier_coverage(
                season_override,"/".join(key),
                one_spec_only=season_physical_one_spec_candidate is not None,
                original_source_bundle=season_source_bundle)
            if season_source_bundle is not None:
                profile_supplier_coverage={
                    **profile_supplier_coverage,
                    "season_build":actual_season_build,
                    "season_catalog_source_only":True,
                    "native_evidence_not_promoted":True}
    verified_modules=[]
    if module_choices:
        # Scope comes from the installed source, not a browser build label.
        need(season_profile_inputs["v216_numeric_preview"]["calculation"]["simc_revision"]==revision,
             "SEASON_MODULE_SOURCE_REVISION_DRIFT")
        verified_modules=season_modules.verify_scope(module_choices,actual_season_build,revision)
    if pure_stage or source_free:
        need(ordinary_variant is None and
             (ilvl==334 or independent_target_level or current_season_product),
             "PURE_STAGE_TARGET_OR_VARIANT_NOT_READY")
        base_profile,cfg,rows,groups,weapon_layout,F,tier_data,fifth_data=(
            pure.v098_inputs(ch,user["trinkets"],target_ilevel=ilvl,
                             combat=combat,
                             level_preview=(independent_target_level or
                                            (current_season_product and
                                             ilvl!=season_override["target_ilevel"])),
                             season_override=season_override,
                             source_only_season_consumables=(
                                 season_profile_inputs is not None),
                             socket_plan=season_socket_plan,
                             **({"weapon_form":selected_weapon_form}
                                if selected_weapon_form is not None else {})))
    elif ordinary_variant is None:
        # Preserve the historical exact call shape and all default receipts.
        base_profile,cfg,rows,groups,weapon_layout,F=common.source_backed_gear(
            key,folder,ilvl,need)
    else:
        need(ordinary_variant in common.ORDINARY_VARIANTS,
             "REPRESENTATIVE_ORDINARY_VARIANT_NOT_PINNED")
        slot=common.ORDINARY_VARIANTS[ordinary_variant]["slot"]
        need(not any(r["slot"]==slot for r in
                     user["special_items"]+user["embellishments"]),
             "ORDINARY_VARIANT_CONFLICTS_WITH_USER_SELECTED_ITEM")
        base_profile,cfg,rows,groups,weapon_layout,F=common.source_backed_gear(
            key,folder,ilvl,need,ordinary_variant=ordinary_variant)
    if STAT_CAP_FIELD in user:
        # New product sessions use the explicit user cap on FINAL T.
        # The old per-stat B max_fraction template remains for sealed legacy
        # sessions only, and must not silently override a new 60% selection.
        # The user cap is separately bound into the scenario SHA and caches.
        cfg["constraints"]["max_single_stat_percent"]=user[STAT_CAP_FIELD]
        cfg["constraints"]["max_fraction"]={stat:1.0 for stat in scenario.STATS}
    if season_physical_one_spec_candidate is not None:
        # The tested G must correspond to exactly the representative item
        # IDs serialized into this user profile before adding two trinkets.
        observed={slot:rows[slot]["item_id"] for slot in
                  season_physical_one_spec_candidate["selected_G_slot_ids"]}
        need(observed==season_physical_one_spec_candidate[
                "selected_G_slot_ids"],
             "FRESH_V232_NATIVE_G_PHYSICAL_PROFILE_ITEMS_CHANGED")
    if season_socket_plan is not None:
        # Reuse v271's physical compositor above; compare the ACTUAL rows
        # with the original v216/v222 item-ID basis before any profile
        # serialization. Recoloring must never silently change J ownership.
        slot_counts=season_socket_plan["socket_counts"]
        actually_ordinary=[]
        actual_special=None
        for slot in sorted(slot_counts):
            need(slot in rows,"SEASON_V271_SOCKET_SLOT_NOT_IN_REPRESENTATIVE")
            value=rows[slot]["options"].get("gem_id","")
            tokens=[] if not value else value.split("/")
            need(len(tokens)==slot_counts[slot] and
                 all(part.isdigit() for part in tokens),
                 "SEASON_V271_PHYSICAL_SOCKET_COUNT_DRIFT")
            if slot==season_socket_plan["special_slot"]:
                actual_special=int(tokens[0])
                tokens=tokens[1:]
            actually_ordinary.extend(int(v) for v in tokens)
        need(actual_special==season_socket_plan["special_gem_id"] and
             actually_ordinary==season_socket_plan["ordinary_gem_ids"],
             "SEASON_V271_PHYSICAL_GEM_IDS_CHANGED_AFTER_J")
    # Freeze all nontrinket slot gem tokens, including empty slots, before
    # user equipment is applied. J is not recalculated from user item options.
    season_source_gem_tokens=(
        {slot:row["options"].get("gem_id","")
         for slot,row in rows.items()
         if slot not in ("trinket1","trinket2")}
        if season_socket_plan is not None else None)
    # A 5+ socket plan depends on the exact physical source item ID at
    # every gem-bearing slot, not gem tokens alone. Retain only small IDs,
    # not a new catalog or physical proof mechanism.
    season_extra_socket_item_ids=(
        {slot:rows[slot]["item_id"] for slot,n in
         season_socket_plan["socket_counts"].items() if n>0}
        if season_socket_plan is not None and
        (sum(season_socket_plan["socket_counts"].values())>4 or
         season_socket_plan["special_gem_id"] is not None)
        else None)
    original_selected_baseline_rows=(copy.deepcopy(rows)
        if (season_selected_static_cache_path is not None or
            (static_special_probe_only and not plain_trinket_probe_only and
             season_source_bundle is not None))
        else None)
    installed_embellishments=None
    if user["embellishments"] and fresh_installed_environment_path is not None:
        emb_install,_=installed_manifest.read_json(fresh_installed_environment_path)
        installed_manifest.verify_fresh_installed_environment(emb_install)
        import v848_embellishment_recipe_source as embellishment_source
        installed_embellishments=embellishment_source.effective_installed_options(
            fresh_installed_environment_path,emb_install)
    catalyst_loader=None
    if (current_season_product and season_source_bundle is not None and
            season_original_source_paths is not None and
            season_profile_inputs is not None):
        def catalyst_loader():
            from v991_selected_catalyst_source import installed_observations
            tier=season_source_bundle["tier"]
            calc=(season_profile_inputs.get("v216_numeric_preview") or {}).get("calculation") or {}
            return installed_observations(
                root=pathlib.Path(season_original_source_paths["catalog"]).resolve().parent.parent,
                tier=tier,build=tier.get("retail_build"),
                revision=calc.get("simc_revision"))
    if pure_stage or source_free:
        restored_tier_slots,catalyst_origin_rows=common.apply_user_equipment(
            key,rows,groups,user,ilvl,need,
            tier_override=tier_data,fifth_override=fifth_data,
            flexible_current_tier=current_season_product,
            season_source_gear=(season_source_bundle["gear"]
                                if season_source_bundle is not None else None),
            season_source_tier=(season_source_bundle["tier"]
                                if season_source_bundle is not None else None),
            **({"selected_refresh_rows":selected_refresh_rows}
               if selected_refresh_rows else {}),
            **({"installed_embellishments":installed_embellishments}
               if installed_embellishments is not None else {}),
            **({"catalyst_observation_loader":catalyst_loader}
               if catalyst_loader is not None else {}))
    else:
        restored_tier_slots,catalyst_origin_rows=common.apply_user_equipment(
            key,rows,groups,user,ilvl,need)
    # v101 already validated the selected rows and their source binding.
    # Only the installed current-request path opts into the new compositor.
    effect_socket_proofs=(_selected_context_free_effect_socket_proofs(
        user=user,rows=rows,gear=season_source_bundle["gear"],
        refresh_rows=selected_refresh_rows)
        if allow_effect_socket_composition and season_source_bundle is not None
        and final_socket_source_consumer is not None else {})
    rows,season_socket_plan,final_J_socket_layout=_replan_selected_J_socket_layout(
        rows=rows,baseline=original_selected_baseline_rows,
        plan=season_socket_plan,owners=season_extra_socket_item_ids,
        gem_tokens=season_source_gem_tokens,user=user,
        installed_path=fresh_installed_environment_path,
        source_consumer=final_socket_source_consumer,
        source_recovery_consumer=final_socket_source_recovery_consumer,
        effect_bonus_by_slot=effect_socket_proofs)
    if final_J_socket_layout is not None:
        # The final verified source layout, not the stale pre-overlay map.
        season_source_gem_tokens={
            s:r["options"].get("gem_id","") for s,r in rows.items()
            if not s.startswith("trinket")}
        season_extra_socket_item_ids=final_J_socket_layout["physical_item_ids_by_slot"]
    changed_oiled_hands=[]
    if original_selected_baseline_rows is not None:
        for hand in user["oil_hands"]:
            if hand in rows and selected_budget._bare(
                    original_selected_baseline_rows[hand],cache_mod.SEASON)!=selected_budget._bare(
                    rows[hand],cache_mod.SEASON):
                changed_oiled_hands.append(hand)
    final_direct_oil_binding=_assert_final_season_oil_weapon_scope(
        inputs=season_profile_inputs,rows=rows,
        gear=season_source_bundle["gear"] if season_source_bundle is not None else None,
        refreshed_rows=selected_refresh_rows,changed_hands=changed_oiled_hands)
    need(all(hand in final_direct_oil_binding for hand in changed_oiled_hands),
         "B8_SELECTED_WEAPON_OIL_APPLICABILITY_RECHECK_REQUIRED")
    measured_hands=[hand for hand in changed_oiled_hands
                    if final_direct_oil_binding[hand].get("requires_measurement")]
    actual_user_enchant_source=_final_user_enchant_source_mask(
        user=user,rows=rows,consumer=selected_user_enchant_source_consumer)
    if season_source_gem_tokens is not None:
        _assert_season_gem_tokens_unchanged_by_selected_equipment(
            season_source_gem_tokens,rows,need)
    if season_extra_socket_item_ids is not None:
        _assert_season_extra_socket_items_unchanged_by_selected_equipment(
            season_extra_socket_item_ids,rows,need)
    final_effect_socket_proofs=(final_J_socket_layout or {}).get(
        "source_effect_bonus_by_slot")
    if season_socket_plan is not None and (
            season_socket_plan.get("source_socket_bonus_by_slot") or final_effect_socket_proofs):
        import v271_user_socket_gem_layout as socket_layout
        socket_layout.apply_source_socket_bonuses(
            rows,season_socket_plan,need,verify_only=True,
            effect_bonus_by_slot=final_effect_socket_proofs)
    season_socket_origin=(
        _v232_final_socket_item_source_comparison(
            candidate=season_physical_one_spec_candidate,
            plan=season_socket_plan,rows=rows,
            game_build=actual_season_build,ilevel=ilvl)
        if season_socket_plan is not None else None)
    # DK user rune is permanent enchant_id, not temporary oil O.
    # The profile and durable cache identity change only for explicit choice.
    admitted_dk_ids=runeforge_mod.RUNE_IDS  # unchanged older sessions only
    if RUNEFORGE_FIELD in user and fresh_installed_environment_path is not None:
        # New/future-season DK selections must use the current verified
        # v212 registry, never the old static fallback list.
        fresh_path=pathlib.Path(fresh_installed_environment_path).resolve()
        need(fresh_path.is_file() and not fresh_path.is_symlink(),
             "FRESH_DK_INSTALLED_SOURCE_FILE_REQUIRED")
        dk_install,_=installed_manifest.read_json(fresh_path)
        installed_manifest.verify_fresh_installed_environment(dk_install)
        dk_source=dk_install.get("verified_DK_runeforges")
        need(type(dk_source) is dict and
             dk_install["game_build"]==actual_season_build and
             dk_install["target_ilevel"]==ilvl,
             "FRESH_DK_RUNEFORGE_SOURCE_NOT_INSTALLED")
        admitted_dk_ids={row["enchant_id"] for row in dk_source["items"]}
    runeforge_mod.apply(rows=rows,selection=user.get(RUNEFORGE_FIELD),
                        class_name=key[0],weapon_form=weapon_layout,need=need,
                        admitted_ids=admitted_dk_ids)
    # 240967 requires four distinct ordinary Midnight gem colors for its
    # crit-effectiveness bonus. These are real SimC gem IDs, not locked CHMV.
    # Existing 240983 profiles and already-four-color source rows stay intact.
    choice=user.get(CONSUME_FIELD) or {}
    if season_profile_inputs is None:
        # Only the legacy single-head-diamond path owns this scalar.
        # The source-backed v271 layout can contain multiple head gems or
        # move the special gem to another slot.
        gem_choice=choice.get("diamond_id") or int(
            rows["head"]["options"].get("gem_id","0"))
        common.ensure_representative_gem_colors(rows,gem_choice,need)
    else:
        # Socket legality is owned by the actual season source and v271.
        # Do not require historical Midnight-specific four-color diamonds
        # merely to compile a NON-executable source-only preview.
        default_choice=user.get(CONSUME_FIELD)
        # The v218 bridge maps selected food/potion/augmentation to the
        # exact settings used by the v139/SimC profile composer. They must
        # not be silently ignored or assumed to match the old season.
        # The verified v212 flask/gem budget and optional season module
        # remain independent and are not overridden here.
        if season_source_bundle is None:
            # Keep historical unadmitted source-only previews strict: they
            # have no verified selected seasonal settings to bind against.
            need(default_choice is None or (
                 type(default_choice) is dict and
                 set(default_choice)==consumer.CHOICE_FIELDS and
                 all(default_choice[k]=="source_default" for k in
                     ("flask","food","potion","augmentation",
                      "omnium_talents")) and
                 default_choice["diamond_id"]==0),
                 "SEASON_PROFILE_NONDEFAULT_CONSUMABLES_NOT_SOURCE_BOUND")
        else:
            bound=season_source_bundle["settings"]["default_consumables"]
            need(default_choice is None or (
                 type(default_choice) is dict and
                 set(default_choice)==consumer.CHOICE_FIELDS and
                 default_choice["flask"]=="source_default" and
                 default_choice["diamond_id"]==0 and
                 default_choice["omnium_talents"]=="source_default" and
                 all(default_choice[k]=="source_default" or
                     bound[k]==default_choice[k] for k in
                     ("food","potion","augmentation"))),
                 "SEASON_PROFILE_SELECTED_CONSUMABLES_NOT_SOURCE_BOUND")
    selected_nonchmv=None
    selected_installed_E0=None
    joint_enchant_budget=None
    if joint_selected_enchants:
        joint_enchant_budget=_bind_joint_selected_enchants(
            user=user,rows=rows,mask=actual_user_enchant_source,
            installed_path=fresh_installed_environment_path)
    elif SEASON_ENCHANT_FIELD in user:
        historical_scope=(fresh_installed_environment_path is not None and
            _historical_exact_enchant_user_scope(
                user,game_build=actual_season_build,revision=revision))
        if historical_scope:
            # A verified recovered registration is newer exact source
            # authority than the legacy single-character pilot. Keep the
            # pilot unchanged when there is no recovered choice.
            installed_doc,_=installed_manifest.read_json(fresh_installed_environment_path)
            historical_scope=not any(
                installed_manifest.recovered_enchant_for_selection(
                    fresh_installed_environment_path,installed_doc,eid) is not None
                for eid in user[SEASON_ENCHANT_FIELD].values())
        if fresh_installed_environment_path is not None and not historical_scope:
            if len(user[SEASON_ENCHANT_FIELD])==1:
                selected_installed_E0=_selected_installed_E0_on_final_user_item(
                    user=user,rows=rows,mask=actual_user_enchant_source,
                    installed_path=fresh_installed_environment_path)
                selected_nonchmv={
                    "status":"EXACT_INSTALLED_USER_E0_FINAL_ITEM_BOUND_PENDING_V096",
                    "selected_identity_sha256":
                        selected_installed_E0["selected_identity_sha256"],
                    "fixed_E":dict(selected_installed_E0["fixed_E"]),
                    "simc_mechanics_owner":"SimC"}
            else:
                selected_installed_E0=(
                    _selected_installed_E0_multi_on_final_user_items(
                        user=user,rows=rows,mask=actual_user_enchant_source,
                        installed_path=fresh_installed_environment_path))
                selected_nonchmv={
                    "status":"EXACT_INSTALLED_MULTI_SLOT_E0_PENDING_V096",
                    "selected_identity_sha256":[
                        x["selected_identity_sha256"]
                        for x in selected_installed_E0],
                    "fixed_E":{k:sum(
                        x["fixed_E"][k] for x in selected_installed_E0)
                        for k in scenario.STATS},
                    "simc_mechanics_owner":"SimC"}
        elif fresh_installed_environment_path is not None:
            bridge=(positive_enchant if
                    user[SEASON_ENCHANT_FIELD] in positive_enchant.CHOICES
                    else fresh_eagle)
            selected_nonchmv=bridge.apply(
                rows,user[SEASON_ENCHANT_FIELD],user,
                catalog_path=source_catalog_path)
        else:
            selected_nonchmv=nonchmv_enchant.apply(
                rows,user[SEASON_ENCHANT_FIELD],user,
                current_season_product=current_season_product,need_user=need,
                catalog_path=source_catalog_path)
    selected_fixed_E=None
    if ENCHANT_FIELD in user:
        # The same selected ring cannot be counted both as the exact
        # special-item L slot and a separate enchant E contribution.
        verified_enchant.reject_selected_L_overlap(user,need)
        # Internal exact-evidence path only. Normal v106/web controls
        # continue to reject this developer-only field.
        selected_fixed_E=verified_enchant.apply_verified_ring(
            rows,user[ENCHANT_FIELD],key,ilvl,need)
    # New plans use ONE common slot order for all archetypes. Existing sealed
    # sessions replay the old order exactly, avoiding a forced recalculation.
    legacy=profile_format.existing_profile_uses_legacy_format(
        folder/"profile.simc")
    rows=preserve_existing_v104_gear_order(key,rows,folder)
    rows=profile_format.order_rows(rows,legacy=legacy)
    cfg["equipment"],fillers=common.physical_gear_groups(
        rows,groups,catalyst_origin_rows)
    cfg["character"].update({"race":ch["race"],"talents":ch["talents"]})
    cfg["target"]={"mode":"derived_ilevel","ilevel":ilvl,
                   "manual_total":None,"manual_total_scope":None}
    cfg["combat"].update(combat)
    cfg["combat"].update(execution_combat)
    cfg["runtime"]["max_native_calls"]=6
    settings={"race":ch["race"],"talents":ch["talents"],
              "spec":ch["spec"],"role":cfg["character"]["role"],
              "fight_style":cfg["combat"]["fight_style"],
              "desired_targets":str(combat["targets"]),
              "max_time":str(combat["duration_seconds"]),
              "optimal_raid":"1" if combat["raid_buffs"] else "0"}
    if execution_combat:
        settings.update({"vary_combat_length":format(execution_combat["vary_combat_length_pct"]/100,".15g"),
                         "fixed_time":"1" if execution_combat["fixed_time"] else "0"})
    # Current product: let SimC resolve real names from the exact IDs.
    # A sealed historical profile must retain its original naming mode;
    # put_once still enforces the complete original bytes on replay.
    resolve_item_names=current_season_product
    prior_profile=folder/"profile.simc"
    if resolve_item_names and prior_profile.is_file():
        resolve_item_names=not any(
            line.partition("=")[0] in item_mod.SLOTS and
            line.partition("=")[2].startswith("selected_")
            for line in prior_profile.read_text(encoding="utf8").splitlines())
    profile=replace_assignments(base_profile,settings,rows,
                                resolve_item_names=resolve_item_names)
    # Profile-native consumables and primary-only diamond are applied to
    # existing full source-backed gear BEFORE oil recalculates SHA and B/O.
    if season_profile_inputs is None:
        selected=consumer.apply(profile,cfg,rows,
                                user.get(CONSUME_FIELD))
    else:
        # The ordinary legacy v108.apply requires J=138/F=165; bypass that
        # *only* for the internal source-only season preview. The actual
        # v108 season serializer below writes independently observed J/F.
        selected={"profile":profile,"scenario":cfg,
                  "selected":None}
    profile=consumer.set_head_gem(selected["profile"],rows["head"])
    # This runtime serializer is now shared by all current archetypes;
    # per-spec producer APL/items are data inputs, never output-format forks.
    profile=profile_format.finalize(profile,legacy=legacy)
    cfg=selected["scenario"]
    cfg["equipment"],fillers=common.physical_gear_groups(
        rows,groups,catalyst_origin_rows)
    cfg["source"]={"kind":"user_supplied",
                   "profile_sha256":hashlib.sha256(profile.encode("utf8")).hexdigest()}
    scenario.normalize(cfg)
    selected_oil_request=None
    final_measured_oil_binding=None
    oil_scope_diagnostics={}
    if measured_hands:
        # Exact installed physical oil authority before any Start request.
        # Plan and replay only read the original v278 receipts.
        install_path=pathlib.Path(fresh_installed_environment_path).resolve()
        install_doc,_=installed_manifest.read_json(install_path)
        installed_manifest.verify_fresh_installed_environment(install_doc)
        physical_o=install_doc.get("official_O_physical_source")
        need(install_doc.get("game_build")==actual_season_build and
             install_doc.get("simc_revision")==revision and
             type(physical_o) is dict and physical_o.get("oil_by_hand")
                 ==season_profile_inputs["oil_by_hand"],
             "B8_SELECTED_MEASURED_OIL_INSTALLED_SOURCE_DRIFT")
        # Only the sealed installed owner can use the existing direct path.
        oil_scope_diagnostics=_reuse_installed_static_oil(
            physical_o=physical_o,bindings=final_direct_oil_binding,
            measured_hands=measured_hands,profile=profile,binary=binary,
            game_build=actual_season_build,revision=revision)
        if measured_hands:
            selected_oil_request={"stage_root":str(install_path.parent.parent),
                "game_build":actual_season_build,"profile":profile,
                "hands":{hand:{"weapon":copy.deepcopy(rows[hand]),
                              "oil":final_direct_oil_binding[hand]["oil"]}
                         for hand in measured_hands}}
            if not static_special_probe_only:
                final_measured_oil_binding,_=resolve_selected_oil_measurements(
                    selected_oil_request,binary,revision,cache_only=True)
    if static_special_probe_only:
        # v208 internal on-demand static-L source, never a product plan.
        # Reuses exactly the real user/gear/consumables profile composition
        # above, before v062 rejects a cache-missing selected L. Nothing is
        # written, no SimC is executed, and no optimizer or result is seeded.
        need(current_season_product and
             (bool(user["special_items"]) or
              (fresh_installed_environment_path is not None and
               (bool(user["embellishments"]) or plain_trinket_probe_only))) and static_cache_path is None,
             "STATIC_SPECIAL_PROBE_ONLY_EXACT_CURRENT_USER")
        if season_profile_inputs is None:
            probe_profile=oil_mod.configure(
                profile,cfg,weapon_layout,user["oil_hands"])["profile"]
        else:
            # Use the exact installed season's physical consumable inputs.
            # No selected L/budget admission or optimizer is attempted.
            probe_profile=season_profile_source_only(
                profile=profile,cfg=cfg,weapon_layout=weapon_layout,user=user,
                season_profile_inputs=season_profile_inputs,
                season_build=actual_season_build,simc_revision=revision,
                fillers=None,
                signed_installed_E=(joint_enchant_budget["fixed_E"]
                    if joint_enchant_budget is not None else
                    dict(selected_installed_E0["fixed_E"])
                    if type(selected_installed_E0) is dict else
                    {k:sum(x["fixed_E"][k] for x in selected_installed_E0)
                     for k in scenario.STATS}
                    if type(selected_installed_E0) is list else None))["profile_simc"]
        if changed_oiled_hands:
            # This probe measures bare G/L, never O. The actual DPS profile
            # is independently composed with the original verified oil.
            oil_lines=[line for line in probe_profile.splitlines()
                       if line.startswith("temporary_enchant=")]
            need(len(oil_lines)==1,"SELECTED_STATIC_OIL_PROFILE_TOKEN_REQUIRED")
            probe_profile=probe_profile.replace(oil_lines[0]+"\n",
                                                "temporary_enchant=disabled\n",1)
        chosen_slots=({r["slot"] for r in cfg["equipment"]["special"]} |
                      set(cfg["equipment"].get("catalyst_special_tier_slots",[])))
        need(chosen_slots=={r["slot"] for r in user["special_items"]},
             "STATIC_SPECIAL_PROBE_SLOTS_NOT_SOURCE_BOUND")
        delta={}
        if original_selected_baseline_rows is not None:
            # The existing v432 budget needs exactly these before/after
            # variants. Keep original G and the final user rows unchanged.
            changed=sorted(slot for slot in original_selected_baseline_rows
                if not slot.startswith("trinket") and
                selected_budget._bare(original_selected_baseline_rows[slot],cache_mod.SEASON)!=
                    selected_budget._bare(rows[slot],cache_mod.SEASON))
            delta={"changed_G_rows":{
                "before":[copy.deepcopy(original_selected_baseline_rows[slot])
                          for slot in changed],
                "after":[copy.deepcopy(rows[slot]) for slot in changed]}}
        return {"schema":"v208_exact_current_special_static_source_v1",
                **delta,
                **({"selected_oil_measurement_request":selected_oil_request}
                   if selected_oil_request is not None else {}),
                **({"selected_oil_static_scope_diagnostics":oil_scope_diagnostics}
                   if oil_scope_diagnostics else {}),
                "profile":probe_profile,
                "special_rows":[copy.deepcopy(rows[s]) for s in sorted(chosen_slots)],
                **({"joint_manual_craft_rows":[copy.deepcopy(rows[r["slot"]])
                       for r in cfg["equipment"]["crafted"]]}
                   if joint_mode and user["target"]["final_T"] is not None else {}),
                **({"trinket_rows":[copy.deepcopy(rows[s]) for s in ("trinket1","trinket2")]}
                   if fresh_installed_environment_path is not None else {}),
                "source_profile_sha256":hashlib.sha256(
                    probe_profile.encode("utf8")).hexdigest(),
                "native_calls":0,"no_optimization_or_budget_produced":True}
    if verified_modules:
        # Static G/L and oil probes above exclude these inputs. Packaged
        # variants are source-reviewed; local user models explicitly assume
        # no extra static CHMV outside the budget. Ordinary runtime input
        # accounting does not independently prove that assumption.
        profile=season_modules.apply_profile(profile,verified_modules)
        cfg["source"]["profile_sha256"]=hashlib.sha256(profile.encode("utf8")).hexdigest()
    if power_infusion:
        # SimC owns the external effect and the default APL invocation.
        # Only runtime profiles need the supply. The exact static probes
        # and previously constructed selected oil request above stay intact.
        token="power_infusion:120:1"
        lines=profile.splitlines()
        pools=[i for i,line in enumerate(lines)
               if line.startswith("external_buffs.pool=")]
        need(len(pools)<=1,"TEMPLATE_DUPLICATE_EXTERNAL_BUFF_POOL")
        if pools:
            i=pools[0]
            entries=lines[i].partition("=")[2].split("/")
            entries=[v for v in entries if v and v.split(":")[0]!="power_infusion"]
            lines[i]="external_buffs.pool="+"/".join(entries+[token])
        else:
            lines.append("external_buffs.pool="+token)
        profile="\n".join(lines)+"\n"
        cfg["combat"]["external_buffs"]=[
            v for v in cfg["combat"]["external_buffs"]
            if v.split(":")[0]!="power_infusion"]+[token]
        cfg["source"]["profile_sha256"]=hashlib.sha256(
            profile.encode("utf8")).hexdigest()
    if report_options is not None:
        profile=apply_runtime_report_options(profile,cfg,report_options)
    if joint_mode:
        import joint_static_options as joint
        joint.checked_intent(user[entry.JOINT_FIELD],
            [row["slot"] for row in cfg["equipment"]["crafted"] if "crafted_stats" in row["options"]])
    if season_selected_static_cache_path is not None:
        selected_result=_selected_season_profile_budget_preflight(
            user=user,profile=profile,cfg=cfg,rows=rows,
            groups=groups,catalyst=catalyst_origin_rows,
            baseline_rows=original_selected_baseline_rows,
            candidate=season_physical_one_spec_candidate,
            class_tier_five=tier_data,
            original_v191_link=linked_originals,
            installed_path=fresh_installed_environment_path,
            cache_path=season_selected_static_cache_path,
            season_profile_inputs=season_profile_inputs,
            weapon_layout=weapon_layout,fillers=fillers,
            final_direct_oil_binding=final_direct_oil_binding,
            final_measured_oil_binding=final_measured_oil_binding,
            **({"_joint_preparation":True} if joint_mode else {}),
            **({"_selected_cache_consumer":_selected_cache_consumer}
               if _selected_cache_consumer is not None else {}),
            **({"selected_enchant_budget":joint_enchant_budget}
               if joint_enchant_budget is not None else {}))
        if oil_scope_diagnostics:
            selected_result["selected_oil_static_scope_diagnostics"]=oil_scope_diagnostics
        if final_J_socket_layout is not None:
            selected_result["final_J_socket_layout"]=final_J_socket_layout
        if season_socket_origin is not None:
            selected_result[
                "v232_final_socket_item_source_comparison_unadmitted"]=(
                    season_socket_origin)
        return selected_result
    if season_profile_inputs is not None:
        source_only=season_profile_source_only(
            profile=profile,cfg=cfg,weapon_layout=weapon_layout,user=user,
            season_profile_inputs=season_profile_inputs,
            season_build=actual_season_build,
            simc_revision=revision,fillers=fillers,
            signed_installed_E=(
                dict(selected_installed_E0["fixed_E"])
                if type(selected_installed_E0) is dict else
                {k:sum(x["fixed_E"][k] for x in selected_installed_E0)
                 for k in scenario.STATS}
                if type(selected_installed_E0) is list else None))
        if linked_originals is not None:
            source_only["original_v191_gear_tier_source_unadmitted"]=linked_originals
        if season_socket_plan is not None:
            source_only["v271_variable_socket_layout_unadmitted"]={
                "socket_counts":dict(season_socket_plan["socket_counts"]),
                "special_slot":season_socket_plan["special_slot"],
                "special_gem_id":season_socket_plan["special_gem_id"],
                "ordinary_gem_ids":list(season_socket_plan["ordinary_gem_ids"]),
                **({"source_socket_bonus_by_slot":copy.deepcopy(
                    season_socket_plan["source_socket_bonus_by_slot"])}
                   if season_socket_plan.get("source_socket_bonus_by_slot") else {}),
                "game_socket_legality_verified_here":False,
                "new_native_calls":0}
            source_only[
                "v232_final_socket_item_source_comparison_unadmitted"]=(
                    season_socket_origin)
        if actual_user_enchant_source is not None:
            source_only["final_user_enchant_source_mask_unadmitted"]=(
                actual_user_enchant_source)
        if (season_environment_receipt_path is None and
                fresh_installed_environment_path is None):
            # Unadmitted observations never write a runnable manifest.
            return source_only
        materialized=_materialize_admitted_season_v096(
            source_only=source_only,
            season_profile_inputs=season_profile_inputs,
            season_environment_receipt_path=season_environment_receipt_path,
            folder=folder,binary=binary,revision=revision,
            static_cache_path=static_cache_path,weapon_layout=weapon_layout,
            fillers=fillers,user=user,ilevel=ilvl,rows=rows,key=key,
            fresh_installed_environment_path=fresh_installed_environment_path,
            original_v191_link=linked_originals,
            exploration_policy=exploration_policy,
            selected_installed_E0=selected_installed_E0,
            current_product=current_season_product)
        return ({**materialized,
                 "final_user_enchant_source_mask_unadmitted":
                     actual_user_enchant_source}
                if actual_user_enchant_source is not None else materialized)
    static=(cache_mod.empty_cache() if static_cache_path is None
            else cache_mod.load(pathlib.Path(static_cache_path)))
    prepared=oil_mod.prepare(profile,cfg,fillers,static,weapon_layout,
                             user["oil_hands"],manual_final_T=final_T,
                             verified_enchant_E=selected_fixed_E)
    normalized=prepared["prepared"]["scenario"]
    budget=prepared["prepared"]["static_budget"]
    # Shared floor B >= F-O, with selected exact L protected.
    # Candidate seeds must be viable BEFORE a Native call is even planned.
    if ENCHANT_FIELD in user:
        # E is fixed within effective G: auto reference B includes the
        # selected incremental rating, manual final T stays authoritative.
        e_vector=selected_fixed_E
        feasible=scheduler.budget_with_fixed_components(
            normalized,budget,F,prepared["oil"]["declared_O"],
            fixed_enchant_E=e_vector)
    else:
        feasible=scheduler.budget_with_fixed_components(
            normalized,budget,F,prepared["oil"]["declared_O"])
    B,lo,hi=scheduler.bounds(normalized,feasible)
    seeds=initial_seeds(B,lo,hi)
    # The tightened F/O feasibility floor must NOT reseed an already sealed
    # session. Reconstruct the two known deterministic seed policies rather
    # than trusting arbitrary mutable manifest contents: pre-v124 L-only and
    # current unified L/F/O. Admit the old pair only if both remain feasible.
    prior_manifest=folder/"manifest.json"
    if prior_manifest.is_file():
        old=json.loads(prior_manifest.read_text(encoding="utf8"))
        sealed=old.get("seed_targets_B")
        # If any Native run has started, its durable session identity is the
        # stronger immutable witness for the ORIGINAL pair, not merely the
        # current manifest bytes. A changed-but-recognized manifest cannot
        # repoint completed Native receipts to other seeds.
        native_seal=folder/"simc_results"/"V094_SESSION_IDENTITY.json"
        if native_seal.is_file():
            native_identity=json.loads(native_seal.read_text(encoding="utf8"))
            need(native_identity.get("seed_base_targets")==sealed,
                 "EXISTING_MANIFEST_SEEDS_DISAGREE_WITH_NATIVE_IDENTITY")
        old_B,old_lo,old_hi=scheduler.bounds(normalized,budget)
        need(old_B==B,"EXISTING_SESSION_SEED_TOTAL_DRIFT")
        pre_v124_seeds=initial_seeds(old_B,old_lo,old_hi)
        if sealed==seeds:
            pass
        elif sealed==pre_v124_seeds:
            need(all(scheduler.eligible(
                 tuple(v[k] for k in scenario.STATS),B,lo,hi)
                 for v in sealed),
                 "EXISTING_SESSION_SEEDS_BELOW_FIXED_COMPONENT_FLOOR")
            seeds=pre_v124_seeds
        else:
            need(False,"EXISTING_SESSION_SEEDS_UNRECOGNIZED_OR_CHANGED")
    manifest={"schema":entry.SCHEMA,
              "profile_simc":"profile.simc","scenario_json":"scenario.json",
              "fillers_json":"fillers.json",
              "static_cache_json":str(pathlib.Path(static_cache_path).resolve())
                                  if static_cache_path else None,
              "weapon_layout":weapon_layout,"oil_hands":user["oil_hands"],
              "flask_F":F,"seed_targets_B":seeds,"native_binary":str(binary),
              "native_revision":revision,"output_dir":"simc_results",
              "scouts":1,"material_scouts":1,"native_limit":6,
              "step":100,"cancel_file":"CANCEL"}
    if final_T is not None:manifest["manual_final_T"]=final_T
    if ENCHANT_FIELD in user:
        manifest[entry.NATIVE_ENCHANT_FIELD]=dict(user[ENCHANT_FIELD])
    if SEASON_ENCHANT_FIELD in user:
        manifest[entry.NONCHMV_ENCHANT_FIELD]=dict(user[SEASON_ENCHANT_FIELD])
    if pure_stage:manifest[entry.STAGE_FIELD]=True
    _bind_external_rating_policy(manifest,folder,current_product=current_season_product)
    put_once(folder/"profile.simc",profile)
    put_once(folder/"scenario.json",canonical(cfg)+"\n")
    put_once(folder/"fillers.json",canonical(fillers)+"\n")
    put_once(folder/"manifest.json",canonical(manifest)+"\n")
    plan=entry.run_manifest(folder/"manifest.json",plan_only=True)
    need(plan["base_B"]==B and plan["item_slots"]==len(rows),
         "BOOTSTRAP_TO_V096_BUDGET_OR_SLOT_DRIFT")
    return {"schema":SCHEMA,
            **({"selected_nonchmv_enchant":selected_nonchmv}
               if selected_nonchmv is not None else {}),
            "status":("STAGED_INTERNAL_MANIFEST_NATIVE_NOT_AUTHORIZED"
                      if pure_stage else "READY_INTERNAL_MANIFEST_ZERO_NATIVE"),
            **({"pure_source_independent_stage":True,
                "physical_socket_weapon_native_verified":False,
                "user_optimizer_ready":False}
               if pure_stage else {}),
            "user_does_not_supply_full_gear_or_simc_profile":True,
            "source_independent_334_user_session":bool(independent_334),
            "source_independent_non334_user_session":bool(independent_target_level),
            "non334_physical_simc_not_yet_observed":bool(independent_target_level or
                    (current_season_product and ilvl!=334)),
            "template_archetype":"/".join(key),"target_ilevel":ilvl,
            "generated_manifest":str(folder/"manifest.json"),
            "output_dir":str(folder/"simc_results"),"plan":plan,
            "native_calls":0,"supported_archetypes_now":len(ARCHETYPES),
            **({"current_season_supported_specializations":
                    profile_supplier_coverage["current_season_profile_supplier_count"],
                "profile_supplier_coverage":profile_supplier_coverage}
               if profile_supplier_coverage is not None else {}),
            "armor_family":common.CLASS_ARMOR[key[0]],
            "ordinary_armor_seed_slots_available":list(
                common.available_ordinary_seed_slots(
                    common.CLASS_ARMOR[key[0]])),
            "ordinary_armor_seed_pool_partial_not_full_set":True,
            "weapon_form":weapon_layout,
            "catalyst_origin_items":catalyst_origin_rows,
            "restored_tier_slots":restored_tier_slots,
            "effective_four_tier_slots":sorted(
                 slot for slot,g in groups.items() if g=="tier"),
            "all_specs_ready":False,
            "consumables_selected":selected["selected"],
            "gem_secondary_budget_J_fixed_138":True,
            "flask_F_fixed_165":True,
            "omnium_folio_user_input_ready":False,
            **({"internal_ordinary_variant":ordinary_variant}
               if ordinary_variant is not None else {}),
            **({"source_first_stage":True,
                "new_season_equipment_not_native_accepted":True,
                "v098_user_default_unchanged":True}
               if source_first_stage else {}),
            **({"current_season_product":True,
                "v176_base_physical_26_of_26_verified":ilvl==334,
                "current_user_selected_options_verified_only_by_native":True,
                "default_legacy_sessions_unchanged":True}
               if current_season_product else {})}

def _season_settings_from_v216(*, compilation, numeric_inputs,
                                controls=None, need):
    """Compose observed gem/J/F settings without optional user-input gates.

    P3-BN: SimC owns compiled default level (no level=). The existing
    optional food/potion/augmentation settings are disabled when unselected;
    Omnium is a separate OFF-by-default module, not a budget prerequisite.
    Exact season-specific options remain unadmitted until normal Policy A.
    """
    need(controls is None or
         (type(controls) is dict and
          set(controls)<={"food","potion","augmentation","omnium_talents"}),
         "SEASON_SETTINGS_ONLY_OPTIONAL_CONSUMABLE_AND_MODULE_FIELDS")
    optional={} if controls is None else controls
    choices={}
    for name in ("food","potion","augmentation"):
        token=optional.get(name,"disabled")
        need(type(token) is str and 1<=len(token)<=90 and
             token!="source_default" and token[0].isalpha() and
             token[0].islower() and
             all(char in "abcdefghijklmnopqrstuvwxyz0123456789_"
                 for char in token),
             "SEASON_SETTINGS_EXACT_OPTIONAL_SIMC_TOKEN_REQUIRED:"+name)
        choices[name]=token
    folio=optional.get("omnium_talents")
    need(folio is None or
         (type(folio) is str and 1<=len(folio)<=500 and
          folio!="source_default" and
          all(char in "0123456789:/"
              for char in folio)),
         "SEASON_SETTINGS_OPTIONAL_OMNIUM_TOKEN_INVALID")
    layout=compilation.get("physical_gem_layout_unadmitted")
    gem=compilation.get("physical_gem_J_arithmetic_unadmitted")
    missing=[]
    if type(layout) is not dict or type(gem) is not dict:
        missing.append("V271_SELECTED_PHYSICAL_GEM_LAYOUT_AND_J_PENDING")
    if missing:
        return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                "missing":missing,"settings":None}
    need(layout.get("schema")=="v271_user_socket_gem_layout_stage_v1"
         and layout.get("status")==
             "PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING"
         and gem.get("status")=="PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED"
         and gem.get("physical_gem_item_ids")==layout.get("ordinary_gem_ids")
         and gem.get("J_candidate_unadmitted")==
             numeric_inputs["v216_numeric_preview"]["calculation"]["J"],
         "SEASON_SETTINGS_V271_V222_PHYSICAL_J_DRIFT")
    ordinary=layout["ordinary_gem_ids"]
    counts=layout.get("socket_counts")
    special=layout.get("special_gem_id")
    where=layout.get("special_slot")
    # A future-season gem item must first match the ORIGINAL sealed v221
    # same-build ItemSparse→GemProperty FK. This is not certification of
    # special class, effective J, highest quality or game socket legality.
    source_ids=layout.get("source_observed_gem_item_ids")
    source_relation=compilation.get(
        "selected_v221_gem_item_relation_unadmitted")
    if source_ids is not None:
        if (type(source_ids) is not list or
                type(source_relation) is not dict or
                source_relation.get("same_build_gem_item_join_only") is not True or
                source_relation.get("selected_item_ids")!=source_ids or
                source_relation.get("special_gem_item_id")!=special or
                type(source_relation.get("v221_stage_receipt_sha256")) is not str):
            return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                    "missing":["V221_SELECTED_SPECIAL_GEM_SOURCE_LINK_PENDING"],
                    "settings":None}
    # Same-build item property metadata is reusable season input, but it
    # does not prove special-effect role, highest quality or legal sockets.
    property_rows=(source_relation.get(
        "selected_gem_property_records_unadmitted")
        if type(source_relation) is dict else None)
    if property_rows is not None:
        if (type(property_rows) is not list or
                [row.get("item_id") for row in property_rows
                 if type(row) is dict]!=source_ids or
                any(type(row) is not dict or
                    set(row)!={"item_id","gem_property_id","enchant_id",
                               "color_mask","minimum_ilevel","expansion_id"}
                    or any(type(v) is not int or v<0
                           for v in row.values())
                    for row in property_rows)):
            return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                    "missing":["V221_GEM_SOURCE_PROPERTY_INPUT_DRIFT"],
                    "settings":None}
    # Reuse v230's existing exact-item crafting-quality source observation.
    # An item rank does not establish identical effect/applicability or best
    # available quality; such conclusions remain owned by Policy A evidence.
    selected_quality=(source_relation.get(
        "selected_simc_gem_quality_source_unadmitted")
        if type(source_relation) is dict else None)
    if selected_quality is not None and selected_quality.get(
            "quality_source_authenticated") is True:
        if (selected_quality.get("game_build")!=
                numeric_inputs["v216_numeric_preview"]["calculation"]["game_build"]
                or selected_quality.get("selected_item_ids")!=source_ids):
            return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                    "missing":["V230_SELECTED_GEM_QUALITY_SCOPE_DRIFT"],
                    "settings":None}
    # v271/v139 already support variable N and a non-head special slot.
    # Unsupported source IDs remain pending rather than being invented.
    with_special=special is not None
    if (type(counts) is not dict or type(ordinary) is not list or
        (with_special and
         (type(special) is not int or special<=0 or
          type(where) is not str or counts.get(where,0)<1)) or
        (not with_special and (where is not None or
                               len(set(ordinary[:4]))!=4)) or
        sum(counts.values())!=len(ordinary)+int(with_special) or
        not (1 if with_special else 4)<=sum(counts.values())<=64):
        return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                "missing":["V271_PHYSICAL_SOCKET_PLAN_SOURCE_PENDING"],
                "settings":None}
    if special not in (240983,240967) and source_ids is None:
        return {"status":"SEASON_SETTINGS_SOURCE_PENDING",
                "missing":["V271_NEW_SPECIAL_GEM_SAME_BUILD_ID_PENDING"],
                "settings":None}
    allowed={"head","neck","shoulders","back","chest","wrists","hands",
             "waist","legs","feet","finger1","finger2","main_hand","off_hand"}
    need(all(type(k) is str and k in allowed and
             type(v) is int and 0<=v<=16 for k,v in counts.items()) and
         all(type(item) is int and item>0 for item in ordinary),
         "SEASON_SETTINGS_V271_SOCKET_ROWS_INVALID")
    source_gems={}
    consumed=iter(ordinary)
    for slot in sorted(counts):
        item_ids=[special] if with_special and slot==where else []
        item_ids.extend(next(consumed) for _ in
                        range(counts[slot]-
                              (1 if with_special and slot==where else 0)))
        if item_ids:
            source_gems[slot]="/".join(map(str,item_ids))
    flask=numeric_inputs["flask"]
    vector=scenario.vector(flask["static_CHMV_vector"],
                           "SEASON_SETTINGS_NATIVE_FLASK_VECTOR")
    chosen=[k for k,v in vector.items() if v>0]
    calc=numeric_inputs["v216_numeric_preview"]["calculation"]
    need(sum(vector.values())==calc["F"],
         "SEASON_SETTINGS_FLASK_NATIVE_V222_DRIFT")
    # The v278 source already owns the exact per-stat F. Do not reject
    # a future season merely because a verified flask splits F over stats.
    # v139 accepts that vector only in its non-executable source-only route.
    build=calc["game_build"]
    settings={
        "schema":"v144_representative_season_items_v1",
        "season":"source_build_"+build.replace(".","_"),
        "target_ilevel":calc["target_ilevel"],
        "character_level":None,
        "common_gear":{},"specializations":{},
        "simc_item_db_source":"local",
        "gems":source_gems,
        "default_consumables":{
            "flask":flask["simc_input_token"],
            "food":choices["food"],
            "potion":choices["potion"],
            "augmentation":choices["augmentation"],
            "omnium_talents":folio,
            "gem_budget_J":calc["J"],
            "flask_budget_F":calc["F"],
            "flask_fixed_stat":chosen[0] if len(chosen)==1 else None,
            **({"flask_fixed_vector":dict(vector)} if len(chosen)>1 else {})}}
    pure.validate_season(settings)
    # Old 6+head shape keeps its exact existing serialization. All other
    # source-observed layouts use the existing v271 opt-in compositor.
    fixed=(source_ids is None and where=="head"
           and counts.get("head")==1 and
           len(ordinary)==6 and sum(counts.values())==7)
    socket_plan=(None if fixed else {
        "socket_counts":dict(counts),
        "special_gem_id":special,"special_slot":where,
        "ordinary_gem_ids":list(ordinary),
        **({"source_observed_gem_item_ids":list(source_ids)}
           if source_ids is not None else {}),
        **({"source_socket_bonus_by_slot":copy.deepcopy(layout["source_socket_bonus_by_slot"])}
           if layout.get("source_socket_bonus_by_slot") else {})})
    return {"status":"SEASON_SETTINGS_PHYSICAL_GEMS_FLASK_COMPOSED_UNADMITTED",
            "missing":[],"settings":settings,
            "v271_socket_plan_unadmitted":socket_plan,
            "physical_gem_ids_reused":True,
            "selected_native_flask_reused":True,
            "selected_v221_gem_property_inputs_unadmitted":(
                [dict(row) for row in property_rows]
                if property_rows is not None else None),
            "selected_v230_gem_item_quality_unadmitted":(
                [dict(row) for row in selected_quality[
                    "selected_item_quality_unadmitted"]]
                if type(selected_quality) is dict and
                selected_quality.get("quality_source_authenticated") is True
                else None),
            "gem_policy_A_source_and_quality_unadmitted":(
                source_relation.get(
                    "gem_policy_A_source_and_quality_unadmitted")
                if type(source_relation) is dict else None),
            "gem_highest_quality_verified_here":False,
            "source_minimum_ilevel_for_selected_gems_observed_only":(
                all(row["minimum_ilevel"]<=calc["target_ilevel"]
                    for row in property_rows)
                if property_rows is not None else None),
            "game_socket_legality_authenticated_here":False,
            "controls_admitted_or_default_quality_verified_here":False,
            "optional_consumables_default_disabled_if_unselected":True,
            "simc_compiled_default_level_used":True}


def _choose_user_specific_fresh_G_source(candidate, *, user, calculation):
    """A one-spec measured physical G reference cannot be copied to another spec.

    Keep the same-build reference budget for normal-target B/T. For a different
    class/spec, route profile composition through the source-backed 26-spec
    v169 gear/tier selection. Neither route makes a new G-Native claim.
    """
    import v232_simc_only_ordinary_representative as physical
    import v229_simc_only_source_seed as source_seed
    need(type(candidate) is dict and
         candidate.get("schema")==physical.SCHEMA and
         candidate.get("status")==
             "SIMC_SOURCE_PHYSICAL_CANDIDATE_NOT_ACTUAL_SEASON_PROOF"
         and candidate.get("receipt_sha256")==source_seed.digest(
             source_seed.canonical({k:v for k,v in candidate.items()
                                    if k!="receipt_sha256"}).encode("utf8"))
         and candidate.get("game_build")==calculation["game_build"]
         and candidate.get("simc_revision")==calculation["simc_revision"]
         and candidate.get("target_ilevel")==calculation["target_ilevel"]
         and type(candidate.get("character")) is dict
         and type(candidate.get("selected_G_slot_ids")) is dict,
         "FRESH_V232_REFERENCE_SOURCE_HASH_OR_SCOPE_DRIFT")
    need(type(user) is dict and type(user.get("character")) is dict,
         "FRESH_V232_USER_CHARACTER_MISSING")
    measured=(candidate["character"].get("class"),
              candidate["character"].get("spec"))
    selected=(user["character"].get("class"),
              user["character"].get("spec"))
    need(selected in set(ARCHETYPES)|PURE_PRODUCT_SPECS,
         "FRESH_V232_USER_SPEC_UNSUPPORTED")
    selected_form=pure.contracts.resolve_weapon_contract(
        *selected,user.get("weapon_form"))
    default=pure.contracts.lookup(*measured) if all(type(v) is str for v in measured) else None
    need(selected_form is not None and default is not None,
         "FRESH_V232_USER_WEAPON_FORM_UNSUPPORTED")
    measured_form=candidate["character"].get("weapon_form",default["weapon_form"])
    need(measured_form in pure.contracts.weapon_forms_for_spec(*measured),
         "FRESH_V232_REFERENCE_WEAPON_FORM_INVALID")
    if measured==selected and measured_form==selected_form["weapon_form"]:
        return candidate,False
    return None,True


def _select_v216_source_only_user_spec(candidate, *, user,
                                      environment_result, calculation):
    """Select ONE user-spec source from the SAME pinned v216 Build, Native0.

    v216's G/B/T remains a general reference; candidate gear for each
    actual DPS spec comes from the same pinned SimC item data/tier and Wago
    files. No 26-spec all-or-nothing catalog, no historical gear fallback,
    no copied static rating certification for the user's spec.
    """
    import v216_environment_build_coordinator as builder
    source=environment_result
    need(type(source) is dict and
         type(source.get("source_compilation")) is dict,
         "FRESH_SELECTED_SPEC_SOURCE_CONTEXT_MISSING")
    root=pathlib.Path(source["source_compilation"]["stage_root"]).resolve()
    need(root.is_dir() and not root.is_symlink(),
         "FRESH_SELECTED_SPEC_STAGE_ROOT_MISSING")
    gear=source.get("fresh_ordinary_gear")
    tier=source.get("fresh_tier_simc_candidate_bridge")
    full=source.get("fresh_lazy_full_pinned_simc_item_source")
    need(all(type(x) is dict for x in (gear,tier,full)) and
         all(type(x.get("candidate_path")) is str and x.get("candidate_path")
             for x in (gear,tier)) and
         type(full.get("source_dir")) is str and full["source_dir"],
         "FRESH_SELECTED_SPEC_PINNED_SOURCE_NOT_RETAINED")
    seed=pathlib.Path(full["source_dir"]).resolve()
    paths=(pathlib.Path(gear["candidate_path"]).resolve(),
           pathlib.Path(tier["candidate_path"]).resolve(),seed)
    need(all(x.is_relative_to(root) and x.exists() and not x.is_symlink()
             for x in paths) and seed.is_dir() and
         (seed/"item_data.inc").is_file() and
         not (seed/"item_data.inc").is_symlink(),
         "FRESH_SELECTED_SPEC_SOURCE_OUTSIDE_PINNED_STAGE")
    request={"class":user["character"]["class"],
             "spec":user["character"]["spec"],
             "target_ilevel":calculation["target_ilevel"],
             **({"weapon_form":user["weapon_form"]} if "weapon_form" in user else {})}
    result=builder._one_spec_ordinary_simc_stage(
        stage_root=root,build=calculation["game_build"],
        fresh_gear=gear,tier_bridge=tier,seed_directory=seed,
        request=request)
    need(result.get("status")==
             "FRESH_ONE_SPEC_SIMC_G_SOURCE_CANDIDATE_PENDING_NATIVE" and
         result.get("native_calls")==0 and
         type(result.get("candidate_path")) is str,
         "FRESH_SELECTED_SPEC_SOURCE_ONLY_NOT_READY:"+str(result.get("reason")))
    path=pathlib.Path(result["candidate_path"]).resolve()
    need(path.is_relative_to(root) and path.is_file() and
         not path.is_symlink() and 0<path.stat().st_size<=12_000_000,
         "FRESH_SELECTED_SPEC_SOURCE_CANDIDATE_PATH_INVALID")
    try:
        chosen=json.loads(path.read_text(encoding="utf8"))
    except (OSError,ValueError,UnicodeError) as exc:
        raise UserScenarioBlocked(
            "FRESH_SELECTED_SPEC_SOURCE_CANDIDATE_JSON_INVALID") from exc
    # Reuse the existing original per-spec SHA, build, revision and
    # exact selected physical-slot validation (in v098.build).
    need(chosen.get("game_build")==calculation["game_build"] and
         chosen.get("simc_revision")==calculation["simc_revision"] and
         chosen.get("target_ilevel")==calculation["target_ilevel"] and
         (chosen.get("character",{}).get("class"),
          chosen.get("character",{}).get("spec"))==
         (request["class"],request["spec"]) and
         chosen.get("character",{}).get("weapon_form")==
             pure.contracts.resolve_weapon_contract(
                 request["class"],request["spec"],request.get("weapon_form"))["weapon_form"],
         "FRESH_SELECTED_SPEC_NEW_SOURCE_IDENTITY_DRIFT")
    return chosen



def _attach_selected_future_session_identity_unadmitted(
        *,user,binary,revision,cache_path,compilation,result):
    """v435 strict season-preview caller → v106 future key, no folder/Native.

    The original v106 session identity and web runtime stage remain
    unchanged; only a completed selected v434 source-only preview acquires
    an isolated future selected session key with exact static-cache bytes.
    """
    need(type(result) is dict and type(compilation) is dict,
         "B8_FUTURE_SESSION_PREVIEW_SOURCE_REQUIRED")
    if result.get("status")!=(
            "B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED"):
        return result
    installed=compilation.get("verified_environment_install")
    need(type(installed) is dict and
         type(installed.get("manifest_sha256")) is str and
         type(compilation.get("source_catalog_path")) is str and
         cache_path is not None,
         "B8_FUTURE_SESSION_INSTALLED_CATALOG_CACHE_REQUIRED")
    import v106_user_session_controller as sessions
    future=sessions.preview_selected_fresh_session_identity(
        user=user,binary=binary,revision=revision,static_cache=cache_path,
        selected_source=result,
        source_catalog_path=compilation["source_catalog_path"],
        installed_manifest_sha256=installed["manifest_sha256"])
    return _bind_selected_future_session_identity_unadmitted(result,future)


def _bind_selected_future_session_identity_unadmitted(result,future):
    """Attach the source-only v435 proof, never a runtime authorization."""
    need(type(future) is dict and
         future.get("schema")==
             "v435_selected_fresh_session_key_preview_v1" and
         future.get("status")==
             "B8_SELECTED_SESSION_KEY_SOURCE_ONLY_NOT_ADMITTED" and
         future.get("native_execution_authorized") is False and
         future.get("runtime_manifest_created") is False and
         future.get("session_folder_created") is False,
         "B8_FUTURE_SESSION_MUST_STAY_SOURCE_ONLY")
    return {**result,"v435_future_v106_session_key_unadmitted":future,
            "v435_isolated_selected_dps_cache_identity_preview_only":True}


def refreshed_special_source_eligible(row,season_id):
    """Shared menu/runtime rule for an already A7-verified candidate.

    No AI or new effect evaluation. A provisional crafted-only row, or
    an unrelated old-season journal occurrence, cannot qualify.
    """
    import v165_current_season_gear_pool as pool
    if common.crafted_only_special_source(row):
        return (row.get("inventory_type") in pool.SPECIAL_INVENTORY_TYPES and
                common.inherent_crafted_input(row) is not None)
    return (row.get("category")=="special_effect_gear_candidate" and
            row.get("inventory_type") in pool.SPECIAL_INVENTORY_TYPES
            and any(
                pool._journal_origin_current(x,season_id,raid=True)
                or pool._journal_origin_current(x,season_id,raid=False)
                or pool._rotation_special_origin_current(x,season_id)
                or x.get("source")=="localbots_delve_pool"
                for x in row.get("source_evidence",[])))


def _selected_refresh_special_source(*,user,gear,stage_root,pinned=None,
                                     allow_existing_effect_refresh=True):
    """Resolve selected special IDs and proven same-ID options from sealed A7.

    No ordinary, crafted or tier rows enter the representative source.
    The exact generation is pinned in v436; no discovery/HTTP on replay.
    """
    from v167_product_season_gear_adapter import existing_effect_option_extension
    known={r["item_id"]:r for r in gear["items"]}
    selected=set();plain_selected=set();existing_effect_selected=set()
    for row in user.get("special_items",[]):
        origin=row.get("options",{}).get("redirected_base_stats")
        iid=int(origin) if origin is not None and str(origin).isdigit() else row["item_id"]
        if iid not in known or common.crafted_only_special_source(known[iid]):selected.add(iid)
        elif known[iid]["category"]=="plain_representative_candidate":plain_selected.add(iid)
        elif (known[iid]["category"]=="special_effect_gear_candidate" and
                known[iid].get("required_options") is None and
                (allow_existing_effect_refresh or pinned is not None)):
            existing_effect_selected.add(iid)
    variable_selected={r["item_id"] for r in user.get("embellishments",[])
                       if "embellishment" not in r["options"]}
    added_selected={r["item_id"] for r in user.get("embellishments",[])
                    if "embellishment" in r["options"]}
    if not selected and not plain_selected and not existing_effect_selected and not variable_selected and not added_selected:
        need(pinned is None,"SELECTED_REFRESH_SOURCE_UNEXPECTED")
        return [],None
    import v216_environment_build_coordinator as owner
    if pinned is not None:
        need(type(pinned) is dict and set(pinned)=={
             "source_generation_sha256","selected_rows_sha256"} and
             all(type(x) is str and len(x)==64 for x in pinned.values()),
             "SELECTED_REFRESH_BINDING_INVALID")
    refreshed=owner.read_sealed_selectable_gear_generation(
        stage_root=stage_root,build=gear["season_build"],
        generation_sha256=(pinned["source_generation_sha256"] if pinned else None))
    if refreshed is None:
        need(pinned is None,"SELECTED_REFRESH_PINNED_SOURCE_UNAVAILABLE")
        return [],None
    candidate=refreshed["candidate"]
    need(candidate["season_build"]==gear["season_build"] and
         candidate["db2_display_season_id"]==gear["db2_display_season_id"] and
         candidate["expansion_id"]==gear["expansion_id"],
         "SELECTED_REFRESH_SEASON_SCOPE_DRIFT")
    # An exact added-reagent registry is not proof of a combined inherent
    # variant. Reject overlap when the selected generation supplies that
    # evidence, without pinning unrelated added-only craft sessions.
    for row in candidate["items"]:
        need(row["item_id"] not in added_selected or
             common.inherent_variable_crafted_input(row) is None,
             "INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT")
    if not selected and not plain_selected and not existing_effect_selected and not variable_selected:
        need(pinned is None,"SELECTED_REFRESH_SOURCE_UNEXPECTED")
        return [],None
    # A newly discovered crafted-only physical ID is not by itself
    # proof of a current recipe. Do not expand that provisional path here.
    found=[r for r in candidate["items"]
           if (r["item_id"] in selected or
               (r["item_id"] in plain_selected and
                r.get("season_list_basis")=="SEALED_CONTEXT_FREE_EFFECT_OPTION") or
               (r["item_id"] in existing_effect_selected and
                existing_effect_option_extension(known[r["item_id"]],r)))
           and refreshed_special_source_eligible(r,gear["db2_display_season_id"])]
    found.extend(r for r in candidate["items"] if r["item_id"] in variable_selected and
                 r["item_id"] in known and
                 common.inherent_variable_crafted_input(r) is not None)
    found_ids={r["item_id"] for r in found}
    if not found:
        need(pinned is None,"SELECTED_REFRESH_PINNED_ITEM_UNAVAILABLE")
        return [],None
    if not (selected|variable_selected)<=found_ids:
        need(pinned is None,"SELECTED_REFRESH_PINNED_ITEM_UNAVAILABLE")
        return [],None
    found.sort(key=lambda x:x["item_id"])
    binding={"source_generation_sha256":refreshed["source_generation_sha256"],
             "selected_rows_sha256":hashlib.sha256(
                 canonical(found).encode("utf8")).hexdigest()}
    need(pinned is None or pinned==binding,"SELECTED_REFRESH_PINNED_ROW_DRIFT")
    return found,binding


def _retarget_fresh_user_inputs(*,inputs,user,compilation,installed_path):
    """Reuse a signed install without inheriting an earlier user's manual T."""
    # Signed v212 environment remains immutable; only the user session
    # retargets B/T. Original v096 checks source-owner proofs once more.
    positive_choice=(user.get(SEASON_ENCHANT_FIELD) in
                     positive_enchant.CHOICES and
                     _historical_exact_enchant_user_scope(
                         user,game_build=inputs["v216_numeric_preview"][
                             "calculation"]["game_build"],
                         revision=compilation.get("simc_revision")))
    original=inputs["v216_numeric_preview"]["calculation"]
    if installed_path is not None and (
            user["target"]["final_T"] is not None or positive_choice or
            original.get("manual_final_T_authoritative") is True):
        p=pathlib.Path(installed_path)
        need(p.is_file() and not p.is_symlink(),
             "FRESH_USER_T_INSTALLED_PATH_INVALID")
        doc,_=installed_manifest.read_json(p)
        installed_manifest.verify_fresh_installed_environment(doc)
        need(doc["manifest_sha256"]==compilation[
                 "verified_environment_install"]["manifest_sha256"] and
             original["base_B"]==doc["official_B"] and
             original["final_T"]==doc["official_T"] and
             (original.get("manual_final_T_authoritative") is True)==
                 (doc.get("manual_final_T_authoritative") is True) and
             original["J"]==doc["official_J"] and
             original["F"]==doc["official_F"] and
             original["fixed_O"]==doc["official_O"] and
             original["source_catalog_manifest_sha256"]==
                 doc["source_catalog_manifest_sha256"] and
             original["source_catalog_artifact_sha256"]==
                 doc["source_catalog_artifact_sha256"],
             "FRESH_USER_T_ORIGINAL_SOURCE_DRIFT")
        try:
            adjusted=(
                positive_enchant.project(
                    doc,user[SEASON_ENCHANT_FIELD],
                    manual_final_T=user["target"]["final_T"])
                if positive_choice else
                budget_contract.retarget_verified_install(
                    document=doc,manual_final_T=user["target"]["final_T"]))
        except budget_contract.SeasonBudgetBlocked as exc:
            raise UserScenarioBlocked(
                "FRESH_USER_T_FIXED_BUDGET_INVALID:"+str(exc)) from exc
        inputs=copy.deepcopy(inputs)
        inputs["v216_numeric_preview"]["calculation"].update({
            "base_B":adjusted["base_B"],
            "final_T":adjusted["final_T"],
            "manual_final_T_authoritative":
                user["target"]["final_T"] is not None,
            **({k:adjusted[k] for k in
                 ("fixed_E","effective_G","reference_B")}
               if positive_choice else {})})
    return inputs


class _SelectedPreparationItemMetadata:
    """Four bounded exact observations across static and final Start previews.

    A new preview re-authenticates the pinned receipt and item bytes. Only
    parsing is reused; no profile, mask, budget or admission is reused.
    The optional materialization and fresh parent launch plan replays may
    reuse only this exact parse. Never persisted or passed to a worker.
    """
    def __init__(self):
        self._entries={}

    def read(self,directory,item_ids):
        import v230_simc_item_metadata as source
        import v229_simc_only_source_seed as seed
        root=pathlib.Path(directory)
        ids=tuple(item_ids)
        key=(root.resolve(),ids)
        # Numeric equality is not exact ID identity (int == float/bool).
        # Non-integer requests must reach the original v230 validation.
        observed=(self._entries.get(key)
                  if all(type(i) is int for i in ids) else None)
        if observed is not None:
            receipt=json.loads(seed.bounded_read(root/seed.RECEIPT,2_000_000))
            if receipt.get("receipt_sha256")==observed["source_receipt_sha256"]:
                # Same validated receipt content, not merely a matching
                # label or mtime. Keep the original v230 raw-byte checks.
                original={k:v for k,v in receipt.items() if k!="receipt_sha256"}
                source.need(receipt["receipt_sha256"]==seed.digest(
                    seed.canonical(original).encode("utf8")),
                    "V230_SEED_RECEIPT_HASH_MISMATCH")
                meta=receipt.get("source_files",{}).get("item_data.inc")
                raw=seed.bounded_read(root/"item_data.inc",seed.MAX_ITEM_FILE)
                source.need(seed.digest(raw)==meta.get("sha256")==observed["source_sha256"] and
                    seed.git_blob(raw)==meta.get("git_blob_sha1"),
                    "V230_ITEM_DATA_BYTES_NOT_IN_PINNED_SEED")
                self._entries.pop(key,None)
                self._entries[key]=observed
                return copy.deepcopy(observed)
        # New exact scope or receipt: run the unchanged authoritative parser.
        observed=source.from_seed(directory=directory,item_ids=list(ids),allow_missing=True)
        self._entries.pop(key,None)
        self._entries[key]=copy.deepcopy(observed)
        if len(self._entries)>4:
            self._entries.pop(next(iter(self._entries)))
        return observed

    def view(self,item_ids):
        from v216_environment_build_coordinator import _SelectedEnchantMetadataView
        preparation=self

        class PreviewView(_SelectedEnchantMetadataView):
            def read(self,directory,selected_ids):
                need(bool(self.item_ids) and set(selected_ids)<=set(self.item_ids),
                     "V216_SELECTED_ENCHANT_BATCH_SCOPE_DRIFT")
                key=pathlib.Path(directory).resolve()
                if key not in self._by_directory:
                    self._by_directory[key]=preparation.read(directory,self.item_ids)
                return self._by_directory[key]

        return PreviewView(item_ids)


class _RequestSelectedEnchantSourceConsumer:
    """Internal callable; batch scope is populated only from final v098 rows."""
    def __init__(self,consume,metadata_factory):
        self.consume=consume
        self.metadata_factory=metadata_factory
        self.metadata_view=None

    def read_socket_metadata(self,directory,item_ids,*,_projected=None):
        """Share one authenticated final physical item scan within this preview.

        The socket owner verifies build/revision and source receipts before
        continuing. The enchant owner still checks its own exact masks and
        the same pinned identity. No observation survives this consumer.
        """
        view=self.metadata_factory(item_ids)
        if _projected is not None:
            # Internal authenticated projection matches this exact scope.
            # The original v216 mask consumer still checks each ID/slot.
            need(view.item_ids==tuple(sorted(set(item_ids))) and
                 set(r["item_id"] for r in _projected["items"]) |
                 set(_projected["missing_item_ids"])==set(view.item_ids),
                 "B8_SELECTED_ITEM_PROJECTION_EXACT_SCOPE_DRIFT")
            view._by_directory[pathlib.Path(directory).resolve()]=_projected
        observed=view.read(directory,item_ids)
        self.metadata_view=view
        return observed

    def prepare_final_rows(self,rows,choice):
        need(type(rows) is dict,"FRESH_FINAL_USER_ENCHANT_PHYSICAL_ITEM_REQUIRED")
        ids=set()
        for slot,eid in choice.items():
            item=rows.get(slot)
            need(type(slot) is str and type(eid) is int and eid>0
                 and type(item) is dict and type(item.get("item_id")) is int
                 and item["item_id"]>0,
                 "FRESH_FINAL_USER_ENCHANT_PHYSICAL_ITEM_REQUIRED")
            ids.add(item["item_id"])
        if self.metadata_view is None or not ids.issubset(self.metadata_view.item_ids):
            self.metadata_view=self.metadata_factory(ids)

    def __call__(self,slot,item_id,enchant_id):
        view=self.metadata_view
        # A single enchant without a socket scan keeps the original strict
        # lookup. A changed physical ID outside the shared scope cannot use it.
        if view is not None and item_id not in view.item_ids:
            view=None
        return self.consume(slot,item_id,enchant_id,view)


def _request_selected_enchant_source_consumer(*, user, installed_path,
                                               environment_result, compilation,
                                               preparation_item_metadata=None):
    """Reuse the existing aggregate registration lookup within one preview.

    Final physical slot/ItemID and sealed source masks are still checked
    independently by v216. Never cache a registration across user requests.
    """
    if installed_path is None or SEASON_ENCHANT_FIELD not in user:
        return None
    import v216_environment_build_coordinator as source_owner
    installed_doc,_=installed_manifest.read_json(installed_path)
    recovered_by_id=None
    def consume(slot,item_id,enchant_id,metadata_view):
        nonlocal recovered_by_id
        if recovered_by_id is None:
            choices=user.get(SEASON_ENCHANT_FIELD)
            # The final-row consumer owns per-slot input validation. Do not
            # let malformed values enter the registration resolver.
            requested={eid for eid in choices.values()
                       if type(eid) is int and eid>0} if type(choices) is dict else set()
            recovered_by_id=installed_manifest.recovered_enchants_for_selection(
                installed_path,installed_doc,requested)
        recovered=recovered_by_id.get(enchant_id)
        selected_environment=environment_result
        selected_compilation=compilation
        if recovered is not None:
            physical=recovered["registry"]["physical_source"]
            root=pathlib.Path(compilation["stage_root"])
            selected_environment={**environment_result,
                "fresh_permanent_enchant_item_source":{
                    "status":"PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
                    "candidate_path":str(root/physical["relative_path"]),
                    "source_stage":{"stage_id":physical["stage_id"],
                        "receipt_sha256":physical["receipt_sha256"],
                        "output_paths":{"candidate":physical["relative_path"]}}}}
            if recovered.get("supplemental") is not True:
                from v241_fresh_source_stage_adapter import generation_paths
                selected_compilation={**compilation,"source_catalog_path":str(
                    root/generation_paths(False)["v213"][1])}
        return source_owner._fresh_first_sealed_representative_enchant_mask_preview(
            collected=selected_environment,compilation=selected_compilation,
            selected_user_item={"slot":slot,"item_id":item_id},
            selected_enchant_id=enchant_id,
            **({"metadata_view":metadata_view} if metadata_view is not None else {}))
    return _RequestSelectedEnchantSourceConsumer(
        consume,preparation_item_metadata.view if preparation_item_metadata is not None
        else source_owner._SelectedEnchantMetadataView)


def _read_final_socket_metadata(*, directory, ids, selected_enchant_consumer,
        preparation_item_metadata, environment_result, compilation, scope,
        projection_anchor, build, revision):
    """Share only authenticated exact final physical IDs in this preview."""
    import v230_simc_item_metadata as item_source
    projected=None
    if projection_anchor is not None:
        import ssfindout_selected_item_projection as projection
        projected=projection.try_read(directory=directory,item_ids=ids,
            environment_result=environment_result,stage_root=compilation["stage_root"],
            installed_scope=scope,verified_stage_anchor=projection_anchor,
            build=build,revision=revision)
    if isinstance(selected_enchant_consumer,_RequestSelectedEnchantSourceConsumer):
        return selected_enchant_consumer.read_socket_metadata(
            directory,ids,**({"_projected":projected} if projected is not None else {}))
    if projected is not None:
        return projected
    if preparation_item_metadata is not None:
        return preparation_item_metadata.read(directory,ids)
    return item_source.from_seed(directory=directory,item_ids=ids,allow_missing=True)


@preparation_import_scope()
def preview_from_environment_build(user,folder,binary,revision,*,
                                   environment_result,season_settings=None,
                                   season_controls=None,
                                   selected_static_cache_path=None,
                                   exploration_policy=None,
                                   static_special_probe_only=False,
                                   plain_trinket_probe_only=False,
                                   plain_static_cache_path=None,
                                   allow_existing_effect_refresh=True,
                                   _defer_selected_session_key=False,
                                   _selected_cache_consumer=None,
                                   _prepare_timing=None,
                                   _preparation_item_metadata=None,
                                   _plan_replay_item_metadata=None,
                                   _selected_item_observation_consumer=None,
                                   _selected_item_projection_anchor=None):
    """Normal v216 source → v098 preview without manual gear/tier/J/F bundling.

    The v216 zero-history Build already compiles v191/v213 gear/tier and
    calculates selected exact G/J/F/O with original v222. Keep those single
    sources; require separate season-native profile settings until a verified
    automatic settings producer exists. No session, Native, Policy A or READY.
    """
    need(type(environment_result) is dict and
         environment_result.get("normal_build_entry") is True and
         type(environment_result.get("zero_history_build")) is dict and
         environment_result["zero_history_build"].get("environment_ready")
             in (False,True),
         "SEASON_V216_NORMAL_BUILD_UNADMITTED_RESULT_REQUIRED")
    compilation=environment_result.get("source_compilation")
    need(type(compilation) is dict,
         "SEASON_V216_ORIGINAL_SOURCE_COMPILATION_REQUIRED")
    installed_path=None
    if environment_result["zero_history_build"]["environment_ready"] is True:
        installed=compilation.get("verified_environment_install")
        need(type(installed) is dict
             and installed.get("environment_ready") is True
             and installed.get("environment_installed") is True
             and installed.get("status")==
                 "FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY"
             and type(installed.get("stage_output_path")) is str,
             "SEASON_V216_READY_WITHOUT_ORIGINAL_FRESH_INSTALL")
        installed_path=installed["stage_output_path"]
    selected_items=bool(user.get("special_items") or user.get("embellishments"))
    need(_preparation_item_metadata is None or (
         type(_preparation_item_metadata) is _SelectedPreparationItemMetadata and
         selected_items and installed_path is not None and
         allow_existing_effect_refresh and
         (static_special_probe_only or _defer_selected_session_key)),
         "B8_PREPARATION_ITEM_METADATA_SELECTED_START_ONLY")
    # Internal plan-only v436 materialization or fresh parent launch
    # replay may borrow pure parsed item metadata. Reauthenticate receipt and raw
    # bytes on each hit; all profile, budget and source checks run again.
    need(_plan_replay_item_metadata is None or (
         type(_plan_replay_item_metadata) is _SelectedPreparationItemMetadata and
         _preparation_item_metadata is None and selected_items and
         installed_path is not None and selected_static_cache_path is not None and
         not allow_existing_effect_refresh and not _defer_selected_session_key and
         not static_special_probe_only and not plain_trinket_probe_only and
         callable(_selected_cache_consumer)),
         "B8_PLAN_REPLAY_ITEM_METADATA_SCOPE")
    if _plan_replay_item_metadata is not None:
        _preparation_item_metadata=_plan_replay_item_metadata
    # Only the authenticated, fresh selected v096 joint replay may capture
    # exact socket metadata for this same invocation's later geometry.
    need(_selected_item_observation_consumer is None or (
         callable(_selected_item_observation_consumer) and selected_items and
         installed_path is not None and selected_static_cache_path is not None and
         not allow_existing_effect_refresh and not _defer_selected_session_key and
         not static_special_probe_only and not plain_trinket_probe_only and
         _preparation_item_metadata is None and callable(_selected_cache_consumer)),
         "B8_SELECTED_ITEM_OBSERVATION_SCOPE")
    need(_selected_item_projection_anchor is None or (
         _selected_item_observation_consumer is not None and
         type(_selected_item_projection_anchor) is str and
         budget_contract.SHA.fullmatch(_selected_item_projection_anchor) is not None),
         "B8_SELECTED_ITEM_PROJECTION_SCOPE")
    # Internal web plan may leave v435 generation to the actual v106 store.
    # Standalone previews and independent v096 replay keep the default.
    need(type(_defer_selected_session_key) is bool and
         (not _defer_selected_session_key or
          (selected_items and not static_special_probe_only and
           not plain_trinket_probe_only)),
         "B8_DEFERRED_SESSION_KEY_SELECTED_WEB_SCOPE")
    need(_selected_cache_consumer is None or (
         callable(_selected_cache_consumer) and selected_items and
         installed_path is not None and selected_static_cache_path is not None and
         not _defer_selected_session_key and not static_special_probe_only and
         not plain_trinket_probe_only and not allow_existing_effect_refresh),
         "B8_SELECTED_CACHE_CONSUMER_RUNTIME_REPLAY_SCOPE")
    need(type(plain_trinket_probe_only) is bool and
         (not plain_trinket_probe_only or (installed_path is not None and
          not selected_items and not static_special_probe_only and
          plain_static_cache_path is None)),
         "PLAIN_TRINKET_PROBE_REQUIRES_INSTALLED_PLAIN_PROFILE")
    need(plain_static_cache_path is None or (installed_path is not None and
         not selected_items and not static_special_probe_only and
         not plain_trinket_probe_only and selected_static_cache_path is None),
         "PLAIN_STATIC_CACHE_REQUIRES_INSTALLED_PLAIN_PROFILE")
    if plain_trinket_probe_only:
        static_special_probe_only=True
    if static_special_probe_only:
        need(installed_path is not None and (selected_items or plain_trinket_probe_only)
             and selected_static_cache_path is None,
             "STATIC_SPECIAL_PROBE_REQUIRES_VERIFIED_INSTALL")
    if selected_items and (installed_path is None or
                           (selected_static_cache_path is None and
                            not static_special_probe_only)):
        return {
            "schema":"v433_v098_selected_user_physical_budget_preflight_v1",
            "status":"B8_SELECTED_VERIFIED_INSTALL_OR_EXACT_CACHE_PENDING",
            "missing":([
                "B8_SELECTED_FRESH_V212_INSTALLED_SOURCE_REQUIRED"
                ] if installed_path is None else [])+([
                "B8_SELECTED_EXACT_V046_CACHE_REQUIRED"
                ] if selected_static_cache_path is None else []),
            "user_session_created":False,
            "native_calls":0,"network_calls":0,
            "native_execution_authorized":False,
        }
    originals=compilation.get("v191_original_gear_tier_source_paths")
    inputs=compilation.get("v098_source_only_profile_inputs_unadmitted")
    missing=[]
    if compilation.get("status")!="FRESH_V191_V211_V213_COMPILED_UNADMITTED":
        missing.append("ORIGINAL_V191_V213_COMPILATION_PENDING")
    if originals is None:
        missing.append("ORIGINAL_V191_GEAR_TIER_PATHS_PENDING")
    if inputs is None:
        missing.append("SELECTED_V222_GJFO_PROFILE_INPUTS_PENDING")
    need(season_settings is None or season_controls is None,
         "SEASON_SETTINGS_AMBIGUOUS_EXPLICIT_AND_DERIVED")
    derived_settings=None
    if _prepare_timing is not None:_prepare_timing("V098_SETTINGS_BEGIN")
    if season_settings is None and inputs is not None:
        derived_settings=_season_settings_from_v216(
            compilation=compilation,numeric_inputs=inputs,
            controls=season_controls,need=need)
        if derived_settings["settings"] is not None:
            season_settings=derived_settings["settings"]
        else:
            missing.extend(derived_settings["missing"])
    elif season_settings is None:
        missing.append("SEASON_SPECIFIC_GEM_AND_CONSUMABLE_SETTINGS_PENDING")
    if missing:
        return {"schema":"v098_v216_auto_source_preview_bridge_v1",
                "status":"V216_TO_V098_SOURCE_PROFILE_PENDING",
                "missing":sorted(set(missing)),
                "environment_ready":False,"native_calls":0,
                "network_calls":0,"user_session_created":False}
    need(type(originals) is dict and
         set(originals)=={"catalog","gear","tier"} and
         originals["catalog"]==compilation.get("source_catalog_path") and
         type(inputs) is dict and
         inputs.get("schema")=="v098_internal_season_profile_inputs_v1" and
         type(inputs.get("v216_numeric_preview")) is dict,
         "SEASON_V216_SOURCE_PATHS_OR_INPUTS_DRIFT")
    if _prepare_timing is not None:_prepare_timing("V098_RETARGET_BEGIN")
    inputs=_retarget_fresh_user_inputs(
        inputs=inputs,user=user,compilation=compilation,installed_path=installed_path)
    numeric=inputs["v216_numeric_preview"]
    calc=numeric.get("calculation")
    need(numeric.get("schema")==
             "v216_zero_history_selected_v222_numeric_preview_v1" and
         numeric.get("status")==
             "SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED" and
         numeric.get("numeric_preview_only") is True and
         numeric.get("environment_ready") is False and
         type(calc) is dict and calc.get("numeric_preview_only") is True and
         calc.get("simc_revision")==compilation.get("simc_revision") and
         type(calc.get("J")) is int and calc["J"]>0 and
         type(calc.get("F")) is int and calc["F"]>0,
         "SEASON_V216_NUMERIC_GJFO_SOURCE_NOT_RECONCILED")
    need(type(season_settings) is dict and
         type(season_settings.get("default_consumables")) is dict and
         season_settings["default_consumables"].get("gem_budget_J")==calc["J"] and
         season_settings["default_consumables"].get("flask_budget_F")==calc["F"],
         "SEASON_V216_SETTINGS_J_F_DRIFT")
    # Read the ORIGINAL same-build files selected by v274. v098.build will
    # immediately recheck their v191 raw SHA / actual v213 manifest identity,
    # so a forged season label or file edit cannot become a runnable manifest.
    if _prepare_timing is not None:_prepare_timing("V098_GEAR_TIER_READ_BEGIN")
    docs={}
    for name in ("gear","tier"):
        path=pathlib.Path(originals[name]).expanduser()
        need(path.is_file() and not path.is_symlink() and
             0<path.stat().st_size<=12_000_000,
             "SEASON_V216_ORIGINAL_GEAR_TIER_FILE_MISSING")
        try:
            docs[name]=json.loads(path.read_text(encoding="utf8"))
        except (OSError,ValueError,UnicodeError) as exc:
            raise UserScenarioBlocked(
                "SEASON_V216_ORIGINAL_GEAR_TIER_JSON_INVALID") from exc
    need(docs["gear"].get("season_build")==calc.get("game_build") and
         docs["tier"].get("retail_build")==calc.get("game_build") and
         type(user) is dict and type(user.get("target")) is dict and
         user["target"].get("ilevel")==calc.get("target_ilevel"),
         "SEASON_V216_GEAR_TIER_BUILD_OR_USER_TARGET_DRIFT")
    # v169 requires only these measured numeric components from v222; do
    # not manufacture legacy J138/F165, high-quality approval or oil values.
    budget={"schema":"v165_current_season_chmv_consumables_v1",
            "retail_build":calc["game_build"],
            "ordinary_gem":{"total_J":calc["J"]},
            "flasks":{"total_F":calc["F"]}}
    bundle={"schema":"v098_internal_season_source_bundle_v1",
            **docs,"budget":budget,"settings":copy.deepcopy(season_settings)}
    if _prepare_timing is not None:_prepare_timing("V098_REPRESENTATIVE_SOURCE_BEGIN")
    one_spec_candidate=None
    if installed_path is not None:
        source=environment_result.get("fresh_one_spec_simc_representative")
        root=pathlib.Path(compilation["stage_root"]).resolve()
        need(type(source) is dict and
             type(source.get("candidate_path")) is str,
             "FRESH_V232_INSTALLED_G_ORIGINAL_CANDIDATE_PATH_MISSING")
        path=pathlib.Path(source["candidate_path"]).expanduser()
        need(path.is_file() and not path.is_symlink()
             and path.resolve().is_relative_to(root)
             and 0<path.stat().st_size<=12_000_000,
             "FRESH_V232_INSTALLED_G_CANDIDATE_OUTSIDE_ORIGINAL_STAGE")
        try:
            one_spec_candidate=json.loads(path.read_text("utf8"))
        except (OSError,ValueError,UnicodeError) as exc:
            raise UserScenarioBlocked(
                "FRESH_V232_INSTALLED_G_ORIGINAL_JSON_INVALID") from exc
        one_spec_candidate,other_spec_general_source=(
            _choose_user_specific_fresh_G_source(
                one_spec_candidate,user=user,calculation=calc))
        if other_spec_general_source:
            one_spec_candidate=_select_v216_source_only_user_spec(
                one_spec_candidate,user=user,
                environment_result=environment_result,calculation=calc)
    else:
        other_spec_general_source=False
    # Final item/hand must be read AFTER v101 applied user equipment.
    # This callback is internal Python only, never a browser-supplied proof.
    if _prepare_timing is not None:_prepare_timing("V098_OPTION_SOURCE_BEGIN")
    selected_enchant_consumer=_request_selected_enchant_source_consumer(
        user=user,installed_path=installed_path,
        environment_result=environment_result,compilation=compilation,
        **({"preparation_item_metadata":_preparation_item_metadata}
           if _preparation_item_metadata is not None else {}))
    refresh_rows,refresh_binding=([],None)
    if installed_path is not None and (user.get("special_items") or user.get("embellishments")):
        # The same scoped exact-byte import observations are useful BEFORE
        # A7 computes its source-code closure, not only at final v218 identity.
        # All current source bytes, local import resolution and receipts are
        # still checked; unsupported interpreters retain the original memo.
        from v218_v098_profile_stage_adapter import _profile_import_memo
        _profile_import_memo(pathlib.Path(__file__).resolve().parent)
        refresh_rows,refresh_binding=_selected_refresh_special_source(
            user=user,gear=docs["gear"],
            stage_root=pathlib.Path(originals["catalog"]).resolve().parent.parent,
            pinned=environment_result.get("selected_refresh_binding"),
            allow_existing_effect_refresh=allow_existing_effect_refresh)
    if installed_path is not None and docs["gear"].get("items") and user.get("trinkets"):
        # Enforce exact observed trinket limits before selected profile or
        # DPS work. Do not mutate any installed receipt, gear input or key.
        import v216_environment_build_coordinator as owner
        stage_root=pathlib.Path(originals["catalog"]).resolve().parent.parent
        trinket_ids={r["item_id"] for r in user["trinkets"]}
        known_trinkets={r["item_id"]:r for r in docs["gear"]["items"]
                        if r["item_id"] in trinket_ids and r.get("category")=="trinket"}
        # A newly admitted trinket uses the same existing A7 source as the
        # menu, not a guess that it is non-crafted. No discovery or writes.
        if trinket_ids-set(known_trinkets):
            refreshed=owner.read_sealed_selectable_gear_generation(
                stage_root=stage_root,build=docs["gear"]["season_build"])
            candidate=(refreshed or {}).get("candidate",{})
            if all(candidate.get(k)==docs["gear"].get(k) for k in
                   ("season_build","db2_display_season_id","expansion_id")):
                known_trinkets.update({r["item_id"]:r for r in candidate.get("items",[])
                    if r["item_id"] in trinket_ids-set(known_trinkets) and
                       r.get("category")=="trinket"})
        crafted_ids=(trinket_ids-set(known_trinkets))|{
            i for i,r in known_trinkets.items() if
            {"crafted_fixed_gear","selectable_stat_craft"}.intersection(
                set(r.get("source_kinds",[]))|
                {e.get("source") for e in r.get("source_evidence",[])})}
        limits=owner.read_trinket_equipment_limits(
            stage_root=stage_root,build=docs["gear"]["season_build"],
            item_ids=trinket_ids,crafted_ids=crafted_ids)
        if limits:
            indexed={r["item_id"]:r for r in docs["gear"]["items"]}
            indexed.update({r["item_id"]:r for r in refresh_rows})
            common.validate_combined_inherent_embellishments(
                user,indexed,need,trinket_limits=limits)
    def final_socket_source(rows,scope):
        # Only reached for a changed exact J owner. Authenticate the same
        # pinned item_data once for all final nontrinket physical IDs.
        import v216_environment_build_coordinator as owner
        seed=environment_result.get("fresh_lazy_full_pinned_simc_item_source") or {}
        need(bool(seed.get("source_dir")),"FINAL_SOCKET_PINNED_ITEM_SOURCE_REQUIRED")
        ids=sorted({r["item_id"] for s,r in rows.items()
                    if not s.startswith("trinket")})
        try:
            observed=_read_final_socket_metadata(directory=seed["source_dir"],ids=ids,
                selected_enchant_consumer=selected_enchant_consumer,
                preparation_item_metadata=_preparation_item_metadata,
                environment_result=environment_result,compilation=compilation,scope=scope,
                projection_anchor=_selected_item_projection_anchor,build=calc["game_build"],
                revision=revision)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            raise UserScenarioBlocked("FINAL_SOCKET_PINNED_ITEM_SOURCE_INVALID") from exc
        need(observed["game_build"]==calc["game_build"] and
             observed["simc_revision"]==revision and
             observed["source_sha256"]==one_spec_candidate.get("item_data_sha256") and
             observed["source_receipt_sha256"]==one_spec_candidate.get(
                 "source_seed_receipt_sha256"),
             "FINAL_SOCKET_PINNED_ITEM_SOURCE_SHA_DRIFT")
        if _selected_item_observation_consumer is not None:
            _selected_item_observation_consumer(seed["source_dir"],observed)
        projection=owner._fresh_socket_bonus_source_projection(
            collected=environment_result,compilation=compilation,final_rows=rows,
            installed_socket_scope=scope)
        bonus_rows={}
        if type(projection) is dict and projection.get("status")==(
                "SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY"):
            for row in projection["selected_rows"]:
                bonus_rows[row["item_id"]]=row["candidate_bonus_lists"]
        return {r["item_id"]:r for r in observed["items"]},bonus_rows
    # Unmarked historical v436 replays retain their old layout algorithm.
    # New selected manifests pin the composition version if actually used.
    composition_version=environment_result.get("selected_effect_socket_composition_version")
    need(composition_version is None or
         (type(composition_version) is int and composition_version==1),
         "SELECTED_EFFECT_SOCKET_COMPOSITION_VERSION_INVALID")
    allow_effect_socket_composition=(allow_existing_effect_refresh or
                                     composition_version==1)
    def recover_final_socket_source(rows,scope):
        import v216_environment_build_coordinator as owner
        effects=(_selected_context_free_effect_socket_proofs(
            user=user,rows=rows,gear=docs["gear"],refresh_rows=refresh_rows)
            if allow_effect_socket_composition else {})
        ids={r["item_id"] for slot,r in rows.items()
             if not slot.startswith("trinket") and
             "redirected_base_stats" not in r["options"] and
             ("bonus_id" not in r["options"] or slot in effects)}
        diagnostic={}
        recovered=owner.recover_final_socket_bonus_rows(
            stage_root=compilation["stage_root"],build=scope["game_build"],item_ids=ids,
            diagnostic=diagnostic)
        return recovered,diagnostic
    if _prepare_timing is not None:_prepare_timing("V098_PROFILE_BUDGET_BUILD_BEGIN")
    result=build(user,folder,binary,revision,
                 **({"static_cache_path":plain_static_cache_path} if plain_static_cache_path is not None else {}),
                 **({"plain_trinket_probe_only":True} if plain_trinket_probe_only else {}),
                 **({"final_socket_source_consumer":final_socket_source,
                     "final_socket_source_recovery_consumer":recover_final_socket_source,
                     "allow_effect_socket_composition":allow_effect_socket_composition}
                    if installed_path is not None and selected_items else {}),
                 **({"selected_refresh_rows":refresh_rows,
                     "selected_refresh_binding":refresh_binding} if refresh_rows else {}),
                 selected_user_enchant_source_consumer=selected_enchant_consumer,
                 current_season_product=True,
                 # The v529 selected permanent enchant must read only the
                 # *installed* exact v213 catalog, not historical 70575.
                 # Unenchanted existing sessions keep their original args.
                 source_catalog_path=(
                     compilation["source_catalog_path"]
                     if SEASON_ENCHANT_FIELD in user else None),
                 season_source_bundle=bundle,
                 season_original_source_paths=originals,
                 season_profile_inputs=inputs,
                 season_socket_plan=(derived_settings.get(
                     "v271_socket_plan_unadmitted")
                     if derived_settings is not None else None),
                 fresh_installed_environment_path=installed_path,
                 season_physical_one_spec_candidate=one_spec_candidate,
                 season_selected_static_cache_path=(
                     selected_static_cache_path if selected_items else None),
                 exploration_policy=exploration_policy,
                 **({"_selected_cache_consumer":_selected_cache_consumer}
                    if _selected_cache_consumer is not None else {}),
                 **({"static_special_probe_only":True}
                    if static_special_probe_only else {}))
    if refresh_binding is not None:
        result["selected_refresh_binding"]=refresh_binding
    if static_special_probe_only:
        if _prepare_timing is not None:_prepare_timing("V098_PROFILE_BUDGET_BUILD_END")
        return result
    # The selected v434 profile+budget must never inherit the old v106
    # session folder/DPS cache key. This is an identity-only preview.
    if _prepare_timing is not None:_prepare_timing("V098_PROFILE_BUDGET_BUILD_END")
    if selected_items and not _defer_selected_session_key:
        if _prepare_timing is not None:_prepare_timing("V435_SESSION_IDENTITY_BEGIN")
        result=_attach_selected_future_session_identity_unadmitted(
            user=user,binary=binary,revision=revision,
            cache_path=selected_static_cache_path,
            compilation=compilation,result=result)
        if _prepare_timing is not None:_prepare_timing("V435_SESSION_IDENTITY_END")
    proof=result["original_v191_gear_tier_source_unadmitted"]
    need(proof["source_catalog_artifact_sha256"]==
             calc.get("source_catalog_artifact_sha256") and
         proof["source_catalog_manifest_sha256"]==
             calc.get("source_catalog_manifest_sha256"),
         "SEASON_V216_GJFO_SOURCE_CATALOG_SHA_DRIFT")
    return {**result,
            "v216_to_v098_auto_source_linked_preview":True,
            "fresh_installed_v212_source_reused":installed_path is not None,
            "fresh_general_G_reference_used_for_other_spec":
                other_spec_general_source,
            "fresh_selected_spec_exact_native_G_not_claimed":
                other_spec_general_source,
            "user_dps_executed":False,
            "season_settings_source_admitted_here":False,
            "verified_user_default_options_registered":False,
            "season_settings_physical_gem_flask_assembled_unadmitted":
                derived_settings is not None,
            "existing_v271_variable_socket_connected_unadmitted":
                derived_settings is not None and
                derived_settings.get("v271_socket_plan_unadmitted") is not None,
            "optional_omnium_module_active_in_profile":
                season_settings["default_consumables"]["omnium_talents"]
                is not None,
            "v216_preflight_sha256":compilation.get("preflight_sha256")}




def materialize_selected_verified_environment(*,user,folder,binary,revision,
                                             environment_result,
                                             selected_static_cache_path,
                                             season_controls=None,
                                             exploration_policy=None,
                                             preview_result=None,
                                             _prepare_timing=None,
                                             _plan_replay_item_metadata=None):
    """v436: write an EXACT independently replayable selected v096 manifest.

    This is the internal selected-only counterpart to the original plain
    season writer, not a new Native engine or public gear recommendation.
    The caller must use the separate v435 selected-session key as folder.
    The v096.source() will independently replay all upstream originals and
    v217 at plan time and before every Native/resume execution.
    """
    folder=pathlib.Path(folder).expanduser().resolve()
    need(folder.name=="generated" and
         isinstance(selected_static_cache_path,(str,pathlib.Path)),
         "B8_SELECTED_V436_GENERATED_DIR_AND_CACHE_REQUIRED")
    cache=pathlib.Path(selected_static_cache_path).expanduser().resolve()
    need(cache.is_file() and not cache.is_symlink(),
         "B8_SELECTED_V436_STATIC_CACHE_REQUIRED")
    # The already-generated web preview can be reused; source() independently
    # replays the originals after files are written. No second preliminary
    # source scan is necessary when the caller already has its sealed result.
    result=(preview_result if preview_result is not None else
        preview_from_environment_build(
            user,folder,binary,revision,
            environment_result=environment_result,
            season_controls=season_controls,
            selected_static_cache_path=cache,
            exploration_policy=exploration_policy))
    future=result.get("v435_future_v106_session_key_unadmitted")
    need(result.get("status")==
             "B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED"
         and type(future) is dict and
         future.get("native_execution_authorized") is False
         and folder.parent.name==future.get("session_key_preview")
         and type(result.get("selected_fillers_source_only")) is list,
         "B8_SELECTED_V436_SOURCE_REPLAY_OR_SESSION_ID_REQUIRED")
    installation=environment_result["source_compilation"][
        "verified_environment_install"]
    receipt_path=pathlib.Path(installation["stage_output_path"]).resolve()
    need(receipt_path.is_file() and not receipt_path.is_symlink(),
         "B8_SELECTED_V436_INSTALLED_FILE_REQUIRED")
    import v212_environment_manifest as installed_manifest
    installed_doc,_=installed_manifest.read_json(receipt_path)
    installed_manifest.verify_fresh_installed_environment(installed_doc)
    need(installed_doc["manifest_sha256"]==installation["manifest_sha256"]==
             result["budget_preflight"]["installed_v212_manifest_sha256"],
         "B8_SELECTED_V436_INSTALLED_AND_G_BUDGET_SHA_DRIFT")
    selected_inputs=environment_result["source_compilation"][
        "v098_source_only_profile_inputs_unadmitted"]
    replay_environment=environment_result
    if result.get("selected_refresh_binding") is not None:
        replay_environment={**environment_result,
            "selected_refresh_binding":copy.deepcopy(result["selected_refresh_binding"])}
    if (result.get("final_J_socket_layout") or {}).get("effect_socket_composition_version")==1:
        replay_environment={**replay_environment,
            "selected_effect_socket_composition_version":1}
    raw_replay={
        "schema":"v436_selected_fresh_v098_replay_v1",
        "user":user,
        "environment_result":replay_environment,
        "season_controls":season_controls,
        "selected_final_source_sha256":
            result["final_source_identity_sha256"],
        "selected_v435_identity_sha256":future["identity_sha256"]}
    replay_text=canonical(raw_replay)+"\n"
    need(len(replay_text.encode("utf8"))<=12_000_000,
         "B8_SELECTED_V436_REPLAY_MAX_SIZE")
    manifest_source={
        "schema":entry.SELECTED_FRESH_SEASON_SCHEMA,
        "installed_environment_path":str(receipt_path),
        "installed_manifest_sha256":installed_doc["manifest_sha256"],
        "selected_replay_file":"v436_selected_source_replay.json",
        "selected_replay_sha256":hashlib.sha256(
            replay_text.encode("utf8")).hexdigest(),
        "oil_by_hand":copy.deepcopy(result["budget_preflight"].get(
            "selected_measured_oil_by_hand",selected_inputs["oil_by_hand"])),
        "selected_v435_identity_sha256":future["identity_sha256"]}
    typed=result["v096_typed_input_unadmitted"]
    manifest={
        "schema":entry.SCHEMA,
        "profile_simc":"profile.simc",
        "scenario_json":"scenario.json",
        "fillers_json":"fillers.json",
        "static_cache_json":str(cache),
        "weapon_layout":result["selected_weapon_layout_source_only"],
        "oil_hands":list(user["oil_hands"]),
        "flask_F":typed["flask_F"],
        "seed_targets_B":result["seed_targets_B_unadmitted"],
        "native_binary":str(pathlib.Path(binary).expanduser().resolve()),
        "native_revision":revision,
        "output_dir":"simc_results",
        "scouts":1,"material_scouts":1,
        "native_limit":6,"step":100,"cancel_file":"CANCEL",
        entry.SELECTED_FRESH_SEASON_FIELD:manifest_source,
        **({entry.JOINT_FIELD:copy.deepcopy(user[entry.JOINT_FIELD])}
           if entry.JOINT_FIELD in user else {}),
        **({entry.EXPLORATION_FIELD:exploration_policy}
           if exploration_policy is not None else {})
    }
    _bind_external_rating_policy(manifest,folder,current_product=True)
    file_contents={
        "v436_selected_source_replay.json":replay_text,
        "profile.simc":result["profile_simc"],
        "scenario.json":canonical(typed["scenario"])+"\n",
        "fillers.json":canonical(
            result["selected_fillers_source_only"])+"\n",
        "manifest.json":canonical(manifest)+"\n"}
    # Match existing v098's no-overwrite discipline before any writes.
    for name,text_data in file_contents.items():
        target=folder/name
        need(not target.is_symlink() and
             (not target.exists() or
              target.is_file() and
              target.read_bytes()==text_data.encode("utf8")),
             "B8_SELECTED_V436_EXISTING_FILE_CHANGED:"+name)
    for name,text_data in file_contents.items():
        put_once(folder/name,text_data)
    if _prepare_timing is not None:_prepare_timing("V436_INDEPENDENT_SOURCE_REPLAY_BEGIN")
    plan=entry.run_manifest(folder/"manifest.json",plan_only=True,
        **({"_plan_replay_item_metadata":_plan_replay_item_metadata}
           if _plan_replay_item_metadata is not None else {}),
        **({"_prepare_timing":_prepare_timing} if _prepare_timing is not None else {}))
    if _prepare_timing is not None:_prepare_timing("V436_INDEPENDENT_SOURCE_REPLAY_END")
    need(plan["budget_source"]=="ADMITTED_SELECTED_FRESH_SEASON_B8_V436"
         and plan["base_B"]==typed["base_B"]
         and plan["final_T"]==typed["final_T"]
         and plan["source_profile_sha256"]==
             result["source_profile_sha256"]
         and plan["selected_v435_identity_sha256"]==
             future["identity_sha256"],
         "B8_SELECTED_V436_NATIVE_PLAN_SOURCE_DRIFT")
    return {
        "schema":SCHEMA,
        "status":"READY_SELECTED_SOURCE_LOCKED_V096_MANIFEST_ZERO_NATIVE",
        "generated_manifest":str(folder/"manifest.json"),
        "plan":plan,
        "v435_selected_session_key":future["session_key_preview"],
        "v435_selected_session_identity_sha256":future["identity_sha256"],
        "source_profile_sha256":result["source_profile_sha256"],
        "runtime_manifest_created":True,
        "new_native_calls":0,
        "network_calls":0}


def run_from_verified_environment_build(user,folder,binary,revision,*,
                                        environment_result,
                                        season_controls=None,
                                        exploration_policy=None,
                                        execute=False,cache_only=False,
                                        open_folder=False,plain_static_cache_path=None):
    """One already-built season -> original v098/v096/v094, no extra G/F Native.

    The original v216/v217/v212 install is checked by v096 before the
    manifest is materialized. Only execution (not planning) invokes SimC.
    No synthetic source-only preview may authorize an adaptive run.
    """
    result=preview_from_environment_build(
        user,folder,binary,revision,environment_result=environment_result,
        season_controls=season_controls,
        exploration_policy=exploration_policy,
        **({"plain_static_cache_path":plain_static_cache_path}
           if plain_static_cache_path is not None else {}))
    if not execute:
        return result
    need(result.get("status")=="READY_SOURCE_BOUND_SEASON_MANIFEST_ZERO_NATIVE"
         and result.get("fresh_v212_installed_proof_reused") is True
         and type(result.get("generated_manifest")) is str,
         "FRESH_SEASON_INSTALLED_NATIVE_SOURCE_NOT_READY")
    actual=entry.run_manifest(
        result["generated_manifest"],cache_only=cache_only,
        open_folder=open_folder)
    return {"input_preparation":result,"native_result":actual}


def run(user_path,folder,binary,revision,static_cache_path=None,
        execute=False,cache_only=False,*,ordinary_variant=None,pure_stage=False,
        physical_acceptance_root=None,open_folder=True,independent_334=False,
        independent_target_level=False,source_first_stage=False,
        current_season_product=False,source_catalog_path=None,
        season_profile_inputs=None,season_environment_receipt_path=None,
        season_source_bundle=None,season_original_source_paths=None):
    # An exact v140 (historical 2 specs) or v145 (single preview profile)
    # physical Native receipt authorizes ONLY its identical internal profile.
    # v096 verifies original JSON2 bytes before any adaptive Native call.
    need(not (source_first_stage and execute),
         "SOURCE_FIRST_STAGE_NATIVE_NOT_AUTHORIZED")
    need(not (pure_stage and execute and physical_acceptance_root is None),
         "PURE_STAGE_NATIVE_NOT_AUTHORIZED")
    need(pure_stage or physical_acceptance_root is None,
         "PURE_PHYSICAL_ACCEPTANCE_NOT_FOR_SOURCE_PROFILES")
    path=pathlib.Path(user_path).resolve()
    user=json.loads(path.read_text(encoding="utf8"))
    imported=None
    if type(user) is dict and IMPORT_FIELD in user:
        relative=pathlib.Path(user[IMPORT_FIELD]).expanduser()
        resolved=(relative if relative.is_absolute() else path.parent/relative).resolve()
        need(resolved.is_file(),"SIMC_IMPORT_NOT_FOUND")
        imported=resolved.read_text(encoding="utf8")
    prepared=build(user,folder,binary,revision,static_cache_path,
                   imported_profile_text=imported,
                   ordinary_variant=ordinary_variant,pure_stage=pure_stage,
                   independent_334=independent_334,
                   independent_target_level=independent_target_level,
                   source_first_stage=source_first_stage,
                   current_season_product=current_season_product,
                   source_catalog_path=source_catalog_path,
                   season_profile_inputs=season_profile_inputs,
                   season_environment_receipt_path=
                       season_environment_receipt_path,
                   season_source_bundle=season_source_bundle,
                   season_original_source_paths=season_original_source_paths)
    if not execute:return prepared
    if pure_stage:
        actual=entry.run_manifest(prepared["generated_manifest"],
            cache_only=cache_only,
            physical_acceptance_root=physical_acceptance_root,
            open_folder=open_folder)
    else:
        actual=entry.run_manifest(prepared["generated_manifest"],cache_only=cache_only)
    return {"input_preparation":prepared,"native_result":actual}

def main(argv=None):
    p=argparse.ArgumentParser(description="Target user inputs -> internal representative SimC -> v096")
    p.add_argument("--input",required=True,type=pathlib.Path)
    p.add_argument("--out",required=True,type=pathlib.Path)
    p.add_argument("--binary",required=True,type=pathlib.Path)
    p.add_argument("--revision",required=True)
    p.add_argument("--static-cache",type=pathlib.Path)
    p.add_argument("--execute",action="store_true")
    p.add_argument("--pure-stage",action="store_true",
                   help="Internal source-independent stage; execute requires exact v140/v145 physical Native receipt")
    p.add_argument("--source-first-stage",action="store_true",
                   help="Internal only: use current v171 gear + v168 tier in existing v098 plan. Requires --pure-stage, never executes Native")
    p.add_argument("--physical-acceptance-root",type=pathlib.Path,
                   help="Internal v140 root (two historical specs), or exact v145 per-user physical output folder")
    p.add_argument("--cache-only",action="store_true")
    p.add_argument("--source-to-catalog",type=pathlib.Path,
                   help="Optional exact v213 source-to-catalog artifact for current-season approval")
    p.add_argument("--ordinary-variant",
                   choices=sorted(common.ORDINARY_VARIANTS),
                   help="Internal source-pinned representative test only; default unchanged")
    a=p.parse_args(argv)
    try:
        result=run(a.input,a.out,a.binary,a.revision,a.static_cache,
                   execute=a.execute,cache_only=a.cache_only,
                   ordinary_variant=a.ordinary_variant,pure_stage=a.pure_stage,
                   source_first_stage=a.source_first_stage,
                   physical_acceptance_root=a.physical_acceptance_root,
                   source_catalog_path=a.source_to_catalog)
        print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
        return 0
    except Exception as e:
        print("V098_BLOCKED:",type(e).__name__,str(e),file=sys.stderr)
        return 3
if __name__=="__main__":sys.exit(main())
