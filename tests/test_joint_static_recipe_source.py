"""Selected source relation and exact old raw-stage reuse; no Native/network."""
import csv
import json
import pathlib
import tempfile
import unittest
from urllib.parse import urlencode

import joint_static_recipe_source as src
import v217_stage_execution_engine as stages

BUILD="99.1.2.34567"

def fixture(root):
    paths={t:root/(t+".csv") for t in src.TABLES}
    data={
      "CraftingData":[dict(ID=1,CraftedItemID=777001,Type=0,ItemBonusTreeID=400)],
      "SpellEffect":[dict(ID=2,Effect=288,EffectMiscValue_0=1,DifficultyID=0,SpellID=500)],
      "ModifiedCraftingSpellSlot":[dict(ID=3,SpellID=500,ModifiedCraftingReagentSlotID=600,Slot=1,ReagentCount=1)],
      "ModifiedCraftingReagentSlot":[dict(ID=600,ReagentType=0,PlayerConditionID=0,Flags=0)],
      "MCRSlotXMCRCategory":[dict(ID=4,ModifiedCraftingReagentSlotID=600,ModifiedCraftingCategoryID=700)],
      "ModifiedCraftingReagentItem":[dict(ID=5,ModifiedCraftingCategoryID=700,Flags=0,ItemContextOffset=0,ItemBonusTreeID=800)],
      "CraftingReagentQuality":[dict(ID=6,ModifiedCraftingCategoryID=700,ItemID=900,CurrencyTypesID=0,OrderIndex=0,MaxDifficultyAdjustment=0,ReagentEffectPct=100)],
      "ItemBonusTreeNode":[dict(ID=7,ParentItemBonusTreeID=800,ChildItemBonusListID=1000,
          ChildItemBonusTreeID=0,ChildItemBonusListGroupID=0,ChildItemLevelSelectorID=0,ItemContext=0,
          ItemCreationContextGroupID=0,Flags=0,IblGroupPointsModSetID=0,MinMythicPlusLevel=0,MaxMythicPlusLevel=0)],
      "ItemBonus":[dict(ID=8,ParentItemBonusListID=1000,Type=25,Value_0=32,Value_1=100,Value_2=0,Value_3=0,OrderIndex=0),
                   dict(ID=9,ParentItemBonusListID=1000,Type=25,Value_0=36,Value_1=100,Value_2=0,Value_3=0,OrderIndex=1)]}
    def write(table):
        with paths[table].open("w",newline="",encoding="utf8") as f:
            w=csv.DictWriter(f,fieldnames=list(data[table][0]));w.writeheader();w.writerows(data[table])
    for t in paths:write(t)
    return paths,data,write

class JointRecipeSource(unittest.TestCase):
    def test_selected_source_scope_and_pending(self):
        with tempfile.TemporaryDirectory() as d:
            paths,data,write=fixture(pathlib.Path(d))
            rows=src.project(paths,[777001,777002])
            self.assertEqual(rows[0]["options"][0]["pair"],[32,36])
            self.assertEqual(rows[0]["status"],"SOURCE_RELATION_ONLY")
            self.assertIsNone(rows[0]["numeric_rating"])
            self.assertFalse(rows[0]["exact_level_option_applicability_verified"])
            self.assertEqual(rows[1]["status"],"PENDING")
            for table,key,val in (("ItemBonus","Type",23),("ItemBonus","Value_1",99),
                ("ItemBonusTreeNode","ItemContext",13),("ModifiedCraftingReagentSlot","PlayerConditionID",1),
                ("CraftingReagentQuality","CurrencyTypesID",1)):
                with self.subTest(table=table,key=key):
                    old=data[table][0][key];data[table][0][key]=val;write(table)
                    self.assertEqual(src.project(paths,[777001])[0]["options"],[])
                    data[table][0][key]=old;write(table)
            data["ModifiedCraftingReagentItem"].append(dict(data["ModifiedCraftingReagentItem"][0]))
            write("ModifiedCraftingReagentItem")
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_SOURCE_DUPLICATE"):
                src.project(paths,[777001])

    def test_read_exact_existing_source_stages(self):
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d);paths,_,_=fixture(base)
            root=base/("wago_"+BUILD);root.mkdir()
            def seal(sid,version,inputs,files):
                outputs={k:rel for k,(rel,_) in files.items()}
                def execute():
                    for _,(rel,raw) in files.items():
                        stages._atomic_write(root/rel,raw)
                return stages.execute_stage(root=root,stage_id=sid,stage_version=version,
                    inputs=inputs,outputs=outputs,execute=execute)
            raw=paths["CraftingData"].read_bytes()
            wago={"schema":"v161_wago_zero_seed_csv_snapshot_v1","build":BUILD,"locale":"enUS",
                "tables":{"CraftingData":{"sha256":stages.digest(raw),"bytes":len(raw)}}}
            seal("fresh-wago-db2","v161-normal-collector-1",{},
                {"receipt":("wago/receipt.json",json.dumps(wago).encode()),
                 "CraftingData":("wago/CraftingData.csv",raw)})
            seal("fresh-consumable-simc-spell-effect-source-other","v281-real-other-consumables-v2",{},
                {"spell_effect":("source/v284_SpellEffect.csv",paths["SpellEffect"].read_bytes()),
                 "candidate":("source/v284_simc_consumable_relations.json",
                    json.dumps({"simc_relation_source":{"game_build":BUILD}}).encode())})
            for family,tables in (("crafting",src.CRAFT_TABLES),("bonus",src.BONUS_TABLES)):
                for t in tables:
                    url="https://wago.tools/db2/"+t+"/csv?"+urlencode({"build":BUILD,"locale":"enUS"})
                    seal("season-"+family+"-raw-"+t,"same-build-raw-v1",
                        {"game_build":BUILD,"source_url":url},{"raw":("source/raw_"+t+".csv",paths[t].read_bytes())})
            before={p.relative_to(root).as_posix():stages.digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
            result=src.read_existing(root,BUILD,[777001])
            self.assertEqual(result["items"][0]["options"][0]["bonus_id"],1000)
            self.assertEqual(result,src.read_existing(root,BUILD,[777001]))
            self.assertEqual(set(result["sources"]),set(src.TABLES))
            self.assertFalse(result["numeric_admission"])
            self.assertEqual(before,{p.relative_to(root).as_posix():stages.digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()})
            with self.assertRaisesRegex(ValueError,"ROOT_BUILD_DRIFT"):
                src.read_existing(root,"99.1.2.34568",[777001])
            (root/"source/raw_ItemBonus.csv").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_STAGE_BYTES"):
                src.read_existing(root,BUILD,[777001])

if __name__=="__main__":unittest.main()
