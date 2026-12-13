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
        self.assertEqual(doc["source"]["difficulty"],4)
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
            self.assertEqual(json.loads(kw["data"])["variables"]["difficulty"],4)
            return reply
        with mock.patch.object(w.provider,"oauth_token",return_value="secret") as token, \
             mock.patch.object(w.provider,"request_json",side_effect=transport) as request:
            s,p=w.fetch_sample(self.scope,self.boss,"id","secret")
            self.assertEqual(s["valid_unique_rank_observations"],21)
            token.assert_called_once();request.assert_called_once()
            with self.assertRaisesRegex(ValueError,"ENCOUNTER_DRIFT"):
                w.fetch_sample(self.scope,{"id":2,"name":"Other"},"id","secret")
    def test_explicit_mythic_replay_and_distinct_evidence_identity(self):
        from pydantic import ValidationError
        req=w.Collect(**{**self.scope.model_dump(),"difficulty":5})
        for invalid in (3,6,"4",4.0,True):
            with self.assertRaises(ValidationError):
                w.Collect(**{**self.scope.model_dump(),"difficulty":invalid})
        reply={"data":{"worldData":{"encounter":{"id":1,"name":"Test",
            "characterRankings":{"rankings":self.rows(),"page":1}}}}}
        def transport(url,**kw):
            self.assertEqual(json.loads(kw["data"])["variables"]["difficulty"],5)
            kw["source_proof"].update(raw_response_sha256="b"*64,raw_response_bytes=42)
            return reply
        with mock.patch.object(w.provider,"oauth_token",return_value="secret"), \
             mock.patch.object(w.provider,"request_json",side_effect=transport):
            summary,proof=w.fetch_sample(req,self.boss,"id","secret")
        docs=[w.compile_sample(summary,proof,r,self.boss,"c"*40,self.idx,
            observed_at="2026-12-13T00:00:00Z")[0] for r in (self.scope,req)]
        self.assertEqual([d["source"]["difficulty"] for d in docs],[4,5])
        self.assertNotEqual(w.digest(w.canonical(docs[0]).encode()),w.digest(w.canonical(docs[1]).encode()))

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

    def test_sealed_current_scope_and_wrong_encounter(self):
        import tempfile,types
        with tempfile.TemporaryDirectory() as d:
            jobs=types.SimpleNamespace(root=pathlib.Path(d))
            root=jobs.root/"_fresh_season_sources"/("wago_"+self.scope.game_build)
            folder=root/"fresh_source";folder.mkdir(parents=True)
            installed=dict(manifest_sha256=self.scope.manifest_sha256,game_build=self.scope.game_build,target_ilevel=334)
            (folder/("v212_installed_"+self.scope.manifest_sha256[:20]+".json")).write_text(json.dumps(installed))
            report=root/"source"/"season_api_report.json";report.parent.mkdir()
            report.write_text(json.dumps({"wcl":{"zones":[{"zone_id":20,"zone_name":"Fixture raid",
                "wcl_frozen":False,"expansion_id":3,"encounters":[{"wcl_encounter_id":1,"name":"Test"}]}]}}))
            scope={"raid_zone":"Fixture raid","wcl_expansion_id":3}
            def write(path,doc):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(doc))
                return {}
            wago=w.stages.execute_stage(root=root,stage_id="fresh-wago-db2",stage_version="fixture",
                inputs={},outputs={"fixture":"wago/receipt.json"},
                execute=lambda:write(root/"wago/receipt.json",{}))
            rel="source/v163_unapproved_candidates_token_provenance.json"
            linked=dict(schema=w.join.SCHEMA,build=self.scope.game_build,source_provider="WAGO_TOOLS_PINNED_DB2_WCL_LIVE",
                        auto_source_scope=scope,wcl_zone_ids={"raid":20})
            code=w.stages.module_dependency_fingerprint([pathlib.Path(w.join.__file__),pathlib.Path(w.stages.__file__)])
            inputs=dict(game_build=self.scope.game_build,wago_receipt_sha256=wago["receipt_sha256"],
                        v155_sha256=w.digest(report.read_bytes()),scope=scope,code_sha256=code["sha256"])
            w.stages.execute_stage(root=root,stage_id="fresh-v163-token-provenance",
                stage_version="live-unique-scope-token-provenance-1",inputs=inputs,outputs={"candidate":rel},
                execute=lambda:write(root/rel,linked))
            with mock.patch.object(w.manifest,"verify_fresh_installed_environment"), \
                 mock.patch.object(w.season,"reuse_complete",return_value={"source_report_path":str(report)}):
                resolved=w.season_scope(jobs,self.scope)
                self.assertEqual(resolved["encounters"],[self.boss])
                self.assertEqual(resolved["difficulty"],4)
                mythic=w.Collect(**{**self.scope.model_dump(),"difficulty":5})
                self.assertEqual(w.season_scope(jobs,mythic)["difficulty"],5)
                wrong=self.scope.model_copy(update={"encounter_id":999})
                with mock.patch.object(w,"credentials",side_effect=AssertionError("unexpected credential read")):
                    with self.assertRaisesRegex(ValueError,"ENCOUNTER_NOT_IN_SCOPE"):
                        w.collect(jobs,None,wrong)
                (root/rel).write_text(json.dumps({**linked,"wcl_zone_ids":{"raid":21}}))
                with self.assertRaises(ValueError):w.season_scope(jobs,self.scope)
if __name__=="__main__":unittest.main()

