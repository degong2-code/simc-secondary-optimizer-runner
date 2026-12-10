"""Explicit source research using existing raw owner and v706.

No item IDs or conditions added to production. No G/J/F/O, gear registration,
SimC binary, Native, WCL/Blizzard secrets, or full environment acquisition.
Run on retained same-build raw root for zero repeated HTTP.
"""
from __future__ import annotations
import argparse
from collections import defaultdict, deque
import json
from pathlib import Path
import urllib.error
import v216_environment_build_coordinator as owner
import v706_selectable_bonus_effect_candidates as review

def observe(root,build,item_ids):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    report={"schema":"exact_bonus_source_observation_v1","game_build":build,
            "item_ids":sorted(item_ids),"raw":{},"native_calls":0,
            "game_applicability_verified":False,"automatic_attachment":False}
    attempted=[0]
    paths={}
    try:
        for table in review.COLUMNS:
            report["pending_table"]=table
            path,raw,receipt=owner._season_bonus_raw_table(
                root=root,build=build,table=table,transport=None,attempted=attempted)
            paths[table]=path
            report["raw"][table]={"sha256":owner.digest(raw),"bytes":len(raw),
                                  "receipt_sha256":receipt}
            del raw
        report.pop("pending_table",None)
        report["projection"]=review.discover(item_ids,paths)
        item_roots=[r for r in review.rows(paths["ItemXBonusTree"],"ItemXBonusTree")
                    if review.positive(r["ItemID"]) in item_ids]
        roots={review.positive(r["ItemBonusTreeID"]) for r in item_roots}
        # Bounded source-only path diagnostic. Keep all explicit raw context
        # fields; do not infer zero or legal application from reachability.
        by_tree=defaultdict(list)
        for r in review.rows(paths["ItemBonusTreeNode"],"ItemBonusTreeNode"):
            by_tree[review.positive(r["ParentItemBonusTreeID"])].append(r)
        q=deque(sorted(roots));seen=set();nodes=[]
        while q:
            tree=q.popleft()
            if tree in seen:continue
            seen.add(tree)
            review.need(len(seen)<=512,"RESEARCH_TREE_SCOPE_LIMIT")
            for row in by_tree.get(tree,[]):
                nodes.append(row)
                review.need(len(nodes)<=4096,"RESEARCH_NODE_SCOPE_LIMIT")
                child=review.positive(row["ChildItemBonusTreeID"])
                if child and child not in seen:q.append(child)
        report["item_root_rows"]=item_roots
        report["reachable_tree_node_rows"]=nodes
        groups={review.positive(r["ChildItemBonusListGroupID"]) for r in nodes}-{0}
        group_rows=[]
        for row in review.rows(paths["ItemBonusListGroupEntry"],"ItemBonusListGroupEntry"):
            if review.positive(row["ItemBonusListGroupID"]) in groups:
                group_rows.append(row)
                review.need(len(group_rows)<=4096,"RESEARCH_GROUP_SCOPE_LIMIT")
        report["reachable_group_rows"]=group_rows
        report["status"]="EXACT_SOURCE_PROJECTION_OBSERVED"
    except (OSError,ValueError,KeyError,TypeError) as exc:
        report["status"]="SOURCE_PENDING"
        report["reason"]=str(exc)[:300]
    finally:
        report["network_calls"]=attempted[0]
        (root/"EXACT_BONUS_SOURCE.json").write_text(
            json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
        compact={k:v for k,v in report.items()
                 if k not in ("reachable_tree_node_rows","reachable_group_rows")}
        if "reachable_tree_node_rows" in report:
            # Include direct-root leaves and actual resolved effect IDs only
            # in the log; full bounded rows are retained in the artifact.
            compact["root_node_rows"]=[r for r in report["reachable_tree_node_rows"]
                if review.positive(r["ParentItemBonusTreeID"]) in roots]
            compact["reachable_tree_node_count"]=len(nodes)
        print(json.dumps(compact,ensure_ascii=False,sort_keys=True),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",required=True)
    p.add_argument("--build",required=True)
    p.add_argument("--item-id",type=int,nargs="+",required=True)
    a=p.parse_args()
    result=observe(a.root,a.build,set(a.item_id))
    raise SystemExit(0 if result["status"]=="EXACT_SOURCE_PROJECTION_OBSERVED" else 2)
