#!/usr/bin/env python3
"""v208 selected-special static L, app-local, one physical SimC Native on miss.

Reuse v098's exact generated representative profile and v046 Native JSON2
variant cache. NEVER silently infer L, replace old static snapshots, run DPS
optimizer, or make the user provide source/filler/seed files.
The /plan endpoint never invokes this; /start is explicit user action.
"""
from __future__ import annotations
import hashlib,json,os,pathlib,re,subprocess,tempfile
import v046_static_item_cache as item_cache
import v062_static_budget_bridge as budget
import v098_target_user_scenario_bootstrap as bootstrap
import v122_common_profile_format as profile_format
import v055_simc_item_selection as selector
import v213_source_to_catalog as source_bridge

SCHEMA="v208_one_bounded_native_special_L_snapshot_v1"
START_RECEIPT_SCHEMA="v208_selected_special_start_receipt_v1"
MAX_SECONDS=180
MAX_SPECIALS=8
REMOVABLE=("gear_crit_rating=","gear_haste_rating=",
           "gear_mastery_rating=","gear_versatility_rating=")

class StaticLBlocked(ValueError):pass
def need(ok,code):
    if not ok:raise StaticLBlocked(code)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def sha_file(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open("rb") as src:
        for raw in iter(lambda:src.read(1024*1024),b""):
            h.update(raw)
    return h.hexdigest()

def canonical(obj):
    return item_cache.canonical(obj).encode("utf8")

def source_cache(root,requested,*,with_cache=False):
    """Locate the existing cache; optionally return its verified decoded object.

    The explicit Start caller consumes this object in the same static-lock
    scope. Other callers keep the original path-only contract.
    """
    root=pathlib.Path(root).resolve()
    if requested is not None:
        path=pathlib.Path(requested).expanduser().resolve()
        need(path.is_file(),"EXPLICIT_STATIC_CACHE_NOT_PRESENT")
        return (path,item_cache.load(path)) if with_cache else path
    root_dir=root.parent
    pointer=root_dir/"static-item-caches"/"latest.json"
    if pointer.is_file():
        data=json.loads(pointer.read_text("utf8"))
        name=data.get("filename")
        need(type(name) is str and
             len(name)==76 and name.startswith("static-") and
             name.endswith(".json") and
             all(k in "0123456789abcdef" for k in name[7:-5]),
             "STATIC_L_SNAPSHOT_POINTER_INVALID")
        path=pointer.parent/name
        need(path.is_file(),"STATIC_L_SNAPSHOT_FILE_MISSING")
        cache=item_cache.load(path)
        need(name=="static-"+sha(canonical(cache))+".json",
             "STATIC_L_SNAPSHOT_CONTENT_CHANGED")
        return (path,cache) if with_cache else path
    legacy=root_dir/"static-item-cache.json"
    path=legacy if legacy.is_file() else None
    if with_cache:
        return path,item_cache.load(path) if path is not None else item_cache.empty_cache()
    return path

def missing_specials(saved,staged):
    need(type(staged) is dict and
         staged.get("schema")=="v208_exact_current_special_static_source_v1"
         and staged.get("native_calls")==0,
         "PREBUDGET_SOURCE_INVALID")
    rows=staged["special_rows"]
    need(type(rows) is list and len(rows)<=MAX_SPECIALS and
         (bool(rows) or type(staged.get("changed_G_rows")) is dict),
         "SELECTED_SPECIAL_COUNT_INVALID")
    missing=[]
    for row in rows:
        need(type(row) is dict and type(row.get("options")) is dict,
             "PREBUDGET_SPECIAL_ROW_INVALID")
        bare=budget.undecorated_special(row)
        stat=budget.get_native_secondary(saved,bare)
        if stat is None:missing.append(bare)
    return missing

def physical_input(profile,json_path,source_rows=None,query_rows=None):
    """One real physical profile; strip ONLY selected special J/E for L.

    All other gear/consumables remain the exact user's selected inputs.
    This temporary Native source is never the DPS execution profile.
    """
    lines=profile.splitlines()
    originals={r["slot"]:r for r in (source_rows or [])}
    queries={r["slot"]:r for r in (query_rows or [])}
    need(len(originals)==len(source_rows or []) and
         len(queries)==len(query_rows or []) and
         set(queries)<=set(originals),
         "SOURCE_AND_BARE_SPECIAL_SLOTS_MISMATCH")
    observed=set()
    for prefix in REMOVABLE:
        need(sum(x.startswith(prefix) for x in lines)==1,
             "EXACT_ONE_GEAR_OVERRIDE_REQUIRED")
    need(lines.count("json2="+profile_format.JSON2_PLACEHOLDER)==1
         and sum(x.startswith("iterations=") for x in lines)==1,
         "PHYSICAL_PROFILE_PLACEHOLDERS_MISSING")
    out=[]
    for line in lines:
        if any(line.startswith(p) for p in REMOVABLE):continue
        if line.startswith("json2="):out.append("json2="+str(json_path.resolve()))
        elif line.startswith("iterations="):out.append("iterations=1")
        elif line.startswith("max_time="):out.append("max_time=2")
        elif line.split("=",1)[0] in queries:
            slot=line.split("=",1)[0]
            name,encoded=item_cache.parse_encoded(line.split("=",1)[1])
            orig=originals[slot]
            need(slot not in observed and
                 int(encoded["id"])==orig["item_id"] and
                 int(encoded["ilevel"])==orig["ilevel"] and
                 {k:v for k,v in encoded.items()
                  if k not in ("id","ilevel","source")}==orig["options"],
                 "SPECIAL_PHYSICAL_SOURCE_NOT_EXACT_USER_VARIANT")
            observed.add(slot)
            bare=queries[slot]
            need(bare==budget.undecorated_special(orig),
                 "SPECIAL_BARE_VARIANT_NOT_EXACT_PROJECTION")
            if bare==orig:
                out.append(line)
            else:
                out.append(selector.equipment_line(slot,bare["item_id"],
                               bare["ilevel"],bare["options"]))
        else:out.append(line)
    need(observed==set(queries),"SELECTED_BARE_SLOTS_NOT_IN_PROFILE")
    need(any(x.startswith("default_actions=1") for x in out)
         and not any(x.startswith("load_default_gear=") for x in out),
         "PHYSICAL_GEAR_OR_APL_NOT_INTERNAL")
    return "\n".join(out)+"\n"

def selected_records(raw,missing,revision):
    """Parse only relevant gear records using exact v046 Native parser."""
    slots={r["slot"] for r in missing}
    need(len(slots)==len(missing),"NATIVE_EXACT_SPECIAL_SLOTS_MISSING")
    try:
        records=item_cache.native_records(
            raw,artifact_id="V208_USER_LOCAL_EXACT_STATIC_L",
            selected_slots=slots,expected_revision=revision)
    except item_cache.CacheBlocked as exc:
        code={"NOT_NATIVE_JSON2":"SIMC_JSON2_REVISION_NOT_MATCHED",
              "NATIVE_REVISION_MISMATCH":"SIMC_JSON2_REVISION_NOT_MATCHED",
              "NATIVE_PLAYER_COUNT":"EXPECTED_SINGLE_SIMC_ACTOR",
              "NATIVE_GEAR_MISSING":"NATIVE_GEAR_MISSING",
              "NATIVE_SELECTED_GEAR_MISSING":"NATIVE_EXACT_SPECIAL_SLOTS_MISSING"}.get(str(exc))
        if code is None:
            raise
        raise StaticLBlocked(code) from exc
    expected={item_cache.digest(budget.exact_identity(x)):x for x in missing}
    need(len(expected)==len(missing),"DUPLICATE_NORMALIZED_SPECIAL_VARIANT")
    found={}
    for record in records:
        key=item_cache.digest(record["identity"])
        need(key in expected and key not in found,
             "NATIVE_SPECIAL_ID_ILVL_OPTIONS_MISMATCH")
        need(record["static"]["secondary"] is not None,
             "NATIVE_SPECIAL_STATIC_NOT_OBSERVED")
        found[key]=record
    need(set(found)==set(expected),"NATIVE_ALL_MISSING_SPECIAL_VARIANTS_REQUIRED")
    return list(found.values())

def valid_sha(value):
    return (type(value) is str and len(value)==64 and
            all(ch in "0123456789abcdef" for ch in value))

def source_catalog_identity(path):
    if path is None:
        return None
    path=pathlib.Path(path).resolve()
    need(path.is_file(),"V213_SOURCE_CATALOG_MISSING_FOR_START_RECEIPT")
    raw=path.read_bytes()
    try:
        document=json.loads(raw.decode("utf8"))
        source_bridge.verify_catalog(document)
    except Exception as exc:
        raise StaticLBlocked("V213_SOURCE_CATALOG_INVALID_FOR_START_RECEIPT:"+
                             type(exc).__name__) from exc
    return {"schema":document["schema"],
            "artifact_sha256":sha(raw),
            "manifest_sha256":document["manifest_sha256"],
            "game_build":document["game_build"],
            "simc_revision":document["simc_revision"]}

def build_start_receipt(staged,before_cache,after_cache,result,cache_path,
                        binary,revision,source_catalog_path=None):
    """Seal exact selected bare-L identities, cache evidence and Native JSON2 provenance."""
    # Validate the measured cache and bind the receipt to the actual bytes
    # consumed by the next stage. A cache hit shares one validated object;
    # a miss keeps the original and merged objects independently checked.
    item_cache.check_cache(before_cache)
    if after_cache is not before_cache:
        item_cache.check_cache(after_cache)
    cache_path=pathlib.Path(cache_path).resolve()
    need(cache_path.is_file(),"V208_RECEIPT_STATIC_CACHE_MISSING")
    cache_raw=cache_path.read_bytes()
    try:
        persisted=json.loads(cache_raw.decode("utf8"))
    except (ValueError,UnicodeError) as exc:
        raise StaticLBlocked("V208_RECEIPT_STATIC_CACHE_CONTENT_DRIFT") from exc
    # Canonical equality avoids Python's bool/int and int/float equivalence.
    need(canonical(persisted)==canonical(after_cache),
         "V208_RECEIPT_STATIC_CACHE_CONTENT_DRIFT")
    rows=staged.get("special_rows")
    need(type(rows) is list and len(rows)<=MAX_SPECIALS and
         (bool(rows) or type(staged.get("changed_G_rows")) is dict),
         "V208_RECEIPT_SELECTED_SPECIAL_ROWS_INVALID")
    selected=[]
    hits=0
    misses=0
    native_calls=result.get("native_new_calls")
    need(type(native_calls) is int and 0<=native_calls<=1,
         "V208_RECEIPT_NATIVE_CALL_COUNT_INVALID")
    for row in rows:
        selected_identity=budget.exact_identity(row)
        bare_identity=budget.exact_identity(budget.undecorated_special(row))
        key=item_cache.digest(bare_identity)
        was_hit=key in before_cache["variants"]
        record=after_cache["variants"].get(key)
        need(type(record) is dict and record.get("identity")==bare_identity,
             "V208_RECEIPT_EXACT_BARE_VARIANT_MISSING")
        need(record.get("static_digest")==item_cache.digest(record.get("static")),
             "V208_RECEIPT_STATIC_DIGEST_INVALID")
        source_kind=record.get("source_kind")
        need(source_kind in ("NATIVE_JSON2_RESOLVED_VARIANT",
                             "USER_REQUESTED_MANUAL_CORRECTION"),
             "V208_RECEIPT_STATIC_SOURCE_INVALID")
        metadata=record.get("metadata") or {}
        native_sha=metadata.get("native_json_sha256")
        native_revision=metadata.get("native_revision")
        artifact=metadata.get("artifact")
        if source_kind=="NATIVE_JSON2_RESOLVED_VARIANT":
            # v046 static identities are season/item/ilevel/slot/options,
            # not the current DPS binary. Preserve original provenance on
            # an exact cache hit, as the existing v212 verifier already does.
            # Both new and reused probe misses must still match the executing
            # revision (and the fresh JSON2 hash checked below).
            need(valid_sha(native_sha) and type(native_revision) is str and
                 re.fullmatch(r"[a-f0-9]{7,40}",native_revision) is not None and
                 type(artifact) is str and bool(artifact),
                 "V208_RECEIPT_NATIVE_JSON2_PROVENANCE_MISSING")
            need(was_hit or native_revision.startswith(revision[:7]),
                 "V208_RECEIPT_NATIVE_JSON2_REVISION_MISMATCH")
        else:
            native_sha=None
            native_revision=None
            artifact=None
        measured=record.get("static",{}).get("secondary")
        need(type(measured) is dict and set(measured)==set(item_cache.STATS)
             and all(type(v) is int and 0<=v<=100000
                     for v in measured.values()),
             "V208_RECEIPT_MEASURED_L_INVALID")
        if was_hit:
            hits+=1
            cache_status="HIT"
        else:
            misses+=1
            cache_status=("MISS_NEW_NATIVE_JSON2" if native_calls
                          else "MISS_REUSED_NATIVE_JSON2")
            need(source_kind=="NATIVE_JSON2_RESOLVED_VARIANT",
                 "V208_RECEIPT_MISS_WITHOUT_NATIVE_JSON2")
        selected.append({
            "selected_identity":selected_identity,
            "selected_identity_sha256":item_cache.digest(selected_identity),
            "bare_identity":bare_identity,
            "bare_identity_sha256":key,
            "cache_status":cache_status,
            "source_kind":source_kind,
            "static_digest":record["static_digest"],
            "measured_L":dict(measured),
            "native_json2":{
                "sha256":native_sha,
                "revision":native_revision,
                "source":artifact,
            },
        })
    new_misses=sum(row["cache_status"]=="MISS_NEW_NATIVE_JSON2"
                    for row in selected)
    need(native_calls==(1 if new_misses else 0) and
         not (native_calls and new_misses!=misses),
         "V208_RECEIPT_NATIVE_CALL_COUNT_MISMATCH")
    need(result.get("cache_reused")==hits,
         "V208_RECEIPT_CACHE_HIT_COUNT_MISMATCH")
    if misses:
        fresh_hash=result.get("native_json2_sha256")
        need(valid_sha(fresh_hash) and all(
            row["native_json2"]["sha256"]==fresh_hash
            for row in selected if row["cache_status"] in (
                "MISS_NEW_NATIVE_JSON2","MISS_REUSED_NATIVE_JSON2")),
            "V208_RECEIPT_FRESH_NATIVE_JSON2_SHA_MISMATCH")
    payload={
        "schema":START_RECEIPT_SCHEMA,
        "status":"VERIFIED",
        "source_catalog":source_catalog_identity(source_catalog_path),
        "simc":{"revision":revision,"binary_sha256":sha_file(binary)},
        "static_cache":{"basename":cache_path.name,
                        "size_bytes":len(cache_raw),"sha256":sha(cache_raw)},
        "selected_special_count":len(selected),
        "selected_specials":selected,
        "cache_summary":{"hits":hits,"misses":misses,
                         "native_calls_this_start":native_calls},
        "native_calls_this_start":native_calls,
        "native_json2_sha256s":sorted({row["native_json2"]["sha256"]
                                       for row in selected
                                       if row["native_json2"]["sha256"]}),
    }
    payload["receipt_sha256"]=sha(canonical(payload))
    return payload

def write_start_receipt(session_folder,receipt):
    need(type(receipt) is dict and receipt.get("schema")==START_RECEIPT_SCHEMA
         and valid_sha(receipt.get("receipt_sha256")),
         "V208_START_RECEIPT_INVALID")
    payload={k:v for k,v in receipt.items() if k!="receipt_sha256"}
    need(receipt["receipt_sha256"]==sha(canonical(payload)),
         "V208_START_RECEIPT_DIGEST_INVALID")
    path=pathlib.Path(session_folder).resolve()/"start-receipts"/(
        "v208-start-"+receipt["receipt_sha256"]+".json")
    path.parent.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(receipt,sort_keys=True,ensure_ascii=False,
                       indent=2,allow_nan=False)+"\n"
    if path.exists():
        need(path.read_text(encoding="utf8")==encoded,
             "V208_START_RECEIPT_CONTENT_DRIFT")
    else:
        fd,temp=tempfile.mkstemp(prefix=".v208-start-",dir=path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf8") as out:
                out.write(encoded);out.flush();os.fsync(out.fileno())
            os.replace(temp,path)
        finally:
            if os.path.exists(temp):os.unlink(temp)
    return {"schema":START_RECEIPT_SCHEMA,
            "receipt_sha256":receipt["receipt_sha256"],
            "path":path.relative_to(pathlib.Path(session_folder).resolve()).as_posix(),
            "native_calls_this_start":receipt["native_calls_this_start"],
            "selected_special_count":receipt["selected_special_count"],
            **({"selected_G_delta":receipt["selected_G_delta"]}
               if "selected_G_delta" in receipt else {}),
            **({"selected_trinket_static":receipt["selected_trinket_static"]}
               if "selected_trinket_static" in receipt else {})}

def _same_generated_lf_or_legacy_crlf(actual,expected_lf):
    """Only these local v208 generated files used the old text-mode writer.

    Accept its exact Windows CRLF serialization without changing old bytes.
    Never apply this to sealed source/receipt or arbitrary profile identities.
    """
    return actual==expected_lf or actual==expected_lf.replace(b"\n",b"\r\n")

def snapshot(root,cache,*,publish_latest=True):
    """Append-only immutable content-addressed snapshots, old session files stable."""
    folder=pathlib.Path(root).resolve().parent/"static-item-caches"
    folder.mkdir(parents=True,exist_ok=True)
    key=sha(canonical(cache))
    name="static-"+key+".json"
    target=folder/name
    existing=target.exists()
    if not existing:
        item_cache.write_atomic(target,cache)
    # One read/validation of the snapshot, whether new or already sealed.
    # Canonical equality keeps the content-addressed filename exact.
    need(target.is_file() and sha(canonical(item_cache.load(target)))==key,
         "EXISTING_STATIC_L_SNAPSHOT_DRIFT" if existing else
         "NEW_STATIC_L_SNAPSHOT_NOT_EQUAL")
    if not publish_latest:return target
    pointer=folder/"latest.json"
    value=(json.dumps({"schema":SCHEMA,"filename":name},sort_keys=True)+"\n").encode("utf8")
    # Advisory only; preserve an exact old Windows pointer and avoid fsync.
    if pointer.is_file() and not pointer.is_symlink():
        try:
            if _same_generated_lf_or_legacy_crlf(pointer.read_bytes(),value):
                return target
        except OSError:
            pass
    fd,temp=tempfile.mkstemp(prefix=".static-L-latest-",dir=folder)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(value);f.flush();os.fsync(f.fileno())
        os.replace(temp,pointer)
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return target

def _missing_rows(cache,rows):
    """Same exact bare identity as v432, deduplicated across equivalent slots."""
    missing={}
    for row in rows:
        bare=budget.undecorated_special(row)
        if budget.get_native_secondary(cache,bare) is None:
            missing.setdefault(item_cache.digest(budget.exact_identity(bare)),bare)
    return list(missing.values())


def _baseline_profile(profile,before):
    """Replace only changed slots with the original representative variants."""
    by_slot={row["slot"]:row for row in before}
    seen=set();out=[]
    for line in profile.splitlines():
        slot=line.split("=",1)[0]
        if slot in by_slot:
            need(slot not in seen,"DUPLICATE_BASELINE_STATIC_SLOT")
            row=by_slot[slot]
            line=selector.equipment_line(slot,row["item_id"],row["ilevel"],
                                         row["options"])
            seen.add(slot)
        out.append(line)
    need(seen==set(by_slot),"BASELINE_STATIC_SLOT_NOT_IN_PROFILE")
    return "\n".join(out)+"\n"


def optional_trinket_records(raw,rows,revision):
    """Keep exact classified trinket rows; missing/unclassified is unknown.

    Optional evidence cannot invalidate a successful mandatory G/L query.
    Never infer a zero vector from an absent gear row or unknown stat field.
    """
    if not rows:
        return []
    try:
        gear=json.loads(raw)["sim"]["players"][0]["gear"]
    except (ValueError,TypeError,KeyError,IndexError):
        return []
    found={}
    for row in rows:
        try:
            observed=gear[row["slot"]]
            if (type(observed) is not dict or
                observed.get("unknown",0)!=0 or
                not any(k in observed for k in (*item_cache.STATS,*item_cache.PRIMARY))):
                continue
            record=selected_records(raw,[row],revision)[0]
            key=item_cache.digest(record["identity"])
            if key in found and found[key]["static_digest"]!=record["static_digest"]:
                return []
            found[key]=record
        except (ValueError,TypeError,KeyError,IndexError):
            continue
    return list(found.values())


def _native_batch(root,binary,revision,timeout,profile,source_rows,missing,*,
                  optional_trinkets=(),optional_outcome=None):
    """Existing exact v208 physical query, one batch for all missing slots."""
    if not missing and not optional_trinkets:
        return [],0,None
    ident={"schema":SCHEMA,
           "source_profile_sha256":sha(profile.encode("utf8")),
           "binary_sha256":sha_file(binary),"revision":revision,
           "missing":[budget.exact_identity(r) for r in missing]}
    if not missing:
        # Full physical profile already binds both selected variants. Do not
        # re-run merely because one of two missing records was recovered.
        ident["optional_trinket_probe"]=True
    probe_dir=root.parent/"static-item-probes"/sha(canonical(ident))[:24]
    probe_dir.mkdir(parents=True,exist_ok=True)
    case=probe_dir/"native.json"
    native_input=physical_input(profile,case,source_rows,missing).encode("utf8")
    source_file=probe_dir/"physical.simc"
    if source_file.is_file():
        # Old Windows text-mode writes changed LF to CRLF. Require either
        # exact generated representation, not arbitrary newline stripping.
        need(_same_generated_lf_or_legacy_crlf(source_file.read_bytes(),native_input),
             "EXISTING_STATIC_INPUT_BYTES_DRIFT")
    else:source_file.write_bytes(native_input)
    calls=0
    def optional_failure(code,returncode=None):
        optional_outcome["diagnostic"]=code
        if returncode is not None:
            optional_outcome["returncode"]=returncode
        # Preserve failed partial output for diagnosis, but never admit it
        # as a completed physical JSON on the next Start.
        if case.is_file():
            failed=case.with_name("native.failed-"+sha_file(case)+".json")
            os.replace(case,failed)
        return [],1,None
    if not case.is_file():
        # One physical Native resolves every missing special in the SAME
        # current user equipment, rather than 1 run per item or spec.
        with (probe_dir/"native.log").open("ab") as log:
            log.write(b"\n=== V208 ONE SELECTED USER STATIC NATIVE ===\n")
            try:
                completed=subprocess.run([str(binary),str(source_file)],
                       cwd=probe_dir,stdin=subprocess.DEVNULL,
                       stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
            except subprocess.TimeoutExpired as exc:
                if not missing and optional_outcome is not None:
                    return optional_failure("ONE_NATIVE_STATIC_L_TIMEOUT")
                raise StaticLBlocked("ONE_NATIVE_STATIC_L_TIMEOUT") from exc
        calls=1
        if not missing and optional_outcome is not None and (
                completed.returncode!=0 or not case.is_file()):
            return optional_failure("ONE_NATIVE_STATIC_L_SIMC_FAILED",completed.returncode)
        need(completed.returncode==0 and case.is_file(),
             "ONE_NATIVE_STATIC_L_SIMC_FAILED")
    raw=case.read_bytes()
    if not missing and optional_outcome is not None and not 0<len(raw)<=item_cache.MAX_NATIVE_BYTES:
        optional_outcome["diagnostic"]="ONE_NATIVE_STATIC_L_JSON_SIZE"
        return [],calls,None
    need(0<len(raw)<=item_cache.MAX_NATIVE_BYTES,
         "ONE_NATIVE_STATIC_L_JSON_SIZE")
    records=selected_records(raw,missing,revision) if missing else []
    records.extend(optional_trinket_records(raw,optional_trinkets,revision))
    return records,calls,sha(raw)

def hydrate_plain_trinkets(user,root,binary,revision,existing=None,*,
                           environment_result,season_controls=None,timeout=MAX_SECONDS):
    """Installed plain user Start: same physical source and immutable cache.

    No selected G/L contract or L receipt is invented. This is optional
    static item attribution, not an effect or optimization gate.
    """
    root=pathlib.Path(root).expanduser().resolve()
    binary=pathlib.Path(binary).expanduser().resolve()
    need(type(user) is dict and not user.get("special_items") and
         not user.get("embellishments") and environment_result is not None,
         "PLAIN_TRINKET_HYDRATION_SCOPE")
    need(binary.is_file() and type(revision) is str and len(revision)>=7,
         "PLAIN_TRINKET_NATIVE_IDENTITY_REQUIRED")
    need(type(timeout) is int and 1<=timeout<=MAX_SECONDS,"STATIC_NATIVE_TIMEOUT_BOUND")
    staged=bootstrap.preview_from_environment_build(
        user,root.parent/"static-item-prebudget-no-write",binary,revision,
        environment_result=environment_result,season_controls=season_controls,
        plain_trinket_probe_only=True)
    need(staged.get("schema")=="v208_exact_current_special_static_source_v1"
         and staged.get("native_calls")==0 and not staged.get("special_rows"),
         "PLAIN_TRINKET_PHYSICAL_SOURCE_REQUIRED")
    rows=staged.get("trinket_rows")
    need(type(rows) is list and len(rows)==2 and
         {r["slot"] for r in rows}=={"trinket1","trinket2"},
         "PLAIN_TRINKET_SOURCE_SLOT_DRIFT")
    existing,initial=source_cache(root,existing,with_cache=True)
    ordinary=item_cache.without_environment_G_records(initial)
    if ordinary is not initial:
        initial=ordinary;existing=snapshot(root,ordinary,publish_latest=False)
    missing=[r for r in rows if budget.get_native_secondary(initial,r) is None]
    outcome={}
    records,calls,digest=_native_batch(root,binary,revision,timeout,staged["profile"],
                        [],[],optional_trinkets=missing,optional_outcome=outcome)
    merged=initial
    if records:
        merged=dict(initial)
        item_cache.merge_native(merged,records)
    # No speculative zero record, and no new snapshot for an empty miss.
    path=snapshot(root,merged) if merged is not initial else existing
    unknown=[r["slot"] for r in rows if budget.get_native_secondary(merged,r) is None]
    return {"static_cache_path":str(path) if path is not None else None,
            "native_new_calls":0,"cache_reused":0,
            "selected_trinket_static":{"native_calls_this_start":calls,
                "reused_required_physical_query":False,
                "initial_missing_slots":[r["slot"] for r in missing],
                "unknown_slots":unknown,
                "observed_slots":[r["slot"] for r in rows if r["slot"] not in unknown],
                **({"native_json2_sha256":digest} if digest is not None else {}),
                **outcome}}


def hydrate(user,root,binary,revision,existing=None,*,timeout=MAX_SECONDS,
            source_catalog_path=None,environment_result=None,
            season_controls=None,discover_existing=False,detail_timing=None,
            _preparation_item_metadata=None):
    """Return snapshot path and Native count; NEVER mutate earlier cache bytes.

    Optional detail_timing only marks existing boundaries, not identities or requests.
    """
    root=pathlib.Path(root).expanduser().resolve()
    binary=pathlib.Path(binary).expanduser().resolve()
    need(type(user) is dict and
         (bool(user.get("special_items")) or
          (environment_result is not None and bool(user.get("embellishments")))),
         "EXPLICIT_SELECTED_SPECIAL_REQUIRED")
    need(binary.is_file(),"SIMC_BINARY_NOT_PRESENT")
    need(type(revision) is str and len(revision)>=7,"SIMC_REVISION_REQUIRED")
    need(type(timeout) is int and 1<=timeout<=MAX_SECONDS,"STATIC_NATIVE_TIMEOUT_BOUND")
    if detail_timing is not None:detail_timing("PREP_STATIC_PROFILE")
    if environment_result is None:
        staged=bootstrap.build(user,root.parent/"static-item-prebudget-no-write",
                               binary,revision,static_special_probe_only=True,
                               current_season_product=True,
                               source_catalog_path=source_catalog_path)
    else:
        staged=bootstrap.preview_from_environment_build(
            user,root.parent/"static-item-prebudget-no-write",binary,revision,
            environment_result=environment_result,season_controls=season_controls,
            static_special_probe_only=True,
            **({"_preparation_item_metadata":_preparation_item_metadata}
               if _preparation_item_metadata is not None else {}),
            **({"_prepare_timing":lambda name:detail_timing("STATIC_"+name)}
               if detail_timing is not None else {}))
    if detail_timing is not None:detail_timing("PREP_STATIC_CACHE")
    if existing is None and discover_existing:
        existing,initial=source_cache(root,None,with_cache=True)
    else:
        initial=item_cache.load(pathlib.Path(existing)) if existing else item_cache.empty_cache()
    ordinary=item_cache.without_environment_G_records(initial)
    if ordinary is not initial:
        initial=ordinary;existing=snapshot(root,ordinary,publish_latest=False)
    special_missing=missing_specials(initial,staged)
    specials=staged["special_rows"]
    delta=staged.get("changed_G_rows")
    # Crafted-only is a verified fresh G-delta query, not a special L
    # query. A legacy or incomplete preview must not enter this route.
    if not user.get("special_items"):
        need(not specials and type(delta) is dict,
             "SELECTED_CRAFTED_G_DELTA_SOURCE_REQUIRED")
    before=[];after=[]
    if delta is not None:
        need(type(delta) is dict and set(delta)=={"before","after"} and
             type(delta["before"]) is list and type(delta["after"]) is list,
             "SELECTED_G_CHANGED_ROWS_INVALID")
        before,after=delta["before"],delta["after"]
        need(len(before)==len(after) and
             len({row["slot"] for row in before})==len(before) and
             {row["slot"] for row in before}=={row["slot"] for row in after},
             "SELECTED_G_CHANGED_SLOT_MISMATCH")
    # Manual T skips automatic G before/after reconciliation, not the
    # exact selected physical P needed by joint static allocation. Keep
    # legacy manual fixed sessions unchanged. Both locked and auto crafts
    # use the same final-slot cache/batch, even if the bare G delta is empty.
    manual=(environment_result is not None and delta is not None and
            type(user.get("target",{}).get("final_T")) is int)
    joint_manual=manual and bootstrap.entry.JOINT_FIELD in user
    joint_rows=staged.get("joint_manual_craft_rows")
    if joint_manual:
        chosen={r["slot"]:r["item_id"] for r in user["embellishments"]}
        need(type(joint_rows) is list and len(joint_rows)==len(chosen) and
             {r["slot"]:r["item_id"] for r in joint_rows}==chosen,
             "JOINT_MANUAL_CRAFT_SOURCE_SCOPE_DRIFT")
    else:
        need(joint_rows is None,"JOINT_MANUAL_CRAFT_SOURCE_UNEXPECTED")
    final_by_slot={row["slot"]:row for row in specials}
    for row in (joint_rows if joint_manual else () if manual else after):
        prior=final_by_slot.get(row["slot"])
        need(prior is None or prior==row,"SELECTED_G_FINAL_SPECIAL_DRIFT")
        final_by_slot[row["slot"]]=row
    final_rows=list(final_by_slot.values())
    trinkets=staged.get("trinket_rows",[])
    need(not trinkets or (len(trinkets)==2 and
         {r["slot"] for r in trinkets}=={"trinket1","trinket2"}),
         "SELECTED_TRINKET_SOURCE_SLOT_DRIFT")
    def missing_trinkets(cache):
        return [r for r in trinkets if budget.get_native_secondary(cache,r) is None]
    initial_trinket_misses=missing_trinkets(initial)
    optional_outcome={}
    if detail_timing is not None:detail_timing("PREP_STATIC_MEASUREMENT")
    measured_oil_calls=0
    if "selected_oil_measurement_request" in staged:
        _,measured_oil_calls=bootstrap.resolve_selected_oil_measurements(
            staged["selected_oil_measurement_request"],binary,revision,cache_only=False)
    final_missing=_missing_rows(initial,final_rows)
    merged=initial
    final_calls=before_calls=0
    final_hash=before_hash=None
    if final_missing:
        records,final_calls,final_hash=_native_batch(
            root,binary,revision,timeout,staged["profile"],final_rows,final_missing,
            **({"optional_trinkets":initial_trinket_misses} if initial_trinket_misses else {}))
        # v046 merge_native builds a new variants mapping and replaces
        # only that top-level field. Existing nested records remain read-only.
        merged=dict(initial)
        item_cache.merge_native(merged,records)
    # Final first: a shared bare variant can satisfy a previous slot without
    # another call. Query the original representative only on actual misses.
    before_missing=_missing_rows(merged,[] if manual else before)
    imported=[]
    # A partial hit cannot eliminate one batch. Preserve useful trinket work.
    if before_missing and environment_result is not None and not missing_trinkets(merged):
        from v277_zero_history_native_G_stage import reuse_installed_plain_records
        imported=reuse_installed_plain_records(sessions_root=root,
            environment_result=environment_result,
            identities=[budget.exact_identity(row) for row in before_missing])
        if imported:before_missing=[]
    if before_missing:
        baseline=_baseline_profile(staged["profile"],before)
        records,before_calls,before_hash=_native_batch(
            root,binary,revision,timeout,baseline,before,before_missing,
            **({"optional_trinkets":missing_trinkets(merged)} if missing_trinkets(merged) else {}))
        if merged is initial:merged=dict(initial)
        item_cache.merge_native(merged,records)
    trinket_only_calls=0
    if not final_missing and not before_missing and initial_trinket_misses:
        # No required physical query was needed. Both optional records share
        # one bounded physical probe, without stripping unrelated gear.
        records,trinket_only_calls,_=_native_batch(
            root,binary,revision,timeout,staged["profile"],[],[],
            optional_trinkets=initial_trinket_misses,optional_outcome=optional_outcome)
        if records:
            merged=dict(initial)
            item_cache.merge_native(merged,records)
    if detail_timing is not None:detail_timing("PREP_STATIC_SNAPSHOT")
    if merged is initial and existing is not None:
        target=pathlib.Path(existing).resolve()
    else:
        # An unchanged crafted-only profile can legitimately have no
        # changed bare variants. Seal the empty cache for v432 replay;
        # no Native and no fabricated L. Keep legacy no-cache guard.
        need(merged is not initial or (not specials and delta is not None),
             "NATIVE_L_CACHE_HIT_PATH_REQUIRED")
        target=snapshot(root,merged)
    if imported:
        # Ordinary measured entries are globally reusable; imported source
        # rows remain in the selected session's immutable snapshot only.
        merged=dict(merged)
        item_cache.merge_native(merged,imported)
        target=snapshot(root,merged,publish_latest=False)
    # Preserve the existing L receipt's 0/1 count and selected-only hash.
    # Extra G-delta queries are explicitly accounted for, not called L/DPS.
    L_calls=final_calls if special_missing else 0
    result={"static_cache_path":str(target),"native_new_calls":L_calls,
            "cache_reused":len(specials)-len(special_missing),
            "source":("EXACT_STATIC_CACHE_REUSED" if merged is initial else
                      "EXACT_SIMC_NATIVE_L_RESOLVED_WITHOUT_USER_CACHE")}
    if special_missing:
        result.update(native_json2_sha256=final_hash,
                      observed_selected_variants=len({
                          item_cache.digest(budget.exact_identity(row))
                          for row in special_missing}))
    if detail_timing is not None:detail_timing("PREP_STATIC_RECEIPT")
    receipt=build_start_receipt(
        staged,initial,merged,result,target,binary,revision,source_catalog_path)
    if delta is not None:
        if imported:
            result["environment_G_baseline_variants_reused"]=len(imported)
        result["selected_G_delta_native_calls"]=before_calls+final_calls-L_calls
        result["selected_static_native_calls"]=before_calls+final_calls
        receipt["selected_G_delta"]={
            "native_calls_this_start":result["selected_G_delta_native_calls"],
            "total_static_native_calls_this_start":result["selected_static_native_calls"],
            "changed_slots":sorted(row["slot"] for row in before),
            "native_json2_sha256s":sorted({x for x in (final_hash,before_hash) if x})}
        receipt["receipt_sha256"]=sha(canonical({
            k:v for k,v in receipt.items() if k!="receipt_sha256"}))
    if trinkets:
        remaining=missing_trinkets(merged)
        trinket_receipt={
            "native_calls_this_start":trinket_only_calls,
            "reused_required_physical_query":bool(initial_trinket_misses and
                                                   (final_missing or before_missing)),
            "initial_missing_slots":[r["slot"] for r in initial_trinket_misses],
            "unknown_slots":[r["slot"] for r in remaining],
            "observed_slots":[r["slot"] for r in trinkets if r not in remaining],
            **optional_outcome}
        result["selected_trinket_static"]=trinket_receipt
        if "selected_static_native_calls" in result:
            result["selected_static_native_calls"]+=trinket_only_calls
            receipt["selected_G_delta"]["total_static_native_calls_this_start"]+=trinket_only_calls
        receipt["selected_trinket_static"]=trinket_receipt
        receipt["receipt_sha256"]=sha(canonical({
            k:v for k,v in receipt.items() if k!="receipt_sha256"}))
    if "selected_oil_measurement_request" in staged:
        result["selected_oil_native_calls"]=measured_oil_calls
        receipt["selected_oil_native_calls"]=measured_oil_calls
        receipt["receipt_sha256"]=sha(canonical({
            k:v for k,v in receipt.items() if k!="receipt_sha256"}))
    result["start_receipt"]=receipt
    return result
