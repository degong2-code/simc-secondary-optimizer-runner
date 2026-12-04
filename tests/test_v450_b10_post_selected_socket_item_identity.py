"""v450 B10: 5+ selected sockets cannot move J to a different gear item.

Pure source-owner regressions; no actual season item permission is invented.
"""
from __future__ import annotations

import copy
import pathlib
import sys
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v098_target_user_scenario_bootstrap as boot
from tests.test_v446_b10_selected_gem_after_equipment import (
    B10SelectedGemAfterEquipment as OriginalGems)


class FivePlusSocketItemIdentity(unittest.TestCase):
    @staticmethod
    def need(ok,reason):
        if not ok:
            raise boot.UserScenarioBlocked(reason)

    @staticmethod
    def rows():
        r=OriginalGems.rows()
        r["wrists"]["options"]["gem_id"]="240906"
        return r

    @classmethod
    def original(cls):
        return {slot:row["item_id"] for slot,row in cls.rows().items()
                if row["options"].get("gem_id")}

    def check(self,rows,original=None):
        boot._assert_season_extra_socket_items_unchanged_by_selected_equipment(
            self.original() if original is None else original,
            rows,self.need)

    def test_unmodified_five_socket_owner_is_valid(self):
        rows=self.rows()
        self.check(rows)

    def test_selected_crafted_wrist_with_identical_gems_cannot_reuse_old_j(self):
        rows=self.rows()
        before=OriginalGems.expected()
        before["wrists"]="240906"
        rows["wrists"]["item_id"]=244579
        boot._assert_season_gem_tokens_unchanged_by_selected_equipment(
            before,rows,self.need)
        with self.assertRaisesRegex(
                boot.UserScenarioBlocked,
                "SEASON_V271_USER_EQUIPMENT_SOCKET_ITEM_CHANGED_AFTER_J"):
            self.check(rows)

    def test_selected_special_head_same_gem_but_new_physical_id_blocked(self):
        rows=self.rows()
        rows["head"]["item_id"]=271492
        with self.assertRaises(boot.UserScenarioBlocked):
            self.check(rows)

    def test_reallocated_tier_item_id_in_socketed_slot_blocked(self):
        rows=self.rows()
        rows["finger1"]["item_id"]=268266
        with self.assertRaises(boot.UserScenarioBlocked):
            self.check(rows)

    def test_item_change_in_unsocketed_slot_does_not_affect_existing_j(self):
        rows=self.rows()
        rows["feet"]={"item_id":271800,"options":{}}
        before=copy.deepcopy(rows)
        self.check(rows)
        self.assertEqual(rows,before)

    def test_trinket_swap_not_j_owner(self):
        rows=self.rows()
        rows["trinket1"]["item_id"]=271000
        self.check(rows)

    def test_same_physical_item_id_with_other_provenance_does_not_change_id(self):
        rows=self.rows()
        rows["head"]["item_id"]=self.original()["head"]
        self.check(rows)

    def test_owner_snapshot_corrupt_item_id_or_missing_slot_fails_closed(self):
        for patch in ({"head":"270001"},{"head":0},{"phantom":270001}):
            with self.subTest(patch=patch):
                with self.assertRaises(boot.UserScenarioBlocked):
                    self.check(self.rows(),{**self.original(),**patch})
        r=self.rows()
        del r["head"]
        with self.assertRaises(boot.UserScenarioBlocked):
            self.check(r)

    def test_empty_owner_snapshot_not_verifiable(self):
        with self.assertRaises(boot.UserScenarioBlocked):
            self.check(self.rows(),{})

    def test_source_only_four_ordinary_existing_override_not_changed(self):
        rows=OriginalGems.rows()
        rows["head"]["item_id"]=244579
        boot._assert_season_gem_tokens_unchanged_by_selected_equipment(
            OriginalGems.expected(),rows,self.need)
        # In the runtime the physical-ID owner is intentionally checked only
        # when sum(season_socket_plan.socket_counts)>4.
        # Four-ordinary J is the previously accepted compatibility case.
        self.assertEqual(rows["head"]["item_id"],244579)



class FinalSocketReplan(unittest.TestCase):
    """Production compositor, exact source candidates at the data boundary."""
    @staticmethod
    def need(ok,reason):
        if not ok:
            raise boot.UserScenarioBlocked(reason)

    def fixture(self):
        rows={s:{"slot":s,"item_id":i,"ilevel":334,"options":{}}
              for i,s in enumerate(("head","neck","finger1","finger2","wrists","waist"),100)}
        plan={"socket_counts":{s:1 for s in list(rows)[:5]},
              "special_slot":"head","special_gem_id":991,
              "ordinary_gem_ids":[992,993,994,995],
              "source_observed_gem_item_ids":[991,992,993,994,995],
              "source_socket_bonus_by_slot":{"wrists":{
                   "item_id":104,"bonus_id":900,"added_socket_count":1}}}
        from v271_user_socket_gem_layout import arrange
        baseline,_=arrange(rows,plan,self.need)
        scope={**plan,"target_ilevel":334,"socket_total":5,
               "physical_item_ids_by_slot":{s:rows[s]["item_id"]
                                             for s in plan["socket_counts"]}}
        final=copy.deepcopy(baseline)
        final["wrists"]={"slot":"wrists","item_id":200,"ilevel":331,
                         "options":{"gem_id":baseline["wrists"]["options"]["gem_id"],
                                    "crafted_stats":"49/36","embellishment":"77"}}
        metadata={r["item_id"]:{"intrinsic_socket_count_from_simc_source":
                      int(s in ("head","neck","finger1","finger2","waist"))}
                  for s,r in final.items()}
        return baseline,final,plan,scope,metadata

    def run_plan(self,baseline,final,plan,scope,metadata,bonus_rows=None):
        from v271_user_socket_gem_layout import replan_final_equipment
        return replan_final_equipment(rows=final,baseline=baseline,plan=plan,
            scope=scope,metadata=metadata,bonus_rows=bonus_rows or {},
            selected_slots={"wrists"},need=self.need)

    def test_relocates_to_exact_intrinsic_preserves_selected_craft(self):
        base,rows,plan,scope,metadata=self.fixture()
        before=copy.deepcopy(rows)
        final,layout=self.run_plan(base,rows,plan,scope,metadata)
        self.assertEqual(rows,before)
        self.assertEqual(final["wrists"]["item_id"],200)
        self.assertEqual(final["wrists"]["ilevel"],331)
        self.assertEqual(final["wrists"]["options"],
                         {"crafted_stats":"49/36","embellishment":"77"})
        self.assertEqual(layout["ordinary_gem_ids"],plan["ordinary_gem_ids"])
        self.assertEqual(layout["special_gem_id"],991)
        self.assertEqual(sum(layout["socket_counts"].values()),5)
        self.assertEqual(layout["socket_counts"]["waist"],1)
        self.assertNotIn("source_socket_bonus_by_slot",layout)

    def test_selected_replan_keeps_verified_bonus_over_new_intrinsic_when_possible(self):
        base,rows,plan,scope,metadata=self.fixture()
        # An additional original verified bonus is still usable on neck.
        base["neck"]["options"]["bonus_id"]="902"
        rows["neck"]["options"]["bonus_id"]="902"
        plan["source_socket_bonus_by_slot"]["neck"]={
            "item_id":101,"bonus_id":902,"added_socket_count":1}
        scope["source_socket_bonus_by_slot"]=copy.deepcopy(plan["source_socket_bonus_by_slot"])
        metadata[101]["intrinsic_socket_count_from_simc_source"]=0
        metadata[200]["intrinsic_socket_count_from_simc_source"]=1
        final,layout=self.run_plan(base,rows,plan,scope,metadata)
        self.assertEqual(final["neck"]["options"]["bonus_id"],"902")
        self.assertEqual(layout["socket_counts"],plan["socket_counts"])
        self.assertEqual(final["wrists"]["ilevel"],331)
        self.assertNotIn("bonus_id",final["wrists"]["options"])

    def test_missing_capacity_fails_without_copying_old_bonus(self):
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"):
            self.run_plan(base,rows,plan,scope,metadata)

    def test_new_exact_pure_bonus_can_replace_old_bonus(self):
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        bonus={"bonus_id":901,"source_bonus_ids":[901],"bonus_types":[6],
               "socket_rows":[{"source_bonus_id":901,"Type":"6","Value_0":"1"}]}
        final,layout=self.run_plan(base,rows,plan,scope,metadata,{200:[bonus]})
        self.assertEqual(final["wrists"]["options"]["bonus_id"],"901")
        self.assertEqual(layout["source_socket_bonus_by_slot"]["wrists"]["item_id"],200)
        self.assertEqual(final["wrists"]["options"]["crafted_stats"],"49/36")
        rows["wrists"]["options"]["bonus_id"]="999"
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"):
            self.run_plan(base,rows,plan,scope,metadata,{200:[bonus]})

    def test_recomputed_mixed_level_profile_has_exact_J_and_rejects_tamper(self):
        import v096_unified_product_entry as entry
        base,rows,plan,scope,metadata=self.fixture()
        # A new final item has an actual intrinsic socket. Same J, lower
        # crafted ilevel, and no inherited old bonus.
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        metadata[200]["intrinsic_socket_count_from_simc_source"]=1
        final,layout=self.run_plan(base,rows,plan,scope,metadata)
        doc={"manifest_sha256":"a"*64,"official_J":92,"target_ilevel":334,
             "official_J_physical_socket_source":scope}
        layout={**layout,"installed_manifest_sha256":doc["manifest_sha256"],
                "J":92,"physical_item_ids_by_slot":{
                    s:final[s]["item_id"] for s in layout["socket_counts"]},
                "ilevel_by_slot":{s:final[s]["ilevel"] for s in layout["socket_counts"]}}
        profile="\n".join(s+"="+",".join(
            ["id="+str(r["item_id"]),"ilevel="+str(r["ilevel"])]+
            [k+"="+v for k,v in r["options"].items()])
            for s,r in final.items())
        entry._assert_installed_J_socket_profile(doc=doc,profile=profile,
                                                final_layout=layout)
        with self.assertRaises(entry.EntryBlocked):
            entry._assert_installed_J_socket_profile(doc=doc,profile=profile)
        for bad in (profile.replace("ilevel=331","ilevel=334"),
                    profile.replace("gem_id=995","gem_id=996")):
            with self.assertRaises(entry.EntryBlocked):
                entry._assert_installed_J_socket_profile(doc=doc,profile=bad,
                                                        final_layout=layout)
        with self.assertRaises(entry.EntryBlocked):
            entry._assert_installed_J_socket_profile(doc=doc,profile=profile,
                final_layout={**layout,"J":93})

    def test_original_receipt_mismatch_still_blocks(self):
        base,rows,plan,scope,metadata=self.fixture()
        scope["physical_item_ids_by_slot"]["wrists"]=200
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "FINAL_SOCKET_ORIGINAL_J_ITEM_DRIFT"):
            self.run_plan(base,rows,plan,scope,metadata)


if __name__=="__main__":
    unittest.main()
