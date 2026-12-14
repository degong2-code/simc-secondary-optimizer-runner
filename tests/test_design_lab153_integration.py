"""Targeted Lab153 HTTP and independent replay research. No new Native.
Reuse existing fixtures; real HTTP/SQLite/serialization, mocked workers and
installed source authority where explicitly named. Not production admission.
"""
import copy, json, pathlib, sqlite3, sys, unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"addons"),str(ROOT/"tests")]
import v113_local_web_api as web
import v098_target_user_scenario_bootstrap as boot
import v096_unified_product_entry as entry
from fastapi.testclient import TestClient
from tests import test_v113_local_web_api_offline as http
from tests import test_v436_selected_v096_admission as selected
from tests import test_p3_ho_fresh_v212_user_bridge as installed
import test_ssfindout_addon_a_web as aweb
import test_ssfindout_addon_b_web as bweb

PAIRS=({"report_details":False,"collect_action_sequence":False},
       {"report_details":True,"collect_action_sequence":False},
       {"report_details":True,"collect_action_sequence":True})

class Integration(unittest.TestCase):
    def fixture(self,cls):
        f=cls(); f.setUp(); self.addCleanup(f.doCleanups); return f

    def test_http_real_plan_restore_resume_and_cancel(self):
        f=self.fixture(http.LocalWebAPIOffline)
        ids=set()
        for pair in (None,*PAIRS):
            controls=copy.deepcopy(f.controls)
            if pair is not None: controls["report_options"]=pair
            payload={**f.payload,"controls":controls}
            with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
                r=f.post("/api/v1/sessions/plan",payload)
                self.assertEqual(r.status_code,200,r.text)
                planned=r.json(); sid=planned["session_id"]; ids.add(sid)
                self.assertEqual(planned["native_calls"],0)
                self.assertEqual(planned["plan"]["final_T"],3182)
                folder=f.root/"runs"/sid
                profile=(folder/"generated"/"profile.simc").read_bytes()
                cfg=json.loads((folder/"generated"/"scenario.json").read_bytes())
                if pair is None:self.assertNotIn("report_options",cfg["combat"])
                else:
                    self.assertEqual(cfg["combat"]["report_options"],pair)
                    for k,v in pair.items():
                        self.assertEqual([l for l in profile.decode().splitlines() if l.startswith(k+"=")],[k+"="+str(int(v))])
                restarted=TestClient(web.create_app(root=f.root/"runs",token="offline-only-token"),base_url="http://127.0.0.1:8765")
                rr=restarted.get("/api/v1/sessions/"+sid+"/inputs",headers=f.headers)
                self.assertEqual(rr.status_code,200,rr.text)
                if pair is None:self.assertNotIn("report_options",rr.json()["user"]["combat"])
                else:self.assertEqual(rr.json()["user"]["combat"]["report_options"],pair)
                again=f.post("/api/v1/sessions/plan",payload)
                self.assertEqual(again.status_code,200,again.text)
                self.assertEqual(again.json()["session_id"],sid)
                self.assertEqual((folder/"generated"/"profile.simc").read_bytes(),profile)
        self.assertEqual(len(ids),4)
        # Real HTTP worker state/duplicate guard/cancel, only subprocess mocked.
        f.payload={**f.payload,"controls":{**f.controls,"report_options":PAIRS[0]}}
        f.test_start_resume_duplicate_guard_and_deferred_cancel_no_real_simc()
        bad=f.post("/api/v1/sessions/plan",{**f.payload,"controls":{**f.controls,"report_options":{"report_details":False,"collect_action_sequence":True}}})
        self.assertEqual(bad.status_code,422,bad.text)

    def check_campaign(self,root,folder_name,pair,size=None):
        dirs=list((root/folder_name).glob("*/campaign.sqlite3"))
        self.assertTrue(dirs)
        for path in dirs:
            with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
                rows=db.execute("SELECT plan,effective_user FROM candidates").fetchall()
            self.assertTrue(rows)
            for raw,effective in rows:
                p=json.loads(raw)
                self.assertEqual(p["start_request"]["controls"]["report_options"],pair)
                if size is not None:self.assertEqual(p["start_request"]["controls"]["research_profileset_group_size"],size)
                if effective is not None:
                    self.assertEqual(json.loads(effective)["combat"]["report_options"],pair)
                    if size is not None:self.assertEqual(json.loads(effective)["combat"]["research_profileset_group_size"],size)
            self.assertTrue(any(effective is not None for _,effective in rows))

    def test_a_http_checkpoint_cancel_resume_exact_report(self):
        f=self.fixture(aweb.AddonAWeb)
        f.request["controls"]["report_options"]=PAIRS[0]
        f.request["controls"]["research_profileset_group_size"]=64
        f.test_real_http_campaign_checkpoint_and_core_calls()
        self.check_campaign(f.root,"_addon_a_campaigns",PAIRS[0],64)

    def test_b_http_checkpoint_restart_exact_report(self):
        f=self.fixture(bweb.BWeb)
        f.payload["base_request"]["controls"]["report_options"]=PAIRS[0]
        f.payload["base_request"]["controls"]["research_profileset_group_size"]=64
        f.test_exact_plan_lifecycle_restart_and_busy_lane()
        self.check_campaign(f.root,"_addon_b_campaigns",PAIRS[0],64)

    def test_installed_v212_owner_budget_unchanged(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            f=installed.FreshInstalledV096Bridge()
            path,doc,cfg,flask,profile,selection,attested=f.make_case(root)
            prior=path.read_bytes()
            with mock.patch.object(installed.coordinator,"find_verified_installed_season_environment",return_value=attested):
                baseline=entry._admitted_fresh_season_source(manifest_path=root/"manifest.json",season=selection,revision=doc["simc_revision"],user_scenario=cfg,flask_F=flask,oil_hands=[],profile=profile)
                for pair in PAIRS:
                    changed=copy.deepcopy(cfg)
                    p=boot.apply_runtime_report_options(profile,changed,pair)
                    out=entry._admitted_fresh_season_source(manifest_path=root/"manifest.json",season=selection,revision=doc["simc_revision"],user_scenario=changed,flask_F=flask,oil_hands=[],profile=p)
                    self.assertEqual(out["season_budget"],baseline["season_budget"])
                    self.assertEqual(out["season_source_identity"],baseline["season_source_identity"])
            self.assertEqual(path.read_bytes(),prior)

    def test_selected_v436_replay_checks_exact_options(self):
        f=self.fixture(selected.SelectedV436Receipt)
        # Existing synthetic physical source fixture; independently replayed
        # profile is mocked at the v098 boundary, v096 comparisons are real.
        cfg=copy.deepcopy(f.cfg)
        profile=boot.apply_runtime_report_options(f.profile,cfg,PAIRS[0])
        f.computed["profile_simc"]=profile
        f.computed["source_profile_sha256"]=cfg["source"]["profile_sha256"]
        f.computed["scenario_source_only"]=cfg
        f.computed["v096_typed_input_unadmitted"]["scenario"]=boot.scenario.normalize(cfg)["scenario"]
        f.args.update(profile=profile,user_scenario=cfg)
        result,_,_=f.invoke()
        self.assertEqual(result["season_budget"]["final_T"],3150)
        altered=copy.deepcopy(cfg); altered["combat"]["report_options"]=PAIRS[2]
        f.args["user_scenario"]=altered
        with self.assertRaisesRegex(entry.EntryBlocked,"B8_SELECTED_V096_RECOMPUTED_PHYSICAL_PROFILE_OR_BUDGET_DRIFT"):
            f.invoke()

    def test_real_worker_seals_and_passes_group_size_without_changing_invocation_budget(self):
        from v293_local_longrun_session import establish,config,run_worker,stage_path
        import v293_local_longrun_session as local
        f=self.fixture(http.LocalWebAPIOffline)
        controls={**f.controls,"report_options":PAIRS[0],"research_profileset_group_size":64}
        response=f.post("/api/v1/sessions/plan",{**f.payload,"controls":controls})
        self.assertEqual(response.status_code,200,response.text)
        folder=f.root/"runs"/response.json()["session_id"]
        # Actual historical fixture and profile; current installed source
        # admission is covered separately. No SimC process.
        establish(folder,12)
        self.assertEqual(config(folder)["research_profileset_group_size"],64)
        with mock.patch.object(local.durable,"run",return_value={"status":"PAUSED_BUDGET","new_native_this_invocation":0}) as run:
            self.assertEqual(run_worker(folder,12,4),0)
            self.assertEqual(run.call_args.kwargs["research_profileset_group_size"],64)
            self.assertEqual(run.call_args.kwargs["max_new_native_this_invocation"],4)
            self.assertEqual(run.call_args.kwargs["max_native_calls"],12)
            self.assertEqual(run_worker(folder,12,0,cache_only=True),0)
            self.assertTrue(run.call_args.kwargs["cache_only"])
            self.assertEqual(run.call_args.kwargs["research_profileset_group_size"],64)
            self.assertEqual(run_worker(folder,12,0,cache_only=True,portable_archive="unused",portable_sha256="a"*64),3)
            self.assertEqual(run.call_count,2)
        # The existing launch gate and Popen command use the sealed session.
        child=mock.Mock(); child.poll.return_value=None
        with mock.patch.object(web.subprocess,"Popen",return_value=child) as spawn:
            resumed=f.post("/api/v1/sessions/"+folder.name+"/longrun/resume",{"max_new_native_this_invocation":4})
            self.assertEqual(resumed.status_code,200,resumed.text)
            self.assertIn("v293_local_longrun_session.py",spawn.call_args.args[0][1])
            self.assertEqual(config(folder)["research_profileset_group_size"],64)
            cancel=f.post("/api/v1/sessions/"+folder.name+"/longrun/cancel")
            self.assertEqual(cancel.status_code,200,cancel.text)
            self.assertEqual(cancel.json()["cancel_boundary"],"candidate_or_group")
            self.assertTrue((stage_path(folder,12)/"CANCEL").is_file())
