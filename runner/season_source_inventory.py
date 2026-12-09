"""Optional SimC source inventory research, independent of environment/DPS admission.

Use exact immutable upstream commits and the same inventory schema as local
source compilation. No source checkout, executable, item/cache mutation or
content-specific file filters. A source observation is not binary attestation.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import tempfile
import urllib.request

import v193_simc_local_updater as updater
from v970_local_workspace import ordinary

SCHEMA = "simc_source_inventory_v1"
SCOPE = "GIT_TRACKED_LEAVES"
DOMAIN = "GIT_SHA1_MODE_TYPE_OBJECT"
API = "https://api.github.com/repos/simulationcraft/simc/"
FULL = re.compile(r"[0-9a-f]{40}")
REVISION = re.compile(r"(?:[0-9a-f]{7,12}|[0-9a-f]{40})")
IDENTITY = re.compile(r"(?:(?:100644|100755|120000) blob|160000 commit) [0-9a-f]{40}")
MAX_JSON = 32 * 1024 * 1024
MAX_RESPONSE = 8 * 1024 * 1024
MAX_PREVIEW = 200


def need(ok, code):
    if not ok:
        raise ValueError(code)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "SOURCE_INVENTORY_DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _json(raw):
    return json.loads(raw, object_pairs_hook=_unique_object)


def _directory(manager):
    root = manager.root
    local = root / "local-build"
    target = local / "source-inventory"
    for path in (root, local, target):
        need(ordinary(path) and (not path.exists() or path.is_dir()),
             "SOURCE_INVENTORY_PATH_UNSAFE")
    return target


def _path(manager, sha):
    need(type(sha) is str and FULL.fullmatch(sha), "SOURCE_INVENTORY_REVISION_INVALID")
    path = _directory(manager) / (sha + ".json")
    need(ordinary(path) and (not path.exists() or path.is_file()),
         "SOURCE_INVENTORY_PATH_UNSAFE")
    return path


def _validate(doc, sha, build=None):
    need(type(doc) is dict and set(doc) == {
        "schema", "source_sha", "game_build", "scope", "identity_domain", "entries"
    } and doc["schema"] == SCHEMA and doc["source_sha"] == sha
         and type(doc["game_build"]) is str and updater.EXACT_BUILD.fullmatch(doc["game_build"])
         and (build is None or doc["game_build"] == build)
         and doc["scope"] == SCOPE and doc["identity_domain"] == DOMAIN,
         "SOURCE_INVENTORY_IDENTITY_INVALID")
    entries = doc["entries"]
    need(type(entries) is dict and bool(entries), "SOURCE_INVENTORY_ENTRIES_INVALID")
    for path, identity in entries.items():
        need(type(path) is str and bool(path) and "\0" not in path
             and type(identity) is str and IDENTITY.fullmatch(identity),
             "SOURCE_INVENTORY_ENTRY_INVALID")
    return doc


def read_cached(manager, sha, build=None):
    """Read shape/identity-checked local evidence, not independently attested."""
    path = _path(manager, sha)
    if not path.exists():
        return None
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_JSON + 1)
        need(0 < len(raw) <= MAX_JSON, "SOURCE_INVENTORY_SIZE_INVALID")
        doc = _validate(_json(raw), sha, build)
        return doc, hashlib.sha256(raw).hexdigest()
    except (OSError, ValueError, TypeError):
        return None


def _store(manager, doc):
    sha = doc["source_sha"]
    _validate(doc, sha)
    path = _path(manager, sha)
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf8")
    need(len(raw) <= MAX_JSON, "SOURCE_INVENTORY_SIZE_INVALID")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
        os.replace(name, path)
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass
    return doc, hashlib.sha256(raw).hexdigest()


def _get_json(relative, *, opener=None):
    # Caller supplies only constructed endpoints with checked Git SHAs.
    url = API + relative
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "SIMC-Secondary-Source-Inventory/1.0"})
    with (opener or urllib.request.urlopen)(req, timeout=20) as response:
        need(response.status == 200 and response.geturl() == url,
             "SOURCE_INVENTORY_HTTP_SOURCE_INVALID")
        raw = response.read(MAX_RESPONSE + 1)
    need(0 < len(raw) <= MAX_RESPONSE, "SOURCE_INVENTORY_HTTP_SIZE_INVALID")
    value = _json(raw)
    need(type(value) is dict, "SOURCE_INVENTORY_HTTP_SCHEMA_INVALID")
    return value


def _commit(revision, get):
    if len(revision) == 40:
        record = get("git/commits/" + revision)
        tree = record.get("tree")
    else:
        record = get("commits/" + revision)
        commit = record.get("commit")
        tree = commit.get("tree") if type(commit) is dict else None
    sha = record.get("sha")
    tree_sha = tree.get("sha") if type(tree) is dict else None
    need(type(sha) is str and FULL.fullmatch(sha) and sha.startswith(revision)
         and type(tree_sha) is str and FULL.fullmatch(tree_sha),
         "SOURCE_INVENTORY_COMMIT_MISMATCH")
    return sha, tree_sha


def _tree(tree_sha, get):
    record = get("git/trees/" + tree_sha + "?recursive=1")
    need(record.get("sha") == tree_sha and record.get("truncated") is False
         and type(record.get("tree")) is list, "SOURCE_INVENTORY_TREE_INCOMPLETE")
    entries, seen = {}, set()
    for row in record["tree"]:
        need(type(row) is dict, "SOURCE_INVENTORY_TREE_ENTRY_INVALID")
        path, kind, mode, sha = (row.get(k) for k in ("path", "type", "mode", "sha"))
        need(type(path) is str and bool(path) and "\0" not in path and path not in seen
             and type(sha) is str and FULL.fullmatch(sha)
             and type(kind) is str and type(mode) is str,
             "SOURCE_INVENTORY_TREE_ENTRY_INVALID")
        seen.add(path)
        if kind == "tree":
            need(mode == "040000", "SOURCE_INVENTORY_TREE_ENTRY_INVALID")
            continue
        identity = mode + " " + kind + " " + sha
        need(IDENTITY.fullmatch(identity), "SOURCE_INVENTORY_TREE_ENTRY_INVALID")
        entries[path] = identity
    need(bool(entries), "SOURCE_INVENTORY_TREE_EMPTY")
    return entries


def _compare(current, baseline):
    """Complete tracked-leaf inventories only; bounded public change preview."""
    old, new = baseline["entries"], current["entries"]
    counts = {"ADDED": 0, "REMOVED": 0, "MODIFIED": 0}
    changes = []
    for path in sorted(old.keys() | new.keys()):
        if old.get(path) == new.get(path):
            continue
        kind = "ADDED" if path not in old else "REMOVED" if path not in new else "MODIFIED"
        counts[kind] += 1
        if len(changes) < MAX_PREVIEW:
            changes.append({"path": path, "change": kind})
    return {"status": "PATH_OBSERVATIONS_ONLY", "baseline_revision": baseline["source_sha"],
            "baseline_game_build": baseline["game_build"], "counts": counts,
            "unchanged": len(old.keys() & new.keys()) - counts["MODIFIED"],
            "changes": changes, "preview_truncated": sum(counts.values()) > len(changes)}


def investigate(manager, *, revision, game_build, baseline_revision=None, opener=None):
    """Explicit source-research request; cache miss is normal, not a core failure.

    Exact full-revision cache hits require no HTTP. Short revision resolution
    uses the official commit API, not a guessed prefix or the latest branch.
    Baseline is explicitly selected and local-only; absence is not no change.
    """
    need(type(revision) is str and REVISION.fullmatch(revision)
         and type(game_build) is str and updater.EXACT_BUILD.fullmatch(game_build)
         and (baseline_revision is None or
              (type(baseline_revision) is str and FULL.fullmatch(baseline_revision))),
         "SOURCE_INVENTORY_REQUEST_INVALID")
    get = lambda relative: _get_json(relative, opener=opener)
    origin = "LOCAL_SOURCE_OBSERVATION"
    try:
        cached = read_cached(manager, revision, game_build) if len(revision) == 40 else None
        if cached is None:
            sha, tree_sha = _commit(revision, get)
            cached = read_cached(manager, sha, game_build)
            if cached is None:
                # Reuse existing pinned source-build proof and its bounded cache.
                proof = manager._candidate_source_proof(sha, game_build)
                need(type(proof) is dict and proof.get("source_revision") == sha
                     and proof.get("source_build") == game_build
                     and proof.get("source_headers_checked") == 3,
                     "SOURCE_INVENTORY_BUILD_MISMATCH")
                entries = _tree(tree_sha, get)
                cached = _store(manager, {"schema": SCHEMA, "source_sha": sha,
                    "game_build": game_build, "scope": SCOPE,
                    "identity_domain": DOMAIN, "entries": entries})
                origin = "OFFICIAL_PINNED_SOURCE_TREE"
        doc, digest = cached
        comparison = {"status": "BASELINE_NOT_SELECTED"}
        if baseline_revision is not None:
            prior = cached if baseline_revision == doc["source_sha"] else read_cached(manager, baseline_revision)
            comparison = (_compare(doc, prior[0]) if prior else
                          {"status": "BASELINE_UNAVAILABLE", "baseline_revision": baseline_revision})
        return {"status": "SOURCE_INVENTORY_AVAILABLE", "origin": origin,
                "source_revision": doc["source_sha"], "game_build": doc["game_build"],
                "entry_count": len(doc["entries"]), "inventory_sha256": digest,
                "comparison": comparison, "binary_attested": False,
                "module_admitted": False, "native_dps_calls_now": 0}
    except (OSError, ValueError, TypeError, KeyError):
        # Optional investigation is never an admission or installation failure.
        return {"status": "SOURCE_INVENTORY_UNAVAILABLE", "requested_revision": revision,
                "game_build": game_build, "binary_attested": False,
                "module_admitted": False, "native_dps_calls_now": 0}
