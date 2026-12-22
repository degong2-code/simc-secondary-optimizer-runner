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
# Each entry is [raw source SHA256, ALL absolute import names], including
# unresolved names. The reader independently checks each current file SHA
# and resolves every name again. Changed files still use the original parser.
# v218 itself is intentionally excluded (no self-referential digest).
# These observations are part of trusted product source, not an admission,
# receipt, closure, or authority for any external payload.
_PROFILE_IMPORT_INDEX = (
    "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"
    "vzvf6vv//X+Edg+z"
)

_PROFILE_IMPORT_INDEX_SHA256="ee193da77273923114e0f32ffacdae1718f224541cbb3c53d0d572e4bd992f28"


def _profile_import_memo(root):
    memo=reader_parsed_imports()
    # Only interpreter versions on which the complete observation was
    # independently generated/compared. Other versions parse normally.
    if (sys.implementation.name!="cpython" or
            tuple(sys.version_info[:3]) not in ((3,12,16),(3,13,5))):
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
