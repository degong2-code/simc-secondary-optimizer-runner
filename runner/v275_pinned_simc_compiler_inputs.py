#!/usr/bin/env python3
"""Extend the ORIGINAL zero-history v216 source collector with missing SimC files.

Reuse sealed v229 generated seeds, sealed v189 unique-gear source, v229 Git
tree/blob verification, v217 execute_stage and v211/v191 parsers. No parallel
season engine, no native/quality claims, no installed-season reference.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.request import Request

import v189_simc_consumable_embellishment_discovery as handlers
import v191_unified_season_data_update as season
import v211_enchant_source_effect_classification as classifier
import v217_stage_execution_engine as stages
import v229_simc_only_source_seed as seed

SCHEMA="v275_pinned_simc_compiler_inputs_v1"
STATUS_PENDING="PINNED_SIMC_COMPILER_INPUTS_SOURCE_PENDING"
OUTPUT_DIR="source/v275_pinned_simc_compiler_inputs"
COMPILER_INPUTS={
    "permanent_enchant.inc":classifier.FRESH_FIXED_PATHS["permanent_enchant.inc"],
    "spell_item_enchantment.inc":classifier.FRESH_FIXED_PATHS[
        "spell_item_enchantment.inc"],
    "spelltext_data.inc":classifier.FRESH_FIXED_PATHS["spelltext_data.inc"],
    "data_enums.hh":classifier.FRESH_FIXED_PATHS["data_enums.hh"],
    "enchants.cpp":classifier.FRESH_FIXED_PATHS["enchants.cpp"],
}
SOURCE_NAMES=(*classifier.FRESH_REQUIRED,"temporary_enchant.inc","gem_data.inc")
OUTPUTS={name:OUTPUT_DIR+"/"+name for name in SOURCE_NAMES}
OUTPUTS["manifest"]=OUTPUT_DIR+"/simc_source_manifest.json"

class SimCCompilerInputBlocked(ValueError):pass

def need(ok,reason):
    if not ok:raise SimCCompilerInputBlocked(reason)

def pending(reason):
    return {"schema":SCHEMA,"status":STATUS_PENDING,"reason":reason,
            "source_dir":None,"manifest_path":None,
            "network_calls_by_stage":0,"native_calls":0,
            "environment_ready":False}

def safe_file(root,relative):
    need(type(relative) is str and bool(relative) and
         not Path(relative).is_absolute() and
         ".." not in Path(relative).parts,
         "V275_SOURCE_PATH_INVALID")
    p=root/relative
    need(p.is_file() and not p.is_symlink() and
         p.resolve().is_relative_to(root),
         "V275_SOURCE_FILE_MISSING_OR_SYMLINK")
    return p

# An expansion label is not derivable from the major version or ExpansionID.
# Discover only files registered by the pinned SimC dispatcher; the source's
# literal version_min declaration is the authority for its expansion scope.
HANDLER_PATH=re.compile(r"engine/player/unique_gear_([a-z0-9_]+)\.cpp\Z")
VERSION_MIN=re.compile(r"(?m)^\s*wowv_t\s+version_min\s*=\s*\{\s*(\d+)(?:\s*,\s*(\d+)\s*,\s*(\d+))?\s*\}\s*;")
VERSION_MAX=re.compile(r"(?m)^\s*wowv_t\s+version_max\s*=\s*\{\s*UINT8_MAX\s*\}\s*;")
RESET_BODY=re.compile(r"void\s+reset_version_check\s*\(\s*\)\s*\{\s*version_min\s*=\s*\{\s*(\d+)(?:\s*,\s*(\d+)\s*,\s*(\d+))?\s*\}\s*;\s*version_max\s*=\s*\{\s*UINT8_MAX\s*\}\s*;\s*\}")


def declared_handler_version(raw,path):
    match=HANDLER_PATH.fullmatch(path)
    need(match is not None,"V902_HANDLER_SOURCE_PATH_INVALID")
    source=raw.decode("utf8")
    declarations=VERSION_MIN.findall(re.sub(r"/\*.*?\*/|//[^\n]*","",source,flags=re.S))
    if not declarations:
        return None  # older source without this literal expansion contract
    need(len(declarations)==1 and re.search(
        r"(?m)^\s*namespace\s+unique_gear::"+re.escape(match[1])+r"\s*$",source),
        "V902_HANDLER_EXPANSION_DECLARATION_AMBIGUOUS")
    version=tuple(int(x or 0) for x in declarations[0])
    need(0<version[0]<=255 and all(0<=x<=255 for x in version),
         "V902_HANDLER_VERSION_INVALID")
    return version


def _discover_versioned_handlers(raw,path,revision,build):
    version=declared_handler_version(raw,path)
    target=tuple(int(x) for x in build.split(".")[:3])
    need(version is not None and version[0]==target[0] and version<=target,
         "V902_HANDLER_BUILD_SCOPE_MISMATCH")
    source=raw.decode("utf8")
    resets=RESET_BODY.findall(source)
    need(len(VERSION_MAX.findall(source))==1 and len(resets)==1 and
         tuple(int(x or 0) for x in resets[0])==version,
         "V902_HANDLER_VERSION_RESET_UNSUPPORTED")
    # Keep v189's registration, category, ID and ambiguity checks. Its
    # historical default minimum is 12.0.0; project the actual source
    # control flow through the three existing regions for new expansions.
    report=handlers.discover(raw,revision)
    registry=source[source.index("void register_special_effects()"):]
    regions=(("food","  // Food\n","  // Flasks\n"),
             ("potion","  // Potions\n","  // Oils\n"),
             ("embellishment_or_darkmoon","  // Embellishments & Tinkers\n","  // Trinkets\n"))
    spans={kind:(registry.index(start)+len(start),registry.index(end))
           for kind,start,end in regions}
    positions={kind:0 for kind,_,_ in regions}
    current=version
    bounded=False
    offset=0
    for line in registry[:spans["embellishment_or_darkmoon"][1]].splitlines(keepends=True):
        kind=next((k for k,(lo,hi) in spans.items() if lo<=offset<hi),None)
        offset+=len(line)
        code=line.split("//",1)[0].strip()
        if not code:continue
        minimum=handlers.MIN_VERSION.search(code) or handlers.MIN_VERSION_STRING.search(code)
        maximum_code=code.replace("set_max_version","set_min_version",1)
        maximum=(handlers.MIN_VERSION.search(maximum_code) or handlers.MIN_VERSION_STRING.search(maximum_code)) if "set_max_version" in code else None
        reset=handlers.RESET_VERSION.search(code)
        if minimum or maximum or reset:
            need("register_special_effect" not in code and sum(bool(x) for x in (minimum,maximum,reset))==1,
                 "V902_HANDLER_VERSION_CONTROL_UNSUPPORTED")
            if minimum:current=tuple(int(minimum.group(i)) for i in (1,2,3))
            elif maximum:bounded=True
            else:current=version;bounded=False
            continue
        need(not re.search(r"\b(?:set_min_version|set_max_version|reset_version_check)\s*\(",code),
             "V902_HANDLER_VERSION_CONTROL_UNSUPPORTED")
        if kind is None or "register_special_effect" not in code:continue
        # Existing optional-source consumers only understand a minimum.
        # Do not reinterpret a bounded registration as unconditionally active.
        need(not bounded,"V902_HANDLER_BOUNDED_REGISTRATION_UNSUPPORTED")
        rows=report["candidates"][kind]
        index=positions[kind]
        need(index<len(rows),"V902_HANDLER_REGISTRY_ALIGNMENT_DRIFT")
        rows[index]["minimum_game_version"]=list(current)
        positions[kind]+=1
    need(all(positions[k]==len(report["candidates"][k]) for k in positions),
         "V902_HANDLER_REGISTRY_ALIGNMENT_DRIFT")
    report["source"]["path"]=path
    return report


def discover_expansion_handlers(*,revision,build,transport):
    """New-major path only; exact pinned tree + bounded registered sources."""
    need(type(revision) is str and seed.REV.fullmatch(revision) and
         type(build) is str and seed.BUILD.fullmatch(build),
         "V902_HANDLER_EXACT_BUILD_REVISION_REQUIRED")
    cursor=revision
    def tree(sha):
        doc=seed._http_json(seed.BASE+sha,transport=transport)
        need(type(doc) is dict and doc.get("truncated") is not True and
             type(doc.get("tree")) is list,"V902_HANDLER_TREE_INCOMPLETE")
        return doc["tree"]
    for part in ("engine","player"):
        rows=[r for r in tree(cursor) if r.get("path")==part and r.get("type")=="tree"]
        need(len(rows)==1 and seed.HEX.fullmatch(rows[0].get("sha", "")),
             "V902_HANDLER_TREE_DIRECTORY_MISSING:"+part)
        cursor=rows[0]["sha"]
    rows=tree(cursor)
    def raw_file(name):
        found=[r for r in rows if r.get("path")==name and r.get("type")=="blob"]
        need(len(found)==1 and seed.HEX.fullmatch(found[0].get("sha","")) and
             type(found[0].get("size")) is int and 0<found[0]["size"]<=handlers.MAX_SOURCE,
             "V902_HANDLER_PINNED_BLOB_INVALID:"+name)
        entry=found[0]
        path="engine/player/"+name
        with transport(Request(seed.RAW_BASE+revision+"/"+path,headers={
                "User-Agent":"SIMC-Secondary-expansion-source/1.0"}),timeout=30) as response:
            need(response.status==200,"V902_HANDLER_HTTP_INVALID:"+name)
            raw=response.read(entry["size"]+1)
        need(len(raw)==entry["size"] and seed.git_blob(raw)==entry["sha"],
             "V902_HANDLER_GIT_BLOB_MISMATCH:"+name)
        return raw,path
    dispatcher,_=raw_file("unique_gear.cpp")
    code=re.sub(r"/\*.*?\*/|//[^\n]*","",dispatcher.decode("utf8"),flags=re.S)
    start="void unique_gear::register_special_effects()"
    end="void unique_gear::unregister_special_effects()"
    need(code.count(start)==1 and code.count(end)==1 and code.index(start)<code.index(end),
         "V902_HANDLER_DISPATCHER_UNSUPPORTED")
    namespaces=re.findall(r"(?m)^\s*([a-z0-9_]+)::register_special_effects\(\s*\)\s*;",
                          code[code.index(start):code.index(end)])
    names=["unique_gear_"+n+".cpp" for n in namespaces]
    available={r.get("path") for r in rows if r.get("type")=="blob"}
    candidates=[n for n in names if n in available]
    need(0<len(candidates)<=16 and len(candidates)==len(set(candidates)),
         "V902_HANDLER_REGISTERED_SOURCE_SCOPE_INVALID")
    target_major=int(build.split(".")[0])
    chosen=None
    for name in candidates:
        raw,path=raw_file(name)
        version=declared_handler_version(raw,path)
        if version is None or version[0]!=target_major:continue
        need(chosen is None,"V902_HANDLER_EXPANSION_SOURCE_AMBIGUOUS")
        chosen=(raw,path)
    need(chosen is not None,"V902_HANDLER_EXPANSION_SOURCE_NOT_FOUND")
    raw,path=chosen
    return raw,_discover_versioned_handlers(raw,path,revision,build)


def original_sources(*,stage_root,pinned,consumables,build):
    """Read only original v217-sealed metadata; do not mutate v229/v189."""
    root=Path(stage_root).expanduser().resolve()
    need(root.is_dir() and not root.is_symlink(),
         "V275_SOURCE_STAGE_ROOT_INVALID")
    need(type(pinned) is dict and type(consumables) is dict and
         type(pinned.get("source_stage")) is dict and
         pinned["source_stage"].get("stage_id")==
         "fresh-v229-pinned-simc-generated" and
         pinned["source_stage"].get("status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED") and
         type(consumables.get("source_stage")) is dict and
         consumables["source_stage"].get("stage_id") in (
            "fresh-v189-v190-consumable-source",
            "fresh-v189-v190-consumable-physical-four-class",
            "fresh-v189-v190-consumable-physical-other") and
         consumables["source_stage"].get("status") in (
             "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED"),
         "V275_PINNED_EXISTING_V229_V189_STAGES_REQUIRED")
    seed_rel=pinned["source_stage"].get("output_paths",{}).get(seed.RECEIPT)
    seed_doc=json.loads(safe_file(root,seed_rel).read_text("utf8"))
    revision=seed_doc.get("simc_revision")
    need(seed_doc.get("schema")==seed.SCHEMA and
         seed_doc.get("simc_generated_build")==build and
         type(revision) is str and seed.REV.fullmatch(revision) is not None and
         seed_doc.get("provenance_tree_blob_authenticated") is True and
         seed_doc.get("receipt_sha256")==pinned.get("simc_receipt_sha256"),
         "V275_PINNED_V229_RECEIPT_IDENTITY_REQUIRED")
    reused={}
    for name in ("gem_data.inc","temporary_enchant.inc"):
        rel=pinned["source_stage"].get("output_paths",{}).get(name)
        raw=safe_file(root,rel).read_bytes()
        record=seed_doc.get("source_files",{}).get(name,{})
        need(record.get("sha256")==seed.digest(raw) and
             record.get("git_blob_sha1")==seed.git_blob(raw),
             "V275_V229_ORIGINAL_GENERATED_BYTES_DRIFT")
        reused[name]=raw
    raw_path=consumables["source_stage"].get(
        "output_paths",{}).get("simc_source")
    unique=safe_file(root,raw_path).read_bytes()
    item_path=consumables["source_stage"].get(
        "output_paths",{}).get("v189")
    discovered=json.loads(safe_file(root,item_path).read_text("utf8"))
    need(discovered.get("schema")==handlers.SCHEMA and
         discovered.get("source",{}).get("commit")==revision and
         discovered["source"].get("sha256")==seed.digest(unique),
         "V275_V189_ORIGINAL_HANDLER_BYTES_OR_REVISION_DRIFT")
    handler_path=discovered["source"].get("path")
    need(type(handler_path) is str and HANDLER_PATH.fullmatch(handler_path),
         "V275_SIMC_UNIQUE_GEAR_SOURCE_PATH_INVALID")
    if build.split(".")[0]!="12":
        version=declared_handler_version(unique,handler_path)
        need(version is not None and version[0]==int(build.split(".")[0]),
             "V902_HANDLER_BUILD_SCOPE_MISMATCH")
    else:
        need(handler_path==handlers.SOURCE,"V275_SIMC_UNIQUE_GEAR_SOURCE_PATH_INVALID")
    return root,revision,reused,unique,handler_path

def pinned_git_blobs(*,revision,paths,transport,tree_cache=None):
    """The existing v229 Git tree protocol with shared directory reads."""
    cache={} if tree_cache is None else tree_cache
    def get_tree(tree_sha):
        if tree_sha not in cache:
            # 'transport' wraps the only HTTP counter: count each Git tree
            # request exactly once, just like each raw blob fetch.
            doc=seed._http_json(seed.BASE+tree_sha,transport=transport)
            need(type(doc) is dict and doc.get("truncated") is not True and
                 type(doc.get("tree")) is list,
                 "V275_SIMC_GIT_TREE_INCOMPLETE")
            cache[tree_sha]=doc["tree"]
        return cache[tree_sha]
    found={}
    for name,full_path in paths.items():
        parts=full_path.split("/")
        need(len(parts)>=3 and all(p and p not in (".","..") for p in parts),
             "V275_SIMC_SOURCE_FIXED_PATH_INVALID")
        cursor=revision
        for part in parts[:-1]:
            rows=[r for r in get_tree(cursor)
                  if r.get("path")==part and r.get("type")=="tree"]
            need(len(rows)==1 and type(rows[0].get("sha")) is str and
                 seed.HEX.fullmatch(rows[0]["sha"]),
                 "V275_SIMC_TREE_DIRECTORY_MISSING:"+part)
            cursor=rows[0]["sha"]
        rows=[r for r in get_tree(cursor)
              if r.get("path")==parts[-1] and r.get("type")=="blob"]
        need(len(rows)==1 and type(rows[0].get("sha")) is str and
             seed.HEX.fullmatch(rows[0]["sha"]) and
             type(rows[0].get("size")) is int and
             0<rows[0]["size"]<=classifier.MAX_SOURCE,
             "V275_SIMC_SOURCE_BLOB_NOT_PINNED:"+name)
        found[name]={"path":full_path,"sha":rows[0]["sha"],
                     "size":rows[0]["size"]}
    return found

def reuse_verified_first_party_bytes(*,root,revision,build,reused,unique,handler_path):
    """Reuse v275's prior verified Git blobs if only the DB2 item scope grew.

    v279/v282 change only v190 physical candidate scope, not the pinned SimC
    revision or unique_gear.cpp. Revalidate original v217 output bytes
    against its immutable completed receipt and exact present upstream bytes
    rather than downloading five identical SimC files again.
    """
    # Exact pinned source bytes can be reused across physical item-scope
    # changes. Honor both historical immutable source stages before GET.
    candidates=(
        ("fresh-pinned-v211-and-permanent-inputs",
         "v275-git-tree-reuse-v1"),
        ("fresh-pinned-v211-from-four-subclass-consumables",
         "v275-git-tree-reuse-four-class-v1"),
        ("fresh-pinned-v211-from-other-consumables",
         "v275-git-tree-reuse-real-other-v1"),
    )
    available=[]
    for name,version in candidates:
        receipt_path=root/".stage_receipts"/(name+".json")
        if receipt_path.is_file():
            try:
                previous=stages._read_receipt(receipt_path)
            except (stages.StageExecutionBlocked,OSError,ValueError,TypeError) as exc:
                raise SimCCompilerInputBlocked(
                    "V275_HISTORICAL_SOURCE_REUSE_INVALID:"
                    +str(exc).split(":",1)[0]) from exc
            # A RUNNING intent is not an immutable complete source. Let
            # the original execute_stage recover/retry it under its identity.
            if previous.get("status")=="RUNNING":
                need(previous.get("stage_id")==name and
                     previous.get("stage_version")==version,
                     "V275_HISTORICAL_STAGE_IDENTITY_INVALID")
                continue
            available.append((name,version))
    if not available:
        return None
    stage_id,stage_version=available[0]
    receipt_path=root/".stage_receipts"/(stage_id+".json")
    try:
        paths,_=stages._safe_paths(root,stage_id,OUTPUTS)
        old=stages._read_receipt(receipt_path)
        need(old.get("status")=="COMPLETE"
             and old.get("stage_id")==stage_id
             and old.get("stage_version")==stage_version
             and old.get("output_paths")=={
                 key:relative for key,(relative,_) in paths.items()},
             "V275_HISTORICAL_STAGE_IDENTITY_INVALID")
        total=stages._verify_outputs(old,paths)
        folder=root/OUTPUT_DIR
        manifest=json.loads((folder/"simc_source_manifest.json")
                            .read_text("utf8"))
        classifier.load_fresh_sources(
            folder,manifest,game_build=build,simc_revision=revision)
        need(manifest["files"]["unique_gear.cpp"]["source_path"]==handler_path and
             (folder/"unique_gear.cpp").read_bytes()==unique
             and all((folder/name).read_bytes()==raw
                     for name,raw in reused.items()),
             "V275_HISTORICAL_SIMC_INPUT_BYTES_DIFFER")
        for name,kind in (("temporary_enchant.inc","temporary_enchant"),
                          ("gem_data.inc","gem_property"),
                          ("permanent_enchant.inc","permanent_enchant")):
            need(season.parse_generated(
                kind,(folder/name).read_bytes())["source_build"]==build,
                "V275_HISTORICAL_GENERATED_BUILD_INVALID")
        stage=stages._summary(old,"REUSED_VERIFIED",False,False,0,total)
    except (stages.StageExecutionBlocked,SimCCompilerInputBlocked,
            classifier.SourceBlocked,season.CatalogBlocked,
            OSError,ValueError,KeyError,TypeError) as exc:
        raise SimCCompilerInputBlocked(
            "V275_HISTORICAL_SOURCE_REUSE_INVALID:"
            +str(exc).split(":",1)[0]) from exc
    return {"schema":SCHEMA,"status":"PINNED_V211_AND_GENERATED_SOURCES_SEALED",
            "source_dir":str(folder.resolve()),
            "manifest_path":str((folder/"simc_source_manifest.json").resolve()),
            "simc_revision":revision,"source_stage":stage,
            "network_calls_by_stage":0,"native_calls":0,
            "source_season_verified":False,
            "user_options_approved":False,"environment_ready":False}


SHARED_DBC="spell_item_enchantment.inc"
SHARED_STAGE="fresh-v275-shared-enchant-dbc"
SHARED_VERSION="pinned-shared-dbc-v1"
SHARED_OUTPUTS={SHARED_DBC:"source/v275_shared_dbc/"+SHARED_DBC,
                "manifest":"source/v275_shared_dbc/manifest.json"}


def _shared_inputs(build,revision):
    return {"game_build":build,"simc_revision":revision,
            "source_path":COMPILER_INPUTS[SHARED_DBC]}


def _shared_record(raw,meta,build):
    need(type(raw) is bytes and 0<len(raw)<=classifier.MAX_SOURCE and
         len(raw)==meta["size"] and seed.git_blob(raw)==meta["sha"],
         "V275_PINNED_SOURCE_BLOB_SHA_MISMATCH:"+SHARED_DBC)
    need(classifier.build_from_header(raw.decode("utf8"),SHARED_DBC)==build,
         "V275_SHARED_DBC_GAME_BUILD_DRIFT")
    return {"source_path":COMPILER_INPUTS[SHARED_DBC],
            "size_bytes":len(raw),"sha256":seed.digest(raw),
            "git_blob_sha1":meta["sha"]}


def load_shared_dbc(*,root,build,revision,expected_receipt=None):
    """Verify the independently sealed original mandatory DBC, never E."""
    paths,receipt_path=stages._safe_paths(root,SHARED_STAGE,SHARED_OUTPUTS)
    receipt=stages._read_receipt(receipt_path)
    stages._check_identity(receipt,SHARED_STAGE,SHARED_VERSION,
        stages._input_sha(SHARED_STAGE,SHARED_VERSION,_shared_inputs(build,revision)),
        paths)
    need(receipt.get("status")=="COMPLETE" and
         (expected_receipt is None or receipt["receipt_sha256"]==expected_receipt),
         "V275_SHARED_DBC_RECEIPT_DRIFT")
    dbc_path=safe_file(root,SHARED_OUTPUTS[SHARED_DBC])
    manifest_path=safe_file(root,SHARED_OUTPUTS["manifest"])
    need(0<dbc_path.stat().st_size<=classifier.MAX_SOURCE and
         0<manifest_path.stat().st_size<=100000,
         "V275_SHARED_DBC_SOURCE_SIZE_INVALID")
    raw=dbc_path.read_bytes()
    manifest_raw=manifest_path.read_bytes()
    need(all(receipt["outputs"].get(k)=={
             "path":SHARED_OUTPUTS[k],"size":len(value),"sha256":seed.digest(value)}
             for k,value in ((SHARED_DBC,raw),("manifest",manifest_raw))),
         "V275_SHARED_DBC_SEALED_OUTPUT_DRIFT")
    doc=json.loads(manifest_raw)
    record=doc["source"]
    need(doc=={**_shared_inputs(build,revision),"source":_shared_record(
        raw,{"size":record["size_bytes"],"sha":record["git_blob_sha1"]},build)},
        "V275_SHARED_DBC_MANIFEST_DRIFT")
    return raw,doc["source"],stages._summary(
        receipt,"REUSED_VERIFIED",False,False,0,len(raw)+len(manifest_raw))


def _seal_shared_dbc(*,root,build,revision,raw,record):
    """Only persist a separate copy on actual incomplete bundle acquisition."""
    doc={**_shared_inputs(build,revision),"source":record}
    encoded=(json.dumps(doc,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    def execute():
        for name,value in ((SHARED_DBC,raw),("manifest",encoded)):
            path=root/SHARED_OUTPUTS[name]
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(value)
    stage=stages.execute_stage(root=root,stage_id=SHARED_STAGE,
        stage_version=SHARED_VERSION,inputs=_shared_inputs(build,revision),
        outputs=SHARED_OUTPUTS,execute=execute,
        validate=lambda paths:paths[SHARED_DBC].read_bytes()==raw and
                              paths["manifest"].read_bytes()==encoded)
    _,_,verified=load_shared_dbc(root=root,build=build,revision=revision,
                                expected_receipt=stage["receipt_sha256"])
    return {**verified,"status":stage["status"]}


def collect(*,stage_root,build,pinned_simc,consumables,transport=None):
    """One incremental v217 stage; return PENDING for missing producers.

    The original v189 producer owns known Midnight receipts. New majors
    use the pinned registered source path from discover_expansion_handlers.
    """
    if not (type(pinned_simc) is dict and
            pinned_simc.get("source_dir") and
            type(consumables) is dict and consumables.get("candidate_path")):
        return pending("V275_V229_OR_V189_SOURCE_PRODUCER_PENDING")
    root,revision,reused,unique,handler_path=original_sources(
        stage_root=stage_root,pinned=pinned_simc,
        consumables=consumables,build=build)
    cached=reuse_verified_first_party_bytes(
        root=root,revision=revision,build=build,
        reused=reused,unique=unique,handler_path=handler_path)
    if cached is not None:
        return cached
    # Fresh v279 physical candidate scope is a successor receipt, never
    # a rewrite of v275's original immutable source-stage identity.
    source_stage_id=consumables["source_stage"]["stage_id"]
    corrected=source_stage_id=="fresh-v189-v190-consumable-physical-other"
    newer=source_stage_id=="fresh-v189-v190-consumable-physical-four-class"
    compiler_stage_id=("fresh-pinned-v211-from-other-consumables"
                       if corrected else
                       "fresh-pinned-v211-from-four-subclass-consumables"
                       if newer else "fresh-pinned-v211-and-permanent-inputs")
    compiler_version=("v275-git-tree-reuse-real-other-v1"
                      if corrected else "v275-git-tree-reuse-four-class-v1"
                      if newer else "v275-git-tree-reuse-v1")
    source_paths={**COMPILER_INPUTS,
                  "unique_gear.cpp":handler_path}
    code=stages.module_dependency_fingerprint([
        Path(__file__),Path(seed.__file__),Path(classifier.__file__),
        Path(season.__file__),Path(stages.__file__)])
    calls=[0]
    def fetch(req,timeout):
        calls[0]+=1
        return (seed.urlopen if transport is None else transport)(
            req,timeout=timeout)
    tree_cache={}
    shared={}
    if (root/".stage_receipts"/(SHARED_STAGE+".json")).is_file():
        try:
            existing=stages._read_receipt(root/".stage_receipts"/(SHARED_STAGE+".json"))
            if existing.get("status")=="COMPLETE":
                shared["raw"],shared["record"],shared["stage"]=load_shared_dbc(
                    root=root,build=build,revision=revision)
        except (stages.StageExecutionBlocked,OSError,ValueError,KeyError,TypeError) as exc:
            raise SimCCompilerInputBlocked(
                "V275_SHARED_DBC_REUSE_INVALID:"+str(exc).split(":",1)[0]) from exc
    def download(name,row):
        req=Request(seed.RAW_BASE+revision+"/"+row["path"],headers={
            "User-Agent":"SIMC-Secondary-v275-source-collector/1.0",
            "Accept":"text/plain"})
        with fetch(req,timeout=90) as response:
            need(response.status==200,"V275_PINNED_SOURCE_HTTP_NON_200:"+name)
            raw=response.read(classifier.MAX_SOURCE+1)
        need(len(raw)==row["size"] and seed.git_blob(raw)==row["sha"],
             "V275_PINNED_SOURCE_BLOB_SHA_MISMATCH:"+name)
        return raw
    def execute():
        # Mandatory J/O DBC first. Reuse its original Git tree lookup cache
        # for the optional files, so the successful path adds no HTTP.
        if "raw" not in shared:
            meta=pinned_git_blobs(revision=revision,
                paths={SHARED_DBC:source_paths[SHARED_DBC]},
                transport=fetch,tree_cache=tree_cache)
            raw=download(SHARED_DBC,meta[SHARED_DBC])
            shared["record"]=_shared_record(raw,meta[SHARED_DBC],build)
            shared["raw"]=raw
        meta=pinned_git_blobs(revision=revision,
            paths={k:v for k,v in source_paths.items() if k!=SHARED_DBC},
            transport=fetch,tree_cache=tree_cache)
        need(seed.git_blob(unique)==meta["unique_gear.cpp"]["sha"] and
             len(unique)==meta["unique_gear.cpp"]["size"],
             "V275_V189_SOURCE_NOT_IN_PINNED_GIT_TREE")
        contents={"unique_gear.cpp":unique,**reused,SHARED_DBC:shared["raw"]}
        for name in COMPILER_INPUTS:
            if name!=SHARED_DBC:
                contents[name]=download(name,meta[name])
        manifest={"schema":classifier.FRESH_SOURCE_SCHEMA,
                  "game_build":build,"simc_revision":revision,"files":{}}
        for name in classifier.FRESH_REQUIRED:
            raw=contents[name]
            manifest["files"][name]={
                "source_path":source_paths[name],
                "size_bytes":len(raw),
                "sha256":seed.digest(raw),
                "git_blob_sha1":seed.git_blob(raw)}
        for name,raw in contents.items():
            file=root/OUTPUTS[name]
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_bytes(raw)
        (root/OUTPUTS["manifest"]).write_text(
            json.dumps(manifest,sort_keys=True,ensure_ascii=False,
                       indent=2,allow_nan=False)+"\n",encoding="utf8")
    def validate(files):
        manifest=json.loads(files["manifest"].read_text("utf8"))
        source_dir=files["manifest"].parent
        classifier.load_fresh_sources(
            source_dir,manifest,game_build=build,simc_revision=revision)
        for name in season.GENERATED.values():
            parsed=season.parse_generated(
                {v:k for k,v in season.GENERATED.items()}[name],
                files[name].read_bytes())
            need(parsed["source_build"]==build,
                 "V275_GENERATED_SOURCE_BUILD_DRIFT:"+name)
        return True
    try:
        stage=stages.execute_stage(
            root=root,stage_id=compiler_stage_id,
            stage_version=compiler_version,
            inputs={"game_build":build,"simc_revision":revision,
                    "v229_source_stage_sha256":
                        pinned_simc["source_stage"]["receipt_sha256"],
                    "v189_source_stage_sha256":
                        consumables["source_stage"]["receipt_sha256"],
                    "v229_seed_receipt_sha256":
                        pinned_simc["simc_receipt_sha256"],
                    "code_sha256":code["sha256"]},
            outputs=OUTPUTS,execute=execute,validate=validate)
    except (seed.SimCSourceBlocked,SimCCompilerInputBlocked,
            classifier.SourceBlocked,season.CatalogBlocked,
            OSError,ValueError) as exc:
        # A sealed byte tamper is not a missing source: keep integrity fail
        # visible. Network/unknown compiler format stays pending, not READY.
        reason=str(exc).split(":",1)[0]
        if reason in ("STAGE_OUTPUT_HASH_MISMATCH",
                      "STAGE_INPUT_FINGERPRINT_MISMATCH",
                      "V275_V189_SOURCE_NOT_IN_PINNED_GIT_TREE",
                      "V275_PINNED_SOURCE_BLOB_SHA_MISMATCH"):
            raise SimCCompilerInputBlocked(reason) from exc
        result={**pending(reason),"network_calls_by_stage":calls[0]}
        if "raw" in shared:
            # Never label this a full v211/v191 compiler source or invent
            # missing optional bytes. Preserve only the authenticated DBC.
            if "stage" not in shared:
                shared["stage"]=_seal_shared_dbc(root=root,build=build,
                    revision=revision,raw=shared["raw"],record=shared["record"])
            result["shared_dbc"]={"status":"PINNED_SHARED_DBC_SEALED",
                "simc_revision":revision,"game_build":build,
                "source_stage":shared["stage"]}
        return result
    folder=root/OUTPUT_DIR
    return {"schema":SCHEMA,"status":"PINNED_V211_AND_GENERATED_SOURCES_SEALED",
            "source_dir":str(folder.resolve()),
            "manifest_path":str((folder/"simc_source_manifest.json").resolve()),
            "simc_revision":revision,
            "source_stage":{k:v for k,v in stage.items() if k!="result"},
            "network_calls_by_stage":calls[0],"native_calls":0,
            "source_season_verified":False,
            "user_options_approved":False,"environment_ready":False}
