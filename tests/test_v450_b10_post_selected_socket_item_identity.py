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

    def test_final_replan_uses_same_direct_mixed_bonus_rule_as_environment(self):
        import v432_selected_4pc_budget_bridge as budget
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        # Model the actual V1045 loss of two original physical socket owners:
        # only three remain, and both replacement candidates are type 6+26.
        rows["finger1"]["item_id"]=201
        metadata[201]={"intrinsic_socket_count_from_simc_source":0}
        def mixed(b):
            return {"bonus_id":b,"source_bonus_ids":[b],"bonus_types":[6,26],
                    "socket_rows":[{"source_bonus_id":b,"Type":"6","Value_0":"1"}]}
        candidates={200:[mixed(901)],201:[mixed(902)]}
        final,layout=self.run_plan(base,rows,plan,scope,metadata,candidates)
        self.assertEqual(sum(layout["socket_counts"].values()),5)
        self.assertEqual(layout["ordinary_gem_ids"],plan["ordinary_gem_ids"])
        self.assertEqual(final["wrists"]["options"]["bonus_id"],"901")
        self.assertEqual(final["finger1"]["options"]["bonus_id"],"902")
        self.assertEqual(final["wrists"]["options"]["crafted_stats"],"49/36")
        self.assertEqual(final["wrists"]["options"]["embellishment"],"77")
        # The existing exact G delta sees these new options; J is not
        # counted in G and the old physical static witness is not copied.
        for slot in ("wrists","finger1"):
            bare=budget._bare(final[slot],"fixture")
            self.assertIn("bonus_id",bare["options"])
            self.assertNotIn("gem_id",bare["options"])
            self.assertNotEqual(bare,budget._bare(base[slot],"fixture"))
        for invalid in ({**mixed(901),"bonus_types":[6,23,26]},
                        {**mixed(901),"source_bonus_ids":[900]}):
            with self.assertRaisesRegex(boot.UserScenarioBlocked,
                    "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"):
                self.run_plan(base,rows,plan,scope,metadata,{200:[invalid],201:[mixed(902)]})
        rows["wrists"]["options"]["bonus_id"]="999"
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"):
            self.run_plan(base,rows,plan,scope,metadata,candidates)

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

    def test_compact_snapshot_replays_exact_installed_bonus_review_to_final_profile(self):
        """Actual v217 seal -> v216 projection -> v271 -> v096.
        Synthetic physical source and J scope, not Native/season proof.
        The v113 compact snapshot intentionally has no top-level review.
        """
        import json
        import tempfile
        import v216_environment_build_coordinator as owner
        import v212_environment_manifest as manifest
        import v096_unified_product_entry as entry
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        build="12.2.0.99999"
        revision="a"*40
        gear_sha="d"*64
        rep_sha="b"*64
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"source").mkdir()
            counts={s:int(s in ("head","neck","finger1","finger2")) for s in base}
            rep={"game_build":build,"simc_revision":revision,
                 "character":{"class":"mage","spec":"fire"},
                 "selected_G_slot_ids":{s:r["item_id"] for s,r in base.items()},
                 "selected_intrinsic_socket_count_by_slot_source_only":counts}
            rep["receipt_sha256"]=owner.simc_source.digest(
                owner.simc_source.canonical(rep).encode("utf8"))
            rep_path=root/"source/representative.json"
            rep_path.write_text(json.dumps(rep),encoding="utf8")
            inputs={"game_build":build,"gear_receipt_sha256":gear_sha}
            sid=owner._derived_source_generation("season-bonus-effect-review",inputs)
            rel="source/"+sid+".json"
            path=root/rel
            bonus={"bonus_id":901,"source_bonus_ids":[901],"bonus_types":[6],
                   "socket_rows":[{"source_bonus_id":901,"Type":"6","Value_0":"1"}]}
            doc={"schema":owner.bonus_effect_review.SCHEMA,"game_build":build,
                 "source_identity":inputs,
                 "socket_bonus_source_only":{"items":[{"item_id":200,
                     "candidate_bonus_list_ids":[901]}],"bonus_lists":[bonus]}}
            stamp=owner.stage_engine.execute_stage(root=root,stage_id=sid,
                stage_version="bonus-effect-source-only-v1",inputs=inputs,
                outputs={"review":rel},
                execute=lambda:path.write_text(json.dumps(doc),encoding="utf8"))
            runtime={"expected_game_build":build,
                "fresh_one_spec_simc_representative":{"candidate_path":str(rep_path),
                    "intrinsic_socket_counts_by_selected_slot_source_only":counts,
                    "source_stage":{"receipt_sha256":rep_sha}},
                "fresh_ordinary_gear":{"source_stage":{"receipt_sha256":gear_sha}}}
            scope.update(schema="v830_exact_representative_socket_J_source_v1",
                game_build=build,simc_revision=revision,J=92,
                representative_spec="mage/fire",game_socket_legal_verified=False,
                source_review_sha256=stamp["receipt_sha256"],
                v232_stage_receipt_sha256=rep_sha,original_G_native_sha256="c"*64,
                active_native_sha256="e"*64,native_binary_sha256="f"*64)
            manifest.verify_exact_J_socket_source(scope,game_build=build,
                simc_revision=revision,target_ilevel=334,J=92)
            args={"collected":runtime,"compilation":{"stage_root":str(root),
                "simc_revision":revision},"final_rows":rows,
                "installed_socket_scope":scope}
            receipt_path=root/".stage_receipts"/(sid+".json")
            before={p:p.read_bytes() for p in (rep_path,path,receipt_path)}
            def project(**updates):
                return owner._fresh_socket_bonus_source_projection(**{**args,**updates})
            projection=project()
            self.assertEqual(projection["review_receipt_sha256"],stamp["receipt_sha256"])
            bonuses={r["item_id"]:r["candidate_bonus_lists"] for r in projection["selected_rows"]}
            final,layout=self.run_plan(base,rows,plan,scope,metadata,bonuses)
            self.assertEqual(final["wrists"]["options"]["bonus_id"],"901")
            self.assertEqual(final["wrists"]["options"]["embellishment"],"77")
            self.assertEqual(final["wrists"]["options"]["crafted_stats"],"49/36")
            self.assertEqual(final["wrists"]["ilevel"],331)
            self.assertEqual(layout["ordinary_gem_ids"],plan["ordinary_gem_ids"])
            self.assertEqual(layout["special_gem_id"],991)
            self.assertEqual(sum(layout["socket_counts"].values()),5)
            installed={"manifest_sha256":"a"*64,"official_J":92,"target_ilevel":334,
                       "official_J_physical_socket_source":scope}
            exact={**layout,"installed_manifest_sha256":installed["manifest_sha256"],
                "J":92,"physical_item_ids_by_slot":{s:final[s]["item_id"]
                    for s in layout["socket_counts"]},
                "ilevel_by_slot":{s:final[s]["ilevel"] for s in layout["socket_counts"]}}
            profile="\n".join(s+"="+",".join(
                ["id="+str(r["item_id"]),"ilevel="+str(r["ilevel"])]+
                [k+"="+v for k,v in r["options"].items()]) for s,r in final.items())
            entry._assert_installed_J_socket_profile(doc=installed,profile=profile,final_layout=exact)
            # New snapshots may already retain the same locator in metadata.
            review={"candidate_path":str(path),"source_stage":stamp}
            self.assertEqual(project(collected={**runtime,"common_preparation_sources":{
                "sources":{"fresh_selectable_bonus_effect_review":review}}}),projection)
            for changed in ({"source_review_sha256":"0"*64},
                            {"v232_stage_receipt_sha256":"0"*64},
                            {"simc_revision":"0"*40}):
                rejected=project(installed_socket_scope={**scope,**changed})
                self.assertNotEqual((rejected or {}).get("status"),
                                    "SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY")
            self.assertEqual({p:p.read_bytes() for p in before},before)
            path.write_bytes(before[path]+b" ")
            rejected=project()
            self.assertNotEqual((rejected or {}).get("status"),
                                "SAME_BUILD_SELECTED_SOCKET_BONUS_SOURCE_ONLY")
            self.assertEqual(receipt_path.read_bytes(),before[receipt_path])

    def test_recover_final_missing_roster_from_sealed_raw_only(self):
        """Real sealed CSVs, actual v706 projection, actual v271 replan."""
        import tempfile
        from urllib.parse import urlencode
        import v216_environment_build_coordinator as owner
        build="12.2.0.99999"
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        raw={
            "ItemXBonusTree":"ItemID,ItemBonusTreeID\n200,20\n777,20\n",
            "ItemBonusTreeNode":"ParentItemBonusTreeID,ChildItemBonusTreeID,ChildItemBonusListID,ChildItemBonusListGroupID\n20,0,901,0\n",
            "ItemBonusListGroupEntry":"ItemBonusListGroupID,ItemBonusListID\n",
            "ItemBonus":"ParentItemBonusListID,Type,Value_0\n901,6,1\n"}
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for table,csv in raw.items():
                rel="source/raw_"+table+".csv"
                url="https://wago.tools/db2/"+table+"/csv?"+urlencode(
                    {"build":build,"locale":"enUS"})
                owner.stage_engine.execute_stage(root=root,
                    stage_id="season-bonus-raw-"+table,
                    stage_version="same-build-raw-v1",
                    inputs={"game_build":build,"source_url":url},
                    outputs={"raw":rel},execute=lambda:owner.stage_engine._atomic_write(
                        root/rel,csv.encode("utf8")))
            before={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
            recovered=owner.recover_final_socket_bonus_rows(
                stage_root=root,build=build,item_ids={200})
            self.assertEqual(set(recovered),{200})
            final,layout=self.run_plan(base,rows,plan,scope,metadata,recovered)
            self.assertEqual(final["wrists"]["options"]["bonus_id"],"901")
            self.assertEqual(final["wrists"]["options"]["crafted_stats"],"49/36")
            self.assertEqual(sum(layout["socket_counts"].values()),5)
            self.assertEqual({p:p.read_bytes() for p in before},before)
            self.assertEqual(owner.recover_final_socket_bonus_rows(
                stage_root=root,build="12.2.0.99998",item_ids={200}),{})
            p=root/"source/raw_ItemBonus.csv"
            p.write_bytes(before[p]+b" ")
            self.assertEqual(owner.recover_final_socket_bonus_rows(
                stage_root=root,build=build,item_ids={200}),{})

    def test_capacity_retry_uses_same_metadata_only_when_needed(self):
        from unittest.mock import patch
        base,rows,plan,scope,metadata=self.fixture()
        bonus={"bonus_id":901,"source_bonus_ids":[901],"bonus_types":[6],
               "socket_rows":[{"source_bonus_id":901,"Type":"6","Value_0":"1"}]}
        calls=[]
        def source(rows,scope):
            calls.append("metadata")
            return metadata,{}
        def recovery(rows,scope):
            calls.append("sealed_raw")
            return {200:[bonus]}
        tokens={s:r["options"].get("gem_id","") for s,r in rows.items()}
        installed={"official_J_physical_socket_source":scope,
                   "official_J":92,"manifest_sha256":"a"*64}
        args=dict(rows=rows,baseline=base,plan=plan,
            owners=scope["physical_item_ids_by_slot"],gem_tokens=tokens,
            user={"special_items":[],"embellishments":[{"slot":"wrists"}]},
            installed_path="unused",source_consumer=source,
            source_recovery_consumer=recovery)
        with patch.object(boot.installed_manifest,"read_json",return_value=(installed,None)), \
             patch.object(boot.installed_manifest,"verify_fresh_installed_environment"):
            boot._replan_selected_J_socket_layout(**args)
            self.assertEqual(calls,["metadata"])
            calls.clear()
            metadata[105]["intrinsic_socket_count_from_simc_source"]=0
            final,layout,receipt=boot._replan_selected_J_socket_layout(**args)
            self.assertEqual(calls,["metadata","sealed_raw"])
            self.assertEqual(final["wrists"]["options"]["bonus_id"],"901")
            self.assertEqual(receipt["J"],92)
            self.assertEqual(sum(layout["socket_counts"].values()),5)

    def test_capacity_failure_receipt_preserves_actual_solver_choices(self):
        from unittest.mock import patch
        base,rows,plan,scope,metadata=self.fixture()
        metadata[105]["intrinsic_socket_count_from_simc_source"]=0
        rows["wrists"]["options"]["bonus_id"]="999"
        tokens={s:r["options"].get("gem_id","") for s,r in rows.items()}
        installed={"official_J_physical_socket_source":scope,
                   "official_J":92,"manifest_sha256":"a"*64}
        bonus={"bonus_id":901,"source_bonus_ids":[901],"bonus_types":[6],
               "socket_rows":[{"source_bonus_id":901,"Type":"6","Value_0":"1"}]}
        with patch.object(boot.installed_manifest,"read_json",return_value=(installed,None)), \
             patch.object(boot.installed_manifest,"verify_fresh_installed_environment"):
            with self.assertRaisesRegex(boot.UserScenarioBlocked,
                    "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING") as blocked:
                boot._replan_selected_J_socket_layout(rows=rows,baseline=base,plan=plan,
                    owners=scope["physical_item_ids_by_slot"],gem_tokens=tokens,
                    user={"special_items":[],"embellishments":[{"slot":"wrists"}]},
                    installed_path="unused",source_consumer=lambda *_:(metadata,{}),
                    source_recovery_consumer=lambda *_:({200:[bonus]},{"status":"RAW_REPROJECTED"}))
        d=blocked.exception.socket_diagnostic
        self.assertEqual(d["recovery"],{"status":"RAW_REPROJECTED"})
        self.assertEqual(len(d["attempts"]),2)
        last=d["attempts"][-1]
        self.assertEqual(last["requested_socket_total"],5)
        self.assertEqual(last["reachable_socket_counts"],list(range(5)))
        wrist=next(r for r in last["rows"] if r["slot"]=="wrists")
        self.assertEqual(wrist["item_id"],200)
        self.assertTrue(wrist["has_bonus_option"])
        self.assertEqual(wrist["pure_candidate_count"],1)
        self.assertEqual(wrist["eligible_socket_counts"],[0])

    def test_original_receipt_mismatch_still_blocks(self):
        base,rows,plan,scope,metadata=self.fixture()
        scope["physical_item_ids_by_slot"]["wrists"]=200
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "FINAL_SOCKET_ORIGINAL_J_ITEM_DRIFT"):
            self.run_plan(base,rows,plan,scope,metadata)


if __name__=="__main__":
    unittest.main()
