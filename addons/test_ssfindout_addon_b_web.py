"""Actual combined local auth, source cache and B HTTP; no Native."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT)]
from fastapi.testclient import TestClient
import v113_local_web_api as web
import ssfindout_addon_b_web as ext
import ssfindout_addon_b_source as source
import ssfindout_talent_conversion as conv
import test_ssfindout_addon_b as fixture
from tests.test_ssfindout_talent_conversion import raw_source,PAIRS,ALT,fake_init


def evidence_fixture(request):
    def row(i,count,pairs,hold=None):
        return dict(row=i,count=count,pairs=pairs,hero_id=39 if not hold else 41,
            hero_label="Sunfury" if not hold else "Frostfire",hold=hold,
            spec_group="b"*64 if not hold else "d"*64,hero_group="c"*64 if not hold else "e"*64,
            joint_group="a"*64 if not hold else "f"*64)
    return dict(schema="addon_b_observed_evidence_v1",character_class="mage",spec="fire",
        mapped_game_build=request["installed_season_game_build"],source_revision=request["revision"],
        source=dict(provider="Warcraft Logs",observed_at="2026-12-11T07:09:03Z",encounter_id=3421,
            encounter_name="Fixture encounter",difficulty=5,page=1,partition="provider_default_not_verified",
            observation_unit="proxy",sample_sha256="1"*64,analysis_sha256="2"*64,
            period=None,game_build_verified=False,has_more_pages=False),
        observations=5,builds=[row(1,3,PAIRS),row(2,1,ALT),row(3,1,[[1,1],[2,1],[6,1],[7,1]],"HELD")],
        proposals={"joint_frequency":[1,2],"distinct_specialization":[1,2]})

class BWeb(unittest.TestCase):
    def setUp(self):
        self.f=fixture.AddonB();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.folder.parent/"runs"
        self.app=web.create_app(root=self.root,token="fixture-token",optional_web_extension=ext)
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.headers={"x-simc-local-token":"fixture-token"}
        self.prefix=ext.PREFIX+"/campaigns"
        self.payload={"base_request":self.f.request,"selected_pairs":[PAIRS,ALT]}
    def get(self,url):return self.client.get(url,headers=self.headers)
    def post(self,url,data):return self.client.post(url,json=data,headers=self.headers)
    def test_opt_in_and_auth_no_source_on_get(self):
        plain=TestClient(web.create_app(root=self.root,token="fixture-token"),base_url="http://127.0.0.1:8765")
        self.assertEqual(plain.get(self.prefix,headers=self.headers).status_code,404)
        self.assertFalse(plain.app.state.jobs.shared_calculation_lane)
        self.assertTrue(self.app.state.jobs.shared_calculation_lane)
        self.assertEqual(self.client.get(self.prefix).status_code,403)
        self.assertEqual(self.client.get(self.prefix,headers={**self.headers,"origin":"https://foreign.invalid"}).status_code,403)
        with mock.patch.object(ext,"admitted_converter",side_effect=AssertionError("GET source")):
            self.assertEqual(self.get(self.prefix).json(),{"campaign_ids":[]})
            self.assertEqual(self.get("/api/v1/addon-a/campaigns").status_code,200)
        self.assertFalse(self.root.exists())
    def test_exact_plan_lifecycle_restart_and_busy_lane(self):
        jobs=self.app.state.jobs
        def prepare(request):
            folder=jobs.root/self.f.sid;folder.mkdir(parents=True,exist_ok=True)
            (folder/"V106_SESSION_IDENTITY.json").write_text("{}")
            return self.f.jobs.longrun_prepare(request)
        with mock.patch.object(ext,"admitted_converter",return_value=self.f.converter) as provider, \
             mock.patch.object(jobs,"longrun_prepare",side_effect=prepare) as prep, \
             mock.patch.object(jobs,"inputs",side_effect=self.f.jobs.inputs), \
             mock.patch.object(jobs,"longrun_status",side_effect=self.f.jobs.longrun_status), \
             mock.patch.object(jobs,"longrun_launch",side_effect=self.f.jobs.longrun_launch) as launch, \
             mock.patch.object(jobs,"is_active",side_effect=lambda folder: folder.name=="b"*20), \
             mock.patch.object(jobs,"longrun_result",side_effect=self.f.jobs.longrun_result), \
             mock.patch.object(jobs,"longrun_result_context",side_effect=self.f.jobs.longrun_result_context):
            result=self.post(self.prefix,self.payload)
            self.assertEqual(result.status_code,200,result.text)
            doc=result.json();url=self.prefix+"/"+doc["campaign_id"]
            self.assertEqual(doc["planned_count"],2)
            self.assertNotIn("binary",str(doc["plan"]))
            provider.assert_called_once()
            self.assertEqual(self.get(url+"/plan").status_code,200)
            prep.assert_not_called();launch.assert_not_called()
            other=jobs.root/("b"*20);other.mkdir()
            blocked=self.post(url+"/advance",{})
            self.assertEqual(blocked.status_code,409,blocked.text)
            prep.assert_not_called()
            other.rmdir()
            self.assertEqual(self.post(url+"/advance",{}).json()["state"],"PREPARED")
            self.assertEqual(self.post(url+"/advance",{}).json()["state"],"ACTIVE")
            restored=TestClient(web.create_app(root=self.root,token="fixture-token",optional_web_extension=ext),
                                 base_url="http://127.0.0.1:8765")
            self.assertEqual(restored.get(url,headers=self.headers).json()["current"]["state"],"ACTIVE")
            self.f.complete_core()
            self.assertEqual(self.post(url+"/advance",{}).json()["state"],"COMPLETE")
            self.assertEqual(self.get(url+"/comparison").json()["rows"][0]["talents"],"ABC")
            provider.assert_called_once()
    def test_actual_shared_core_launch_guards_and_external_prepared_owner(self):
        jobs=self.app.state.jobs
        jobs.root.mkdir(parents=True,exist_ok=True)
        other=jobs.root/("b"*20);other.mkdir()
        target=jobs.root/("a"*20);target.mkdir()
        with mock.patch.object(jobs,"is_active",side_effect=lambda folder:folder==other), \
             mock.patch.object(jobs,"args_for_existing") as args:
            with self.assertRaises(web.HTTPException) as caught:
                jobs.longrun_launch(target,budget=64)
            self.assertEqual(caught.exception.detail["code"],"LOCAL_CALCULATION_LANE_BUSY")
            with self.assertRaises(web.HTTPException):
                jobs.launch(target)
            args.assert_not_called()
        # A PREPARED B row can refer to a core session started independently.
        # It may observe completed results later but must not cancel that worker.
        import ssfindout_addon_b as b
        folder=jobs.root/"external"
        b.create_campaign(folder,self.f.request,[PAIRS],converter=self.f.converter)
        mock_jobs=self.f.jobs;mock_jobs.shared_calculation_lane=True
        self.assertEqual(b.advance(folder,mock_jobs)["state"],"PREPARED")
        self.f.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
        self.assertEqual(b.advance(folder,mock_jobs)["detail"],"CORE_SESSION_ACTIVE_OUTSIDE_CAMPAIGN")
        b.cancel(folder,mock_jobs)
        mock_jobs.longrun_cancel.assert_not_called()
    def test_duplicate_input_and_explicit_cached_conversion(self):
        with mock.patch.object(ext,"admitted_converter",return_value=self.f.converter) as provider, \
             mock.patch.object(conv.Converter,"convert",side_effect=AssertionError("repeat init")):
            duplicate={**self.payload,"selected_pairs":[PAIRS,PAIRS[::-1]]}
            self.assertEqual(self.post(self.prefix,duplicate).status_code,422)
            provider.assert_not_called()
            r=self.post(ext.PREFIX+"/convert",self.payload)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual([x["talents"] for x in r.json()["conversions"]],["ABC","DEF"])
            self.assertEqual(r.json()["new_dps_native_calls"],0)



    def test_explicit_convert_and_plan_cold_cache_without_dps(self):
        c=self.f.converter
        cold=conv.Converter(executable=c.exe,revision=c.identity["source_sha"],
            game_build=c.identity["game_build"],binary_sha256=c.identity["binary_sha256"],
            trait_raw=c.raw,trait_git_blob=c.identity["trait_git_blob"],
            cache_path=c.cache.with_name("cold.sqlite3"))
        jobs=self.app.state.jobs
        with mock.patch.object(ext,"admitted_converter",return_value=cold) as provider, \
             mock.patch.object(conv.Converter,"_smoke"), \
             mock.patch.object(conv,"run_init",side_effect=fake_init) as init, \
             mock.patch.object(jobs,"longrun_prepare") as prep, \
             mock.patch.object(jobs,"longrun_launch") as launch:
            # Legacy plan requests remain cache-only.
            old=self.post(self.prefix,self.payload)
            self.assertEqual(old.status_code,200,old.text)
            self.assertEqual([p["state"] for p in old.json()["plan"]],["UNRESOLVED"]*2)
            init.assert_not_called()
            cold.convert("mage","fire",PAIRS)
            init.reset_mock()
            before=cold.counters["profile_init_attempts"]
            with mock.patch.object(jobs,"assert_calculation_idle",side_effect=web.HTTPException(409,detail={"code":"LOCAL_CALCULATION_LANE_BUSY"})):
                blocked=self.post(self.prefix,{**self.payload,"convert_missing":True})
                self.assertEqual(blocked.status_code,409,blocked.text)
                init.assert_not_called()
            with mock.patch.object(conv,"run_init",side_effect=ValueError("SIMC_FAILURE")):
                failed=self.post(self.prefix,{**self.payload,"convert_missing":True})
                self.assertEqual(failed.status_code,422,failed.text)
            self.assertEqual(len(self.get(self.prefix).json()["campaign_ids"]),1)
            provider.reset_mock()
            result=self.post(self.prefix,{**self.payload,"convert_missing":True})
            self.assertEqual(result.status_code,200,result.text)
            doc=result.json()
            self.assertEqual([p["state"] for p in doc["plan"]],["PENDING"]*2)
            self.assertEqual([p["talents"] for p in doc["plan"]],["ABC","DEF"])
            self.assertEqual(cold.counters["profile_init_attempts"]-before,2)
            self.assertEqual(init.call_count,2)
            self.assertEqual(doc["conversion"]["new_dps_native_calls"],0)
            provider.assert_called_once()
            init.reset_mock()
            again=self.post(self.prefix,{**self.payload,"convert_missing":True})
            self.assertEqual(again.status_code,200,again.text)
            init.assert_not_called()
            self.assertEqual(self.post(self.prefix,{**self.payload,"convert_missing":"yes"}).status_code,422)
            prep.assert_not_called();launch.assert_not_called()

    def test_observed_evidence_import_binding_and_restore(self):
        from ssfindout_addon_b_evidence import validate
        from ssfindout_talent_conversion import digest,canonical
        doc=evidence_fixture(self.f.request)
        with mock.patch.object(ext,"admitted_converter",return_value=self.f.converter) as provider:
            bad=copy.deepcopy(doc);bad["observations"]=99
            self.assertEqual(self.post(ext.PREFIX+"/evidence",bad).status_code,422)
            r=self.post(ext.PREFIX+"/evidence",doc)
            self.assertEqual(r.status_code,200,r.text)
            saved=r.json();key=saved["evidence_id"]
            self.assertFalse(saved["origin_authenticated"])
            self.assertEqual(saved["group_counts"]["joint_group"]["a"*64],4)
            provider.assert_not_called()
            self.assertEqual(self.get(ext.PREFIX+"/evidence").json()["evidence_ids"],[key])
            self.assertEqual(self.get(ext.PREFIX+"/evidence/"+key).json(),saved)
            wrong=copy.deepcopy(self.payload);wrong["evidence_id"]=key
            wrong["selected_pairs"]=[[[1,1],[2,1],[6,1],[7,1]]]
            self.assertEqual(self.post(self.prefix,wrong).status_code,422)
            wrong=copy.deepcopy(self.payload);wrong["evidence_id"]=key
            wrong["base_request"]["installed_season_game_build"]="12.1.7.99999"
            self.assertEqual(self.post(self.prefix,wrong).status_code,422)
            provider.assert_not_called()
            r=self.post(self.prefix,{**self.payload,"evidence_id":key})
            self.assertEqual(r.status_code,200,r.text)
            p=r.json()["plan"]
            self.assertEqual([x["evidence"]["count"] for x in p],[3,1])
            self.assertEqual(p[0]["evidence"]["observations"],5)
            self.assertEqual(p[0]["native_budget"],64)
            self.assertEqual(p[0]["combat"],{"targets":3,"duration_seconds":240})
            self.assertEqual(p[0]["evidence"]["evidence_id"],key)
            self.assertEqual(self.get(self.prefix+"/"+r.json()["campaign_id"]+"/plan").json()["plan"],p)

class TraitProvider(unittest.TestCase):
    def test_pinned_source_cache_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)/"sources";raw=raw_source();rev="a"*40;build="12.1.7.71401"
            blob=conv.git_blob(raw)
            with mock.patch.object(source.source,"discover_generated_tree",return_value={"trait_data.inc":{"sha":blob,"size":len(raw)}}) as tree, \
                 mock.patch.object(source.source,"fetch_generated_blob",return_value=raw) as fetch:
                self.assertEqual(source.trait_bytes(root,rev,build),(raw,blob))
                self.assertEqual(source.trait_bytes(root,rev,build),(raw,blob))
                tree.assert_called_once();fetch.assert_called_once()
                (root/rev/"trait_data.inc").write_bytes(raw+b"changed")
                with self.assertRaisesRegex(ValueError,"TRAIT_SOURCE_CACHE_INVALID"):
                    source.trait_bytes(root,rev,build)
    def test_managed_binding_and_existing_season_admission(self):
        f=fixture.AddonB();f.setUp();self.addCleanup(f.doCleanups)
        app=web.create_app(root=f.folder.parent/"runs",token="fixture-token")
        jobs=app.state.jobs;updater=app.state.simc_updates
        req=web.LongRunStartRequest.model_validate(f.request)
        active=dict(source_revision_full=req.revision,revision_short=req.revision[:7],
                    source_game_build=req.installed_season_game_build,sha256=conv.file_sha(f.exe))
        raw=raw_source()
        with mock.patch.object(web,"_v680_exact_installed_optional_document",return_value={"fixture":True}) as admission, \
             mock.patch.object(updater,"_read",return_value={"active":active}), \
             mock.patch.object(updater,"_binary",return_value=str(f.exe)), \
             mock.patch.object(source,"trait_bytes",return_value=(raw,conv.git_blob(raw))) as trait:
            c=source.admitted_converter(jobs,updater,req)
            self.assertEqual(c.identity["binary_sha256"],active["sha256"])
            admission.assert_called_once();trait.assert_called_once()
            active["source_game_build"]="12.1.7.99999"
            with self.assertRaisesRegex(ValueError,"MANAGED_SIMC_BUILD_UNVERIFIED"):
                source.admitted_converter(jobs,updater,req)
            trait.assert_called_once()
if __name__=="__main__":unittest.main()
