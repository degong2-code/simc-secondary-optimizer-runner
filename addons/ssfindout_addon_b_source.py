"""Optional workspace-local trait source + managed CLI binding.

No WCL calls, season rebuild, arbitrary path upload or historical artifact
dependency. Reuse existing v212 read-only admission and v229 pinned acquisition.
"""
from __future__ import annotations
import json, os, pathlib, tempfile, urllib.request
import v113_local_web_api as web
import v229_simc_only_source_seed as source
from ssfindout_talent_conversion import Converter, git_blob, digest, need

def _atomic(path,raw):
    # Exact Git bytes, not the core's text writer (Windows newline translation).
    fd,temp=tempfile.mkstemp(prefix=".trait-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)

def _safe_dir(path):
    path=pathlib.Path(path)
    need(not path.is_symlink() and (not path.exists() or path.is_dir()),"ADDON_B_SOURCE_DIRECTORY_INVALID")
    path.mkdir(parents=True,exist_ok=True)
    return path

def trait_bytes(root,revision,build,*,transport=urllib.request.urlopen):
    need(type(revision) is str and source.REV.fullmatch(revision),"ADDON_B_EXACT_REVISION_REQUIRED")
    need(type(build) is str and source.BUILD.fullmatch(build),"ADDON_B_GAME_BUILD_REQUIRED")
    root=_safe_dir(root)
    directory=_safe_dir(root/revision)
    path=directory/"trait_data.inc"
    receipt=directory/"trait_identity.json"
    def verify(raw,identity):
        need(type(identity) is dict and identity.get("schema")=="addon_b_trait_source_v1"
             and identity.get("source_sha")==revision and identity.get("game_build")==build
             and identity.get("size")==len(raw) and 0<len(raw)<=source.MAX_TALENT_FILE
             and identity.get("git_blob")==git_blob(raw) and identity.get("sha256")==digest(raw),
             "ADDON_B_TRAIT_SOURCE_CACHE_INVALID")
        need(raw.split(b"\n",1)[0].rstrip(b"\r")==b"// Player trait definitions, wow build "+build.encode(),
             "ADDON_B_TRAIT_BUILD_MISMATCH")
        return raw,identity["git_blob"]
    if receipt.exists():
        need(receipt.is_file() and not receipt.is_symlink() and receipt.stat().st_size<=4096,
             "ADDON_B_TRAIT_SOURCE_RECEIPT_INVALID")
        need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=source.MAX_TALENT_FILE,
             "ADDON_B_TRAIT_SOURCE_CACHE_INVALID")
        return verify(path.read_bytes(),json.loads(receipt.read_bytes()))
    need(not path.is_symlink(),"ADDON_B_TRAIT_SOURCE_PATH_INVALID")
    row=source.discover_generated_tree(revision,transport=transport,talent_only=True)[source.OPTIONAL_TALENT_FILE]
    raw=source.fetch_generated_blob(revision=revision,name=source.OPTIONAL_TALENT_FILE,
              expected_sha=row["sha"],expected_size=row["size"],transport=transport,timeout=30)
    need(len(raw)==row["size"],"ADDON_B_TRAIT_SOURCE_SIZE_MISMATCH")
    identity=dict(schema="addon_b_trait_source_v1",source_sha=revision,game_build=build,
                  git_blob=row["sha"],size=row["size"],sha256=digest(raw))
    result=verify(raw,identity)
    _atomic(path,raw)
    # Commit receipt last; interrupted download never becomes an admitted hit.
    _atomic(receipt,(json.dumps(identity,sort_keys=True)+"\n").encode())
    return result

def admitted_converter(jobs,updater,request,*,transport=urllib.request.urlopen):
    """Explicit B conversion/plan only; no source acquisition on GET/startup."""
    user=web.sessions.user_scenario(request.controls,allow_inherent_variable=True,
                                    default_ordinary_combat=True)
    need(request.current_season_product and request.installed_manifest_sha256
         and request.installed_season_game_build,"ADDON_B_EXACT_INSTALLED_SEASON_REQUIRED")
    # Existing exact same target-level v212 selection, no static/Native prep.
    web._v680_exact_installed_optional_document(jobs.root,request,user)
    # Active managed pointer is authoritative for this first integration.
    # Reuse the manager's active-only read to avoid hashing unrelated rollback CLI.
    with updater.lock:
        active=updater._read()["active"]
        need(type(active) is dict,"ADDON_B_MANAGED_SIMC_REQUIRED")
        executable=updater._binary(active)
    need(pathlib.Path(request.binary).expanduser().resolve(strict=True)==pathlib.Path(executable).resolve(strict=True),
         "ADDON_B_MANAGED_SIMC_SELECTION_MISMATCH")
    build=request.installed_season_game_build
    need(active.get("source_game_build")==build,"ADDON_B_MANAGED_SIMC_BUILD_UNVERIFIED")
    revision=active.get("source_revision_full")
    if revision is None:
        revision=source.resolve_exact_commit(active.get("revision_short",""),transport=transport)
    need(type(revision) is str and source.REV.fullmatch(revision) and
         revision.startswith(request.revision.lower()) and
         revision.startswith(active.get("revision_short","!")),
         "ADDON_B_MANAGED_SIMC_REVISION_MISMATCH")
    root=_safe_dir(jobs.root/"_addon_b_sources")
    raw,blob=trait_bytes(root,revision,build,transport=transport)
    return Converter(executable=executable,revision=revision,game_build=build,
        binary_sha256=active["sha256"],trait_raw=raw,trait_git_blob=blob,
        cache_path=root/"conversions.sqlite3")
