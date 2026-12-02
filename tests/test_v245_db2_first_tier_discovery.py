"""DB2-only tier candidate discovery: 2 seasons qualify, NONE auto-selected."""
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from runner import v245_db2_first_tier_discovery as tierdb
from runner import v168_current_season_tier_discovery as physical
from tests.test_v168_current_season_tier_discovery import synthetic,write_csv

BUILD="12.2.0.99999"

def arrange(folder,*,two_seasons=True,omit_4pc=False,bad_mask=False,first_expansion=11):
    """Only synthetic source identity, never using any tier name seed."""
    root=Path(folder)
    receipt=synthetic(root)
    receipt["build"]=BUILD
    sparse=list(csv.DictReader((root/"ItemSparse.csv").open()))
    items=list(csv.DictReader((root/"Item.csv").open()))
    classes=sorted(physical.FAMILY)
    for row in sparse:
        row["ExpansionID"]=str(first_expansion)
        idx=(number_id-500 if (number_id:=int(row["ItemSet"]))>=500 else -1)
        if 0<=idx<len(classes):
            row["AllowableClass"]=str(1<<(tierdb.CLASS_IDS[classes[idx]]-1))
    setrows=[];bonus=[];specs=[]
    for n,cl in enumerate(classes):
        classid=tierdb.CLASS_IDS[cl]
        for j in (0,1):
            specs.append({"ID":10000+10*n+j,"ClassID":classid})
        for wave in range(2 if two_seasons else 1):
            sid=500+n+100*wave
            iids=[]
            for pos,inv in enumerate((1,3,20,10,7)):
                iid=910000+100*n+pos if wave==0 else 820000+100*n+pos
                iids.append(iid)
                if wave==1:
                    sparse.append({"ID":iid,"Display_lang":"Old-looking "+cl,
                        "InventoryType":str(inv),"ExpansionID":"11",
                        "ItemSet":str(sid),"AllowableClass":str(1<<(classid-1))})
                    items.append({"ID":iid,"ClassID":"4",
                         "SubclassID":str(physical.FAMILY[cl]),
                         "InventoryType":str(inv)})
                elif bad_mask and cl=="druid" and pos==0:
                    for row in sparse:
                        if int(row["ID"])==iid:row["AllowableClass"]="0"
            setrows.append({"ID":sid,"Name_lang":"not for matching "+str(wave)+cl,
                            **{"ItemID_"+str(i):iids[i] if i<5 else 0
                               for i in range(17)}})
            for j in (0,1):
                for th in (2,4):
                    if omit_4pc and wave==0 and cl=="evoker" and th==4:
                        continue
                    bonus.append({"ID":len(bonus)+1,"ItemSetID":sid,
                         "ChrSpecID":10000+10*n+j,"Threshold":th,
                         "SpellID":100000+10*n+th+j})
    for row in sparse:
        row["ItemLevel"]=219 if int(row.get("ItemSet",0))>=600 else 44
    write_csv(root/"ItemSparse.csv",list(sparse[0]),sparse)
    write_csv(root/"Item.csv",list(items[0]),items)
    for name in ("ItemSparse","Item"):
        file=root/(name+".csv")
        from hashlib import sha256
        receipt["tables"][name]={"bytes":file.stat().st_size,
                                  "sha256":sha256(file.read_bytes()).hexdigest()}
    (root/"receipt.json").write_text(json.dumps(receipt),encoding="utf8")
    def csv_bytes(values):
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=list(values[0]))
        writer.writeheader();writer.writerows(values)
        return buf.getvalue().encode("utf8")
    return {"ItemSet":csv_bytes(setrows),
            "ItemSetSpell":csv_bytes(bonus),
            "ChrSpecialization":csv_bytes(specs)}

class DB2CandidateTest(unittest.TestCase):
    def test_two_complete_rosters_without_names_remain_unselected(self):
        with tempfile.TemporaryDirectory() as d:
            sources=arrange(d)
            doc=tierdb.discover(wago_folder=d,build=BUILD,
                                 expansion_id=11,source_bytes=sources)
            self.assertEqual(doc["candidate_set_count"],26)
            self.assertEqual(set(doc["candidate_counts_by_class"].values()),{2})
            base_counts={44:0,219:0}
            for entry in doc["candidates"]:
                levels=set(entry["observed_base_item_level_by_slot"].values())
                self.assertEqual(len(levels),1)
                level=next(iter(levels))
                base_counts[level]+=1
                self.assertEqual(entry["base_item_level_evidence"],
                                 "SOURCE_OBSERVED_ALL_FIVE")
                self.assertEqual(entry["observed_base_item_level_min"],level)
                self.assertEqual(entry["observed_base_item_level_max"],level)
            self.assertEqual(base_counts,{44:13,219:13})
            observed=doc["observed_base_ilvl_roster_groups"]
            self.assertEqual(len(observed),2)
            self.assertEqual({x["observed_base_item_level"] for x in observed},
                             {44,219})
            self.assertTrue(all(x["set_count"]==13 and x["class_count"]==13
                                and x["exact_13_class_5piece_structural_roster"]
                                and x["season_membership_verified"] is False
                                for x in observed))
            self.assertFalse(doc["base_item_level_proves_current_season"])
            self.assertIsNone(doc["current_season_selection"])
            self.assertFalse(doc["source_season_verified"])
            self.assertFalse(doc["used_prior_tier_names"])
            self.assertFalse(doc["used_prior_tier_ids"])
            self.assertFalse(doc["environment_ready"])
            self.assertTrue(all(len(x["tier_piece_ids"])==5
                                for x in doc["candidates"]))
            self.assertTrue(all(set(next(iter(x["spec_bonus_spells"]
                .values())))=={"2","4"} for x in doc["candidates"]))

    def test_unscoped_current_build_does_not_mean_current_season(self):
        with tempfile.TemporaryDirectory() as d:
            sources=arrange(d)
            doc=tierdb.discover(wago_folder=d,build=BUILD,
                                 expansion_id=None,source_bytes=sources)
            self.assertEqual(doc["candidate_set_count"],26)
            self.assertEqual(doc["candidate_counts_by_expansion_id"],{"11":26})
            self.assertEqual({x["observed_base_item_level_min"] for x in
                              doc["candidates"]},{44,219})
            self.assertIsNone(doc["current_season_selection"])
            self.assertEqual(doc["expansion_selection_source"],
                             "UNSCOPED_OBSERVED_EXPANSIONS_ONLY")
            self.assertTrue(all(x["observed_expansion_id"]==11
                                for x in doc["candidates"]))
            self.assertIsNone(doc["current_season_selection"])
            self.assertFalse(doc["source_season_verified"])

    def test_unscoped_sealed_stage_reuses_without_authenticated_scope(self):
        class Response(io.BytesIO):
            status=200
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);wago=root/"wago";wago.mkdir()
            sources=arrange(wago)
            stage=root/"stage";stage.mkdir()
            requested=[]
            def transport(req,timeout):
                table=req.full_url.split("/db2/")[1].split("/")[0]
                requested.append(table)
                return Response(sources[table])
            args={"stage_root":stage,"wago_folder":wago,
                  "build":BUILD,"expansion_id":None,
                  "wago_receipt_sha256":"a"*64,
                  "transport":transport}
            first=tierdb.build_stage(**args)
            second=tierdb.build_stage(**args)
            self.assertEqual(requested,list(tierdb.TABLES))
            self.assertEqual(first["candidate_set_count"],26)
            self.assertEqual(first["candidate_counts_by_expansion_id"],
                             {"11":26})
            self.assertEqual(first["network_calls_by_stage"],3)
            self.assertEqual(second["network_calls_by_stage"],0)
            self.assertEqual(first["expansion_selection_source"],
                             "UNSCOPED_OBSERVED_EXPANSIONS_ONLY")
            self.assertFalse(first["source_season_verified"])

    def test_not_every_set_name_or_bonus_is_a_tier(self):
        with tempfile.TemporaryDirectory() as d:
            sources=arrange(d,omit_4pc=True,bad_mask=True)
            doc=tierdb.discover(wago_folder=d,build=BUILD,
                                 expansion_id=11,source_bytes=sources)
            self.assertEqual(doc["candidate_set_count"],24)
            self.assertEqual(doc["candidate_counts_by_class"]["druid"],1)
            self.assertEqual(doc["candidate_counts_by_class"]["evoker"],1)
            self.assertIsNone(doc["current_season_selection"])

    def test_failed_second_http_records_real_attempt_count(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);wago=root/"wago";wago.mkdir()
            sources=arrange(wago)
            stage=root/"stage";stage.mkdir()
            called=[]
            class Response(io.BytesIO):
                status=200
                def __enter__(self):return self
                def __exit__(self,*args):self.close()
            def transport(request,timeout):
                table=request.full_url.split("/db2/")[1].split("/")[0]
                called.append(table)
                if len(called)==2:raise OSError("synthetic HTTP failure")
                return Response(sources[table])
            with self.assertRaisesRegex(tierdb.TierDBBlocked,
                                        "TIER_DB2_DOWNLOAD_FAILED") as ctx:
                tierdb.build_stage(stage_root=stage,wago_folder=wago,
                    build=BUILD,expansion_id=11,
                    wago_receipt_sha256="b"*64,transport=transport)
            self.assertEqual(called,list(tierdb.TABLES)[:2])
            self.assertEqual(ctx.exception.network_calls_attempted,2)

    def test_source_schema_build_and_missing_provenance_block(self):
        with tempfile.TemporaryDirectory() as d:
            sources=arrange(d)
            with self.assertRaisesRegex(tierdb.TierDBBlocked,
                                        "TIER_DB2_SOURCE_COLUMNS_MISSING"):
                tierdb.discover(wago_folder=d,build=BUILD,
                    expansion_id=11,source_bytes={
                    **sources,"ItemSetSpell":b"ID,SpellID\n1,100\n"})
            with self.assertRaisesRegex(tierdb.TierDBBlocked,
                                        "TIER_DB2_PINNED_V161_RECEIPT_REQUIRED"):
                tierdb.discover(wago_folder=d,build="12.3.0.99999",
                    expansion_id=11,source_bytes=sources)

    def test_sealed_download_once_and_second_build_zero_network(self):
        class Response(io.BytesIO):
            status=200
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);wago=root/"wago";wago.mkdir()
            sources=arrange(wago)
            stage=root/"stage";stage.mkdir()
            calls=[]
            def transport(request,timeout):
                table=request.full_url.split("/db2/")[1].split("/")[0]
                calls.append(table)
                return Response(sources[table])
            args={"stage_root":stage,"wago_folder":wago,
                  "build":BUILD,"expansion_id":11,
                  "wago_receipt_sha256":"a"*64,"transport":transport}
            a=tierdb.build_stage(**args)
            b=tierdb.build_stage(**args)
            self.assertEqual(calls,list(tierdb.TABLES))
            self.assertEqual((a["network_calls_by_stage"],
                              b["network_calls_by_stage"]),(3,0))
            self.assertEqual(a["source_stage"]["status"],"EXECUTED_AND_SEALED")
            self.assertEqual(b["source_stage"]["status"],"REUSED_VERIFIED")
            self.assertEqual(a["candidate_set_count"],26)
            self.assertIsNone(json.loads(Path(a["candidate_path"])
                          .read_text())["current_season_selection"])
            self.assertFalse(a["used_publisher_names"])
            self.assertFalse(a["environment_installed"])
            self.assertFalse(a["source_season_verified"])

class AuthenticatedScopeTransition(unittest.TestCase):
    """Exercise actual coordinator, v245/v217 and downstream tier producers."""
    def setUp(self):
        from runner import v216_environment_build_coordinator as env
        self.env=env
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)
        wago=self.root/"wago";wago.mkdir()
        self.sources=arrange(wago,first_expansion=10)
        self.calls=[]
        self.args={"stage_root":self.root,"wago_folder":wago,"build":BUILD,
                   "wago_receipt_sha256":"a"*64,"transport":self.transport}
        self.auth={"source_scope":{"expansion_id":11}}

    def transport(self,request,timeout):
        class Response(io.BytesIO):
            status=200
        table=request.full_url.split("/db2/")[1].split("/")[0]
        self.calls.append(table)
        return Response(self.sources[table])

    def test_same_source_unscoped_then_authenticated_keeps_old_and_links_65(self):
        from tests.test_v250_raid_tier_bonus_corroboration import source_rows,raid_scope
        first=self.env._db2_first_tier_stage(**self.args,linked={})
        self.assertEqual(first["candidate_set_count"],26)
        self.assertEqual(first["candidate_counts_by_expansion_id"],{"10":13,"11":13})
        old=Path(first["candidate_path"])
        receipt=self.root/".stage_receipts/fresh-db2-class-tier-candidates-ilvl.json"
        old_bytes,old_receipt=old.read_bytes(),receipt.read_bytes()
        scoped=self.env._db2_first_tier_stage(**self.args,linked=self.auth)
        self.assertEqual(scoped["status"],"DB2_CLASS_TIER_CANDIDATES_SEASON_PENDING",scoped)
        self.assertEqual(scoped["candidate_set_count"],13)
        self.assertEqual(scoped["candidate_counts_by_expansion_id"],{"11":13})
        self.assertNotEqual(scoped["candidate_path"],str(old))
        self.assertEqual(scoped["network_calls_by_stage"],0)
        again=self.env._db2_first_tier_stage(**self.args,linked=self.auth)
        self.assertEqual(again["source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(again["candidate_path"],scoped["candidate_path"])
        self.assertEqual(self.calls,list(tierdb.TABLES))
        self.sources.update(source_rows())
        raid=self.root/"raid.json"
        raid.write_text(json.dumps(raid_scope()),encoding="utf8")
        linked={**self.auth,"candidate_path":str(raid),
                "stage":{"receipt_sha256":"b"*64}}
        def correlate(tier):
            return self.env._raid_correlated_tier_stage(
                stage_root=self.root,build=BUILD,linked=linked,
                fresh_tier=tier,transport=self.transport)
        bonus=correlate(scoped)
        self.assertEqual(bonus["status"],
            "UNIQUE_RAID_BONUS_CORRELATED_TIER_COHORT_SEASON_PENDING",bonus)
        bridge=self.env._physical_tier_to_simc_candidate(
            stage_root=self.root,fresh_tier=scoped,tier_bonus=bonus)
        self.assertEqual(bridge["status"],
            "OBSERVED_CURRENT_RAID_CORRELATED_65_PIECE_TIER_CANDIDATE",bridge)
        self.assertEqual(bridge["piece_count"],65)
        self.assertFalse(bridge["environment_ready"])
        self.assertEqual(correlate(again)["source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(len(self.calls),5)
        # Integrity guard: never fall back to old unscoped output on damage.
        candidate=Path(scoped["candidate_path"])
        candidate.write_bytes(candidate.read_bytes()+b"\n")
        blocked=self.env._db2_first_tier_stage(**self.args,linked=self.auth)
        self.assertEqual(blocked["status"],"TIER_DB2_STRUCTURAL_CANDIDATES_PENDING")
        self.assertEqual(len(self.calls),5)
        self.assertEqual(old.read_bytes(),old_bytes)
        self.assertEqual(receipt.read_bytes(),old_receipt)

    def test_other_wago_receipt_is_not_scope_transition(self):
        first=self.env._db2_first_tier_stage(**self.args,linked={})
        self.assertEqual(first["candidate_set_count"],26)
        changed={**self.args,"wago_receipt_sha256":"b"*64}
        blocked=self.env._db2_first_tier_stage(**changed,linked=self.auth)
        self.assertEqual(blocked["status"],"TIER_DB2_STRUCTURAL_CANDIDATES_PENDING")
        self.assertEqual(self.calls,list(tierdb.TABLES))
        self.assertFalse(list((self.root/"source").glob("season-tier-scope-*")))

    def test_normal_authenticated_first_build_uses_original_path(self):
        first=self.env._db2_first_tier_stage(**self.args,linked=self.auth)
        again=self.env._db2_first_tier_stage(**self.args,linked=self.auth)
        self.assertEqual(first["candidate_set_count"],13)
        self.assertTrue(Path(first["candidate_path"]).parent.samefile(self.root/"source"))
        self.assertEqual(again["source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(self.calls,list(tierdb.TABLES))
        self.assertFalse(list((self.root/"source").glob("season-tier-scope-*")))


if __name__=="__main__":
    unittest.main()
