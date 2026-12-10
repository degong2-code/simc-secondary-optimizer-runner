"""Independent Addon A control planning tests; no product acceptance gate."""
import copy
import pathlib
import sys
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v106_user_session_controller as ux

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
            with mock.patch.object(owner,"find_verified_installed_season_environment",
                                   return_value=({},catalog)) as installed, \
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
            self.assertEqual(len(plans),6)
            blocked=[p for p in plans if p["status"]=="OBSERVED_SOURCE_CONFLICT"]
            pending=[p for p in plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
            self.assertEqual((len(blocked),len(pending)),(4,2))
            self.assertEqual({p["reason"] for p in blocked},{
                "V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"})
            self.assertTrue(all("start_request" not in p for p in blocked))
            self.assertTrue(all(p["controls"]["trinket_ids"][-1]==44 for p in pending))
            self.assertTrue(all(len(p["controls"]["embellishments"])==2 for p in plans))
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
        with mock.patch.object(owner,"find_verified_installed_season_environment",
                               return_value=({},catalog)) as installed, \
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


if __name__=="__main__":unittest.main()
