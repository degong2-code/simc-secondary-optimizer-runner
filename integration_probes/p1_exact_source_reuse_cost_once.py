"""One-shot actual raw-source acquisition cost diagnostic; no product admission."""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import statistics
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import v229_simc_only_source_seed as source

OLD_REV = "04e8e41dba7876cf9853224bf74fb7f7c60a8cab"
NEW_REV = "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
OLD_BUILD = b"12.1.7.71319"
NEW_BUILD = b"12.1.7.71423"
NAME = source.OPTIONAL_ITEM_FILE
OLD_SHA = "8cf0753146625ff7733e9849ee2cbfb83736e0aa"
NEW_SHA = "9465a910895a54280bd776606b027bd0e12b6f56"


def need(ok, code):
    if not ok:
        raise ValueError(code)


def reconstruct(raw):
    """Trial bounded comment substitution, never an admission or a parser."""
    need(len(OLD_BUILD) == len(NEW_BUILD), "TRIAL_BUILD_WIDTH")
    positions = []
    pos = 0
    while True:
        i = raw.find(OLD_BUILD, pos)
        if i < 0:
            break
        pos = i + len(OLD_BUILD)
        start = raw.rfind(b"\n", 0, i) + 1
        if i-start > 512:
            continue
        prefix = raw[start:i]
        if (prefix.startswith(b"//") and b"\r" not in prefix and
                prefix.endswith((b" wow build ", b" wow build level ")) and
                raw[pos:pos+1] in (b"", b"\n", b"\r")):
            positions.append(i)
    need(0 < len(positions) <= 32, "TRIAL_BUILD_COMMENT_COUNT")
    out = bytearray(raw)
    for i in positions:
        out[i:i+len(OLD_BUILD)] = NEW_BUILD
    return out, len(positions)


def wago_probe(build, method):
    # Small season table only. No full DB2 snapshots or credentials.
    url = "https://wago.tools/db2/JournalTierXInstance/csv?" + urlencode(
        {"build": build, "locale": "enUS"})
    row = {"build": build, "method": method}
    t = time.perf_counter()
    try:
        req = Request(url, method=method, headers={
            "User-Agent": "SIMC-Secondary-source-cost-research/1.0",
            "Accept": "text/csv"})
        with urlopen(req, timeout=12) as response:
            row.update(status=response.status,
                content_type=response.headers.get("Content-Type"),
                content_length=response.headers.get("Content-Length"),
                etag=response.headers.get("ETag"),
                last_modified=response.headers.get("Last-Modified"))
            if method == "GET":
                raw = response.read(1_000_001)
                row["body_bytes_observed"] = len(raw)
                if len(raw) <= 1_000_000 and response.status == 200:
                    row["sha256"] = hashlib.sha256(raw).hexdigest()
                    row["csv_candidate"] = (
                        "csv" in (row["content_type"] or "").lower()
                        and b"," in raw.split(b"\n", 1)[0])
    except HTTPError as exc:
        row.update(status=exc.code, error="HTTP_ERROR")
    except (OSError, ValueError) as exc:
        row["error"] = type(exc).__name__
    row["elapsed_seconds"] = time.perf_counter()-t
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=pathlib.Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"status": "PENDING", "native_calls": 0, "environment_builds": 0,
              "source_scope": NAME, "old_revision": OLD_REV,
              "new_revision": NEW_REV, "local_timing_reps": 5,
              "production_integration": False}
    try:
        calls = [0]
        def transport(request, timeout):
            calls[0] += 1
            return urlopen(request, timeout=timeout)
        t = time.perf_counter()
        old_meta = source.discover_generated_tree(
            OLD_REV, transport=transport)[NAME]
        new_meta = source.discover_generated_tree(
            NEW_REV, transport=transport)[NAME]
        report["tree_seconds_both"] = time.perf_counter()-t
        need(old_meta["sha"] == OLD_SHA and new_meta["sha"] == NEW_SHA,
             "TRIAL_TREE_IDENTITY_DRIFT")
        need(old_meta["size"] == new_meta["size"] == 26_570_931,
             "TRIAL_TREE_SIZE_DRIFT")
        report["old_meta"], report["new_meta"] = old_meta, new_meta
        def fetch(revision, meta):
            before = calls[0]
            t = time.perf_counter()
            raw = source.fetch_generated_blob(
                revision=revision, name=NAME, expected_sha=meta["sha"],
                expected_size=meta["size"], transport=transport)
            elapsed = time.perf_counter()-t
            need(len(raw) == meta["size"] and source.git_blob(raw) == meta["sha"],
                 "TRIAL_UPSTREAM_BLOB_DRIFT")
            return raw, elapsed, calls[0]-before
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            old_path, out_path = root/"old.inc", root/"new.inc"
            old, old_seconds, old_calls = fetch(OLD_REV, old_meta)
            old_digest = source.digest(old)
            need(source.ITEM_HEAD.search(old).group(1) == OLD_BUILD,
                 "TRIAL_OLD_BUILD_HEADER")
            old_path.write_bytes(old)
            del old
            report["old_fixture_fetch_seconds"] = old_seconds
            report["old_fixture_fetch_calls"] = old_calls
            report["old_sha256"] = old_digest
            times = []
            for _ in range(5):
                t0 = time.perf_counter()
                raw = source.bounded_read(old_path, source.MAX_ITEM_FILE)
                t1 = time.perf_counter()
                need(source.git_blob(raw) == OLD_SHA and
                     source.digest(raw) == old_digest, "TRIAL_OLD_LOCAL_DRIFT")
                t2 = time.perf_counter()
                candidate, count = reconstruct(raw)
                t3 = time.perf_counter()
                need(len(candidate) == new_meta["size"] and
                     source.git_blob(candidate) == NEW_SHA,
                     "TRIAL_RECONSTRUCTED_TARGET_DRIFT")
                need(source.ITEM_HEAD.search(candidate).group(1) == NEW_BUILD,
                     "TRIAL_TARGET_BUILD_HEADER")
                new_digest = source.digest(candidate)
                t4 = time.perf_counter()
                out_path.write_bytes(candidate)
                t5 = time.perf_counter()
                times.append({"read": t1-t0, "old_verify": t2-t1,
                    "transform": t3-t2, "new_verify": t4-t3,
                    "write": t5-t4, "total": t5-t0})
                del raw, candidate
            report["reconstructed_sha256"] = new_digest
            report["replaced_comments"] = count
            report["local_reconstruction_seconds"] = times
            report["local_median_seconds"] = {
                k: statistics.median(row[k] for row in times) for k in times[0]}
            # One contemporaneous target download, not repeated benchmark
            # traffic. It provides exact bytes and one real transport cost.
            t0 = time.perf_counter()
            current, download_seconds, current_calls = fetch(NEW_REV, new_meta)
            need(source.digest(current) == new_digest and
                 current == out_path.read_bytes(), "TRIAL_BYTE_EQUALITY_DRIFT")
            out_path.write_bytes(current)
            report["new_download_seconds"] = download_seconds
            report["new_fetch_verify_compare_write_seconds"] = time.perf_counter()-t0
            report["new_download_calls"] = current_calls
            report["exact_bytes_equal"] = True
            report["potential_payload_avoided_bytes"] = len(current)
        report["simc_http_calls"] = calls[0]
        report["status"] = "PASS_EXACT_SOURCE_COST_DIAGNOSTIC"
    except Exception as exc:
        report["status"] = "SOURCE_COST_DIAGNOSTIC_BLOCKED"
        report["error"] = type(exc).__name__ + ":" + str(exc)[:180]
    # Optional metadata/one small table only; never grants cross-build reuse.
    report["wago_observations"] = [
        wago_probe(build.decode("ascii"), method)
        for build in (OLD_BUILD, NEW_BUILD) for method in ("HEAD", "GET")]
    (args.out/"receipt.json").write_text(
        json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf8")
    print("SOURCE_DELTA_COST_SUMMARY", json.dumps(report, sort_keys=True))
    if report["status"] != "PASS_EXACT_SOURCE_COST_DIAGNOSTIC":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
