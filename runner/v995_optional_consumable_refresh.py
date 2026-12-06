#!/usr/bin/env python3
"""Refresh optional consumables on an existing exact v212 installation.

The original budget/profile/install never changes. Only the existing v680
source join and v212 projection may supply a new optional menu. No new
Native or mandatory DB2 download; a missing optional source keeps the
previous verified choices. The same sealed attachment is read by UI and
profile validation.
"""
from __future__ import annotations
import json
import pathlib
import re

import v217_stage_execution_engine as stages
import v212_environment_manifest as manifests
import v484_exact_optional_consumable_source_join as join

VERSION="v995-existing-optional-menu-v1"
MAX_MENU=1_000_000

def need(ok,code):
    if not ok:raise ValueError(code)

def _contract(installed_path,installed):
    path=pathlib.Path(installed_path)
    sha=installed["manifest_sha256"]
    build=installed["game_build"]
    need(re.fullmatch(r"[a-f0-9]{64}",sha) and
         re.fullmatch(r"\d+(?:\.\d+){3}",build) and
         path.name=="v212_installed_"+sha[:20]+".json" and
         path.parent.name=="fresh_source" and path.parent.parent.name=="wago_"+build and
         not path.is_symlink(),"OPTIONAL_REFRESH_INSTALL_SCOPE")
    identity={k:installed[k] for k in ("manifest_sha256","game_build","simc_revision",
                                    "source_catalog_manifest_sha256")}
    identity["policy"]=VERSION
    key=stages.digest(stages.canonical(identity).encode("utf8"))[:24]
    sid="fresh-v995-optional-"+key
    return dict(root=path.parent.parent,stage_id=sid,stage_version=VERSION,
                inputs=identity,outputs={"registry":"source/"+sid+".json"})

def _verify_registry(registry,installed):
    manifests.verify_fresh_optional_consumables(registry,
        game_build=installed["game_build"],simc_revision=installed["simc_revision"])
    need(registry.get("source_receipt_sha256") is not None,
         "OPTIONAL_REFRESH_SOURCE_REQUIRED")
    previous=installed.get("installed_optional_consumables")
    # Keep previous valid choices unless the current source itself proves
    # the exact lower-rank -> higher-rank replacement. Do not rewrite an
    # explicit user selection to a different token or resurrect pending rows.
    if previous is not None:
        for kind,group in previous["categories"].items():
            new=registry["categories"][kind]
            by_token={r["simc_token"]:r for r in new["options"]}
            replacements=new.get("dominated_default_token_replacements",{})
            for old in group["options"]:
                token=old["simc_token"]
                same=by_token.get(token)
                winner=by_token.get(replacements.get(token))
                need(same==old or (same is None and winner is not None and
                     winner["effect_identity"]==old["effect_identity"] and
                     winner["use_condition_identity"]==old["use_condition_identity"] and
                     winner["quality"]>old["quality"]),
                     "OPTIONAL_REFRESH_PREVIOUS_CHOICE_NOT_PRESERVED:"+kind)
    return registry

def read_attachment(installed_path,installed):
    contract=_contract(installed_path,installed)
    path=contract["root"]/contract["outputs"]["registry"]
    # Old installs normally have no attachment. Avoid even calling the
    # stage verifier, and bound the file before any hashing.
    need(path.is_file() and not path.is_symlink() and
         0<path.stat().st_size<=MAX_MENU,"OPTIONAL_REFRESH_MENU_ABSENT_OR_SIZE")
    stages.verify_stage(**contract)
    return _verify_registry(json.loads(path.read_text("utf8")),installed)

def effective_registry(installed_path,installed):
    if installed_path is not None:
        try:return read_attachment(installed_path,installed)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
    return installed.get("installed_optional_consumables")

def iter_sealed_optional_registries(root,game_build,simc_revision=None):
    """One compact v680 source reader shared by preparation and exact refresh.

    Recheck the original sealed bytes, not previous install menus. A build
    match is sufficient for display intent; an exact revision is required
    by the caller that wants to attach runtime choices.
    """
    root=pathlib.Path(root)
    folder=root/"source"
    receipts=root/".stage_receipts"
    if (root.name!="wago_"+game_build or root.is_symlink() or
            folder.is_symlink() or receipts.is_symlink() or not folder.is_dir()):
        return
    for path in sorted(folder.glob("v680_source_owned_options_*.json")):
        try:
            match=re.fullmatch(r"v680_source_owned_options_([a-f0-9]{16})\.json",path.name)
            if (match is None or path.is_symlink() or not path.is_file()
                    or not 0<path.stat().st_size<=2_000_000):
                continue
            sid="fresh-v680-simc-consumable-options-"+match[1]
            receipt=stages._read_receipt(receipts/(sid+".json"))
            relative="source/"+path.name
            if (receipt.get("status")!="COMPLETE" or receipt.get("stage_id")!=sid
                    or receipt.get("stage_version")!="v680-one-build-source-owned-option-v1"
                    or receipt.get("output_paths")!={"options":relative}
                    or not re.fullmatch(r"[a-f0-9]{64}",receipt.get("input_fingerprint",""))):
                continue
            raw=join._sealed_original_bytes(
                root,{**receipt,"status":"REUSED_VERIFIED"},"options",path)
            source=json.loads(raw.decode("utf8"))
            if (type(source) is not dict or source.get("game_build")!=game_build
                    or not re.fullmatch(r"[a-f0-9]{40}",source.get("simc_revision",""))
                    or (simc_revision is not None and source["simc_revision"]!=simc_revision)
                    or (source.get("direct_quality_source_status") or {}).get(
                        "retry_on_next_build") is True
                    or type(source.get("rows")) is not list or len(source["rows"])>512):
                continue
            registry=manifests.project_fresh_optional_consumables(
                game_build=game_build,simc_revision=source["simc_revision"],source=source)
            manifests.verify_fresh_optional_consumables(
                registry,game_build=game_build,simc_revision=source["simc_revision"])
            yield registry
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue


def contains_selected(registry,selected):
    return all(token in {row["simc_token"] for row in
                         (registry or {}).get("categories",{}).get(kind,{}).get("options",[])}
               for kind,token in selected.items())


def _existing_selected_registry(root,installed,selected):
    """Reuse one compatible source projection, never merge different cohorts."""
    winner=None
    for candidate in iter_sealed_optional_registries(
            root,installed["game_build"],installed["simc_revision"]):
        if not contains_selected(candidate,selected):continue
        try:_verify_registry(candidate,installed)
        except (ValueError,KeyError,TypeError):continue
        if winner is None:
            winner=candidate
        elif winner!=candidate:
            # Distinct provenance is safe to reuse only when the actual
            # menu, replacement rules and observed defaults all agree.
            keys=("categories","native_default_observation")
            if any(winner.get(k)!=candidate.get(k) for k in keys):
                return None
    return winner


def _original(root,sid,version,keys):
    receipt=stages._read_receipt(root/".stage_receipts"/(sid+".json"))
    need(receipt.get("stage_id")==sid and receipt.get("stage_version")==version and
         receipt.get("status")=="COMPLETE","OPTIONAL_REFRESH_ORIGINAL_STAGE_PENDING")
    summary={**receipt,"status":"REUSED_VERIFIED"}
    paths={}
    docs={}
    for key,expected in keys.items():
        need(receipt["output_paths"][key]==expected,"OPTIONAL_REFRESH_ORIGINAL_PATH_DRIFT")
        path=root/expected
        need(0<path.stat().st_size<=25_000_000,"OPTIONAL_REFRESH_COMPACT_SIZE")
        raw=join._sealed_original_bytes(root,summary,key,path)
        paths[key]=str(path.resolve());docs[key]=json.loads(raw)
    return summary,paths,docs

def _collected_from_existing(root,installed,snapshot):
    """Reconnect fixed compact source owners; large raw reads only in v680."""
    import v229_simc_only_source_seed as seed
    import v280_consumable_item_use_spell_source as bridge
    build=installed["game_build"];revision=installed["simc_revision"]
    need(snapshot.get("expected_game_build")==build and
         snapshot["source_compilation"]["simc_revision"]==revision and
         snapshot["source_compilation"]["verified_environment_install"]["manifest_sha256"]==
             installed["manifest_sha256"],"OPTIONAL_REFRESH_PROFILE_SCOPE_DRIFT")
    full=snapshot["fresh_lazy_full_pinned_simc_item_source"]
    directory=pathlib.Path(full["source_dir"])
    need(directory.resolve()==(root/"source/v256_full_pinned_simc").resolve() and
         not directory.is_symlink(),"OPTIONAL_REFRESH_SEED_PATH_DRIFT")
    raw=seed.bounded_read(directory/seed.RECEIPT,2_000_000)
    doc=json.loads(raw)
    need(doc.get("receipt_sha256")==full["receipt_sha256"]==
         seed.digest(seed.canonical({k:v for k,v in doc.items() if k!="receipt_sha256"}).encode("utf8")) and
         doc.get("simc_generated_build")==build and doc.get("simc_revision")==revision and
         doc.get("provenance_tree_blob_authenticated") is True and
         doc.get("item_data_present") is True,"OPTIONAL_REFRESH_SEED_IDENTITY_DRIFT")
    source,paths,docs=_original(root,join.STAGE_ID,join.STAGE_VERSION,
                               {k:join.OUTPUTS[k] for k in ("candidate","v189")})
    physical=docs["candidate"];handler=docs["v189"]
    need(physical.get("schema")==join.physical.SCHEMA and
         physical.get("source",{}).get("wago_snapshot_build")==build and
         physical["source"].get("simc_revision")==revision and
         handler.get("schema")==join.source_handlers.SCHEMA and
         handler.get("source",{}).get("commit")==revision and
         physical["source"].get("simc_registration_sha256")==handler["source"].get("sha256"),
         "OPTIONAL_REFRESH_CONSUMABLE_SOURCE_SCOPE_DRIFT")
    opt,opt_paths,opt_docs=_original(root,"fresh-v680-optional-food-potion-use-spells-v2",
       "v680-reuse-original-v280-csv-v2",{"optional":"source/v680_food_potion_wago_effects_v2.json"})
    need(opt_docs["optional"].get("game_build")==build and
         opt_docs["optional"].get("schema")=="v680_optional_food_potion_wago_source_v1" and
         opt_docs["optional"].get("source_only") is True,
         "OPTIONAL_REFRESH_WAGO_SCOPE_DRIFT")
    # Match the v280 original to the current restored gear relation owner.
    # Its compact receipt gives exact FK source identity; do not re-fetch.
    sid="fresh-consumable-item-use-spell-source-other"
    stamp=stages._read_receipt(root/".stage_receipts"/(sid+".json"))
    item_path=stamp["output_paths"]["candidate"]
    original,_,item_docs=_original(root,sid,"v280-real-other-consumables-v2",
                                   {"candidate":item_path})
    info=item_docs["candidate"]["item_use_spell_join"]
    gear=snapshot["fresh_ordinary_gear"]
    # Check relation identity without reading/hashing a large CSV here;
    # v680 uses its original owner and validates bytes when rank proof needs it.
    expected=gear.get("item_effect_relation_source_receipt_sha256")
    if expected is not None:
        raw_stamp=stages._read_receipt(root/".stage_receipts/season-gear-effect-raw.json")
        need(raw_stamp.get("status")=="COMPLETE" and raw_stamp.get("receipt_sha256")==expected and
             raw_stamp["outputs"]["raw"]["sha256"]==info["relation_sha256"],
             "OPTIONAL_REFRESH_RELATION_SCOPE_DRIFT")
    else:
        gear_stamp=stages._read_receipt(root/".stage_receipts"/
                                      (gear["source_stage"]["stage_id"]+".json"))
        need(gear_stamp.get("status")=="COMPLETE" and
             gear_stamp.get("receipt_sha256")==gear["source_stage"]["receipt_sha256"] and
             gear_stamp["outputs"]["effect"]["sha256"]==info["relation_sha256"],
             "OPTIONAL_REFRESH_RELATION_SCOPE_DRIFT")
    need(info.get("schema")==bridge.SCHEMA and info.get("game_build")==build and
         info.get("item_effect_sha256")==original["outputs"]["item_effect"]["sha256"] and
         item_docs["candidate"].get("source")==physical.get("source"),
         "OPTIONAL_REFRESH_ITEM_EFFECT_SCOPE_DRIFT")
    return {"expected_game_build":build,"fresh_ordinary_gear":gear,
        "fresh_lazy_full_pinned_simc_item_source":full,
        "fresh_food_potion_item_sources":{"source_stage":source,
            "simc_effect_source_receipt_path":paths["v189"]},
        "fresh_optional_food_potion_wago_effects":{
            "status":"FOOD_POTION_WAGO_USE_SPELLS_SOURCE_READY",
            "source_stage":opt,"candidate_path":opt_paths["optional"]},
        "fresh_consumable_item_spell_source":{"source_stage":original}}

def refresh_for_snapshot(root,build,sha,target_ilevel,snapshot):
    """Optional wrapper: an incomplete legacy snapshot cannot block BASE."""
    pending={"status":"OPTIONAL_CONSUMABLE_REFRESH_PENDING",
             "reason":"OPTIONAL_REFRESH_PROFILE_SOURCE_PENDING",
             "network_calls":0,"native_calls":0,"budget_rebuilt":False}
    try:
        full=(snapshot or {}).get("fresh_lazy_full_pinned_simc_item_source")
        if not isinstance(full,dict) or not full.get("source_dir") or not full.get("receipt_sha256"):
            return pending
        path=pathlib.Path(root)/"_fresh_season_sources"/("wago_"+build)/"fresh_source"/(
            "v212_installed_"+sha[:20]+".json")
        if not path.is_file() or path.is_symlink():return pending
        doc,_=manifests.read_json(path)
        need(doc.get("manifest_sha256")==sha and doc.get("game_build")==build and
             doc.get("target_ilevel")==target_ilevel,"OPTIONAL_REFRESH_INSTALL_SCOPE")
        return refresh(path,doc,snapshot)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError):
        return pending


def refresh(installed_path,installed,snapshot,*,selected=None):
    """Existing-environment optional refresh under the source lock.

    An actual selected-token miss can reuse the already sealed exact v680
    registry before reconnecting the large original inputs. No G/J/F/O work.
    """
    selected=selected or {}
    counts=lambda registry:{k:len(v["options"]) for k,v in
                             (registry or {}).get("categories",{}).items()}
    category_statuses=lambda registry:{k:v["status"] for k,v in
                             (registry or {}).get("categories",{}).items()}
    old=installed.get("installed_optional_consumables")
    network=0
    try:
        manifests.verify_fresh_installed_environment(installed)
        contract=_contract(installed_path,installed)
        try:
            existing=read_attachment(installed_path,installed)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            existing=None
        if existing is not None:
            return {"status":("OPTIONAL_CONSUMABLE_REFRESH_REUSED"
                        if contains_selected(existing,selected) else
                        "OPTIONAL_CONSUMABLE_REFRESH_SELECTED_PENDING"),
                    "old_counts":counts(old),"new_counts":counts(existing),
                    "category_statuses":category_statuses(existing),
                    "network_calls":0,"native_calls":0,"budget_rebuilt":False}
        root=contract["root"]
        registry=_existing_selected_registry(root,installed,selected) if selected else None
        if registry is None:
            need(type(snapshot) is dict,"OPTIONAL_REFRESH_PROFILE_SOURCE_PENDING")
            collected=_collected_from_existing(root,installed,snapshot)
            observation=(old or {}).get("native_default_observation")
            source=join._fresh_v680_source_owned_food_potion(collected=collected,
                compilation={"stage_root":str(root),"simc_revision":installed["simc_revision"]},
                default_observation=observation)
            need(type(source) is dict,"OPTIONAL_REFRESH_SOURCE_PROJECTION_PENDING")
            quality=source.get("direct_quality_source_status") or {}
            network=quality.get("network_calls",0)
            need(not quality.get("retry_on_next_build"),"OPTIONAL_REFRESH_SOURCE_RETRY_PENDING")
            registry=manifests.project_fresh_optional_consumables(game_build=installed["game_build"],
                             simc_revision=installed["simc_revision"],source=source)
        _verify_registry(registry,installed)
        # Never seal a repair that still cannot use the requested choice.
        need(contains_selected(registry,selected),"OPTIONAL_REFRESH_SELECTED_SOURCE_PENDING")
        if registry==old:
            # Seal a successful unchanged projection too, avoiding another
            # large source read during the next explicit Build.
            status="OPTIONAL_CONSUMABLE_REFRESH_UNCHANGED"
        else:status="OPTIONAL_CONSUMABLE_REFRESH_READY"
        raw=(stages.canonical(registry)+"\n").encode("utf8")
        need(len(raw)<=MAX_MENU,"OPTIONAL_REFRESH_MENU_SIZE")
        dest=root/contract["outputs"]["registry"]
        stages.execute_stage(**contract,
            execute=lambda:stages._atomic_write(dest,raw),
            validate=lambda files:files["registry"].read_bytes()==raw)
        return {"status":status,"old_counts":counts(old),"new_counts":counts(registry),
                "category_statuses":category_statuses(registry),
                "network_calls":network,"native_calls":0,"budget_rebuilt":False}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        return {"status":"OPTIONAL_CONSUMABLE_REFRESH_PENDING",
                "reason":str(exc).split(":",1)[0][:160],
                "old_counts":counts(old),"new_counts":counts(old),
                "category_statuses":category_statuses(old),
                "network_calls":network,"native_calls":0,"budget_rebuilt":False}
