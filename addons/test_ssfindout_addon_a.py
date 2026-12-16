"""Independent Addon A control planning tests; no product acceptance gate."""
import copy
import pathlib
import sys
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v106_user_session_controller as ux

import v848_embellishment_recipe_source as emb_source

# Existing tests inject the verified-install and sealed-gear readers, not
# a real installed manifest/workspace. Explicitly model the legacy registry
# absence at that same source boundary. Never use malformed {} as proof
# of a legitimate legacy install (the production reader treats it as pending).
LEGACY_INSTALL={"game_build":"12.1.7.71319","simc_revision":"a"*40,
    "source_catalog_manifest_sha256":"c"*64,
    "source_catalog_artifact_sha256":"d"*64}

def craft_pair():
    return [
        {"slot":"wrists","item_id":101,"ilevel":334,
         "options":{"crafted_stats":"49/36","embellishment":"test_effect"}},
        {"slot":"feet","item_id":102,"ilevel":334,
         "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]


class AddonAControlPlan(unittest.TestCase):
    def planner(self):
        # Independent add-on is not on the core runtime import path.
        sys.path.insert(0,str(ROOT/"addons"))
        try:
            from ssfindout_addon_a import iter_control_candidates
            return iter_control_candidates
        finally:
            sys.path.pop(0)

    def test_distinct_trinket_pairs_and_original_conditions(self):
        from itertools import combinations
        base=ux.standard_controls()
        base.update(final_T=3150,power_infusion=True,
                    vary_combat_length_pct=20,fixed_time=True)
        before=copy.deepcopy(base)
        ids=[11,22,33,44,55,22]
        candidates=list(self.planner()(base,ids,craft_pair()))
        self.assertEqual(len(candidates),10)
        self.assertEqual([tuple(c["controls"]["trinket_ids"]) for c in candidates],
                         list(combinations(ids[:5],2)))
        self.assertEqual([c["ordinal"] for c in candidates],list(range(1,11)))
        for c in candidates:
            self.assertEqual(c["status"],"PENDING_CORE_SOURCE_VALIDATION")
            self.assertEqual(len(c["controls"]["embellishments"]),2)
            self.assertEqual({k:v for k,v in c["controls"].items()
                              if k not in ("trinket_ids","embellishments")},
                             {k:v for k,v in base.items()
                              if k not in ("trinket_ids","embellishments")})
            effective=ux.user_scenario(c["controls"],allow_inherent_variable=True,
                                       default_ordinary_combat=True)
            self.assertEqual(effective["target"]["final_T"],3150)
            self.assertTrue(effective["combat"]["power_infusion"])
        candidates[0]["controls"]["consumable_choices"]["food"]="changed"
        self.assertEqual(base,before)
        self.assertEqual(candidates[1]["controls"]["consumable_choices"],before["consumable_choices"])

    def test_joint_craft_intent_is_projected_per_child(self):
        base=ux.standard_controls()
        base.update(report_options={"report_details":False,"collect_action_sequence":False},
                    research_profileset_group_size=64,research_cubic24=True,
                    joint_static_intent={"flask":"auto","crafted":{}})
        rows=craft_pair()+[{"slot":"back","item_id":103,"ilevel":334,
                           "options":{"crafted_stats":"32/40","embellishment":"test_effect"}}]
        before=copy.deepcopy(base)
        plans=list(self.planner()(base,[11,22],rows,auto_craft_stats=True))
        self.assertEqual(len(plans),3)
        for plan in plans:
            c=plan["controls"]
            self.assertEqual(c["joint_static_intent"],{"flask":"auto","crafted":{
                r["slot"]:"auto" for r in c["embellishments"]}})
            self.assertEqual(ux.user_scenario(c,allow_inherent_variable=True)["joint_static_intent"],
                             c["joint_static_intent"])
        self.assertEqual(base,before)
        self.assertEqual(list(self.planner()(base,[11,22],rows))[0]["controls"]
                         ["joint_static_intent"]["crafted"],{"wrists":"locked","feet":"locked"})

    def test_physical_rows_and_structural_exclusions(self):
        base=ux.standard_controls()
        base["special_items"]=[{"slot":"back","item_id":80,"options":{}}]
        rows=[
            {"slot":"wrists","item_id":101,"ilevel":334,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}},
            {"slot":"wrists","item_id":101,"ilevel":331,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}},
            {"slot":"feet","item_id":102,"ilevel":334,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}},
            {"slot":"back","item_id":103,"ilevel":334,
             "options":{"crafted_stats":"49/36"}}]
        before=copy.deepcopy(rows)
        all_plans=list(self.planner()(base,[11,22],rows+[copy.deepcopy(rows[0])]))
        self.assertEqual(len(all_plans),6)
        self.assertTrue(all(len(p["controls"]["embellishments"])==2 for p in all_plans))
        survivors=[p for p in all_plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
        conflicts=[p for p in all_plans if p["status"]=="STRUCTURAL_CONFLICT"]
        self.assertEqual((len(survivors),len(conflicts)),(2,4))
        self.assertEqual({p["reason"] for p in conflicts},
                         {"V106_DUPLICATE_SELECTED_GEAR_SLOT","V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"})
        self.assertEqual(rows,before)
        self.assertTrue(any(len(p["controls"]["embellishments"])==2 for p in survivors))
        self.assertEqual({row["ilevel"] for p in survivors
                          for row in p["controls"]["embellishments"]
                          if row["slot"]=="wrists"},{331,334})

    def test_shared_effect_pins_preserve_exact_physical_assignments(self):
        base=ux.standard_controls()
        base["trinket_ids"]=[11,22]
        a,b=craft_pair()
        c=copy.deepcopy(a)
        c["options"]["embellishment"]="other_effect"
        d=copy.deepcopy(b)
        d["options"]["embellishment"]="other_effect"
        rows=[a,b,c,d]
        plans=list(self.planner()(base,None,rows,mode="embellishments",
                                 locked_effect_tokens=["test_effect"]))
        survivors=[p for p in plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
        # A+A, A+B, B+A; the two mixed physical placements are not equivalent.
        self.assertEqual(len(survivors),3)
        self.assertTrue(all(p["locks"]["effect_tokens"]==["test_effect"] and
                            p["locks"]["embellishments"]==[] for p in plans))
        self.assertEqual([p["ordinal"] for p in plans],list(range(1,len(plans)+1)))
        self.assertEqual({tuple((r["slot"],r["options"]["embellishment"])
                               for r in p["controls"]["embellishments"])
                          for p in survivors},
                         {(("wrists","test_effect"),("feet","test_effect")),
                          (("wrists","test_effect"),("feet","other_effect")),
                          (("feet","test_effect"),("wrists","other_effect"))})
        pinned=list(self.planner()(base,None,rows,mode="embellishments",
                                  locked_embellishments=[a],
                                  locked_effect_tokens=["other_effect"]))
        self.assertEqual(len([p for p in pinned if p["status"]==
                              "PENDING_CORE_SOURCE_VALIDATION"]),1)
        self.assertTrue(all(a in p["controls"]["embellishments"] for p in pinned))
        with self.assertRaisesRegex(ux.SessionBlocked,"LOCKED_EFFECT_TOKENS_NOT_IN_POOL"):
            list(self.planner()(base,None,rows,mode="embellishments",
                               locked_effect_tokens=["missing"]))

    def test_invalid_pool_and_lazy_no_native_or_environment(self):
        plan=self.planner()
        base=ux.standard_controls()
        for ids,rows in [([11,11],craft_pair()),([11,True],craft_pair()),
                         ([11,22],[]),([11,22],craft_pair()[:1]),
                         ([11,22],[craft_pair()[0]]*2),
                         ([11,22],[{"slot":"feet"}])]:
            with self.assertRaises((ux.SessionBlocked,ValueError,KeyError,TypeError)):
                list(plan(base,ids,rows))
        # Old 0/1 count selection no longer exists in the Addon A interface.
        for count in (0,1):
            with self.assertRaises(TypeError):
                plan(base,[11,22],craft_pair(),embellishment_counts=[count])
        with mock.patch.object(ux.bootstrap,"build",side_effect=AssertionError("NO_BUILD")), \
             mock.patch.object(ux,"store_session",side_effect=AssertionError("NO_SESSION")):
            iterator=plan(base,list(range(1,1001)),craft_pair())
            self.assertEqual(next(iterator)["controls"]["trinket_ids"],[1,2])
            self.assertEqual(next(iterator)["controls"]["trinket_ids"],[1,3])
            iterator.close()



    def test_existing_core_start_request_preserves_outer_contract(self):
        from ssfindout_addon_a import iter_start_requests
        from v113_local_web_api import LongRunStartRequest
        base=ux.standard_controls()
        base.update(final_T=3150,power_infusion=True)
        request=dict(controls=base,binary="fixture/simc",revision="a"*40,
                     installed_season_game_build="12.1.7.71319",
                     installed_manifest_sha256="b"*64,
                     selected_oil_item_ids_by_hand={"main_hand":123},
                     user_socket_total=5,user_special_gem_id=456,
                     selected_flask_item_id=789,max_native_calls=64,
                     continuous=True,max_elapsed_seconds=1800)
        original=copy.deepcopy(request)
        expected=LongRunStartRequest.model_validate(request).model_dump(mode="json")
        with mock.patch.object(ux.bootstrap,"build",side_effect=AssertionError("NO_BUILD")), \
             mock.patch.object(ux,"store_session",side_effect=AssertionError("NO_SESSION")):
            plans=list(iter_start_requests(request,[11,22,33],craft_pair()))
        self.assertEqual(len(plans),3)
        for plan in plans:
            actual=LongRunStartRequest.model_validate(plan["start_request"]).model_dump(mode="json")
            self.assertEqual({k:v for k,v in actual.items() if k!="controls"},
                             {k:v for k,v in expected.items() if k!="controls"})
            self.assertEqual(actual["controls"],plan["controls"])
            self.assertEqual(len(actual["controls"]["embellishments"]),2)
            self.assertEqual(plan["status"],"PENDING_CORE_SOURCE_VALIDATION")
        self.assertEqual(request,original)
        bad=copy.deepcopy(request)
        bad["installed_manifest_sha256"]=None
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_EXACT_INSTALLED_SEASON_REQUIRED"):
            list(iter_start_requests(bad,[11,22],craft_pair()))
        conflicting=craft_pair()
        conflicting[1]["slot"]=conflicting[0]["slot"]
        result=list(iter_start_requests(request,[11,22],conflicting))
        self.assertEqual(result[0]["status"],"STRUCTURAL_CONFLICT")
        self.assertNotIn("start_request",result[0])


    def test_read_only_source_limit_subset_reused_and_not_admission(self):
        import tempfile
        import v216_environment_build_coordinator as owner
        from ssfindout_addon_a import iter_start_requests
        request=dict(controls=ux.standard_controls(),binary="fixture/simc",
                     revision="a"*40,installed_season_game_build="12.1.7.71319",
                     installed_manifest_sha256="b"*64,max_native_calls=64,
                     continuous=True)
        # Synthetic installed-catalog reader results. Run the real v101
        # combined-limit validator, not a reimplemented count.
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":[
            {"item_id":11,"category":"trinket"},
            {"item_id":22,"category":"trinket"},
            {"item_id":33,"category":"trinket","source_kinds":["crafted_fixed_gear"]}]}}}}
        limits={11:{"kind":"unique","limit_category_id":1,"equipment_quantity":1},
                22:{"kind":"unique","limit_category_id":1,"equipment_quantity":1},
                33:{"kind":"embellishment","limit_category_id":2,"equipment_quantity":2}}
        with tempfile.TemporaryDirectory() as root:
            with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
                 mock.patch.object(owner,"find_verified_installed_season_environment",
                                   return_value=(LEGACY_INSTALL,catalog)) as installed, \
                 mock.patch.object(owner,"read_trinket_equipment_limits",
                                   return_value=limits) as reader, \
                 mock.patch.object(ux.bootstrap,"build",side_effect=AssertionError("NO_BUILD")), \
                 mock.patch.object(ux,"store_session",side_effect=AssertionError("NO_SESSION")):
                plans=list(iter_start_requests(request,[11,22,33,44],craft_pair(),
                                               sessions_root=root))
                installed.assert_called_once_with(root,334,
                    expected_game_build="12.1.7.71319",
                    expected_installed_manifest_sha256="b"*64,
                    exact_catalog_documents=True)
                reader.assert_called_once_with(stage_root=pathlib.Path(root).resolve()/
                    "_fresh_season_sources"/"wago_12.1.7.71319",
                    build="12.1.7.71319",item_ids={11,22,33},crafted_ids={33})
            self.assertEqual(len(plans),12)
            blocked=[p for p in plans if p["status"]=="OBSERVED_SOURCE_CONFLICT"]
            pending=[p for p in plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
            self.assertEqual((len(blocked),len(pending)),(4,8))
            self.assertEqual({p["reason"] for p in blocked},{
                "V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"})
            self.assertTrue(all("start_request" not in p for p in blocked))
            smaller=[p for p in pending if len(p["controls"]["embellishments"])==1]
            self.assertEqual(len(smaller),6)
            self.assertTrue(all(33 in p["controls"]["trinket_ids"] and
                                p["source_check"]["positive_total_embellishment_count"]==2
                                for p in smaller))
            self.assertEqual(len([p for p in pending if len(p["controls"]["embellishments"])==2]),2)
            self.assertTrue(all(44 not in p["source_check"]["observed_limit_item_ids"]
                                for p in pending))
            with mock.patch.object(owner,"find_verified_installed_season_environment",
                                   return_value=None), \
                 mock.patch.object(owner,"read_trinket_equipment_limits") as reader:
                missing=list(iter_start_requests(request,[11,22],craft_pair(),sessions_root=root))
                reader.assert_not_called()
                self.assertEqual(missing[0]["status"],"PENDING_CORE_SOURCE_VALIDATION")
                self.assertEqual(missing[0]["source_check"]["status"],"EXACT_INSTALL_NOT_FOUND")


    def test_three_modes_keep_fixed_dimensions_exact_and_counts(self):
        from itertools import combinations
        from ssfindout_addon_a import iter_start_requests
        base=ux.standard_controls()
        base["trinket_ids"]=[55,11]  # Deliberately not sorted.
        base["embellishments"]=list(reversed(craft_pair()))
        base["final_T"]=3150
        base["power_infusion"]=True
        before=copy.deepcopy(base)
        rows=craft_pair()+[
            {"slot":"back","item_id":103,"ilevel":331,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        ids=[11,22,33,44,55]
        request=dict(controls=base,binary="fixture/simc",revision="a"*40,
                     installed_season_game_build="12.1.7.71319",
                     installed_manifest_sha256="b"*64,max_native_calls=64)
        modes=[("trinkets",ids,None,10),("embellishments",None,rows,3),
               ("joint",ids,rows,30)]
        for mode,tpool,epool,count in modes:
            with self.subTest(mode=mode):
                plans=list(iter_start_requests(request,tpool,epool,mode=mode))
                self.assertEqual(len(plans),count)
                self.assertEqual([p["ordinal"] for p in plans],list(range(1,count+1)))
                self.assertTrue(all(p["mode"]==mode for p in plans))
                self.assertTrue(all(p["status"]=="PENDING_CORE_SOURCE_VALIDATION"
                                    for p in plans))
                pairs=set()
                for p in plans:
                    c=p["controls"]
                    self.assertEqual(c,p["start_request"]["controls"])
                    self.assertEqual(len(c["embellishments"]),2)
                    self.assertEqual(c["final_T"],3150)
                    self.assertTrue(c["power_infusion"])
                    if mode=="trinkets":
                        self.assertEqual(c["embellishments"],before["embellishments"])
                    if mode=="embellishments":
                        self.assertEqual(c["trinket_ids"],[55,11])
                    pairs.add((tuple(c["trinket_ids"]),ux.canonical(c["embellishments"])))
                self.assertEqual(len(pairs),count)
                plans[0]["controls"]["embellishments"][0]["options"]["embellishment"]="changed"
                self.assertEqual(base,before)
        plan=self.planner()
        for mode,tpool,epool in (("trinkets",ids,rows),
                                 ("embellishments",ids,rows),
                                 ("unknown",ids,rows)):
            with self.assertRaises(ux.SessionBlocked):
                list(plan(base,tpool,epool,mode=mode))
        for fixed in ([],craft_pair()[:1]):
            with self.assertRaisesRegex(ux.SessionBlocked,"TWO_FIXED_CRAFT_ROWS_REQUIRED"):
                list(plan({**base,"embellishments":fixed},ids,mode="trinkets"))
        with self.assertRaisesRegex(ux.SessionBlocked,"TWO_FIXED_DISTINCT_TRINKETS_REQUIRED"):
            list(plan({**base,"trinket_ids":[55,55]},None,rows,mode="embellishments"))

    def test_fixed_trinket_mode_reuses_exact_source_limit_pool(self):
        from ssfindout_addon_a import iter_start_requests
        import v216_environment_build_coordinator as owner
        base=ux.standard_controls()
        base["trinket_ids"]=[55,11]
        request=dict(controls=base,binary="fixture/simc",revision="a"*40,
                     installed_season_game_build="12.1.7.71319",
                     installed_manifest_sha256="b"*64,max_native_calls=64)
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":[
            {"item_id":55,"category":"trinket"},
            {"item_id":11,"category":"trinket"}]}}}}
        limits={i:{"kind":"unique","limit_category_id":1,"equipment_quantity":1}
                for i in (55,11)}
        rows=craft_pair()+[{"slot":"back","item_id":103,"ilevel":334,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)) as installed, \
             mock.patch.object(owner,"read_trinket_equipment_limits",
                               return_value=limits) as reader:
            plans=list(iter_start_requests(request,embellishment_candidates=rows,
                                           mode="embellishments",sessions_root="fixture"))
            installed.assert_called_once()
            reader.assert_called_once()
            self.assertEqual(reader.call_args.kwargs["item_ids"],{55,11})
        self.assertEqual(len(plans),3)
        self.assertTrue(all(p["controls"]["trinket_ids"]==[55,11] and
                            p["status"]=="OBSERVED_SOURCE_CONFLICT" and
                            "start_request" not in p for p in plans))


class LocalWorkerTimingOptIn(unittest.TestCase):
    def test_explicit_environment_enables_only_native_worker(self):
        import os
        import v293_local_longrun_session as lr
        args=["--session","fixture","--max-native-calls","64","--continuous"]
        for value,extra,expected in (
                ("",[],False),("true",[],False),("1",[],True),
                ("1",["--cache-only"],False),
                ("1",["--portable-archive","fixture.zip"],False)):
            with self.subTest(value=value,extra=extra), \
                 mock.patch.dict(os.environ,{"SSFINDOUT_CASE_TIMING_TRACE":value}), \
                 mock.patch.object(lr,"run_worker",return_value=0) as worker:
                self.assertEqual(lr.main(args+extra),0)
                self.assertEqual(worker.call_args.kwargs.get("case_timing_trace",False),expected)
                if not expected:
                    self.assertNotIn("case_timing_trace",worker.call_args.kwargs)

    def test_worker_forwards_opt_in_without_changing_native_budget(self):
        import contextlib,io,json,tempfile
        import v293_local_longrun_session as lr
        with tempfile.TemporaryDirectory() as root:
            folder=pathlib.Path(root)
            prepared={"context":{"fixture":True},"flask":{},
                      "paths":{"output_dir":folder/"out","native_binary":folder/"simc",
                               "cancel_file":folder/"CANCEL"}}
            with mock.patch.object(lr,"config",return_value={"native_budget":64}), \
                 mock.patch.object(lr,"prepare",return_value=prepared) as prepare, \
                 mock.patch.object(lr,"state"), \
                 mock.patch.object(lr.durable,"run",return_value={
                     "status":"BUDGET_EXHAUSTED","new_native_this_invocation":0}) as run, \
                 contextlib.redirect_stdout(io.StringIO()) as log:
                self.assertEqual(lr.run_worker(folder,64,4,continuous=True),0)
                prepare.assert_called_once_with(folder.resolve(),64)
                self.assertEqual(log.getvalue(),"")
                baseline=run.call_args
                self.assertNotIn("case_timing_trace",baseline.kwargs)
                self.assertEqual(lr.run_worker(folder,64,4,continuous=True,case_timing_trace=True),0)
                self.assertEqual(run.call_args.args,baseline.args)
                self.assertEqual(run.call_args.kwargs,{**baseline.kwargs,"case_timing_trace":True})
                self.assertTrue(callable(prepare.call_args.kwargs["_prepare_timing"]))
                prefix="V293_WORKER_PREPARE_TIMING "
                line=log.getvalue().strip()
                self.assertTrue(line.startswith(prefix))
                observed=json.loads(line[len(prefix):])
                self.assertEqual(observed["status"],"PREPARED")
                self.assertEqual([r["phase"] for r in observed["marks"]],[
                    "V293_WORKER_ENTRY","V293_LOCK_ACQUIRED","V293_PREPARE_BEGIN",
                    "V293_PREPARE_END","V293_RUNNING_STATE_WRITTEN"])
                elapsed=[r["elapsed_seconds"] for r in observed["marks"]]
                self.assertEqual(elapsed,sorted(elapsed))
                self.assertGreaterEqual(elapsed[0],0)
                self.assertEqual(lr.run_worker(folder,64,0,cache_only=True,case_timing_trace=True),0)
                self.assertEqual(log.getvalue().strip(),line)
                self.assertNotIn("case_timing_trace",run.call_args.kwargs)
                self.assertEqual(run.call_args.kwargs["max_new_native_this_invocation"],0)
                self.assertEqual(prepare.call_args.kwargs,{})
                calls=run.call_count
                prepare.side_effect=ValueError("SYNTHETIC_PREPARE_BLOCKED")
                self.assertEqual(lr.run_worker(folder,64,4,case_timing_trace=True),3)
                self.assertEqual(run.call_count,calls)
                blocked=json.loads(log.getvalue().splitlines()[-1][len(prefix):])
                self.assertEqual(blocked["status"],"BLOCKED")
                self.assertEqual(blocked["marks"][-1]["phase"],"V293_PREPARE_BLOCKED")


class AddonAExecution(unittest.TestCase):
    """Actual campaign DB/lock and request schema, synthetic core I/O only."""
    def setUp(self):
        import tempfile
        from ssfindout_addon_a_execution import create_campaign,advance,cancel,campaign_status
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=pathlib.Path(tmp.name)/"campaign"
        self.create=create_campaign;self.advance=advance;self.cancel=cancel
        self.status=campaign_status
        base=ux.standard_controls()
        base["embellishments"]=craft_pair()
        self.request=dict(controls=base,binary="fixture/simc",revision="a"*40,
                     installed_season_game_build="12.1.7.71319",
                     installed_manifest_sha256="b"*64,max_native_calls=64,
                     continuous=True,max_elapsed_seconds=1800)
        self.jobs=mock.Mock()
        self.jobs.assert_calculation_idle=mock.Mock()
        self.sid="a"*20
        self.jobs.folder.side_effect=lambda sid: pathlib.Path(tmp.name)/sid
        self.jobs.longrun_prepare.return_value={
            "session_id":self.sid,"native_attempt_ceiling_cumulative":64,
            "new_dps_native_calls":0}
        self.jobs.inputs.side_effect=self.prepared_inputs
        self.jobs.longrun_result_context.side_effect=(
            lambda folder,include_result=False: (
                (self.jobs.longrun_result.return_value,
                 self.jobs.longrun_result_context.return_value) if include_result else
                self.jobs.longrun_result_context.return_value))
        self.core_state("NOT_STARTED")

    def prepared_inputs(self,folder):
        req=self.jobs.longrun_prepare.call_args.args[0]
        user=ux.user_scenario(req.controls,allow_inherent_variable=True,
                              default_ordinary_combat=True)
        if not (req.controls.get("talents") or "").strip():
            user["character"]["talents"]="fixture_resolved_default"
        for row in user["embellishments"]:
            row.setdefault("ilevel",331)
        return {"session_id":folder.name,"user":user,
                "current_season_product":True,
                "installed_season_game_build":req.installed_season_game_build,
                "installed_manifest_sha256":req.installed_manifest_sha256,
                "revision":req.revision,
                "verified_oil_item_ids_by_hand":(
                    req.selected_oil_item_ids_by_hand or
                    {hand:123 for hand in user["oil_hands"]}),
                "verified_user_variant":None}

    def core_state(self,status,*,active=False,worker=None,completed=0,attempts=0):
        self.jobs.longrun_status.return_value={
            "enabled":True,"session_id":self.sid,"native_budget":64,
            "active":active,"result_ready":completed>0,
            "result_file_saved":completed>0,
            "progress":{"status":status,"completed_jobs":completed,
                        "native_attempts":attempts,
                        "worker":{} if worker is None else {"status":worker}}}
        self.jobs.is_active.return_value=active

    def complete_core(self,mean=123456.0,sem=100.0,T=3200):
        from v293_local_longrun_session import user_result
        from v061_scenario_contract import STATS
        self.core_state("BUDGET_EXHAUSTED",worker="BUDGET_EXHAUSTED",
                        completed=64,attempts=64)
        # Exercise the real projection of a synthetic v291 report.
        oil=dict(zip(STATS,[16,16,0,0]))
        vector=dict(zip(STATS,[400,1400,900,T-2700]))
        projected=user_result({"confidence_for_display":0.95,
            "no_global_optimum_proof":True,"summary":{
                "underlying_B":T-32,"final_T":T,"fixed_O":oil,
                "observed_best_T":vector,"observed_best_dps":mean,
                "observed_best_sem":sem,"observed_unique_targets":56,
                "material_alternatives":[]}})
        result={"session_id":self.sid,"status":"BUDGET_EXHAUSTED",
                "completed_cases":64,"native_calls_cumulative":64,
                "global_optimum_proven":False,"user_result":projected}
        req=self.jobs.longrun_prepare.call_args.args[0]
        self.jobs.longrun_result.return_value=result
        self.jobs.longrun_result_context.return_value={
            "session_id":self.sid,"native_calls_cumulative":64,
            "user_result":result["user_result"],
            "revision":req.revision,
            "user":self.prepared_inputs(pathlib.Path(self.sid))["user"]}
        return result

    def test_research_cross_axis_wave_exact_geometry_and_read_only(self):
        import sqlite3
        from itertools import combinations
        import ssfindout_addon_a_execution as execution
        pairs=list(combinations(range(11,17),2))
        def plans():
            for i,pair in enumerate(pairs):
                for j in range(105):
                    craft=craft_pair()
                    craft[0]["item_id"]+=1000+j
                    # Same effect token, distinct exact physical layouts.
                    yield {"ordinal":i*105+j+1,"locks":{},"mode":"joint",
                           "controls":{"trinket_ids":list(pair),
                                       "embellishments":craft},
                           "start_request":{}}
        self.assertEqual(execution._create_campaign(self.folder,plans(),
                         mode="joint",schema=execution.A_SCHEMA),1575)
        path=self.folder/execution.DB
        raw=path.read_bytes()
        wave=execution.research_cross_axis_wave(self.folder)
        self.assertEqual(wave,[1+106*i for i in range(15)])
        self.assertEqual(execution.research_cross_axis_wave(self.folder,limit=3),
                         wave[:3])
        self.assertEqual(path.read_bytes(),raw)
        # Model the historical 11 completions in one axis, plus a sparse
        # selection with active, excluded and unresolved rows. These are
        # artificial statuses, not reused actual PC DPS observations.
        with sqlite3.connect(path) as db:
            db.execute("UPDATE candidates SET state='COMPLETE' WHERE ordinal<=11")
            db.execute("UPDATE candidates SET state='EXCLUDED' WHERE ordinal=117")
            db.execute("UPDATE candidates SET state='ACTIVE' WHERE ordinal=118")
            db.execute("UPDATE candidates SET state='UNRESOLVED' WHERE ordinal=119")
        raw=path.read_bytes()
        wave=execution.research_cross_axis_wave(self.folder)
        self.assertEqual(len(wave),15)
        self.assertEqual(len({(n-1)//105 for n in wave}),15)
        self.assertEqual(len({(n-1)%105 for n in wave}),15)
        self.assertTrue(all((n-1)%105>=11 for n in wave))
        self.assertEqual((wave[-1]-1)//105,0)
        self.assertTrue(set(wave).isdisjoint(set(range(1,12))|{117,118,119}))
        self.assertEqual(execution.research_cross_axis_wave(self.folder),wave)
        self.assertEqual(path.read_bytes(),raw)
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()

    def test_sliced_research_keeps_64_cap_and_reenters_same_session(self):
        import sqlite3
        import ssfindout_addon_a_execution as ex
        schema=ex.A_SLICE_SCHEMA
        self.assertEqual(self.create(self.folder,self.request,[11,22,33],craft_pair(),
                                     research_slices=True),3)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CAMPAIGN_SCHEMA"):
            self.status(self.folder)
        users={};sids={}
        def select(ordinal):
            self.sid=sids.setdefault(ordinal,"%020x"%ordinal)
        def observe(ordinal,count,mean,*,status="PAUSED_INVOCATION_NATIVE_BUDGET"):
            select(ordinal)
            report=self.complete_core(mean=mean)
            report.update(status=status,completed_cases=count,native_calls_cumulative=count)
            self.jobs.longrun_result_context.return_value.update(
                user=users[ordinal],native_calls_cumulative=count,user_result=report["user_result"])
            self.core_state(status,worker=status,completed=count,attempts=count)
            return report
        for ordinal,mean in ((1,120000.),(2,130000.),(3,125000.)):
            select(ordinal)
            self.jobs.longrun_prepare.return_value={"session_id":self.sid,
                "native_attempt_ceiling_cumulative":64,"new_dps_native_calls":0}
            self.core_state("NOT_STARTED")
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"PREPARED")
            users[ordinal]=self.prepared_inputs(pathlib.Path(self.sid))["user"]
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"ACTIVE")
            self.assertEqual(self.jobs.longrun_launch.call_args.kwargs["batch"],16)
            self.assertFalse(self.jobs.longrun_launch.call_args.kwargs["continuous"])
            if ordinal==1:
                self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=5,attempts=5)
                self.assertEqual(self.cancel(self.folder,self.jobs,schema=schema)["state"],"CAMPAIGN_PAUSED")
                observe(ordinal,5,mean,status="PAUSED_USER_CANCEL")
                self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"CAMPAIGN_PAUSED")
                self.assertEqual(self.advance(self.folder,self.jobs,schema=schema,resume=True)["state"],"ACTIVE")
                self.assertEqual(self.jobs.longrun_launch.call_args.kwargs["batch"],11)
            observe(ordinal,16,mean)
            event=self.advance(self.folder,self.jobs,schema=schema)
            self.assertEqual((event["ordinal"],event["state"],event["checkpoint"]["sequence"]),
                             (ordinal,"SLICED",ordinal))
            self.assertFalse(event["checkpoint"]["terminal"])
        self.assertEqual(ex.comparison_report(self.folder,schema=schema)["completed_count"],0)
        # A released partial is neither a finished result nor permission to
        # launch from altered/inconsistent saved context.
        self.assertEqual(ex.campaign_current(self.folder,schema=schema)["ordinal"],2)
        observe(2,16,130001.)
        launches=self.jobs.longrun_launch.call_count
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_SLICE_RELEASED_SESSION_DRIFT"):
            self.advance(self.folder,self.jobs,schema=schema)
        self.assertEqual(self.jobs.longrun_launch.call_count,launches)
        self.assertEqual(ex.campaign_current(self.folder,schema=schema)["ordinal"],2)
        self.assertEqual(len(ex.read_research_slice_history(self.folder,2)["checkpoints"]),1)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CAMPAIGN_SCHEMA"):
            ex.research_warm_start_hints(self.folder,self.jobs,2,target_seal={},schema=schema)
        for ordinal,mean in ((2,130000.),(3,125000.),(1,120000.)):
            self.assertEqual(ex.campaign_current(self.folder,schema=schema)["ordinal"],ordinal)
            observe(ordinal,16,mean)
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"ACTIVE")
            self.assertEqual(self.jobs.longrun_launch.call_args.kwargs["batch"],16)
            observe(ordinal,32,mean)
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"SLICED")
        for ordinal,mean in ((2,130000.),(3,125000.),(1,120000.)):
            observe(ordinal,32,mean)
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"ACTIVE")
            self.assertEqual(self.jobs.longrun_launch.call_args.kwargs["batch"],32)
            observe(ordinal,64,mean,status="BUDGET_EXHAUSTED")
            self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"COMPLETE")
        self.assertEqual(self.advance(self.folder,self.jobs,schema=schema),{"state":"COMPLETE"})
        self.assertEqual(self.jobs.longrun_prepare.call_count,3)
        self.assertEqual(self.jobs.longrun_launch.call_count,10)
        self.assertGreaterEqual(self.jobs.assert_calculation_idle.call_count,13)
        for call in self.jobs.longrun_launch.call_args_list:
            self.assertEqual(call.kwargs["budget"],64)
            self.assertFalse(call.kwargs["continuous"])
        histories=[ex.read_research_slice_history(self.folder,i)["checkpoints"] for i in (1,2,3)]
        self.assertEqual(sorted(r["sequence"] for h in histories for r in h),list(range(1,10)))
        self.assertTrue(all([r["native_attempts"] for r in h]==[16,32,64] and
                            [r["terminal"] for r in h]==[False,False,True] for h in histories))
        self.assertEqual(ex.comparison_report(self.folder,schema=schema)["completed_count"],3)
        raw=(self.folder/ex.DB).read_bytes()
        self.assertEqual(self.cancel(self.folder,self.jobs,schema=schema),{"state":"COMPLETE"})
        self.assertEqual((self.folder/ex.DB).read_bytes(),raw)

    def test_sliced_research_holds_unverified_boundary_and_rejects_wrong_budget(self):
        import ssfindout_addon_a_execution as ex
        schema=ex.A_SLICE_SCHEMA
        self.assertEqual(self.create(self.folder,self.request,[11,22,33],craft_pair(),
                                     research_slices=True),3)
        self.advance(self.folder,self.jobs,schema=schema)
        self.advance(self.folder,self.jobs,schema=schema)
        result=self.complete_core()
        result.update(status="PAUSED_INVOCATION_NATIVE_BUDGET",completed_cases=15,
                      native_calls_cumulative=15)
        self.jobs.longrun_result_context.return_value["native_calls_cumulative"]=15
        self.core_state("PAUSED_INVOCATION_NATIVE_BUDGET",
                        worker="PAUSED_INVOCATION_NATIVE_BUDGET",completed=15,attempts=15)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_SLICE_INCOMPLETE_INVOCATION"):
            self.advance(self.folder,self.jobs,schema=schema)
        self.assertEqual(ex.campaign_current(self.folder,schema=schema)["ordinal"],1)
        self.assertEqual(ex.read_research_slice_history(self.folder,1)["checkpoints"],[])
        self.assertEqual(self.jobs.longrun_launch.call_count,1)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_SLICE_RESEARCH_REQUIRES_64"):
            self.create(self.folder.with_name("wrong-budget"),{**self.request,"max_native_calls":32},
                        [11,22,33],craft_pair(),research_slices=True)

    def test_research_rank_full_lifecycle_without_skipping_lower_ordinals(self):
        import sqlite3
        from fastapi import HTTPException
        import ssfindout_addon_a_execution as execution
        schema=execution.A_RESEARCH_SCHEMA
        rows=craft_pair()+[{"slot":"hands","item_id":103,"ilevel":334,
                            "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        self.assertEqual(self.create(self.folder,self.request,[11,22,33],rows,
                                     research_cross_axis=True),9)
        # Legacy callers and older product versions must not interpret rank
        # cursor as an ordinal. Ordinary A/B campaign format stays unchanged.
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CAMPAIGN_SCHEMA"):
            self.status(self.folder)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_RESEARCH_JOINT_ONLY"):
            self.create(self.folder.with_name("invalid"),self.request,[11,22],
                        mode="trinkets",research_cross_axis=True)
        order=[1,5,9,2,3,4,6,7,8]
        path=self.folder/execution.DB
        with sqlite3.connect(path) as db:
            self.assertEqual([r[0] for r in db.execute(
                "SELECT ordinal FROM candidates ORDER BY research_rank")],order)
        for rank,ordinal in enumerate(order,1):
            with self.subTest(rank=rank,ordinal=ordinal):
                self.assertEqual(execution.campaign_current(self.folder,schema=schema)["ordinal"],ordinal)
                self.sid=("%020x"%rank)
                self.jobs.longrun_prepare.return_value={
                    "session_id":self.sid,"native_attempt_ceiling_cumulative":64,
                    "new_dps_native_calls":0}
                self.core_state("NOT_STARTED")
                if ordinal==9:
                    # Positive core rejection advances rank, not ordinal.
                    self.jobs.longrun_prepare.side_effect=HTTPException(
                        status_code=422,detail={"code":"TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED"})
                    try:
                        self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"EXCLUDED")
                    finally:
                        self.jobs.longrun_prepare.side_effect=None
                    continue
                self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["ordinal"],ordinal)
                self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"ACTIVE")
                if ordinal==5:
                    self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
                    self.assertEqual(self.cancel(self.folder,self.jobs,schema=schema)["state"],"CAMPAIGN_PAUSED")
                    self.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",completed=2,attempts=2)
                    self.assertEqual(self.advance(self.folder,self.jobs,schema=schema)["state"],"CAMPAIGN_PAUSED")
                    self.assertEqual(execution.campaign_current(self.folder,schema=schema)["ordinal"],5)
                    self.assertEqual(self.advance(self.folder,self.jobs,resume=True,schema=schema)["state"],"ACTIVE")
                self.complete_core(mean=123456.0+rank)
                result=self.advance(self.folder,self.jobs,schema=schema)
                self.assertEqual((result["ordinal"],result["state"]),(ordinal,"COMPLETE"))
        self.assertEqual(self.advance(self.folder,self.jobs,schema=schema),{"state":"COMPLETE"})
        self.assertEqual(self.status(self.folder,schema=schema)["counts"],{"COMPLETE":8,"EXCLUDED":1})
        self.assertEqual(self.jobs.longrun_prepare.call_count,9)
        self.assertEqual(self.jobs.longrun_launch.call_count,9) # 8 successful + 1 resume
        self.assertEqual(execution.comparison_report(self.folder,schema=schema)["completed_count"],8)
        raw=path.read_bytes()
        self.assertEqual(self.cancel(self.folder,self.jobs,schema=schema),{"state":"COMPLETE"})
        self.assertEqual(path.read_bytes(),raw)

    def test_research_hints_from_earlier_complete_exact_geometry_only(self):
        import json
        import sqlite3
        import hashlib
        from ssfindout_addon_a_execution import research_warm_start_hints
        import v293_local_longrun_session as lr
        import v291_durable_multiscale_native_runner as durable
        from v061_scenario_contract import STATS
        self.create(self.folder,self.request,[11,22,33],mode="trinkets")
        low=dict(zip(STATS,(0,0,0,0)));high=dict(zip(STATS,(2000,)*4))
        oil=dict(zip(STATS,(16,16,0,0)))
        scope={"schema":durable.SCHEMA,"policy_sha256":"a"*64,"B":3000,
               "lower":low,"upper":high,"flask_F":low,"scout_iterations":56,
               "confirm_iterations":320,"max_native_calls":64,"statistical_confidence":0.95,
               "context":{"base_B":3000,"approved_final_T":3032,"oil_vector":oil,
                   "binary_sha256":"b"*64,"revision":"c"*40,"threads":1,
                   "admitted_season_environment_identity":{"source_catalog_artifact_sha256":"d"*64}}}
        v1=dict(zip(STATS,(200,1400,700,700)))
        v2=dict(zip(STATS,(300,1300,700,700)))
        v3=dict(zip(STATS,(400,1200,700,700)))
        def source(ordinal,sid,seal,rows):
            sf=self.jobs.folder(sid);out=lr.stage_path(sf,64)/"simc_results"
            out.mkdir(parents=True)
            (sf/"generated"/"manifest.json").write_text("{}")
            durable.atomic(lr.config_path(sf),{"schema":lr.SCHEMA,"native_budget":64,
                "manifest_sha256":lr.source_identity(sf),"scout_iterations":56})
            durable.atomic(out/"V291_SESSION.json",seal)
            lines=[]
            for i,(v,mean,phase,iters) in enumerate(rows):
                lines.append(json.dumps({"index":i,"target":v,"dps_mean":mean,
                    "phase":phase,"iterations":iters,"source":"NEW_NATIVE",
                    "case_key":hashlib.sha256((sid+str(i)).encode()).hexdigest()}))
            (out/"V291_JOURNAL.jsonl").write_text("\n".join(lines)+"\n")
            with sqlite3.connect(self.folder/"campaign.sqlite3") as db:
                db.execute("UPDATE candidates SET state='COMPLETE',session_id=?,result=? WHERE ordinal=?",
                    (sid,json.dumps({"session_id":sid,"status":"BUDGET_EXHAUSTED",
                       "global_optimum_proven":False,"completed_cases":len(rows),
                       "user_result":{"confidence_level":0.95}}),ordinal))
        source(1,"1"*20,scope,[(v1,100,"precision",320),(v2,200,"precision",320),
                               (v3,999,"scout",56),(v2,199,"precision",320)])
        source(2,"2"*20,dict(scope,B=3001),[(v3,999,"precision",320)])
        source(3,"3"*20,scope,[(v3,9999,"precision",320)])
        selected=research_warm_start_hints(self.folder,self.jobs,3,target_seal=scope)
        self.assertEqual(selected["vectors"],[v2,v1])
        self.assertEqual([x["ordinal"] for x in selected["origins"]],[1,1])
        self.assertTrue(selected["proposal_only"])
        self.assertNotIn("dps_mean",str(selected))
        self.assertEqual(research_warm_start_hints(self.folder,self.jobs,1,
                         target_seal=scope)["vectors"],[])
        self.jobs.longrun_launch.assert_not_called()
        self.jobs.longrun_prepare.assert_not_called()

        # In a new research campaign ordinal 5 is actually before ordinal 2.
        # Future ordinal 3 is deliberately populated to test historical replay
        # exclusion; it cannot leak into the target's hint list.
        import ssfindout_addon_a_execution as execution
        self.folder=self.folder.with_name("cross-axis")
        rows=craft_pair()+[{"slot":"hands","item_id":103,"ilevel":334,
                            "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        self.create(self.folder,self.request,[11,22,33],rows,research_cross_axis=True)
        source(1,"4"*20,scope,[(v1,100,"precision",320)])
        source(5,"5"*20,scope,[(v2,200,"precision",320)])
        source(9,"6"*20,dict(scope,B=3001),[(v3,999,"precision",320)])
        source(3,"7"*20,scope,[(v3,9999,"precision",320)])
        selected=research_warm_start_hints(self.folder,self.jobs,2,
                    target_seal=scope,schema=execution.A_RESEARCH_SCHEMA)
        self.assertEqual(selected["vectors"],[v2,v1])
        self.assertEqual([x["ordinal"] for x in selected["origins"]],[5,1])
        self.assertTrue(selected["proposal_only"])
        self.assertEqual(research_warm_start_hints(self.folder,self.jobs,1,
                    target_seal=scope,schema=execution.A_RESEARCH_SCHEMA)["vectors"],[])

    def test_research_trial_isolated_arms_pinned_hints_and_resume(self):
        import hashlib
        import json
        import sqlite3
        import threading
        import ssfindout_addon_a_execution as execution
        import v291_durable_multiscale_native_runner as durable
        import v293_local_longrun_session as lr
        from v061_scenario_contract import STATS
        schema=execution.A_RESEARCH_SCHEMA
        rows=craft_pair()+[{"slot":"hands","item_id":103,"ilevel":334,
                            "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        self.create(self.folder,self.request,[11,22,33],rows,research_cross_axis=True)
        self.jobs.lock=threading.Lock()
        self.jobs.is_active.return_value=False
        self.jobs._read_environment_summary.return_value={
            "fresh_v212_installed_manifest_sha256":self.request["installed_manifest_sha256"],
            "game_build":self.request["installed_season_game_build"]}
        low=dict(zip(STATS,(0,0,0,0)));high=dict(zip(STATS,(2000,)*4))
        oil=dict(zip(STATS,(16,16,0,0)))
        identity={"base_B":3000,"approved_final_T":3032,"oil_vector":oil,
                  "binary_sha256":"b"*64,"revision":"c"*40,"threads":1,
                  "scout_iterations":56,"confirm_iterations":320,
                  "admitted_season_environment_identity":{"source_catalog_artifact_sha256":"d"*64}}
        context={"identity":identity,"bundle":{"prepared":{"scenario":{}}}}
        prepared={"context":context,"flask":low,"paths":{"native_binary":pathlib.Path("fixture/simc")}}
        vector=dict(zip(STATS,(300,1300,700,700)))
        hints={"vectors":[vector],"origins":[{"ordinal":1,"session_id":"1"*20,
                "case_key":"f"*64}],"proposal_only":True}
        sid="a"*20
        sf=self.jobs.folder(sid);sf.mkdir()
        path=self.folder/execution.DB
        with sqlite3.connect(path) as db:
            db.execute("UPDATE candidates SET state='PREPARED',session_id=? WHERE ordinal=1",(sid,))
        before=path.read_bytes()
        with mock.patch.object(lr,"config",return_value={"native_budget":64}), \
             mock.patch.object(lr,"prepare",return_value=prepared), \
             mock.patch.object(durable.adaptive,"feasible_budget",return_value={}), \
             mock.patch.object(durable.constraints,"bounds",return_value=(3000,tuple(low.values()),tuple(high.values()))), \
             mock.patch.object(execution,"_verify_launch_source") as verify, \
             mock.patch.object(execution,"_research_warm_start_hints",return_value={
                 "vectors":[],"origins":[],"proposal_only":True}) as choose, \
             mock.patch.object(execution,"research_archive_hints") as archived, \
             mock.patch.object(durable,"run",return_value={"status":"PAUSED_INVOCATION_NATIVE_BUDGET"}) as run:
            # No previous compatible candidate must not be mislabeled as warm.
            self.assertEqual(execution.run_research_warm_trial(self.folder,self.jobs,1,
                             arm="warm",max_new_native=16)["status"],"NO_COMPATIBLE_HINTS")
            run.assert_not_called()
            archive_sha="9"*64
            origin_path=self.folder/"historical.zip"
            hints["origins"]=[{"archive_sha256":archive_sha,"case_key":"f"*64,"index":14}]
            archived.return_value=hints
            warm=execution.run_research_warm_trial(self.folder,self.jobs,1,arm="warm",max_new_native=16,
                            historical_origin=(origin_path,archive_sha))
            archived.assert_called_once()
            self.assertEqual(archived.call_args.args,(origin_path,archive_sha))
            self.assertEqual(warm["proposal"],hints)
            args=run.call_args
            root=self.folder/"research_warm_trials"/"1"
            self.assertEqual(args.args[3],root/"warm"/"simc_results")
            self.assertEqual(args.kwargs["warm_start_vectors"],[vector])
            self.assertEqual(args.kwargs["max_native_calls"],64)
            self.assertEqual(args.kwargs["max_new_native_this_invocation"],16)
            self.assertNotIn("local_reuse_root",args.kwargs)
            receipt=root/"warm"/"proposal.json"
            raw=receipt.read_bytes()
            doc=json.loads(raw)
            self.assertEqual(doc["target_seal"]["policy_sha256"],
                             hashlib.sha256(pathlib.Path(durable.search.__file__).read_bytes()).hexdigest())
            self.assertEqual(doc["target_seal"]["context"],identity)
            # Resume pins the previously stored hints, even if the candidate
            # extractor would now return something different.
            choose.side_effect=AssertionError("must not reselect")
            archived.side_effect=AssertionError("must not reread archive")
            with self.assertRaisesRegex(ux.SessionBlocked,"ARCHIVE_RESUME_DRIFT"):
                execution.run_research_warm_trial(self.folder,self.jobs,1,arm="warm",max_new_native=8,
                            historical_origin=(origin_path,"8"*64))
            with self.assertRaisesRegex(ux.SessionBlocked,"ARCHIVE_ARGUMENT"):
                execution.run_research_warm_trial(self.folder,self.jobs,1,arm="baseline",max_new_native=8,
                            historical_origin=(origin_path,archive_sha))
            execution.run_research_warm_trial(self.folder,self.jobs,1,arm="warm",max_new_native=8,
                            historical_origin=(origin_path,archive_sha))
            self.assertEqual(run.call_args.kwargs["warm_start_vectors"],[vector])
            self.assertEqual(receipt.read_bytes(),raw)
            execution.run_research_warm_trial(self.folder,self.jobs,1,arm="baseline",max_new_native=16)
            self.assertEqual(run.call_args.args[3],root/"baseline"/"simc_results")
            self.assertIsNone(run.call_args.kwargs["warm_start_vectors"])
            self.assertEqual(json.loads((root/"baseline"/"proposal.json").read_bytes())["target_seal"],
                             doc["target_seal"])
            changed=dict(identity,binary_sha256="e"*64)
            context["identity"]=changed
            with self.assertRaisesRegex(ux.SessionBlocked,"PAIRED_SCOPE_DRIFT"):
                execution.run_research_warm_trial(self.folder,self.jobs,1,arm="warm",max_new_native=8)
            context["identity"]=identity
            with self.assertRaisesRegex(ux.SessionBlocked,"NEEDS_CURRENT_PREPARED"):
                execution.run_research_warm_trial(self.folder,self.jobs,5,arm="baseline",max_new_native=8)
            self.jobs.is_active.return_value=True
            with self.assertRaisesRegex(ux.SessionBlocked,"WORKER_ACTIVE"):
                execution.run_research_warm_trial(self.folder,self.jobs,1,arm="warm",max_new_native=8)
            self.assertEqual(run.call_count,3)
            self.assertGreaterEqual(verify.call_count,4)
        self.assertEqual(path.read_bytes(),before)
        self.assertFalse((lr.stage_path(sf,64)/"simc_results").exists())
        self.jobs.longrun_launch.assert_not_called()
        self.jobs.longrun_prepare.assert_not_called()

    def test_local_cache_recent_locator_resolution_bounded_and_ordered(self):
        import os
        import v292_portable_native_case_cache as portable
        root=self.folder.parent.resolve()
        rel=pathlib.Path("f"*20)/"generated"/"v291_longrun_64"/"simc_results"
        records=[]
        for n in range(120):
            source=root/("%020x"%n)/rel.parent.relative_to(rel.parts[0])/"simc_results"
            source.mkdir(parents=True)
            journal=source/"V291_JOURNAL.jsonl"
            journal.write_text("{}\\n",encoding="utf8")
            stamp=1_700_000_000_000_000_000+n*1_000_000_000
            os.utime(journal,ns=(stamp,stamp))
            records.append((journal.stat().st_mtime_ns,str(source),source))
        expected=sorted(records,reverse=True)[:portable.MAX_LOCAL_LOOKUPS]
        resolves=[]
        original=pathlib.Path.resolve
        def counted(path,*args,**kwargs):
            resolves.append(path)
            return original(path,*args,**kwargs)
        with mock.patch.object(pathlib.Path,"resolve",counted):
            actual=portable._recent_local_sources(root,rel)
        self.assertEqual(actual,expected)
        self.assertEqual(len(resolves),portable.MAX_LOCAL_LOOKUPS)
        self.assertEqual(portable._recent_local_sources(root,rel,
                         stopped=lambda:True),[])
        # A high-ranked symlinked parent must not consume a valid slot.
        # Directory symlinks may be unavailable without Windows privilege.
        bad=root/("e"*20)
        bad.mkdir()
        try:
            (bad/"generated").symlink_to(records[-1][2].parent.parent,
                                         target_is_directory=True)
        except OSError:
            return
        self.assertEqual(portable._recent_local_sources(root,rel),expected)

    def test_shared_ring_slots_exact_registry_and_saved_pending(self):
        import sqlite3
        from ssfindout_addon_a import iter_start_requests
        from ssfindout_addon_a_execution import comparison_report
        import v216_environment_build_coordinator as owner
        from v848_embellishment_recipe_source import effective_installed_options
        import v848_embellishment_recipe_source as emb
        self.request["controls"].update(trinket_ids=[11,22],embellishments=[],
                                        final_T=3160)
        a={"slot":"finger1","item_id":103,"ilevel":334,
           "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}
        b={**copy.deepcopy(a),"slot":"finger2"}
        c={**copy.deepcopy(b),"item_id":104}
        d={"slot":"wrists","item_id":105,"ilevel":331,
           "options":{"crafted_stats":"32/36","embellishment":"unresolved_effect"}}
        rows=[a,b,c,d]
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22)]
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets,
            "finger":[{"item_id":i,"category":"selectable_stat_craft"}
                      for i in (103,104)]}}}}
        installed={"installed_embellishments":{"options":{
            "test_effect":{"item_ids":[103]}}}}
        root=self.folder.parent
        proof={103:{"kind":"unique_equipped","limit_category_id":71,
                    "equipment_quantity":2}}
        with mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(installed,catalog)), \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=proof) as reader, \
             mock.patch.object(emb,"effective_installed_options",
                               wraps=effective_installed_options) as registry:
            plans=list(iter_start_requests(self.request,embellishment_candidates=rows,
                mode="embellishments",sessions_root=root))
            registry.assert_called_once()
            reader.assert_called_once()
            self.assertEqual(reader.call_args.kwargs["item_ids"],{11,22,103})
            self.assertEqual(reader.call_args.kwargs["crafted_ids"],{103})
            self.assertEqual(registry.call_args.args[0],
                root/"_fresh_season_sources"/"wago_12.1.7.71319"/"fresh_source"/
                ("v212_installed_"+"b"*20+".json"))
            runnable=[p for p in plans if "start_request" in p]
            self.assertEqual(len(runnable),1)
            self.assertEqual(runnable[0]["controls"]["embellishments"],[a,b])
            self.assertEqual(runnable[0]["controls"]["final_T"],3160)
            self.assertEqual(runnable[0]["start_request"]["controls"]["oil_hands"],
                             self.request["controls"]["oil_hands"])
            self.assertEqual(sum(p["status"]=="EMBELLISHMENT_SOURCE_PENDING"
                                 for p in plans),2)
            self.assertEqual(sum(p["status"]=="OBSERVED_SOURCE_CONFLICT"
                                 for p in plans),2)
            self.assertEqual(sum(p["status"]=="STRUCTURAL_CONFLICT"
                                 for p in plans),1)
            self.assertEqual(self.create(self.folder,self.request,
                embellishment_candidates=rows,mode="embellishments",
                sessions_root=root),6)
            self.assertEqual(self.status(self.folder)["counts"],
                             {"EXCLUDED":3,"PENDING":1,"UNRESOLVED":2})
            self.assertEqual(comparison_report(self.folder)["locks"],
                             {"trinket_ids":[],"embellishments":[]})
            with sqlite3.connect(self.folder/"campaign.sqlite3") as db:
                self.assertEqual(db.execute("SELECT count(*) FROM candidates "
                    "WHERE state='UNRESOLVED'").fetchone()[0],2)
            self.jobs.longrun_prepare.assert_not_called()
            self.jobs.longrun_launch.assert_not_called()

    def test_added_reagent_repeat_vs_physical_item_repeat(self):
        from ssfindout_addon_a import iter_start_requests
        import v216_environment_build_coordinator as owner
        self.request["controls"].update(trinket_ids=[11,22],embellishments=[])
        a={"slot":"finger1","item_id":103,"ilevel":334,
           "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}
        b={**copy.deepcopy(a),"slot":"finger2"}
        c={**copy.deepcopy(b),"item_id":104}
        d={**copy.deepcopy(c),"item_id":105}
        d["options"]["embellishment"]="other_effect"
        catalog={"catalog":{"gear":{"slot_groups":{
            "trinket":[{"item_id":i,"category":"trinket"} for i in (11,22)],
            "finger":[{"item_id":i,"category":"selectable_stat_craft"}
                      for i in (103,104,105)]}}}}
        installed={"installed_embellishments":{"options":{
            "test_effect":{"item_ids":[103,104]},
            "other_effect":{"item_ids":[105]}}}}
        def plans(limits):
            with mock.patch.object(owner,"find_verified_installed_season_environment",
                                   return_value=(installed,catalog)), \
                 mock.patch.object(owner,"read_trinket_equipment_limits",
                                   return_value=limits) as reader:
                result=list(iter_start_requests(self.request,
                    embellishment_candidates=[a,b,c,d],mode="embellishments",
                    sessions_root=self.folder.parent))
            reader.assert_called_once()
            self.assertEqual(reader.call_args.kwargs["item_ids"],{11,22,103,104,105})
            self.assertEqual(reader.call_args.kwargs["crafted_ids"],{103,104,105})
            return result
        def pair(result,x,y):
            return next(p for p in result if p["controls"]["embellishments"]==[x,y])
        # A new installed-source search must also hold a duplicate ItemID
        # if its exact installed registry is missing, without holding distinct IDs.
        with mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=None):
            absent=list(iter_start_requests(self.request,
                embellishment_candidates=[a,b,c,d],mode="embellishments",
                sessions_root=self.folder.parent))
        self.assertEqual(pair(absent,a,b)["reason"],
                         "ADDON_A_REPEAT_PHYSICAL_ITEM_SOURCE_PENDING")
        self.assertIn("start_request",pair(absent,a,c))
        missing=plans({})
        self.assertEqual(pair(missing,a,b)["reason"],
                         "ADDON_A_REPEAT_PHYSICAL_ITEM_SOURCE_PENDING")
        self.assertNotIn("start_request",pair(missing,a,b))
        self.assertEqual(pair(missing,a,b)["status"],"EMBELLISHMENT_SOURCE_PENDING")
        # Different exact ItemIDs, even with the same token, are not held
        # for a made-up per-effect quantity or proc certificate.
        self.assertIn("start_request",pair(missing,a,c))
        self.assertIn("start_request",pair(missing,a,d))
        cap=lambda qty:{"kind":"unique_equipped","limit_category_id":71,
                        "equipment_quantity":qty}
        limited=plans({103:cap(1),104:cap(1)})
        self.assertEqual(pair(limited,a,b)["reason"],
                         "ADDON_A_CRAFT_UNIQUE_EQUIPPED_LIMIT_EXCEEDED")
        self.assertEqual(pair(limited,a,c)["status"],"OBSERVED_SOURCE_CONFLICT")
        self.assertIn("start_request",pair(limited,a,d))
        permitted=plans({103:cap(2),104:cap(2)})
        self.assertIn("start_request",pair(permitted,a,b))
        self.assertEqual(pair(permitted,a,b)["source_check"]
                         ["observed_craft_limit_item_ids"],[103])
        cross=plans({103:cap(1),11:cap(1)})
        self.assertEqual(pair(cross,a,d)["reason"],
                         "ADDON_A_CRAFT_UNIQUE_EQUIPPED_LIMIT_EXCEEDED")
        shared=plans({103:{"kind":"embellishment","limit_category_id":9,
                           "equipment_quantity":2}})
        self.assertIn("start_request",pair(shared,a,b))
        self.assertEqual(pair(shared,a,b)["source_check"]
                         ["positive_total_embellishment_count"],2)
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()

    def test_positive_trinket_conflict_precedes_missing_added_effect_source(self):
        from ssfindout_addon_a import iter_start_requests
        import v216_environment_build_coordinator as owner
        self.request["controls"].update(trinket_ids=[11,22],embellishments=[])
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22)]
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets}}}}
        installed={"installed_embellishments":{"options":{}}}
        limits={i:{"kind":"unique_equipped","limit_category_id":9,
                   "equipment_quantity":1} for i in (11,22)}
        with mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(installed,catalog)), \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits):
            plans=list(iter_start_requests(self.request,
                embellishment_candidates=craft_pair(),mode="embellishments",
                sessions_root=self.folder.parent))
        self.assertEqual(len(plans),1)
        self.assertEqual(plans[0]["status"],"OBSERVED_SOURCE_CONFLICT")
        self.assertEqual(plans[0]["reason"],
                         "V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED")
        self.assertNotIn("start_request",plans[0])

    def test_shared_distinct_slots_and_fast_structural_exclusions(self):
        from ssfindout_addon_a import iter_control_candidates
        base=ux.standard_controls()
        base.update(trinket_ids=[11,22],special_items=[
            {"slot":"finger2","item_id":88,"options":{}}])
        a={"slot":"finger1","item_id":103,"ilevel":334,
           "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}
        b={**copy.deepcopy(a),"slot":"finger2"}
        c=copy.deepcopy(a);c["options"]["embellishment"]="other_effect"
        d={**copy.deepcopy(a),"slot":"wrists","item_id":105}
        with mock.patch.object(ux,"user_scenario",wraps=ux.user_scenario) as validate:
            plans=list(iter_control_candidates(base,None,[a,b,c,d],
                mode="embellishments"))
            # Only fixed scenario and 2 surviving physical assignments need
            # full validation. Conflicts still have stable stored ordinals.
            self.assertEqual(validate.call_count,3)
        self.assertEqual([p["ordinal"] for p in plans],list(range(1,7)))
        self.assertEqual(sum(p["status"]=="STRUCTURAL_CONFLICT"
                             for p in plans),4)
        self.assertEqual({p["reason"] for p in plans if
                          p["status"]=="STRUCTURAL_CONFLICT"},
                         {"V106_DUPLICATE_SELECTED_GEAR_SLOT",
                          "V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"})

    def test_sequential_prepare_launch_pause_resume_and_completion(self):
        self.assertEqual(self.create(self.folder,self.request,[11,22,33],
                                     mode="trinkets"),3)
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()
        self.assertEqual(self.status(self.folder)["counts"],{"PENDING":3})
        first=self.advance(self.folder,self.jobs)
        self.assertEqual(first,{"ordinal":1,"state":"PREPARED","session_id":self.sid})
        self.jobs.longrun_launch.assert_not_called()
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
        self.jobs.longrun_launch.assert_called_once()
        self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
        self.jobs.longrun_prepare.assert_called_once()
        self.assertEqual(self.cancel(self.folder,self.jobs)["state"],"CAMPAIGN_PAUSED")
        self.jobs.longrun_cancel.assert_called_once()
        self.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",
                        completed=2,attempts=2)
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"CAMPAIGN_PAUSED")
        self.assertEqual(self.jobs.longrun_launch.call_count,1)
        self.assertEqual(self.advance(self.folder,self.jobs,resume=True)["state"],"ACTIVE")
        self.assertEqual(self.jobs.longrun_launch.call_count,2)
        self.complete_core()
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        self.jobs.longrun_result_context.assert_called_once_with(
            self.jobs.folder(self.sid),include_result=True)
        self.jobs.longrun_result.assert_not_called()
        self.assertEqual(self.status(self.folder)["counts"],{"COMPLETE":1,"PENDING":2})
        # New independent session, not an overwrite or retry of candidate 1.
        self.jobs.longrun_prepare.return_value={
            "session_id":"b"*20,"native_attempt_ceiling_cumulative":64,
            "new_dps_native_calls":0}
        second=self.advance(self.folder,self.jobs)
        self.assertEqual(second["ordinal"],2)
        self.assertEqual(second["session_id"],"b"*20)
        self.assertEqual(self.jobs.longrun_prepare.call_args.args[0].controls["trinket_ids"],
                         [11,33])

    def test_fresh_staged_checkpoint_defers_duplicate_worker_preflight(self):
        import v293_local_longrun_session as lr
        import json
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.jobs.longrun_prepare.return_value["worker_validation_deferred"]=True
        self.jobs.longrun_prepare.return_value["selected_oil_native_calls_this_start"]=2
        target=self.jobs.folder(self.sid)
        (target/"generated").mkdir(parents=True)
        self.jobs.shared_calculation_lane=True
        self.assertTrue(lr.fresh_unestablished(target,64))
        kwargs=dict(defer_worker_validation=True,check_lane=True,measure_timing=True)
        def traced_prepare(request,**options):
            options["detail_timing"]("PREP_SELECTED_PROFILE")
            options["detail_timing"]("PREP_SELECTED_REPLAY")
            return self.jobs.longrun_prepare.return_value
        self.jobs.longrun_prepare.side_effect=traced_prepare
        first=self.advance(self.folder,self.jobs,**kwargs)
        self.assertEqual(first["state"],"PREPARED")
        self.assertTrue(self.jobs.longrun_prepare.call_args.kwargs["defer_worker_validation"])
        self.jobs.longrun_launch.assert_not_called()
        self.jobs.longrun_status.return_value={"enabled":False,"native_calls_now":0}
        second=self.advance(self.folder,self.jobs,**kwargs)
        self.assertEqual(second["state"],"ACTIVE")
        self.jobs.longrun_launch.assert_called_once()
        self.assertEqual(self.jobs.assert_calculation_idle.call_count,2)
        self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=3,attempts=3)
        for _ in range(3):
            self.assertEqual(self.advance(self.folder,self.jobs,**kwargs)["state"],"ACTIVE")
        self.assertEqual(self.jobs.assert_calculation_idle.call_count,2)
        self.complete_core()
        self.assertEqual(self.advance(self.folder,self.jobs,**kwargs)["state"],"COMPLETE")
        self.assertEqual(self.jobs.assert_calculation_idle.call_count,2)
        log=[json.loads(s) for s in (self.folder/"V_ADDON_A_PHASE_TIMINGS.jsonl").read_text().splitlines()]
        self.assertEqual([r["phase"] for r in log],["PREPARED","LAUNCHED","COMPLETED"])
        self.assertTrue(log[0]["worker_validation_deferred"])
        self.assertEqual(log[0]["selected_oil_native_calls_this_start"],2)
        labels=[m["stage"] for m in log[0]["marks"]]
        self.assertLess(labels.index("PREP_SELECTED_PROFILE"),labels.index("PREP_SELECTED_REPLAY"))
        self.assertEqual(log[2]["native_calls"],64)

    def test_deferred_checkpoint_does_not_relaunch_on_worker_evidence(self):
        import v293_local_longrun_session as lr
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.jobs.longrun_prepare.return_value["worker_validation_deferred"]=True
        target=self.jobs.folder(self.sid)
        (target/"generated").mkdir(parents=True)
        kwargs=dict(defer_worker_validation=True,check_lane=True)
        self.assertEqual(self.advance(self.folder,self.jobs,**kwargs)["state"],"PREPARED")
        self.jobs.longrun_status.return_value={"enabled":False,"native_calls_now":0}
        (target/"V293_WORKER.log").write_text("old worker intent")
        self.assertFalse(lr.fresh_unestablished(target,64))
        self.assertEqual(self.advance(self.folder,self.jobs,**kwargs)["state"],"HELD")
        self.jobs.longrun_launch.assert_not_called()

    def test_lane_admission_blocks_before_preparation_and_launch_intent(self):
        from fastapi import HTTPException
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.jobs.assert_calculation_idle.side_effect=HTTPException(409,detail={"code":"LOCAL_CALCULATION_LANE_BUSY"})
        with self.assertRaises(HTTPException):self.advance(self.folder,self.jobs,check_lane=True)
        self.assertEqual(self.status(self.folder)["counts"],{"PENDING":1})
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.assert_calculation_idle.side_effect=None
        self.assertEqual(self.advance(self.folder,self.jobs,check_lane=True)["state"],"PREPARED")
        self.jobs.assert_calculation_idle.side_effect=HTTPException(409,detail={"code":"LOCAL_CALCULATION_LANE_BUSY"})
        with self.assertRaises(HTTPException):self.advance(self.folder,self.jobs,check_lane=True)
        self.assertEqual(self.status(self.folder)["counts"],{"PREPARED":1})
        self.jobs.longrun_launch.assert_not_called()

    def test_unconfirmed_launch_and_prepare_failures_hold_without_retry(self):
        self.create(self.folder,self.request,[11,22,33],mode="trinkets")
        self.advance(self.folder,self.jobs)
        self.jobs.longrun_launch.side_effect=OSError("synthetic launch uncertainty")
        with self.assertRaises(OSError):
            self.advance(self.folder,self.jobs)
        self.assertEqual(self.status(self.folder)["current"]["state"],"LAUNCHING")
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"HELD")
        self.assertEqual(self.advance(self.folder,self.jobs,resume=True)["state"],"HELD")
        self.jobs.longrun_launch.assert_called_once()
        self.jobs.longrun_prepare.assert_called_once()
        # A late worker may acquire the original lock after an earlier
        # unconfirmed observation. Reconcile, never re-launch or skip.
        self.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
        self.complete_core()
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        self.jobs.longrun_launch.assert_called_once()
        other=self.folder.with_name("prepare_failure")
        self.create(other,self.request,[11,22],mode="trinkets")
        self.jobs.longrun_prepare.side_effect=ValueError("synthetic source rejection")
        with self.assertRaises(ValueError):
            self.advance(other,self.jobs)
        self.assertEqual(self.advance(other,self.jobs,resume=True)["state"],"HELD")
        self.assertEqual(self.jobs.longrun_prepare.call_count,2)

    def test_terminal_result_identity_and_saved_result_reuse(self):
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.advance(self.folder,self.jobs)
        result=self.complete_core()
        self.jobs.longrun_result_context.return_value["user_result"]={
            "confidence_level":0.95,"observed_first_choice":{"observed_dps_mean":1}}
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CORE_RESULT_CONTEXT_DRIFT"):
            self.advance(self.folder,self.jobs)
        self.jobs.longrun_launch.assert_not_called()
        self.jobs.longrun_result_context.return_value["user_result"]=result["user_result"]
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        self.assertEqual(self.advance(self.folder,self.jobs),{"state":"COMPLETE"})
        from ssfindout_addon_a_execution import read_completed_result
        saved=read_completed_result(self.folder,1)
        self.assertEqual(saved["result"],result)
        self.assertEqual(saved["plan"]["controls"]["trinket_ids"],[11,22])
        self.assertEqual(saved["session_id"],self.sid)
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_COMPLETED_RESULT_REQUIRED"):
            read_completed_result(self.folder,2)
        self.jobs.longrun_result_context.assert_called()
        self.jobs.longrun_launch.assert_not_called()

    def test_all_excluded_and_pause_before_prepare(self):
        rows=craft_pair()
        rows[1]["slot"]=rows[0]["slot"]
        self.create(self.folder,self.request,[11,22],rows)
        self.assertEqual(self.advance(self.folder,self.jobs),{"state":"NO_ELIGIBLE_CANDIDATES"})
        self.jobs.longrun_prepare.assert_not_called()
        other=self.folder.with_name("paused")
        self.create(other,self.request,[11,22],mode="trinkets")
        self.cancel(other,self.jobs)
        self.assertEqual(self.advance(other,self.jobs)["state"],"CAMPAIGN_PAUSED")
        self.jobs.longrun_prepare.assert_not_called()
        self.assertEqual(self.advance(other,self.jobs,resume=True)["state"],"PREPARED")


    def test_full_fixed_controls_in_all_modes_and_result_context(self):
        # Use the actual core parser, not a reduced addon-specific schema.
        base=self.request["controls"]
        base.update(special_items=[{"slot":"back","item_id":123456,
                                   "ilevel":331,"options":{"bonus_id":"123"}}],
                    enchant_choices={"finger1":89999,"finger2":89998},
                    final_T=3150,max_single_stat_percent=70,
                    power_infusion=True,targets=3,duration_seconds=240,
                    vary_combat_length_pct=15,fixed_time=False,
                    raid_buffs=False)
        base["consumable_choices"].update(flask="fixture_flask",food="fixture_food",
                                          potion="fixture_potion",
                                          augmentation="fixture_rune",diamond_id=1234)
        self.request.update(selected_oil_item_ids_by_hand={h:123 for h in base["oil_hands"]},
                            selected_flask_item_id=456,user_socket_total=5,
                            user_special_gem_id=789)
        original=copy.deepcopy(self.request)
        rows=craft_pair()+[{"slot":"hands","item_id":103,"ilevel":334,
                            "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        for mode,tpool,epool in (("trinkets",[11,22,33],None),
                                 ("embellishments",None,rows),
                                 ("joint",[11,22,33],rows)):
            with self.subTest(mode=mode):
                folder=self.folder.with_name(mode)
                self.create(folder,self.request,tpool,epool,mode=mode)
                self.core_state("NOT_STARTED")
                self.assertEqual(self.advance(folder,self.jobs)["state"],"PREPARED")
                req=self.jobs.longrun_prepare.call_args.args[0]
                self.assertEqual({k:v for k,v in req.controls.items()
                                  if k not in ("trinket_ids","embellishments")},
                                 {k:v for k,v in base.items()
                                  if k not in ("trinket_ids","embellishments")})
                for field in ("selected_oil_item_ids_by_hand","selected_flask_item_id",
                              "user_socket_total","user_special_gem_id"):
                    self.assertEqual(getattr(req,field),original[field])
                self.complete_core()
                good=copy.deepcopy(self.jobs.longrun_result_context.return_value)
                for field in ("special_items","consumable_choices","enchant_choices",
                              "combat","target","character","oil_hands"):
                    changed=copy.deepcopy(good)
                    changed["user"][field]=None
                    self.jobs.longrun_result_context.return_value=changed
                    with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CORE_RESULT_CONTEXT_DRIFT"):
                        self.advance(folder,self.jobs)
                self.jobs.longrun_result_context.return_value=good
                self.assertEqual(self.advance(folder,self.jobs)["state"],"COMPLETE")
                self.assertEqual(self.request,original)
        self.jobs.longrun_launch.assert_not_called()

    def test_prepared_input_mismatch_blocks_before_launch(self):
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        def changed(folder):
            doc=self.prepared_inputs(folder)
            doc["user"]["consumable_choices"]["food"]="other_food"
            return doc
        self.jobs.inputs.side_effect=changed
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_CORE_PREPARED_INPUT_DRIFT"):
            self.advance(self.folder,self.jobs)
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"HELD")
        self.jobs.longrun_launch.assert_not_called()

    def test_core_defaults_allowed_but_fixed_talent_drift_held(self):
        self.request["controls"]["talents"]=""
        for row in self.request["controls"]["embellishments"]:
            del row["ilevel"]
        self.create(self.folder,self.request,[11,22,33],mode="trinkets")
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
        self.complete_core()
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        self.jobs.longrun_prepare.return_value={
            "session_id":"b"*20,"native_attempt_ceiling_cumulative":64,
            "new_dps_native_calls":0}
        def changed_default(folder):
            doc=self.prepared_inputs(folder)
            doc["user"]["character"]["talents"]="different_resolved_default"
            return doc
        self.jobs.inputs.side_effect=changed_default
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_FIXED_EFFECTIVE_SCOPE_DRIFT"):
            self.advance(self.folder,self.jobs)
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"HELD")
        self.jobs.longrun_launch.assert_not_called()


    def test_exact_core_physical_rejections_continue_without_dps_launch(self):
        from ssfindout_addon_a_execution import read_excluded_candidate
        from v113_local_web_api import blocked
        from v098_target_user_scenario_bootstrap import UserScenarioBlocked
        codes=("TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
               "INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
               "COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED")
        # Use the real HTTP adapter mapping of the actual core exception.
        self.create(self.folder,self.request,[11,22,33,44],mode="trinkets")
        accepted={"session_id":self.sid,"native_attempt_ceiling_cumulative":64,
                  "new_dps_native_calls":0}
        self.jobs.longrun_prepare.side_effect=[
            *(blocked(UserScenarioBlocked(code)) for code in codes),accepted]
        for i,code in enumerate(codes,1):
            self.assertEqual(self.advance(self.folder,self.jobs),
                {"ordinal":i,"state":"EXCLUDED","session_id":None,"detail":code})
            saved=read_excluded_candidate(self.folder,i)
            self.assertEqual(saved["reason"],code)
            self.assertEqual(saved["stage"],"CORE_PREPARE")
        self.assertEqual(self.status(self.folder)["counts"],{"EXCLUDED":3,"PENDING":3})
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
        self.assertEqual(self.jobs.longrun_prepare.call_count,4)
        self.jobs.longrun_launch.assert_not_called()

    def test_unknown_source_and_nonprepare_errors_do_not_exclude(self):
        from fastapi import HTTPException
        from v113_local_web_api import blocked
        from v098_target_user_scenario_bootstrap import UserScenarioBlocked
        from ssfindout_addon_a_execution import read_excluded_candidate
        code="COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"
        errors=[blocked(UserScenarioBlocked("INHERENT_CRAFTED_INPUT_SOURCE_PENDING:back")),
                blocked(UserScenarioBlocked("FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING")),
                HTTPException(422,detail={"code":"SIMC_CURRENT_GAME_BUILD_MISMATCH"}),
                HTTPException(409,detail={"code":code}),
                HTTPException(422,detail={"code":code,"stage":"SEASON_ENVIRONMENT_BUILD"}),
                ValueError(code)]
        for i,error in enumerate(errors):
            folder=self.folder.with_name("held_"+str(i))
            self.create(folder,self.request,[11,22,33],mode="trinkets")
            self.jobs.longrun_prepare.side_effect=error
            with self.assertRaises(type(error)):
                self.advance(folder,self.jobs)
            self.assertEqual(self.status(folder)["counts"],{"HELD":1,"PENDING":2})
            self.assertEqual(self.advance(folder,self.jobs,resume=True)["state"],"HELD")
            with self.assertRaises(ux.SessionBlocked):
                read_excluded_candidate(folder,1)
        self.jobs.longrun_launch.assert_not_called()
        folder=self.folder.with_name("launch_error")
        self.jobs.longrun_prepare.side_effect=None
        self.create(folder,self.request,[11,22],mode="trinkets")
        self.advance(folder,self.jobs)
        self.jobs.longrun_launch.side_effect=blocked(UserScenarioBlocked(code))
        with self.assertRaises(HTTPException):
            self.advance(folder,self.jobs)
        self.assertEqual(self.status(folder)["counts"],{"LAUNCHING":1})
        self.assertEqual(self.advance(folder,self.jobs)["state"],"HELD")
        self.jobs.longrun_launch.assert_called_once()

    def test_all_core_rejected_has_no_eligible_result_and_plan_reason(self):
        from v113_local_web_api import blocked
        from v098_target_user_scenario_bootstrap import UserScenarioBlocked
        from ssfindout_addon_a_execution import read_excluded_candidate
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.jobs.longrun_prepare.side_effect=blocked(UserScenarioBlocked(
            "TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED"))
        self.assertEqual(self.advance(self.folder,self.jobs)["state"],"EXCLUDED")
        self.assertEqual(self.advance(self.folder,self.jobs),{"state":"NO_ELIGIBLE_CANDIDATES"})
        rows=craft_pair()
        rows[1]["slot"]=rows[0]["slot"]
        folder=self.folder.with_name("structural")
        self.create(folder,self.request,[11,22],rows)
        saved=read_excluded_candidate(folder,1)
        self.assertEqual(saved["reason"],"V106_DUPLICATE_SELECTED_GEAR_SLOT")
        self.assertEqual(saved["stage"],"PLAN")
        self.jobs.longrun_launch.assert_not_called()


    def test_comparison_rank_partial_ties_and_nominal_95(self):
        from ssfindout_addon_a_execution import comparison_report,read_completed_result
        self.create(self.folder,self.request,[11,22,33,44],mode="trinkets")
        empty=comparison_report(self.folder)
        self.assertEqual((empty["state"],empty["outstanding_count"]),("PARTIAL",6))
        self.assertIsNone(empty["observed_leader_ordinal"])
        for i,(mean,T) in enumerate([(100000,3200),(100200,3220),(99000,3200),
                                     (100200,3200),(99500,3200),(100100,3200)],1):
            self.sid=format(i,"020x")
            self.jobs.longrun_prepare.return_value={
                "session_id":self.sid,"native_attempt_ceiling_cumulative":64,
                "new_dps_native_calls":0}
            self.core_state("NOT_STARTED")
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
            self.complete_core(mean,T=T)
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
            report=comparison_report(self.folder)
            self.assertEqual(report["completed_count"],i)
            self.assertEqual(report["state"],"PARTIAL" if i<6 else "COMPLETE")
            self.assertEqual(report["outstanding_count"],6-i)
        self.assertEqual([r["ordinal"] for r in report["rows"]],[2,4,6,1,5,3])
        self.assertEqual([r["observed_rank"] for r in report["rows"]],[1,1,3,4,5,6])
        self.assertEqual(report["nominal_95_unresolved_alternative_ordinals"],[4,6,1])
        self.assertEqual(report["rows"][0]["final_T"],3220)
        self.assertEqual(report["rows"][0]["base_B"],3188)
        self.assertEqual(sum(report["rows"][0]["absolute_rating_T"].values()),3220)
        self.assertAlmostEqual(sum(report["rows"][0]["percent_of_final_T"].values()),100)
        self.assertAlmostEqual(report["rows"][3]["pairwise_95_vs_observed_leader"]
                               ["halfwidth_approx"],277.1807649,places=5)
        self.assertFalse(report["pairwise_independence_verified"])
        self.assertFalse(report["selection_multiplicity_corrected"])
        self.assertFalse(report["global_optimum_proven"])
        self.assertEqual(read_completed_result(self.folder,2)["result"]["user_result"]
                         ["observed_first_choice"]["observed_dps_mean"],100200)
        self.jobs.longrun_launch.assert_not_called()

    def test_comparison_duplicate_core_session_alias_and_drift(self):
        import sqlite3,json
        from ssfindout_addon_a_execution import comparison_report,DB
        # Blank level and explicit core default resolve to one physical
        # scenario. Keep both requested ordinals, not two observations.
        rows=craft_pair()
        rows[0]["ilevel"]=331
        alias=copy.deepcopy(rows[0]);del alias["ilevel"]
        self.create(self.folder,self.request,[11,22],[rows[0],alias,rows[1]])
        for ordinal in (2,3):
            self.core_state("NOT_STARTED")
            self.assertEqual(self.advance(self.folder,self.jobs)["ordinal"],ordinal)
            self.complete_core()
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        report=comparison_report(self.folder)
        self.assertEqual((report["completed_count"],report["excluded_count"],
                          report["unique_observed_sessions"],report["duplicate_session_count"]),
                         (2,1,1,1))
        self.assertEqual(report["rows"][0]["alias_ordinals"],[3])
        self.assertEqual(report["nominal_95_unresolved_alternative_ordinals"],[])
        with sqlite3.connect(self.folder/DB) as db:
            result=json.loads(db.execute("SELECT result FROM candidates WHERE ordinal=3").fetchone()[0])
            result["user_result"]["observed_first_choice"]["observed_dps_mean"]+=1
            db.execute("UPDATE candidates SET result=? WHERE ordinal=3",(ux.canonical(result),))
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_DUPLICATE_SESSION_RESULT_DRIFT"):
            comparison_report(self.folder)
        self.jobs.longrun_launch.assert_not_called()

    def test_comparison_empty_excluded_and_invalid_budget(self):
        import sqlite3,json
        from ssfindout_addon_a_execution import comparison_report,DB
        rows=craft_pair();rows[1]["slot"]=rows[0]["slot"]
        folder=self.folder.with_name("all_excluded")
        self.create(folder,self.request,[11,22],rows)
        report=comparison_report(folder)
        self.assertEqual(report["state"],"NO_ELIGIBLE_CANDIDATES")
        self.assertEqual(report["rows"],[])
        self.assertIsNone(report["observed_leader_ordinal"])
        self.create(self.folder,self.request,[11,22],mode="trinkets")
        self.advance(self.folder,self.jobs)
        self.complete_core()
        self.advance(self.folder,self.jobs)
        with sqlite3.connect(self.folder/DB) as db:
            result=json.loads(db.execute("SELECT result FROM candidates WHERE ordinal=1").fetchone()[0])
            result["user_result"]["final_T"]+=1
            db.execute("UPDATE candidates SET result=? WHERE ordinal=1",(ux.canonical(result),))
        with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_COMPARISON_RESULT_INVALID"):
            comparison_report(self.folder)


    def test_inherent_effects_exact_two_in_all_modes(self):
        import ssfindout_addon_a as addon
        from ssfindout_addon_a import iter_start_requests
        import v216_environment_build_coordinator as owner
        # Real v101 sealed marker contract; synthetic reader output only.
        fixed={"item_id":88,"category":"special_effect_gear_candidate",
               "source_kinds":["crafted_fixed_gear"],
               "inherent_crafted_input":{"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
                                         "limit_category_id":9,"equipment_quantity":2}}
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22,33)]
        catalog={"catalog":{"gear":{"slot_groups":{"back":[fixed],"trinket":trinkets}}}}
        limits={33:{"kind":"embellishment","limit_category_id":9,"equipment_quantity":2}}
        self.request["controls"].update(
            special_items=[{"slot":"back","item_id":88,"ilevel":334,"options":{}}],
            trinket_ids=[11,22],embellishments=craft_pair()[:1])
        original=copy.deepcopy(self.request)
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(addon,"_installed_original_gear",return_value={
                 "season_build":"12.1.7.71319","db2_display_season_id":1,
                 "expansion_id":11,"items":[fixed,*trinkets]}), \
             mock.patch.object(owner,"read_sealed_selectable_gear_generation",return_value=None), \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits):
            for mode,tpool,epool,expected in (("trinkets",[11,22],None,1),
                    ("embellishments",None,craft_pair(),2),
                    ("joint",[11,22,33],craft_pair(),4)):
                plans=list(iter_start_requests(self.request,tpool,epool,mode=mode,
                                               sessions_root="fixture"))
                accepted=[p for p in plans if "start_request" in p and
                          len(p["controls"]["embellishments"])<2]
                self.assertEqual(len(accepted),expected)
                self.assertTrue(all(p["source_check"]["positive_total_embellishment_count"]==2
                                    for p in accepted))
                self.assertTrue(all(p["controls"]["special_items"]==original["controls"]["special_items"]
                                    for p in accepted))
                if mode=="joint":
                    self.assertEqual(sum(not p["controls"]["embellishments"] for p in accepted),2)
        self.assertEqual(self.request,original)

    def test_refreshed_fixed_special_and_trinket_use_core_sealed_source(self):
        import ssfindout_addon_a as addon
        import v216_environment_build_coordinator as owner
        fixed={"item_id":88,"category":"special_effect_gear_candidate",
               "source_kinds":["crafted_fixed_gear"],"inventory_type":16}
        enriched={**fixed,"inherent_crafted_input":{
            "basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":9,"equipment_quantity":2}}
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22)]
        new={"item_id":33,"category":"trinket","source_kinds":["crafted_fixed_gear"]}
        scope={"season_build":"12.1.7.71319","db2_display_season_id":1,"expansion_id":11}
        gear={**scope,"items":[fixed,*trinkets]}
        sealed={"source_generation_sha256":"c"*64,
                "candidate":{**scope,"items":[enriched,*trinkets,new]}}
        catalog={"catalog":{"gear":{"slot_groups":{"back":[fixed],"trinket":trinkets}}}}
        limits={33:{"kind":"embellishment","limit_category_id":9,"equipment_quantity":2}}
        self.request["controls"].update(
            special_items=[{"slot":"back","item_id":88,"ilevel":334,"options":{}}],
            trinket_ids=[],embellishments=[])
        original=copy.deepcopy(self.request)
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(addon,"_installed_original_gear",return_value=gear), \
             mock.patch.object(owner,"read_sealed_selectable_gear_generation",return_value=sealed) as refresh, \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits) as reader:
            plans=list(addon.iter_start_requests(self.request,[11,22,33],craft_pair(),
                                               sessions_root="fixture"))
            self.assertEqual(refresh.call_count,2)  # fixed special + missing trinket, not per pair
            reader.assert_called_once()
            self.assertEqual(reader.call_args.kwargs["item_ids"],{11,22,33})
            self.assertEqual(reader.call_args.kwargs["crafted_ids"],{33})
            accepted=[p for p in plans if "start_request" in p and
                      len(p["controls"]["embellishments"])<2]
            self.assertEqual(len(accepted),4)
            self.assertEqual(sum(not p["controls"]["embellishments"] for p in accepted),2)
            self.assertTrue(all(p["source_check"]["positive_total_embellishment_count"]==2 and
                                p["source_check"]["fixed_refresh_binding"]["source_generation_sha256"]=="c"*64
                                and p["source_check"]["trinket_refresh_generation"]=="c"*64
                                for p in accepted))
            self.assertEqual(self.request,original)
            # Two authenticated but different generations cannot establish a
            # single positive total for a pair using both sources.
            refresh.side_effect=[sealed,{**sealed,"source_generation_sha256":"d"*64}]
            drift=list(addon.iter_start_requests(self.request,[11,33],mode="trinkets",
                                               sessions_root="fixture"))
            self.assertEqual(drift[0]["status"],"EXACT_TWO_SOURCE_PENDING")
            self.assertNotIn("start_request",drift[0])
            refresh.side_effect=None
            # Same build but different season cannot authorize a smaller plan.
            refresh.return_value={**sealed,"candidate":{**sealed["candidate"],
                                                         "db2_display_season_id":2}}
            self.request["controls"]["embellishments"]=craft_pair()[:1]
            pending=list(addon.iter_start_requests(self.request,[11,22],mode="trinkets",
                                                 sessions_root="fixture"))
            self.assertEqual(pending[0]["status"],"EXACT_TWO_SOURCE_PENDING")
            self.assertNotIn("start_request",pending[0])

    def test_refreshed_variable_craft_pool_and_added_overlap(self):
        import ssfindout_addon_a as addon
        import v216_environment_build_coordinator as owner
        scope={"season_build":"12.1.7.71319","db2_display_season_id":1,"expansion_id":11}
        original={"item_id":101,"category":"selectable_stat_craft",
                  "source_kinds":["selectable_stat_craft"]}
        marked={**original,"inherent_crafted_input":{
            "basis":"SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":9,"equipment_quantity":2}}
        # A newly discovered ID is not a verified recipe in the original
        # installation. Never use it as positive smaller-row authorization.
        provisional={**marked,"item_id":103}
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22,33)]
        gear={**scope,"items":[original,*trinkets]}
        sealed={"source_generation_sha256":"c"*64,
                "candidate":{**scope,"items":[marked,provisional,*trinkets]}}
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets}}}}
        limits={33:{"kind":"embellishment","limit_category_id":9,"equipment_quantity":2}}
        added,ordinary=craft_pair()
        variable=copy.deepcopy(added)
        del variable["options"]["embellishment"]
        new={**variable,"slot":"hands","item_id":103}
        pool=[variable,added,ordinary,new]
        untouched=copy.deepcopy(self.request)
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(addon,"_installed_original_gear",return_value=gear), \
             mock.patch.object(owner,"read_sealed_selectable_gear_generation",return_value=sealed) as refresh, \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits) as reader:
            plans=list(addon.iter_start_requests(self.request,[11,22,33],pool,
                                               sessions_root="fixture"))
            refresh.assert_called_once()
            reader.assert_called_once()
            def one(pair,craft):
                return next(p for p in plans if p["controls"]["trinket_ids"]==pair
                            and p["controls"]["embellishments"]==craft)
            two=one([11,22],[variable,ordinary])
            self.assertIn("start_request",two)
            self.assertEqual(two["source_check"]["positive_total_embellishment_count"],2)
            self.assertEqual(two["source_check"]["selected_craft_refresh_generation"],"c"*64)
            overlap=one([11,22],[added,ordinary])
            self.assertEqual(overlap["reason"],
                "V106_INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT")
            self.assertNotIn("start_request",overlap)
            small=one([11,33],[variable])
            self.assertEqual(small["source_check"]["positive_total_embellishment_count"],2)
            self.assertIn("start_request",small)
            self.assertEqual(one([11,33],[variable,ordinary])["status"],"OBSERVED_SOURCE_CONFLICT")
            self.assertEqual(one([11,33],[new])["status"],"EXACT_TWO_SOURCE_PENDING")
            self.assertNotIn("start_request",one([11,33],[new]))
        self.assertEqual(self.request,untouched)
        self.assertNotIn("inherent_crafted_input",original)

    def test_prepared_exact_two_refresh_binding_and_replay_bytes(self):
        import json
        import sqlite3
        import ssfindout_addon_a as addon
        import v216_environment_build_coordinator as owner
        from ssfindout_addon_a_execution import DB
        scope={"season_build":"12.1.7.71319","db2_display_season_id":1,"expansion_id":11}
        original={"item_id":101,"category":"selectable_stat_craft",
                  "source_kinds":["selectable_stat_craft"]}
        marked={**original,"inherent_crafted_input":{
            "basis":"SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL",
            "limit_category_id":9,"equipment_quantity":2}}
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22)]
        gear={**scope,"items":[original,*trinkets]}
        sealed={"source_generation_sha256":"c"*64,
                "candidate":{**scope,"items":[marked,*trinkets]}}
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets}}}}
        expected={"source_generation_sha256":"c"*64,
                  "selected_rows_sha256":ux.sha(ux.canonical([marked]).encode("utf8"))}
        variable,other=craft_pair()
        del variable["options"]["embellishment"]
        self.request["controls"]["embellishments"]=[variable,other]
        self.jobs.root=self.folder.parent
        generated=self.jobs.folder(self.sid)/"generated"
        generated.mkdir(parents=True)
        replay_path=generated/"v436_selected_source_replay.json"
        manifest_path=generated/"manifest.json"
        def write_replay(binding):
            identity=self.sid+"a"*44
            replay={"schema":"v436_selected_fresh_v098_replay_v1",
                    "user":self.prepared_inputs(self.jobs.folder(self.sid))["user"],
                    "environment_result":{"selected_refresh_binding":binding},
                    "selected_v435_identity_sha256":identity}
            raw=(ux.canonical(replay)+"\n").encode("utf8")
            replay_path.write_bytes(raw)
            seal={"schema":ux.bootstrap.entry.SELECTED_FRESH_SEASON_SCHEMA,
                  "selected_replay_file":replay_path.name,
                  "selected_replay_sha256":ux.sha(raw),
                  "installed_manifest_sha256":self.request["installed_manifest_sha256"],
                  "selected_v435_identity_sha256":identity}
            manifest_path.write_text(ux.canonical({
                ux.bootstrap.entry.SELECTED_FRESH_SEASON_FIELD:seal}),encoding="utf8")
            return raw
        def prepare(_):
            write_replay(expected)
            return self.jobs.longrun_prepare.return_value
        self.jobs.longrun_prepare.side_effect=prepare
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(addon,"_installed_original_gear",return_value=gear), \
             mock.patch.object(owner,"read_sealed_selectable_gear_generation",return_value=sealed) as refresh, \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value={}):
            self.create(self.folder,self.request,[11,22],mode="trinkets",
                        sessions_root=self.jobs.root)
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
            with sqlite3.connect(self.folder/DB) as db:
                plan=json.loads(db.execute("SELECT plan FROM candidates").fetchone()[0])
            self.assertEqual(plan["prepared_exact_two"],{"selected_refresh_binding":expected})
            self.assertEqual(plan["start_request"]["controls"]["embellishments"],[variable,other])
            newer={**sealed,"source_generation_sha256":"d"*64}
            # The latest generation may change. A prepared session must
            # re-open its exact older pin, not require the latest to match.
            refresh.side_effect=lambda **kwargs: (
                newer if kwargs.get("generation_sha256") is None else None)
            with self.assertRaisesRegex(ux.SessionBlocked,"SELECTED_REFRESH_PINNED_SOURCE_UNAVAILABLE"):
                self.advance(self.folder,self.jobs)
            refresh.side_effect=lambda **kwargs: (
                newer if kwargs.get("generation_sha256") is None else
                sealed if kwargs["generation_sha256"]=="c"*64 else None)
            raw=replay_path.read_bytes()
            replay_path.write_bytes(raw+b" ")
            with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_PREPARED_REFRESH_REPLAY_SHA_DRIFT"):
                self.advance(self.folder,self.jobs)
            write_replay({**expected,"selected_rows_sha256":"e"*64})
            with self.assertRaisesRegex(ux.SessionBlocked,"ADDON_A_PREPARED_REFRESH_BINDING_DRIFT"):
                self.advance(self.folder,self.jobs)
            self.jobs.longrun_launch.assert_not_called()
            write_replay(expected)
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"ACTIVE")
            self.jobs.longrun_launch.assert_called_once()
            self.jobs.longrun_prepare.assert_called_once()
            self.assertEqual(refresh.call_args.kwargs["generation_sha256"],"c"*64)

    def test_original_gear_receipt_exact_digest_not_latest_or_projection(self):
        import tempfile
        import json
        import ssfindout_addon_a as addon
        import v216_environment_build_coordinator as owner
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder)
            exact={"season_build":"12.1.7.71319","expansion_id":11,
                   "db2_display_season_id":1,"items":[{"item_id":88}]}
            newer={**exact,"items":[{"item_id":99}]}
            def seal(sid,payload):
                relative="source/"+sid+"/v167_candidates.json"
                path=root/relative
                def write():
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_text(json.dumps(payload),encoding="utf8")
                owner.stage_engine.execute_stage(root=root,stage_id=sid,
                    stage_version="derived-gear-catalog-v1",inputs={"fixture":sid},
                    outputs={"candidate":relative},execute=write,
                    validate=lambda _:True)
                return path,owner.digest(path.read_bytes())
            exact_path,sha=seal("season-gear-catalog-fixture-exact",exact)
            seal("season-gear-catalog-fixture-new",newer)
            catalog={"expansion_id":11,"source_provenance":{
                "v191":{"sha256_by_input":{"gear":sha}}}}
            # Real stage receipt/path/byte authentication; synthetic v167
            # document validation is mocked, not a real season catalogue.
            with mock.patch.object(owner.product_gear_db,"validate",side_effect=lambda doc:doc):
                self.assertEqual(addon._installed_original_gear(root,catalog,exact["season_build"]),exact)
                self.assertIsNone(addon._installed_original_gear(root,catalog,"12.1.7.71401"))
                exact_path.write_text(json.dumps(newer),encoding="utf8")
                self.assertIsNone(addon._installed_original_gear(root,catalog,exact["season_build"]))

    def test_smaller_fixed_rows_without_evidence_never_start(self):
        from ssfindout_addon_a_execution import comparison_report
        import v216_environment_build_coordinator as owner
        self.request["controls"]["embellishments"]=craft_pair()[:1]
        with mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=None):
            self.create(self.folder,self.request,[11,22,33],mode="trinkets",
                        sessions_root="fixture")
        self.assertEqual(self.status(self.folder)["counts"],{"UNRESOLVED":3})
        self.assertEqual(self.advance(self.folder,self.jobs),{"state":"PARTIAL_SOURCE_PENDING"})
        report=comparison_report(self.folder)
        self.assertEqual((report["state"],report["unresolved_source_count"],
                          report["excluded_count"],report["outstanding_count"]),
                         ("PARTIAL",3,0,3))
        self.jobs.longrun_prepare.assert_not_called()
        self.jobs.longrun_launch.assert_not_called()

    def test_inherent_source_rechecked_before_prepare_and_launch(self):
        import json
        import v216_environment_build_coordinator as owner
        trinkets=[{"item_id":i,"category":"trinket"} for i in (11,22)]
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets}}}}
        limits={11:{"kind":"embellishment","limit_category_id":9,"equipment_quantity":2}}
        self.request["controls"]["embellishments"]=craft_pair()[:1]
        self.jobs.root=self.folder.parent
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits) as reader:
            self.create(self.folder,self.request,[11,22],mode="trinkets",sessions_root=self.jobs.root)
            self.assertEqual(self.advance(self.folder,self.jobs,measure_timing=True)["state"],"PREPARED")
            self.assertEqual(reader.call_count,2)
            reader.return_value={}
            with self.assertRaisesRegex(ux.SessionBlocked,"EXACT_TWO_EFFECT_SOURCE_PENDING"):
                self.advance(self.folder,self.jobs,measure_timing=True)
            self.jobs.longrun_launch.assert_not_called()
            reader.return_value=limits
            self.assertEqual(self.advance(self.folder,self.jobs,measure_timing=True)["state"],"ACTIVE")
            self.jobs.longrun_launch.assert_called_once()
            self.assertEqual(reader.call_count,4)
            log=[json.loads(line) for line in
                 (self.folder/"V_ADDON_A_PHASE_TIMINGS.jsonl").read_text().splitlines()]
            self.assertEqual([r["phase"] for r in log],["PREPARED","LAUNCHED"])
            prepare,launch=[[m["stage"] for m in r["marks"]] for r in log]
            self.assertLess(prepare.index("ADDON_EXACT_TWO_SOURCE"),
                            prepare.index("ADDON_EXACT_TWO_SOURCE_READY"))
            self.assertLess(prepare.index("ADDON_EXACT_TWO_SOURCE_READY"),
                            prepare.index("CORE_SOURCE_PREPARE"))
            self.assertLess(launch.index("ADDON_LAUNCH_SOURCE_VERIFY"),
                            launch.index("ADDON_LAUNCH_SOURCE_VERIFIED"))
            self.assertLess(launch.index("ADDON_LAUNCH_SOURCE_VERIFIED"),
                            launch.index("CORE_LAUNCH"))


    def test_all_nine_lock_counts_and_exact_inclusion(self):
        from ssfindout_addon_a import iter_start_requests
        ids=[11,22,33,44,55]
        rows=craft_pair()+[
            {"slot":"hands","item_id":103,"ilevel":331,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}},
            {"slot":"waist","item_id":104,"ilevel":334,
             "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}]
        original=copy.deepcopy(self.request)
        for nt,ne in __import__("itertools").product(range(3),repeat=2):
            with self.subTest(nt=nt,ne=ne):
                t=ids[-nt:] if nt else []
                e=rows[-ne:] if ne else []
                plans=list(iter_start_requests(self.request,ids,rows,
                           locked_trinket_ids=t,locked_embellishments=e))
                self.assertEqual(len(plans),[10,4,1][nt]*[6,3,1][ne])
                self.assertTrue(all(p["status"]=="PENDING_CORE_SOURCE_VALIDATION"
                                    for p in plans))
                for p in plans:
                    c=p["controls"]
                    self.assertEqual(len(c["trinket_ids"]),2)
                    self.assertEqual(len(c["embellishments"]),2)
                    self.assertTrue(set(t)<=set(c["trinket_ids"]))
                    self.assertTrue(all(row in c["embellishments"] for row in e))
                    self.assertEqual(p["locks"],{"trinket_ids":t,"embellishments":e})
                    self.assertEqual(c,p["start_request"]["controls"])
                self.assertEqual(self.request,original)
        # Exact physical identity, not just item ID or effect name.
        variant=copy.deepcopy(rows[0]);variant["ilevel"]=330
        plans=list(iter_start_requests(self.request,ids,rows+[variant],
                        locked_trinket_ids=[55],locked_embellishments=[variant]))
        self.assertEqual(len(plans),16)
        self.assertTrue(all(variant in p["controls"]["embellishments"] for p in plans))
        self.assertEqual(sum(p["status"]=="STRUCTURAL_CONFLICT" for p in plans),4)

    def test_lock_validation_and_existing_modes(self):
        from ssfindout_addon_a import iter_start_requests
        ids=[11,22,33];rows=craft_pair()
        for kwargs in ({"locked_trinket_ids":[99]},
                       {"locked_trinket_ids":[11,11]},
                       {"locked_trinket_ids":[11,22,33]},
                       {"locked_trinket_ids":[True]},
                       {"locked_embellishments":[rows[0],rows[0]]},
                       {"locked_embellishments":[{**rows[0],"ilevel":333}]}):
            with self.assertRaises(ux.SessionBlocked):
                list(iter_start_requests(self.request,ids,rows,**kwargs))
        p=list(iter_start_requests(self.request,ids,mode="trinkets",
                  locked_trinket_ids=[33],locked_embellishments=[rows[0]]))
        self.assertEqual(len(p),2)
        self.assertTrue(all(x["controls"]["embellishments"]==rows for x in p))
        self.request["controls"]["trinket_ids"]=[33,11]
        extra={"slot":"hands","item_id":103,"ilevel":334,
               "options":{"crafted_stats":"49/36","embellishment":"test_effect"}}
        p=list(iter_start_requests(self.request,None,rows+[extra],mode="embellishments",
                    locked_trinket_ids=[11],locked_embellishments=[extra]))
        self.assertEqual(len(p),2)
        self.assertTrue(all(x["controls"]["trinket_ids"]==[33,11] for x in p))

    def test_locked_row_not_dropped_for_inherent_effect_and_campaign_persistence(self):
        from ssfindout_addon_a import iter_start_requests
        from ssfindout_addon_a_execution import comparison_report
        import v216_environment_build_coordinator as owner
        rows=craft_pair()
        ids=[11,22,33]
        trinkets=[{"item_id":i,"category":"trinket"} for i in ids]
        catalog={"catalog":{"gear":{"slot_groups":{"trinket":trinkets}}}}
        limits={33:{"kind":"embellishment","limit_category_id":9,"equipment_quantity":2}}
        self.jobs.root=self.folder.parent
        with mock.patch.object(emb_source,"read_installed_attachment",return_value=None), \
             mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=(LEGACY_INSTALL,catalog)), \
             mock.patch.object(owner,"read_trinket_equipment_limits",return_value=limits):
            plans=list(iter_start_requests(self.request,ids,rows,
                sessions_root=self.jobs.root,locked_trinket_ids=[33],
                locked_embellishments=[rows[0]]))
            self.assertEqual(len(plans),4)
            viable=[p for p in plans if "start_request" in p]
            self.assertEqual(len(viable),2)
            self.assertTrue(all(p["controls"]["embellishments"]==[rows[0]] for p in viable))
            self.assertEqual(self.create(self.folder,self.request,ids,rows,
                sessions_root=self.jobs.root,locked_trinket_ids=[33],
                locked_embellishments=[rows[0]]),4)
            self.assertEqual(self.status(self.folder)["counts"],{"EXCLUDED":2,"PENDING":2})
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"PREPARED")
            req=self.jobs.longrun_prepare.call_args.args[0]
            self.assertIn(33,req.controls["trinket_ids"])
            self.assertEqual(req.controls["embellishments"],[rows[0]])
            self.complete_core()
            self.assertEqual(self.advance(self.folder,self.jobs)["state"],"COMPLETE")
        report=comparison_report(self.folder)
        self.assertEqual(report["locks"],{"trinket_ids":[33],"embellishments":[rows[0]]})
        self.assertEqual(report["state"],"PARTIAL")
        self.assertEqual(report["completed_count"],1)
        self.jobs.longrun_launch.assert_not_called()


    def test_current_projection_equivalence_and_no_aggregate_for_both_schemas(self):
        import sqlite3
        import ssfindout_addon_a_execution as execution
        for schema in (execution.A_SCHEMA,execution.B_SCHEMA):
            for state in ("PENDING","PREPARING","PREPARED","LAUNCHING","ACTIVE","PAUSED","HELD","COMPLETE","EXCLUDED","UNRESOLVED"):
                with self.subTest(schema=schema,state=state):
                    folder=self.folder.parent/("projection-"+schema+"-"+state)
                    folder.mkdir()
                    db=sqlite3.connect(folder/execution.DB)
                    try:
                        db.executescript("CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE candidates(ordinal INTEGER PRIMARY KEY,plan TEXT,state TEXT,session_id TEXT,detail TEXT,result TEXT,effective_user TEXT);")
                        db.executemany("INSERT INTO meta VALUES (?,?)",[("schema",schema),("paused","0"),("cursor","2")])
                        db.execute("INSERT INTO candidates VALUES (1,'{}','COMPLETE',NULL,NULL,NULL,NULL)")
                        db.execute("INSERT INTO candidates VALUES (2,'{}',?,'aaaaaaaaaaaaaaaaaaaa','detail',NULL,NULL)",(state,))
                        db.commit()
                    finally:
                        db.close()
                    expected=execution.campaign_status(folder,schema=schema)["current"]
                    raw=(folder/execution.DB).read_bytes()
                    queries=[]
                    original=sqlite3.connect
                    def traced(*args,**kwargs):
                        conn=original(*args,**kwargs)
                        conn.set_trace_callback(queries.append)
                        return conn
                    with mock.patch.object(execution.sqlite3,"connect",side_effect=traced):
                        self.assertEqual(execution.campaign_current(folder,schema=schema),expected)
                    self.assertEqual(sum(q.lstrip().upper().startswith("SELECT") for q in queries),3,queries)
                    self.assertFalse(any("GROUP BY" in q.upper() for q in queries),queries)
                    self.assertEqual((folder/execution.DB).read_bytes(),raw)

    def test_terminal_cancel_is_read_only_for_both_campaign_schemas(self):
        import sqlite3
        import ssfindout_addon_a_execution as execution
        for schema in (execution.A_SCHEMA,execution.B_SCHEMA):
            for terminal,expected in (("COMPLETE","COMPLETE"),
                                      ("EXCLUDED","NO_ELIGIBLE_CANDIDATES"),
                                      ("UNRESOLVED","PARTIAL_SOURCE_PENDING")):
                for paused in ("0","1"):
                    with self.subTest(schema=schema,terminal=terminal,paused=paused):
                        folder=self.folder.parent/("terminal-"+schema+"-"+terminal+"-"+paused)
                        folder.mkdir()
                        db=sqlite3.connect(folder/execution.DB)
                        try:
                            db.executescript("CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE candidates(ordinal INTEGER PRIMARY KEY,plan TEXT,state TEXT,session_id TEXT,detail TEXT,result TEXT,effective_user TEXT);")
                            db.executemany("INSERT INTO meta VALUES (?,?)",[("schema",schema),("paused",paused),("cursor","1")])
                            db.execute("INSERT INTO candidates VALUES (1,'{}',?,NULL,NULL,NULL,NULL)",(terminal,))
                            db.commit()
                        finally:
                            db.close()
                        before=execution.campaign_status(folder,schema=schema)
                        raw=(folder/execution.DB).read_bytes()
                        self.assertIsNone(before["current"])
                        for _ in range(2):
                            self.assertEqual(execution.cancel(folder,object(),schema=schema),{"state":expected})
                            self.assertEqual(execution.campaign_status(folder,schema=schema),before)
                        self.assertEqual((folder/execution.DB).read_bytes(),raw)

if __name__=="__main__":unittest.main()
