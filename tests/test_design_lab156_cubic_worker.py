"""Fixed-wave opt-in through actual HTTP plan, source, v293 worker and v291.
Synthetic process/JSON only; no Native quality assertion.
"""
import hashlib,json,pathlib,tempfile,unittest
from unittest import mock
from tests.test_design_lab153_integration import PAIRS,http
import v293_local_longrun_session as local
import v291_durable_multiscale_native_runner as runner
import v106_user_session_controller as sessions
import lab131_profileset_group as groups
import lab135_method_policy as cubic
import parallel_extended_contract as extended

class CubicWorker(unittest.TestCase):
    def fixture(self,workers=None):
        f=http.LocalWebAPIOffline();f.setUp();self.addCleanup(f.doCleanups)
        controls={**f.controls,"report_options":PAIRS[0],
            "research_profileset_group_size":24,"research_cubic24":True}
        payload={**f.payload,"controls":controls}
        if workers is not None:
            controls["research_parallel_workers"]=workers
            payload["revision"]="7bc1071"+"0"*33
        response=f.post("/api/v1/sessions/plan",payload)
        self.assertEqual(response.status_code,200,response.text)
        folder=f.root/"runs"/response.json()["session_id"]
        return f,payload,folder

    def test_explicit_contract_identity_and_source(self):
        f,payload,folder=self.fixture()
        controls=payload["controls"]
        user=json.loads((folder/"user.json").read_bytes())
        self.assertTrue(user["combat"]["research_cubic24"])
        ordinary=f.post("/api/v1/sessions/plan",{**payload,"controls":{k:v for k,v in controls.items() if k!="research_cubic24"}})
        self.assertEqual(ordinary.status_code,200,ordinary.text)
        self.assertNotEqual(folder.name,ordinary.json()["session_id"])
        other=f.root/"runs"/ordinary.json()["session_id"]
        for name in ("scenario.json","profile.simc"):
            self.assertEqual((folder/"generated"/name).read_bytes(),(other/"generated"/name).read_bytes())
        for change in ({"research_cubic24":False},{"research_cubic24":1},
                       {"research_profileset_group_size":14},{"report_options":PAIRS[2]}):
            r=f.post("/api/v1/sessions/plan",{**payload,"controls":{**controls,**change}})
            self.assertEqual(r.status_code,422,r.text)
        with self.assertRaisesRegex(ValueError,"LAB154_EXPLICIT_64"):
            local.establish(folder,32)
        prepared=local.establish(folder,64)
        self.assertTrue(local.config(folder)["research_cubic24"])
        self.assertEqual(local.config(folder)["research_profileset_group_size"],24)
        args,plans=runner.cubic_preflight(prepared["context"],prepared["flask"],
            prepared["paths"]["output_dir"],max_native_calls=64,group_size=24)
        self.assertEqual(len(plans),24)
        self.assertTrue(all(groups.eligible_profile(runner._request(prepared["context"],prepared["flask"],
            prepared["paths"]["output_dir"],p)[0]) for p in plans))

    def test_all_waves_resume_cancel_and_receipt_replay(self):
        self.exercise_waves()

    def test_extended_workers_resume_cancel_and_receipt_replay(self):
        for workers in (8,16):
            with self.subTest(workers=workers):self.exercise_waves(workers)

    def exercise_waves(self,workers=None):
        _,_,folder=self.fixture(workers)
        p=local.establish(folder,64);out=p["paths"]["output_dir"];cancel=p["paths"]["cancel_file"]
        invocations=[]
        def process(argv,**kw):
            path=pathlib.Path(argv[1])
            lines=path.read_text("utf8").splitlines()
            it=int(next(l.split("=",1)[1] for l in lines if l.startswith("iterations=")))
            outputs=[pathlib.Path(l.split("=",1)[1]) for l in lines if l.startswith("json2=")]
            outputs += [pathlib.Path(l.split("+=json2=",1)[1]) for l in lines if "+=json2=" in l]
            number=len(invocations)
            invocations.append((len(outputs),it))
            for i,dest in enumerate(outputs):
                mean=180000+number*1000+i*100
                threads=workers if i==0 and workers is not None else 1
                sim={"options":{"seed":1000+number*100+i,"iterations":it+threads-1,"threads":threads,
                                "target_error":0,"deterministic":0}}
                if i==0:sim["profilesets"]={"results":[{"name":"candidate_%03d"%j,
                    "mean":180000+number*1000+j*100,"mean_stddev":500,"iterations":it}
                    for j in range(1,len(outputs))]}
                dest.write_text(json.dumps({"sim":sim,"mean":mean}),encoding="utf8")
            if number==0:cancel.touch()
            return mock.Mock(returncode=0)
        def ingest(req,raw):
            doc=json.loads(raw)
            return {"case_key":req["case_key"],"native_json_sha256":hashlib.sha256(raw).hexdigest(),
                "dps_mean":doc["mean"],"dps_sem":500,"dps_samples":req["iterations"]-1},doc
        def report():return runner.read_json(out/"V291_RESULT.json")
        def worker(batch,**kw):
            self.assertEqual(local.run_worker(folder,64,batch,**kw),0)
            return report()
        with mock.patch.object(extended,"available_cpu_count",return_value=16),mock.patch.object(groups.subprocess,"run",side_effect=process),mock.patch.object(groups.oil,"ingest_native_bytes",side_effect=ingest),mock.patch.object(runner.engine,"execute_one",side_effect=AssertionError("NO_ORDINARY_FALLTHROUGH")):
            r=worker(23);self.assertEqual(r["completed_cases"],0);self.assertEqual(invocations,[])
            r=worker(24);self.assertEqual(r["completed_cases"],24);self.assertEqual(r["status"],"PAUSED_USER_CANCEL")
            cancel.unlink()
            r=worker(15);self.assertEqual(r["completed_cases"],24)
            r=worker(0,cache_only=True);self.assertEqual(r["new_native_this_invocation"],0)
            self.assertEqual(invocations,[(24,56)])
            r=worker(32);self.assertEqual(r["completed_cases"],56)
            r=worker(8);self.assertEqual(r["completed_cases"],64);self.assertEqual(r["status"],"BUDGET_EXHAUSTED")
            self.assertEqual(invocations,[(24,56),(16,56),(16,56),(8,320)])
            self.assertEqual(r["policy"],cubic.SCHEMA)
            self.assertEqual(r["experimental_cubic24"]["schedule"],[24,16,16,8])
            self.assertEqual(r["experimental_profileset_group"]["group_process_launch_intents"],4)
            self.assertEqual(r["confidence_for_display"],.95)
            self.assertIsNotNone(r["confirmed_selected_pair_95"])
            self.assertTrue(r["no_global_optimum_proof"])
            rows=runner._load_journal(out/"V291_JOURNAL.jsonl")
            self.assertEqual(sum(x["iterations"] for x in rows),5696)
            if workers is not None:
                self.assertEqual(r["experimental_profileset_parallel"]["contract"],extended.CONTRACT)
                self.assertEqual(sum(x["samples"] for x in rows),5632)
                self.assertEqual(sum(x["reported_iterations"] for x in rows),5696+4*(workers-1))
                self.assertEqual([x["actual_threads"] for x in rows if x["actual_threads"]!=1],[workers]*4)
            self.assertEqual(len({x["simc_seed"] for x in rows}),64)
            saved=(out/"V291_JOURNAL.jsonl").read_bytes()
            again=worker(0,cache_only=True)
            self.assertEqual(again["new_native_this_invocation"],0)
            self.assertEqual(again["summary"],r["summary"])
            self.assertEqual(again["confirmed_selected_pair_95"],r["confirmed_selected_pair_95"])
            self.assertEqual((out/"V291_JOURNAL.jsonl").read_bytes(),saved)
            self.assertEqual(len(invocations),4)
            self.assertEqual(local.read_status(folder)["next_wave_candidates"],0)
            # Drift cannot lead to a new process.
            root=groups.group_root(out,24);plan=root/"plan.json"
            raw=plan.read_bytes();bad=json.loads(raw);bad["plans"][0]["decision"]="FOREIGN"
            plan.write_text(json.dumps(bad),encoding="utf8")
            self.assertEqual(local.run_worker(folder,64,0,cache_only=True),3)
            self.assertEqual(len(invocations),4)
            plan.write_bytes(raw)

    def test_narrow_geometry_rejected_before_native(self):
        from test_p3_hx_durable_longrun_offline import V291LongRun,F
        with tempfile.TemporaryDirectory() as d:
            ctx,binary,out=V291LongRun().fixture(d,cap=64)
            # Direct preflight guard for a narrow, even singleton domain.
            ctx["identity"]["scout_iterations"]=56;ctx["identity"]["confirm_iterations"]=320
            ctx["bundle"]["prepared"]["scenario"]["scenario"]["combat"]["report_options"]=PAIRS[0]
            with mock.patch.object(runner.constraints,"bounds",return_value=(100,(25,)*4,(25,)*4)):
                with self.assertRaisesRegex(ValueError,"LAB154_NARROW_GEOMETRY"):
                    runner.cubic_preflight(ctx,F,out,max_native_calls=64,group_size=24)
            self.assertFalse(out.exists())

    def test_addon_a_b_seal_same_explicit_planner(self):
        # Actual existing HTTP and SQLite lifecycle, synthetic installed
        # sources/workers. Verify only new planner input propagation.
        from tests.test_design_lab153_integration import aweb,bweb
        import sqlite3
        for cls,field,folder_name in ((aweb.AddonAWeb,"request","_addon_a_campaigns"),
                                      (bweb.BWeb,"payload","_addon_b_campaigns")):
            f=cls();f.setUp();self.addCleanup(f.doCleanups)
            payload=getattr(f,field)
            controls=(payload if field=="request" else payload["base_request"])["controls"]
            controls.update(report_options=PAIRS[0],research_profileset_group_size=24,research_cubic24=True)
            if field=="request":f.test_real_http_campaign_checkpoint_and_core_calls()
            else:f.test_exact_plan_lifecycle_restart_and_busy_lane()
            paths=list((f.root/folder_name).glob("*/campaign.sqlite3"))
            self.assertTrue(paths)
            for path in paths:
                with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
                    rows=db.execute("SELECT plan,effective_user FROM candidates").fetchall()
                self.assertTrue(rows)
                self.assertTrue(any(effective is not None for _,effective in rows))
                for raw,effective in rows:
                    c=json.loads(raw)["start_request"]["controls"]
                    self.assertTrue(c["research_cubic24"])
                    self.assertEqual(c["research_profileset_group_size"],24)
                    if effective is not None:
                        combat=json.loads(effective)["combat"]
                        self.assertTrue(combat["research_cubic24"])
                        self.assertEqual(combat["research_profileset_group_size"],24)
