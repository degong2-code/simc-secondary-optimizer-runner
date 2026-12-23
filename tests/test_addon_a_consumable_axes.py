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

    def test_source_only_gem_preparation_reuses_exact_install_and_preserves_draft(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const a='a'.repeat(64),b='b'.repeat(64),c='c'.repeat(64);
const build=f.build;
setFields({"season-game-build":build,"ilevel":"334","spec":"mage/fire",
 "season-target-socket-count":"7","season-existing-special-gem-id":"",
 "season-selected-flask-id":"241324","season-verified-special-gem":"none"});
oilUseIntent=false;
state.seasonGear={...state.seasonGear,season_build:build,installed_manifest_sha256:a};
const base={installed_manifest_sha256:a,special_gem_id:null,socket_total:7,
 flask_item_id:241324,reference_G_track:"general",socket_profile_spec:"mage/fire",
 selected_oil_item_ids_by_hand:{}};
const source=id=>({physical_item_id:id,source_name:"Gem "+id,
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false});
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,
 target_ilevel:334,verified_gem_installs:[base],
 gem_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[source(123),source(124)]}};
const request={controls:{class:"mage",spec:"fire",ilevel:334,final_T:null},
 binary:"simc",revision:"abcdef0",user_socket_total:7,user_special_gem_id:null,
 installed_season_game_build:build,installed_manifest_sha256:a,selected_flask_item_id:241324};
const none={special_gem_id:null,installed_manifest_sha256:a},
 first={special_gem_id:123,installed_manifest_sha256:null},second={special_gem_id:124,installed_manifest_sha256:null};
assert.deepEqual([...gemIntentNames().keys()],[123,124]);
assert.equal(specialGemIntentAvailable(123),true);
assert.equal(matchingInstalledGemVariants().length,1);
let calls=[],reads=0,changed=false,mode="success",pending=[];
api=async(path,{method,payload})=>{
 assert.equal(path,"/api/v1/environment/season-build");assert.equal(method,"POST");
 assert.equal(payload.game_build,build);assert.equal(payload.target_ilevel,334);
 assert.equal(payload.source_target_socket_count,7);assert.equal(payload.socket_profile_spec,"mage/fire");
 assert.equal(payload.selected_flask_item_id,241324);assert.deepEqual(payload.selected_oil_item_ids_by_hand,{});
 assert.equal(payload.prefer_installed_variant,true);
 const id=payload.existing_special_gem_id,sha=id===123?b:c;
 calls.push(id);pending.push({...base,special_gem_id:id,installed_manifest_sha256:sha});
 if(mode==="stale")changed=true;
 return {installed_manifest_sha256:sha,web_environment_scope:{
  environment_ready:mode!=="pending",environment_installed:true,dps_optimization_started:false,
  game_build:build,target_ilevel:334,reference_G_track_requested:"general",
  selected_flask_item_id:241324,selected_oil_item_ids_by_hand:{},
  existing_special_gem_id:mode==="wrong"?999:id,source_target_socket_count:7,socket_profile_spec:"mage/fire"}};
};
refreshInstalledOilLoadouts=async({stillMatches,preserveRequestIntent})=>{
 assert.equal(preserveRequestIntent,true);assert(stillMatches());reads++;
 if(mode!=="not_verified")state.oilCatalog.verified_gem_installs.push(...pending);
 pending=[];
};
const guard=()=>!changed;
assert.deepEqual(await prepareAddonGemLayouts(request,[none],{stillMatches:guard}),[none]);
assert.deepEqual(calls,[]);assert.equal(reads,0);
const result=await prepareAddonGemLayouts(request,[none,first,second],{stillMatches:guard});
assert.deepEqual(result,[none,{special_gem_id:123,installed_manifest_sha256:b},
 {special_gem_id:124,installed_manifest_sha256:c}]);
assert.deepEqual(calls,[123,124]);assert.equal(reads,1);
assert.equal(field("season-existing-special-gem-id"),"");
assert.equal(field("season-verified-special-gem"),"none");
assert.equal(state.seasonGear.installed_manifest_sha256,a);
calls=[];reads=0;
assert.deepEqual(await prepareAddonGemLayouts(request,result,{stillMatches:guard}),result);
assert.deepEqual(calls,[]);assert.equal(reads,0);
await assert.rejects(()=>prepareAddonGemLayouts(request,[first]),/원본 또는 검증 설치본/);
await assert.rejects(()=>prepareAddonGemLayouts(request,[{special_gem_id:999,installed_manifest_sha256:null}]),/원본 또는 검증 설치본/);
assert.equal(calls.length,0);
for(const failure of ["pending","wrong","stale","not_verified"]){
 state.oilCatalog.verified_gem_installs=[base];pending=[];calls=[];reads=0;changed=false;mode=failure;
 await assert.rejects(()=>prepareAddonGemLayouts(request,[first,second],{stillMatches:guard}),
  /미완료|조건이 변경|검증 설치본/);
 assert.equal(calls.length,failure==="not_verified"?2:1);
 assert.equal(reads,failure==="not_verified"?1:0);
}
""")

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

    def test_alternate_weapon_gem_axes_require_exact_form_even_for_original_pin(self):
        base=copy.deepcopy(BASE)
        base["user_socket_total"]=4
        base["controls"]["weapon_form"]="single_two_hand"
        canonical="mage/fire/single_two_hand"
        variants=[{"special_gem_id":None,"installed_manifest_sha256":A},
                  {"special_gem_id":123,"installed_manifest_sha256":B}]
        def documents(root,request,user):
            doc=install(root,request,user)
            scope=doc["official_J_physical_socket_source"]
            scope["representative_spec"]=canonical
            if request.installed_manifest_sha256==A:
                doc["official_J_alternate_four_ordinary_source"]=doc.pop("official_J_physical_socket_source")
            return doc
        def rows(base,documents,variants):
            with patch.object(web,"_v680_exact_installed_optional_document",side_effect=documents), \
                 patch.object(stage,"current_season_approved_optional_choices",return_value={"potion":["test_potion"]}), \
                 patch.object(planner,"_observed_sources",return_value=None):
                return list(planner.iter_start_requests(base,mode="consumables",sessions_root="unused",
                      gem_variants=variants,potion_tokens=["test_potion"]))
        self.assertEqual(len(rows(base,documents,variants)),2)
        self.assertTrue(all(row["controls"]["weapon_form"]=="single_two_hand"
                            for row in rows(base,documents,variants)))
        def wrong_variant(root,request,user):
            doc=documents(root,request,user)
            if request.installed_manifest_sha256==B:
                doc["official_J_physical_socket_source"]["representative_spec"]="mage/fire"
            return doc
        with self.assertRaisesRegex(ValueError,"GEM_LAYOUT_DRIFT"):
            rows(base,wrong_variant,variants)
        with self.assertRaisesRegex(ValueError,"GEM_LAYOUT_DRIFT"):
            rows(base,install,variants[:1])
        default=copy.deepcopy(base)
        default["controls"].pop("weapon_form")
        with self.assertRaisesRegex(ValueError,"GEM_LAYOUT_DRIFT"):
            rows(default,documents,variants[:1])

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
