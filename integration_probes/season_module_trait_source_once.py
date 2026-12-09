"""Development-only exact-build trait-graph observations, not a module admission rule.

Reuse the existing same-build sealed source owner; anchor a research scope to
actual observed profile entry IDs, never a fixed tree, row, or content name.
The output retains raw conditions/edges/costs without inventing game legality.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import pathlib
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# Names/columns are the actual trait DB2 schema for this research adapter,
# not a universal representation of seasonal content.
COLUMNS = {
    "TraitNodeXTraitNodeEntry": ("ID", "TraitNodeID", "TraitNodeEntryID", "Index"),
    "TraitNode": ("ID", "TraitTreeID", "Type", "PosX", "PosY", "Flags"),
    "TraitTree": ("ID", "TraitSystemID", "PlayerConditionID"),
    "TraitNodeEntry": ("ID", "TraitDefinitionID", "MaxRanks", "NodeEntryType"),
    "TraitDefinition": ("ID", "SpellID"),
    "TraitEdge": ("ID", "LeftTraitNodeID", "RightTraitNodeID", "Type"),
    "TraitNodeGroup": ("ID", "TraitTreeID", "Flags"),
    "TraitNodeGroupXTraitNode": ("ID", "TraitNodeGroupID", "TraitNodeID"),
    "TraitCond": ("ID", "TraitTreeID", "CondType", "TraitCurrencyID", "SpentAmountRequired"),
    "TraitNodeXTraitCond": ("ID", "TraitNodeID", "TraitCondID"),
    "TraitNodeGroupXTraitCond": ("ID", "TraitNodeGroupID", "TraitCondID"),
    "TraitNodeEntryXTraitCond": ("ID", "TraitNodeEntryID", "TraitCondID"),
    "TraitTreeXTraitCurrency": ("ID", "TraitTreeID", "TraitCurrencyID"),
    "TraitNodeGroupXTraitCost": ("ID", "TraitNodeGroupID", "TraitCostID"),
    "TraitNodeXTraitCost": ("ID", "TraitNodeID", "TraitCostID"),
    "TraitNodeEntryXTraitCost": ("ID", "TraitNodeEntryID", "TraitCostID"),
    "TraitCost": ("ID", "TraitCurrencyID", "Amount"),
    "TraitCurrency": ("ID", "Type", "SourcedMax"),
    "TraitCurrencySource": ("ID", "TraitCurrencyID", "Amount"),
}
MAX_TABLE = 24 * 1024 * 1024
MAX_TOTAL = 96 * 1024 * 1024

def need(ok, code):
    if not ok:
        raise ValueError(code)

def idval(row, key):
    value = row[key]
    need(isinstance(value, str) and re.fullmatch(r"[0-9]+", value) is not None,
         "TRAIT_SOURCE_ID_INVALID:" + key)
    return int(value)

def ids(rows, key="ID"):
    return {idval(r, key) for r in rows}

def header_fields(raw):
    try:
        # CSV field names cannot span lines in this verified schema.
        line = raw.split(b"\n", 1)[0]
        if len(line) > 8192:
            return []
        return next(csv.reader(io.StringIO(line.decode("utf-8-sig")), strict=True))
    except (UnicodeError, csv.Error, StopIteration):
        return []

def missing_columns(header, table):
    # WoWDBDefs Index -> actual Wago CSV _Index. This is a reviewed source
    # field alias, not a game content rule. Preserve the original column name.
    observed = set(header)
    if table == "TraitNodeXTraitNodeEntry" and "_Index" in observed:
        if "Index" in observed:
            return ["AMBIGUOUS_Index"]
        observed.add("Index")
    return sorted(set(COLUMNS[table]) - observed)

def header_ok(raw, table):
    header = header_fields(raw)
    return len(header) == len(set(header)) and not missing_columns(header, table)

def reuse_prior_response(directory, prior, table, build, url):
    row = prior.get("unverified_response", {})
    if row.get("table") != table:
        return None
    need(prior.get("game_build") == build and row.get("source_url") == url
         and row.get("content_type","").startswith("text/csv"),
         "TRAIT_PRIOR_RESPONSE_SCOPE_MISMATCH")
    path = directory / "unverified" / (table+".response")
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_TABLE,
         "TRAIT_PRIOR_RESPONSE_FILE_INVALID")
    raw = path.read_bytes()
    need(len(raw) == row.get("bytes") and hashlib.sha256(raw).hexdigest() == row.get("sha256"),
         "TRAIT_PRIOR_RESPONSE_HASH_MISMATCH")
    need(header_ok(raw, table), "TRAIT_PRIOR_RESPONSE_SCHEMA_UNRESOLVED")
    return raw

def parse(raw, table):
    need(header_ok(raw, table), "TRAIT_SOURCE_SCHEMA_MISMATCH:" + table)
    seen = set()
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True):
        need(None not in row and None not in row.values(), "TRAIT_SOURCE_ROW_MISMATCH:" + table)
        key = idval(row, "ID")
        need(key not in seen, "TRAIT_SOURCE_DUPLICATE_ID:" + table)
        seen.add(key)
        yield row

def anchors_from_variants(doc, option):
    # Explicitly selected trait-list grammar, not a generic option parser.
    result = set()
    for variant in doc["variants"]:
        value = variant["assignments"][option]
        parts = value.split("/")
        need(all(re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", x) for x in parts),
             "TRAIT_SOURCE_UNSUPPORTED_OBSERVED_GRAMMAR")
        result.update(int(x.split(":")[0]) for x in parts)
    need(bool(result), "TRAIT_SOURCE_NO_ANCHORS")
    return result

def collect_graph(read, anchors):
    """Read only necessary tables once; retain exact rows and unresolved IDs."""
    graph = {}
    def retain(table, rows):
        graph[table] = rows
        return rows
    def select(table, predicate):
        return retain(table, [r for r in read(table) if predicate(r)])
    # The two anchor tables are parsed once each; scope is discovered by joins.
    links = list(read("TraitNodeXTraitNodeEntry"))
    anchor_links = [r for r in links if idval(r, "TraitNodeEntryID") in anchors]
    need(ids(anchor_links, "TraitNodeEntryID") == anchors, "TRAIT_SOURCE_ANCHOR_LINK_MISSING")
    anchor_nodes = ids(anchor_links, "TraitNodeID")
    nodes = list(read("TraitNode"))
    matched = [r for r in nodes if idval(r, "ID") in anchor_nodes]
    need(ids(matched) == anchor_nodes, "TRAIT_SOURCE_ANCHOR_NODE_MISSING")
    tree_ids = ids(matched, "TraitTreeID")
    need(0 not in tree_ids and len(tree_ids) <= 8, "TRAIT_SOURCE_TREE_SCOPE_UNRESOLVED")
    node_ids = ids(retain("TraitNode", [r for r in nodes if idval(r, "TraitTreeID") in tree_ids]))
    del nodes
    scope_links = retain("TraitNodeXTraitNodeEntry", [r for r in links if idval(r, "TraitNodeID") in node_ids])
    del links
    entry_ids = ids(scope_links, "TraitNodeEntryID")
    trees = select("TraitTree", lambda r: idval(r, "ID") in tree_ids)
    need(ids(trees) == tree_ids, "TRAIT_SOURCE_TREE_MISSING")
    entries = select("TraitNodeEntry", lambda r: idval(r, "ID") in entry_ids)
    need(ids(entries) == entry_ids, "TRAIT_SOURCE_ENTRY_MISSING")
    definitions = ids(entries, "TraitDefinitionID") - {0}
    if definitions:
        select("TraitDefinition", lambda r: idval(r, "ID") in definitions)
    select("TraitEdge", lambda r: idval(r, "LeftTraitNodeID") in node_ids
           or idval(r, "RightTraitNodeID") in node_ids)
    group_ids = ids(select("TraitNodeGroup", lambda r: idval(r, "TraitTreeID") in tree_ids))
    select("TraitNodeGroupXTraitNode", lambda r: idval(r, "TraitNodeGroupID") in group_ids
           or idval(r, "TraitNodeID") in node_ids)
    condition_ids, cost_ids = set(), set()
    for owner, scope in (("TraitNode", node_ids), ("TraitNodeGroup", group_ids), ("TraitNodeEntry", entry_ids)):
        if not scope:
            continue
        condition_ids |= ids(select(owner + "XTraitCond", lambda r: idval(r, owner+"ID") in scope), "TraitCondID")
        cost_ids |= ids(select(owner + "XTraitCost", lambda r: idval(r, owner+"ID") in scope), "TraitCostID")
    conditions = select("TraitCond", lambda r: idval(r, "TraitTreeID") in tree_ids or idval(r, "ID") in condition_ids)
    currency_ids = ids(conditions, "TraitCurrencyID") - {0}
    currency_ids |= ids(select("TraitTreeXTraitCurrency", lambda r: idval(r, "TraitTreeID") in tree_ids), "TraitCurrencyID")
    if cost_ids:
        currency_ids |= ids(select("TraitCost", lambda r: idval(r, "ID") in cost_ids), "TraitCurrencyID")
    currency_ids.discard(0)
    if currency_ids:
        select("TraitCurrency", lambda r: idval(r, "ID") in currency_ids)
        select("TraitCurrencySource", lambda r: idval(r, "TraitCurrencyID") in currency_ids)
    missing = {
        "TraitDefinition": sorted(definitions - ids(graph.get("TraitDefinition", []))),
        "TraitCond": sorted((condition_ids - {0}) - ids(conditions)),
        "TraitCost": sorted((cost_ids - {0}) - ids(graph.get("TraitCost", []))),
        "TraitCurrency": sorted(currency_ids - ids(graph.get("TraitCurrency", []))),
    }
    return {"tree_ids": sorted(tree_ids), "anchor_entry_ids": sorted(anchors),
            "anchor_node_ids": sorted(anchor_nodes), "row_counts": {k: len(v) for k,v in graph.items()},
            "unresolved_reference_ids": missing, "rows": graph,
            "gameplay_legality_verified": False, "module_admitted": False}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--definition", required=True)
    p.add_argument("--option", required=True)
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--prior-observation", type=pathlib.Path)
    a = p.parse_args()
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
    import season_module_inputs as modules
    import v216_environment_build_coordinator as coordinator
    doc, digest = modules.load(a.definition)
    build = doc["game_build"]
    prior = (json.loads((a.prior_observation/"receipt.json").read_text(encoding="utf8"))
             if a.prior_observation else {})
    need(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+", build), "TRAIT_SOURCE_BUILD_INVALID")
    a.out.mkdir(parents=True, exist_ok=True)
    root = a.out / build
    root.mkdir(exist_ok=True)
    receipt = {"status": "STARTED", "game_build": build, "simc_revision": doc["simc_revision"],
               "definition_sha256": digest, "option": a.option, "http_attempts": 0,
               "total_bytes": 0, "prior_response_reuses": 0, "tables": {}, "native_calls": 0,
               "gameplay_legality_verified": False, "module_admitted": False}
    def save():
        (a.out/"receipt.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    save()
    def read(table):
        need(table in COLUMNS and table not in receipt["tables"], "TRAIT_SOURCE_REPEAT_OR_UNKNOWN")
        url = "https://wago.tools/db2/"+table+"/csv?"+urlencode({"build":build,"locale":"enUS"})
        receipt["current_table"] = table
        save()
        origin = "EXISTING_SAME_BUILD_SEAL"
        def obtain():
            nonlocal origin
            if a.prior_observation:
                reused = reuse_prior_response(a.prior_observation, prior, table, build, url)
                if reused is not None:
                    origin = "PRIOR_EXACT_RESPONSE_REVALIDATED"
                    receipt["prior_response_reuses"] += 1
                    save()
                    return reused
            origin = "HTTP_EXACT_BUILD_REQUEST"
            receipt["http_attempts"] += 1
            save()
            data = bytearray()
            req = Request(url, headers={"User-Agent":"SIMC-Secondary-DB2-Research/1.0", "Accept":"text/csv"})
            with urlopen(req, timeout=75) as response:
                need(response.status == 200 and response.geturl() == url, "TRAIT_SOURCE_HTTP_IDENTITY")
                content_type = response.headers.get("Content-Type", "")[:120]
                while True:
                    chunk = response.read(262144)
                    if not chunk:
                        break
                    data.extend(chunk)
                    need(len(data) <= MAX_TABLE and receipt["total_bytes"]+len(data) <= MAX_TOTAL,
                         "TRAIT_SOURCE_SIZE_LIMIT")
            raw = bytes(data)
            if not header_ok(raw, table):
                # Failed source bytes are evidence only, never a sealed input.
                # Retain this bounded response to avoid blind repeated downloads.
                directory = a.out / "unverified"
                directory.mkdir(exist_ok=True)
                (directory/(table+".response")).write_bytes(raw)
                fields = header_fields(raw)
                receipt["unverified_response"] = {"table":table, "source_url":url,
                    "bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest(),
                    "content_type":content_type, "header": [x[:160] for x in fields[:80]],
                    "missing_columns": missing_columns(fields, table),
                    "first_bytes_preview":raw[:240].decode("utf8",errors="replace")}
                save()
            return raw
        _, raw, stamp = coordinator._sealed_season_raw_source(root=root,
            source_id="season-trait-raw-"+table, build=build, url=url,
            relative="source/raw_"+table+".csv", obtain=obtain,
            validate_bytes=lambda raw: header_ok(raw, table))
        receipt["total_bytes"] += len(raw)
        need(len(raw) <= MAX_TABLE and receipt["total_bytes"] <= MAX_TOTAL, "TRAIT_SOURCE_SIZE_LIMIT")
        receipt["tables"][table] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                    "source_url": url, "receipt_sha256": stamp, "origin": origin}
        save()
        yield from parse(raw, table)
    try:
        result = collect_graph(read, anchors_from_variants(doc, a.option))
        (a.out/"graph.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
        receipt.update(status="SCOPED_RELATIONS_OBSERVED", tree_ids=result["tree_ids"],
                       row_counts=result["row_counts"], unresolved_reference_ids=result["unresolved_reference_ids"])
        receipt.pop("current_table", None)
        save()
    except Exception as exc:
        receipt.update(status="BLOCKED", error_type=type(exc).__name__, problem=str(exc)[:500])
        save()
        raise
    finally:
        print("TRAIT_SOURCE_RECEIPT", json.dumps(receipt, ensure_ascii=False, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
