"""Research-only projection of SimC's generated trait table.

No game legality, option admission, effect simulation or profile mutation.
A tree category is not a system ID. Caller must establish system scope separately.
"""
import json
import re
from collections import defaultdict

_HEADER = re.compile(r"// Player trait definitions, wow build ([0-9.]+)")
_START = re.compile(r"static constexpr std::array<trait_data_t, (\d+)> __trait_data_data \{ \{")
_ROW = re.compile(r'^\s*\{\s*((?:-?\d+\s*,\s*){13})("(?:[^"\\]|\\.)*")\s*,\s*'
                  r'\{\s*((?:\d+\s*,\s*){3}\d+)\s*\}\s*,\s*'
                  r'\{\s*((?:\d+\s*,\s*){3}\d+)\s*\}\s*,\s*'
                  r'(\d+)\s*,\s*(\d+)\s*\},\s*$')
_TOKEN = re.compile(r"([1-9][0-9]{0,9}):([1-9][0-9]{0,4})")


def parse_generated(source, *, expected_build, tree_index):
    """Strictly read the observed table layout; never run C++ or infer system IDs."""
    lines = source.splitlines()
    headers = [i for i, line in enumerate(lines) if _HEADER.fullmatch(line)]
    if len(headers) != 1:
        raise ValueError("TRAIT_TABLE_HEADER_UNAVAILABLE")
    i = headers[0]
    if _HEADER.fullmatch(lines[i]).group(1) != expected_build:
        raise ValueError("TRAIT_TABLE_BUILD_MISMATCH")
    start = _START.fullmatch(lines[i + 1]) if i + 1 < len(lines) else None
    if not start:
        raise ValueError("TRAIT_TABLE_FORMAT_CHANGED")
    count = int(start.group(1))
    end = i + 2 + count
    if end >= len(lines) or lines[end].strip() != "} };":
        raise ValueError("TRAIT_TABLE_COUNT_MISMATCH")
    selected = []
    for line in lines[i + 2:end]:
        match = _ROW.fullmatch(line)
        if not match:
            raise ValueError("TRAIT_ROW_FORMAT_CHANGED")
        nums = [int(x) for x in match.group(1).split(",") if x.strip()]
        if nums[0] != tree_index:
            continue
        selected.append(dict(zip(("tree_index", "class_id", "entry_id", "node_id",
                                  "max_ranks", "req_points", "definition_id", "spell_id",
                                  "replace_spell_id", "override_spell_id", "row", "col",
                                  "selection_index"), nums),
                             name=json.loads(match.group(2)),
                             specs=[int(x) for x in match.group(3).split(",") if int(x)],
                             starter_specs=[int(x) for x in match.group(4).split(",") if int(x)],
                             subtree_id=int(match.group(5)), node_type=int(match.group(6))))
    return {"game_build": expected_build, "tree_index": tree_index,
            "table_count": count, "entries": selected}


def project_nodes(table, *, node_ids):
    """Project explicitly scoped node IDs, NOT all entries of an expansion enum."""
    scope = frozenset(node_ids)
    if not scope or any(type(x) is not int or x <= 0 for x in scope):
        raise ValueError("TRAIT_NODE_SCOPE_REQUIRED")
    groups = defaultdict(list)
    seen = set()
    for row in table["entries"]:
        if row["node_id"] not in scope:
            continue
        if row["entry_id"] in seen or min(row["entry_id"], row["max_ranks"], row["spell_id"]) <= 0:
            raise ValueError("TRAIT_ENTRY_AMBIGUOUS_OR_INCOMPLETE")
        seen.add(row["entry_id"])
        groups[row["node_id"]].append(row.copy())
    if set(groups) != scope:
        raise ValueError("TRAIT_NODE_SCOPE_INCOMPLETE")
    result = []
    for node, rows in groups.items():
        shape = {(r["row"], r["col"], r["node_type"], r["class_id"], r["subtree_id"]) for r in rows}
        if len(shape) != 1:
            raise ValueError("TRAIT_NODE_SHAPE_AMBIGUOUS")
        row, col, kind, _, _ = next(iter(shape))
        result.append({"node_id": node, "row": row, "col": col, "node_type": kind,
                       "entries": sorted(rows, key=lambda r: (r["selection_index"], r["entry_id"]))})
    return {"game_build": table["game_build"], "tree_index": table["tree_index"],
            "status": "STRUCTURAL_CANDIDATE_ONLY",
            "nodes": sorted(result, key=lambda r: (r["row"], r["col"], r["node_id"]))}


def inspect_selection(catalog, value):
    """Check numeric token membership/rank/one-entry-per-supported-node only.

    Not full loadout legality: edges, currency, unlocks, character restrictions,
    static budget ownership and runtime semantics are not inferred here.
    """
    entries = {r["entry_id"]: (node, r) for node in catalog["nodes"] for r in node["entries"]}
    if not isinstance(value, str) or not value or len(value) > 65536:
        raise ValueError("TRAIT_SELECTION_FORMAT")
    used = set()
    result = []
    for token in value.split("/"):
        match = _TOKEN.fullmatch(token)
        if not match:
            raise ValueError("TRAIT_SELECTION_FORMAT")
        entry, rank = map(int, match.groups())
        if entry not in entries:
            raise ValueError("TRAIT_SELECTION_UNKNOWN_ENTRY")
        node, row = entries[entry]
        if node["node_type"] not in (0, 2):
            raise ValueError("TRAIT_SELECTION_NODE_TYPE_UNRESOLVED")
        if node["node_id"] in used or rank > row["max_ranks"]:
            raise ValueError("TRAIT_SELECTION_NODE_OR_RANK_CONFLICT")
        used.add(node["node_id"])
        result.append({"entry_id": entry, "rank": rank, "node_id": node["node_id"]})
    return {"status": "STRUCTURE_MATCH_ONLY", "selection": result}
