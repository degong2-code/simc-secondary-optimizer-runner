"""Independent Addon A control planning tests; no product acceptance gate."""
import copy
import pathlib
import sys
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v106_user_session_controller as ux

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
        candidates=list(self.planner()(base,ids,[],embellishment_counts=[0]))
        self.assertEqual(len(candidates),10)
        self.assertEqual([tuple(c["controls"]["trinket_ids"]) for c in candidates],
                         list(combinations(ids[:5],2)))
        self.assertEqual([c["ordinal"] for c in candidates],list(range(1,11)))
        for c in candidates:
            self.assertEqual(c["status"],"PENDING_CORE_SOURCE_VALIDATION")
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
        all_plans=list(self.planner()(base,[11,22],rows+[copy.deepcopy(rows[0])],
                                     embellishment_counts=[2,0,1,2]))
        self.assertEqual(len(all_plans),11)
        survivors=[p for p in all_plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
        conflicts=[p for p in all_plans if p["status"]=="STRUCTURAL_CONFLICT"]
        self.assertEqual((len(survivors),len(conflicts)),(6,5))
        self.assertEqual({p["reason"] for p in conflicts},
                         {"V106_DUPLICATE_SELECTED_GEAR_SLOT","V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"})
        self.assertEqual(rows,before)
        self.assertTrue(any(len(p["controls"]["embellishments"])==2 for p in survivors))
        self.assertEqual({p["controls"]["embellishments"][0]["ilevel"] for p in survivors
                          if len(p["controls"]["embellishments"])==1 and
                          p["controls"]["embellishments"][0]["slot"]=="wrists"},
                         {331,334})

    def test_invalid_pool_and_lazy_no_native_or_environment(self):
        plan=self.planner()
        base=ux.standard_controls()
        for ids,rows,counts in [([11,11],[],[0]),([11,True],[],[0]),
                                ([11,22],[],[3]),([11,22],[],[1]),
                                ([11,22],[{"slot":"feet"}],[1])]:
            with self.assertRaises((ux.SessionBlocked,ValueError,KeyError,TypeError)):
                list(plan(base,ids,rows,embellishment_counts=counts))
        with mock.patch.object(ux.bootstrap,"build",side_effect=AssertionError("NO_BUILD")), \
             mock.patch.object(ux,"store_session",side_effect=AssertionError("NO_SESSION")):
            iterator=plan(base,list(range(1,1001)),[],embellishment_counts=[0])
            self.assertEqual(next(iterator)["controls"]["trinket_ids"],[1,2])
            self.assertEqual(next(iterator)["controls"]["trinket_ids"],[1,3])
            iterator.close()



if __name__=="__main__":unittest.main()
