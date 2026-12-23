#!/usr/bin/env python3
"""Adapter to existing v098 builder; no new profile generator."""
from __future__ import annotations
import base64,functools,hashlib,json,pathlib,sys,zlib
import v098_target_user_scenario_bootstrap as bootstrap
import v217_stage_execution_engine as engine
import v212_environment_manifest as installed_manifest

SCHEMA="v218_v098_profile_stage_adapter_v1"
STAGE_ID="v098_target_profile"
STAGE_VERSION="v098_profile_stage_v1"
OUTPUTS={"profile":"profile.simc","scenario":"scenario.json",
         "fillers":"fillers.json","manifest":"manifest.json",
         "bootstrap_result":"v098_bootstrap_result.json"}

def _data_path(path):
    path=pathlib.Path(path).expanduser()
    if not path.is_file() or path.is_symlink():
        raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
    return path


def _fingerprint(raw):
    return {"sha256":hashlib.sha256(raw).hexdigest(),"size":len(raw)}


def _sha_file(path):
    return _fingerprint(_data_path(path).read_bytes())

# Reuse the same optimized import traversal for profile and A7 readers.
from ssfindout_code_fingerprint import (module_dependency_fingerprint as _profile_module_dependency_fingerprint,
                                        reader_parsed_imports)

# Release-owned exact source observations, NOT persisted/user-supplied cache.
# Generated using the original v217 ast.walk algorithm on identical public
# runner bytes under CPython 3.12.16 and 3.13.5; the tables matched byte for byte.
# CPython 3.13.2 independently verified against every observation and
# the original complete dependency graphs on Windows.
# Each entry is [raw source SHA256, ALL absolute import names], including
# unresolved names. The reader independently checks each current file SHA
# and resolves every name again. Changed files still use the original parser.
# v218 itself is intentionally excluded (no self-referential digest).
# These observations are part of trusted product source, not an admission,
# receipt, closure, or authority for any external payload.
_PROFILE_IMPORT_INDEX = (
    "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"
    "a5iEmPeibFPrMtL+eg9dfne+1Pf/+/8Od1mt"
)

_PROFILE_IMPORT_INDEX_SHA256="ce98bf943e1e183f839d44386627abc5b0d224947005b596b260a6a0a0cfb326"


def _profile_import_memo(root):
    memo=reader_parsed_imports()
    # Only interpreter versions on which the complete observation was
    # independently generated/compared. Other versions parse normally.
    if sys.implementation.name!="cpython":
        return memo
    version=tuple(sys.version_info[:3])
    if version not in ((3,12,16),(3,13,5),(3,13,2)):
        # PERF66: exact ordinary CPython 3.15.3 Windows x64 observation.
        # Do not enable untested free-threaded, ARM, or future patch builds.
        if (version!=(3,15,3) or sys.platform!="win32" or
                getattr(sys.version_info,"releaselevel",None)!="final"):
            return memo
        import sysconfig
        if (sysconfig.get_platform()!="win-amd64" or
                sysconfig.get_config_var("Py_GIL_DISABLED")):
            return memo
    # This constant is shipped with this trusted code. No disk/env/HTTP
    # input can supply or replace it. Exact file hash guards every hit.
    try:
        raw=zlib.decompress(base64.b64decode(_PROFILE_IMPORT_INDEX,validate=True))
        if hashlib.sha256(raw).hexdigest()!=_PROFILE_IMPORT_INDEX_SHA256:
            return memo
        index=json.loads(raw)
    except (ValueError,TypeError,zlib.error):
        return memo
    for relative,(sha,names) in index.items():
        memo.setdefault(root/relative,(sha,tuple(names)))
    return memo



@functools.lru_cache(maxsize=1)
def _code_contract():
    api_file=pathlib.Path(__file__).with_name("v113_local_web_api.py")
    return _profile_module_dependency_fingerprint([__file__,api_file],
        parsed_imports=_profile_import_memo(api_file.resolve().parent))

def profile_data_fingerprints(user,*,independent_334=False,
        independent_target_level=False,source_first_stage=False,
        current_season_product=False,source_catalog_path=None,
        _source_catalog_fingerprint=None,_pure_catalog_snapshot=None):
    character=user.get("character") if type(user) is dict else None
    key=((character.get("class"),character.get("spec"))
         if type(character) is dict else None)
    data={}
    pure_mode=bool(key is not None and
        (key in bootstrap.PURE_PRODUCT_SPECS or independent_334 or
         independent_target_level or source_first_stage or current_season_product))
    catalog=None
    if pure_mode:
        # Decode and fingerprint the very same bytes, not two separate reads.
        path=_data_path(bootstrap.pure.DEFAULT_CATALOG)
        if _pure_catalog_snapshot is None:
            raw=path.read_bytes()
            fingerprint=_fingerprint(raw)
        else:
            # v106 owns its base catalog SHA and passes the exact read
            # within this call; standalone stage calls remain independent.
            if _pure_catalog_snapshot["path"]!=path.resolve():
                raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
            raw=_pure_catalog_snapshot["raw"]
            fingerprint=dict(_pure_catalog_snapshot["value"])
        catalog=bootstrap.pure.validate_season(json.loads(raw.decode("utf8")))
        data["pure_season_catalog"]=fingerprint
    source_free=bool(pure_mode and catalog is not None and
                     "/".join(key) in catalog["specializations"])
    if source_first_stage or (
            current_season_product and source_catalog_path is None):
        # Legacy packaged source only. v212-installed profiles are bound to
        # their EXACT new-season v213 catalog and installed receipt by v106,
        # so never read old season gear/tier/budget files as dependencies.
        data["season_gear"]=_sha_file(bootstrap.source_first.gear.DEFAULT)
        data["season_tier"]=_sha_file(bootstrap.source_first.TIER_PATH)
        data["season_budget"]=_sha_file(bootstrap.source_first.BUDGET_PATH)
    if source_catalog_path is not None:
        path=_data_path(source_catalog_path)
        if _source_catalog_fingerprint is None:
            data["v213_source_catalog"]=_sha_file(path)
        else:
            # Private v106 call-local result of the original verified read.
            # No global cache or path/mtime-based shortcut. Other callers
            # still read the file independently, as does v096 source replay.
            if _source_catalog_fingerprint["path"]!=path.resolve():
                raise engine.StageExecutionBlocked("V218_PROFILE_DATA_INPUT_MISSING")
            data["v213_source_catalog"]=dict(_source_catalog_fingerprint["value"])
    if not source_free and key is not None:
        entry=next((row for row in bootstrap.common.metadata.SOURCE_BACKED
                    if row.key==key),None)
        if entry is not None:
            data["legacy_profile_fixture"]=_sha_file(
                bootstrap.common.FIXTURES/entry.source_fixture)
    return {name:data[name] for name in sorted(data)}

def session_identity(user,*,independent_334=False,independent_target_level=False,
        source_first_stage=False,current_season_product=False,source_catalog_path=None,
        _source_catalog_fingerprint=None,_pure_catalog_snapshot=None):
    code=_code_contract()
    payload={"schema":SCHEMA,"stage_id":STAGE_ID,"stage_version":STAGE_VERSION,
        "code_sha256":code["sha256"],"code_module_count":code["module_count"],
        "data_fingerprints":profile_data_fingerprints(
            user,independent_334=independent_334,
            independent_target_level=independent_target_level,
            source_first_stage=source_first_stage,
            current_season_product=current_season_product,
            source_catalog_path=source_catalog_path,
            _source_catalog_fingerprint=_source_catalog_fingerprint,
            _pure_catalog_snapshot=_pure_catalog_snapshot),
        "mode":{"independent_334":bool(independent_334),
                "independent_target_level":bool(independent_target_level),
                "source_first_stage":bool(source_first_stage),
                "current_season_product":bool(current_season_product)}}
    return {**payload,"identity_sha256":
            engine.digest(engine.canonical(payload).encode("utf8"))}

def _inputs(identity):
    return {"session_identity_sha256":
            engine.digest(engine.canonical(identity).encode("utf8")),
            "profile_stage_identity_sha256":
            identity["profile_stage"]["identity_sha256"]}

def _validate(paths,user):
    try:
        manifest=json.loads(paths["manifest"].read_text(encoding="utf8"))
        json.loads(paths["scenario"].read_text(encoding="utf8"))
        json.loads(paths["fillers"].read_text(encoding="utf8"))
        bootstrap_result=json.loads(paths["bootstrap_result"].read_text(encoding="utf8"))
        if (type(manifest) is not dict or type(bootstrap_result) is not dict or
            bootstrap_result.get("schema")!=bootstrap.SCHEMA or
            bootstrap_result.get("generated_manifest")!=str(paths["manifest"])):
            return False
        plan=bootstrap.entry.run_manifest(paths["manifest"],plan_only=True)
        character=user.get("character")
        if type(character) is dict:
            if plan.get("class")!=character.get("class") or plan.get("spec")!=character.get("spec"):
                return False
        return True
    except Exception:return False

def current_season_approved_optional_choices(installed_environment=None,*,installed_path=None,
                                             optional_registry=None):
    """Read from the ONE installed v212 season registry; no v108 promotion.

    The caller provides the already validated v212 document, never a
    browser-submitted token list. Historical installs with no registry retain
    exactly the old source_default/disabled behavior and identity.
    """
    if installed_environment is None:
        return _optional_choices_from_verified_registry(None)
    # Independent callers still authenticate the installed identity.
    installed_manifest.verify_fresh_installed_environment(
        installed_environment)
    from v995_optional_consumable_refresh import effective_registry
    optional=(optional_registry if optional_registry is not None else
              effective_registry(installed_path,installed_environment))
    return _optional_choices_from_verified_registry(optional)


def _optional_choices_from_verified_registry(optional):
    """Pure projection of an already authenticated registry, never admission."""
    choices={name:["source_default"] for name in
             ("food","potion","augmentation")}
    if optional is not None:
        for name in choices:
            choices[name].extend(
                row["simc_token"] for row in
                optional["categories"][name]["options"])
    return choices


def _verified_fresh_season_consumables(user,installed_environment=None,*,installed_path=None):
    """Forward actual user F/O-safe optional SimC tokens, not old J/F budgets.

    The source-v212 installed flask and physical gems remain authoritative.
    Optional food/potion/augmentation effects are native SimC assignments.
    Unadmitted module/alternate flask/diamond choices must not disappear
    silently from a runnable web plan.
    """
    chosen=user.get(bootstrap.CONSUME_FIELD)
    if chosen is None:
        return None
    bootstrap.need(type(chosen) is dict and
                   set(chosen)==bootstrap.consumer.CHOICE_FIELDS,
                   "FRESH_SEASON_USER_CONSUMABLE_FIELDS_INVALID")
    bootstrap.need(chosen["flask"]=="source_default" and
                   chosen["diamond_id"]==0 and
                   chosen["omnium_talents"]=="source_default",
                   "FRESH_SEASON_FLASK_DIAMOND_OR_MODULE_NOT_ADMITTED")
    approved=current_season_approved_optional_choices(installed_environment,
                                                       installed_path=installed_path)
    optional={}
    for name in ("food","potion","augmentation"):
        token=chosen[name]
        # v108.SUPPORTED documents historical SimC spelling, NOT
        # admission of a current-season physical item/effect/use condition.
        # Both the visible UI and direct API must use the same owner.
        bootstrap.need(
            type(token) is str and
            (token in approved[name] or token=="disabled"),
            "FRESH_SEASON_OPTIONAL_CONSUMABLE_NOT_INSTALLED:"+name)
        token="disabled" if token=="source_default" else token
        optional[name]=token
    return optional


def build_or_reuse(*,user,session_folder,binary,revision,static_cache,
        independent_334=False,independent_target_level=False,
        current_season_product=False,source_catalog_path=None,
        verified_fresh_environment_result=None):
    # v433 can compose selected user profile + G/L with v432 without a
    # runtime manifest. Until v096 validates that *revised* B and cache
    # identity, do not let the web stage mistake the unadmitted preview
    # for a runnable fresh v212 user session. Existing v208 static-L
    # hydration remains a separate, unchanged explicit Start owner.
    if verified_fresh_environment_result is not None and (
            user["special_items"] or user["embellishments"]):
        raise engine.StageExecutionBlocked(
            "V218_FRESH_B8_SELECTED_PROFILE_BUDGET_NOT_RUNTIME_ADMITTED")
    folder=pathlib.Path(session_folder).expanduser().resolve()
    generated=folder/"generated"
    generated.mkdir(parents=True,exist_ok=True)
    identity_path=folder/"V106_SESSION_IDENTITY.json"
    if not identity_path.is_file() or identity_path.is_symlink():
        raise engine.StageExecutionBlocked("V218_SESSION_IDENTITY_MISSING")
    try:identity=json.loads(identity_path.read_text(encoding="utf8"))
    except (OSError,ValueError,TypeError) as exc:
        raise engine.StageExecutionBlocked("V218_SESSION_IDENTITY_INVALID") from exc
    if type(identity) is not dict or type(identity.get("profile_stage")) is not dict:
        raise engine.StageExecutionBlocked("V218_PROFILE_STAGE_IDENTITY_MISSING")
    paths={name:generated/relative for name,relative in OUTPUTS.items()}
    def execute():
        if verified_fresh_environment_result is not None:
            if not current_season_product:
                raise engine.StageExecutionBlocked(
                    "V218_FRESH_INSTALLED_PROFILE_MODE_MISMATCH")
            # The ordinary installed route may consume the exact immutable
            # static snapshot already bound by v106, but not a changed path.
            if static_cache is not None:
                with pathlib.Path(static_cache).open("rb") as source:
                    observed=hashlib.file_digest(source,"sha256").hexdigest()
                if observed!=identity.get("static_cache_sha256"):
                    raise engine.StageExecutionBlocked("V218_FRESH_STATIC_CACHE_IDENTITY_DRIFT")
            elif identity.get("static_cache_sha256") is not None:
                raise engine.StageExecutionBlocked("V218_FRESH_STATIC_CACHE_IDENTITY_DRIFT")
            # No extra manifest I/O or new admission gate for a BASE run.
            # An actual selected optional effect must match the exact
            # installed source, also checked by v113 before costly Native.
            chosen=user.get(bootstrap.CONSUME_FIELD) or {}
            selected_optional=any(chosen.get(name) not in
                (None,"source_default","disabled")
                for name in ("food","potion","augmentation"))
            installed_doc=None
            installed_path=None
            if selected_optional:
                install=verified_fresh_environment_result.get(
                    "source_compilation",{}).get(
                        "verified_environment_install")
                if type(install) is not dict:
                    raise engine.StageExecutionBlocked(
                        "FRESH_OPTIONAL_INSTALLED_SEASON_MISSING")
                installed_path=pathlib.Path(install["stage_output_path"])
                installed_doc,_=installed_manifest.read_json(installed_path)
                installed_manifest.verify_fresh_installed_environment(installed_doc)
            result=bootstrap.run_from_verified_environment_build(
                user,generated,binary,revision,
                environment_result=verified_fresh_environment_result,
                season_controls=_verified_fresh_season_consumables(
                    user,installed_environment=installed_doc,installed_path=installed_path),
                execute=False,
                **({"plain_static_cache_path":static_cache} if static_cache is not None else {}))
        else:
            result=bootstrap.build(user,generated,binary,revision,static_cache,
                independent_334=independent_334,
                independent_target_level=independent_target_level,
                current_season_product=current_season_product,
                source_catalog_path=(source_catalog_path if current_season_product else None))
        encoded=json.dumps(result,sort_keys=True,ensure_ascii=False,
                           indent=2,allow_nan=False)+"\n"
        bootstrap.put_once(paths["bootstrap_result"],encoded)
        return result
    result=engine.execute_stage(root=generated,stage_id=STAGE_ID,
        stage_version=STAGE_VERSION,inputs=_inputs(identity),outputs=OUTPUTS,
        execute=execute,validate=lambda output_paths:_validate(output_paths,user))
    bootstrap_result=(result["result"] if result["result"] is not None else
        json.loads(paths["bootstrap_result"].read_text(encoding="utf8")))
    summary={"schema":SCHEMA,"stage_id":STAGE_ID,"status":result["status"],
        "executed":result["executed"],"reused":result["reused"],
        "recovered":result["recovered"],"input_fingerprint":result["input_fingerprint"],
        "receipt_sha256":result["receipt_sha256"],"output_count":result["output_count"],
        "output_bytes":result["output_bytes"],"receipt_writes":result["receipt_writes"],
        "native_calls":0,"network_calls":0,"cache_mutations":0}
    return bootstrap_result,summary

def verify_existing(session_folder,identity):
    if type(identity) is not dict or type(identity.get("profile_stage")) is not dict:
        raise engine.StageExecutionBlocked("V218_PROFILE_STAGE_IDENTITY_MISSING")
    folder=pathlib.Path(session_folder).expanduser().resolve()
    return engine.verify_stage(root=folder/"generated",stage_id=STAGE_ID,
        stage_version=STAGE_VERSION,inputs=_inputs(identity),outputs=OUTPUTS)
