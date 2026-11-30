"""P3-AU: one source-only ordinary gear join in the normal Environment Build.

These tests use synthetic CSV/HTTP, not live Wago or actual Native G.
"""
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v216_environment_build_coordinator as build


class Response(io.BytesIO):
    status=200
    def __enter__(self):
        return self
    def __exit__(self,*exc):
        self.close()


class FreshOrdinaryGearSource(unittest.TestCase):
    BUILD="12.2.0.99999"

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.wago=self.root/"wago"
        self.wago.mkdir()
        self.item_id=299901

    def write_csv(self,name,fields,rows):
        with (self.wago/name).open("w",encoding="utf8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def source(self,expansion=11,inventory=13):
        row={"schema":"v163_zero_seed_db2_join_v1",
             "source_provider":"WAGO_TOOLS_PINNED_DB2_WCL_LIVE",
             "build":self.BUILD,"db2_expansion_id":11,
             "db2_display_season_id":47,
             "old_item_catalog_imported":False,
             "items":[{"item_id":self.item_id,
                       "name":"Current raid plain one-hand sword",
                       "slot":inventory,
                       "acquisition_sources":[
                           {"source":"raid_journal",
                            "season_evidence":"DB2_DISPLAY_SEASON_MATCH",
                             "display_season_id":47,
                             "journal_instance_id":301,
                             "journal_encounter_id":302}]}]}
        path=self.root/"v163_source.json"
        path.write_text(json.dumps(row),encoding="utf8")
        self.write_csv("Item.csv",
                       ["ID","ClassID","SubclassID","InventoryType"],
                       [{"ID":self.item_id,"ClassID":4 if inventory==12 else 2,
                         "SubclassID":0 if inventory==12 else 7,
                         "InventoryType":inventory}])
        self.write_csv("ItemSparse.csv",
                       ["ID","Display_lang","InventoryType","ExpansionID",
                        "ItemSet","OverallQualityID","AllowableClass",
                        "StatModifier_bonusStat_0"],
                       [{"ID":self.item_id,"Display_lang":"Source plain sword",
                         "InventoryType":inventory,"ExpansionID":expansion,
                         "ItemSet":0,"OverallQualityID":4,
                         "AllowableClass":-1,
                         "StatModifier_bonusStat_0":4}])
        return {"candidate_path":str(path),
                "stage":{"receipt_sha256":"a"*64}}

    def test_combined_catalog_reuses_one_sparse_scan_and_preserves_outputs(self):
        linked=self.source()
        source=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        item=self.wago/"Item.csv"
        sparse=self.wago/"ItemSparse.csv"
        effect=self.root/"effects.csv"
        effect.write_bytes(b"ID,ItemID,ItemEffectID\n")
        old_pool=build.source_gear_pool.compile_pool(
            source,None,sparse,effect,budget_source=None)
        old_compact=build.compact_gear_db.build(old_pool,item,sparse)
        read_csv=build.source_gear_pool.read_csv
        def no_second_sparse(path,columns):
            self.assertNotEqual(Path(path),sparse)
            return read_csv(path,columns)
        with mock.patch.object(build.source_gear_pool,"read_csv",
                               side_effect=no_second_sparse), mock.patch.object(
            build.compact_gear_db,"extract",wraps=build.compact_gear_db.extract) as extract:
            pool,compact=build.compact_gear_db.compile_catalog(
                source,None,item,sparse,effect)
        self.assertEqual(pool,old_pool)
        self.assertEqual(compact,old_compact)
        self.assertEqual(build.product_gear_db.from_v166(compact),
                         build.product_gear_db.from_v166(old_compact))
        self.assertEqual([Path(c.args[0]) for c in extract.call_args_list],
                         [sparse,item])

    def test_same_build_source_join_sealed_and_reused_zero_http(self):
        linked=self.source()
        urls=[]
        def transport(request,timeout):
            urls.append(request.full_url)
            self.assertEqual(timeout,75)
            self.assertIn("ItemXItemEffect/csv",request.full_url)
            self.assertIn("12.2.0.99999",request.full_url)
            return Response(b"ID,ItemID,ItemEffectID\n")
        args={"stage_root":self.root,"wago_folder":self.wago,
              "build":self.BUILD,"linked":linked,"transport":transport}
        first=build._fresh_ordinary_gear_source_stage(**args)
        second=build._fresh_ordinary_gear_source_stage(**args)
        self.assertEqual(first["status"],"FRESH_GEAR_PLAIN_CANDIDATES_SOURCE_ONLY")
        self.assertEqual(first["network_calls_by_stage"],1)
        self.assertEqual(first["plain_candidate_count"],1)
        self.assertEqual(first["plain_weapon_candidate_count"],1)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(len(urls),1)
        self.assertEqual(first["source_stage"]["status"],"EXECUTED_AND_SEALED")
        self.assertEqual(second["source_stage"]["status"],"REUSED_VERIFIED")
        self.assertFalse(first["season_representative_verified"])
        self.assertFalse(first["seasonal_G_verified"])
        candidate=json.loads(Path(first["candidate_path"]).read_text())
        self.assertEqual(candidate["item_count"],1)
        self.assertEqual(candidate["items"][0]["item_id"],self.item_id)
        self.assertEqual(candidate["items"][0]["category"],
                         "plain_representative_candidate")
        pool=json.loads((self.root/"source"/
                         "v254_fresh_ordinary_gear_v165_pool.json").read_text())
        self.assertIsNone(pool["consumable_budget_reference"])
        self.assertIsNone(pool["G"])
        self.assertIsNone(pool["B"])
        self.assertIsNone(pool["T"])
        self.assertEqual(pool["supplementary_localbots_status"],
                         "OPTIONAL_SOURCE_NOT_COLLECTED")

    def test_old_expansion_or_wrong_v163_build_never_becomes_gear(self):
        linked=self.source(expansion=7)
        calls=[]
        def transport(request,timeout):
            calls.append(request.full_url)
            return Response(b"ID,ItemID,ItemEffectID\n")
        result=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,
            build=self.BUILD,linked=linked,transport=transport)
        self.assertEqual(result["status"],"FRESH_GEAR_SOURCE_OR_JOIN_PENDING")
        self.assertIsNone(result["candidate_path"])
        self.assertFalse(result["season_representative_verified"])
        self.assertEqual(len(calls),1)
        linked=self.source()
        with self.assertRaisesRegex(
                build.EnvironmentBuildBlocked,
                "V216_FRESH_GEAR_V163_SOURCE_MISMATCH"):
            build._fresh_ordinary_gear_source_stage(
                stage_root=self.root,wago_folder=self.wago,
                build="12.2.0.99998",linked=linked,transport=transport)
        self.assertEqual(len(calls),1)

    def test_trinket_only_source_stays_pending_not_ordinary_pool(self):
        linked=self.source(inventory=12)
        calls=[]
        def transport(request,timeout):
            calls.append(request.full_url)
            return Response(b"ID,ItemID,ItemEffectID\n")
        result=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,
            build=self.BUILD,linked=linked,transport=transport)
        self.assertEqual(result["status"],
                         "FRESH_GEAR_PLAIN_CANDIDATES_NOT_FOUND_PENDING")
        self.assertEqual(result["item_count"],1)
        self.assertEqual(result["plain_candidate_count"],0)
        self.assertEqual(result["plain_weapon_candidate_count"],0)
        self.assertEqual(result["plain_armor_candidate_count"],0)
        self.assertIsNotNone(result["candidate_path"])
        self.assertFalse(result["season_representative_verified"])
        self.assertEqual(len(calls),1)

    def test_v697_reuses_sealed_effect_and_adds_only_public_delve_loot(self):
        linked=self.source()
        original=json.loads(Path(linked["candidate_path"]).read_text())
        original["full_season_completeness_confirmed"]=False
        Path(linked["candidate_path"]).write_text(json.dumps(original),"utf8")
        extra=[(299902,"Delve trinket",12),(299903,"Delve effect ring",11),
               (299904,"Delve plain armor",5)]
        with (self.wago/"Item.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,4,0,slot] for iid,_,slot in extra])
        with (self.wago/"ItemSparse.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,name,slot,11,0,4,-1,4]
                                    for iid,name,slot in extra])
        args=dict(stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
                  linked=linked)
        calls=[]
        def old_transport(req,timeout):
            calls.append(req.full_url)
            return Response(b"ID,ItemID,ItemEffectID\n1,299903,12345\n")
        first=build._fresh_ordinary_gear_source_stage(**args,transport=old_transport)
        self.assertEqual(first["network_calls_by_stage"],1)
        old_path=Path(first["candidate_path"])
        old_bytes=old_path.read_bytes()
        def supplement(req,timeout):
            calls.append(req.full_url)
            self.assertEqual(req.full_url,build.delve_provider.SOURCE_URL)
            return Response(json.dumps({"items":[{"id":iid,"name":name}
                for iid,name,_ in extra]}).encode("utf8"))
        new=build._fresh_ordinary_gear_source_stage(
            **args,transport=supplement,include_delve=True)
        self.assertEqual(new["network_calls_by_stage"],1)
        self.assertEqual(new["supplementary_delve_resolved_count"],3)
        self.assertEqual(new["plain_candidate_count"],1)
        self.assertTrue(new["a7_auto_source_choice_provenance"][
                        "candidate_provenance_verified"],new)
        data=json.loads(Path(new["candidate_path"]).read_text())
        self.assertEqual({r["item_id"]:r["category"] for r in data["items"]},
            {self.item_id:"plain_representative_candidate",
             299902:"trinket",299903:"special_effect_gear_candidate"})
        self.assertEqual(old_path.read_bytes(),old_bytes)
        def no_fetch(req,timeout):
            self.fail("NO_REPEAT_SOURCE_FETCH")
        second=build._fresh_ordinary_gear_source_stage(
            **args,transport=no_fetch,include_delve=True)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(second["candidate_path"],new["candidate_path"])
        # The actual split producer exports the raw owner; downstream
        # v280 must not look for an effect output on the catalog receipt.
        self.assertNotIn("effect",new["source_stage"]["output_paths"])
        owner,key,path=build.item_spell_bridge.item_effect_relation_owner(
            self.root,self.BUILD,new)
        self.assertEqual(key,"raw")
        self.assertEqual(owner["receipt_sha256"],
                         new["item_effect_relation_source_receipt_sha256"])
        self.assertEqual(path.read_bytes(),b"ID,ItemID,ItemEffectID\n1,299903,12345\n")
        self.assertEqual(len(calls),2)
        # A new classifier generation consumes exactly the same sealed
        # upstream bytes. No DB2 or provider HTTP, no old output mutation.
        old_generation=Path(new["candidate_path"])
        original_generation=old_generation.read_bytes()
        fingerprint=build.stage_engine.module_dependency_fingerprint
        def changed(entries):
            result=fingerprint(entries)
            if Path(entries[0]).name=="v165_current_season_gear_pool.py":
                return {**result,"sha256":"f"*64}
            return result
        with mock.patch.object(build.stage_engine,
                "module_dependency_fingerprint",side_effect=changed):
            upgraded=build._fresh_ordinary_gear_source_stage(
                **args,transport=no_fetch,include_delve=True)
            reused=build._fresh_ordinary_gear_source_stage(
                **args,transport=no_fetch,include_delve=True)
        self.assertEqual(upgraded["network_calls_by_stage"],0)
        self.assertEqual(upgraded["native_calls"],0)
        self.assertNotEqual(upgraded["candidate_path"],new["candidate_path"])
        self.assertEqual(Path(upgraded["candidate_path"]).read_bytes(),
                         original_generation)
        self.assertEqual(old_generation.read_bytes(),original_generation)
        self.assertEqual(reused["candidate_path"],upgraded["candidate_path"])
        self.assertEqual(reused["source_stage"]["status"],"REUSED_VERIFIED")

    def test_partial_delve_keeps_resolved_choices_and_unresolved_count(self):
        linked=self.source()
        original=json.loads(Path(linked["candidate_path"]).read_text())
        original["full_season_completeness_confirmed"]=False
        Path(linked["candidate_path"]).write_text(json.dumps(original),"utf8")
        with (self.wago/"Item.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerow([299902,4,0,12])
        with (self.wago/"ItemSparse.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerow([299902,"Delve trinket",12,11,0,4,-1,4])
        def transport(req,timeout):
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(json.dumps({"items":[
                    {"id":299902,"name":"Delve trinket"},
                    {"id":299999,"name":"Unresolved item"}]}).encode("utf8"))
            return Response(b"ID,ItemID,ItemEffectID\n")
        args=dict(stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
                  linked=linked,include_delve=True)
        result=build._fresh_ordinary_gear_source_stage(**args,transport=transport)
        self.assertEqual(result["supplementary_delve_status"],
                         "SUPPLEMENTARY_SOURCE_PARTIAL")
        self.assertEqual(result["supplementary_delve_unresolved_count"],1)
        self.assertTrue(result["a7_auto_source_choice_provenance"][
                        "candidate_provenance_verified"],result)
        data=json.loads(Path(result["candidate_path"]).read_text("utf8"))
        self.assertIn(299902,{r["item_id"] for r in data["items"]})
        def no_fetch(*args,**kwargs):
            self.fail("NO_REPEAT_SOURCE_FETCH")
        again=build._fresh_ordinary_gear_source_stage(**args,transport=no_fetch)
        self.assertEqual(again["network_calls_by_stage"],0)
        self.assertEqual(again["supplementary_delve_status"],
                         "SUPPLEMENTARY_SOURCE_PARTIAL")

    def test_v697_optional_provider_failure_keeps_raid_mplus(self):
        linked=self.source()
        def transport(req,timeout):
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(b"invalid source JSON")
            return Response(b"ID,ItemID,ItemEffectID\n")
        result=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
            linked=linked,transport=transport,include_delve=True)
        self.assertEqual(result["status"],"FRESH_GEAR_PLAIN_CANDIDATES_SOURCE_ONLY")
        self.assertEqual(result["supplementary_delve_status"],
                         "SUPPLEMENTARY_SOURCE_PENDING")
        self.assertEqual(result["plain_candidate_count"],1)
        prior=Path(result["candidate_path"])
        old=prior.read_bytes()
        def recovered(req,timeout):
            self.assertEqual(req.full_url,build.delve_provider.SOURCE_URL)
            return Response(json.dumps({"items":[{"id":self.item_id,
                "name":"Source plain sword"}]}).encode("utf8"))
        ready=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
            linked=linked,transport=recovered,include_delve=True)
        self.assertEqual(ready["network_calls_by_stage"],1)
        self.assertEqual(ready["supplementary_delve_status"],
                         "SUPPLEMENTARY_SOURCE_OBSERVED")
        self.assertEqual(ready["plain_candidate_count"],1)
        self.assertNotEqual(ready["candidate_path"],result["candidate_path"])
        self.assertEqual(prior.read_bytes(),old)
        def no_fetch(*args,**kwargs):
            self.fail("NO_REPEAT_SOURCE_FETCH")
        again=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
            linked=linked,transport=no_fetch,include_delve=True)
        self.assertEqual(again["network_calls_by_stage"],0)
        self.assertEqual(again["candidate_path"],ready["candidate_path"])

    def test_existing_source_refresh_is_independent_of_installed_budget(self):
        linked=self.source()
        # Recreate the original two local source receipts using the same
        # v217 engine, not a fake bypass of their output checks.
        original=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        original["full_season_completeness_confirmed"]=False
        raw=json.dumps(original).encode("utf8")
        rel="source/v163_unapproved_candidates_token_provenance.json"
        target=self.root/rel
        def write_join():
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
        build.stage_engine.execute_stage(root=self.root,
            stage_id="fresh-v163-token-provenance",stage_version="test",
            inputs={"game_build":self.BUILD},outputs={"candidate":rel},
            execute=write_join)
        content={k:(self.wago/(k+".csv")).read_bytes()
                 for k in ("Item","ItemSparse")}
        for k in content:(self.wago/(k+".csv")).unlink()
        # A separate budget sentinel represents an untouched original owner.
        budget=self.root/"original_installed_budget.json"
        budget.write_bytes(b"original budget bytes")
        def write_wago():
            for k,v in content.items():(self.wago/(k+".csv")).write_bytes(v)
            (self.wago/"receipt.json").write_text(json.dumps({
                "schema":"v161_wago_zero_seed_csv_snapshot_v1","build":self.BUILD,
                "locale":"enUS","tables":{k:{"sha256":build.digest(v),
                    "bytes":len(v)} for k,v in content.items()}}),"utf8")
        build.stage_engine.execute_stage(root=self.root,stage_id="fresh-wago-db2",
            stage_version="test",inputs={"game_build":self.BUILD},
            outputs={"receipt":"wago/receipt.json","Item":"wago/Item.csv",
                     "ItemSparse":"wago/ItemSparse.csv"},execute=write_wago)
        calls=[]
        raw_bonus={
            "ItemXBonusTree":("ItemID,ItemBonusTreeID\n"+str(self.item_id)+",100\n").encode(),
            "ItemBonusTreeNode":b"ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,ChildItemBonusListGroupID\n100,0,701,0\n",
            "ItemBonusListGroupEntry":b"ItemBonusListGroupID,ItemBonusListID\n",
            "ItemBonus":b"ParentItemBonusListID,Type,Value_0\n701,23,81\n"}
        fail_bonus=[True]
        def transport(req,timeout):
            calls.append(req.full_url)
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(json.dumps({"items":[{"id":self.item_id,
                    "name":"Source plain sword"}]}).encode("utf8"))
            table=req.full_url.split("/db2/")[1].split("/")[0]
            if table=="ItemXItemEffect":return Response(b"ID,ItemID,ItemEffectID\n")
            if table=="ItemBonusTreeNode" and fail_bonus[0]:
                return Response(b"invalid optional bonus source")
            return Response(raw_bonus[table])
        first=build.refresh_existing_season_gear_source(stage_root=self.root,
                    build=self.BUILD,transport=transport)
        self.assertEqual(first["network_calls"],4)
        self.assertEqual(first["native_calls"],0)
        self.assertEqual(first["bonus_effect_review"]["status"],"BONUS_EFFECT_SOURCE_PENDING")
        self.assertEqual(first["bonus_effect_review"]["source_table"],"ItemBonusTreeNode")
        self.assertEqual(first["candidate"]["item_count"],1)
        fail_bonus[0]=False
        second=build.refresh_existing_season_gear_source(stage_root=self.root,
                    build=self.BUILD,transport=transport)
        self.assertEqual(second["network_calls"],3)
        self.assertEqual(second["bonus_effect_review"]["candidate_item_count"],1)
        self.assertEqual(second["source_generation_sha256"],
                         first["source_generation_sha256"])
        self.assertEqual(len(calls),7)
        third=build.refresh_existing_season_gear_source(stage_root=self.root,
                    build=self.BUILD,transport=transport)
        self.assertEqual(third["network_calls"],0)
        self.assertEqual(third["source_generation_sha256"],
                         second["source_generation_sha256"])
        self.assertEqual(len(calls),7)
        self.assertEqual(budget.read_bytes(),b"original budget bytes")
        self.assertEqual(target.read_bytes(),raw)
        (self.wago/"ItemSparse.csv").write_bytes(b"changed")
        with self.assertRaisesRegex(build.EnvironmentBuildBlocked,
                                   "SEASON_GEAR_REFRESH_ORIGINAL_SOURCE_DRIFT"):
            build.refresh_existing_season_gear_source(stage_root=self.root,
                    build=self.BUILD,transport=transport)
        self.assertEqual(len(calls),7)

    def test_pinned_raid_extra_loot_and_fixed_craft_are_public_only(self):
        linked=self.source()
        original=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        original["full_season_completeness_confirmed"]=False
        extra=[(299902,"Extra raid trinket",12),(299903,"Fixed craft ring",11),
               (299904,"Craft trinket",12),(299905,"Other raid",12),
               (299906,"Craft ordinary",5)]
        with (self.wago/"Item.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,4,0,slot] for iid,_,slot in extra])
        with (self.wago/"ItemSparse.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,name,slot,11,0,4,-1,4]
                                    for iid,name,slot in extra])
        self.write_csv("JournalEncounter.csv",["ID","JournalInstanceID","Name_lang"],[
            {"ID":303,"JournalInstanceID":301,"Name_lang":"Extra journal"},
            {"ID":403,"JournalInstanceID":401,"Name_lang":"Other raid"}])
        self.write_csv("JournalEncounterItem.csv",[
            "ID","JournalEncounterID","ItemID","DisplaySeasonID"],[
            {"ID":1,"JournalEncounterID":303,"ItemID":299902,"DisplaySeasonID":47},
            {"ID":2,"JournalEncounterID":403,"ItemID":299905,"DisplaySeasonID":47},
            {"ID":3,"JournalEncounterID":303,"ItemID":299999,"DisplaySeasonID":47}])
        self.write_csv("CraftingData.csv",["ID","CraftedItemID"],[
            {"ID":i,"CraftedItemID":iid} for i,iid in enumerate(
                (299903,299904,299906),1)])
        tables={p.stem:{"sha256":build.digest(p.read_bytes()),
                         "bytes":p.stat().st_size} for p in self.wago.glob("*.csv")}
        self.assertEqual(set(tables),{"JournalEncounter","JournalEncounterItem",
                                     "CraftingData","Item","ItemSparse"})
        receipt=json.dumps({"build":self.BUILD,"locale":"enUS","tables":tables}).encode()
        (self.wago/"receipt.json").write_bytes(receipt)
        original["snapshot_receipt_sha256"]=build.digest(receipt)
        raw=json.dumps(original).encode()
        Path(linked["candidate_path"]).write_bytes(raw)
        def transport(req,timeout):
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(json.dumps({"items":[{"id":self.item_id,
                    "name":"Source plain sword"}]}).encode())
            return Response(b"ID,ItemID,ItemEffectID\n1,299903,12345\n")
        args=dict(stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
                  linked=linked,include_delve=True)
        # Exercise the actual extension directly first; any source/parser
        # failure should report its exception, not a later missing dict key.
        effect=self.root/"direct_effect_fixture.csv"
        effect.write_bytes(b"ID,ItemID,ItemEffectID\n1,299903,12345\n")
        direct=build.source_gear_pool.expand_selectable_source(
            original,self.wago,effect)
        self.assertEqual(direct["selectable_source_extension"]["additional_candidate_ids"],
                         [299902,299903,299904])
        # Compare the complete production compiler against the independent
        # legacy steps, including the unresolved supplemental item.
        item_path=self.wago/"Item.csv";sparse_path=self.wago/"ItemSparse.csv"
        old_pool=build.source_gear_pool.compile_pool(
            direct,None,sparse_path,effect,budget_source=None,delve_selectable_only=True)
        old_compact=build.compact_gear_db.build(old_pool,item_path,sparse_path)
        with mock.patch.object(build.compact_gear_db,"extract",
                               wraps=build.compact_gear_db.extract) as scans, mock.patch.object(
            build.source_gear_pool,"effects",wraps=build.source_gear_pool.effects) as effects:
            expanded,pool,compact=build.compact_gear_db.compile_season_catalog(
                original,None,self.wago,effect)
        self.assertEqual(expanded,direct)
        self.assertEqual(pool,old_pool)
        self.assertEqual(compact,old_compact)
        self.assertEqual(build.product_gear_db.from_v166(compact),
                         build.product_gear_db.from_v166(old_compact))
        self.assertEqual([Path(c.args[0]) for c in scans.call_args_list],[item_path,sparse_path])
        self.assertEqual(effects.call_count,1)
        first=build._fresh_ordinary_gear_source_stage(**args,transport=transport)
        self.assertTrue(first.get("candidate_path"),first)
        self.assertTrue(first.get("a7_auto_source_choice_provenance",{}).get(
            "candidate_provenance_verified"),first)
        self.assertEqual(first["plain_candidate_count"],1)
        data=json.loads(Path(first["candidate_path"]).read_text("utf8"))
        self.assertEqual({x["item_id"]:x["category"] for x in data["items"]},
            {self.item_id:"plain_representative_candidate",299902:"trinket",
             299903:"special_effect_gear_candidate",299904:"trinket"})
        extension=first["selectable_source_extension"]
        self.assertEqual(extension["additional_candidate_ids"],[299902,299903,299904])
        self.assertEqual(extension["unresolved_join_rows"][0]["item_id"],299999)
        self.assertEqual(Path(linked["candidate_path"]).read_bytes(),raw)
        def no_fetch(*args,**kwargs):self.fail("NO_REPEAT_SOURCE_FETCH")
        second=build._fresh_ordinary_gear_source_stage(**args,transport=no_fetch)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(second["candidate_path"],first["candidate_path"])
        self.assertEqual(second["selectable_source_extension"],extension)

    def test_rotation_trinkets_and_registered_extra_bosses_only(self):
        linked=self.source()
        original=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        original.update(full_season_completeness_confirmed=False,
            auto_source_scope={"wcl_expansion_id":15,"raid_zone":"Raid",
                               "mplus_zone":"Rotation"},
            wcl_zone_ids={"raid":1,"mplus":2})
        extra=[(299902,"Rotated old-expansion trinket",12,7),
               (299903,"Unscoped trinket",12,7),
               (299904,"Other season trinket",12,7),
               (299905,"Registered boss trinket",12,11),
               (299906,"Unregistered field boss trinket",12,11),
               (299907,"Unscoped ordinary",5,11),
               (299908,"Conflicting season trinket",12,7),
               (299909,"Current dungeon special ring",11,11),
               (299910,"Unscoped direct cloak",16,7),
               (299911,"Conflicting direct sword",17,7),
               (299912,"Unscoped direct unsupported type",19,11),
               (299913,"Unscoped plain armor",9,11),
               (299914,"Registered unscoped indirect head",1,11),
               (299915,"Unregistered unscoped indirect legs",7,11),
               (299916,"Registered conflicting indirect chest",5,11)]
        with (self.wago/"Item.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,4,0,slot] for iid,_,slot,_ in extra])
        with (self.wago/"ItemSparse.csv").open("a",encoding="utf8",newline="") as f:
            csv.writer(f).writerows([[iid,name,slot,exp,0,4,-1,4]
                                    for iid,name,slot,exp in extra])
        self.write_csv("JournalInstance.csv",["ID","MapID","Name_lang"],[
            {"ID":401,"MapID":100,"Name_lang":"Alternate journal name"},
            {"ID":501,"MapID":200,"Name_lang":"World bosses"}])
        self.write_csv("MapChallengeMode.csv",["ID","MapID","Name_lang"],[
            {"ID":71,"MapID":100,"Name_lang":"Rotation dungeon"},
            {"ID":72,"MapID":101,"Name_lang":"Missing dungeon"}])
        self.write_csv("MythicPlusSeasonTrackedMap.csv",
            ["DisplaySeasonID","MapChallengeModeID"],[
            {"DisplaySeasonID":47,"MapChallengeModeID":71},
            {"DisplaySeasonID":47,"MapChallengeModeID":72}])
        self.write_csv("JournalEncounter.csv",["ID","JournalInstanceID","Name_lang"],[
            {"ID":402,"JournalInstanceID":401,"Name_lang":"Dungeon boss"},
            {"ID":502,"JournalInstanceID":501,"Name_lang":"Registered boss"},
            {"ID":503,"JournalInstanceID":501,"Name_lang":"Unregistered field boss"}])
        self.write_csv("JournalEncounterItem.csv",
            ["ID","JournalEncounterID","ItemID","DisplaySeasonID"],[
            {"ID":i,"JournalEncounterID":eid,"ItemID":iid,"DisplaySeasonID":sid}
            for i,(eid,iid,sid) in enumerate([
                (402,299902,47),(402,299903,0),(402,299904,46),
                (502,299905,47),(503,299906,47),(402,299907,0),
                (402,299908,0),(402,299908,46),(402,299909,47),
                (402,299910,0),(402,299911,0),(402,299911,46),
                (402,299912,0),(402,299913,0),(502,299914,0),
                (503,299915,0),(502,299916,0),(502,299916,46)],1)])
        self.write_csv("CraftingData.csv",["ID","CraftedItemID"],[])
        tables={p.stem:{"sha256":build.digest(p.read_bytes()),
                         "bytes":p.stat().st_size} for p in self.wago.glob("*.csv")}
        receipt=json.dumps({"build":self.BUILD,"locale":"enUS","tables":tables}).encode()
        (self.wago/"receipt.json").write_bytes(receipt)
        original["snapshot_receipt_sha256"]=build.digest(receipt)
        raw=json.dumps(original).encode()
        Path(linked["candidate_path"]).write_bytes(raw)
        report={"schema":"v155_season_discovery_provider_probe_v1",
            "mode":"LIVE_AUTHENTICATED_BOUNDED","wcl":{"zones":[
                {"zone_id":i,"zone_name":name,"wcl_frozen":False,
                 "expansion_id":15,"encounters":[{"name":boss}]}
                for i,name,boss in [(1,"Raid","Raid boss"),(2,"Rotation","Rotation dungeon"),
                                    (3,"Extra bosses","Registered boss")]]}}
        def write_wcl():
            target=self.root/"source/season_api_report.json"
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(report),"utf8")
        build.stage_engine.execute_stage(root=self.root,stage_id="fresh-v155",
            stage_version="test",inputs={"build":self.BUILD},
            outputs={"report":"source/season_api_report.json"},execute=write_wcl)
        def transport(req,timeout):
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(json.dumps({"items":[{"id":self.item_id,
                    "name":"Source plain sword"}]}).encode())
            return Response(b"ID,ItemID,ItemEffectID\n1,299909,12345\n2,299910,12346\n3,299911,12347\n4,299912,12348\n")
        args=dict(stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
                  linked=linked,include_delve=True)
        first=build._fresh_ordinary_gear_source_stage(**args,transport=transport)
        self.assertTrue(first.get("candidate_path"),first)
        self.assertTrue(first.get("a7_auto_source_choice_provenance",{}).get(
            "candidate_provenance_verified"),first)
        self.assertEqual(first["plain_candidate_count"],1)
        data=json.loads(Path(first["candidate_path"]).read_text("utf8"))
        self.assertEqual({x["item_id"] for x in data["items"]},
                         {self.item_id,299902,299903,299905,299909,299910})
        rows=first["mplus_trinket_coverage"]
        self.assertEqual(rows[0]["registered_current_trinket_ids"],[299902])
        self.assertEqual(rows[0]["unscoped_only_trinket_ids"],[299903,299908])
        self.assertEqual(rows[0]["other_season_trinket_ids"],[299904,299908])
        self.assertEqual(rows[0]["rotation_unscoped_admitted_trinket_ids"],[299903])
        self.assertEqual(rows[0]["registered_rotation_trinket_ids"],[299902,299903])
        self.assertEqual(rows[0]["missing_rotation_trinket_ids"],[])
        self.assertEqual(rows[0]["unscoped_unresolved_trinket_ids"],[299908])
        recovered=next(x for x in data["items"] if x["item_id"]==299903)
        self.assertTrue(any(
            x["display_season_id"]==0 and
            x["active_rotation_display_season_id"]==47 and
            x["season_evidence"]=="DB2_ACTIVE_ROTATION_UNSCOPED_TRINKET"
            for x in recovered["source_evidence"]))
        special=next(x for x in data["items"] if x["item_id"]==299910)
        self.assertEqual(special["category"],"special_effect_gear_candidate")
        self.assertTrue(any(x["season_evidence"]=="DB2_ACTIVE_ROTATION_UNSCOPED_DIRECT_SPECIAL"
            and x["display_season_id"]==0 and x["active_rotation_display_season_id"]==47
            for x in special["source_evidence"]))
        extension=first["selectable_source_extension"]
        self.assertEqual(extension["indirect_review_item_ids"],[299907,299913,299914])
        review_rows={r["item_id"]:r for r in extension["effect_review_rows"]}
        self.assertNotIn(299915,review_rows)
        self.assertTrue(review_rows[299914]["source_review_only"])
        self.assertFalse(review_rows[299914]["variant_applicability_verified"])
        self.assertEqual(review_rows[299914]["acquisition_sources"][0]["journal_encounter_id"],502)
        self.assertEqual(review_rows[299914]["acquisition_sources"][0]["display_season_id"],0)
        self.assertFalse(review_rows[299916]["acquisition_sources"])
        self.assertTrue(review_rows[299916]["conflicting_source_occurrences"])
        raw_rotation=first["selectable_source_extension"]["mplus_dungeon_review"][0]
        self.assertEqual(raw_rotation["unscoped_direct_special_ids"],[299910,299911])
        self.assertEqual(raw_rotation["rotation_unscoped_admitted_special_ids"],[299910])
        self.assertEqual(rows[0]["missing_current_trinket_ids"],[])
        self.assertEqual(rows[1]["status"],"DUNGEON_JOURNAL_UNRESOLVED")
        self.assertEqual(first["selectable_source_extension"][
            "supplementary_wcl_boss_review"]["registered_extra_encounters"],1)
        self.assertEqual(Path(linked["candidate_path"]).read_bytes(),raw)
        def no_fetch(*args,**kwargs):self.fail("NO_REPEAT_SOURCE_FETCH")
        second=build._fresh_ordinary_gear_source_stage(**args,transport=no_fetch)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(second["mplus_trinket_coverage"],rows)
        # Seal the same v163 bytes under the real parent stage path, then
        # prove the derived catalog is readable after process restart.
        parent_rel="source/v163_unapproved_candidates_token_provenance.json"
        def write_parent():
            (self.root/parent_rel).write_bytes(raw)
        build.stage_engine.execute_stage(root=self.root,
            stage_id="fresh-v163-token-provenance",stage_version="test",
            inputs={"build":self.BUILD},outputs={"candidate":parent_rel},
            execute=write_parent)
        # v217._safe_paths resolves the Windows temporary directory alias
        # before the real read. Count the canonical paths, not 8.3 spellings.
        compact_paths={(self.root/first["source_stage"]["output_paths"][name]).resolve():0
                       for name in ("candidate","expanded_source","delve")}
        original_open=Path.open
        def counted_open(path,*args,**kwargs):
            if path in compact_paths:compact_paths[path]+=1
            return original_open(path,*args,**kwargs)
        with mock.patch.object(Path,"open",counted_open):
            restored=build.read_sealed_selectable_gear_generation(
                stage_root=self.root,build=self.BUILD)
        self.assertIsNotNone(restored)
        self.assertEqual(compact_paths,{path:1 for path in compact_paths})
        self.assertEqual(restored["candidate"],data)
        self.assertEqual(restored["network_calls"],0)
        self.assertEqual(restored["native_calls"],0)
        self.assertEqual(restored["source_generation_sha256"],
                         first["source_stage"]["receipt_sha256"])
        import v098_target_user_scenario_bootstrap as bootstrap
        base=dict(data)
        base["items"]=[r for r in data["items"] if r["item_id"] not in (299909,299910)]
        user={"special_items":[{"slot":"finger1","item_id":299909,"options":{}},
                               {"slot":"back","item_id":299910,"options":{}}]}
        selected,binding=bootstrap._selected_refresh_special_source(
            user=user,gear=base,stage_root=self.root)
        self.assertEqual([r["item_id"] for r in selected],[299909,299910])
        self.assertEqual(binding["source_generation_sha256"],
                         first["source_stage"]["receipt_sha256"])
        self.assertEqual(bootstrap._selected_refresh_special_source(
            user=user,gear=base,stage_root=self.root,pinned=binding),(selected,binding))
        self.assertEqual(bootstrap._selected_refresh_special_source(
            user={"special_items":[]},gear=base,stage_root=self.root),([],None))
        # Every consumed compact file must still match its sealed bytes.
        for name in ("expanded_source","delve"):
            path=self.root/first["source_stage"]["output_paths"][name]
            original=path.read_bytes()
            path.write_bytes(b"{}")
            self.assertIsNone(build.read_sealed_selectable_gear_generation(
                stage_root=self.root,build=self.BUILD))
            path.write_bytes(original)
        # A tampered candidate must never be added by a read-only GET.
        Path(first["candidate_path"]).write_bytes(b"{}")
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                                    "SELECTED_REFRESH_PINNED_SOURCE_UNAVAILABLE"):
            bootstrap._selected_refresh_special_source(
                user=user,gear=base,stage_root=self.root,pinned=binding)
        self.assertIsNone(build.read_sealed_selectable_gear_generation(
            stage_root=self.root,build=self.BUILD))

    def test_optional_generation_recovery_preserves_prior_rows_and_rejects_conflicts(self):
        linked=self.source()
        gear=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,linked=linked,
            transport=lambda *args,**kw:Response(b"ID,ItemID,ItemEffectID\n"))
        original=json.loads(Path(gear["candidate_path"]).read_text("utf8"))
        pending={"candidate":original,"supplementary_delve_status":"SUPPLEMENTARY_SOURCE_PENDING",
                 "source_generation_sha256":"a"*64}
        new_row={**original["items"][0],"item_id":self.item_id+1,"name":"Recovered option",
                 "category":"trinket","inventory_type":12,"slot_hint":None}
        recovered={**original,"items":original["items"]+[new_row],
            "item_count":2,"role_counts":{"plain_representative_candidate":1,"trinket":1}}
        build.product_gear_db.validate(recovered)
        ready={"candidate":recovered,"supplementary_delve_status":"SUPPLEMENTARY_SOURCE_OBSERVED",
               "source_generation_sha256":"b"*64}
        self.assertIs(build._resolve_selectable_generation({"a":pending,"b":ready}),ready)
        self.assertIs(build._resolve_selectable_generation({"b":ready,"a":pending}),ready)
        changed={**recovered,"items":[{**original["items"][0],"name":"Conflicting row"},new_row]}
        conflict={**ready,"candidate":changed}
        self.assertIsNone(build._resolve_selectable_generation({"a":pending,"b":conflict}))
        self.assertIsNone(build._resolve_selectable_generation({"a":{**pending,
            "supplementary_delve_status":"SUPPLEMENTARY_SOURCE_OBSERVED"},"b":ready}))

    def test_equipment_limit_source_preserves_direct_and_conditional_links(self):
        review=build.bonus_effect_review
        fields="ID,ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,ChildItemBonusListGroupID,"+",".join(review.NODE_CONTEXT_FIELDS)+"\n"
        def node(n,t,child=0,bonus=0,group=0,context=0):
            return ",".join(map(str,[n,t,child,bonus,group,context]+[0]*(len(review.NODE_CONTEXT_FIELDS)-1)))+"\n"
        raw={
            "ItemXBonusTree":"ItemID,ItemBonusTreeID\n1,100\n2,200\n3,300\n4,400\n5,500\n99,100\n",
            "ItemBonusTreeNode":fields+node(1,100,bonus=701)+node(2,200,bonus=701,context=13)
                +node(3,300,group=41)+node(4,400,child=401)+node(5,401,bonus=702)
                +node(6,401,child=400),
            "ItemBonusListGroupEntry":"ItemBonusListGroupID,ItemBonusListID\n41,702\n",
            "ItemBonus":"ParentItemBonusListID,Type,Value_0\n701,35,1234\n702,50,701\n701,50,702\n"}
        paths={}
        for table,data in raw.items():
            p=self.root/(table+".csv");p.write_text(data,"utf8");paths[table]=p
        out=build._discover_equipment_limit_sources({1,2,3,4,5},paths)
        self.assertEqual(out["reviewed_item_ids"],[1,2,3,4,5])
        rows={r["item_id"]:r for r in out["items"]}
        self.assertEqual(set(rows),{1,2,3,4})
        self.assertEqual(rows[1]["direct_context_free_root_leaves"],[
            {"root_tree_id":100,"bonus_id":701,"limit_category_id":1234,"node_id":1}])
        for iid in (2,3,4):
            self.assertEqual(rows[iid]["direct_context_free_root_leaves"],[])
        for iid in (3,4):
            self.assertEqual(rows[iid]["potential_links"],[
                {"entry_bonus_id":702,"assigning_bonus_id":701,"limit_category_id":1234}])
        self.assertFalse(out["absence_proves_unlimited"])
        self.assertFalse(out["category_quantity_verified"])
        self.assertFalse(out["variant_applicability_verified"])
        self.assertFalse(out["automatic_admission"])
        with mock.patch.object(build,"_discover_equipment_limit_sources",
                               wraps=build._discover_equipment_limit_sources) as observe:
            # inspect.getsource must see the actual function, not MagicMock.
            with mock.patch("inspect.getsource",return_value="test-version"):
                a=build._review_equipment_limit_sources(root=self.root,build=self.BUILD,
                    ids={1,2,3,4,5},table_paths=paths,bonus_receipt="a"*64)
                b=build._review_equipment_limit_sources(root=self.root,build=self.BUILD,
                    ids={1,2,3,4,5},table_paths=paths,bonus_receipt="a"*64)
            self.assertEqual(observe.call_count,1)
        self.assertEqual(a["status"],"POTENTIAL_EQUIPMENT_LIMIT_LINKS_OBSERVED",a)
        self.assertEqual(a["candidate_item_count"],4)
        self.assertEqual(a["source_stage"]["receipt_sha256"],b["source_stage"]["receipt_sha256"])
        self.assertEqual(b["network_calls_by_stage"],0)

    def test_equipment_limit_category_sources_sealed_join_and_retry(self):
        # Arbitrary future category IDs. Include base-only, bonus-only,
        # conditional, unknown flags, missing rows and explicit zero.
        ids={1,2,3,4,5,6,7}
        sparse=b"ID,LimitCategory\n1,901\n2,0\n3,902\n4,903\n5,904\n6,905\n"
        receipt={"schema":"v161_wago_zero_seed_csv_snapshot_v1","build":self.BUILD,
            "locale":"enUS","tables":{"ItemSparse":{"sha256":build.digest(sparse),
                "bytes":len(sparse)}}}
        def write_wago():
            (self.wago/"ItemSparse.csv").write_bytes(sparse)
            (self.wago/"receipt.json").write_text(json.dumps(receipt),"utf8")
        build.stage_engine.execute_stage(root=self.root,stage_id="fresh-wago-db2",
            stage_version="v161-normal-collector-1",inputs={"game_build":self.BUILD},
            outputs={"receipt":"wago/receipt.json","ItemSparse":"wago/ItemSparse.csv"},
            execute=write_wago)
        sid="season-equipment-limit-review-fixture"
        rel="source/"+sid+".json"
        def graph():
            target=self.root/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps({"schema":"equipment_limit_bonus_source_v1",
                "source_identity":{"game_build":self.BUILD},
                "reviewed_item_ids":sorted(ids),"reviewed_item_count":len(ids),
                "items":[{"item_id":2,"potential_links":[{"limit_category_id":906}]}]}),"utf8")
        g=build.stage_engine.execute_stage(root=self.root,stage_id=sid,
            stage_version="equipment-limit-bonus-source-v1",inputs={"test":True},
            outputs={"review":rel},execute=graph)
        raw={"ItemLimitCategory":b"ID,Quantity,Flags\n901,3,1\n902,2,1\n903,4,0\n904,7,2\n906,1,1\n",
             "ItemLimitCategoryCondition":b"ID,ParentItemLimitCategoryID,AddQuantity,PlayerConditionID\n9,902,-1,777\n"}
        calls=[];fail=[True]
        def transport(req,timeout):
            table=req.full_url.split("/db2/")[1].split("/")[0]
            calls.append(table)
            self.assertIn("build="+self.BUILD,req.full_url)
            if table=="ItemLimitCategoryCondition" and fail[0]:
                return Response(b"invalid")
            return Response(raw[table])
        args=dict(root=self.root,build=self.BUILD,limit_review={"source_stage":g},transport=transport)
        first=build.refresh_equipment_limit_categories(**args)
        self.assertEqual(first["status"],"EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING",first)
        self.assertEqual(first["network_calls_by_stage"],2)
        fail[0]=False
        second=build.refresh_equipment_limit_categories(**args)
        self.assertEqual(second["status"],"EQUIPMENT_LIMIT_CATEGORY_SOURCE_OBSERVED",second)
        self.assertEqual(second["network_calls_by_stage"],1)
        self.assertEqual(second["unconditional_equipment_quantity_count"],2)
        def read(stage,key):
            return json.loads((self.root/stage["output_paths"][key]).read_text("utf8"))
        base=read(second["base_source_stage"],"base")
        self.assertEqual(base["category_ids"],[901,902,903,904,905,906])
        by_id={r["item_id"]:r for r in base["items"]}
        self.assertEqual(by_id[2]["base_limit_category_id"],0)
        self.assertTrue(by_id[2]["base_limit_observed"])
        self.assertIsNone(by_id[7]["base_limit_category_id"])
        self.assertFalse(by_id[7]["base_limit_observed"])
        facts={r["limit_category_id"]:r for r in read(
            second["category_source_stage"],"categories")["categories"]}
        self.assertEqual(facts[901]["unconditional_equipment_quantity"],3)
        self.assertEqual(facts[906]["unconditional_equipment_quantity"],1)
        self.assertEqual(facts[902]["conditions"][0]["AddQuantity"],-1)
        self.assertEqual(facts[902]["status"],"CONDITIONAL_QUANTITY_UNRESOLVED")
        self.assertEqual(facts[903]["status"],"INVENTORY_LIMIT_NOT_EQUIPMENT_CAP")
        self.assertEqual(facts[904]["status"],"CATEGORY_MODE_UNRESOLVED")
        self.assertEqual(facts[905]["status"],"CATEGORY_ROW_MISSING")
        for cid in (902,903,904,905):
            self.assertIsNone(facts[cid]["unconditional_equipment_quantity"])
        again=build.refresh_equipment_limit_categories(**args)
        self.assertEqual(again["network_calls_by_stage"],0)
        self.assertEqual(again["base_source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(again["category_source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(calls,["ItemLimitCategory","ItemLimitCategoryCondition",
                                "ItemLimitCategoryCondition"])
        self.assertEqual((self.wago/"ItemSparse.csv").read_bytes(),sparse)

    def test_crafted_effect_variant_projection_preserves_exact_recipe_and_limit_sources(self):
        def pool_row(i,role="special_effect_gear_candidate",direct=True,source="crafted_fixed_gear"):
            return {"item_id":i,"category":role,"direct_item_effect_record":direct,
                "season_selection":"CURRENT_CANDIDATE","inventory_type":1,"expansion_id":11,
                "acquisition_sources":[{"source":source}]}
        pool={"items":[pool_row(1),pool_row(2,"selectable_stat_craft"),
            pool_row(3),pool_row(4),pool_row(5,direct=False),
            pool_row(6,direct=False),pool_row(7,source="raid_journal")]}
        scope=build._crafted_effect_scope(pool,{"items":[{"item_id":5}]})
        self.assertEqual(set(scope),{1,2,3,4,5})
        craft=self.wago/"CraftingData.csv"
        craft.write_text("ID,Type,CraftedItemID,ItemBonusTreeID\n"
            "11,0,1,100\n12,0,2,100\n13,0,3,100\n14,0,4,200\n15,0,5,100\n"
            "16,0,4,100\n17,1,1,999\n18,0,6,999\n","utf8")
        stat_fields=["StatModifier_bonusStat_"+str(i) for i in range(10)]
        self.write_csv("ItemSparse.csv",["ID","InventoryType","ExpansionID","RequiredSkill",
            "RequiredSkillRank","LimitCategory","ItemSet","ItemLevel",*stat_fields],[
            {"ID":i,"InventoryType":1,"ExpansionID":11,"RequiredSkill":123 if i==3 else 0,
             "RequiredSkillRank":0,"LimitCategory":0 if i==2 else 777,"ItemSet":0,
             "ItemLevel":200,**dict(zip(stat_fields,([24,25] if i==2 else [5,32])+[-1]*8))}
            for i in range(1,6)])
        ctx=build.bonus_effect_review.NODE_CONTEXT_FIELDS
        def node(i,parent,child,bonus,group,context):
            return ",".join(map(str,[i,parent,child,bonus,group,context]+[0]*(len(ctx)-1)))+"\n"
        raw={"ItemXBonusTree":"ItemID,ItemBonusTreeID\n1,300\n2,300\n",
             "ItemBonusTreeNode":("ID,ParentItemBonusTreeID,ChildItemBonusTreeID,"
             "ChildItemBonusListID,ChildItemBonusListGroupID,"+",".join(ctx)+"\n"+
             node(21,100,101,0,0,13)+node(22,101,100,0,0,0)+node(23,101,0,0,40,0)
             +node(24,200,0,900,0,0)+node(25,999,0,999,0,0)+node(26,300,0,800,0,0)
             +node(27,300,301,0,0,0)+node(28,301,0,801,0,0)+node(29,301,302,0,0,0)
             +node(30,302,0,802,0,0)),
             "ItemBonusListGroupEntry":"ID,ItemBonusListGroupID,ItemBonusListID,PlayerConditionID,SequenceValue\n31,40,901,987,1\n32,40,902,0,2\n",
             "ItemBonus":"ID,ParentItemBonusListID,Type,Value_0,Value_1,Value_2,Value_3,OrderIndex\n"
                         "41,901,52,3,0,0,5,2\n42,902,50,903,0,0,0,1\n43,900,35,888,0,0,0,0\n44,800,35,777,0,0,0,0\n45,801,49,777,100,0,0,0\n46,802,0,0,0,0,0,0\n"}
        paths={}
        for table,data in raw.items():
            p=self.root/(table+".csv");p.write_text(data,"utf8");paths[table]=p
        graph={"reviewed_item_ids":[1,2,3,4,5],
            "items":[{"item_id":2,"potential_links":[{"entry_bonus_id":800,
                       "assigning_bonus_id":800,"limit_category_id":777}],
                       "direct_context_free_root_leaves":[{"bonus_id":800,"limit_category_id":777}]},
                     {"item_id":5,"potential_links":[{"entry_bonus_id":801,
                       "assigning_bonus_id":800,"limit_category_id":888}]}]}
        out=build._project_crafted_variant_sources(scope,craft,self.wago/"ItemSparse.csv",paths,graph)
        rows={r["item_id"]:r for r in out["items"]}
        self.assertEqual(rows[1]["stat_mode"],"FIXED_STAT_SOURCE")
        self.assertEqual(rows[2]["stat_mode"],"VARIABLE_STAT_PLACEHOLDERS")
        self.assertEqual(rows[2]["potential_limit_category_ids"],[777])
        self.assertEqual(rows[2]["limit_source_status"],"SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED")
        self.assertEqual(rows[3]["reason"],"CRAFT_SKILL_REQUIREMENT_REQUIRES_RESOLUTION")
        self.assertEqual(rows[4]["reason"],"CRAFT_OUTPUT_VARIANTS_REQUIRE_RESOLUTION")
        self.assertEqual(rows[5]["limit_source_status"],"MULTIPLE_LIMIT_CATEGORIES_UNRESOLVED")
        self.assertEqual([r["tree_id"] for r in out["recipe_trees"]],[100,101,200,300,301,302])
        self.assertEqual(out["recipe_groups"][0]["entries"][0]["PlayerConditionID"],987)
        self.assertEqual([r["bonus_id"] for r in out["recipe_bonus_lists"]],[800,801,802,900,901,902])
        self.assertEqual(out["recipe_bonus_lists"][5]["rows"][0]["Value_0"],903)
        self.assertEqual(out["recipe_bonus_lists"][4]["rows"][0]["Value_3"],5)
        self.assertEqual(out["recipe_bonus_lists"][4]["rows"][0]["OrderIndex"],2)
        roots={r["tree_id"]:r for r in out["recipe_root_scopes"]}
        self.assertEqual(roots[100]["nested_bonus_ids_requiring_resolution"],[903])
        self.assertEqual(roots[100]["candidate_bonus_list_ids"],[901,902])
        self.assertEqual(roots[200]["potential_recipe_limit_category_ids"],[888])
        self.assertEqual(rows[4]["recipe_root_ids"],[100,200])
        self.assertEqual(rows[2]["limit_source_scope"],"BASE_AND_ITEM_ROOT_ONLY")
        self.assertTrue(rows[1]["simple_item_root_options_observed"])
        self.assertEqual(rows[1]["item_root_bonus_ids"],[800,801,802])
        self.assertEqual(rows[1]["item_root_scaling_bonus_id"],801)
        self.assertFalse(rows[3]["simple_item_root_options_observed"])
        original=paths["ItemBonusTreeNode"].read_text("utf8")
        for invalid in (node(31,302,300,0,0,0),node(31,302,0,803,0,13)):
            paths["ItemBonusTreeNode"].write_text(original+invalid,"utf8")
            changed=build._project_crafted_variant_sources(scope,craft,self.wago/"ItemSparse.csv",paths,graph)
            first=next(r for r in changed["items"] if r["item_id"]==1)
            self.assertFalse(first["simple_item_root_options_observed"])
            self.assertIsNone(first["item_root_scaling_bonus_id"])
        paths["ItemBonusTreeNode"].write_text(original,"utf8")
        self.assertFalse(out["automatic_admission"])
        self.assertTrue(all(not r["variant_applicability_verified"] for r in rows.values()))

    def test_inherent_fixed_craft_input_only_for_exact_supported_source_shape(self):
        from copy import deepcopy
        row={"item_id":9001,"reason":"CRAFT_EXACT_LEVEL_AND_OPTION_APPLICABILITY_PENDING",
             "source_category":"special_effect_gear_candidate","direct_item_effect_record":True,
             "source_kinds":["crafted_fixed_gear"],
             "stat_mode":"FIXED_STAT_SOURCE","simple_item_root_options_observed":True,
             "limit_source_status":"SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED",
             "potential_limit_category_ids":[9876],"recipe_root_ids":[1234]}
        root={"tree_id":1234,"observed_bonus_types":[52],
              "missing_tree_ids":[],"missing_group_ids":[],"missing_bonus_list_ids":[],
              "nested_bonus_ids_requiring_resolution":[],"potential_recipe_limit_category_ids":[]}
        category={"limit_category_id":9876,"name_enUS":"Embellished",
                  "status":"UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED",
                  "unconditional_equipment_quantity":2}
        def project(r=row,t=root,c=category):
            return build._project_inherent_fixed_craft_inputs(
                {"items":[r],"recipe_root_scopes":[t]},{"categories":[c]})
        expected={"item_id":9001,"inherent_crafted_input":{
            "basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":9876,"equipment_quantity":2}}
        self.assertEqual(project()["rows"],[expected])
        for bad in ({**row,"stat_mode":"VARIABLE_STAT_PLACEHOLDERS"},
                    {**row,"simple_item_root_options_observed":False},
                    {**row,"direct_item_effect_record":False},
                    {**row,"source_kinds":["crafted_fixed_gear","raid_journal"]},
                    {**row,"reason":"CRAFT_SKILL_REQUIREMENT_REQUIRES_RESOLUTION"}):
            self.assertEqual(project(r=bad)["rows"],[])
        self.assertEqual(project(t={**root,"observed_bonus_types":[23,52]})["rows"],[])
        self.assertEqual(project(t={**root,"missing_bonus_list_ids":[7]})["rows"],[])
        self.assertEqual(project(c={**category,"name_enUS":None})["rows"],[])
        self.assertEqual(project(c={**category,"status":"CONDITIONAL_QUANTITY_UNRESOLVED"})["rows"],[])

    def test_crafted_set_scope_membership_fixed_variant_and_exact_parent(self):
        from copy import deepcopy
        fields=["ID","Name_lang","RequiredSkill","RequiredSkillRank",
                *[f"ItemID_{i}" for i in range(17)]]
        def table(fields,rows):
            buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=fields)
            w.writeheader();w.writerows(rows);return buf.getvalue().encode("utf8")
        ids=[9001,9002,9003]
        members=[{"item_id":iid,"item_set_id":777,"expansion_id":11,
                  "inventory_type":slot,"category":"set_piece_unclassified",
                  "direct_item_effect_record":True,"acquisition_sources":[{"source":"crafted_fixed_gear"}]}
                 for iid,slot in zip(ids,[9,5,10])]
        pool={"expansion_id":11,"items":members+[
            {**members[0],"item_id":9004,"expansion_id":10},
            {**members[0],"item_id":9005,"acquisition_sources":[{"source":"raid_journal"}]}]}
        scope=build._crafted_set_scope(pool)
        self.assertEqual(set(scope),set(ids))
        setrow={**{f"ItemID_{i}":ids[i] if i<len(ids) else 0 for i in range(17)},
                "ID":777,"Name_lang":"Fixture combat set","RequiredSkill":0,"RequiredSkillRank":0}
        sf=["ItemSetID","ChrSpecID","SpellID","Threshold","TraitSubTreeID"]
        spell={"ItemSetID":777,"ChrSpecID":0,"SpellID":888,"Threshold":2,"TraitSubTreeID":0}
        def membership(row=setrow,bonus=spell):
            return build._project_crafted_set_membership(scope,table(fields,[row]),table(sf,[bonus]))
        matched=membership()
        self.assertEqual(set(matched),set(ids))
        self.assertEqual(matched[9001]["bonuses"],[{"threshold":2,"spell_id":888}])
        self.assertEqual(membership(row={**setrow,"RequiredSkill":2911}),{})
        self.assertEqual(membership(row={**setrow,"ItemID_2":9999}),{})
        self.assertEqual(membership(bonus={**spell,"ChrSpecID":1}),{})
        self.assertEqual(membership(bonus={**spell,"TraitSubTreeID":1}),{})
        row={"reason":"CRAFT_SET_MEMBERSHIP_REQUIRES_RESOLUTION",
             "source_category":"set_piece_unclassified","direct_item_effect_record":True,
             "source_kinds":["crafted_fixed_gear"],"stat_mode":"FIXED_STAT_SOURCE",
             "simple_item_root_options_observed":True,"item_root_scaling_bonus_id":12214,
             "item_root_bonus_ids":[12214],"limit_source_status":"SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED",
             "potential_limit_category_ids":[512],"recipe_root_ids":[1234],
             "physical_source":{"ItemSet":777,"RequiredSkill":0,"RequiredSkillRank":0},
             "crafting_data_outputs":[{"Type":0,"ItemBonusTreeID":1234}]}
        craft={"items":[{**row,"item_id":iid} for iid in ids],
               "recipe_root_scopes":[{"tree_id":1234,"observed_bonus_types":[52]}]}
        quantity={"categories":[{"limit_category_id":512,"name_enUS":"Embellished",
                    "status":"UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED",
                    "unconditional_equipment_quantity":2}]}
        before=deepcopy(craft)
        marks=build._project_crafted_set_fixed_inputs(craft,quantity,matched)
        self.assertEqual(len(marks),3)
        self.assertEqual(craft,before)
        self.assertEqual(build._project_crafted_set_fixed_inputs(
            craft,quantity,membership(bonus={**spell,"Threshold":3})),[])
        self.assertEqual(build._project_crafted_set_fixed_inputs(
            {**craft,"items":[craft["items"][0]]},quantity,matched),[])
        base=deepcopy(build.product_gear_db.read())
        original=deepcopy(base)
        source_rows=[{"item_id":iid,"category":"special_effect_gear_candidate","name":"Fixture",
            "inventory_type":scope[iid]["inventory_type"],"class_id":4,"subclass_id":1,
            "allowed_class_mask":-1,"stat_modifier_codes":[5,32,36],
            "item_set_id":777,"source_kinds":["crafted_fixed_gear"],
            "source_evidence":[{"source":"crafted_fixed_gear"}],**mark}
            for iid,mark in zip(ids,marks)]
        stage={"receipt_sha256":"a"*64};parent="b"*64
        identity={"game_build":base["season_build"],"gear_receipt_sha256":"a"*64,
             "parent_generation_sha256":parent,"projection_sha256":build._crafted_set_projection_sha()}
        sid=build._derived_source_generation("season-crafted-set-input",identity)
        rel="source/"+sid+".json"
        def write():
            build.stage_engine._atomic_write(self.root/rel,build.canonical({
                "schema":"crafted_set_input_v1","source_identity":identity,
                "rows":source_rows,"pending_ids":[]}).encode("utf8"))
        build.stage_engine.execute_stage(root=self.root,stage_id=sid,
            stage_version="crafted-set-input-v1",inputs=identity,outputs={"inputs":rel},execute=write)
        view,pin=build._read_sealed_crafted_set_overlay(
            self.root,base["season_build"],stage,base,parent)
        self.assertEqual(base,original)
        self.assertEqual([r for r in view["items"] if r["item_id"] in ids],source_rows)
        self.assertEqual(build._read_sealed_crafted_set_overlay(
            self.root,base["season_build"],stage,base,parent,generation_sha256=pin),(view,pin))
        self.assertIsNone(build._read_sealed_crafted_set_overlay(
            self.root,base["season_build"],stage,base,"c"*64))
        (self.root/rel).write_text("{}",encoding="utf8")
        self.assertIsNone(build._read_sealed_crafted_set_overlay(
            self.root,base["season_build"],stage,base,parent))

    def test_variable_inherent_source_is_independent_and_keeps_craft_role(self):
        from copy import deepcopy
        row={"item_id":9002,"reason":"CRAFT_EXACT_LEVEL_AND_OPTION_APPLICABILITY_PENDING",
             "source_category":"selectable_stat_craft","direct_item_effect_record":True,
             "source_kinds":["selectable_stat_craft"],"stat_mode":"VARIABLE_STAT_PLACEHOLDERS",
             "simple_item_root_options_observed":True,"item_root_scaling_bonus_id":12214,
             "item_root_bonus_ids":[12214],"limit_source_status":"SINGLE_LIMIT_CATEGORY_SOURCE_OBSERVED",
             "potential_limit_category_ids":[9876],"recipe_root_ids":[1234]}
        craft={"items":[row],"recipe_root_scopes":[{"tree_id":1234,"observed_bonus_types":[52]}]}
        categories={"categories":[{"limit_category_id":9876,"name_enUS":"Embellished",
            "status":"UNCONDITIONAL_EQUIPMENT_QUANTITY_OBSERVED",
            "unconditional_equipment_quantity":2}]}
        before=deepcopy(craft)
        self.assertEqual(build._project_inherent_fixed_craft_inputs(craft,categories)["rows"],[])
        proof=build._project_inherent_variable_craft_inputs(craft,categories)["rows"][0]["inherent_crafted_input"]
        self.assertEqual(proof,{"basis":"SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":9876,"equipment_quantity":2,"required_bonus_id":"12214"})
        self.assertEqual(craft,before)
        for bad in ({**row,"direct_item_effect_record":False},
                    {**row,"simple_item_root_options_observed":False},
                    {**row,"stat_mode":"FIXED_STAT_SOURCE"},
                    {**row,"source_kinds":["raid_journal","selectable_stat_craft"]}):
            self.assertEqual(build._project_inherent_variable_craft_inputs(
                {**craft,"items":[bad]},categories)["rows"],[])
        base=deepcopy(build.product_gear_db.read())
        item=next(r for r in base["items"] if r["category"]=="selectable_stat_craft")
        item["source_kinds"]=["selectable_stat_craft"]
        item["source_evidence"]=[{"source":"selectable_stat_craft"}]
        row["item_id"]=item["item_id"]
        original=deepcopy(base)
        identity={"game_build":base["season_build"],"gear_receipt_sha256":"a"*64,
            "craft_receipt_sha256":"b"*64,"category_receipt_sha256":"c"*64,
            "projection_sha256":"d"*64}
        result=build._seal_variable_craft_inputs(self.root,base["season_build"],identity,craft,categories)
        self.assertEqual(result["selected_count"],1)
        view,pin=build._read_sealed_variable_craft_overlay(
            self.root,base["season_build"],{"receipt_sha256":"a"*64},base,"e"*64)
        self.assertEqual(base,original)
        actual=next(r for r in view["items"] if r["item_id"]==item["item_id"])
        self.assertEqual(actual["category"],"selectable_stat_craft")
        self.assertEqual(actual["inherent_crafted_input"],proof)
        self.assertEqual(build._read_sealed_variable_craft_overlay(
            self.root,base["season_build"],{"receipt_sha256":"a"*64},base,"e"*64,
            generation_sha256=pin),(view,pin))
        self.assertIsNone(build._read_sealed_variable_craft_overlay(
            self.root,base["season_build"],{"receipt_sha256":"a"*64},base,"f"*64,
            generation_sha256=pin))

    def test_inherent_craft_overlay_sealed_restoration_and_exact_parent_pin(self):
        import inspect
        from collections import Counter
        from copy import deepcopy
        base=deepcopy(build.product_gear_db.read())
        row=next(r for r in base["items"] if r["category"]=="special_effect_gear_candidate")
        row["source_kinds"]=["crafted_fixed_gear"]
        row["source_evidence"]=[{"source":"crafted_fixed_gear"}]
        row.pop("season_list_basis",None);row.pop("required_options",None)
        iid=row["item_id"]
        base["role_counts"]=dict(sorted(Counter(r["category"] for r in base["items"]).items()))
        original=deepcopy(base)
        stage={"receipt_sha256":"a"*64}
        identity={"game_build":base["season_build"],"gear_receipt_sha256":"a"*64,
            "craft_receipt_sha256":"b"*64,"category_receipt_sha256":"c"*64,
            "projection_sha256":build.digest(inspect.getsource(
                build._project_inherent_fixed_craft_inputs).encode("utf8"))}
        sid=build._derived_source_generation("season-inherent-crafted-input",identity)
        rel="source/"+sid+".json"
        marker={"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
                "limit_category_id":9876,"equipment_quantity":2}
        def write():
            build.stage_engine._atomic_write(self.root/rel,build.canonical({
                "schema":"inherent_fixed_craft_input_v1","source_identity":identity,
                "rows":[{"item_id":iid,"inherent_crafted_input":marker}],"pending":[]}).encode("utf8"))
        sealed=build.stage_engine.execute_stage(root=self.root,stage_id=sid,
            stage_version="inherent-fixed-craft-input-v1",inputs=identity,
            outputs={"inputs":rel},execute=write)
        view,generation=build._read_sealed_inherent_craft_overlay(
            self.root,base["season_build"],stage,base,"a"*64)
        self.assertEqual(base,original)
        self.assertEqual(next(r for r in view["items"] if r["item_id"]==iid)
                         ["inherent_crafted_input"],marker)
        # The preferred effect view can change without changing an old pin.
        different=deepcopy(base)
        different["items"][0]["name"]="Other view"
        restored=build._read_sealed_inherent_craft_overlay(
            self.root,base["season_build"],stage,different,"d"*64,
            generation_sha256=generation,original_candidate=base)
        self.assertEqual(restored,(view,generation))
        self.assertIsNone(build._read_sealed_inherent_craft_overlay(
            self.root,base["season_build"],stage,different,"d"*64,
            generation_sha256="f"*64,original_candidate=base))
        # Corrupting a derived proof must not affect the immutable base.
        (self.root/rel).write_text("{}",encoding="utf8")
        self.assertIsNone(build._read_sealed_inherent_craft_overlay(
            self.root,base["season_build"],stage,base,"a"*64))
        self.assertEqual(base,original)

    def test_bonus_raw_header_parser_accepts_multiline_and_rejects_invalid(self):
        validator=build.bonus_effect_review.valid_raw_table
        self.assertTrue(validator(b"ItemID,ItemBonusTreeID\r\n1,2\r\n3,4\r\n","ItemXBonusTree"))
        self.assertTrue(validator(b"\xef\xbb\xbfItemID,ItemBonusTreeID\n1,2\n","ItemXBonusTree"))
        self.assertFalse(validator(b"ID,Unknown\n1,2\n","ItemXBonusTree"))
        self.assertFalse(validator(b"","ItemXBonusTree"))

    def test_context_free_effect_lists_and_conditional_alternatives(self):
        review=build.bonus_effect_review
        node_header=("ID,ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,"
            "ChildItemBonusListGroupID,"+",".join(review.NODE_CONTEXT_FIELDS)+"\n")
        def leaf(n,tree,bonus,context=0,child=0,group=0):
            return ",".join(map(str,[n,tree,child,bonus,group,context,0,0,0,0,0,0]))+"\n"
        raw={
            "ItemXBonusTree":"ItemID,ItemBonusTreeID\n1,100\n2,200\n3,300\n4,400\n5,500\n6,600\n7,700\n",
            "ItemBonusTreeNode":node_header+leaf(1,100,701)+leaf(2,200,701,context=3)
                +leaf(3,300,702)+leaf(4,400,703)+leaf(5,500,701)+leaf(6,500,702)
                +leaf(7,600,0,child=100)+leaf(8,700,0,group=88),
            "ItemBonusListGroupEntry":"ItemBonusListGroupID,ItemBonusListID\n88,701\n",
            "ItemBonus":"ParentItemBonusListID,Type,Value_0\n701,4,33\n701,23,81\n"
                "702,23,82\n702,1,5\n703,50,701\n"}
        paths={}
        for name,data in raw.items():
            paths[name]=self.root/(name+".csv")
            paths[name].write_text(data,"utf8")
        out=review.discover(set(range(1,8)),paths)
        self.assertEqual(out["candidate_item_count"],7)
        self.assertEqual(out["context_free_effect_bonus_candidate_count"],1)
        self.assertEqual(out["conditional_or_mixed_bonus_candidate_count"],6)
        self.assertEqual(out["context_free_effect_bonus_candidates"][0]["item_id"],1)
        self.assertEqual(out["context_free_effect_bonus_candidates"][0]["bonus_ids"],[701])
        self.assertEqual(out["context_free_effect_bonus_candidates"][0]["bonus_effects"][0]["roots"],[
            {"root_tree_id":100,"node_ids":[1]}])
        self.assertEqual(out["items"][3]["bonus_effects"],[{"bonus_id":703,"item_effect_ids":[81]}])
        self.assertFalse(out["automatic_bonus_attachment"])
        self.assertFalse(out["itemlevel_and_acquisition_admission_verified"])

    def test_effect_input_join_preserves_scoped_source_and_pending(self):
        review=build.bonus_effect_review
        origin={"source":"raid_journal","journal_encounter_id":12,
                "journal_instance_id":34,"display_season_id":0}
        def row(i,**kw):
            return dict({"item_id":i,"name":"Source "+str(i),"slot":1,
                "direct_item_effect_record":False,"acquisition_sources":[dict(origin)]},**kw)
        def proof(i):
            return {"item_id":i,"bonus_ids":[101,102],"bonus_effects":[
                {"bonus_id":101,"item_effect_ids":[91]},
                {"bonus_id":102,"item_effect_ids":[92]}]}
        observed={"schema":review.SCHEMA,"items":[{"item_id":i} for i in range(1,6)],
                  "context_free_effect_bonus_candidates":[proof(i) for i in (1,3,4,5)]}
        result=review.reconcile_effect_options(observed,[
            row(1),row(2),row(3,direct_item_effect_record=True),
            row(4,acquisition_sources=[dict(origin,display_season_id=46)])],
            season_id=47)
        self.assertEqual(result["effect_option_candidate_count"],1)
        option=result["effect_option_candidates"][0]
        self.assertEqual(option["required_options"],{"bonus_id":"101/102"})
        self.assertEqual(option["acquisition_sources"],[origin])
        self.assertFalse(option["explicit_current_season_origin"])
        self.assertFalse(option["itemlevel_and_acquisition_admission_verified"])
        self.assertEqual({r["item_id"]:r["reason"] for r in result["effect_option_pending"]},
            {2:"CONDITIONAL_OR_MIXED_EFFECT_BONUS",3:"DIRECT_OR_UNKNOWN_EFFECT_SOURCE_REQUIRES_MERGE",
             4:"NO_SCOPED_JOURNAL_ORIGIN",5:"NO_SCOPED_PHYSICAL_SOURCE_ROW"})
        with self.assertRaisesRegex(review.BonusReviewBlocked,"DUPLICATE"):
            review.reconcile_effect_options(observed,[row(1),row(1)],season_id=47)

    def test_indexed_raid_indirect_effect_keeps_original_physical_scope(self):
        linked=self.source(inventory=1)
        self.write_csv("Item.csv",["ID","ClassID","SubclassID","InventoryType"],
            [{"ID":self.item_id,"ClassID":4,"SubclassID":1,"InventoryType":1}])
        original=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        origin=original["items"][0]["acquisition_sources"][0]
        self.write_csv("JournalEncounter.csv",["ID","JournalInstanceID","Name_lang"],
            [{"ID":302,"JournalInstanceID":301,"Name_lang":"Active raid boss"},
             {"ID":303,"JournalInstanceID":301,"Name_lang":"Unmatched encounter"}])
        self.write_csv("CraftingData.csv",["ID","CraftedItemID"],[])
        effect=self.root/"effects.csv"
        effect.write_text("ID,ItemID,ItemEffectID\n","utf8")
        for season,conflict in ((47,False),(0,False),(0,True)):
            with self.subTest(season=season,conflict=conflict):
                origin.update(display_season_id=season,season_evidence=(
                    "DB2_DISPLAY_SEASON_MATCH" if season else "UNKNOWN_UNSCOPED_JOURNAL"))
                occurrences=[(302,season),(303,0)]
                if conflict:occurrences.append((302,46))
                self.write_csv("JournalEncounterItem.csv",
                    ["ID","JournalEncounterID","ItemID","DisplaySeasonID"],
                    [{"ID":i,"JournalEncounterID":eid,"ItemID":self.item_id,
                      "DisplaySeasonID":sid} for i,(eid,sid) in enumerate(occurrences,1)])
                tables={p.stem:{"sha256":build.digest(p.read_bytes()),
                                 "bytes":p.stat().st_size} for p in self.wago.glob("*.csv")}
                receipt=json.dumps({"build":self.BUILD,"locale":"enUS","tables":tables}).encode()
                (self.wago/"receipt.json").write_bytes(receipt)
                original["snapshot_receipt_sha256"]=build.digest(receipt)
                before=json.dumps(original,sort_keys=True)
                expanded=build.source_gear_pool.expand_selectable_source(
                    original,self.wago,effect)
                self.assertEqual(json.dumps(original,sort_keys=True),before)
                self.assertEqual(expanded["items"],original["items"])
                ext=expanded["selectable_source_extension"]
                self.assertEqual(ext["additional_candidate_ids"],[])
                self.assertEqual(ext["indirect_review_item_ids"],
                    [] if conflict else [self.item_id])
                rows=ext["effect_review_rows"]
                self.assertEqual(len(rows),1)
                row=rows[0]
                self.assertEqual(row["item_id"],self.item_id)
                self.assertEqual(row["physical_metadata"]["class_id"],4)
                self.assertEqual(row["acquisition_sources"],[] if conflict else [origin])
                self.assertEqual(bool(row["conflicting_source_occurrences"]),conflict)
                observed={"schema":build.bonus_effect_review.SCHEMA,
                    "items":[{"item_id":self.item_id}],
                    "context_free_effect_bonus_candidates":[{
                        "item_id":self.item_id,"bonus_ids":[101],
                        "bonus_effects":[{"bonus_id":101,"item_effect_ids":[91]}]}]}
                resolved=build.bonus_effect_review.reconcile_effect_options(
                    observed,rows,season_id=47)
                self.assertEqual(resolved["effect_option_candidate_count"],0 if conflict else 1)
                if conflict:
                    self.assertEqual(resolved["effect_option_pending"],[
                        {"item_id":self.item_id,"reason":"NO_SCOPED_JOURNAL_ORIGIN"}])
                else:
                    self.assertEqual(resolved["effect_option_candidates"][0]["required_options"],
                        {"bonus_id":"101"})

    def test_effect_option_overlay_reclassifies_only_selected_view(self):
        linked=self.source(inventory=1)
        # Match real armor metadata (fixture defaults to weapon otherwise).
        self.write_csv("Item.csv",["ID","ClassID","SubclassID","InventoryType"],
            [{"ID":self.item_id,"ClassID":4,"SubclassID":1,"InventoryType":1}])
        gear=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,linked=linked,
            transport=lambda *args,**kw:Response(b"ID,ItemID,ItemEffectID\n"))
        base=json.loads(Path(gear["candidate_path"]).read_text("utf8"))
        original=json.dumps(base,sort_keys=True)
        origin={"source":"raid_journal","season_evidence":"UNKNOWN_UNSCOPED_JOURNAL",
                "journal_encounter_id":12,"journal_instance_id":34,"display_season_id":0}
        physical={"class_id":4,"subclass_id":1,"allowed_class_mask":-1,
                  "stat_modifier_codes":[5],"item_set_id":0,"expansion_id":11}
        rows=[{"item_id":i,"name":"Effect head","slot":1,
               "direct_item_effect_record":False,"physical_metadata":physical,
               "acquisition_sources":[origin]} for i in (self.item_id,299999,299998)]
        rows[-1]["conflicting_source_occurrences"]=[dict(origin,display_season_id=46)]
        review={"effect_option_candidates":[{"item_id":i,"required_options":{"bonus_id":"101"},
                 "bonus_effects":[{"bonus_id":101,"item_effect_ids":[91]}]}
                 for i in (self.item_id,299999,299998)]}
        pending=[]
        selected=build.product_gear_db.effect_option_rows(base,review,rows,pending=pending)
        self.assertEqual(pending,[{"item_id":299998,"reason":"CONFLICTING_SEASON_OCCURRENCES"}])
        self.assertEqual([r["item_id"] for r in selected],[self.item_id,299999])
        merged=build.product_gear_db.merge_effect_option_rows(base,selected)
        self.assertEqual(json.dumps(base,sort_keys=True),original)
        self.assertEqual(base["items"][0]["category"],"plain_representative_candidate")
        self.assertEqual(merged["role_counts"],{"special_effect_gear_candidate":2})
        public=build.product_gear_db.public_options(merged)["choices"]["special_effect_gear_candidate"]
        self.assertEqual(public[0]["required_options"],{"bonus_id":"101"})
        self.assertIn("mage/fire",public[0]["compatible_dps_specs"])
        self.assertNotIn("warrior/fury",public[0]["compatible_dps_specs"])
        import v098_target_user_scenario_bootstrap as bootstrap
        self.assertTrue(all(bootstrap.refreshed_special_source_eligible(r,47) for r in selected))

    def test_equivalent_effect_receipts_do_not_hide_options_or_pinned_sessions(self):
        linked=self.source(inventory=1)
        self.write_csv("Item.csv",["ID","ClassID","SubclassID","InventoryType"],
            [{"ID":self.item_id,"ClassID":4,"SubclassID":1,"InventoryType":1}])
        gear=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,linked=linked,
            transport=lambda *args,**kw:Response(b"ID,ItemID,ItemEffectID\n"))
        base=json.loads(Path(gear["candidate_path"]).read_text("utf8"))
        origin={"source":"raid_journal","season_evidence":"UNKNOWN_UNSCOPED_JOURNAL",
                "journal_encounter_id":12,"journal_instance_id":34,"display_season_id":0}
        physical={"class_id":4,"subclass_id":1,"allowed_class_mask":-1,
                  "stat_modifier_codes":[5],"item_set_id":0,"expansion_id":11}
        source_rows=[{"item_id":self.item_id,"name":"Effect head","slot":1,
            "direct_item_effect_record":False,"physical_metadata":physical,
            "acquisition_sources":[origin]}]
        stage=gear["source_stage"]
        code=build.stage_engine.module_dependency_fingerprint([
            Path(build.bonus_effect_review.__file__),Path(build.product_gear_db.__file__),
            Path(build.source_gear_pool.__file__),Path(build.stage_engine.__file__)])["sha256"]
        def seal(tag,bonus):
            options={"effect_option_candidates":[{"item_id":self.item_id,
                "required_options":{"bonus_id":str(bonus)},
                "bonus_effects":[{"bonus_id":bonus,"item_effect_ids":[91]}]}]}
            rows=build.product_gear_db.effect_option_rows(base,options,source_rows)
            self.assertEqual(len(rows),1)
            inputs={"game_build":self.BUILD,"gear_receipt_sha256":stage["receipt_sha256"],
                    "code_sha256":code,"fixture_lineage":tag}
            sid=build._derived_source_generation("season-bonus-effect-review",inputs)
            rel="source/"+sid+".json"
            def execute():
                (self.root/rel).write_text(json.dumps({
                    "schema":build.bonus_effect_review.SCHEMA,"game_build":self.BUILD,
                    "source_identity":inputs,"selected_effect_option_rows":rows}),"utf8")
            receipt=build.stage_engine.execute_stage(root=self.root,stage_id=sid,
                stage_version="bonus-effect-source-only-v1",inputs=inputs,
                outputs={"review":rel},execute=execute)
            return build.digest(build.canonical({"gear":stage["receipt_sha256"],
                "effect_review":receipt["receipt_sha256"]}).encode("utf8"))
        one=seal("legacy",101)
        two=seal("shared",101)
        args=(self.root,self.BUILD,stage,base)
        chosen=build._read_sealed_effect_option_overlay(*args)
        self.assertEqual(chosen[1],min(one,two))
        for identity in (one,two):
            pinned=build._read_sealed_effect_option_overlay(*args,generation_sha256=identity)
            self.assertEqual(pinned,(chosen[0],identity))
        # A corrupt earlier receipt must not poison the compiler identity
        # used when reading the remaining valid receipts.
        broken="season-bonus-effect-review-000000000000000000000000"
        (self.root/".stage_receipts"/(broken+".json")).write_text("{}","utf8")
        (self.root/"source"/(broken+".json")).write_text("invalid json","utf8")
        self.assertEqual(build._read_sealed_effect_option_overlay(*args),chosen)
        three=seal("different",102)
        self.assertIsNone(build._read_sealed_effect_option_overlay(*args))
        self.assertEqual(build._read_sealed_effect_option_overlay(
            *args,generation_sha256=one),(chosen[0],one))
        self.assertEqual(build._read_sealed_effect_option_overlay(
            *args,generation_sha256=three)[0]["items"][0]["required_options"],{"bonus_id":"102"})

    def test_bonus_review_reuses_tier_raw_and_caches_missing_two_tables(self):
        linked=self.source()
        original=json.loads(Path(linked["candidate_path"]).read_text("utf8"))
        original["full_season_completeness_confirmed"]=False
        Path(linked["candidate_path"]).write_text(json.dumps(original),"utf8")
        def transport(req,timeout):
            if req.full_url==build.delve_provider.SOURCE_URL:
                return Response(json.dumps({"items":[{"id":self.item_id,
                    "name":"Source plain sword"}]}).encode())
            return Response(b"ID,ItemID,ItemEffectID\n")
        gear=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
            linked=linked,transport=transport,include_delve=True)
        self.assertTrue(gear.get("candidate_path"),gear)
        # Use a real v217 receipt and same-build v250 raw bytes, not a
        # mock bypass of source identity checks.
        raw={"ItemXBonusTree":(
            "ItemID,ItemBonusTreeID\n"+str(self.item_id)+",100\n999999,100\n").encode(),
            "ItemBonusTreeNode":b"ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,ChildItemBonusListGroupID\n100,200,0,0\n200,100,701,88\n"}
        output={k:"source/v250_bonus_"+k+".csv" for k in raw}
        output["result"]="source/v250_raid_bonus_corroboration.json"
        def write_tier_raw():
            for k,v in raw.items():(self.root/output[k]).write_bytes(v)
            (self.root/output["result"]).write_text(json.dumps({
                "schema":build.raid_bonus.SCHEMA,"game_build":self.BUILD,
                "source_evidence":{k+"_sha256":build.digest(v) for k,v in raw.items()}}),"utf8")
        build.stage_engine.execute_stage(root=self.root,
            stage_id="fresh-v250-raid-bonus-corroboration",stage_version="test",
            inputs={"game_build":self.BUILD},outputs=output,execute=write_tier_raw)
        calls=[]
        def bonus_transport(req,timeout):
            calls.append(req.full_url)
            if "/ItemBonusListGroupEntry/" in req.full_url:
                return Response(b"ItemBonusListGroupID,ItemBonusListID\n88,702\n88,703\n")
            self.assertIn("/ItemBonus/",req.full_url)
            return Response(b"ParentItemBonusListID,Type,Value_0\n701,23,81\n702,23,82\n703,1,83\n")
        args=dict(stage_root=self.root,build=self.BUILD,gear=gear,
                  transport=bonus_transport)
        first=build._review_selectable_bonus_effects(**args)
        self.assertEqual(first["status"],"POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED",first)
        self.assertEqual(first["network_calls_by_stage"],2)
        self.assertEqual(first["candidate_item_count"],1)
        data=json.loads(Path(first["candidate_path"]).read_text("utf8"))
        self.assertEqual(data["items"],[{"item_id":self.item_id,
            "bonus_effects":[{"bonus_id":701,"item_effect_ids":[81]},
                             {"bonus_id":702,"item_effect_ids":[82]}],
            "applicable_variant_verified":False}])
        self.assertFalse(data["automatic_bonus_attachment"])
        second=build._review_selectable_bonus_effects(**args)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(second["candidate_path"],first["candidate_path"])
        self.assertEqual(first["equipment_limit_source_review"]["status"],
                         "POTENTIAL_EQUIPMENT_LIMIT_LINKS_OBSERVED")
        self.assertEqual(second["equipment_limit_source_review"]["source_stage"]["receipt_sha256"],
                         first["equipment_limit_source_review"]["source_stage"]["receipt_sha256"])
        self.assertEqual(len(calls),2)
        for k,v in raw.items():self.assertEqual((self.root/output[k]).read_bytes(),v)
        # Existing independently sealed same-build raw must also work
        # when the optional tier-cohort stage has no receipt.
        from urllib.parse import urlencode
        for table,data in raw.items():
            build._sealed_season_raw_source(root=self.root,
                source_id="season-bonus-raw-"+table,build=self.BUILD,
                url="https://wago.tools/db2/"+table+"/csv?"+urlencode(
                    {"build":self.BUILD,"locale":"enUS"}),
                relative="source/raw_"+table+".csv",obtain=lambda:data,
                validate_bytes=lambda value:build.bonus_effect_review.valid_raw_table(value,table))
        tier_receipt=self.root/".stage_receipts/fresh-v250-raid-bonus-corroboration.json"
        tier_receipt.rename(tier_receipt.with_suffix(".saved"))
        standalone=build._review_selectable_bonus_effects(**args)
        self.assertEqual(standalone["status"],first["status"],standalone)
        self.assertEqual(standalone["network_calls_by_stage"],0)
        self.assertEqual(standalone["candidate_item_count"],first["candidate_item_count"])
        self.assertEqual(len(calls),2)
        again=build._review_selectable_bonus_effects(**args)
        self.assertEqual(again["candidate_path"],standalone["candidate_path"])
        self.assertEqual(again["network_calls_by_stage"],0)

    def test_bonus_effect_cold_source_does_not_require_tier_cohort(self):
        linked=self.source()
        gear=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,build=self.BUILD,
            linked=linked,transport=lambda *a,**kw:Response(b"ID,ItemID,ItemEffectID\n"))
        raw={
            "ItemXBonusTree":("ItemID,ItemBonusTreeID\n"+str(self.item_id)+",100\n").encode(),
            "ItemBonusTreeNode":b"ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,ChildItemBonusListGroupID\n100,0,701,0\n",
            "ItemBonusListGroupEntry":b"ItemBonusListGroupID,ItemBonusListID\n",
            "ItemBonus":b"ParentItemBonusListID,Type,Value_0\n701,23,81\n"}
        calls=[]
        def transport(req,timeout):
            table=req.full_url.split("/db2/")[1].split("/")[0]
            calls.append(table)
            return Response(raw[table])
        args=dict(stage_root=self.root,build=self.BUILD,gear=gear,transport=transport)
        first=build._review_selectable_bonus_effects(**args)
        self.assertEqual(first["status"],"POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED",first)
        self.assertEqual(first["network_calls_by_stage"],4)
        self.assertEqual(first["candidate_item_count"],1)
        self.assertEqual(calls,list(build.bonus_effect_review.COLUMNS))
        self.assertFalse((self.root/".stage_receipts/fresh-v250-raid-bonus-corroboration.json").exists())
        # A tier cohort becoming available later must not replace the
        # already-established raw identity or create a second overlay.
        output={k:"source/v250_bonus_"+k+".csv" for k in build.raid_bonus.TABLES}
        output["result"]="source/v250_raid_bonus_corroboration.json"
        def write_tier():
            for k in build.raid_bonus.TABLES:(self.root/output[k]).write_bytes(raw[k])
            (self.root/output["result"]).write_text(json.dumps({
                "schema":build.raid_bonus.SCHEMA,"game_build":self.BUILD,
                "source_evidence":{k+"_sha256":build.digest(raw[k])
                                   for k in build.raid_bonus.TABLES}}),"utf8")
        build.stage_engine.execute_stage(root=self.root,
            stage_id="fresh-v250-raid-bonus-corroboration",stage_version="test",
            inputs={"game_build":self.BUILD},outputs=output,execute=write_tier)
        second=build._review_selectable_bonus_effects(**args)
        self.assertEqual(second["network_calls_by_stage"],0)
        self.assertEqual(second["candidate_path"],first["candidate_path"])
        self.assertEqual(len(calls),4)

    def test_unauthenticated_join_has_zero_network(self):
        result=build._fresh_ordinary_gear_source_stage(
            stage_root=self.root,wago_folder=self.wago,
            build=self.BUILD,linked={"candidate_path":None})
        self.assertEqual(result["network_calls_by_stage"],0)
        self.assertIsNone(result["candidate_path"])


if __name__=="__main__":
    unittest.main()
