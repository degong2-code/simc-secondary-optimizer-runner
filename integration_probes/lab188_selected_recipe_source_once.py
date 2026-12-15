"""Lab188 exact-build, selected-craft source investigation. No Native, no admission.
Existing v161 HTTP protocol, capped sequential raw acquisition; only scoped rows
and raw CSV hashes exported. Stop at first access/schema failure.
"""
import argparse,csv,hashlib,json,pathlib,time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

BUILD="12.1.7.71423"
IDS={239648,239649,239656,244576}
MAX_TOTAL=220_000_000
MAX_FILE=160_000_000
TABLES=("MCRSlotXMCRCategory","CraftingData","SpellEffect","ModifiedCraftingSpellSlot",
        "ModifiedCraftingReagentSlot","ModifiedCraftingCategory","ModifiedCraftingReagentItem",
        "CraftingReagentQuality","ItemBonusTreeNode","ItemBonusListGroupEntry","ItemBonus")
def save(p,x):
    p.write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf8")
def need(x,msg):
    if not x:raise ValueError(msg)
def integer(r,k):
    return int(r[k])
def fetch(name,raw,r,rp):
    p=raw/(name+".csv")
    url="https://wago.tools/db2/"+name+"/csv?"+urlencode({"build":BUILD,"locale":"enUS"})
    row={"source_url":url,"status":"REQUESTED","bytes":0}
    r["tables"][name]=row;r["http_requests"]+=1;save(rp,r)
    req=Request(url,headers={"User-Agent":"SIMC-Secondary-DB2-Research/1.0","Accept":"text/csv"})
    h=hashlib.sha256();t=time.monotonic()
    try:
        with urlopen(req,timeout=35) as response,p.open("wb") as f:
            row["http_status"]=response.status
            row["content_type"]=response.headers.get("Content-Type")
            row["response_url"]=response.geturl()
            need(response.status==200 and response.geturl().startswith("https://wago.tools/"),"HTTP_SCOPE")
            while True:
                chunk=response.read(262144)
                if not chunk:break
                row["bytes"]+=len(chunk)
                r["download_bytes"]+=len(chunk)
                need(row["bytes"]<=MAX_FILE and r["download_bytes"]<=MAX_TOTAL,"BYTE_LIMIT")
                need(time.monotonic()-t<90,"TABLE_TIME_LIMIT")
                h.update(chunk);f.write(chunk)
        need(row["bytes"]>0,"EMPTY_CSV")
        with p.open(encoding="utf-8-sig",newline="") as f:
            header=next(csv.reader(f))
        need("ID" in header and len(header)==len(set(header)),"CSV_HEADER_INVALID")
        row.update(status="CSV_ACQUIRED",sha256=h.hexdigest(),header=header)
    except Exception as e:
        row.update(status="FAILED",error=type(e).__name__,detail=str(e)[:500])
        if isinstance(e,HTTPError):row["http_status"]=e.code
        raise
    finally:
        row["seconds"]=time.monotonic()-t;save(rp,r)
    return p
def rows(p,keys):
    with p.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        need(set(keys)<=set(reader.fieldnames or ()),"SCHEMA_MISSING:"+p.stem+":"+str(sorted(set(keys)-set(reader.fieldnames or ()))))
        for x in reader:yield x
def filtered(p,keys,predicate):
    return [x for x in rows(p,keys) if predicate(x)]
def main():
    pa=argparse.ArgumentParser();pa.add_argument("--out",type=pathlib.Path,required=True);pa.add_argument("--raw",type=pathlib.Path,required=True);a=pa.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=False);a.raw.mkdir(parents=True,exist_ok=False)
    rp=out/"receipt.json";ep=out/"selected_rows.json"
    r={"schema":"lab188_selected_recipe_source_v1","build":BUILD,"locale":"enUS","scope_ids":sorted(IDS),
       "status":"STARTED","http_requests":0,"download_bytes":0,"native_calls":0,"tables":{},
       "admission":False,"exact_level_and_combined_option_reachability_proven":False}
    evidence={};save(rp,r)
    try:
        p=fetch(TABLES[0],a.raw,r,rp)
        # Index this relatively small table only; do not export unrelated rows.
        links=list(rows(p,("ID","ModifiedCraftingCategoryID","ModifiedCraftingReagentSlotID")))
        p=fetch(TABLES[1],a.raw,r,rp)
        crafts=filtered(p,("ID","CraftedItemID","Type","ItemBonusTreeID"),lambda x:integer(x,"CraftedItemID") in IDS)
        evidence["CraftingData"]=crafts;save(ep,evidence)
        need({integer(x,"CraftedItemID") for x in crafts}==IDS,"MISSING_SELECTED_CRAFT_OUTPUT")
        craft_ids={integer(x,"ID") for x in crafts}
        p=fetch(TABLES[2],a.raw,r,rp)
        # Effect 288 -> CraftingDataID (MiscValue[0]); source schema/rows,
        # not recipe names, drive the recipe spell discovery.
        effects=filtered(p,("ID","SpellID","Effect","EffectMiscValue_0"),lambda x:integer(x,"Effect")==288 and integer(x,"EffectMiscValue_0") in craft_ids)
        evidence["SpellEffect"]=effects;save(ep,evidence)
        need({integer(x,"EffectMiscValue_0") for x in effects}==craft_ids,"CRAFT_RECIPE_SPELL_PENDING")
        spells={integer(x,"SpellID") for x in effects}
        p=fetch(TABLES[3],a.raw,r,rp)
        slots=filtered(p,("ID","SpellID","ModifiedCraftingReagentSlotID","Slot"),lambda x:integer(x,"SpellID") in spells)
        evidence["ModifiedCraftingSpellSlot"]=slots;save(ep,evidence)
        need({integer(x,"SpellID") for x in slots}==spells,"RECIPE_SLOT_PENDING")
        slot_ids={integer(x,"ModifiedCraftingReagentSlotID") for x in slots}
        p=fetch(TABLES[4],a.raw,r,rp)
        slot_rows=filtered(p,("ID","ReagentType","PlayerConditionID"),lambda x:integer(x,"ID") in slot_ids)
        evidence["ModifiedCraftingReagentSlot"]=slot_rows
        chosen_links=[x for x in links if integer(x,"ModifiedCraftingReagentSlotID") in slot_ids]
        evidence["MCRSlotXMCRCategory"]=chosen_links;save(ep,evidence)
        categories={integer(x,"ModifiedCraftingCategoryID") for x in chosen_links}
        p=fetch(TABLES[5],a.raw,r,rp)
        cats=filtered(p,("ID","DisplayName_lang"),lambda x:integer(x,"ID") in categories)
        evidence["ModifiedCraftingCategory"]=cats;save(ep,evidence)
        # No name-based acceptance. Reagent trees from all modifying slots
        # are candidates; exact stat-only leaves and contexts remain separate.
        mod_slots={integer(x,"ID") for x in slot_rows if integer(x,"ReagentType")==0}
        mod_categories={integer(x,"ModifiedCraftingCategoryID") for x in chosen_links if integer(x,"ModifiedCraftingReagentSlotID") in mod_slots}
        p=fetch(TABLES[6],a.raw,r,rp)
        reagents=filtered(p,("ID","ModifiedCraftingCategoryID","ItemBonusTreeID"),lambda x:integer(x,"ModifiedCraftingCategoryID") in mod_categories)
        evidence["ModifiedCraftingReagentItem"]=reagents;save(ep,evidence)
        p=fetch(TABLES[7],a.raw,r,rp)
        quality=filtered(p,("ID","ModifiedCraftingCategoryID","ItemID"),lambda x:integer(x,"ModifiedCraftingCategoryID") in mod_categories)
        evidence["CraftingReagentQuality"]=quality;save(ep,evidence)
        roots={integer(x,"ItemBonusTreeID") for x in reagents+crafts if integer(x,"ItemBonusTreeID")>0}
        p=fetch(TABLES[8],a.raw,r,rp)
        # Bounded graph closure, keep only rows reachable from selected roots.
        by={}
        for x in rows(p,("ID","ParentItemBonusTreeID","ChildItemBonusTreeID","ChildItemBonusListID","ChildItemBonusListGroupID")):
            by.setdefault(integer(x,"ParentItemBonusTreeID"),[]).append(x)
        seen=set();pending=list(roots);nodes=[]
        while pending:
            tree=pending.pop()
            if tree in seen:continue
            need(len(seen)<2048,"TREE_LIMIT")
            seen.add(tree)
            for x in by.get(tree,[]):
                nodes.append(x)
                child=integer(x,"ChildItemBonusTreeID")
                if child>0:pending.append(child)
        evidence["ItemBonusTreeNode"]=nodes;del by
        groups={integer(x,"ChildItemBonusListGroupID") for x in nodes if integer(x,"ChildItemBonusListGroupID")>0}
        bonuses={integer(x,"ChildItemBonusListID") for x in nodes if integer(x,"ChildItemBonusListID")>0}
        p=fetch(TABLES[9],a.raw,r,rp)
        group_rows=filtered(p,("ID","ItemBonusListGroupID","ItemBonusListID"),lambda x:integer(x,"ItemBonusListGroupID") in groups)
        evidence["ItemBonusListGroupEntry"]=group_rows
        bonuses.update(integer(x,"ItemBonusListID") for x in group_rows if integer(x,"ItemBonusListID")>0)
        save(ep,evidence)
        p=fetch(TABLES[10],a.raw,r,rp)
        bonus_rows=filtered(p,("ID","ParentItemBonusListID","Type","Value_0","Value_1","OrderIndex"),lambda x:integer(x,"ParentItemBonusListID") in bonuses)
        evidence["ItemBonus"]=bonus_rows;save(ep,evidence)
        r.update(status="SCOPED_SOURCE_ROWS_ACQUIRED_NOT_ADMITTED",selected_rows={k:len(v) for k,v in evidence.items()},
                 exact_recipe_spell_ids=sorted(spells),modifying_slot_ids=sorted(mod_slots),modifying_category_ids=sorted(mod_categories))
    except Exception as e:
        r.update(status="SOURCE_BLOCKED_OR_PARTIAL",problem=type(e).__name__+":"+str(e)[:500])
        save(ep,evidence)
    finally:
        r["scoped_rows_sha256"]=hashlib.sha256(ep.read_bytes()).hexdigest() if ep.exists() else None
        save(rp,r)
        print("LAB188",json.dumps({k:v for k,v in r.items() if k!="tables"},sort_keys=True),flush=True)
        if r["status"]!="SCOPED_SOURCE_ROWS_ACQUIRED_NOT_ADMITTED":raise SystemExit(3)
if __name__=="__main__":main()
