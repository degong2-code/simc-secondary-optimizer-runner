"""Optional extension integration: real HTTP app/auth/SQLite; core I/O mocked.

No installed season, network collection, SimC or user-PC acceptance claim.
"""
import copy
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
sys.path.insert(0,str(ROOT/"addons"))

from fastapi.testclient import TestClient
import v113_local_web_api as web
import ssfindout_addon_a_web as addon
import test_ssfindout_addon_a as plan_tests


class AddonAWeb(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)/"runs"
        self.app=web.create_app(root=self.root,token="fixture-token",
                                optional_web_extension=addon)
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.headers={"x-simc-local-token":"fixture-token"}
        self.prefix=addon.PREFIX+"/campaigns"
        # Existing synthetic core session fixture; no second engine.
        self.fixture=plan_tests.AddonAExecution()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.request=copy.deepcopy(self.fixture.request)
        self.request["controls"]["trinket_ids"]=[]
        self.request["controls"]["final_T"]=3150
        self.request["controls"]["power_infusion"]=True

    def post(self,url,payload):
        return self.client.post(url,json=payload,headers=self.headers)

    def get(self,url):
        return self.client.get(url,headers=self.headers)

    def make(self):
        # The empty baseline search dimension is intentional.
        payload={"base_request":self.request,"mode":"trinkets",
                 "trinket_ids":[11,22,33],"locked_trinket_ids":[33]}
        result=self.post(self.prefix,payload)
        self.assertEqual(result.status_code,200,result.text)
        return result.json()

    def test_opt_in_routes_assets_firewall_and_no_launch_on_get(self):
        plain=TestClient(web.create_app(root=self.root,token="fixture-token"),
                         base_url="http://127.0.0.1:8765")
        self.assertNotIn(addon.script_path,plain.get("/").text)
        self.assertEqual(plain.get(self.prefix,headers=self.headers).status_code,404)
        self.assertIn(addon.script_path,self.client.get("/").text)
        script=self.client.get(addon.script_path)
        self.assertEqual(script.status_code,200)
        self.assertIn("script-src 'self'",script.headers["content-security-policy"])
        self.assertEqual(self.client.get(self.prefix).status_code,403)
        self.assertEqual(self.client.get(self.prefix,headers={
            **self.headers,"origin":"https://example.invalid"}).status_code,403)
        self.assertEqual(self.client.post(self.prefix,headers=self.headers,
                                          data="x").status_code,415)
        self.assertEqual(self.get(self.prefix).json(),{"campaign_ids":[]})
        self.assertFalse((self.root/"_addon_a_campaigns").exists())
        self.assertEqual(self.get(self.prefix+"/not-a-key").status_code,404)
        invalid={"base_request":self.request,"mode":"joint","trinket_ids":[True,22]}
        self.assertEqual(self.post(self.prefix,invalid).status_code,422)

    def test_actual_core_fresh_stage_defers_only_repeated_parent_preflight(self):
        jobs=self.app.state.jobs
        req=web.LongRunStartRequest.model_validate(self.request)
        folder=jobs.root/("f"*20)
        (folder/"generated").mkdir(parents=True)
        environment={"fresh_v212_installed_manifest_sha256":"b"*64}
        def staged(*args,**kwargs):
            return folder,{"environment_manifest":dict(environment),
                "session_id":folder.name,"native_attempt_ceiling_cumulative":64,
                "new_dps_native_calls":0}
        lr=web.longrun_sessions
        events=[]
        with mock.patch.object(jobs,"_longrun_stage",side_effect=staged), \
             mock.patch.object(jobs,"_read_environment_summary",return_value=environment), \
             mock.patch.object(jobs,"_check_prepared_environment"), \
             mock.patch.object(jobs,"is_active",return_value=False), \
             mock.patch.object(jobs,"args_for_existing",
                               side_effect=lambda *a,**k:events.append("VERIFY")), \
             mock.patch.object(lr,"establish",
                               side_effect=lambda *a,**k:events.append("ESTABLISH")), \
             mock.patch.object(lr,"state"), \
             mock.patch.object(web.subprocess,"Popen",
                               side_effect=lambda *a,**k:events.append("SPAWN") or mock.Mock()):
            receipt=jobs.longrun_prepare(req,defer_worker_validation=True)
            self.assertTrue(receipt["worker_validation_deferred"])
            self.assertEqual(receipt["status"],"LONGRUN_SOURCE_STAGED_NO_DPS_NATIVE")
            self.assertEqual(events,[])
            self.assertTrue(lr.fresh_unestablished(folder,64))
            # Real launch method still calls the original full verification
            # and stage establishment BEFORE spawning the worker.
            result=jobs.longrun_launch(folder,budget=64,continuous=True)
            self.assertEqual(result["status"],"LONGRUN_WORKER_STARTED")
            self.assertEqual(events,["VERIFY","ESTABLISH","SPAWN"])
            self.assertFalse(lr.fresh_unestablished(folder,64))  # worker log exists
            events.clear()
            ordinary=jobs.longrun_prepare(req)
            self.assertNotIn("worker_validation_deferred",ordinary)
            self.assertEqual(events,["VERIFY","ESTABLISH"])
            events.clear()
            established=jobs.longrun_prepare(req,defer_worker_validation=True)
            self.assertNotIn("worker_validation_deferred",established)
            self.assertEqual(events,["VERIFY","ESTABLISH"])
        # Never spawn a worker when launch-time source verification fails.
        with mock.patch.object(jobs,"_read_environment_summary",return_value=environment), \
             mock.patch.object(jobs,"_check_prepared_environment"), \
             mock.patch.object(jobs,"is_active",return_value=False), \
             mock.patch.object(jobs,"args_for_existing",side_effect=ValueError("source drift")), \
             mock.patch.object(web.subprocess,"Popen") as spawn:
            with self.assertRaises(web.HTTPException):
                jobs.longrun_launch(folder,budget=64,continuous=True)
            spawn.assert_not_called()

    def test_real_http_campaign_checkpoint_and_core_calls(self):
        jobs=self.app.state.jobs
        def prepare_session(request,**kwargs):
            self.assertTrue(kwargs.get("defer_worker_validation"))
            self.assertTrue(callable(kwargs.get("progress")))
            folder=jobs.root/self.fixture.sid
            folder.mkdir(parents=True,exist_ok=True)
            (folder/"V106_SESSION_IDENTITY.json").write_text("{}",encoding="utf8")
            return self.fixture.jobs.longrun_prepare(request)
        with mock.patch.object(jobs,"longrun_prepare",
                               side_effect=prepare_session) as prepare, \
             mock.patch.object(jobs,"inputs",side_effect=self.fixture.jobs.inputs), \
             mock.patch.object(jobs,"longrun_status",
                               side_effect=self.fixture.jobs.longrun_status), \
             mock.patch.object(jobs,"longrun_launch",
                               side_effect=self.fixture.jobs.longrun_launch) as launch, \
             mock.patch.object(jobs,"is_active",side_effect=self.fixture.jobs.is_active), \
             mock.patch.object(jobs,"longrun_cancel") as stop, \
             mock.patch.object(jobs,"longrun_result",side_effect=self.fixture.jobs.longrun_result), \
             mock.patch.object(jobs,"longrun_result_context",side_effect=self.fixture.jobs.longrun_result_context):
            doc=self.make()
            key=doc["campaign_id"]
            url=self.prefix+"/"+key
            self.assertEqual(doc["planned_count"],2)
            self.assertEqual(doc["status"]["counts"],{"PENDING":2})
            self.assertEqual(self.get(self.prefix).json()["campaign_ids"],[key])
            self.assertEqual(self.get(url+"/comparison").json()["completed_count"],0)
            prepare.assert_not_called();launch.assert_not_called()
            r=self.post(url+"/advance",{})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["state"],"PREPARED")
            exact=prepare.call_args.args[0].model_dump(mode="json")
            self.assertEqual(exact["controls"]["trinket_ids"],[11,33])
            expected=web.LongRunStartRequest.model_validate(self.request).model_dump(mode="json")
            expected["controls"]["trinket_ids"]=[11,33]
            self.assertEqual(exact,expected)
            r=self.post(url+"/advance",{})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["state"],"ACTIVE")
            launch.assert_called_once()
            self.fixture.core_state("CHECKPOINTED",active=True,worker="RUNNING",
                                    completed=2,attempts=2)
            r=self.post(url+"/advance",{})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["native_progress"],{"completed_cases":2,
                "native_attempts":2,"native_budget":64,"worker_running":True})
            prepare.assert_called_once();launch.assert_called_once()
            r=self.post(url+"/cancel",{})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["state"],"CAMPAIGN_PAUSED")
            stop.assert_called_once()
            self.assertEqual(self.get(url).json()["paused"],True)
            # Server restart restores the exact saved campaign, without
            # background advance, another prepare, or a second worker.
            restored=TestClient(web.create_app(root=self.root,token="fixture-token",
                optional_web_extension=addon),base_url="http://127.0.0.1:8765")
            self.assertEqual(restored.get(url,headers=self.headers).json()["paused"],True)
            self.assertEqual(self.post(url+"/advance",{}).json()["state"],"CAMPAIGN_PAUSED")
            early=self.post(url+"/advance",{"resume":True}).json()
            self.assertEqual(early["state"],"CAMPAIGN_PAUSED")
            self.assertEqual(early["detail"],"ADDON_A_CANCEL_SETTLING")
            self.assertTrue(self.get(url).json()["paused"])
            prepare.assert_called_once();launch.assert_called_once()
            self.fixture.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",
                                    completed=2,attempts=2)
            r=self.post(url+"/advance",{"resume":True})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["state"],"ACTIVE")
            self.assertEqual(r.json()["session_id"],self.fixture.sid)
            self.assertEqual(launch.call_count,2)
            self.assertFalse(self.get(url).json()["paused"])
            self.fixture.complete_core(T=3150)
            r=self.post(url+"/advance",{})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["state"],"COMPLETE")
            comparison=self.get(url+"/comparison").json()
            self.assertEqual(comparison["state"],"PARTIAL")
            self.assertEqual(comparison["completed_count"],1)
            self.assertEqual(comparison["rows"][0]["final_T"],3150)
            self.assertEqual(comparison["rows"][0]["session_id"],self.fixture.sid)
            self.assertEqual(self.get(url+"/completed/1").json()["result"],
                             self.fixture.jobs.longrun_result.return_value)
            prepare.assert_called_once()
            self.assertEqual(launch.call_count,2)

    def test_all_three_modes_via_http_preserve_exact_fixed_controls(self):
        craft=plan_tests.craft_pair()
        alternative=copy.deepcopy(craft[0])
        alternative.update(slot="hands",item_id=103)
        candidates=[*craft,alternative]
        for mode in ("trinkets","embellishments","joint"):
            with self.subTest(mode=mode):
                request=copy.deepcopy(self.request)
                search_t=mode!="embellishments"
                search_c=mode!="trinkets"
                request["controls"]["trinket_ids"]=[] if search_t else [22,11]
                request["controls"]["embellishments"]=[] if search_c else craft
                payload={"base_request":request,"mode":mode,
                         "trinket_ids":[11,22,33] if search_t else None,
                         "embellishment_candidates":candidates if search_c else None,
                         "locked_trinket_ids":[33] if search_t else None,
                         "locked_embellishments":[craft[1]] if search_c else None}
                response=self.post(self.prefix,payload)
                self.assertEqual(response.status_code,200,response.text)
                doc=response.json()
                self.assertEqual(doc["planned_count"],4 if mode=="joint" else 2)
                self.assertEqual(doc["status"]["counts"],{"PENDING":doc["planned_count"]})
                import sqlite3,json
                path=self.root/"_addon_a_campaigns"/doc["campaign_id"]/addon.DB
                with sqlite3.connect(path) as db:
                    plans=[json.loads(row[0]) for row in db.execute(
                        "SELECT plan FROM candidates ORDER BY ordinal")]
                for plan in plans:
                    expected=copy.deepcopy(request["controls"])
                    if search_t:
                        expected["trinket_ids"]=plan["controls"]["trinket_ids"]
                        self.assertIn(33,expected["trinket_ids"])
                    if search_c:
                        expected["embellishments"]=plan["controls"]["embellishments"]
                        self.assertIn(craft[1],expected["embellishments"])
                    self.assertEqual(plan["start_request"]["controls"],expected)
                report=self.get(self.prefix+"/"+doc["campaign_id"]+"/comparison").json()
                self.assertEqual(report["mode"],mode)
                self.assertEqual(report["completed_count"],0)

    def test_failed_create_and_untrusted_detail(self):
        invalid={"base_request":self.request,"mode":"trinkets","trinket_ids":[11,11]}
        r=self.post(self.prefix,invalid)
        self.assertEqual(r.status_code,422,r.text)
        self.assertEqual(self.get(self.prefix).json()["campaign_ids"],[])
        self.assertEqual(addon._safe_view({"detail":"OSError:C:/private/path"})["detail"],
                         "ADDON_A_LOCAL_EXECUTION_HELD")
        self.assertEqual(addon._safe_view({"current":{"detail":
                         "SessionBlocked:V106_ADDON_A_FIXED_SPECIAL_SOURCE_PENDING:private"}}),
                         {"current":{"detail":"V106_ADDON_A_FIXED_SPECIAL_SOURCE_PENDING"}})


if __name__=="__main__":unittest.main()
