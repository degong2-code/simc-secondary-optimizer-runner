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

    def test_real_http_campaign_checkpoint_and_core_calls(self):
        jobs=self.app.state.jobs
        def prepare_session(request):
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
             mock.patch.object(jobs,"is_active",return_value=True), \
             mock.patch.object(jobs,"longrun_cancel") as stop:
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
            prepare.assert_called_once();launch.assert_called_once()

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
