"""One bounded retained-source replay, not an installed-season admission receipt."""
import argparse,csv,json
from pathlib import Path
from urllib.request import urlopen
import v216_environment_build_coordinator as b

def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        yield from csv.DictReader(f)

def main(root,out):
    build="12.1.5.70961"
    original={}
    for path in sorted((root/".stage_receipts").glob("*.json")):
        r=b.stage_engine._read_receipt(path)
        files={k:(v,root/v) for k,v in r["output_paths"].items()}
        b.stage_engine._verify_outputs(r,files)
        original[path.stem]=r["receipt_sha256"]
    assert len(original)==6
    w=root/"wago";s=root/"source"
    craft={int(r["CraftedItemID"]) for r in rows(w/"CraftingData.csv") if int(r["CraftedItemID"])>0}
    items={int(r["ID"]):r for r in rows(w/"Item.csv") if int(r["ID"]) in craft and
           int(r["ClassID"]) in (2,4) and int(r["InventoryType"]) not in (0,12)}
    fx={int(r["ItemID"]) for r in rows(s/"raw_gear_effect.csv") if int(r["ItemID"]) in items}
    sparse={int(r["ID"]):r for r in rows(w/"ItemSparse.csv")
            if int(r["ID"]) in fx and int(r["ExpansionID"])==11}
    source=[]
    for i,r in sparse.items():
        stat={int(r["StatModifier_bonusStat_"+str(k)]) for k in range(10)}
        kind="selectable_stat_craft" if {24,25}<=stat and int(r["OverallQualityID"])>=3 else "crafted_fixed_gear"
        source.append({"item_id":i,"name":r["Display_lang"],"slot":int(items[i]["InventoryType"]),
                       "acquisition_sources":[{"source":kind}]})
    bounded={"schema":"v163_zero_seed_db2_join_v1","source_provider":"WAGO_TOOLS_PINNED_DB2_WCL_LIVE",
             "build":build,"db2_expansion_id":11,"db2_display_season_id":47,"items":source}
    pool=b.source_gear_pool.compile_pool(bounded,None,w/"ItemSparse.csv",s/"raw_gear_effect.csv",budget_source=None)
    paths={t:s/("raw_"+t+".csv") for t in b.bonus_effect_review.COLUMNS}
    ids=set(sparse)
    review=b.bonus_effect_review.discover(ids,paths)
    research={"build":build,"original_receipts":original,"item_ids":sorted(ids)}
    rel="source/v876_research_bonus_review.json"
    rr=b.stage_engine.execute_stage(root=root,stage_id="v876-research-bonus-review",
        stage_version="v876-bounded-historical-v1",inputs=research,outputs={"review":rel},
        execute=lambda:b.stage_engine._atomic_write(root/rel,b.canonical(review).encode("utf8")))
    limit=b._review_equipment_limit_sources(root=root,build=build,ids=ids,
            table_paths=paths,bonus_receipt=rr["receipt_sha256"])
    scope=b._crafted_effect_scope(pool,review)
    graph=b._discover_equipment_limit_sources(ids,paths)
    projection=b._project_crafted_variant_sources(scope,w/"CraftingData.csv",w/"ItemSparse.csv",paths,graph)
    calls=[]
    def transport(req,timeout):
        try:
            response=urlopen(req,timeout=min(timeout,30))
            calls.append({"url":req.full_url,"status":response.status})
            return response
        except OSError as exc:
            calls.append({"url":req.full_url,"error_type":type(exc).__name__,
                          "http_status":getattr(exc,"code",None)})
            raise
    categories=b.refresh_equipment_limit_categories(root=root,build=build,limit_review=limit,transport=transport)
    projected=None;facts=None
    if categories["status"]=="EQUIPMENT_LIMIT_CATEGORY_SOURCE_OBSERVED":
        fact_rel=categories["category_source_stage"]["output_paths"]["categories"]
        facts=json.loads((root/fact_rel).read_text("utf8"))
        projected=b._project_inherent_fixed_craft_inputs(projection,facts)
    result={"build":build,"scope":"BOUNDED_RETAINED_RAW_NOT_INSTALLED_A7",
        "raw_count":len(ids),"scoped_count":len(scope),"original_receipts":original,
        "projection_items":projection["items"],"category_status":categories["status"],
        "category_facts":facts,"input_projection":projected,"http":calls,"native_calls":0,
        "admitted_to_user_catalog":False}
    out.mkdir(parents=True,exist_ok=True)
    (out/"V876_CRAFTED_LIMIT_REPLAY.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
    print(json.dumps({"raw_count":len(ids),"scoped_count":len(scope),
        "simple_roots":sum(r["simple_item_root_options_observed"] for r in projection["items"]),
        "category_status":categories["status"],"input_projection":projected,
        "http":calls,"native_calls":0},ensure_ascii=False))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    main(a.root,a.out)
