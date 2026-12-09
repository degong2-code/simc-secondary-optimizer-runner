"""Optional source-content research over existing immutable inventory evidence.

File names and extensions do not determine eligibility. Explicit profile role is
a caller hint, not a semantic classification. Unknown source shapes remain
review targets. Never admit a module, run SimC, or mutate core input.
"""
from __future__ import annotations
import base64
import hashlib
import re
from pathlib import PurePosixPath
import season_module_inputs as modules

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


def discovery_plan(entries, supported_specs, *, baseline_entries=None, offset=0):
    """Bounded, automatic first-pass profile/registration search.

    SimC's current representative profile naming and generic player/sim
    source conventions are discovery hints only. Novel layouts are unresolved,
    not rejected by the product. No content name, trait grammar or tree ID.
    """
    inventory.need(type(offset) is int and offset >= 0, "SOURCE_RESEARCH_OFFSET_INVALID")
    norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    supported = {norm(cl)+norm(spec):(cl,spec) for cl,spec in supported_specs}
    cohorts = {}
    source_paths = []
    for path, identity in entries.items():
        if not identity.startswith(("100644 blob ", "100755 blob ")):
            continue
        p = PurePosixPath(path)
        # Current upstream profile cohort layout, not a universal eligibility rule.
        if len(p.parts) == 3 and p.parts[0] == "profiles" and p.suffix == ".simc":
            cohort = p.parts[1]
            stem = p.stem
            prefix = cohort + "_"
            if stem.startswith(prefix) and norm(stem[len(prefix):]) in supported:
                cl,spec = supported[norm(stem[len(prefix):])]
                cohorts.setdefault(cohort, []).append((cl,spec,path))
        if p.suffix in (".cpp",".cc",".cxx") and p.stem in ("player","sim"):
            source_paths.append(path)
    if not cohorts:
        return {"status":"PROFILE_LAYOUT_UNRESOLVED", "profiles":[], "sources":[], "cohorts":[]}
    def score(row):
        name, profiles = row
        changed = sum(baseline_entries.get(p) != entries[p] for _,_,p in profiles) if baseline_entries else 0
        # Numbered siblings are ordered within a naming family only.
        m = re.fullmatch(r"(.*?)([0-9]+)", name)
        return changed, (m.group(1) if m else name).lower(), int(m.group(2)) if m else -1, len(profiles)
    ranked = sorted(cohorts.items(), key=score, reverse=True)
    cohort, profiles = ranked[0]
    # Spread initial observations across classes before subsequent specs.
    by_class = {}
    for cl,spec,path in sorted(profiles):
        by_class.setdefault(cl, []).append(path)
    ordered = [paths[i] for i in range(max(map(len,by_class.values())))
               for paths in by_class.values() if i<len(paths)]
    sources = sorted(source_paths, key=lambda p:(not p.startswith("engine/"),len(PurePosixPath(p).parts),p))[:2]
    capacity = MAX_PATHS-len(sources)
    batch = ordered[offset:offset+capacity]
    return {"status":"BOUNDED_SOURCE_SCOPE", "cohort_hint":cohort,
            "cohorts":[{"name":n,"representative_count":len(p)} for n,p in ranked],
            "profiles":batch, "sources":sources, "profile_count":len(ordered),
            "next_offset":offset+len(batch) if offset+len(batch)<len(ordered) else None,
            "cohort_confirmed_current":False}


def actor_input_scope(source, hit):
    """Recognize the current simple player registration form, not arbitrary C++.

    A source candidate must not become a simulator-global or file directive.
    User-defined scopes use only direct actor member string/scalar assignments.
    More complex consumers remain unresolved rather than guessed.
    """
    lines=source.splitlines()
    i=hit["line"]-1
    if not 0<=i<len(lines) or hit["helper"] not in ("opt_string","opt_bool","opt_int","opt_uint","opt_float"):
        return False
    match=re.fullmatch(r'\s*add_option\s*\(\s*opt_(?:string|bool|int|uint|float)\s*\(\s*"([A-Za-z_][A-Za-z0-9_]*)"\s*,\s*([A-Za-z_][A-Za-z0-9_]*)(?:\s*,[^;]*)?\s*\)\s*\)\s*;\s*',lines[i])
    if not match or match.group(1)!=hit["literal"] or not modules.local_key(match.group(1)):
        return False
    # Upstream player_t::create_options() currently uses top-level braces.
    # Refuse other functions until their actor scope can be established.
    start=next((j for j in range(i-1,-1,-1)
                if re.fullmatch(r'\s*void\s+player_t::create_options\s*\(\s*\)\s*',lines[j])),None)
    if start is None or any(s=="}" for s in lines[start+1:i]):
        return False
    symbol=match.group(2)
    # Avoid aliases to a core/IO option; only direct identifier targets above.
    for other in core.inspect_option_source(source)["records"]:
        if other["literal"]==hit["literal"] or other["literal"]==hit["literal"]+"+":
            continue
        if re.search(r"\b"+re.escape(symbol)+r"\b",lines[other["line"]-1]) and not modules.local_key(other["literal"].rstrip("+")):
            return False
    return True



def _callback_observation(source, hit):
    """Bounded read-only projection of a finite actor callback.

    Recognize complete direct literal comparisons -> one active-player member
    assignment -> explicit rejection -> return true. No arbitrary C++ execution,
    no effect/default/CHMV or feature classification. Other callback shapes are
    reported as unresolved. Even a complete projection is not local admission.
    """
    result={"status":"CALLBACK_REGISTRATION_UNRESOLVED","admitted":False}
    lines=source.splitlines()
    i=hit["line"]-1
    if not 0<=i<len(lines) or hit["helper"]!="opt_func":
        return result
    registration=re.fullmatch(
        r'\s*add_option\s*\(\s*opt_func\s*\(\s*"([A-Za-z_][A-Za-z0-9_]*)"\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*\)\s*;\s*',
        lines[i])
    if not registration or registration[1]!=hit["literal"] or not modules.local_key(registration[1]):
        return result
    start=next((j for j in range(i-1,-1,-1)
                if re.fullmatch(r'\s*void\s+player_t::create_options\s*\(\s*\)\s*',lines[j])),None)
    if start is None or any(s=="}" for s in lines[start+1:i]):
        result["status"]="CALLBACK_ACTOR_REGISTRATION_UNRESOLVED"
        return result
    symbol=registration[2]
    result.update(symbol=symbol,status="CALLBACK_FUNCTION_UNRESOLVED")
    # Current upstream free function signature. Unique complete top-level body.
    signatures=list(re.finditer(r'^[ \t]*(?:static\s+)?bool\s+'+re.escape(symbol)+
        r'\s*\(\s*sim_t\s*\*\s*(\w+)\s*,\s*std::string_view\s*,\s*std::string_view\s+(\w+)\s*\)\s*\n\{(.*?)^\}',
        source,re.M|re.S))
    if len(signatures)!=1:
        return result
    m=signatures[0];sim,value,body=m.groups()
    result.update(status="CALLBACK_GRAMMAR_UNRESOLVED",
                  consumer_lines=[source.count("\n",0,m.start())+1,source.count("\n",0,m.end())+1])
    if len(body)>16384:
        return result
    # Do not strip comments/macros or ignore intervening statements.
    # Parse branch-by-branch, then demand an exact rejection tail and end.
    head=re.match(r'\s*player_t\s*\*\s*(\w+)\s*=\s*'+re.escape(sim)+r'\s*->\s*active_player\s*;\s*',body)
    if not head:
        return result
    actor=head[1]
    if len({sim,value,actor})!=3:
        return result
    cmp=r'util::str_compare_ci\s*\(\s*'+re.escape(value)+r'\s*,\s*"([A-Za-z0-9_-]{1,120})"\s*\)'
    # ORs of exact literal comparisons, no prefix/mixed comparison inference.
    comparison=re.compile(cmp)
    branch=re.compile(r'\s*(?:else\s+)?if\s*\(\s*('+cmp+r'(?:\s*\|\|\s*'+cmp+r')*)\s*\)\s*\{\s*'+
        re.escape(actor)+r'\s*->\s*(\w+)\s*=\s*player_t::(\w+)\s*;\s*\}')
    choices=[];aliases=set();targets=set();assigned=set();pos=head.end()
    while len(choices)<64:
        b=branch.match(body,pos)
        if not b:
            break
        prefix=body[pos:b.start(1)]
        if bool(choices)!=bool(re.search(r'\belse\b',prefix)):
            return result
        tokens=[c[1] for c in comparison.finditer(b[1])]
        target,constant=b.groups()[-2:]
        folded=[t.lower() for t in tokens]
        if not tokens or len(tokens)>16 or len(set(folded))!=len(folded) or aliases.intersection(folded) or constant in assigned:
            return result
        aliases.update(folded);targets.add(target);assigned.add(constant)
        choices.append({"label":tokens[0],"token":tokens[0],"aliases":tokens[1:],"assigned_symbol":constant})
        pos=b.end()
    tail=re.fullmatch(r'\s*else\s*\{\s*'+re.escape(sim)+
        r'\s*->\s*error\s*\(\s*"[^"\\\r\n]*"\s*,\s*'+re.escape(sim)+
        r'\s*->\s*active_player\s*->\s*name\s*\(\s*\)\s*,\s*'+re.escape(value)+
        r'\s*\)\s*;\s*return\s+false\s*;\s*\}\s*return\s+true\s*;\s*',body[pos:])
    if not tail or len(choices)<2 or len(targets)!=1:
        return result
    target=next(iter(targets))
    result.update(status="FINITE_ACTOR_ENUM_OBSERVED",target_member=target,
                  input_model={"kind":"enum","comparison":"ASCII_CASE_INSENSITIVE","choices":choices},
                  ownership="UNRESOLVED",off_semantics="UNRESOLVED")
    # Bounded use locations for follow-up ownership research; no semantics inferred.
    target_re=re.compile(r'\b'+re.escape(target)+r'\b')
    result["target_reference_lines"]=[j+1 for j,line in enumerate(lines) if target_re.search(line)][:32]
    return result


def suggested_separator(values):
    """Lexical editing aid only; values stay exact until the user edits them."""
    if len(values)<1:
        return ""
    for sep in ("/",",",";","|"):
        if all(sep in v and all(v.split(sep)) for v in values):
            return sep
    return ""



def _enum_value(text, enum, member):
    """Recognize simple sequential/explicit integral C++ enum declarations."""
    m = re.search(r'\benum\s+(?:class\s+)?'+re.escape(enum)+r'\s*(?::\s*\w+)?\s*\{([^}]+)\}', text)
    if not m:
        return None
    value = -1
    for entry in re.sub(r'//[^\n]*|/\*.*?\*/', '', m[1], flags=re.S).split(','):
        entry = entry.strip()
        if not entry:
            continue
        item = re.fullmatch(r'(\w+)(?:\s*=\s*(\d+))?', entry)
        if not item:
            return None
        value = int(item[2]) if item[2] is not None else value + 1
        if item[1] == member:
            return value
    return None



def _scalar_presentation(record, source_text, current, get, cache, budget):
    """Presentation for verified direct scalar helpers, never effect/default inference.

    Only one shared helper implementation blob is needed for all scalar candidates.
    Unknown helpers, nonliteral bounds, grammar changes and unrecognized examples
    keep the existing raw editor. Empty assignment is not supported by v3.
    """
    eligible=record["local_input"]["registrations"]
    helpers={h["helper"] for h in eligible}
    kinds={"opt_bool":"boolean","opt_int":"integer","opt_uint":"unsigned","opt_float":"decimal"}
    if len(eligible)!=1 or len(helpers)!=1 or next(iter(helpers)) not in kinds:
        return None
    hit=eligible[0];helper=hit["helper"];kind=kinds[helper]
    path="engine/sim/option.cpp"
    if path not in current:
        record["structure_status"]="SCALAR_HELPER_SOURCE_UNRESOLVED"
        return None
    identity=current[path];sha=identity.split()[-1]
    if sha not in cache:
        if budget[0]<=0:return None
        budget[0]-=1
    raw,status=_blob(identity,get,cache)
    if raw is None:
        record["structure_status"]="SCALAR_HELPER_SOURCE_UNAVAILABLE"
        record["structure_fetch_failure"]={"path":path,"reason":status}
        return None
    compact=re.sub(r'\s+','',re.sub(r'//[^\n]*|/\*.*?\*/','',raw,flags=re.S))
    line=source_text[hit["path"]].splitlines()[hit["line"]-1]
    args=re.fullmatch(r'\s*add_option\s*\(\s*'+helper+r'\s*\(\s*"'+
        re.escape(hit["literal"])+r'"\s*,\s*[A-Za-z_][A-Za-z0-9_]*\s*(?:,\s*([^,()]+),\s*([^,()]+))?\s*\)\s*\)\s*;\s*',line)
    if not args:
        record["structure_status"]="SCALAR_REGISTRATION_GRAMMAR_UNRESOLVED";return None
    pattern=modules.SCALAR_PATTERNS[kind]
    if not all(re.fullmatch(pattern,v) for v in record["local_input"]["examples"]):
        record["structure_status"]="SCALAR_EXAMPLE_GRAMMAR_UNRESOLVED";return None
    model={"kind":"scalar","value_type":kind}
    if kind=="boolean":
        verified=(args[1] is None and all(
            f'opt_bool(std::string_viewn,{t}&v){{returnstd::unique_ptr<option_t>(new{cls}(n,v));}}' in compact
            for t,cls in (("int","opt_bool_int_t"),("bool","opt_bool_t")))
            and compact.count('if(v!="0"&&v!="1")')>=2
            and '_ref=util::to_int(v)!=0;' in compact and '_ref=util::to_int(v);' in compact)
    else:
        t,converter={"integer":("int","converter_int_t"),"unsigned":("unsigned","converter_uint_t"),
                     "decimal":("double","converter_double_t")}[kind]
        bounded=args[1] is not None
        signature=f'{helper}(std::string_viewn,{t}&v'
        if bounded:
            bounds=[args[1].strip(),args[2].strip()]
            if not all(len(v)<=64 and re.fullmatch(pattern,v) for v in bounds):
                record["structure_status"]="SCALAR_BOUNDS_UNRESOLVED";return None
            model["bounds"]=dict(zip(("min","max"),bounds))
            signature+=f',{t}min,{t}max)'
            factory=f'newopt_numeric_mm_t<{t},{converter}>(n,v,min,max)'
            grammar='if(v.empty())tmp={};elsetmp=Converter::convert(v);' in compact and 'if(tmp<_min||tmp>_max)' in compact and '_ref=tmp;' in compact
        else:
            signature+=')'
            factory=f'newopt_numeric_t<{t},{converter}>(n,v)'
            grammar='if(v.empty())_ref={};else_ref=Converter::convert(v);' in compact
        verified=signature+'{returnstd::unique_ptr<option_t>('+factory+');}' in compact and grammar
    if not verified:
        record["structure_status"]="SCALAR_HELPER_GRAMMAR_UNRESOLVED";return None
    record["structure_status"]="SCALAR_PRESENTATION_AVAILABLE"
    return {**model,"source_evidence":[{"path":path,"blob_sha":sha}]}


def _trait_structure(record, source_text, current, get, cache, game_build, budget):
    """Bounded adapter for direct actor string -> trait-list consumer.

    Names of options/content, enum member, entry IDs and groups are not inputs.
    Only recognize the current trait-data API/parser idiom; other consumers
    remain raw-editable. This is not C++ semantic analysis or game legality.
    """
    def fetch(path):
        if path not in current:
            return None
        identity = current[path]
        sha = identity.split()[-1]
        if sha not in cache:
            if budget[0] <= 0:
                return None
            budget[0] -= 1
        raw, status = _blob(identity, get, cache)
        if raw is None:
            record["structure_fetch_failure"]={"path":path,"reason":status}
        if raw is not None:
            evidence[path] = sha
        return raw

    evidence = {}
    # Follow a direct namespace call whose second argument is the registered
    # member; search the matching namespace's implementation file only.
    calls = set()
    for hit in record["consumer_hints"]:
        if hit["path"] not in source_text:
            continue
        symbol = re.escape(hit["symbol"])
        for m in re.finditer(r'^\s*(\w+)::(\w+)\s*\(\s*this\s*,\s*'+symbol+r'\s*\)\s*;', source_text[hit["path"]], re.M):
            calls.add((m[1], m[2]))
    if len(calls) != 1:
        record["structure_status"]="DIRECT_CONSUMER_UNRESOLVED"
        return None
    namespace, function = next(iter(calls))
    paths = [p for p in current if p.startswith("engine/") and
             PurePosixPath(p).suffix == ".cpp" and PurePosixPath(p).stem == namespace]
    if len(paths) != 1:
        record["structure_status"]="CONSUMER_PATH_UNRESOLVED"
        return None
    consumer = fetch(paths[0])
    if not consumer:
        record["structure_status"]="CONSUMER_BLOB_UNAVAILABLE"
        return None
    # This adapter intentionally recognizes the known list parser structure,
    # including numeric and named lookup, and the ignored suffix. It refuses
    # changed or novel grammar rather than guessing a serializer.
    body = re.search(r'void\s+'+re.escape(namespace+"::"+function)+
        r'\s*\(\s*player_t\*\s+player,\s*std::string_view\s+(\w+)\s*\)\s*\{(.*?)\n\}', consumer, re.S)
    if not body:
        record["structure_status"]="CONSUMER_SIGNATURE_UNRESOLVED"
        return None
    text = body[2]
    ignored = re.search(r'//\s*auto\s+_rank\s*=\s*split\.size\(\)\s*>\s*1\s*\?\s*split\[\s*1\s*\]\s*:\s*"1";\s*ignored for now', text)
    compact = re.sub(r'\s+', '', re.sub(r'//[^\n]*|/\*.*?\*/', '', text, flags=re.S))
    expected = ('if(!player||'+body[1]+'.empty())return;'
        'for(autoentry:util::string_split<std::string_view>('+body[1]+',"/")){'
        'autosplit=util::string_split<std::string_view>(entry,":");auto_trait=split[0];'
        'unsignedspell_id;if(util::is_number(_trait))'
        'spell_id=trait_data_t::find(util::to_unsigned(_trait),player->is_ptr())->id_spell;'
        'elsespell_id=trait_data_t::find(talent_tree::')
    if not ignored or not compact.startswith(expected):
        record["structure_status"]="CONSUMER_GRAMMAR_UNRESOLVED"
        return None
    tail = re.fullmatch(r'(\w+),_trait,(\d+),SPEC_NONE,player->is_ptr\(\),true\)->id_spell;'
        r'if\(!spell_id\)throwsc_invalid_player_argument\(fmt::format\("[^"]*",_trait\)\);'
        r'special_effect_t_effect\(player\);_effect\.spell_id=spell_id;'
        r'unique_gear::initialize_special_effect\(_effect,spell_id\);'
        r'player->special_effects\.push_back\(newspecial_effect_t\(_effect\)\);\}', compact[len(expected):])
    if not tail:
        record["structure_status"]="CONSUMER_TAIL_UNRESOLVED"
        return None
    enums = fetch("engine/sc_enums.hpp")
    header = fetch("engine/dbc/trait_data.hpp")
    lookup = fetch("engine/dbc/trait_data.cpp")
    if not enums or not header or not lookup:
        record["structure_status"]="TRAIT_DECLARATION_BLOB_UNAVAILABLE"
        return None
    tree = _enum_value(enums, "talent_tree", tail[1])
    normal = _enum_value(enums, "trait_node_type_e", "NODE_NORMAL")
    choice = _enum_value(enums, "trait_node_type_e", "NODE_CHOICE")
    if None in (tree, normal, choice):
        record["structure_status"]="TRAIT_ENUM_UNRESOLVED"
        return None
    layout = re.search(r'struct trait_data_t\s*\{(.*?)// static functions', header, re.S)
    if not layout:
        record["structure_status"]="TRAIT_LAYOUT_UNRESOLVED"
        return None
    fields = re.findall(r'\b(?:unsigned|short|const char\*|std::array<unsigned,\s*4>)\s+(\w+)\s*;',
                        re.sub(r'//[^\n]*', '', layout[1]))
    if fields != ["tree_index","id_class","id_trait_node_entry","id_node","max_ranks",
        "req_points","id_trait_definition","id_spell","id_replace_spell","id_override_spell",
        "row","col","selection_index","name","id_spec","id_spec_starter","id_sub_tree","node_type"]:
        record["structure_status"]="TRAIT_FIELDS_UNRESOLVED"
        return None
    # Verify the lookup actually uses the entry identifier and named tree scope.
    if ('&trait_data_t::id_trait_node_entry' not in lookup or
        'data( class_id, tree, ptr )' not in lookup or
        'util::tokenize_fn( entry.name )' not in lookup):
        record["structure_status"]="TRAIT_LOOKUP_UNRESOLVED"
        return None
    include = re.findall(r'^#include "(generated/trait_data\.inc)"', lookup, re.M)
    if len(include) != 1:
        record["structure_status"]="TRAIT_TABLE_INCLUDE_UNRESOLVED"
        return None
    data = fetch("engine/dbc/"+include[0])
    if not data:
        record["structure_status"]="TRAIT_TABLE_BLOB_UNAVAILABLE"
        return None
    projected = core.project_trait_choice_groups(data, game_build=game_build,
        tree_index=tree, class_id=int(tail[2]), normal_type=normal, choice_type=choice)
    if projected["status"] not in ("TRAIT_GROUPS_OBSERVED","TRAIT_GROUPS_PARTIAL") or not projected["groups"]:
        record["structure_status"]=projected.get("reason",projected["status"])
        return None
    # Only exact numeric tokens and simple ASCII names (observed alias matching
    # is optional presentation, never a rewrite of a saved raw assignment).
    groups = []
    for group in projected["groups"]:
        choices = []
        for entry in group["entries"]:
            name = entry["name"]
            aliases = [name.lower().replace(" ", "_")] if re.fullmatch(r'[A-Za-z0-9]+(?: [A-Za-z0-9]+)*', name) else []
            choices.append({"label":name,"token":str(entry["entry_id"]),"aliases":aliases,
                            "selection_index":entry["selection_index"]})
        first=group["entries"][0]
        groups.append({"mode":group["mode"],"choices":choices,
                       "position":{"row":first["row"],"col":first["col"]}})
    # Do not promote a broad unrelated tree without a witness in the examples.
    known = {v.lower() for g in groups for c in g["choices"] for v in [c["token"],*c["aliases"]]}
    if not any(all(v.split(":",1)[0].lower() in known for v in ex.split("/"))
               for ex in record["local_input"]["examples"]):
        record["structure_status"]="TRAIT_EXAMPLE_JOIN_UNRESOLVED"
        return None
    record["structure_status"]="STRUCTURE_AVAILABLE"
    return {"separator":"/","suffix_separator":":","groups":groups,
            "source_evidence":[{"path":p,"blob_sha":sha} for p,sha in sorted(evidence.items())],
            "coverage":projected["status"]}
 

def discover(manager, *, revision, game_build, supported_specs, baseline_revision=None,
             offset=0, opener=None, include_structure=False):
    """Find candidate optional inputs without caller-supplied paths or keys.

    Scope is an exact upstream revision; no web guide, game DB2, effects,
    or gameplay legality review. Unknown options remain candidates, not
    automatically executable. Empty/partial observations do not block core.
    """
    cached = inventory.read_cached(manager,revision,game_build)
    if cached is None:
        found=inventory.investigate(manager,revision=revision,game_build=game_build,opener=opener)
        if found["status"]!="SOURCE_INVENTORY_AVAILABLE":
            return {"status":"SOURCE_DISCOVERY_UNRESOLVED","reason":found["status"],
                    "candidates":[], "module_admitted":False, "native_dps_calls_now":0}
        cached=inventory.read_cached(manager,revision,game_build)
    current=cached[0]["entries"]
    previous=inventory.read_cached(manager,baseline_revision) if baseline_revision else None
    plan=discovery_plan(current,supported_specs,
        baseline_entries=previous[0]["entries"] if previous else None,offset=offset)
    result={"status":"SOURCE_DISCOVERY_UNRESOLVED","source_revision":revision,
            "game_build":game_build,"plan":plan,"candidates":[],
            "module_admitted":False,"native_dps_calls_now":0,"core_product_blocked":False}
    if not plan["profiles"]:
        return result
    actors={cl.lower() for cl,_ in supported_specs}
    # These are existing core/profile ownership categories, not content keys.
    slots={"head","neck","shoulder","shoulders","back","chest","shirt","tabard",
           "wrists","hands","waist","legs","feet","finger1","finger2",
           "trinket1","trinket2","main_hand","off_hand","ranged"}
    known=modules.PROTECTED|actors|slots
    get=lambda relative:inventory._get_json(relative,opener=opener)
    cache={}; registrations={}; source_text={}; unresolved=[]
    for path in plan["sources"]:
        raw,status=_blob(current[path],get,cache)
        if raw is None:
            unresolved.append({"path":path,"reason":status})
            continue
        source_text[path]=raw
        parsed=core.inspect_option_source(raw)
        for row in parsed["records"]:
            registrations.setdefault(row["literal"],[]).append(
                {**row,"path":path,"blob_sha":current[path].split()[-1]})
        if parsed["unresolved_lines"]:
            unresolved.append({"path":path,"unresolved_registrations":len(parsed["unresolved_lines"])})
    observations={}; examined=0
    for path in plan["profiles"]:
        raw,status=_blob(current[path],get,cache)
        if raw is None:
            unresolved.append({"path":path,"reason":status})
            continue
        rows,unparsed,_=core._inventory(raw,())
        examined+=1
        if unparsed:
            unresolved.append({"path":path,"unparsed_lines":unparsed[:MAX_RECORDS]})
        for key,values in rows.items():
            if key.lower() in known or not modules._key(key):
                continue
            record=observations.setdefault(key,{"option_key":key,"observed_values":[],
                "forms":[], "witnesses":[], "registration_evidence":[]})
            for line,op,value in values:
                if len(value)>4096:
                    unresolved.append({"path":path,"reason":"INPUT_VALUE_LIMIT","line":line})
                    continue
                pair={"operator":op,"value":value}
                if pair not in record["observed_values"] and len(record["observed_values"])<32:
                    record["observed_values"].append(pair)
                form={"operator":op,"shape":core._shape(value)}
                if form not in record["forms"]:
                    record["forms"].append(form)
                if len(record["witnesses"])<32:
                    record["witnesses"].append({"path":path,"line":line,
                        "blob_sha":current[path].split()[-1]})
    structure_budget=[5]  # bounded extra trait source blobs across all candidates
    scalar_budget=[1]  # one shared option helper implementation blob, only when needed
    for key,record in sorted(observations.items()):
        hits=registrations.get(key,[])+registrations.get(key+"+",[])
        record["registration_evidence"]=hits
        # Direct symbol uses in the same source file are investigation leads,
        # not a parser semantic proof. Keep unknown helpers/structures visible.
        consumers=[]
        for hit in hits:
            lines=source_text[hit["path"]].splitlines()
            line=lines[hit["line"]-1]
            target=re.search(r'"'+re.escape(hit["literal"])+r'"\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)',line)
            if target:
                symbol=target.group(1)
                uses=[i+1 for i,s in enumerate(lines) if i+1!=hit["line"]
                      and re.search(r"\b"+re.escape(symbol)+r"\b",s)]
                consumers.append({"path":hit["path"],"symbol":symbol,"reference_lines":uses[:32]})
        record["consumer_hints"]=consumers
        callback_hits=[h for h in hits if h["helper"]=="opt_func"]
        if callback_hits:
            if len(callback_hits)==1 and len(hits)==1:
                hit=callback_hits[0]
                observation=_callback_observation(source_text[hit["path"]],hit)
                record["callback_observation"]={**observation,
                    "source":{"path":hit["path"],"blob_sha":hit["blob_sha"],"line":hit["line"]}}
            else:
                record["callback_observation"]={"status":"CALLBACK_REGISTRATION_AMBIGUOUS","admitted":False}
        eligible=[h for h in hits if actor_input_scope(source_text[h["path"]],h)]
        # Direct source observations are kept distinct from user authorization.
        examples=[v["value"] for v in record["observed_values"]
                  if v["operator"]=="=" and modules._manual_value(v["value"])]
        record["local_input"]={"available":bool(eligible and examples),
             "registrations":eligible,"examples":examples,"separator":suggested_separator(examples)}
        if include_structure and record["local_input"]["available"]:
            if eligible and all(h["helper"] in ("opt_bool","opt_int","opt_uint","opt_float") for h in eligible):
                scalar=_scalar_presentation(record,source_text,current,get,cache,scalar_budget)
                if scalar is not None:
                    record["local_input"]["presentation"]=scalar
            elif eligible and all(h["helper"]=="opt_string" for h in eligible):
                structure=_trait_structure(record,source_text,current,get,cache,game_build,structure_budget)
                if structure is not None:
                    record["local_input"]["structure"]=structure
        record["status"]="CORRELATED_OPTION_CANDIDATE" if hits else "UNRESOLVED_OPTION_CANDIDATE"
    result.update(status=("OPTION_INPUT_CANDIDATES" if observations else
                          "NO_CANDIDATES_IN_EXAMINED_SCOPE" if examined and not unresolved else
                          "SOURCE_DISCOVERY_UNRESOLVED"),
                  candidates=[v for _,v in sorted(observations.items(),
                      key=lambda x:(not bool(x[1]["registration_evidence"]),x[0]))][:MAX_RECORDS],
                  candidate_count=len(observations),candidate_preview_truncated=len(observations)>MAX_RECORDS,
                  examined_profiles=examined,unresolved=unresolved,
                  unique_blob_attempts=len(cache))
    return result


def resolve_manual_scopes(manager, *, revision, game_build, fields, report=None, opener=None):
    """Resolve an explicitly supplied option name/path, even without profile examples.

    The path is a Git inventory key, never a local filesystem path. Reuse the
    preceding server observation where possible and fetch at most two new
    source blobs in this request.
    """
    fields = [dict(f) for f in fields]
    current = report if (report and report.get("source_revision")==revision
                          and report.get("game_build")==game_build) else {}
    rows = {r["option_key"]:r for r in current.get("candidates",[])}
    manual = []
    for f in fields:
        path=f.pop("source_path",None)
        key=f["key"]
        if path:
            modules.need(modules.local_key(key) and type(path) is str and 0<len(path)<=512,
                         "SEASON_LOCAL_FIELD_INVALID")
            manual.append((key,path))
        else:
            modules.need(rows.get(key,{}).get("local_input",{}).get("available"),
                         "SEASON_LOCAL_DISCOVERY_REQUIRED")
    if manual:
        paths={p for _,p in manual}
        modules.need(len(paths)<=2,"SEASON_LOCAL_SOURCE_SCOPE_LIMIT")
        cached=inventory.read_cached(manager,revision,game_build)
        if cached is None:
            got=inventory.investigate(manager,revision=revision,game_build=game_build,opener=opener)
            modules.need(got["status"]=="SOURCE_INVENTORY_AVAILABLE","SEASON_LOCAL_SOURCE_INVENTORY_UNAVAILABLE")
            cached=inventory.read_cached(manager,revision,game_build)
        modules.need(cached is not None,"SEASON_LOCAL_SOURCE_INVENTORY_UNAVAILABLE")
        entries=cached[0]["entries"]; cache={}; parsed={}
        get=lambda relative:inventory._get_json(relative,opener=opener)
        for key,path in manual:
            modules.need(path in entries,"SEASON_LOCAL_SOURCE_PATH_NOT_IN_INVENTORY")
            previous=rows.get(key,{})
            observed=previous.get("local_input",{})
            if observed.get("available") and any(h["path"]==path for h in observed.get("registrations",[])):
                continue
            if path not in parsed:
                raw,status=_blob(entries[path],get,cache)
                modules.need(raw is not None,"SEASON_LOCAL_SOURCE_BLOB_UNAVAILABLE")
                parsed[path]=raw,core.inspect_option_source(raw)["records"]
            raw,registrations=parsed[path]
            hits=[{**h,"path":path,"blob_sha":entries[path].split()[-1]} for h in registrations
                  if h["literal"]==key and actor_input_scope(raw,h)]
            modules.need(bool(hits),"SEASON_LOCAL_ACTOR_SCOPE_UNRESOLVED")
            rows[key]={"option_key":key,"witnesses":[],
                       "local_input":{"available":True,"registrations":hits,
                                      "examples":[],"separator":""}}
    return {"source_revision":revision,"game_build":game_build,
            "candidates":list(rows.values())},fields
