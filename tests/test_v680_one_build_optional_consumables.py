"""v680: one-build installed source registry, no guessed SimC tokens or Native."""
from __future__ import annotations

import copy
import io
import json
import tempfile
import pathlib
import shutil
import subprocess
import sys
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v212_environment_manifest as manifest
import v218_v098_profile_stage_adapter as profile
import v106_user_session_controller as sessions
import v280_consumable_item_use_spell_source as wago_effects
import v216_environment_build_coordinator as fresh_build
import v113_local_web_api as web_api

BUILD="12.1.5.70961"
REV="a"*40
SHA="b"*64


def exact_row(kind,item_id,token,quality,effect,condition="normal"):
    return {"kind":kind,"physical_item_id":item_id,
            "simc_input_token":token,"crafting_quality":quality,
            "effect_identity":effect,
            "use_condition_identity":condition,
            "name_enUS":"Example consumable "+str(item_id)}


class OneBuildOptionalChoices(unittest.TestCase):
    def source(self,rows):
        return {"game_build":BUILD,"simc_revision":REV,
                "source_receipt_sha256":SHA,"rows":rows}

    def registry(self,rows):
        return manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV,source=self.source(rows))

    def test_70961_simc_parser_spelling_drops_punctuation_instead_of_underscores(self):
        # Same-revision consumable.cpp/util.cpp: punctuation is removed,
        # spaces are underscores and only a one-digit rank is parsed.
        token=fresh_build.optional_source_join.candidate_token
        self.assertEqual(token("Sweet-and-Sour Skewers",3),
                         "sweetandsour_skewers_3")
        self.assertEqual(token("Loa's Gathering",2),"loas_gathering_2")
        self.assertEqual(token("Mana-Infused Stew",1),"manainfused_stew_1")
        self.assertIsNone(token("SimC + symbol",3))
        self.assertIsNone(token("A two-digit rank",12))
        self.assertIsNone(token("Unranked Name 1",0))
        self.assertEqual(fresh_build.optional_source_join.parser_name_stem(
            "Old Royal Roást"),"old_royal_rost")
        # Spelling is only a candidate: actual SimC input acceptance and
        # numerical quality dominance remain distinct, unproven boundaries.

    def test_same_effect_and_use_condition_requires_numeric_quality_comparison(self):
        # Rank alone cannot prove dominance. Hold that family, while
        # different effects and different use scopes remain selectable.
        rows=[
            exact_row("food",11,"food_a_1",1,"spell:111"),
            exact_row("food",12,"food_a_3",3,"spell:111"),
            exact_row("food",13,"food_b_2",2,"spell:222"),
            exact_row("food",14,"food_a_4",4,"spell:111","arena"),
            exact_row("potion",15,"potion_x_3",3,"spell:333")
        ]
        built=self.registry(rows)
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            built,game_build=BUILD,simc_revision=REV))
        f=built["categories"]["food"]
        self.assertEqual(
            [x["item_id"] for x in f["options"]],[13,14])
        self.assertEqual(f["quality_comparison_pending_item_ids"],[11,12])
        self.assertEqual(f["status"],"SOURCE_BACKED_OPTIONS_READY")
        self.assertEqual([x["item_id"] for x in
                          built["categories"]["potion"]["options"]],[15])
        self.assertEqual(built["source_receipt_sha256"],SHA)
        self.assertTrue(built["optional_items_do_not_block_base"])

    def test_v988_reviewed_potion_quality_selects_highest_including_penalty(self):
        rev="9933ffb946fb55b1fa66657b848f519ac19006e1"
        source_sha="52bdeaeaf67992680f9b873c77181fe96f14f862a1e4a944b4b272c0f3fe0588"
        families=[
            ("Light's Potential","lights_potential",241309,241308,
             "simc:reviewed_apl_input:spell:1236616"),
            ("Potion of Recklessness","potion_of_recklessness",241289,241288,
             "simc:consumables::potion_of_recklessness:spell:1236994"),
            ("Liquid Luster","liquid_luster",271886,271887,
             "simc:consumables::liquid_luster:spell:1295132")]
        rows=[]
        items=[]
        for name,stem,low,high,effect in families:
            for rank,iid,level in ((1,low,278),(2,high,295)):
                rows.append({**exact_row("potion",iid,stem+"_"+str(rank),rank,
                                        effect,"wago_on_use_0"),"name_enUS":name})
                items.append({"item_id":iid,"name":name,"ilevel_unscaled":level,
                              "crafting_quality":rank,"class_id":0,
                              "subclass_id":1,"inventory_type":0})
        metadata={"source_sha256":source_sha,"items":items}
        evidence=fresh_build.optional_source_join.reviewed_quality_item_evidence(
            BUILD,rev,rows,metadata)
        source={**self.source(rows),"simc_revision":rev,
                "reviewed_quality_item_evidence":evidence,
                "parser_first_match_item_ids":{str(r["physical_item_id"]):
                    r["physical_item_id"] for r in rows},
                "parser_shadowed_item_ids":[]}
        def project(s, revision=rev):
            return manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=revision,source=s)["categories"]["potion"]
        self.assertEqual([r["item_id"] for r in project(source)["options"]],
                         [241288,241308,271887])
        self.assertNotIn("quality_comparison_pending_item_ids",project(source))
        # Actual v216 new evidence adapter, using the same historical source.
        generic=fresh_build.optional_source_join.reviewed_as_source_quality_evidence(
            BUILD,rev,rows,{**metadata,"source_receipt_sha256":"c"*64},evidence)
        self.assertEqual(len(generic["families"]),3)
        self.assertEqual(project({**source,"signed_quality_source_evidence":generic}),
                         project(source))
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=rev,source=source),
            game_build=BUILD,simc_revision=rev))
        # Wrong item level only withholds the affected family.
        bad=copy.deepcopy(metadata)
        bad["items"][0]["ilevel_unscaled"]=279
        changed={**source,"reviewed_quality_item_evidence":
            fresh_build.optional_source_join.reviewed_quality_item_evidence(
                BUILD,rev,rows,bad)}
        self.assertEqual(project(changed)["quality_comparison_pending_item_ids"],
                         [241308,241309])
        # No reviewed source on a different revision or a mismatched blob.
        self.assertIsNone(fresh_build.optional_source_join.reviewed_quality_item_evidence(
            BUILD,REV,rows,metadata))
        self.assertIsNone(fresh_build.optional_source_join.reviewed_quality_item_evidence(
            BUILD,rev,rows,{**metadata,"source_sha256":SHA}))
        self.assertEqual(project({**source,"simc_revision":REV},REV)["options"],[])
        # Parser ambiguity cannot silently substitute an inferior rank.
        shadow=copy.deepcopy(source)
        shadow["parser_first_match_item_ids"]["241308"]=999
        shadow["parser_shadowed_item_ids"]=[241308]
        self.assertNotIn(241309,[r["item_id"] for r in project(shadow)["options"]])
        self.assertNotIn(241308,[r["item_id"] for r in project(shadow)["options"]])


    def test_v792_shared_numeric_evidence_matches_full_family_and_scope(self):
        rows=[exact_row("food",101,"future_food_1",1,"spell:101"),
              exact_row("food",102,"future_food_2",2,"spell:101")]
        families=[{"rows":rows,
                   "effect_and_use_scope_verified":True,
                   "signed_component_coverage_complete":True,
                   "source_evidence_sha256":"e"*64,
                   "signed_components":{"101":{"benefit":10,"penalty":-2},
                                        "102":{"benefit":12,"penalty":-2}}}]
        evidence={"schema":fresh_build.optional_source_join.QUALITY_EVIDENCE_SCHEMA,
                  "game_build":BUILD,"simc_revision":REV,
                  "item_data_sha256":SHA,"item_source_receipt_sha256":"d"*64,
                  "families":families}
        source={**self.source(rows),"signed_quality_source_evidence":evidence}
        def result():
            return manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=source)["categories"]["food"]
        self.assertEqual([r["item_id"] for r in result()["options"]],[102])
        families[0]["signed_components"]["102"]["penalty"]=-3
        self.assertEqual([r["item_id"] for r in result()["options"]],[101,102])
        families[0]["signed_components"]["102"].pop("penalty")
        self.assertEqual(result()["quality_comparison_pending_item_ids"],[101,102])
        families[0]["signed_components"]["102"]["penalty"]=-2
        evidence["simc_revision"]="f"*40
        self.assertEqual(result()["quality_comparison_pending_item_ids"],[101,102])
        evidence["simc_revision"]=REV
        families[0]["signed_component_coverage_complete"]=False
        self.assertEqual(result()["quality_comparison_pending_item_ids"],[101,102])

    def test_v939_automatic_default_follows_only_unique_proven_quality_winner(self):
        rows=[exact_row("potion",101,"future_potion_1",1,"spell:101"),
              exact_row("potion",102,"future_potion_2",2,"spell:101")]
        family={"rows":rows,"effect_and_use_scope_verified":True,
                "signed_component_coverage_complete":True,
                "source_evidence_sha256":"e"*64,
                "signed_components":{"101":{"benefit":10,"penalty":-2},
                                     "102":{"benefit":12,"penalty":-2}}}
        evidence={"schema":fresh_build.optional_source_join.QUALITY_EVIDENCE_SCHEMA,
                  "game_build":BUILD,"simc_revision":REV,
                  "item_data_sha256":SHA,"item_source_receipt_sha256":"d"*64,
                  "families":[family]}
        source={**self.source(rows),"signed_quality_source_evidence":evidence,
                "parser_first_match_item_ids":{"101":101,"102":102},
                "parser_shadowed_item_ids":[]}
        def project():
            return manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=source)
        def defaults(installed):
            group=installed["categories"]["potion"]
            approved={"food":["source_default"],"potion":["source_default"]+
                [r["simc_token"] for r in group["options"]]}
            with mock.patch.object(fresh_build.optional_source_join,
                    "reviewed_apl_default_groups",return_value={
                        "food":{},"potion":{"future_potion_1":"mage/fire"}}):
                return web_api._v775_source_optional_defaults(
                    {"game_build":BUILD,"simc_revision":REV,
                     "installed_optional_consumables":installed},approved)
        installed=project()
        self.assertEqual(installed["categories"]["potion"][
            "dominated_default_token_replacements"],{"future_potion_1":"future_potion_2"})
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            installed,game_build=BUILD,simc_revision=REV))
        self.assertEqual(defaults(installed),{"mage/fire":{"potion":"future_potion_2"}})
        # The old explicit token is NOT admitted to a new session.
        with mock.patch.object(profile.installed_manifest,"verify_fresh_installed_environment",
                               return_value=True):
            self.assertEqual(profile.current_season_approved_optional_choices(
                {"installed_optional_consumables":installed})["potion"],
                ["source_default","future_potion_2"])
        bad=copy.deepcopy(installed)
        bad["categories"]["potion"]["dominated_default_token_replacements"]={
            "future_potion_1":"not_installed"}
        with self.assertRaisesRegex(Exception,"DOMINATED_DEFAULT_REPLACEMENT_INVALID"):
            manifest.verify_fresh_optional_consumables(bad,game_build=BUILD,simc_revision=REV)
        family["signed_components"]["102"]["penalty"]=-3
        tradeoff=project()
        self.assertEqual(tradeoff["categories"]["potion"]["dominated_default_token_replacements"],
                         {"future_potion_1":"future_potion_2"})
        self.assertEqual(defaults(tradeoff),{"mage/fire":{"potion":"future_potion_2"}})
        family["signed_components"]["102"]["penalty"]=-2
        source["parser_first_match_item_ids"]["102"]=999
        source["parser_shadowed_item_ids"]=[102]
        shadowed=project()
        self.assertEqual(defaults(shadowed),{})
        self.assertNotIn("dominated_default_token_replacements",shadowed["categories"]["potion"])
        source["parser_first_match_item_ids"]={"101":999,"102":102}
        source["parser_shadowed_item_ids"]=[101]
        self.assertEqual(defaults(project()),{})
        source.pop("parser_first_match_item_ids")
        source["parser_shadowed_item_ids"]=[]
        self.assertEqual(defaults(project()),{},"legacy no exact parser evidence")
        family["effect_and_use_scope_verified"]=False
        pending=project()
        self.assertEqual(defaults(pending),{})
        self.assertEqual(pending["categories"]["potion"]["quality_comparison_pending_item_ids"],[101,102])

    def test_multirank_default_replacement_is_unique_for_each_excluded_rank(self):
        # Three proven same-scope potion ranks: highest wins despite a
        # larger corresponding penalty; exact parser guards still apply.
        rows=[exact_row("potion",100+i,"future_potion_"+str(i),i,"spell:101")
              for i in (1,2,3)]
        family={"rows":rows,"effect_and_use_scope_verified":True,
                "signed_component_coverage_complete":True,
                "source_evidence_sha256":"e"*64,
                "signed_components":{"101":{"benefit":10,"penalty":-2},
                                     "102":{"benefit":12,"penalty":-2},
                                     "103":{"benefit":15,"penalty":-3}}}
        evidence={"schema":fresh_build.optional_source_join.QUALITY_EVIDENCE_SCHEMA,
                  "game_build":BUILD,"simc_revision":REV,
                  "item_data_sha256":SHA,"item_source_receipt_sha256":"d"*64,
                  "families":[family]}
        source={**self.source(rows),"signed_quality_source_evidence":evidence,
                "parser_first_match_item_ids":{str(i):i for i in (101,102,103)},
                "parser_shadowed_item_ids":[]}
        def project():
            result=manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=source)
            self.assertTrue(manifest.verify_fresh_optional_consumables(
                result,game_build=BUILD,simc_revision=REV))
            return result
        def defaults(installed):
            group=installed["categories"]["potion"]
            approved={"food":["source_default"],"potion":["source_default"]+
                [r["simc_token"] for r in group["options"]]}
            with mock.patch.object(fresh_build.optional_source_join,
                    "reviewed_apl_default_groups",return_value={
                        "food":{},"potion":{"future_potion_1":"mage/fire"}}):
                return web_api._v775_source_optional_defaults(
                    {"game_build":BUILD,"simc_revision":REV,
                     "installed_optional_consumables":installed},approved)
        result=project()
        group=result["categories"]["potion"]
        self.assertEqual([r["item_id"] for r in group["options"]],[103])
        self.assertEqual(group["dominated_default_token_replacements"],
                         {"future_potion_1":"future_potion_3","future_potion_2":"future_potion_3"})
        self.assertEqual(defaults(result),{"mage/fire":{"potion":"future_potion_3"}})
        family["signed_components"]["101"]["penalty"]=-4
        self.assertEqual(defaults(project()),{"mage/fire":{"potion":"future_potion_3"}})
        # A shadowed highest-quality token cannot authorize a fallback.
        source["parser_first_match_item_ids"]["103"]=999
        source["parser_shadowed_item_ids"]=[103]
        result=project()
        self.assertEqual(result["categories"]["potion"]["options"],[])
        self.assertEqual(defaults(result),{})
        self.assertNotIn("dominated_default_token_replacements",result["categories"]["potion"])

    def test_v792_source_proof_requires_exact_row_identity(self):
        rows=[exact_row("potion",101,"future_potion_1",1,"spell:101"),
              exact_row("potion",102,"future_potion_2",2,"spell:101")]
        evidence={"schema":fresh_build.optional_source_join.QUALITY_EVIDENCE_SCHEMA,
                  "game_build":BUILD,"simc_revision":REV,
                  "item_data_sha256":SHA,"item_source_receipt_sha256":"d"*64,
                  "families":[{"rows":copy.deepcopy(rows),
                    "effect_and_use_scope_verified":True,
                    "signed_component_coverage_complete":True,
                    "source_evidence_sha256":"e"*64,
                    "signed_components":{"101":{"benefit":10},"102":{"benefit":12}}}]}
        rows[1]["name_enUS"]="changed identity"
        projected=manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV,
            source={**self.source(rows),"signed_quality_source_evidence":evidence})
        self.assertEqual(projected["categories"]["potion"]["options"],[])
        self.assertEqual(projected["categories"]["potion"][
            "quality_comparison_pending_item_ids"],[101,102])

    def test_simc_consumable_substring_parser_omits_shadowed_known_item(self):
        # Actual same-revision consumable.cpp uses str_in_str_ci(full, needle).
        # A shorter name can match another item of the SAME subclass/quality
        # even when effect identities and exact tokens differ.
        built=self.registry([
            exact_row("food",201,"royal_roast_3",3,"spell:111"),
            exact_row("food",202,"impossibly_royal_roast_3",3,"spell:222"),
            exact_row("food",203,"royal_roast_2",2,"spell:333"),
            exact_row("potion",204,"other_potion_3",3,"spell:444")])
        options=built["categories"]["food"]["options"]
        self.assertEqual([r["item_id"] for r in options],[202,203])
        self.assertEqual([r["item_id"] for r in
                          built["categories"]["potion"]["options"]],[204])
        self.assertTrue(built["optional_items_do_not_block_base"])
        # This guard is deliberately limited to source-known rows.
        # Do not claim complete SimC DBC uniqueness or Native acceptance.

    def test_v779_ordered_source_projection_does_not_repeat_unordered_guard(self):
        rows=[exact_row("food",201,"royal_roast",0,"spell:111"),
              exact_row("food",202,"old_royal_roast",0,"spell:222")]
        source={**self.source(rows),
                "parser_first_match_item_ids":{"201":201,"202":202},
                "parser_shadowed_item_ids":[]}
        projected=manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV,source=source)
        self.assertEqual([r["item_id"] for r in
                          projected["categories"]["food"]["options"]],[201,202])
        source["parser_first_match_item_ids"]["201"]=202
        with self.assertRaisesRegex(manifest.EnvironmentBlocked,
                                    "OPTIONAL_SOURCE_FIRST_MATCH_SHADOW_CONFLICT"):
            manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=source)
        source["parser_shadowed_item_ids"]=[201]
        projected=manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV,source=source)
        self.assertEqual([r["item_id"] for r in
                          projected["categories"]["food"]["options"]],[202])

    def test_v764_unranked_token_can_match_rank_one_but_not_rank_two(self):
        built=self.registry([
            exact_row("food",301,"royal_roast",0,"spell:301"),
            exact_row("food",302,"old_royal_roast_1",1,"spell:302"),
            exact_row("food",303,"other_roast",0,"spell:303"),
            exact_row("food",304,"old_other_roast_2",2,"spell:304")])
        self.assertEqual([r["item_id"] for r in
                          built["categories"]["food"]["options"]],[302,303,304])

    def test_same_effect_equal_quality_ambiguous_is_not_auto_picked(self):
        # Identical parser name/rank is ambiguous; separate names with a
        # shared spell are not automatically the same physical effect.
        separate=self.registry([
            exact_row("food",11,"food_a_3",3,"spell:111"),
            exact_row("food",12,"food_b_3",3,"spell:111")])
        self.assertEqual([r["item_id"] for r in
                          separate["categories"]["food"]["options"]],[11,12])
        built=self.registry([
            exact_row("food",11,"food_a_3",3,"spell:111"),
            exact_row("food",12,"food_a_3",3,"spell:111")])
        self.assertEqual(built["categories"]["food"]["options"],[])
        self.assertEqual(built["categories"]["food"]["status"],
                         "SOURCE_OPTIONS_UNAVAILABLE")
        with self.assertRaisesRegex(manifest.EnvironmentBlocked,
                                     "OPTIONAL_SOURCE_EXACT"):
            self.registry([exact_row("food",11,"source_default",3,"s")])
        with self.assertRaisesRegex(manifest.EnvironmentBlocked,
                                     "OPTIONAL_SOURCE_SAME_BUILD"):
            manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,
                source={**self.source([]),"game_build":"12.1.5.70575"})

    def test_conflicting_optional_parser_tokens_do_not_block_base(self):
        rows=[
            exact_row("food",33,"same_token_3",3,"spell:33"),
            exact_row("food",34,"same_token_3",3,"spell:34"),
            exact_row("potion",35,"safe_potion_3",3,"spell:35")]
        result=self.registry(rows)
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            result,game_build=BUILD,simc_revision=REV))
        self.assertEqual(result["categories"]["food"]["options"],[])
        self.assertEqual(result["categories"]["potion"]["options"][0][
                         "simc_token"],"safe_potion_3")
        self.assertTrue(result["optional_items_do_not_block_base"])

    def test_source_missing_keeps_base_and_original_disabled_default(self):
        built=manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV)
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            built,game_build=BUILD,simc_revision=REV))
        self.assertEqual(built["categories"]["food"]["status"],
                         "SOURCE_NOT_YET_RESOLVED")
        with mock.patch.object(profile.installed_manifest,
                               "verify_fresh_installed_environment",
                               return_value=True):
            expected=profile.current_season_approved_optional_choices(
                {"installed_optional_consumables":built})
        self.assertEqual(expected,{"food":["source_default"],
                                   "potion":["source_default"],
                                   "augmentation":["source_default"]})
        user=sessions.user_scenario(
            sessions.standard_controls(("mage","frost")))
        self.assertEqual(profile._verified_fresh_season_consumables(user),
                         {"food":"disabled","potion":"disabled",
                          "augmentation":"disabled"})

    def test_v996_supplemental_armor_exact_family_and_budget(self):
        import v996_supplemental_enchant_registration as extra
        masks={"item_class":4,"inventory_type_mask":128,"item_subclass_mask":30}
        token="synthetic_armor_kit"
        ranks=[{"enchant_id":100+n,"quality_rank":n,"simc_token":token,**masks}
               for n in (1,2)]
        links=[{"enchant_id":r["enchant_id"],"scope":"DPS_EQUIPMENT_PERMANENT_CANDIDATE_UNADMITTED",
                "simc_source_rows":[r],"physical_items":[{
                    "item_id":200+r["quality_rank"],"expansion_id":11,
                    "crafting_data_id":500,"quality_rank_wago":12+r["quality_rank"],
                    "wago_quality_row_id":300+r["quality_rank"],
                    "exact_join":"WAGO_301_CRAFTDATA_QUALITY_TO_SIMC_ID"}]} for r in ranks]
        row={"enchant_id":102,"simc_token":token,"quality_rank_simc":2,
             "source_class_and_masks":masks,"source_slot":{"slot_group":"legs","status":"SOURCE_MASK_RESOLVED"},
             "physical_item_ids":[202],"static_E_source_status":"NO_STATIC_CHMV_COMPONENT_IN_SIMC_DBC",
             "static_chmv_present":False,"unknown_components":[],
             "static_components":[{"category":"PRIMARY_ATTRIBUTE"}],"spell_effects":[],
             "selection_status":"SUPPLEMENTAL_SOURCE_ONLY_NOT_USER_PUBLISHED","ui_selectable":False,
             "raw_rank_component_evidence":{"source_same_scaling_and_use_conditions":True,
                 "by_source_rank":[{"enchant_id":r["enchant_id"],"quality_rank":r["quality_rank"]} for r in ranks]}}
        physical={"game_build":BUILD,"simc_revision":REV,"expansion_id":11,
                  "status":"PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
                  "source_only":True,"automatic_ui_promotion":False,"matches":[],
                  "additional_enchants_unadmitted":links,
                  "supplemental_gear_effects_source_only":{
                      "status":"SUPPLEMENTAL_DPS_ENCHANT_EFFECTS_CLASSIFIED_UNADMITTED",
                      "game_build":BUILD,"simc_revision":REV,"source_only":True,"ui_selectable":False,
                      "candidate_count":1,"rows":[row]}}
        doc={"game_build":BUILD,"simc_revision":REV,"manifest_sha256":"c"*64,
             "published_verified_options":[]}
        ref={"receipt_sha256":SHA}
        physical["additional_dps_gear_highest_source_rank_candidate_ids"]=[102]
        result=extra.project(doc,physical,ref)
        self.assertEqual([r["enchant_id"] for r in result["rows"]],[102])
        self.assertEqual(result["rows"][0]["slot"],"legs")
        self.assertEqual(result["rows"][0]["verified_fixed_E"],dict.fromkeys(extra.STATS,0))
        self.assertEqual(result["scroll_item_ids"],{"102":202})
        diagnostic=extra.project(doc,physical,ref,include_diagnostic=True)
        self.assertEqual(diagnostic["rows"],result["rows"])
        self.assertEqual(diagnostic["physical_leg_candidates"],[
            {"enchant_id":100+n,"source_bucket":"SUPPLEMENTAL_SOURCE",
             "status":("NOT_IN_HIGHEST_SOURCE_ROSTER" if n==1 else
                       "PROJECTED_REGISTERABLE"),"source_quality_ranks":[n],
             "physical_item_ids":[200+n],
             "physical_rank_links":[{
                 "item_id":200+n,"exact_join":"WAGO_301_CRAFTDATA_QUALITY_TO_SIMC_ID",
                 "crafting_data_id":500,"quality_rank_wago":12+n,
                 "wago_quality_row_id":300+n,"apply_spell_id":None,
                 "item_effect_trigger_type":None,"expansion_id":11}]} for n in (1,2)])
        split=copy.deepcopy(physical)
        split["additional_enchants_unadmitted"][0]["physical_items"][0]["crafting_data_id"]=501
        trace=extra.project(doc,split,ref,include_diagnostic=True)
        self.assertEqual(trace["rows"],[])
        self.assertEqual(trace["leg_candidates"],[{
            "enchant_id":102,
            "status":"EXACT_HIGHEST_PHYSICAL_CRAFTING_RANK_UNPROVEN",
            "quality_rejection_reason":"COMMON_CRAFTING_DATA_ID_MISSING_OR_AMBIGUOUS"}])
        # V1023: direct effect-53 links carry no CraftingDataID. The
        # independently pinned DBC spell ID for each rank supplies the
        # missing exact relationship without comparing spell magnitudes.
        direct=copy.deepcopy(physical)
        direct_row=direct["supplemental_gear_effects_source_only"]["rows"][0]
        direct_rank=direct_row["raw_rank_component_evidence"]
        for n,match in enumerate(direct["additional_enchants_unadmitted"],1):
            item=match["physical_items"][0]
            item.update(exact_join="WAGO_53_DIRECT_TO_SIMC_ID",
                crafting_data_id=None,quality_rank_wago=None,wago_quality_row_id=None,
                apply_spell_id=600+n,item_effect_id=700+n,item_effect_trigger_type=0,
                item_class=8,item_subclass=8)
            direct_rank["by_source_rank"][n-1]["id_spell"]=600+n
        # A rank-dependent driver can differ (e.g. mana effect); this is
        # source family selection, not independent effect certification.
        direct_rank.update(status="SOURCE_COMPONENT_KIND_OR_SPELL_DRIVER_NEEDS_REVIEW",
                           source_same_component_types_and_ids=False,
                           source_id_spell_identical=False)
        direct_result=extra.project(doc,direct,ref,include_diagnostic=True)
        self.assertEqual([r["enchant_id"] for r in direct_result["rows"]],[102])
        self.assertEqual(direct_result["scroll_item_ids"],{"102":202})
        self.assertEqual(direct_result["rows"][0]["verified_fixed_E"],dict.fromkeys(extra.STATS,0))
        self.assertNotEqual(direct_result["rows"][0]["quality_source_sha256"],
                            result["rows"][0]["quality_source_sha256"])
        self.assertEqual(direct_result["leg_candidates"],[
            {"enchant_id":102,"status":"PROJECTED_REGISTERABLE"}])
        for change in ("wrong_spell","missing_rank","mixed_link","shared_item",
                       "wrong_trigger","wrong_expansion","wrong_class","different_scope",
                       "ambiguous_rank","alias_other_family","missing_spell_evidence"):
            with self.subTest(direct_rejection=change):
                altered=copy.deepcopy(direct)
                linked=altered["additional_enchants_unadmitted"]
                p=linked[0]["physical_items"][0]
                evidence=altered["supplemental_gear_effects_source_only"]["rows"][0]["raw_rank_component_evidence"]
                if change=="wrong_spell":p["apply_spell_id"]=999
                elif change=="missing_rank":linked.pop(0)
                elif change=="mixed_link":linked[0]["physical_items"]=copy.deepcopy(physical["additional_enchants_unadmitted"][0]["physical_items"])
                elif change=="shared_item":p["item_id"]=202
                elif change=="wrong_trigger":p["item_effect_trigger_type"]=1
                elif change=="wrong_expansion":p["expansion_id"]=10
                elif change=="wrong_class":p["item_subclass"]=9
                elif change=="different_scope":evidence["source_same_scaling_and_use_conditions"]=False
                elif change=="ambiguous_rank":linked.append(copy.deepcopy(linked[0]))
                elif change=="alias_other_family":
                    alias=copy.deepcopy(linked[0]);alias["enchant_id"]=999
                    alias["simc_source_rows"][0].update(enchant_id=999,simc_token="other")
                    linked.append(alias)
                elif change=="missing_spell_evidence":evidence["by_source_rank"][0].pop("id_spell")
                self.assertEqual(extra.project(doc,altered,ref)["rows"],[])
        # A physically linked high candidate absent from classification must
        # not be confused with an intentionally omitted lower source rank.
        omitted=copy.deepcopy(physical)
        omitted["supplemental_gear_effects_source_only"].update(rows=[],candidate_count=0)
        trace=extra.project(doc,omitted,ref,include_diagnostic=True)
        self.assertEqual(trace["rows"],[])
        self.assertEqual(trace["physical_leg_candidates"][1]["status"],
                         "HIGHEST_SOURCE_NOT_CLASSIFIED")
        legacy=copy.deepcopy(physical)
        legacy.pop("additional_dps_gear_highest_source_rank_candidate_ids")
        self.assertEqual(extra.project(doc,legacy,ref,include_diagnostic=True)
                         ["physical_leg_candidates"][0]["status"],
                         "HIGHEST_SOURCE_ROSTER_UNAVAILABLE")
        incomplete=copy.deepcopy(physical)
        incomplete["additional_enchants_unadmitted"].pop(0)
        self.assertEqual(extra.project(doc,incomplete,ref)["rows"],[])
        self.assertEqual(extra.project(doc,incomplete,ref,include_diagnostic=True)
                         ["physical_leg_candidates"][0]["status"],
                         "RANK_ROSTER_SCOPE_OR_SOURCE_DIRECTION_UNPROVEN")
        unknown=copy.deepcopy(physical)
        unknown["supplemental_gear_effects_source_only"]["rows"][0]["unknown_components"]=[{}]
        self.assertEqual(extra.project(doc,unknown,ref)["rows"],[])
        bad_slot=copy.deepcopy(physical)
        bad_slot["supplemental_gear_effects_source_only"]["rows"][0]["source_slot"]["slot_group"]="head"
        self.assertEqual(extra.project(doc,bad_slot,ref)["rows"],[])
        weaker=copy.deepcopy(physical)
        weaker["supplemental_gear_effects_source_only"]["rows"][0]["raw_rank_component_evidence"]["status"]="SOURCE_SELECTED_RANK_RAW_COMPONENT_NOT_NONINFERIOR"
        self.assertEqual(extra.project(doc,weaker,ref)["rows"],[])
        # No additional registration is needed only with a complete source
        # roster that is already covered; a missing classifier is not proof.
        no_classification=copy.deepcopy(physical)
        no_classification["additional_dps_gear_highest_source_rank_candidate_count"]=1
        no_classification["supplemental_gear_effects_source_only"].update(rows=[],candidate_count=0)
        with (mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True),
              mock.patch.object(extra,"_contract",return_value={"root":pathlib.Path(".")}),
              mock.patch.object(extra,"read",return_value=None),
              mock.patch.object(extra,"_physical_ref",return_value=ref),
              mock.patch.object(extra,"_physical",return_value=no_classification)):
            pending=extra.refresh(pathlib.Path("."),doc,{})
            self.assertEqual(pending["status"],"SUPPLEMENTAL_ENCHANTS_PENDING")
            self.assertEqual(pending["pending_ids"],[102])
            covered={**doc,"published_verified_options":result["rows"]}
            self.assertEqual(extra.refresh(pathlib.Path("."),covered,{})["status"],
                             "SUPPLEMENTAL_ENCHANTS_NOT_REQUIRED")
            no_classification.pop("additional_dps_gear_highest_source_rank_candidate_ids")
            self.assertEqual(extra.refresh(pathlib.Path("."),covered,{})["reason"],
                             "SUPPLEMENTAL_ENCHANT_HIGHEST_SOURCE_ROSTER_UNAVAILABLE")
        # Exercise the original sealed source, v217 attachment and v212
        # selected-registration consumer, not just the pure projector.
        import v217_stage_execution_engine as stage
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            sid="fresh-v583-enchant-join-"+"a"*20
            rel="source/v583_permanent_join_"+"a"*20+".json"
            source=stage.execute_stage(root=root,stage_id=sid,
                stage_version="v583-source-only-join-v1",inputs={"test":True},
                outputs={"candidate":rel},
                execute=lambda:stage._atomic_write(root/rel,json.dumps(physical).encode("utf8")))
            source_ref={"source_stage":source}
            path=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir();path.write_text(json.dumps(doc),encoding="utf8")
            original=path.read_bytes()
            with mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True):
                first=extra.refresh(root,doc,source_ref)
                self.assertEqual(first["status"],"SUPPLEMENTAL_ENCHANTS_REGISTERED",first)
                selected=manifest.recovered_enchant_for_selection(path,doc,102)
                self.assertTrue(selected["supplemental"])
                self.assertEqual(selected["rows"][0]["verified_fixed_E"],dict.fromkeys(extra.STATS,0))
                reused=extra.refresh(root,doc,source_ref)
                self.assertEqual(reused["status"],"SUPPLEMENTAL_ENCHANTS_REUSED")
                self.assertEqual(reused["pending_ids"],[])
                observed=extra.diagnose(root,doc)
                self.assertEqual(observed["status"],"SOURCE_DIAGNOSTIC_COMPLETE")
                self.assertEqual(observed["published_supplemental_leg_ids"],[102])
                self.assertEqual(observed["physical_leg_candidates"],diagnostic["physical_leg_candidates"])
                self.assertEqual(observed["native_calls"],0)
                self.assertEqual(observed["network_calls"],0)
                self.assertEqual(path.read_bytes(),original)
                registry_path=next(root.glob("source/supplemental-enchant-install-*.json"))
                registry_path.write_text("{}",encoding="utf8")
                self.assertIsNone(manifest.recovered_enchant_for_selection(path,doc,102))

        # The direct-link path must use the same immutable attachment and
        # selected-enchant consumer, not only a pure projection.
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            sid="fresh-v583-enchant-join-"+"b"*20
            rel="source/v583_permanent_join_"+"b"*20+".json"
            source=stage.execute_stage(root=root,stage_id=sid,
                stage_version="v583-source-only-join-v1",inputs={"test":True},
                outputs={"candidate":rel},
                execute=lambda:stage._atomic_write(root/rel,json.dumps(direct).encode("utf8")))
            path=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir();path.write_text(json.dumps(doc),encoding="utf8")
            original=path.read_bytes()
            with mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True):
                registered=extra.refresh(root,doc,{"source_stage":source})
                self.assertEqual(registered["status"],"SUPPLEMENTAL_ENCHANTS_REGISTERED",registered)
                selected=manifest.recovered_enchant_for_selection(path,doc,102)
                self.assertTrue(selected["supplemental"])
                self.assertEqual(selected["registry"]["scroll_item_ids"],{"102":202})
                self.assertEqual(extra.refresh(root,doc,{"source_stage":source})["status"],
                                 "SUPPLEMENTAL_ENCHANTS_REUSED")
                self.assertEqual(extra.diagnose(root,doc)["published_supplemental_leg_ids"],[102])
                self.assertEqual(path.read_bytes(),original)

        # Simulate a pre-V1023 partial attachment. Keep the already
        # registered 301 family and add only the newly provable 53 family.
        combined=copy.deepcopy(physical)
        second=copy.deepcopy(direct)
        for match in second["additional_enchants_unadmitted"]:
            match["enchant_id"]+=10
            rank=match["simc_source_rows"][0]
            rank.update(enchant_id=match["enchant_id"],simc_token="other_direct_family")
            item=match["physical_items"][0]
            item.update(item_id=item["item_id"]+10)
        second_row=second["supplemental_gear_effects_source_only"]["rows"][0]
        second_row.update(enchant_id=112,simc_token="other_direct_family",
                          physical_item_ids=[212])
        for evidence in second_row["raw_rank_component_evidence"]["by_source_rank"]:
            evidence["enchant_id"]+=10
        combined["additional_enchants_unadmitted"]+=second["additional_enchants_unadmitted"]
        combined["supplemental_gear_effects_source_only"]["rows"].append(second_row)
        combined["supplemental_gear_effects_source_only"]["candidate_count"]=2
        combined["additional_dps_gear_highest_source_rank_candidate_ids"]=[102,112]
        combined["additional_dps_gear_highest_source_rank_candidate_count"]=2
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            sid="fresh-v583-enchant-join-"+"c"*20
            rel="source/v583_permanent_join_"+"c"*20+".json"
            source=stage.execute_stage(root=root,stage_id=sid,
                stage_version="v583-source-only-join-v1",inputs={"test":True},
                outputs={"candidate":rel},
                execute=lambda:stage._atomic_write(root/rel,json.dumps(combined).encode("utf8")))
            path=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir();path.write_text(json.dumps(doc),encoding="utf8")
            with mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True):
                with mock.patch.object(extra,"_direct_rank_quality",return_value=None):
                    first=extra.refresh(root,doc,{"source_stage":source})
                self.assertEqual(first["registered"],1)
                self.assertEqual(first["pending_ids"],[112])
                original=extra.read(root,doc)
                base_path=root/extra._contract(root,doc)["outputs"]["registry"]
                base_bytes=base_path.read_bytes()
                installed_bytes=path.read_bytes()
                refreshed=extra.refresh(root,doc,{"source_stage":source})
                self.assertEqual(refreshed["status"],"SUPPLEMENTAL_ENCHANTS_REGISTERED")
                self.assertEqual(refreshed["registered"],2)
                self.assertEqual(refreshed["pending_ids"],[])
                registrations=extra.optional_registrations(root,doc)
                self.assertEqual(len(registrations),2)
                self.assertEqual(registrations[0],original)
                self.assertEqual([r["enchant_id"] for r in registrations[1]["rows"]],[112])
                self.assertEqual(registrations[1]["registry"]["scroll_item_ids"],{"112":212})
                self.assertNotEqual(original["registry_sha256"],registrations[1]["registry_sha256"])
                selected=manifest.recovered_enchants_for_selection(path,doc,{102,112})
                self.assertEqual(selected[102],original)
                self.assertEqual(selected[112],registrations[1])
                self.assertEqual(extra.diagnose(root,doc)["published_supplemental_leg_ids"],[102,112])
                with mock.patch.object(extra,"_physical",side_effect=AssertionError("no repeat source parse")):
                    reused=extra.refresh(root,doc,{"source_stage":source})
                self.assertEqual(reused["status"],"SUPPLEMENTAL_ENCHANTS_REUSED")
                self.assertEqual(reused["registered"],2)
                self.assertEqual(base_path.read_bytes(),base_bytes)
                self.assertEqual(path.read_bytes(),installed_bytes)
                addition_path=root/extra._addition_contract(root,doc,original)["outputs"]["registry"]
                addition_path.write_text("{}",encoding="utf8")
                self.assertEqual(extra.optional_registrations(root,doc),[original])
                self.assertEqual(manifest.recovered_enchants_for_selection(path,doc,{102,112}),{102:original})
                pending=extra.refresh(root,doc,{"source_stage":source})
                self.assertEqual(pending["status"],"SUPPLEMENTAL_ENCHANTS_PENDING")
                self.assertEqual(pending["registered"],1)
                self.assertEqual(pending["pending_ids"],[112])
                self.assertEqual(base_path.read_bytes(),base_bytes)

    def test_v1023_exact_six_leg_rank_families_replay(self):
        """Source tuple regression, not an installed PC receipt or Native run.

        The 12 relevant generated rows in the existing historical fixture
        were independently compared with the exact 71263 pinned upstream
        tables and found identical. Reuse the excerpt instead of duplicating
        it. Physical tuples are public item/apply-spell IDs from the actual
        71263 effect-53 source; only the surrounding v584/v212 seal and
        E0 classification envelope here are a test fixture.
        """
        import v211_enchant_source_effect_classification as classify
        import v996_supplemental_enchant_registration as extra
        fixture=json.loads((ROOT/"tests"/"fixtures"/
            "p1_v585_70783_linked_enchant_quality_pinned_source_excerpt.json").read_text("utf8"))
        rows=classify.parse_permanent("\n".join(fixture["permanent_enchant_rows"])+"\n")
        physical_tuples={
            7934:(240094,1229437,208457),7935:(240133,1229442,208542),
            7936:(240154,1229453,208607),7937:(240155,1229454,208608),
            7938:(240156,1229456,208609),7939:(240157,1229457,208610),
            8158:(244640,1243975,211474),8159:(244641,1243976,211475),
            8160:(244644,1243977,211478),8161:(244645,1243978,211479),
            8162:(244642,1243979,211476),8163:(244643,1243980,211477)}
        dbc=classify.parse_dbc_rows(
            "\n".join(fixture["spell_item_enchantment_rows"])+"\n",set(physical_tuples))
        masks=("item_class","inventory_type_mask","item_subclass_mask")
        families={};links=[]
        for eid,(iid,spell,effect) in physical_tuples.items():
            self.assertEqual(len(rows[eid]),1)
            row=rows[eid][0]
            families.setdefault((row["token"],*(row[k] for k in masks)),[]).append(row)
            self.assertEqual(dbc[eid]["id_spell"],spell)
            links.append({"enchant_id":eid,
                "scope":"DPS_EQUIPMENT_PERMANENT_CANDIDATE_UNADMITTED",
                "simc_source_rows":[{"enchant_id":eid,"quality_rank":row["quality_rank"],
                    "simc_token":row["token"],**{k:row[k] for k in masks}}],
                "physical_items":[{"item_id":iid,"expansion_id":11,
                    "apply_spell_id":spell,"item_effect_id":effect,
                    "item_class":8,"item_subclass":8,"item_effect_trigger_type":0,
                    "crafting_data_id":None,"quality_rank_wago":None,
                    "wago_quality_row_id":None,"exact_join":"WAGO_53_DIRECT_TO_SIMC_ID"}]})
        high=[];classified=[]
        for family in families.values():
            ordered=sorted(family,key=lambda row:-row["quality_rank"])
            top=ordered[0];eid=top["enchant_id"];high.append(eid)
            evidence=classify.source_rank_component_comparison(
                ordered,dbc,eid,{"ITEM_ENCHANTMENT_STAT":5,"ITEM_ENCHANTMENT_RESISTANCE":4})
            classified.append({"enchant_id":eid,"simc_token":top["token"],
                "quality_rank_simc":top["quality_rank"],
                "source_class_and_masks":{k:top[k] for k in masks},
                "source_slot":{"slot_group":"legs","status":"SOURCE_MASK_RESOLVED"},
                "physical_item_ids":[physical_tuples[eid][0]],
                "static_E_source_status":"NO_STATIC_CHMV_COMPONENT_IN_SIMC_DBC",
                "static_chmv_present":False,"unknown_components":[],
                "static_components":[{"category":"PRIMARY_ATTRIBUTE"}],"spell_effects":[],
                "selection_status":"SUPPLEMENTAL_SOURCE_ONLY_NOT_USER_PUBLISHED",
                "ui_selectable":False,"raw_rank_component_evidence":evidence})
        build="12.1.7.71263";rev="97d849844a057a9b8ae7ce947f7cfde994ebd313"
        physical={"game_build":build,"simc_revision":rev,"expansion_id":11,
            "status":"PERMANENT_ENCHANT_EXACT_WAGO_SIMC_SOURCE_ONLY",
            "source_only":True,"automatic_ui_promotion":False,"matches":[],
            "additional_enchants_unadmitted":links,
            "additional_dps_gear_highest_source_rank_candidate_ids":sorted(high),
            "additional_dps_gear_highest_source_rank_candidate_count":len(high),
            "supplemental_gear_effects_source_only":{
                "status":"SUPPLEMENTAL_DPS_ENCHANT_EFFECTS_CLASSIFIED_UNADMITTED",
                "game_build":build,"simc_revision":rev,"source_only":True,"ui_selectable":False,
                "candidate_count":len(classified),"rows":classified}}
        doc={"game_build":build,"simc_revision":rev,"manifest_sha256":"c"*64,
             "published_verified_options":[]}
        result=extra.project(doc,physical,{"receipt_sha256":SHA},include_diagnostic=True)
        expected=[7935,7937,7939,8159,8161,8163]
        self.assertEqual([r["enchant_id"] for r in result["rows"]],expected)
        self.assertEqual(result["pending_ids"],[])
        self.assertEqual(result["scroll_item_ids"],{str(eid):physical_tuples[eid][0] for eid in expected})
        self.assertTrue(all(r["verified_fixed_E"]==dict.fromkeys(extra.STATS,0)
                            and r["highest_verified_quality_rank"]==2 for r in result["rows"]))
        # The Arcanoweave family has rank-dependent spell drivers; the
        # direct-apply source proof does not falsely require identical ones.
        mana=next(r for r in classified if r["enchant_id"]==7937)
        self.assertFalse(mana["raw_rank_component_evidence"]["source_id_spell_identical"])

    def test_v995_existing_install_refresh_shared_by_menu_and_runtime(self):
        import v995_optional_consumable_refresh as refresh
        import v217_stage_execution_engine as stage
        old=self.registry([exact_row("potion",103,"potion_3",3,"spell:22")])
        source=self.source([exact_row("potion",103,"potion_3",3,"spell:22"),
                            exact_row("potion",104,"other_potion_2",2,"spell:23")])
        doc={"installed_optional_consumables":old,"game_build":BUILD,
             "simc_revision":REV,"manifest_sha256":"c"*64,
             "source_catalog_manifest_sha256":"d"*64,"target_ilevel":334}
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            path=root/"_fresh_season_sources"/("wago_"+BUILD)/"fresh_source"/(
                "v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(doc),encoding="utf8")
            original=path.read_bytes()
            with (mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True),
                  mock.patch.object(refresh,"_collected_from_existing",return_value={}) as parents,
                  mock.patch.object(refresh.join,"_fresh_v680_source_owned_food_potion",
                                    return_value=source) as project):
                first=refresh.refresh(path,doc,{})
                self.assertEqual(first["status"],"OPTIONAL_CONSUMABLE_REFRESH_READY",first)
                self.assertEqual(first["new_counts"]["potion"],2)
                self.assertEqual(first["native_calls"],0)
                menu=web_api._v680_public_installed_optional_choices(doc,root=root)
                self.assertIn("other_potion_2",menu["potion"])
                self.assertEqual(menu["installed_manifest_sha256"],doc["manifest_sha256"])
                controls=sessions.standard_controls(("mage","frost"))
                controls["consumable_choices"]["potion"]="other_potion_2"
                user=sessions.user_scenario(controls)
                self.assertEqual(profile._verified_fresh_season_consumables(
                    user,installed_environment=doc,installed_path=path)["potion"],"other_potion_2")
                self.assertEqual(refresh.refresh(path,doc,{})["status"],
                                 "OPTIONAL_CONSUMABLE_REFRESH_REUSED")
                parents.assert_called_once();project.assert_called_once()
                self.assertEqual(path.read_bytes(),original)
                attachment=next(path.parent.parent.glob("source/fresh-v995-optional-*.json"))
                attachment.write_text("{}",encoding="utf8")
                self.assertNotIn("other_potion_2",
                    web_api._v680_public_installed_optional_choices(doc,root=root)["potion"])
                with self.assertRaisesRegex(Exception,"OPTIONAL_CONSUMABLE_NOT_INSTALLED"):
                    profile._verified_fresh_season_consumables(
                        user,installed_environment=doc,installed_path=path)
                self.assertEqual(path.read_bytes(),original)

    def test_v995_missing_legacy_snapshot_is_optional_no_extra_io(self):
        import v995_optional_consumable_refresh as refresh
        with mock.patch.object(refresh.manifests,"read_json",
                side_effect=AssertionError("NO_LEGACY_EXTRA_IO")) as read:
            for snapshot in ({}, {"fresh_lazy_full_pinned_simc_item_source":None},
                             {"source_compilation":{}}):
                status=refresh.refresh_for_snapshot(".",BUILD,"c"*64,334,snapshot)
                self.assertEqual(status["status"],"OPTIONAL_CONSUMABLE_REFRESH_PENDING")
                self.assertFalse(status["budget_rebuilt"])
            read.assert_not_called()

    def test_v995_incomplete_source_does_not_remove_verified_choices(self):
        import v995_optional_consumable_refresh as refresh
        old=self.registry([exact_row("potion",103,"potion_3",3,"spell:22")])
        doc={"installed_optional_consumables":old,"game_build":BUILD,
             "simc_revision":REV,"manifest_sha256":"c"*64,
             "source_catalog_manifest_sha256":"d"*64}
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)/("wago_"+BUILD)
            path=root/"fresh_source"/("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            path.parent.mkdir(parents=True)
            with (mock.patch.object(manifest,"verify_fresh_installed_environment",return_value=True),
                  mock.patch.object(refresh,"_collected_from_existing",return_value={}),
                  mock.patch.object(refresh.join,"_fresh_v680_source_owned_food_potion",
                                    return_value=self.source([]))):
                result=refresh.refresh(path,doc,{})
                self.assertEqual(result["status"],"OPTIONAL_CONSUMABLE_REFRESH_PENDING")
                self.assertEqual(refresh.effective_registry(path,doc),old)
                self.assertFalse(list(root.glob("source/fresh-v995-optional-*.json")))

    def test_ui_and_runtime_consumers_share_same_installed_projection(self):
        built=self.registry([
            exact_row("food",102,"food_3",3,"spell:11"),
            exact_row("potion",103,"potion_3",3,"spell:22")])
        doc={"installed_optional_consumables":built}
        with mock.patch.object(profile.installed_manifest,
                               "verify_fresh_installed_environment",
                               return_value=True):
            approved=profile.current_season_approved_optional_choices(doc)
            self.assertEqual(approved["food"],["source_default","food_3"])
            self.assertEqual(approved["potion"],["source_default","potion_3"])
            controls=sessions.standard_controls(("mage","frost"))
            controls["consumable_choices"]={
                **controls["consumable_choices"],
                "food":"food_3","potion":"potion_3"}
            user=sessions.user_scenario(controls)
            self.assertEqual(
                profile._verified_fresh_season_consumables(
                    user,installed_environment=doc),
                {"food":"food_3","potion":"potion_3",
                 "augmentation":"disabled"})
            invalid=copy.deepcopy(user)
            invalid["consumable_choices"]["food"]="food_1"
            with self.assertRaisesRegex(
                    Exception,"FRESH_SEASON_OPTIONAL_CONSUMABLE_NOT_INSTALLED"):
                profile._verified_fresh_season_consumables(
                    invalid,installed_environment=doc)

    def test_v775_default_recommendations_require_reviewed_revision_and_exact_menu(self):
        doc={"game_build":BUILD,
             "simc_revision":"9933ffb946fb55b1fa66657b848f519ac19006e1"}
        approved={"food":["source_default","harandar_celebration",
                          "silvermoon_parade","blooming_feast","royal_roast"],
                  "potion":["source_default","lights_potential_2",
                            "potion_of_recklessness_2","liquid_luster_2"]}
        selected=web_api._v775_source_optional_defaults(doc,approved)
        self.assertEqual(len(selected),26)
        self.assertTrue(all(set(row)=={"food","potion"}
                            for row in selected.values()))
        self.assertEqual(selected["mage/frost"],
            {"food":"silvermoon_parade","potion":"potion_of_recklessness_2"})
        self.assertEqual(selected["warlock/affliction"]["potion"],"liquid_luster_2")
        self.assertNotIn("evoker/augmentation",selected)
        self.assertEqual(web_api._v775_source_optional_defaults(
            {**doc,"simc_revision":"a"*40},approved),{})
        self.assertEqual(web_api._v775_source_optional_defaults(
            doc,{"food":["source_default"],"potion":["source_default"]}),{})
        missing=web_api._v775_source_optional_defaults(
            doc,{**approved,"potion":["source_default","lights_potential_2"]})
        self.assertEqual(missing["mage/frost"],{"food":"silvermoon_parade"})

    def test_v777_generic_dbc_default_is_revision_scoped_not_arbitrary_name(self):
        """Exact physical source + generated DBC + reviewed APL input."""
        rev="9933ffb946fb55b1fa66657b848f519ac19006e1"
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            candidates=root/"physical.json"
            handlers=root/"handlers.json"
            ids=[501,502,503,504,505,506]
            candidates.write_text(json.dumps({
                "game_build":BUILD,"source_only":True,
                "items":[{"item_id":i,"kind":"potion",
                    "on_use_spell_ids":[1501 if i in (501,503,506) else i+1000],
                    "source_status":"EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"}
                    for i in ids]}),encoding="utf8")
            collected={
                "expected_game_build":BUILD,
                "fresh_optional_food_potion_wago_effects":{
                    "status":"FOOD_POTION_WAGO_USE_SPELLS_SOURCE_READY",
                    "candidate_path":str(candidates),
                    "source_stage":{"receipt_sha256":"1"*64}},
                "fresh_food_potion_item_sources":{
                    "simc_effect_source_receipt_path":str(handlers),
                    "source_stage":{"receipt_sha256":"2"*64}},
                "fresh_lazy_full_pinned_simc_item_source":{
                    "source_dir":str(root),"receipt_sha256":"3"*64}}
            for revision in (rev,REV):
                handlers.write_text(json.dumps({
                    "schema":fresh_build.simc_effect_candidates.SCHEMA,
                    "source":{"commit":revision},"candidates":{}}),encoding="utf8")
                meta={"game_build":BUILD,"simc_revision":revision,
                      "source_receipt_sha256":"4"*64,
                      "selection_mode":"EXACT_REQUESTED_IDS_ALLOW_MISSING",
                      "items":[{"item_id":i,"name":name,
                           "class_id":0,"subclass_id":1,"inventory_type":0,
                           "crafting_quality":rank}
                        for i,name,rank in (
                           (501,"Light's Potential",2),
                           (502,"Random Mana Potion",2),
                           (503,"Light's Potential",1),
                           (504,"Liquid Luster",2),
                           (505,"Light's Potential",3),
                           (506,"Other Potion",1))]}
                meta["consumable_parser_name_rows"]=[
                    {k:row[k] for k in ("item_id","name","subclass_id",
                                        "crafting_quality")}
                    for row in meta["items"]]
                with mock.patch.object(fresh_build.simc_item_metadata,
                                      "from_seed",return_value=meta):
                    source=fresh_build._fresh_v680_source_owned_food_potion_uncached(
                        collected=collected,compilation={
                            "stage_root":str(root),"simc_revision":revision})
                self.assertEqual([row["physical_item_id"] for row in source["rows"]],
                                 [501,503,504] if revision==rev else [])
                if revision==rev:
                    self.assertEqual(source["rows"][0]["effect_identity"],
                                     "simc:reviewed_apl_input:spell:1501")
                    self.assertEqual(source["rows"][0]["simc_input_token"],
                                     "lights_potential_2")
                    projected=manifest.project_fresh_optional_consumables(
                        game_build=BUILD,simc_revision=revision,source=source)
                    self.assertEqual(projected["categories"]["potion"][
                        "quality_comparison_pending_item_ids"],[501,503])
                    self.assertEqual([r["item_id"] for r in
                        projected["categories"]["potion"]["options"]],[504])

    def test_actual_user_ui_consumes_only_the_exact_installed_source(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const sha="a".repeat(64);
state.options={};
state.defaultOptionalChoices={food:["source_default"],potion:["source_default"],augmentation:["source_default"]};
state.optionalAuto={food:true,potion:true};
setFields({spec:"mage/frost",food:"source_default",potion:"source_default",augmentation:"source_default"});
refreshDefaultConsumableSummaries=()=>applyOptionalAutoDefaults();
const exact={source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
 installed_manifest_sha256:sha,installed_optional_consumable_choices:{
 schema:"v113_current_season_optional_consumables_v1",installed_manifest_sha256:sha,
 source_default_simc_token:"disabled",food:["source_default","food_3"],
 potion:["source_default","potion_3"],augmentation:["source_default"],
 recommended_tokens_by_spec:{"mage/frost":{food:"food_3",potion:"potion_3"}},
 items:[{kind:"food",simc_token:"food_3",label:"English food",
  official_name_ko:"영웅의 식사",official_effect_ko:"주능력치 +50"},
 {kind:"potion",simc_token:"potion_3",label:"English potion",
  official_name_ko:"특급 전투 물약",official_effect_ko:"가속 증가 / 받는 피해 증가"}]}};
syncInstalledOptionalConsumables(exact);
assert.deepEqual(Array.from(node("food").options,x=>x.value),["source_default","food_3"]);
assert.equal(node("food").options[1].textContent,"영웅의 식사 · 기본값");
assert.equal(node("food").options[1].dataset.choiceDetail,"주능력치 +50");
assert.equal(node("potion").options[1].textContent,"특급 전투 물약 · 기본값");
assert.equal(node("potion").options[1].dataset.choiceDetail,"가속 증가 / 받는 피해 증가");
assert.equal(node("food").value,"food_3");
assert.equal(node("potion").value,"potion_3");
const tradeoff=JSON.parse(JSON.stringify(exact));
tradeoff.installed_optional_consumable_choices.potion=["source_default","potion_2","potion_3"];
const p=tradeoff.installed_optional_consumable_choices.items[1];
p.quality=3;
tradeoff.installed_optional_consumable_choices.items.push({...p,simc_token:"potion_2",quality:2});
syncInstalledOptionalConsumables(tradeoff);
assert.deepEqual(Array.from(node("potion").options,x=>x.value),["source_default","potion_2","potion_3"]);
assert.equal(node("potion").options[1].textContent,"특급 전투 물약 · 품질 2");
assert.equal(node("potion").options[2].textContent,"특급 전투 물약 · 품질 3 · 기본값");
assert.equal(node("potion").options[1].dataset.choiceDetail,"가속 증가 / 받는 피해 증가");
assert.equal(node("potion").options[2].dataset.choiceDetail,"가속 증가 / 받는 피해 증가");
const fallback=JSON.parse(JSON.stringify(exact));
fallback.installed_optional_consumable_choices.items=[
 {kind:"food",simc_token:"food_3",label:"English food",official_name_ko:" "},
 {kind:"potion",simc_token:"potion_3",label:"English potion"}];
syncInstalledOptionalConsumables(fallback);
assert.equal(node("food").options[1].textContent,"English food · 기본값");
assert.equal(node("potion").options[1].textContent,"English potion · 기본값");
state.optionalAuto.food=false;node("food").value="source_default";
syncInstalledOptionalConsumables(exact);
assert.equal(node("food").value,"source_default");
node("spec").value="mage/fire";applyOptionalAutoDefaults();
assert.equal(node("potion").value,"source_default");
node("spec").value="mage/frost";applyOptionalAutoDefaults();
assert.equal(node("potion").value,"potion_3");
syncInstalledOptionalConsumables({...exact,installed_manifest_sha256:"b".repeat(64)});
assert.deepEqual(Array.from(node("food").options,x=>x.value),["source_default"]);
assert.equal(node("food").value,"source_default");
assert.equal(exact.installed_optional_consumable_choices.items[0].label,"English food");
""")

    def test_zero_new_http_optional_use_spell_source_reuses_original_wago(self):
        class Response(io.BytesIO):
            status=200
        relation=b"ItemID,ItemEffectID\n201,11\n202,12\n"
        effects=b"ID,SpellID,TriggerType\n11,5001,0\n12,6002,0\n"
        source={
            "schema":"v190_same_build_consumable_item_candidates_v1",
            "source":{"wago_snapshot_build":BUILD},
            "automatic_ui_promotion":False,
            "items":[{
                "item_id":201,"kind":"food","name_enUS":"Royal Roast",
                "ui_selectable":False,"simc_token":"UNRESOLVED"},{
                "item_id":202,"kind":"potion",
                "name_enUS":"Potion of Recklessness",
                "ui_selectable":False,"simc_token":"UNRESOLVED"}]
        }
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            (root/"source").mkdir()
            (root/"source/v254_ItemXItemEffect.csv").write_bytes(relation)
            candidate=root/"source/v282_v190_items.json"
            candidate.write_text(json.dumps(source),encoding="utf8")
            # Real new raw-source seal, not a fabricated effect output
            # on the derived gear receipt.
            from urllib.parse import urlencode
            from runner import v217_stage_execution_engine as stages
            raw_path=root/"source/raw_gear_effect.csv"
            raw_stage=stages.execute_stage(
                root=root,stage_id="season-gear-effect-raw",
                stage_version="same-build-raw-v1",
                inputs={"game_build":BUILD,"source_url":
                    "https://wago.tools/db2/ItemXItemEffect/csv?"+urlencode(
                        {"build":BUILD,"locale":"enUS"})},
                outputs={"raw":"source/raw_gear_effect.csv"},
                execute=lambda:raw_path.write_bytes(relation))
            gear={"source_stage":{"status":"EXECUTED_AND_SEALED",
                "receipt_sha256":"1"*64,
                "output_paths":{"candidate":"source/catalog.json"}},
                "item_effect_relation_source_receipt_sha256":raw_stage["receipt_sha256"]}
            consumables={"candidate_path":str(candidate),"source_stage":{
                "status":"EXECUTED_AND_SEALED","receipt_sha256":"2"*64,
                "stage_id":"fresh-v189-v190-consumable-physical-other"}}
            fetched=[]
            def original_transport(req,timeout):
                fetched.append(req.full_url)
                return Response(effects)
            old=wago_effects.collect(
                stage_root=root,build=BUILD,fresh_gear=gear,
                consumables=consumables,transport=original_transport)
            self.assertEqual(old["status"],
                "ITEM_USE_SPELL_SOURCE_JOINED_UNADMITTED")
            fresh=wago_effects.collect_optional_food_potion_from_existing(
                stage_root=root,build=BUILD,fresh_gear=gear,
                consumables=consumables,item_effect_stage=old)
            self.assertEqual(fresh["status"],
                "FOOD_POTION_WAGO_USE_SPELLS_SOURCE_READY",fresh)
            doc=json.loads(pathlib.Path(fresh["candidate_path"]).read_text())
            self.assertEqual([r["on_use_spell_ids"] for r in doc["items"]],
                             [[5001],[6002]])
            self.assertFalse(fresh["user_choices_installed"])
            self.assertEqual(fresh["network_calls_by_stage"],0)
            self.assertEqual(fresh["native_calls"],0)
            reused=wago_effects.collect_optional_food_potion_from_existing(
                stage_root=root,build=BUILD,fresh_gear=gear,
                consumables=consumables,item_effect_stage=old)
            self.assertEqual(reused["source_stage"]["status"],
                             "REUSED_VERIFIED")
            self.assertEqual(len(fetched),1,
                             "The original v280 fetched once; optional bridge none")
            raw_path.write_bytes(relation+b"tampered")
            blocked=wago_effects.collect(
                stage_root=root,build=BUILD,fresh_gear=gear,
                consumables=consumables,transport=original_transport)
            self.assertEqual(blocked["status"],"ITEM_USE_SPELL_SOURCE_PENDING")
            self.assertEqual(blocked["reason"],"STAGE_OUTPUT_HASH_MISMATCH")
            self.assertEqual(len(fetched),1)

    def test_one_original_environment_build_links_wago_and_pinned_simc_source(self):
        """Synthetic zero-source seam: Wago IDs/spells + SimC handlers/DBC.

        This tests generic source wiring, not a real 70961 SimC item
        acceptance receipt or permission to invent an effect family.
        """
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            (root/"source").mkdir()
            observed={"schema":"v680_optional_food_potion_wago_source_v1",
                "game_build":BUILD,"source_only":True,
                "items":[
                    {"item_id":201,"kind":"food","on_use_spell_ids":[5001],
                     "source_status":"EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"},
                    {"item_id":202,"kind":"food","on_use_spell_ids":[5001],
                     "source_status":"EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"},
                    {"item_id":203,"kind":"potion","on_use_spell_ids":[6002],
                     "source_status":"EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"},
                    {"item_id":204,"kind":"potion","on_use_spell_ids":[6002],
                     "source_status":"EXACT_DB2_ITEM_TO_ON_USE_SPELL_SOURCE_ONLY"}]}
            src=root/"source"/"wago-optional.json"
            src.write_text(json.dumps(observed),encoding="utf8")
            handlers={"schema":fresh_build.simc_effect_candidates.SCHEMA,
                      "source":{"commit":REV},
                      "candidates":{
                        "food":[{"spell_ids":[5001],
                                 "handler":"consumables::food_a",
                                 "implemented":True,
                                 "minimum_game_version":[12,0,0]}],
                        "potion":[{"spell_ids":[6002],
                                   "handler":"consumables::potion_a",
                                   "implemented":True,
                                   "minimum_game_version":[12,0,0]}]}}
            h=root/"source"/"simc-handlers.json"
            h.write_text(json.dumps(handlers),encoding="utf8")
            collected={
                "expected_game_build":BUILD,
                "fresh_optional_food_potion_wago_effects":{
                    "status":"FOOD_POTION_WAGO_USE_SPELLS_SOURCE_READY",
                    "candidate_path":str(src),
                    "source_stage":{"receipt_sha256":"1"*64}},
                "fresh_food_potion_item_sources":{
                    "simc_effect_source_receipt_path":str(h),
                    "source_stage":{"receipt_sha256":"3"*64}},
                "fresh_lazy_full_pinned_simc_item_source":{
                    "source_dir":str(root),
                    "receipt_sha256":"4"*64}}
            comp={"stage_root":str(root),"simc_revision":REV}
            meta={"game_build":BUILD,"simc_revision":REV,
                "source_receipt_sha256":"2"*64,
                "selection_mode":"EXACT_REQUESTED_IDS_ALLOW_MISSING",
                "missing_item_ids":[204],
                "source_matched_item_count":3,
                "items":[
                    {"item_id":201,"name":"Royal Roast",
                     "class_id":0,"subclass_id":5,"inventory_type":0,
                     "crafting_quality":1},
                    {"item_id":202,"name":"Royal Roast",
                     "class_id":0,"subclass_id":5,"inventory_type":0,
                     "crafting_quality":3},
                    {"item_id":203,"name":"Potion of Recklessness",
                     "class_id":0,"subclass_id":1,"inventory_type":0,
                     "crafting_quality":3}]}
            meta["consumable_parser_name_rows"]=[
                {k:row[k] for k in ("item_id","name","subclass_id","crafting_quality")}
                for row in meta["items"]]
            with mock.patch.object(fresh_build.simc_item_metadata,
                                   "from_seed",return_value=meta) as lookup:
                source=fresh_build._fresh_v680_source_owned_food_potion(
                    collected=collected,compilation=comp)
            lookup.assert_called_once_with(
                directory=str(root),item_ids=[201,202,203,204],
                allow_missing=True,include_consumable_parser_names=True)
            # Same sealed Wago/SimC identities: reuse the compact output,
            # never read the large pinned item_data.inc a second time.
            with mock.patch.object(fresh_build.simc_item_metadata,
                                   "from_seed",
                                   side_effect=AssertionError("NO_REPARSE")):
                again=fresh_build._fresh_v680_source_owned_food_potion(
                    collected=collected,compilation=comp)
            self.assertEqual(source,again)
            self.assertEqual(len(source["rows"]),3,
                             "one missing SimC DBC item must not erase three")
            self.assertEqual(
                sorted(r["physical_item_id"] for r in source["rows"]),
                [201,202,203])
            ready=manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=source)
            self.assertEqual(ready["categories"]["food"]["options"],[])
            self.assertEqual(ready["categories"]["food"][
                "quality_comparison_pending_item_ids"],[201,202])
            self.assertEqual(
                [r["item_id"] for r in
                 ready["categories"]["potion"]["options"]],[203])
            self.assertTrue(ready["optional_items_do_not_block_base"])
            # A generated DBC item outside the Wago active-season list
            # can still shadow the new option in SimC's substring parser.
            # The name-only index is transient; the sealed projection
            # excludes that item without discarding independent options.
            # A later matching name cannot shadow the earlier exact row.
            meta["consumable_parser_name_rows"].append({
                "item_id":999,"name":"Old Royal Roast","subclass_id":5,
                "crafting_quality":3})
            with mock.patch.object(fresh_build.simc_item_metadata,
                                   "from_seed",return_value=meta):
                later=fresh_build._fresh_v680_source_owned_food_potion_uncached(
                    collected=collected,compilation=comp)
            self.assertEqual(later["parser_shadowed_item_ids"],[])
            self.assertEqual(later["parser_first_match_item_ids"]["202"],202)
            # Move the same candidate before the selected item: true shadow.
            meta["consumable_parser_name_rows"].insert(
                0,meta["consumable_parser_name_rows"].pop())
            with mock.patch.object(fresh_build.simc_item_metadata,
                                   "from_seed",return_value=meta) as scan:
                shadowed=fresh_build._fresh_v680_source_owned_food_potion_uncached(
                    collected=collected,compilation=comp)
            scan.assert_called_once()
            self.assertEqual(
                sorted(r["physical_item_id"] for r in shadowed["rows"]),
                [201,202,203])
            self.assertEqual(shadowed["parser_shadowed_item_ids"],[202])
            self.assertEqual(shadowed["parser_first_match_item_ids"]["202"],999)
            projected=manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source=shadowed)
            self.assertEqual(projected["categories"]["food"]["options"],[],
                             "Do not replace a shadowed top quality with lower rank")
            self.assertEqual([r["item_id"] for r in
                             projected["categories"]["potion"]["options"]],[203])

    def test_no_native_and_no_separate_approval_engine(self):
        with mock.patch("subprocess.Popen",
                        side_effect=AssertionError("NO_NATIVE")):
            self.registry([exact_row("potion",22,"potion_3",3,"spell:22")])
        code=(ROOT/"runner"/"v216_environment_build_coordinator.py").read_text("utf8")
        self.assertIn("source_owned_optional_consumables",code)
        self.assertIn("source_optional_consumables=compilation.get(",code)
        api=(ROOT/"runner"/"v113_local_web_api.py").read_text("utf8")
        self.assertIn("installed_optional_consumable_choices",api)
        self.assertIn("_v680_preflight_optional_consumables",api)




class NativeDefaultObservationProjection(unittest.TestCase):
    def observation(self):
        return {"schema":"v788_simc_default_observation_v1",
                "game_build":BUILD,"simc_revision":REV,
                "binary_sha256":"c"*64,"weapon_source_receipt_sha256":"d"*64,
                "initialization_sha256":"e"*64,
                "compiled_game_build_verified":True,"character_level":90,
                "observed_defaults":{"mage/fire":{"food":"new_food",
                                      "potion":"unadmitted_potion"}}}

    def test_v975_default_observation_real_code_dependency_scope(self):
        # Exercise the actual transitive scanner, not a source-string test.
        scanner=fresh_build.stage_engine.module_dependency_fingerprint
        seen=[]
        def inspect_closure(paths):
            result=scanner(paths)
            seen.append(result["files"])
            return result
        with mock.patch.object(fresh_build.stage_engine,
                "module_dependency_fingerprint",side_effect=inspect_closure):
            first=fresh_build._v788_profile_default_code_sha256()
            second=fresh_build._v788_profile_default_code_sha256()
        self.assertEqual(first,second)
        self.assertEqual(seen[0],seen[1])
        self.assertNotIn("v216_environment_build_coordinator.py",seen[0])
        self.assertNotIn("v106_user_session_controller.py",seen[0])
        for owner in ("v484_exact_optional_consumable_source_join.py",
                      "v230_simc_item_metadata.py",
                      "v143_specialization_contracts.py",
                      "v055_simc_item_selection.py",
                      "v193_simc_local_updater.py",
                      "v217_stage_execution_engine.py"):
            self.assertIn(owner,seen[0])

    def test_v974_common_default_observation_reused_without_selected_build_execution(self):
        """Real sealed stage: identical selected inputs reuse, misses never run."""
        import v193_simc_local_updater as updater
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            gear=root/"gear.json"; gear.write_text("{}",encoding="utf8")
            binary=root/"simc.exe";binary.write_bytes(b"fixture executable")
            collected={"expected_game_build":BUILD,
                "fresh_ordinary_gear":{"candidate_path":str(gear)},
                "fresh_lazy_full_pinned_simc_item_source":{
                    "receipt_sha256":SHA,"source_dir":str(root)}}
            comp={"stage_root":str(root),"simc_revision":REV}
            kwargs=dict(collected=collected,compilation=comp,
                        binary=binary,target_ilevel=334)
            def observe(**params):
                params["receipt"]["character_level"]=90
                self.assertEqual(params["standard_controls"](("mage","fire")),
                                 {"race":sessions.standard_controls(("mage","fire"))["race"]})
                return {"mage/fire":{"food":"new_food","potion":"new_potion"}}
            with (mock.patch.object(fresh_build.optional_source_join,
                        "current_source_profile_default_weapons",
                        return_value={"specializations":{"mage/fire":{}},
                                      "source_receipt_sha256":SHA,
                                      "missing_specializations":[]}) as weapons,
                  mock.patch.object(updater,"probe_cli") as probe,
                  mock.patch.object(fresh_build.optional_source_join,
                        "extract_simc_profile_defaults",side_effect=observe) as extract,
                  mock.patch.object(fresh_build.stage_engine,
                        "module_dependency_fingerprint",
                        return_value={"sha256":"d"*64}) as fingerprint):
                self.assertIsNone(fresh_build._fresh_v788_profile_default_observation(
                    **kwargs,allow_new=False))
                fingerprint.assert_not_called()
                extract.assert_not_called()
                self.assertFalse((root/".stage_receipts").exists())
                first=fresh_build._fresh_v788_profile_default_observation(**kwargs)
                self.assertEqual(first["status"],"OBSERVED")
                self.assertEqual(first["new_profile_generation_processes"],1)
                files={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
                hit=fresh_build._fresh_v788_profile_default_observation(
                    **kwargs,allow_new=False)
                self.assertEqual(hit["observation"],first["observation"])
                self.assertEqual(hit["stage_status"],"REUSED_VERIFIED")
                self.assertEqual(hit["new_profile_generation_processes"],0)
                # Unused runtime controls must not affect the cache, while
                # changing the actual supplied race must select a different key.
                original_controls=sessions.standard_controls
                with mock.patch.object(sessions,"standard_controls",
                        side_effect=lambda key:{**original_controls(key),
                                                "duration_seconds":999}):
                    unrelated=fresh_build._fresh_v788_profile_default_observation(
                        **kwargs,allow_new=False)
                self.assertEqual(unrelated["observation"],first["observation"])
                with mock.patch.object(sessions,"standard_controls",
                        side_effect=lambda key:{**original_controls(key),
                            **({"race":"blood_elf"} if key==("mage","fire") and
                               original_controls(key)["race"]!="blood_elf" else
                               {"race":"human"} if key==("mage","fire") else {})}):
                    self.assertIsNone(fresh_build._fresh_v788_profile_default_observation(
                        **kwargs,allow_new=False))
                for changed in ({"target_ilevel":335},
                                {"compilation":{**comp,"simc_revision":"f"*40}}):
                    self.assertIsNone(fresh_build._fresh_v788_profile_default_observation(
                        **{**kwargs,**changed},allow_new=False))
                binary.write_bytes(b"different executable")
                self.assertIsNone(fresh_build._fresh_v788_profile_default_observation(
                    **kwargs,allow_new=False))
                binary.write_bytes(files[binary])
                self.assertEqual({p:p.read_bytes() for p in root.rglob("*") if p.is_file()},files)
                # Corrupted cache cannot authorize defaults or execute a retry.
                output=next((root/"source").glob("v788_simc_defaults_*.json"))
                output.write_bytes(b"{}")
                damaged=fresh_build._fresh_v788_profile_default_observation(
                    **kwargs,allow_new=False)
                self.assertIsNone((damaged or {}).get("observation"))
                self.assertEqual(output.read_bytes(),b"{}")
                weapons.assert_called_once()
                probe.assert_called_once()
                extract.assert_called_once()

    def test_current_defaults_flow_only_through_admitted_menu(self):
        source={"game_build":BUILD,"simc_revision":REV,
                "source_receipt_sha256":SHA,
                "rows":[exact_row("food",101,"new_food",0,"spell:101")],
                "native_default_observation":self.observation()}
        installed=manifest.project_fresh_optional_consumables(
            game_build=BUILD,simc_revision=REV,source=source)
        self.assertTrue(manifest.verify_fresh_optional_consumables(
            installed,game_build=BUILD,simc_revision=REV))
        preferences=web_api._v775_source_optional_defaults(
            {"game_build":BUILD,"simc_revision":REV,
             "installed_optional_consumables":installed},
            {"food":["disabled","new_food"],"potion":["disabled"]})
        self.assertEqual(preferences,{"mage/fire":{"food":"new_food"}})

    def test_observation_cannot_cross_source_revision(self):
        observation=self.observation()
        observation["simc_revision"]="f"*40
        with self.assertRaisesRegex(ValueError,"V788_DEFAULT_OBSERVATION_SCOPE_INVALID"):
            manifest.project_fresh_optional_consumables(
                game_build=BUILD,simc_revision=REV,source={
                    "game_build":BUILD,"simc_revision":REV,
                    "source_receipt_sha256":SHA,"rows":[],
                    "native_default_observation":observation})


if __name__=="__main__":
    unittest.main()
