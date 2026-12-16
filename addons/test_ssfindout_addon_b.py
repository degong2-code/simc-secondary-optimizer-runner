"""Real B planner/checkpoint and v113/v106 schemas; synthetic core execution."""
import copy, pathlib, sys, tempfile, unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT)]
import ssfindout_addon_b as b
import ssfindout_addon_a_execution as a
import v106_user_session_controller as ux
import ssfindout_talent_conversion as conv
import test_ssfindout_addon_a as fixtures
from tests.test_ssfindout_talent_conversion import raw_source,PAIRS,ALT,fake_init

class AddonB(unittest.TestCase):
    prepared_inputs=fixtures.AddonAExecution.prepared_inputs
    core_state=fixtures.AddonAExecution.core_state
    complete_core=fixtures.AddonAExecution.complete_core

    def setUp(self):
        fixtures.AddonAExecution.setUp(self)
        self.exe=self.folder.parent/"simc.exe";self.exe.write_bytes(b"test")
        raw=raw_source()
        self.request.update(binary=str(self.exe),installed_season_game_build="12.1.7.71401")
        controls=ux.standard_controls(("mage","fire"))
        # B must NOT require exactly two embellishments.
        controls.update(embellishments=[],final_T=3200,targets=3,duration_seconds=240,
                        power_infusion=True,max_single_stat_percent=70)
        self.request["controls"]=controls
        self.converter=conv.Converter(executable=self.exe,revision=self.request["revision"],
            game_build=self.request["installed_season_game_build"],binary_sha256=conv.file_sha(self.exe),
            trait_raw=raw,trait_git_blob=conv.git_blob(raw),cache_path=self.folder.parent/"conversions.sqlite3")
        with mock.patch.object(conv.Converter,"_smoke"),mock.patch.object(conv,"run_init",side_effect=fake_init):
            self.converter.convert("mage","fire",PAIRS)
            self.converter.convert("mage","fire",ALT)
        self.create=lambda folder,request,pairs: b.create_campaign(folder,request,pairs,converter=self.converter)
        self.advance=b.advance;self.cancel=b.cancel;self.status=b.campaign_status

    def test_plan_only_changes_talents(self):
        original=copy.deepcopy(self.request)
        plans=b.plan_candidates(self.request,[PAIRS,ALT],converter=self.converter)
        from v113_local_web_api import LongRunStartRequest
        fixed=LongRunStartRequest.model_validate(original).model_dump(mode="json")
        for plan in plans:
            expected=copy.deepcopy(fixed)
            expected["controls"]["talents"]=plan["controls"]["talents"]
            self.assertEqual(plan["start_request"],expected)
        self.assertEqual(self.request,original)
        self.assertEqual(self.create(self.folder,self.request,[PAIRS,ALT]),2)
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()
        with self.assertRaisesRegex(ux.SessionBlocked,"CAMPAIGN_SCHEMA"):
            a.campaign_status(self.folder)
        self.assertEqual(b.read_plan(self.folder)[0]["state"],"PENDING")

    def test_joint_intent_survives_each_talent_child(self):
        self.request["controls"].update(
            report_options={"report_details":False,"collect_action_sequence":False},
            research_profileset_group_size=64,research_cubic24=True,
            joint_static_intent={"flask":"auto","crafted":{}})
        before=copy.deepcopy(self.request)
        plans=b.plan_candidates(self.request,[PAIRS,ALT],converter=self.converter)
        self.assertEqual(len(plans),2)
        for plan in plans:
            self.assertEqual(plan["start_request"]["controls"]["joint_static_intent"],
                             before["controls"]["joint_static_intent"])
        self.assertNotEqual(plans[0]["controls"]["talents"],plans[1]["controls"]["talents"])
        self.assertEqual(self.request,before)
        self.jobs.longrun_prepare.assert_not_called()

    def test_shared_lifecycle_two_independent_results(self):
        self.create(self.folder,self.request,[PAIRS,ALT])
        with mock.patch.object(a,"verify_exact_two",side_effect=AssertionError("A constraint in B")):
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
            self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
            self.assertEqual(self.cancel(self.folder,self.jobs)["state"],"CAMPAIGN_PAUSED")
            self.assertEqual(self.advance(self.folder,self.jobs,resume=True)["state"],"CAMPAIGN_PAUSED")
            self.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",completed=2,attempts=2)
            self.assertEqual(self.advance(self.folder,self.jobs,resume=True)["state"],"ACTIVE")
            self.complete_core(mean=123456)
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
            partial=b.comparison_report(self.folder)
            self.assertEqual(partial["state"],"PARTIAL")
            self.assertEqual(partial["rows"][0]["talents"],"ABC")
            self.sid="b"*20
            self.jobs.longrun_prepare.return_value={"session_id":self.sid,
                "native_attempt_ceiling_cumulative":64,"new_dps_native_calls":0}
            self.core_state("NOT_STARTED")
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
            self.complete_core(mean=123000)
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        report=b.comparison_report(self.folder)
        self.assertEqual(report["schema"],"addon_b_observed_comparison_v1")
        self.assertEqual(report["state"],"COMPLETE")
        self.assertEqual([r["talents"] for r in report["rows"]],["ABC","DEF"])
        self.assertEqual(report["confidence_level"],0.95)
        self.assertEqual(report["unique_observed_sessions"],2)
        self.assertEqual(self.jobs.longrun_prepare.call_count,2)
        self.assertEqual(self.jobs.longrun_launch.call_count,3)
        self.assertEqual(b.read_completed_result(self.folder,2)["plan"]["conversion_key"],
                         report["rows"][1]["conversion_key"])

    def test_unresolved_and_duplicate_no_implicit_conversion(self):
        missing=[[1,1],[2,1],[6,1],[7,1]]
        with mock.patch.object(conv.Converter,"convert",side_effect=AssertionError("implicit conversion")):
            self.create(self.folder,self.request,[missing])
            self.assertEqual(b.read_plan(self.folder)[0]["state"],"UNRESOLVED")
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PARTIAL_SOURCE_PENDING")
            with self.assertRaisesRegex(ux.SessionBlocked,"DUPLICATE_EXACT_BUILD"):
                b.plan_candidates(self.request,[PAIRS,PAIRS[::-1]],converter=self.converter)
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()

    def test_binary_or_fixed_input_drift_held(self):
        self.create(self.folder,self.request,[PAIRS])
        self.exe.write_bytes(b"changed")
        with self.assertRaisesRegex(ux.SessionBlocked,"BINARY_OR_BUILD_DRIFT"):
            self.advance(self.folder,self.jobs)
        self.jobs.longrun_prepare.assert_not_called()
        self.assertEqual(self.status(self.folder)["current"]["state"],"HELD")
        self.exe.write_bytes(b"test")
        other=self.folder.with_name("input-drift")
        # new admitted converter after deliberate binary replacement
        raw=raw_source()
        self.converter=conv.Converter(executable=self.exe,revision=self.request["revision"],
            game_build=self.request["installed_season_game_build"],binary_sha256=conv.file_sha(self.exe),
            trait_raw=raw,trait_git_blob=conv.git_blob(raw),cache_path=self.converter.cache)
        self.create(other,self.request,[PAIRS])
        def drift(folder):
            saved=self.prepared_inputs(folder)
            saved["user"]["character"]["talents"]="wrong"
            return saved
        self.jobs.inputs.side_effect=drift
        with self.assertRaisesRegex(ux.SessionBlocked,"CORE_PREPARED_INPUT_DRIFT"):
            self.advance(other,self.jobs)
        self.jobs.longrun_launch.assert_not_called()

if __name__=="__main__":unittest.main()
