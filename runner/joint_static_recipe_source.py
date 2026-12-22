"""Selected crafted stat-only recipe relationships from existing season sources.

This is the source half of explicit joint static allocation, not a new DB
or option admission. The current environment owner supplies its game build.
Only selected equipment is projected; no HTTP, SimC, writes or per-candidate
work. Exact level/slot/effect/rating evidence belongs to selected preparation.
"""
import copy
import csv
import hashlib
import io
import json
import re
from collections import OrderedDict, defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock
from pathlib import Path
from urllib.parse import urlencode

import v217_stage_execution_engine as stages
import v848_embellishment_recipe_source as recipes

SCHEMA = "joint_static_selected_recipe_source_v1"
# DB2/SimC stat identifier semantics, not seasonal bonus IDs or ratings.
CHMV = frozenset((32,36,49,40))
CRAFT_TABLES = (
    "ModifiedCraftingSpellSlot", "ModifiedCraftingReagentSlot",
    "MCRSlotXMCRCategory", "ModifiedCraftingReagentItem", "CraftingReagentQuality",
)
BONUS_TABLES = ("ItemBonusTreeNode", "ItemBonus")
TABLES = ("CraftingData", "SpellEffect", *CRAFT_TABLES, *BONUS_TABLES)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def selected_ids(values):
    need(type(values) in (list, tuple) and 1 <= len(values) <= 2 and
         all(type(v) is int and v > 0 for v in values), "JOINT_CRAFT_SELECTED_IDS")
    return tuple(sorted(set(values)))


# PERF42a: cache only pure selected projections (at most two items per
# entry). No persistent source/admission/DPS authority, no raw data retained.
# Every read_existing/read_selected_geometry invocation still authenticates
# its actual source files and receipts before consulting these memos.
class _ProjectionMemo:
    def __init__(self, limit=4):
        self.limit = limit
        self._entries = OrderedDict()
        self._lock = Lock()

    def get_or_compute(self, key, compute):
        with self._lock:
            if key in self._entries:
                self._entries.move_to_end(key)
                return copy.deepcopy(self._entries[key])
        # Do not serialize unrelated I/O or hold a lock while parsing.
        # Concurrent misses may compute twice; only verified values enter.
        value = compute()
        with self._lock:
            self._entries[key] = copy.deepcopy(value)
            self._entries.move_to_end(key)
            while len(self._entries) > self.limit:
                self._entries.popitem(last=False)
        return value

_RECIPE_PROJECTIONS = _ProjectionMemo()
_GEOMETRY_PROJECTIONS = _ProjectionMemo()
_FLASK_SCOPE_PROJECTIONS = _ProjectionMemo()


class _HashingReader(io.RawIOBase):
    """Bind a memo miss to the bytes actually consumed by the CSV parser."""
    def __init__(self, raw):
        self.raw = raw
        self.sha = hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, buffer):
        count = self.raw.readinto(buffer)
        if count:
            self.sha.update(memoryview(buffer)[:count])
        return count


@contextmanager
def _csv_source(path, expected_sha):
    if expected_sha is None:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield stream
        return
    with path.open("rb", buffering=0) as raw:
        checked = _HashingReader(raw)
        with io.TextIOWrapper(io.BufferedReader(checked),
                              encoding="utf-8-sig", newline="") as stream:
            yield stream
            need(checked.sha.hexdigest() == expected_sha,
                 "JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT:" + path.name)


# One selected F/craft preparation only. Retain the small raw craft-effect
# subset, never the whole DB2 table or any proof of budget/admission.
_SPELL_EFFECT_SHARE = ContextVar("joint_selected_spell_effect_share", default=None)
_MAX_SHARED_EFFECT_ROWS = 8192
_MAX_SHARED_EFFECT_STORAGE = 8_000_000


@contextmanager
def shared_spell_effect_scan(scope):
    token = _SPELL_EFFECT_SHARE.set(scope)
    try:
        yield
    finally:
        _SPELL_EFFECT_SHARE.reset(token)


def _row_dict(names, values):
    row = dict(zip(names, values))
    if len(values) > len(names):
        row[None] = list(values[len(names):])
    elif len(values) < len(names):
        row.update((k, None) for k in names[len(values):])
    return row


def rows(path, fields, predicate, *, large=False, _expected_raw_sha=None,
         _first_filter=None):
    """Read one table once; retain only the selected foreign-key closure."""
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and
         0 < path.stat().st_size <= 210_000_000, "JOINT_CRAFT_SOURCE_FILE")
    limit = 2_500_000 if large else recipes.MAX_ROWS
    share = _SPELL_EFFECT_SHARE.get() if large and _expected_raw_sha else None
    key = (path.resolve(), _expected_raw_sha) if share is not None else None
    snapshot = share.get(key) if share is not None else None
    found = []
    seen = set()
    def collect(source):
        for n, row in enumerate(source):
            need(n < limit, "JOINT_CRAFT_SOURCE_ROW_LIMIT:" + path.name)
            if not predicate(row):
                continue
            ident = int(row["ID"])
            need(ident > 0 and ident not in seen, "JOINT_CRAFT_SOURCE_DUPLICATE:" + path.name)
            seen.add(ident)
            found.append(row)
    if snapshot is not None and _first_filter == ("Effect", recipes.CRAFT_EFFECT):
        names, values = snapshot
        need(set(fields) | {"ID"} <= set(names), "JOINT_CRAFT_SOURCE_COLUMNS:" + path.name)
        # Retain the exact per-read raw-byte check. The recipe caller has
        # independently verified its original stage receipt as well.
        actual, _ = stages._snapshot({"source": (path.name, path)})
        need(actual["source"]["sha256"] == _expected_raw_sha,
             "JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT:" + path.name)
        collect(_row_dict(names, row) for row in values)
        return found

    captured = None
    with _csv_source(path, _expected_raw_sha) as stream:
        reader = csv.DictReader(stream)
        need(set(fields) | {"ID"} <= set(reader.fieldnames or ()),
             "JOINT_CRAFT_SOURCE_COLUMNS:" + path.name)
        # Retain DictReader semantics for duplicate headers, short/long
        # rows, blank rows and selected rows; consume the complete file.
        names = reader.fieldnames
        if _first_filter is not None and len(set(names)) == len(names):
            column, expected = _first_filter
            pos = names.index(column)
            allowed = expected if isinstance(expected, (set, frozenset)) else (expected,)
            # While F scans by spell ID, collect only recipe Effect=288
            # rows for a possible later craft projection. An invalid Effect
            # column or excess retention disables sharing, not the F scan;
            # the original independent recipe reader then owns the error.
            effect_pos = (names.index("Effect") if share is not None and
                          column == "SpellID" and "Effect" in names else None)
            if effect_pos is not None:
                captured = []
            def selected_rows():
                nonlocal captured
                storage = 0
                for n, values in enumerate(v for v in reader.reader if v):
                    need(n < limit, "JOINT_CRAFT_SOURCE_ROW_LIMIT:" + path.name)
                    if captured is not None:
                        try:
                            is_craft = int(values[effect_pos]) == recipes.CRAFT_EFFECT
                        except (ValueError, IndexError):
                            captured = None
                        else:
                            if is_craft:
                                # Conservative allowance for strings and per-cell pointers.
                                storage += sum(64 + 4*len(v) for v in values)
                                if len(captured) >= _MAX_SHARED_EFFECT_ROWS or storage > _MAX_SHARED_EFFECT_STORAGE:
                                    captured = None
                                else:
                                    captured.append(tuple(values))
                    if int(values[pos] if pos < len(values) else None) in allowed:
                        yield _row_dict(names, values)
            source = selected_rows()
        else:
            source = reader
        collect(source)
    # Publish only after the parser-consumed bytes match their exact SHA.
    if captured is not None:
        share.clear()
        share[key] = (tuple(names), tuple(captured))
    return found


def index(records, key):
    result = defaultdict(list)
    for row in records:
        result[int(row[key])].append(row)
    return result


def project(paths, item_ids, *, _expected_raw_shas=None):
    """Project source-only relationships for at most two selected item IDs.

    Contextual, mixed-effect, ambiguous, unsupported and missing variants
    remain absent/pending. Names do not establish legality. The raw quality
    rows bind the category, but are not an independent reagent legality or
    numeric rating proof.
    """
    ids = selected_ids(item_ids)
    need(set(paths) == set(TABLES), "JOINT_CRAFT_SOURCE_TABLE_SET")
    need(_expected_raw_shas is None or set(_expected_raw_shas) == set(TABLES),
         "JOINT_CRAFT_SOURCE_HASH_SET")
    def read(table, fields, pred, **kw):
        return rows(paths[table], fields, pred,
                    **({"_expected_raw_sha": _expected_raw_shas[table]}
                       if _expected_raw_shas is not None else {}), **kw)
    def i(r, k):
        return int(r[k])
    craft = index(read("CraftingData", ("CraftedItemID","Type","ItemBonusTreeID"),
        lambda r: i(r,"CraftedItemID") in ids and i(r,"Type")==recipes.EQUIPMENT_CRAFT_TYPE),
        "CraftedItemID")
    craft_ids = {i(r,"ID") for group in craft.values() for r in group}
    effects = index(read("SpellEffect", ("Effect","EffectMiscValue_0","DifficultyID","SpellID"),
        lambda r: i(r,"Effect")==recipes.CRAFT_EFFECT and
        i(r,"EffectMiscValue_0") in craft_ids and i(r,"DifficultyID")==0, large=True,
        _first_filter=("Effect",recipes.CRAFT_EFFECT)),
        "EffectMiscValue_0")
    spell_ids = {i(r,"SpellID") for group in effects.values() for r in group}
    mappings = index(read("ModifiedCraftingSpellSlot", ("SpellID","ModifiedCraftingReagentSlotID","Slot","ReagentCount"),
        lambda r: i(r,"SpellID") in spell_ids), "SpellID")
    slot_ids = {i(r,"ModifiedCraftingReagentSlotID") for group in mappings.values() for r in group}
    slots = index(read("ModifiedCraftingReagentSlot", ("ReagentType","PlayerConditionID","Flags"),
        lambda r: i(r,"ID") in slot_ids), "ID")
    links = index(read("MCRSlotXMCRCategory", ("ModifiedCraftingReagentSlotID","ModifiedCraftingCategoryID"),
        lambda r: i(r,"ModifiedCraftingReagentSlotID") in slot_ids), "ModifiedCraftingReagentSlotID")
    cats = {i(r,"ModifiedCraftingCategoryID") for group in links.values() for r in group}
    reagents = index(read("ModifiedCraftingReagentItem", ("ModifiedCraftingCategoryID","Flags","ItemContextOffset","ItemBonusTreeID"),
        lambda r: i(r,"ModifiedCraftingCategoryID") in cats), "ModifiedCraftingCategoryID")
    qualities = index(read("CraftingReagentQuality", ("ModifiedCraftingCategoryID","ItemID","CurrencyTypesID","OrderIndex","MaxDifficultyAdjustment","ReagentEffectPct"),
        lambda r: i(r,"ModifiedCraftingCategoryID") in cats), "ModifiedCraftingCategoryID")
    tree_ids = {i(r,"ItemBonusTreeID") for group in reagents.values() for r in group}
    # Full context columns are retained and checked; unknown nonzero fields
    # cannot be treated as unconditional stat-only source evidence.
    nodes = index(read("ItemBonusTreeNode", ("ParentItemBonusTreeID","ChildItemBonusListID",
        "ChildItemBonusTreeID","ChildItemBonusListGroupID","ChildItemLevelSelectorID",
        "ItemContext","ItemCreationContextGroupID","Flags","IblGroupPointsModSetID",
        "MinMythicPlusLevel","MaxMythicPlusLevel"),
        lambda r: i(r,"ParentItemBonusTreeID") in tree_ids), "ParentItemBonusTreeID")
    bonus_ids = {i(r,"ChildItemBonusListID") for group in nodes.values() for r in group
                 if i(r,"ChildItemBonusListID") > 0}
    bonuses = index(read("ItemBonus", ("ParentItemBonusListID","Type","Value_0","Value_1","Value_2","Value_3","OrderIndex"),
        lambda r: i(r,"ParentItemBonusListID") in bonus_ids), "ParentItemBonusListID")

    result = []
    for item in ids:
        options = []
        reason = None
        cs = craft[item]
        if len(cs) != 1:
            reason = "JOINT_CRAFT_OUTPUT_UNRESOLVED"
        elif len(effects[i(cs[0],"ID")]) != 1:
            reason = "JOINT_CRAFT_SPELL_UNRESOLVED"
        else:
            c = cs[0]
            e = effects[i(c,"ID")][0]
            spell = i(e,"SpellID")
            ms = mappings[spell]
            if len({i(m,"Slot") for m in ms}) != len(ms):
                reason = "JOINT_CRAFT_SPELL_SLOT_AMBIGUOUS"
            else:
                for m in ms:
                    sid = i(m,"ModifiedCraftingReagentSlotID")
                    ss = slots[sid]
                    if len(ss)!=1 or i(ss[0],"ReagentType")!=0 or i(ss[0],"PlayerConditionID")!=0 or i(m,"ReagentCount")!=1:
                        continue
                    for link in links[sid]:
                        cat = i(link,"ModifiedCraftingCategoryID")
                        rs = reagents[cat]
                        if len(rs)!=1 or i(rs[0],"Flags")!=0 or i(rs[0],"ItemContextOffset")!=0:
                            continue
                        reagent = rs[0]
                        tree = i(reagent,"ItemBonusTreeID")
                        ns = nodes[tree]
                        if len(ns)!=1:
                            continue
                        node = ns[0]
                        if any(i(node,k)!=0 for k in node if k not in
                               ("ID","ParentItemBonusTreeID","ChildItemBonusListID")):
                            continue
                        bonus = i(node,"ChildItemBonusListID")
                        br = sorted(bonuses[bonus],key=lambda r:i(r,"OrderIndex"))
                        if bonus<=0 or len(br)!=2 or any(i(r,"Type")!=25 or
                            i(r,"Value_1")!=100 or i(r,"Value_2")!=0 or i(r,"Value_3")!=0 for r in br):
                            continue
                        pair = tuple(i(r,"Value_0") for r in br)
                        if tuple(i(r,"OrderIndex") for r in br)!=(0,1) or len(set(pair))!=2 or not set(pair)<=CHMV:
                            continue
                        qs = qualities[cat]
                        if not qs or any(i(q,"ItemID")<=0 or i(q,"CurrencyTypesID")!=0 for q in qs):
                            continue
                        if len({i(q,"ItemID") for q in qs}) != len(qs):
                            continue
                        options.append({"craft_data_id":i(c,"ID"),"recipe_tree":i(c,"ItemBonusTreeID"),
                            "recipe_spell":spell,"recipe_slot_id":sid,"recipe_slot_index":i(m,"Slot"),
                            "slot_flags":i(ss[0],"Flags"),"category_id":cat,
                            "category_link_row_id":i(link,"ID"),"reagent_record_id":i(reagent,"ID"),
                            "reagent_tree":tree,"tree_node_id":i(node,"ID"),"bonus_id":bonus,
                            "pair":list(pair),"bonus_rows":[i(r,"ID") for r in br],
                            "quality_rows":[{"id":i(q,"ID"),"item_id":i(q,"ItemID"),
                                "order":i(q,"OrderIndex"),"difficulty_adjustment":q["MaxDifficultyAdjustment"],
                                "effect_pct":q["ReagentEffectPct"]} for q in sorted(qs,key=lambda q:(i(q,"OrderIndex"),i(q,"ID")))]})
                if len({tuple(sorted(x["pair"])) for x in options})!=len(options) or len({x["recipe_slot_id"] for x in options})>1:
                    reason = "JOINT_CRAFT_STAT_OPTION_AMBIGUOUS"
                    options = []
                elif not options:
                    reason = "JOINT_CRAFT_NO_STAT_ONLY_RELATION"
        result.append({"item_id":item,"status":"SOURCE_RELATION_ONLY" if options else "PENDING",
                       "reason":reason,"options":sorted(options,key=lambda x:(x["pair"],x["bonus_id"])),
                       "exact_level_option_applicability_verified":False,"numeric_rating":None,
                       "direct_reagent_item_join_verified":False})
    return result


def _subset(root, sid, version, expected):
    paths, path = stages._safe_paths(root,sid,expected)
    receipt = stages._read_receipt(path)
    need(receipt.get("status")=="COMPLETE" and receipt.get("stage_id")==sid and
         receipt.get("stage_version")==version and all(receipt.get("output_paths",{}).get(k)==v
         for k,v in expected.items()), "JOINT_CRAFT_ORIGINAL_STAGE_SCOPE:"+sid)
    records,_ = stages._snapshot(paths)
    need(all(receipt["outputs"].get(k)==v for k,v in records.items()),
         "JOINT_CRAFT_ORIGINAL_STAGE_BYTES:"+sid)
    return {k:p for k,(_,p) in paths.items()},receipt,records


def _raw(root, build, table, family):
    sid = "season-"+family+"-raw-"+table
    rel = "source/raw_"+table+".csv"
    url = "https://wago.tools/db2/"+table+"/csv?"+urlencode({"build":build,"locale":"enUS"})
    paths,receipt,records = _subset(root,sid,"same-build-raw-v1",{"raw":rel})
    safe,_ = stages._safe_paths(root,sid,{"raw":rel})
    stages._check_identity(receipt,sid,"same-build-raw-v1",
        stages._input_sha(sid,"same-build-raw-v1",{"game_build":build,"source_url":url}),safe)
    return paths["raw"],receipt["receipt_sha256"],records["raw"]["sha256"]


def read_existing(stage_root, game_build, item_ids):
    """Use v161, v281/v284, v848 and bonus raw owners already built by v216.

    Do not fetch missing tables, infer options from prior seasons or add a
    second stage ledger. The caller handles pending source and memoizes this
    selected projection for the whole preparation, never per candidate.
    """
    ids = selected_ids(item_ids)
    need(type(game_build) is str and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+",game_build),
         "JOINT_CRAFT_BUILD_REQUIRED")
    root = Path(stage_root)
    need(root.name=="wago_"+game_build,"JOINT_CRAFT_ROOT_BUILD_DRIFT")
    paths = {}
    stamps = {}
    def bind(table,path,stamp,sha):
        paths[table]=path
        stamps[table]={"receipt_sha256":stamp,"raw_sha256":sha}
    wago,wr,records = _subset(root,"fresh-wago-db2","v161-normal-collector-1",
        {"receipt":"wago/receipt.json","CraftingData":"wago/CraftingData.csv"})
    original = json.loads(wago["receipt"].read_text("utf8"))
    need(original.get("schema")=="v161_wago_zero_seed_csv_snapshot_v1" and
         original.get("build")==game_build and original.get("locale")=="enUS" and
         original["tables"]["CraftingData"]["sha256"]==records["CraftingData"]["sha256"] and
         original["tables"]["CraftingData"]["bytes"]==records["CraftingData"]["size"],
         "JOINT_CRAFT_WAGO_BUILD_DRIFT")
    bind("CraftingData",wago["CraftingData"],wr["receipt_sha256"],records["CraftingData"]["sha256"])
    spell = None
    for sid,version,expected in (
        ("fresh-consumable-simc-spell-effect-source-other","v281-real-other-consumables-v2",
         {"spell_effect":"source/v284_SpellEffect.csv","candidate":"source/v284_simc_consumable_relations.json"}),
        ("fresh-consumable-simc-spell-effect-source","v281-same-build-db2-simc-source-join-v1",
         {"spell_effect":"source/v281_SpellEffect.csv","candidate":"source/v281_simc_consumable_relations.json"})):
        if not (root/".stage_receipts"/(sid+".json")).exists():
            continue
        spell,receipt,records = _subset(root,sid,version,expected)
        candidate = json.loads(spell["candidate"].read_text("utf8"))
        need(candidate.get("simc_relation_source",{}).get("game_build")==game_build,
             "JOINT_CRAFT_SPELL_BUILD_DRIFT")
        bind("SpellEffect",spell["spell_effect"],receipt["receipt_sha256"],records["spell_effect"]["sha256"])
        break
    need(spell is not None,"JOINT_CRAFT_SPELL_SOURCE_PENDING")
    for table in CRAFT_TABLES:
        bind(table,*_raw(root,game_build,table,"crafting"))
    for table in BONUS_TABLES:
        if table=="ItemBonusTreeNode" and not (root/".stage_receipts"/"season-bonus-raw-ItemBonusTreeNode.json").exists():
            # Existing v250 fallback used by v216's embellishment source.
            expected={table:"source/v250_bonus_"+table+".csv",
                      "result":"source/v250_raid_bonus_corroboration.json"}
            legacy="fresh-v250-raid-bonus-corroboration"
            rr=stages._read_receipt(root/".stage_receipts"/(legacy+".json"))
            data,receipt,records=_subset(root,legacy,rr["stage_version"],expected)
            info=json.loads(data["result"].read_text("utf8"))
            need(info.get("game_build")==game_build and
                 info.get("source_evidence",{}).get(table+"_sha256")==records[table]["sha256"],
                 "JOINT_CRAFT_LEGACY_BONUS_BUILD_DRIFT")
            bind(table,data[table],receipt["receipt_sha256"],records[table]["sha256"])
        else:
            bind(table,*_raw(root,game_build,table,"bonus"))
    key=(str(root.resolve()),game_build,ids,
         tuple((table,stamps[table]["receipt_sha256"],stamps[table]["raw_sha256"])
               for table in TABLES))
    items=_RECIPE_PROJECTIONS.get_or_compute(key,lambda:project(
        paths,ids,_expected_raw_shas={table:stamp["raw_sha256"]
                                    for table,stamp in stamps.items()}))
    result={"schema":SCHEMA,"game_build":game_build,"sources":stamps,
            "items":items,"numeric_admission":False,
            "network_calls":0,"native_calls":0}
    result["source_projection_sha256"]=stages.digest(stages.canonical(result).encode("utf8"))
    return result


def _selected_allocations(raw,build,item_ids):
    """Reuse original v230 item scan, capture only selected stat pointers.
    Then read the generated stat-array prefix, not a second item-table scan.
    Leave v230 and its historical environment fingerprint unchanged.
    """
    import io
    import v230_simc_item_metadata as metadata
    wanted=set(item_ids);pointers={}
    def select(fields):
        iid=metadata.number(fields[1],"JOINT_GEOMETRY_ITEM_ID")
        if iid not in wanted:return False
        count=metadata.number(fields[18],"JOINT_GEOMETRY_STAT_COUNT")
        match=metadata.POINTER.fullmatch(fields[17])
        need(count==0 or match is not None,"JOINT_GEOMETRY_STAT_POINTER")
        pointers[iid]=(int(match.group(2)) if count else 0,count)
        return True
    value=metadata.parse_exact(raw,build=build,candidate_filter=select,
                               candidate_limit=len(wanted))
    need(set(pointers)==wanted,"JOINT_GEOMETRY_SELECTED_IDS_PENDING")
    return _attach_stat_allocations(raw,value,pointers)


def _attach_stat_allocations(raw,value,pointers):
    """Existing stat prefix and modifier-code witness, shared by both projections."""
    import v230_simc_item_metadata as metadata
    indices={n for start,count in pointers.values() for n in range(start,start+count)}
    records={};inside=False;seen=0;total=None
    for binary_line in io.BytesIO(raw):
        line=binary_line.decode("utf8").rstrip("\r\n")
        if not inside:
            match=metadata.STATS_HEAD.fullmatch(line)
            if match:
                inside=True;total=int(match.group(2))
            continue
        if line.strip()=="};":break
        if not line.strip() or line.lstrip().startswith("//"):continue
        match=metadata.STAT_ROW.fullmatch(line)
        need(match is not None,"JOINT_GEOMETRY_STAT_ROW")
        if seen in indices:
            records[seen]={"modifier":int(match.group(1)),"allocation":int(match.group(2)),
                           "socket_factor":match.group(3).rstrip("fF")}
        seen+=1
    need(inside and seen==total and set(records)==indices,"JOINT_GEOMETRY_STAT_ARRAY")
    for row in value["items"]:
        start,count=pointers[row["item_id"]]
        alloc=[records[n] for n in range(start,start+count)]
        need([a["modifier"] for a in alloc]==row["stat_modifier_codes"],"JOINT_GEOMETRY_STAT_CODES")
        row["stat_allocations_from_simc_source"]=alloc
    return value


class _AuthenticatedItemObservation:
    """Request-local copy of the original v230 exact metadata result.

    Capture only an already-authenticated source-owner result, never a
    persisted or user-provided projection. Geometry still verifies its own
    sealed seed/stage before asking for this optional fast projection.
    """
    def __init__(self):
        self._previous=None

    def capture(self,directory,observed):
        self._previous=(Path(directory).resolve(),copy.deepcopy(observed))

    def project(self,directory,raw,build,item_ids,*,raw_sha,seed_sha,revision):
        import v230_simc_item_metadata as metadata
        if self._previous is None:return None
        path,value=self._previous
        if (path!=Path(directory).resolve() or
                value.get("schema")!=metadata.SCHEMA or
                value.get("selection_mode") not in ("EXACT_REQUESTED_IDS","EXACT_REQUESTED_IDS_ALLOW_MISSING") or
                value.get("game_build")!=build or value.get("simc_revision")!=revision or
                value.get("source_sha256")!=raw_sha or value.get("source_bytes")!=len(raw) or
                value.get("source_receipt_sha256")!=seed_sha):
            return None
        items={row["item_id"]:row for row in value["items"]}
        if not set(item_ids)<=items.keys():return None
        # The identical bytes have already passed the authoritative v230
        # full chunk/row validation for these exact IDs. Locate only the
        # known item names in actual generated chunks; split matching rows
        # with the unchanged v230 parser. If a match cannot be established,
        # fall back to the original complete geometry parser.
        names={i:('"'+items[i]["name"]+'"').encode("utf8") for i in item_ids}
        pointers={};inside=False
        for line in io.BytesIO(raw):
            if line.startswith(b"static const std::array<dbc_item_data_t,"):
                inside=metadata.CHUNK_HEAD.fullmatch(line.decode("utf8").rstrip("\r\n")) is not None
                continue
            if not inside:continue
            if line.strip()==b"} };":
                inside=False
                continue
            if not any(name in line for name in names.values()):continue
            fields=metadata.split_cpp_record(line.decode("utf8"))
            iid=metadata.number(fields[1],"JOINT_GEOMETRY_ITEM_ID")
            if iid not in names or fields[0].encode("utf8")!=names[iid]:continue
            if iid in pointers:return None
            count=metadata.number(fields[18],"JOINT_GEOMETRY_STAT_COUNT")
            match=metadata.POINTER.fullmatch(fields[17])
            if count and match is None:return None
            if count!=len(items[iid]["stat_modifier_codes"]):return None
            pointers[iid]=(int(match.group(2)) if count else 0,count)
        if set(pointers)!=set(item_ids):return None
        # Preserve precisely the existing candidate projection structure.
        projected={k:copy.deepcopy(v) for k,v in value.items() if k not in
                   ("source_receipt_sha256","simc_revision","missing_item_ids","source_matched_item_count","items")}
        projected.update(requested_item_count=len(item_ids),
                         selection_mode="SOURCE_CANDIDATE_UNAPPROVED",
                         items=[copy.deepcopy(items[i]) for i in sorted(item_ids)])
        return _attach_stat_allocations(raw,projected,pointers)


def _git_blob_without_copy(raw):
    # Exact v229 Git blob identity, without concatenating a second full
    # item_data.inc buffer. This is not a new source or receipt identity.
    digest=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\x00")
    digest.update(raw)
    return digest.hexdigest()


def read_selected_geometry(stage_root,game_build,item_ids,*,_item_observation=None):
    """Original sealed v256/v229 seed and v230 parser; no new acquisition."""
    import v229_simc_only_source_seed as seed
    ids=selected_ids(item_ids);root=Path(stage_root)
    need(root.name=="wago_"+game_build,"JOINT_CRAFT_GEOMETRY_BUILD")
    sid="fresh-v229-full-item-data-for-one-spec"
    version="v229-reuse-three-download-one-v1"
    rel="source/v256_full_pinned_simc/"
    expected={name:rel+name for name in (*seed.SOURCE_FILES,seed.OPTIONAL_ITEM_FILE,seed.RECEIPT)}
    paths,receipt_path=stages._safe_paths(root,sid,expected)
    receipt=stages._read_receipt(receipt_path)
    need(receipt.get("status")=="COMPLETE","JOINT_CRAFT_GEOMETRY_SOURCE_PENDING")
    stages._check_identity(receipt,sid,version,receipt["input_fingerprint"],paths)
    _,seed_path=paths[seed.RECEIPT]
    raw=seed.bounded_read(seed_path,2_000_000);doc=json.loads(raw)
    need(receipt["outputs"][seed.RECEIPT]=={
            "path":expected[seed.RECEIPT],"size":len(raw),"sha256":seed.digest(raw)}
         and doc.get("schema")==seed.SCHEMA and doc.get("simc_generated_build")==game_build
         and doc.get("provenance_tree_blob_authenticated") is True
         and doc.get("environment_ready") is False and doc.get("G") is None
         and doc.get("receipt_sha256")==seed.digest(seed.canonical({
             k:v for k,v in doc.items() if k!="receipt_sha256"}).encode("utf8"))
         and type(doc.get("simc_revision")) is str and seed.REV.fullmatch(doc["simc_revision"]),
         "JOINT_CRAFT_GEOMETRY_SEED_SCOPE")
    _,data_path=paths[seed.OPTIONAL_ITEM_FILE]
    item_raw=seed.bounded_read(data_path,seed.MAX_ITEM_FILE)
    meta=doc["source_files"][seed.OPTIONAL_ITEM_FILE]
    need(_git_blob_without_copy(item_raw)==meta["git_blob_sha1"],"JOINT_GEOMETRY_BLOB_DRIFT")
    raw_sha=seed.digest(item_raw)
    need(raw_sha==meta["sha256"] and len(item_raw)==meta["bytes"]
         and receipt["outputs"][seed.OPTIONAL_ITEM_FILE]=={
             "path":expected[seed.OPTIONAL_ITEM_FILE],"size":len(item_raw),
             "sha256":raw_sha},"JOINT_CRAFT_GEOMETRY_ORIGINAL_SOURCE_DRIFT")
    key=(str(root.resolve()),game_build,ids,doc["receipt_sha256"],
         receipt["receipt_sha256"],raw_sha)
    def compute():
        if type(_item_observation) is _AuthenticatedItemObservation:
            try:
                projected=_item_observation.project(data_path.parent,item_raw,game_build,ids,
                    raw_sha=raw_sha,seed_sha=doc["receipt_sha256"],revision=doc["simc_revision"])
            except (ValueError,TypeError,KeyError):
                # Re-run the authoritative path if the optional locator
                # cannot prove a projection; it still owns any source error.
                projected=None
            if projected is not None:return projected
        return _selected_allocations(item_raw,game_build,ids)
    value=_GEOMETRY_PROJECTIONS.get_or_compute(key,compute)
    need(value["source_sha256"]==meta["sha256"] and value["source_bytes"]==meta["bytes"]
         and receipt["outputs"][seed.OPTIONAL_ITEM_FILE]=={
            "path":expected[seed.OPTIONAL_ITEM_FILE],"size":value["source_bytes"],
            "sha256":value["source_sha256"]},"JOINT_CRAFT_GEOMETRY_ORIGINAL_SOURCE_DRIFT")
    out={"game_build":game_build,"simc_revision":doc["simc_revision"],
         "source_sha256":value["source_sha256"],"source_receipt_sha256":doc["receipt_sha256"],
         "stage_receipt_sha256":receipt["receipt_sha256"],"items":value["items"]}
    out["geometry_sha256"]=stages.digest(stages.canonical(out).encode("utf8"))
    return out
