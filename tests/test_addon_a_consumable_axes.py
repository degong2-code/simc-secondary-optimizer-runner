"""Focused source-bound planner and UI projection regressions, no Native."""
import copy
import json
import pathlib
import sys
import tempfile
import sqlite3
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"addons")]
import ssfindout_addon_a as planner
import ssfindout_addon_a_execution as execution
import v113_local_web_api as web
import v218_v098_profile_stage_adapter as stage

A="a"*64
B="b"*64
BASE={"binary":"simc","revision":"deadbee","current_season_product":True,
      "installed_season_game_build":"12.0.0.12345","installed_manifest_sha256":A,
      "user_socket_total":5,"user_special_gem_id":None,
      "controls":{"class":"mage","spec":"fire","race":"human","talents":"abc",
          "ilevel":334,"final_T":1000,"trinket_ids":[11,22],"oil_hands":[],
          "targets":1,"duration_seconds":300,"raid_buffs":True,
          "special_items":[],"embellishments":[],
          "consumable_choices":{"flask":"source_default","food":"source_default",
             "potion":"source_default","augmentation":"source_default",
             "diamond_id":0,"omnium_talents":"source_default"}}}

def install(root,request,user):
    return {"manifest_sha256":request.installed_manifest_sha256,
            "game_build":request.installed_season_game_build,
            "simc_revision":"deadbee","official_G":100,
            "official_F_physical_source":{"physical_item_id":999},
            "official_J_physical_socket_source":{"socket_total":request.user_socket_total,
              "special_gem_id":None if request.installed_manifest_sha256==A else 123,
              "representative_spec":"mage/fire"}}

class ConsumableAxes(unittest.TestCase):
    def axes(self,base=BASE,**kwargs):
        with patch.object(web,"_v680_exact_installed_optional_document",side_effect=install), \
             patch.object(stage,"current_season_approved_optional_choices",return_value={"potion":["source_default","test_potion"]}), \
             patch.object(planner,"_observed_sources",return_value=None):
            return list(planner.iter_start_requests(base,mode="consumables",sessions_root="unused",**kwargs))

    def test_cartesian_exact_requests(self):
        rows=self.axes(gem_variants=[{"special_gem_id":None,"installed_manifest_sha256":A},
                                    {"special_gem_id":123,"installed_manifest_sha256":B}],
                       potion_tokens=["disabled","test_potion"])
        self.assertEqual([r["ordinal"] for r in rows],[1,2,3,4])
        self.assertEqual([(r["start_request"]["installed_manifest_sha256"],
                           r["start_request"]["user_special_gem_id"],
                           r["start_request"]["controls"]["consumable_choices"]["potion"])
                           for r in rows],[(A,None,"disabled"),(A,None,"test_potion"),
                                          (B,123,"disabled"),(B,123,"test_potion")])
        for r in rows:
            expected=copy.deepcopy(BASE["controls"])
            expected["consumable_choices"]["potion"]=r["consumable_variant"]["potion"]
            self.assertEqual(r["controls"],expected)
            self.assertEqual(r["start_request"]["user_socket_total"],5)
            self.assertEqual(r["start_request"]["controls"]["final_T"],1000)

    def test_four_socket_special_gem_axes(self):
        rows=self.axes(base={**BASE,"user_socket_total":4},
                       gem_variants=[{"special_gem_id":None,"installed_manifest_sha256":A},
                                     {"special_gem_id":123,"installed_manifest_sha256":B}],
                       potion_tokens=["disabled","test_potion"])
        self.assertEqual(len(rows),4)
        self.assertEqual([r["start_request"]["user_special_gem_id"] for r in rows],[None,None,123,123])
        self.assertTrue(all(r["start_request"]["user_socket_total"]==4 for r in rows))

    def test_invalid_candidates(self):
        with self.assertRaisesRegex(ValueError,"GEM_LAYOUT_DRIFT"):
            self.axes(gem_variants=[{"special_gem_id":124,"installed_manifest_sha256":B}])
        with self.assertRaisesRegex(ValueError,"POTION_NOT_INSTALLED"):
            self.axes(potion_tokens=["unverified"])
        with self.assertRaisesRegex(ValueError,"POTION_POOL_INVALID"):
            self.axes(potion_tokens=["disabled","disabled"])

    def test_different_gem_proof_same_physical_f_and_per_gem_checkpoint(self):
        variants=[{"special_gem_id":None,"installed_manifest_sha256":A},
                  {"special_gem_id":123,"installed_manifest_sha256":B}]
        rows=self.axes(gem_variants=variants,potion_tokens=["disabled","test_potion"])
        # Independently valid installations can attest the same physical
        # F using different original proof receipts.
        a=install(None,web.LongRunStartRequest.model_validate(BASE),None)
        b=copy.deepcopy(a);b["official_F_physical_source"]["original_F_source_sha256"]="c"*64
        self.assertEqual(planner._gem_fixed_install_scope(a),planner._gem_fixed_install_scope(b))
        b["official_F_physical_source"]["physical_item_id"]=998
        self.assertNotEqual(planner._gem_fixed_install_scope(a),planner._gem_fixed_install_scope(b))
        field=planner.core.bootstrap.entry.JOINT_FIELD
        source=planner.core.bootstrap.entry.JOINT_SOURCE_FIELD
        def actual(row,pin):
            user=planner.core.user_scenario(row["controls"],allow_inherent_variable=True,default_ordinary_combat=True)
            user[field]={"flask":"auto","crafted":{}}
            user[source]=pin
            return user
        with tempfile.TemporaryDirectory() as d:
            folder=pathlib.Path(d)/"campaign"
            execution._create_campaign(folder,iter(rows),mode="consumables",schema=execution.A_SCHEMA)
            with execution._open(folder) as db:
                get=lambda n:db.execute("SELECT * FROM candidates WHERE ordinal=?",(n,)).fetchone()
                execution._record_prepared(db,get(1),"1"*20,actual(rows[0],"a"*64),{})
                execution._record_prepared(db,get(3),"3"*20,actual(rows[2],"b"*64),{})
                with self.assertRaisesRegex(ValueError,"GEM_FLASK_SOURCE_SCOPE_DRIFT"):
                    execution._record_prepared(db,get(2),"2"*20,actual(rows[1],"c"*64),{})
                execution._record_prepared(db,get(2),"2"*20,actual(rows[1],"a"*64),{})
                changed=actual(rows[3],"b"*64);changed["target"]["final_T"]=1234
                with self.assertRaisesRegex(ValueError,"FIXED_EFFECTIVE_SCOPE_DRIFT"):
                    execution._record_prepared(db,get(4),"4"*20,changed,{})
                execution._record_prepared(db,get(4),"4"*20,actual(rows[3],"b"*64),{})

    def test_legacy_fixed_craft_requirement_preserved(self):
        with self.assertRaisesRegex(ValueError,"TWO_FIXED_CRAFT_ROWS_REQUIRED"):
            list(planner.iter_start_requests(BASE,trinket_ids=[11,22],mode="trinkets"))

    def test_campaign_checkpoint(self):
        rows=self.axes(potion_tokens=["disabled","test_potion"])
        with tempfile.TemporaryDirectory() as d:
            folder=pathlib.Path(d)/"campaign"
            self.assertEqual(execution._create_campaign(folder,iter(rows),mode="consumables",schema=execution.A_SCHEMA),2)
            snapshot=execution.campaign_status(folder)
            self.assertEqual(snapshot["counts"]["PENDING"],2)
            self.assertEqual(snapshot["current"]["combination"]["consumable_variant"]["potion"],"disabled")

    def test_advisory_filter_not_unknown_or_mixed(self):
        row={"unknown_components":[],"spell_effects":[],"static_components":[{"item_mod_id":5}]}
        allowed=web._primary_enchant_display_specs(row)
        self.assertIn("mage/fire",allowed)
        self.assertNotIn("warrior/arms",allowed)
        self.assertIsNone(web._primary_enchant_display_specs({**row,"spell_effects":[{}]}))
        loot={"source":"SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE","status":"EXPLICIT_DPS_ROLE_ONLY",
              "spec_ids":[63],"unknown_spec_ids":[]}
        choices=[{"loot_spec_metadata":loot},
                 {"loot_spec_metadata":{**loot,"status":"OVERRIDE_REFERENCE_OR_ROLE_PENDING"}}]
        web._annotate_trinket_primary_loot(choices)
        self.assertIn("mage/fire",loot["primary_loot_dps_specs"])
        self.assertNotIn("warrior/arms",loot["primary_loot_dps_specs"])
        self.assertNotIn("primary_loot_dps_specs",choices[1]["loot_spec_metadata"])

if __name__=="__main__":unittest.main()
