#!/usr/bin/env python3
"""Reuse the original v236/v234 Native G observation in the one v216 Build.

No new SimC runner, rating parser, source collector, rounding algorithm or
historical gear references. A content-addressed v236 output folder is the
idempotency boundary: an incomplete/failed prior run NEVER silently reruns.
"""
from __future__ import annotations

import hashlib
import json
import re
from itertools import islice
from pathlib import Path
import v046_static_item_cache as static

import v222_season_budget_contract as budget
import v229_simc_only_source_seed as seed
import v233_source_only_G_probe_profile as profile_source
import v236_sealed_one_native_G as native

SCHEMA = "v277_zero_history_single_native_G_reuse_v1"
OUTPUT_PREFIX = "source/v277_native_G_"
MAX_LOG_SNIPPET = 12_000
MAX_RECEIPT = 200_000


class GNativeStageBlocked(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise GNativeStageBlocked(code)


def sha_file(file):
    hasher = hashlib.sha256()
    with file.open("rb") as stream:
        for part in iter(lambda: stream.read(1024*1024), b""):
            hasher.update(part)
    return hasher.hexdigest()


def _source_pin(collected):
    source=collected.get("fresh_pinned_first_party_simc_source")
    need(type(source) is dict and type(source.get("source_stage")) is dict
         and source["source_stage"].get("status") in (
              "EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED")
         and type(source.get("source_dir")) is str,
         "V277_PINNED_SIMC_SOURCE_REQUIRED")
    p=Path(source["source_dir"])
    f=p/seed.RECEIPT
    need(not p.is_symlink() and not f.is_symlink() and f.is_file()
         and 0<f.stat().st_size<MAX_RECEIPT,
         "V277_PINNED_SIMC_SOURCE_RECEIPT_MISSING")
    receipt=json.loads(f.read_text("utf8"))
    need(receipt.get("schema")==seed.SCHEMA and
         receipt.get("provenance_tree_blob_authenticated") is True and
         receipt.get("simc_generated_build")==collected["expected_game_build"]
         and receipt.get("receipt_sha256")==source.get("simc_receipt_sha256"),
         "V277_PINNED_SOURCE_BUILD_OR_RECEIPT_DRIFT")
    revision=receipt.get("simc_revision")
    need(type(revision) is str and seed.REV.fullmatch(revision),
         "V277_EXACT_SOURCE_REVISION_REQUIRED")
    return revision


def _read_log(folder):
    path=folder/"simc.log"
    if not path.is_file() or path.is_symlink():
        return None
    with path.open("rb") as stream:
        sample=stream.read(MAX_LOG_SNIPPET+1)
    return sample[:MAX_LOG_SNIPPET].decode("utf8","replace")


def _verified_cached(receipt, *, output, profile_receipt, binary_sha,
                     source_revision, game_build, iterations, native_raw=None):
    need(type(receipt) is dict and receipt.get("schema")==native.SCHEMA
         and type(receipt.get("identity")) is dict,
         "V277_EXISTING_NATIVE_RECEIPT_INVALID")
    identity=receipt["identity"]
    need(identity.get("source_receipt_sha256")==
            profile_receipt["receipt_sha256"]
         and identity.get("source_profile_sha256")==
            profile_receipt["physical_profile_sha256"]
         and identity.get("executable_sha256")==binary_sha
         and identity.get("simc_source_revision")==source_revision
         and identity.get("source_game_build")==game_build
         and identity.get("target_ilevel")==profile_receipt["target_ilevel"]
         and identity.get("iterations")==iterations
         and identity.get("compiled_game_build_not_proven") is True,
         "V277_EXISTING_NATIVE_IDENTITY_CHANGED")
    for name,key in (("input.simc","executed_input_sha256"),
                     ("native.json","native_json2_sha256"),
                     ("simc.log","native_log_sha256")):
        path=output/name
        expected=(identity.get(key) if name=="input.simc"
                  else receipt.get(key))
        if expected is None:
            need(not path.exists(),"V277_UNRECEIPTED_NATIVE_OUTPUT_EXISTS")
        else:
            need(path.is_file() and not path.is_symlink()
                 and (seed.digest(native_raw) if name=="native.json" and native_raw is not None
                      else sha_file(path))==expected,
                 "V277_NATIVE_OUTPUT_SHA_DRIFT:"+name)
    status=receipt.get("status")
    if status=="PASS_NATIVE_OBSERVED_G_UNPROMOTED":
        need(receipt.get("returncode")==0
             and receipt.get("new_native_calls")==1
             and type(receipt.get("observed_G")) is dict,
             "V277_SUCCESSFUL_NATIVE_RECEIPT_FIELDS_INVALID")
        observed=receipt["observed_G"]
        original={k:v for k,v in observed.items() if k!="receipt_sha256"}
        need(observed.get("receipt_sha256")==seed.digest(
             seed.canonical(original).encode("utf8"))
             and observed.get("native_json2_sha256")==
                 receipt["native_json2_sha256"]
             and observed.get("source_simc_revision")==source_revision
             and observed.get("source_profile_receipt_sha256")==
                 profile_receipt["receipt_sha256"]
             and observed.get("target_ilevel")==profile_receipt["target_ilevel"]
             and observed.get("generic_G_numeric_reference_usable") is True
             and observed.get("generic_G_current_season_membership_required")
                 is False
             and observed.get("full_G_approved") is False
             and observed.get("environment_ready") is False,
             "V277_NATIVE_STATIC_G_OR_SOURCE_RECEIPT_DRIFT")
        rounded=budget.standardize_representative_G(
            observed_G_total=observed["observed_G_total"],
            target_ilevel=observed["target_ilevel"],
            source_observation_sha256=observed["native_json2_sha256"])
        need(observed.get("standardized_G_preview_unapproved")==rounded,
             "V277_EXISTING_G_ROUNDING_DRIFT")
        return {"status":"G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING",
                "observed_G_total":observed["observed_G_total"],
                "observed_G_vector":observed["observed_G_vector"],
                "standardized_G":rounded["standardized_G"],
                "standardization":rounded,
                "native_json2_sha256":observed["native_json2_sha256"],
                "native_receipt_sha256":sha_file(output/"receipt.json"),
                "source_profile_receipt_sha256":
                    profile_receipt["receipt_sha256"],
                "native_binary_sha256":binary_sha,
                "new_native_calls":0,
                "full_G_approved":False,
                "environment_ready":False}
    need(status in ("FAIL_NATIVE_EXIT","FAIL_NATIVE_JSON2_MISSING",
                    "FAIL_NATIVE_ERROR_OR_STATIC_MISMATCH") and
         receipt.get("new_native_calls")==1,
         "V277_EXISTING_NATIVE_STATUS_UNSAFE")
    return {"status":"G_NATIVE_ATTEMPT_FAILED_NO_AUTOMATIC_RETRY",
            "native_status":status,
            "native_returncode":receipt.get("returncode"),
            "native_error":receipt.get("error"),
            "native_log_excerpt":_read_log(output),
            "native_receipt_sha256":sha_file(output/"receipt.json"),
            "new_native_calls":0,"full_G_approved":False,
            "environment_ready":False}


def _reuse_locator(root, native_sha):
    return root/"source"/("v277_G_owner_"+native_sha+".json")


def _remember_reuse_locator(root, output, profile, profile_receipt, outcome):
    """Optional direct locator, not authority; original receipt stays intact."""
    if outcome.get("status")!="G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING":
        return
    try:
        target=_reuse_locator(root,outcome["native_json2_sha256"])
        if target.exists() or target.is_symlink():
            return
        value={"folder":output.resolve().relative_to(root.resolve()).as_posix(),
               "profile":profile.resolve().relative_to(root.resolve()).as_posix(),
               "profile_receipt":profile_receipt.resolve().relative_to(root.resolve()).as_posix(),
               "native_receipt_sha256":outcome["native_receipt_sha256"]}
        with target.open("x",encoding="utf8") as stream:
            json.dump(value,stream,sort_keys=True,separators=(",",":"))
    except (OSError,ValueError,TypeError,KeyError):
        return


def _recover_old_reuse_locator(root, native_sha):
    """Bounded migration for old installed workspaces, not a full source scan.

    Only on a baseline miss with no direct locator. Original v277 receipt
    and v257 source filenames are locators; the normal replay below remains
    the authority. No raw JSON2 or binary read in this discovery step.
    """
    source=root/"source"
    folders=list(islice(source.glob("v277_native_G_*"),17))
    if len(folders)>16:return None
    hits=[]
    for folder in folders:
        file=folder/"receipt.json"
        if (folder.is_symlink() or file.is_symlink() or not file.is_file()
                or not 0<file.stat().st_size<=MAX_RECEIPT):
            continue
        raw=file.read_bytes(); receipt=json.loads(raw)
        if (receipt.get("status")=="PASS_NATIVE_OBSERVED_G_UNPROMOTED"
                and receipt.get("native_json2_sha256")==native_sha):
            hits.append((folder,seed.digest(raw),receipt["identity"]["source_receipt_sha256"]))
    if len(hits)!=1:return None
    folder,receipt_sha,profile_sha=hits[0]
    profiles=list(islice(source.glob("v257_one_spec_G_probe_receipt_*.json"),33))
    if len(profiles)>32:return None
    matches=[]
    for prepared in profiles:
        if (prepared.is_symlink() or not prepared.is_file()
                or not 0<prepared.stat().st_size<=MAX_RECEIPT):
            continue
        doc=json.loads(prepared.read_bytes())
        if doc.get("receipt_sha256")!=profile_sha:continue
        profile=prepared.with_name(prepared.name.replace("_probe_receipt_","_probe_")).with_suffix(".simc")
        if profile.is_file() and not profile.is_symlink():
            matches.append({"folder":folder.relative_to(root).as_posix(),
                            "profile":profile.relative_to(root).as_posix(),
                            "profile_receipt":prepared.relative_to(root).as_posix(),
                            "native_receipt_sha256":receipt_sha})
    return matches[0] if len(matches)==1 else None


def reuse_installed_plain_records(*, sessions_root, environment_result, identities):
    """All requested exact bare variants or none, with no Native/network.

    The installed G source SHA, not a locator, authorizes source lookup.
    Translate the source-only namespace ONLY after actual original source
    verification. These rows belong to an installed-source session snapshot.
    """
    if (type(environment_result) is not dict or not identities or len(identities)>14
            or any(type(i) is not dict or i.get("season")!=static.SEASON
                   or i.get("options")!={} for i in identities)):
        return []
    try:
        import v212_environment_manifest as installed
        result=environment_result["source_compilation"]["verified_environment_install"]
        path=Path(result["stage_output_path"])
        doc,_=installed.read_json(path)
        build=doc["game_build"]; rev=doc["simc_revision"]
        if not re.fullmatch(r"\d+(?:\.\d+){3}",build):
            return []
        root=Path(sessions_root).resolve()/"_fresh_season_sources"/("wago_"+build)
        expected=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
        if (path.is_symlink() or root.is_symlink() or (root/"source").is_symlink()
                or path.resolve()!=expected.resolve()
                or result["manifest_sha256"]!=doc["manifest_sha256"]):
            return []
        owner=doc["trusted_budget_component_source_identities"]["G"]
        native_sha=owner["source_sha256"]
        if (owner["source_verification"]!="EXACT_NATIVE"
                or not re.fullmatch(r"[a-f0-9]{64}",native_sha)
                or any(i["ilevel"]!=doc["target_ilevel"] for i in identities)):
            return []
        locator=_reuse_locator(root,native_sha)
        if locator.is_symlink():return []
        if locator.is_file():
            if not 0<locator.stat().st_size<=4096:return []
            hint=json.loads(locator.read_bytes())
        else:
            hint=_recover_old_reuse_locator(root,native_sha)
            if hint is None:return []
        installed.verify_fresh_installed_environment(doc)
        if set(hint)!={"folder","profile","profile_receipt","native_receipt_sha256"}:
            return []
        def local(name):
            rel=Path(hint[name]); file=root/rel
            if (rel.is_absolute() or ".." in rel.parts or file.is_symlink()
                    or not file.resolve().is_relative_to(root.resolve())):
                raise ValueError("G_LOCATOR_OUTSIDE_STAGE")
            return file.resolve()
        folder=local("folder")
        if folder.parent!=root/"source" or not re.fullmatch(r"v277_native_G_[a-f0-9]{24}",folder.name):
            return []
        receipt_path=folder/"receipt.json"
        profile=local("profile"); prepared_path=local("profile_receipt")
        if (receipt_path.is_symlink() or not receipt_path.is_file()
                or not 0<receipt_path.stat().st_size<=MAX_RECEIPT
                or not 0<prepared_path.stat().st_size<=MAX_RECEIPT
                or not 0<profile.stat().st_size<=10000):
            return []
        receipt_raw=receipt_path.read_bytes()
        if seed.digest(receipt_raw)!=hint["native_receipt_sha256"]:return []
        receipt=json.loads(receipt_raw)
        prepared=json.loads(prepared_path.read_bytes())
        native.check(profile.read_bytes(),prepared,
                     expected_source_revision=rev,expected_game_build=build)
        wanted={static.digest(i) for i in identities}
        expected_keys={static.digest({"season":static.SEASON,"slot":static.normalize_slot(slot),
            "item_id":iid,"ilevel":prepared["target_ilevel"],"options":{}})
            for slot,iid in prepared["selected_G_slot_ids"].items()}
        # A different physical representative is a normal miss; do not
        # hash/parse its large Native outputs just to discover zero savings.
        if not wanted<=expected_keys:return []
        binary_sha=receipt["identity"]["executable_sha256"]
        if not re.fullmatch(r"[a-f0-9]{64}",binary_sha):return []
        raw_file=folder/"native.json"
        if (raw_file.is_symlink() or not raw_file.is_file()
                or not 0<raw_file.stat().st_size<=static.MAX_NATIVE_BYTES):return []
        raw=raw_file.read_bytes()
        outcome=_verified_cached(receipt,output=folder,profile_receipt=prepared,
            binary_sha=binary_sha,source_revision=rev,game_build=build,iterations=1,native_raw=raw)
        if (outcome["status"]!="G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING"
                or outcome["native_json2_sha256"]!=native_sha
                or prepared["target_ilevel"]!=doc["target_ilevel"]
                or outcome["standardized_G"]!=doc["official_G"]
                or outcome["standardization"]!=doc["v222_reconciled_budget"]["G_standardization"]):
            return []
        _remember_reuse_locator(root,folder,profile,prepared_path,outcome)
        records=static.native_records(raw,season=static.SEASON,
            artifact_id="V277_INSTALLED_G_EXACT_SESSION_ONLY",expected_revision=rev)
        selected=prepared["selected_G_slot_ids"]; observed={}
        for record in records:
            slot=native.native.SLOT_REMAP.get(record["observed_slot"],record["observed_slot"])
            ident=record["identity"]
            if (slot not in selected or slot in observed or ident["item_id"]!=selected[slot]
                    or ident["ilevel"]!=prepared["target_ilevel"] or ident["options"]!={}
                    or record["modifiers_present"] or record["metadata"]["item_db_source"]!="local"
                    or not rev.startswith(record["metadata"]["native_revision"])):
                return []
            observed[slot]=record
        if set(observed)!=set(selected):return []
        keys={static.digest(r["identity"]):r for r in observed.values()}
        if len(keys)!=len(observed) or not wanted<=set(keys):return []
        scope={"game_build":build,"source_revision":rev,
               "source_season":"simc_"+build.replace(".","_"),
               "source_sha256":native_sha,
               "native_receipt_sha256":hint["native_receipt_sha256"],
               "profile_receipt_sha256":prepared["receipt_sha256"]}
        return [{**keys[k],"metadata":{**keys[k]["metadata"],
                    static.ENVIRONMENT_G_SCOPE:scope}} for k in sorted(wanted)]
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return []


def collect(*, sessions_root, collected, binary, iterations=1,
            timeout_seconds=180):
    """If installed binary exists, execute at most one original v236 probe.

    No extra user seed/hash field. Same bytes+source+profile reuse the cached
    result; any partial or corrupt prior output blocks instead of repeating
    potentially expensive Native work.
    """
    pending={"schema":SCHEMA,
             "status":"G_NATIVE_SOURCE_PROFILE_OR_BINARY_PENDING",
             "observed_G_total":None,"standardized_G":None,
             "new_native_calls":0,"environment_ready":False}
    probe=collected.get("fresh_one_spec_physical_G_probe")
    if (type(probe) is not dict or not probe.get("profile_path") or
        not probe.get("profile_receipt_path")):
        return {**pending,"reason":"V277_V233_G_PROBE_PROFILE_PENDING"}
    if binary is None:
        return {**pending,"reason":"V277_LOCAL_SIMC_BINARY_NOT_CONFIGURED"}
    root=Path(sessions_root).resolve()
    need(root.is_dir() and not root.is_symlink(),
         "V277_ZERO_HISTORY_WORKSPACE_MISSING")
    stage_root=Path(collected["snapshot_receipt_path"]).resolve().parent.parent
    need(stage_root.is_dir() and stage_root.is_relative_to(root),
         "V277_SOURCE_STAGE_OUTSIDE_WORKSPACE")
    profile=Path(probe["profile_path"])
    receipt_file=Path(probe["profile_receipt_path"])
    need(profile.is_file() and receipt_file.is_file()
         and not profile.is_symlink() and not receipt_file.is_symlink()
         and profile.resolve().is_relative_to(stage_root)
         and receipt_file.resolve().is_relative_to(stage_root)
         and 0<receipt_file.stat().st_size<MAX_RECEIPT,
         "V277_G_PROFILE_NOT_SEALED_SOURCE_PATH")
    prepared=json.loads(receipt_file.read_text("utf8"))
    source_rev=_source_pin(collected)
    need(prepared.get("schema")==profile_source.SCHEMA
         and prepared.get("simc_revision")==source_rev
         and prepared.get("game_build_declared_by_simc_source")==
             collected["expected_game_build"]
         and prepared.get("generic_G_physical_conditions_verified") is True
         and prepared.get("generic_G_current_season_membership_required")
             is False,
         "V277_G_GENERIC_PHYSICAL_SOURCE_NOT_READY")
    native.check(profile.read_bytes(),prepared,
                 expected_source_revision=source_rev,
                 expected_game_build=collected["expected_game_build"])
    # Aliases to identical executable bytes reuse existing SHA-bound
    # Native receipts; no separate alias prohibition.
    binfile=Path(binary).expanduser().resolve(strict=True)
    need(binfile.is_file() and not binfile.is_symlink(),
         "V277_NATIVE_BINARY_FILE_REQUIRED")
    bin_sha=sha_file(binfile)
    need(type(iterations) is int and iterations==1
         and type(timeout_seconds) is int and 1<=timeout_seconds<=900,
         "V277_ONE_NATIVE_REFERENCE_POLICY")
    identity={
        "profile_sha256":prepared["physical_profile_sha256"],
        "profile_receipt_sha256":prepared["receipt_sha256"],
        "source_revision":source_rev,
        "game_build":collected["expected_game_build"],
        "target_ilevel":prepared["target_ilevel"],
        "binary_sha256":bin_sha,
        "iterations":iterations,
    }
    key=seed.digest(seed.canonical(identity).encode("utf8"))[:24]
    output=stage_root/(OUTPUT_PREFIX+key)
    if output.exists():
        need(output.is_dir() and not output.is_symlink(),
             "V277_EXISTING_NATIVE_OUTPUT_UNSAFE")
        report=output/"receipt.json"
        need(report.is_file() and not report.is_symlink()
             and 0<report.stat().st_size<MAX_RECEIPT,
             "V277_INCOMPLETE_NATIVE_OUTPUT_NO_AUTOMATIC_RETRY")
        raw=report.read_bytes()
        try:
            doc=json.loads(raw)
        except (ValueError,UnicodeError) as exc:
            raise GNativeStageBlocked(
                "V277_INVALID_SAVED_NATIVE_RECEIPT_NO_RETRY") from exc
        outcome=_verified_cached(doc,output=output,
            profile_receipt=prepared,binary_sha=bin_sha,
            source_revision=source_rev,
            game_build=collected["expected_game_build"],
            iterations=iterations)
        _remember_reuse_locator(stage_root,output,profile,receipt_file,outcome)
        return {**pending,**outcome,
                "native_run_folder":str(output),
                "cache_reused":True,"new_native_calls":0}
    run=native.run(
        profile_path=profile,receipt_path=receipt_file,
        binary=binfile,binary_sha256=bin_sha,
        expected_source_revision=source_rev,
        expected_game_build=collected["expected_game_build"],
        output_dir=output,max_new=1,iterations=iterations,
        timeout_seconds=timeout_seconds)
    outcome=_verified_cached(run,output=output,
        profile_receipt=prepared,binary_sha=bin_sha,
        source_revision=source_rev,
        game_build=collected["expected_game_build"],
        iterations=iterations)
    _remember_reuse_locator(stage_root,output,profile,receipt_file,outcome)
    return {**pending,**outcome,
            "native_run_folder":str(output),
            "cache_reused":False,
            "new_native_calls":run["new_native_calls"]}
