"""v432 pure B8 selected physical G/L delta, no Native or product admission."""
from __future__ import annotations

import copy
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))
import v046_static_item_cache as cache_mod
import v212_environment_manifest as installed
import v432_selected_4pc_budget_bridge as bridge

STATS = ("crit_rating", "haste_rating", "mastery_rating",
         "versatility_rating")
SLOTS = ("head", "neck", "shoulders", "back", "chest", "wrists",
         "hands", "waist", "legs", "feet", "finger1", "finger2",
         "main_hand")


def vec(**kwargs):
    return {k: kwargs.get(k, 0) for k in STATS}


class B8BudgetPreflight(unittest.TestCase):
    def setUp(self):
        self.base = {slot: {
            "slot": slot, "item_id": 260000 + i,
            "ilevel": 334, "options": {}}
            for i, slot in enumerate(SLOTS)}
        self.groups = {slot: "tier" for slot in
                       ("head", "shoulders", "hands", "legs")}
        self.tier = {slot: (self.base[slot]["item_id"] if
                           slot != "chest" else 271495)
                     for slot in
                     ("head", "shoulders", "chest", "hands", "legs")}
        self.after = copy.deepcopy(self.base)
        self.after["head"] = {
            "slot": "head", "item_id": 239652, "ilevel": 334,
            "options": {"crafted_stats": "32/36",
                        "embellishment": "arcanoweave_lining"}}
        self.after["chest"] = {
            "slot": "chest", "item_id": self.tier["chest"],
            "ilevel": 334, "options": {}}
        self.groups["head"] = "crafted"
        self.groups["chest"] = "tier"
        self.user = {
            "target": {"ilevel": 334, "final_T": None},
            "special_items": [],
            "embellishments": [{
                "slot": "head", "item_id": 239652,
                "options": {"crafted_stats": "32/36",
                            "embellishment": "arcanoweave_lining"}}],
            "oil_hands": []}
        self.cache = cache_mod.empty_cache()
        self.link = {
            "schema": "v098_v191_original_gear_tier_link_v1",
            "status": "ORIGINAL_GEAR_TIER_RAW_SHA_LINKED_PREVIEW_ONLY",
            "source_catalog_manifest_sha256": "b" * 64,
            "source_catalog_artifact_sha256": "c" * 64,
            "raw_source_sha256": {"gear": "d" * 64, "tier": "e" * 64}}
        o = vec()
        self.doc = {
            "status": "FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
            "environment_ready": True, "environment_installed": True,
            "game_build": "12.1.5.70783",
            "target_ilevel": 334, "manifest_sha256": "a" * 64,
            "source_catalog_manifest_sha256": "b" * 64,
            "source_catalog_artifact_sha256": "c" * 64,
            "official_G": 2850, "official_effective_G": 2850,
            "official_J": 92, "official_F": 165,
            "official_O": o, "official_B": 3107, "official_T": 3107,
            "v222_reconciled_budget": {
                "reference_G": 2850, "effective_G": 2850,
                "J": 92, "F": 165, "fixed_O": o,
                "fixed_E": vec(), "fixed_L": vec(),
                "base_B": 3107, "final_T": 3107}}
        self.add(self.base["head"], vec(crit_rating=120))
        self.add(self.base["chest"], vec(crit_rating=130))
        self.add(self.after["head"], vec(haste_rating=145))
        self.add(self.after["chest"], vec(mastery_rating=160))

    def add(self, row, rating):
        identity = bridge._bare(row, self.cache["season"])
        stat = {"secondary": rating, "primary_other": {},
                "weapon_if_native": {}}
        record = {
            "identity": identity, "static": stat,
            "static_digest": cache_mod.digest(stat),
            "source_kind": "NATIVE_JSON2_RESOLVED_VARIANT",
            "metadata": {"native_json_sha256": "f" * 64}}
        cache_mod.merge_native(self.cache, [record])

    def run_bridge(self, **kwargs):
        with mock.patch.object(installed,
                               "verify_fresh_installed_environment",
                               return_value=True) as verified:
            result = bridge.reconcile(
                baseline_rows=self.base, final_rows=self.after,
                final_groups=self.groups, user=self.user,
                class_tier_five=self.tier,
                baseline_slot_ids={k: v["item_id"]
                                   for k, v in self.base.items()},
                installed_document=self.doc,
                original_v191_link=self.link,
                native_cache=self.cache,
                expected_cache_season="midnight_s2", **kwargs)
        verified.assert_called_once_with(self.doc)
        return result

    def signed_joint(self):
        # Synthetic installed source, actual v212 aggregate arithmetic and
        # physical registration lookup. Only external seal verification is mocked.
        original=self.doc["v222_reconciled_budget"]
        original.update(reference_B=3107,game_build=self.doc["game_build"],
            target_ilevel=334,G_reference_excludes_selected_E=True,
            source_catalog_manifest_sha256=self.doc["source_catalog_manifest_sha256"],
            source_catalog_artifact_sha256=self.doc["source_catalog_artifact_sha256"])
        self.doc["published_verified_options"]=[
            {"enchant_id":90001,"slot":"head","ui_selectable":True,
             "verified_fixed_E":vec(haste_rating=30),"simc_token":"fixture_head",
             "chmv_budget_receipt_sha256":"a"*64},
            {"enchant_id":90002,"slot":"feet","ui_selectable":True,
             "verified_fixed_E":vec(),"simc_token":"fixture_feet",
             "chmv_budget_receipt_sha256":"b"*64}]
        self.user["selected_season_enchants"]={"head":90001,"feet":90002}
        selected=[]
        for slot,eid in self.user["selected_season_enchants"].items():
            self.after[slot]["options"]["enchant_id"]=str(eid)
            selected.append({"slot":slot,"item_id":self.after[slot]["item_id"],"enchant_id":eid})
        with mock.patch.object(installed,"verify_fresh_installed_environment",return_value=True):
            return installed.preview_installed_selected_enchants_budget(
                document=self.doc,selected=selected)

    def test_joint_signed_e_auto_manual_and_identity(self):
        baseline=self.run_bridge()
        signed=self.signed_joint()
        out=self.run_bridge(selected_enchant_budget=signed)
        self.assertEqual(out["fixed_E"],vec(haste_rating=30))
        self.assertEqual(out["base_B"],baseline["base_B"]+30)
        self.assertEqual(out["final_T"],3192)
        self.assertEqual(out["G_projected_reference_not_native_exact"],2905)
        self.assertEqual(out["effective_G_projected"],2935)
        self.assertEqual(out["fixed_L_in_G_once"],vec())
        self.assertNotEqual(out["selected_budget_identity_sha256"],
                            baseline["selected_budget_identity_sha256"])
        self.user["target"]["final_T"]=3200
        manual=self.run_bridge(selected_enchant_budget=signed)
        self.assertEqual(manual["final_T"],3200)
        self.assertEqual(manual["fixed_E"],vec(haste_rating=30))
        self.user["target"]["final_T"]=260
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"FIXED_MINIMA"):
            self.run_bridge(selected_enchant_budget=signed)

    def test_same_slot_special_L_and_signed_E_are_distinct_fixed_components(self):
        self.groups["head"]="special"
        self.after["head"]={"slot":"head","item_id":290111,"ilevel":334,
                            "options":{"gem_id":"240983"}}
        self.user["embellishments"]=[]
        self.user["special_items"]=[{"slot":"head","item_id":290111,"options":{}}]
        self.add(self.after["head"],vec(crit_rating=50,mastery_rating=75))
        baseline=self.run_bridge()
        signed=self.signed_joint()
        out=self.run_bridge(selected_enchant_budget=signed)
        self.assertEqual(out["fixed_L_in_G_once"],vec(crit_rating=50,mastery_rating=75))
        self.assertEqual(out["fixed_E"],vec(haste_rating=30))
        self.assertEqual(out["G_projected_reference_not_native_exact"],2885)
        self.assertEqual(out["base_B"],baseline["base_B"]+30)
        self.assertEqual(out["final_T"],3172)
        self.assertEqual(out["missing_exact_native_variants"],[])
        # Combined L+E floor, not just either alone.
        self.user["target"]["final_T"]=411
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"FIXED_MINIMA"):
            self.run_bridge(selected_enchant_budget=signed)
        self.user["target"]["final_T"]=412
        self.assertEqual(self.run_bridge(selected_enchant_budget=signed)["final_T"],412)

    def test_joint_signed_e_missing_mismatched_and_sum_rejected(self):
        signed=self.signed_joint()
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"PROVENANCE_REQUIRED"):
            self.run_bridge()
        self.after["head"]["options"]["enchant_id"]="99999"
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"FINAL_ITEM_DRIFT"):
            self.run_bridge(selected_enchant_budget=signed)
        self.after["head"]["options"]["enchant_id"]="90001"
        signed["fixed_E"]["haste_rating"]=31
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"SUM_DRIFT"):
            self.run_bridge(selected_enchant_budget=signed)

    def test_v1076_manual_T_needs_L_not_automatic_G_delta(self):
        complete=self.run_bridge()
        self.user["target"]["final_T"]=3500
        full=self.run_bridge()
        self.assertEqual(full["changed_slots_exact_static_delta"],55)
        self.assertEqual(full["G_projected_reference_not_native_exact"],2905)
        self.cache=cache_mod.empty_cache()
        manual=self.run_bridge()
        self.assertEqual(manual["status"],"B8_SELECTED_PHYSICAL_G_L_RECONCILED_NOT_ADMITTED")
        self.assertEqual((manual["base_B"],manual["final_T"]),(3500,3500))
        self.assertEqual(manual["missing_exact_native_variants"],[])
        self.assertIsNone(manual["changed_slots_exact_static_delta"])
        self.assertIsNone(manual["G_projected_reference_not_native_exact"])
        self.assertIsNone(manual["effective_G_projected"])
        self.assertEqual(manual["fixed_L_in_G_once"],vec())
        self.assertEqual(len(manual["changed_physical_slots"]),2)
        self.assertTrue(all(row["selected_static"] is None and row["previous_static"] is None
                            for row in manual["changed_physical_slots"]))
        # Auto still needs the same missing G variants.
        self.user["target"]["final_T"]=None
        self.assertEqual(len(self.run_bridge()["missing_exact_native_variants"]),4)
        self.assertEqual(complete["final_T"],3162)
        # A selected special's absent exact L still blocks manual mode,
        # even if the same item was already checked in the optional delta.
        self.groups["head"]="special"
        self.after["head"]={"slot":"head","item_id":290111,"ilevel":334,"options":{}}
        self.user["embellishments"]=[]
        self.user["special_items"]=[{"slot":"head","item_id":290111,"options":{}}]
        self.user["target"]["final_T"]=3500
        pending=self.run_bridge()
        self.assertEqual([r["item_id"] for r in pending["missing_exact_native_variants"]],[290111])
        self.add(self.after["head"],vec(haste_rating=175))
        ready=self.run_bridge()
        self.assertEqual(ready["fixed_L_in_G_once"],vec(haste_rating=175))
        self.assertEqual(ready["final_T"],3500)
        self.assertIsNone(ready["changed_slots_exact_static_delta"])
        self.user["target"]["final_T"]=431
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,"FIXED_MINIMA"):
            self.run_bridge()

    def test_crafted_head_chest_restore_rebases_G_without_L(self):
        out = self.run_bridge()
        self.assertEqual(out["status"],
                         "B8_SELECTED_PHYSICAL_G_L_RECONCILED_NOT_ADMITTED")
        self.assertEqual(out["four_tier_slots"],
                         ["chest", "hands", "legs", "shoulders"])
        self.assertEqual(out["changed_slots_exact_static_delta"], 55)
        self.assertEqual(out["G_projected_reference_not_native_exact"], 2905)
        self.assertEqual(out["base_B"], 3162)
        self.assertEqual(out["final_T"], 3162)
        self.assertEqual(out["fixed_L_in_G_once"], vec())
        self.assertFalse(out["runtime_native_authorized"])

    def test_special_L_is_fixed_inside_G_not_added_twice(self):
        self.groups["head"] = "special"
        self.after["head"] = {
            "slot": "head", "item_id": 290111, "ilevel": 334,
            "options": {"gem_id": "240983"}}
        self.user["embellishments"] = []
        self.user["special_items"] = [{
            "slot": "head", "item_id": 290111, "options": {}}]
        self.add(self.after["head"],
                 vec(crit_rating=50, mastery_rating=75))
        out = self.run_bridge()
        self.assertEqual(out["fixed_L_in_G_once"],
                         vec(crit_rating=50, mastery_rating=75))
        self.assertEqual(out["G_projected_reference_not_native_exact"],
                         2885)
        self.assertEqual(out["final_T"], 3142)

    def test_alternate_fifth_catalyst_delta_and_L_counted_once(self):
        # Original ordinary legs, chest tier; selecting catalyzed legs
        # moves ordinary allocation to hands. Exact redirected identity
        # owns L, not the origin or unmodified tier item.
        self.base["chest"]["item_id"]=self.tier["chest"]
        self.base["legs"]["item_id"]=290201
        self.after=copy.deepcopy(self.base)
        self.after["legs"]["item_id"]=self.tier["legs"]
        self.after["legs"]["options"]={"redirected_base_stats":"290201",
                                       "gem_id":"240983"}
        self.after["hands"]["item_id"]=290202
        self.groups={s:"tier" for s in ("head","shoulders","chest","legs")}
        self.user["embellishments"]=[]
        self.user["special_items"]=[{"slot":"legs","item_id":self.tier["legs"],
            "options":{"redirected_base_stats":"290201"}}]
        self.add(self.base["legs"],vec(crit_rating=120))
        self.add(self.base["hands"],vec(haste_rating=130))
        self.add(self.after["legs"],vec(crit_rating=70,mastery_rating=75))
        self.add(self.after["hands"],vec(versatility_rating=160))
        out=self.run_bridge()
        self.assertEqual([x["slot"] for x in out["changed_physical_slots"]],
                         ["hands","legs"])
        self.assertEqual(out["changed_slots_exact_static_delta"],55)
        self.assertEqual(out["G_projected_reference_not_native_exact"],2905)
        self.assertEqual(out["fixed_L_in_G_once"],
                         vec(crit_rating=70,mastery_rating=75))
        self.assertEqual(out["final_T"],3162)
        self.assertEqual(out["native_calls"],0)
        # v101 may automatically redirect an original physical selection
        # to the exact class tier item. Both paths must own the same final L.
        explicit = copy.deepcopy(self.user["special_items"][0])
        self.user["special_items"]=[{"slot":"legs","item_id":290201,
                                     "options":{}}]
        auto=self.run_bridge()
        self.assertEqual(auto["fixed_L_in_G_once"],out["fixed_L_in_G_once"])
        self.assertEqual(auto["final_T"],out["final_T"])
        self.assertEqual(auto["changed_slots_exact_static_delta"],55)
        # Wrong original ID is not a valid redirect, even with cached ratings.
        self.user["special_items"][0]["item_id"]=290203
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "B8_SELECTED_SPECIAL_PHYSICAL_PROFILE_DRIFT"):
            self.run_bridge()
        self.user["special_items"]=[explicit]
        self.user["special_items"][0]["options"]["redirected_base_stats"]="290203"
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "B8_SELECTED_SPECIAL_PHYSICAL_PROFILE_DRIFT"):
            self.run_bridge()
        self.user["special_items"]=[copy.deepcopy(explicit)]
        del self.user["special_items"][0]["options"]["redirected_base_stats"]
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "B8_SELECTED_SPECIAL_PHYSICAL_PROFILE_DRIFT"):
            self.run_bridge()
        self.user["special_items"]=[{"slot":"legs","item_id":290201,"options":{}}]
        self.user["target"]["final_T"]=3500
        self.assertEqual(self.run_bridge()["final_T"],3500)
        del self.cache["variants"][cache_mod.digest(
            bridge._bare(self.after["legs"],self.cache["season"]))]
        pending=self.run_bridge()
        self.assertEqual([r["slot"] for r in pending["missing_exact_native_variants"]],
                         ["legs"])
        self.assertNotIn("base_B",pending)

    def test_manual_T_wins_and_fixed_oil_is_not_reallocated(self):
        self.doc["official_O"] = vec(crit_rating=16, haste_rating=16)
        self.doc["official_T"] = 3139
        self.doc["v222_reconciled_budget"]["fixed_O"] = (
            self.doc["official_O"])
        self.doc["v222_reconciled_budget"]["final_T"] = 3139
        self.user["target"]["final_T"] = 3500
        out = self.run_bridge()
        self.assertEqual(out["base_B"], 3468)
        self.assertEqual(out["final_T"], 3500)
        self.assertEqual(sum(out["fixed_O"].values()), 32)

    def test_missing_selected_native_only_reports_exact_variant(self):
        identity = bridge._bare(self.after["head"], self.cache["season"])
        del self.cache["variants"][cache_mod.digest(identity)]
        out = self.run_bridge()
        self.assertEqual(out["status"],
                         "B8_EXACT_CHANGED_STATIC_VARIANTS_PENDING")
        self.assertEqual([x["item_id"] for x in
                          out["missing_exact_native_variants"]], [239652])
        self.assertNotIn("base_B", out)
        self.assertFalse(out["runtime_native_authorized"])

    def test_wrong_base_slot_identity_is_blocked(self):
        self.base["head"]["item_id"] = 111111
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "B8_V232_INSTALLED_G_BASELINE"):
            # Explicit source-owned baseline must not be inferred from
            # replaced mutable rows.
            with mock.patch.object(
                    installed, "verify_fresh_installed_environment",
                    return_value=True):
                bridge.reconcile(
                    baseline_rows=self.base, final_rows=self.after,
                    final_groups=self.groups, user=self.user,
                    class_tier_five=self.tier,
                    baseline_slot_ids={k: 260000 + i
                                       for i, k in enumerate(SLOTS)},
                    installed_document=self.doc,
                    original_v191_link=self.link,
                    native_cache=self.cache,
                    expected_cache_season="midnight_s2")

    def test_tier_or_source_drift_blocks(self):
        self.groups.pop("chest")
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "FOUR_TIER_DRIFT"):
            self.run_bridge()
        self.groups["chest"] = "tier"
        self.link["source_catalog_artifact_sha256"] = "0" * 64
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "ORIGINAL_SOURCE_IDENTITY_DRIFT"):
            self.run_bridge()

    def test_cache_identity_changes_when_selected_variant_changes(self):
        one = self.run_bridge()
        self.after["head"]["item_id"] = 239653
        self.user["embellishments"][0]["item_id"] = 239653
        self.add(self.after["head"], vec(haste_rating=146))
        two = self.run_bridge()
        self.assertNotEqual(one["selected_budget_identity_sha256"],
                            two["selected_budget_identity_sha256"])

    def test_unverified_cache_season_and_infeasible_manual_T_block(self):
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "CACHE_SEASON_NOT_SOURCE_BOUND"):
            with mock.patch.object(installed,
                                   "verify_fresh_installed_environment",
                                   return_value=True):
                bridge.reconcile(
                    baseline_rows=self.base, final_rows=self.after,
                    final_groups=self.groups, user=self.user,
                    class_tier_five=self.tier,
                    baseline_slot_ids={k: v["item_id"]
                                       for k, v in self.base.items()},
                    installed_document=self.doc,
                    original_v191_link=self.link,
                    native_cache=self.cache,
                    expected_cache_season="other_season")
        self.user["target"]["final_T"] = 50
        with self.assertRaisesRegex(bridge.SelectedBudgetBlocked,
                                    "FIXED_MINIMA_INFEASIBLE"):
            self.run_bridge()


    def test_scoped_environment_G_row_only_for_matching_installed_owner(self):
        baseline=self.run_bridge()
        key=cache_mod.digest(bridge._bare(self.base["head"],self.cache["season"]))
        row=self.cache["variants"][key]
        self.doc["simc_revision"]="1"*40
        self.doc["trusted_budget_component_source_identities"]={"G":{
            "source_sha256":"f"*64,"source_verification":"EXACT_NATIVE"}}
        scope={"game_build":self.doc["game_build"],"source_revision":self.doc["simc_revision"],
               "source_season":"simc_"+self.doc["game_build"].replace(".","_"),
               "source_sha256":"f"*64,"native_receipt_sha256":"a"*64,
               "profile_receipt_sha256":"b"*64}
        row["metadata"][cache_mod.ENVIRONMENT_G_SCOPE]=scope
        equal=self.run_bridge()
        self.assertEqual(equal["base_B"],baseline["base_B"])
        self.assertEqual(equal["final_T"],baseline["final_T"])
        self.assertEqual(equal["fixed_L_in_G_once"],baseline["fixed_L_in_G_once"])
        scope["game_build"]="12.2.0.99999"
        rejected=self.run_bridge()
        self.assertEqual(rejected["status"],"B8_EXACT_CHANGED_STATIC_VARIANTS_PENDING")
        self.assertEqual(len(rejected["missing_exact_native_variants"]),1)


if __name__ == "__main__":
    unittest.main()
