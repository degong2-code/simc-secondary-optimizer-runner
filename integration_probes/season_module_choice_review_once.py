"""Project a reviewed independent token-list choice model from sealed trait rows.

This is a build-time research adapter, not a universal gameplay rule engine.
The review pins the exact graph and source; required nodes derive from the
existing reviewed assignments. No content/node/entry ID is embedded in code.
Only the specific reviewed shape (complete existing chain, independent extra
singleton leaves, rank one) is emitted; novel structures remain research.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules
import season_module_registration as registration


def need(ok, code):
    if not ok:
        raise ValueError(code)


def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def generate(old, old_digest, graph_raw, trait_raw, review):
    need(old_digest == review["predecessor_sha256"], "CHOICE_REVIEW_PREDECESSOR_CHANGED")
    need(hashlib.sha256(graph_raw).hexdigest() == review["graph_sha256"],
         "CHOICE_REVIEW_GRAPH_CHANGED")
    need(git_blob(trait_raw) == review["trait_source"]["blob_sha"],
         "CHOICE_REVIEW_TRAIT_SOURCE_CHANGED")
    need(review["trait_source"] in old["source_evidence"], "CHOICE_REVIEW_TRAIT_SOURCE_UNPINNED")
    need(review["shape"] == "COMPLETE_OBSERVED_CHAIN_AND_INDEPENDENT_SINGLETON_LEAVES",
         "CHOICE_REVIEW_SHAPE_UNSUPPORTED")
    graph=json.loads(graph_raw)
    need(not any(graph["unresolved_reference_ids"].values()), "CHOICE_REVIEW_UNRESOLVED_REFERENCES")
    rows=graph["rows"]
    nodes={int(r["ID"]):r for r in rows["TraitNode"]}
    entries={int(r["ID"]):r for r in rows["TraitNodeEntry"]}
    definitions={int(r["ID"]):r for r in rows["TraitDefinition"]}
    by_node={n:[] for n in nodes}
    entry_node={}
    for row in rows["TraitNodeXTraitNodeEntry"]:
        n,e=int(row["TraitNodeID"]),int(row["TraitNodeEntryID"])
        need(n in nodes and e in entries and e not in entry_node,"CHOICE_REVIEW_LINK_INVALID")
        entry_node[e]=n
        by_node[n].append((int(row.get("_Index",row.get("Index","-1"))),e))
    need(set(entry_node)==set(entries) and all(by_node.values()),"CHOICE_REVIEW_LINK_INCOMPLETE")
    option=review["option_key"]
    sequences=[]
    for variant in old["variants"]:
        need(set(variant["assignments"])=={option},"CHOICE_REVIEW_OPTION_SCOPE")
        parts=variant["assignments"][option].split("/")
        need(all(re.fullmatch(r"[1-9][0-9]*:1",p) for p in parts),"CHOICE_REVIEW_RANK_UNSUPPORTED")
        entry_ids=[int(p.split(":")[0]) for p in parts]
        need(all(e in entry_node for e in entry_ids),"CHOICE_REVIEW_ENTRY_UNRESOLVED")
        sequences.append([entry_node[e] for e in entry_ids])
    required=sequences[0]
    need(len(set(required))==len(required) and all(s==required for s in sequences),
         "CHOICE_REVIEW_PREDECESSOR_SCOPE_AMBIGUOUS")
    optional=sorted(set(nodes)-set(required),key=lambda n:(int(nodes[n]["PosY"]),int(nodes[n]["PosX"]),n))
    need(len(required)==review["required_group_count"] and len(optional)==review["optional_group_count"],
         "CHOICE_REVIEW_GROUP_SCOPE_CHANGED")
    edges=[(int(r["LeftTraitNodeID"]),int(r["RightTraitNodeID"]),int(r["Type"]))
           for r in rows["TraitEdge"]]
    expected=set(zip(required,required[1:]))
    need(all(kind in (2,3) and left in required for left,right,kind in edges),
         "CHOICE_REVIEW_EDGE_UNSUPPORTED")
    need({(l,r) for l,r,_ in edges if r in required}==expected
         and all(sum(r==n for _,r,_ in edges)==1 for n in optional)
         and len(edges)==len(expected)+len(optional),"CHOICE_REVIEW_EDGE_SCOPE_CHANGED")
    # This source-reviewed shape contains no linked explicit costs. Never
    # infer free purchases: the review describes target unlock assumptions.
    need(not any(rows.get(k) for k in ("TraitNodeGroup","TraitNodeGroupXTraitNode",
         "TraitNodeEntryXTraitCond","TraitNodeXTraitCost","TraitNodeGroupXTraitCost",
         "TraitNodeEntryXTraitCost")),"CHOICE_REVIEW_ADDITIONAL_SEMANTICS")
    # Decode the pinned SimC generated row shape, not a name/ID lookup table.
    # Match the first 13 numeric fields and verify all identities with DB2.
    names={}
    pattern=re.compile(r'^\s*\{\s*((?:-?\d+\s*,\s*){13})"([^"\\]*)"\s*,')
    for line in trait_raw.decode("utf8").splitlines():
        m=pattern.match(line)
        if not m:
            continue
        fields=[int(x) for x in m.group(1).split(",") if x.strip()]
        entry=fields[2]
        if entry not in entries:
            continue
        e=entries[entry]
        definition=definitions[int(e["TraitDefinitionID"])]
        need(entry not in names and fields[3]==entry_node[entry] and fields[4]==1
             and int(e["MaxRanks"])==1 and fields[7]==int(definition["SpellID"])
             and fields[1]==0,"CHOICE_REVIEW_SIMC_DB2_IDENTITY_MISMATCH")
        names[entry]=m.group(2)
    need(set(names)==set(entries),"CHOICE_REVIEW_SIMC_NAME_UNRESOLVED")
    labels=review.get("localized_labels",{})
    need(set(labels)<=set(names.values()),"CHOICE_REVIEW_LABEL_NOT_IN_SOURCE")
    groups=[]
    for i,n in enumerate(required+optional):
        mandatory=n in required
        node=nodes[n]
        records=sorted(by_node[n])
        need(len({index for index,_ in records})==len(records)
             and all(index>=0 for index,_ in records)
             and ((node["Type"]=="2" and len(records)>1 and mandatory)
                  or (node["Type"]=="0" and len(records)==1)),
             "CHOICE_REVIEW_NODE_TYPE_UNSUPPORTED")
        choices=[{"label":labels.get(names[e],names[e]),"token":str(e)+":1"} for _,e in records]
        label=("기본 선택 "+str(i+1)) if mandatory else ("추가 강화 "+str(i+1-len(required)))
        groups.append({"id":"node_"+str(n),"label":label,"required":mandatory,"choices":choices})
    doc={k:old[k] for k in ("module_key","label","game_build","simc_revision",
                            "off_state","static_CHMV_policy","source_evidence")}
    doc.update(schema=modules.CHOICE_SCHEMA,definition_id=review["definition_id"],
               adapter="REVIEWED_ORDERED_TOKEN_LIST",choice_model={
        "option_key":option,"separator":"/","groups":groups,"scope_label":review["scope_label"],
        "review_evidence":{"graph_sha256":review["graph_sha256"],"references":review["references"]},
        "supersedes":[old["definition_id"]]})
    modules._validate(doc,doc["definition_id"])
    for variant in old["variants"]:
        need(modules.variant_from_assignments(doc,variant["assignments"]) is not None,
             "CHOICE_REVIEW_PREDECESSOR_NOT_PRESERVED")
    count=1
    for g in groups:
        count*=len(g["choices"])+(0 if g["required"] else 1)
    return doc,{"group_count":len(groups),"entry_count":len(entries),"theoretical_selection_count":count,
                "enumerated_variants":0,"predecessor_variants_preserved":len(old["variants"])}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--review",type=pathlib.Path,required=True)
    p.add_argument("--observation",type=pathlib.Path,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    review=json.loads(a.review.read_text("utf8"))
    old,digest=modules.load(review["predecessor_definition_id"])
    receipt=json.loads((a.observation/"receipt.json").read_text("utf8"))
    need(receipt["status"]=="SCOPED_RELATIONS_OBSERVED"
         and receipt["game_build"]==old["game_build"] and receipt["simc_revision"]==old["simc_revision"]
         and receipt["definition_sha256"]==digest,"CHOICE_REVIEW_OBSERVATION_SCOPE_MISMATCH")
    graph=(a.observation/"graph.json").read_bytes()
    source=review["trait_source"]
    url="https://raw.githubusercontent.com/simulationcraft/simc/"+old["simc_revision"]+"/"+source["path"]
    with urllib.request.urlopen(url,timeout=45) as response:
        need(response.status==200 and response.geturl()==url,"CHOICE_REVIEW_SOURCE_HTTP")
        raw=response.read(4*1024*1024+1)
    need(len(raw)<=4*1024*1024,"CHOICE_REVIEW_SOURCE_SIZE")
    doc,summary=generate(old,digest,graph,raw,review)
    a.out.mkdir(parents=True,exist_ok=True)
    registered=registration.register(doc,root=a.out/"registry")
    output={**summary,**registered,"game_build":old["game_build"],"simc_revision":old["simc_revision"],
            "source_graph_sha256":review["graph_sha256"],"new_game_db2_requests":0,
            "new_simc_source_requests":1,"native_calls":0}
    (a.out/"receipt.json").write_text(json.dumps(output,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print("REVIEWED_CHOICE_MODEL_RECEIPT",json.dumps(output,ensure_ascii=False,sort_keys=True))


if __name__=="__main__":
    main()
