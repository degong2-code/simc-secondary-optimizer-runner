"""Versioned data-only optional SimC inputs.

Only packaged, source-reviewed option scopes are executable. User selections
reference exact observed variants or explicitly supplied values for those keys. Initial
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
CHOICE_SCHEMA = "season_content_module_v2"
LOCAL_SCHEMA = "season_content_module_v3"
LOCAL_ROOT = pathlib.Path.home() / "SIMC_Secondary_Optimizer_control" / "season-module-definitions"
SLUG = re.compile(r"[a-z][a-z0-9_]{0,95}")
SHA = re.compile(r"[0-9a-f]{64}")
REV = re.compile(r"[0-9a-f]{40}")
BUILD = re.compile(r"\d+(?:\.\d+){3}")
KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")
ASSIGN = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(\+=|=)\s*(.*)$")
REF_FIELDS = {"definition_id", "definition_sha256", "variant_id"}
MANUAL_FIELDS = REF_FIELDS | {"manual_assignments"}
LOCAL_PREFIX = "local_input_"
# Core/runtime namespaces, not content-specific names. The actual producer
# profile's assignments are checked separately, including append syntax.
PROTECTED = frozenset(("input", "save", "output", "json", "json2", "html", "xml",
    "source", "armory", "local_json", "copy", "active", "enemy", "pet", "player",
    "target", "level", "spec", "race", "talents", "role", "position", "iterations",
    "threads", "max_time", "desired_targets", "fight_style", "fixed_time",
    "vary_combat_length", "optimal_raid", "default_actions", "item_db_source",
    "flask", "food", "potion", "augmentation", "temporary_enchant", "seed"))
PROTECTED_PREFIXES = ("gear_", "actions", "profileset", "override.", "external_buffs.")
# Additional core/IO ownership for user-created scopes. Historical packaged
# refs keep their existing validation contract.
LOCAL_RESERVED = frozenset(("name","origin","region","server","thumbnail","id",
    "deathknight","demonhunter","druid","evoker","hunter","mage","monk","paladin",
    "priest","rogue","shaman","warlock","warrior","head","neck","shoulder",
    "shoulders","back","chest","shirt","tabard","wrists","hands","waist","legs",
    "feet","finger1","finger2","trinket1","trinket2","main_hand","off_hand","ranged",
    "items","set_bonus","class_talents","spec_talents","hero_talents",
    "load_default_gear","load_default_talents","specialization","phial",
    "action_list","use_apl","professions","bugs","disable_hotfixes","scale_player"))
LOCAL_RESERVED_PREFIXES = ("save","report","file","path","url","log","debug","enchant",
    "stat_","scale_","plot","dps_plot","reforge_plot","apl_","dbc_","cache","http",
    "ptr","default_","load_","talent","item_","custom_stat","precombat","simulate_")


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


def local_key(value):
    return (_key(value) and value.lower() not in LOCAL_RESERVED
            and not value.lower().startswith(LOCAL_RESERVED_PREFIXES)
            and "." not in value)


def _value(value):
    return (type(value) is str and 0 < len(value) <= 4096 and value.isprintable()
            and value == value.strip() and "#" not in value and not value.endswith("\\"))


def _evidence(row):
    return (type(row) is dict and set(row) == {"path", "blob_sha"}
            and type(row["path"]) is str and 0 < len(row["path"]) <= 512
            and _hex(row["blob_sha"], REV))


def _validate(doc, definition_id):
    common = {"schema", "definition_id", "module_key", "label", "game_build",
              "simc_revision", "adapter", "off_state", "static_CHMV_policy", "source_evidence"}
    need(type(doc) is dict and ((doc.get("schema") == SCHEMA and set(doc) == common | {"variants"})
         or (doc.get("schema") == CHOICE_SCHEMA and set(doc) == common | {"choice_model"})
         or (doc.get("schema") == LOCAL_SCHEMA and set(doc) == common | {"input_model"}))
         and doc["definition_id"] == definition_id
         and _slug(doc["module_key"]) and _label(doc["label"])
         and _hex(doc["game_build"], BUILD) and _hex(doc["simc_revision"], REV)
         and doc["adapter"] == {SCHEMA:"EXACT_ACTOR_ASSIGNMENTS", CHOICE_SCHEMA:"REVIEWED_ORDERED_TOKEN_LIST",
                                LOCAL_SCHEMA:"LOCAL_ACTOR_INPUT"}[doc["schema"]]
         and doc["off_state"] == "OMIT_ON_PRISTINE_PROFILE"
         and doc["static_CHMV_policy"] == ("NO_STATIC_DELTA_USER_ASSUMPTION" if doc["schema"] == LOCAL_SCHEMA
                                         else "NO_STATIC_DELTA_SOURCE_REVIEWED"),
         "SEASON_MODULE_DEFINITION_UNSUPPORTED")
    evidence = doc["source_evidence"]
    need(type(evidence) is list and 1 <= len(evidence) <= 32
         and all(_evidence(row) for row in evidence),
         "SEASON_MODULE_SOURCE_EVIDENCE_REQUIRED")
    if doc["schema"] == LOCAL_SCHEMA:
        need(definition_id.startswith(LOCAL_PREFIX), "SEASON_LOCAL_DEFINITION_ID")
        model=doc["input_model"]
        need(type(model) is dict and set(model)=={"fields"}
             and type(model["fields"]) is list and 1<=len(model["fields"])<=16,
             "SEASON_LOCAL_MODEL_INVALID")
        keys=set()
        for field in model["fields"]:
            need(type(field) is dict and set(field) in ({"key","label","examples","separator"},{"key","label","examples","separator","structure"},{"key","label","examples","separator","presentation"})
                 and local_key(field["key"]) and field["key"].lower() not in keys
                 and _label(field["label"]) and field["separator"] in ("","/",",",";","|",":")
                 and type(field["examples"]) is list and len(field["examples"])<=32
                 and all(_manual_value(v) for v in field["examples"]),
                 "SEASON_LOCAL_FIELD_INVALID")
            if "structure" in field:
                _validate_local_structure(field["structure"], field["separator"])
            if "presentation" in field:
                _validate_scalar_presentation(field["presentation"], field["separator"])
            keys.add(field["key"].lower())
        return doc
    if doc["schema"] == CHOICE_SCHEMA:
        _validate_choice_model(doc["choice_model"])
        return doc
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



# Presentation grammar is intentionally narrower than SimC's full parser.
# It never becomes a new manual assignment admission rule.
SCALAR_PATTERNS = {
    "boolean": r"[01]",
    "integer": r"[+-]?[0-9]+",
    "unsigned": r"\+?[0-9]+",
    "decimal": r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",
}


def _validate_scalar_presentation(model, separator):
    need(type(model) is dict and set(model) in ({"kind","value_type"},
             {"kind","value_type","bounds"}) and model["kind"]=="scalar"
         and type(model["value_type"]) is str and model["value_type"] in SCALAR_PATTERNS
         and separator=="", "SEASON_SCALAR_PRESENTATION_INVALID")
    if "bounds" in model:
        bounds=model["bounds"]
        need(model["value_type"]!="boolean" and type(bounds) is dict
             and set(bounds)=={"min","max"} and all(type(v) is str
                 and 0<len(v)<=64 and re.fullmatch(SCALAR_PATTERNS[model["value_type"]],v)
                 for v in bounds.values()),"SEASON_SCALAR_BOUNDS_INVALID")


def _validate_local_structure(model, separator):
    """Optional presentation only; does not restrict exact raw assignments."""
    need(type(model) is dict and set(model)=={"separator","suffix_separator","groups","coverage"}
         and model["separator"]==separator=="/" and model["suffix_separator"]==":"
         and model["coverage"] in ("TRAIT_GROUPS_OBSERVED","TRAIT_GROUPS_PARTIAL")
         and type(model["groups"]) is list and 1<=len(model["groups"])<=64,
         "SEASON_LOCAL_STRUCTURE_INVALID")
    tokens=set()
    for group in model["groups"]:
        need(type(group) is dict and set(group) in ({"mode","choices"},{"mode","choices","position"})
             and group["mode"] in ("OPTIONAL_SINGLE","OPTIONAL_INDEPENDENT")
             and type(group["choices"]) is list and 1<=len(group["choices"])<=64
             and (group["mode"]!="OPTIONAL_INDEPENDENT" or len(group["choices"])==1),
             "SEASON_LOCAL_STRUCTURE_GROUP_INVALID")
        if "position" in group:
            pos=group["position"]
            need(type(pos) is dict and set(pos)=={"row","col"} and all(type(v) is int and -32768<=v<=32767 for v in pos.values()),"SEASON_SOURCE_POSITION_INVALID")
        for choice in group["choices"]:
            need(type(choice) is dict and set(choice) in ({"label","token","aliases"},{"label","token","aliases","selection_index"})
                 and _label(choice["label"]) and type(choice["token"]) is str
                 and re.fullmatch(r"[1-9]\d*",choice["token"]) and choice["token"] not in tokens
                 and type(choice["aliases"]) is list and len(choice["aliases"])<=4
                 and all(type(a) is str and re.fullmatch(r"[a-z0-9_]+",a) for a in choice["aliases"]),
                 "SEASON_LOCAL_STRUCTURE_CHOICE_INVALID")
            if "selection_index" in choice:
                need(type(choice["selection_index"]) is int and -32768<=choice["selection_index"]<=32767,"SEASON_SOURCE_SELECTION_INDEX_INVALID")
            tokens.add(choice["token"])


def _validate_choice_model(model):
    """Only reviewed independent groups; other semantics require another adapter.

    Every selection is one exact token (or omission for an optional group).
    Ordinal references are bound to the exact immutable definition digest.
    The adapter never interprets arbitrary user values, ranks or dependencies.
    """
    need(type(model) is dict and set(model) == {"option_key", "separator", "groups",
         "scope_label", "review_evidence", "supersedes"}
         and _key(model["option_key"]) and model["separator"] in ("/", ",", ";")
         and _label(model["scope_label"]), "SEASON_MODULE_CHOICE_MODEL_INVALID")
    supersedes = model["supersedes"]
    need(type(supersedes) is list and len(supersedes) <= 16
         and all(_slug(x) for x in supersedes) and len(set(supersedes)) == len(supersedes),
         "SEASON_MODULE_CHOICE_MODEL_PREDECESSOR_INVALID")
    review = model["review_evidence"]
    need(type(review) is dict and set(review) == {"graph_sha256", "references"}
         and _hex(review["graph_sha256"], SHA)
         and type(review["references"]) is list and 1 <= len(review["references"]) <= 16
         and all(type(x) is str and x.startswith("https://") and 0 < len(x) <= 512
                 and x.isprintable() for x in review["references"]),
         "SEASON_MODULE_CHOICE_MODEL_EVIDENCE_INVALID")
    groups = model["groups"]
    need(type(groups) is list and 1 <= len(groups) <= 24, "SEASON_MODULE_GROUPS_INVALID")
    group_ids, tokens = set(), set()
    for group in groups:
        need(type(group) is dict and set(group) == {"id", "label", "required", "choices"}
             and _slug(group["id"]) and group["id"] not in group_ids
             and _label(group["label"]) and type(group["required"]) is bool
             and type(group["choices"]) is list and 1 <= len(group["choices"]) <= 32,
             "SEASON_MODULE_GROUP_INVALID")
        group_ids.add(group["id"])
        for choice in group["choices"]:
            need(type(choice) is dict and set(choice) == {"label", "token"}
                 and _label(choice["label"]) and _value(choice["token"])
                 and model["separator"] not in choice["token"] and choice["token"] not in tokens,
                 "SEASON_MODULE_CHOICE_TOKEN_INVALID")
            tokens.add(choice["token"])
    need(any(g["required"] for g in groups), "SEASON_MODULE_GROUPS_NO_REQUIRED")
    # Upper bound on one serialized assignment and its stable reference.
    need(sum(max(len(c["token"]) for c in g["choices"]) for g in groups)
         + len(groups) - 1 <= 4096, "SEASON_MODULE_GROUPS_VALUE_TOO_LONG")


def variant_for(doc, variant_id):
    if doc["schema"] == LOCAL_SCHEMA:
        return None
    if doc["schema"] == SCHEMA:
        return next((v for v in doc["variants"] if v["id"] == variant_id), None)
    model = doc["choice_model"]
    if not _slug(variant_id) or not re.fullmatch(r"pick_(?:0|[1-9][0-9]?)(?:_(?:0|[1-9][0-9]?))*", variant_id):
        return None
    picks = [int(v) for v in variant_id.split("_")[1:]]
    if len(picks) != len(model["groups"]):
        return None
    selected = []
    for group, pick in zip(model["groups"], picks):
        if pick == 0:
            if group["required"]:
                return None
        elif pick > len(group["choices"]):
            return None
        else:
            selected.append(group["choices"][pick-1])
    value = model["separator"].join(c["token"] for c in selected)
    if not _value(value):
        return None
    return {"id": variant_id, "label": " / ".join(c["label"] for c in selected),
            "assignments": {model["option_key"]: value}}


def variant_from_assignments(doc, values):
    if doc["schema"] == LOCAL_SCHEMA:
        return None
    if doc["schema"] == SCHEMA:
        return next((v for v in doc["variants"] if v["assignments"] == values), None)
    model = doc["choice_model"]
    if set(values) != {model["option_key"]}:
        return None
    tokens = values[model["option_key"]].split(model["separator"])
    if len(tokens) != len(set(tokens)):
        return None
    picks = []
    for group in model["groups"]:
        matched = [i+1 for i,c in enumerate(group["choices"]) if c["token"] in tokens]
        if len(matched) > 1:
            return None
        picks.append(matched[0] if matched else 0)
    variant = variant_for(doc, "pick_"+"_".join(map(str,picks)))
    # Do not silently reorder or normalize imported assignments.
    return variant if variant and variant["assignments"] == values else None


def load(definition_id, *, root=ROOT, expected_sha=None):
    need(_slug(definition_id), "SEASON_MODULE_DEFINITION_ID_INVALID")
    directory=pathlib.Path(root)
    if directory==ROOT and definition_id.startswith(LOCAL_PREFIX):
        directory=LOCAL_ROOT
        _local_directory_safe(directory)
    path = directory / (definition_id + ".json")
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


def _local_directory_safe(directory):
    # Stable control-folder data survives package replacement and workspace
    # switching. Do not follow redirected local definition storage.
    import stat
    for path in (directory.parent,directory):
        try:
            info=path.lstat()
        except FileNotFoundError:
            continue
        need(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
             and not (getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400)),
             "SEASON_LOCAL_REGISTRY_PATH_UNSAFE")


def catalog(game_build, revision, *, root=ROOT):
    need(_hex(game_build, BUILD) and _hex(revision, REV), "SEASON_MODULE_SCOPE_INVALID")
    entries, unavailable = [], []
    paths=list(pathlib.Path(root).glob("*.json"))
    if pathlib.Path(root)==ROOT:
        try:
            _local_directory_safe(LOCAL_ROOT)
            paths.extend(LOCAL_ROOT.glob(LOCAL_PREFIX+"*.json"))
        except ModuleBlocked:
            unavailable.append("local_registry")
    for path in sorted(paths):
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


def option_keys(doc):
    if doc["schema"] == LOCAL_SCHEMA:
        return {f["key"] for f in doc["input_model"]["fields"]}
    return (set(doc["variants"][0]["assignments"]) if doc["schema"] == SCHEMA
            else {doc["choice_model"]["option_key"]})


def _manual_value(value):
    # Exact single unquoted token in SimC option.cpp parse_line/parse_token.
    # Do not allow another option, file, quote, escape or template substitution.
    # Other value grammars need an explicit serializer, not a blanket bypass.
    return (_value(value) and not any(ch.isspace() or ch in '\\"\'' for ch in value)
            and "$(" not in value)


def manual_variant(doc, values):
    need(type(values) is dict and bool(values) and set(values) <= option_keys(doc)
         and all(_key(k) and _manual_value(v) for k,v in values.items()),
         "SEASON_MODULE_MANUAL_INPUT_INVALID")
    return {"id":"manual", "label":"사용자 직접 입력", "assignments":dict(values)}


def reference(row):
    fields = MANUAL_FIELDS if "manual_assignments" in row else REF_FIELDS
    need(fields <= set(row), "SEASON_MODULE_CHOICE_INVALID")
    return {k:row[k] for k in fields}


def resolve_choices(choices, *, root=ROOT):
    """Presets or explicit manual values for the same trusted option scope."""
    need(type(choices) is list and len(choices) <= 4, "SEASON_MODULE_CHOICES_INVALID")
    result, modules, keys = [], set(), set()
    for choice in choices:
        need(type(choice) is dict and set(choice) in (REF_FIELDS, MANUAL_FIELDS)
             and _slug(choice["definition_id"]) and _slug(choice["variant_id"])
             and _hex(choice["definition_sha256"], SHA), "SEASON_MODULE_CHOICE_INVALID")
        doc, digest = load(choice["definition_id"], root=root,
                           expected_sha=choice["definition_sha256"])
        if "manual_assignments" in choice:
            need(choice["variant_id"] == "manual", "SEASON_MODULE_CHOICE_INVALID")
            variant = manual_variant(doc, choice["manual_assignments"])
        else:
            variant = variant_for(doc, choice["variant_id"])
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
    verified = resolve_choices([reference(row) for row in sealed], root=root)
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
                  game_build, revision, actor_keys, allow_manual=False, root=ROOT):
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
    expected = option_keys(doc)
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
    variant = variant_from_assignments(doc, values)
    if variant is None and (allow_manual or doc["schema"] == LOCAL_SCHEMA) and values:
        manual_variant(doc, values)
        return {"status":"MANUAL_OPTION_INPUT", "choice":{
            "definition_id":definition_id, "definition_sha256":digest,
            "variant_id":"manual", "manual_assignments":values}}
    if variant is None:
        return {"status": "OBSERVED_VARIANT_NOT_AVAILABLE",
                "missing_keys": sorted(expected - set(values)), "choice": None}
    return {"status": "EXACT_OBSERVED_VARIANT_MATCH", "choice": {
        "definition_id": definition_id, "definition_sha256": digest, "variant_id": variant["id"]}}
