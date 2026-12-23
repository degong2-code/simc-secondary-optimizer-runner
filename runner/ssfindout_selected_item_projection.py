"""Read-only candidate: reuse the installed v232 full structural observation.
The original v230 remains the exact selected-field parser and fallback.
No persistent cache, stage construction, Native call or new source authority.
"""
import io
import json
import pathlib
import re

import v230_simc_item_metadata as metadata
import v229_simc_only_source_seed as seed
import v216_environment_build_coordinator as owner

_PREFIX = re.compile(rb'^\s*\{\s*"(?:[^"\\]|\\.)*"\s*,\s*(0[xX][0-9a-fA-F]+|[0-9]+)\s*,')


class ProjectionMiss(ValueError):
    pass


def _check(ok):
    if not ok:
        raise ProjectionMiss("SELECTED_ITEM_PROJECTION_NOT_ELIGIBLE")


def _within(root, supplied):
    """Only actual stage-root files; no alternate path or symlink traversal."""
    p = pathlib.Path(supplied)
    _check(p.is_absolute() and p.is_relative_to(root) and
           p.resolve() == p and p.is_file() and not p.is_symlink())
    return p


def _project(raw, build, ids, raw_sha):
    """Full structure already verified by the exact v232 producer.
    Locate all requested rows, including duplicates; parse them with v230.
    Any unfamiliar row or declaration uses the original full scan instead.
    """
    _check(type(ids) is list and 0 < len(ids) <= metadata.MAX_REQUEST_IDS and
           all(type(i) is int and 0 < i < 10**10 for i in ids) and
           len(set(ids)) == len(ids))
    wanted = set(ids)
    prefix = bytearray()
    selected = []
    first = None
    chunks = total = declared = seen = 0
    inside = False
    for line in io.BytesIO(raw):
        if inside:
            if line.strip() == b"} };":
                _check(seen == declared)
                inside = False
                continue
            m = _PREFIX.match(line)
            _check(m is not None)
            token = m.group(1)
            ident = int(token, 16 if token.lower().startswith(b"0x") else 10)
            seen += 1
            total += 1
            if first is None:
                first = line
            if ident in wanted:
                selected.append(line)
                _check(len(selected) <= metadata.MAX_REQUEST_IDS)
            continue
        text = line.decode("utf8").rstrip("\r\n")
        if (m := metadata.CHUNK_HEAD.fullmatch(text)):
            declared = int(m.group(1))
            _check(int(m.group(2)) == chunks and 0 < declared <= 16384)
            chunks += 1
            seen = 0
            inside = True
            continue
        if chunks == 0:
            prefix.extend(line)
        else:
            _check(not metadata.STATS_HEAD.fullmatch(text) and
                   not metadata.BUILD_HEADER.fullmatch(text))
    _check(chunks and total and not inside)
    chosen = selected or [first]  # v230 requires a nonempty generated chunk.
    prefix.extend(f"static const std::array<dbc_item_data_t, {len(chosen)}> __projection_data_chunk0{{{{\n".encode())
    prefix.extend(b"".join(chosen))
    prefix.extend(b"} };\n")
    result = metadata.parse_exact(bytes(prefix), build=build,
                                  item_ids=ids, allow_missing=True)
    return {**result, "source_sha256": raw_sha, "source_bytes": len(raw),
            "full_generated_item_rows_scanned": total}


# These two producer formulas are themselves inputs of the installed v232
# receipt. Never edit them merely to optimize this read-only replay.
# A changed formula must use its current original producer, not this mirror.
_PHYSICAL_CONTRACT_FORMULAS = (
    ("_physical_G_stage_code_sha256",
     "1e0e71aa349b5d835a27ae2fb3be2277a8e73f6fe3839fc45ae21ac77a816f4c"),
    ("_one_spec_representative_stage_contract",
     "8eb906f4a491b465c1989d3608f4ffdc94f7ead11d4777fde46696bdeb1d5dbc"),
)


def _physical_read_contract(*, root, build, request, gear_bytes,
                            tier_bytes, source_receipt_bytes, item_data):
    """Read-only v232 contract replay: exact current inputs and import graph."""
    import hashlib
    import inspect
    from ssfindout_code_fingerprint import module_dependency_fingerprint
    from v218_v098_profile_stage_adapter import _profile_import_memo

    def original():
        return owner._one_spec_representative_stage_contract(
            root=root, build=build, request=request, gear_bytes=gear_bytes,
            tier_bytes=tier_bytes, source_receipt_bytes=source_receipt_bytes,
            item_data=item_data)

    try:
        if any(owner.digest(inspect.getsource(getattr(owner, name)).encode("utf8")) != sha
               for name, sha in _PHYSICAL_CONTRACT_FORMULAS):
            return original()
    except (OSError, TypeError, AttributeError):
        return original()

    # Keep the original independent read of the item data. In particular,
    # never substitute the caller's already observed raw SHA or receipt input.
    owner.need(item_data.is_file() and not item_data.is_symlink(),
               "V216_ONE_SPEC_ITEM_DATA_MISSING_OR_UNSAFE")
    with item_data.open("rb") as stream:
        item_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    key = owner.digest(owner.canonical({"game_build": build,
        "request": request}).encode("utf8"))[:16]
    modules = [owner.tier_simc_bridge, owner.tier_simc_bridge.simc_tier,
        owner.simc_source, owner.simc_representative, owner.simc_representative.metadata,
        owner.simc_representative.chooser, owner.product_gear_db, owner.stage_engine,
        owner.season_budget_contract]
    owners = [owner.EnvironmentBuildBlocked, owner.need, owner.canonical, owner.digest,
        owner._immutable_G_derived_stage_contract, owner._physical_G_stage_code_sha256,
        owner._one_spec_representative_stage_contract, owner._one_spec_ordinary_simc_stage]
    imported = module_dependency_fingerprint(
        [pathlib.Path(module.__file__) for module in modules],
        parsed_imports=_profile_import_memo(pathlib.Path(owner.__file__).resolve().parent))
    code_sha = owner.digest(owner.canonical({
        "schema": "physical_G_stage_code_identity_v1",
        "owner_functions": {fn.__name__: owner.digest(inspect.getsource(fn).encode("utf8"))
                            for fn in owners},
        "imported_modules_sha256": imported["sha256"]}).encode("utf8"))
    return owner._immutable_G_derived_stage_contract(root, {
        "stage_id": "fresh-one-spec-generic-G-representative-" + key,
        "stage_version": "v251-v232-generic-G-physical-v1",
        "inputs": {"game_build": build, "request": request,
                   "gear_sha256": owner.digest(gear_bytes),
                   "tier_sha256": owner.digest(tier_bytes),
                   "seed_receipt_sha256": owner.digest(source_receipt_bytes),
                   "simc_item_data_sha256": item_sha, "code_sha256": code_sha},
        "outputs": {"candidate": "source/v265_one_spec_generic_G_representative_" + key + ".json"}})


def try_read(*, directory, item_ids, environment_result, stage_root,
             installed_scope, verified_stage_anchor, build, revision):
    """Return None on ineligibility. Caller owns authoritative fallback.
    verified_stage_anchor comes only from the independently verified v212
    document in v096, never from this replay's candidate or its self-hash.
    """
    try:
        ref = environment_result["fresh_one_spec_simc_representative"]
        stage = ref["source_stage"]
        _check(type(verified_stage_anchor) is str and
               re.fullmatch(r"[a-f0-9]{64}", verified_stage_anchor) and
               installed_scope["v232_stage_receipt_sha256"] == verified_stage_anchor ==
               stage["receipt_sha256"] and installed_scope["game_build"] == build and
               installed_scope["simc_revision"] == revision)
        root = pathlib.Path(stage_root).resolve(strict=True)
        directory = pathlib.Path(directory)
        _check(directory == root / "source" / "v256_full_pinned_simc" and
               directory.resolve(strict=True) == directory and directory.is_dir())
        candidate_path = _within(root, ref["candidate_path"])
        gear = _within(root, environment_result["fresh_ordinary_gear"]["candidate_path"])
        tier = _within(root, environment_result["fresh_tier_simc_candidate_bridge"]["candidate_path"])
        sid = stage["stage_id"]
        _check(re.fullmatch(r"fresh-one-spec-generic-G-representative-[a-f0-9]{16}(?:-g[a-f0-9]{20})?", sid))
        relative = candidate_path.relative_to(root).as_posix()
        paths, receipt_path = owner.stage_engine._safe_paths(root, sid, {"candidate": relative})
        stamp = owner.stage_engine._read_receipt(receipt_path)
        _check(stamp["status"] == "COMPLETE" and stamp["receipt_sha256"] == verified_stage_anchor and
               stamp["stage_version"] == "v251-v232-generic-G-physical-v1" and
               stamp["stage_id"] == sid and stamp["output_paths"] == {"candidate": relative})
        # Cheap checks precede raw rehash and expensive current code fingerprint.
        data = seed.bounded_read(paths["candidate"][1], 12_000_000)
        _check(stamp["outputs"]["candidate"] == {
            "path": relative, "size": len(data), "sha256": seed.digest(data)})
        rep = json.loads(data)
        _check(rep["schema"] == owner.simc_representative.SCHEMA and
               rep["status"] == "SIMC_SOURCE_PHYSICAL_CANDIDATE_NOT_ACTUAL_SEASON_PROOF" and
               rep["game_build"] == build and rep["simc_revision"] == revision and
               rep["G"] is None and rep["environment_ready"] is False and
               rep["receipt_sha256"] == seed.digest(seed.canonical({
                   k:v for k,v in rep.items() if k!="receipt_sha256"}).encode("utf8")))
        receipt_raw = seed.bounded_read(directory/seed.RECEIPT, 2_000_000)
        receipt = json.loads(receipt_raw)
        _check(receipt["schema"] == seed.SCHEMA and receipt["provenance_tree_blob_authenticated"] is True and
               receipt["environment_ready"] is False and receipt["G"] is None and
               receipt["simc_generated_build"] == build and receipt["simc_revision"] == revision and
               receipt["receipt_sha256"] == rep["source_seed_receipt_sha256"] ==
               seed.digest(seed.canonical({k:v for k,v in receipt.items() if k!="receipt_sha256"}).encode("utf8")))
        meta = receipt["source_files"]["item_data.inc"]
        raw = seed.bounded_read(directory/"item_data.inc", seed.MAX_ITEM_FILE)
        raw_sha = seed.digest(raw)
        _check(raw_sha == meta["sha256"] == rep["item_data_sha256"] and
               seed.git_blob(raw) == meta["git_blob_sha1"])
        req = {"class":rep["character"]["class"], "spec":rep["character"]["spec"],
               "target_ilevel":rep["target_ilevel"]}
        contract = _physical_read_contract(
            root=root, build=build, request=req, gear_bytes=seed.bounded_read(gear, 12_000_000),
            tier_bytes=seed.bounded_read(tier, 12_000_000), source_receipt_bytes=receipt_raw,
            item_data=directory/"item_data.inc")
        _check(contract["stage_id"] == sid and contract["outputs"] == {"candidate":relative} and
               contract["inputs"]["simc_item_data_sha256"] == raw_sha)
        proof = owner.stage_engine.verify_stage(root=root, **contract)
        _check(proof["receipt_sha256"] == verified_stage_anchor)
        result = _project(raw, build, item_ids, raw_sha)
        return {**result, "source_receipt_sha256":receipt["receipt_sha256"], "simc_revision":revision}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError):
        return None
