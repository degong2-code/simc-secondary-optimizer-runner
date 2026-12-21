"""P1-WEB-1 FastAPI HTTP boundary; all tests OFFLINE, never execute SimC."""
import copy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

from fastapi import HTTPException
from fastapi.testclient import TestClient

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as web
import v106_user_session_controller as sessions
from tests.test_v106_user_session_controller import fake_native
from tests.test_v213_source_to_catalog import SourceToCatalogTests
import v213_source_to_catalog as source_bridge
# P1 v677: include exact-source budget/browser regressions in the established API gate.
from tests.test_v677_existing_budget_readonly_p1 import ExistingBudgetReadOnlyHTTP, ExistingBudgetReadOnlyBrowser

class LocalWebAPIOffline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.binary=self.root/"fake_simc.exe"
        self.binary.write_bytes(b"FAKE_SIMC_BINARY_ZERO_NATIVE")
        self.controls=sessions.standard_controls()
        self.payload={"controls":self.controls,"binary":str(self.binary),
                      "revision":"7bc1071","static_cache":None}
        self.app=web.create_app(root=self.root/"runs",token="offline-only-token")
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.headers={"x-simc-local-token":"offline-only-token",
                      "origin":"http://127.0.0.1:8765"}
        self.postheaders=self.headers|{"content-type":"application/json"}

    def post(self,path,data=None):
        return self.client.post(path,json=data if data is not None else {},
                                headers=self.postheaders)

    def test_local_build_failure_actual_http_phase_and_log(self):
        endpoint="/api/v1/simc-updates/prepare-auto"
        source={"revision_full":"a"*40,"source_build":"12.1.7.71263","source_headers_checked":3}
        build=source["source_build"]
        manager=self.app.state.simc_updates
        def provision(_manager,**kwargs):
            return kwargs["local_builder"](source,build)
        with mock.patch.object(manager,"platform","win32"), \
             mock.patch.object(web.simc_one_click,"prepare_one_click",side_effect=provision), \
             mock.patch.object(web.simc_local_build,"discover_tools",return_value={}), \
             mock.patch.object(web.simc_local_build.retail,"discover",return_value={"game_build":build}), \
             mock.patch.object(web.simc_local_build,"fetch_source",
                side_effect=web.simc_updates.UpdateBlocked("SIMC_LOCAL_SOURCE_FETCH_FAILED")):
            self.assertEqual(self.client.post(endpoint,json={"allow_local_build":True}).status_code,403)
            result=self.post(endpoint,{"allow_local_build":True})
        self.assertEqual(result.status_code,422,result.text)
        log=manager.root/"local-build"/"last-build.log"
        self.assertEqual(result.json()["detail"],{"code":"SIMC_LOCAL_SOURCE_FETCH_FAILED",
            "stage":"SIMC_LOCAL_BUILD","build_phase":"SOURCE","build_log_path":str(log)})
        self.assertTrue(log.is_file())
        self.assertIsNone(manager.status()["installed"])
        self.assertFalse(self.client.get("/api/v1/simc-updates/local-build-progress",
            headers=self.headers).json()["active"])

    def test_active_installed_request_explicit_combat_policy(self):
        # Exercise the real effective-user boundary, not an environment
        # rebuild or a fake Native result. Other selection fields unchanged.
        base=web.UserRequest(**self.payload)
        legacy,_=self.app.state.jobs._effective_user(base)
        self.assertNotIn("vary_combat_length_pct",legacy["combat"])
        fresh=base.model_copy(update={"current_season_product":True,
            "installed_manifest_sha256":"a"*64,
            "installed_season_game_build":"12.1.7.71319"})
        current,_=self.app.state.jobs._effective_user(fresh)
        self.assertEqual(current["combat"]["vary_combat_length_pct"],20)
        self.assertIs(current["combat"]["fixed_time"],True)
        explicit=fresh.model_copy(update={"controls":{**fresh.controls,
            "vary_combat_length_pct":0,"fixed_time":False}})
        override,_=self.app.state.jobs._effective_user(explicit)
        self.assertEqual(override["combat"]["vary_combat_length_pct"],0)
        self.assertIs(override["combat"]["fixed_time"],False)

    def test_joint_controls_only_installed_cubic64_and_safe_source_scope(self):
        import joint_static_options as joint
        controls={**self.controls,"joint_static_intent":{"flask":"auto","crafted":{}},
            "report_options":{"report_details":False,"collect_action_sequence":False},
            "research_profileset_group_size":64,"research_cubic24":True}
        p=web.UserRequest(**{**self.payload,"controls":controls,
            "current_season_product":True,"revision":"a"*40,
            "installed_manifest_sha256":"b"*64,"installed_season_game_build":"12.1.7.71319"})
        user,_=self.app.state.jobs._effective_user(p)
        self.assertEqual(user["joint_static_intent"],controls["joint_static_intent"])
        self.assertNotIn("joint_static_source_sha256",user)
        for changes in ({"current_season_product":False},{"revision":"a"*7},
                        {"installed_manifest_sha256":None}):
            with self.assertRaises(sessions.SessionBlocked):
                self.app.state.jobs._effective_user(p.model_copy(update=changes))
        wrong={**controls,"joint_static_intent":{"flask":"auto","crafted":{"feet":"auto"}}}
        with self.assertRaisesRegex(sessions.SessionBlocked,"JOINT_INTENT_OWNER_MISMATCH"):
            self.app.state.jobs._effective_user(p.model_copy(update={"controls":wrong}))
        with self.assertRaisesRegex(sessions.SessionBlocked,"USER_INPUT_FIELDS"):
            self.app.state.jobs._effective_user(p.model_copy(update={"controls":{**controls,
                "joint_static_source_sha256":"c"*64}}))
        self.assertEqual(joint.flask_source_scope_sha256({"rows":[],"new_native_calls":2}),
                         joint.flask_source_scope_sha256({"rows":[],"new_native_calls":0}))
        self.assertNotEqual(joint.flask_source_scope_sha256({"rows":[]}),
                            joint.flask_source_scope_sha256({"rows":[{"token":"test"}]}))
        self.assertEqual(web.blocked(ValueError("JOINT_GROUP_OWNER_SCOPE_PENDING:private")).detail,
                         {"code":"JOINT_GROUP_OWNER_SCOPE_PENDING"})
        with self.assertRaises(HTTPException) as exc:
            self.app.state.jobs._longrun_stage(web.LongRunStartRequest(**{
                **p.model_dump(exclude={"fresh_season_build","measure_fury_G_source_only"}),
                "max_native_calls":12}))
        self.assertEqual(exc.exception.detail["code"],"JOINT_REQUIRES_V293_CUBIC64")

    def test_optional_season_source_investigation_explicit_route(self):
        payload={"revision":"a"*40,"game_build":"12.1.7.71319"}
        endpoint="/api/v1/season-content/investigate-source"
        with mock.patch.object(web.season_inventory,"investigate",
                return_value={"status":"SOURCE_INVENTORY_UNAVAILABLE"}) as research:
            self.assertEqual(self.client.post(endpoint,json=payload).status_code,403)
            self.assertEqual(self.post(endpoint,{**payload,"revision":"main"}).status_code,422)
            self.assertEqual(self.post(endpoint,{**payload,"binary":"ignored"}).status_code,422)
            research.assert_not_called()
            r=self.post(endpoint,payload)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["status"],"SOURCE_INVENTORY_UNAVAILABLE")
            research.assert_called_once_with(self.app.state.simc_updates,
                revision="a"*40,game_build="12.1.7.71319",baseline_revision=None)

    def test_optional_season_source_content_route(self):
        payload={"revision":"a"*40,"game_build":"12.1.7.71319"}
        endpoint="/api/v1/season-content/inspect-source"
        with mock.patch.object(web.season_research,"investigate",
                return_value={"status":"CURRENT_INVENTORY_UNAVAILABLE"}) as research:
            self.assertEqual(self.client.post(endpoint,json=payload).status_code,403)
            self.assertEqual(self.post(endpoint,{**payload,"revision":"main"}).status_code,422)
            self.assertEqual(self.post(endpoint,{**payload,"paths":["a"]*7}).status_code,422)
            research.assert_not_called()
            r=self.post(endpoint,payload)
            self.assertEqual(r.status_code,200,r.text)
            research.assert_called_once_with(self.app.state.simc_updates,
                revision="a"*40,game_build="12.1.7.71319",baseline_revision=None,
                paths=None,profile_paths=[],offset=0)
            research.reset_mock()
            r=self.post(endpoint,{**payload,"profile_paths":["future.profile"],
                                  "module_option_groups":[["future.flags","future_state"]]})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(research.call_args.kwargs["module_option_groups"],[["future.flags","future_state"]])
            self.assertIn("rogue",research.call_args.kwargs["actor_keys"])

    def test_automatic_season_source_discovery_uses_current_supported_specs(self):
        payload={"revision":"a"*40,"game_build":"12.1.7.71319","auto_discover":True}
        endpoint="/api/v1/season-content/inspect-source"
        with mock.patch.object(web.season_research,"discover",
                return_value={"status":"NO_CANDIDATES_IN_EXAMINED_SCOPE","candidates":[]}) as discover:
            self.assertEqual(self.client.post(endpoint,json=payload).status_code,403)
            self.assertEqual(self.post(endpoint,{**payload,"paths":["source"]}).status_code,422)
            discover.assert_not_called()
            r=self.post(endpoint,payload)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["candidates"],[])
            discover.assert_called_once_with(self.app.state.simc_updates,
                revision="a"*40,game_build="12.1.7.71319",baseline_revision=None,
                offset=0,supported_specs=sessions.SUPPORTED)

    def test_source_discovered_local_input_definition_http(self):
        scope={"revision":"a"*40,"game_build":"12.1.7.71319"}
        key="future_sequence"
        report={"status":"OPTION_INPUT_CANDIDATES","source_revision":scope["revision"],
                "game_build":scope["game_build"],"candidates":[{"option_key":key,
                "witnesses":[{"path":"profiles/sample.simc","blob_sha":"1"*40}],
                "local_input":{"available":True,
                    "registrations":[{"path":"engine/player/player.cpp","blob_sha":"2"*40}],
                    "examples":["a:1/b:2"]}}]}
        path="/api/v1/season-content/register-local"
        payload={**scope,"label":"Future input","fields":[{"key":key,"label":"Sequence","separator":"|"}]}
        with mock.patch.object(web.season_modules,"LOCAL_ROOT",self.root/"local-models"), \
             mock.patch.object(web.season_research,"discover",return_value=report):
            self.assertEqual(self.client.post(path,json=payload).status_code,403)
            self.assertEqual(self.post(path,payload).status_code,422)
            self.assertEqual(self.post("/api/v1/season-content/inspect-source",
                                      {**scope,"auto_discover":True}).status_code,200)
            self.assertEqual(self.post(path,{**payload,"source_evidence":[]}).status_code,422)
            self.assertEqual(self.post(path,{**payload,"fields":[{"key":"threads","label":"Threads","separator":""}]}).status_code,422)
            r=self.post(path,payload)
            self.assertEqual(r.status_code,200,r.text)
            doc=r.json()["definition"]
            r=self.client.get("/api/v1/season-content/modules",params=scope,headers=self.headers)
            self.assertEqual(r.status_code,200,r.text)
            self.assertIn(doc,r.json()["modules"])
            r=self.post("/api/v1/season-content/import-module",{**scope,
                "definition_id":doc["definition_id"],"definition_sha256":doc["definition_sha256"],
                "profile_text":"mage=x\nfuture_sequence=b:4|a:1"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["choice"]["manual_assignments"],{key:"b:4|a:1"})

    def test_source_reviewed_season_module_catalog_and_import(self):
        scope={"game_build":"12.1.7.71319",
               "revision":"04e8e41dba7876cf9853224bf74fb7f7c60a8cab"}
        url="/api/v1/season-content/modules"
        self.assertEqual(self.client.get(url,params=scope).status_code,403)
        r=self.client.get(url,params=scope,headers=self.headers)
        self.assertEqual(r.status_code,200,r.text)
        doc=next(x for x in r.json()["modules"] if x["module_key"]=="midnight_omnium_folio")
        variant=doc["variants"][0]
        text="rogue=x\n"+"\n".join(k+"="+v for k,v in variant["assignments"].items())
        payload={**scope,"definition_id":doc["definition_id"],
                 "definition_sha256":doc["definition_sha256"],"profile_text":text}
        r=self.post("/api/v1/season-content/import-module",payload)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["choice"]["variant_id"],variant["id"])
        self.assertEqual(self.post("/api/v1/season-content/import-module",
            {**payload,"definition_sha256":"a"*64}).status_code,422)
        partial={**payload,"profile_text":"rogue=x\nomnium_talents=141198:1/136822:1"}
        r=self.post("/api/v1/season-content/import-module",partial)
        self.assertEqual(r.status_code,200,r.text)
        self.assertIsNone(r.json()["choice"])
        r=self.post("/api/v1/season-content/import-module",{**partial,"allow_manual":True})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["status"],"MANUAL_OPTION_INPUT")
        self.assertEqual(r.json()["choice"]["manual_assignments"],
                         {"omnium_talents":"141198:1/136822:1"})
        self.assertEqual(self.post("/api/v1/season-content/import-module",
            {**partial,"allow_manual":True,"profile_text":"omnium_talents=x threads=99"}).status_code,422)

    def plan(self):
        r=self.post("/api/v1/sessions/plan",self.payload)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()



    def test_v1047_source_only_reference_authenticates_original_level_not_new_G(self):
        build="12.9.1.99999"
        revision="a"*40
        root=self.root/"runs"
        stage=root/"_fresh_season_sources"/("wago_"+build)
        docs=stage/"fresh_source"
        docs.mkdir(parents=True)
        coordinator=web.environment_build
        path=stage/coordinator.fresh_stage.generation_paths(False)["v213"][1]
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({"game_build":build,"simc_revision":revision}),"utf8")
        request={"class":"mage","spec":"fire","target_ilevel":333}
        with mock.patch.object(coordinator,"_reuse_installed_reference_G",return_value=None), \
             mock.patch.object(coordinator.source_to_catalog,"verify_catalog"):
            self.assertIsNone(coordinator._selected_installed_common_reference(
                sessions_root=root,game_build=build,request=request,revision_hint=revision[:7]))
            ref=coordinator._selected_installed_common_reference(
                sessions_root=root,game_build=build,request=request,revision_hint=revision[:7],
                allow_source_only=True)
        self.assertIsNone(ref["owner"])  # no old G may enter current arithmetic
        artifact=ref["source_anchor"]["source_catalog_artifact_sha256"]
        key="b"*64
        context={"schema":"v216_common_preparation_source_references_v1",
                 "game_build":build,"simc_revision":revision,
                 "catalog_artifact_sha256":artifact,"sources":{}}
        snapshot={"installed_manifest_sha256":key,"source_catalog_artifact_sha256":artifact,
                  "environment_result":{"verified_target_ilevel":334,
                                        "common_preparation_sources":context}}
        (docs/("v113_profile_"+key[:20]+".json")).write_text(json.dumps(snapshot),"utf8")
        installed={"manifest_sha256":key,"game_build":build,"target_ilevel":334,
                   "official_G_reference_track":"fury_dual_2h","simc_revision":revision,
                   "source_catalog_artifact_sha256":artifact}
        with mock.patch.object(coordinator,"find_verified_installed_season_environment",
                               return_value=(installed,{})) as authenticate, \
             mock.patch.object(web,"_verified_saved_profile_snapshot",return_value=snapshot):
            self.assertEqual(web._verified_common_preparation_sources(root,ref,request),context)
            authenticate.assert_called_once_with(root,334,expected_game_build=build,
                expected_installed_manifest_sha256=key,exact_catalog_documents=True)
            # A separate current G owner also cannot restrict source locators
            # to the current level or G track.
            current={**ref,"owner":{"component":{"game_build":build},
                "source_catalog_artifact_sha256":artifact}}
            self.assertEqual(web._verified_common_preparation_sources(root,current,request),context)
            self.assertIsNone(web._verified_common_preparation_sources(root,
                {**ref,"revision":"c"*40},request))
        with mock.patch.object(coordinator,"find_verified_installed_season_environment",
                               return_value=None):
            self.assertIsNone(web._verified_common_preparation_sources(root,ref,request))

    def test_v970_workspace_reset_restore_preserves_old_data_and_blocks_requests(self):
        import v970_local_workspace as workspace
        manager=workspace.WorkspaceManager(self.root/"home")
        manager.home.mkdir()
        old=manager.current()
        (old/"runs").mkdir(parents=True)
        (old/"runs"/"old-data").write_bytes(b"original")
        (old/"simc-managed").mkdir()
        (old/"simc-managed"/"old-simc").write_bytes(b"old")
        app=web.create_app(root=old/"runs",token="offline-only-token",
                           workspace_manager=manager,batch_root=old/"v147_batch")
        client=TestClient(app,base_url="http://127.0.0.1:8765")
        endpoint="/api/v1/environment/workspace-change"
        payload={"action":"reset","confirm":True}
        self.assertEqual(client.post(endpoint,json=payload).status_code,403)
        self.assertEqual(client.post(endpoint,json={"action":"reset","confirm":False},
                                     headers=self.postheaders).status_code,422)
        self.assertEqual(manager.current(),old)
        sid="a"*20
        (old/"runs"/sid).mkdir()
        with mock.patch.object(app.state.jobs,"is_active",return_value=True):
            response=client.post(endpoint,json=payload,headers=self.postheaders)
        self.assertEqual(response.status_code,409)
        self.assertEqual(response.json()["detail"]["code"],"WORKSPACE_ACTIVE_CALCULATION")
        self.assertEqual(manager.current(),old)
        response=client.post(endpoint,json=payload,headers=self.postheaders)
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(response.json()["restart_required"])
        fresh=manager.current()
        self.assertNotEqual(fresh,old)
        self.assertEqual(list(fresh.iterdir()),[])
        self.assertEqual((old/"runs"/"old-data").read_bytes(),b"original")
        self.assertEqual((old/"simc-managed"/"old-simc").read_bytes(),b"old")
        self.assertEqual(client.post(endpoint,json=payload,headers=self.postheaders).status_code,409)
        self.assertEqual(client.post("/api/v1/environment/season-build",json={},
                         headers=self.postheaders).json()["detail"]["code"],"WORKSPACE_RESTART_REQUIRED")
        self.assertTrue(client.get("/api/v1/bootstrap").json()["environment_workspace"]["restart_required"])
        restarted=web.create_app(root=fresh/"runs",token="offline-only-token",
                                 workspace_manager=manager,batch_root=fresh/"v147_batch")
        new=TestClient(restarted,base_url="http://127.0.0.1:8765")
        self.assertTrue(new.get("/api/v1/bootstrap").json()["environment_workspace"]["can_restore"])
        self.assertEqual(new.get("/api/v1/sessions",headers=self.headers).json()["sessions"],[])
        (fresh/"runs").mkdir()
        (fresh/"runs"/"new-data").write_bytes(b"new")
        restored=new.post(endpoint,json={"action":"restore","confirm":True},headers=self.postheaders)
        self.assertEqual(restored.status_code,200,restored.text)
        self.assertEqual(manager.current(),old)
        self.assertEqual((fresh/"runs"/"new-data").read_bytes(),b"new")
        self.assertEqual((old/"runs"/"old-data").read_bytes(),b"original")

    def test_common_simc_adopts_legacy_previous_and_survives_reset_restore(self):
        import v970_local_workspace as workspace
        manager=workspace.WorkspaceManager(self.root/"home")
        manager.home.mkdir()
        old=manager.current()
        (old/"runs").mkdir(parents=True)
        (old/"simc-managed").mkdir()
        (old/"simc-managed"/"installed.json").write_text("legacy",encoding="utf8")
        manager.change(old,"reset")
        fresh=manager.current()
        shared=manager.common_simc_root()
        self.assertEqual(shared,old)
        calls=[]
        app=web.create_app(root=fresh/"runs",token="offline-only-token",
                           workspace_manager=manager,simc_root=shared,
                           workspace_restart=lambda:calls.append("restart"))
        self.assertEqual(app.state.simc_updates.root,old/"simc-managed")
        client=TestClient(app,base_url="http://127.0.0.1:8765")
        response=client.post("/api/v1/environment/workspace-change",
                             json={"action":"restore","confirm":True},headers=self.postheaders)
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(response.json()["automatic_restart"])
        self.assertEqual(calls,["restart"])
        self.assertEqual(manager.current(),old)
        self.assertEqual(manager.common_simc_root(),shared)
        manager.change(old,"reset")
        self.assertEqual(manager.common_simc_root(),shared)
        self.assertEqual((shared/"simc-managed"/"installed.json").read_text(),"legacy")

    def test_new_common_simc_location_not_owned_by_fresh_workspace(self):
        import v970_local_workspace as workspace
        manager=workspace.WorkspaceManager(self.root/"home")
        self.assertFalse(manager.home.exists())
        original=manager.current()
        shared=manager.common_simc_root()
        original.mkdir()
        self.assertEqual(shared,manager.control/"simc-common")
        manager.change(original,"reset")
        self.assertEqual(manager.common_simc_root(),shared)
        shared.mkdir()
        (shared/"simc-user-connection.json").write_text("shared",encoding="utf8")
        manager.change(manager.current(),"reset")
        self.assertEqual(manager.common_simc_root(),shared)
        self.assertEqual((shared/"simc-user-connection.json").read_text(),"shared")

    def test_v970_workspace_change_refuses_concurrent_season_request(self):
        import v970_local_workspace as workspace
        from concurrent.futures import ThreadPoolExecutor
        import threading
        manager=workspace.WorkspaceManager(self.root)
        old=manager.current()
        app=web.create_app(root=old/"runs",token="offline-only-token",workspace_manager=manager)
        client=TestClient(app,base_url="http://127.0.0.1:8765")
        entered=threading.Event()
        release=threading.Event()
        def build(*args,**kwargs):
            entered.set()
            if not release.wait(10):raise AssertionError("RELEASE_TIMEOUT")
            return {"status":"SOURCE_ONLY_PENDING","environment_ready":False}
        with mock.patch.object(app.state.jobs,"build_season_environment",side_effect=build):
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(client.post,"/api/v1/environment/season-build",
                    json={"game_build":"12.2.0.99999","target_ilevel":334},headers=self.postheaders)
                try:
                    self.assertTrue(entered.wait(10))
                    response=client.post("/api/v1/environment/workspace-change",
                        json={"action":"reset","confirm":True},headers=self.postheaders)
                    self.assertEqual(response.status_code,409)
                    self.assertEqual(response.json()["detail"]["code"],"WORKSPACE_CHANGE_BUSY")
                    self.assertEqual(manager.current(),old)
                finally:
                    release.set()
                future.result(timeout=10)

    def test_v967_season_progress_observes_actual_request_and_cleans_up(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        active=threading.Event()
        release=threading.Event()
        request_id="ab"*16
        endpoint="/api/v1/environment/season-build-progress"
        def read(identifier=request_id, headers=None):
            response=self.client.get(endpoint,params={"request_id":identifier},
                                     headers=self.headers if headers is None else headers)
            self.assertEqual(response.status_code,200,response.text)
            return response.json()
        def build(*args,**kwargs):
            observe=kwargs["stage_observer"]
            observe.evidence("WAGO_SOURCE","REUSED")
            observe.evidence("WAGO_SOURCE","C:/private/forbidden")
            observe.evidence("SECRET_PATH","VERIFIED")
            active.set()
            if not release.wait(10):
                raise AssertionError("PROGRESS_TEST_RELEASE_TIMEOUT")
            return {"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                    "environment_installed":False,"native_calls":0}
        self.assertEqual(read(),{"phase":None})
        self.assertEqual(self.client.get(endpoint,params={"request_id":request_id}).status_code,403)
        with mock.patch.object(web.environment_build,"build_environment",side_effect=build) as stage:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(self.client.post,"/api/v1/environment/season-build",
                    json={"game_build":"12.2.0.99999","target_ilevel":334},
                    headers=self.postheaders|{"x-simc-season-progress":request_id})
                try:
                    self.assertTrue(active.wait(10),"ACTUAL_BUILD_NOT_ENTERED")
                    self.assertEqual(read(),{"phase":"BUILD_ENVIRONMENT",
                        "evidence":{"CHECK_BUILD":"VERIFIED","WAGO_SOURCE":"REUSED"}})
                    self.assertEqual(read("cd"*16),{"phase":None})
                finally:
                    release.set()
                response=future.result(timeout=10)
            self.assertEqual(response.status_code,200,response.text)
            stage.assert_called_once()
            self.assertEqual(response.json()["web_progress_evidence"],
                             {"CHECK_BUILD":"VERIFIED","WAGO_SOURCE":"REUSED"})
            self.assertNotIn("progress",stage.call_args.kwargs["fresh_collection_inputs"])
        self.assertEqual(read(),{"phase":None})
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=ValueError("TEST_SOURCE_FAILURE")):
            response=self.client.post("/api/v1/environment/season-build",
                json={"game_build":"12.2.0.99999","target_ilevel":334},
                headers=self.postheaders|{"x-simc-season-progress":request_id})
        self.assertIn(response.status_code,(400,409,422))
        self.assertEqual(read(),{"phase":None})
        self.assertFalse((self.root/"runs").exists())

    def test_v1069_actual_start_progress_and_b8_check_survive_http(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        active=threading.Event()
        release=threading.Event()
        request_id="cd"*16
        endpoint="/api/v1/environment/season-build-progress"
        def read():
            response=self.client.get(endpoint,params={"request_id":request_id},
                                     headers=self.headers)
            self.assertEqual(response.status_code,200,response.text)
            return response.json()
        def plan(params):
            active.set()
            if not release.wait(10):raise AssertionError("START_PROGRESS_TIMEOUT")
            try:
                raise web.bootstrap.selected_budget.SelectedBudgetBlocked(
                    "B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND:C:/private/secret")
            except web.bootstrap.selected_budget.SelectedBudgetBlocked as cause:
                try:
                    raise web.bootstrap.UserScenarioBlocked(
                        "B8_SELECTED_G_L_PREFLIGHT_BLOCKED:"+str(cause)) from cause
                except web.bootstrap.UserScenarioBlocked as exc:
                    raise web.blocked(exc) from None
        payload={**self.payload,"current_season_product":True,
                 "max_native_calls":12,"continuous":False}
        self.assertEqual(read(),{"phase":None})
        with mock.patch.object(self.app.state.jobs,"plan",side_effect=plan) as run:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(self.client.post,"/api/v1/longrun/start",
                    json=payload,headers=self.postheaders|{"x-simc-season-progress":request_id})
                try:
                    if not active.wait(10):
                        self.fail("ACTUAL_START_NOT_ENTERED: "+(
                            future.result().text if future.done() else "request still pending"))
                    self.assertEqual(read(),{"phase":"OPTIMIZER_PROFILE","evidence":{}})
                    self.assertEqual(self.client.get(endpoint,params={"request_id":request_id}).status_code,403)
                finally:
                    release.set()
                response=future.result(timeout=10)
            run.assert_called_once()
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()["detail"],{
            "code":"B8_SELECTED_G_L_PREFLIGHT_BLOCKED",
            "check":"B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND"})
        self.assertNotIn("private",response.text)
        self.assertEqual(read(),{"phase":None})
        receipt=self.client.get("/api/v1/longrun/start-receipt",params={"request_id":request_id},headers=self.headers)
        self.assertEqual(receipt.json(),{"state":"REJECTED","code":"B8_SELECTED_G_L_PREFLIGHT_BLOCKED",
            "diagnostic":{"http_status":422,"last_phase":"OPTIMIZER_PROFILE",
                          "check":"B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND"}})
        self.assertNotIn("private",receipt.text)

    def test_v1082_start_receipt_correlates_lost_response_without_reexecution(self):
        """Actual authenticated routes, no worker or Native: a duplicate ID cannot rerun Start."""
        from concurrent.futures import ThreadPoolExecutor
        import threading
        entered=threading.Event(); release=threading.Event()
        key="ef"*16
        endpoint="/api/v1/longrun/start-receipt"
        header=self.postheaders|{"x-simc-season-progress":key}
        payload={**self.payload,"max_native_calls":12}
        def launch(*args,**kwargs):
            entered.set()
            if not release.wait(10):raise AssertionError("TIMEOUT")
            return {"session_id":"a"*20,"status":"LONGRUN_WORKER_STARTED"}
        def get():
            return self.client.get(endpoint,params={"request_id":key},headers=self.headers).json()
        self.assertEqual(get(),{"state":"UNKNOWN"})
        with mock.patch.object(self.app.state.jobs,"longrun_start",side_effect=launch) as run:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(self.client.post,"/api/v1/longrun/start",json=payload,headers=header)
                try:
                    self.assertTrue(entered.wait(10))
                    self.assertEqual(get(),{"state":"PENDING"})
                    duplicate=self.client.post("/api/v1/longrun/start",json=payload,headers=header)
                    self.assertEqual(duplicate.status_code,409,duplicate.text)
                finally:release.set()
                self.assertEqual(future.result(timeout=10).status_code,200)
            self.assertEqual(get(),{"state":"ACCEPTED","session_id":"a"*20})
            self.assertEqual(self.client.post("/api/v1/longrun/start",json=payload,headers=header).status_code,409)
            run.assert_called_once()
        self.assertEqual(self.client.get(endpoint,params={"request_id":key}).status_code,403)

    def test_rejected_start_receipt_omits_raw_details_and_keeps_old_state_contract(self):
        request_id="bc"*16
        header=self.postheaders|{"x-simc-season-progress":request_id}
        payload={**self.payload,"max_native_calls":12}
        def reject(*args,**kwargs):
            kwargs["progress"]("OPTIMIZER_SESSION")
            raise web.HTTPException(409,detail={"code":"LOCAL_SESSION_PRECHECK_BLOCKED",
                "kind":"RuntimeError","check":"C:/private","raw":"private input"})
        with mock.patch.object(self.app.state.jobs,"longrun_start",side_effect=reject) as start:
            response=self.client.post("/api/v1/longrun/start",json=payload,headers=header)
        self.assertEqual(response.status_code,409)
        receipt=self.client.get("/api/v1/longrun/start-receipt",
            params={"request_id":request_id},headers=self.headers)
        self.assertEqual(receipt.json(),{"state":"REJECTED","code":"LOCAL_SESSION_PRECHECK_BLOCKED",
            "diagnostic":{"http_status":409,"last_phase":"OPTIMIZER_SESSION","kind":"RuntimeError"}})
        self.assertNotIn("private",receipt.text)
        start.assert_called_once()

    def test_season_failure_retains_request_observation_without_polling_id(self):
        endpoint="/api/v1/environment/season-build"
        def fail(*args,**kwargs):
            observe=kwargs["progress"]
            observe("CHECK_BUILD")
            observe.evidence("CHECK_BUILD","VERIFIED")
            observe("WAGO_SOURCE")
            observe.evidence("WAGO_SOURCE","REUSED")
            observe.evidence("SECRET_PATH","VERIFIED")
            observe("SIMC_SOURCE")
            raise web.environment_manifest.EnvironmentBlocked("V216_SOURCE_REVISION_HINT_INVALID")
        for header in ({},{"x-simc-season-progress":"ab"*16}):
            with mock.patch.object(self.app.state.jobs,"build_season_environment",side_effect=fail):
                response=self.client.post(endpoint,json={"target_ilevel":334},headers=self.postheaders|header)
            self.assertEqual(response.status_code,422,response.text)
            detail=response.json()["detail"]
            self.assertEqual(detail["code"],"V216_SOURCE_REVISION_HINT_INVALID")
            self.assertEqual(detail["stage"],"SEASON_ENVIRONMENT_BUILD")
            self.assertEqual(detail["season_request_observation"],{"last_phase":"SIMC_SOURCE",
                "evidence":{"CHECK_BUILD":"VERIFIED","WAGO_SOURCE":"REUSED"}})
            self.assertNotIn("SECRET_PATH",response.text)
        self.assertEqual(self.client.get("/api/v1/environment/season-build-progress",
            params={"request_id":"ab"*16},headers=self.headers).json(),{"phase":None})
        def unknown(*args,**kwargs):
            kwargs["progress"]("C:/private/secret")
            raise OSError("private path")
        with mock.patch.object(self.app.state.jobs,"build_season_environment",side_effect=unknown):
            response=self.post(endpoint,{"target_ilevel":334})
        self.assertEqual(response.status_code,409)
        self.assertEqual(response.json()["detail"]["season_request_observation"],
            {"last_phase":None,"evidence":{}})
        self.assertNotIn("private",response.text)

    def test_v965_compiler_diagnostic_keeps_safe_cause_and_phase(self):
        def fail(*args,**kwargs):
            try:
                raise web.stage_engine.StageExecutionBlocked("STAGE_INPUT_FINGERPRINT_MISMATCH")
            except ValueError as exc:
                wrapped=web.environment_build.EnvironmentBuildBlocked(
                    "V216_FRESH_GEM_ITEM_JOIN_BLOCKED:C:/private/secret.txt")
                wrapped.__cause__=exc
                raise web.environment_build.SourceCompilerBlocked("GEM_SOURCE",wrapped)
        # Exercise the actual HTTP handler and safe error adapter.
        with mock.patch.object(web.LocalJobs,"build_season_environment",side_effect=fail):
            # The API method name is asserted by the existing route; fixture
            # validation occurs before its invocation.
            response=self.post("/api/v1/environment/season-build",{"target_ilevel":334})
        self.assertEqual(response.status_code,422,response.text)
        detail=response.json()["detail"]
        self.assertEqual(detail["code"],"V216_ZERO_HISTORY_SOURCE_COMPILER_INVALID")
        self.assertEqual(detail["stage"],"SEASON_ENVIRONMENT_BUILD")
        self.assertEqual(detail["compiler_phase"],"GEM_SOURCE")
        self.assertEqual(detail["cause_codes"],["V216_FRESH_GEM_ITEM_JOIN_BLOCKED","STAGE_INPUT_FINGERPRINT_MISMATCH"])
        self.assertNotIn("private",response.text)
        self.assertFalse(detail["environment_ready"])

    def test_final_socket_capacity_diagnostic_survives_error_adapter(self):
        exc=web.bootstrap.UserScenarioBlocked("FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING")
        exc.socket_diagnostic={"schema":"final_socket_capacity_diagnostic_v1",
            "attempts":[{"requested_socket_total":5,"reachable_socket_counts":[0,1,2,3,4],"rows":[]}],
            "recovery":{"status":"RAW_SOURCE_MISSING","table":"ItemBonus"},
            "evidence_only_no_ready_authority":True}
        error=web.blocked(exc)
        self.assertEqual(error.status_code,422)
        self.assertEqual(error.detail["socket_capacity"],exc.socket_diagnostic)
        unrelated=web.bootstrap.UserScenarioBlocked("OTHER_SOURCE_BLOCKED")
        unrelated.socket_diagnostic=exc.socket_diagnostic
        self.assertEqual(web.blocked(unrelated).detail,{"code":"OTHER_SOURCE_BLOCKED"})

    def test_selected_special_preview_reuses_exact_installed_consumable_preflight(self):
        """Verified food + special gear must share one v212 choice result.

        No source fetch, new source-authority engine, Native, DPS, or session
        creation. Stop at the real selected-B8 preview boundary.
        """
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            binary=root/"test_simc.exe"
            binary.write_bytes(b"OFFLINE_ONLY")
            cache=root/"static-cache.json"
            cache.write_text("{}",encoding="utf8")
            build="12.1.5.70961"
            sha="a"*64
            controls=sessions.standard_controls(("mage","frost"))
            controls["special_items"]=[
                {"slot":"head","item_id":290111,"options":{}}]
            controls["consumable_choices"]={
                **controls["consumable_choices"],"food":"royal_roast_3"}
            params=web.UserRequest(
                controls=controls,binary=str(binary),revision="a"*40,
                static_cache=str(cache),current_season_product=True,
                installed_season_game_build=build,
                installed_manifest_sha256=sha)
            fresh={
                "verified_target_ilevel":334,
                "verified_oil_item_ids_by_hand":{},
                "source_compilation":{
                    "source_catalog_path":str(root/"sealed_catalog.json"),
                    "verified_environment_install":{
                        "manifest_sha256":sha,
                        "stage_output_path":str(root/"installed_v212.json"),
                        "installed_source_game_build":build}}}
            expected={"food":"royal_roast_3","potion":"disabled",
                      "augmentation":"disabled"}
            jobs=web.LocalJobs(root/"runs")
            with (mock.patch.object(
                    web,"_v680_preflight_optional_consumables",
                    return_value=expected) as preflight,
                  mock.patch.object(jobs,"load_fresh_profile_for_user",
                                    return_value=fresh) as lookup,
                  mock.patch.object(
                      web.bootstrap,"preview_from_environment_build",
                      side_effect=web.environment_manifest.EnvironmentBlocked(
                          "V685_STOP_AFTER_EXACT_CHOICE_FORWARD")) as preview,
                  mock.patch.object(
                      web.sessions,"store_selected_fresh_session",
                      side_effect=AssertionError("NO_SESSION_BEFORE_PREVIEW")),
                  mock.patch.object(
                      web.subprocess,"Popen",
                      side_effect=AssertionError("NO_NATIVE"))):
                with self.assertRaises(HTTPException) as blocked:
                    jobs.plan(params)
            self.assertEqual(blocked.exception.status_code,422)
            self.assertEqual(blocked.exception.detail["code"],
                             "V685_STOP_AFTER_EXACT_CHOICE_FORWARD")
            preflight.assert_called_once()
            lookup.assert_called_once()
            preview.assert_called_once()
            self.assertEqual(preview.call_args.kwargs["season_controls"],
                             expected)
            self.assertIs(preview.call_args.kwargs["environment_result"],fresh)

    def test_selected_start_reuses_request_local_lookup_not_hydrated_result(self):
        jobs=self.app.state.jobs
        controls=sessions.standard_controls(("mage","frost"))
        controls["special_items"]=[{"slot":"head","item_id":290111,"options":{}}]
        params=web.UserRequest(controls=controls,binary=str(self.binary),
            revision="a"*40,current_season_product=True,
            installed_season_game_build="12.1.5.70961",installed_manifest_sha256="a"*64)
        fresh={"verified_target_ilevel":334,"verified_oil_item_ids_by_hand":{},
            "source_compilation":{"source_catalog_path":str(self.root/"catalog.json"),
                "verified_environment_install":{"manifest_sha256":"a"*64,
                    "stage_output_path":str(self.root/"installed.json")}}}
        observed={}
        def lookup(*a,**kw):
            proof=kw["_reuse_proof"]
            proof["fresh"]=fresh
            observed["proof"]=proof
            return fresh
        def reuse(proof,new_params,user):
            self.assertIs(proof,observed["proof"])
            self.assertEqual(proof["scope"],jobs._selected_preparation_scope(new_params,user))
            self.assertEqual(new_params.static_cache,"selected-cache.json")
            return fresh
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",side_effect=lookup) as loader,
              mock.patch.object(jobs,"_reuse_selected_preparation",side_effect=reuse) as reuse_check,
              mock.patch.object(web.exact_L,"hydrate",return_value={"static_cache_path":"selected-cache.json"}) as hydrate,
              mock.patch.object(web,"_v680_preflight_optional_consumables",return_value={}),
              mock.patch.object(web.bootstrap,"preview_from_environment_build",
                  side_effect=web.environment_manifest.EnvironmentBlocked("STOP_AFTER_SELECTED_PREVIEW")) as preview,
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            with self.assertRaises(HTTPException) as caught:
                marks=[]
                jobs.prepare_with_internal_special_L(params,detail_timing=marks.append)
        self.assertEqual(caught.exception.detail["code"],"STOP_AFTER_SELECTED_PREVIEW")
        self.assertEqual(marks,["PREP_INITIAL_INPUT","PREP_INITIAL_OPTIONAL",
            "PREP_INITIAL_SOURCE","PREP_FINAL_INPUT","PREP_FINAL_OPTIONAL",
            "PREP_FINAL_SOURCE","PREP_SELECTED_PROFILE"])
        self.assertEqual(hydrate.call_args.kwargs["detail_timing"],marks.append)
        loader.assert_called_once()
        hydrate.assert_called_once()
        reuse_check.assert_called_once()
        preview.assert_called_once()
        self.assertIs(preview.call_args.kwargs["environment_result"],fresh)
        self.assertEqual(preview.call_args.kwargs["selected_static_cache_path"],"selected-cache.json")

    def test_v591_installed_v113_snapshot_preserves_only_sealed_optional_locator(self):
        """One original v212 install -> compact v113 user source, no Native/HTTP."""
        jobs=self.app.state.jobs
        build="12.1.5.70783"
        digest="a"*64
        folder=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        folder.mkdir(parents=True,exist_ok=True)
        installed=folder/("v212_installed_"+digest[:20]+".json")
        installed.write_text("{}")
        catalog=folder/"v213_candidate_catalog.json"
        catalog.write_text("{}")
        doc={"game_build":build,"target_ilevel":334,
             "manifest_sha256":digest,
             "source_catalog_artifact_sha256":"b"*64,
             "source_catalog_manifest_sha256":"c"*64,
             "official_O_physical_source":None}
        reference={"status":"PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
                   "candidate_path":str(folder/"v583.json"),
                   "source_stage":{"stage_id":"v583",
                                   "receipt_sha256":"f"*64,
                                   "output_paths":{"candidate":"fresh_source/v583.json",
                                                   "unrelated":"ignored"},
                                   "unrelated_large_list":[100]*200}}
        keys=("status","source_catalog_path","stage_root","simc_revision",
              "v191_original_gear_tier_source_paths",
              "v098_source_only_profile_inputs_unadmitted",
              "physical_gem_layout_unadmitted",
              "physical_gem_J_arithmetic_unadmitted",
              "selected_v221_gem_item_relation_unadmitted",
              "preflight_sha256","verified_environment_install")
        compilation={k:None for k in keys}
        compilation.update({
            "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
            "source_catalog_path":str(catalog),
            "stage_root":str(folder.parent),
            "simc_revision":"d"*40,
            "verified_environment_install":{
                "environment_ready":True,
                "stage_output_path":str(installed),
                "manifest_sha256":digest}})
        original={"normal_build_entry":True,
                  "zero_history_build":{"environment_ready":True},
                  "source_compilation":compilation,
                  "fresh_one_spec_simc_representative":{"status":"SOURCE"},
                  "fresh_lazy_full_pinned_simc_item_source":{"source_dir":"source"},
                  "fresh_permanent_enchant_item_source":reference}
        def read(path,*_args,**_kwargs):
            return ((doc,"a"*64) if pathlib.Path(path)==installed
                    else ({"manifest_sha256":"c"*64,"game_build":build},"b"*64))
        with (mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=read),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value={"installed_manifest_sha256":digest}),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            self.assertEqual(jobs.remember_verified_fresh_environment(original),
                             digest)
            compact=jobs._verified_fresh_profile_result
            self.assertEqual(compact["expected_game_build"],build)
            self.assertEqual(compact["fresh_permanent_enchant_item_source"],{
                "status":"PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
                "candidate_path":str(folder/"v583.json"),
                "source_stage":{"stage_id":"v583",
                                "receipt_sha256":"f"*64,
                                "output_paths":{"candidate":"fresh_source/v583.json"}}})
            self.assertNotIn("unrelated_large_list",
                             compact["fresh_permanent_enchant_item_source"][
                                 "source_stage"])
            # No selected enchant/source must not block baseline install.
            missing={**original,
                     "fresh_permanent_enchant_item_source":{"status":"PENDING"}}
            self.assertEqual(jobs.remember_verified_fresh_environment(missing),
                             digest)
            self.assertIsNone(jobs._verified_fresh_profile_result[
                "fresh_permanent_enchant_item_source"])


    def test_live_build_change_blocks_before_myth_source_or_native(self):
        jobs=self.app.state.jobs
        with mock.patch.object(web.retail_build_source,"discover",return_value={
                 "game_build":"12.1.5.71000"}), \
             mock.patch.object(jobs.source_credential_store,"load",
                               side_effect=AssertionError("NO_CREDENTIALS_OR_SOURCE")), \
             mock.patch.object(web.environment_build,"collect_wago_new_season_source",
                               side_effect=AssertionError("NO_DB2")):
            got=self.post("/api/v1/environment/myth-target",{
                "observed_simc_build":"12.1.5.70961"})
            self.assertEqual(got.status_code,200,got.text)
            self.assertEqual(got.json()["status"],"SIMC_CURRENT_GAME_BUILD_MISMATCH")
            self.assertEqual(got.json()["game_build"],"12.1.5.71000")
            self.assertEqual(got.json()["native_calls"],0)
            got=self.post("/api/v1/environment/season-build",{
                "observed_simc_build":"12.1.5.70961"})
            self.assertEqual(got.status_code,422,got.text)
            self.assertEqual(got.json()["detail"]["current_game_build"],"12.1.5.71000")
            self.assertEqual(got.json()["detail"]["observed_simc_build"],"12.1.5.70961")

    def test_m1_myth_default_missing_verified_raid_needs_manual_no_recollect(self):
        jobs=self.app.state.jobs
        with mock.patch.object(jobs.source_credential_store,"load",
                               return_value=None), \
             mock.patch.object(web.environment_build,
                               "collect_wago_new_season_source",
                               side_effect=AssertionError("NO_DB2_WITHOUT_CREDENTIALS")):
            got=self.post("/api/v1/environment/myth-target",{
                "game_build":"12.2.0.99999"})
        self.assertEqual(got.status_code,200,got.text)
        doc=got.json()
        self.assertEqual(doc["status"],"MYTH_TARGET_SOURCE_PENDING")
        self.assertIsNone(doc["target_ilevel"])
        self.assertTrue(doc["manual_target_ilevel_allowed"])
        self.assertFalse(doc["environment_ready"])
        self.assertEqual(doc["native_calls"],0)
        # User-specified target/legacy endpoint remains available.
        self.assertEqual(self.post("/api/v1/environment/myth-target",{
            "game_build":"bad"}).status_code,422)

    def test_m1_myth_default_consumes_v163_raid_and_one_optional_currency(self):
        jobs=self.app.state.jobs
        build="12.1.5.70783"
        folder=jobs.root/"_fresh_season_sources"/("wago_"+build)/"wago"
        folder.mkdir(parents=True)
        scope={"raid_zone":"The Venomous Abyss",
               "db2_display_season_id":37,
               "source_basis":"LIVE_WCL_ACTIVE_ZONES_AND_SAME_BUILD_DB2"}
        stage={"season_join":{
                "status":"DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING",
                "source_scope":scope,"candidate_path":"sealed_v163.json"},
               "snapshot_receipt_path":str(folder/"receipt.json")}
        source={"network_calls_now":1}
        candidate={"status":"MYTH_TRACK_TARGET_SOURCE_MATCH_UNADMITTED",
                   "target_ilevel":334,"currency_csv_sha256":"a"*64,
                   "currency_id":3446}
        with mock.patch.object(jobs.source_credential_store,"load",
                               return_value={"BLIZZARD_CLIENT_ID":"fixture"}), \
             mock.patch.object(web.environment_build,
                               "collect_wago_new_season_source",
                               return_value=stage) as stage_call, \
             mock.patch.object(web.myth_target_source,"collect",
                               return_value=source) as collector, \
             mock.patch.object(web.myth_target_source,"myth_target_candidate",
                               return_value=candidate) as resolver, \
             mock.patch.object(web.subprocess,"Popen",
                               side_effect=AssertionError("NO_NATIVE")):
            got=self.post("/api/v1/environment/myth-target",{
                "game_build":build})
        self.assertEqual(got.status_code,200,got.text)
        doc=got.json()
        self.assertEqual(doc["status"],
                         "MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE")
        self.assertEqual(doc["target_ilevel"],334)
        self.assertFalse(doc["environment_ready"])
        self.assertEqual(doc["optional_currency_network_calls_now"],1)
        self.assertTrue(doc["manual_target_ilevel_allowed"])
        stage_call.assert_called_once()
        self.assertTrue(stage_call.call_args.kwargs["myth_target_source_only"])
        self.assertIsNone(stage_call.call_args.kwargs["representative_request"])
        collector.assert_called_once_with(folder,build)
        resolver.assert_called_once_with(folder,build,
                                          active_season_scope=scope)

    def test_m1_myth_default_no_unique_v163_join_does_not_fetch_currency(self):
        jobs=self.app.state.jobs
        stage={"season_join":{"status":"AUTHENTICATED_SEASON_JOIN_NOT_READY",
                              "candidate_path":None}}
        with mock.patch.object(jobs.source_credential_store,"load",
                               return_value={"WCL_CLIENT_ID":"fixture"}), \
             mock.patch.object(web.environment_build,
                               "collect_wago_new_season_source",
                               return_value=stage), \
             mock.patch.object(web.myth_target_source,"collect",
                               side_effect=AssertionError("NO_CURRENCY_HTTP")):
            got=self.post("/api/v1/environment/myth-target",{
                "game_build":"13.0.0.99999"})
        self.assertEqual(got.status_code,200,got.text)
        self.assertEqual(got.json()["reason_code"],
                         "MYTH_TARGET_V163_ACTIVE_RAID_JOIN_PENDING")
        self.assertIsNone(got.json()["target_ilevel"])

    def test_m1_myth_detected_build_changed_before_environment_reuse_or_native(self):
        """Blizzard Retail version can change after Myth source preflight."""
        with mock.patch.object(web.retail_build_source, "discover",
                               return_value={"game_build":"13.0.0.99999",
                                             "source_sha256":"b"*64}), \
             mock.patch.object(web.environment_build,
                               "find_verified_installed_season_environment",
                               side_effect=AssertionError("NO_STALE_REUSE")), \
             mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("NO_SOURCE_OR_NATIVE")):
            changed=self.post("/api/v1/environment/season-build",{
                "target_ilevel":365,
                "auto_myth_target_source_build":"12.1.5.70783"})
        self.assertEqual(changed.status_code,422,changed.text)
        self.assertEqual(changed.json()["detail"]["code"],
                         "MYTH_TARGET_LIVE_GAME_BUILD_CHANGED_REDISCOVER")
        # An explicit build must never bypass the same provenance comparison.
        explicit=self.post("/api/v1/environment/season-build",{
            "game_build":"13.0.0.99999","target_ilevel":365,
            "auto_myth_target_source_build":"12.1.5.70783"})
        self.assertEqual(explicit.status_code,422,explicit.text)
        self.assertEqual(explicit.json()["detail"]["code"],
                         "MYTH_TARGET_LIVE_GAME_BUILD_CHANGED_REDISCOVER")

    def test_m1_myth_default_live_build_can_be_other_than_334(self):
        jobs=self.app.state.jobs
        build="13.0.0.99999"
        folder=jobs.root/"_fresh_season_sources"/("wago_"+build)/"wago"
        folder.mkdir(parents=True)
        scope={"source_basis":"LIVE_WCL_ACTIVE_ZONES_AND_SAME_BUILD_DB2",
               "db2_display_season_id":42,"raid_zone":"New Raid"}
        stage={"season_join":{
                  "status":"DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING",
                  "source_scope":scope,"candidate_path":"v163.json"},
               "snapshot_receipt_path":str(folder/"receipt.json")}
        with mock.patch.object(web.retail_build_source,"discover",
                return_value={"game_build":build,"source_sha256":"b"*64}), \
             mock.patch.object(jobs.source_credential_store,"load",
                               return_value={"BLIZZARD_CLIENT_ID":"fixture"}), \
             mock.patch.object(web.environment_build,
                               "collect_wago_new_season_source",
                               return_value=stage), \
             mock.patch.object(web.myth_target_source,"collect",
                               return_value={"network_calls_now":0}), \
             mock.patch.object(web.myth_target_source,"myth_target_candidate",
                               return_value={
                                  "status":"MYTH_TRACK_TARGET_SOURCE_MATCH_UNADMITTED",
                                  "target_ilevel":365,
                                  "currency_csv_sha256":"f"*64}):
            got=self.post("/api/v1/environment/myth-target",{})
        self.assertEqual(got.status_code,200,got.text)
        self.assertEqual(got.json()["target_ilevel"],365)
        self.assertTrue(got.json()["retail_build_reverified"])

    def test_m2_auto_myth_source_sha_rejects_drift_before_cache_or_native(self):
        jobs=self.app.state.jobs
        build="12.1.5.70783"
        payload={"game_build":build,"target_ilevel":334,
                 "auto_myth_target_source_build":build,
                 "auto_myth_target_source_sha256":"a"*64}
        folder=jobs.root/"_fresh_season_sources"/("wago_"+build)/"wago"
        # Auto provenance cannot claim success without a source build.
        missing=self.post("/api/v1/environment/season-build",{
            "game_build":build,"target_ilevel":334,
            "auto_myth_target_source_sha256":"a"*64})
        self.assertEqual(missing.status_code,422,missing.text)
        self.assertEqual(missing.json()["detail"]["code"],
                         "MYTH_TARGET_SOURCE_SHA_REQUIRES_VERIFIED_BUILD")
        with (mock.patch.object(web.myth_target_source,"verify",
                                return_value={"sha256":"b"*64}) as verified,
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=AssertionError("NO_OLD_BUDGET_REUSE")),
              mock.patch.object(web.environment_build,"build_environment",
                                side_effect=AssertionError("NO_GJFO_OR_NATIVE")),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            mismatched=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(mismatched.status_code,422,mismatched.text)
            self.assertEqual(mismatched.json()["detail"]["code"],
                             "MYTH_TARGET_SOURCE_IDENTITY_CHANGED_REDISCOVER")
            verified.assert_called_once_with(folder,build)
        with (mock.patch.object(web.myth_target_source,"verify",
                                side_effect=web.myth_target_source.TargetSourceBlocked(
                                    "TARGET_CURRENCY_SOURCE_SHA_OR_BUILD_MISMATCH")),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=AssertionError("NO_OLD_BUDGET_REUSE")),
              mock.patch.object(web.environment_build,"build_environment",
                                side_effect=AssertionError("NO_GJFO_OR_NATIVE"))):
            damaged=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(damaged.status_code,422,damaged.text)
        self.assertEqual(damaged.json()["detail"]["code"],
                         "MYTH_TARGET_SOURCE_IDENTITY_CHANGED_REDISCOVER")
        self.assertEqual(self.post("/api/v1/environment/season-build",{
            **payload,"auto_myth_target_source_sha256":"not-sha"}).status_code,422)

    def test_m2_verified_myth_source_forwards_target_to_original_GJFO_only(self):
        jobs=self.app.state.jobs
        # 365 is a synthetic future ilvl; no fabricated future-season GJFO
        # or physical SimC admission is claimed by this source-only bridge.
        for build,level in (("12.1.5.70783",334),("13.0.0.99999",365)):
            with self.subTest(build=build,level=level):
                sha="a"*64
                original={
                    "status":"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
                    "environment_ready":False,"environment_installed":False,
                    "native_calls":0,"source_compilation":{
                        "status":"SAME_SEASON_GJFO_SOURCE_PENDING"}}
                with (mock.patch.object(web.myth_target_source,"verify",
                              return_value={"sha256":sha}) as verified,
                      mock.patch.object(web.environment_build,
                              "find_verified_installed_season_environment",
                              return_value=None),
                      mock.patch.object(jobs.source_credential_store,"load",
                              return_value=None),
                      mock.patch.object(web.physical_gems,
                              "load_packaged_season_nominal_source",
                              return_value=None),
                      mock.patch.object(web.environment_build,
                              "build_environment",return_value=original) as builder,
                      mock.patch.object(jobs,"_with_verified_ko_localization",
                              side_effect=lambda _build,_level,doc,**kw:doc),
                      mock.patch.object(web.subprocess,"Popen",
                              side_effect=AssertionError("NO_NATIVE"))):
                    response=self.post("/api/v1/environment/season-build",{
                        "game_build":build,"target_ilevel":level,
                        "auto_myth_target_source_build":build,
                        "auto_myth_target_source_sha256":sha})
                self.assertEqual(response.status_code,200,response.text)
                doc=response.json()
                self.assertEqual(doc["web_environment_scope"]["target_ilevel"],level)
                self.assertEqual(doc["web_environment_scope"][
                    "auto_myth_target_source_csv_sha256"],sha)
                self.assertTrue(doc["web_environment_scope"][
                    "auto_myth_target_source_sha_verified"])
                self.assertFalse(doc["web_environment_scope"]["environment_ready"])
                self.assertFalse(doc["environment_ready"])
                self.assertFalse(doc["environment_installed"])
                verified.assert_called_once_with(
                    jobs.root/"_fresh_season_sources"/("wago_"+build)/"wago",
                    build)
                self.assertEqual(builder.call_args.kwargs[
                    "fresh_collection_inputs"]["representative_request"][
                    "target_ilevel"],level)
                self.assertIsNone(builder.call_args.kwargs["binary"])

    def test_v495_static_cache_alias_byte_identity_streams_without_full_reads(self):
        # The already sealed session path wins only for identical raw bytes.
        # JSON-equivalent but byte-different content MUST NOT be substituted.
        old=self.root/"original_static_cache.json"
        alias=self.root/"new_name_same_cache.json"
        original=b'{"gear_crit_rating":123, "item":456}'*512
        old.write_bytes(original)
        alias.write_bytes(original)
        previous_read=pathlib.Path.read_bytes
        def forbidden_full_cache_read(path):
            if path in (old,alias):
                raise AssertionError("STATIC_CACHE_ALIAS_FULL_READ")
            return previous_read(path)
        with mock.patch.object(pathlib.Path,"read_bytes",
                               forbidden_full_cache_read):
            self.assertTrue(web._static_cache_bytes_equal(old,alias))
            alias.write_bytes(original+b"\\n")
            self.assertFalse(web._static_cache_bytes_equal(old,alias))
            alias.write_bytes(b'{"gear_crit_rating":124}')
            self.assertFalse(web._static_cache_bytes_equal(old,alias))
        self.assertEqual(old.read_bytes(),original)

    def test_v463_sealed_saved_season_options_do_not_use_active_or_packaged(self):
        """Read-only installed v212 runeforge/enchants bound to exact v213 SHA."""
        build="12.1.5.70783"
        digest="b"*64
        docs=self.app.state.jobs.root/"_fresh_season_sources"/(
            "wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        (docs/("v212_installed_"+digest[:20]+".json")).write_text("{}")
        (docs/"v213_candidate_catalog.json").write_text("{}")
        doc={"manifest_sha256":digest,"game_build":build,
             "target_ilevel":334,
             "source_catalog_artifact_sha256":"c"*64,
             "source_catalog_manifest_sha256":"a"*64,
             "official_O_physical_source":None,
             "published_verified_options":[{
                 "enchant_id":91234,"slot":"boots",
                 "simc_token":"enchant_boots__example",
                 "highest_verified_quality_rank":3,"ui_selectable":True},
                {"enchant_id":8025,"slot":"finger1/finger2",
                 "simc_token":"enchant_ring__silvermoons_alacrity",
                 "highest_verified_quality_rank":2,"ui_selectable":True,
                 "verified_fixed_E":{
                     "crit_rating":0,"haste_rating":30,
                     "mastery_rating":0,"versatility_rating":0},
                 "chmv_budget_receipt_sha256":"f"*64},
                {"enchant_id":89999,"slot":"finger1/finger2",
                 "simc_token":"enchant_ring__synthetic_e0",
                 "highest_verified_quality_rank":2,"ui_selectable":True,
                 "verified_fixed_E":{
                     "crit_rating":0,"haste_rating":0,
                     "mastery_rating":0,"versatility_rating":0},
                 "chmv_budget_receipt_sha256":"e"*64}],
             "verified_DK_runeforges":{
                 "items":[{"enchant_id":3370,"class":"deathknight",
                           "weapon_hands":["main_hand"],
                           "display_name":"룬"}],
                 "source_sha256":"d"*64,"manifest_sha256":"e"*64,
                 "game_build":build}}
        catalog={"manifest_sha256":"a"*64,"game_build":build}
        published={"schema":web.ui_catalog.SCHEMA,
                   "status":"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
                   "season_build":build,
                   "source_catalog":{"manifest_sha256":"a"*64}}
        url=("/api/v1/season-option-catalog?game_build="+build+
             "&target_ilevel=334&installed_manifest_sha256="+digest)
        with (mock.patch.object(web.environment_manifest,"read_json",
                 return_value=(doc,"ignored")) as read_manifest,
              mock.patch.object(web.environment_manifest,
                 "verify_fresh_installed_environment") as verify_manifest,
              mock.patch.object(web.environment_build,
                 "find_verified_installed_season_environment",
                 return_value=(doc,catalog)) as found,
              mock.patch.object(web.ui_catalog,"public_options",
                 return_value=published) as options,
              mock.patch.object(web.subprocess,"Popen",
                 side_effect=AssertionError("NO_NATIVE"))):
            response=self.client.get(url,headers=self.headers)
        self.assertEqual(response.status_code,200,response.text)
        data=response.json()
        self.assertEqual(data["source_scope"],
                         "VERIFIED_INSTALLED_V212_OPTION_CATALOG")
        self.assertEqual(data["installed_manifest_sha256"],digest)
        registered=data["verified_installed_enchant_registrations"]
        self.assertEqual(registered["installed_manifest_sha256"],digest)
        self.assertEqual(registered["status"],
                         "INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING")
        self.assertEqual(registered["items"],[{
            "enchant_id":91234,"slot":"boots",
            "simc_token":"enchant_boots__example",
            "highest_verified_quality_rank":3},{
            "enchant_id":8025,"slot":"finger1/finger2",
            "simc_token":"enchant_ring__silvermoons_alacrity",
            "highest_verified_quality_rank":2,
            "verified_fixed_E":{
                "crit_rating":0,"haste_rating":30,
                "mastery_rating":0,"versatility_rating":0},
            "chmv_budget_receipt_sha256":"f"*64},{
            "enchant_id":89999,"slot":"finger1/finger2",
            "simc_token":"enchant_ring__synthetic_e0",
            "highest_verified_quality_rank":2,
            "verified_fixed_E":{
                "crit_rating":0,"haste_rating":0,
                "mastery_rating":0,"versatility_rating":0},
            "chmv_budget_receipt_sha256":"e"*64}])
        self.assertEqual(
            registered["installed_E0_final_finger_candidates"],[{
                "enchant_id":8025,
                "simc_token":"enchant_ring__silvermoons_alacrity",
                "slot":"finger1/finger2",
                "highest_verified_quality_rank":2,
                "chmv_budget_receipt_sha256":"f"*64},{
                "enchant_id":89999,
                "simc_token":"enchant_ring__synthetic_e0",
                "slot":"finger1/finger2",
                "highest_verified_quality_rank":2,
                "chmv_budget_receipt_sha256":"e"*64}])
        self.assertFalse(registered["runtime_selectable"])
        self.assertFalse(registered["new_approval_granted"])
        self.assertEqual(data["verified_weapon_enhancements"][
                         "dk_runeforges"]["items"][0]["enchant_id"],3370)
        self.assertEqual(found.call_args.kwargs[
                         "expected_installed_manifest_sha256"],digest)
        self.assertEqual(found.call_count,1)
        optional=data["installed_optional_consumable_choices"]
        self.assertEqual(optional["installed_manifest_sha256"],digest)
        for kind in ("food","potion","augmentation"):
            self.assertEqual(optional[kind],["source_default"])
        # Mocked v216 owns the only full installed-manifest authentication.
        # Optional attachments may have separate readers; the exact installed
        # file must not be read a second time by this HTTP route itself.
        self.assertFalse(any(c.args and c.args[0]==
            docs/("v212_installed_"+digest[:20]+".json")
            for c in read_manifest.call_args_list))
        verify_manifest.assert_not_called()
        self.assertEqual(options.call_args.args[0],
                         docs/"v213_candidate_catalog.json")
        with mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=({**doc,"target_ilevel":333},catalog)):
            wrong=self.client.get(url,headers=self.headers)
        self.assertEqual(wrong.status_code,200)
        self.assertEqual(wrong.json()["status"],"SOURCE_OPTION_CATALOG_UNAVAILABLE")
        self.assertEqual(self.client.get(
            "/api/v1/season-option-catalog?game_build="+build,
            headers=self.headers).status_code,422)
        mismatch=self.client.get(url.replace(digest,"f"*64),
                                 headers=self.headers)
        self.assertEqual(mismatch.status_code,200)
        self.assertEqual(mismatch.json()["status"],
                         "SOURCE_OPTION_CATALOG_UNAVAILABLE")
        self.assertEqual(mismatch.json()[
            "verified_weapon_enhancements"] if
            "verified_weapon_enhancements" in mismatch.json() else {},{})
        self.assertEqual(self.client.get(url).status_code,403)

    def test_v1051_verified_optional_projection_keeps_independent_authentication(self):
        # Exercise the actual shared projection with a synthetic registry.
        # The mocked owner is the verification boundary, not a source proof.
        import v995_optional_consumable_refresh as refresh
        source={"categories":{name:{"options":[{"simc_token":name+"_example",
                      "item_id":i+1}]} for i,name in enumerate(
                          ("food","potion","augmentation"))}}
        doc={"game_build":"12.1.5.70783","manifest_sha256":"a"*64}
        with (mock.patch.object(refresh,"effective_registry",
                                 return_value=source) as registry,
              mock.patch.object(web.environment_manifest,
                  "verify_fresh_installed_environment",
                  side_effect=web.environment_manifest.EnvironmentBlocked(
                      "UNAUTHENTICATED_TEST_DOCUMENT")) as verify,
              mock.patch.object(web,"_v775_source_optional_defaults",return_value={})):
            projected=web._v680_public_installed_optional_choices(doc)
            for name in ("food","potion","augmentation"):
                self.assertEqual(projected[name],["source_default",name+"_example"])
            self.assertEqual(len(projected["items"]),3)
            self.assertEqual(registry.call_count,1)
            verify.assert_not_called()
            with self.assertRaises(web.environment_manifest.EnvironmentBlocked):
                web.profile_stage.current_season_approved_optional_choices(doc)
            self.assertEqual(verify.call_count,1)
            self.assertEqual(registry.call_count,1)

    def test_v460_installed_v212_gear_candidates_source_bound_and_fail_closed(self):
        """v857: actual v216/v217 file reads and HTTP projection; synthetic schemas."""
        build="12.1.5.70783"
        digest="b"*64
        stage_sha="d"*64
        rev="a"*40
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        docs=root/"fresh_source"
        docs.mkdir(parents=True)
        row={"item_id":269999,"name":"Current-season trinket","category":"trinket",
             "user_selectable":False,"inventory_type":12,"class_id":4,
             "subclass_id":0,"slot_hint":None}
        catalog={"manifest_sha256":"a"*64,"game_build":build,"simc_revision":rev,
                 "catalog":{"gear":{"count":1,"slot_groups":{"trinket":[row]}}}}
        source=docs/"v213_candidate_catalog.json"
        source.write_text(json.dumps(catalog),encoding="utf8")
        raw=source.read_bytes()
        catalog_sha=web.stage_engine.digest(raw)
        doc={"manifest_sha256":digest,"game_build":build,
             "target_ilevel":334,"simc_revision":rev,
             "source_catalog_artifact_sha256":catalog_sha,
             "source_catalog_manifest_sha256":"a"*64,
             "staged_source_environment_sha256":stage_sha,
             "trusted_budget_evidence_sha256":"e"*64,
             "original_v196_prepared_options_sha256":"f"*64,
             "official_O_physical_source":{"selected_oil_item_ids_by_hand":
                                            {"main_hand":245678}}}
        staged={"manifest_sha256":stage_sha,
                "source_catalog_artifact_sha256":catalog_sha,
                "target_ilevel":334,"original_v216_preflight_sha256":"1"*64}
        for sid,version,inputs,name,value in (
            ("fresh-v212-environment-"+stage_sha[:20],
             "v212-fresh-source-environment-1",
             {"manifest_sha256":stage_sha,"v216_preflight_sha256":"1"*64},
             "v212_environment_"+stage_sha[:20]+".json",staged),
            ("fresh-v212-installed-"+digest[:20],
             "v212-fresh-installed-environment-1",
             {"manifest_sha256":digest,"source_stage_sha256":stage_sha,
              "trusted_budget_evidence_sha256":"e"*64,
              "policy_A_prepared_sha256":"f"*64},
             "v212_installed_"+digest[:20]+".json",doc)):
            web.stage_engine.execute_stage(
                root=root,stage_id=sid,stage_version=version,inputs=inputs,
                outputs={"environment":"fresh_source/"+name},
                execute=lambda name=name,value=value:
                    (docs/name).write_text(json.dumps(value),encoding="utf8"))
        url=("/api/v1/season-gear?game_build="+build+
             "&target_ilevel=334&installed_manifest_sha256="+digest)
        with (mock.patch.object(web.environment_manifest,"read_json",
                 wraps=web.environment_manifest.read_json) as read,
              mock.patch.object(web.environment_manifest,
                 "verify_fresh_installed_environment",return_value=True) as installed_check,
              mock.patch.object(web.environment_manifest,
                 "verify_fresh_source_environment",return_value=True),
              mock.patch.object(web.environment_build,
                 "find_verified_installed_season_environment",
                 wraps=web.environment_build.find_verified_installed_season_environment) as find,
              mock.patch.object(web.source_to_catalog,"verify_catalog",
                 return_value=True) as catalog_check,
              mock.patch.object(web.stage_engine,"verify_stage",
                 wraps=web.stage_engine.verify_stage) as stage_check,
              mock.patch.object(web.official_ko_env,"read_display",
                 return_value={269999:{"official_name_ko":"현 시즌 장신구"}}),
              mock.patch.object(web.environment_build,"read_trinket_equipment_limits",
                 return_value={269999:{"kind":"embellishment",
                     "limit_category_id":7,"equipment_quantity":2}}) as limits,
              mock.patch.object(web.season_gear,"read",
                 side_effect=AssertionError("packaged v167 fallback forbidden")),
              mock.patch.object(web.subprocess,"Popen",
                 side_effect=AssertionError("NO_NATIVE"))):
            result=self.client.get(url,headers=self.headers)
            self.assertEqual(result.status_code,200,result.text)
            payload=result.json()
            self.assertEqual(payload["season_build"],build)
            self.assertEqual(payload["installed_manifest_sha256"],digest)
            self.assertEqual(payload["source_scope"],
                             "VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES")
            self.assertEqual(payload["choices"]["trinket"][0]["item_id"],269999)
            self.assertEqual(payload["choices"]["trinket"][0]["name_ko"],
                             "현 시즌 장신구")
            self.assertEqual(payload["choices"]["trinket"][0]["equipment_limit"],
                             {"kind":"embellishment","limit_category_id":7,
                              "equipment_quantity":2})
            self.assertEqual(limits.call_args.kwargs["item_ids"],{269999})
            self.assertFalse(payload["full_season_completeness_confirmed"])
            self.assertEqual(payload["native_calls_now"],0)
            self.assertEqual(find.call_args.kwargs[
                             "expected_installed_manifest_sha256"],digest)
            self.assertTrue(find.call_args.kwargs["exact_catalog_documents"])
            names=[call.args[0].name for call in read.call_args_list]
            self.assertEqual(names,["v212_installed_"+digest[:20]+".json",
                                    "v213_candidate_catalog.json",
                                    "v212_environment_"+stage_sha[:20]+".json"])
            self.assertEqual(installed_check.call_count,1)
            # v167 retains its independent projection validation.
            self.assertEqual(catalog_check.call_count,2)
            self.assertEqual(stage_check.call_count,2)
            # The same exact source is reread on the next request.
            source.write_bytes(raw+b" ")
            self.assertEqual(self.client.get(url,headers=self.headers).json()[
                "choices"]["trinket"],[])
            source.write_bytes(raw)
            self.assertEqual(self.client.get(url,headers=self.headers).json()[
                "choices"]["trinket"][0]["item_id"],269999)
            # The normal O=0 lookup must not borrow a positive-O install.
            self.assertIsNone(web.environment_build.find_verified_installed_season_environment(
                self.app.state.jobs.root,334,expected_game_build=build,
                expected_installed_manifest_sha256=digest))
            (root/".stage_receipts"/("fresh-v212-installed-"+digest[:20]+".json")).unlink()
            self.assertEqual(self.client.get(url,headers=self.headers).json()[
                "choices"]["trinket"],[])
            self.assertEqual(self.client.get(url.replace(
                digest,"9"*64),headers=self.headers).json()["choices"]["trinket"],[])
            self.assertEqual(self.client.get(url.replace(
                "target_ilevel=334","target_ilevel=335"),
                headers=self.headers).json()["choices"]["trinket"],[])
            self.assertEqual(self.client.get(
                "/api/v1/season-gear?game_build="+build,
                headers=self.headers).status_code,422)
            self.assertEqual(self.client.get(url).status_code,403)
            with self.assertRaisesRegex(web.environment_build.EnvironmentBuildBlocked,
                                        "V216_EXACT_CATALOG_DOCUMENT_SCOPE_REQUIRED"):
                web.environment_build.find_verified_installed_season_environment(
                    self.app.state.jobs.root,334,expected_game_build=build,
                    exact_catalog_documents=True)

    def test_crafted_default_only_refresh_reuses_source_without_gear_or_native(self):
        # Same actual HTTP handler with original v522 sealed source and
        # installed gear boundary supplied by the existing fixture.
        from tests.test_v522_myth_target_currency_source import BUILD,SCOPE,CSV,Response
        import v217_stage_execution_engine as stage
        root=self.app.state.jobs.root
        season_root=root/"_fresh_season_sources"/("wago_"+BUILD)
        folder=season_root/"wago"
        folder.mkdir(parents=True)
        (folder/"receipt.json").write_text(json.dumps({
            "schema":"v161_wago_zero_seed_csv_snapshot_v1","build":BUILD,
            "locale":"enUS","tables":{k:{} for k in web.myth_target_source.wago.TABLES}}))
        rel="source/v163_unapproved_candidates_token_provenance.json"
        joined={"schema":web.myth_target_source.season_join.SCHEMA,"build":BUILD,
            "db2_display_season_id":SCOPE["db2_display_season_id"],"auto_source_scope":SCOPE}
        stamp=stage.execute_stage(root=season_root,stage_id="fresh-v163-token-provenance",
            stage_version="live-unique-scope-token-provenance-1",inputs={"test":True},
            outputs={"candidate":rel},
            execute=lambda:stage._atomic_write(season_root/rel,json.dumps(joined).encode()))
        digest="b"*64
        doc={"manifest_sha256":digest,"game_build":BUILD,"target_ilevel":334,
             "source_catalog_artifact_sha256":"c"*64,
             "source_catalog_manifest_sha256":"a"*64,"official_O_physical_source":None}
        row={"item_id":269999,"name":"Existing trinket","category":"trinket",
             "user_selectable":False,"inventory_type":12,"class_id":4,
             "subclass_id":0,"slot_hint":None}
        catalog={"manifest_sha256":"a"*64,"game_build":BUILD,
                 "catalog":{"gear":{"count":1,"slot_groups":{"trinket":[row]}}}}
        url=("/api/v1/season-gear/refresh?game_build="+BUILD+
             "&target_ilevel=334&installed_manifest_sha256="+digest+
             "&refresh_embellishments=false&crafting_default_only=true")
        calls=[]
        original_collect=web.myth_target_source.collect
        def collect(path,build):
            def fetch(req,timeout):
                calls.append(req.full_url)
                return Response(CSV)
            return original_collect(path,build,fetch=fetch)
        before=(folder/"receipt.json").read_bytes()
        with (mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",return_value=(doc,catalog)) as installed,
              mock.patch.object(web.myth_target_source,"collect",side_effect=collect),
              mock.patch.object(web.environment_build,"refresh_existing_season_gear_source",
                side_effect=AssertionError("UNNEEDED_GEAR_REFRESH")),
              mock.patch.object(web.environment_build,"build_environment",
                side_effect=AssertionError("UNNEEDED_ENVIRONMENT_BUILD"))):
            first=self.client.post(url,headers=self.headers,json={})
            self.assertEqual(first.status_code,200,first.text)
            result=first.json()
            self.assertEqual(result["status"],"SEASON_CRAFTING_DEFAULT_SOURCE_CHECKED")
            self.assertEqual(result["season_crafting_default"]["crafted_default_ilevel"],331)
            self.assertEqual(result["network_calls_now"],1)
            self.assertEqual(result["native_calls_now"],0)
            self.assertFalse(result["budget_rebuilt"])
            second=self.client.post(url,headers=self.headers,json={}).json()
            self.assertEqual(second["season_crafting_default"]["crafted_default_ilevel"],331)
            self.assertEqual(second["network_calls_now"],0)
            self.assertEqual(calls,[web.myth_target_source.url(BUILD)])
            self.assertEqual(installed.call_count,2)
            installed.return_value=None
            denied=self.client.post(url,headers=self.headers,json={}).json()
            self.assertNotEqual(denied["status"],"SEASON_CRAFTING_DEFAULT_SOURCE_CHECKED")
            self.assertEqual(len(calls),1)
        self.assertEqual((folder/"receipt.json").read_bytes(),before)

    def test_existing_gear_refresh_keeps_exact_installed_scope_and_adds_verified_specials(self):
        game_build="12.2.0.99999"
        digest="b"*64
        catalog_sha="c"*64
        docs=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+game_build)/"fresh_source"
        docs.mkdir(parents=True)
        install_path=docs/("v212_installed_"+digest[:20]+".json")
        install_path.write_text("{}")
        (docs/"v213_candidate_catalog.json").write_text("{}")
        doc={"manifest_sha256":digest,"game_build":game_build,
             "target_ilevel":334,"source_catalog_artifact_sha256":catalog_sha,
             "source_catalog_manifest_sha256":"a"*64,
             "official_O_physical_source":None}
        row={"item_id":269999,"name":"Existing trinket","category":"trinket",
             "user_selectable":False,"inventory_type":12,"class_id":4,
             "subclass_id":0,"slot_hint":None}
        catalog={"manifest_sha256":"a"*64,"game_build":game_build,
                 "catalog":{"gear":{"count":1,"slot_groups":{"trinket":[row]}}}}
        fresh_trinket={**row,"item_id":270000,"name":"New trinket"}
        fresh_special={**row,"item_id":270001,"category":"special_effect_gear_candidate",
                       "inventory_type":11,"name":"New special",
                       "source_evidence":[{"source":"mplus_journal",
                         "display_season_id":47,"season_evidence":"DB2_DISPLAY_SEASON_MATCH",
                         "journal_encounter_id":123,"journal_instance_id":456}]}
        pending_special={**fresh_special,"item_id":270002,"name":"Provisional crafted",
                         "source_evidence":[{"source":"crafted_fixed_gear"}]}
        indirect_special={**fresh_special,"item_id":270003,"name":"Indirect armor",
                          "inventory_type":1,"slot_hint":"head",
                          "required_options":{"bonus_id":"12345"},
                          "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION"}
        installed_craft={**pending_special,"item_id":270004,"name":"Previously hidden craft"}
        still_pending={**pending_special,"item_id":270005,"name":"Still hidden craft"}
        inherent={**installed_craft,"inherent_crafted_input":{
            "basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":987,"equipment_quantity":2,"required_bonus_id":"56789"}}
        catalog["catalog"]["gear"]["slot_groups"]["special_effect_gear_candidate"]=[
            installed_craft,still_pending]
        catalog["catalog"]["gear"]["count"]=3
        candidate={"season_build":game_build,"db2_display_season_id":47,
                   "items":[row,fresh_trinket,fresh_special,pending_special,indirect_special,
                            inherent,still_pending]}
        refresh={"candidate":candidate,"source_generation_sha256":"d"*64,
                 "supplementary_delve_status":"SUPPLEMENTARY_SOURCE_OBSERVED",
                 "bonus_effect_review":{"status":"POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED",
                                        "selected_effect_option_count":1,
                                        "equipment_limit_source_review":{
                                            "status":"POTENTIAL_EQUIPMENT_LIMIT_LINKS_OBSERVED"},
                                        "equipment_limit_category_review":{
                                            "status":"EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING"}},
                 "network_calls":1,"native_calls":0}
        partial={**refresh,"bonus_effect_review":{"status":"BONUS_EFFECT_SOURCE_PENDING",
                 "reason":"SEASON_RAW_SOURCE_INVALID","source_table":"ItemBonusTreeNode"},
                 "network_calls":2}
        missing_overlay={**refresh,"candidate":{**candidate,
                         "items":[row,fresh_trinket,fresh_special,pending_special,
                                  installed_craft,still_pending]}}
        craft_pending=[{"item_id":270005,"reason":"CRAFT_SKILL_REQUIREMENT_REQUIRES_RESOLUTION",
                        "source_category":"special_effect_gear_candidate","stat_mode":"FIXED_STAT_SOURCE"},
                       {"item_id":270006,"reason":"CRAFT_DIRECT_FIXED_EFFECT_SCOPE_PENDING",
                        "source_category":"selectable_stat_craft","stat_mode":"VARIABLE_STAT_PLACEHOLDERS"}]
        refresh["bonus_effect_review"]["inherent_fixed_craft_input_review"]={
            "status":"INHERENT_FIXED_CRAFT_INPUTS_REVIEWED","pending_items":craft_pending}
        equivalent={**refresh,"source_generation_sha256":"e"*64,"network_calls":0}
        url=("/api/v1/season-gear/refresh?game_build="+game_build+
             "&target_ilevel=334&installed_manifest_sha256="+digest)
        with (mock.patch.object(web.environment_manifest,"read_json",
                 side_effect=[(doc,"source"),(catalog,catalog_sha)]*5),
              mock.patch.object(web.environment_manifest,
                 "verify_fresh_installed_environment",return_value=True),
              mock.patch.object(web.environment_build,
                 "find_verified_installed_season_environment",
                 return_value=(doc,catalog)),
              mock.patch.object(web.source_to_catalog,"verify_catalog",return_value=True),
              mock.patch.object(web.official_ko_env,"read_names",return_value={}),
              mock.patch.object(web.environment_build,"refresh_existing_season_gear_source",
                 side_effect=[partial,refresh,missing_overlay,refresh]) as collect,
              mock.patch.object(web.environment_build,"refresh_equipment_limit_categories",
                 return_value={"status":"EQUIPMENT_LIMIT_CATEGORY_SOURCE_OBSERVED",
                               "network_calls_by_stage":1,"native_calls":0}) as limits,
              mock.patch.object(web.environment_build,"read_sealed_selectable_gear_generation",
                 side_effect=[{**refresh,"network_calls":0}, {**refresh,"network_calls":0},
                              None, {**missing_overlay,"network_calls":0},
                              equivalent,equivalent]) as sealed,
              mock.patch.object(web.season_gear,"public_options",
                 side_effect=lambda source,**kw:{
                    "choices":{
                        role:[{**r,**web.season_gear.equipment_primary_armor_compatibility(r)}
                              for r in source["items"] if r["category"]==role]
                        for role in ("trinket","special_effect_gear_candidate",
                                     "selectable_stat_craft")},
                    "weapon_forms":{k:v["weapon_form"] for k,v in
                        __import__("v143_specialization_contracts").CONTRACTS.items()},
                    "selected_slot_inventory":
                        __import__("v143_specialization_contracts").public_selected_slot_inventory()})):
            # The actual browser uses api(..., {method:"POST",payload:{}}).
            # Keep the production JSON-only middleware unchanged.
            self.assertEqual(self.client.post(url,headers=self.headers).status_code,415)
            # A read-only restoration cannot suppress explicit acquisition,
            # and a pending bonus result must retry on the next explicit POST.
            initial=self.client.get(url.replace("/refresh",""),headers=self.headers)
            self.assertEqual(initial.status_code,200)
            pending=self.client.post(url,headers=self.headers,json={})
            self.assertEqual(pending.json()["network_calls_now"],2)
            self.assertEqual(pending.json()["bonus_effect_source_status"],
                             "BONUS_EFFECT_SOURCE_PENDING")
            self.assertTrue(pending.json()["equipment_source_retry_pending"])
            self.assertEqual(pending.json()["bonus_effect_reason"],"SEASON_RAW_SOURCE_INVALID")
            self.assertEqual(pending.json()["bonus_effect_source_table"],"ItemBonusTreeNode")
            unresolved=self.client.post(url,headers=self.headers,json={})
            self.assertEqual(unresolved.status_code,200,unresolved.text)
            self.assertEqual(unresolved.json()["bonus_effect_source_status"],
                             "POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED")
            self.assertFalse(unresolved.json()["special_generation_verified"])
            self.assertEqual(unresolved.json()["new_special_items"],[])
            self.assertNotIn(game_build,self.app.state.jobs.season_gear_refresh_cache)
            # An observed review can have a verified ordinary generation
            # but no merged indirect options; do not cache it as complete.
            missing=self.client.post(url,headers=self.headers,json={})
            self.assertEqual(missing.status_code,200,missing.text)
            self.assertTrue(missing.json()["special_generation_verified"])
            self.assertTrue(missing.json()["bonus_effect_overlay_pending"])
            self.assertEqual([r["item_id"] for r in missing.json()["new_special_items"]],
                             [270001])
            self.assertNotIn(game_build,self.app.state.jobs.season_gear_refresh_cache)
            # A verified equivalent generation must use the same identity as
            # runtime selection, not reject the same complete candidate.
            first=self.client.post(url,headers=self.headers,json={})
            second=self.client.post(url,headers=self.headers,json={})
            self.assertTrue(first.json()["equipment_source_retry_pending"])
            self.assertFalse(second.json()["equipment_source_retry_pending"])
            # A fixed source may be complete while its independent variable
            # projection failed. A cached display must not suppress replay.
            cached=self.app.state.jobs.season_gear_refresh_cache[game_build]
            old_bonus=cached["bonus_effect_review"]
            fixed=old_bonus["inherent_fixed_craft_input_review"]
            cached["bonus_effect_review"]={**old_bonus,
                "inherent_fixed_craft_input_review":{**fixed,
                    "variable_craft_input_review":{
                        "status":"INHERENT_VARIABLE_CRAFT_INPUT_SOURCE_PENDING"}}}
            recovered={**equivalent,"bonus_effect_review":{**old_bonus,
                "inherent_fixed_craft_input_review":{**fixed,
                    "variable_craft_input_review":{
                        "status":"INHERENT_VARIABLE_CRAFT_INPUTS_REVIEWED"}}}}
            collect.side_effect=None
            collect.return_value=recovered
            sealed.side_effect=None
            sealed.return_value=recovered
            third=self.client.post(url,headers=self.headers,json={})
            self.assertEqual(third.status_code,200,third.text)
            self.assertFalse(third.json()["equipment_source_retry_pending"])
            self.assertEqual(third.json()["inherent_variable_craft_input_source_status"],
                             "INHERENT_VARIABLE_CRAFT_INPUTS_REVIEWED")
            self.assertEqual(third.json()["network_calls_now"],0)
            fourth=self.client.post(url,headers=self.headers,json={})
            self.assertFalse(fourth.json()["equipment_source_retry_pending"])
            self.assertEqual(fourth.json()["new_special_items"],third.json()["new_special_items"])
            self.app.state.jobs.season_gear_refresh_cache.clear()
            get=self.client.get(url.replace("/refresh",""),headers=self.headers)
            self.assertEqual(sealed.call_count,7)
        self.assertEqual(get.status_code,200,get.text)
        self.assertEqual({r["item_id"] for r in get.json()["choices"]["trinket"]},
                         {269999,270000})
        self.assertEqual([r["item_id"] for r in get.json()["choices"]["special_effect_gear_candidate"]],
                         [270003,270001,270004])
        self.assertEqual(get.json()["refreshed_trinket_count"],1)
        self.assertEqual(get.json()["refreshed_special_count"],3)
        self.assertEqual(get.json()["choices"]["special_effect_gear_candidate"][2]
                         ["inherent_crafted_input"],inherent["inherent_crafted_input"])
        self.assertEqual(get.json()["source_generation_sha256"],"e"*64)
        self.assertEqual(first.status_code,200,first.text)
        self.assertEqual(second.status_code,200,second.text)
        report=first.json()
        self.assertEqual(report["status"],"SEASON_TRINKET_SOURCE_REFRESHED")
        self.assertEqual([r["item_id"] for r in report["new_trinkets"]],[270000])
        self.assertEqual([r["item_id"] for r in report["new_special_items"]],
                         [270001,270003,270004])
        self.assertEqual(report["new_special_items"][2]["inherent_crafted_input"],
                         inherent["inherent_crafted_input"])
        self.assertEqual(report["new_special_pending_count"],2)
        self.assertEqual(report["new_special_pending_items"],[{
            "item_id":iid,"inventory_type":11,
            "source_kinds":["crafted_fixed_gear"],
            "reason":"CRAFTED_ONLY_SOURCE_NOT_ADMITTED",
            **({"source_reason":craft_pending[0]["reason"]} if iid==270005 else {})}
            for iid in (270002,270005)])
        self.assertEqual(report["inherent_crafted_pending_items"],craft_pending)
        self.assertEqual(second.json()["inherent_crafted_pending_items"],craft_pending)
        unresolved_rows=unresolved.json()["new_special_pending_items"]
        self.assertEqual({r["item_id"] for r in unresolved_rows},
                         {270001,270002,270003,270004,270005})
        self.assertTrue(all(r["reason"]=="SELECTABLE_GENERATION_UNVERIFIED"
                            for r in unresolved_rows))
        self.assertEqual(second.json()["new_special_pending_items"],
                         report["new_special_pending_items"])
        self.assertFalse(report["bonus_effect_overlay_pending"])
        self.assertEqual(report["source_generation_sha256"],"e"*64)
        self.assertEqual(report["new_special_items"][1]["required_options"],{"bonus_id":"12345"})
        self.assertIsNone(report["new_trinkets"][0]["source_primary_codes"])
        self.assertIn("warlock/destruction",report["new_trinkets"][0]["compatible_dps_specs"])
        self.assertEqual(report["new_special_items"][0]["source_primary_codes"],None)
        self.assertEqual(report["bonus_effect_source_status"],
                         "POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED")
        self.assertTrue(report["special_generation_verified"])
        self.assertFalse(report["budget_rebuilt"])
        self.assertEqual(report["native_calls_now"],0)
        self.assertEqual(report["network_calls_now"],1)
        self.assertEqual(report["equipment_limit_category_source_status"],
                         "EQUIPMENT_LIMIT_CATEGORY_SOURCE_PENDING")
        self.assertEqual(second.json()["equipment_limit_category_source_status"],
                         "EQUIPMENT_LIMIT_CATEGORY_SOURCE_OBSERVED")
        self.assertEqual(second.json()["network_calls_now"],1)
        limits.assert_called_once_with(root=docs.parent,build=game_build,
            limit_review=refresh["bonus_effect_review"]["equipment_limit_source_review"])
        self.assertEqual(report["installed_manifest_sha256"],digest)
        self.assertEqual(install_path.read_text(),"{}")
        self.assertEqual(collect.call_count,5)
        self.assertEqual(self.client.post(url,json={}).status_code,403)

    def test_v901_installed_catalogue_reuses_exact_verified_documents(self):
        """Synthetic sealed installs, real v212/v213/v217 and HTTP; Native0."""
        import hashlib
        env,stage,bridge=web.environment_manifest,web.stage_engine,web.source_to_catalog
        build,rev="12.1.5.70783","a"*40
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        docs=root/"fresh_source"
        docs.mkdir(parents=True)
        def seal(doc,owner=env):
            return {**doc,"manifest_sha256":owner.sha(owner.canonical(doc).encode("utf8"))}
        def write(sid,version,inputs,name,doc,profile=False):
            raw=((stage.canonical(doc)+"\n") if profile else json.dumps(doc)).encode("utf8")
            stage.execute_stage(root=root,stage_id=sid,stage_version=version,inputs=inputs,
                outputs={"snapshot" if profile else "environment":"fresh_source/"+name},
                execute=lambda:(docs/name).write_bytes(raw))
        row={"enchant_id":1,"token":"fixture","inventory_type_mask":1}
        cat=seal({"schema":bridge.SCHEMA,"status":"SOURCE_TO_CATALOG_JOINED_NOT_USER_PUBLISHED",
            "native_calls":0,"network_calls":0,"automatic_ui_promotion":False,
            "selection_state_mutated":False,"simc_effect_reimplemented":False,
            "game_build":build,"simc_revision":rev,"v196_enchant_source":{"rows":[{**row,"approved":False}]},
            "catalog":{"enchants":{"count":1,"items":[{**row,"ui_selectable":False}]}}},bridge)
        bridge.verify_catalog(cat)
        source=docs/"v213_candidate_catalog.json"
        source.write_text(json.dumps(cat),encoding="utf8")
        cat_sha=stage.digest(source.read_bytes())
        zero={k:0 for k in env.season_budget.STATS}
        records=[]
        for i,level in enumerate([334]*4+[330]*5):
            staged=seal({"schema":env.FRESH_SEASON_STAGE_SCHEMA,
                "status":"FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED",
                **{"official_"+k:None for k in ("G","J","F","O","B","T")},
                "environment_ready":False,"environment_installed":False,"options_published":False,
                "dps_optimization_required":False,"source_catalog_artifact_sha256":cat_sha,
                "target_ilevel":level,"original_v216_preflight_sha256":"1"*64})
            st=staged["manifest_sha256"]
            name="v212_environment_"+st[:20]+".json"
            if not (docs/name).exists():
                write("fresh-v212-environment-"+st[:20],"v212-fresh-source-environment-1",
                    {"manifest_sha256":st,"v216_preflight_sha256":"1"*64},name,staged)
            G,J,F=2850,92+i,165
            ids={"main_hand":243734} if i==2 else {}
            O={**zero,"crit_rating":16} if ids else zero
            fmeta=env._selected_verified_F_source({"source_verification":"EXACT_NATIVE",
                "selected_flask_item_id":241326+i,"simc_input_token":"fixture_flask_"+str(i),
                "crafting_quality":3,"static_CHMV_vector":{**zero,"haste_rating":F},
                "native_pair_receipt_sha256":["a"*64,"b"*64],"source_sha256":"c"*64},F)
            ometa=env._selected_verified_O_source({"source_verification":"EXACT_NATIVE",
                "source_sha256":"d"*64,"weapon_applicability_verified":True,"applied_hands":list(ids),
                "selected_oil_item_ids_by_hand":ids,"oil_by_hand":{"main_hand":{
                    "physical_item_id":243734,"simc_input_token":"main_hand:fixture_oil",
                    "static_CHMV_vector":O}}},O) if ids else None
            doc=seal({"schema":env.FRESH_SEASON_INSTALLED_SCHEMA,
                "status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
                "environment_ready":True,"environment_installed":True,"options_published":True,
                "source_authentication_created_here":False,"optional_items_do_not_block_base":True,
                "staged_source_environment_sha256":st,"trusted_budget_evidence_sha256":"e"*64,
                "original_v196_prepared_options_sha256":"f"*64,"official_G":G,"official_J":J,
                "official_F":F,"official_F_physical_source":fmeta,"official_O":O,"official_O_physical_source":ometa,
                "trusted_budget_component_source_identities":{"O":{"source_sha256":"d"*64,"source_verification":"EXACT_NATIVE"}},
                "official_B":G+J+F,"official_T":G+J+F+sum(O.values()),"published_verified_options":[],
                "published_verified_option_count":0,"dps_optimization_required":False,"native_calls":0,"network_calls":0,
                "game_build":build,"simc_revision":rev,"target_ilevel":level,"source_catalog_artifact_sha256":cat_sha,
                "source_catalog_manifest_sha256":cat["manifest_sha256"],"original_v216_preflight_sha256":"1"*64})
            key=doc["manifest_sha256"]
            name="v212_installed_"+key[:20]+".json"
            write("fresh-v212-installed-"+key[:20],"v212-fresh-installed-environment-1",
                {"manifest_sha256":key,"source_stage_sha256":st,"trusted_budget_evidence_sha256":"e"*64,
                 "policy_A_prepared_sha256":"f"*64},name,doc)
            snap={"schema":"v113_verified_v212_profile_source_snapshot_v1","installed_manifest_sha256":key,
                "source_catalog_artifact_sha256":cat_sha,"environment_result":{"source_compilation":{
                    "preflight_sha256":"1"*64,"verified_environment_install":{"manifest_sha256":key},
                    "physical_gem_layout_unadmitted":{"schema":"v271_user_socket_gem_layout_stage_v1",
                        "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                        "special_gem_id":101 if i==3 else None,"socket_total":5 if i==3 else 4,
                        "ordinary_gem_ids":[11,12,13,14]}}}}
            snapname="v113_profile_"+key[:20]+".json"
            write("fresh-v113-profile-"+key[:20],"v113-fresh-v212-profile-snapshot-1",
                {"installed_manifest_sha256":key,"source_catalog_artifact_sha256":cat_sha,
                 "snapshot_sha256":stage.digest((stage.canonical(snap)+"\n").encode("utf8"))},snapname,snap,True)
            records.append((docs/name,docs/snapname))
        def files():
            return {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
        url="/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build
        before=files()
        with (mock.patch.object(env,"verify_fresh_installed_environment",wraps=env.verify_fresh_installed_environment) as check,
              mock.patch.object(env,"read_json",wraps=env.read_json) as read,
              mock.patch.object(stage,"verify_stage",wraps=stage.verify_stage) as stages,
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            got=self.client.get(url,headers=self.headers)
            self.assertEqual(got.status_code,200,got.text)
            data=got.json()
            self.assertEqual(len(data["verified_flasks"]),4)
            self.assertEqual(len(data["verified_gem_installs"]),4)
            self.assertEqual(len(data["verified_base_flask_installs"]),2)
            self.assertEqual(len(data["items"]),1)
            self.assertEqual((check.call_count,read.call_count,stages.call_count),(4,21,12))
            self.assertEqual(files(),before)
            self.assertEqual((data["native_calls"],data["network_calls"]),(0,0))
            for path,expected in ((records[0][0],3),(records[1][1],3),(source,0)):
                raw=path.read_bytes()
                path.write_bytes(raw+b" ")
                self.assertEqual(len(self.client.get(url,headers=self.headers).json()["verified_flasks"]),expected)
                path.write_bytes(raw)
            # A preview is not authority. An altered unverified projection
            # must not change the exact verified flask in the next read.
        original=env.read_json
        seen=set()
        def preview(path,*args):
            doc,sha=original(path,*args)
            if path==records[0][0] and path not in seen:
                seen.add(path)
                doc={**doc,"official_F_physical_source":{**doc["official_F_physical_source"],"physical_item_id":999999}}
            return doc,sha
        with mock.patch.object(env,"read_json",side_effect=preview):
            self.assertEqual(self.client.get(url,headers=self.headers).json(),data)
        self.assertEqual(files(),before)

    def test_verified_installed_oil_loadouts_are_read_only_and_empty(self):
        got=self.client.get("/api/v1/verified-oil-loadouts?ilevel=334",
                            headers=self.headers)
        self.assertEqual(got.status_code,200,got.text)
        self.assertEqual(got.json()["items"],[])
        self.assertEqual(got.json()["native_calls"],0)
        self.assertEqual(got.json()["network_calls"],0)
        self.assertEqual(
            self.client.get("/api/v1/verified-oil-loadouts?ilevel=334").status_code,
            403)

    def test_verified_flask_choices_reuse_same_v212_installs_and_zero_o(self):
        """Read-only verified F from a sealed O=0 installation, not DB2."""
        build="12.1.5.70783"
        docs=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        digest="d"*64
        (docs/("v212_installed_"+digest[:20]+".json")).write_text("{}")
        (docs/("v113_profile_"+digest[:20]+".json")).write_text("{}")
        physical={"physical_item_id":241326,"simc_input_token":"flask_example_3",
                  "crafting_quality":3,"F_rating":165}
        doc={"manifest_sha256":digest,"game_build":build,"target_ilevel":334,
             "official_F_physical_source":physical,
             "official_O_physical_source":None}
        proof=dict(doc)
        with (mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value={"environment_result":{}}),
              mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment",
                                return_value=True) as verifier,
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(proof,{})) as finder,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            res=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(res.json()["items"],[])
        self.assertEqual(res.json()["verified_flasks"],[physical])
        self.assertEqual(res.json()["native_calls"],0)
        self.assertEqual(res.json()["network_calls"],0)
        verifier.assert_not_called()
        finder.assert_called_once_with(
            self.app.state.jobs.root,334,expected_game_build=build,
            expected_installed_manifest_sha256=digest,
            exact_catalog_documents=True)
        # File presence and a valid v212 receipt are insufficient.
        # Use real v113 snapshot verification against the invalid {} file.
        with (mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(proof,{}))):
            rejected=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(rejected.json()["verified_flasks"],[])
        proof["manifest_sha256"]="e"*64
        with (mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment",return_value=True),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(proof,{}))):
            mismatched=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(mismatched.json()["verified_flasks"],[])
        (docs/("v113_profile_"+digest[:20]+".json")).unlink()
        self.assertEqual(self.client.get(
            "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
            headers=self.headers).json()["verified_flasks"],[])
        self.assertEqual(self.client.get(
            "/api/v1/verified-oil-loadouts?ilevel=334").status_code,403)

    def test_v490_verified_F_identity_keeps_multiple_J_base_installs_distinct(self):
        """Only four-gem O=0 saved profiles expose exact SHA per flask/J.

        Merely observing one F ItemID is not a license to select the most
        recent J or oil variant. No Native, source collection or new stage.
        """
        build="12.1.5.70783"
        docs=(self.app.state.jobs.root/"_fresh_season_sources"/
              ("wago_"+build)/"fresh_source")
        docs.mkdir(parents=True)
        originals={}
        for key,j,oil in (("a"*64,92,{}),("b"*64,108,{}),
                          ("c"*64,92,{"main_hand":243734})):
            (docs/("v212_installed_"+key[:20]+".json")).write_text("{}")
            snapshot=docs/("v113_profile_"+key[:20]+".json")
            snapshot.write_text(json.dumps({"environment_result":{
                "source_compilation":{"physical_gem_layout_unadmitted":{
                    "schema":"v271_user_socket_gem_layout_stage_v1",
                    "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                    "special_gem_id":None,"socket_total":4,
                    "ordinary_gem_ids":[11,12,13,14]}}}}))
            originals[key[:20]]={
                "manifest_sha256":key,"game_build":build,
                "target_ilevel":334,"official_G":2850,
                "official_G_reference_track":(
                    "fury_dual_2h" if key=="b"*64 else "general"),
                "official_J":j,"official_F":165,
                "simc_revision":"fixture-v490",
                "official_F_physical_source":{
                    "physical_item_id":241326,"simc_input_token":"flask_3",
                    "crafting_quality":3,"F_rating":165},
                "official_O_physical_source":(
                    {"selected_oil_item_ids_by_hand":oil,
                     "oil_by_hand":{"main_hand":{
                         "physical_item_id":243734,
                         "simc_input_token":"main_hand:oil_3"}}}
                    if oil else None)}
        def from_file(path,*args):
            key=pathlib.Path(path).stem.split("_")[-1]
            return originals[key],"mock source"
        def exact(*args,expected_installed_manifest_sha256=None,**kwargs):
            self.assertTrue(kwargs["exact_catalog_documents"])
            self.assertNotIn("selected_oil_item_ids_by_hand",kwargs)
            return originals[expected_installed_manifest_sha256[:20]],{}
        with (mock.patch.object(web.environment_manifest,"read_json",
                   side_effect=from_file),
              mock.patch.object(web.environment_manifest,
                   "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                   "find_verified_installed_season_environment",
                   side_effect=exact),
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                   side_effect=lambda docs,document,snapshot:
                       json.loads(snapshot.read_text("utf8"))),
              mock.patch.object(web.subprocess,"Popen",
                   side_effect=AssertionError("NO_NATIVE"))):
            res=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(res.json()["verified_base_flask_installs"],[
            {"installed_manifest_sha256":"a"*64,"flask_item_id":241326,
             "flask_quality":3,"ordinary_gem_item_ids":[11,12,13,14],
             "J":92,"F":165,"socket_total":4,"reference_G_track":"general",
             "simc_revision":"fixture-v490","individually_verified":True},
            {"installed_manifest_sha256":"b"*64,"flask_item_id":241326,
             "flask_quality":3,"ordinary_gem_item_ids":[11,12,13,14],
             "J":108,"F":165,"socket_total":4,"reference_G_track":"fury_dual_2h",
             "simc_revision":"fixture-v490","individually_verified":True}])
        self.assertEqual(len(res.json()["verified_flasks"]),1)
        self.assertEqual(res.json()["native_calls"],0)

    def test_v929_source_flask_name_available_without_installed_profile(self):
        from tests.test_v281_consumable_simc_relation import SOURCE,TMP,FLASK,CSV,BUILD
        relation=web.environment_build.consumable_simc_relation
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+BUILD)
        root.mkdir(parents=True)
        spell=root/"effects.csv";spell.write_bytes(CSV)
        source={**SOURCE,"source":{**SOURCE["source"],"simc_revision":"a"*40}}
        derived=relation.correlate(source,relation.scan_spell_effects(
            spell,{111,211,212}),TMP,build=BUILD,flask_dbc_rows=FLASK)
        output=root/"source"/"v284_simc_consumable_relations.json"
        output.parent.mkdir()
        def execute():
            output.write_text(json.dumps(derived),encoding="utf8")
            (root/"source"/"v284_SpellEffect.csv").write_bytes(CSV)
        web.stage_engine.execute_stage(root=root,
            stage_id="fresh-consumable-simc-spell-effect-source-other",
            stage_version="v281-real-other-consumables-v2",inputs={"build":BUILD},
            outputs={"candidate":"source/v284_simc_consumable_relations.json",
                     "spell_effect":"source/v284_SpellEffect.csv"},execute=execute)
        url="/api/v1/verified-oil-loadouts?ilevel=334&game_build="+BUILD
        before={str(p):p.read_bytes() for p in root.rglob("*") if p.is_file()}
        with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")), \
             mock.patch.object(web.retail_build_source,"discover",side_effect=AssertionError("NO_NETWORK")):
            data=self.client.get(url,headers=self.headers).json()
        self.assertEqual(data["verified_flasks"],[])
        self.assertEqual(data["verified_gem_installs"],[])
        self.assertEqual(data["flask_preparation_source"]["status"],"SOURCE_IDENTIFIED_PREPARATION_ONLY")
        rows=data["flask_preparation_source"]["items"]
        self.assertEqual([r["physical_item_id"] for r in rows],[501])
        self.assertFalse(rows[0]["user_selectable"])
        self.assertNotIn("F_rating",rows[0])
        self.assertEqual(data["flask_preparation_source"]["automatic_baseline_item_id"],501)
        self.assertEqual(data["flask_preparation_source"]["automatic_baseline_basis"],
                         "CANONICAL_HIGHEST_SOURCE_QUALITY_FLASK_FAMILY")
        other=self.client.get(url.replace("ilevel=334","ilevel=333"),headers=self.headers).json()
        self.assertEqual(other["flask_preparation_source"],data["flask_preparation_source"])
        self.assertEqual(other["verified_gem_installs"],[])
        self.assertEqual((other["native_calls"],other["network_calls"]),(0,0))
        self.assertEqual((data["native_calls"],data["network_calls"]),(0,0))
        self.assertEqual(before,{str(p):p.read_bytes() for p in root.rglob("*") if p.is_file()})
        output.write_text("{}",encoding="utf8")
        rejected=self.client.get(url,headers=self.headers).json()
        self.assertFalse(rejected.get("flask_preparation_source",{}).get("items"))
        self.assertNotIn("automatic_baseline_item_id",rejected.get("flask_preparation_source",{}))

    def test_v928_duplicate_layout_proof_and_flask_preparation_intent(self):
        a,b,c,d=("a"*64,"b"*64,"c"*64,"d"*64)
        def row(sha,flask=101):
            return {"installed_manifest_sha256":sha,"flask_item_id":flask,
                    "socket_total":4,"special_gem_id":None,
                    "reference_G_track":"general","selected_oil_item_ids_by_hand":{}}
        rows=[row(a),row(b),row(c,102),row(d,102)]
        base=[dict(r) for r in rows]
        result={"verified_gem_installs":rows,"verified_base_flask_installs":base,
                "items":[]}
        verified={sha:({"manifest_sha256":sha},None) for sha in (a,b,c,d)}
        with mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                side_effect=lambda docs,doc,snap: {a:"same",b:"same",c:"one",d:"two"}[
                    doc["manifest_sha256"]]) as digest:
            web._annotate_equivalent_installed_layouts(result,verified,None)
        self.assertEqual(digest.call_count,4)
        for r in rows[:2]+base[:2]:self.assertEqual(r["automatic_reuse_group"],a)
        for r in rows[2:]+base[2:]:
            self.assertNotIn("automatic_reuse_group",r)
            self.assertEqual(r["automatic_reuse_status"],"DIFFERENT_VERIFIED_RUNTIME_INPUTS")
        single={"verified_gem_installs":[row(a)],"verified_base_flask_installs":[],"items":[]}
        with mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                side_effect=AssertionError("SINGLETON_NO_EXTRA_READ")):
            web._annotate_equivalent_installed_layouts(single,verified,None)
        candidate={"physical_item_id":101,"kind":"flask","crafting_quality":3,
                   "simc_input_token":"flask_3","selected_hand":None,"user_selectable":False,
                   "source_candidate_sha256":a,"source_stage_receipt_sha256":b}
        plan={"schema":"v281_source_selected_physical_measurement_plan_v1",
              "status":"MEASURABLE_PHYSICAL_F_O_CANDIDATES_UNADMITTED",
              "source_only":True,"user_selectable":False,"flask":[candidate]}
        actual=web._flask_preparation_rows({"automatic_F_O_measurement_candidates_unadmitted":plan})
        self.assertEqual(actual,[{"physical_item_id":101,"simc_input_token":"flask_3",
            "crafting_quality":3,"status":"SOURCE_IDENTIFIED_PREPARATION_ONLY","user_selectable":False}])
        self.assertNotIn("F_rating",actual[0])
        self.assertEqual(web._flask_preparation_rows({"automatic_F_O_measurement_candidates_unadmitted":
            {**plan,"flask":[{**candidate,"user_selectable":True}]}}),[])

    def test_v832_special_gem_source_name_preparation_not_runtime_admission(self):
        from runner import v211_enchant_source_effect_classification as classifier
        source=ROOT/"docs/development/research_receipts/p1_v821_70961_primary_gem_enchant_compact.json"
        doc=json.loads(source.read_text("utf8"))
        rank={**classifier.primary_gem_quality_projection(doc["candidate_rows"]),
              "status":"PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED",
              "game_build":doc["game_build"],"simc_revision":doc["simc_revision"],
              "candidate_rows":doc["candidate_rows"],"v221_stage_receipt_sha256":"a"*64,
              "v230_stage_receipt_sha256":"b"*64,"enchant_source_sha256":"c"*64}
        args={"game_build":doc["game_build"],"simc_revision":doc["simc_revision"],"target_ilevel":334}
        rows=web._special_gem_preparation_rows(rank,**args)
        self.assertEqual({x["physical_item_id"] for x in rows},{240967,240969,240971,240983})
        self.assertEqual({x["physical_item_id"] for x in rows
                          if x.get("selected_static_pair_required")},{240967,240969})
        self.assertTrue(all(x["source_name"] and x["user_selectable"] is False and
            x["status"]=="SOURCE_IDENTIFIED_PREPARATION_ONLY" for x in rows))
        by_id={x["physical_item_id"]:x for x in rows}
        self.assertEqual(by_id[240983]["source_effect_display"],"주능력치 증가")
        self.assertEqual(by_id[240971]["source_effect_display"],"주능력치 및 방어도 증가")
        self.assertIn("치명타 효과",by_id[240967]["source_effect_display"])
        self.assertIn("최대 마나",by_id[240969]["source_effect_display"])
        self.assertTrue(all(x["source_effect_display_basis"]==
            "SIMC_EXACT_GEM_ENCHANT_SOURCE_UNSCALED" for x in rows))
        self.assertNotIn("rating",by_id[240983])
        # Unresolved source variables are never emitted as numeric values.
        self.assertNotIn("$",by_id[240969]["source_effect_display"])
        self.assertEqual(web._special_gem_preparation_rows(rank,**{**args,"game_build":"12.1.5.0"}),[])
        self.assertEqual(web._special_gem_preparation_rows({**rank,"v221_stage_receipt_sha256":"bad"},**args),[])

    def test_v1055_enchant_common_source_read_only_no_install(self):
        # Synthetic compact source fixture, real v217 proof and HTTP.
        # The production writer consumes existing v196/v220 prepared rows.
        build="12.1.5.70961"
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        (root/"source").mkdir(parents=True)
        owner=web.environment_build
        row={"enchant_id":1001,"slot":"finger1/finger2",
             "simc_token":"enchant_ring__fixture","highest_verified_quality_rank":2,
             "physical_scroll_item_id":2001,"source_effect_display":"Fixture",
             "status":"SOURCE_IDENTIFIED_PREPARATION_ONLY","user_selectable":False}
        doc={"schema":owner._COMMON_ENCHANT_VERSION,"game_build":build,
             "simc_revision":"a"*40,"source_catalog_manifest_sha256":"b"*64,
             "prepared_options_sha256":"c"*64,"items":[row]}
        raw,contract=owner._common_enchant_menu_contract(root,doc)
        path=root/contract["outputs"]["cohort"]
        path.write_bytes(raw)
        url="/api/v1/verified-oil-loadouts?ilevel=333&game_build="+build
        with (mock.patch.object(owner,"find_verified_installed_season_environment",
                                side_effect=AssertionError("NO_INSTALL")),
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            self.assertNotIn("enchant_preparation_source",
                self.client.get(url,headers=self.headers).json())
            path.unlink()
            web.stage_engine.execute_stage(**contract,execute=lambda:path.write_bytes(raw))
            before={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            data=self.client.get(url,headers=self.headers).json()
            source=data["enchant_preparation_source"]
            self.assertFalse(source["runtime_selectable"])
            self.assertEqual(source["items"],[row])
            self.assertEqual(data["verified_gem_installs"],[])
            self.assertEqual((data["native_calls"],data["network_calls"]),(0,0))
            self.assertEqual(self.client.get(url.replace("ilevel=333","ilevel=334"),
                headers=self.headers).json()["enchant_preparation_source"],source)
            self.assertEqual({p:p.read_bytes() for p in root.rglob("*") if p.is_file()},before)
            self.assertNotIn("enchant_preparation_source",
                self.client.get(url.replace(build,"12.1.5.0"),headers=self.headers).json())
            path.write_bytes(raw+b" ")
            self.assertNotIn("enchant_preparation_source",
                self.client.get(url,headers=self.headers).json())

    def test_v1060_repair_selected_optional_from_sealed_current_revision(self):
        """Real compact v680 and v995 seals; mock only exact install auth boundary."""
        import v995_optional_consumable_refresh as owner
        build="12.9.1.99999"
        revision="a"*40
        sha="c"*64
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        docs=root/"fresh_source"
        docs.mkdir(parents=True)
        (root/"source").mkdir()
        food={"kind":"food","physical_item_id":1001,"simc_input_token":"fixture_food",
              "crafting_quality":0,"effect_identity":"fixture_food_effect",
              "use_condition_identity":"fixture_food_use","name_enUS":"Fixture Food"}
        potion={**food,"kind":"potion","physical_item_id":1002,
                "simc_input_token":"fixture_potion","name_enUS":"Fixture Potion",
                "effect_identity":"fixture_potion_effect"}
        def source(rows,rev=revision):
            return {"game_build":build,"simc_revision":rev,
                    "source_receipt_sha256":"b"*64,"rows":rows}
        def seal(doc,key):
            relative="source/v680_source_owned_options_"+key+".json"
            path=root/relative
            web.stage_engine.execute_stage(root=root,
                stage_id="fresh-v680-simc-consumable-options-"+key,
                stage_version="v680-one-build-source-owned-option-v1",
                inputs={"fixture":key},outputs={"options":relative},
                execute=lambda:path.write_text(web.stage_engine.canonical(doc)+"\n",
                                               encoding="utf8"))
            return path
        old=web.environment_manifest.project_fresh_optional_consumables(
            game_build=build,simc_revision=revision,source=source([food]))
        installed={"manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                   "simc_revision":revision,"source_catalog_manifest_sha256":"d"*64,
                   "installed_optional_consumables":old}
        path=docs/("v212_installed_"+sha[:20]+".json")
        path.write_text(json.dumps(installed),encoding="utf8")
        seal(source([food,potion],"e"*40),"e"*16)
        payload={"game_build":build,"target_ilevel":334,"installed_manifest_sha256":sha,
                 "selected_tokens":{"potion":"fixture_potion"}}
        endpoint="/api/v1/season-option-catalog"
        initial=path.read_bytes()
        def authenticate(_root,level,**kw):
            self.assertTrue(kw["exact_catalog_documents"])
            return (installed,{}) if (level==334 and
                kw["expected_game_build"]==build and
                kw["expected_installed_manifest_sha256"]==sha) else None
        with (mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",side_effect=authenticate),
              mock.patch.object(web.environment_manifest,
                  "verify_fresh_installed_environment"),
              mock.patch.object(owner,"_collected_from_existing",
                  side_effect=AssertionError("NO_RAW_RECOLLECTION")),
              mock.patch.object(web,"_verified_saved_profile_snapshot",return_value=None),
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            wrong=self.post(endpoint,{**payload,"installed_manifest_sha256":"f"*64})
            self.assertEqual(wrong.status_code,422,wrong.text)
            pending=self.post(endpoint,payload)
            self.assertEqual(pending.status_code,200,pending.text)
            self.assertEqual(pending.json()["installed_optional_consumable_choices"]["potion"],
                             ["source_default"])
            self.assertEqual(pending.json()["optional_consumable_refresh"]["status"],
                             "OPTIONAL_CONSUMABLE_REFRESH_PENDING")
            self.assertFalse(any((root/"source").glob("fresh-v995-optional-*.json")))
            current=seal(source([food,potion]),"a"*16)
            raw=current.read_bytes()
            current.write_bytes(raw+b" ")
            tampered=self.post(endpoint,payload).json()
            self.assertEqual(tampered["installed_optional_consumable_choices"]["potion"],
                             ["source_default"])
            current.write_bytes(raw)
            response=self.post(endpoint,payload)
            self.assertEqual(response.status_code,200,response.text)
            data=response.json()
            self.assertEqual(data["installed_manifest_sha256"],sha)
            self.assertEqual(data["installed_optional_consumable_choices"]["food"],
                             ["source_default","fixture_food"])
            self.assertEqual(data["installed_optional_consumable_choices"]["potion"],
                             ["source_default","fixture_potion"])
            self.assertEqual(data["optional_consumable_refresh"]["status"],
                             "OPTIONAL_CONSUMABLE_REFRESH_READY")
            self.assertEqual(data["optional_consumable_refresh"]["native_calls"],0)
            self.assertEqual(data["optional_consumable_refresh"]["network_calls"],0)
            self.assertFalse(data["optional_consumable_refresh"]["budget_rebuilt"])
            self.assertEqual(path.read_bytes(),initial)
            self.assertIn("fixture_potion",web.profile_stage.current_season_approved_optional_choices(
                installed,installed_path=path)["potion"])
            before={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            repeat=self.post(endpoint,payload).json()
            self.assertEqual(repeat["optional_consumable_refresh"]["status"],
                             "OPTIONAL_CONSUMABLE_REFRESH_REUSED")
            self.assertEqual(before,{p:p.read_bytes() for p in root.rglob("*") if p.is_file()})
            self.assertEqual(self.client.post(endpoint,json=payload).status_code,403)

    def test_v1054_optional_common_source_without_install(self):
        build="12.1.5.70961"
        rev="a"*40
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        (root/"source").mkdir(parents=True)
        def seal(rows,key):
            source={"game_build":build,"simc_revision":rev,
                    "source_receipt_sha256":"b"*64,"rows":rows}
            relative="source/v680_source_owned_options_"+key+".json"
            path=root/relative
            web.stage_engine.execute_stage(root=root,
                stage_id="fresh-v680-simc-consumable-options-"+key,
                stage_version="v680-one-build-source-owned-option-v1",
                inputs={"fixture":key},outputs={"options":relative},
                execute=lambda:path.write_text(web.stage_engine.canonical(source)+"\n",
                                              encoding="utf8"))
            return path
        food={"kind":"food","physical_item_id":1001,"simc_input_token":"fixture_food_3",
              "crafting_quality":3,"effect_identity":"fixture_food_effect",
              "use_condition_identity":"fixture_food_use","name_enUS":"Fixture Food"}
        potion={**food,"kind":"potion","physical_item_id":1002,
                "simc_input_token":"fixture_potion_3","name_enUS":"Fixture Potion",
                "effect_identity":"fixture_potion_effect"}
        path=seal([food,potion],"a"*16)
        url="/api/v1/verified-oil-loadouts?ilevel=333&game_build="+build
        with (mock.patch.object(web.environment_build,"find_verified_installed_season_environment",
                                side_effect=AssertionError("NO_INSTALL")),
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            before={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            response=self.client.get(url,headers=self.headers)
            self.assertEqual(response.status_code,200,response.text)
            data=response.json()
            source=data["optional_preparation_source"]
            self.assertFalse(source["user_selectable"])
            self.assertEqual({r["item_id"] for r in source["items"]},{1001,1002})
            self.assertEqual(data["verified_gem_installs"],[])
            self.assertEqual((data["native_calls"],data["network_calls"]),(0,0))
            self.assertEqual({p:p.read_bytes() for p in root.rglob("*") if p.is_file()},before)
            self.assertFalse((root/"fresh_source").exists())
            self.assertEqual(self.client.get(url.replace("ilevel=333","ilevel=334"),
                headers=self.headers).json()["optional_preparation_source"],source)
            original=path.read_bytes()
            path.write_bytes(original+b" ")
            self.assertNotIn("optional_preparation_source",
                self.client.get(url,headers=self.headers).json())
            path.write_bytes(original)
            seal([{**food,"physical_item_id":1003},potion],"b"*16)
            merged=self.client.get(url,headers=self.headers).json()
            self.assertEqual([r["item_id"] for r in
                merged["optional_preparation_source"]["items"]],[1002])
            self.assertNotIn("optional_preparation_source",
                self.client.get(url.replace(build,"12.1.5.0"),headers=self.headers).json())

    def test_v1053_special_gem_common_source_no_install_needed(self):
        # Real v217 seal + actual HTTP, historical source rows only.
        # This fixture does NOT claim fresh live Wago/SimC verification.
        source=ROOT/"docs/development/research_receipts/p1_v821_70961_primary_gem_enchant_compact.json"
        original=json.loads(source.read_text("utf8"))
        build=original["game_build"]
        root=self.app.state.jobs.root/"_fresh_season_sources"/("wago_"+build)
        root.mkdir(parents=True)
        rank={"status":"PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED",
              "game_build":build,"simc_revision":original["simc_revision"],
              "candidate_rows":original["candidate_rows"],
              "v221_stage_receipt_sha256":"a"*64,
              "v230_stage_receipt_sha256":"b"*64,
              "enchant_source_sha256":"c"*64}
        owner=web.environment_build
        self.assertEqual(owner.seal_primary_gem_preparation_source(root,rank),
                         "EXECUTED_AND_SEALED")
        def files():
            return {p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
        before=files()
        self.assertEqual(owner.seal_primary_gem_preparation_source(root,rank),
                         "REUSED_VERIFIED")
        self.assertEqual(files(),before)
        self.assertFalse((root/"fresh_source").exists())
        url="/api/v1/verified-oil-loadouts?ilevel=333&game_build="+build
        with (mock.patch.object(owner,"find_verified_installed_season_environment",
                                side_effect=AssertionError("NO_INSTALL_LOOKUP")),
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                                side_effect=AssertionError("NO_PROFILE_LOOKUP")),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            data=self.client.get(url,headers=self.headers).json()
            rows=data["gem_preparation_source"]["items"]
            self.assertEqual({r["physical_item_id"] for r in rows},
                             {240967,240969,240971,240983})
            self.assertTrue(all(r["user_selectable"] is False for r in rows))
            for key in ("verified_gem_installs","verified_base_flask_installs",
                        "verified_flasks","items"):
                self.assertEqual(data[key],[])
            self.assertEqual((data["native_calls"],data["network_calls"]),(0,0))
            self.assertEqual(files(),before)
            low=self.client.get(url.replace("ilevel=333","ilevel=79"),
                                headers=self.headers).json()
            self.assertEqual(low["gem_preparation_source"]["items"],[])
            path=next((root/"source").glob("v1053_primary_gem_source_*.json"))
            raw=path.read_bytes()
            path.write_bytes(raw+b" ")
            rejected=self.client.get(url,headers=self.headers).json()
            self.assertEqual(rejected["gem_preparation_source"]["items"],[])
            path.write_bytes(raw)
            other=self.client.get(url.replace(build,"12.1.5.0"),
                                  headers=self.headers).json()
            self.assertEqual(other["gem_preparation_source"]["items"],[])
            # A second original cohort whose metadata conflicts for one
            # preferred ID cannot silently replace that physical choice.
            changed=json.loads(json.dumps(rank))
            changed["simc_revision"]="d"*40
            for row in changed["candidate_rows"]:
                if row["item_id"]==240983:
                    row["metadata"]["item_name"]+=" changed"
            self.assertEqual(owner.seal_primary_gem_preparation_source(root,changed),
                             "EXECUTED_AND_SEALED")
            merged=self.client.get(url,headers=self.headers).json()
            self.assertEqual({r["physical_item_id"] for r in
                merged["gem_preparation_source"]["items"]},
                {240967,240969,240971})

    def test_v1052_special_gem_preparation_cross_level_without_runtime_reuse(self):
        # Historical source cohort, synthetic installation/authentication.
        # Exercise the actual HTTP projection and target-level DBC bounds.
        source=ROOT/"docs/development/research_receipts/p1_v821_70961_primary_gem_enchant_compact.json"
        original=json.loads(source.read_text("utf8"))
        build=original["game_build"]
        rev=original["simc_revision"]
        key="e"*64
        docs=(self.app.state.jobs.root/"_fresh_season_sources"/
              ("wago_"+build)/"fresh_source")
        docs.mkdir(parents=True)
        (docs/("v212_installed_"+key[:20]+".json")).write_text("{}")
        (docs/("v113_profile_"+key[:20]+".json")).write_text("{}")
        doc={"manifest_sha256":key,"game_build":build,
             "target_ilevel":334,"simc_revision":rev,
             "official_F":165,"official_J":92,"official_G":2850}
        rank={"status":"PRIMARY_GEM_RANK_SOURCE_PROJECTED_UNADMITTED",
              "game_build":build,"simc_revision":rev,
              "candidate_rows":original["candidate_rows"],
              "v221_stage_receipt_sha256":"a"*64,
              "v230_stage_receipt_sha256":"b"*64,
              "enchant_source_sha256":"c"*64}
        profile={"environment_result":{"source_compilation":{
            "primary_gem_rank_source_unadmitted":rank}}}
        snapshot=docs/("v113_profile_"+key[:20]+".json")
        snapshot.write_text(json.dumps(profile),encoding="utf8")
        with (mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",
                  return_value=(doc,{})) as finder,
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value=profile) as verified,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            url="/api/v1/verified-oil-loadouts?ilevel=333&game_build="+build
            data=self.client.get(url,headers=self.headers).json()
            rows=data["gem_preparation_source"]["items"]
            self.assertEqual({r["physical_item_id"] for r in rows},
                             {240967,240969,240971,240983})
            self.assertTrue(all(r["user_selectable"] is False for r in rows))
            for field in ("verified_gem_installs","verified_base_flask_installs",
                          "verified_flasks","items"):
                self.assertEqual(data[field],[])
            self.assertEqual(data["target_ilevel"],333)
            finder.assert_called_once_with(self.app.state.jobs.root,334,
                expected_game_build=build,expected_installed_manifest_sha256=key,
                exact_catalog_documents=True)
            self.assertEqual(verified.call_count,1)
            self.assertEqual(verified.call_args.kwargs["candidate_bytes"],
                             snapshot.read_bytes())
            # An irrelevant older profile does not trigger any full proof.
            saved=snapshot.read_bytes()
            snapshot.write_text("{}",encoding="utf8")
            finder.reset_mock()
            verified.reset_mock()
            absent=self.client.get(url,headers=self.headers).json()
            self.assertEqual(absent["gem_preparation_source"]["items"],[])
            finder.assert_not_called()
            verified.assert_not_called()
            snapshot.write_bytes(saved)
            too_low=self.client.get(url.replace("ilevel=333","ilevel=79"),
                                    headers=self.headers).json()
            self.assertEqual(too_low["gem_preparation_source"]["items"],[])
            verified.return_value=None
            rejected=self.client.get(url,headers=self.headers).json()
            self.assertEqual(rejected["gem_preparation_source"]["items"],[])
            verified.return_value=profile
            finder.return_value=({**doc,"game_build":"12.1.5.0"}, {})
            wrong=self.client.get(url,headers=self.headers).json()
            self.assertEqual(wrong["gem_preparation_source"]["items"],[])

    def test_v763_verified_special_gem_layout_is_a_selectable_exact_install(self):
        build="12.1.5.70783"
        docs=(self.app.state.jobs.root/"_fresh_season_sources"/
              ("wago_"+build)/"fresh_source")
        docs.mkdir(parents=True)
        digest="d"*64
        (docs/("v212_installed_"+digest[:20]+".json")).write_text("{}")
        (docs/("v113_profile_"+digest[:20]+".json")).write_text("{}")
        doc={"manifest_sha256":digest,"game_build":build,"target_ilevel":334,
             "official_J":92,"official_F":165,"simc_revision":"fixture-v921",
             "official_F_physical_source":{"physical_item_id":241326,
                 "simc_input_token":"flask_3","crafting_quality":3,"F_rating":165}}
        layout={"schema":"v271_user_socket_gem_layout_stage_v1",
                "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                "special_gem_id":101,"socket_total":5,
                "ordinary_gem_ids":[11,12,13,14]}
        profile={"environment_result":{"source_compilation":{
            "physical_gem_layout_unadmitted":layout}}}
        with (mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(doc,{})),
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value=profile),
              mock.patch.object(web.official_ko_env,"read_display",
                                return_value={101:{"official_name_ko":"검증 보석",
                                  "official_effect_ko":"치명타 증가",
                                  "official_effect_source":"PREVIEW_ITEM_SPELL_DESCRIPTIONS"}}),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            url="/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build
            data=self.client.get(url,headers=self.headers).json()
            self.assertEqual(data["verified_gem_installs"],[{
                "installed_manifest_sha256":digest,"special_gem_id":101,
                "socket_total":5,"flask_item_id":241326,
                "ordinary_gem_item_ids":[11,12,13,14],"J":92,"F":165,
                "simc_revision":"fixture-v921",
                "selected_oil_item_ids_by_hand":{},"reference_G_track":"general",
                "official_name_ko":"검증 보석","official_effect_ko":"치명타 증가",
                "official_effect_source":"PREVIEW_ITEM_SPELL_DESCRIPTIONS"}])
            layout["socket_total"]=6
            self.assertEqual(self.client.get(url,headers=self.headers).json()[
                "verified_gem_installs"],[])
        self.assertEqual(data["native_calls"],0)
        self.assertEqual(data["network_calls"],0)

    def test_oil_loadout_only_if_exact_installed_and_profile_saved(self):
        build="12.1.5.70783"
        docs=(self.app.state.jobs.root/"_fresh_season_sources"/
              ("wago_"+build)/"fresh_source")
        docs.mkdir(parents=True)
        sha="a"*64
        (docs/("v212_installed_"+sha[:20]+".json")).write_text("{}")
        profile=docs/("v113_profile_"+sha[:20]+".json")
        profile.write_text("{}")
        physical={"selected_oil_item_ids_by_hand":{"main_hand":243734},
                  "oil_by_hand":{"main_hand":{
                     "physical_item_id":243734,
                     "simc_input_token":"main_hand:thalassian_phoenix_oil_2"}}}
        doc={"manifest_sha256":sha,"game_build":build,
             "target_ilevel":334,"official_O_physical_source":physical}
        proof=dict(doc)
        with (mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value={"environment_result":{}}),
              mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment",
                                return_value=True) as verifier,
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(proof,{})) as finder):
            result=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(result.status_code,200,result.text)
        choices=result.json()
        self.assertEqual(choices["status"],"VERIFIED_INSTALLED_OIL_LOADOUTS")
        self.assertEqual(len(choices["items"]),1)
        self.assertEqual(choices["items"][0]["selected_oil_item_ids_by_hand"],
                         {"main_hand":243734})
        self.assertEqual(choices["items"][0]["verified_variant_count"],1)
        self.assertEqual(set(choices["items"][0]["oil_item_names_by_id"]),{"243734"})
        self.assertTrue(choices["items"][0]["oil_item_names_by_id"]["243734"])
        self.assertFalse(choices["items"][0]["ordinary_four_gem_profile"],
                         "Missing profile gem proof cannot auto-bind G/J/F/O")
        self.assertIsNone(choices["items"][0]["verified_flask_item_id"])
        verifier.assert_not_called()
        finder.assert_called_once_with(
            self.app.state.jobs.root,334,expected_game_build=build,
            expected_installed_manifest_sha256=sha,
            exact_catalog_documents=True)
        # No source verification, no list. Never turn a raw ID into an option.
        proof["manifest_sha256"]="b"*64
        with (mock.patch.object(web.environment_manifest,"read_json",
                                return_value=(doc,"sha")),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment",
                                return_value=True),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                return_value=(proof,{}))):
            rejected=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(rejected.json()["items"],[])
        profile.unlink()
        self.assertEqual(self.client.get(
            "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
            headers=self.headers).json()["items"],[])

    def test_v469_exact_oil_and_two_flasks_selects_only_matching_v212(self):
        """One O map can own two F variants; never pick whichever was newest."""
        build="12.1.5.70783"
        ids={"main_hand":243734}
        directory=(self.app.state.jobs.root/"_fresh_season_sources"/
                   ("wago_"+build)/"fresh_source")
        directory.mkdir(parents=True)
        installed={}
        for suffix,flask_id in (("a",241326),("b",241327)):
            digest=suffix*64
            (directory/("v212_installed_"+digest[:20]+".json")).write_text("{}")
            (directory/("v113_profile_"+digest[:20]+".json")).write_text(
                json.dumps({"environment_result":{}}))
            installed[digest[:20]]={
                "manifest_sha256":digest,"game_build":build,
                "target_ilevel":334,
                "official_O_physical_source":{
                    "selected_oil_item_ids_by_hand":dict(ids)},
                "official_F_physical_source":{"physical_item_id":flask_id}}
        checked=[]
        def read_installed(path,*_args):
            digest=pathlib.Path(path).stem.split("_")[-1]
            return installed[digest],"mock original bytes"
        def exact_finder(root,ilevel,*,expected_game_build,
                         selected_oil_item_ids_by_hand,
                         expected_installed_manifest_sha256=None):
            self.assertEqual(root,self.app.state.jobs.root)
            self.assertEqual((ilevel,expected_game_build),(334,build))
            self.assertEqual(selected_oil_item_ids_by_hand,ids)
            # No first-match same-oil lookup may bypass the selected F.
            self.assertIsNotNone(expected_installed_manifest_sha256)
            checked.append(expected_installed_manifest_sha256)
            return {"installed_manifest_sha256":
                    expected_installed_manifest_sha256}
        jobs=self.app.state.jobs
        selection={"target_ilevel":334,"explicit_build":build,
                   "selected_oil_hands":["main_hand"],
                   "selected_oil_item_ids_by_hand":ids}
        with (mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=read_installed),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=exact_finder),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                                return_value={"status":"EXACT_USER_PROFILE"}) as restore,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            result=jobs.load_fresh_profile_for_user(
                **selection,selected_flask_item_id=241327)
            self.assertEqual(result["status"],"EXACT_USER_PROFILE")
            restore.assert_called_once_with(
                target_ilevel=334,game_build=build,
                selected_oil_item_ids_by_hand=ids,
                expected_installed_manifest_sha256="b"*64,
                required_gem_layout=None,
                _verified_install={"installed_manifest_sha256":"b"*64},
                _candidate_snapshot=mock.ANY)
            self.assertEqual(checked,["b"*64])
            restore.reset_mock()
            checked.clear()
            with self.assertRaisesRegex(
                    web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                jobs.load_fresh_profile_for_user(**selection)
            restore.assert_not_called()
            self.assertEqual(set(checked),{"a"*64,"b"*64})
            checked.clear()
            with self.assertRaisesRegex(
                    web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                jobs.load_fresh_profile_for_user(
                    **selection,selected_flask_item_id=999999)
            restore.assert_not_called()
            self.assertEqual(checked,[])

    def test_v472_no_oil_unqualified_request_never_picks_newest_fj(self):
        """An API caller omitting F/J may not guess a saved same-O variant."""
        build="12.1.5.70783"
        directory=(self.app.state.jobs.root/"_fresh_season_sources"/
                   ("wago_"+build)/"fresh_source")
        directory.mkdir(parents=True)
        originals={}
        for suffix,flask_id in (("a",241326),("b",241327)):
            digest=suffix*64
            (directory/("v212_installed_"+digest[:20]+".json")).write_text("{}")
            (directory/("v113_profile_"+digest[:20]+".json")).write_text(
                json.dumps({"environment_result":{}}))
            originals[digest[:20]]={
                "manifest_sha256":digest,"game_build":build,
                "target_ilevel":334,
                "official_O_physical_source":None,
                "official_F_physical_source":{"physical_item_id":flask_id}}
        inspected=[]
        def original_read(path,*_args):
            digest=pathlib.Path(path).stem.split("_")[-1]
            return originals[digest],"mock original bytes"
        def exact_source(root,ilevel,*,expected_game_build,
                         selected_oil_item_ids_by_hand=None,
                         expected_installed_manifest_sha256=None,
                         **kwargs):
            self.assertEqual((ilevel,expected_game_build),(334,build))
            self.assertEqual(selected_oil_item_ids_by_hand,{})
            # A physical O=0 map alone cannot choose a unique F/J source.
            self.assertIsNotNone(expected_installed_manifest_sha256)
            inspected.append(expected_installed_manifest_sha256)
            return {"installed_manifest_sha256":
                    expected_installed_manifest_sha256}
        jobs=self.app.state.jobs
        with (mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=original_read),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=exact_source),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                                return_value={"status":"ONE_EXACT_SOURCE"}) as restore,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            with self.assertRaisesRegex(
                    web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                jobs.load_fresh_profile_for_user(
                    334,build,selected_oil_hands=[])
            restore.assert_not_called()
            self.assertEqual(set(inspected),{"a"*64,"b"*64})
            inspected.clear()
            chosen=jobs.load_fresh_profile_for_user(
                334,build,selected_oil_hands=[],
                selected_flask_item_id=241327)
            self.assertEqual(chosen["status"],"ONE_EXACT_SOURCE")
            restore.assert_called_once_with(
                target_ilevel=334,game_build=build,
                selected_oil_item_ids_by_hand={},
                expected_installed_manifest_sha256="b"*64,
                required_gem_layout=None,
                _verified_install={"installed_manifest_sha256":"b"*64},
                _candidate_snapshot=mock.ANY)
            self.assertEqual(inspected,["b"*64])
        # One uniquely verified O=0 installation remains usable by default.
        (directory/("v212_installed_"+("a"*20)+".json")).unlink()
        (directory/("v113_profile_"+("a"*20)+".json")).unlink()
        inspected.clear()
        with (mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=original_read),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=exact_source),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                                return_value={"status":"ONE_EXACT_SOURCE"}) as restore,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            self.assertEqual(jobs.load_fresh_profile_for_user(
                334,build,selected_oil_hands=[])["status"],
                "ONE_EXACT_SOURCE")
            restore.assert_called_once()
            self.assertEqual(inspected,["b"*64])

    def test_v478_exact_gear_install_sha_selects_fj_variant_without_guess(self):
        """Two same build/ilvl/O installs: UI v212 SHA pins the exact variant."""
        jobs=self.app.state.jobs
        build="12.1.5.70783"
        directory=jobs.root/"_fresh_season_sources"/(
            "wago_"+build)/"fresh_source"
        directory.mkdir(parents=True)
        docs={}
        for label,flask_id in (("a",241326),("b",241327)):
            sha=label*64
            (directory/("v212_installed_"+sha[:20]+".json")).write_text("{}")
            (directory/("v113_profile_"+sha[:20]+".json")).write_text(
                json.dumps({"environment_result":{}}))
            docs[sha[:20]]={
                "manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                "official_O_physical_source":None,
                "official_F_physical_source":{"physical_item_id":flask_id}}
        verified=[]
        def read_exact(path,*_args):
            return docs[pathlib.Path(path).stem.split("_")[-1]],"source bytes"
        def source(root,ilevel,*,expected_game_build,
                   selected_oil_item_ids_by_hand=None,
                   expected_installed_manifest_sha256=None,**_kwargs):
            self.assertEqual((ilevel,expected_game_build),(334,build))
            self.assertEqual(selected_oil_item_ids_by_hand,{})
            verified.append(expected_installed_manifest_sha256)
            return {"installed_manifest_sha256":expected_installed_manifest_sha256}
        with (mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=read_exact),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=source),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                                return_value={"status":"EXACT_RESTORED"}) as restore,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            result=jobs.load_fresh_profile_for_user(
                334,build,selected_oil_hands=[],selected_flask_item_id=241327,
                expected_installed_manifest_sha256="b"*64)
            self.assertEqual(result["status"],"EXACT_RESTORED")
            self.assertEqual(verified,["b"*64])
            self.assertEqual(restore.call_args.kwargs[
                "expected_installed_manifest_sha256"],"b"*64)
            verified.clear()
            with self.assertRaisesRegex(
                    web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                jobs.load_fresh_profile_for_user(
                    334,build,selected_oil_hands=[],
                    selected_flask_item_id=241327,
                    expected_installed_manifest_sha256="a"*64)
            self.assertEqual(verified,[],
                "wrong installed F must fail before any v217/Native lookup")
            self.assertEqual(restore.call_count,1)

    def test_v892_unqualified_variant_lookup_stops_after_proven_ambiguity(self):
        jobs=self.app.state.jobs
        build="12.2.0.99999"
        docs=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        for letter in ("a","b","c"):
            sha=letter*64
            (docs/("v212_installed_"+sha[:20]+".json")).write_text(json.dumps({
                "manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                "official_O_physical_source":None}),encoding="utf8")
            (docs/("v113_profile_"+sha[:20]+".json")).write_text(
                '{"environment_result":{}}',encoding="utf8")
        with (mock.patch.object(web.environment_manifest,"verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,"find_verified_installed_season_environment",
                  return_value={"installed_manifest_sha256":"a"*64}) as finder,
              mock.patch.object(jobs,"restore_verified_fresh_profile") as restore):
            with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                jobs.load_fresh_profile_for_user(334,build,selected_oil_hands=[])
            self.assertEqual(finder.call_count,2)
            restore.assert_not_called()

    def test_v892_exact_install_restore_reuses_one_verified_scope_per_request(self):
        # Real v216 finder and v217 file seals. Stub semantic document
        # validators for the small synthetic source, not real season admission.
        with tempfile.TemporaryDirectory() as td:
            jobs=web.LocalJobs(pathlib.Path(td))
            build="12.2.0.99999"
            sha="a"*64
            stage_sha="b"*64
            root=jobs.root/"_fresh_season_sources"/("wago_"+build)
            root.mkdir(parents=True)
            docs=root/"fresh_source"
            docs.mkdir()
            catalog=docs/"v213_candidate_catalog.json"
            catalog.write_text(json.dumps({"manifest_sha256":"c"*64,
                "game_build":build,"simc_revision":"d"*40}),encoding="utf8")
            raw_sha=web.stage_engine.digest(catalog.read_bytes())
            staged={"manifest_sha256":stage_sha,"source_catalog_artifact_sha256":raw_sha,
                "target_ilevel":334,"original_v216_preflight_sha256":"e"*64}
            doc={"manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                "simc_revision":"d"*40,"source_catalog_artifact_sha256":raw_sha,
                "source_catalog_manifest_sha256":"c"*64,
                "staged_source_environment_sha256":stage_sha,
                "trusted_budget_evidence_sha256":"f"*64,
                "original_v196_prepared_options_sha256":"1"*64,
                "official_G":2850,"official_J":92,"official_F":165,"official_O":0,
                "official_B":3107,"official_T":3107,"published_verified_options":[],
                "published_verified_option_count":0,"official_O_physical_source":None,
                # Historical ordinary layouts may omit the optional special ID.
                "official_J_physical_socket_source":{"socket_total":4,
                    "ordinary_gem_ids":[11,12,13,14],
                    "source_socket_bonus_by_slot":{}},
                "official_F_physical_source":{"physical_item_id":241326}}
            def seal(stage_id,version,inputs,outputs,payload):
                name=next(iter(outputs.values()))
                data=(web.stage_engine.canonical(payload)+"\n").encode("utf8")
                return web.stage_engine.execute_stage(root=root,stage_id=stage_id,
                    stage_version=version,inputs=inputs,outputs=outputs,
                    execute=lambda:(root/name).write_bytes(data))
            seal("fresh-v212-environment-"+stage_sha[:20],
                 "v212-fresh-source-environment-1",
                 {"manifest_sha256":stage_sha,"v216_preflight_sha256":"e"*64},
                 {"environment":"fresh_source/v212_environment_"+stage_sha[:20]+".json"},staged)
            install_rel="fresh_source/v212_installed_"+sha[:20]+".json"
            seal("fresh-v212-installed-"+sha[:20],"v212-fresh-installed-environment-1",
                 {"manifest_sha256":sha,"source_stage_sha256":stage_sha,
                  "trusted_budget_evidence_sha256":"f"*64,"policy_A_prepared_sha256":"1"*64},
                 {"environment":install_rel},doc)
            keys=("status","source_catalog_path","stage_root","simc_revision",
                  "v191_original_gear_tier_source_paths","v098_source_only_profile_inputs_unadmitted",
                  "physical_gem_layout_unadmitted","physical_gem_J_arithmetic_unadmitted",
                  "selected_v221_gem_item_relation_unadmitted","preflight_sha256",
                  "verified_environment_install")
            compilation=dict.fromkeys(keys)
            compilation.update(source_catalog_path=str(catalog),stage_root=str(root),
                simc_revision="d"*40,verified_environment_install={"environment_ready":True,
                    "stage_output_path":str(root/install_rel),"manifest_sha256":sha},
                physical_gem_layout_unadmitted={"schema":"v271_user_socket_gem_layout_stage_v1",
                    "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                    "socket_total":4,"special_gem_id":None,"ordinary_gem_ids":[11,12,13,14]})
            original={"normal_build_entry":True,"zero_history_build":{"environment_ready":True},
                "source_compilation":compilation}
            payload={"schema":"v113_verified_v212_profile_source_snapshot_v1",
                "installed_manifest_sha256":sha,"source_catalog_artifact_sha256":raw_sha,
                "environment_result":original}
            profile_rel="fresh_source/v113_profile_"+sha[:20]+".json"
            raw=(web.stage_engine.canonical(payload)+"\n").encode("utf8")
            seal("fresh-v113-profile-"+sha[:20],"v113-fresh-v212-profile-snapshot-1",
                 {"installed_manifest_sha256":sha,"source_catalog_artifact_sha256":raw_sha,
                  "snapshot_sha256":web.stage_engine.digest(raw)}, {"snapshot":profile_rel},payload)
            # A second sealed installation has an explicit different J
            # layout. The synthetic semantic validators below are stubbed;
            # the real lookup and stage byte verification are exercised.
            other_sha="9"*64
            other={**doc,"manifest_sha256":other_sha,
                   "official_J_physical_socket_source":{
                       "socket_total":5,"special_gem_id":None}}
            seal("fresh-v212-installed-"+other_sha[:20],
                 "v212-fresh-installed-environment-1",
                 {"manifest_sha256":other_sha,"source_stage_sha256":stage_sha,
                  "trusted_budget_evidence_sha256":"f"*64,"policy_A_prepared_sha256":"1"*64},
                 {"environment":"fresh_source/v212_installed_"+other_sha[:20]+".json"},other)
            args=dict(target_ilevel=334,explicit_build=build,selected_oil_hands=[],
                selected_flask_item_id=241326,expected_installed_manifest_sha256=sha,
                required_gem_layout={"socket_total":4,"special_gem_id":None})
            files={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with (mock.patch.object(web.environment_manifest,"verify_fresh_installed_environment") as installed_verify,
                  mock.patch.object(web.environment_manifest,"read_json",
                      wraps=web.environment_manifest.read_json) as read_json,
                  mock.patch.object(web.environment_manifest,"verify_fresh_source_environment"),
                  mock.patch.object(web.source_to_catalog,"verify_catalog"),
                  mock.patch.object(web.environment_build,"find_verified_installed_season_environment",
                      wraps=web.environment_build.find_verified_installed_season_environment) as finder,
                  mock.patch.object(web.stage_engine,"verify_stage",wraps=web.stage_engine.verify_stage) as verify,
                  mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
                # Candidate selection and restore share one parsed snapshot.
                # v217 still streams the actual file to verify its hash.
                snapshot_path=root/profile_rel
                real_read=pathlib.Path.read_bytes
                full_reads=[]
                def count_read(path):
                    if path==snapshot_path:full_reads.append(path)
                    return real_read(path)
                with (mock.patch.object(pathlib.Path,"read_bytes",count_read),
                      mock.patch.object(web.json,"loads",wraps=web.json.loads) as decode):
                    first=jobs.load_fresh_profile_for_user(**args)
                self.assertEqual(len(full_reads),1)
                self.assertEqual(sum(call.args[0] in (raw,raw.decode("utf8"))
                                     for call in decode.call_args_list if call.args),1)
                self.assertEqual(finder.call_count,1)
                self.assertEqual(verify.call_count,3)
                self.assertEqual(installed_verify.call_count,3)
                self.assertEqual(sum(pathlib.Path(x.args[0])==root/install_rel
                                     for x in read_json.call_args_list),3)
                # A changed installation between snapshot validation and
                # remember still fails on actual raw bytes, with no second
                # semantic parse. The published in-memory selection survives.
                saved_install=(root/install_rel).read_bytes()
                snapshot_reader=jobs._read_verified_fresh_profile_snapshot
                def drift_after_snapshot(document,**kwargs):
                    observed=snapshot_reader(document,**kwargs)
                    (root/install_rel).write_bytes(saved_install+b" ")
                    return observed
                with mock.patch.object(jobs,"_read_verified_fresh_profile_snapshot",
                                       side_effect=drift_after_snapshot):
                    with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                                               "WEB_FRESH_PROFILE_INSTALLED_DOCUMENT_DRIFT"):
                        jobs.load_fresh_profile_for_user(**args)
                self.assertIs(jobs._verified_fresh_profile_result,first)
                (root/install_rel).write_bytes(saved_install)
                # Change the selected snapshot after candidate read/parse,
                # but before authoritative restoration. Cached candidate
                # bytes must NEVER authorize the changed on-disk artifact.
                def drift_after_candidate(*a,**kw):
                    result=original_finder(*a,**kw)
                    snapshot_path.write_bytes(raw+b" ")
                    return result
                # The outer finder is a wrapping mock; call its underlying
                # real function to avoid recursively calling this side effect.
                original_finder=finder._mock_wraps
                with mock.patch.object(web.environment_build,
                        "find_verified_installed_season_environment",
                        side_effect=drift_after_candidate):
                    with self.assertRaisesRegex(web.stage_engine.StageExecutionBlocked,
                                               "STAGE_OUTPUT_HASH_MISMATCH"):
                        jobs.load_fresh_profile_for_user(**args)
                self.assertIs(jobs._verified_fresh_profile_result,first)
                snapshot_path.write_bytes(raw)
                self.assertEqual(first["verified_target_ilevel"],334)
                self.assertEqual(first["source_compilation"]["verified_environment_install"]["manifest_sha256"],sha)
                # Ordinary season preparation uses the same authenticated
                # result exactly once; the unrelated five-socket install
                # must not trigger full stage validation or a source build.
                finder.reset_mock(); verify.reset_mock()
                with (mock.patch.object(web.environment_build,
                        "refresh_existing_embellishments",return_value={}),
                      mock.patch.object(jobs,"_with_verified_ko_localization",
                        side_effect=lambda _b,_l,result,**kw:result),
                      mock.patch.object(web.environment_build,"build_environment",
                        side_effect=AssertionError("NO_REBUILD")) as builder):
                    report=jobs.build_season_environment(build,334,
                        auto_initial_core_build=True)
                    self.assertTrue(report["web_environment_scope"]["environment_ready"])
                    self.assertEqual(report["installed_manifest_sha256"],sha)
                    self.assertEqual(finder.call_count,1)
                    self.assertEqual(verify.call_count,3)
                    self.assertEqual(report["network_calls"],0)
                    self.assertEqual(report["native_calls"],0)
                    builder.assert_not_called()
                finder.reset_mock(); verify.reset_mock()
                self.assertEqual(jobs.load_fresh_profile_for_user(**args),first)
                self.assertEqual(finder.call_count,1)
                self.assertEqual(verify.call_count,3)
                finder.reset_mock()
                with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                    jobs.load_fresh_profile_for_user(**dict(args,selected_flask_item_id=999999))
                finder.assert_not_called()
                self.assertEqual({p:p.read_bytes() for p in root.rglob("*") if p.is_file()},files)
                altered={**payload,"environment_result":{**original,"untrusted":True}}
                # Keep the altered fixture in canonical LF form so that
                # the receipt check (not platform newline conversion) rejects it.
                (root/profile_rel).write_bytes(
                    (web.stage_engine.canonical(altered)+"\n").encode("utf8"))
                finder.reset_mock()
                with self.assertRaises(web.stage_engine.StageExecutionBlocked):
                    jobs.load_fresh_profile_for_user(**args)
                self.assertEqual(finder.call_count,1)
                # A sealed snapshot with noncanonical raw bytes must still
                # fail at the original content check, on every platform.
                (root/profile_rel).write_bytes(raw.replace(b"\n",b"\r\n"))
                finder.reset_mock()
                with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_FRESH_PROFILE_SNAPSHOT_CONTENT_INVALID"):
                    jobs.load_fresh_profile_for_user(**args)
                self.assertEqual(finder.call_count,1)
                (root/profile_rel).write_bytes(raw)
                # Within ONE selected Start the validated source can be
                # passed forward, without a second catalogue search.
                controls=sessions.standard_controls(("mage","frost"))
                controls["special_items"]=[{"slot":"head","item_id":290111,"options":{}}]
                controls["oil_hands"]=[]
                params=web.UserRequest(controls=controls,binary=str(self.binary),
                    revision="d"*40,current_season_product=True,
                    installed_season_game_build=build,installed_manifest_sha256=sha,
                    user_socket_total=4,selected_flask_item_id=241326)
                user,params=jobs._effective_user(params)
                proof={"scope":jobs._selected_preparation_scope(params,user)}
                finder.reset_mock();verify.reset_mock()
                _,fresh=jobs._catalog_for_selected_special_L(user,params,
                    with_environment=True,_reuse_proof=proof)
                finder.assert_called_once()
                self.assertEqual(verify.call_count,3)
                next_params=params.model_copy(update={"static_cache":"new-snapshot.json"})
                self.assertIs(jobs._reuse_selected_preparation(proof,next_params,user),fresh)
                self.assertEqual(verify.call_count,4)
                finder.assert_called_once()
                with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_SELECTED_PREPARATION_SOURCE_DRIFT"):
                    jobs._reuse_selected_preparation(proof,next_params.model_copy(
                        update={"selected_flask_item_id":999999}),user)
                (root/install_rel).write_bytes(saved_install+b" ")
                with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_SELECTED_PREPARATION_SOURCE_DRIFT"):
                    jobs._reuse_selected_preparation(proof,next_params,user)
                (root/install_rel).write_bytes(saved_install)
                snapshot_path.write_bytes(raw+b" ")
                with self.assertRaises(web.stage_engine.StageExecutionBlocked):
                    jobs._reuse_selected_preparation(proof,next_params,user)
                snapshot_path.write_bytes(raw)
                # A new request must reject a now-invalid original receipt.
                installed_receipt=root/".stage_receipts"/("fresh-v212-installed-"+sha[:20]+".json")
                installed_receipt.write_text("{}",encoding="utf8")
                finder.reset_mock()
                with self.assertRaisesRegex(web.environment_manifest.EnvironmentBlocked,
                    "WEB_USER_VARIANT_NOT_INSTALLED_OR_AMBIGUOUS"):
                    jobs.load_fresh_profile_for_user(**args)
                self.assertEqual(finder.call_count,1)

    def test_m3_explicit_flask_install_does_not_read_previous_season_memory(self):
        """Pinned v212 F/J/O wins over a vanished older in-memory flask file."""
        jobs=self.app.state.jobs
        build="12.2.0.99999"
        digest="b"*64
        jobs._verified_fresh_profile_result={
            "verified_target_ilevel":334,
            "verified_oil_item_ids_by_hand":{},
            "source_compilation":{"verified_environment_install":{
                "stage_output_path":str(self.root/"vanished_old_build_v212.json")}}}
        jobs._current_fresh_game_build="12.1.5.70783"
        payload={**self.payload,"current_season_product":True,
                 "installed_season_game_build":build,
                 "installed_manifest_sha256":digest,
                 "selected_flask_item_id":241327,"user_socket_total":4}
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",
                                return_value=None) as lookup,
              mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=AssertionError(
                                    "STALE_OLD_SEASON_F_READ_FORBIDDEN")) as read_old,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE")),
              mock.patch.object(web.sessions,"store_session",
                                side_effect=AssertionError("NO_SESSION"))):
            for route,request in (
                    ("/api/v1/sessions/plan",payload),
                    ("/api/v1/longrun/prepare",
                     {**payload,"max_native_calls":12})):
                response=self.post(route,request)
                self.assertEqual(response.status_code,422,response.text)
                # The exact new SHA is unavailable in this test. It must
                # fail on the NEW selector, never on the vanished old F.
                self.assertEqual(response.json()["detail"]["code"],
                    "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL")
            self.assertEqual(lookup.call_count,2)
            for call in lookup.call_args_list:
                self.assertEqual(call.args,(334,build))
                self.assertEqual(call.kwargs["selected_flask_item_id"],241327)
                self.assertEqual(call.kwargs["expected_installed_manifest_sha256"],
                                 digest)
                self.assertEqual(call.kwargs["required_gem_layout"],
                                 {"socket_total":4,"special_gem_id":None})
            read_old.assert_not_called()
        self.assertFalse(any(x.is_dir() and len(x.name)==20
                             for x in jobs.root.glob("*") if jobs.root.is_dir()))

    def test_v478_web_plan_longrun_forward_exact_source_sha(self):
        """Plan and longrun share the real exact-source selector, no Native."""
        build="12.1.5.70783"
        digest="b"*64
        payload={**self.payload,"current_season_product":True,
                 "installed_season_game_build":build,
                 "installed_manifest_sha256":digest}
        jobs=self.app.state.jobs
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",
                                return_value=None) as lookup,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            for route,request in (
                    ("/api/v1/sessions/plan",payload),
                    ("/api/v1/longrun/prepare",
                     {**payload,"max_native_calls":12})):
                response=self.post(route,request)
                self.assertEqual(response.status_code,422,response.text)
                self.assertEqual(response.json()["detail"]["code"],
                                 "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
            for call in lookup.call_args_list:
                self.assertEqual(call.kwargs[
                    "expected_installed_manifest_sha256"],digest)
            self.assertEqual(lookup.call_count,2)
        for malformed in ("bad","A"*64):
            response=self.post("/api/v1/sessions/plan",{
                **payload,"installed_manifest_sha256":malformed})
            self.assertEqual(response.status_code,422,response.text)
        no_build=self.post("/api/v1/sessions/plan",{
            **payload,"installed_season_game_build":None})
        self.assertEqual(no_build.status_code,422,no_build.text)
        self.assertEqual(no_build.json()["detail"]["code"],
                         "WEB_INSTALLED_SHA_REQUIRES_EXACT_SEASON_BUILD")

    def test_v465_same_build_same_oils_distinct_verified_flasks_visible(self):
        """Each F variant must verify its own v212 SHA, not the newest oil match."""
        build="12.1.5.70783"
        directory=(self.app.state.jobs.root/"_fresh_season_sources"/
                   ("wago_"+build)/"fresh_source")
        directory.mkdir(parents=True)
        manifests={}
        for digest,flask_id in (("a"*64,241326),("b"*64,241327)):
            (directory/("v212_installed_"+digest[:20]+".json")).write_text("{}")
            (directory/("v113_profile_"+digest[:20]+".json")).write_text("{}")
            manifests[digest[:20]]={
                "manifest_sha256":digest,"game_build":build,
                "target_ilevel":334,
                "official_O_physical_source":{
                    "selected_oil_item_ids_by_hand":{"main_hand":243734},
                    "oil_by_hand":{"main_hand":{
                        "physical_item_id":243734,
                        "simc_input_token":"main_hand:thalassian_phoenix_oil_2"}}},
                "official_F_physical_source":{
                    "physical_item_id":flask_id,
                    "simc_input_token":"flask_example_3",
                    "crafting_quality":3,"F_rating":165}}
        calls=[]
        def installed_read(path,*args):
            digest=pathlib.Path(path).stem.split("_")[-1]
            return manifests[digest],"source sha"
        def exact_find(root,target_ilevel,*,expected_game_build,
                       exact_catalog_documents=False,
                       expected_installed_manifest_sha256=None):
            calls.append(expected_installed_manifest_sha256)
            if expected_installed_manifest_sha256 is None:
                return None  # The previous ambiguous same-oil search fails.
            self.assertTrue(exact_catalog_documents)
            return manifests[expected_installed_manifest_sha256[:20]],{}
        with (mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value={"environment_result":{}}),
              mock.patch.object(web.environment_manifest,"read_json",
                                side_effect=installed_read),
              mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                                "find_verified_installed_season_environment",
                                side_effect=exact_find),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            res=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(res.status_code,200,res.text)
        data=res.json()
        self.assertEqual([v["physical_item_id"]
                          for v in data["verified_flasks"]],[241326,241327])
        self.assertEqual(len(data["items"]),1,  # same oil hand is one choice
                         data["items"])
        self.assertEqual(data["items"][0]["verified_variant_count"],2,
                         "Distinct F/J installs cannot use the newest oil SHA")
        variants=data["items"][0]["verified_variants"]
        self.assertEqual({(v["installed_manifest_sha256"],
                           v["verified_flask_item_id"],
                           v["reference_G_track"]) for v in variants},
                         {("a"*64,241326,"general"),
                          ("b"*64,241327,"general")})
        self.assertTrue(all(not v["ordinary_four_gem_profile"]
                            for v in variants))
        self.assertEqual(set(calls),{"a"*64,"b"*64})
        self.assertEqual(len(calls),2)
        self.assertEqual(data["native_calls"],0)
        self.assertEqual(data["network_calls"],0)

    def test_v466_more_than_sixty_four_installs_do_not_hide_verified_choices(self):
        """All 70 local F/O variants remain visible; zero Native/network."""
        build="12.1.5.70783"
        docs=(self.app.state.jobs.root/"_fresh_season_sources"/
              ("wago_"+build)/"fresh_source")
        docs.mkdir(parents=True)
        installed={}
        for index in range(70):
            digest=f"{index+1:020x}"+"f"*44
            oil_id=243734+index
            flask_id=241326+index
            path=docs/("v212_installed_"+digest[:20]+".json")
            path.write_text("{}",encoding="utf8")
            (docs/("v113_profile_"+digest[:20]+".json")).write_text(
                "{}",encoding="utf8")
            installed[path.name]={
                "manifest_sha256":digest,"game_build":build,
                "target_ilevel":334,
                "official_O_physical_source":{
                    "selected_oil_item_ids_by_hand":{"main_hand":oil_id},
                    "oil_by_hand":{"main_hand":{
                        "physical_item_id":oil_id,
                        "simc_input_token":"main_hand:synthetic_test_oil"}}},
                "official_F_physical_source":{
                    "physical_item_id":flask_id,
                    "simc_input_token":"synthetic_test_flask",
                    "crafting_quality":3,"F_rating":165}}
        observed=[]
        def read_receipt(path,*_args):
            return installed[pathlib.Path(path).name],"synthetic raw sha"
        def verify_exact(root,level,*,expected_game_build,
                         exact_catalog_documents=False,
                         expected_installed_manifest_sha256=None):
            self.assertEqual(root,self.app.state.jobs.root)
            self.assertEqual(level,334)
            self.assertEqual(expected_game_build,build)
            digest=expected_installed_manifest_sha256
            self.assertIsNotNone(digest)
            row=installed["v212_installed_"+digest[:20]+".json"]
            self.assertTrue(exact_catalog_documents)
            observed.append(digest)
            return row,{}
        with (mock.patch.object(web,"_verified_saved_profile_snapshot",
                                return_value={"environment_result":{}}),
              mock.patch.object(web.environment_manifest,"read_json",
                  side_effect=read_receipt),
              mock.patch.object(web.environment_manifest,
                  "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",
                  side_effect=verify_exact),
              mock.patch.object(web.official_ko_env,"read_display",
                  return_value={}),
              mock.patch.object(web.subprocess,"Popen",
                  side_effect=AssertionError("NO_NATIVE"))):
            response=self.client.get(
                "/api/v1/verified-oil-loadouts?ilevel=334&game_build="+build,
                headers=self.headers)
        self.assertEqual(response.status_code,200,response.text)
        result=response.json()
        self.assertEqual(len(result["items"]),70)
        self.assertEqual(len(result["verified_flasks"]),70)
        self.assertEqual(len(set(observed)),70)
        self.assertEqual(
            {entry["selected_oil_item_ids_by_hand"]["main_hand"]
             for entry in result["items"]},
            {243734+i for i in range(70)})
        self.assertEqual(
            {row["physical_item_id"] for row in result["verified_flasks"]},
            {241326+i for i in range(70)})
        self.assertEqual(result["native_calls"],0)
        self.assertEqual(result["network_calls"],0)

    def test_controlled_cold_start_web_real_collector_and_rebuild(self):
        """P3-DS T0: web -> original v216/v161/v217 in a virgin workspace.

        Replace external Wago transport only. Real source compilation,
        budget PENDING and source-stage receipt behaviors remain unmocked.
        """
        import io
        import socket
        from urllib.parse import parse_qs, urlsplit

        build="12.2.0.99999"  # Synthetic identity, NOT live season evidence.
        workspace=self.root/"runs"
        self.assertFalse(workspace.exists())
        calls=[]

        class Response(io.BytesIO):
            status=200
            def __enter__(self):return self
            def __exit__(self,*exc):self.close()

        def fixture_fetch(req,timeout):
            url=urlsplit(req.full_url)
            self.assertEqual(url.hostname,"wago.tools")
            self.assertEqual(parse_qs(url.query)["build"],[build])
            self.assertEqual(parse_qs(url.query)["locale"],["enUS"])
            table=url.path.split("/")[-2]
            self.assertIn(table,web.environment_build.wago_snapshot.TABLES)
            calls.append(table)
            return Response(("ID,Name\n1,"+table+"\n").encode("utf8"))

        # Preserve the real original collector, insert its *documented*
        # internal-only external fixture seam, never a synthetic stage result.
        original=web.environment_build.collect_wago_new_season_source
        def controlled_external_only(**kwargs):
            return original(
                **kwargs,fetch=fixture_fetch,
                credentials={key:"" for key in
                             web.environment_build.discovery_stage.FIELDS})

        # Windows asyncio Proactor uses loopback socketpair() internally.
        # Restrict only non-loopback sockets; do not break TestClient itself.
        original_connect=socket.socket.connect
        def local_only_connect(sock,address):
            if (sock.family in (socket.AF_INET,socket.AF_INET6) and
                (not isinstance(address,tuple) or
                 address[0] not in ("127.0.0.1","::1","localhost"))):
                raise AssertionError("NETWORK_ESCAPE_FORBIDDEN")
            return original_connect(sock,address)
        with (
            mock.patch.object(
                web.environment_build,"collect_wago_new_season_source",
                side_effect=controlled_external_only) as collector,
            mock.patch.object(socket.socket,"connect",new=local_only_connect),
            mock.patch.object(
                self.app.state.jobs,"plan",
                side_effect=AssertionError("DPS_PLAN_FORBIDDEN")),
        ):
            first=self.post("/api/v1/environment/season-build",
                            {"game_build":build,"target_ilevel":334})
            second=self.post("/api/v1/environment/season-build",
                             {"game_build":build,"target_ilevel":334})
            self.assertEqual(collector.call_count,2)

        self.assertEqual(first.status_code,200,first.text)
        self.assertEqual(second.status_code,200,second.text)
        one,two=first.json(),second.json()
        self.assertEqual(len(calls),len(web.environment_build.wago_snapshot.TABLES))
        self.assertEqual(set(calls),set(web.environment_build.wago_snapshot.TABLES))
        self.assertEqual(one["source_stage"]["status"],"EXECUTED_AND_SEALED")
        self.assertEqual(two["source_stage"]["status"],"REUSED_VERIFIED")
        self.assertEqual(one["network_calls_by_stage"],
                         len(web.environment_build.wago_snapshot.TABLES))
        self.assertEqual(two["network_calls_by_stage"],0)
        self.assertEqual(one["snapshot_receipt_path"],
                         two["snapshot_receipt_path"])
        for result in (one,two):
            self.assertTrue(result["normal_build_entry"])
            scope=result["web_environment_scope"]
            self.assertFalse(scope["dps_optimization_started"])
            self.assertFalse(scope["user_character_or_trinkets_required"])
            self.assertFalse(scope["environment_installed"])
            self.assertFalse(scope["environment_ready"])
            self.assertEqual(result["native_calls"],0)
            self.assertTrue(result["zero_history_build"]["requires"])
            self.assertFalse(result["zero_history_build"]["user_session_created"])
        self.assertFalse((workspace/"manifest.json").exists())
        self.assertFalse((workspace/"data").exists())
        self.assertFalse((workspace/"runs").exists())
        stage=workspace/"_fresh_season_sources"/("wago_"+build)
        self.assertTrue((stage/".stage_receipts"/"fresh-wago-db2.json").is_file())
        self.assertEqual(len(list(stage.rglob("*.csv"))),
                         len(web.environment_build.wago_snapshot.TABLES))

    def test_v338_required_db2_missing_mid_fetch_fail_closed_then_recovery(self):
        """Real v161+v217+v216+web path, injected external Wago response only.

        A missing mandatory table never becomes READY, an interrupted RUNNING
        receipt is not cache approval, recovery refetches and seals all tables,
        and a third identical request is a zero-fetch source reuse.
        """
        import io
        import socket
        from urllib.parse import parse_qs, urlsplit
        build="12.2.0.99999"  # fixture-only identity, NOT real season proof
        missing="MapChallengeMode"
        attempts=[]
        fault=[True]
        class Response(io.BytesIO):
            def __init__(self,data,status=200):
                super().__init__(data)
                self.status=status
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        def external(req,timeout):
            url=urlsplit(req.full_url)
            self.assertEqual(url.hostname,"wago.tools")
            self.assertEqual(parse_qs(url.query)["build"],[build])
            table=url.path.split("/")[-2]
            self.assertIn(table,web.environment_build.wago_snapshot.TABLES)
            attempts.append(table)
            if fault[0] and table==missing:
                return Response(b"",503)
            return Response(("ID,Name\n1,"+table+"\n").encode("utf8"))
        original=web.environment_build.collect_wago_new_season_source
        def collector(**kwargs):
            return original(
                **kwargs,fetch=external,
                credentials={name:"" for name in
                             web.environment_build.discovery_stage.FIELDS})
        original_connect=socket.socket.connect
        def block_nonloopback(sock,address):
            if sock.family in (socket.AF_INET,socket.AF_INET6) and (
                not isinstance(address,tuple) or
                address[0] not in ("127.0.0.1","::1","localhost")):
                raise AssertionError("NO_EXTERNAL_NETWORK_IN_NEGATIVE_TEST")
            return original_connect(sock,address)
        with (mock.patch.object(web.environment_build,
                                "collect_wago_new_season_source",
                                side_effect=collector),
              mock.patch.object(socket.socket,"connect",
                                new=block_nonloopback),
              mock.patch.object(self.app.state.jobs,"plan",
                                side_effect=AssertionError("NO_DPS_PLAN"))):
            first=self.post("/api/v1/environment/season-build",
                            {"game_build":build,"target_ilevel":334})
            self.assertEqual(first.status_code,422,first.text)
            self.assertEqual(first.json()["detail"]["code"],
                             "V216_FRESH_WAGO_SOURCE_FETCH_UNAVAILABLE")
            root=self.root/"runs"/"_fresh_season_sources"/("wago_"+build)
            stage=root/".stage_receipts"/"fresh-wago-db2.json"
            self.assertTrue(stage.is_file())
            self.assertEqual(json.loads(stage.read_text())["status"],"RUNNING")
            self.assertFalse((root/"wago"/"receipt.json").exists())
            self.assertEqual(len(attempts),
                             web.environment_build.wago_snapshot.TABLES.index(
                                 missing)+1)
            self.assertFalse(list(root.glob("fresh_source/v212_installed_*.json")))
            self.assertFalse(list(root.glob("fresh_source/v113_profile_*.json")))
            self.assertFalse((self.root/"runs"/"manifest.json").exists())
            fault[0]=False
            before=len(attempts)
            second=self.post("/api/v1/environment/season-build",
                             {"game_build":build,"target_ilevel":334})
            self.assertEqual(second.status_code,200,second.text)
            self.assertEqual(len(attempts)-before,
                             len(web.environment_build.wago_snapshot.TABLES))
            body=second.json()
            self.assertEqual(body["source_stage"]["status"],
                             "EXECUTED_AND_SEALED")
            self.assertFalse(body["environment_ready"])
            self.assertFalse(body["environment_installed"])
            self.assertEqual(body["native_calls"],0)
            self.assertTrue(body["zero_history_build"]["requires"])
            self.assertEqual(json.loads(stage.read_text())["status"],"COMPLETE")
            before=len(attempts)
            third=self.post("/api/v1/environment/season-build",
                            {"game_build":build,"target_ilevel":334})
            self.assertEqual(third.status_code,200,third.text)
            self.assertEqual(third.json()["source_stage"]["status"],
                             "REUSED_VERIFIED")
            self.assertEqual(len(attempts),before)
            self.assertEqual(third.json()["native_calls"],0)
            self.assertFalse(third.json()["environment_ready"])
            self.assertFalse(list(root.glob("fresh_source/v212_installed_*.json")))
            correction=self.post("/api/v1/environment/season-build",
                {"game_build":build,"target_ilevel":334,
                 "refresh_reason":"item_content_change"})
            self.assertEqual(correction.status_code,422,correction.text)
            self.assertEqual(correction.json()["detail"]["code"],
                "SAME_BUILD_CONTENT_CHANGE_EXACT_SOURCE_CORRECTION_REQUIRED")
            self.assertEqual(len(attempts),before)
            self.assertEqual(json.loads(stage.read_text())["status"],"COMPLETE")

    def test_controlled_cold_start_corrupted_source_not_silently_refetched(self):
        """P3-DS T0 tamper: original v217 must reject changed source bytes."""
        import io
        import socket
        from urllib.parse import urlsplit

        build="12.2.0.99999"
        calls=[]

        class Response(io.BytesIO):
            status=200
            def __enter__(self):return self
            def __exit__(self,*exc):self.close()

        def fixture_fetch(req,timeout):
            table=urlsplit(req.full_url).path.split("/")[-2]
            self.assertIn(table,web.environment_build.wago_snapshot.TABLES)
            calls.append(table)
            return Response(("ID,Name\n1,"+table+"\n").encode("utf8"))

        original=web.environment_build.collect_wago_new_season_source
        def controlled_external_only(**kwargs):
            return original(
                **kwargs,fetch=fixture_fetch,
                credentials={key:"" for key in
                             web.environment_build.discovery_stage.FIELDS})

        original_connect=socket.socket.connect
        def local_only_connect(sock,address):
            if (sock.family in (socket.AF_INET,socket.AF_INET6) and
                (not isinstance(address,tuple) or
                 address[0] not in ("127.0.0.1","::1","localhost"))):
                raise AssertionError("NETWORK_ESCAPE_FORBIDDEN")
            return original_connect(sock,address)
        with (
            mock.patch.object(
                web.environment_build,"collect_wago_new_season_source",
                side_effect=controlled_external_only),
            mock.patch.object(socket.socket,"connect",new=local_only_connect),
        ):
            first=self.post("/api/v1/environment/season-build",
                            {"game_build":build,"target_ilevel":334})
            self.assertEqual(first.status_code,200,first.text)
            artifact=(self.root/"runs"/"_fresh_season_sources"/
                      ("wago_"+build)/"wago"/"Item.csv")
            self.assertTrue(artifact.is_file())
            artifact.write_bytes(b"CORRUPTED_SOURCE")
            second=self.post("/api/v1/environment/season-build",
                             {"game_build":build,"target_ilevel":334})

        self.assertEqual(second.status_code,422,second.text)
        self.assertEqual(second.json()["detail"]["code"],
                         "V216_FRESH_WAGO_STAGE_BLOCKED")
        self.assertEqual(len(calls),len(web.environment_build.wago_snapshot.TABLES))
        self.assertEqual(artifact.read_bytes(),b"CORRUPTED_SOURCE")

    def test_v350_user_socket_and_flask_variants_fail_closed_before_session(self):
        """An uninstalled individual layout may not reuse a historical v213 B/T."""
        inputs=(
            ({"user_socket_total":8},"WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL"),
            ({"user_socket_total":5,"user_special_gem_id":240983},
             "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL"),
            ({"user_socket_total":4,"selected_flask_item_id":241326},
             "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL"),
            ({"user_socket_total":4,"user_special_gem_id":240983},
             "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL"),
        )
        with mock.patch.object(web.subprocess,"Popen",
                               side_effect=AssertionError("NATIVE_FORBIDDEN")):
            for choice,expected in inputs:
                reply=self.post("/api/v1/sessions/plan",
                                {**self.payload,"current_season_product":True,
                                 **choice})
                self.assertEqual(reply.status_code,422,reply.text)
                self.assertEqual(reply.json()["detail"]["code"],expected)
        self.assertFalse((self.root/"runs").exists())

    def test_v350_verified_gem_snapshot_exact_socket_special_match(self):
        """A source gem layout is not a universal season-wide J/SimC profile."""
        observed={"source_compilation":{"physical_gem_layout_unadmitted":{
            "schema":"v271_user_socket_gem_layout_stage_v1",
            "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
            "socket_total":8,"special_gem_id":240983,
            "ordinary_gem_ids":[201,202,203,204,201,202,203]}}}
        checker=web._verified_snapshot_gem_layout_matches
        self.assertTrue(checker(observed,special_gem_id=240983,
                                socket_total=8))
        for want in ({"special_gem_id":None,"socket_total":8},
                     {"special_gem_id":240983,"socket_total":7},
                     {"special_gem_id":None,"socket_total":4}):
            self.assertFalse(checker(observed,**want))
        self.assertFalse(checker({},special_gem_id=None,socket_total=4))

    def test_web_season_environment_build_no_dps_inputs_and_no_native(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":334}
        source={"status":"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
                "environment_ready":False,"environment_installed":False,
                "native_calls":0,"source_stage":{"status":"REUSED_VERIFIED"},
                "source_compilation":{"status":"SOURCE_COMPILER_PENDING"},
                "zero_history_build":{"requires":["GJFO_PENDING"],
                                      "environment_ready":False}}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as stage, \
             mock.patch.object(self.app.state.jobs,"plan",
                               side_effect=AssertionError("DPS_PLAN_FORBIDDEN")):
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        result=response.json()
        self.assertEqual(result["status"],source["status"])
        self.assertFalse(result["web_environment_scope"]["environment_ready"])
        self.assertFalse(result["web_environment_scope"]["environment_installed"])
        self.assertFalse(result["web_environment_scope"]["dps_optimization_started"])
        self.assertFalse(result["web_environment_scope"]["user_character_or_trinkets_required"])
        self.assertFalse(result["web_environment_scope"]["local_native_G_requested"])
        self.assertTrue(result["web_environment_scope"]["four_stat_ordinary_source_requested"])
        self.assertTrue(result["web_environment_scope"]["four_stat_ordinary_default_requested"])
        kwargs=stage.call_args.kwargs
        self.assertIsNone(kwargs["user"])
        self.assertIsNone(kwargs["binary"])
        self.assertIsNone(kwargs["session_folder"])
        self.assertIsNone(kwargs["bootstrap_result"])
        self.assertEqual(kwargs["fresh_collection_inputs"],{
            "expected_game_build":"12.2.0.99999",
            "representative_request":{"class":"paladin","spec":"retribution",
                                      "target_ilevel":334},
            "g_probe_character":{"race":"dwarf"},"simc_revision_hint":None,
            "auto_native_F_requested":False,
            "auto_native_O_requested":False,
            "auto_native_G_requested":False,
            "auto_four_stat_source_requested":True,
            "source_selected_gem_roles":{
                "special_gem_id":None,"ordinary_gem_ids":None},
            "source_target_socket_count":4})
        self.assertFalse((self.root/"runs").exists())


    def test_v831_expanded_socket_profile_routes_actual_user_spec(self):
        stub={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
              "environment_installed":False,"native_calls":0}
        for key in (("mage","fire"),("druid","balance"),
                    ("evoker","devastation"),("demonhunter","havoc"),
                    ("warrior","fury")):
            with self.subTest(spec=key),mock.patch.object(
                    web.environment_build,"build_environment",return_value=stub) as build:
                got=self.post("/api/v1/environment/season-build",{
                    "game_build":"12.2.0.99999","target_ilevel":334,
                    "socket_profile_spec":"/".join(key),"source_target_socket_count":5,
                    "existing_special_gem_id":311200,
                    "reference_G_track":"fury_dual_2h" if key==("warrior","fury") else "general"})
                self.assertEqual(got.status_code,200,got.text)
                inputs=build.call_args.kwargs["fresh_collection_inputs"]
                self.assertEqual(inputs["representative_request"],{
                    "class":key[0],"spec":key[1],"target_ilevel":334})
                self.assertEqual(inputs["g_probe_character"]["race"],
                                 web.sessions.source_defaults(key)["race"])
        for extra in ({"socket_profile_spec":"evoker/augmentation"},
                      {"socket_profile_spec":"warrior/fury"},
                      {"socket_profile_spec":"mage/fire","source_target_socket_count":4,
                       "existing_special_gem_id":None}):
            with self.subTest(extra=extra),mock.patch.object(
                    web.environment_build,"build_environment",
                    side_effect=AssertionError("INVALID_SOURCE_MUST_NOT_COLLECT")) as build:
                got=self.post("/api/v1/environment/season-build",{
                    "game_build":"12.2.0.99999","target_ilevel":334,
                    "source_target_socket_count":5,"existing_special_gem_id":311200,
                    **extra})
                self.assertIn(got.status_code,(400,409,422))
                build.assert_not_called()

    def test_v831_scoped_socket_install_cannot_match_other_spec(self):
        snapshot={"verified_socket_profile_spec":"mage/fire",
            "source_compilation":{"physical_gem_layout_unadmitted":{
                "schema":"v271_user_socket_gem_layout_stage_v1",
                "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                "socket_total":5,"special_gem_id":240983,
                "ordinary_gem_ids":[201,202,203,204]}}}
        self.assertTrue(web._verified_snapshot_gem_layout_matches(snapshot,
            special_gem_id=240983,socket_total=5,representative_spec="mage/fire"))
        self.assertFalse(web._verified_snapshot_gem_layout_matches(snapshot,
            special_gem_id=240983,socket_total=5,representative_spec="paladin/retribution"))
        self.assertFalse(web._verified_snapshot_gem_layout_matches(snapshot,
            special_gem_id=240983,socket_total=6,representative_spec="mage/fire"))

    def test_fury_season_build_routes_only_distinct_G_rep_to_v216(self):
        # The 25-spec default remains Ret; explicit Fury auto budget
        # selects the sealed dual-twohand G profile before any Numeric READY.
        source={"status":"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
                "environment_ready":False,"environment_installed":False,
                "native_calls":0,"source_compilation":{},
                "zero_history_build":{"requires":["G_SOURCE_PENDING"],
                                      "environment_ready":False}}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as build:
            got=self.post("/api/v1/environment/season-build",{
                "game_build":"12.2.0.99999","target_ilevel":334,
                "reference_G_track":"fury_dual_2h"})
        self.assertEqual(got.status_code,200,got.text)
        self.assertFalse(got.json()["web_environment_scope"]["environment_ready"])
        self.assertEqual(got.json()["web_environment_scope"]["reference_G_track_requested"],
                         "fury_dual_2h")
        self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
            "representative_request"],{"class":"warrior","spec":"fury",
                                      "target_ilevel":334})
        self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
            "g_probe_character"],{"race":"dwarf"})
        self.assertFalse(build.call_args.kwargs["fresh_collection_inputs"][
            "auto_native_G_requested"])
        self.assertEqual(self.post("/api/v1/environment/season-build",{
            "game_build":"12.2.0.99999","reference_G_track":"fury"}).status_code,422)

    def test_normal_four_gems_refuse_old_special_profile_reuse(self):
        """A matching build/ilevel/O does not prove a matching gem layout."""
        def snapshot(special, count, ids):
            return {"source_compilation":{"physical_gem_layout_unadmitted":{
                "schema":"v271_user_socket_gem_layout_stage_v1",
                "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                "special_gem_id":special,"socket_total":count,
                "ordinary_gem_ids":ids}}}
        good=snapshot(None,4,[101,102,103,104])
        legacy=snapshot(240967,5,[101,102,103,104])
        self.assertTrue(web._verified_snapshot_gem_layout_matches(
            good,special_gem_id=None,socket_total=4))
        self.assertFalse(web._verified_snapshot_gem_layout_matches(
            legacy,special_gem_id=None,socket_total=4))
        self.assertFalse(web._verified_snapshot_gem_layout_matches(
            good,special_gem_id=None,socket_total=6))
        self.assertTrue(web._verified_snapshot_gem_layout_matches(
            legacy,special_gem_id=240967,socket_total=5))
        # The older variant HAS a saved profile; it must not be treated as
        # a four-ordinary default when its authenticated socket layout differs.
        profile=(self.app.state.jobs.root/"_fresh_season_sources"/
                 "wago_12.2.0.99999"/"fresh_source"/
                 ("v113_profile_"+("a"*20)+".json"))
        profile.parent.mkdir(parents=True,exist_ok=True)
        profile.write_text("OLD_SPECIAL_PROFILE",encoding="utf8")
        source={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                "environment_installed":False,"native_calls":0}
        installed={"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
                   "environment_ready":True,"environment_installed":True,
                   "installed_manifest_sha256":"a"*64}
        with mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=installed), mock.patch.object(
                self.app.state.jobs,"restore_verified_fresh_profile",
                return_value=None) as restore, mock.patch.object(
                web.environment_build,"build_environment",
                return_value=source) as original_build:
            response=self.post("/api/v1/environment/season-build",{
                "game_build":"12.2.0.99999","target_ilevel":334})
        self.assertEqual(response.status_code,200,response.text)
        self.assertFalse(response.json()["web_environment_scope"][
            "environment_ready"])
        restore.assert_called_once_with(
            target_ilevel=334,game_build="12.2.0.99999",
            expected_installed_manifest_sha256="a"*64,
            _verified_install=installed,
            required_gem_layout={"special_gem_id":None,"socket_total":4})
        original_build.assert_called_once()

    def test_m1_m2_cached_auto_core_without_binary_reuses_only_matching_verified_profile(self):
        """A verified v212+v113 cache hit needs no SimC binary; miss fails closed."""
        build="12.2.0.99999"
        sha="a"*64
        prior={"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
               "environment_ready":True,"environment_installed":True,
               "installed_manifest_sha256":sha}
        saved={"source_compilation":{"status":"ORIGINAL_VERIFIED_SOURCE_REUSED"}}
        jobs=self.app.state.jobs
        payload={"game_build":build,"target_ilevel":334,
                 "auto_initial_core_build":True,
                 "auto_initial_core_simc_binary":None}
        with (mock.patch.object(web.environment_build,
                   "find_verified_installed_season_environment",
                   return_value=prior) as found,
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                   return_value=saved) as restored,
              mock.patch.object(jobs,"_with_verified_ko_localization",
                   side_effect=lambda _build,_level,report,**kwargs:report),
              mock.patch.object(web.environment_build,"build_environment",
                   side_effect=AssertionError("NO_WAGO_OR_NATIVE")) as builder,
              mock.patch.object(web.subprocess,"Popen",
                   side_effect=AssertionError("NO_NATIVE_WORKER"))):
            response=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(response.status_code,200,response.text)
            body=response.json()
            self.assertEqual(body["installed_manifest_sha256"],sha)
            self.assertTrue(body["verified_v113_profile_source_restored"])
            scope=body["web_environment_scope"]
            self.assertTrue(scope["environment_ready"])
            self.assertTrue(scope["environment_installed"])
            self.assertTrue(scope["reused_verified_installed_season"])
            self.assertTrue(scope["auto_initial_core_native_skipped_existing_ready"])
            self.assertEqual(scope["native_calls"],0)
            self.assertEqual(scope["network_calls"],0)
            found.assert_called_once_with(
                jobs.root,334,expected_game_build=build,
                require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
            restored.assert_called_once_with(
                target_ilevel=334,game_build=build,
                expected_installed_manifest_sha256=sha,_verified_install=prior,
                required_gem_layout={"special_gem_id":None,"socket_total":4})
            builder.assert_not_called()
        with (mock.patch.object(web.environment_build,
                   "find_verified_installed_season_environment",
                   return_value=None),
              mock.patch.object(web.environment_build,"build_environment",
                   side_effect=AssertionError("NO_G_F_NATIVE")) as builder,
              mock.patch.object(web.subprocess,"Popen",
                   side_effect=AssertionError("NO_NATIVE_WORKER"))):
            miss=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(miss.status_code,422,miss.text)
            self.assertEqual(miss.json()["detail"]["code"],
                             "SEASON_INITIAL_CORE_SIMC_BINARY_REQUIRED")
            builder.assert_not_called()
            self.assertFalse((jobs.root/"generated").exists())

    def test_v910_cached_partial_build_retries_only_optional_compiler_source(self):
        build="12.2.0.99999"
        sha="a"*64
        prior={"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
               "environment_ready":True,"environment_installed":True,
               "installed_manifest_sha256":sha,
               "optional_permanent_enchants_status":
                   "OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING"}
        recovered={"status":"PERMANENT_ENCHANT_SOURCE_RECOVERED_POLICY_A_PENDING",
                   "network_calls":4,"native_calls":0,"budget_rebuilt":False,
                   "new_options_registered":0}
        jobs=self.app.state.jobs
        payload={"game_build":build,"target_ilevel":334,
                 "auto_initial_core_build":True,
                 "auto_initial_core_simc_binary":None}
        with (mock.patch.object(web.environment_build,
                   "find_verified_installed_season_environment",return_value=prior),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                   return_value={"source_compilation":{"status":"REUSED"}}),
              mock.patch.object(jobs,"_with_verified_ko_localization",
                   side_effect=lambda _build,_level,report,**kwargs:report),
              mock.patch.object(web.environment_build,"refresh_existing_embellishments",
                   return_value={"network_calls":0,"native_calls":0}),
              mock.patch.object(web.environment_build,"refresh_existing_permanent_enchant_source",
                   return_value=recovered) as retry,
              mock.patch.object(web.environment_build,"build_environment",
                   side_effect=AssertionError("NO_GJFO_REBUILD")) as builder,
              mock.patch.object(web.subprocess,"Popen",
                   side_effect=AssertionError("NO_NATIVE_WORKER"))):
            response=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(response.status_code,200,response.text)
            body=response.json()
            self.assertEqual(body["installed_manifest_sha256"],sha)
            self.assertEqual(body["optional_permanent_enchant_refresh"],recovered)
            self.assertTrue(body["environment_ready"])
            self.assertEqual(body["web_environment_scope"]["native_calls"],0)
            self.assertEqual(body["web_environment_scope"]["network_calls"],4)
            retry.assert_called_once_with(sessions_root=jobs.root,
                game_build=build,target_ilevel=334,installed_manifest_sha256=sha)
            builder.assert_not_called()

    def test_p1_missing_v113_profile_auto_core_repairs_via_original_build(self):
        """Installed v212 budget alone cannot satisfy automatic user setup.

        An explicit auto-core request must re-enter the existing v216 source
        owner to rebuild the missing profile, not claim a runnable cache hit.
        Repeated source requests without auto-core remain budget-only READY.
        No real SimC, network, source collection or worker is used here.
        """
        prior={"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
               "environment_ready":True,"environment_installed":True,
               "installed_manifest_sha256":"a"*64}
        pending={"status":"SOURCE_ONLY_PENDING",
                 "environment_ready":False,"environment_installed":False,
                 "native_calls":0}
        build="12.2.0.99999"
        # No saved v113_profile_<sha>.json for this installed environment.
        with (mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",
                  return_value=prior),
              mock.patch.object(self.app.state.jobs,
                  "restore_verified_fresh_profile",
                  return_value=None) as restore,
              mock.patch.object(web.environment_build,"build_environment",
                  return_value=pending) as rebuild,
              mock.patch.object(web.subprocess,"Popen",
                  side_effect=AssertionError("NO_NATIVE_WORKER"))):
            # Status/source-only request retains its old budget-READY
            # semantics and MUST NOT generate a profile.
            read=self.post("/api/v1/environment/season-build",{
                "game_build":build,"target_ilevel":334})
            self.assertEqual(read.status_code,200,read.text)
            self.assertTrue(read.json()["web_environment_scope"][
                "environment_ready"])
            self.assertFalse(read.json()[
                "verified_v113_profile_source_restored"])
            rebuild.assert_not_called()
            # The normal one-click automatic core path must now re-enter
            # existing v216 rather than return the same unexecutable READY.
            repaired=self.post("/api/v1/environment/season-build",{
                "game_build":build,"target_ilevel":334,
                "auto_initial_core_build":True,
                "auto_initial_core_simc_binary":str(self.binary)})
            self.assertEqual(repaired.status_code,200,repaired.text)
            self.assertFalse(repaired.json()["web_environment_scope"][
                "environment_ready"])
            restore.assert_called()
            rebuild.assert_called_once()
            params=rebuild.call_args.kwargs
            self.assertEqual(params["binary"],self.binary.resolve())
            self.assertTrue(params["fresh_collection_inputs"][
                "auto_native_G_requested"])
            self.assertTrue(params["fresh_collection_inputs"][
                "auto_native_F_requested"])
            self.assertTrue(params["fresh_collection_inputs"][
                "auto_select_observed_F_no_oil"])

    def test_v488_unqualified_web_build_never_picks_latest_FJ_install(self):
        """Cache-only ambiguous F/J variants never pick an install or run Native."""
        jobs=self.app.state.jobs
        with (mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                side_effect=web.environment_build.EnvironmentBuildBlocked(
                  "V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")
                ) as finder,
              mock.patch.object(web.environment_build,"build_environment",
                side_effect=AssertionError("NO_RECOLLECT_OR_NATIVE")) as builder,
              mock.patch.object(web.subprocess,"Popen",
                side_effect=AssertionError("NO_DPS_NATIVE"))):
            response=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783","target_ilevel":334,
                "auto_initial_core_build":True})
        self.assertEqual(response.status_code,422,response.text)
        self.assertIn(
            "V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA",
            response.text)
        finder.assert_called_once_with(
            jobs.root,334,expected_game_build="12.1.5.70783",
            require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
        builder.assert_not_called()

    def test_v932_initial_build_resolves_equivalent_and_different_layouts_only(self):
        jobs=self.app.state.jobs
        build="12.1.5.70961";a,b,c=("a"*64,"b"*64,"c"*64)
        docs=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        originals={}
        layouts={a:4,b:4,c:5}
        for sha in (a,b,c):
            doc={"manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                 "official_F_physical_source":{"physical_item_id":241326},
                 "official_O_physical_source":None}
            originals[sha]=doc
            (docs/("v212_installed_"+sha[:20]+".json")).write_text(json.dumps(doc))
        def exact(root,level,**kw):
            if kw.get("require_unique_unqualified"):
                raise web.environment_build.EnvironmentBuildBlocked(
                    "V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")
            sha=kw["expected_installed_manifest_sha256"]
            if kw.get("exact_catalog_documents"):return originals[sha],{}
            return {"installed_manifest_sha256":sha,"environment_ready":True,
                    "environment_installed":True,"native_calls":0}
        def saved(docs,doc,path):
            sha=doc["manifest_sha256"];count=layouts[sha]
            if count is None:return None
            return {"environment_result":{"source_compilation":{
                "physical_gem_layout_unadmitted":{
                    "schema":"v271_user_socket_gem_layout_stage_v1",
                    "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                    "special_gem_id":None,"socket_total":count,
                    "ordinary_gem_ids":[11,12,13,14]+[11]*(count-4)}}}}
        proof={sha:{"installed":"same","source_stage":"same",
                    "runtime_snapshot":"same","runtime_fields":{"COMPILATION_GEM_LAYOUT":"same"}}
               for sha in (a,b,c)}
        payload={"game_build":build,"target_ilevel":334,"auto_initial_core_build":True}
        with (mock.patch.object(web.environment_build,"find_verified_installed_season_environment",
                  side_effect=exact),
              mock.patch.object(web,"_verified_saved_profile_snapshot",side_effect=saved),
              mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                  side_effect=lambda docs,doc,path,**kw:proof[doc["manifest_sha256"]]) as compare,
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                  return_value={"source_compilation":{}}) as restore,
              mock.patch.object(web.environment_build,"refresh_existing_embellishments",return_value={}),
              mock.patch.object(jobs,"_with_verified_ko_localization",
                  side_effect=lambda _b,_l,result,**kw:result),
              mock.patch.object(web.environment_build,"build_environment",
                  side_effect=AssertionError("NO_REBUILD")) as builder):
            result=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()["installed_manifest_sha256"],a)
            self.assertEqual(result.json()["automatic_installed_layout_resolution"]["status"],
                             "EQUIVALENT_RUNTIME_INPUTS")
            self.assertEqual(compare.call_count,2)
            # The already decoded profiles, not just paths, are handed to
            # the equivalence proof exactly once per matching layout.
            self.assertEqual({c.args[1]["manifest_sha256"]
                              for c in compare.call_args_list},{a,b})
            for call in compare.call_args_list:
                self.assertEqual(call.kwargs["verified_profile"]["environment_result"]
                    ["source_compilation"]["physical_gem_layout_unadmitted"]["socket_total"],4)
            self.assertEqual(restore.call_args.kwargs["expected_installed_manifest_sha256"],a)
            self.assertEqual(restore.call_args.kwargs["_verified_install"]["installed_manifest_sha256"],a)
            # Same F, actual different sealed runtime inputs: no restore.
            restore.reset_mock()
            proof[b]={**proof[b],"runtime_snapshot":"different",
                      "runtime_fields":{"COMPILATION_GEM_LAYOUT":"different"}}
            conflict=self.post("/api/v1/environment/season-build",{
                **payload,"auto_initial_core_simc_binary":str(self.binary)})
            self.assertEqual(conflict.status_code,422,conflict.text)
            self.assertEqual(conflict.json()["detail"]["check"],"DIFFERENT_VERIFIED_RUNTIME_INPUTS")
            self.assertIn("COMPILATION_GEM_LAYOUT",conflict.json()["detail"]["difference_codes"])
            restore.assert_not_called()
            # Actual different physical flask is a gameplay choice, not a duplicate.
            originals[b]["official_F_physical_source"]["physical_item_id"]=241327
            distinct=self.post("/api/v1/environment/season-build",{
                **payload,"auto_initial_core_simc_binary":str(self.binary)})
            self.assertEqual(distinct.status_code,422,distinct.text)
            self.assertEqual(distinct.json()["detail"]["check"],"DISTINCT_FLASK_CHOICES")
            restore.assert_not_called()
            # Only a matches the requested four-socket layout. No comparison needed.
            layouts[b]=5;compare.reset_mock()
            unique=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(unique.status_code,200,unique.text)
            self.assertEqual(unique.json()["automatic_installed_layout_resolution"]["status"],
                             "UNIQUE_REQUESTED_LAYOUT")
            compare.assert_not_called()
            # Authenticated installs for other socket layouts are not a
            # cache hit for this request. No existing SHA may be selected.
            layouts[a]=5
            restore.reset_mock()
            no_layout=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(no_layout.status_code,422,no_layout.text)
            self.assertEqual(no_layout.json()["detail"]["check"],"NO_REQUESTED_LAYOUT")
            restore.assert_not_called()
            layouts[a]=4
            # An authentic but unreadable competing profile cannot be guessed away.
            layouts[b]=None;restore.reset_mock()
            held=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(held.json()["detail"]["check"],"INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            restore.assert_not_called()
            # Authenticated exact J on an unrelated install can exclude it
            # without requiring a saved profile or extra comparison.
            originals[b]["official_J_physical_socket_source"]={
                "socket_total":5,"special_gem_id":None}
            unique_again=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(unique_again.status_code,200,unique_again.text)
            self.assertEqual(unique_again.json()["installed_manifest_sha256"],a)
            # If the selected snapshot disappears AFTER selection, fail
            # closed rather than initiate an automatic fresh build.
            restore.return_value=None
            stale=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(stale.status_code,422,stale.text)
            self.assertEqual(stale.json()["detail"]["check"],"INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            builder.assert_not_called()

    def test_v973_selected_preparation_reuses_exact_existing_layout(self):
        """A stale browser list must not cause a new F/J/O build."""
        jobs=self.app.state.jobs
        build="12.1.5.70961"
        docs=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        a,b,c=("a"*64,"b"*64,"c"*64)
        oils={"main_hand":245678}
        documents={}
        for sha,flask,oil in ((a,241326,oils),(b,241327,oils),(c,241326,{})):
            doc={"manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                 "official_F_physical_source":{"physical_item_id":flask},
                 "official_O_physical_source":{"selected_oil_item_ids_by_hand":oil}}
            documents[sha]=doc
            (docs/("v212_installed_"+sha[:20]+".json")).write_text(json.dumps(doc))
        inspected=[]
        def exact(root,level,**kw):
            sha=kw["expected_installed_manifest_sha256"]
            inspected.append(sha)
            if kw.get("exact_catalog_documents"):return documents[sha],{}
            self.assertEqual(kw["selected_oil_item_ids_by_hand"],oils)
            return {"installed_manifest_sha256":sha,"environment_ready":True,
                    "environment_installed":True,"native_calls":0}
        runtime={"source_compilation":{"physical_gem_layout_unadmitted":{
            "schema":"v271_user_socket_gem_layout_stage_v1",
            "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
            "special_gem_id":None,"socket_total":4,
            "ordinary_gem_ids":[11,12,13,14]}}}
        payload={"game_build":build,"target_ilevel":334,
                 "selected_flask_item_id":241326,
                 "selected_oil_item_ids_by_hand":oils,
                 "source_target_socket_count":4,
                 "native_G_binary":str(self.binary),
                 "consumable_native_binary":str(self.binary),
                 "auto_native_F_requested":True,"auto_native_O_requested":True,
                 "prefer_installed_variant":True}
        pending={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                 "environment_installed":False,"native_calls":0}
        with (mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",side_effect=exact),
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                  return_value={"environment_result":runtime}),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                  return_value=runtime) as restore,
              mock.patch.object(web.environment_build,"refresh_existing_embellishments",
                  side_effect=AssertionError("EXACT_VARIANT_MUST_NOT_REFRESH_EMBELLISHMENTS")) as emb,
              mock.patch.object(web.environment_build,"refresh_existing_permanent_enchant_source",
                  side_effect=AssertionError("EXACT_VARIANT_MUST_NOT_REFRESH_ENCHANTS")) as ench,
              mock.patch("v995_optional_consumable_refresh.refresh_for_snapshot",
                  side_effect=AssertionError("EXACT_VARIANT_MUST_NOT_REFRESH_CONSUMABLES")) as cons,
              mock.patch("v996_supplemental_enchant_registration.refresh_snapshot",
                  side_effect=AssertionError("EXACT_VARIANT_MUST_NOT_REFRESH_SUPPLEMENTAL_ENCHANTS")) as supplemental,
              mock.patch.object(jobs,"_with_verified_ko_localization",
                  side_effect=lambda _b,_l,result,**kw:result),
              mock.patch.object(web.environment_build,"build_environment",
                  return_value=pending) as builder):
            hit=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(hit.status_code,200,hit.text)
            self.assertEqual(hit.json()["installed_manifest_sha256"],a)
            self.assertTrue(hit.json()["web_environment_scope"]["selected_variant_reused"])
            self.assertTrue(hit.json()["web_environment_scope"]["selected_profile_reused_without_optional_refresh"])
            for work in (emb,ench,cons,supplemental):
                work.assert_not_called()
            self.assertEqual(hit.json()["web_environment_scope"]["native_calls"],0)
            self.assertEqual(inspected,[a,a])
            self.assertEqual(restore.call_args.kwargs["selected_oil_item_ids_by_hand"],oils)
            builder.assert_not_called()
            legacy=self.post("/api/v1/environment/season-build",
                {**payload,"prefer_installed_variant":False})
            self.assertEqual(legacy.status_code,200,legacy.text)
            builder.assert_called_once()
            builder.reset_mock();restore.reset_mock();inspected.clear()
            miss=self.post("/api/v1/environment/season-build",
                {**payload,"selected_flask_item_id":241328})
            self.assertEqual(miss.status_code,200,miss.text)
            self.assertFalse(miss.json()["web_environment_scope"]["environment_ready"])
            self.assertEqual(miss.json()["automatic_installed_layout_resolution"]["status"],
                             "NO_REQUESTED_LAYOUT")
            self.assertEqual(inspected,[])
            restore.assert_not_called()
            builder.assert_called_once()
            self.assertEqual(builder.call_args.kwargs["fresh_collection_inputs"][
                "selected_budget_items"],{"flask_item_id":241328,
                "oil_item_ids_by_hand":oils})
            # Same F/O/J with conflicting verified execution input is not a hit.
            d="d"*64
            doc={**documents[a],"manifest_sha256":d}
            documents[d]=doc
            (docs/("v212_installed_"+d[:20]+".json")).write_text(json.dumps(doc))
            builder.reset_mock();restore.reset_mock()
            with mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                    side_effect=lambda docs,doc,path,**kw:{
                        "installed":"same","source_stage":"same",
                        "runtime_snapshot":doc["manifest_sha256"],"runtime_fields":{}}):
                conflict=self.post("/api/v1/environment/season-build",payload)
            self.assertEqual(conflict.status_code,422,conflict.text)
            self.assertEqual(conflict.json()["detail"]["check"],"DIFFERENT_VERIFIED_RUNTIME_INPUTS")
            restore.assert_not_called()
            builder.assert_not_called()

    def test_v1074_explicit_layout_ignores_unrelated_history_before_authentication(self):
        """Current F/J/O lookup excludes unrelated locators, not their proof."""
        jobs=self.app.state.jobs
        build="12.1.5.70961"
        docs=jobs.root/"_fresh_season_sources"/("wago_"+build)/"fresh_source"
        docs.mkdir(parents=True)
        a,b,c,d,e,f,g=(letter*64 for letter in "abcdef0")
        def write(sha,**fields):
            doc={"manifest_sha256":sha,"game_build":build,"target_ilevel":334,
                 "official_F_physical_source":{"physical_item_id":241326},
                 "official_O_physical_source":None,
                 "official_J_physical_socket_source":{
                     "socket_total":4,"special_gem_id":None},**fields}
            (docs/("v212_installed_"+sha[:20]+".json")).write_text(json.dumps(doc))
            return doc
        # Same F/O but different J; unrelated stages must never be read.
        write(b,official_J_physical_socket_source={"socket_total":5,"special_gem_id":None})
        write(c,official_J_physical_socket_source={"socket_total":5,"special_gem_id":240967})
        write(d,official_F_physical_source={"physical_item_id":241327})
        write(e,target_ilevel=333)
        # Unidentifiable historical file is not a pinned current receipt.
        (docs/("v212_installed_"+f[:20]+".json")).write_text("{broken")
        (docs/("v212_installed_"+g[:20]+".json")).write_text("[]")
        documents={a:write(a)}
        runtime={"source_compilation":{"physical_gem_layout_unadmitted":{
            "schema":"v271_user_socket_gem_layout_stage_v1",
            "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
            "special_gem_id":None,"socket_total":4,
            "ordinary_gem_ids":[11,12,13,14]}}}
        def exact(root,level,**kw):
            sha=kw["expected_installed_manifest_sha256"]
            self.assertIn(sha,documents,"UNRELATED_HISTORY_AUTHENTICATED")
            if kw.get("exact_catalog_documents"):return documents[sha],{}
            return {"installed_manifest_sha256":sha,"environment_ready":True,
                    "environment_installed":True,"native_calls":0}
        def resolve():
            return web._resolve_unqualified_installed_layout(
                jobs.root,build,334,"general",4,selected_flask_item_id=241326)
        with (mock.patch.object(web.environment_build,
                    "find_verified_installed_season_environment",side_effect=exact) as finder,
              mock.patch.object(web,"_verified_saved_profile_snapshot",
                    return_value={"environment_result":runtime}) as snapshot,
              mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                    side_effect=AssertionError("NO_UNRELATED_COMPARISON")) as compare,
              mock.patch.object(web.subprocess,"Popen",
                    side_effect=AssertionError("NO_NATIVE"))):
            selected,reason=resolve()
            self.assertEqual(selected["installed_manifest_sha256"],a)
            self.assertEqual(reason["status"],"UNIQUE_REQUESTED_LAYOUT")
            self.assertEqual([call.kwargs["expected_installed_manifest_sha256"]
                              for call in finder.call_args_list],[a,a])
            snapshot.assert_called_once()
            compare.assert_not_called()
            # Missing proof for the actual requested identity cannot be
            # treated as a valid hit; current source preparation is needed.
            snapshot.return_value=None
            finder.reset_mock()
            selected,reason=resolve()
            self.assertIsNone(selected)
            self.assertEqual(reason["status"],"INSTALLED_LAYOUT_PROOF_UNAVAILABLE")
            self.assertEqual(finder.call_count,1)
            # Legacy J locator is not excluded by missing metadata.
            snapshot.return_value={"environment_result":runtime}
            documents[a]=write(a,official_J_physical_socket_source=None)
            selected,reason=resolve()
            self.assertEqual(selected["installed_manifest_sha256"],a)
            # Distinct current-layout receipts still require actual comparison.
            documents[b]=write(b)
            with mock.patch.object(web,"_v672_verified_runtime_inputs_digest",
                    side_effect=lambda docs,doc,path,**kw:{
                        "installed":"same","source_stage":"same",
                        "runtime_snapshot":doc["manifest_sha256"],
                        "runtime_fields":{}}) as conflict_compare:
                selected,reason=resolve()
                self.assertIsNone(selected)
                self.assertEqual(reason["status"],"DIFFERENT_VERIFIED_RUNTIME_INPUTS")
                self.assertEqual(conflict_compare.call_count,2)

    def test_v696_live_build_identity_survives_multiple_fj_selection(self):
        code="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA"
        with (mock.patch.object(web.retail_build_source,"discover",
                  return_value={"game_build":"12.1.5.70961",
                                "source_sha256":"a"*64}) as live,
              mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",
                  side_effect=web.environment_build.EnvironmentBuildBlocked(code)) as finder,
              mock.patch.object(web.environment_build,"build_environment",
                  side_effect=AssertionError("NO_RECOLLECT_OR_NATIVE")) as build):
            response=self.post("/api/v1/environment/season-build",{
                "target_ilevel":334,"auto_initial_core_build":True})
        self.assertEqual(response.status_code,422,response.text)
        detail=response.json()["detail"]
        self.assertEqual(detail["code"],code)
        self.assertEqual(detail["verified_retail_game_build"],"12.1.5.70961")
        self.assertEqual(detail["retail_build_source_sha256"],"a"*64)
        self.assertEqual(detail["target_ilevel"],334)
        self.assertFalse(detail["environment_ready"])
        self.assertNotIn("installed_manifest_sha256",detail)
        live.assert_called_once_with(region="KR")
        finder.assert_called_once()
        build.assert_not_called()

    def test_v971_missing_install_proof_uses_original_auto_core_build(self):
        """An ordinary cache miss may re-prepare from sources, not choose SHA."""
        jobs=self.app.state.jobs
        code="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA"
        source={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                "environment_installed":False,"native_calls":0}
        payload={"game_build":"12.1.5.70961","target_ilevel":334,
                 "auto_initial_core_build":True,
                 "auto_initial_core_simc_binary":str(self.binary)}
        with (mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                side_effect=web.environment_build.EnvironmentBuildBlocked(code)),
              mock.patch.object(jobs,"restore_verified_fresh_profile",
                side_effect=AssertionError("NO_ARBITRARY_INSTALL")) as restore,
              mock.patch.object(jobs,"remember_verified_fresh_environment",
                side_effect=AssertionError("NO_PENDING_ADMISSION")) as remember,
              mock.patch.object(web.environment_build,"build_environment",
                return_value=source) as builder,
              mock.patch.object(jobs,"_with_verified_ko_localization",
                side_effect=lambda _b,_l,result,**kw:result)):
            for reason in ("INSTALLED_LAYOUT_PROOF_UNAVAILABLE",
                           "NO_REQUESTED_LAYOUT","RUNTIME_INPUT_PROOF_UNAVAILABLE"):
                with self.subTest(reason=reason), mock.patch.object(
                        web,"_resolve_unqualified_installed_layout",
                        return_value=(None,{"status":reason,"difference_codes":[]})):
                    builder.reset_mock()
                    response=self.post("/api/v1/environment/season-build",payload)
                    self.assertEqual(response.status_code,200,response.text)
                    report=response.json()
                    self.assertEqual(report["automatic_installed_layout_resolution"],
                        {"status":reason,"difference_codes":[],
                         "fallback":"ORIGINAL_SOURCE_BUILD"})
                    self.assertFalse(report["web_environment_scope"]["environment_ready"])
                    self.assertFalse(report["web_environment_scope"]["environment_installed"])
                    self.assertFalse(report["web_environment_scope"]["dps_optimization_started"])
                    self.assertNotIn("installed_manifest_sha256",report)
                    builder.assert_called_once()
                    params=builder.call_args.kwargs
                    fresh=params["fresh_collection_inputs"]
                    self.assertEqual(params["binary"],self.binary.resolve())
                    self.assertIsNone(params["user"])
                    self.assertTrue(fresh["default_auto_core_build_requested"])
                    self.assertTrue(fresh["auto_select_observed_F_no_oil"])
                    self.assertNotIn("selected_budget_items",fresh)
                    self.assertEqual(fresh["source_target_socket_count"],4)
            builder.reset_mock()
            # Without the automatic action no new source build is authorized.
            response=self.post("/api/v1/environment/season-build",{
                "game_build":payload["game_build"],"target_ilevel":334})
            self.assertEqual(response.status_code,422,response.text)
            # Invalid executable is rejected by the existing cache-miss guard.
            bad=self.post("/api/v1/environment/season-build",{
                **payload,"auto_initial_core_simc_binary":str(self.root/"missing.exe")})
            self.assertEqual(bad.status_code,422,bad.text)
            self.assertIn("SEASON_INITIAL_CORE_SIMC_BINARY_INVALID",bad.text)
            builder.assert_not_called()
            restore.assert_not_called()
            remember.assert_not_called()

    def test_p1_first_install_core_reuses_original_g_f_stages(self):
        """Automatic cold-start selection calls original Build, not a new engine."""
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "auto_initial_core_build":True,
                 "auto_initial_core_simc_binary":str(self.binary)}
        source={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                "environment_installed":False,"native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as build:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        params=build.call_args.kwargs
        self.assertEqual(params["binary"],self.binary.resolve())
        self.assertIsNone(params["user"])
        fresh=params["fresh_collection_inputs"]
        self.assertTrue(fresh["auto_native_G_requested"])
        self.assertTrue(fresh["auto_native_F_requested"])
        self.assertTrue(fresh["auto_select_observed_F_no_oil"])
        self.assertTrue(fresh["auto_four_stat_source_requested"])
        self.assertNotIn("selected_budget_items",fresh)
        self.assertTrue(callable(fresh["common_preparation_source_provider"]))
        self.assertNotIn("reuse_installed_reference_G",fresh)
        self.assertTrue(response.json()["web_environment_scope"][
            "auto_initial_core_build_requested"])
        self.assertFalse(response.json()["web_environment_scope"][
            "environment_ready"])

        with mock.patch.object(
                web.environment_build,"find_verified_installed_season_environment",
                return_value={
                    "status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
                    "environment_ready":True,"environment_installed":True,
                    "installed_manifest_sha256":"a"*64}) as prior, \
             mock.patch.object(
                 self.app.state.jobs,"restore_verified_fresh_profile",
                 return_value={"status":"REUSED"}) as restore, \
             mock.patch.object(
                 web.environment_build,"build_environment",
                 side_effect=AssertionError("NO_SOURCE_NATIVE_OR_DPS")) as build:
            cached=self.post("/api/v1/environment/season-build",{
                **payload,"auto_initial_core_simc_binary":
                    str(self.root/"missing.exe")})
        self.assertEqual(cached.status_code,200,cached.text)
        self.assertTrue(cached.json()["web_environment_scope"][
            "auto_initial_core_native_skipped_existing_ready"])
        build.assert_not_called()
        prior.assert_called_once()
        restore.assert_called_once()

        for update in (
            {"auto_initial_core_simc_binary":None},
            {"auto_initial_core_simc_binary":str(self.root/"missing.exe")},
            {"selected_flask_item_id":241326},
            {"auto_native_F_requested":True}):
            with self.subTest(update=update),mock.patch.object(
                    web.environment_build,"build_environment",
                    side_effect=AssertionError("NO_SOURCE")) as stage:
                rejected=self.post("/api/v1/environment/season-build",
                                   {**payload,**update})
                self.assertEqual(rejected.status_code,422,rejected.text)
                stage.assert_not_called()
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("NO_SOURCE")) as stage:
            stray=self.post("/api/v1/environment/season-build",{
                "game_build":"12.2.0.99999",
                "auto_initial_core_simc_binary":str(self.binary)})
            self.assertEqual(stray.status_code,422,stray.text)
            stage.assert_not_called()

    def test_v475_unpinned_plan_never_reuses_previous_season_memory(self):
        """A previously verified build is not the active-build owner forever."""
        jobs=self.app.state.jobs
        payload={**self.payload,"current_season_product":True}
        # The former first-plan in-memory branch skipped both version
        # discovery and v212 source lookup when ilvl/oils/gems matched.
        for old_profile,old_build in (
                ({"verified_target_ilevel":334,
                  "verified_oil_item_ids_by_hand":{}},None),
                (None,"12.1.5.70783")):
            with self.subTest(old_profile=old_profile is not None):
                jobs._verified_fresh_profile_result=old_profile
                jobs._current_fresh_game_build=old_build
                with (mock.patch.object(jobs,"load_fresh_profile_for_user",
                                        side_effect=AssertionError("NO_OLD_SOURCE")),
                      mock.patch.object(web.retail_build_source,"discover",
                                        side_effect=AssertionError("NO_LIVE_LOOKUP")),
                      mock.patch.object(web.sessions,"store_session",
                                        side_effect=AssertionError("NO_SESSION")),
                      mock.patch.object(web.subprocess,"Popen",
                                        side_effect=AssertionError("NO_NATIVE"))):
                    for route in ("/api/v1/sessions/plan",
                                  "/api/v1/sessions/start"):
                        blocked=self.post(route,payload)
                        self.assertEqual(blocked.status_code,422,blocked.text)
                        self.assertEqual(blocked.json()["detail"]["code"],
                            "WEB_FRESH_INSTALLED_GAME_BUILD_PIN_REQUIRED")
        # No in-memory installed season: existing legacy mode is unaffected,
        # and an explicit build still takes the prior exact-install pathway.
        jobs._verified_fresh_profile_result=None
        jobs._current_fresh_game_build=None
        with mock.patch.object(jobs,"load_fresh_profile_for_user",
                               return_value=None) as loader:
            response=self.post("/api/v1/sessions/plan",{
                **payload,"installed_season_game_build":"12.1.5.70783"})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()["detail"]["code"],
                         "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
        loader.assert_called_once()

    def test_v476_special_L_unpinned_old_install_blocks_before_native(self):
        """A stale fresh season may not hydrate selected-L before v475."""
        jobs=self.app.state.jobs
        controls={**self.controls,"oil_hands":[],"special_items":[{
            "slot":"head","item_id":290111,"options":{}}]}
        payload={**self.payload,"controls":controls,
                 "current_season_product":True}
        directory=jobs.root/"_fresh_season_sources"/(
            "wago_12.1.5.70783")/"fresh_source"
        for variant in ("in_memory","saved_snapshot"):
            with self.subTest(variant=variant):
                jobs._verified_fresh_profile_result=(
                    {"verified_target_ilevel":334} if variant=="in_memory"
                    else None)
                jobs._current_fresh_game_build=None
                if variant=="saved_snapshot":
                    directory.mkdir(parents=True,exist_ok=True)
                    (directory/("v113_profile_"+"a"*20+".json")).write_text(
                        "{\\\"stale\\\":true}\\n",encoding="utf8")
                with (mock.patch.object(web.exact_L,"hydrate",
                             side_effect=AssertionError("NO_STATIC_L_NATIVE")),
                      mock.patch.object(jobs,"default_static_cache",
                             side_effect=AssertionError("NO_CACHE_LOOKUP")),
                      mock.patch.object(jobs,"load_fresh_profile_for_user",
                             side_effect=AssertionError("NO_OLD_PROFILE")),
                      mock.patch.object(web.sessions,"store_session",
                             side_effect=AssertionError("NO_SESSION")),
                      mock.patch.object(web.subprocess,"Popen",
                             side_effect=AssertionError("NO_DPS_NATIVE"))):
                    for route,request in (
                        ("/api/v1/sessions/start",payload),
                        ("/api/v1/longrun/prepare",
                         {**payload,"max_native_calls":12})):
                        response=self.post(route,request)
                        self.assertEqual(response.status_code,422,response.text)
                        self.assertEqual(response.json()["detail"]["code"],
                                         "WEB_FRESH_INSTALLED_GAME_BUILD_PIN_REQUIRED")
        self.assertFalse(list((jobs.root).glob(
            "[0-9a-f]"*20)), "No user session may be created")

    def test_p1_explicit_installed_build_separate_from_source_collection(self):
        """Exact build is carried through short and long-run plans, no Native.

        Build X must not silently use in-memory/default Y or packaged legacy.
        The existing fresh_season_build field remains source-collection-only.
        """
        jobs=self.app.state.jobs
        build="12.1.5.70529"
        rejected=self.post("/api/v1/sessions/plan",{
            **self.payload,"installed_season_game_build":build})
        self.assertEqual(rejected.status_code,422,rejected.text)
        self.assertEqual(rejected.json()["detail"]["code"],
                         "WEB_INSTALLED_SEASON_SELECTION_REQUIRES_CURRENT_PRODUCT")
        self.assertEqual(self.post("/api/v1/sessions/plan",{
            **self.payload,"current_season_product":True,
            "installed_season_game_build":"broken"}).status_code,422)
        # A user-requested installed build must fail closed when there is
        # no matching v113/v212 snapshot; cannot fall back to packaged.
        pinned={**self.payload,"current_season_product":True,
                "installed_season_game_build":build}
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",
                                return_value=None) as loader,
              mock.patch.object(web.retail_build_source,"discover",
                                side_effect=AssertionError("NO_LIVE_LOOKUP")),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            missing=self.post("/api/v1/sessions/plan",pinned)
        self.assertEqual(missing.status_code,422,missing.text)
        self.assertEqual(missing.json()["detail"]["code"],
                         "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
        loader.assert_called_once_with(
            self.controls["ilevel"],build,
            selected_oil_hands=self.controls["oil_hands"],
            selected_oil_item_ids_by_hand=None)
        # Long-running prepare must forward the same explicit build rather
        # than dropping it when mapping to the shared UserRequest.
        long_request={**pinned,"max_native_calls":12}
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",
                                return_value=None) as long_loader,
              mock.patch.object(web.retail_build_source,"discover",
                                side_effect=AssertionError("NO_LIVE_LOOKUP")),
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_NATIVE"))):
            long_missing=self.post("/api/v1/longrun/prepare",long_request)
        self.assertEqual(long_missing.status_code,422,long_missing.text)
        self.assertEqual(long_missing.json()["detail"]["code"],
                         "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
        long_loader.assert_called_once_with(
            self.controls["ilevel"],build,
            selected_oil_hands=self.controls["oil_hands"],
            selected_oil_item_ids_by_hand=None)
        self.assertEqual(self.post("/api/v1/sessions/plan",{
            **pinned,"fresh_season_build":build}).status_code,422)

    def test_p3_fy_web_reuse_requires_exact_request_or_live_build(self):
        installed={"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
                   "environment_ready":True,"environment_installed":True,
                   "installed_source_game_build":"12.1.5.70529",
                   "installed_source_simc_revision":"a"*40,
                   "G":2800,"J":140,"F":170,"O":{},
                   "B":3110,"T":3110,"native_calls":0,"network_calls":0}
        # Explicit pinned build: sealed source reuse requires NO remote
        # version lookup and reuses the original static season identity.
        with mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=installed) as reuse, \
             mock.patch.object(web.retail_build_source,"discover",
                side_effect=AssertionError("NO_POLL_FOR_EXPLICIT_BUILD")), \
             mock.patch.object(web.environment_build,"build_environment",
                side_effect=AssertionError("DO_NOT_RECOLLECT_ON_REUSE")):
            response=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70529"})
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(response.json()["environment_ready"])
        self.assertEqual(response.json()["web_environment_scope"][
            "game_build_source"],"PREVIOUS_V217_VERIFIED_INSTALL")
        self.assertEqual(response.json()["web_environment_scope"][
            "game_build_resolution"],"EXPLICIT_GAME_BUILD")
        self.assertEqual(response.json()["web_environment_scope"][
            "network_calls"],0)
        reuse.assert_called_once_with(
            self.app.state.jobs.root,334,expected_game_build="12.1.5.70529",
            require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
        # Normal user with no build gets the exact live build identity first.
        live={"game_build":"12.1.5.70529","source_sha256":"a"*64}
        with mock.patch.object(web.retail_build_source,"discover",
                return_value=live) as discovery, \
             mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=installed) as reuse, \
             mock.patch.object(web.environment_build,"build_environment",
                side_effect=AssertionError("NO_RECOLLECTION_ON_SAME_BUILD")):
            current=self.post("/api/v1/environment/season-build",{})
        self.assertEqual(current.status_code,200,current.text)
        discovery.assert_called_once_with(region="KR")
        reuse.assert_called_once_with(
            self.app.state.jobs.root,334,expected_game_build="12.1.5.70529",
            require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
        current_scope=current.json()["web_environment_scope"]
        self.assertTrue(current_scope["active_season_reverified_in_this_lookup"])
        self.assertEqual(current_scope["retail_version_network_calls"],1)
        self.assertEqual(current_scope["retail_build_source_sha256"],"a"*64)
        self.assertEqual(current.json()["network_calls"],1)
        with mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                side_effect=AssertionError("REFRESH_CANNOT_REUSE")), \
             mock.patch.object(web.environment_build,"build_environment",
                return_value={"status":"SOURCE_PENDING","environment_ready":False}):
            fresh=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783",
                "refresh_reason":"season_change"})
        self.assertEqual(fresh.status_code,200,fresh.text)
        self.assertFalse(fresh.json()["web_environment_scope"][
            "environment_ready"])
        with mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                side_effect=AssertionError("SELECTED_F_CANNOT_REUSE")), \
             mock.patch.object(web.environment_build,"build_environment",
                return_value={"status":"SOURCE_PENDING","environment_ready":False}):
            item=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783","selected_flask_item_id":241326})
        self.assertEqual(item.status_code,200,item.text)
        self.assertEqual(self.post("/api/v1/environment/season-build",{
            "refresh_reason":"simc_update"}).status_code,422)
        receipt=(self.app.state.jobs.root/"_fresh_season_sources"/
                 "wago_12.1.5.70783"/".stage_receipts"/"fresh-wago-db2.json")
        receipt.parent.mkdir(parents=True)
        receipt.write_text("SEALED_HISTORY",encoding="utf8")
        with mock.patch.object(web.environment_build,"build_environment",
                side_effect=AssertionError("NO_STALE_SNAPSHOT")):
            changed=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783",
                "refresh_reason":"item_content_change"})
        self.assertEqual(changed.status_code,422,changed.text)
        self.assertEqual(changed.json()["detail"]["code"],
                         "SAME_BUILD_CONTENT_CHANGE_EXACT_SOURCE_CORRECTION_REQUIRED")

    def test_a1_same_build_season_expansion_refresh_never_reuses_prior_source(self):
        """A1: event identity cannot silently reuse an old sealed build-only stage.

        No external HTTP, no Native, no source overwrite. A genuinely new
        game build must still enter the existing v216 cold source path.
        """
        build="12.1.5.70783"
        stage=(self.app.state.jobs.root/"_fresh_season_sources"/
               ("wago_"+build)/".stage_receipts"/"fresh-wago-db2.json")
        stage.parent.mkdir(parents=True)
        original=b'PRIOR_SEALED_SEASON_SOURCE_RECEIPT_UNTOUCHED'
        stage.write_bytes(original)
        for event in ("season_change","expansion_change"):
            with self.subTest(event=event), \
                 mock.patch.object(web.environment_build,"build_environment",
                     side_effect=AssertionError("STALE_BUILD_SOURCE_NOT_REUSED")) as b, \
                 mock.patch.object(web.retail_build_source,"discover",
                     side_effect=AssertionError("EXPLICIT_BUILD_NO_DISCOVERY")):
                resp=self.post("/api/v1/environment/season-build",{
                    "game_build":build,"refresh_reason":event})
            self.assertEqual(resp.status_code,422,resp.text)
            self.assertEqual(resp.json()["detail"]["code"],
                "SAME_BUILD_SEASON_EVENT_EXACT_SOURCE_REFRESH_REQUIRED")
            b.assert_not_called()
            self.assertEqual(stage.read_bytes(),original)
        pending={"status":"SOURCE_PENDING","environment_ready":False,
                 "environment_installed":False,"native_calls":0}
        changed_build="12.1.5.70784"
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=pending) as b:
            fresh=self.post("/api/v1/environment/season-build",{
                "game_build":changed_build,"refresh_reason":"season_change"})
        self.assertEqual(fresh.status_code,200,fresh.text)
        self.assertFalse(fresh.json()["web_environment_scope"][
            "environment_ready"])
        self.assertEqual(b.call_args.kwargs["fresh_collection_inputs"][
            "expected_game_build"],changed_build)
        self.assertEqual(stage.read_bytes(),original)

    def test_p3_hl_different_active_build_cannot_reuse_cached_environment(self):
        """A new live patch must enter the existing season builder, not old READY."""
        current={"game_build":"12.1.5.70783","source_sha256":"c"*64}
        fresh={"status":"FRESH_SOURCE_PENDING",
               "environment_ready":False,
               "environment_installed":False,"native_calls":0}
        with mock.patch.object(web.retail_build_source,"discover",
                               return_value=current) as discover, \
             mock.patch.object(web.environment_build,
                 "find_verified_installed_season_environment",
                 return_value=None) as reuse, \
             mock.patch.object(web.environment_build,"build_environment",
                               return_value=fresh) as build:
            response=self.post("/api/v1/environment/season-build",{})
        self.assertEqual(response.status_code,200,response.text)
        discover.assert_called_once_with(region="KR")
        reuse.assert_called_once_with(self.app.state.jobs.root,334,
            expected_game_build="12.1.5.70783",
            require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
        self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
            "expected_game_build"],"12.1.5.70783")
        self.assertFalse(response.json()["environment_ready"])
        self.assertEqual(response.json()["web_environment_scope"][
            "retail_version_network_calls"],1)
        # Explicit pinned build allows an offline check but never scans or
        # reuses the numerically closest or most recent installed patch.
        with mock.patch.object(web.retail_build_source,"discover",
                side_effect=AssertionError("EXPLICIT_NO_DISCOVERY")), \
             mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=None) as reuse, \
             mock.patch.object(web.environment_build,"build_environment",
                return_value=fresh):
            pinned=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783"})
        self.assertEqual(pinned.status_code,200,pinned.text)
        reuse.assert_called_once_with(self.app.state.jobs.root,334,
            expected_game_build="12.1.5.70783",
            require_unique_unqualified=True,
            required_reference_G_track="general",
            required_ordinary_socket_total=4)
        self.assertFalse(pinned.json()["environment_ready"])

    def test_p3_fr_zero_base_build_auto_retail_version_from_public_source(self):
        # No user-supplied game_build, historical ID, or client secrets.
        observed={"status":"FRESH_SOURCE_PENDING","environment_ready":False,
                  "environment_installed":False,"native_calls":0}
        discovered={"game_build":"12.1.5.70783",
                    "source_sha256":"5"*64}
        with mock.patch.object(web.retail_build_source,"discover",
                               return_value=discovered) as source, \
             mock.patch.object(web.environment_build,"build_environment",
                               return_value=observed) as build:
            result=self.post("/api/v1/environment/season-build",{
                "target_ilevel":334})
        self.assertEqual(result.status_code,200,result.text)
        source.assert_called_once_with(region="KR")
        args=build.call_args.kwargs
        self.assertEqual(args["fresh_collection_inputs"][
            "expected_game_build"],"12.1.5.70783")
        self.assertIsNone(args["binary"])
        self.assertEqual(args["fresh_collection_inputs"][
            "source_selected_gem_roles"],{
                "special_gem_id":None,"ordinary_gem_ids":None})
        self.assertEqual(args["fresh_collection_inputs"][
            "source_target_socket_count"],4)
        self.assertNotIn("selected_budget_items",
                         args["fresh_collection_inputs"])
        scope=result.json()["web_environment_scope"]
        self.assertEqual(scope["game_build"],"12.1.5.70783")
        self.assertEqual(scope["game_build_source"],
                         "BLIZZARD_PUBLIC_RETAIL_KR")
        self.assertEqual(scope["retail_build_source_sha256"],"5"*64)
        self.assertFalse(scope["environment_ready"])
        with mock.patch.object(web.retail_build_source,"discover",
               side_effect=web.retail_build_source.RetailVersionBlocked(
                   "RETAIL_VERSION_LIVE_SOURCE_UNAVAILABLE")) as source, \
             mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("NEVER_RUN")) as build:
            fail=self.post("/api/v1/environment/season-build",{})
        self.assertEqual(fail.status_code,422,fail.text)
        self.assertEqual(fail.json()["detail"]["code"],
                         "RETAIL_VERSION_LIVE_SOURCE_UNAVAILABLE")
        build.assert_not_called()
        source.assert_called_once()
        with mock.patch.object(web.retail_build_source,"discover",
                  side_effect=AssertionError("NOT_FOR_EXPLICIT")):
            with mock.patch.object(web.environment_build,"build_environment",
                                   return_value=observed):
                explicit=self.post("/api/v1/environment/season-build",{
                    "game_build":"12.2.0.99999"})
            self.assertEqual(explicit.status_code,200,explicit.text)
            self.assertEqual(explicit.json()["web_environment_scope"][
                "game_build_source"],"EXPLICIT_GAME_BUILD")

    def test_p3_fo_web_reuses_existing_special_for_four_ordinary_no_effect_gate(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "existing_special_gem_id":311200}
        stub={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
              "environment_installed":False,"native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=stub) as build:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        kwargs=build.call_args.kwargs
        self.assertIsNone(kwargs["user"])
        self.assertIsNone(kwargs["binary"])
        self.assertEqual(kwargs["fresh_collection_inputs"][
            "source_selected_gem_roles"],{
                "special_gem_id":311200,"ordinary_gem_ids":None})
        self.assertTrue(response.json()["web_environment_scope"][
            "four_stat_ordinary_default_requested"])
        self.assertFalse(response.json()["web_environment_scope"][
            "special_gem_effect_verified_here"])
        self.assertFalse(response.json()["web_environment_scope"][
            "environment_ready"])
        for bad in (0,-1,"not-an-id",1000000000):
            response=self.post("/api/v1/environment/season-build",{
                **payload,"existing_special_gem_id":bad})
            self.assertEqual(response.status_code,422,response.text)

    def test_p3_hj_web_build_automatically_supplies_same_build_nominal_J(self):
        """Source-only item totals enter original v216, never user input."""
        stub={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
              "environment_installed":False,"native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=stub) as build:
            response=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783",
                "existing_special_gem_id":240967,
                "source_target_socket_count":7})
        self.assertEqual(response.status_code,200,response.text)
        inputs=build.call_args.kwargs["fresh_collection_inputs"]
        nominal=inputs["source_ordinary_nominal_by_stat"]
        self.assertEqual(nominal["game_build"],"12.1.5.70783")
        self.assertEqual({row["rating"] for row in
                          nominal["by_stat"].values()},{23})
        scope=response.json()["web_environment_scope"]
        self.assertTrue(scope["ordinary_nominal_source_only_not_approved"])
        self.assertEqual(scope["ordinary_nominal_source_sha256"],
                         nominal["source_sha256"])
        self.assertFalse(scope["environment_ready"])
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=stub) as future:
            next_build=self.post("/api/v1/environment/season-build",{
                "game_build":"12.2.0.99999",
                "existing_special_gem_id":240967})
        self.assertEqual(next_build.status_code,200,next_build.text)
        self.assertNotIn("source_ordinary_nominal_by_stat",
                         future.call_args.kwargs["fresh_collection_inputs"])
        self.assertIsNone(next_build.json()["web_environment_scope"][
            "ordinary_nominal_source_sha256"])
    def test_p3_gy_declared_socket_count_web_to_original_v216(self):
        """The web passes user N to v216, without inferring socket proofs."""
        stub={"status":"J_SIMC_DECLARED_FULL_GEM_PROFILE_SOURCE_ONLY",
              "environment_ready":False,"environment_installed":False,
              "native_calls":0}
        for n in (4,5,7,8,64):
            with self.subTest(n=n), mock.patch.object(
                    web.environment_build,"build_environment",
                    return_value=stub) as build:
                response=self.post("/api/v1/environment/season-build",{
                    "game_build":"12.1.5.70783",
                    "existing_special_gem_id":311200,
                    "source_target_socket_count":n})
                self.assertEqual(response.status_code,200,response.text)
                inputs=build.call_args.kwargs["fresh_collection_inputs"]
                self.assertEqual(inputs["source_target_socket_count"],n)
                self.assertEqual(inputs["source_selected_gem_roles"],{
                    "special_gem_id":311200,"ordinary_gem_ids":None})
                scope=response.json()["web_environment_scope"]
                self.assertEqual(scope["source_target_socket_count"],n)
                self.assertFalse(scope["declared_gem_profile_native_verified_here"])
                self.assertFalse(scope["environment_ready"])
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=stub) as build:
            default=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783",
                "existing_special_gem_id":311200})
            self.assertEqual(default.status_code,200,default.text)
            self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
                "source_target_socket_count"],5)
        for bad in (0,3,65,-1,True,"bad"):
            with self.subTest(bad=bad), mock.patch.object(
                    web.environment_build,"build_environment",
                    side_effect=AssertionError("MUST_NOT_COLLECT")) as build:
                response=self.post("/api/v1/environment/season-build",{
                    "game_build":"12.1.5.70783",
                    "existing_special_gem_id":311200,
                    "source_target_socket_count":bad})
                self.assertEqual(response.status_code,422,response.text)
                build.assert_not_called()
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=stub) as build:
            ordinary_only=self.post("/api/v1/environment/season-build",{
                "game_build":"12.1.5.70783",
                "source_target_socket_count":4})
            self.assertEqual(ordinary_only.status_code,200,ordinary_only.text)
            self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
                "source_selected_gem_roles"],{
                    "special_gem_id":None,"ordinary_gem_ids":None})
            self.assertEqual(build.call_args.kwargs["fresh_collection_inputs"][
                "source_target_socket_count"],4)

    def test_p3_fq_exact_F_and_four_stat_j_share_normal_web_build(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "selected_flask_item_id":241326,
                 "existing_special_gem_id":311200,
                 "auto_native_F_requested":True,
                 "consumable_native_binary":str(self.binary)}
        source={"status":"SOURCE_ONLY_PENDING","environment_ready":False,
                "environment_installed":False,"native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as build_stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        kw=build_stage.call_args.kwargs
        self.assertIsNone(kw["user"])
        self.assertEqual(kw["binary"],self.binary.resolve())
        f=kw["fresh_collection_inputs"]
        self.assertTrue(f["auto_native_F_requested"])
        self.assertFalse(f["auto_native_G_requested"])
        self.assertEqual(f["selected_budget_items"],{
            "flask_item_id":241326,"oil_item_ids_by_hand":{}})
        self.assertEqual(f["source_selected_gem_roles"],{
            "special_gem_id":311200,"ordinary_gem_ids":None})
        scope=response.json()["web_environment_scope"]
        self.assertEqual(scope["selected_flask_item_id"],241326)
        self.assertTrue(scope["four_stat_ordinary_default_requested"])
        self.assertFalse(scope["special_gem_effect_verified_here"])
        self.assertFalse(scope["environment_ready"])
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("MUST_NOT_RUN")) as no:
            result=self.post("/api/v1/environment/season-build",{
                **payload,"auto_select_observed_F_no_oil":True})
            self.assertEqual(result.status_code,422,result.text)
            no.assert_not_called()

    def test_p3_fg_web_flask_selection_reaches_real_source_verifier_only(self):
        payload={"game_build":"12.2.0.99999",
                 "target_ilevel":334,"selected_flask_item_id":241326}
        result={"status":"SOURCE_ONLY_PENDING",
                "environment_ready":False,"environment_installed":False,
                "native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=result) as stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        inputs=stage.call_args.kwargs["fresh_collection_inputs"]
        self.assertEqual(inputs["selected_budget_items"],{
            "flask_item_id":241326,"oil_item_ids_by_hand":{}})
        self.assertNotIn("same_build_budget_evidence",inputs)
        self.assertNotIn("verified_install_input_provider",inputs)
        self.assertIsNone(stage.call_args.kwargs["user"])
        self.assertFalse(response.json()["web_environment_scope"][
            "environment_ready"])
        self.assertEqual(response.json()["web_environment_scope"][
            "selected_flask_item_id"],241326)
        self.assertTrue(response.json()["web_environment_scope"][
            "explicit_no_oil_with_selected_flask"])
        # The same season Build must also pass an explicit hand-selected
        # physical item ID to the original v216 source-owner engine.
        # HTTP never supplies an O rating, trusted receipt, or SimC token.
        oil_choice={"main_hand":243734}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=result) as with_oil:
            positive=self.post("/api/v1/environment/season-build",{
                **payload,"selected_oil_item_ids_by_hand":oil_choice})
        self.assertEqual(positive.status_code,200,positive.text)
        self.assertEqual(with_oil.call_args.kwargs["fresh_collection_inputs"][
            "selected_budget_items"],{
                "flask_item_id":241326,
                "oil_item_ids_by_hand":oil_choice})
        self.assertFalse(positive.json()["web_environment_scope"][
            "explicit_no_oil_with_selected_flask"])
        self.assertEqual(positive.json()["web_environment_scope"][
            "selected_oil_item_ids_by_hand"],oil_choice)
        self.assertEqual(self.post("/api/v1/environment/season-build",
            {**payload,"selected_oil_item_ids_by_hand":{
                "offhand":243734}}).status_code,422)
        self.assertEqual(self.post("/api/v1/environment/season-build",
            {"game_build":"12.2.0.99999",
             "selected_oil_item_ids_by_hand":oil_choice}).status_code,422)
        self.assertEqual(self.post("/api/v1/environment/season-build",
            {**payload,"selected_flask_item_id":0}).status_code,422)
        self.assertEqual(self.post("/api/v1/environment/season-build",
            {**payload,"selected_flask_item_id":"invalid"}).status_code,422)


    def test_p3_fh_web_auto_flask_choice_never_injects_rating_proof(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "consumable_native_binary":str(self.binary),
                 "auto_native_F_requested":True,
                 "auto_select_observed_F_no_oil":True}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value={"status":"SOURCE_ONLY_PENDING",
                                   "environment_ready":False,
                                   "environment_installed":False}) as stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        args=stage.call_args.kwargs["fresh_collection_inputs"]
        self.assertIsNone(stage.call_args.kwargs["user"])
        self.assertTrue(args["auto_select_observed_F_no_oil"])
        self.assertTrue(args["auto_native_F_requested"])
        self.assertNotIn("selected_budget_items",args)
        self.assertNotIn("same_build_budget_evidence",args)
        self.assertTrue(response.json()["web_environment_scope"][
            "auto_select_observed_F_no_oil"])
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("MUST_NOT_COLLECT")) as collect:
            bads=[
                {**payload,"auto_native_F_requested":False},
                {**payload,"auto_native_O_requested":True},
                {**payload,"selected_flask_item_id":241326}]
            for bad in bads:
                result=self.post("/api/v1/environment/season-build",bad)
                self.assertEqual(result.status_code,422,result.text)
                self.assertEqual(result.json()["detail"]["code"],
                    "SEASON_AUTO_F_REQUIRES_EXPLICIT_F_NATIVE_AND_NO_OIL")
            collect.assert_not_called()

    def test_web_season_environment_build_native_only_explicit_and_validated(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":341,
                 "native_G_binary":str(self.binary),
                 "simc_revision_hint":"7bc1071"}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value={"status":"SOURCE_ONLY_PENDING",
                                             "environment_ready":False,
                                             "environment_installed":False}) as stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(stage.call_args.kwargs["binary"],self.binary.resolve())
        self.assertEqual(stage.call_args.kwargs["fresh_collection_inputs"]
                         ["representative_request"]["target_ilevel"],341)
        self.assertTrue(response.json()["web_environment_scope"]["local_native_G_requested"])
        self.assertFalse(response.json()["web_environment_scope"]["auto_native_F_requested"])
        self.assertFalse(response.json()["web_environment_scope"]["auto_native_O_requested"])
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value={"status":"SOURCE_ONLY_PENDING",
                                             "environment_ready":False,
                                             "environment_installed":False}) as auto:
            opted=self.post("/api/v1/environment/season-build",
                            {**payload,"auto_native_F_requested":True,
                             "auto_native_O_requested":True})
        self.assertEqual(opted.status_code,200,opted.text)
        self.assertTrue(auto.call_args.kwargs["fresh_collection_inputs"][
            "auto_native_F_requested"])
        self.assertTrue(opted.json()["web_environment_scope"][
            "auto_native_F_requested"])
        self.assertTrue(auto.call_args.kwargs["fresh_collection_inputs"][
            "auto_native_O_requested"])
        self.assertTrue(opted.json()["web_environment_scope"][
            "auto_native_O_requested"])
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("MUST_BLOCK_BEFORE_SOURCE")) as stage:
            invalid=self.post("/api/v1/environment/season-build",
                              {**payload,"native_G_binary":str(self.root/"missing.exe")})
        self.assertEqual(invalid.status_code,422,invalid.text)
        self.assertEqual(invalid.json()["detail"]["code"],
                         "SEASON_NATIVE_G_BINARY_INVALID")
        stage.assert_not_called()
        self.assertEqual(self.post("/api/v1/environment/season-build",
                                   {"game_build":"12.2.0.99999",
                                    "controls":{"class":"paladin"}}).status_code,422)
        self.assertEqual(self.post("/api/v1/environment/season-build",
                                   {"game_build":"../../bad"}).status_code,422)
        self.assertEqual(self.post("/api/v1/environment/season-build",
                                   {"game_build":"12.2.0.99999",
                                    "target_ilevel":1001}).status_code,422)
        self.assertEqual(self.client.post("/api/v1/environment/season-build",
                         json={"game_build":"12.2.0.99999"},
                         headers={"content-type":"application/json"}).status_code,403)

    def test_season_oil_static_source_only_without_executable(self):
        # v296 reuses the season's pinned SimC compiler data, not v269's
        # talent-buffed O Native. An O-only Build must require no executable.
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "auto_native_O_requested":True}
        source={"status":"SOURCE_ONLY_PENDING",
                "environment_ready":False,"environment_installed":False,
                "native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertIsNone(stage.call_args.kwargs["binary"])
        args=stage.call_args.kwargs["fresh_collection_inputs"]
        self.assertTrue(args["auto_native_O_requested"])
        self.assertFalse(args["auto_native_F_requested"])
        self.assertFalse(args["auto_native_G_requested"])
        self.assertFalse(response.json()["environment_ready"])

    def test_web_F_O_only_native_uses_existing_binary_without_G_probe(self):
        payload={"game_build":"12.2.0.99999","target_ilevel":334,
                 "consumable_native_binary":str(self.binary),
                 "auto_native_F_requested":True,
                 "auto_native_O_requested":True}
        source={"status":"SOURCE_ONLY_PENDING",
                "environment_ready":False,"environment_installed":False,
                "native_calls":0}
        with mock.patch.object(web.environment_build,"build_environment",
                               return_value=source) as stage:
            response=self.post("/api/v1/environment/season-build",payload)
        self.assertEqual(response.status_code,200,response.text)
        scope=response.json()["web_environment_scope"]
        self.assertFalse(scope["local_native_G_requested"])
        self.assertTrue(scope["F_O_native_binary_configured"])
        self.assertTrue(scope["auto_native_F_requested"])
        self.assertTrue(scope["auto_native_O_requested"])
        self.assertFalse(scope["environment_ready"])
        kwargs=stage.call_args.kwargs
        self.assertEqual(kwargs["binary"],self.binary.resolve())
        self.assertFalse(kwargs["fresh_collection_inputs"][
            "auto_native_G_requested"])
        self.assertTrue(kwargs["fresh_collection_inputs"][
            "auto_native_O_requested"])
        self.assertIsNone(kwargs["user"])
        self.assertIsNone(kwargs["session_folder"])
        with mock.patch.object(web.environment_build,"build_environment",
                               side_effect=AssertionError("NO_COLLECTION")) as stage:
            bad=self.post("/api/v1/environment/season-build",
                          {**payload,"consumable_native_binary":
                              str(self.root/"missing_simc")})
            self.assertEqual(bad.status_code,422,bad.text)
            self.assertEqual(bad.json()["detail"]["code"],
                             "SEASON_NATIVE_F_O_BINARY_INVALID")
            not_opted=self.post("/api/v1/environment/season-build",
                                {**payload,"auto_native_F_requested":False,
                                 "auto_native_O_requested":False})
            self.assertEqual(not_opted.status_code,422,not_opted.text)
            self.assertEqual(not_opted.json()["detail"]["code"],
                             "SEASON_F_O_BINARY_WITHOUT_MEASUREMENT_SELECTION")
            alternate=self.root/"alternate_simc.exe"
            alternate.write_bytes(b"NOT_EXECUTED")
            mixed=self.post("/api/v1/environment/season-build",
                            {**payload,"native_G_binary":str(alternate)})
            self.assertEqual(mixed.status_code,422,mixed.text)
            self.assertEqual(mixed.json()["detail"]["code"],
                             "SEASON_NATIVE_G_F_O_BINARY_MISMATCH")
            stage.assert_not_called()

    def test_environment_build_fresh_source_routes_before_old_plan(self):
        payload={**self.payload,"current_season_product":False,
                 "fresh_season_build":"12.2.0.99999"}
        fake={"schema":"v216_fresh_source_stage_v1",
              "status":"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
              "environment_ready":False,"environment_installed":False,
              "network_calls_by_stage":10,"native_calls":0,
              "source_stage":{"status":"EXECUTED_AND_SEALED",
                              "reused":False}}
        with mock.patch.object(
                web.environment_build,"collect_wago_new_season_source",
                return_value=fake) as acquire, mock.patch.object(
                self.app.state.jobs,"plan",
                side_effect=AssertionError("PRIOR_SEASON_PLAN_FORBIDDEN")):
            response=self.post("/api/v1/environment/build",payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["status"],fake["status"])
        self.assertTrue(response.json()["normal_build_entry"])
        phase=response.json()["zero_history_build"]
        self.assertEqual(phase["entrypoint"],"v216.build_environment")
        self.assertFalse(phase["history_dependency_required"])
        self.assertFalse(phase["environment_ready"])
        self.assertFalse(phase["user_session_created"])
        validated=sessions.user_scenario(self.controls)
        acquire.assert_called_once_with(
            sessions_root=(self.root/"runs").resolve(),
            expected_game_build="12.2.0.99999",
            representative_request={
                "class":validated["character"]["class"],
                "spec":validated["character"]["spec"],
                "target_ilevel":validated["target"]["ilevel"]},
            g_probe_character={
                "race":validated["character"]["race"],
                "talents":validated["character"]["talents"]},
            simc_revision_hint=self.payload["revision"])
        self.assertFalse((self.root/"runs").exists())
        for endpoint in ("/api/v1/sessions/plan","/api/v1/sessions/start"):
            forbidden=self.post(endpoint,payload)
            self.assertEqual(forbidden.status_code,422,forbidden.text)
            self.assertEqual(forbidden.json()["detail"]["code"],
                             "FRESH_SOURCE_NOT_INSTALLED")
        wrong=self.post("/api/v1/environment/build",
                        {**payload,"fresh_season_build":"../../other"})
        self.assertEqual(wrong.status_code,422)
        self.assertFalse((self.root/"runs").exists())
        unauthorized=self.client.post(
            "/api/v1/environment/build",json=payload,
            headers={"content-type":"application/json"})
        self.assertEqual(unauthorized.status_code,403)

    def test_fury_G_explicit_source_probe_reuses_v216_v277_only(self):
        # An actual Fury user can request ONE original source-measured G;
        # this remains uninstalled, separate from general G/J/F/O and DPS.
        fury=sessions.standard_controls(("warrior","fury"))
        fury["oil_hands"]=[]
        payload={**self.payload,"controls":fury,
                 "fresh_season_build":"12.2.0.99999",
                 "measure_fury_G_source_only":True}
        observed={"normal_build_entry":True,
                  "environment_ready":False,
                  "environment_installed":False,"native_calls":0,
                  "native_G_numeric_source":{
                      "status":"G_NATIVE_NUMERIC_REFERENCE_OBSERVED_JFO_PENDING",
                      "standardized_G":3050}}
        with (mock.patch.object(web.environment_build,"build_environment",
                               return_value=observed) as original,
              mock.patch.object(web.environment_build,
                               "collect_wago_new_season_source",
                               side_effect=AssertionError("OLD_SOURCE_ONLY_PATH"))):
            result=self.post("/api/v1/environment/build",payload)
        self.assertEqual(result.status_code,200,result.text)
        body=result.json()
        self.assertFalse(body["environment_ready"])
        self.assertFalse(body["environment_installed"])
        self.assertTrue(body["fury_G_source_only_requested"])
        self.assertTrue(body["fury_G_numeric_observed_source_only"])
        self.assertFalse(body["fury_G_budget_admitted"])
        self.assertFalse(body["fury_G_user_dps_started"])
        self.assertEqual(body["fury_G_native_new_calls"],0)
        self.assertFalse((self.root/"runs"/"generated").exists())
        args=original.call_args.kwargs
        self.assertEqual(args["binary"],self.binary.resolve())
        self.assertIsNone(args["user"])
        self.assertIsNone(args["source_catalog_path"])
        picked=args["fresh_collection_inputs"]
        self.assertEqual(picked["representative_request"],
                         {"class":"warrior","spec":"fury","target_ilevel":334})
        self.assertEqual(picked["g_probe_character"],{"race":fury["race"]})
        self.assertTrue(picked["auto_native_G_requested"])
        self.assertFalse(picked["auto_native_F_requested"])
        self.assertFalse(picked["auto_native_O_requested"])
        self.assertNotIn("selected_budget_items",picked)
        # No expensive work for non-Fury, manual T or absent source build.
        cases=[
            {**payload,"controls":self.controls},
            {**payload,"controls":{**fury,"final_T":3400}},
            {**payload,"fresh_season_build":None},
        ]
        for user_request in cases:
            with self.subTest(request=user_request["controls"].get("spec")):
                with mock.patch.object(web.environment_build,
                                       "build_environment") as forbidden:
                    denied=self.post("/api/v1/environment/build",user_request)
                    self.assertEqual(denied.status_code,422,denied.text)
                    forbidden.assert_not_called()

    def test_web_environment_build_fills_optional_character_defaults(self):
        payload={**self.payload,"current_season_product":False,
                 "fresh_season_build":"12.2.0.99999"}
        controls=dict(self.controls)
        controls.pop("race");controls.pop("talents")
        payload["controls"]=controls
        with mock.patch.object(
                web.environment_build,"collect_wago_new_season_source",
                return_value={"schema":"v216_fresh_source_stage_v1",
                              "source_stage":{"status":"EXECUTED_AND_SEALED",
                                              "reused":False},
                              "environment_ready":False,
                              "environment_installed":False,
                              "native_calls":0}
                ) as called:
            response=self.post("/api/v1/environment/build",payload)
        self.assertEqual(response.status_code,200,response.text)
        request=called.call_args.kwargs
        self.assertEqual(request["g_probe_character"]["race"],"dwarf")
        self.assertEqual(request["g_probe_character"]["talents"],
                         sessions.source_defaults(
                             ("paladin","retribution"))["talents"])
        self.assertEqual(request["representative_request"]["target_ilevel"],334)

    def test_packaged_v213_catalog_path_is_detected_and_missing_path_falls_back(self):
        jobs=web.LocalJobs(self.root/"runs")
        expected=(pathlib.Path(web.__file__).resolve().parents[1]/
                  "data"/"current_season_source_to_catalog.json")
        original=pathlib.Path.is_file
        def only_catalog_present(path):
            if path.resolve()==expected.resolve():
                return True
            return original(path)
        with mock.patch.object(pathlib.Path,"is_file",only_catalog_present):
            self.assertEqual(jobs.source_catalog_path(),expected)
        def catalog_absent(path):
            if path.resolve()==expected.resolve():
                return False
            return original(path)
        with mock.patch.object(pathlib.Path,"is_file",catalog_absent):
            self.assertIsNone(jobs.source_catalog_path())


    def test_v337_sealed_snapshot_restores_ko_gem_worklist(self):
        """Core v212 reuse without v113 gem context must not shrink names."""
        jobs=web.LocalJobs(self.root/"runs")
        build="12.1.5.70783"
        prior={"environment_ready":True,"environment_installed":True,
               "G":2850,"J":92,"F":165,"B":3107,"T":3107,
               "installed_manifest_sha256":"a"*64}
        sealed_compilation={
            "verified_environment_install":{
                "stage_output_path":"/test/verified-v212.json",
                "manifest_sha256":"a"*64},
            "physical_gem_layout_unadmitted":{
                "ordinary_gem_ids":[280011,280012,280013,280014],
                "special_gem_id":None}}
        def observe(root,game_build,source,*,target_ilevel):
            self.assertEqual(game_build,build)
            self.assertEqual(target_ilevel,334)
            self.assertEqual(source["installed_manifest_sha256"],"a"*64)
            self.assertEqual(source["source_compilation"][
                "physical_gem_layout_unadmitted"]["ordinary_gem_ids"],
                [280011,280012,280013,280014])
            return {"schema":web.official_ko_env.SCHEMA,
                    "status":"VERIFIED_OFFICIAL_NAMES_COMPLETE",
                    "selected_item_count":5,"verified_names":5,
                    "network_calls_now":0,"native_calls_now":0}
        with mock.patch.object(web.official_ko_env,
                               "build_for_environment",
                               side_effect=observe) as checked:
            result=jobs._with_verified_ko_localization(
                build,334,prior,verified_profile_compilation=sealed_compilation)
        checked.assert_called_once()
        self.assertNotIn("source_compilation",result)
        self.assertEqual(result["T"],3107)
        self.assertEqual(result["official_ko_localization"][
                         "selected_item_count"],5)
        self.assertEqual(result["official_ko_localization"][
                         "network_calls_now"],0)

    def test_v335_environment_localization_is_additive_and_read_only(self):
        from runner import v335_environment_official_ko_localization as locale
        build="12.1.5.70783"
        with mock.patch.object(web.official_ko_env,
                               "build_for_environment",
                               side_effect=web.official_ko_env.LocalizationBlocked(
                                   "SIMULATED_OFFICIAL_ITEM_SOURCE_FAILURE")):
            jobs=web.LocalJobs(self.root)
            core={"environment_ready":True,"environment_installed":True,
                  "G":2850,"J":92,"F":165,"B":3107,"T":3107}
            result=jobs._with_verified_ko_localization(build,334,core)
        self.assertEqual(result["B"],3107)
        self.assertTrue(result["environment_ready"])
        self.assertEqual(result["official_ko_localization"]["status"],
                         "OFFICIAL_KO_SOURCE_OR_CACHE_REQUIRES_REVIEW")
        with mock.patch.object(web.official_ko_env.blizzard,
                               "request_json") as request:
            status=self.client.get(
                "/api/v1/environment/official-ko-localization",
                params={"game_build":build},headers=self.headers)
        self.assertEqual(status.status_code,200,status.text)
        self.assertEqual(status.json()["status"],
                         "OFFICIAL_KO_CACHE_NOT_INSTALLED")
        self.assertEqual(status.json()["native_calls_now"],0)
        request.assert_not_called()


    def test_v336_official_game_terms_is_readonly_and_never_changes_user_controls(self):
        from runner import v336_environment_ko_playable_terms as term
        app=web.create_app(root=self.root,token="offline-only-token")
        with mock.patch.object(web.official_playable_terms,"build_for_environment",
                               return_value={"schema":term.SCHEMA,
                                 "status":"CREDENTIALS_UNAVAILABLE_TERMS_PENDING",
                                 "network_calls_now":0,"native_calls_now":0}) as collect:
            jobs=app.state.jobs
            payload=jobs._with_verified_ko_localization(
                "12.1.5.70783",334,
                {"environment_ready":True,"environment_installed":True,
                 "G":2850,"J":92,"F":165,"B":3107,"T":3107,
                 "official_ko_localization":{"schema":web.official_ko_env.SCHEMA,
                                            "status":"VERIFIED_OFFICIAL_NAMES_COMPLETE"}})
        self.assertEqual(payload["T"],3107)
        self.assertEqual(payload["official_ko_terms"]["status"],
                         "CREDENTIALS_UNAVAILABLE_TERMS_PENDING")
        collect.assert_called_once()
        with TestClient(app,base_url="http://127.0.0.1:8765") as client:
            ok=client.get("/api/v1/environment/official-game-terms",
                params={"game_build":"12.1.5.70783"},
                headers={"x-simc-local-token":"offline-only-token",
                         "origin":"http://127.0.0.1:8765"})
            self.assertEqual(ok.status_code,200,ok.text)
            self.assertEqual(len(ok.json()["names"]["spec"]),26)
            self.assertEqual(ok.json()["names"]["spec"]["demonhunter/devourer"],"포식")
            self.assertEqual(ok.json()["native_calls_now"],0)
            denied=client.get("/api/v1/environment/official-game-terms",
                params={"game_build":"../../other"},
                headers={"x-simc-local-token":"offline-only-token",
                         "origin":"http://127.0.0.1:8765"})
            self.assertEqual(denied.status_code,422)

    def test_bootstrap_health_and_all_26_dps_defaults_no_simc(self):
        health=self.client.get("/api/v1/health")
        self.assertEqual(health.status_code,200)
        self.assertEqual(health.json()["supported_dps"],26)
        boot=self.client.get("/api/v1/bootstrap").json()
        self.assertEqual(boot["session_token"],"offline-only-token")
        self.assertEqual(len(boot["supported"]),26)
        defaults=self.client.get("/api/v1/defaults",headers=self.headers)
        self.assertEqual(defaults.status_code,200)
        status_counts={}
        for row in defaults.json()["archetypes"]:
            self.assertEqual(len(row["trinket_ids"]),2)
            self.assertEqual(row["ilevel"],334)
            self.assertEqual(len(row["consumable_choices"]),6)
            scope=row["representative_scope"]
            status_counts[scope]=status_counts.get(scope,0)+1
            expected=("SOURCE_INDEPENDENT_SEASON_CATALOG"
                      if (row["class"],row["spec"]) in
                          web.bootstrap.PURE_PRODUCT_SPECS
                      else "SOURCE_INDEPENDENT_TARGET334_VALIDATED_BATCH")
            self.assertEqual(scope,expected)
        self.assertEqual(status_counts,{
            "SOURCE_INDEPENDENT_TARGET334_VALIDATED_BATCH":24,
            "SOURCE_INDEPENDENT_SEASON_CATALOG":2})
        by_key={(x["class"],x["spec"]):x for x in defaults.json()["archetypes"]}
        self.assertEqual(by_key[("druid","balance")]["race"],"night_elf")
        self.assertEqual(by_key[("evoker","devastation")]["race"],"dracthyr")
        restrictions=defaults.json()["allowed_races_by_spec"]
        self.assertEqual(restrictions["evoker/devastation"],
                         ["dracthyr","dracthyr_visage"])
        self.assertNotIn("mage/frost",restrictions)
        self.assertTrue(all("allowed_races" not in row
                            for row in defaults.json()["archetypes"]))
        self.assertFalse((self.root/"runs").exists())

    def test_web_remains_usable_with_no_legacy_complete_simc_fixtures(self):
        # In a package without the old 24 full SimC source fixtures, the
        # ready/default UI list must still expose both Native-proven pure
        # paths, but may not claim the unavailable legacy paths work.
        original_text=pathlib.Path.read_text
        original_bytes=pathlib.Path.read_bytes
        original_is_file=pathlib.Path.is_file
        seen=[]
        checked=[]
        def is_legacy(path):
            return ("/integration_probes/fixtures/" in
                    str(path).replace(chr(92),"/") and
                    str(path).endswith(".simc"))
        def absent_text(path,*args,**kwargs):
            if is_legacy(path):
                seen.append(str(path))
                raise FileNotFoundError("LEGACY_SOURCE_PROFILE_NOT_INSTALLED")
            return original_text(path,*args,**kwargs)
        def absent_bytes(path,*args,**kwargs):
            if is_legacy(path):
                seen.append(str(path))
                raise FileNotFoundError("LEGACY_SOURCE_PROFILE_NOT_INSTALLED")
            return original_bytes(path,*args,**kwargs)
        def absent_is_file(path,*args,**kwargs):
            if is_legacy(path):
                checked.append(str(path))
                return False
            return original_is_file(path,*args,**kwargs)
        with mock.patch.object(pathlib.Path,"read_text",absent_text), \
             mock.patch.object(pathlib.Path,"read_bytes",absent_bytes), \
             mock.patch.object(pathlib.Path,"is_file",absent_is_file):
            response=self.client.get("/api/v1/defaults",headers=self.headers)
            self.assertEqual(response.status_code,200,response.text)
            data=response.json()
            visible={(r["class"],r["spec"]) for r in data["archetypes"]}
            self.assertEqual(visible,set(sessions.SUPPORTED))
            missing={(r["class"],r["spec"]) for r in
                     data["unavailable_missing_legacy_fixtures"]}
            self.assertEqual(missing,set())
            self.assertEqual(len(checked),0)
            self.assertEqual(seen,[])
            # Character/talent/trinket defaults for all 26 are now
            # available independently; only actual legacy EXECUTION is
            # unavailable when those complete historical files are absent.
            for key in sessions.SUPPORTED:
                source=sessions.standard_controls(key)
                self.assertEqual((source["class"],source["spec"]),key)
            self.assertEqual(seen,[])
            for spec in sorted(visible):
                with self.subTest(spec=spec):
                    payload={**self.payload,
                             "controls":sessions.standard_controls(spec)}
                    with mock.patch.object(web.subprocess,"Popen") as spawn:
                        plan=self.post("/api/v1/sessions/plan",payload)
                        self.assertEqual(plan.status_code,200,plan.text)
                        self.assertEqual(plan.json()["native_calls"],0)
                        spawn.assert_not_called()

    def test_two_pure_local_web_plans_reuse_normal_session_without_native(self):
        for key in sorted(web.bootstrap.PURE_PRODUCT_SPECS):
            with self.subTest(spec=key):
                params={**self.payload,"controls":sessions.standard_controls(key)}
                with mock.patch.object(web.bootstrap,"build",
                                       wraps=web.bootstrap.build) as profile_build:
                    with mock.patch.object(web.subprocess,"Popen") as spawn:
                        response=self.post("/api/v1/sessions/plan",params)
                        spawn.assert_not_called()
                    self.assertEqual(response.status_code,200,response.text)
                    body=response.json()
                    self.assertEqual(body["plan"]["final_T"],3150)
                    self.assertEqual(body["profile_stage"]["status"],
                                     "EXECUTED_AND_SEALED")
                    self.assertTrue(body["profile_stage"]["executed"])
                    folder=self.root/"runs"/body["session_id"]/"generated"
                    self.assertIn("default_actions=1",
                                  (folder/"profile.simc").read_text())
                    self.assertNotIn(web.bootstrap.entry.STAGE_FIELD,
                             json.loads((folder/"manifest.json").read_text()))
                    again=self.post("/api/v1/sessions/plan",params)
                    self.assertEqual(again.status_code,200,again.text)
                    self.assertEqual(again.json()["session_id"],body["session_id"])
                    self.assertEqual(again.json()["profile_stage"]["status"],
                                     "REUSED_VERIFIED")
                    self.assertTrue(again.json()["profile_stage"]["reused"])
                    self.assertFalse(again.json()["profile_stage"]["executed"])
                    self.assertEqual(profile_build.call_count,1)

    def test_legacy_session_without_stage_receipt_remains_resumable(self):
        user=sessions.user_scenario(self.controls)
        _,identity=sessions.session_key(user,self.binary,"7bc1071")
        legacy=dict(identity)
        legacy.pop("profile_stage")
        legacy_key=sessions.sha(sessions.canonical(legacy).encode("utf8"))[:20]
        folder=self.root/"runs"/legacy_key
        generated=folder/"generated"
        generated.mkdir(parents=True)
        (folder/"user.json").write_text(
            sessions.canonical(user)+"\n",encoding="utf8")
        (folder/"V106_SESSION_IDENTITY.json").write_text(
            sessions.canonical(legacy)+"\n",encoding="utf8")
        (generated/"manifest.json").write_text(json.dumps({
            "native_binary":str(self.binary),
            "native_revision":"7bc1071",
            "static_cache_json":None}),encoding="utf8")
        self.assertEqual(self.app.state.jobs.args_for_existing(folder),
                         (self.binary.resolve(),"7bc1071",None))

    def test_host_rebinding_foreign_origin_token_and_cross_site_all_denied(self):
        for host in ("attacker.example:8765","localhost:8765",
                     "127.0.0.1.evil.example:8765"):
            r=self.client.get("/api/v1/bootstrap",headers={"host":host})
            self.assertEqual(r.status_code,403,host)
        self.assertEqual(self.client.get("/api/v1/defaults").status_code,403)
        r=self.client.get("/api/v1/defaults",headers={
            **self.headers,"x-simc-local-token":"incorrect"})
        self.assertEqual(r.status_code,403)
        r=self.client.get("/api/v1/defaults",headers={
            **self.headers,"origin":"http://evil.example"})
        self.assertEqual(r.status_code,403)
        r=self.client.get("/api/v1/defaults",headers={
            **self.headers,"sec-fetch-site":"cross-site"})
        self.assertEqual(r.status_code,403)
        r=self.client.post("/api/v1/sessions/plan",data="hello",
            headers=self.headers|{"content-type":"text/plain"})
        self.assertEqual(r.status_code,415)
        self.assertFalse((self.root/"runs").exists())

    def test_a8_binary_alias_reuses_same_sha_bound_plan_without_native(self):
        original=self.plan()
        alias=self.root/"user_binary_alias.exe"
        try:
            alias.symlink_to(self.binary)
        except (OSError,NotImplementedError) as exc:
            self.skipTest("symlink unavailable: "+str(exc))
        with mock.patch.object(web.subprocess,"Popen",
                side_effect=AssertionError("NATIVE_MUST_NOT_START")) as worker:
            response=self.post("/api/v1/sessions/plan",
                {**self.payload,"binary":str(alias)})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["session_id"],original["session_id"])
        self.assertEqual(response.json()["native_calls"],0)
        worker.assert_not_called()

    def test_a8_alias_planned_session_resumes_without_rebuilding(self):
        alias=self.root/"saved_binary_alias.exe"
        try:
            alias.symlink_to(self.binary)
        except (OSError,NotImplementedError) as exc:
            self.skipTest("symlink unavailable: "+str(exc))
        with mock.patch.object(web.subprocess,"Popen",
                side_effect=AssertionError("NATIVE_MUST_NOT_START")) as worker:
            response=self.post("/api/v1/sessions/plan",
                               {**self.payload,"binary":str(alias)})
            self.assertEqual(response.status_code,200,response.text)
            folder=self.root/"runs"/response.json()["session_id"]
            saved=json.loads((folder/"generated"/"manifest.json")
                             .read_text(encoding="utf8"))
            self.assertEqual(pathlib.Path(saved["native_binary"]),
                             self.binary.resolve())
            recovered=self.app.state.jobs.args_for_existing(folder)
        self.assertEqual(recovered,(self.binary.resolve(),"7bc1071",None))
        worker.assert_not_called()

    def test_plan_builds_real_pinned_paladin_manifest_without_native(self):
        with mock.patch.object(web.subprocess,"Popen") as spawn:
            planned=self.plan()
            spawn.assert_not_called()
        self.assertEqual(planned["status"],"READY_ZERO_NATIVE")
        self.assertEqual(planned["native_calls"],0)
        self.assertEqual(planned["plan"]["base_B"],3150)
        self.assertEqual(sum(planned["plan"]["fixed_O"].values()),32)
        self.assertEqual(planned["plan"]["final_T"],3182)
        self.assertFalse(planned["plan"]["native_called"])
        path=(self.root/"runs"/planned["session_id"])
        self.assertTrue((path/"generated"/"manifest.json").is_file())
        self.assertFalse((path/"generated"/"simc_results").exists())
        self.assertFalse((path/"V106_WORKER_STATE.json").exists())
        status=self.client.get(
            "/api/v1/sessions/"+planned["session_id"]+"/status",
            headers=self.headers)
        self.assertEqual(status.status_code,200)
        self.assertEqual(status.json()["progress"]["completed_jobs"],0)
        self.assertFalse(status.json()["active"])

    def test_current_season_plan_seals_packaged_v212_environment_manifest_zero_native(self):
        builder=SourceToCatalogTests()
        builder.setUpClass()
        season,classification=builder.build_inputs()
        # The source artifact must bind the exact current-season input bytes
        # consumed by the v098 profile supplier and the v181 package.
        for key,name in (("gear","current_season_product_gear_db.json"),
                         ("tier","current_season_tier_itemsets.json"),
                         ("budget","current_season_chmv_consumables.json")):
            season["sha256_by_input"][key]=source_bridge.sha(
                (ROOT/"data"/name).read_bytes())
        source=source_bridge.compile_catalog(
            season,"a"*64,classification,"b"*64)
        package_root=self.root/"SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA"
        data=package_root/"data"
        data.mkdir(parents=True,exist_ok=True)
        source_path=data/"current_season_source_to_catalog.json"
        raw=json.dumps(source,sort_keys=True,ensure_ascii=False,
                       indent=2).encode("utf8")+b"\n"
        source_path.write_bytes(raw)
        source_sha=source_bridge.sha(raw)
        source_meta={
            "path":"data/current_season_source_to_catalog.json",
            "schema":source["schema"],"game_build":source["game_build"],
            "simc_revision":source["simc_revision"],
            "artifact_sha256":source_sha,
            "manifest_sha256":source["manifest_sha256"],
            "native_calls":0,"network_calls":0,
            "automatic_ui_promotion":False,
        }
        package={
            "schema":"v181_windows_local_web_beta_source_package_v1",
            "archive_root":package_root.name,
            "files":[{"path":source_meta["path"],"size":len(raw),
                      "sha256":source_sha}],
            "file_count":1,"source_catalog":source_meta,
        }
        package_path=package_root/"V181_PACKAGE_MANIFEST.json"
        package_path.write_text(json.dumps(package,sort_keys=True,
            ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        jobs=self.app.state.jobs
        payload={**self.payload,"revision":source["simc_revision"],
                 "current_season_product":True}
        with mock.patch.object(jobs,"source_catalog_path",return_value=source_path), \
             mock.patch.object(jobs,"package_manifest_path",return_value=package_path):
            with mock.patch.object(web.subprocess,"Popen") as spawn:
                response=self.post("/api/v1/sessions/plan",payload)
                spawn.assert_not_called()
            self.assertEqual(response.status_code,200,response.text)
            body=response.json()
            # Preserve the prior historical 334 packaged-plan report; only
            # a newly verified v212 install must suppress that old proof.
            self.assertTrue(body["plan"]["v176_26_of_26_base_physical_native"])
            environment=body["environment_manifest"]
            self.assertEqual(environment["status"],"READY_WITH_LIMITATIONS")
            self.assertEqual(environment["windows_package_status"],"VERIFIED")
            self.assertEqual(environment["source_catalog_sha256"],source_sha)
            self.assertEqual(environment["native_calls"],0)
            self.assertEqual(environment["network_calls"],0)
            self.assertIn("ALL_26_ADAPTIVE_PROFILE_NATIVE_ACCEPTANCE",
                          environment["unresolved_dependencies"])
            self.assertEqual(
                environment["profile_supplier_coverage"]
                    ["current_season_profile_supplier_count"],26)
            self.assertFalse(environment["profile_supplier_coverage"]["all_specs_ready"])
            folder=self.root/"runs"/body["session_id"]
            saved=json.loads((folder/"generated"/"environment_manifest.json")
                             .read_text(encoding="utf8"))
            self.assertEqual(saved["manifest_sha256"],environment["manifest_sha256"])
            status=self.client.get("/api/v1/sessions/"+body["session_id"]+"/status",
                                   headers=self.headers)
            self.assertEqual(status.status_code,200,status.text)
            self.assertEqual(status.json()["environment_manifest"],environment)
            self.assertEqual(status.json()["progress"]["native_attempts"],0)
            # Same season and exact source bytes, updated SimC balance binary
            # revision: normal HTTP plan should create a NEW DPS identity
            # without any source recollection or previous session mutation.
            prior_bytes=(folder/"generated"/"environment_manifest.json").read_bytes()
            next_revision="f"*40
            updated=self.post("/api/v1/sessions/plan",
                              {**payload,"revision":next_revision})
            self.assertEqual(updated.status_code,200,updated.text)
            newer=updated.json()
            self.assertNotEqual(newer["session_id"],body["session_id"])
            new_folder=self.root/"runs"/newer["session_id"]
            new_manifest=json.loads((new_folder/"generated"/
                                     "environment_manifest.json").read_text("utf8"))
            self.assertEqual(new_manifest["source_catalog"]["simc_revision"],
                             source["simc_revision"])
            self.assertEqual(new_manifest["dependency_graph"]["fingerprints"][
                             "simc_revision"],next_revision)
            self.assertEqual((folder/"generated"/
                              "environment_manifest.json").read_bytes(),prior_bytes)
            self.assertEqual(source_path.read_bytes(),raw)
            self.assertEqual(newer["environment_manifest"]["native_calls"],0)
            # A changed packaged source invalidates Start/Resume before a
            # worker process is spawned; the status read itself is non-mutating.
            source_path.write_bytes(raw[:-1]+b" ")
            with mock.patch.object(web.subprocess,"Popen") as spawn:
                stale=self.post("/api/v1/sessions/"+body["session_id"]+"/resume")
                spawn.assert_not_called()
            self.assertEqual(stale.status_code,422,stale.text)
            self.assertEqual(stale.json()["detail"]["code"],
                             "V213_SOURCE_CATALOG_CHANGED_AFTER_PLAN")

    def test_environment_build_api_reuses_installed_source_and_seals_incremental_receipt(self):
        builder=SourceToCatalogTests()
        builder.setUpClass()
        season,classification=builder.build_inputs()
        for key,name in (("gear","current_season_product_gear_db.json"),
                         ("tier","current_season_tier_itemsets.json"),
                         ("budget","current_season_chmv_consumables.json")):
            season["sha256_by_input"][key]=source_bridge.sha(
                (ROOT/"data"/name).read_bytes())
        source=source_bridge.compile_catalog(
            season,"a"*64,classification,"b"*64)
        package_root=self.root/"SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA"
        data=package_root/"data"
        data.mkdir(parents=True,exist_ok=True)
        source_path=data/"current_season_source_to_catalog.json"
        raw=json.dumps(source,sort_keys=True,ensure_ascii=False,
                       indent=2).encode("utf8")+b"\n"
        source_path.write_bytes(raw)
        source_sha=source_bridge.sha(raw)
        source_meta={
            "path":"data/current_season_source_to_catalog.json",
            "schema":source["schema"],"game_build":source["game_build"],
            "simc_revision":source["simc_revision"],
            "artifact_sha256":source_sha,
            "manifest_sha256":source["manifest_sha256"],
            "native_calls":0,"network_calls":0,
            "automatic_ui_promotion":False,
        }
        package={
            "schema":"v181_windows_local_web_beta_source_package_v1",
            "archive_root":package_root.name,
            "files":[{"path":source_meta["path"],"size":len(raw),
                      "sha256":source_sha}],
            "file_count":1,"source_catalog":source_meta,
        }
        package_path=package_root/"V181_PACKAGE_MANIFEST.json"
        package_path.write_text(json.dumps(package,sort_keys=True,
            ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        jobs=self.app.state.jobs
        payload={**self.payload,"revision":source["simc_revision"],
                 "current_season_product":True}
        with mock.patch.object(jobs,"source_catalog_path",return_value=source_path), \
             mock.patch.object(jobs,"package_manifest_path",return_value=package_path):
            with mock.patch.object(web.bootstrap,"build",
                                   wraps=web.bootstrap.build) as profile_build:
                with mock.patch.object(web.subprocess,"Popen") as spawn:
                    first=self.post("/api/v1/environment/build",payload)
                    spawn.assert_not_called()
                self.assertEqual(first.status_code,200,first.text)
                first_body=first.json()
                self.assertEqual(first_body["status"],"READY_ZERO_NATIVE")
                self.assertEqual(first_body["environment_build"]["status"],
                                 "READY_WITH_LIMITATIONS")
                self.assertEqual(first_body["environment_build"]["source"]["mode"],
                                 "INSTALLED_VERSIONED_ARTIFACT_ONLY")
                self.assertFalse(first_body["environment_build"]["source"]["refresh_performed"])
                self.assertEqual(first_body["environment_build"]["native_calls"],0)
                self.assertEqual(first_body["environment_build"]["network_calls"],0)
                self.assertEqual(first_body["environment_build"]["cache_mutations"],0)
                self.assertEqual(first_body["profile_stage"]["status"],
                                 "EXECUTED_AND_SEALED")
                self.assertEqual(first_body["environment_build"]["profile_stage"]["status"],
                                 "EXECUTED_AND_SEALED")
                self.assertEqual(first_body["environment_build"]["cache_reuse"]
                                 ["installed_v213_artifact_hits"],1)
                self.assertEqual(first_body["environment_build"]["readiness"]
                                 ["profile_plan_suppliers"]["count"],26)
                components={row["component"]:row["status"]
                            for row in first_body["environment_build"]["steps"]}
                self.assertEqual(components["v191_source_collection"],"REUSED_EMBEDDED")
                self.assertEqual(components["v211_simc_effect_classification"],
                                 "REUSED_EMBEDDED")
                self.assertEqual(components["v213_source_to_catalog"],
                                 "REUSED_PACKAGED_ARTIFACT")
                self.assertEqual(components["v098_target_profile"],
                                 "EXECUTED_AND_SEALED")
                session_id=first_body["session_id"]
                folder=self.root/"runs"/session_id
                receipt_path=folder/"generated"/"environment_build_receipt.json"
                self.assertTrue(receipt_path.is_file())
                saved=json.loads(receipt_path.read_text(encoding="utf8"))
                self.assertEqual(saved["source"]["artifact_sha256"],source_sha)
                self.assertEqual(saved["historical_sessions_preserved"],True)

                second=self.post("/api/v1/environment/build",payload)
                self.assertEqual(second.status_code,200,second.text)
                self.assertEqual(second.json()["session_id"],session_id)
                self.assertEqual(second.json()["profile_stage"]["status"],
                                 "REUSED_VERIFIED")
                self.assertEqual(second.json()["environment_build"]["profile_stage"]["status"],
                                 "REUSED_VERIFIED")
                second_steps={row["component"]:row["status"]
                              for row in second.json()["environment_build"]["steps"]}
                self.assertEqual(second_steps["v098_target_profile"],
                                 "REUSED_VERIFIED_ARTIFACTS")
                third=self.post("/api/v1/environment/build",payload)
                self.assertEqual(third.status_code,200,third.text)
                self.assertEqual(profile_build.call_count,1)
                self.assertEqual(third.json()["environment_build"]["dependency_change"]
                                 ["status"],"INITIAL_ENVIRONMENT")
                self.assertEqual(third.json()["environment_build"]["steps"][-1]["status"],
                                 "COMPILED_IDENTICAL_NO_WRITE")
                self.assertEqual(jobs.args_for_existing(folder),
                                 (self.binary.resolve(),source["simc_revision"],None))
                # Exact worker handoff: no second v098 generator call and
                # the existing v096 runner receives the stage-sealed manifest.
                from tests.test_v106_user_session_controller import fake_native
                with mock.patch.object(
                    sessions,"_installed_source_paths",
                    return_value=(source_path,package_path)
                ), mock.patch.object(
                    web.bootstrap.entry,"run_manifest",
                    return_value=fake_native(0)
                ) as existing_optimizer, mock.patch.object(
                    web.bootstrap,"build",
                    side_effect=AssertionError("V098_BUILD_MUST_BE_SKIPPED")
                ) as duplicate_builder:
                    if hasattr(sessions.os,"startfile"):
                        folder_open=mock.patch.object(sessions.os,"startfile")
                    else:
                        from contextlib import nullcontext
                        folder_open=nullcontext()
                    with folder_open:
                        self.assertEqual(
                            sessions.worker(folder,self.binary,
                                            source["simc_revision"]),0)
                    duplicate_builder.assert_not_called()
                    existing_optimizer.assert_called_once()
                    self.assertEqual(
                        existing_optimizer.call_args.args[0].resolve(),
                        (folder/"generated"/"manifest.json").resolve())
                    self.assertEqual(existing_optimizer.call_args.kwargs,
                                     {"cache_only":False})
                    self.assertTrue((folder/"V106_USER_RESULT.json").exists()
                                    or sessions.paths(folder)["final"].is_file())

                    # Tampering after Plan is blocked by the child before
                    # the optimizer can consume a different profile.
                    profile_file=folder/"generated"/"profile.simc"
                    profile_file.write_bytes(profile_file.read_bytes()+b"\n#tampered")
                    existing_optimizer.reset_mock()
                    self.assertEqual(
                        sessions.worker(folder,self.binary,
                                        source["simc_revision"]),3)
                    existing_optimizer.assert_not_called()
                    self.assertIn("STAGE_OUTPUT_HASH_MISMATCH",
                        json.loads(sessions.paths(folder)["state"].read_text())
                        ["reason"])
                status=self.client.get("/api/v1/environment/"+session_id,
                                        headers=self.headers)
                self.assertEqual(status.status_code,200,status.text)
                self.assertEqual(status.json()["environment_build"]["receipt_sha256"],
                                 third.json()["environment_build"]["receipt_sha256"])
                session_status=self.client.get(
                    "/api/v1/sessions/"+session_id+"/status",headers=self.headers)
                self.assertEqual(session_status.status_code,200,session_status.text)
                self.assertEqual(session_status.json()["environment_build"]["status"],
                                 "READY_WITH_LIMITATIONS")
        blocked_build=self.post("/api/v1/environment/build",{
            **payload,"current_season_product":False})
        self.assertEqual(blocked_build.status_code,422,blocked_build.text)
        self.assertEqual(blocked_build.json()["detail"]["code"],
                         "ENVIRONMENT_BUILD_CURRENT_SEASON_ONLY")

    def test_v893_static_cache_receipt_matches_actual_file_and_reuses_snapshot(self):
        h=web.exact_L
        jobs=self.app.state.jobs
        root=jobs.root
        cache=h.item_cache.empty_cache()
        row={"slot":"back","item_id":12345,"ilevel":334,"options":{}}
        raw=json.dumps({"report_version":"2.0.0","git_revision":"abcdef1",
            "sim":{"players":[{"gear":{"back":{
                "encoded_item":"fixture,id=12345,ilevel=334,source=local",
                "ilevel":334,"crit_rating":10,"haste_rating":5,
                "mastery_rating":0,"versatility_rating":0}}}]}}).encode()
        h.item_cache.merge_native(cache,h.item_cache.native_records(raw))
        target=h.snapshot(root,cache)
        source_bytes=target.read_bytes()
        pointer=target.parent/"latest.json"
        pointer_bytes=pointer.read_bytes()
        with (mock.patch.object(h.item_cache,"load",wraps=h.item_cache.load) as load,
              mock.patch.object(h.os,"replace",wraps=h.os.replace) as replace):
            self.assertEqual(h.snapshot(root,cache),target)
            self.assertEqual(load.call_count,1)
            replace.assert_not_called()
        self.assertTrue(pointer_bytes.endswith(b"\n"))
        self.assertNotIn(b"\r\n",pointer_bytes)
        # The old Windows writer produced exactly this advisory pointer.
        # Reusing the same snapshot must not rewrite it or its source bytes.
        legacy_pointer=pointer_bytes.replace(b"\n",b"\r\n")
        pointer.write_bytes(legacy_pointer)
        with mock.patch.object(h.os,"replace",wraps=h.os.replace) as replace:
            self.assertEqual(h.snapshot(root,cache),target)
            replace.assert_not_called()
        self.assertEqual(pointer.read_bytes(),legacy_pointer)
        self.assertEqual(target.read_bytes(),source_bytes)
        pointer_bytes=legacy_pointer
        staged={"schema":"v208_exact_current_special_static_source_v1",
                "native_calls":0,"special_rows":[row]}
        result={"native_new_calls":0,"cache_reused":1}
        with mock.patch.object(h.item_cache,"check_cache",
                               wraps=h.item_cache.check_cache) as check:
            receipt=h.build_start_receipt(staged,cache,cache,result,target,
                                          self.binary,"abcdef1")
            self.assertEqual(check.call_count,1)
        self.assertEqual(receipt["static_cache"]["sha256"],h.sha(source_bytes))
        self.assertEqual(receipt["selected_specials"][0]["measured_L"]["crit_rating"],10)
        # An otherwise valid but different cache file must not acquire a
        # receipt claiming measured records from the previous cache object.
        alternate=copy.deepcopy(cache)
        alternate["variants"].clear()
        h.item_cache.write_atomic(target,alternate)
        with self.assertRaisesRegex(h.StaticLBlocked,
                                    "V208_RECEIPT_STATIC_CACHE_CONTENT_DRIFT"):
            h.build_start_receipt(staged,cache,cache,result,target,self.binary,"abcdef1")
        with self.assertRaisesRegex(h.StaticLBlocked,"EXISTING_STATIC_L_SNAPSHOT_DRIFT"):
            h.snapshot(root,cache)
        target.write_bytes(source_bytes)
        # Real hydration and cache owner; synthetic preview only. The
        # existing measured row must never trigger a Native subprocess.
        with (mock.patch.object(h.bootstrap,"preview_from_environment_build",
                                return_value=staged) as preview,
              mock.patch.object(h.subprocess,"run",side_effect=AssertionError("NO_NATIVE"))):
            hydrated=h.hydrate({"special_items":[row]},root,self.binary,"abcdef1",
                               existing=target,environment_result={})
            self.assertEqual(hydrated["static_cache_path"],str(target))
            self.assertEqual(hydrated["native_new_calls"],0)
            self.assertEqual(hydrated["cache_reused"],1)
            self.assertEqual(hydrated["start_receipt"],receipt)
            preview.assert_called_once()
        # A real miss has distinct before/after objects; retain both checks
        # and the existing native-JSON2 source attribution.
        miss={"native_new_calls":1,"cache_reused":0,"native_json2_sha256":h.sha(raw)}
        with mock.patch.object(h.item_cache,"check_cache",
                               wraps=h.item_cache.check_cache) as check:
            observed=h.build_start_receipt(staged,h.item_cache.empty_cache(),cache,
                                           miss,target,self.binary,"abcdef1")
            self.assertEqual(check.call_count,2)
        self.assertEqual(observed["selected_specials"][0]["cache_status"],
                         "MISS_NEW_NATIVE_JSON2")
        self.assertEqual(target.read_bytes(),source_bytes)
        self.assertEqual(pointer.read_bytes(),pointer_bytes)

    def test_v1061_actual_static_hydration_keeps_same_season_old_revision_hits(self):
        """Real v046/v208 cache and receipt, current probe misses still pinned."""
        h=web.exact_L
        root=self.app.state.jobs.root
        old_revision="abcdef1"
        revision="1234567"+"b"*33
        row={"slot":"back","item_id":12345,"ilevel":334,"options":{}}
        def native(rev):
            return json.dumps({"report_version":"2.0.0","git_revision":rev,
                "sim":{"players":[{"gear":{"back":{
                    "encoded_item":"fixture,id=12345,ilevel=334,source=local",
                    "ilevel":334,"crit_rating":10,"haste_rating":5,
                    "mastery_rating":0,"versatility_rating":0}}}]}}).encode()
        raw=native(old_revision)
        old=h.item_cache.empty_cache()
        h.item_cache.merge_native(old,h.item_cache.native_records(raw))
        target=h.snapshot(root,old)
        old_bytes=target.read_bytes()
        pointer=target.parent/"latest.json"
        pointer_bytes=pointer.read_bytes()
        staged={"schema":"v208_exact_current_special_static_source_v1",
                "native_calls":0,"special_rows":[row]}
        with (mock.patch.object(h.bootstrap,"preview_from_environment_build",
                                return_value=staged),
              mock.patch.object(h.subprocess,"run",side_effect=AssertionError("NO_NATIVE"))):
            hydrated=h.hydrate({"special_items":[row]},root,self.binary,revision,
                               existing=target,environment_result={})
        receipt=hydrated["start_receipt"]
        hit=receipt["selected_specials"][0]
        self.assertEqual(receipt["simc"]["revision"],revision)
        self.assertEqual(hit["native_json2"]["revision"],old_revision)
        self.assertEqual(hit["native_json2"]["sha256"],h.sha(raw))
        self.assertEqual(hit["cache_status"],"HIT")
        self.assertEqual(hydrated["native_new_calls"],0)
        self.assertEqual(hydrated["cache_reused"],1)
        self.assertEqual(target.read_bytes(),old_bytes)
        self.assertEqual(pointer.read_bytes(),pointer_bytes)
        # Both types of actual miss must use the executing revision.
        for calls in (0,1):
            result={"native_new_calls":calls,"cache_reused":0,
                    "native_json2_sha256":h.sha(raw)}
            with self.assertRaisesRegex(h.StaticLBlocked,
                                        "V208_RECEIPT_NATIVE_JSON2_REVISION_MISMATCH"):
                h.build_start_receipt(staged,h.item_cache.empty_cache(),old,
                                      result,target,self.binary,revision)
        current=h.item_cache.empty_cache()
        current_raw=native(revision)
        h.item_cache.merge_native(current,h.item_cache.native_records(current_raw))
        current_path=root.parent/"current-native-fixture.json"
        h.item_cache.write_atomic(current_path,current)
        for calls in (0,1):
            result={"native_new_calls":calls,"cache_reused":0,
                    "native_json2_sha256":h.sha(current_raw)}
            fresh=h.build_start_receipt(staged,h.item_cache.empty_cache(),current,
                                        result,current_path,self.binary,revision)
            self.assertEqual(fresh["selected_specials"][0]["cache_status"],
                "MISS_NEW_NATIVE_JSON2" if calls else "MISS_REUSED_NATIVE_JSON2")
        # Do not manufacture missing provenance for an older cache.
        for field,value in (("native_revision","invalid"),("native_json_sha256",None),
                            ("artifact","")):
            invalid=copy.deepcopy(old)
            next(iter(invalid["variants"].values()))["metadata"][field]=value
            path=root.parent/"invalid-native-fixture.json"
            h.item_cache.write_atomic(path,invalid)
            with self.assertRaisesRegex(h.StaticLBlocked,
                                        "V208_RECEIPT_NATIVE_JSON2_PROVENANCE_MISSING"):
                h.build_start_receipt(staged,invalid,invalid,
                    {"native_new_calls":0,"cache_reused":1},path,self.binary,revision)

    def test_v1062_static_json2_single_parse_and_original_hash(self):
        """Both ordinary and selected consumers share original-byte provenance."""
        h=web.exact_L
        v=h.item_cache
        revision="abcdef1"
        def gear(item_id,ilevel,crit):
            return {"encoded_item":f"fixture,id={item_id},ilevel={ilevel},source=local",
                    "ilevel":ilevel,"crit_rating":crit}
        rows={"back":gear(12345,334,10),"wrist":gear(12346,331,20),
              "head":gear(12347,334,30)}
        doc={"report_version":"2.0.0","git_revision":revision,
             "sim":{"players":[{"gear":rows,"unrelated_report":"x"*10000}]}}
        raw=json.dumps(doc).encode()
        expected=h.sha(raw)
        with (mock.patch.object(v.json,"loads",wraps=v.json.loads) as parse,
              mock.patch.object(v,"digest",wraps=v.digest) as digest):
            all_records=v.native_records(raw,artifact_id="V208_USER_LOCAL_EXACT_STATIC_L")
            self.assertEqual(parse.call_count,1)
            self.assertEqual([x.args[0] for x in digest.call_args_list
                              if type(x.args[0]) is bytes],[raw])
        self.assertEqual(len(all_records),3)
        self.assertTrue(all(r["metadata"]["native_json_sha256"]==expected
                            for r in all_records))
        selected=[{"slot":"back","item_id":12345,"ilevel":334,"options":{}},
                  {"slot":"wrist","item_id":12346,"ilevel":331,"options":{}}]
        # An unrelated gear record is not a selected-static probe dependency.
        rows["head"]={"unrelated":"not a resolved selected variant"}
        raw_selected=json.dumps(doc).encode()
        with (mock.patch.object(v.json,"loads",wraps=v.json.loads) as parse,
              mock.patch.object(v,"digest",wraps=v.digest) as digest):
            result=h.selected_records(raw_selected,selected,revision)
            self.assertEqual(parse.call_count,1)
            self.assertEqual([x.args[0] for x in digest.call_args_list
                              if type(x.args[0]) is bytes],[raw_selected])
        self.assertEqual(len(result),2)
        self.assertEqual([r["static"] for r in result],
                         [r["static"] for r in all_records if r["observed_slot"] in ("back","wrist")])
        self.assertTrue(all(r["metadata"]["native_json_sha256"]==h.sha(raw_selected)
                            and r["metadata"]["native_revision"]==revision for r in result))
        with self.assertRaisesRegex(h.StaticLBlocked,"SIMC_JSON2_REVISION_NOT_MATCHED"):
            h.selected_records(raw_selected,selected,"1234567")
        with self.assertRaisesRegex(h.StaticLBlocked,"NATIVE_EXACT_SPECIAL_SLOTS_MISSING"):
            h.selected_records(raw_selected,[dict(selected[0],slot="neck")],revision)
        with self.assertRaisesRegex(h.StaticLBlocked,"NATIVE_SPECIAL_ID_ILVL_OPTIONS_MISMATCH"):
            h.selected_records(raw_selected,[dict(selected[0],item_id=99999)],revision)
        with self.assertRaises(v.CacheBlocked):
            v.native_records(raw_selected)

    def test_v1063_auto_static_hydration_loads_verified_snapshot_once(self):
        """Real pointer, hydration and receipt; preserve actual file checks."""
        h=web.exact_L
        root=self.app.state.jobs.root
        revision="abcdef1"
        row={"slot":"back","item_id":12345,"ilevel":334,"options":{}}
        raw=json.dumps({"report_version":"2.0.0","git_revision":revision,
            "sim":{"players":[{"gear":{"back":{
                "encoded_item":"fixture,id=12345,ilevel=334,source=local",
                "ilevel":334,"crit_rating":10}}}]}}).encode()
        cache=h.item_cache.empty_cache()
        h.item_cache.merge_native(cache,h.item_cache.native_records(raw))
        target=h.snapshot(root,cache)
        original=target.read_bytes()
        pointer=target.parent/"latest.json"
        pointer_bytes=pointer.read_bytes()
        staged={"schema":"v208_exact_current_special_static_source_v1",
                "native_calls":0,"special_rows":[row]}
        user={"special_items":[row]}
        with (mock.patch.object(h.bootstrap,"preview_from_environment_build",
                                return_value=staged),
              mock.patch.object(h.item_cache,"load",wraps=h.item_cache.load) as load,
              mock.patch.object(h.subprocess,"run",side_effect=AssertionError("NO_NATIVE"))):
            result=h.hydrate(user,root,self.binary,revision,
                             environment_result={},discover_existing=True)
            self.assertEqual(load.call_count,1)
            self.assertEqual(result["static_cache_path"],str(target))
            self.assertEqual(result["cache_reused"],1)
            self.assertEqual(result["native_new_calls"],0)
            self.assertEqual(result["start_receipt"]["static_cache"]["sha256"],h.sha(original))
        self.assertEqual(target.read_bytes(),original)
        self.assertEqual(pointer.read_bytes(),pointer_bytes)
        # An explicit historical path is still authoritative, not the pointer.
        explicit=root.parent/"explicit-v1063.json"
        explicit.write_bytes(original)
        target.write_text(json.dumps(h.item_cache.empty_cache()),encoding="utf8")
        with (mock.patch.object(h.bootstrap,"preview_from_environment_build",
                                return_value=staged),
              mock.patch.object(h.subprocess,"run",side_effect=AssertionError("NO_NATIVE"))):
            with self.assertRaisesRegex(h.StaticLBlocked,"STATIC_L_SNAPSHOT_CONTENT_CHANGED"):
                h.hydrate(user,root,self.binary,revision,environment_result={},
                          discover_existing=True)
            result=h.hydrate(user,root,self.binary,revision,existing=explicit,
                             environment_result={},discover_existing=True)
            self.assertEqual(result["static_cache_path"],str(explicit))
        self.assertEqual(explicit.read_bytes(),original)
        self.assertEqual(pointer.read_bytes(),pointer_bytes)

    def test_v1063_static_miss_preserves_prior_cache_and_receipt(self):
        """Actual merge and sealed snapshot; Native acquisition is synthetic."""
        h=web.exact_L
        root=self.app.state.jobs.root
        revision="abcdef1"
        old_row={"slot":"back","item_id":12345,"ilevel":334,"options":{}}
        new_row={"slot":"wrist","item_id":12346,"ilevel":331,"options":{}}
        def native(row,crit):
            return json.dumps({"report_version":"2.0.0","git_revision":revision,
                "sim":{"players":[{"gear":{row["slot"]:{
                    "encoded_item":f'fixture,id={row["item_id"]},ilevel={row["ilevel"]},source=local',
                    "ilevel":row["ilevel"],"crit_rating":crit}}}]}}).encode()
        old_raw=native(old_row,10)
        new_raw=native(new_row,20)
        initial=h.item_cache.empty_cache()
        h.item_cache.merge_native(initial,h.item_cache.native_records(old_raw))
        original=h.snapshot(root,initial)
        old_bytes=original.read_bytes()
        old_object=copy.deepcopy(initial)
        new_records=h.selected_records(new_raw,[new_row],revision)
        staged={"schema":"v208_exact_current_special_static_source_v1",
                "native_calls":0,"special_rows":[old_row,new_row],"profile":"fixture"}
        actual_load=h.item_cache.load
        def load(path,*args,**kwargs):
            if pathlib.Path(path)==original:
                return initial
            return actual_load(path,*args,**kwargs)
        with (mock.patch.object(h.bootstrap,"preview_from_environment_build",
                                return_value=staged),
              mock.patch.object(h.item_cache,"load",side_effect=load),
              mock.patch.object(h,"_native_batch",return_value=(new_records,1,h.sha(new_raw))) as batch,
              mock.patch.object(h.subprocess,"run",side_effect=AssertionError("NO_NATIVE"))):
            result=h.hydrate({"special_items":[old_row,new_row]},root,self.binary,
                             revision,existing=original,environment_result={})
            batch.assert_called_once()
        self.assertEqual(initial,old_object)
        self.assertEqual(original.read_bytes(),old_bytes)
        target=pathlib.Path(result["static_cache_path"])
        self.assertNotEqual(target,original)
        merged=actual_load(target)
        self.assertEqual(len(merged["variants"]),2)
        for key,record in initial["variants"].items():
            self.assertEqual(merged["variants"][key],record)
        self.assertEqual(result["native_new_calls"],1)
        self.assertEqual(result["cache_reused"],1)
        receipt=result["start_receipt"]
        self.assertEqual([r["cache_status"] for r in receipt["selected_specials"]],
                         ["HIT","MISS_NEW_NATIVE_JSON2"])
        self.assertEqual(receipt["static_cache"]["sha256"],h.sha(target.read_bytes()))

    def test_plain_installed_trinket_start_reuses_one_verified_environment(self):
        jobs=self.app.state.jobs
        controls=copy.deepcopy(self.controls)
        controls["special_items"]=[]
        controls["embellishments"]=[]
        build="12.1.5.70961"
        sha="a"*64
        params=web.UserRequest(controls=controls,binary=str(self.binary),
            revision="7bc1071",current_season_product=True,
            installed_season_game_build=build,installed_manifest_sha256=sha)
        fresh={"verified_target_ilevel":controls["ilevel"],
               "verified_oil_item_ids_by_hand":{},
               "source_compilation":{"source_catalog_path":str(self.root/"catalog.json"),
                   "verified_environment_install":{"manifest_sha256":sha,
                       "stage_output_path":str(self.root/"installed.json"),
                       "installed_source_game_build":build}}}
        snapshot=str(self.root/"snapshot.json")
        approved={"food":"disabled","potion":"disabled","augmentation":"disabled"}
        acquired={"static_cache_path":snapshot,"native_new_calls":0,"cache_reused":0,
                  "selected_trinket_static":{"native_calls_this_start":1,
                                             "unknown_slots":["trinket2"]}}
        folder=self.root/"runs"/("a"*20)
        env={"fresh_v212_installed_manifest_sha256":sha}
        plan={"class":controls["class"],"spec":controls["spec"],"base_B":3100,
              "fixed_O":dict.fromkeys(web.bootstrap.scenario.STATS,0),"final_T":3100,
              "native_limit":6}
        with (mock.patch.object(web,"_v680_preflight_optional_consumables",
                                return_value=approved) as preflight,
              mock.patch.object(jobs,"load_fresh_profile_for_user",
                                return_value=fresh) as lookup,
              mock.patch.object(web.exact_L,"hydrate_plain_trinkets",
                                return_value=acquired) as hydrate,
              mock.patch.object(web.exact_L,"hydrate",
                                side_effect=AssertionError("NO_SPECIAL_L")),
              mock.patch.object(web.exact_L,"write_start_receipt",
                                side_effect=AssertionError("NO_SPECIAL_L_RECEIPT")),
              mock.patch.object(web.sessions,"store_session",return_value=folder) as store,
              mock.patch.object(web.profile_stage,"build_or_reuse",
                                return_value=({"plan":plan},{"native_calls":0})) as stage,
              mock.patch.object(jobs,"_fresh_environment_summary",return_value=env),
              mock.patch.object(jobs,"_read_environment_build_summary",return_value=None),
              mock.patch.object(jobs,"folder",return_value=folder)):
            # Read-only planning must not initiate the new optional query.
            jobs.plan(params)
            hydrate.assert_not_called()
            self.assertIsNone(store.call_args.args[4])
            preflight.reset_mock()
            lookup.reset_mock()
            store.reset_mock()
            stage.reset_mock()
            actual_folder,actual,environment,receipt=jobs.prepare_with_internal_special_L(params)
            self.assertEqual(actual_folder,folder)
            self.assertEqual(actual,acquired)
            self.assertEqual(environment,env)
            self.assertIsNone(receipt)
            preflight.assert_called_once()
            lookup.assert_called_once()
            hydrate.assert_called_once()
            self.assertIs(hydrate.call_args.kwargs["environment_result"],fresh)
            self.assertEqual(hydrate.call_args.kwargs["season_controls"],approved)
            self.assertEqual(store.call_args.args[4],snapshot)
            self.assertEqual(stage.call_args.kwargs["static_cache"],snapshot)

    def test_v893_plain_start_checks_optional_inputs_once_before_profile(self):
        jobs=self.app.state.jobs
        params=web.UserRequest(controls=copy.deepcopy(self.controls),
            binary=str(self.binary),revision="abcdef1",current_season_product=True)
        # Run actual preparation and plan until the next owner boundary.
        with (mock.patch.object(web,"_v680_preflight_optional_consumables",
                                wraps=web._v680_preflight_optional_consumables) as preflight,
              mock.patch.object(jobs,"default_static_cache",
                    side_effect=web.environment_manifest.EnvironmentBlocked("FIXTURE_STOP_BEFORE_PROFILE")),
              mock.patch.object(web.exact_L,"hydrate",side_effect=AssertionError("NO_HYDRATE"))):
            with self.assertRaises(web.HTTPException) as stop:
                jobs.prepare_with_internal_special_L(params)
            self.assertEqual(stop.exception.detail["code"],"FIXTURE_STOP_BEFORE_PROFILE")
            preflight.assert_called_once()
        # Preserve the pre-hydration approval for any selected equipment
        # capable of initiating exact static Native work.
        params.controls["special_items"]=[{"slot":"back","item_id":159288,"options":{}}]
        with (mock.patch.object(web,"_v680_preflight_optional_consumables",
                    side_effect=web.environment_manifest.EnvironmentBlocked("FIXTURE_OPTION_INVALID")) as preflight,
              mock.patch.object(web.exact_L,"hydrate",side_effect=AssertionError("NO_HYDRATE"))):
            with self.assertRaises(web.HTTPException) as stop:
                jobs.prepare_with_internal_special_L(params)
            self.assertEqual(stop.exception.detail["code"],"FIXTURE_OPTION_INVALID")
            preflight.assert_called_once()

    def test_selected_special_start_seals_v208_receipt_before_worker_launch(self):
        jobs=self.app.state.jobs
        controls=copy.deepcopy(self.controls)
        controls["special_items"]=[{
            "slot":"back","item_id":159288,"options":{}}]
        params=web.UserRequest(
            controls=controls,binary=str(self.binary),revision="7bc1071",
            static_cache=None,current_season_product=True)
        session_id="a"*20
        folder=self.root/"runs"/session_id
        generated=folder/"generated"
        generated.mkdir(parents=True,exist_ok=True)
        (generated/"v098_bootstrap_result.json").write_text(
            json.dumps({"schema":"test"}),encoding="utf8")
        cache_path=self.root/"static-cache.json"
        cache_path.write_text("{}",encoding="utf8")
        receipt_info={
            "schema":"v208_selected_special_start_receipt_v1",
            "path":"start-receipts/v208-start-test.json",
            "receipt_sha256":"a"*64,"native_calls_this_start":0,
            "selected_special_count":1,
        }
        order=[]
        def seal(receipt_folder,bootstrap_result,receipt_path=None,profile_stage_receipt=None):
            self.assertEqual(receipt_folder,folder)
            self.assertEqual(receipt_path,folder/receipt_info["path"])
            self.assertEqual(bootstrap_result,{"schema":"test"})
            order.append("seal")
            return {"status":"READY_WITH_LIMITATIONS",
                    "v208_start_receipt_status":"VERIFIED"}
        def launch(launch_folder):
            self.assertEqual(launch_folder,folder)
            self.assertEqual(order,["seal"])
            order.append("launch")
            return {"session_id":session_id,"status":"WORKER_STARTED"}
        with mock.patch.object(web.exact_L,"hydrate",return_value={
                 "static_cache_path":str(cache_path),"start_receipt":{},
                 "native_new_calls":0,"cache_reused":1}), \
             mock.patch.object(web.exact_L,"write_start_receipt",
                               return_value=receipt_info), \
             mock.patch.object(jobs,"plan",return_value={
                 "session_id":session_id,"environment_manifest":None}), \
             mock.patch.object(jobs,"folder",return_value=folder), \
             mock.patch.object(jobs,"_seal_environment_manifest",side_effect=seal), \
             mock.patch.object(jobs,"launch",side_effect=launch):
            result=jobs.start_with_internal_special_L(params)
        self.assertEqual(order,["seal","launch"])
        self.assertEqual(result["static_L_start_receipt"],receipt_info)
        self.assertEqual(result["environment_manifest"]["v208_start_receipt_status"],
                         "VERIFIED")
        pointer=json.loads((folder/"V208_START_RECEIPT_REF.json").read_text("utf8"))
        self.assertEqual(pointer["receipt_sha256"],"a"*64)

    def test_internal_variant_resume_uses_sealed_identity_not_browser_defaults(self):
        # Developer stage only: browser plan/defaults still expose no variant.
        user=sessions.user_scenario(sessions.standard_controls(
             ("demonhunter","havoc")))
        # Reconstruct a pre-v217 sealed variant, which had no profile-stage
        # receipt. Current v217 sessions MUST require that receipt.
        _, current_identity=sessions.session_key(
            user,self.binary,"7bc1071",
            ordinary_variant="mid2_havoc_leather_feet_v1")
        legacy_identity=dict(current_identity)
        legacy_identity.pop("profile_stage")
        legacy_key=sessions.sha(
            sessions.canonical(legacy_identity).encode("utf8"))[:20]
        folder=self.root/"runs"/legacy_key
        folder.mkdir(parents=True)
        (folder/"user.json").write_text(
            sessions.canonical(user)+"\n",encoding="utf8")
        (folder/"V106_SESSION_IDENTITY.json").write_text(
            sessions.canonical(legacy_identity)+"\n",encoding="utf8")
        web.bootstrap.build(user,folder/"generated",self.binary,"7bc1071",
            ordinary_variant="mid2_havoc_leather_feet_v1")
        jobs=web.LocalJobs(self.root/"runs")
        binary,rev,static=jobs.args_for_existing(folder)
        self.assertEqual(binary,self.binary.resolve())
        self.assertEqual(rev,"7bc1071")
        self.assertIsNone(static)
        self.assertFalse((folder/"generated"/"simc_results").exists())
        browser=self.client.get("/api/v1/defaults",headers=self.headers).json()
        self.assertTrue(all("ordinary_variant" not in r
                            for r in browser["archetypes"]))
        self.assertNotIn("ordinary_variant",self.controls)

    def test_existing_app_local_exact_static_cache_auto_used_only_for_specials(self):
        # Synthetic exact record tests local cache discovery only. This is
        # NOT SimC-validated stat authority or item-effect certification.
        from tests.test_v062_static_budget_bridge import record
        cache=web.bootstrap.cache_mod.empty_cache()
        item={"slot":"chest","item_id":271486,"ilevel":331,
              "options":{"bonus_id":"13848",
                         "redirected_base_stats":"268231"}}
        record(cache,item,{"crit_rating":0,"haste_rating":175,
                           "mastery_rating":0,"versatility_rating":0})
        default=self.root/"static-item-cache.json"
        web.bootstrap.cache_mod.write_atomic(default,cache)
        controls=sessions.standard_controls(("shaman","elemental"))
        controls["ilevel"]=331
        controls["special_items"]=[{k:v for k,v in item.items()
                                   if k!="ilevel"}]
        payload={**self.payload,"controls":controls}
        with mock.patch.object(web.subprocess,"Popen") as launch:
            result=self.post("/api/v1/sessions/plan",payload)
            launch.assert_not_called()
        self.assertEqual(result.status_code,200,result.text)
        data=result.json()
        self.assertTrue(data["static_cache_auto_used"])
        self.assertEqual(data["native_calls"],0)
        folder=self.root/"runs"/data["session_id"]
        manifest=json.loads((folder/"generated"/"manifest.json").read_text())
        self.assertTrue(pathlib.Path(manifest["static_cache_json"])
                        .samefile(default))
        seal=json.loads((folder/"V106_SESSION_IDENTITY.json").read_text())
        self.assertEqual(seal["static_cache_sha256"],
                         sessions.sha(default.read_bytes()))
        self.assertEqual(self.post("/api/v1/sessions/plan",payload)
                         .json()["session_id"],data["session_id"])
        restored=self.client.get("/api/v1/sessions/"+
            data["session_id"]+"/inputs",headers=self.headers)
        self.assertEqual(restored.status_code,200,restored.text)
        self.assertTrue(pathlib.Path(restored.json()["static_cache"])
                        .samefile(default))
        # Manual override remains the exact prior contract.
        explicit=self.root/"explicit-cache.json"
        web.bootstrap.cache_mod.write_atomic(explicit,cache)
        override=self.post("/api/v1/sessions/plan",
                    {**payload,"static_cache":str(explicit)})
        self.assertEqual(override.status_code,200,override.text)
        self.assertFalse(override.json()["static_cache_auto_used"])
        # Same bytes use the exact same sealed identity; a changed PATH
        # must not silently create a new run or rewrite its manifest.
        self.assertEqual(data["session_id"],
                         override.json()["session_id"])
        self.assertEqual(json.loads((folder/"generated"/"manifest.json")
                         .read_text())["static_cache_json"],
                         manifest["static_cache_json"])
        # If no special was selected, NEVER inject any cache / alter the
        # ordinary user's historical sealed session identity.
        ordinary=self.post("/api/v1/sessions/plan",
                    {**payload,"controls":{**controls,"special_items":[]}})
        self.assertEqual(ordinary.status_code,200,ordinary.text)
        self.assertFalse(ordinary.json()["static_cache_auto_used"])
        self.assertIsNone(json.loads((self.root/"runs"/
            ordinary.json()["session_id"]/"generated"/"manifest.json")
            .read_text())["static_cache_json"])

    def test_default_static_cache_missing_exact_L_fails_closed_without_native(self):
        from tests.test_v062_static_budget_bridge import record
        cache=web.bootstrap.cache_mod.empty_cache()
        record(cache,{"slot":"chest","item_id":271486,"ilevel":331,
            "options":{"bonus_id":"13848","redirected_base_stats":"268231"}},
            {"crit_rating":0,"haste_rating":175,
             "mastery_rating":0,"versatility_rating":0})
        web.bootstrap.cache_mod.write_atomic(
            self.root/"static-item-cache.json",cache)
        controls=sessions.standard_controls(("shaman","elemental"))
        controls["ilevel"]=344
        controls["special_items"]=[{"slot":"chest","item_id":271486,
            "options":{"bonus_id":"13848","redirected_base_stats":"268231"}}]
        with mock.patch.object(web.subprocess,"Popen") as launch:
            response=self.post("/api/v1/sessions/plan",
                {**self.payload,"controls":controls})
            launch.assert_not_called()
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()["detail"]["code"],
                         "SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT")

    def test_exact_special_L_precheck_returns_only_known_safe_codes(self):
        reference=web.bootstrap.oil_mod.reference_path
        expected=(
            reference.ReferenceNativeBlocked(
                "SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT"),
            reference.ReferenceNativeBlocked(
                "REFERENCE_FIXED_L_CONSTRAINT_UNRESOLVED"),
            reference.statics.BudgetBlocked(
                "SELECTED_SPECIAL_FLOOR_UNFEASIBLE"),
        )
        for exc in expected:
            with self.subTest(code=str(exc)):
                response=web.blocked(exc)
                self.assertEqual(response.status_code,422)
                self.assertEqual(response.detail,{"code":str(exc)})
        secret=reference.ReferenceNativeBlocked(
            "UNEXPECTED_PATH_C:/private/profile.simc")
        safe=web.blocked(secret)
        self.assertEqual(safe.status_code,409)
        self.assertEqual(safe.detail["code"],"LOCAL_SESSION_PRECHECK_BLOCKED")
        self.assertNotIn("private",str(safe.detail))

    def test_invalid_user_rejected_without_new_native_or_extra_session(self):
        data=copy.deepcopy(self.payload)
        data["controls"]["spec"]="protection"
        response=self.post("/api/v1/sessions/plan",data)
        self.assertEqual(response.status_code,422)
        self.assertEqual(response.json()["detail"]["code"],
                         "V106_DPS_ARCHETYPE_NOT_READY")
        self.assertFalse((self.root/"runs").exists())
        data=self.payload|{"unexpected":"not_allowed"}
        self.assertEqual(self.post("/api/v1/sessions/plan",data).status_code,422)

    def test_start_resume_duplicate_guard_and_deferred_cancel_no_real_simc(self):
        planned=self.plan()
        sid=planned["session_id"]
        child=mock.Mock()
        child.poll.return_value=None
        with mock.patch.object(web.subprocess,"Popen",return_value=child) as spawn:
            r=self.post("/api/v1/sessions/"+sid+"/resume")
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["status"],"WORKER_STARTED")
            self.assertEqual(r.json()["native_attempt_ceiling_cumulative"],6)
            self.assertTrue(r.json()["new_native_execution_permitted"])
            argv=spawn.call_args.args[0]
            self.assertEqual(argv[0],sys.executable)
            self.assertIn("v106_user_session_controller.py",argv[1])
            self.assertIn("--session",argv)
            self.assertNotIn("--cache-only",argv)
            self.assertEqual(self.post("/api/v1/sessions/"+sid+"/resume").status_code,
                             409)
            state=self.client.get("/api/v1/sessions/"+sid+"/status",
                                  headers=self.headers).json()
            self.assertTrue(state["active"])
            cancel=self.post("/api/v1/sessions/"+sid+"/cancel")
            self.assertEqual(cancel.status_code,200)
            self.assertIn("AFTER_CURRENT_NATIVE",cancel.json()["status"])
            self.assertTrue((self.root/"runs"/sid/"generated"/"CANCEL").is_file())
            spawn.assert_called_once()
        child.poll.return_value=0
        self.assertEqual(self.post("/api/v1/sessions/"+sid+"/cancel").status_code,409)

    def test_v861_recent_session_summary_distinguishes_saved_budget_and_combat(self):
        """Reuse sealed user bytes; no new Native, file writes or private fields."""
        sid=self.plan()["session_id"]
        root=self.root/"runs"
        folder=root/sid
        original=json.loads((folder/"V106_SESSION_IDENTITY.json").read_text("utf8"))
        def fixture(final,combat):
            # Index-only historic fixtures, not executable session plans.
            identity=copy.deepcopy(original)
            user=identity["user"]
            if final=="missing":user["target"].pop("final_T",None)
            else:user["target"]["final_T"]=final
            user["combat"]=combat
            key=sessions.sha(sessions.canonical(identity).encode("utf8"))[:20]
            d=root/key;d.mkdir()
            (d/"V106_SESSION_IDENTITY.json").write_text(json.dumps(identity),encoding="utf8")
            (d/"user.json").write_text(json.dumps(user),encoding="utf8")
            return key
        manual=fixture(3500,{"targets":5,"duration_seconds":180,"raid_buffs":True})
        old=fixture("missing",{"targets":True,"duration_seconds":"300"})
        before={str(p):p.read_bytes() for p in root.rglob("*") if p.is_file()}
        with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
            response=self.client.get("/api/v1/sessions",headers=self.headers)
        self.assertEqual(response.status_code,200,response.text)
        data=response.json()
        self.assertTrue(data["read_only"])
        self.assertEqual(data["native_calls_now"],0)
        items={x["session_id"]:x for x in data["sessions"]}
        self.assertIsNone(items[sid]["requested_final_T"])
        self.assertEqual(items[sid]["combat_targets"],1)
        self.assertEqual(items[sid]["combat_duration_seconds"],300)
        self.assertEqual(items[manual]["requested_final_T"],3500)
        self.assertEqual(items[manual]["combat_targets"],5)
        self.assertEqual(items[manual]["combat_duration_seconds"],180)
        for key in ("requested_final_T","combat_targets","combat_duration_seconds"):
            self.assertNotIn(key,items[old])
        for item in items.values():
            self.assertFalse(set(item)&{"user","talents","race","binary","trinkets",
                                        "options","static_cache","combat"})
        self.assertEqual(before,{str(p):p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_v622_recent_sessions_uses_sealed_v293_completed_vs_paused_status(self):
        """Normal browser long-run results belong to V291, not legacy V106."""
        import hashlib
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        longrun=web.longrun_sessions
        manifest=folder/"generated"/"manifest.json"
        self.assertTrue(manifest.is_file())
        config={"schema":longrun.SCHEMA,"native_budget":64,
                "manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest()}
        longrun.config_path(folder).write_text(
            json.dumps(config),encoding="utf8")
        result_dir=longrun.stage_path(folder,64)/"simc_results"
        result_dir.mkdir(parents=True,exist_ok=True)
        (result_dir/"V291_RESULT.json").write_text(
            '{"status":"BUDGET_EXHAUSTED"}',encoding="utf8")
        worker=longrun.worker_state_path(folder)
        progress=result_dir/"V291_PROGRESS.json"

        def recorded(status,completed):
            progress.write_text(json.dumps({
                "status":status,"completed_cases":completed,
                "native_attempts_cumulative":completed}),encoding="utf8")
            worker.write_text(json.dumps({
                "schema":longrun.SCHEMA,"status":status}),encoding="utf8")
            with mock.patch.object(web.subprocess,"Popen",
                                   side_effect=AssertionError("NO_NATIVE")):
                response=self.client.get("/api/v1/sessions",headers=self.headers)
            self.assertEqual(response.status_code,200,response.text)
            self.assertTrue(response.json()["read_only"])
            self.assertEqual(response.json()["native_calls_now"],0)
            matches=[x for x in response.json()["sessions"]
                     if x["session_id"]==sid]
            self.assertEqual(len(matches),1)
            self.assertEqual(matches[0]["recorded_status"],status)
            self.assertEqual(matches[0]["updated_unix"],
                             int(worker.stat().st_mtime))
            return matches[0]

        self.assertTrue(recorded("BUDGET_EXHAUSTED",64)["result_saved"])
        # V291_RESULT can persist after cancellation or a failed resume.
        self.assertFalse(recorded("PAUSED_USER_CANCEL",4)["result_saved"])
        self.assertFalse(recorded("BLOCKED_OR_PARTIAL",4)["result_saved"])
        self.assertTrue((result_dir/"V291_RESULT.json").is_file())

    def test_v1084_history_preview_is_bounded_advisory_and_opt_in(self):
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        lr=web.longrun_sessions
        manifest=folder/"generated"/"manifest.json"
        lr.config_path(folder).write_text(json.dumps({
            "schema":lr.SCHEMA,"native_budget":64,
            "manifest_sha256":web.hashlib.sha256(manifest.read_bytes()).hexdigest()
        }),encoding="utf8")
        output=lr.stage_path(folder,64)/"simc_results"
        output.mkdir(parents=True,exist_ok=True)
        report_path=output/"V291_RESULT.json"
        progress=output/"V291_PROGRESS.json"
        worker=lr.worker_state_path(folder)
        keys=("crit_rating","haste_rating","mastery_rating","versatility_rating")
        ratings=dict(zip(keys,(769,933,1141,317)))
        report={"schema":lr.durable.SCHEMA,"status":"BUDGET_EXHAUSTED",
                "completed_cases":64,"confidence_for_display":0.95,
                "no_global_optimum_proof":True,
                "summary":{"final_T":3160,"underlying_B":3160,
                    "fixed_O":dict.fromkeys(keys,0),"observed_best_T":ratings,
                    "observed_best_dps":185303.2,"observed_best_sem":287.14,
                    "observed_unique_targets":56,"material_alternatives":[]}}
        report_path.write_text(json.dumps(report),encoding="utf8")
        def record(status,count):
            progress.write_text(json.dumps({"status":status,
                "completed_cases":count,"native_attempts_cumulative":count}),encoding="utf8")
            worker.write_text(json.dumps({"schema":lr.SCHEMA,"status":status}),encoding="utf8")
        def get(summary=True):
            url="/api/v1/sessions"+("?include_summary=true" if summary else "")
            before={str(p):p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")), \
                 mock.patch.object(lr,"result_context",side_effect=AssertionError("NO_CONTEXT")), \
                 mock.patch.object(lr.durable,"_load_journal",side_effect=AssertionError("NO_JOURNAL")):
                response=self.client.get(url,headers=self.headers)
            self.assertEqual(response.status_code,200,response.text)
            self.assertTrue(response.json()["read_only"])
            self.assertEqual(response.json()["native_calls_now"],0)
            self.assertEqual(before,{str(p):p.read_bytes() for p in folder.rglob("*") if p.is_file()})
            return next(row for row in response.json()["sessions"] if row["session_id"]==sid)
        record("BUDGET_EXHAUSTED",64)
        self.assertNotIn("result_preview",get(False))
        row=get()
        self.assertEqual(row["result_preview"],{
            "state":"MATCHING_RECORDED_STATE","source":"V291_RESULT",
            "report_status":"BUDGET_EXHAUSTED","completed_cases":64,
            "final_T":3160,"absolute_rating_T":ratings,
            "observed_dps_mean":185303.2,"simc_sem":287.14})
        choices=row["selection_preview"]["choices"]
        self.assertEqual(choices["trinket1"]["state"],"REQUESTED")
        self.assertEqual(row["selection_preview"]["source"],"SEALED_USER_INTENT")
        self.assertFalse(set(row)&{"user","talents","options","trinkets","binary"})
        record("BLOCKED_OR_PARTIAL",64)
        self.assertEqual(get()["result_preview"]["state"],"PREVIOUS_SAVED_OBSERVATION")
        record("BUDGET_EXHAUSTED",63)
        self.assertEqual(get()["result_preview"]["state"],"PREVIOUS_SAVED_OBSERVATION")
        with mock.patch.object(web.LocalJobs,"is_active",return_value=True):
            self.assertEqual(get()["result_preview"],{"state":"ACTIVE_NOT_READ"})
        report["summary"]["observed_best_dps"]=float("nan")
        report_path.write_text(json.dumps(report),encoding="utf8")
        self.assertEqual(get()["result_preview"],{"state":"DETAIL_REQUIRED"})
        report_path.write_bytes(b"x"*524289)
        self.assertEqual(get()["result_preview"],{"state":"DETAIL_REQUIRED"})
        report_path.unlink()
        self.assertEqual(get()["result_preview"],{"state":"NOT_RECORDED"})

    def test_best_observation_export_exact_pair_and_readonly_boundary(self):
        import hashlib,io,zipfile
        lr=web.longrun_sessions
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        lr.config_path(folder).write_text(json.dumps({
            "schema":lr.SCHEMA,"native_budget":64,
            "manifest_sha256":lr.source_identity(folder)}),encoding="utf8")
        output=lr.stage_path(folder,64)/"simc_results"
        identity=json.loads((folder/"V106_SESSION_IDENTITY.json").read_text("utf8"))
        user=identity["user"]
        ratings=dict(zip(lr.durable.scenario.STATS,(769,933,1141,317)))
        # Two observations of same target, use higher-iteration row, not
        # latest filename or largest DPS across individual raw observations.
        rows=[]
        for i,n,dps in ((0,56,190000),(1,320,185303.2)):
            case=lr.durable.case_folder(output,i);case.mkdir(parents=True)
            raw=("talents="+user["character"]["talents"]+"\niterations="+str(n)+"\n").encode()
            native=json.dumps({"synthetic_test":True,"iterations":n}).encode()
            h=lambda x:hashlib.sha256(x).hexdigest()
            key=str(i+1)*64
            row={"index":i,"iterations":n,"phase":"scout" if i==0 else "precision",
                 "final_T":ratings,"case_key":key,"input_sha256":h(raw),
                 "native_sha256":h(native),"dps_mean":dps,"dps_sem":287.14,"samples":n}
            receipt={"status":"PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT",
                "target":ratings,"case_key":key,"iterations":n,"input_sha256":h(raw),
                "native_json_sha256":h(native),"dps_mean":dps,"dps_sem":287.14,
                "dps_samples":n,"simc_binary_sha256":identity["simc_binary_sha256"],
                "native_revision":"7bc1071"}
            (case/"input.simc").write_bytes(raw);(case/"result.json").write_bytes(native)
            (case/"native_receipt.json").write_text(json.dumps(receipt),encoding="utf8")
            rows.append(row)
        (output/"V291_JOURNAL.jsonl").write_text(
            "".join(json.dumps(r)+"\n" for r in rows),encoding="utf8")
        report={"status":"BUDGET_EXHAUSTED","completed_cases":2,
            "native_attempts_cumulative":2,"confidence_for_display":0.95,
            "no_global_optimum_proof":True,
            "summary":{"final_T":3160,"underlying_B":3160,
              "fixed_O":dict.fromkeys(ratings,0),"observed_best_T":ratings,
              "observed_best_dps":185303.2,"observed_best_sem":287.14,
              "observed_unique_targets":1,"material_alternatives":[]}}
        (output/"V291_RESULT.json").write_text(json.dumps(report),encoding="utf8")
        url="/api/v1/sessions/"+sid+"/longrun/export-best"
        params={"case_key":rows[1]["case_key"],"native_calls":2}
        before={str(p):p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
            res=self.client.get(url,params=params,headers=self.headers)
        self.assertEqual(res.status_code,200,res.text if res.status_code!=200 else "")
        self.assertEqual(res.headers["content-type"],"application/zip")
        with zipfile.ZipFile(io.BytesIO(res.content)) as z:
            self.assertEqual(set(z.namelist()),{"input.simc","result.json","observation.json"})
            for name in ("input.simc","result.json"):
                self.assertEqual(z.read(name),(case/name).read_bytes())
            meta=json.loads(z.read("observation.json"))
            self.assertEqual(meta["case_index"],1)
            self.assertEqual(meta["sha256"]["result.json"],rows[1]["native_sha256"])
            self.assertEqual(meta["native_calls_now"],0)
        self.assertEqual(before,{str(p):p.read_bytes() for p in folder.rglob("*") if p.is_file()})
        self.assertEqual(self.client.get(url,params=params).status_code,403)
        self.assertEqual(self.client.get(url,params={**params,"case_key":rows[0]["case_key"]},
                                        headers=self.headers).status_code,409)
        with mock.patch.object(web.LocalJobs,"is_active",return_value=True):
            self.assertEqual(self.client.get(url,params=params,headers=self.headers).json()["detail"]["code"],
                             "RESULT_EXPORT_RUNNING")
        (case/"result.json").write_bytes(b"tampered")
        self.assertEqual(self.client.get(url,params=params,headers=self.headers).json()["detail"]["code"],
                         "RESULT_EXPORT_NATIVE_HASH_MISMATCH")
        (case/"result.json").unlink()
        self.assertEqual(self.client.get(url,params=params,headers=self.headers).json()["detail"]["code"],
                         "RESULT_EXPORT_NATIVE_MISSING")

    def test_v1096_saved_selected_budget_context_keeps_internal_B_distinct(self):
        import v293_local_longrun_session as lr
        # Use a real generated v061 scenario, not a hand-written substitute.
        sid=self.plan()["session_id"]
        cfg=json.loads((self.root/"runs"/sid/"generated"/"scenario.json").read_text("utf8"))
        s=lr.durable.scenario
        cfg["target"].update(mode="manual_total",manual_total=3128,
                             manual_total_scope=s.MANUAL_TOTAL_SCOPE)
        cfg["consumables"].update(gem_budget_J=115,flask_budget_F=165,
                                  weapon_temporary="test_oil")
        O=dict.fromkeys(s.STATS,0)
        O["crit_rating"]=16
        O["haste_rating"]=16
        cfg["consumables"]["weapon_temporary_fixed_rating"]=O
        normalized=s.normalize(cfg)
        binding={"schema":"v435_selected_fresh_session_key_preview_v1",
                 "v434_scenario_digest":normalized["scenario_digest"],
                 "v434_source_profile_sha256":cfg["source"]["profile_sha256"]}
        identity={"v435_selected_source_identity":binding}
        user={"target":{"ilevel":cfg["target"]["ilevel"],"final_T":None}}
        result={"base_B":3128,"final_T":3160,"fixed_O":O}
        project=lr.selected_saved_budget_context
        p=project(cfg,identity,user,result)
        self.assertEqual(p["mode"],"AUTO_ILEVEL")
        self.assertEqual(p["residual_B_minus_J_F"],2848)
        self.assertEqual(p["residual_basis"],"EFFECTIVE_G_BUDGET_INCLUDES_E")
        self.assertFalse(p["reference_G_exact"])
        self.assertFalse(p["reference_delta_attributed"])
        manual={"target":dict(user["target"],final_T=3160)}
        p=project(cfg,identity,manual,result)
        self.assertEqual(p["mode"],"MANUAL_FINAL_T")
        self.assertEqual(p["residual_basis"],"MANUAL_REMAINING_BUDGET_NOT_MEASURED_G")
        self.assertIsNone(project(cfg,identity,
            {"target":dict(user["target"],final_T=3162)},result))
        self.assertIsNone(project(cfg,identity,user,dict(result,base_B=3130)))
        self.assertIsNone(project(cfg,identity,user,dict(result,final_T=3162)))
        self.assertIsNone(project(cfg,identity,user,dict(result,fixed_O=dict.fromkeys(s.STATS,0))))
        changed=copy.deepcopy(cfg)
        changed["consumables"]["gem_budget_J"]=116
        self.assertIsNone(project(changed,identity,user,result))
        self.assertIsNone(project(cfg,{},user,result))
        self.assertIsNone(project({},identity,user,result))

    def test_v1095_accepted_native_input_choices_never_infer_inherent_or_default(self):
        import v293_local_longrun_session as lr
        project=lr.accepted_input_choices
        p=project({"flask":"actual_flask_3","potion":"disabled",
                   "trinket1":"example,id=123456,ilevel=334",
                   "trinket2":"other,id=234567,ilevel=334",
                   "chest":"craft,id=345678,embellishment=lining,crafted_stats=32/36",
                   "feet":"inherent,id=456789,bonus_id=777"})
        self.assertEqual(p["source"],"RECEIPT_BOUND_NATIVE_INPUT")
        self.assertFalse(p["independent_effect_verification"])
        self.assertEqual(p["inherent_embellishment_status"],"NOT_CLASSIFIED")
        self.assertEqual(p["explicit_embellishment_count"],1)
        self.assertEqual(p["choices"],{
            "flask":{"state":"INPUT_TOKEN","token":"actual_flask_3"},
            "potion":{"state":"INPUT_DISABLED","token":"disabled"},
            "trinket1":{"state":"INPUT_ITEM","item_id":123456},
            "trinket2":{"state":"INPUT_ITEM","item_id":234567},
            "embellishment1":{"state":"INPUT_EXPLICIT_EMBELLISHMENT",
                "slot":"chest","item_id":345678,"token":"lining"},
            "embellishment2":{"state":"UNKNOWN"}})
        p=project({"flask":"source_default","potion":"invalid token",
                   "trinket1":"x,id=1,id=2","trinket2":"x,id=0",
                   "chest":"x,id=3,embellishment=a,embellishment=b",
                   "feet":"x,id=4,bonus_id=123"})
        self.assertTrue(all(x=={"state":"UNKNOWN"} for x in p["choices"].values()))
        p=project({slot:"x,id=1,embellishment=lining"
                   for slot in ("chest","feet","head")})
        self.assertEqual(p["explicit_embellishment_count"],3)
        self.assertEqual(p["choices"]["embellishment1"],{"state":"UNKNOWN"})
        self.assertEqual(p["choices"]["embellishment2"],{"state":"UNKNOWN"})

    def test_v1084_history_projection_only_reads_returned_records(self):
        sid=self.plan()["session_id"]
        root=self.root/"runs"
        identity=json.loads((root/sid/"V106_SESSION_IDENTITY.json").read_text("utf8"))
        for i in range(50):
            doc=copy.deepcopy(identity)
            doc["user"]["target"]["final_T"]=3000+i
            key=sessions.sha(sessions.canonical(doc).encode("utf8"))[:20]
            d=root/key;d.mkdir()
            (d/"V106_SESSION_IDENTITY.json").write_text(json.dumps(doc),encoding="utf8")
            (d/"user.json").write_text(json.dumps(doc["user"]),encoding="utf8")
        jobs=web.LocalJobs(root)
        with mock.patch.object(jobs,"history_result_preview",return_value={"state":"NOT_RECORDED"}) as read:
            plain=jobs.recent_sessions()
            read.assert_not_called()
            self.assertEqual(len(plain["sessions"]),48)
            enriched=jobs.recent_sessions(include_summary=True)
            self.assertEqual(read.call_count,48)
            self.assertEqual([c.args[0].name for c in read.call_args_list],
                             [r["session_id"] for r in enriched["sessions"]])
            self.assertEqual([r["session_id"] for r in plain["sessions"]],
                             [r["session_id"] for r in enriched["sessions"]])
        choices=web.LocalJobs.history_selection_preview({
            "consumable_choices":{"flask":"source_default","potion":"disabled"},
            "embellishments":[{"options":{"embellishment":"123"}}],
            "trinkets":[{"slot":"trinket2","item_id":123456}]})
        self.assertEqual(choices["embellishment_scope"],"EXPLICIT_CRAFTED_ROWS_ONLY")
        self.assertEqual(choices["choices"],{
            "flask":{"state":"REQUESTED_DEFAULT","token":"source_default"},
            "potion":{"state":"REQUESTED_DISABLED","token":"disabled"},
            "trinket1":{"state":"UNKNOWN"},
            "trinket2":{"state":"REQUESTED","item_id":123456},
            "embellishment1":{"state":"REQUESTED","token":"123"},
            "embellishment2":{"state":"NO_REQUESTED_CRAFTED_ROW"}})

    def test_v895_verified_torn_journal_tail_recovers_without_native(self):
        import hashlib,json,pathlib,tempfile,types
        from unittest import mock
        import v291_durable_multiscale_native_runner as d
        import v065_original_scheduler_native_bridge as e
        import v293_local_longrun_session as lr
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td); binary=root/'simc';binary.write_bytes(b'fixture')
            stats=d.scenario.STATS; oil=dict.fromkeys(stats,0)
            identity={'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
                'revision':'abcdef1','scout_iterations':56,'confirm_iterations':320,
                'base_B':3000,'approved_final_T':3000,'oil_vector':oil}
            context={'schema':d.adaptive.SCHEMA,'status':'READY_TO_SELECT_B_SCOUT_WITH_FINAL_T_NATIVE',
                'identity':identity,'bundle':{'prepared':{'scenario':{'scenario':{
                    'runtime':{'max_native_calls':12}},'budget':{'F':0}}}}}
            # Mock only upstream source context construction; real v290 planning,
            # v291 pending/journal, v065, v064, v091 and result summary execute.
            def request(_ctx,target,_flask,dest,*,phase):
                n=56 if phase=='scout' else 320
                body='iterations='+str(n)+'\njson2='+str(dest)+'\n'
                return {'schema':e.evaluator.SCHEMA,'rating_semantics':'STATIC_CHMV_C_V1',
                    'case_key':d.digest({'target':target,'n':n}),'target':target,'iterations':n,
                    'input':body,'input_sha256':hashlib.sha256(body.encode()).hexdigest(),
                    'simc_binary_sha256':identity['binary_sha256'],'native_revision':'abcdef1',
                    'scenario_digest':'a'*64,'raw_gear_override':target,
                    'static_flask_F_vector':oil,'json2_location':str(dest),
                    'v092_base_target':target,'v092_fixed_O':oil,'v092_base_B':3000,
                    'v092_final_T':3000,'v091_expected_temporary_enchant':None,
                    'v091_oil_hands':[],'v091_declaration_O':oil}
            raw=json.dumps({'report_version':'2.0.0','git_revision':'abcdef1','sim':{
                'options':{'seed':123},'players':[{'temporary_enchant':None,
                'collected_data':{'buffed_stats':{'stats':dict.fromkeys(stats,750)},
                  'dps':{'count':56,'mean':123456.0,'mean_std_dev':120.0}}}]}}).encode()
            def native(cmd,**kwargs):
                src=pathlib.Path(cmd[1]); out=src.parent/'result.json';out.write_bytes(raw)
                return types.SimpleNamespace(returncode=0,stdout=b'complete',stderr=b'')
            original_append=d._append_journal
            def interrupted(dest,row):
                if row['index']==0:return original_append(dest,row)
                encoded=d._journal_line(row)
                end=encoded.index(b'"source":"NEW_NATIVE"')+len(b'"source":"NEW_NATIVE"')
                with dest.open('ab') as writer:
                    writer.write(encoded[:end]);writer.flush()
                raise OSError('fixture interrupted journal append')
            with (mock.patch.object(d.adaptive,'identity',return_value=identity),
                  mock.patch.object(d.adaptive,'feasible_budget',return_value={}),
                  mock.patch.object(d.constraints,'bounds',return_value=(3000,(0,)*4,(1500,)*4)),
                  mock.patch.object(d.adaptive,'request',side_effect=request)):
                output=root/'output'; options=dict(max_native_calls=2,recover_verified_journal_tail=True)
                with (mock.patch.object(e.subprocess,'run',side_effect=native) as spawn,
                      mock.patch.object(d,'_append_journal',side_effect=interrupted)):
                    with self.assertRaisesRegex(OSError,'fixture interrupted'):
                        d.run(context,oil,binary,output,**options)
                    self.assertEqual(spawn.call_count,2)
                folder=d.case_folder(output,1); marker=folder.parent/'V065_PROGRESS.json'
                input_file=folder/'input.simc'; result_file=folder/'result.json'; receipt_file=folder/'native_receipt.json'
                pending=output/'V291_PENDING.json'; journal=output/'V291_JOURNAL.jsonl'
                self.assertTrue(receipt_file.is_file());self.assertTrue(pending.is_file())
                self.assertEqual(d._count_attempts(output),2)
                saved={p:p.read_bytes() for p in (marker,input_file,result_file,receipt_file,output/'V291_SESSION.json')}
                before=journal.read_bytes(); pending_bytes=pending.read_bytes()
                complete,tail=d._read_journal_prefix(journal,allow_torn_tail=True)
                self.assertEqual(len(complete),1);self.assertTrue(tail)
                with mock.patch.object(e.subprocess,'run',side_effect=AssertionError('NO_NATIVE')) as spawn:
                    with self.assertRaisesRegex(d.LongRunBlocked,'TORN_OR_OVERSIZED_JOURNAL_LINE'):
                        d.run(context,oil,binary,output,max_native_calls=2)
                    pending.unlink()
                    with self.assertRaisesRegex(d.LongRunBlocked,'TORN_JOURNAL_PENDING_REQUIRED'):
                        d.run(context,oil,binary,output,cache_only=True,**options)
                    pending.write_bytes(pending_bytes)
                    receipt_file.unlink()
                    with self.assertRaisesRegex(d.LongRunBlocked,'TORN_JOURNAL_VERIFIED_NATIVE_RECEIPT_REQUIRED'):
                        d.run(context,oil,binary,output,cache_only=True,**options)
                    self.assertEqual(journal.read_bytes(),before);receipt_file.write_bytes(saved[receipt_file])
                    result_file.write_bytes(raw+b' ')
                    with self.assertRaisesRegex(e.evaluator.PortBlocked,'CACHE_NATIVE_BYTES_DIGEST_MISMATCH'):
                        d.run(context,oil,binary,output,cache_only=True,**options)
                    self.assertEqual(journal.read_bytes(),before);result_file.write_bytes(raw)
                    input_file.write_bytes(saved[input_file]+b'#changed\n')
                    with self.assertRaisesRegex(e.PipelineBlocked,'CACHED_NATIVE_INPUT_MISSING_OR_MODIFIED'):
                        d.run(context,oil,binary,output,cache_only=True,**options)
                    self.assertEqual(journal.read_bytes(),before);input_file.write_bytes(saved[input_file])
                    journal.write_bytes(before[:-1]+b'X')
                    with self.assertRaisesRegex(d.LongRunBlocked,'TORN_JOURNAL_TAIL_NOT_VERIFIED_PREFIX'):
                        d.run(context,oil,binary,output,cache_only=True,**options)
                    self.assertEqual(journal.read_bytes(),before[:-1]+b'X');journal.write_bytes(before)
                    recovered=d.run(context,oil,binary,output,cache_only=True,**options)
                    self.assertEqual(recovered['new_native_this_invocation'],0)
                    self.assertEqual(recovered['native_attempts_cumulative'],2)
                    self.assertEqual(recovered['completed_cases'],2)
                    self.assertEqual(recovered['verified_cache_cases_this_invocation'],2)
                    self.assertEqual(recovered['summary']['observed_best_dps'],123456.0)
                    self.assertEqual(recovered['status'],'BUDGET_EXHAUSTED')
                    self.assertEqual(d._load_journal(journal)[1]['source'],'NEW_NATIVE')
                    self.assertFalse(pending.exists())
                    repaired=journal.read_bytes();self.assertTrue(repaired.startswith(before))
                    replay=d.run(context,oil,binary,output,**options)
                    self.assertEqual(replay['new_native_this_invocation'],0)
                    self.assertEqual(replay['completed_cases'],2)
                    self.assertEqual(journal.read_bytes(),repaired)
                    self.assertEqual({p:p.read_bytes() for p in saved},saved)
                    spawn.assert_not_called()
                # Product worker selects strict receipt-only tail recovery.
                worker_folder=root/'worker';worker_folder.mkdir()
                with (mock.patch.object(lr,'config',return_value={'native_budget':12}),
                      mock.patch.object(lr,'prepare',return_value={'context':context,'flask':oil,
                         'paths':{'native_binary':binary,'output_dir':output,'cancel_file':root/'CANCEL'}}),
                      mock.patch.object(d,'run',return_value={'status':'PAUSED_CACHE_ONLY',
                          'new_native_this_invocation':0}) as run):
                    self.assertEqual(lr.run_worker(worker_folder,12,0,cache_only=True),0)
                    self.assertTrue(run.call_args.kwargs['recover_verified_journal_tail'])
                    self.assertFalse(run.call_args.kwargs['recover_verified_partial'])

    def test_v896_current_worker_diagnostic_preserves_original_failure(self):
        """Real worker/status files; simulated upstream preparation and execution."""
        import subprocess
        import v291_durable_multiscale_native_runner as d
        import v065_original_scheduler_native_bridge as e
        lr=web.longrun_sessions
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        lr.durable.atomic(lr.config_path(folder),{
            "schema":lr.SCHEMA,"native_budget":64,
            "manifest_sha256":lr.source_identity(folder)})
        out=lr.stage_path(folder,64)/"simc_results"
        out.mkdir(parents=True,exist_ok=True)
        lr.durable.atomic(out/"V291_PROGRESS.json",{
            "status":"PARTIAL_OR_BLOCKED","completed_cases":3,
            "native_attempts_cumulative":4,
            "error":"PipelineBlocked:SIMC_NATIVE_EXIT_9_SEE_UNMODIFIED_STDERR"})
        prepared={"context":{},"flask":{},"paths":{
            "native_binary":self.binary,"output_dir":out,"cancel_file":folder/"CANCEL"}}
        cases=[
            (e.PipelineBlocked("SIMC_NATIVE_EXIT_1_SEE_UNMODIFIED_STDERR"),"NATIVE_EXIT"),
            (d.LongRunBlocked("PARTIAL_NATIVE_NEEDS_EXPLICIT_RECOVERY"),"UNVERIFIED_ATTEMPT"),
            (d.LongRunBlocked("TORN_JOURNAL_TAIL_NOT_VERIFIED_PREFIX"),"CACHE_INTEGRITY"),
            (d.LongRunBlocked("SIMC_BINARY_SHA_CHANGED"),"SESSION_IDENTITY"),
            (e.PipelineBlocked("SIMC_JSON2_ABSENT_OR_TOO_LARGE"),"NATIVE_OUTPUT"),
            (subprocess.TimeoutExpired(["private-path"],240),"NATIVE_TIMEOUT"),
            (ValueError("private secret path"),"UNKNOWN")]
        url="/api/v1/sessions/"+sid+"/longrun/status"
        for exc,category in cases:
            with self.subTest(category=category):
                with (mock.patch.object(lr,"prepare",return_value=prepared),
                      mock.patch.object(d,"run",side_effect=exc)):
                    self.assertEqual(lr.run_worker(folder,64,0,cache_only=True),3)
                before={p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
                status=self.client.get(url,headers=self.headers)
                self.assertEqual(status.status_code,200,status.text)
                doc=status.json()
                diag=doc["failure_diagnostic"]
                self.assertEqual(diag["category"],category)
                self.assertEqual(diag["stage"],"NATIVE_OR_REPLAY")
                self.assertEqual(doc["progress"]["completed_jobs"],3)
                self.assertEqual(doc["progress"]["worker"]["reason"],
                                 type(exc).__name__+":"+str(exc))
                self.assertNotIn("private",json.dumps(diag))
                self.assertIsNone(lr.read_status(folder,active=True)["failure_diagnostic"])
                self.assertEqual(before,{p:p.read_bytes() for p in before})
        with mock.patch.object(lr,"prepare",side_effect=lr.LocalLongRunBlocked(
                "V293_SEALED_CONFIG_OR_MANIFEST_DRIFT")):
            self.assertEqual(lr.run_worker(folder,64,0,cache_only=True),3)
        self.assertEqual(lr.read_status(folder)["failure_diagnostic"]["stage"],
                         "SESSION_PREPARE")
        lr.state(folder,"BLOCKED_OR_PARTIAL",reason="V293_WORKER_LAUNCH_FAILED_BEFORE_NATIVE")
        self.assertEqual(lr.read_status(folder)["failure_diagnostic"]["category"],"WORKER_LAUNCH")
        lr.state(folder,"BLOCKED_OR_PARTIAL")
        self.assertEqual(lr.read_status(folder)["failure_diagnostic"]["category"],"UNKNOWN")
        lr.state(folder,"PAUSED_USER_CANCEL")
        self.assertIsNone(lr.read_status(folder)["failure_diagnostic"])

    def test_v894_empty_longrun_pause_is_saved_state_not_dps_result(self):
        """Real HTTP/status/result path; synthetic v291 report, no Native."""
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        lr=web.longrun_sessions
        lr.durable.atomic(lr.config_path(folder),{
            "schema":lr.SCHEMA,"native_budget":64,
            "manifest_sha256":lr.source_identity(folder),"scout_iterations":56})
        out=lr.stage_path(folder,64)/"simc_results"
        out.mkdir(parents=True,exist_ok=True)
        url="/api/v1/sessions/"+sid+"/longrun/"
        result=out/"V291_RESULT.json"
        progress=out/"V291_PROGRESS.json"
        def record(status,n,summary):
            lr.durable.atomic(result,{
                "schema":lr.durable.SCHEMA,"status":status,
                "completed_cases":n,"summary":summary,
                "confidence_for_display":0.95,"no_global_optimum_proof":True,
                "native_attempts_cumulative":n,
                "verified_cache_cases_this_invocation":0,
                "confirmed_selected_pair_95":None})
            lr.durable.atomic(progress,{
                "schema":lr.durable.SCHEMA,"status":status,
                "completed_cases":n,"native_attempts_cumulative":n})
            lr.state(folder,status)
            return {p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        with mock.patch.object(web.subprocess,"Popen",
                               side_effect=AssertionError("NO_NATIVE")):
            for status in ("PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
                           "PAUSED_CACHE_ONLY","PAUSED_INVOCATION_NATIVE_BUDGET"):
                with self.subTest(status=status):
                    summary=lr.durable._summary([],{"identity":{
                        "base_B":3000,"oil_vector":dict.fromkeys(
                            ("crit","haste","mastery","versatility"),0)}})
                    self.assertIsNone(summary)
                    before=record(status,0,summary)
                    got=self.client.get(url+"status",headers=self.headers)
                    self.assertEqual(got.status_code,200,got.text)
                    doc=got.json()
                    self.assertTrue(doc["result_file_saved"])
                    self.assertFalse(doc["result_ready"])
                    self.assertFalse(doc["active"])
                    self.assertEqual(doc["progress"]["worker"]["status"],status)
                    self.assertEqual(doc["progress"]["completed_jobs"],0)
                    direct=self.client.get(url+"result",headers=self.headers)
                    self.assertEqual(direct.status_code,422,direct.text)
                    self.assertEqual(direct.json()["detail"]["code"],
                                     "V293_RESULT_NO_OBSERVATIONS")
                    self.assertEqual({p:p.read_bytes() for p in folder.rglob("*")
                                      if p.is_file()},before)
            # A paused session with an actual observation remains readable.
            stats={"crit":700,"haste":800,"mastery":900,"versatility":600}
            before=record("PAUSED_USER_CANCEL",1,{
                "final_T":3000,"observed_best_T":stats,"underlying_B":3000,
                "fixed_O":dict.fromkeys(stats,0),"observed_best_dps":123456.0,
                "observed_best_sem":100.0,"observed_unique_targets":1,
                "material_alternatives":[]})
            got=self.client.get(url+"status",headers=self.headers)
            self.assertTrue(got.json()["result_ready"])
            direct=self.client.get(url+"result",headers=self.headers)
            self.assertEqual(direct.status_code,200,direct.text)
            self.assertEqual(direct.json()["completed_cases"],1)
            self.assertEqual(direct.json()["user_result"]["confidence_level"],0.95)
            self.assertEqual(direct.json()["user_result"]["observed_first_choice"][
                "absolute_rating_T"],stats)
            self.assertEqual({p:p.read_bytes() for p in folder.rglob("*")
                              if p.is_file()},before)
            # A later failed invocation may advance progress but not rewrite
            # the previous report. Both read paths retain their own evidence.
            lr.durable.atomic(progress,{"schema":lr.durable.SCHEMA,
                "status":"PARTIAL_OR_BLOCKED","completed_cases":2,
                "native_attempts_cumulative":3})
            lr.state(folder,"BLOCKED_OR_PARTIAL",reason="RESUME_FAILED")
            before={p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            got=self.client.get(url+"status",headers=self.headers).json()
            direct=self.client.get(url+"result",headers=self.headers)
            self.assertEqual(got["progress"]["worker"]["status"],"BLOCKED_OR_PARTIAL")
            self.assertEqual(got["progress"]["completed_jobs"],2)
            self.assertEqual(direct.status_code,200,direct.text)
            self.assertEqual(direct.json()["status"],"PAUSED_USER_CANCEL")
            self.assertEqual(direct.json()["completed_cases"],1)
            self.assertEqual({p:p.read_bytes() for p in folder.rglob("*")
                              if p.is_file()},before)

    def test_result_reads_previous_six_case_user_result_without_native(self):
        sid=self.plan()["session_id"]
        folder=self.root/"runs"/sid
        example=fake_native(hits=6)
        sessions.paths(folder)["final"].write_text(
            json.dumps(example),encoding="utf8")
        with mock.patch.object(web.subprocess,"Popen") as spawn:
            r=self.client.get("/api/v1/sessions/"+sid+"/result",
                              headers=self.headers)
            spawn.assert_not_called()
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["final_T"],3182)
        self.assertEqual(r.json()["cache_hits_this_run"],6)
        self.assertFalse(r.json()["user_result"]["global_optimum_proven"])
        self.assertIn("95%",r.json()["display_text"])
        example["user_result"]["confidence_level"]=0.99
        sessions.paths(folder)["final"].write_text(json.dumps(example))
        self.assertEqual(self.client.get(
            "/api/v1/sessions/"+sid+"/result",headers=self.headers).status_code,422)

    def test_cache_only_never_launches_with_missing_real_json2_and_receipts(self):
        sid=self.plan()["session_id"]
        with mock.patch.object(web.subprocess,"Popen") as spawn:
            r=self.post("/api/v1/sessions/"+sid+"/cache-only")
            self.assertEqual(r.status_code,422,r.text)
            spawn.assert_not_called()
        self.assertIn("CACHE_ONLY_REQUIRES_COMPLETED_REAL_SESSION",
                      r.text)
        self.assertEqual(self.client.get("/api/v1/sessions/../../etc/status",
                          headers=self.headers).status_code,404)
        self.assertEqual(self.client.get(
            "/api/v1/sessions/1234/status",headers=self.headers).status_code,404)

    def test_legacy_windows_case_not_modified_by_health_or_results(self):
        self.plan()
        before={str(p.relative_to(self.root)):p.read_bytes()
                for p in (self.root/"runs").rglob("*") if p.is_file()}
        self.client.get("/api/v1/health")
        for p in self.root.joinpath("runs").iterdir():
            self.client.get("/api/v1/sessions/"+p.name+"/status",
                            headers=self.headers)
        after={str(p.relative_to(self.root)):p.read_bytes()
               for p in (self.root/"runs").rglob("*") if p.is_file()}
        self.assertEqual(before,after)

if __name__=="__main__":
    unittest.main()
