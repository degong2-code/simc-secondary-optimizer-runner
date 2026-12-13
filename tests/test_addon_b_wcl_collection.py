"""Shared collection/group projection, no network or SimC."""
import json,pathlib,sys,unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"addons"),str(ROOT)]
import ssfindout_addon_b_wcl as w
import ssfindout_wcl_observed_sample as sample
from tests.test_addon_b_candidate_research import CandidateResearch

class Wcl(unittest.TestCase):
    def setUp(self):
        self.scope=w.Collect(character_class="mage",spec="fire",game_build="12.1.7.71423",
            manifest_sha256="a"*64,target_ilevel=334,encounter_id=1)
        self.boss=dict(id=1,name="Test")
        f=CandidateResearch();f.setUp();self.idx=f.idx;self.builds=f.builds
    def rows(self):
        out=[]
        for i,b in enumerate(self.builds):
            for n in range(b["count"]):
                out.append(dict(class_="Mage",**{"class":"Mage","spec":"Fire","name":"Private"+str(n),
                    "server":{"id":1},"report":{"code":"Secret"+str(i),"fightID":1},
                    "talents":[{"talentID":e,"points":r} for e,r in b["talent_pairs"]]}))
        return out
    def test_generic_mapping_and_no_identifiers(self):
        rows=self.rows()
        rows.append({**rows[0],"talents":rows[0]["talents"]+[{"talentID":999,"points":0}]})
        summary=sample.summarize({"rankings":rows,"page":1,"hasMorePages":True},class_name="Mage",spec_name="Fire")
        self.assertEqual(summary["valid_unique_rank_observations"],21)
        doc,diag=w.compile_sample(summary,{"raw_response_sha256":"b"*64,"raw_response_bytes":42},
            self.scope,self.boss,"c"*40,self.idx)
        self.assertEqual(doc["observations"],21)
        self.assertEqual(doc["proposals"]["joint_frequency"],[1,3,4])
        self.assertTrue(doc["source"]["has_more_pages"])
        self.assertNotIn("Private",json.dumps(doc))
        self.assertNotIn("Secret",json.dumps(doc))
        self.assertEqual(diag["native_calls"],0)
    def test_one_oauth_one_query_and_no_scope_guess(self):
        rows=self.rows()
        reply={"data":{"worldData":{"encounter":{"id":1,"name":"Test","characterRankings":{"rankings":rows,"page":1}}}}}
        def transport(url,**kw):
            kw["source_proof"].update(raw_response_sha256="b"*64,raw_response_bytes=42)
            self.assertEqual(json.loads(kw["data"])["variables"]["specName"],"Fire")
            return reply
        with mock.patch.object(w.provider,"oauth_token",return_value="secret") as token, \
             mock.patch.object(w.provider,"request_json",side_effect=transport) as request:
            s,p=w.fetch_sample(self.scope,self.boss,"id","secret")
            self.assertEqual(s["valid_unique_rank_observations"],21)
            token.assert_called_once();request.assert_called_once()
            with self.assertRaisesRegex(ValueError,"ENCOUNTER_DRIFT"):
                w.fetch_sample(self.scope,{"id":2,"name":"Other"},"id","secret")
    def test_mismatch_and_held(self):
        rows=self.rows()
        rows.append({"class":"Mage","spec":"Fire","name":"Other","server":{"id":2},
            "report":{"code":"Other","fightID":1},"talents":[{"talentID":99,"points":1}]})
        s=sample.summarize({"rankings":rows},class_name="Mage",spec_name="Fire")
        doc,d=w.compile_sample(s,{"raw_response_sha256":"b"*64,"raw_response_bytes":42},
            self.scope,self.boss,"c"*40,self.idx)
        self.assertEqual(d["unmapped_observations"],1)
        self.assertEqual(doc["observations"],21)
        self.assertEqual(len({w.names(*key) for key in w.ACTORS}),26)
if __name__=="__main__":unittest.main()
