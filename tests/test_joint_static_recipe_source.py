"""Selected source relation and exact old raw-stage reuse; no Native/network."""
import csv
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch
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

    def test_selected_geometry_reuses_v230_exact_parser_and_sealed_seed(self):
        from tests.test_v230_simc_item_metadata import synthetic_item_data, BUILD, REVISION, OLD
        from tests.test_v229_simc_only_source_seed import raw_sources
        import v229_simc_only_source_seed as seed
        import v230_simc_item_metadata as metadata
        raw=synthetic_item_data()
        expected=metadata.parse_exact(raw,build=BUILD,item_ids=[9001,9012])
        value=src._selected_allocations(raw,BUILD,[9001,9012])
        self.assertEqual(value["items"][0].pop("stat_allocations_from_simc_source"),
            [{"modifier":4,"allocation":100,"socket_factor":"0.0"}])
        self.assertEqual(value["items"][1].pop("stat_allocations_from_simc_source"),[])
        self.assertEqual(value["items"],expected["items"])
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/("wago_"+BUILD);root.mkdir()
            data=raw_sources();data["item_data.inc"]=raw
            original=seed.inventory(data,simc_revision=REVISION,expected_build=BUILD,
                previous_game_build=OLD,expected_git_blob={k:seed.git_blob(v) for k,v in data.items()})
            data[seed.RECEIPT]=json.dumps(original).encode()
            outputs={k:"source/v256_full_pinned_simc/"+k for k in data}
            def execute():
                for k,v in data.items():stages._atomic_write(root/outputs[k],v)
            stages.execute_stage(root=root,stage_id="fresh-v229-full-item-data-for-one-spec",
                stage_version="v229-reuse-three-download-one-v1",inputs={},outputs=outputs,execute=execute)
            with patch.object(src,"_selected_allocations",wraps=src._selected_allocations) as parse:
                result=src.read_selected_geometry(root,BUILD,[9001,9012])
                self.assertEqual(result["items"][0]["stat_allocations_from_simc_source"][0]["allocation"],100)
                self.assertEqual(result["simc_revision"],REVISION)
                second=src.read_selected_geometry(root,BUILD,[9012,9001])
                self.assertEqual(result,second)
                second["items"][0]["stat_allocations_from_simc_source"][0]["allocation"]=0
                self.assertEqual(result,src.read_selected_geometry(root,BUILD,[9001,9012]))
                self.assertEqual(parse.call_count,1)
                # A new selected scope needs a new parse.
                src.read_selected_geometry(root,BUILD,[9001])
                self.assertEqual(parse.call_count,2)
                # Same selected scope must still reject raw drift on a hit.
                (root/outputs["item_data.inc"]).write_bytes(raw+b"\n")
                with self.assertRaisesRegex(ValueError,"BLOB_DRIFT"):
                    src.read_selected_geometry(root,BUILD,[9001])
                self.assertEqual(parse.call_count,2)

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
            with patch.object(src,"project",wraps=src.project) as parse:
                result=src.read_existing(root,BUILD,[777001])
                self.assertEqual(result["items"][0]["options"][0]["bonus_id"],1000)
                second=src.read_existing(root,BUILD,[777001])
                self.assertEqual(result,second)
                second["items"][0]["options"][0]["pair"][0]=999
                self.assertEqual(result,src.read_existing(root,BUILD,[777001]))
                self.assertEqual(parse.call_count,1)
                src.read_existing(root,BUILD,[777001,777002])
                self.assertEqual(parse.call_count,2)
            # Both paths own the same sealed SpellEffect bytes. A cold
            # recipe projection can use the shared rows, but not skip its
            # original receipt verification or change the result digest.
            raw_path=root/"source/v284_SpellEffect.csv"
            raw_sha=stages.digest(raw_path.read_bytes())
            scope={}
            with patch.object(src,"_RECIPE_PROJECTIONS",src._ProjectionMemo()), \
                 src.shared_spell_effect_scan(scope):
                src.rows(raw_path,("SpellID",),lambda r:int(r["SpellID"])==501,
                    large=True,_expected_raw_sha=raw_sha,_first_filter=("SpellID",{501}))
                with patch.object(src,"_csv_source",wraps=src._csv_source) as scans, \
                     patch.object(src,"_subset",wraps=src._subset) as auth:
                    observed=src.read_existing(root,BUILD,[777001])
                    self.assertEqual(observed,result)
                    self.assertNotIn(raw_path,[c.args[0] for c in scans.call_args_list])
                    self.assertEqual(auth.call_count,9)
                raw=raw_path.read_bytes();raw_path.write_bytes(raw+b"\n")
                with self.assertRaisesRegex(ValueError,"ORIGINAL_STAGE_BYTES"):
                    src.read_existing(root,BUILD,[777001])
                raw_path.write_bytes(raw)
            self.assertEqual(set(result["sources"]),set(src.TABLES))
            self.assertFalse(result["numeric_admission"])
            self.assertEqual(before,{p.relative_to(root).as_posix():stages.digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()})
            with self.assertRaisesRegex(ValueError,"ROOT_BUILD_DRIFT"):
                src.read_existing(root,"99.1.2.34568",[777001])
            (root/"source/raw_ItemBonus.csv").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_STAGE_BYTES"):
                src.read_existing(root,BUILD,[777001])

    def test_parsed_bytes_must_match_authenticated_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            paths,data,write=fixture(pathlib.Path(d))
            shas={t:stages.digest(p.read_bytes()) for t,p in paths.items()}
            plain=src.project(paths,[777001])
            self.assertEqual(plain,src.project(paths,[777001],_expected_raw_shas=shas))
            # Different valid recipe bytes, same file length, same identity scope.
            data["ItemBonus"][0]["Value_0"]=40
            write("ItemBonus")
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT:ItemBonus"):
                src.project(paths,[777001],_expected_raw_shas=shas)

    def test_memo_is_bounded_and_never_retains_failed_projection(self):
        memo=src._ProjectionMemo(limit=2)
        calls=[]
        def compute(k):
            calls.append(k)
            return {"key":k}
        self.assertEqual(memo.get_or_compute("a",lambda:compute("a")),{"key":"a"})
        memo.get_or_compute("b",lambda:compute("b"))
        memo.get_or_compute("a",lambda:compute("a"))
        memo.get_or_compute("c",lambda:compute("c"))
        self.assertEqual(list(memo._entries),["a","c"])
        self.assertEqual(calls,["a","b","c"])
        def bad():
            raise ValueError("invalid source")
        with self.assertRaisesRegex(ValueError,"invalid source"):
            memo.get_or_compute("d",bad)
        self.assertNotIn("d",memo._entries)
        memo.get_or_compute("b",lambda:compute("b"))
        self.assertEqual(calls,["a","b","c","b"])
        self.assertEqual(len(memo._entries),2)

    def test_spell_effect_prefilter_preserves_dictreader_results_and_failures(self):
        fields=("Effect","EffectMiscValue_0","DifficultyID","SpellID")
        effect=src.recipes.CRAFT_EFFECT
        def predicate(row):
            return (int(row["Effect"])==effect and
                    int(row["EffectMiscValue_0"]) in {321,322} and
                    int(row["DifficultyID"])==0)
        prefilter={"_first_filter":("Effect",effect)}
        head="ID,Effect,EffectMiscValue_0,DifficultyID,SpellID"
        fixtures=[
            [head,"1,6","2,999",f"3,{effect},321,0,4"],
            [head,"1,6",""],
            [head,"1"],
            [head,"1,wrong"],
            ["ID,Effect,Effect,EffectMiscValue_0,DifficultyID,SpellID",
             f"1,6,{effect},321,0,3"],
            [head,f"1,{effect},321,0,3,extra"],
            [head,f"1,{effect},321,0"],
            [head,f"1,{effect},321,0,3",f"1,{effect},321,0,3"],
            [head+",Extra",f'1,{effect},321,0,3,"a\nb,c"'],
            [head,f"1,{effect},321"],
            ["ID,Effect","1,6"]]
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"SpellEffect.csv"
            def outcome(extra):
                try:
                    return ("OK",src.rows(path,fields,predicate,large=True,**extra))
                except (ValueError,TypeError) as exc:
                    return (type(exc).__name__,str(exc))
            for lines in fixtures:
                with self.subTest(lines=lines):
                    path.write_bytes(("\n".join(lines)+"\n").encode("utf-8-sig"))
                    self.assertEqual(outcome({}),outcome(prefilter))
            # Hash check must run even if every row is filtered out.
            path.write_text(head+"\n1,6\n",encoding="utf8")
            expected=stages.digest(path.read_bytes())
            self.assertEqual(src.rows(path,fields,predicate,large=True,
                _expected_raw_sha=expected,**prefilter),[])
            path.write_text(head+"\n1,7\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT"):
                src.rows(path,fields,predicate,large=True,
                    _expected_raw_sha=expected,**prefilter)

    def test_flask_membership_prefilter_preserves_raw_rows_and_failures(self):
        fields=("SpellID","Effect")
        selected={11,13}
        predicate=lambda r:int(r["SpellID"]) in selected
        header="ID,SpellID,Effect"
        fixtures=[
            [header,"1,7,0","2,11,6","3,13,6","4,99,0"],
            [header,"1,7","2,11",""],
            [header,"1"],[header,"1,wrong"],
            ["ID,SpellID,SpellID,Effect","1,99,11,6"],
            [header,"1,13,6,extra"],
            [header,"1,11,6","1,13,6"],
            [header,"0,99,6","-2,11,6"],
            [header+",Extra",'1,13,6,"a\nb,c"'],
            ["ID,Effect","1,6"],
        ]
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"SpellEffect.csv"
            def outcome(**kw):
                try:return ("OK",src.rows(path,fields,predicate,large=True,**kw))
                except (ValueError,TypeError) as exc:return (type(exc).__name__,str(exc))
            for lines in fixtures:
                with self.subTest(lines=lines):
                    path.write_bytes(("\n".join(lines)+"\n").encode("utf-8-sig"))
                    self.assertEqual(outcome(),outcome(_first_filter=("SpellID",selected)))
            path.write_text(header+"\n1,7,6\n",encoding="utf8")
            expected=stages.digest(path.read_bytes())
            self.assertEqual(src.rows(path,fields,predicate,large=True,
                _expected_raw_sha=expected,_first_filter=("SpellID",selected)),[])
            path.write_text(header+"\n1,8,6\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"JOINT_CRAFT_PARSED_SOURCE_BYTES_DRIFT"):
                src.rows(path,fields,predicate,large=True,
                    _expected_raw_sha=expected,_first_filter=("SpellID",selected))

    def test_spell_effect_prefilter_preserves_complete_projection(self):
        with tempfile.TemporaryDirectory() as d:
            paths,data,write=fixture(pathlib.Path(d))
            data["SpellEffect"].extend(
                dict(ID=100+i,Effect=6,EffectMiscValue_0=1,DifficultyID=0,SpellID=501)
                for i in range(100))
            write("SpellEffect")
            shas={t:stages.digest(p.read_bytes()) for t,p in paths.items()}
            optimized=src.project(paths,[777001,777002],_expected_raw_shas=shas)
            original=src.rows
            def no_prefilter(*args,**kwargs):
                kwargs.pop("_first_filter",None)
                return original(*args,**kwargs)
            with patch.object(src,"rows",side_effect=no_prefilter):
                baseline=src.project(paths,[777001,777002],_expected_raw_shas=shas)
            self.assertEqual(optimized,baseline)
            self.assertEqual(optimized[0]["options"][0]["bonus_id"],1000)

    def test_shared_spell_effect_scan_exact_sources_and_fallback(self):
        # Raw parsing contract: no database/network or Native.
        effect=src.recipes.CRAFT_EFFECT
        fields=("Effect","EffectMiscValue_0","DifficultyID","SpellID")
        head="ID,Effect,EffectMiscValue_0,DifficultyID,SpellID"
        fixtures=[
            [head,"1,6,0,0,11",f"2,{effect},321,0,12",f"3,{effect},322,0,12"],
            [head,"1,6,0,0,11",f"2,0{effect},321,0,12,extra"],
            [head+",Extra",'1,6,0,0,11,"a,b"',f'2,{effect},321,0,12,"a\nb"'],
            [head,"1,bad,0,0,11",f"2,{effect},321,0,12"],
            [head,"1,6,0,0,11",f"2,{effect},321,0,12",f"2,{effect},322,0,12"],
            ["ID,Effect,Effect,EffectMiscValue_0,DifficultyID,SpellID",
                f"1,6,{effect},321,0,11"],
        ]
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"SpellEffect.csv"
            def flask(sha):
                return src.rows(path,("SpellID",),lambda r:int(r["SpellID"])==11,
                    large=True,_expected_raw_sha=sha,_first_filter=("SpellID",{11}))
            def craft(sha):
                return src.rows(path,fields,lambda r:int(r["Effect"])==effect and
                    int(r["EffectMiscValue_0"]) in (321,322) and int(r["DifficultyID"])==0,
                    large=True,_expected_raw_sha=sha,_first_filter=("Effect",effect))
            def outcome(fn):
                try:return ("OK",fn())
                except (ValueError,TypeError) as exc:return (type(exc).__name__,str(exc))
            for n,lines in enumerate(fixtures):
                with self.subTest(n=n):
                    path.write_bytes(("\n".join(lines)+"\n").encode("utf-8-sig"))
                    sha=stages.digest(path.read_bytes())
                    baseline=(outcome(lambda:flask(sha)),outcome(lambda:craft(sha)))
                    scope={}
                    with src.shared_spell_effect_scan(scope), \
                         patch.object(src,"_csv_source",wraps=src._csv_source) as scans:
                        candidate=(outcome(lambda:flask(sha)),outcome(lambda:craft(sha)))
                    self.assertEqual(candidate,baseline)
                    self.assertIsNone(src._SPELL_EFFECT_SHARE.get())
                    if n<3:self.assertEqual(scans.call_count,1)
                    if n in (3,5):self.assertEqual(scans.call_count,2)
            path.write_text(head+"\n1,6,0,0,11\n"+f"2,{effect},321,0,12\n")
            sha=stages.digest(path.read_bytes());saved=path.read_bytes()
            with src.shared_spell_effect_scan({}):
                flask(sha)
                path.write_bytes(saved.replace(b"321",b"323"))
                with self.assertRaisesRegex(ValueError,"PARSED_SOURCE_BYTES_DRIFT"):
                    craft(sha)
                # Different valid source SHA cannot use the old projection.
                changed=stages.digest(path.read_bytes())
                with patch.object(src,"_csv_source",wraps=src._csv_source) as scans:
                    self.assertEqual(craft(changed),[])
                    self.assertEqual(scans.call_count,1)
            path.write_bytes(saved)
            with src.shared_spell_effect_scan({}),patch.object(src,"_MAX_SHARED_EFFECT_ROWS",0), \
                 patch.object(src,"_csv_source",wraps=src._csv_source) as scans:
                flask(sha);self.assertEqual(craft(sha)[0]["ID"],"2")
                self.assertEqual(scans.call_count,2)
            with self.assertRaisesRegex(ValueError,"fixture"):
                with src.shared_spell_effect_scan({}):
                    raise ValueError("fixture")
            self.assertIsNone(src._SPELL_EFFECT_SHARE.get())

    def test_geometry_git_blob_hash_matches_original_seed_identity(self):
        import v229_simc_only_source_seed as seed
        import random
        rng=random.Random(4403)
        for size in (0,1,31,32,63,64,65,1024,4097,1000000):
            with self.subTest(size=size):
                raw=rng.randbytes(size)
                self.assertEqual(src._git_blob_without_copy(raw),seed.git_blob(raw))
        raw=b"0123456789abcdef"*1875000
        self.assertLessEqual(len(raw),seed.MAX_ITEM_FILE)
        self.assertEqual(src._git_blob_without_copy(raw),seed.git_blob(raw))
        self.assertNotEqual(src._git_blob_without_copy(raw),src._git_blob_without_copy(raw[:-1]+b"g"))

if __name__=="__main__":unittest.main()
