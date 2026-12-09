"""Optional source-content research over existing immutable inventory evidence.

File names and extensions do not determine eligibility. Explicit profile role is
a caller hint, not a semantic classification. Unknown source shapes remain
review targets. Never admit a module, run SimC, or mutate core input.
"""
from __future__ import annotations
import base64
import hashlib

import season_source_inventory as inventory
import season_investigation_core as core
import season_module_projection as projection

MAX_PATHS = 6
MAX_BLOB = 4 * 1024 * 1024
MAX_RECORDS = 200


def _blob(identity, get, cache):
    if identity is None:
        return None, "ABSENT"
    mode, kind, sha = identity.split()
    if kind != "blob" or mode == "120000":
        return None, "NON_REGULAR_BLOB"
    if sha in cache:
        return cache[sha]
    try:
        doc = get("git/blobs/" + sha)
        size = doc.get("size")
        inventory.need(doc.get("sha") == sha and doc.get("encoding") == "base64"
                       and type(size) is int and 0 <= size <= MAX_BLOB
                       and type(doc.get("content")) is str, "SOURCE_BLOB_INVALID")
        raw = base64.b64decode("".join(doc["content"].splitlines()), validate=True)
        inventory.need(len(raw) == size, "SOURCE_BLOB_SIZE_MISMATCH")
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        inventory.need(actual == sha, "SOURCE_BLOB_IDENTITY_MISMATCH")
        if b"\0" in raw:
            result = (None, "NON_TEXT_OR_UNKNOWN_ENCODING")
        else:
            try:
                result = (raw.decode("utf8"), "VERIFIED_UTF8_BLOB")
            except UnicodeDecodeError:
                result = (None, "NON_TEXT_OR_UNKNOWN_ENCODING")
    except (OSError, ValueError, TypeError, KeyError):
        result = (None, "SOURCE_BLOB_UNAVAILABLE")
    cache[sha] = result
    return result


def _preview(records):
    return {"count": len(records), "records": records[:MAX_RECORDS],
            "truncated": len(records) > MAX_RECORDS}


def investigate(manager, *, revision, game_build, baseline_revision=None,
                paths=None, profile_paths=(), offset=0, module_option_groups=None,
                actor_keys=(), opener=None, _shared_blob_cache=None):
    """Inspect an explicit bounded batch or the next batch of changed paths.

    Both inventories must already exist locally. No remote inventory rebuild or
    source download outside this batch. First survey without a baseline requires
    explicit paths. Same blob is fetched at most once per request. No assertion
    that unrecognized or unchanged source lacks new game mechanics.
    """
    inventory.need(type(offset) is int and offset >= 0, "SOURCE_RESEARCH_OFFSET_INVALID")
    groups = projection.validate_groups(module_option_groups or [])
    inventory.need(not groups or bool(profile_paths), "MODULE_PROJECTION_PROFILES_REQUIRED")
    chosen = [] if paths is None else list(paths)
    profiles = list(profile_paths)
    inventory.need(len(chosen) + len(profiles) <= MAX_PATHS and
                   all(type(p) is str and 0 < len(p) <= 1024 for p in chosen + profiles)
                   and len(set(chosen + profiles)) == len(chosen + profiles),
                   "SOURCE_RESEARCH_SCOPE_INVALID")
    cached = inventory.read_cached(manager, revision, game_build)
    if cached is None:
        return {"status": "CURRENT_INVENTORY_UNAVAILABLE", "module_admitted": False}
    current = cached[0]["entries"]
    prior = (inventory.read_cached(manager, baseline_revision)
             if baseline_revision is not None else None)
    if baseline_revision is not None and prior is None:
        return {"status": "BASELINE_UNAVAILABLE", "module_admitted": False}
    old = prior[0]["entries"] if prior else {}
    if paths is None:
        if prior is None and not profiles:
            return {"status": "EXPLICIT_SCOPE_REQUIRED", "module_admitted": False}
        delta = sorted(p for p in old.keys() | current.keys()
                       if old.get(p) != current.get(p) and p not in profiles) if prior else []
        limit = MAX_PATHS - len(profiles)
        inventory.need(limit > 0 or not delta, "SOURCE_RESEARCH_NO_BATCH_CAPACITY")
        chosen = delta[offset:offset + limit]
        next_offset = offset + len(chosen) if offset + len(chosen) < len(delta) else None
    else:
        next_offset = None
    inventory.need(all(p in current or p in old for p in chosen + profiles),
                   "SOURCE_RESEARCH_PATH_NOT_IN_INVENTORY")
    get = lambda relative: inventory._get_json(relative, opener=opener)
    cache = {} if _shared_blob_cache is None else _shared_blob_cache
    results, declarations, profile_reports = [], [], []
    projected_profiles = {}
    for path in chosen + profiles:
        now_id, old_id = current.get(path), old.get(path)
        # Unchanged explicitly selected profiles are useful correlation evidence.
        # Other unchanged source paths require no content fetch.
        if prior and now_id == old_id and path not in profiles:
            results.append({"path": path, "status": "UNCHANGED_IDENTITY",
                            "current_identity": now_id, "baseline_identity": old_id})
            continue
        now, now_status = _blob(now_id, get, cache)
        before, before_status = _blob(old_id, get, cache) if prior else (None, "NOT_SELECTED")
        row = {"path": path, "current_identity": now_id, "baseline_identity": old_id,
               "current_status": now_status, "baseline_status": before_status}
        if groups and path in profiles:
            projected_profiles[path] = {"identity": now_id, "text": now, "status": now_status}
        if now is not None:
            if path in profiles:
                # The product's actual ownership inventory is not supplied yet:
                # all keys remain unresolved, even when a declaration is found.
                compared = core.compare_profiles(now, owned_keys=(),
                    baseline=before if before is not None else None)
                # Retain current unchanged assignments as correlation evidence.
                observed = core.compare_profiles(now, owned_keys=())
                profile_reports.append((row, compared, observed))
                row["status"] = "PROFILE_OBSERVATIONS_ONLY"
            else:
                compared = core.compare_option_sources(now, baseline=before)
                rows = [dict(item, path=path, identity=now_id)
                        for item in compared["current"]["records"]]
                declarations.extend(rows)
                row.update(status=compared["status"],
                           registrations=_preview(rows),
                           registration_changes=_preview(compared["registration_changes"]),
                           unresolved_lines=_preview(compared["current"]["unresolved_lines"]))
        else:
            row["status"] = ("REMOVED_PATH_REVIEW" if now_id is None else "CONTENT_REVIEW_REQUIRED")
        if prior and old_id is not None and before is None:
            row["baseline_review_required"] = True
        results.append(row)
    for row, compared, observed in profile_reports:
        # Existing lexical exact/prefix join, never proof of ownership/legality.
        row["input_changes"] = _preview(compared["observations"])
        row["current_inputs"] = _preview(core.correlate(observed, declarations))
        row["unparsed_lines"] = _preview(compared["current_unresolved_lines"])
        row["unresolved_content_changed"] = compared["unresolved_content_changed"]
    return {"status": "SOURCE_CONTENT_OBSERVATIONS_ONLY",
            "source_revision": revision, "game_build": game_build,
            "baseline_revision": baseline_revision, "next_offset": next_offset,
            "files": results, "unique_blob_attempts": len(cache),
            "ownership_verified": False, "module_admitted": False,
            **({"module_drafts": projection.project(revision=revision, game_build=game_build,
                 groups=groups, profiles=projected_profiles, declarations=declarations,
                 actor_keys=actor_keys)} if groups else {}),
            "native_dps_calls_now": 0}
