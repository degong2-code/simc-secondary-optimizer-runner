#!/usr/bin/env python3
"""v181: deterministic minimal Windows web beta ZIP, source only; no SimC or caches.

Explicit allowlist; no ZIP of full repo, .git, historical artifacts, test
results, personal profiles outside tracked source, or third-party executables.
Runs entirely offline; SHA manifest for exact extracted bytes.
"""
from __future__ import annotations
import argparse
import fnmatch
import hashlib
import json
import pathlib
import sys
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v213_source_to_catalog as source_bridge
PREFIX="SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA"
SCHEMA="v181_windows_local_web_beta_source_package_v1"
BASE_FILES=(
    "START_HERE_AUTO_SETUP_AND_RUN.bat",
    "SETUP_SSfindout_PYTHON.ps1",
    "START_SIMC_OPTIMIZER_WEB_WINDOWS.cmd",
    "requirements-web.txt",
    "WINDOWS_BETA_START_HERE.md",
)
# Optional extension: include only runtime bytes, never tests, campaigns,
# or a separate copy of the core engine. Default inventory is unchanged.
ADDON_A_FILES=(
    "addons/ssfindout_addon_a.py",
    "addons/ssfindout_addon_a_execution.py",
    "addons/ssfindout_addon_a_web.py",
    "addons/ssfindout_addon_a.js",
    "addons/ADDON_A_START_HERE.md",
)
ADDON_B_FILES=(
    "addons/ssfindout_addon_b.py",
    "addons/ssfindout_addon_b_web.py",
    "addons/ssfindout_addon_b_source.py",
    "addons/ssfindout_addon_b_evidence.py",
    "addons/ssfindout_addon_b_wcl.py",
    "addons/ssfindout_addon_b.js",
    "addons/ADDON_B_START_HERE.md",
)
CATEGORIES=(
    ("runner", {".py", ".html", ".js", ".css"}),
    ("data",{".json"}),
    ("integration_probes/catalog",{".json"}),
    ("integration_probes/data",{".json"}),
    ("integration_probes/fixtures",{".simc"}),
    ("fixtures",{".json"}),
    ("inputs",{".simc"}),
)
BANNED=(".env",".key",".pfx",".pem",".exe",".dll",".zip",".log",".db",".sqlite")
MANDATORY=(
    "runner/v113_local_web_api.py",
    "runner/v645_simc_connection_prefs.py",
    "runner/v348_windows_user_source_credentials.py",
    "runner/v106_user_session_controller.py",
    "runner/v098_target_user_scenario_bootstrap.py",
    "runner/v208_internal_exact_special_L_hydrator.py",
    "runner/v212_environment_manifest.py",
    "runner/v216_environment_build_coordinator.py",
    "runner/v848_embellishment_recipe_source.py",
    "runner/joint_static_recipe_source.py",
    "runner/ssfindout_selected_item_projection.py",
    "runner/ssfindout_deep_prepare_trace.py",
    "runner/joint_static_domain.py",
    "runner/joint_static_method_policy.py",
    "runner/joint_static_options.py",
    "runner/joint_static_runtime.py",
    "runner/joint_static_group.py",
    "runner/v217_stage_execution_engine.py",
    "runner/v218_v098_profile_stage_adapter.py",
    "runner/v094_durable_inclusive_adaptive_runner.py",
    # Actual normal web Start -> durable candidate execution path.
    "runner/v046_static_item_cache.py",
    "runner/v064_adaptive_evaluator_port.py",
    "runner/v065_original_scheduler_native_bridge.py",
    "runner/v090_reference_total_native_candidate.py",
    "runner/v091_weapon_oil_external_adapter.py",
    "runner/v092_approved_inclusive_CHMV_policy.py",
    "runner/v093_inclusive_adaptive_scheduler_bridge.py",
    "runner/v290_multiscale_adaptive_policy.py",
    "runner/v291_durable_multiscale_native_runner.py",
    "runner/lab131_profileset_group.py",
    "runner/lab178_parallel_group.py",
    "runner/parallel_native_contract.py",
    "runner/parallel_extended_contract.py",
    "runner/parallel_cpu_topology.py",
    "runner/lab135_method_policy.py",
    "runner/lab152_saved_group_result.py",
    "runner/v293_local_longrun_session.py",
    "runner/v169_source_first_representative_stage.py",
    "runner/webui/index.html",
    "runner/webui/app.js",
    "data/current_season_product_gear_db.json",
    "data/current_season_tier_itemsets.json",
    "data/current_season_chmv_consumables.json",
    "data/current_season_source_to_catalog.json",
    "integration_probes/catalog/v144_mid2_season_items.json",
    "integration_probes/catalog/v146_character_starter_examples.json",
    "integration_probes/data/midnight_s2_ilvl_chmv_reference_v1.json",
)
class PackageBlocked(ValueError):pass

def need(value,reason):
    if not value:raise PackageBlocked("V181_"+reason)

def source_catalog_identity(root):
    path=pathlib.Path(root)/"data/current_season_source_to_catalog.json"
    need(path.is_file() and not path.is_symlink(),
         "V213_SOURCE_CATALOG_MISSING")
    raw=path.read_bytes()
    try:
        document=json.loads(raw.decode("utf8"))
        source_bridge.verify_catalog(document)
    except Exception as exc:
        raise PackageBlocked("V213_SOURCE_CATALOG_INVALID:"+
                             type(exc).__name__) from exc
    need(document.get("schema")==source_bridge.SCHEMA and
         document.get("status")=="SOURCE_TO_CATALOG_JOINED_NOT_USER_PUBLISHED" and
         document.get("native_calls")==0 and
         document.get("network_calls")==0 and
         document.get("automatic_ui_promotion") is False and
         document.get("selection_state_mutated") is False and
         document.get("simc_effect_reimplemented") is False,
         "V213_SOURCE_CATALOG_CONTRACT_INVALID")
    return {
        "path":path.relative_to(pathlib.Path(root).resolve()).as_posix(),
        "schema":document["schema"],
        "game_build":document["game_build"],
        "simc_revision":document["simc_revision"],
        "artifact_sha256":hashlib.sha256(raw).hexdigest(),
        "manifest_sha256":document["manifest_sha256"],
        "native_calls":document["native_calls"],
        "network_calls":document["network_calls"],
        "automatic_ui_promotion":document["automatic_ui_promotion"],
    }

def historical_season_source(relative):
    """Same exclusion scope as the accepted v694/v714 first-user ZIP."""
    p=pathlib.PurePosixPath(relative)
    return ((p.parent.as_posix()=="data" and any(
        fnmatch.fnmatchcase(p.name,pattern) for pattern in
        ("current_season_*.json","v202_*.json","v206_*.json")))
        or (p.parent.as_posix()=="data/season_ordinary_gem_nominal"
            and p.suffix==".json"))


def select(root=ROOT,*,legacy_source_catalog=False,include_addon_a=False,include_addon_b=False):
    root=pathlib.Path(root).resolve()
    choices={}
    for name in BASE_FILES+(ADDON_A_FILES if include_addon_a or include_addon_b else ())+(ADDON_B_FILES if include_addon_b else ()):
        p=root/name
        need(p.is_file() and not p.is_symlink(),"REQUIRED_FILE_MISSING:"+name)
        choices[name]=p
    for folder,extensions in CATEGORIES:
        base=root/folder
        need(base.is_dir() and not base.is_symlink(),
             "SOURCE_FOLDER_MISSING:"+folder)
        for p in sorted(base.rglob("*")):
            if not p.is_file():continue
            relative=p.relative_to(root).as_posix()
            need(not p.is_symlink(),"SYMLINK_REFUSED:"+relative)
            if ("__pycache__" in p.parts or p.name.startswith(".")
                or p.suffix.lower() not in extensions):
                continue
            if not legacy_source_catalog and historical_season_source(relative):
                continue
            choices[relative]=p
    need(all(k in choices for k in MANDATORY
             if legacy_source_catalog or not historical_season_source(k)),
         "MINIMUM_PRODUCT_RUNTIME_FILES_MISSING")
    need(not any(path.endswith(BANNED) or "/runs/" in path or
                 path.startswith(("tests/",".github/","docs/"))
                 for path in choices),
         "BANNED_PAYLOAD_PATH")
    need(len(choices)>=75,"ABNORMALLY_SMALL_PRODUCT_PACKAGE")
    return choices

def write_file_list(target,root=ROOT,*,legacy_source_catalog=False,include_addon_a=False,include_addon_b=False):
    """Export current ZIP candidate paths from the ONE existing selector.

    File inclusion is not 78-element readiness, native verification, or
    release approval. No files are duplicated or moved. The final built ZIP
    still seals exact bytes in V181_PACKAGE_MANIFEST.json with SHA-256.
    """
    target=pathlib.Path(target).resolve()
    need(target.suffix.lower()==".txt","FILE_LIST_EXTENSION_REQUIRED")
    paths=sorted(select(root,legacy_source_catalog=legacy_source_catalog,
                        include_addon_a=include_addon_a,include_addon_b=include_addon_b))
    target.parent.mkdir(parents=True,exist_ok=True)
    text=(
        "# SIMC Secondary Optimizer: CURRENT_BETA_PACKAGE_CANDIDATES\n"
        "# Generated from v181_windows_beta_packager.select(), not maintained separately.\n"
        "# Not a finished-app readiness certificate; see 78-element tracker.\n"
        "# Final ZIP per-file SHA-256: V181_PACKAGE_MANIFEST.json.\n"
        + "\n".join(paths)+"\n"
    )
    target.write_text(text,encoding="utf8",newline="\n")
    return paths


def build(target,root=ROOT,*,legacy_source_catalog=False,include_addon_a=False,include_addon_b=False):
    target=pathlib.Path(target).resolve()
    root=pathlib.Path(root).resolve()
    choices=select(root,legacy_source_catalog=legacy_source_catalog,
                   include_addon_a=include_addon_a,include_addon_b=include_addon_b)
    source_identity=(source_catalog_identity(root) if legacy_source_catalog else None)
    need(target.suffix.lower()==".zip","ZIP_EXTENSION_REQUIRED")
    target.parent.mkdir(parents=True,exist_ok=True)
    records=[]
    contents=[]
    for rel,p in sorted(choices.items()):
        raw=p.read_bytes()
        need(len(raw)<=2_000_000,"UNEXPECTED_LARGE_SOURCE:"+rel)
        records.append({"path":rel,"size":len(raw),
                        "sha256":hashlib.sha256(raw).hexdigest()})
        contents.append((rel,raw))
    manifest={"schema":SCHEMA,"archive_root":PREFIX,
              "files":records,"file_count":len(records),
              "native_executable_bundled":False,
              "dependency_auto_install":False,
              "historical_native_json2_bundled":False,
              "sessions_bundled":False,
              "runtime_identity_bytes_unchanged":True,
              "source_catalog":source_identity}
    if include_addon_b:
        manifest["optional_extensions"]=["addon_a","addon_b"]
    elif include_addon_a:
        manifest["optional_extensions"]=["addon_a"]
    if not legacy_source_catalog:
        manifest["package_variant"]="first_user_zero_history_candidate"
        manifest["historical_season_sources_bundled"]=False
    manifest_raw=(json.dumps(manifest,ensure_ascii=False,
            indent=2,sort_keys=True)+"\n").encode("utf8")
    # DOS epoch permits reproducible metadata even across Linux/Windows.
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED,
                         compresslevel=8,allowZip64=False) as archive:
        for rel,raw in contents+[("V181_PACKAGE_MANIFEST.json",manifest_raw)]:
            entry=zipfile.ZipInfo(PREFIX+"/"+rel,
                date_time=(1980,1,1,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            entry.external_attr=0o100644<<16
            archive.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED,
                             compresslevel=8)
    need(target.stat().st_size<=4_000_000,"UNEXPECTED_ARCHIVE_BLOAT")
    return manifest

def main(argv=None):
    parser=argparse.ArgumentParser()
    output=parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--out",type=pathlib.Path)
    output.add_argument("--list-files",type=pathlib.Path,
                        help="TXT inventory of current beta package inputs, not readiness")
    parser.add_argument("--legacy-source-catalog",action="store_true",
                        help="Explicit historical compatibility archive, not current-season authority")
    parser.add_argument("--include-addon-a",action="store_true",
                        help="Include the optional Addon A REVIEW runtime; no change to normal startup")
    parser.add_argument("--include-addon-b",action="store_true",
                        help="Include combined A+B REVIEW runtime in the same app")
    args=parser.parse_args(argv)
    if args.list_files is not None:
        paths=write_file_list(args.list_files,legacy_source_catalog=args.legacy_source_catalog,
                              include_addon_a=args.include_addon_a,include_addon_b=args.include_addon_b)
        print("V181_BETA_PACKAGE_FILE_LIST_PASS",args.list_files,
              "files",len(paths),"not_release_ready",flush=True)
        return
    manifest=build(args.out,legacy_source_catalog=args.legacy_source_catalog,
                   include_addon_a=args.include_addon_a,include_addon_b=args.include_addon_b)
    print("V181_WINDOWS_SOURCE_ZIP_PASS",args.out,
          "files",manifest["file_count"],
          "no_simc_no_user_cache",flush=True)

if __name__=="__main__":main()
