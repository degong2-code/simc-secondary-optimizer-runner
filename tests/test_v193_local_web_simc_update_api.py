"""v193: existing loopback security applies to updater, zero Native or HTTP."""
import pathlib,ssl,sys,tempfile,unittest,urllib.error
from unittest import mock
from fastapi.testclient import TestClient
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as web
import v193_simc_local_updater as update
class SimCUpdateWeb(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.app=web.create_app(root=self.root/"runs",token="v193-local-token",
                               update_root=self.root/"managed",
                               update_platform="win32")
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.h={"x-simc-local-token":"v193-local-token",
                "origin":"http://127.0.0.1:8765"}
    def test_status_no_network_no_files_and_routes_auth(self):
        with mock.patch.object(update,"fetch_index",
            side_effect=AssertionError("MUST_NOT_FETCH_WHILE_STATUS")):
            self.assertEqual(self.client.get("/api/v1/simc-updates/status").status_code,403)
            resp=self.client.get("/api/v1/simc-updates/status",headers=self.h)
            self.assertEqual(resp.status_code,200,resp.text)
            self.assertIsNone(resp.json()["active_binary"])
        self.assertFalse((self.root/"managed").exists())
        self.assertEqual(self.client.post("/api/v1/simc-updates/check",
                         json={},headers=self.h|{"origin":"http://evil.test"}).status_code,403)
        self.assertEqual(self.client.post("/api/v1/simc-updates/install",
                         json={"filename":"x"},headers=self.h).status_code,422)
        self.assertEqual(self.client.post("/api/v1/simc-updates/rollback",
                         json={},headers=self.h).status_code,422)
    def test_explicit_post_check_install_no_autodownload_and_same_offer(self):
        html='<a href="simc-1215-01-win64-710c240.7z">Official</a>'
        with mock.patch.object(update,"fetch_index",return_value=html):
            status=self.client.post("/api/v1/simc-updates/check",
                                    json={},headers=self.h)
        self.assertEqual(status.status_code,200,status.text)
        self.assertTrue(status.json()["installation_requires_confirmation"])
        self.assertEqual(status.json()["candidate"]["revision_short"],"710c240")
        response=self.client.post("/api/v1/simc-updates/install",
                      json={"filename":"simc-1215-02-win64-710c241.7z"},headers=self.h)
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()["detail"]["code"],
                         "EXPLICIT_RECENT_OFFICIAL_OFFER_REQUIRED")
        self.assertFalse((self.root/"managed"/"installed.json").exists())
    def test_https_certificate_problem_has_specific_code_and_manual_fallback(self):
        fail=urllib.error.URLError(ssl.SSLCertVerificationError("self-signed certificate"))
        alt={"source":"OFFICIAL_SIMC_GITHUB_ACTIONS",
             "run_id":40999844143,"artifact_id":12953786078,
             "artifact_zip_url":"https://github.com/simulationcraft/simc-publish/actions/runs/40999844143/artifacts/12953786078"}
        with mock.patch.object(update,"fetch_index",side_effect=fail),\
             mock.patch.object(update,"fetch_github_nightly",return_value=alt):
            response=self.client.post("/api/v1/simc-updates/check",
                                      json={},headers=self.h)
        self.assertEqual(response.status_code,200,response.text)
        payload=response.json()
        self.assertEqual(payload["official_index_problem"],
                         "OFFICIAL_NIGHTLY_TLS_CERTIFICATE_INVALID")
        self.assertFalse(payload["direct_install_available"])
        self.assertEqual(payload["github_alternative"]["artifact_id"],12953786078)
        self.assertIsNone(payload["candidate"])
        self.assertFalse((self.root/"managed"/"installed.json").exists())

    def test_local_install_endpoint_is_token_gated_and_bad_path_fails_closed(self):
        path="/api/v1/simc-updates/install-local"
        data={"archive_path":str(self.root/"not-official.zip")}
        self.assertEqual(self.client.post(path,json=data).status_code,403)
        res=self.client.post(path,json=data,headers=self.h)
        self.assertEqual(res.status_code,422,res.text)
        self.assertEqual(res.json()["detail"]["code"],
                         "LOCAL_NIGHTLY_FILE_NOT_FOUND")
        archive=self.root/"simc-nightly-win64-midnight.zip"
        archive.write_bytes(b"PK"+b"x"*110000)
        zip_response=self.client.post(path,headers=self.h,
                         json={"archive_path":str(archive)})
        self.assertEqual(zip_response.status_code,422)
        self.assertEqual(zip_response.json()["detail"]["code"],
                         "LOCAL_GITHUB_ARTIFACT_ZIP_EXTRACT_7Z_FIRST")
        self.assertFalse((self.root/"managed").exists())

    def test_self_built_actions_zip_import_route_is_token_gated(self):
        url="/api/v1/simc-updates/install-self-built"
        path=str(self.root/"missing-self-built.zip")
        self.assertEqual(self.client.post(url,json={"artifact_path":path}).status_code,403)
        self.assertEqual(self.client.post(url,headers=self.h,json={}).status_code,422)
        result=self.client.post(url,headers=self.h,json={"artifact_path":path})
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(result.json()["detail"]["code"],"SIMC_ARTIFACT_ZIP_INVALID")
        self.assertFalse((self.root/"managed"/"installed.json").exists())

    def test_one_click_updater_route_token_gate_and_user_click_contract(self):
        path="/api/v1/simc-updates/prepare-auto"
        self.assertEqual(self.client.post(path,json={}).status_code,403)
        shown={"schema":"v660_simc_one_click_provision_v1",
               "status":"SOURCE_BUILD_REQUIRES_REMOTE_BUILDER",
               "server_build_trigger_available":False,
               "native_dps_calls_now":0}
        with mock.patch.object(web.simc_one_click,"prepare_one_click",
                               return_value=shown) as used:
            response=self.client.post(path,json={},headers=self.h)
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()["status"],shown["status"])
            used.assert_called_once_with(self.app.state.simc_updates)
        self.assertFalse((self.root/"managed").exists())

    def test_local_build_callback_is_explicit_and_progress_token_gated(self):
        route="/api/v1/simc-updates/prepare-auto"
        progress="/api/v1/simc-updates/local-build-progress"
        self.assertEqual(self.client.get(progress).status_code,403)
        self.assertFalse(self.client.get(progress,headers=self.h).json()["active"])
        source={"revision_full":"a"*40,"source_build":"12.1.7.71263","source_headers_checked":3}
        def choose(manager,**kwargs):
            self.assertIn("local_builder",kwargs)
            return kwargs["local_builder"](source,source["source_build"])
        with mock.patch.object(web.simc_one_click,"prepare_one_click",side_effect=choose), \
             mock.patch.object(web.simc_local_build.LocalBuilder,"build",
                               return_value={"status":"LOCAL_BUILD_TOOLS_REQUIRED"}) as build:
            got=self.client.post(route,json={"allow_local_build":True},headers=self.h)
            self.assertEqual(got.json()["status"],"LOCAL_BUILD_TOOLS_REQUIRED")
            build.assert_called_once_with(source,source["source_build"],allow_tool_install=False)
            build.reset_mock()
            got=self.client.post(route,json={"allow_local_build":True,"allow_tool_install":True},headers=self.h)
            build.assert_called_once_with(source,source["source_build"],allow_tool_install=True)
        self.assertEqual(self.client.post(route,json={"source_sha":"a"*40},headers=self.h).status_code,422)

    def test_prepare_progress_tracks_only_current_request_and_cleans_up(self):
        route="/api/v1/simc-updates/prepare-auto"
        progress="/api/v1/simc-updates/prepare-progress?request_id="
        key="a"*32
        self.assertEqual(self.client.get(progress+key).status_code,403)
        def choose(manager,**kwargs):
            observer=kwargs["progress"]
            for phase in ("CHECK_LIVE","CHECK_OFFICIAL","DOWNLOAD_PUBLIC","VERIFY_CLI"):
                observer(phase)
                self.assertEqual(self.client.get(progress+key,headers=self.h).json(),{"phase":phase})
                self.assertEqual(self.client.get(progress+"b"*32,headers=self.h).json(),{"phase":None})
            return {"status":"NO_COMPATIBLE_BINARY_AVAILABLE"}
        with mock.patch.object(web.simc_one_click,"prepare_one_click",side_effect=choose):
            result=self.client.post(route,json={},headers=self.h|{"x-simc-season-progress":key})
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.client.get(progress+key,headers=self.h).json(),{"phase":None})
        with mock.patch.object(web.simc_one_click,"prepare_one_click",side_effect=update.UpdateBlocked("FIXTURE_FAIL")):
            result=self.client.post(route,json={},headers=self.h|{"x-simc-season-progress":key})
        self.assertEqual(result.status_code,422)
        self.assertEqual(self.client.get(progress+key,headers=self.h).json(),{"phase":None})

    def test_native_worker_running_blocks_manage_actions(self):
        fake=mock.Mock();fake.poll.return_value=None
        self.app.state.jobs.children["a"*20]=fake
        # Status only reads local managed metadata: no binary switch or HTTP.
        with mock.patch.object(update,"fetch_index",
                               side_effect=AssertionError("STATUS_CANNOT_FETCH")):
            status=self.client.get("/api/v1/simc-updates/status",headers=self.h)
        self.assertEqual(status.status_code,200,status.text)
        self.assertIsNone(status.json()["active_binary"])
        for route,payload in (("prepare-auto",{}),
                              ("check",{}),
                              ("install",{"filename":"simc-1215-01-win64-710c240.7z"}),
                              ("install-local",{"archive_path":"C:\\\\SimC\\\\simc-1215-01-win64-710c240.7z"}),
                              ("install-self-built",{"artifact_path":"C:\\\\SimC\\\\simc-win64-cli.zip"}),
                              ("rollback",{})):
            response=self.client.post("/api/v1/simc-updates/"+route,
                                      json=payload,headers=self.h)
            self.assertEqual(response.status_code,409,response.text)
            self.assertEqual(response.json()["detail"]["code"],
                             "ACTIVE_SIMC_JOB_UPDATE_BLOCKED")
if __name__=="__main__":unittest.main()
