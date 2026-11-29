"""Real v216/v245/v217 tier raw retry, synthetic DB2 only; no live HTTP/Native."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v216_environment_build_coordinator as v216

BUILD="13.1.0.99999"
TIER=v216.tier_db
TABLES=list(TIER.TABLES)


def csv_bytes(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    return out.getvalue().encode("utf8")


def fixture(root):
    wago=root/"wago";wago.mkdir()
    item=[];sparse=[];sets=[];spells=[];specs=[]
    for n,cl in enumerate(sorted(TIER.CLASS_IDS)):
        cid=TIER.CLASS_IDS[cl]
        sid=1000+n
        ids=[]
        for pos,inv in enumerate((1,3,20,10,7)):
            iid=100000+10*n+pos;ids.append(iid)
            item.append({"ID":iid,"ClassID":4,"SubclassID":TIER.physical.FAMILY[cl],"InventoryType":inv})
            sparse.append({"ID":iid,"ItemSet":sid,"ExpansionID":12,"AllowableClass":1<<(cid-1),"InventoryType":inv,"ItemLevel":45})
        sets.append({"ID":sid,"Name_lang":"not a selection key",**{f"ItemID_{i}":ids[i] if i<5 else 0 for i in range(17)}})
        for j in range(2):
            spec=2000+10*n+j
            specs.append({"ID":spec,"ClassID":cid})
            for threshold in (2,4):
                spells.append({"ItemSetID":sid,"ChrSpecID":spec,"SpellID":3000+100*n+10*j+threshold,"Threshold":threshold})
    meta={}
    for name,rows in (("Item",item),("ItemSparse",sparse)):
        raw=csv_bytes(rows);(wago/(name+".csv")).write_bytes(raw)
        meta[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    (wago/"receipt.json").write_text(json.dumps({"build":BUILD,"locale":"enUS","tables":meta}),encoding="utf8")
    data={"ItemSet":csv_bytes(sets),"ItemSetSpell":csv_bytes(spells),"ChrSpecialization":csv_bytes(specs)}
    return data,{"stage_root":root,"wago_folder":wago,"build":BUILD,"linked":{"source_scope":{"expansion_id":12}},"wago_receipt_sha256":"a"*64}


class Response(io.BytesIO):
    status=200
    def __enter__(self):return self
    def __exit__(self,*args):self.close()


class TierRawResume(unittest.TestCase):
    def test_second_request_failure_preserves_first_and_exact_legacy_result(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);legacy=root/"legacy";legacy.mkdir();fresh=root/"fresh";fresh.mkdir()
            data,old=fixture(legacy);_,args=fixture(fresh)
            calls=[];fail=True
            def remote(req,timeout):
                table=req.full_url.split("/db2/")[1].split("/")[0];calls.append(table)
                if table=="ItemSetSpell" and fail:raise OSError("fixture interrupted")
                return Response(data[table])
            original=dict(old);original.pop("linked");original["expansion_id"]=12
            with self.assertRaises(TIER.TierDBBlocked):TIER.build_stage(**original,transport=remote)
            self.assertEqual(calls,TABLES[:2]);fail=False;calls.clear()
            expected=TIER.build_stage(**original,transport=remote)
            self.assertEqual(calls,TABLES)
            # A completed legacy parent is reused directly, without creating raw files.
            calls.clear()
            same=v216._db2_first_tier_stage(**old,transport=remote)
            self.assertEqual(calls,[]);self.assertEqual(same["source_stage"]["receipt_sha256"],expected["source_stage"]["receipt_sha256"])
            self.assertFalse((legacy/"source/raw_ItemSet.csv").exists())
            fail=True
            pending=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(pending["status"],"TIER_DB2_STRUCTURAL_CANDIDATES_PENDING")
            self.assertIsNone(pending["candidate_path"]);self.assertEqual(pending["network_calls_by_stage"],2)
            self.assertEqual(calls,TABLES[:2]);raw=fresh/"source/raw_ItemSet.csv";self.assertEqual(raw.read_bytes(),data["ItemSet"])
            before=raw.stat().st_mtime_ns
            fail=False;calls.clear()
            got=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(got["network_calls_by_stage"],2);self.assertEqual(calls,TABLES[1:]);self.assertEqual(raw.stat().st_mtime_ns,before)
            self.assertEqual(got["candidate_set_count"],13)
            self.assertEqual(Path(got["candidate_path"]).read_bytes(),Path(expected["candidate_path"]).read_bytes())
            self.assertEqual(got["source_stage"]["receipt_sha256"],expected["source_stage"]["receipt_sha256"])
            self.assertFalse(got["environment_ready"]);self.assertFalse(got["source_season_verified"]);self.assertEqual(got["native_calls"],0)
            calls.clear();again=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(calls,[]);self.assertEqual(again["network_calls_by_stage"],0)
            self.assertEqual(again["source_stage"]["receipt_sha256"],got["source_stage"]["receipt_sha256"])

    def test_interruption_after_two_tables_resumes_only_third(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);data,args=fixture(root);calls=[];interrupt=True
            def remote(req,timeout):
                table=req.full_url.split("/db2/")[1].split("/")[0];calls.append(table)
                if table==TABLES[-1] and interrupt:raise KeyboardInterrupt()
                return Response(data[table])
            with self.assertRaises(KeyboardInterrupt):
                v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(calls,TABLES)
            for table in TABLES[:2]:
                path=root/".stage_receipts"/("season-tier-raw-"+table+".json")
                self.assertEqual(json.loads(path.read_text())["status"],"COMPLETE")
            calls.clear();interrupt=False
            valid=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(calls,TABLES[-1:]);self.assertEqual(valid["network_calls_by_stage"],1)
            self.assertEqual(valid["candidate_set_count"],13)
            self.assertFalse(valid["environment_ready"])

    def test_invalid_header_is_not_sealed_and_tampered_raw_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);data,args=fixture(root);calls=[];invalid=True
            def remote(req,timeout):
                table=req.full_url.split("/db2/")[1].split("/")[0];calls.append(table)
                return Response(b"ID,Wrong\n1,2\n" if table=="ItemSetSpell" and invalid else data[table])
            bad=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertIsNone(bad["candidate_path"]);self.assertEqual(calls,TABLES[:2]);self.assertEqual(bad["network_calls_by_stage"],2)
            self.assertFalse((root/"source/raw_ItemSetSpell.csv").exists())
            raw=root/"source/raw_ItemSet.csv";raw.write_bytes(data["ItemSet"]+b" ")
            calls.clear();invalid=False
            rejected=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertIsNone(rejected["candidate_path"]);self.assertEqual(calls,[]);self.assertEqual(rejected["network_calls_by_stage"],0)
            self.assertEqual(raw.read_bytes(),data["ItemSet"]+b" ")
            raw.write_bytes(data["ItemSet"])
            valid=v216._db2_first_tier_stage(**args,transport=remote)
            self.assertEqual(valid["candidate_set_count"],13);self.assertEqual(calls,TABLES[1:]);self.assertEqual(valid["network_calls_by_stage"],2)


if __name__=="__main__":unittest.main()
