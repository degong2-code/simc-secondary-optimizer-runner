"""Versioned data-only optional SimC inputs.

Only packaged, source-reviewed definitions are executable. User selections
reference exact observed variants, not arbitrary keys/scripts/paths. Initial
adapter: independent single-actor assignments, omission as OFF, no static CHMV
delta. Other structures remain investigation candidates.
"""
from __future__ import annotations
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "data" / "season_modules"
FIELD = "season_modules"
SCHEMA = "season_content_module_v1"
SLUG = re.compile(r"[a-z][a-z0-9_]{0,95}")
SHA = re.compile(r"[0-9a-f]{64}")
REV = re.compile(r"[0-9a-f]{40}")
BUILD = re.compile(r"\d+(?:\.\d+){3}")
KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")
ASSIGN = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(\+=|=)\s*(.*)$")
REF_FIELDS = {"definition_id", "definition_sha256", "variant_id"}
# Core/runtime namespaces, not content-specific names. The actual producer
# profile's assignments are checked separately, including append syntax.
PROTECTED = frozenset(("input", "save", "output", "json", "json2", "html", "xml",
    "source", "armory", "local_json", "copy", "active", "enemy", "pet", "player",
    "target", "level", "spec", "race", "talents", "role", "position", "iterations",
    "threads", "max_time", "desired_targets", "fight_style", "fixed_time",
    "vary_combat_length", "optimal_raid", "default_actions", "item_db_source",
    "flask", "food", "potion", "augmentation", "temporary_enchant", "seed"))
PROTECTED_PREFIXES = ("gear_", "actions", "profileset", "override.", "external_buffs.")


class ModuleBlocked(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise ModuleBlocked(code)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "SEASON_MODULE_DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _hex(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def _slug(value):
    return _hex(value, SLUG)


def _label(value):
    return type(value) is str and 0 < len(value) <= 160 and value.isprintable()


def _key(value):
    return (type(value) is str and len(value) <= 120 and KEY.fullmatch(value)
            and value.lower() not in PROTECTED
            and not value.lower().startswith(PROTECTED_PREFIXES))


def _value(value):
    return (type(value) is str and 0 < len(value) <= 4096 and value.isprintable()
            and value == value.strip() and "#" not in value and not value.endswith("\\"))


def _evidence(row):
    return (type(row) is dict and set(row) == {"path", "blob_sha"}
            and type(row["path"]) is str and 0 < len(row["path"]) <= 512
            and _hex(row["blob_sha"], REV))


def _validate(doc, definition_id):
    need(type(doc) is dict and set(doc) == {"schema", "definition_id", "module_key",
         "label", "game_build", "simc_revision", "adapter", "off_state",
         "static_CHMV_policy", "source_evidence", "variants"}
         and doc["schema"] == SCHEMA and doc["definition_id"] == definition_id
         and _slug(doc["module_key"]) and _label(doc["label"])
         and _hex(doc["game_build"], BUILD) and _hex(doc["simc_revision"], REV)
         and doc["adapter"] == "EXACT_ACTOR_ASSIGNMENTS"
         and doc["off_state"] == "OMIT_ON_PRISTINE_PROFILE"
         and doc["static_CHMV_policy"] == "NO_STATIC_DELTA_SOURCE_REVIEWED",
         "SEASON_MODULE_DEFINITION_UNSUPPORTED")
    evidence = doc["source_evidence"]
    need(type(evidence) is list and 1 <= len(evidence) <= 32
         and all(_evidence(row) for row in evidence),
         "SEASON_MODULE_SOURCE_EVIDENCE_REQUIRED")
    variants = doc["variants"]
    need(type(variants) is list and 1 <= len(variants) <= 128,
         "SEASON_MODULE_VARIANTS_INVALID")
    ids, signatures, keys = set(), set(), None
    for variant in variants:
        need(type(variant) is dict and set(variant) == {"id", "label", "assignments", "source"}
             and _slug(variant["id"]) and _label(variant["label"])
             and variant["id"] not in ids and _evidence(variant["source"]),
             "SEASON_MODULE_VARIANT_INVALID")
        assignments = variant["assignments"]
        need(type(assignments) is dict and 1 <= len(assignments) <= 16
             and all(_key(k) and _value(v) for k, v in assignments.items()),
             "SEASON_MODULE_ASSIGNMENT_INVALID")
        current = frozenset(assignments)
        need(len({k.lower() for k in current}) == len(current)
             and (keys is None or current == keys), "SEASON_MODULE_OPTION_SCOPE_DRIFT")
        keys = current
        signature = tuple(sorted(assignments.items()))
        need(signature not in signatures, "SEASON_MODULE_DUPLICATE_VARIANT")
        signatures.add(signature)
        ids.add(variant["id"])
    return doc


def load(definition_id, *, root=ROOT, expected_sha=None):
    need(_slug(definition_id), "SEASON_MODULE_DEFINITION_ID_INVALID")
    path = pathlib.Path(root) / (definition_id + ".json")
    need(not path.is_symlink() and path.is_file(), "SEASON_MODULE_DEFINITION_UNAVAILABLE")
    try:
        with path.open("rb") as stream:
            raw = stream.read(1_048_577)
        need(0 < len(raw) <= 1_048_576, "SEASON_MODULE_DEFINITION_SIZE")
        digest = hashlib.sha256(raw).hexdigest()
        need(expected_sha is None or digest == expected_sha, "SEASON_MODULE_DEFINITION_CHANGED")
        return _validate(json.loads(raw, object_pairs_hook=_unique), definition_id), digest
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ModuleBlocked("SEASON_MODULE_DEFINITION_UNAVAILABLE") from exc


def catalog(game_build, revision, *, root=ROOT):
    need(_hex(game_build, BUILD) and _hex(revision, REV), "SEASON_MODULE_SCOPE_INVALID")
    entries, unavailable = [], []
    for path in sorted(pathlib.Path(root).glob("*.json")):
        try:
            doc, digest = load(path.stem, root=root)
        except ModuleBlocked:
            unavailable.append(path.stem)
            continue
        if (doc["game_build"], doc["simc_revision"]) == (game_build, revision):
            entries.append({**doc, "definition_sha256": digest})
    return {"status": "SOURCE_REVIEWED_MODULE_CATALOG", "game_build": game_build,
            "simc_revision": revision, "modules": entries,
            "unavailable_definitions": unavailable, "native_calls_now": 0}


def resolve_choices(choices, *, root=ROOT):
    """User supplies only references; effective input comes from the package."""
    need(type(choices) is list and len(choices) <= 4, "SEASON_MODULE_CHOICES_INVALID")
    result, modules, keys = [], set(), set()
    for choice in choices:
        need(type(choice) is dict and set(choice) == REF_FIELDS
             and _slug(choice["definition_id"]) and _slug(choice["variant_id"])
             and _hex(choice["definition_sha256"], SHA), "SEASON_MODULE_CHOICE_INVALID")
        doc, digest = load(choice["definition_id"], root=root,
                           expected_sha=choice["definition_sha256"])
        variant = next((v for v in doc["variants"] if v["id"] == choice["variant_id"]), None)
        need(variant is not None, "SEASON_MODULE_VARIANT_UNAVAILABLE")
        overlap = {k.lower() for k in variant["assignments"]}
        need(doc["module_key"] not in modules and not (keys & overlap),
             "SEASON_MODULE_OPTION_OWNERSHIP_CONFLICT")
        modules.add(doc["module_key"])
        keys.update(overlap)
        result.append({**choice, "module_key": doc["module_key"],
                       "game_build": doc["game_build"], "simc_revision": doc["simc_revision"],
                       "assignments": dict(variant["assignments"])})
    return sorted(result, key=lambda row: row["module_key"])


def verify_scope(sealed, game_build, revision, *, root=ROOT):
    """Rebind saved effective input to the exact definition on replay."""
    need(type(sealed) is list and len(sealed) <= 4, "SEASON_MODULE_CHOICES_INVALID")
    need(all(type(row) is dict and REF_FIELDS <= set(row) for row in sealed),
         "SEASON_MODULE_CHOICE_INVALID")
    verified = resolve_choices([{k: row[k] for k in REF_FIELDS} for row in sealed], root=root)
    need(verified == sealed, "SEASON_MODULE_EFFECTIVE_INPUT_DRIFT")
    need(all((row["game_build"], row["simc_revision"]) == (game_build, revision)
             for row in verified), "SEASON_MODULE_SCOPE_MISMATCH")
    return verified


def apply_profile(profile, verified):
    """Apply independent options to a pristine, composed core profile.

    Omitted module is a byte-identical no-op. Never remove or replace a core
    assignment. Caller supplies scope-verified choices, not request data.
    """
    if not verified:
        return profile
    need(type(profile) is str and profile.endswith("\n"), "SEASON_MODULE_PROFILE_INVALID")
    owned = set()
    for line in profile.splitlines():
        match = ASSIGN.fullmatch(line)
        if match:
            owned.add(match.group(1).lower())
    extra = {}
    for row in verified:
        for key, value in row["assignments"].items():
            need(_key(key) and _value(value) and key.lower() not in owned,
                 "SEASON_MODULE_CORE_PROFILE_CONFLICT")
            owned.add(key.lower())
            extra[key] = value
    return profile + "".join(key + "=" + value + "\n" for key, value in sorted(extra.items()))


def import_choice(profile_text, *, definition_id, definition_sha256,
                  game_build, revision, actor_keys, root=ROOT):
    """Extract an exact observed variant from a single actor export or option lines.

    Other settings are neither copied nor executed. Unobserved combinations
    are held, not declared illegal or silently substituted.
    """
    need(type(profile_text) is str and 0 < len(profile_text) <= 65536
         and "\0" not in profile_text and _hex(definition_sha256, SHA),
         "SEASON_MODULE_IMPORT_INVALID")
    doc, digest = load(definition_id, root=root, expected_sha=definition_sha256)
    need((doc["game_build"], doc["simc_revision"]) == (game_build, revision),
         "SEASON_MODULE_SCOPE_MISMATCH")
    expected = set(doc["variants"][0]["assignments"])
    actor_keys = frozenset(k.lower() for k in actor_keys)
    values, actors = {}, 0
    for line in profile_text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = ASSIGN.fullmatch(line)
        if not m:
            continue
        key, op, value = m.groups()
        if key.lower() in actor_keys:
            actors += 1
        need(actors <= 1 and key.lower() not in
             {"copy", "active", "armory", "local_json", "enemy", "pet"},
             "SEASON_MODULE_IMPORT_ACTOR_SCOPE_AMBIGUOUS")
        if key not in expected:
            need(key.lower() not in {k.lower() for k in expected},
                 "SEASON_MODULE_IMPORT_ASSIGNMENT_AMBIGUOUS")
            continue
        need(op == "=" and key not in values and _value(value),
             "SEASON_MODULE_IMPORT_ASSIGNMENT_AMBIGUOUS")
        values[key] = value
    variant = next((v for v in doc["variants"] if v["assignments"] == values), None)
    if variant is None:
        return {"status": "OBSERVED_VARIANT_NOT_AVAILABLE",
                "missing_keys": sorted(expected - set(values)), "choice": None}
    return {"status": "EXACT_OBSERVED_VARIANT_MATCH", "choice": {
        "definition_id": definition_id, "definition_sha256": digest, "variant_id": variant["id"]}}
