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
# The earlier Windows 3.13.2 / 3.15.3 verification preceded this refresh;
# the refreshed rows were reproduced on 3.12.16 and 3.13.5.
# Each entry is [raw source SHA256, ALL absolute import names], including
# unresolved names. The reader independently checks each current file SHA
# and resolves every name again. Changed files still use the original parser.
# v218 itself is intentionally excluded (no self-referential digest).
# These observations are part of trusted product source, not an admission,
# receipt, closure, or authority for any external payload.
_PROFILE_IMPORT_INDEX = (
    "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"
)
_PROFILE_IMPORT_INDEX_SHA256="a98b7c5c8802e7355748025cc30728bfc716a6fbfae43cb28804bc677522dbd4"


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
