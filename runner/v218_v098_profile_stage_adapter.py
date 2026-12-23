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
    "2rM4Lses5mxjnSZKmjtyc/v3HPnwPpBNTQibOXfJR2y80mpLzZcUgF89BAtMKQoqBn9RLs9BR42HN1fr+9VqeHsR8jnekOtZ0ueZ"
    "cKKeYjOCbkZjU4gCo1FwAyzvHJBCAdypMRauTVldpmB1bWBuE5uCvK4wRcHnqiSgQ29eCeJn1uT5Og6aOYGPZw38iTimUXDYmnyD"
    "uWRcBulLcIJa0lnrILKxIltSlbjuijPeAGgKhuKeq7XAMmz0cpJf393dXpXVsg+GvURF/n4WYI5mfbkj+fSx3Jw4toEDTkeq7U82"
    "W9UmAvVoF6MWlWtL6BADdlR0xLXzDDBQKQLvDEUFe0wJa02QAbPT72d+/Vvab+eiBofVmNN9c4gG8zmyASE8SRjGppiiPWCogHq3"
    "1jY+piku2Vaa9BCN2iRpKtCPDhTaqyKpXp4qMgMLzQ0cngqxHIg5UQ1gLKMUQuEmizo0B5ivyfkkEleUrlIYA3srAzRCjLkChRxD"
    "hHntoH9gq8ViXkTDN6wfAvN4cXO/ult2iVIPHeFvN4BY+zpBnsvXhRx84QovhawMmqSsqmnNlaMaATb70oJ1XuZoYEtnAGsCpA4w"
    "refP8RDv3YyRUqebVe+n8Fva3jBLbLucgdvNLq32OfDcvs3rZGTVhX2gmtW7gsHM9W1IKDIK7I5bgdO4OaO7emOwllyPuyuYe45M"
    "43MAaN9vO146GDtAtu09l28YN172MZjKEM1QZoNdRJMrZ+Rr9tlpLlImQhZC5gyTpBgHaRhwWxkLPfqyHlLnm5992m7ub59ehFa4"
    "3tRxqk8zf+7XQyWOYWOvUpYwRgasu2MvzfCl3R377OuOdlY63kHpcfnrsQLI/bKeybs82SHdQjwsITc4TnjPXMOCvWm3dI5ULKv7"
    "HX/xnnkevu4wTdnsmejIR3ouOlv/9Qy7Tmya/p5acHrUocVR0o4ODKcYDr6UIA3XvM79QgA09z/OOYycSD3cf/hxLcSjEXfXYJFP"
    "17f3HFy026zu9wHlQi7WkFlcMPzwGw++STHxf310+++bzU1/Ux9Qrr/H39/XPD/4DrPoxo50P1g5LWw3r87i+m25O6Dl9Zc8TFh3"
    "YePcZZJVxbrjWt5zCwL5b8ef7nvWCL+otMa9YVqdgc+a7NP+yyJWY7kBj63L9YZTWbtTFNXtqU9bTuPq1ZeW4oHbGmzYzri3otN7"
    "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"
)
_PROFILE_IMPORT_INDEX_SHA256="2cc1a828163dab05c6e88d41c9310c500500c8ae755ed1d0620b00dde87dd49c"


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
