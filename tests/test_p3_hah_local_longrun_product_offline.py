"""P3-HAH local product route/worker integration, no real Native."""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as web
import v293_local_longrun_session as service


class FakeChild:
    def __init__(self):
        self.exit_code=None
    def poll(self):
        return self.exit_code


class LocalLongRunHTTP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=pathlib.Path(self.tmp.name)
        self.app=web.create_app(root=root/"runs",token="local-token")
        self.valid_controls=web.sessions.standard_controls()
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.auth={"x-simc-local-token":"local-token",
                   "origin":"http://127.0.0.1:8765"}
        self.folder=root/"runs"/("a"*20)
        (self.folder/"generated").mkdir(parents=True)
        (self.folder/"generated"/"manifest.json").write_text("{}")
        (self.folder/"V106_SESSION_IDENTITY.json").write_text("{}")
        self.stage=service.stage_path(self.folder,12)
        self.stage.mkdir(parents=True)
        jobs=self.app.state.jobs
        self.plan=mock.patch.object(jobs,"plan",return_value={
            "session_id":self.folder.name})
        self.args=mock.patch.object(jobs,"args_for_existing",
                                    return_value=(root/"simc","abcd123",None))
        self.deps=mock.patch.object(jobs,"_verify_environment_dependencies",
                                    return_value=None)
        self.prepare=mock.patch.object(web.longrun_sessions,"prepare",
                                      return_value={"paths":{}})
        self.child=FakeChild()
        self.popen=mock.patch.object(web.subprocess,"Popen",
                                    return_value=self.child)
        for patcher in (self.plan,self.args,self.deps,self.prepare,self.popen):
            patcher.start(); self.addCleanup(patcher.stop)

    def post(self,path,data):
        return self.client.post(path,json=data,
                                headers=self.auth|{"content-type":"application/json"})

    def test_v959_actual_result_context_reads_only_best_saved_native_case(self):
        # Real production reader, HTTP auth and exact input/receipt checks.
        # Synthetic accepted cases only; no Native or external source.
        root=self.folder.parent
        user=web.sessions.user_scenario(self.valid_controls)
        identity={"schema":web.sessions.SCHEMA,"user":user,
                  "simc_revision":"abc1234","simc_binary_sha256":"a"*64}
        key=web.sessions.sha(web.sessions.canonical(identity).encode("utf8"))[:20]
        folder=root/key
        generated=folder/"generated";generated.mkdir(parents=True)
        for p,d in ((folder/"user.json",user),
                    (folder/"V106_SESSION_IDENTITY.json",identity),
                    (generated/"manifest.json",{"scenario_json":"scenario.json"})):
            p.write_text(json.dumps(d),encoding="utf8")
        service.config_path(folder).write_text(json.dumps({
            "schema":service.SCHEMA,"native_budget":12,
            "manifest_sha256":service.source_identity(folder)}),encoding="utf8")
        slots=["head","shoulders","chest","legs"]
        tier=[{"slot":slot,"item_id":100+i} for i,slot in enumerate(slots)]
        (generated/"scenario.json").write_text(json.dumps({"equipment":{"tier":tier}}),encoding="utf8")
        output=service.stage_path(folder,12)/"simc_results"
        vec={k:750 for k in service.durable.scenario.STATS}
        rows=[]
        for i,n in enumerate((35,320)):
            raw=("talents="+user["character"]["talents"]+"\niterations="+str(n)+
                 "\nfood=disabled\nflask=example_flask\ntemporary_enchant=disabled\n"+
                 "\n".join(t["slot"]+"=example,id="+str(t["item_id"]) for t in tier)+
                 "\njson2=C:/private/path/result.json\n").encode()
            digest=hashlib.sha256(raw).hexdigest()
            row={"index":i,"phase":"scout" if i==0 else "precision",
                 "iterations":n,"final_T":vec,"case_key":str(i),
                 "dps_mean":101 if i==0 else 100,"dps_sem":1,
                 "samples":n,"input_sha256":digest,"native_sha256":"b"*64}
            rows.append(row)
            if i==0:continue # Reader must not open the superseded case.
            case=service.durable.case_folder(output,i);case.mkdir(parents=True)
            (case/"input.simc").write_bytes(raw)
            (case/"native_receipt.json").write_text(json.dumps({
                "status":"PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT",
                "case_key":row["case_key"],"target":vec,"iterations":n,
                "input_sha256":digest,"native_json_sha256":"b"*64,
                "dps_mean":100,"dps_sem":1,"dps_samples":n,
                "simc_binary_sha256":"a"*64,"native_revision":"abc1234"}),encoding="utf8")
        (output/"V291_JOURNAL.jsonl").write_bytes(b"".join(
            service.durable._journal_line(r) for r in rows))
        report={"status":"BUDGET_EXHAUSTED","completed_cases":2,
            "native_attempts_cumulative":2,"confidence_for_display":.95,
            "no_global_optimum_proof":True,"summary":{"final_T":3000,
            "underlying_B":3000,"fixed_O":dict.fromkeys(vec,0),
            "observed_best_T":vec,"observed_best_dps":100,"observed_best_sem":1,
            "observed_unique_targets":1,"material_alternatives":[]}}
        (output/"V291_RESULT.json").write_text(json.dumps(report),encoding="utf8")
        endpoint="/api/v1/sessions/"+key+"/longrun/result-context"
        before={p:p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        self.assertEqual(self.client.get(endpoint).status_code,403)
        result=self.client.get(endpoint,headers=self.auth)
        self.assertEqual(result.status_code,200,result.text)
        d=result.json()
        self.assertEqual(d["candidate"]["iterations"],320)
        self.assertEqual(d["profile_settings"]["food"],"disabled")
        self.assertIsNone(d["profile_settings"]["potion"])
        self.assertEqual(d["configured_tier_pieces"],tier)
        self.assertEqual(d["native_calls_cumulative"],2)
        self.assertNotIn("private/path",result.text)
        self.assertEqual(before,{p:p.read_bytes() for p in folder.rglob("*") if p.is_file()})
        web.subprocess.Popen.assert_not_called()
        (case/"input.simc").write_bytes(raw+b"\n")
        rejected=self.client.get(endpoint,headers=self.auth)
        self.assertEqual(rejected.status_code,409,rejected.text)
        self.assertEqual(rejected.json()["detail"]["code"],"V959_RESULT_CONTEXT_CHANGED")

    def test_primary64_cannot_use_packaged_source_without_fresh_v212(self):
        """No old v213 source-only plan may launch the default product worker."""
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":64,"continuous":True}
        with mock.patch.object(
                self.app.state.jobs,"prepare_with_internal_special_L"
                ) as stage:
            response=self.post("/api/v1/longrun/start",data)
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(response.json()["detail"]["code"],
                         "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED")
        stage.assert_not_called()
        web.subprocess.Popen.assert_not_called()
        self.assertIsNone(service.config(self.folder))
        # Explicitly spelling an old build never creates an installed
        # profile; the existing source owner must validate it.
        data["installed_season_game_build"]="12.1.5.70575"
        # The suite's plan fixture intentionally bypasses the real v212
        # profile lookup and presents an old source-only stored session.
        # Even with an explicit string claiming build 70575, launch MUST
        # reject that session before a SimC worker is spawned.
        missing=self.post("/api/v1/longrun/start",data)
        self.assertEqual(missing.status_code,422,missing.text)
        self.assertEqual(missing.json()["detail"]["code"],
                         "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED")
        web.subprocess.Popen.assert_not_called()

    def test_existing_64_source_only_resume_fails_before_native(self):
        """Preexisting historical long-run artifacts remain readable only."""
        service.establish(self.folder,64)
        jobs=self.app.state.jobs
        with mock.patch.object(jobs,"_read_environment_summary",
                               return_value={"status":"READY_WITH_LIMITATIONS"}):
            result=self.post(
                "/api/v1/sessions/"+self.folder.name+"/longrun/resume",
                {"continuous":True})
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(result.json()["detail"]["code"],
                         "WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED")
        web.subprocess.Popen.assert_not_called()
        self.assertEqual(service.config(self.folder)["native_budget"],64)

    def test_http_start_status_cancel_restart_resume_and_import_only(self):
        endpoint="/api/v1/longrun/start"
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":12,"max_new_native_this_invocation":4}
        self.assertEqual(self.client.post(endpoint,json=data).status_code,403)
        self.assertFalse(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).json()["enabled"])
        first=self.post(endpoint,data)
        self.assertEqual(first.status_code,200,first.text)
        self.assertEqual(first.json()["max_new_native_this_invocation"],4)
        self.assertEqual(service.config(self.folder)["native_budget"],12)
        self.assertEqual(service.config(self.folder)["scout_iterations"],56)
        self.assertEqual(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).json()["scout_iterations_per_CHMV"],56)
        self.assertTrue(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).json()["active"])
        self.assertEqual(self.post(endpoint,data).status_code,409)
        cancel=self.post("/api/v1/sessions/"+self.folder.name+
                         "/longrun/cancel",{})
        self.assertEqual(cancel.status_code,200,cancel.text)
        self.assertTrue((self.stage/"CANCEL").is_file())
        self.child.exit_code=0
        self.assertFalse(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).json()["active"])
        resumed=self.post("/api/v1/sessions/"+self.folder.name+
                          "/longrun/resume",
                          {"max_new_native_this_invocation":2})
        self.assertEqual(resumed.status_code,200,resumed.text)
        self.assertFalse((self.stage/"CANCEL").exists())
        self.assertEqual(resumed.json()["max_new_native_this_invocation"],2)
        self.assertEqual(service.config(self.folder)["scout_iterations"],56)
        self.child.exit_code=0
        imp=self.post("/api/v1/sessions/"+self.folder.name+
                      "/longrun/import",
                      {"archive_path":"/tmp/fixture.zip",
                       "archive_sha256":"f"*64})
        self.assertEqual(imp.status_code,200,imp.text)
        args=self.app.state.jobs.children[self.folder.name]
        self.assertIs(args,self.child)
        call=web.subprocess.Popen.call_args
        self.assertIn("--portable-archive",call.args[0])
        self.assertIn("--portable-sha256",call.args[0])
        self.assertIn("--cache-only",call.args[0])
        self.assertEqual(self.post("/api/v1/sessions/"+self.folder.name+
                         "/longrun/import",
                         {"archive_path":"/tmp/fixture.zip",
                          "archive_sha256":"wrong"}).status_code,422)

    def test_os_spawn_failure_after_queued_marks_blocked_without_losing_cached_result(self):
        """A failed subprocess creation must not leave a phantom QUEUED run.

        Existing V291 observation/cache bytes remain, and the same sealed
        session can be explicitly resumed later; NO real Native is launched.
        """
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":12,"max_new_native_this_invocation":2}
        output=self.stage/"simc_results"
        output.mkdir(parents=True,exist_ok=True)
        previous=output/"V291_RESULT.json"
        # A result file alone is not evidence of observed DPS. Seed the
        # current v291 observation/progress contract, as a fake worker would.
        base={"crit_rating":1,"haste_rating":1552,
              "mastery_rating":1553,"versatility_rating":1}
        report={"status":"PAUSED_INVOCATION_NATIVE_BUDGET",
                "confidence_for_display":0.95,"no_global_optimum_proof":True,
                "summary":{"final_T":3107,"underlying_B":3107,
                           "fixed_O":{k:0 for k in base},
                           "observed_best_T":base,"observed_best_dps":10000.0,
                           "observed_best_sem":100.0,"observed_unique_targets":1,
                           "material_alternatives":[]},
                "native_attempts_cumulative":1,
                "verified_cache_cases_this_invocation":0}
        old_result=json.dumps(report).encode("utf8")
        previous.write_bytes(old_result)
        progress_file=output/"V291_PROGRESS.json"
        old_progress=json.dumps({"completed_cases":1,"native_attempts_cumulative":1,
                                 "status":"PAUSED_INVOCATION_NATIVE_BUDGET"}).encode("utf8")
        progress_file.write_bytes(old_progress)
        cancel=self.stage/"CANCEL"
        cancel.touch()
        web.subprocess.Popen.side_effect=OSError(
            "NO_OS_SPAWN:private-file-path-must-not-leak")
        response=self.post("/api/v1/longrun/start",data)
        self.assertEqual(response.status_code,409,response.text)
        self.assertEqual(response.json()["detail"]["code"],
                         "LOCAL_SESSION_PRECHECK_BLOCKED")
        self.assertNotIn("private-file-path",response.text)
        self.assertEqual(service.config(self.folder)["native_budget"],12)
        status=self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth)
        self.assertEqual(status.status_code,200,status.text)
        payload=status.json()
        self.assertTrue(payload["enabled"])
        self.assertFalse(payload["active"])
        self.assertTrue(payload["result_ready"])
        observed=self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/result",
            headers=self.auth)
        self.assertEqual(observed.status_code,200,observed.text)
        self.assertEqual(observed.json()["user_result"]["observed_first_choice"][
            "observed_dps_mean"],10000.0)
        self.assertEqual(payload["progress"]["worker"]["status"],
                         "BLOCKED_OR_PARTIAL")
        self.assertEqual(payload["progress"]["worker"]["reason"],
                         "V293_WORKER_LAUNCH_FAILED_BEFORE_NATIVE")
        self.assertFalse(cancel.exists())
        self.assertEqual(previous.read_bytes(),old_result)
        self.assertEqual(progress_file.read_bytes(),old_progress)
        self.assertNotIn(self.folder.name,self.app.state.jobs.children)
        self.assertEqual(web.subprocess.Popen.call_count,1)

        # The original session/manifest and sealed longrun budget are reusable.
        web.subprocess.Popen.side_effect=None
        retry=self.post(
            "/api/v1/sessions/"+self.folder.name+"/longrun/resume",
            {"max_new_native_this_invocation":2})
        self.assertEqual(retry.status_code,200,retry.text)
        self.assertEqual(retry.json()["status"],"LONGRUN_WORKER_STARTED")
        self.assertEqual(service.config(self.folder)["native_budget"],12)
        self.assertTrue(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).json()["active"])
        self.assertEqual(previous.read_bytes(),old_result)
        self.assertEqual(progress_file.read_bytes(),old_progress)
        self.assertEqual(web.subprocess.Popen.call_count,2)

    def test_restart_with_stale_running_status_preserves_result_and_resume(self):
        # Windows process restart boundary. Fake worker & synthetic V291
        # report ONLY; never execute SimC or modify a verified Native cache.
        req={"controls":self.valid_controls,"binary":"c:/simc.exe",
             "revision":"abc1234","current_season_product":True,
             "max_native_calls":12,"max_new_native_this_invocation":4}
        started=self.post("/api/v1/longrun/start",req)
        self.assertEqual(started.status_code,200,started.text)
        self.child.exit_code=1  # worker no longer owns a live OS process
        service.state(self.folder,"RUNNING")
        result_dir=self.stage/"simc_results"
        result_dir.mkdir(parents=True,exist_ok=True)
        base={"crit_rating":1,"haste_rating":1552,
              "mastery_rating":1553,"versatility_rating":1}
        report={"status":"PAUSED_INVOCATION_NATIVE_BUDGET",
                "confidence_for_display":0.95,
                "no_global_optimum_proof":True,
                "summary":{"final_T":3107,"underlying_B":3107,
                           "fixed_O":{k:0 for k in base},
                           "observed_best_T":base,
                           "observed_best_dps":185438.66,
                           "observed_best_sem":280.53,
                           "observed_unique_targets":8,
                           "material_alternatives":[]},
                "native_attempts_cumulative":10,
                "verified_cache_cases_this_invocation":0}
        (result_dir/"V291_RESULT.json").write_text(
            json.dumps(report),encoding="utf8")
        (result_dir/"V291_PROGRESS.json").write_text(
            json.dumps({"completed_cases":10,"native_attempts_cumulative":10,
                        "status":"RUNNING"}),encoding="utf8")
        watched=[service.config_path(self.folder),service.worker_state_path(self.folder),
                 result_dir/"V291_RESULT.json",result_dir/"V291_PROGRESS.json"]
        before={str(p):p.read_bytes() for p in watched}
        # New in-memory FastAPI instance using the exact same local sessions.
        # No hidden import, session re-key, or new profile constructor.
        second=web.create_app(root=self.folder.parent,token="local-token")
        client=TestClient(second,base_url="http://127.0.0.1:8765")
        uri="/api/v1/sessions/"+self.folder.name+"/longrun"
        status=client.get(uri+"/status",headers=self.auth)
        self.assertEqual(status.status_code,200,status.text)
        self.assertTrue(status.json()["enabled"])
        self.assertFalse(status.json()["active"])
        self.assertTrue(status.json()["result_ready"])
        self.assertEqual(status.json()["progress"]["worker"]["status"],"RUNNING")
        self.assertEqual(status.json()["scout_iterations_per_CHMV"],56)
        self.assertEqual(status.json()["progress"]["completed_jobs"],10)
        prior=client.get(uri+"/result",headers=self.auth)
        self.assertEqual(prior.status_code,200,prior.text)
        self.assertEqual(prior.json()["native_calls_cumulative"],10)
        self.assertEqual(prior.json()["user_result"]["confidence_level"],0.95)
        self.assertFalse(prior.json()["user_result"]["global_optimum_proven"])
        self.assertEqual(before,{str(p):p.read_bytes() for p in watched})
        self.assertEqual(web.subprocess.Popen.call_count,1)
        with mock.patch.object(second.state.jobs,
                               "_verify_environment_dependencies",return_value=None), \
             mock.patch.object(second.state.jobs,"args_for_existing",
                               return_value=(self.folder/"simc.exe","abc1234",None)):
            resumed=client.post(uri+"/resume",
                headers=self.auth|{"content-type":"application/json"},
                json={"max_new_native_this_invocation":2})
        self.assertEqual(resumed.status_code,200,resumed.text)
        self.assertEqual(resumed.json()["max_new_native_this_invocation"],2)
        self.assertEqual(service.config(self.folder)["scout_iterations"],56)
        self.assertEqual(web.subprocess.Popen.call_count,2)
        self.assertIn("--max-native-calls",
                      web.subprocess.Popen.call_args.args[0])
        self.assertEqual((result_dir/"V291_RESULT.json").read_bytes(),
                         before[str(result_dir/"V291_RESULT.json")])

    def test_v1097_combined_start_prechecks_once_and_preserves_config(self):
        jobs=self.app.state.jobs
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":12}
        endpoint="/api/v1/longrun/start"
        r=self.post(endpoint,data)
        self.assertEqual(r.status_code,200,r.text)
        jobs.args_for_existing.assert_called_once()
        service.prepare.assert_called_once()
        web.subprocess.Popen.assert_called_once()
        seal=service.config_path(self.folder)
        original=seal.read_bytes()
        self.assertEqual(service.selected_scout_iterations(service.config(self.folder)),56)
        self.child.exit_code=0
        jobs.args_for_existing.reset_mock()
        service.prepare.reset_mock()
        web.subprocess.Popen.reset_mock()
        r=self.post(endpoint,data)
        self.assertEqual(r.status_code,200,r.text)
        jobs.args_for_existing.assert_called_once()
        service.prepare.assert_called_once()
        web.subprocess.Popen.assert_called_once()
        self.assertEqual(seal.read_bytes(),original)
        # Explicit prepare is still a full independent precheck with no spawn.
        self.child.exit_code=0
        jobs.args_for_existing.reset_mock()
        service.prepare.reset_mock()
        web.subprocess.Popen.reset_mock()
        r=self.post("/api/v1/longrun/prepare",data)
        self.assertEqual(r.status_code,200,r.text)
        jobs.args_for_existing.assert_called_once()
        service.prepare.assert_called_once()
        web.subprocess.Popen.assert_not_called()
        self.assertEqual(seal.read_bytes(),original)

    def test_v1097_combined_start_still_checks_persisted_scope_before_spawn(self):
        jobs=self.app.state.jobs
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":12}
        expected={"fresh_v212_installed_manifest_sha256":"a"*64,
                  "game_build":"12.1.7.71319","target_ilevel":334}
        with mock.patch.object(jobs,"prepare_with_internal_special_L",
                return_value=(self.folder,None,expected,None)), \
             mock.patch.object(jobs,"_read_environment_summary",
                return_value=dict(expected,target_ilevel=333)):
            r=self.post("/api/v1/longrun/start",data)
        self.assertEqual(r.status_code,422,r.text)
        self.assertIn("WEB_FRESH_SESSION_INSTALL_SHA_DRIFT",r.text)
        jobs.args_for_existing.assert_not_called()
        service.prepare.assert_not_called()
        web.subprocess.Popen.assert_not_called()
        self.assertIsNone(service.config(self.folder))
        persisted=dict(expected,status="VERIFIED_PERSISTED")
        with mock.patch.object(jobs,"prepare_with_internal_special_L",
                return_value=(self.folder,None,expected,None)), \
             mock.patch.object(jobs,"_read_environment_summary",
                return_value=persisted):
            r=self.post("/api/v1/longrun/start",data)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["environment_manifest"],persisted)
        jobs.args_for_existing.assert_called_once()
        service.prepare.assert_called_once()
        web.subprocess.Popen.assert_called_once()

    def test_prepare_before_cache_import_does_not_start_native_worker(self):
        data={"controls":self.valid_controls,"binary":"c:/simc.exe",
              "revision":"abc1234","current_season_product":True,
              "max_native_calls":12}
        response=self.post("/api/v1/longrun/prepare",data)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["new_dps_native_calls"],0)
        self.assertEqual(response.json()["status"],
                         "LONGRUN_SOURCE_PREPARED_NO_DPS_NATIVE")
        self.assertIsNotNone(service.config(self.folder))
        web.subprocess.Popen.assert_not_called()
        new=self.post("/api/v1/sessions/"+self.folder.name+
                      "/longrun/import",
                      {"archive_path":"/tmp/exact.zip",
                       "archive_sha256":"f"*64})
        self.assertEqual(new.status_code,200,new.text)
        self.assertEqual(new.json()["max_new_native_this_invocation"],0)
        self.assertIn("--portable-archive",web.subprocess.Popen.call_args.args[0])
        self.assertIn("--cache-only",web.subprocess.Popen.call_args.args[0])

    def test_sealed_manifest_tamper_blocks_status_and_resume(self):
        data={"controls":self.valid_controls,"binary":"/simc",
              "revision":"abcd123","current_season_product":True}
        self.assertEqual(self.post("/api/v1/longrun/start",data).status_code,200)
        (self.folder/"generated"/"manifest.json").write_text('{"tampered":true}')
        self.assertEqual(self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers=self.auth).status_code,422)
        self.child.exit_code=0
        self.assertEqual(self.post("/api/v1/sessions/"+self.folder.name+
                         "/longrun/resume",{}).status_code,422)

    def test_longrun_start_shares_exact_static_L_preparation(self):
        jobs=self.app.state.jobs
        fake_hydrated={"native_new_calls":1,"cache_reused":0}
        receipt={"path":"V208_STATIC_L.json"}
        with mock.patch.object(jobs,"prepare_with_internal_special_L",
                               return_value=(self.folder,fake_hydrated,
                                             {"status":"READY"},receipt)) as prepare, \
             mock.patch.object(jobs,"longrun_launch",
                               return_value={"session_id":self.folder.name,
                                             "status":"LONGRUN_WORKER_STARTED"}) as launch:
            start=self.post("/api/v1/longrun/start",{
                "controls":{},"binary":"c:/simc.exe",
                "revision":"abc1234","current_season_product":True,
                "max_native_calls":12,"max_new_native_this_invocation":4})
            self.assertEqual(start.status_code,200,start.text)
            self.assertEqual(start.json()["static_L_native_calls_this_start"],1)
            self.assertEqual(start.json()["static_L_start_receipt"],receipt)
            self.assertEqual(start.json()["environment_manifest"],{"status":"READY"})
            self.assertEqual(prepare.call_count,1)
            launch.assert_called_once()

    def test_insecure_host_is_denied(self):
        response=self.client.get(
            "/api/v1/sessions/"+self.folder.name+"/longrun/status",
            headers={"host":"evil.com","x-simc-local-token":"local-token"})
        self.assertEqual(response.status_code,403)




if __name__=="__main__":
    unittest.main()
