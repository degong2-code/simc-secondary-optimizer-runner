"""Build/package-time registration of source-reviewed optional content.

The review is a trusted maintainer input, NOT a browser request or an
untrusted research result. It describes ownership, applicability, OFF and
static accounting and pins the exact source files; it contains no option
values. The existing investigator extracts those values from verified Git
objects. The resulting ordinary data definition is discoverable by the
existing runtime catalog without an extra approval or per-content code.

No Native, no arbitrary executable import, no runtime registry mutation.
Unsupported content needs a suitable adapter/review; absence is optional.
"""
from __future__ import annotations
from collections import Counter
import hashlib
import json
import os
import pathlib
import tempfile

import season_module_inputs as modules
import season_source_inventory as inventory
import season_source_research as research

REVIEW_SCHEMA = "season_module_source_review_v1"
FIELDS = {"schema", "definition_id", "module_key", "label", "game_build",
          "simc_revision", "adapter", "off_state", "static_CHMV_policy",
          "actor_scope", "option_keys", "registration_paths", "source_evidence",
          "profile_sources", "review_notes"}


def validate_review(review):
    need = modules.need
    need(type(review) is dict and set(review) == FIELDS
         and review["schema"] == REVIEW_SCHEMA
         and modules._slug(review["definition_id"])
         and modules._slug(review["module_key"]) and modules._label(review["label"])
         and modules._hex(review["game_build"], modules.BUILD)
         and modules._hex(review["simc_revision"], modules.REV)
         and review["adapter"] == "EXACT_ACTOR_ASSIGNMENTS"
         and review["off_state"] == "OMIT_ON_PRISTINE_PROFILE"
         and review["static_CHMV_policy"] == "NO_STATIC_DELTA_SOURCE_REVIEWED"
         and review["actor_scope"] == "INDEPENDENT_DPS_ACTOR"
         and type(review["review_notes"]) is str
         and 0 < len(review["review_notes"]) <= 8192,
         "MODULE_REVIEW_UNSUPPORTED")
    keys = review["option_keys"]
    need(type(keys) is list and 1 <= len(keys) <= 16 and all(modules._key(k) for k in keys)
         and len({k.lower() for k in keys}) == len(keys), "MODULE_REVIEW_OPTION_SCOPE_INVALID")
    sources = review["source_evidence"]
    need(type(sources) is list and 1 <= len(sources) <= 32
         and all(modules._evidence(s) for s in sources)
         and len({s["path"] for s in sources}) == len(sources),
         "MODULE_REVIEW_EVIDENCE_INVALID")
    paths = review["registration_paths"]
    need(type(paths) is list and 1 <= len(paths) < research.MAX_PATHS
         and all(type(p) is str and p in {s["path"] for s in sources} for p in paths)
         and len(set(paths)) == len(paths), "MODULE_REVIEW_REGISTRATION_SCOPE_INVALID")
    profiles = review["profile_sources"]
    need(type(profiles) is list and 1 <= len(profiles) <= 128
         and all(type(p) is dict and set(p) == {"id","label","path","blob_sha"}
                 and modules._slug(p["id"]) and modules._label(p["label"])
                 and modules._evidence({k:p[k] for k in ("path","blob_sha")})
                 for p in profiles)
         and len({p["id"] for p in profiles}) == len(profiles)
         and len({p["path"] for p in profiles}) == len(profiles)
         and not ({p["path"] for p in profiles} & set(paths)),
         "MODULE_REVIEW_PROFILE_SCOPE_INVALID")
    return review


def generate(manager, review, *, actor_keys, opener=None):
    """Extract reviewed values, with all source pins checked before fetching.

    This is an explicit development/build action. The same-source cached
    inventory is reused. Each source blob is fetched at most once across
    batches; no per-variant source downloads or extra SimC execution.
    """
    validate_review(review)
    need = modules.need
    revision, build = review["simc_revision"], review["game_build"]
    cached = inventory.read_cached(manager, revision, build)
    need(cached is not None, "MODULE_REVIEW_INVENTORY_UNAVAILABLE")
    entries = cached[0]["entries"]
    for row in review["source_evidence"] + review["profile_sources"]:
        identity = entries.get(row["path"], "")
        need(identity in {"100644 blob "+row["blob_sha"], "100755 blob "+row["blob_sha"]},
             "MODULE_REVIEW_SOURCE_CHANGED")
    # One actual lexical projection per bounded batch; share verified blobs
    # across those batches. The source reviews pin semantic source identities.
    paths = review["registration_paths"]
    profiles = review["profile_sources"]
    capacity = research.MAX_PATHS-len(paths)
    cache, by_path, attempted = {}, {}, set()
    registration_blobs = {entries[p].split()[-1] for p in paths}
    remaining = Counter(entries[p["path"]].split()[-1] for p in profiles)
    for start in range(0, len(profiles), capacity):
        batch = [p["path"] for p in profiles[start:start+capacity]]
        report = research.investigate(manager, revision=revision, game_build=build,
            paths=paths, profile_paths=batch, module_option_groups=[review["option_keys"]],
            actor_keys=actor_keys, opener=opener, _shared_blob_cache=cache)
        need(report.get("status") == "SOURCE_CONTENT_OBSERVATIONS_ONLY"
             and len(report.get("module_drafts", [])) == 1,
             "MODULE_REVIEW_PROJECTION_UNAVAILABLE")
        draft = report["module_drafts"][0]
        need(not draft["missing_exact_registration"],
             "MODULE_REVIEW_REGISTRATION_UNRESOLVED")
        for variant in draft["variants"]:
            for witness in variant["witnesses"]:
                need(witness["path"] in batch and witness["path"] not in by_path,
                     "MODULE_REVIEW_WITNESS_AMBIGUOUS")
                by_path[witness["path"]] = (witness["blob_sha"],variant["assignments"])
        attempted.update(cache)
        for path in batch:
            remaining[entries[path].split()[-1]] -= 1
        # Keep only objects needed by later batches, not every large profile.
        for sha in list(cache):
            if sha not in registration_blobs and not remaining[sha]:
                del cache[sha]
    variants, seen = [], set()
    for row in profiles:
        found = by_path.get(row["path"])
        need(found is not None and found[0] == row["blob_sha"],
             "MODULE_REVIEW_PROFILE_UNRESOLVED")
        signature = tuple(sorted(found[1].items()))
        # Duplicate configurations are one choice, first reviewed identity
        # wins. All source pins remain in the review for reproducibility.
        if signature in seen:
            continue
        seen.add(signature)
        variants.append({"id":row["id"],"label":row["label"],
                         "assignments":dict(found[1]),
                         "source":{"path":row["path"],"blob_sha":row["blob_sha"]}})
    doc = {"schema":modules.SCHEMA, **{k:review[k] for k in (
        "definition_id","module_key","label","game_build","simc_revision","adapter",
        "off_state","static_CHMV_policy","source_evidence")}, "variants":variants}
    modules._validate(doc, doc["definition_id"])
    return doc, {"status":"REVIEWED_DEFINITION_GENERATED","profile_count":len(profiles),
                 "variant_count":len(variants),"unique_blob_attempts":len(attempted),
                 "native_calls_now":0}


def register(doc, *, root=modules.ROOT):
    """Register in the ordinary packaged catalog; never overwrite identity.

    A changed definition needs a different versioned ID. Identical existing
    bytes are a no-op, preserving prior saved choice digests.
    """
    definition_id = doc.get("definition_id")
    modules.need(modules._slug(definition_id), "SEASON_MODULE_DEFINITION_ID_INVALID")
    modules._validate(doc, definition_id)
    raw = (json.dumps(doc,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    modules.need(len(raw)<=1_048_576, "SEASON_MODULE_DEFINITION_SIZE")
    root = pathlib.Path(root)
    path = root / (definition_id+".json")
    modules.need(not root.is_symlink() and not path.is_symlink(),
                 "MODULE_REGISTRY_PATH_UNSAFE")
    root.mkdir(parents=True,exist_ok=True)
    def existing():
        _, digest = modules.load(definition_id,root=root)
        modules.need(path.read_bytes()==raw,"MODULE_REGISTRY_VERSION_CONFLICT")
        return {"status":"ALREADY_REGISTERED","definition_id":definition_id,
                "definition_sha256":digest}
    if path.exists():
        return existing()
    fd,name=tempfile.mkstemp(dir=root)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
        # Atomic no-clobber publication. A concurrent publisher may win; only
        # identical bytes can reuse this version. No partial catalog JSON.
        try:
            os.link(name,path)
        except FileExistsError:
            return existing()
        _,digest=modules.load(definition_id,root=root)
        return {"status":"REGISTERED","definition_id":definition_id,
                "definition_sha256":digest}
    finally:
        os.unlink(name)


def register_local(report, *, revision, game_build, label, fields, root=None):
    """User-selected, exact observed actor input scope; no gameplay approval.

    Report is server-owned source discovery, never a browser-supplied proof.
    Structure hints are editable presentation metadata, not accepted grammar.
    """
    modules.need(report.get("source_revision")==revision and report.get("game_build")==game_build,
                 "SEASON_LOCAL_DISCOVERY_SCOPE_MISMATCH")
    modules.need(modules._label(label) and type(fields) is list and 1<=len(fields)<=16,
                 "SEASON_LOCAL_MODEL_INVALID")
    candidates={r["option_key"]:r for r in report.get("candidates",[])}
    evidence=set(); model=[]; keys=set()
    for field in fields:
        modules.need(type(field) is dict and set(field)=={"key","label","separator"}
                     and modules.local_key(field["key"]) and modules._label(field["label"])
                     and field["separator"] in ("","/",",",";","|",":")
                     and field["key"].lower() not in keys,"SEASON_LOCAL_FIELD_INVALID")
        key=field["key"]; keys.add(key.lower())
        candidate=candidates.get(key,{})
        available=candidate.get("local_input",{})
        modules.need(available.get("available") and available.get("registrations")
                     and type(available.get("examples")) is list,"SEASON_LOCAL_ACTOR_SCOPE_UNRESOLVED")
        for hit in available["registrations"]:
            evidence.add((hit["path"],hit["blob_sha"]))
        for hit in candidate["witnesses"]:
            evidence.add((hit["path"],hit["blob_sha"]))
        item={**field,"examples":available["examples"]}
        structure=available.get("structure")
        if structure and field["separator"]==structure["separator"]:
            item["structure"]={k:v for k,v in structure.items() if k!="source_evidence"}
            for hit in structure["source_evidence"]:
                evidence.add((hit["path"],hit["blob_sha"]))
        presentation=available.get("presentation")
        if presentation and field["separator"]=="" and "structure" not in item:
            item["presentation"]={k:v for k,v in presentation.items() if k!="source_evidence"}
            for hit in presentation["source_evidence"]:
                evidence.add((hit["path"],hit["blob_sha"]))
        model.append(item)
    # Content-address the definition. Edits create another identity rather
    # than replacing an older saved-session definition.
    source=[{"path":p,"blob_sha":s} for p,s in sorted(evidence)]
    digest=lambda obj:hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,
                separators=(",",":")).encode("utf8")).hexdigest()
    doc={"schema":modules.LOCAL_SCHEMA,"label":label,"game_build":game_build,
         "simc_revision":revision,"adapter":"LOCAL_ACTOR_INPUT",
         "off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_USER_ASSUMPTION",
         "source_evidence":source,"input_model":{"fields":model},
         "module_key":"local_"+digest(sorted(keys))}
    doc["definition_id"]=modules.LOCAL_PREFIX+digest(doc)
    root=modules.LOCAL_ROOT if root is None else pathlib.Path(root)
    modules._local_directory_safe(root)
    receipt=register(doc,root=root)
    return {"status":"LOCAL_INPUT_DEFINITION_AVAILABLE","definition":{
        **doc,"definition_sha256":receipt["definition_sha256"]},
        "registration_status":receipt["status"],"native_calls_now":0}


def prepare_source_inputs(manager, *, revision, game_build, supported_specs, root=None, opener=None):
    """Build editable source-only models, not selected inputs or gameplay rules.

    The preparation does not read packaged module definitions or previous
    content reviews. Exact source observation and local model bytes suffice.
    One bounded survey per successful exact scope; unavailable source can retry.
    """
    root=modules.LOCAL_ROOT if root is None else pathlib.Path(root)
    modules.need(modules._hex(revision,modules.REV) and modules._hex(game_build,modules.BUILD),
                 "SEASON_AUTO_SCOPE_INVALID")
    scope={"revision":revision,"game_build":game_build,"specs":sorted([list(x) for x in supported_specs])}
    directory=inventory._directory(manager)
    path=directory/("input-models-v2-"+revision+".json")
    inventory.need(inventory.ordinary(path) and (not path.exists() or path.is_file()),
                   "SOURCE_INVENTORY_PATH_UNSAFE")
    try:
        if path.exists():
            with path.open("rb") as stream:
                old=json.loads(stream.read(262145))
            if old.get("schema")=="simc_source_input_preparation_v2" and old.get("scope")==scope:
                for ref in old["models"]:
                    modules.load(ref["definition_id"],root=root,expected_sha=ref["definition_sha256"])
                return {**old,"reused":True,"native_calls_now":0}
    except (OSError,ValueError,TypeError,KeyError,modules.ModuleBlocked):
        pass
    report=research.discover(manager,revision=revision,game_build=game_build,
                             supported_specs=supported_specs,opener=opener,include_structure=True)
    refs=[]; unresolved=[]
    for row in report.get("candidates",[]):
        candidate=row.get("local_input",{})
        if not candidate.get("available"):
            unresolved.append(row["option_key"])
            continue
        # Display candidate input without enabling any value. No season-specific
        # label translations, trait tables, required groups or unlock assumptions.
        key=row["option_key"]
        try:
            got=register_local(report,revision=revision,game_build=game_build,label=key,
                fields=[{"key":key,"label":key,"separator":candidate["separator"]}],root=root)
            doc=got["definition"]
            refs.append({k:doc[k] for k in ("definition_id","definition_sha256")})
        except (modules.ModuleBlocked,OSError):
            unresolved.append(key)
    structure_status={r["option_key"]:{"status":r["structure_status"],
        **({"fetch_failure":r["structure_fetch_failure"]} if "structure_fetch_failure" in r else {})}
        for r in report.get("candidates",[]) if "structure_status" in r}
    callback_observations={r["option_key"]:r["callback_observation"]
        for r in report.get("candidates",[]) if "callback_observation" in r}
    result={"schema":"simc_source_input_preparation_v2","scope":scope,
        "structure_status":structure_status,"callback_observations":callback_observations,
        "status":report["status"],"models":refs,"unresolved_options":unresolved,
        "examined_profiles":report.get("examined_profiles",0),
        "profile_count":report.get("plan",{}).get("profile_count",0),
        "source_scope_complete":False,"reused":False,"native_calls_now":0}
    # Cache a successful bounded observation, not failed fetch/unknown layout.
    if report["status"] in ("OPTION_INPUT_CANDIDATES","NO_CANDIDATES_IN_EXAMINED_SCOPE") and not any(
        "reason" in x for x in report.get("unresolved",[])) and not any(
        "fetch_failure" in x for x in structure_status.values()):
        directory.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=directory)
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(json.dumps(result,ensure_ascii=False,separators=(",",":")).encode("utf8"))
            os.replace(name,path)
        finally:
            if os.path.exists(name):os.unlink(name)
    return result
