"""PERF69 trace-only contracts. Synthetic files/source fixtures; no real SimC."""
import contextlib
import io
import json
import os
import pathlib
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"runner"), str(ROOT/"addons")]
import ssfindout_deep_prepare_trace as trace
import ssfindout_addon_a_execution as addon
import v293_local_longrun_session as worker
import v098_target_user_scenario_bootstrap as profile
from tests.test_joint_flask_cohort import JointFlaskCohort
import v098_target_user_scenario_bootstrap as bootstrap
import v216_environment_build_coordinator as owner
import v229_simc_only_source_seed as seed
import v230_simc_item_metadata as metadata
import v231_simc_tier_item_join as tier
from tests.test_v232_simc_only_ordinary_representative import make_fixture
from tests.test_v229_simc_only_source_seed import BUILD,OLD,REVISION

# Small synthetic connected fixture using existing v232 source fixture; no research branch dependency.
class Connected:
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=pathlib.Path(cls.tmp.name)/("wago_"+BUILD)
        cls.root.mkdir()
        cls.d=cls.root/"source"/"v256_full_pinned_simc"
        source=make_fixture()
        stamp=seed.inventory(source,simc_revision=REVISION,expected_build=BUILD,
            previous_game_build=OLD,expected_git_blob={k:seed.git_blob(v) for k,v in source.items()})
        source[seed.RECEIPT]=seed.canonical(stamp).encode("utf8")
        outputs={k:"source/v256_full_pinned_simc/"+k for k in source}
        def execute():
            for k,v in source.items():owner.stage_engine._atomic_write(cls.root/outputs[k],v)
        owner.stage_engine.execute_stage(root=cls.root,stage_id="fresh-v229-full-item-data-for-one-spec",
            stage_version="v229-reuse-three-download-one-v1",inputs={},outputs=outputs,execute=execute)
        t=tier.select(seed_directory=cls.d,cls="paladin",spec="retribution",set_option="season_token_test")
        rows=[{"item_id":iid,"name":f"season_{iid}","category":"plain_representative_candidate",
            "inventory_type":inv,"class_id":kind,"subclass_id":sub,"allowed_class_mask":2,
            "source_kinds":["raid_journal"],"item_set_id":0} for iid,inv,kind,sub in (
            (9020,5,4,4),(9021,6,4,4),(9022,8,4,4),(9011,9,4,4),(9024,16,4,0),
            (9012,11,4,0),(9025,11,4,0),(9010,17,2,8),(9023,2,4,0))]
        gear={"schema":owner.product_gear_db.SCHEMA,"status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,"item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},"items":rows,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},"new_native_calls":0,"new_api_calls":0}
        bridge={"schema":owner.tier_simc_bridge.SCHEMA,"status":"OBSERVED_CURRENT_RAID_CORRELATED_65_PIECE_TIER_CANDIDATE",
            "game_build":BUILD,"class_count":13,"piece_count":65,"season_membership_verified":False,
            "production_profile_promoted":False,"environment_ready":False,
            "classes":{"paladin":{"tier_piece_ids":t["tier_piece_ids"],"item_set_id":t["set_id"]}}}
        gp=cls.root/"gear.json";tp=cls.root/"tier.json"
        gp.write_text(json.dumps(gear),encoding="utf8");tp.write_text(json.dumps(bridge),encoding="utf8")
        cls.gp=gp
        gd={"candidate_path":str(gp)};td={"candidate_path":str(tp)}
        ref=owner._one_spec_ordinary_simc_stage(stage_root=cls.root,build=BUILD,
            fresh_gear=gd,tier_bridge=td,seed_directory=cls.d,
            request={"class":"paladin","spec":"retribution","target_ilevel":335})
        cls.ref=ref;cls.anchor=ref["source_stage"]["receipt_sha256"]
        cls.scope={"v232_stage_receipt_sha256":cls.anchor,"game_build":BUILD,"simc_revision":REVISION}
        cls.env={"fresh_one_spec_simc_representative":ref,
                 "fresh_ordinary_gear":gd,"fresh_tier_simc_candidate_bridge":td}
        cls.ids=[9001,9002,9012,9020,999999]
        cls.expected=metadata.from_seed(directory=cls.d,item_ids=cls.ids,allow_missing=True)
        cls.before=cls.inventory()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def inventory(cls):
        return {str(p.relative_to(cls.root)):seed.digest(p.read_bytes())
                for p in cls.root.rglob("*") if p.is_file()}
    def read(self,anchor=None,consumer=None,ids=None,**kw):
        return bootstrap._read_final_socket_metadata(directory=self.d,ids=self.ids if ids is None else ids,
            selected_enchant_consumer=consumer,preparation_item_metadata=None,
            environment_result=kw.get("env",self.env),compilation={"stage_root":str(self.root)},
            scope=kw.get("scope",self.scope),projection_anchor=anchor,build=BUILD,revision=REVISION)
    def assert_raw_tamper_does_not_bypass_original_failure(self,test):
        p=self.d/"item_data.inc";raw=p.read_bytes()
        try:
            changed=raw.replace(b"simc_item_9001",b"Simc_item_9001",1)
            test.assertNotEqual(changed,raw);p.write_bytes(changed)
            with test.assertRaisesRegex(metadata.ItemMetadataBlocked,"BYTES_NOT_IN_PINNED_SEED"):
                self.read(self.anchor)
        finally:p.write_bytes(raw)


# Section timing and recursive child accounting use real Python code events.
def child(n):
    if n < 0:
        raise ValueError("private fixture error")
    return n+1

def root(n):
    a=child(n)
    return child(a)

def catches():
    try:
        child(-1)
    except ValueError:
        pass
    return child(4)


@unittest.skipUnless(hasattr(sys, "monitoring"), "optional monitoring unavailable")
class DeepPrepare(unittest.TestCase):
    def test_event_tree_sections_unwind_thread_isolation_no_values(self):
        module=types.ModuleType("perf69_test_fixture")
        module.root=root;module.child=child;module.catches=catches
        targets={module.__name__:{"root":"TEST_ROOT","child":"TEST_CHILD","catches":"TEST_CATCH"}}
        anchors={"TEST_ROOT":(("a=child(n)","FIRST"),("return child(a)","SECOND"))}
        with mock.patch.dict(sys.modules,{module.__name__:module}), \
             mock.patch.object(trace,"_TARGETS",targets), \
             mock.patch.object(trace,"_TARGET_LABELS",frozenset(targets[module.__name__].values())), \
             mock.patch.object(trace,"_ROOTS",frozenset(("TEST_ROOT","TEST_CATCH"))), \
             mock.patch.object(trace,"_ANCHORS",anchors):
            with trace.capture() as t:
                t.mark("PARENT_TEST")
                self.assertEqual(root(2),4)
                self.assertEqual(catches(),5)
                other=threading.Thread(target=root,args=(15,))
                other.start();other.join()
                self.assertEqual(root(4),6)
                with self.assertRaisesRegex(ValueError,"private fixture"):
                    root(-1)
                with trace.capture() as busy:
                    self.assertEqual(busy.status,"UNAVAILABLE_CONCURRENT_TRACE")
                self.assertEqual(root(1),3)
            report=t.report()
            self.assertEqual(report["status"],"OBSERVED",report)
            self.assertEqual(report["incomplete_calls"],0)
            rows={tuple(r["path"]):r for r in report["rows"]}
            outer=rows["TEST_ROOT",]
            self.assertEqual((outer["calls"],outer["unwound"]),(4,1))
            self.assertEqual(rows["TEST_ROOT","TEST_CHILD"]["calls"],7)
            self.assertEqual(rows["TEST_CATCH","TEST_CHILD"]["unwound"],1)
            self.assertAlmostEqual(sum(outer["sections_seconds"].values()),outer["inclusive_seconds"],places=5)
            self.assertAlmostEqual(outer["exclusive_of_observed_children_seconds"]+
                rows["TEST_ROOT","TEST_CHILD"]["inclusive_seconds"],outer["inclusive_seconds"],places=5)
            self.assertNotIn("private fixture",json.dumps(report))
            self.assertTrue(all(r["phase"]=="PARENT_TEST" for r in report["rows"]))
            self.assertIsNone(sys.monitoring.get_tool(3))
            self.assertEqual(root(2),4)

    def test_reserved_tool_conflict_and_unsupported_skip(self):
        m=sys.monitoring
        if any(m.get_tool(i) is not None for i in (3,4)):
            self.skipTest("test requires spare tool IDs")
        for i in (3,4):
            m.use_tool_id(i,"other diagnostic")
        try:
            with trace.capture() as t:
                self.assertEqual(t.status,"UNAVAILABLE_TOOL_IN_USE")
                self.assertEqual(root(4),6)
            self.assertEqual([m.get_tool(i) for i in (3,4)],["other diagnostic"]*2)
        finally:
            for i in (3,4): m.free_tool_id(i)
        with mock.patch.object(sys,"monitoring",None):
            with trace.capture() as t:
                self.assertEqual(root(2),4)
            self.assertEqual(t.report()["status"],"UNAVAILABLE_PYTHON")

    def test_real_source_cohort_equal_and_failure_observed(self):
        case=JointFlaskCohort()
        case.setUp()
        try:
            baseline,_=case.run_cohort(0)
            with trace.capture() as t:
                t.mark("JOINT_F_SOURCE_BEGIN")
                result,_=case.run_cohort(0)
            self.assertEqual(result,baseline)
            data=t.report()
            self.assertEqual(data["status"],"OBSERVED",data)
            row=next(r for r in data["rows"] if r["path"]==["F_COHORT"])
            self.assertEqual(row["counts"]["reported_native_calls"],0)
            self.assertIn("ANCHOR_RECEIPT_LOCATE",row["sections_seconds"])
            self.assertIn("ANCHOR_PROFILE_LOCATE",row["sections_seconds"])
            self.assertAlmostEqual(sum(row["sections_seconds"].values()),row["inclusive_seconds"],places=5)
            case.failed=True;case.missing.clear()
            with trace.capture() as t:
                with self.assertRaisesRegex(Exception,"TAMPERED"):
                    case.run_cohort(0)
            self.assertEqual(t.report()["status"],"OBSERVED")
            row=next(r for r in t.report()["rows"] if r["path"]==["F_COHORT"])
            self.assertEqual(row["unwound"],1)
        finally:
            case.doCleanups()

    def test_real_selected_projection_exact_output_and_raw_drift(self):
        Connected.setUpClass()
        try:
            c=Connected()
            baseline=c.read(c.anchor)
            with trace.capture() as t:
                result=c.read(c.anchor)
            self.assertEqual(result,baseline)
            self.assertEqual(c.inventory(),c.before)
            data=t.report()
            self.assertEqual(data["status"],"OBSERVED",data)
            row=next(r for r in data["rows"] if r["path"][-1]=="ITEM_PROJECTION")
            self.assertEqual(row["counts"]["projected"],1)
            self.assertTrue(any(r["path"][-1]=="ITEM_PROJECT_ROWS" for r in data["rows"]))
            with trace.capture() as t:
                other=c.read(None)
            self.assertEqual(other,baseline)
            self.assertEqual(c.inventory(),c.before)
            self.assertTrue(any(r["path"][-1]=="ITEM_FULL_PARSE" for r in t.report()["rows"]))
            with trace.capture() as t:
                c.assert_raw_tamper_does_not_bypass_original_failure(self)
            self.assertEqual(c.inventory(),c.before)
            self.assertTrue(any(r["unwound"] for r in t.report()["rows"]))
        finally:
            Connected.tearDownClass()

    def test_original_profile_link_sections_and_raw_guard(self):
        import hashlib
        from v241_fresh_source_stage_adapter import generation_paths
        doc={"gear":{"season_build":"synthetic"},"tier":{"retail_build":"synthetic"}}
        revision="c"*40
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            paths={"catalog":root/generation_paths(False)["v213"][1],
                   "gear":root/"sources"/"gear.json","tier":root/"sources"/"tier.json"}
            for name,path in paths.items():
                path.parent.mkdir(parents=True,exist_ok=True)
                if name!="catalog":
                    path.write_text(json.dumps(doc[name]),encoding="utf8")
            sha={k:hashlib.sha256(paths[k].read_bytes()).hexdigest() for k in doc}
            paths["catalog"].write_text(json.dumps({"game_build":"synthetic",
                "simc_revision":revision,"manifest_sha256":"a"*64,
                "source_provenance":{"v191":{"sha256_by_input":{**sha,"budget":None}}}}),encoding="utf8")
            with mock.patch.object(profile.original_catalog,"verify_catalog",return_value=True):
                baseline=profile._v191_raw_gear_tier_link(doc,paths,revision)
                with trace.capture() as t:
                    self.assertEqual(profile._v191_raw_gear_tier_link(doc,paths,revision),baseline)
                    paths["gear"].write_text(json.dumps(doc["gear"])+" ",encoding="utf8")
                    with self.assertRaisesRegex(profile.UserScenarioBlocked,"GEAR_RAW_SHA_OR_BYTES_DRIFT"):
                        profile._v191_raw_gear_tier_link(doc,paths,revision)
            self.assertFalse(baseline["native_authorized"])
            r=t.report()
            self.assertEqual(r["status"],"OBSERVED",r)
            links=[row for row in r["rows"] if row["path"][-1]=="GEAR_TIER_LINK"]
            self.assertTrue(links)
            self.assertTrue(any(row["unwound"] for row in links))
            self.assertTrue(any("ORIGINAL_BYTES_READ" in row["sections_seconds"] for row in links))
            self.assertTrue(any(row["counts"]["bytes_read"]>0 for row in r["rows"]
                                if row["path"][-1]=="FILE_BYTES_READ" and "counts" in row))

    def test_actual_pair_cache_and_report_parse_counters(self):
        from tests.test_v278_sealed_simc_consumable_native_pair import TwoNativeOptions
        case=TwoNativeOptions()
        case.setUp()
        try:
            with trace.capture() as t:
                case.test_original_v269_measure_first_two_native_second_zero()
            r=t.report()
            self.assertEqual(r["status"],"OBSERVED",r)
            m=next(row for row in r["rows"] if row["path"]==["F_PAIR_MEASURE"])
            self.assertEqual(m["counts"]["reported_native_calls"],2)
            cases=[row for row in r["rows"] if row["path"][-1]=="F_PAIR_CASE"]
            self.assertEqual(sum(row["counts"].get("reused_cases",0) for row in cases),2)
            self.assertEqual(sum(row["counts"].get("non_reused_cases",0) for row in cases),2)
            self.assertTrue(any(row["path"][-1]=="F_REPORT_PARSE" for row in r["rows"]))
        finally:
            case.doCleanups()


    def test_parent_existing_record_opt_in_and_original_error(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)
            with mock.patch.dict(os.environ,{"SSFINDOUT_CASE_TIMING_TRACE":"0"}):
                timing=addon._AdvanceTiming(path,True)
                with timing.deep_prepare(): pass
                timing.record(1,"PREPARED")
            with mock.patch.dict(os.environ,{"SSFINDOUT_CASE_TIMING_TRACE":"1"}):
                timing=addon._AdvanceTiming(path,True)
                with self.assertRaisesRegex(profile.UserScenarioBlocked,""):
                    with timing.deep_prepare():
                        timing.mark("PREP_SELECTED_PROFILE")
                        profile.build({},None,None,None)
                timing.record(2,"PREPARE_FAILED")
            a,b=map(json.loads,(path/"V_ADDON_A_PHASE_TIMINGS.jsonl").read_text().splitlines())
            self.assertNotIn("deep_prepare",a)
            self.assertEqual(b["deep_prepare"]["status"],"OBSERVED")
            self.assertTrue(any(r["unwound"] for r in b["deep_prepare"]["rows"]))
            self.assertTrue(b["marks"])
            self.assertEqual(b["ordinal"],2)

    def test_connected_worker_cancel_resume_with_timing(self):
        from tests.test_joint_static_options import JointOptions
        case=JointOptions()
        real=worker.run_worker
        out=io.StringIO()
        def traced(*args,**kwargs):
            if not kwargs.get("cache_only"):kwargs["case_timing_trace"]=True
            return real(*args,**kwargs)
        try:
            with mock.patch.object(worker,"run_worker",side_effect=traced), \
                 contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
                case.test_perf42b_fresh_worker_admission_cancel_drift_and_resume()
        finally:
            case.doCleanups()
        logs=[json.loads(x.split(" ",1)[1]) for x in out.getvalue().splitlines()
              if x.startswith("V293_WORKER_PREPARE_TIMING ")]
        self.assertTrue(any(x["status"]=="BLOCKED" for x in logs))
        ready=[x for x in logs if x["status"]=="PREPARED"]
        self.assertTrue(ready,logs)
        self.assertTrue(any(x["deep_prepare"]["status"]=="OBSERVED" and
                            x["deep_prepare"]["rows"] for x in ready))

    def test_worker_failure_and_lock_contention_still_same_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)
            def fail_prepare(*args,**kw):
                return profile.build({},None,None,None)
            cfg={"native_budget":64}
            output=io.StringIO()
            # The fixture isolates the real Worker lock/failure/log boundary.
            with mock.patch.object(worker,"config",return_value=cfg), \
                 mock.patch.object(worker,"requested_execution_mode",return_value=(None,False,None)), \
                 mock.patch.object(worker,"prepare",side_effect=fail_prepare), \
                 mock.patch.object(worker,"state") as state, \
                 contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(worker.run_worker(path,64,1,case_timing_trace=True),3)
                self.assertEqual(state.call_args.args[1],"BLOCKED_OR_PARTIAL")
                self.assertEqual(state.call_args.kwargs["failure_stage"],"SESSION_PREPARE")
            line=next(s for s in output.getvalue().splitlines() if s.startswith("V293_WORKER_PREPARE_TIMING "))
            report=json.loads(line.split(" ",1)[1])
            self.assertEqual(report["status"],"BLOCKED")
            self.assertEqual(report["deep_prepare"]["status"],"OBSERVED")
            self.assertTrue(any(r["unwound"] for r in report["deep_prepare"]["rows"]))
            with worker.sessions.worker_lock(path), mock.patch.object(worker,"state") as state, \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(worker.run_worker(path,64,1,case_timing_trace=True),3)
                state.assert_not_called()


if __name__ == "__main__":
    unittest.main()
