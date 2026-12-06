import copy
import json
import shutil
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from runner import v046_static_item_cache as item_cache
from runner import v062_static_budget_bridge as budget
from runner import v143_specialization_contracts as specs
from runner import v196_current_season_user_catalog as ui_catalog
from runner import v206_nonchmv_eagle_selection as eagle
from runner import v106_user_session_controller as sessions
from runner import v212_environment_manifest as p
from runner import v213_source_to_catalog as source_bridge
from runner import v216_environment_build_coordinator as environment_build
from runner import v218_v098_profile_stage_adapter as user_profile
from runner import v098_target_user_scenario_bootstrap as profile_bootstrap
from tests.test_v213_source_to_catalog import SourceToCatalogTests


class RegisteredDualRingSourceScopeTests(unittest.TestCase):
    """Only synthetic v212 option registration identity; no UI/Native approval."""

    def test_v212_accepts_exact_source_ring_family_not_guessed_user_hand(self):
        source={"enchant_id":7967,"token":"enchant_ring__eyes_of_the_eagle",
                "quality_rank":2,"slot_resolution_status":"SOURCE_MASK_RESOLVED",
                "slot_group":"finger1/finger2","item_class":4,
                "inventory_type_mask":1<<11,"item_subclass_mask":0}
        catalog={"catalog":{"enchants":{"items":[source]}},
                 "game_build":"12.1.5.70783",
                 "simc_revision":"a"*40,
                 "manifest_sha256":"b"*64}
        identity={"kind":"permanent_enchant","exact_id":7967,
                  "simc_token":source["token"],
                  "slot":"finger1/finger2",
                  "game_build":catalog["game_build"],
                  "simc_revision":catalog["simc_revision"],
                  "catalog_sha256":catalog["manifest_sha256"]}
        item={"enchant_id":7967,"simc_token":source["token"],
              "slot":"finger1/finger2",
              "highest_verified_quality_rank":2,
              "policy_A_source_relation_sha256":"c"*64,
              "quality_source_sha256":"d"*64,
              "exact_v220_identity":identity}
        prepared={"status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                  "verified_option_inputs_unpublished":[item],
                  "v220_exact_proof_eligible_count":1,
                  "quality_use_scope_pending_item_ids":[],
                  "other_proofs_pending_by_item_id":{},
                  "native_calls":0,"network_calls":0}
        self.assertEqual(
            p._validate_fresh_prepared_option_sources(prepared,catalog),1)
        # A single hand is not part of the source family; v098 must later
        # match the actual physical finger1/finger2 selected item.
        for altered in (
            {"slot":"finger1"},
            {"simc_token":"enchant_ring__other"},
            {"highest_verified_quality_rank":1},
            {"exact_v220_identity":{**identity,"exact_id":999999}}):
            with self.subTest(change=altered),self.assertRaises(
                    p.EnvironmentBlocked):
                p._validate_fresh_prepared_option_sources(
                    {**prepared,"verified_option_inputs_unpublished":[
                        {**item,**altered}]},catalog)
        with self.assertRaisesRegex(
                p.EnvironmentBlocked,"SOURCE_SLOT_UNRESOLVED"):
            p._validate_fresh_prepared_option_sources(
                prepared,{"**":None,
                          **catalog,
                          "catalog":{"enchants":{"items":[
                              {**source,"inventory_type_mask":1<<8}]}}})


    def test_v601_installed_weapon_family_keeps_actual_hand_unresolved(self):
        """Only original v213 class/mask permits a future Policy A option row."""
        source={"enchant_id":8088,"token":"enchant_weapon__example",
                "quality_rank":3,"slot_resolution_status":
                "WEAPON_SUBCLASS_PENDING_EXACT_HAND_APPLICABILITY",
                "slot_group":"WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED",
                "item_class":2,"inventory_type_mask":0,
                "item_subclass_mask":1<<7}
        catalog={"catalog":{"enchants":{"items":[source]}},
                 "game_build":"12.1.5.70783",
                 "simc_revision":"a"*40,"manifest_sha256":"b"*64}
        identity={"kind":"permanent_enchant","exact_id":8088,
                  "simc_token":source["token"],
                  "slot":source["slot_group"],
                  "game_build":catalog["game_build"],
                  "simc_revision":catalog["simc_revision"],
                  "catalog_sha256":catalog["manifest_sha256"]}
        row={"enchant_id":8088,"simc_token":source["token"],
             "slot":source["slot_group"],
             "highest_verified_quality_rank":3,
             "policy_A_source_relation_sha256":"c"*64,
             "quality_source_sha256":"d"*64,
             "exact_v220_identity":identity}
        prepared={"status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                  "verified_option_inputs_unpublished":[row],
                  "v220_exact_proof_eligible_count":1,
                  "quality_use_scope_pending_item_ids":[],
                  "other_proofs_pending_by_item_id":{},
                  "native_calls":0,"network_calls":0}
        self.assertEqual(
            p._validate_fresh_prepared_option_sources(prepared,catalog),1)
        for altered in (
                {"item_subclass_mask":0},
                {"item_class":4},
                {"inventory_type_mask":1<<11},
                {"slot_group":"main_hand"},
                {"slot_resolution_status":"SOURCE_MASK_RESOLVED"},
                {"token":"enchant_weapon__other"}):
            with self.subTest(altered=altered),self.assertRaises(
                    p.EnvironmentBlocked):
                p._validate_fresh_prepared_option_sources(
                    prepared,{**catalog,"catalog":{"enchants":{
                        "items":[{**source,**altered}]}}})
        for changed in ({"slot":"main_hand"},
                        {"exact_v220_identity":{**identity,"slot":"main_hand"}},
                        {"highest_verified_quality_rank":1}):
            with self.subTest(changed=changed),self.assertRaises(
                    p.EnvironmentBlocked):
                p._validate_fresh_prepared_option_sources(
                    {**prepared,"verified_option_inputs_unpublished":[
                        {**row,**changed}]},catalog)

    def test_v594_exact_chmv_receipt_E_optional_and_never_inferred(self):
        """Same v212 row accepts E only from original trusted receipt shape."""
        source={"enchant_id":8025,
                "token":"enchant_ring__silvermoons_alacrity",
                "quality_rank":2,"slot_resolution_status":"SOURCE_MASK_RESOLVED",
                "slot_group":"finger1/finger2","item_class":4,
                "inventory_type_mask":1<<11,"item_subclass_mask":0}
        catalog={"catalog":{"enchants":{"items":[source]}},
                 "game_build":"12.1.5.70783",
                 "simc_revision":"a"*40,"manifest_sha256":"b"*64}
        item={"enchant_id":8025,"simc_token":source["token"],
              "slot":"finger1/finger2","highest_verified_quality_rank":2,
              "policy_A_source_relation_sha256":"c"*64,
              "quality_source_sha256":"d"*64,
              "exact_v220_identity":{
                  "kind":"permanent_enchant","exact_id":8025,
                  "simc_token":source["token"],"slot":"finger1/finger2",
                  "game_build":catalog["game_build"],
                  "simc_revision":catalog["simc_revision"],
                  "catalog_sha256":catalog["manifest_sha256"]}}
        document={"status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                  "v220_exact_proof_eligible_count":1,
                  "quality_use_scope_pending_item_ids":[],
                  "other_proofs_pending_by_item_id":{},
                  "native_calls":0,"network_calls":0}
        def check(row):
            return p._validate_fresh_prepared_option_sources({
                **document,"verified_option_inputs_unpublished":[row]},
                catalog)
        # Existing historical installed rows lacking E remain valid but
        # MUST NOT imply a zero vector or a runnable SimC option.
        self.assertEqual(check(item),1)
        E={"crit_rating":0,"haste_rating":30,
           "mastery_rating":0,"versatility_rating":0}
        owner={**item,"verified_fixed_E":E,
               "chmv_budget_receipt_sha256":"e"*64}
        self.assertEqual(check(owner),1)
        # The zero vector is accepted only if explicitly trusted by the
        # same CHMV owner, never inferred from a missing DBC/stat row.
        zero={**owner,"verified_fixed_E":dict.fromkeys(E,0)}
        self.assertEqual(check(zero),1)
        for bad in (
            {**owner,"verified_fixed_E":{"haste_rating":30}},
            {**owner,"verified_fixed_E":{**E,"haste_rating":-1}},
            {**owner,"verified_fixed_E":{**E,"haste_rating":True}},
            {**owner,"verified_fixed_E":{**E,"haste_rating":100001}},
            {**owner,"chmv_budget_receipt_sha256":"not-sha"},
            {k:v for k,v in owner.items()
             if k!="chmv_budget_receipt_sha256"},
            {**item,"chmv_budget_receipt_sha256":"e"*64},
        ):
            with self.subTest(bad=bad),self.assertRaises(
                    p.EnvironmentBlocked):
                check(bad)


class SelectedPermanentEnchantE0BudgetTests(unittest.TestCase):
    """Synthetic signed-v212 boundary, not an actual user SimC effect test."""

    def installed(self,enchants):
        zero=dict.fromkeys(("crit_rating","haste_rating",
                            "mastery_rating","versatility_rating"),0)
        old={"status":"ARITHMETIC_RECONCILED_SOURCE_AUTHENTICATION_EXTERNAL",
             "reference_G":2850,"effective_G":2850,
             "J":92,"F":165,"fixed_O":dict(zero),
             "fixed_L":dict(zero),"fixed_E":dict(zero),
             "G_reference_excludes_selected_E":True,
             "reference_B":3107,"base_B":3107,"final_T":3107,
             "game_build":"12.1.5.70783","target_ilevel":334,
             "source_catalog_manifest_sha256":"a"*64,
             "source_catalog_artifact_sha256":"b"*64}
        return {
            "status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
            "environment_ready":True,"environment_installed":True,
            "manifest_sha256":"c"*64,
            "game_build":old["game_build"],"target_ilevel":334,
            "source_catalog_manifest_sha256":"a"*64,
            "source_catalog_artifact_sha256":"b"*64,
            "official_G":2850,"official_effective_G":2850,
            "official_J":92,"official_F":165,
            "official_O":dict(zero),"official_B":3107,
            "official_T":3107,"v222_reconciled_budget":old,
            "published_verified_options":enchants,
        }

    def test_signed_source_E0_keeps_B_T_but_distinguishes_cache_identity(self):
        E0=dict.fromkeys(("crit_rating","haste_rating",
                          "mastery_rating","versatility_rating"),0)
        rows=[{"enchant_id":7967,
               "simc_token":"enchant_ring__eyes_of_the_eagle",
               "slot":"finger1/finger2","ui_selectable":True,
               "verified_fixed_E":E0,
               "chmv_budget_receipt_sha256":"d"*64}]
        doc=self.installed(rows)
        with mock.patch.object(p,"verify_fresh_installed_environment",
                               return_value=True) as verified:
            first=p.preview_installed_selected_enchant_budget(
                document=doc,slot="finger1",item_id=268266,
                enchant_id=7967)
            second=p.preview_installed_selected_enchant_budget(
                document=doc,slot="finger2",item_id=268268,
                enchant_id=7967)
            manual=p.preview_installed_selected_enchant_budget(
                document=doc,slot="finger1",item_id=268266,
                enchant_id=7967,manual_final_T=3300)
            self.assertEqual(verified.call_count,3)
        self.assertEqual((first["base_B"],first["final_T"]),(3107,3107))
        self.assertEqual((manual["base_B"],manual["final_T"]),(3300,3300))
        self.assertEqual(first["fixed_E"],E0)
        self.assertTrue(first["fixed_E_zero_is_valid"])
        self.assertFalse(first["runtime_selectable"])
        self.assertTrue(first["user_physical_item_and_simc_profile_binding_pending"])
        self.assertNotEqual(first["selected_identity_sha256"],
                            second["selected_identity_sha256"])
        self.assertNotEqual(first["selected_identity_sha256"],
                            manual["selected_identity_sha256"])
        self.assertEqual((first["native_calls"],first["network_calls"]),(0,0))

    def test_v626_signed_weapon_family_requires_per_hand_physical_mask_later(self):
        """v212 recognizes a hand, but v216 still owns subclass applicability."""
        E0={stat:0 for stat in ("crit_rating","haste_rating",
                                "mastery_rating","versatility_rating")}
        option={"enchant_id":89990,"simc_token":"enchant_weapon__example",
                "slot":"WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED",
                "ui_selectable":True,"verified_fixed_E":E0,
                "chmv_budget_receipt_sha256":"d"*64}
        doc=self.installed([option])
        with mock.patch.object(p,"verify_fresh_installed_environment",
                               return_value=True):
            for slot,item in (("main_hand",260001),("off_hand",260002)):
                proof=p.preview_installed_selected_enchant_budget(
                    document=doc,slot=slot,item_id=item,enchant_id=89990)
                self.assertTrue(proof["fixed_E_zero_is_valid"])
                self.assertFalse(proof["runtime_selectable"])
                self.assertTrue(proof["user_physical_item_and_simc_profile_binding_pending"])
                self.assertEqual(proof["selected_identity"]["selected_slot"],slot)
            with self.assertRaisesRegex(p.EnvironmentBlocked,
                                       "USER_SLOT_OUTSIDE_ORIGINAL_MASK"):
                p.preview_installed_selected_enchant_budget(
                    document=doc,slot="head",item_id=260001,enchant_id=89990)

    def test_positive_static_E_added_once_auto_manual_T_keeps_authority(self):
        zero=dict.fromkeys(("crit_rating","haste_rating",
                            "mastery_rating","versatility_rating"),0)
        E={**zero,"haste_rating":30}
        option={"enchant_id":8025,"simc_token":"enchant_ring__silvermoons_alacrity",
                "slot":"finger1/finger2","ui_selectable":True,
                "verified_fixed_E":E,
                "chmv_budget_receipt_sha256":"d"*64}
        doc=self.installed([option])
        with mock.patch.object(p,"verify_fresh_installed_environment",
                               return_value=True):
            auto=p.preview_installed_selected_enchant_budget(
                document=doc,slot="finger1",item_id=268266,
                enchant_id=8025)
            manual=p.preview_installed_selected_enchant_budget(
                document=doc,slot="finger1",item_id=268266,
                enchant_id=8025,manual_final_T=3500)
            self.assertEqual((auto["base_B"],auto["final_T"]),(3137,3137))
            self.assertEqual((manual["base_B"],manual["final_T"]),(3500,3500))
            self.assertFalse(auto["fixed_E_zero_is_valid"])
            for altered,expected in (
                ({"slot":"feet"},"USER_SLOT_OUTSIDE_ORIGINAL_MASK"),
                ({"item_id":0},"FINAL_SLOT_ITEM_ID_REQUIRED"),
                ({"enchant_id":99999},"EXACT_INSTALLED_REGISTRATION_REQUIRED")):
                with self.subTest(altered=altered),self.assertRaisesRegex(
                        p.EnvironmentBlocked,expected):
                    p.preview_installed_selected_enchant_budget(
                        document=doc,
                        **{**{"slot":"finger1","item_id":268266,
                              "enchant_id":8025},**altered})
            missing=self.installed([{k:v for k,v in option.items() if
                                     k not in ("verified_fixed_E",
                                               "chmv_budget_receipt_sha256")}])
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"STATIC_E_NOT_ESTABLISHED"):
                p.preview_installed_selected_enchant_budget(
                    document=missing,slot="finger1",item_id=268266,
                    enchant_id=8025)
            unknown=self.installed([option])
            unknown["v222_reconciled_budget"]={
                **unknown["v222_reconciled_budget"],
                "G_reference_excludes_selected_E":False}
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"G_OWNERSHIP_UNKNOWN"):
                p.preview_installed_selected_enchant_budget(
                    document=unknown,slot="finger1",item_id=268266,
                    enchant_id=8025)
            # Historical E0-only signed installs omitted this ownership
            # field even though their source evidence supplied it. They
            # remain readable but cannot silently promote E+ from a
            # missing/guessed owner. A fresh signed v222 projection is
            # required; no new numeric owner or Native algorithm.
            old_install=self.installed([option])
            del old_install["v222_reconciled_budget"][
                "G_reference_excludes_selected_E"]
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"G_OWNERSHIP_UNKNOWN"):
                p.preview_installed_selected_enchant_budget(
                    document=old_install,slot="finger1",item_id=268266,
                    enchant_id=8025)
            # The multi-slot helper checks every per-item signed owner
            # first, so this tampering is rejected at the original
            # G-ownership boundary before the aggregate check.
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"G_OWNERSHIP_UNKNOWN"):
                p.preview_installed_selected_enchants_budget(
                    document=unknown,selected=[{
                        "slot":"finger1","item_id":268266,
                        "enchant_id":8025}])


    def test_v634_multi_signed_E_aggregate_auto_manual_and_no_duplicate_slot(self):
        zero=dict.fromkeys(("crit_rating","haste_rating",
                            "mastery_rating","versatility_rating"),0)
        signed=[
            {"enchant_id":8025,
             "slot":"finger1/finger2","simc_token":"enchant_ring__haste",
             "ui_selectable":True,
             "verified_fixed_E":{**zero,"haste_rating":29},
             "chmv_budget_receipt_sha256":"d"*64},
            {"enchant_id":7997,
             "slot":"finger1/finger2","simc_token":"enchant_ring__crit",
             "ui_selectable":True,
             "verified_fixed_E":{**zero,"crit_rating":29},
             "chmv_budget_receipt_sha256":"e"*64},
            {"enchant_id":7957,
             "slot":"chest","simc_token":"enchant_chest__example",
             "ui_selectable":True,"verified_fixed_E":dict(zero),
             "chmv_budget_receipt_sha256":"f"*64}]
        doc=self.installed(signed)
        chosen=[{"slot":"finger2","item_id":268268,"enchant_id":7997},
                {"slot":"chest","item_id":260011,"enchant_id":7957},
                {"slot":"finger1","item_id":268266,"enchant_id":8025}]
        with mock.patch.object(p,"verify_fresh_installed_environment",
                               return_value=True) as verify, \
             mock.patch.object(p.season_budget,"retarget_verified_install",
                 wraps=p.season_budget.retarget_verified_install) as retarget:
            auto=p.preview_installed_selected_enchants_budget(
                document=doc,selected=chosen)
            verify.assert_called_once_with(doc)
            retarget.assert_called_once_with(document=doc,manual_final_T=None)
            # Preserve identical individual proof content and canonical
            # identity relative to the independent single-slot path.
            for row,proof in zip(sorted(chosen,key=lambda r:r["slot"]),
                                 auto["selected_proofs"]):
                self.assertEqual(proof,p.preview_installed_selected_enchant_budget(
                    document=doc,**row))
            manual=p.preview_installed_selected_enchants_budget(
                document=doc,selected=chosen,manual_final_T=3500)
            again=p.preview_installed_selected_enchants_budget(
                document=doc,selected=list(reversed(chosen)))
        self.assertEqual(auto["fixed_E"],
                         {**zero,"haste_rating":29,"crit_rating":29})
        self.assertEqual((auto["base_B"],auto["final_T"]),(3165,3165))
        self.assertEqual((manual["base_B"],manual["final_T"]),(3500,3500))
        self.assertEqual(auto["selected_identity_sha256"],
                         again["selected_identity_sha256"])
        self.assertNotEqual(auto["selected_identity_sha256"],
                            manual["selected_identity_sha256"])
        self.assertEqual((auto["native_calls"],auto["network_calls"]),(0,0))
        self.assertFalse(auto["runtime_selectable"])
        with mock.patch.object(p,"verify_fresh_installed_environment",
                               return_value=True):
            with self.assertRaisesRegex(p.EnvironmentBlocked,
                                        "ONE_PER_PHYSICAL_SLOT"):
                p.preview_installed_selected_enchants_budget(
                    document=doc,selected=chosen+[chosen[0]])
            with self.assertRaisesRegex(p.EnvironmentBlocked,
                                        "SUM_EXCEEDS_FREE_G"):
                p.preview_installed_selected_enchants_budget(
                    document=doc,selected=chosen,manual_final_T=300)


class FreshEnvironmentSourceStageTests(unittest.TestCase):
    """Only season source staging; no user v098, Native or installed READY."""

    def test_fresh_stage_manifest_reuses_original_source_and_never_promotes(self):
        from tests.test_v240_v211_v213_fresh_catalog_handoff import (
            SameFreshCatalogChain)
        from runner import v217_stage_execution_engine as stages
        from runner import v211_enchant_source_effect_classification as classifier
        from tests.test_v239_v211_fresh_season_dynamic_classifier import (
            fixture_source,put_sources)
        fixture=SameFreshCatalogChain()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            season,classification=fixture.inputs(root)
            # Exercise v212 with an actual source-compatible prepared item,
            # rather than an arbitrary option that only has a matching SHA.
            _,generated=fixture_source()
            row=season["enchants"]["current_season"][
                "highest_rank_candidates"][0]
            row["simc_token"]="enchant_boots__new_haste"
            row["inventory_type_mask"]=1<<8
            row["inventory_type_options"]=[8]
            generated["permanent_enchant.inc"]=(
                generated["permanent_enchant.inc"].replace(
                    "enchant_ring__new_haste","enchant_boots__new_haste"
                ).replace("0x800","0x100"))
            refreshed=put_sources(root,generated)
            classification=classifier.compile_fresh_season(
                season,root,refreshed)
            catalog=source_bridge.compile_catalog(
                season,"a"*64,classification,"b"*64)
            artifact_sha=p.sha(p.canonical(catalog).encode("utf8"))
            preflight={
                "schema":"v216_new_season_source_preflight_v1",
                "status":"FRESH_SOURCE_CANDIDATES_VALID_GJFO_PENDING_NOT_INSTALLED",
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "source_artifact_sha256":artifact_sha,
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "environment_ready":False,"approved_new_choices":0,
                "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
                "requires":["G/J/F/O_VERIFIED_SOURCE_RECEIPTS"],
            }
            preflight["preflight_sha256"]=p.sha(p.canonical(preflight).encode("utf8"))
            compilation={
                "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                "simc_revision":catalog["simc_revision"],
                "preflight_sha256":preflight["preflight_sha256"],
                "environment_ready":False,
                **{key:{"status":"REUSED_VERIFIED","receipt_sha256":(str(i)*64)}
                   for i,key in enumerate(
                       ("v191_stage","v211_stage","v213_stage"),1)},
            }
            result=p.compile_fresh_source_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                preflight=preflight,compilation=compilation,target_ilevel=334)
            self.assertTrue(p.verify_fresh_source_environment(result))
            self.assertEqual(result["official_G"],None)
            self.assertEqual(result["status"],
                "FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED")
            self.assertFalse(result["dps_optimization_required"])
            self.assertFalse(result["environment_ready"])
            self.assertEqual(result["original_v217_stage_receipts"]["v191_stage"],
                             "1"*64)
            self.assertIsNone(result["numeric_budget_preview_unadmitted"])
            same=p.compile_fresh_source_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                preflight=preflight,compilation=compilation,target_ilevel=334)
            self.assertEqual(same,result)
            # An internally prepared Policy A choice is carried by the SAME
            # versioned v212 source envelope, but it is never installed.
            prepared={
                "schema":"v196_fresh_verified_option_install_inputs_v1",
                "status":"EXACT_OPTIONS_PREPARED_FOR_VERSIONED_INSTALL",
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "verified_option_inputs_unpublished":[{
                    "enchant_id":91001,
                    "simc_token":"enchant_boots__new_haste",
                    "slot":"feet","highest_verified_quality_rank":2,
                    "policy_A_source_relation_sha256":"a"*64,
                    "quality_source_sha256":"b"*64,
                    "exact_v220_identity":{"kind":"permanent_enchant",
                        "exact_id":91001,
                        "simc_token":"enchant_boots__new_haste",
                        "slot":"feet",
                        "game_build":catalog["game_build"],
                        "simc_revision":catalog["simc_revision"],
                        "catalog_sha256":catalog["manifest_sha256"]}}],
                "v220_exact_proof_eligible_count":1,
                "quality_use_scope_pending_item_ids":[],
                "other_proofs_pending_by_item_id":{},
                "selection_mutated":False,"ui_selectable":False,
                "environment_ready":False,"environment_installed":False,
                "options_published":False,
                "native_calls":0,"network_calls":0}
            prepared["prepared_options_sha256"]=p.sha(
                p.canonical(prepared).encode("utf8"))
            staged_pre={**preflight,
                "optional_policy_A_evidence_unadmitted":{
                    "prepared_verified_options_unpublished":prepared}}
            staged_pre.pop("preflight_sha256",None)
            staged_pre["preflight_sha256"]=p.sha(
                p.canonical(staged_pre).encode("utf8"))
            staged_comp={**compilation,
                "preflight_sha256":staged_pre["preflight_sha256"]}
            with_candidate=p.compile_fresh_source_environment(
                source_catalog=catalog,
                source_artifact_sha256=artifact_sha,
                preflight=staged_pre,compilation=staged_comp,
                target_ilevel=334)
            self.assertEqual(
                with_candidate[
                  "versioned_policy_A_prepared_options_unpublished"],
                prepared)
            self.assertNotEqual(with_candidate["manifest_sha256"],
                                result["manifest_sha256"])
            self.assertTrue(p.verify_fresh_source_environment(with_candidate))
            self.assertFalse(with_candidate["options_published"])
            self.assertFalse(with_candidate["environment_installed"])
            self.assertFalse(with_candidate["environment_ready"])
            # A new digest for a changed v196 row does not make it a real
            # current-v213 source choice or grant a true installer identity.
            def rehash(value):
                body={k:v for k,v in value.items()
                      if k!="prepared_options_sha256"}
                return {**body,"prepared_options_sha256":p.sha(
                    p.canonical(body).encode("utf8"))}
            ready_row=prepared["verified_option_inputs_unpublished"][0]
            for name,forged in (
                ("token",{**ready_row,"simc_token":"enchant_boots__wrong"}),
                ("slot",{**ready_row,"slot":"head"}),
                ("rank",{**ready_row,"highest_verified_quality_rank":0}),
                ("exact_id",{**ready_row,"exact_v220_identity":{
                    **ready_row["exact_v220_identity"],"exact_id":91002}}),
            ):
                with self.subTest(name=name),self.assertRaisesRegex(
                    p.EnvironmentBlocked,"PREPARED_SOURCE_IDENTITY_DRIFT"):
                    fake=rehash({**prepared,
                        "verified_option_inputs_unpublished":[forged]})
                    updated={**staged_pre,
                        "optional_policy_A_evidence_unadmitted":{
                            "prepared_verified_options_unpublished":fake}}
                    updated.pop("preflight_sha256",None)
                    updated["preflight_sha256"]=p.sha(
                        p.canonical(updated).encode("utf8"))
                    p.compile_fresh_source_environment(
                        source_catalog=catalog,source_artifact_sha256=artifact_sha,
                        preflight=updated,
                        compilation={**compilation,
                            "preflight_sha256":updated["preflight_sha256"]},
                        target_ilevel=334)
            for name,broken in (
                ("duplicate",{**prepared,
                    "verified_option_inputs_unpublished":[ready_row,ready_row],
                    "v220_exact_proof_eligible_count":2}),
                ("invalid_count",{**prepared,
                    "v220_exact_proof_eligible_count":2}),
            ):
                with self.subTest(name=name),self.assertRaisesRegex(
                    p.EnvironmentBlocked,
                    "PREPARED_(DUPLICATE_OR_PENDING_CONFLICT|POLICY_A_COUNTS_DRIFT)"):
                    fake=rehash(broken)
                    updated={**staged_pre,
                        "optional_policy_A_evidence_unadmitted":{
                            "prepared_verified_options_unpublished":fake}}
                    updated.pop("preflight_sha256",None)
                    updated["preflight_sha256"]=p.sha(
                        p.canonical(updated).encode("utf8"))
                    p.compile_fresh_source_environment(
                        source_catalog=catalog,source_artifact_sha256=artifact_sha,
                        preflight=updated,compilation={**compilation,
                            "preflight_sha256":updated["preflight_sha256"]},
                        target_ilevel=334)
            forged_prepared={**prepared,"prepared_options_sha256":"f"*64}
            forged_pre={**staged_pre,
                "optional_policy_A_evidence_unadmitted":{
                    "prepared_verified_options_unpublished":forged_prepared}}
            forged_pre.pop("preflight_sha256")
            forged_pre["preflight_sha256"]=p.sha(
                p.canonical(forged_pre).encode("utf8"))
            with self.assertRaisesRegex(p.EnvironmentBlocked,
                    "POLICY_A_PREPARED_DIGEST_INVALID"):
                p.compile_fresh_source_environment(
                    source_catalog=catalog,
                    source_artifact_sha256=artifact_sha,
                    preflight=forged_pre,
                    compilation={**compilation,
                        "preflight_sha256":forged_pre["preflight_sha256"]},
                    target_ilevel=334)
            # The existing v216->v222 source-only numbers and exact source
            # receipt identities are preserved, NEVER promoted to official.
            calc={
                "schema":"v222_season_gjfo_budget_contract_v1",
                "status":"NUMERIC_PREVIEW_UNADMITTED_NO_SOURCE_AUTHENTICATION",
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "target_ilevel":334,
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "source_catalog_artifact_sha256":artifact_sha,
                "numeric_preview_only":True,"environment_ready":False,
                "source_authentication_performed_here":False,
                "reference_G":2800,"J":140,"F":170,
                "fixed_O":{"crit_rating":15,"haste_rating":17,
                           "mastery_rating":0,"versatility_rating":0},
                "base_B":3110,"final_T":3142,
                "manual_final_T_authoritative":False,
            }
            identities={
                "G_native_json2_sha256":"1"*64,
                "J_physical_layout_rating_sha256":"2"*64,
                "F_selected_item_native_sha256":"3"*64,
                "O_selected_hands_native_mask_sha256":"4"*64,
            }
            numeric={
                "schema":"v216_zero_history_selected_v222_numeric_preview_v1",
                "status":"SELECTED_GJFO_V222_ARITHMETIC_PREVIEW_UNADMITTED",
                "numeric_preview_only":True,"environment_ready":False,
                "selected_physical_items":{
                    "flask_item_id":11001,
                    "oil_item_ids_by_hand":{"main_hand":11002}},
                "numeric_receipt_identities":identities,
                "calculation":calc,
            }
            with_numbers=p.compile_fresh_source_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                preflight=preflight,compilation=compilation,target_ilevel=334,
                selected_numeric=numeric)
            budget_preview=with_numbers["numeric_budget_preview_unadmitted"]
            self.assertEqual(budget_preview["reference_G_unadmitted"],2800)
            self.assertEqual(budget_preview["J_unadmitted"],140)
            self.assertEqual(budget_preview["F_unadmitted"],170)
            self.assertEqual(budget_preview["base_B_unadmitted"],3110)
            self.assertEqual(budget_preview["final_T_unadmitted"],3142)
            self.assertEqual(budget_preview["exact_source_receipt_identities_unadmitted"],
                             identities)
            self.assertEqual(budget_preview["physical_item_selection_unadmitted"],
                             numeric["selected_physical_items"])
            self.assertFalse(with_numbers["environment_ready"])
            self.assertFalse(with_numbers["environment_installed"])
            self.assertIsNone(with_numbers["official_G"])
            self.assertNotEqual(with_numbers["manifest_sha256"],
                                result["manifest_sha256"])
            self.assertTrue(p.verify_fresh_source_environment(with_numbers))
            reference_ids={key:value for key,value in identities.items()
                           if key!="G_native_json2_sha256"}
            reference_ids["G_same_season_reference_source_sha256"]=(
                identities["G_native_json2_sha256"])
            reference=p.compile_fresh_source_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                preflight=preflight,compilation=compilation,target_ilevel=334,
                selected_numeric={**numeric,
                    "numeric_receipt_identities":reference_ids,
                    "oil_zero_is_preview_assumption_only":True})
            self.assertFalse(reference["environment_ready"])
            self.assertFalse(reference["environment_installed"])
            self.assertEqual(reference["numeric_budget_preview_unadmitted"][
                "exact_source_receipt_identities_unadmitted"],reference_ids)
            self.assertTrue(p.verify_fresh_source_environment(reference))
            self.assertNotEqual(
                reference["manifest_sha256"],with_numbers["manifest_sha256"])
            for invalid in (
                {**identities,**reference_ids},
                {key:value for key,value in identities.items()
                 if key!="G_native_json2_sha256"},
                {**reference_ids,"G_same_season_reference_source_sha256":
                 "not_a_sha"},
            ):
                with self.subTest(invalid=invalid),self.assertRaisesRegex(
                        p.EnvironmentBlocked,"RECEIPT_IDENTITIES_REQUIRED"):
                    p.compile_fresh_source_environment(
                        source_catalog=catalog,
                        source_artifact_sha256=artifact_sha,
                        preflight=preflight,compilation=compilation,
                        target_ilevel=334,
                        selected_numeric={**numeric,
                            "numeric_receipt_identities":invalid})
            # Different exact item/Native proof -> new environment unit.
            new_ids=dict(identities,F_selected_item_native_sha256="5"*64)
            changed=p.compile_fresh_source_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                preflight=preflight,compilation=compilation,target_ilevel=334,
                selected_numeric={**numeric,"numeric_receipt_identities":new_ids})
            self.assertNotEqual(changed["manifest_sha256"],
                                with_numbers["manifest_sha256"])
            for modified,reason in (
                ({**numeric,"numeric_receipt_identities":{}},
                 "RECEIPT_IDENTITIES_REQUIRED"),
                ({**numeric,"calculation":{**calc,"base_B":3000}},
                 "ORIGINAL_V222_ARITHMETIC_REQUIRED"),
                ({**numeric,"selected_physical_items":{
                    "flask_item_id":11001,"oil_item_ids_by_hand":{}}},
                 "PHYSICAL_F_O_SELECTION_REQUIRED"),
            ):
                with self.subTest(reason=reason):
                    with self.assertRaisesRegex(p.EnvironmentBlocked,reason):
                        p.compile_fresh_source_environment(
                            source_catalog=catalog,
                            source_artifact_sha256=artifact_sha,
                            preflight=preflight,compilation=compilation,
                            target_ilevel=334,selected_numeric=modified)
            # v216 writes one environment unit without a user v098/DPS session.
            catalog_file=root/"fresh_v213.json"
            catalog_file.write_bytes(p.canonical(catalog).encode("utf8"))
            wired={**compilation,"stage_root":str(root),
                   "source_catalog_path":str(catalog_file)}
            actual=environment_build._stage_source_environment_only(
                compilation=wired,preflight=preflight,target_ilevel=334)
            reused=environment_build._stage_source_environment_only(
                compilation=wired,preflight=preflight,target_ilevel=334)
            self.assertEqual(actual["stage_status"],"EXECUTED_AND_SEALED")
            self.assertEqual(reused["stage_status"],"REUSED_VERIFIED")
            self.assertEqual(actual["manifest_sha256"],result["manifest_sha256"])
            self.assertFalse(actual["environment_installed"])
            self.assertFalse(actual["dps_optimization_required"])
            staged=json.loads(Path(actual["stage_output_path"]).read_text("utf8"))
            self.assertEqual(staged,result)
            Path(actual["stage_output_path"]).write_text("{}\n",encoding="utf8")
            # Top-level runner import owns this exact exception class;
            # runner.v217 is a second Python module identity in this suite.
            with self.assertRaisesRegex(
                    environment_build.stage_engine.StageExecutionBlocked,
                    "STAGE_OUTPUT_HASH_MISMATCH"):
                environment_build._stage_source_environment_only(
                    compilation=wired,preflight=preflight,target_ilevel=334)
            # Original stage receipt mechanism remains the only writer.
            docpath=root/"environment.json"
            def write():docpath.write_text(p.canonical(result)+"\n",encoding="utf8")
            params={"root":root,"stage_id":"fresh-v212-test",
                    "stage_version":"1","inputs":{"sha":result["manifest_sha256"]},
                    "outputs":{"env":"environment.json"}}
            first=stages.execute_stage(**params,execute=write)
            second=stages.execute_stage(**params,execute=lambda: self.fail("repeated"))
            self.assertEqual(first["status"],"EXECUTED_AND_SEALED")
            self.assertEqual(second["status"],"REUSED_VERIFIED")
            wrong=dict(result,environment_ready=True)
            with self.assertRaisesRegex(p.EnvironmentBlocked,"CANNOT_PROMOTE"):
                p.verify_fresh_source_environment(wrong)
            bad=dict(preflight,J=138)
            bad["preflight_sha256"]=p.sha(p.canonical(
                {k:v for k,v in bad.items() if k!="preflight_sha256"}
            ).encode("utf8"))
            bad_compilation={**compilation,"preflight_sha256":bad["preflight_sha256"]}
            with self.assertRaisesRegex(p.EnvironmentBlocked,"ORIGINAL_PREFLIGHT"):
                p.compile_fresh_source_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    preflight=bad,compilation=bad_compilation,target_ilevel=334)
            with self.assertRaisesRegex(p.EnvironmentBlocked,"ORIGINAL_PREFLIGHT"):
                p.compile_fresh_source_environment(
                    source_catalog=catalog,source_artifact_sha256="f"*64,
                    preflight=preflight,compilation=compilation,target_ilevel=334)


    def test_fresh_install_uses_original_v222_v196_and_v217_not_preview(self):
        from runner import v217_stage_execution_engine as stages
        from runner import v222_season_budget_contract as gjfo
        from tests.test_v240_v211_v213_fresh_catalog_handoff import (
            SameFreshCatalogChain)
        fixture=SameFreshCatalogChain()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            season,classification=fixture.inputs(root)
            catalog=source_bridge.compile_catalog(
                season,"a"*64,classification,"b"*64)
            artifact_sha=p.sha(p.canonical(catalog).encode("utf8"))
            stage_root=root/"_fresh_season_sources"/("wago_"+catalog["game_build"])
            stage_root.mkdir(parents=True)
            source_path=stage_root/"fresh_source"/"v213_candidate_catalog.json"
            source_path.parent.mkdir(parents=True)
            source_path.write_bytes(p.canonical(catalog).encode("utf8"))
            preflight={
                "schema":"v216_new_season_source_preflight_v1",
                "status":"FRESH_SOURCE_CANDIDATES_VALID_GJFO_PENDING_NOT_INSTALLED",
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "source_artifact_sha256":artifact_sha,
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "environment_ready":False,"approved_new_choices":0,
                "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
                "requires":["G/J/F/O_VERIFIED_SOURCE_RECEIPTS"],
            }
            preflight["preflight_sha256"]=p.sha(
                p.canonical(preflight).encode("utf8"))
            compilation={
                "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                "simc_revision":catalog["simc_revision"],
                "preflight_sha256":preflight["preflight_sha256"],
                "environment_ready":False,
                "stage_root":str(stage_root),
                "source_catalog_path":str(source_path),
                **{key:{"status":"REUSED_VERIFIED",
                         "receipt_sha256":str(i)*64}
                   for i,key in enumerate((
                       "v191_stage","v211_stage","v213_stage"),1)},
            }
            staged=environment_build._stage_source_environment_only(
                compilation=compilation,preflight=preflight,
                target_ilevel=334)
            staged_data=json.loads(Path(staged["stage_output_path"]).read_text())
            self.assertTrue(p.verify_fresh_source_environment(staged_data))
            self.assertFalse(staged_data["environment_ready"])
            def component(value,kind):
                return {"rating":value,
                        "game_build":catalog["game_build"],
                        "source_catalog_manifest_sha256":
                            catalog["manifest_sha256"],
                        "source_sha256":kind*64,
                        "source_verification":"VALID_SAME_SEASON_SOURCE"}
            none=gjfo.explicit_no_oil_component(
                game_build=catalog["game_build"],
                source_catalog_manifest_sha256=catalog["manifest_sha256"],
                selected_oil_item_ids_by_hand={})
            zeros={stat:0 for stat in gjfo.STATS}
            trusted_budget={
                "schema":gjfo.SCHEMA,
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "source_catalog_artifact_sha256":artifact_sha,
                "target_ilevel":334,
                "components":{
                    "G":component(2800,"4"),
                    "J":component(140,"5"),
                    "F":component(170,"6"),
                    "O":none},
                "fixed_L":zeros,"fixed_E":zeros,
                "G_reference_excludes_selected_E":True,
            }
            # v338: all four numeric components are mandatory to
            # proclaim READY; optional Policy-A evidence remains separate.
            # Exercise the original v222→v212 barrier, not a mock outcome.
            for missing in ("G","J","F","O"):
                with self.subTest(missing_required_component=missing):
                    reduced={key:value for key,value in
                             trusted_budget["components"].items()
                             if key!=missing}
                    with self.assertRaisesRegex(
                            p.EnvironmentBlocked,
                            "FRESH_INSTALL_OFFICIAL_GJFO_RECONCILIATION_BLOCKED"):
                        p.compile_fresh_installed_environment(
                            source_catalog=catalog,
                            source_artifact_sha256=artifact_sha,
                            staged_source_environment=staged_data,
                            trusted_budget_evidence={
                                **trusted_budget,"components":reduced},
                            source_ui=ui_catalog.public_options(source_path),
                            trusted_policy_A_receipts_by_id={},
                            target_ilevel=334)
            self.assertFalse(list((stage_root/"fresh_source").glob(
                "v212_installed_*.json")))
            published=p.compile_fresh_installed_environment(
                source_catalog=catalog,
                source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=trusted_budget,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},
                target_ilevel=334)
            self.assertTrue(p.verify_fresh_installed_environment(published))
            self.assertEqual(published["official_G"],2800)
            self.assertNotIn("official_G_reference_track",published)
            self.assertNotIn("installed_embellishments_pending",published)
            emb_pending=p.compile_fresh_installed_environment(
                source_catalog=catalog,
                source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=trusted_budget,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},
                target_ilevel=334,embellishment_source_checked=True)
            self.assertTrue(p.verify_fresh_installed_environment(emb_pending))
            self.assertTrue(emb_pending["installed_embellishments_pending"])
            self.assertNotIn("installed_embellishments",emb_pending)
            self.assertEqual(emb_pending["official_T"],published["official_T"])
            self.assertTrue(emb_pending["environment_ready"])
            self.assertNotEqual(emb_pending["manifest_sha256"],published["manifest_sha256"])
            # One NEW zero-base install seals its source-owned optional
            # choices alongside original G/J/F/O; legacy manifest bytes,
            # BASE readiness and fixed accounting stay unchanged.
            optional_source={
                "game_build":catalog["game_build"],
                "simc_revision":catalog["simc_revision"],
                "source_receipt_sha256":"9"*64,
                "rows":[{
                    "kind":"food","physical_item_id":246801,
                    "simc_input_token":"example_food_3",
                    "crafting_quality":3,
                    "effect_identity":"simc:food_a:spell:100",
                    "use_condition_identity":"wago_on_use_0",
                    "name_enUS":"Example Food"}]}
            with_optional=p.compile_fresh_installed_environment(
                source_catalog=catalog,
                source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=trusted_budget,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},
                target_ilevel=334,
                source_optional_consumables=optional_source)
            self.assertTrue(p.verify_fresh_installed_environment(
                with_optional))
            self.assertEqual(
                (with_optional["official_G"],with_optional["official_J"],
                 with_optional["official_F"],with_optional["official_O"],
                 with_optional["official_B"],with_optional["official_T"]),
                (published["official_G"],published["official_J"],
                 published["official_F"],published["official_O"],
                 published["official_B"],published["official_T"]))
            self.assertNotEqual(with_optional["manifest_sha256"],
                                published["manifest_sha256"])
            self.assertEqual(with_optional["installed_optional_consumables"][
                "categories"]["food"]["options"][0]["simc_token"],
                "example_food_3")
            # The exact same *compiled, verified* v212 document must supply
            # the food choice to the user-input consumer and to the actual
            # v098 season-settings builder. This is synthetic source evidence,
            # not an observed SimC item acceptance / complete DPS execution.
            approved=user_profile.current_season_approved_optional_choices(
                with_optional)
            self.assertEqual(approved["food"],
                             ["source_default","example_food_3"])
            self.assertEqual(approved["potion"],["source_default"])
            controls=sessions.standard_controls(("mage","frost"))
            controls["consumable_choices"]={
                **controls["consumable_choices"],
                "food":"example_food_3"}
            user=sessions.user_scenario(controls)
            selected=user_profile._verified_fresh_season_consumables(
                user,installed_environment=with_optional)
            self.assertEqual(selected,{"food":"example_food_3",
                                       "potion":"disabled",
                                       "augmentation":"disabled"})
            gem_ids=[241901,241902,241903,241904]
            original_compilation={
                "physical_gem_layout_unadmitted":{
                    "schema":"v271_user_socket_gem_layout_stage_v1",
                    "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                    "ordinary_gem_ids":gem_ids,
                    "special_gem_id":240983,
                    "special_slot":"head",
                    "socket_counts":{"head":1,"neck":1,"chest":1,
                                     "finger1":1,"finger2":1}},
                "physical_gem_J_arithmetic_unadmitted":{
                    "status":"PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED",
                    "physical_gem_item_ids":gem_ids,
                    "J_candidate_unadmitted":with_optional["official_J"]}}
            stat_vector={stat:0 for stat in gjfo.STATS}
            stat_vector["haste_rating"]=with_optional["official_F"]
            numeric_inputs={
                "v216_numeric_preview":{"calculation":{
                    "game_build":with_optional["game_build"],
                    "target_ilevel":with_optional["target_ilevel"],
                    "J":with_optional["official_J"],
                    "F":with_optional["official_F"]}},
                "flask":{"simc_input_token":"fixture_flask_3",
                         "static_CHMV_vector":stat_vector}}
            v098_settings=profile_bootstrap._season_settings_from_v216(
                compilation=original_compilation,
                numeric_inputs=numeric_inputs,controls=selected,
                need=profile_bootstrap.need)
            self.assertEqual(v098_settings["missing"],[])
            self.assertEqual(v098_settings["settings"][
                "default_consumables"]["food"],"example_food_3")
            self.assertEqual(v098_settings["settings"][
                "default_consumables"]["potion"],"disabled")
            self.assertEqual(v098_settings["settings"][
                "default_consumables"]["augmentation"],"disabled")
            # Consume the SAME derived v098 season settings using the
            # existing v139 SimC profile formatter. The replaceable gear
            # fixture is synthetic and separate from the installed-season
            # identity: this asserts assignment serialization, NOT a genuine
            # same-build physical SimC profile or Native acceptance.
            season_fixture=copy.deepcopy(profile_bootstrap.pure.catalog())
            season_fixture["default_consumables"]=copy.deepcopy(
                v098_settings["settings"]["default_consumables"])
            season_fixture["simc_item_db_source"]="local"
            season_fixture["character_level"]=None
            player={"class":"mage","spec":"frost","race":"human",
                    "talents":"CAAAABBB11122"}
            trinkets=[
                {"slot":"trinket1","item_id":270175,"options":{}},
                {"slot":"trinket2","item_id":270173,"options":{}}]
            selected_simc,selected_meta,_,_=(
                profile_bootstrap.pure.compose(
                    player,trinkets,season=season_fixture))
            self.assertIn(chr(10)+"food=example_food_3"+chr(10),selected_simc)
            self.assertIn(chr(10)+"potion=disabled"+chr(10),selected_simc)
            self.assertIn(chr(10)+"augmentation=disabled"+chr(10),selected_simc)
            self.assertEqual(selected_simc.count(chr(10)+"food="),1)
            self.assertEqual(selected_meta["status"],"STAGED_NOT_USER_READY")
            self.assertEqual(selected_meta["native_calls"],0)
            base_fixture=copy.deepcopy(season_fixture)
            base_fixture["default_consumables"]["food"]="disabled"
            base_simc,base_meta,_,_=(profile_bootstrap.pure.compose(
                player,trinkets,season=base_fixture))
            self.assertEqual(base_meta["native_calls"],0)
            self.assertEqual(
                selected_simc.replace("food=example_food_3",
                                      "food=disabled"),
                base_simc,
                "Only the explicitly selected SimC consumable should change")
            wrong=copy.deepcopy(user)
            wrong["consumable_choices"]["food"]="not_installed_3"
            with self.assertRaisesRegex(
                    Exception,"FRESH_SEASON_OPTIONAL_CONSUMABLE_NOT_INSTALLED"):
                user_profile._verified_fresh_season_consumables(
                    wrong,installed_environment=with_optional)
            self.assertEqual(with_optional["official_B"],published["official_B"])
            self.assertEqual(with_optional["official_T"],published["official_T"])
            # Fury's extra off-hand 2H G must be its OWN original v277
            # source-owned component. No new Native, old install unchanged.
            measured=gjfo.standardize_representative_G(
                observed_G_total=2998,target_ilevel=334,
                source_observation_sha256="4"*64)
            fury_G={**trusted_budget["components"]["G"],
                    "rating":measured["standardized_G"],
                    "source_verification":"EXACT_NATIVE",
                    "standardization":measured,
                    "reference_G_track":"fury_dual_2h",
                    "reference_G_profile_receipt_sha256":"f"*64}
            fury_budget={**trusted_budget,"components":{
                **trusted_budget["components"],"G":fury_G}}
            fury=p.compile_fresh_installed_environment(
                source_catalog=catalog,
                source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=fury_budget,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},target_ilevel=334)
            self.assertTrue(p.verify_fresh_installed_environment(fury))
            self.assertEqual(fury["official_G"],3000)
            self.assertEqual(fury["official_B"],3310)
            self.assertEqual(fury["official_G_reference_track"],
                             "fury_dual_2h")
            self.assertEqual(fury["official_G_profile_receipt_sha256"],"f"*64)
            self.assertNotEqual(fury["manifest_sha256"],published["manifest_sha256"])
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"FRESH_INSTALL_FURY_G_SOURCE_TRACK_INVALID"):
                p.compile_fresh_installed_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    staged_source_environment=staged_data,
                    trusted_budget_evidence={**fury_budget,"components":{
                        **fury_budget["components"],"G":{
                            **fury_G,"reference_G_profile_receipt_sha256":"bad"}}},
                    source_ui=ui_catalog.public_options(source_path),
                    trusted_policy_A_receipts_by_id={},target_ilevel=334)
            self.assertEqual(published["official_J"],140)
            self.assertEqual(published["official_F"],170)
            self.assertIsNone(published["official_F_physical_source"])
            # Synthetic already-authenticated owner metadata; no new Native.
            physical_F={**trusted_budget["components"]["F"],
                        "source_verification":"EXACT_NATIVE",
                        "selected_flask_item_id":501,
                        "simc_input_token":"flask_of_audited_haste_3",
                        "crafting_quality":3,
                        "static_CHMV_vector":{
                            "crit_rating":0,"haste_rating":170,
                            "mastery_rating":0,"versatility_rating":0},
                        "native_pair_receipt_sha256":["a"*64,"b"*64]}
            with_F={**trusted_budget,"components":{
                **trusted_budget["components"],"F":physical_F}}
            published_F=p.compile_fresh_installed_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=with_F,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},target_ilevel=334)
            self.assertTrue(p.verify_fresh_installed_environment(published_F))
            self.assertEqual(published_F["official_B"],3110)
            self.assertEqual(published_F["official_F"],170)
            self.assertEqual(published_F["official_F_physical_source"][
                "physical_item_id"],501)
            self.assertEqual(published_F["official_F_physical_source"][
                "v278_native_pair_receipt_sha256"],["a"*64,"b"*64])
            self.assertNotEqual(published_F["manifest_sha256"],
                                published["manifest_sha256"])
            corrupted={**published_F,
                       "official_F_physical_source":{
                           **published_F["official_F_physical_source"],
                           "F_rating":171}}
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,
                    "FRESH_INSTALL_READY_OR_BUDGET_CONTRACT_DRIFT"):
                p.verify_fresh_installed_environment(corrupted)
            wrong_F={**physical_F,
                     "static_CHMV_vector":{
                         **physical_F["static_CHMV_vector"],
                         "haste_rating":171}}
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,
                    "FRESH_INSTALL_EXACT_F_ORIGINAL_V216_SOURCE_DRIFT"):
                p.compile_fresh_installed_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    staged_source_environment=staged_data,
                    trusted_budget_evidence={**with_F,"components":{
                        **with_F["components"],"F":wrong_F}},
                    source_ui=ui_catalog.public_options(source_path),
                    trusted_policy_A_receipts_by_id={},target_ilevel=334)
            self.assertEqual(published["official_O"],zeros)
            self.assertEqual(published["official_B"],3110)
            self.assertEqual(published["official_T"],3110)
            self.assertTrue(published["environment_installed"])
            self.assertTrue(published["options_published"])
            self.assertEqual(published["published_verified_options"],[])
            self.assertTrue(published["optional_other_proof_pending_by_id"])
            first=environment_build._install_verified_fresh_environment_only(
                compilation=compilation,staged=staged,
                trusted_budget_evidence=trusted_budget,
                target_ilevel=334,trusted_policy_A_receipts_by_id={})
            self.assertTrue(first["environment_ready"])
            self.assertEqual(first["stage_status"],"EXECUTED_AND_SEALED")
            self.assertTrue(Path(first["stage_output_path"]).is_file())
            saved=json.loads(Path(first["stage_output_path"]).read_text())
            self.assertEqual(saved,published)
            second=environment_build._install_verified_fresh_environment_only(
                compilation=compilation,staged=staged,
                trusted_budget_evidence=trusted_budget,
                target_ilevel=334,trusted_policy_A_receipts_by_id={})
            self.assertEqual(second["stage_status"],"REUSED_VERIFIED")
            self.assertEqual(second["manifest_sha256"],first["manifest_sha256"])
            reused=environment_build.find_verified_installed_season_environment(
                root,334,expected_game_build=catalog["game_build"])
            self.assertIsNotNone(reused)
            self.assertEqual(reused["installed_manifest_sha256"],
                             first["manifest_sha256"])
            self.assertEqual(reused["status"],
                             "VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED")
            self.assertEqual(reused["G"],2800)
            self.assertEqual(reused["B"],3110)
            self.assertEqual(reused["network_calls"],0)
            self.assertFalse(reused["active_season_reverified_in_this_lookup"])
            self.assertIsNone(
                environment_build.find_verified_installed_season_environment(
                    root,335,expected_game_build=catalog["game_build"]))
            manual=p.compile_fresh_installed_environment(
                source_catalog=catalog,source_artifact_sha256=artifact_sha,
                staged_source_environment=staged_data,
                trusted_budget_evidence=trusted_budget,
                source_ui=ui_catalog.public_options(source_path),
                trusted_policy_A_receipts_by_id={},
                target_ilevel=334,manual_final_T=3333)
            self.assertEqual(manual["official_B"],3333)
            self.assertEqual(manual["official_T"],3333)
            self.assertTrue(manual["manual_final_T_authoritative"])
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"OFFICIAL_GJFO_RECONCILIATION_BLOCKED"):
                p.compile_fresh_installed_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    staged_source_environment=staged_data,
                    trusted_budget_evidence={**trusted_budget,
                        "components":{**trusted_budget["components"],
                            "J":{**trusted_budget["components"]["J"],
                                 "source_verification":
                                     "UNADMITTED_NUMERIC_OBSERVATION"}}},
                    source_ui=ui_catalog.public_options(source_path),
                    trusted_policy_A_receipts_by_id={},
                    target_ilevel=334)
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"STAGE_CANNOT_PROMOTE"):
                p.compile_fresh_installed_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    staged_source_environment={**staged_data,
                        "environment_ready":True},
                    trusted_budget_evidence=trusted_budget,
                    source_ui=ui_catalog.public_options(source_path),
                    trusted_policy_A_receipts_by_id={},
                    target_ilevel=334)
            with self.assertRaisesRegex(
                    p.EnvironmentBlocked,"SEASON_IDENTITY_MISMATCH"):
                p.compile_fresh_installed_environment(
                    source_catalog=catalog,source_artifact_sha256=artifact_sha,
                    staged_source_environment=staged_data,
                    trusted_budget_evidence=trusted_budget,
                    source_ui=ui_catalog.public_options(source_path),
                    trusted_policy_A_receipts_by_id={},
                    target_ilevel=335)
            # Legacy installed-profile compatibility: actual v212 install,
            # v217 original snapshot and optional metadata extension. Source
            # locator content is synthetic here; its physical file seals
            # are independently checked by v216 before selected preparation.
            from runner import v113_local_web_api as web
            job=web.LocalJobs(root)
            original_runtime={"normal_build_entry":True,
                "zero_history_build":{"environment_ready":True},
                "source_compilation":{**compilation,
                    "verified_environment_install":first}}
            job._verified_fresh_profile_result=original_runtime
            old=job.persist_verified_fresh_profile()
            self.assertEqual(old["status"],"EXECUTED_AND_SEALED")
            key=first["manifest_sha256"]
            docs=source_path.parent
            legacy=docs/("v113_profile_"+key[:20]+".json")
            old_bytes=legacy.read_bytes()
            reference={"owner":{"component":{"game_build":catalog["game_build"]},
                         "source_catalog_artifact_sha256":artifact_sha},
                       "revision":catalog["simc_revision"],"catalog_path":str(source_path)}
            request={"class":"mage","spec":"frost","target_ilevel":334}
            self.assertIsNone(web._verified_common_preparation_sources(root,reference,request))
            context={"schema":"v216_common_preparation_source_references_v1",
                     "game_build":catalog["game_build"],"simc_revision":catalog["simc_revision"],
                     "catalog_artifact_sha256":artifact_sha,"sources":{"fixture":True}}
            job._verified_fresh_profile_result={**original_runtime,
                                               "common_preparation_sources":context}
            upgraded=job.persist_verified_fresh_profile()
            self.assertEqual(upgraded["status"],"REUSED_VERIFIED")
            self.assertTrue(upgraded["common_preparation_metadata_extension_saved"])
            self.assertEqual(legacy.read_bytes(),old_bytes)
            extension=docs/("v113_common_sources_"+key[:20]+".json")
            extension_bytes=extension.read_bytes()
            self.assertEqual(web._verified_common_preparation_sources(root,reference,request),context)
            self.assertIsNone(web._verified_common_preparation_sources(root,reference,{**request,"target_ilevel":335}))
            self.assertIsNone(web._verified_common_preparation_sources(root,reference,{**request,"class":"warrior","spec":"fury"}))
            self.assertIsNone(web._verified_common_preparation_sources(root,{**reference,"revision":"wrong"},request))
            extension.write_bytes(extension_bytes+b" ")
            self.assertIsNone(web._verified_common_preparation_sources(root,reference,request))
            self.assertEqual(legacy.read_bytes(),old_bytes)
            self.assertIsNotNone(environment_build.find_verified_installed_season_environment(
                root,334,expected_game_build=catalog["game_build"]))
            extension.write_bytes(extension_bytes)
            # Neither a tampered installed file nor a modified source catalog
            # is a trusted READY candidate without the original v217 receipt.
            installed_file=Path(first["stage_output_path"])
            original_bytes=installed_file.read_bytes()
            installed_file.write_bytes(b'{"environment_ready":true}\\n')
            self.assertIsNone(
                environment_build.find_verified_installed_season_environment(
                    root,334,expected_game_build=catalog["game_build"]))
            installed_file.write_bytes(original_bytes)
            self.assertIsNotNone(
                environment_build.find_verified_installed_season_environment(
                    root,334,expected_game_build=catalog["game_build"]))
            original_source=source_path.read_bytes()
            source_path.write_bytes(b'{}\\n')
            self.assertIsNone(
                environment_build.find_verified_installed_season_environment(
                    root,334,expected_game_build=catalog["game_build"]))
            source_path.write_bytes(original_source)



class EnvironmentManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_builder = SourceToCatalogTests()
        cls.source_builder.setUpClass()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        season, classification = self.source_builder.build_inputs()
        self.source_catalog = source_bridge.compile_catalog(
            season, "a" * 64, classification, "b" * 64)
        self.source_path = self.root / "v213_source_to_catalog.json"
        self.source_path.write_text(
            json.dumps(self.source_catalog, ensure_ascii=False,
                       sort_keys=True, indent=2) + "\n", encoding="utf8")
        self.source_catalog_sha = p.sha(self.source_path.read_bytes())
        self.ui = ui_catalog.public_options(self.source_path)
        self.ui_sha = p.sha(p.canonical(self.ui).encode("utf8"))
        self.binary = self.root / "simc_not_executed.bin"
        self.binary.write_bytes(b"SIMC_TEST_BINARY_NEVER_EXECUTED")
        self.target = self.root / "target"
        self.target.mkdir()
        self.selected = {
            "schema": eagle.SCHEMA,
            "choice": dict(eagle.CHOICE),
            "effect_family": "crit_effectiveness",
            "static_CHMV_E": dict(eagle.E_ZERO),
            "budget_policy":
                "NON_CHMV_NO_CHANGE_TO_REFERENCE_B_OR_FINAL_T",
            "native_static_scope":
                "ONE_WINDOWS_PALADIN334_STATIC_E_ZERO_NOT_ALL_DPS",
            "mechanics_owner": "SimC",
        }
        target_manifest = {
            "profile_simc": "profile.simc",
            "scenario_json": "scenario.json",
            "fillers_json": "fillers.json",
            "native_binary": str(self.binary),
            "native_revision": self.source_catalog["simc_revision"],
            "native_limit": 6,
            "weapon_layout": "one_hand_frill",
            "oil_hands": ["main_hand"],
            "flask_F": 165,
            "seed_targets_B": [
                {"crit_rating": 700, "haste_rating": 800,
                 "mastery_rating": 900, "versatility_rating": 750},
                {"crit_rating": 900, "haste_rating": 700,
                 "mastery_rating": 800, "versatility_rating": 750},
            ],
            "static_cache_json": None,
        }
        (self.target / "manifest.json").write_text(
            json.dumps(target_manifest), encoding="utf8")
        (self.target / "profile.simc").write_text(
            "spec=retribution\n"
            "finger1=selected_ring,id=240111,ilevel=334,enchant_id=7967\n",
            encoding="utf8")
        (self.target / "scenario.json").write_text(
            json.dumps({"equipment": {"special": []},
                        "character": {"class": "paladin",
                                      "spec": "retribution"},
                        "target": {"ilevel": 334}}),
            encoding="utf8")
        (self.target / "fillers.json").write_text("[]\n", encoding="utf8")
        self.bootstrap = {
            "schema": p.V098,
            "native_calls": 0,
            "status": "READY_INTERNAL_MANIFEST_ZERO_NATIVE",
            "current_season_product": True,
            "all_specs_ready": False,
            "supported_archetypes_now": 24,
            "template_archetype": "paladin/retribution",
            "target_ilevel": 334,
            "generated_manifest": str(self.target / "manifest.json"),
            "plan": {
                "class": "paladin", "spec": "retribution",
                "base_B": 3150, "final_T": 3182, "item_slots": 15,
                "fixed_O": {"crit_rating": 16, "haste_rating": 16,
                            "mastery_rating": 0, "versatility_rating": 0},
                "budget_source": "REFERENCE_B_PLUS_FIXED_O",
                "scenario_digest": "c" * 64,
                "source_profile_sha256": "d" * 64,
            },
            "selected_nonchmv_enchant": self.selected,
        }
        v191_hashes=self.source_catalog["source_provenance"]["v191"]["sha256_by_input"]
        self.bootstrap["profile_supplier_coverage"]={
            "schema":"v215_profile_supplier_coverage_v1",
            "status":"CURRENT_SEASON_PLAN_SUPPLIERS_26_OF_26",
            "supported_specializations":sorted(p.specs.CONTRACTS),
            "contract_count":26,"legacy_source_backed_count":24,
            "source_independent_count":2,"user_input_default_count":26,
            "starter_default_count":26,"season_catalog_count":26,
            "current_season_profile_supplier_count":26,
            "selected_specialization":"paladin/retribution",
            "selected_specialization_plan_supplier":True,
            "season_build":self.source_catalog["game_build"],
            "source_input_sha256":{k:v191_hashes[k]
                                   for k in ("gear","tier","budget")},
            "supplier_code_sha256":{
                "contracts":"c"*64,"profile_composer":"d"*64,
                "user_session":"e"*64,"season_stage":"f"*64},
            "all_specs_ready":False,
            "adaptive_native_evidence_complete":False,
            "native_calls":0,"network_calls":0,
        }

    def compile(self, receipt=None, previous=None):
        return p.compile_manifest(
            self.source_catalog, self.source_catalog_sha,
            self.ui, self.ui_sha, self.bootstrap, self.target, receipt,
            previous_environment_manifest=previous)

    def make_windows_package_manifest(self):
        package_root=self.root/"SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA"
        data=package_root/"data"
        data.mkdir(parents=True,exist_ok=True)
        source_path=data/"current_season_source_to_catalog.json"
        raw=self.source_path.read_bytes()
        source_path.write_bytes(raw)
        source_meta={
            "path":"data/current_season_source_to_catalog.json",
            "schema":self.source_catalog["schema"],
            "game_build":self.source_catalog["game_build"],
            "simc_revision":self.source_catalog["simc_revision"],
            "artifact_sha256":p.sha(raw),
            "manifest_sha256":self.source_catalog["manifest_sha256"],
            "native_calls":0,"network_calls":0,
            "automatic_ui_promotion":False,
        }
        package={
            "schema":p.WINDOWS_PACKAGE_SCHEMA,
            "archive_root":package_root.name,
            "files":[{"path":source_meta["path"],"size":len(raw),
                      "sha256":p.sha(raw)}],
            "file_count":1,
            "source_catalog":source_meta,
        }
        package_path=package_root/"V181_PACKAGE_MANIFEST.json"
        package_path.write_text(json.dumps(package,sort_keys=True,
            ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        return source_path,package_path

    def add_selected_special(self):
        row={"slot":"back","item_id":159288,"ilevel":334,"options":{}}
        scenario={
            "equipment":{"special":[row]},
            "character":{"class":"paladin","spec":"retribution"},
            "target":{"ilevel":334},
        }
        (self.target/"scenario.json").write_text(
            json.dumps(scenario),encoding="utf8")
        cache_path=self.root/"selected-static-cache.json"
        cache=item_cache.empty_cache()
        identity=budget.exact_identity(budget.undecorated_special(row))
        static={
            "secondary":{"crit_rating":0,"haste_rating":175,
                         "mastery_rating":0,"versatility_rating":0},
            "primary_other":{"strength":0,"agility":0,"intellect":0,
                             "stragiint":0,"stamina":0,"armor":0},
            "weapon_if_native":{},
        }
        record={
            "identity":identity,"static":static,
            "static_digest":item_cache.digest(static),
            "source_kind":"NATIVE_JSON2_RESOLVED_VARIANT",
            "item_name_observed":"Test Special",
            "observed_slot":"back","modifiers_present":False,
            "bare_item_stats_independently_attested":False,
            "metadata":{
                "native_revision":self.source_catalog["simc_revision"][:10],
                "native_json_sha256":"d"*64,
                "artifact":"V208_USER_LOCAL_EXACT_STATIC_L",
                "item_db_source":"test-fixture",
            },
            "not_user_selection":True,
            "dynamic_effect_values_cached":False,
            "eligible_for_gear_sum_only_in_exact_same_variant":True,
        }
        cache["variants"][item_cache.digest(identity)]=record
        item_cache.write_atomic(cache_path,cache)
        target_manifest=json.loads(
            (self.target/"manifest.json").read_text("utf8"))
        target_manifest["static_cache_json"]=str(cache_path)
        (self.target/"manifest.json").write_text(
            json.dumps(target_manifest),encoding="utf8")
        return row,cache_path,record

    def make_v208_receipt(self,row,cache_path,record):
        selected_identity=budget.exact_identity(row)
        bare_identity=budget.exact_identity(budget.undecorated_special(row))
        raw=cache_path.read_bytes()
        payload={
            "schema":"v208_selected_special_start_receipt_v1",
            "status":"VERIFIED",
            "source_catalog":{
                "schema":self.source_catalog["schema"],
                "artifact_sha256":self.source_catalog_sha,
                "manifest_sha256":self.source_catalog["manifest_sha256"],
                "game_build":self.source_catalog["game_build"],
                "simc_revision":self.source_catalog["simc_revision"],
            },
            "simc":{
                "revision":self.source_catalog["simc_revision"],
                "binary_sha256":p.sha(self.binary.read_bytes()),
            },
            "static_cache":{
                "basename":cache_path.name,"size_bytes":len(raw),
                "sha256":p.sha(raw),
            },
            "selected_special_count":1,
            "selected_specials":[{
                "selected_identity":selected_identity,
                "selected_identity_sha256":item_cache.digest(selected_identity),
                "bare_identity":bare_identity,
                "bare_identity_sha256":item_cache.digest(bare_identity),
                "cache_status":"HIT",
                "source_kind":"NATIVE_JSON2_RESOLVED_VARIANT",
                "static_digest":record["static_digest"],
                "measured_L":record["static"]["secondary"],
                "native_json2":{
                    "sha256":"d"*64,
                    "revision":self.source_catalog["simc_revision"][:10],
                    "source":"V208_USER_LOCAL_EXACT_STATIC_L",
                },
            }],
            "cache_summary":{"hits":1,"misses":0,
                             "native_calls_this_start":0},
            "native_calls_this_start":0,
            "native_json2_sha256s":["d"*64],
        }
        payload["receipt_sha256"]=p.sha(p.canonical(payload).encode("utf8"))
        return payload

    def test_v213_real_source_contract_and_exact_7967_approval(self):
        result = self.compile()
        self.assertTrue(source_bridge.verify_catalog(self.source_catalog))
        self.assertEqual(result["schema"], p.SCHEMA)
        self.assertEqual(result["status"], "READY_WITH_LIMITATIONS")
        self.assertEqual(result["native_calls"], 0)
        self.assertEqual(result["network_calls"], 0)
        self.assertEqual(result["source_catalog"]["artifact_sha256"],
                         self.source_catalog_sha)
        self.assertEqual(result["source_catalog"]["manifest_sha256"],
                         self.source_catalog["manifest_sha256"])
        self.assertEqual(result["approved_ui_catalog"]["selectable_enchant_ids"],
                         [7967])
        self.assertEqual(result["approved_ui_catalog"]["developer_only_enchant_ids"],
                         [8025])
        self.assertEqual(result["selected_nonchmv_enchant"]["selected_id"], 7967)
        self.assertEqual(result["selected_nonchmv_enchant"]["budget_increment"], 0)
        self.assertEqual(result["target_profile"]["base_B"], 3150)
        self.assertEqual(result["target_profile"]["final_T"], 3182)
        self.assertIn("ALL_26_ADAPTIVE_PROFILE_NATIVE_ACCEPTANCE",
                      result["unresolved_dependencies"])
        self.assertEqual(
            result["product_scope"]["profile_supplier_coverage"]
                ["current_season_profile_supplier_count"],26)
        self.assertEqual(result["v208_start_receipt"]["status"],
                         "NOT_REQUIRED_NO_SELECTED_SPECIAL")
        self.assertNotIn(
            "V208_SELECTED_SPECIAL_L_START_RECEIPT_NOT_YET_SERIALIZED_IN_ENVIRONMENT_MANIFEST",
            result["unresolved_dependencies"])

    def test_source_join_audit_is_embedded_in_environment_readiness(self):
        manifest = self.compile()
        join = manifest["source_catalog"]["source_join_audit"]
        self.assertEqual(join["schema"], "v213_source_join_audit_v1")
        self.assertEqual(
            join["families"]["embellishment_effect_item_slot"]["pending_rows"], 20)
        self.assertIn(
            "SOURCE_JOIN_PENDING:GEM_PROPERTY_TO_ITEM_ID_JOIN_MISSING",
            manifest["unresolved_dependencies"])
        self.assertIn("SOURCE_JOIN_AUDIT_HAS_UNRESOLVED_EVIDENCE",
                      manifest["readiness_limitations"])
        self.assertEqual(manifest["status"], "READY_WITH_LIMITATIONS")

    def test_profile_supplier_source_hash_mismatch_blocks(self):
        self.bootstrap["profile_supplier_coverage"]["source_input_sha256"]["gear"]="0"*64
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "V098_PROFILE_SUPPLIER_SOURCE_INPUT_SHA_MISMATCH"):
            self.compile()

    def test_dependency_change_from_v208_receipt_preserves_static_cache(self):
        row,cache_path,record=self.add_selected_special()
        initial=self.compile()
        receipt=self.make_v208_receipt(row,cache_path,record)
        updated=self.compile(receipt,initial)
        change=updated["dependency_change"]
        self.assertEqual(change["status"],"DEPENDENCIES_CHANGED")
        self.assertEqual(change["changed_inputs"],["v208_start_receipt"])
        self.assertEqual(change["invalidated_components"],["environment_manifest"])
        self.assertTrue(change["static_item_cache_preserved"])
        self.assertTrue(change["historical_sessions_preserved"])
        self.assertEqual(change["cache_mutations"],0)
        self.assertEqual(change["native_calls"],0)

    def test_dependency_graph_same_inputs_and_source_change(self):
        first=self.compile()
        unchanged=p.compare_dependency_graphs(first,first["dependency_graph"])
        self.assertEqual(unchanged["status"],"UNCHANGED")
        changed_graph=dict(first["dependency_graph"])
        changed_graph["fingerprints"]=dict(first["dependency_graph"]["fingerprints"])
        changed_graph["fingerprints"]["v213_source_catalog"]="9"*64
        diff=p.compare_dependency_graphs(first,changed_graph)
        self.assertIn("v213_source_catalog",diff["changed_inputs"])
        self.assertIn("v098_profile",diff["invalidated_components"])
        self.assertIn("session_identity",diff["invalidated_components"])
        self.assertTrue(diff["static_item_cache_preserved"])
        self.assertEqual(diff["cache_mutations"],0)



    def test_generic_dependency_engine_closes_transitive_edges_and_orders_work(self):
        graph={
            "schema":p.DEPENDENCY_GRAPH_SCHEMA,
            "fingerprints":{"source":"a"*64},
            "invalidation_rules":{
                "source":["catalog"],
                "catalog":["profile"],
                "profile":["manifest"],
                "manifest":["runtime"],
            },
        }
        previous_payload={
            "schema":p.SCHEMA,
            "dependency_graph":{
                "schema":p.DEPENDENCY_GRAPH_SCHEMA,
                "fingerprints":{"source":"b"*64},
                "invalidation_rules":graph["invalidation_rules"],
            },
        }
        previous={**previous_payload,"manifest_sha256":p.sha(
            p.canonical(previous_payload).encode("utf8"))}
        plan=p.compare_dependency_graphs(previous,graph)
        self.assertEqual(plan["changed_inputs"],["source"])
        self.assertEqual(plan["invalidated_components"],
                         ["catalog","manifest","profile","runtime"])
        self.assertEqual(plan["planned_execution_order"],
                         ["catalog","profile","manifest","runtime"])
        self.assertEqual(plan["reusable_candidates"],[])
        self.assertEqual(plan["native_calls"],0)
        self.assertEqual(plan["cache_mutations"],0)

    def test_generic_dependency_engine_preserves_unaffected_branch(self):
        rules={"source":["catalog"],"catalog":["profile"],
               "binary":["dps"],"dps":["report"]}
        old={"schema":p.DEPENDENCY_GRAPH_SCHEMA,
             "fingerprints":{"source":"a"*64,"binary":"b"*64},
             "invalidation_rules":rules}
        payload={"dependency_graph":old}
        previous={**payload,"manifest_sha256":
                  p.sha(p.canonical(payload).encode("utf8"))}
        now={"schema":p.DEPENDENCY_GRAPH_SCHEMA,
             "fingerprints":{"source":"c"*64,"binary":"b"*64},
             "invalidation_rules":rules}
        diff=p.compare_dependency_graphs(previous,now)
        self.assertEqual(diff["changed_inputs"],["source"])
        self.assertEqual(diff["invalidated_components"],["catalog","profile"])
        self.assertEqual(diff["planned_execution_order"],["catalog","profile"])
        self.assertEqual(diff["reusable_candidates"],["dps","report"])
        self.assertTrue(diff["static_item_cache_preserved"])
        self.assertEqual(diff["native_calls"],0)

    def test_generic_dependency_engine_rejects_cycles(self):
        graph={
            "schema":p.DEPENDENCY_GRAPH_SCHEMA,
            "fingerprints":{"source":"a"*64},
            "invalidation_rules":{"source":["catalog"],"catalog":["source"]},
        }
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "DEPENDENCY_GRAPH_CYCLE"):
            p.compare_dependency_graphs(None,graph)

    def test_dependency_rule_change_invalidates_all_downstream_components(self):
        first=self.compile()
        changed_graph=dict(first["dependency_graph"])
        changed_graph["invalidation_rules"]=dict(
            first["dependency_graph"]["invalidation_rules"])
        changed_graph["invalidation_rules"]["v213_source_catalog"]=(
            *changed_graph["invalidation_rules"]["v213_source_catalog"],
            "new_runtime_component")
        plan=p.compare_dependency_graphs(first,changed_graph)
        self.assertTrue(plan["dependency_rules_changed"])
        self.assertIn("$dependency_graph",plan["changed_inputs"])
        self.assertIn("new_runtime_component",plan["invalidated_components"])
        self.assertEqual(plan["reusable_candidates"],[])

    def test_two_session_source_artifact_change_invalidates_downstream_and_preserves_history(self):
        import copy

        user={
            "schema":"v098_target_ilevel_user_scenario_v1",
            "character":{"class":"paladin","spec":"retribution",
                         "race":"human","talents":"test-talent-string"},
            "target":{"ilevel":334,"final_T":None},
            "special_items":[],"embellishments":[],
        }
        cache_path=self.root/"static-cache.json"
        cache_path.write_text("{}",encoding="utf8")
        target_manifest=json.loads(
            (self.target/"manifest.json").read_text(encoding="utf8"))
        target_manifest["static_cache_json"]=str(cache_path)
        (self.target/"manifest.json").write_text(
            json.dumps(target_manifest,sort_keys=True),encoding="utf8")
        sessions_root=self.root/"sessions"
        sessions_root.mkdir()

        def make_session():
            key,identity=sessions.session_key(
                user,self.binary,self.source_catalog["simc_revision"],cache_path,
                current_season_product=True,
                source_catalog_path=self.source_path)
            folder=sessions_root/key
            folder.mkdir()
            generated=folder/"generated"
            generated.mkdir()
            for name in ("manifest.json","profile.simc",
                         "scenario.json","fillers.json"):
                shutil.copy2(self.target/name,generated/name)
            bootstrap=copy.deepcopy(self.bootstrap)
            bootstrap["generated_manifest"]=str(generated/"manifest.json")
            (folder/"user.json").write_text(
                sessions.canonical(user)+"\n",encoding="utf8")
            (folder/"V106_SESSION_IDENTITY.json").write_text(
                sessions.canonical(identity)+"\n",encoding="utf8")
            return key,folder,generated,bootstrap

        first_id,first_folder,first_generated,first_bootstrap=make_session()
        first=environment_build.build_environment(
            sessions_root=sessions_root,session_folder=first_folder,user=user,
            binary=self.binary,revision=self.source_catalog["simc_revision"],
            static_cache=cache_path,source_catalog_path=self.source_path,
            bootstrap_result=first_bootstrap)
        self.assertEqual(first["receipt"]["dependency_change"]["status"],
                         "INITIAL_ENVIRONMENT")
        dps_cache=first_folder/"simc_results"/"adaptive-dps-cache.json"
        dps_cache.parent.mkdir()
        dps_cache.write_bytes(b"existing-adaptive-dps-cache")
        def snapshot(folder):
            return {
                path.relative_to(folder).as_posix():path.read_bytes()
                for path in folder.rglob("*") if path.is_file()
            }
        old_session_bytes=snapshot(first_folder)
        old_static_cache=cache_path.read_bytes()

        # Same semantic v213 document, different exact artifact bytes. This
        # isolates the source-artifact fingerprint while retaining v191/UI,
        # profile, binary, revision and static-cache identities.
        self.source_path.write_text(json.dumps(
            self.source_catalog,ensure_ascii=False,separators=(",",":"))+"\n",
            encoding="utf8")
        second_id,second_folder,second_generated,second_bootstrap=make_session()
        self.assertNotEqual(first_id,second_id)
        second=environment_build.build_environment(
            sessions_root=sessions_root,session_folder=second_folder,user=user,
            binary=self.binary,revision=self.source_catalog["simc_revision"],
            static_cache=cache_path,source_catalog_path=self.source_path,
            bootstrap_result=second_bootstrap)
        change=second["receipt"]["dependency_change"]
        self.assertEqual(change["status"],"DEPENDENCIES_CHANGED")
        self.assertEqual(change["previous_session_id"],first_id)
        self.assertEqual(change["changed_inputs"],["v213_source_catalog"])
        self.assertTrue(change["season_static_source_unchanged_candidate"])
        self.assertFalse(change["simc_runtime_only_change"])
        self.assertIn("environment_manifest",change["invalidated_components"])
        self.assertIn("optimizer_session",change["invalidated_components"])
        self.assertIn("adaptive_dps_cache",change["invalidated_components"])
        self.assertTrue(second["receipt"]["cache_reuse"][
            "static_item_cache_preserved"])
        self.assertEqual(second["receipt"]["native_calls"],0)
        self.assertEqual(second["receipt"]["network_calls"],0)
        self.assertEqual(second["receipt"]["cache_mutations"],0)
        self.assertTrue(second["receipt"]["historical_sessions_preserved"])
        self.assertEqual(old_session_bytes,snapshot(first_folder))
        self.assertEqual(old_static_cache,cache_path.read_bytes())
        self.assertEqual(
            second["receipt"]["dependency_change"]["computed_identical_components"],
            ["v196_user_catalog_projection","v098_target_profile"])
        self.assertNotIn("v098_target_profile",
                         second["receipt"]["dependency_change"]["reused_components"])
        self.assertTrue(dps_cache.is_file())
        second_session_bytes=snapshot(second_folder)

        # Source content change, not merely a serialization change.
        season,classification=self.source_builder.build_inputs()
        locked=next(row for row in classification["rows"]
                    if row["selection_status"]==
                       "LOCKED_NO_GENERAL_USER_ADMISSION")
        locked["effect_summary"]+=" [source amendment fixture]"
        modified=source_bridge.compile_catalog(
            season,"a"*64,classification,
            p.sha(p.canonical(classification).encode("utf8")))
        self.assertTrue(source_bridge.verify_catalog(modified))
        self.assertNotEqual(modified["manifest_sha256"],
                            self.source_catalog["manifest_sha256"])
        self.assertEqual(
            modified["source_provenance"]["v191"]["sha256_by_input"],
            self.source_catalog["source_provenance"]["v191"]["sha256_by_input"])
        self.source_catalog=modified
        self.source_path.write_text(
            json.dumps(modified,ensure_ascii=False,sort_keys=True,indent=2)+"\n",
            encoding="utf8")
        third_id,third_folder,_,third_bootstrap=make_session()
        self.assertNotIn(third_id,(first_id,second_id))
        third=environment_build.build_environment(
            sessions_root=sessions_root,session_folder=third_folder,user=user,
            binary=self.binary,revision=modified["simc_revision"],
            static_cache=cache_path,source_catalog_path=self.source_path,
            bootstrap_result=third_bootstrap)
        semantic_change=third["receipt"]["dependency_change"]
        self.assertEqual(semantic_change["status"],"DEPENDENCIES_CHANGED")
        self.assertIn("v213_source_catalog",semantic_change["changed_inputs"])
        self.assertIn("v196_ui_projection",semantic_change["changed_inputs"])
        self.assertNotIn("v191_gear_input",semantic_change["changed_inputs"])
        self.assertNotIn("v191_tier_input",semantic_change["changed_inputs"])
        self.assertNotIn("v191_budget_input",semantic_change["changed_inputs"])
        self.assertNotIn("simc_binary",semantic_change["changed_inputs"])
        self.assertIn("optimizer_session",semantic_change["invalidated_components"])
        self.assertTrue(third["receipt"]["cache_reuse"][
            "static_item_cache_preserved"])
        self.assertEqual(third["receipt"]["native_calls"],0)
        self.assertEqual(third["receipt"]["network_calls"],0)
        self.assertEqual(third["receipt"]["cache_mutations"],0)
        self.assertEqual(snapshot(first_folder),old_session_bytes)
        self.assertEqual(snapshot(second_folder),second_session_bytes)
        self.assertEqual(cache_path.read_bytes(),old_static_cache)

    def test_same_inputs_produce_byte_stable_manifest(self):
        first = self.compile()
        second = self.compile()
        self.assertEqual(p.canonical(first), p.canonical(second))
        self.assertEqual(first["manifest_sha256"], second["manifest_sha256"])

    def test_same_profile_at_different_local_root_has_same_environment_digest(self):
        first = self.compile()
        other = self.root / "relocated-target"
        shutil.copytree(self.target, other)
        moved_bootstrap = dict(self.bootstrap)
        moved_bootstrap["generated_manifest"] = str(other / "manifest.json")
        moved = p.compile_manifest(
            self.source_catalog, self.source_catalog_sha,
            self.ui, self.ui_sha, moved_bootstrap, other)
        self.assertEqual(first["manifest_sha256"], moved["manifest_sha256"])

    def test_updated_simc_runtime_reuses_immutable_season_sources(self):
        import copy
        first=self.compile()
        original_source_sha=self.source_path.read_bytes()
        new_revision="f"*40
        target=json.loads((self.target/"manifest.json").read_text("utf8"))
        target["native_revision"]=new_revision
        (self.target/"manifest.json").write_text(json.dumps(target),encoding="utf8")
        # Distinct installed SimC executable, not a new static gear source.
        self.binary.write_bytes(b"NEW_SIMC_BALANCE_ONLY_BINARY_NOT_EXECUTED")
        next_run=self.compile(previous=first)
        self.assertEqual(self.source_path.read_bytes(),original_source_sha)
        self.assertEqual(next_run["source_catalog"]["simc_revision"],
                         first["source_catalog"]["simc_revision"])
        self.assertEqual(next_run["approved_ui_catalog"]["simc_revision"],
                         first["approved_ui_catalog"]["simc_revision"])
        self.assertEqual(next_run["dependency_graph"]["fingerprints"][
                         "simc_revision"],new_revision)
        self.assertEqual(next_run["dependency_graph"]["fingerprints"][
                         "simc_binary"],p.sha(self.binary.read_bytes()))
        diff=next_run["dependency_change"]
        self.assertIn("simc_binary",diff["changed_inputs"])
        self.assertIn("simc_revision",diff["changed_inputs"])
        self.assertNotIn("v191_gear_input",diff["changed_inputs"])
        self.assertNotIn("v191_tier_input",diff["changed_inputs"])
        self.assertNotIn("v191_budget_input",diff["changed_inputs"])
        self.assertTrue(diff["static_item_cache_preserved"])
        self.assertTrue(diff["season_static_source_unchanged_candidate"])
        self.assertTrue(diff["simc_runtime_only_change"])
        self.assertFalse(diff["season_source_refresh_triggered_by_simc_only"])
        self.assertNotIn("v191_gear_input",diff["invalidated_components"])
        self.assertNotIn("v191_budget_input",diff["invalidated_components"])
        self.assertIn("adaptive_dps_cache",diff["invalidated_components"])
        self.assertEqual(next_run["target_profile"]["base_B"],
                         first["target_profile"]["base_B"])
        self.assertEqual(next_run["target_profile"]["final_T"],
                         first["target_profile"]["final_T"])
        self.assertEqual(first["manifest_sha256"],
                         p.sha(p.canonical({k:v for k,v in first.items()
                             if k!="manifest_sha256"}).encode("utf8")))

    def test_changed_season_budget_source_cannot_be_static_reuse_candidate(self):
        import copy
        previous=self.compile()
        graph=copy.deepcopy(previous["dependency_graph"])
        before=graph["fingerprints"]["v191_budget_input"]
        graph["fingerprints"]["v191_budget_input"]=(
            "e"*64 if before!="e"*64 else "f"*64)
        changed=p.compare_dependency_graphs(previous,graph)
        self.assertFalse(changed["season_static_source_unchanged_candidate"])
        self.assertFalse(changed["simc_runtime_only_change"])
        self.assertIn("v191_budget_input",changed["changed_inputs"])
        self.assertIn("v098_budget_plan",changed["invalidated_components"])

    def test_v216_normal_build_reuses_static_source_with_new_simc_runtime(self):
        import copy
        user={
            "schema":"v098_target_ilevel_user_scenario_v1",
            "character":{"class":"paladin","spec":"retribution",
                         "race":"human","talents":"test-talent-string"},
            "target":{"ilevel":334,"final_T":None},
            "special_items":[],"embellishments":[],
        }
        cache_path=self.root/"unchanged-static.json"
        cache_path.write_text("{}",encoding="utf8")
        target=json.loads((self.target/"manifest.json").read_text("utf8"))
        target["static_cache_json"]=str(cache_path)
        (self.target/"manifest.json").write_text(json.dumps(target),encoding="utf8")
        sessions_root=self.root/"isolated-sessions"
        sessions_root.mkdir()
        def make(rev):
            key,identity=sessions.session_key(
                user,self.binary,rev,cache_path,
                current_season_product=True,source_catalog_path=self.source_path)
            self.assertEqual(identity["simc_revision"],rev)
            self.assertEqual(identity["current_season_source_catalog"]["simc_revision"],
                             self.source_catalog["simc_revision"])
            folder=sessions_root/key
            folder.mkdir()
            generated=folder/"generated"
            generated.mkdir()
            for name in ("manifest.json","profile.simc","scenario.json","fillers.json"):
                shutil.copy2(self.target/name,generated/name)
            boot=copy.deepcopy(self.bootstrap)
            boot["generated_manifest"]=str(generated/"manifest.json")
            (folder/"user.json").write_text(
                sessions.canonical(user)+"\n",encoding="utf8")
            (folder/"V106_SESSION_IDENTITY.json").write_text(
                sessions.canonical(identity)+"\n",encoding="utf8")
            return key,folder,boot
        original_revision=self.source_catalog["simc_revision"]
        prior_id,prior_folder,prior_boot=make(original_revision)
        old=environment_build.build_environment(
            sessions_root=sessions_root,session_folder=prior_folder,user=user,
            binary=self.binary,revision=original_revision,static_cache=cache_path,
            source_catalog_path=self.source_path,bootstrap_result=prior_boot)
        source_bytes=self.source_path.read_bytes()
        static_bytes=cache_path.read_bytes()
        old_manifest_bytes=(prior_folder/"generated"/"environment_manifest.json").read_bytes()
        new_revision="f"*40
        self.binary.write_bytes(b"UPDATED_SIMC_BALANCE_RUNTIME_NOT_EXECUTED")
        target["native_revision"]=new_revision
        (self.target/"manifest.json").write_text(json.dumps(target),encoding="utf8")
        next_id,next_folder,next_boot=make(new_revision)
        self.assertNotEqual(prior_id,next_id)
        new=environment_build.build_environment(
            sessions_root=sessions_root,session_folder=next_folder,user=user,
            binary=self.binary,revision=new_revision,static_cache=cache_path,
            source_catalog_path=self.source_path,bootstrap_result=next_boot)
        self.assertEqual(new["previous_session_id"],prior_id)
        self.assertEqual(new["manifest"]["source_catalog"]["simc_revision"],
                         original_revision)
        self.assertEqual(new["manifest"]["dependency_graph"]["fingerprints"][
                         "simc_revision"],new_revision)
        diff=new["receipt"]["dependency_change"]
        self.assertIn("simc_binary",diff["changed_inputs"])
        self.assertIn("simc_revision",diff["changed_inputs"])
        self.assertTrue(new["receipt"]["cache_reuse"]["static_item_cache_preserved"])
        self.assertIn("adaptive_dps_cache",diff["invalidated_components"])
        for field in ("v191_gear_input","v191_tier_input","v191_budget_input"):
            self.assertNotIn(field,diff["changed_inputs"])
        self.assertEqual(old["receipt"]["native_calls"],0)
        self.assertEqual(new["receipt"]["native_calls"],0)
        self.assertEqual(new["receipt"]["network_calls"],0)
        self.assertEqual(self.source_path.read_bytes(),source_bytes)
        self.assertEqual(cache_path.read_bytes(),static_bytes)
        self.assertEqual((prior_folder/"generated"/"environment_manifest.json").read_bytes(),
                         old_manifest_bytes)

    def test_historical_selected_special_native_hit_survives_new_simc(self):
        row,cache_path,record=self.add_selected_special()
        receipt=self.make_v208_receipt(row,cache_path,record)
        old_native_revision=receipt["selected_specials"][0]["native_json2"]["revision"]
        target=json.loads((self.target/"manifest.json").read_text("utf8"))
        target["native_revision"]="f"*40
        (self.target/"manifest.json").write_text(json.dumps(target),encoding="utf8")
        self.binary.write_bytes(b"NEW_SIMC_BALANCE_BINARY_FOR_HIT")
        receipt["simc"]["revision"]="f"*40
        receipt["simc"]["binary_sha256"]=p.sha(self.binary.read_bytes())
        payload={k:v for k,v in receipt.items() if k!="receipt_sha256"}
        receipt["receipt_sha256"]=p.sha(p.canonical(payload).encode("utf8"))
        output=self.compile(receipt)
        self.assertEqual(output["v208_start_receipt"]["status"],"VERIFIED")
        self.assertEqual(receipt["selected_specials"][0]["native_json2"]["revision"],
                         old_native_revision)
        self.assertEqual(output["source_catalog"]["simc_revision"],
                         self.source_catalog["simc_revision"])
        self.assertEqual(output["dependency_graph"]["fingerprints"][
                         "simc_revision"],"f"*40)
        self.assertEqual(output["target_profile"]["static_cache"]["sha256"],
                         p.sha(cache_path.read_bytes()))

    def test_new_native_special_measurement_must_use_executing_revision(self):
        row,cache_path,record=self.add_selected_special()
        receipt=self.make_v208_receipt(row,cache_path,record)
        target=json.loads((self.target/"manifest.json").read_text("utf8"))
        target["native_revision"]="f"*40
        (self.target/"manifest.json").write_text(json.dumps(target),encoding="utf8")
        receipt["simc"]["revision"]="f"*40
        special=receipt["selected_specials"][0]
        special["cache_status"]="MISS_NEW_NATIVE_JSON2"
        receipt["cache_summary"]={"hits":0,"misses":1,"native_calls_this_start":1}
        receipt["native_calls_this_start"]=1
        def seal():
            value={k:v for k,v in receipt.items() if k!="receipt_sha256"}
            receipt["receipt_sha256"]=p.sha(p.canonical(value).encode("utf8"))
        seal()
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "V208_RECEIPT_NATIVE_JSON2_PROVENANCE_INVALID"):
            self.compile(receipt)
        special["native_json2"]["revision"]="f"*40
        seal()
        accepted=self.compile(receipt)
        self.assertEqual(accepted["v208_start_receipt"]["status"],"VERIFIED")
        self.assertIsNone(accepted["dependency_graph"]["fingerprints"].get(
            "unverified_source_build_override"))

    def test_malformed_runtime_revision_is_not_an_item_source_refresh(self):
        raw=json.loads((self.target/"manifest.json").read_text("utf8"))
        raw["native_revision"]="not-hex"
        (self.target/"manifest.json").write_text(json.dumps(raw),encoding="utf8")
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "V098_ADAPTIVE_LIMIT_OR_SIMC_REVISION_INVALID"):
            self.compile()

    def test_build_or_revision_mismatch_fails_closed(self):
        self.ui["season_build"] = "12.1.5.70576"
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "BUILD_OR_REVISION_MISMATCH"):
            self.compile()
        self.ui["season_build"] = self.source_catalog["game_build"]
        self.ui["simc_revision"] = "c" * 40
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "BUILD_OR_REVISION_MISMATCH"):
            self.compile()

    def test_wrong_or_expanded_approved_id_fails_closed(self):
        items = self.ui["enchant_candidates"]["items"]
        next(x for x in items if x["enchant_id"] == 7967)["ui_selectable"] = False
        next(x for x in items if x["enchant_id"] == 8025)["ui_selectable"] = True
        self.ui["enchant_candidates"]["selectable_count"] = 1
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "EXACT_APPROVED_ENCHANT_ID_MISMATCH"):
            self.compile()

    def test_bootstrap_cannot_select_developer_only_or_other_enchant(self):
        self.bootstrap["selected_nonchmv_enchant"] = {
            **self.selected, "choice": {"finger1": 8025}}
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "SELECTED_ENCHANT_NOT_EXACT_EXISTING_APPROVAL"):
            self.compile()

    def test_v213_digest_or_artifact_sha_mismatch_fails_closed(self):
        self.source_catalog["manifest_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError,
                                    "V213_CATALOG_DIGEST_MISMATCH"):
            self.compile()
        self.source_catalog["manifest_sha256"] = p.sha(
            p.canonical({k: v for k, v in self.source_catalog.items()
                         if k != "manifest_sha256"}).encode("utf8"))
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "ARTIFACT_FILE_SHA256_INVALID"):
            p.compile_manifest(self.source_catalog, "not-a-sha",
                               self.ui, self.ui_sha,
                               self.bootstrap, self.target)

    def test_profile_change_changes_environment_identity(self):
        first = self.compile()
        with (self.target / "profile.simc").open("a", encoding="utf8") as stream:
            stream.write("desired_targets=2\n")
        second = self.compile()
        self.assertNotEqual(first["manifest_sha256"], second["manifest_sha256"])

    def test_selected_special_requires_bound_static_cache_snapshot(self):
        scenario = {
            "equipment": {"special": [{
                "slot": "back", "item_id": 159288, "ilevel": 331,
                "options": {},
            }]},
            "character": {"class": "shaman", "spec": "elemental"},
            "target": {"ilevel": 331},
        }
        (self.target / "scenario.json").write_text(
            json.dumps(scenario), encoding="utf8")
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "SELECTED_SPECIAL_STATIC_L_CACHE_SNAPSHOT_MISSING"):
            self.compile()

    def test_selected_special_without_v208_receipt_remains_unresolved(self):
        self.add_selected_special()
        result=self.compile()
        self.assertEqual(result["v208_start_receipt"]["status"],"NOT_PROVIDED")
        self.assertIn(
            "V208_SELECTED_SPECIAL_L_START_RECEIPT_NOT_YET_SERIALIZED_IN_ENVIRONMENT_MANIFEST",
            result["unresolved_dependencies"])

    def test_exact_v208_start_receipt_is_bound_into_environment_manifest(self):
        row,cache_path,record=self.add_selected_special()
        receipt=self.make_v208_receipt(row,cache_path,record)
        result=self.compile(receipt)
        self.assertEqual(result["v208_start_receipt"]["status"],"VERIFIED")
        self.assertEqual(result["v208_start_receipt"]["receipt_sha256"],
                         receipt["receipt_sha256"])
        self.assertEqual(result["v208_start_receipt"]["cache_hits"],1)
        self.assertEqual(result["v208_start_receipt"]["cache_misses"],0)
        self.assertEqual(result["v208_start_receipt"]["native_calls_this_start"],0)
        self.assertNotIn(
            "V208_SELECTED_SPECIAL_L_START_RECEIPT_NOT_YET_SERIALIZED_IN_ENVIRONMENT_MANIFEST",
            result["unresolved_dependencies"])

    def test_v208_receipt_selected_identity_tamper_fails_closed(self):
        row,cache_path,record=self.add_selected_special()
        receipt=self.make_v208_receipt(row,cache_path,record)
        receipt["selected_specials"][0]["selected_identity"]["item_id"]=159289
        receipt["receipt_sha256"]=p.sha(p.canonical(
            {k:v for k,v in receipt.items() if k!="receipt_sha256"}).encode("utf8"))
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "V208_RECEIPT_SELECTED_SPECIAL_IDENTITY_MISMATCH"):
            self.compile(receipt)

    def test_augmentation_and_non_dps_contracts_are_not_accepted(self):
        self.bootstrap["template_archetype"] = "evoker/augmentation"
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "PRODUCT_DPS_26_SPECIALIZATION_CONTRACT_DRIFT"):
            self.compile()
        self.assertEqual(len(specs.CONTRACTS), 26)
        self.assertNotIn("evoker/augmentation", specs.CONTRACTS)

    def test_native_or_ui_promotion_in_source_artifact_fails_closed(self):
        self.source_catalog["native_calls"] = 1
        self.source_catalog["manifest_sha256"] = p.sha(
            p.canonical({k: v for k, v in self.source_catalog.items()
                         if k != "manifest_sha256"}).encode("utf8"))
        with self.assertRaisesRegex(ValueError,
                                    "V213_CATALOG_CONTRACT_INVALID"):
            self.compile()


    def test_windows_package_manifest_binds_exact_v213_source_file(self):
        source_path,package_path=self.make_windows_package_manifest()
        identity=p.verify_windows_package_manifest(
            package_path,source_path,self.source_catalog,self.source_catalog_sha)
        self.assertEqual(identity["status"],"VERIFIED")
        self.assertEqual(identity["source_catalog_sha256"],self.source_catalog_sha)
        self.assertEqual(identity["file_count"],1)

    def test_windows_package_source_bytes_tamper_fails_closed(self):
        source_path,package_path=self.make_windows_package_manifest()
        raw=source_path.read_bytes()
        source_path.write_bytes(raw[:-1]+(b" " if raw[-1:]!=b" " else b"\\t"))
        with self.assertRaisesRegex(p.EnvironmentBlocked,
                                    "WINDOWS_PACKAGE_SOURCE_CATALOG_BYTES_CHANGED"):
            p.verify_windows_package_manifest(
                package_path,source_path,self.source_catalog,self.source_catalog_sha)

    def test_compile_from_paths_marks_verified_default_windows_package(self):
        source_path,package_path=self.make_windows_package_manifest()
        bootstrap_path=self.root/"v098_bootstrap_result.json"
        bootstrap_path.write_text(json.dumps(self.bootstrap),encoding="utf8")
        result=p.compile_from_paths(
            source_path,bootstrap_path,self.target,
            package_manifest_path=package_path)
        self.assertEqual(result["windows_package"]["status"],"VERIFIED")
        self.assertEqual(result["windows_package"]["source_catalog_sha256"],
                         self.source_catalog_sha)
        self.assertNotIn("V213_WINDOWS_PACKAGE_MANIFEST_NOT_VERIFIED",
                         result["readiness_limitations"])
        self.assertNotIn("V213_WINDOWS_PACKAGE_MANIFEST_NOT_VERIFIED",
                         result["unresolved_dependencies"])
        self.assertIn(
            "WINDOWS_ONE_CLICK_BUILD_START_PROGRESS_CANCEL_RESUME_NOT_FULLY_ACCEPTED",
            result["unresolved_dependencies"])


if __name__ == "__main__":
    unittest.main()
