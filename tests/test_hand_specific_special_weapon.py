"""Hand-specific Retail weapon inventory types, through actual product owners."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import v143_specialization_contracts as contracts
import v165_current_season_gear_pool as pool
import v166_compact_product_gear_db as compact
import v167_product_season_gear_adapter as adapter
import v101_common_representative_equipment as common
import v098_target_user_scenario_bootstrap as bootstrap
import v113_local_web_api as api
import v213_source_to_catalog as source_bridge
from tests.webui_behavior import run_web_behavior

BUILD="12.1.7.71586"
# Pinned SimC 75d9aed5 item_data.inc line 182082 and item_effect.inc:
# 268209: inventory 21, class 2, axe subclass 0, set 2070, direct Venomfang.
# The offhand example is deliberately synthetic, not a new season item.
RAID={"source":"raid_journal","display_season_id":7,
      "season_evidence":"DB2_DISPLAY_SEASON_MATCH",
      "journal_encounter_id":1,"journal_instance_id":2}
ROTATION={"source":"mplus_journal","display_season_id":0,
          "season_evidence":pool.ROTATION_SPECIAL_EVIDENCE,
          "active_rotation_display_season_id":7,"challenge_mode_id":1,
          "journal_encounter_id":3,"journal_instance_id":4}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def source_catalog():
    rows=[
        (268209,"Aman'muso, Warlord's Vengeance",21,2070,RAID,True),
        (900001,"Synthetic restricted off-hand",22,0,ROTATION,True),
        (900002,"Synthetic plain restricted weapon",21,0,RAID,False),
        (900003,"Synthetic ordinary one-hand",13,0,RAID,True),
        (900004,"Synthetic two-hand",17,0,RAID,True)]
    src={"schema":"v163_zero_seed_db2_join_v1",
         "source_provider":"WAGO_TOOLS_PINNED_DB2_WCL_LIVE",
         "build":BUILD,"db2_expansion_id":11,"db2_display_season_id":7,
         "items":[{"item_id":i,"name":name,"slot":typ,"acquisition_sources":[origin]}
                   for i,name,typ,setid,origin,direct in rows]}
    sparse={i:{"ID":str(i),"Display_lang":name,"InventoryType":str(typ),
              "ExpansionID":"11","ItemSet":str(setid),"OverallQualityID":"4",
              "AllowableClass":"65535","StatModifier_bonusStat_0":"72"}
            for i,name,typ,setid,origin,direct in rows}
    items={i:{"ID":str(i),"InventoryType":str(typ),"ClassID":"2","SubclassID":"0"}
           for i,name,typ,setid,origin,direct in rows}
    p=pool.compile_pool(src,None,None,budget_source=None,sparse_rows=sparse,
                         effect_observation=({i for i,_,_,_,_,d in rows if d},"a"*64))
    db=adapter.from_v166(compact.build(p,None,None,sparse_rows=sparse,item_rows=items))
    return db


class HandSpecificSpecialWeapon(unittest.TestCase):
    def test_form_scoped_J_proof_and_snapshot_never_cross_reuse(self):
        import v212_environment_manifest as env
        pair="deathknight/frost"
        two=contracts.representative_scope_key("deathknight","frost","single_two_hand")
        self.assertEqual(two,pair+"/single_two_hand")
        self.assertEqual(contracts.representative_scope_key(
            "deathknight","frost","dual_one_hand"),pair)
        self.assertTrue(contracts.representative_scope_matches(pair,None))
        for a,b in ((two,pair),(pair,two),(two,None),(None,two)):
            self.assertFalse(contracts.representative_scope_matches(a,b))
        self.assertTrue(contracts.representative_scope_matches(two,two))
        scope={"schema":"v830_exact_representative_socket_J_source_v1",
               "game_build":BUILD,"simc_revision":"a"*40,"target_ilevel":334,
               "J":123,"game_socket_legal_verified":False,
               "intrinsic_socket_source_only":True,"representative_spec":two,
               "socket_counts":{"head":1,"neck":1,"main_hand":2},
               "physical_item_ids_by_slot":{"head":10,"neck":11,"main_hand":12},
               "source_socket_bonus_by_slot":{},"ordinary_gem_ids":[1,2,3],
               "special_gem_id":99,"special_slot":"head","socket_total":4}
        for field in ("v232_stage_receipt_sha256","original_G_native_sha256",
                      "active_native_sha256","native_binary_sha256"):
            scope[field]="a"*64
        args={"game_build":BUILD,"simc_revision":"a"*40,"target_ilevel":334,"J":123}
        self.assertTrue(env.verify_exact_J_socket_source(scope,**args))
        with self.assertRaisesRegex(env.EnvironmentBlocked,"WEAPON_FORM_SLOT_DRIFT"):
            env.verify_exact_J_socket_source(dict(scope,socket_counts={
                "head":1,"neck":1,"off_hand":2}),**args)
        with self.assertRaisesRegex(env.EnvironmentBlocked,"REPRESENTATIVE_SPEC_INVALID"):
            env.verify_exact_J_socket_source(dict(scope,representative_spec=
                pair+"/dual_one_hand"),**args)
        layout={**scope,"schema":"v271_user_socket_gem_layout_stage_v1",
                "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING"}
        def matches(requested,installed):
            return api._verified_snapshot_gem_layout_matches({
                "verified_socket_profile_spec":installed,
                "source_compilation":{"physical_gem_layout_unadmitted":layout}},
                special_gem_id=99,socket_total=4,representative_spec=requested)
        self.assertTrue(matches(two,two))
        self.assertTrue(matches(pair,None))
        self.assertFalse(matches(pair,two))
        self.assertFalse(matches(two,pair))
        self.assertFalse(matches(two,None))
        self.assertFalse(matches(None,two))

    def test_alternate_four_ordinary_J_scope_is_not_physical_socket_proof(self):
        import v212_environment_manifest as env
        import v096_unified_product_entry as entry
        scope={"schema":"alternate_four_ordinary_J_scope_v1",
               "representative_spec":"deathknight/frost/single_two_hand",
               "game_build":BUILD,"simc_revision":"a"*40,"J":92,
               "socket_total":4,"special_gem_id":None,"ordinary_gem_ids":[11,22,33,44],
               "v232_stage_receipt_sha256":"b"*64,"game_socket_legal_verified":False}
        args={"game_build":BUILD,"simc_revision":"a"*40,"J":92}
        self.assertTrue(env.verify_alternate_four_ordinary_J_scope(scope,**args))
        for edit in ({"socket_total":5},{"special_gem_id":99},
                     {"representative_spec":"deathknight/frost"},
                     {"ordinary_gem_ids":[11,22,33,33]},
                     {"game_socket_legal_verified":True}):
            with self.subTest(edit=edit),self.assertRaises(env.EnvironmentBlocked):
                env.verify_alternate_four_ordinary_J_scope(dict(scope,**edit),**args)
        doc={"official_J_alternate_four_ordinary_source":scope}
        self.assertEqual(env.installed_J_layout_scope(doc),scope)
        self.assertNotIn("official_J_physical_socket_source",doc)
        profile="main_hand=,id=1,ilevel=334\nneck=,id=2,gem_id=11/22/33\nfinger1=,id=3,gem_id=44\n"
        entry._assert_installed_J_socket_profile(doc=doc,profile=profile)
        for bad in (profile+"off_hand=,id=9\n",profile.replace("gem_id=44","gem_id=33"),
                    profile.replace("gem_id=44","gem_id=44/55")):
            with self.assertRaisesRegex(entry.EntryBlocked,"FRESH_J_ALTERNATE_FOUR_PROFILE_DRIFT"):
                entry._assert_installed_J_socket_profile(doc=doc,profile=bad)

    def test_physical_slot_contract(self):
        f=contracts.public_selected_slot_inventory()
        for form in ("one_hand_frill","one_hand_shield","dual_one_hand","single_one_hand"):
            self.assertIn(21,f[form]["main_hand"])
            self.assertNotIn(22,f[form]["main_hand"])
        self.assertIn(22,f["dual_one_hand"]["off_hand"])
        self.assertNotIn(21,f["dual_one_hand"]["off_hand"])
        for form in ("one_hand_frill","one_hand_shield","dual_two_hand","single_two_hand","ranged"):
            self.assertNotIn(21,f[form].get("off_hand",[]))
            self.assertNotIn(22,f[form].get("off_hand",[]))

    def test_current_source_public_and_selected_validation(self):
        db=source_catalog()
        view=api._project_user_equipment_compatibility(adapter.public_options(db),db["items"])
        choices={r["item_id"]:r for r in view["choices"]["special_effect_gear_candidate"]}
        for i in (268209,900001,900003):
            self.assertIn(i,choices)
            self.assertIn("deathknight/frost",choices[i]["compatible_dps_specs"])
        self.assertIn("deathknight/frost",choices[900004]["compatible_dps_specs"])
        self.assertIn("single_two_hand",view["weapon_form_choices"]["deathknight/frost"])
        self.assertNotIn(900002,choices)
        self.assertNotIn("deathknight/unholy",choices[268209]["compatible_dps_specs"])
        self.assertNotIn("rogue/assassination",choices[268209]["compatible_dps_specs"])
        self.assertNotIn("mage/frost",choices[268209]["compatible_dps_specs"])
        for i in (268209,900001):
            row=next(r for r in db["items"] if r["item_id"]==i)
            self.assertTrue(bootstrap.refreshed_special_source_eligible(row,7))
        tier={"classes":{"deathknight":{"allowed_class_mask":32}}}
        def select(i,slot):
            user={"special_items":[{"slot":slot,"item_id":i,"options":{}}],
                  "embellishments":[]}
            return common.validate_current_season_selected_slots(
                ("deathknight","frost"),user,{},need,_resolved_sources=(db,tier))
        self.assertEqual(select(268209,"main_hand"),{})
        self.assertEqual(select(900001,"off_hand"),{})
        self.assertEqual(select(900003,"main_hand"),{})
        self.assertEqual(select(900003,"off_hand"),{})
        for i,slot in ((268209,"off_hand"),(900001,"main_hand")):
            with self.assertRaisesRegex(ValueError,"WRONG_PHYSICAL_SLOT"):
                select(i,slot)
        with self.assertRaisesRegex(ValueError,"NOT_IN_APPROVED_ROLE"):
            select(900002,"main_hand")

    def test_source_catalog_resolves_hand_specific_inventory(self):
        rows=source_catalog()["items"]
        gear=source_bridge._compile_gear({"gear":{"candidates":rows,"count":len(rows)}})
        one_hand=gear["slot_groups"]["weapon_one_hand"]
        self.assertEqual({r["item_id"]:r["inventory_type"] for r in one_hand},
                         {268209:21,900001:22,900002:21,900003:13})
        self.assertTrue(all(r["slot_resolution_status"]=="SOURCE_INVENTORY_TYPE_RESOLVED" for r in one_hand))
        self.assertEqual(gear["unresolved_count"],0)

    def test_browser_shared_slot_rules(self):
        import json
        view=api._project_user_equipment_compatibility(adapter.public_options(source_catalog()),
                                                        source_catalog()["items"])
        run_web_behavior(self,"state.seasonGear="+json.dumps(view)+";\n"+r"""
const rows=state.seasonGear.choices.special_effect_gear_candidate;
const main=rows.find(r=>r.item_id===268209),off=rows.find(r=>r.item_id===900001);
assert(equipmentSpecCompatible(main,"special_effect_gear_candidate","deathknight/frost"));
assert.deepEqual(Array.from(specialAllowedSlots(main,"deathknight/frost")),["main_hand"]);
assert.deepEqual(Array.from(specialAllowedSlots(off,"deathknight/frost")),["off_hand"]);
assert(!equipmentSpecCompatible(main,"special_effect_gear_candidate","mage/frost"));
assert(!equipmentSpecCompatible(main,"special_effect_gear_candidate","deathknight/unholy"));
assert(!equipmentSpecCompatible(main,"special_effect_gear_candidate","rogue/assassination"));
""")

    def test_browser_alternate_weapon_form_and_exact_install(self):
        import json
        db=source_catalog()
        view=api._project_user_equipment_compatibility(adapter.public_options(db),db["items"])
        run_web_behavior(self,"const view="+json.dumps(view)+";\n"+r"""
const f=setupOptimizerRequestFixture();
const spec="deathknight/frost",two=spec+"/single_two_hand";
state.defaults=[{class:"deathknight",spec:"frost",race:"human"}];
setFields({spec,race:"human","season-selected-flask-id":"241324"});
state.seasonGear={...state.seasonGear,...view,season_build:f.build,
  source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
  installed_manifest_sha256:f.sha,choices:{...view.choices,trinket:[{item_id:270175},{item_id:270173}]}};
const rows=state.seasonGear.choices.special_effect_gear_candidate;
const one=rows.find(r=>r.item_id===268209),both=rows.find(r=>r.item_id===900004);
syncWeaponFormChoice(spec);
assert.equal(node("weapon-form-field").hidden,false);
assert.equal(nondefaultWeaponForm(),null);
assert.equal(oilNeedsOffhand(),true);
assert(eligibleEquipment("special_effect_gear_candidate").some(r=>r.item_id===268209));
assert(!eligibleEquipment("special_effect_gear_candidate").some(r=>r.item_id===900004));
const before=seasonBuildInputScope(true);
const requestBefore=buildRequest();
assert(!Object.hasOwn(requestBefore.controls,"weapon_form"));
state.oilCatalog={...state.oilCatalog,verified_gem_installs:[
 {installed_manifest_sha256:f.sha,flask_item_id:241324,reference_G_track:"general",
 socket_total:4,special_gem_id:null,selected_oil_item_ids_by_hand:{},socket_profile_spec:spec},
 {installed_manifest_sha256:"c".repeat(64),flask_item_id:241324,reference_G_track:"general",
 socket_total:4,special_gem_id:null,selected_oil_item_ids_by_hand:{},socket_profile_spec:two}
]};
setFields({talents:"ABCDEF",targets:"3",duration:"180",
  "env-enchant-weapon":"123","env-enchant-offhand":"456","env-enchant-legs":"789",
  "dk_rune_main":"3368","dk_rune_off":"3370","season-oil-main-id":"241123",
  "season-oil-off-id":"241123"});
node("oil_main").checked=true;node("oil_off").checked=true;
state.verifiedExistingBudget={test:true};
const epoch=state.seasonOptionRequestEpoch;
assert.equal(applyWeaponFormIntent("single_two_hand"),true);
assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(field("talents"),"ABCDEF");assert.equal(field("targets"),"3");
assert.equal(field("duration"),"180");
assert.equal(field("env-enchant-legs"),"789");
node("env-enchant-legs").value=""; // Remove the intentionally unverified preservation sentinel.
for(const id of ["env-enchant-weapon","env-enchant-offhand","dk_rune_main","dk_rune_off",
   "season-oil-main-id","season-oil-off-id"])assert.equal(field(id),"");
assert.equal(node("oil_main").checked,false);assert.equal(node("oil_off").checked,false);
assert.equal(selectedWeaponForm(),"single_two_hand");
assert.equal(oilNeedsOffhand(),false);
assert(!equipmentSpecCompatible(one,"special_effect_gear_candidate",spec));
assert.deepEqual(Array.from(specialAllowedSlots(both)),["main_hand"]);
assert(!eligibleEquipment("special_effect_gear_candidate").some(r=>r.item_id===268209));
assert(eligibleEquipment("special_effect_gear_candidate").some(r=>r.item_id===900004));
assert.notEqual(seasonBuildInputScope(true),before);
assert.deepEqual(matchingInstalledGemVariants().map(v=>v.socket_profile_spec),[two]);
assert(optimizerNeedsSeasonPreparation());
assert.throws(()=>buildRequest(),/검증 설치 장비/);
state.seasonGearTargetIlevel=334;
state.seasonGear.socket_profile_spec=two;
state.seasonGear.installed_manifest_sha256="c".repeat(64);
assert.equal(optimizerNeedsSeasonPreparation(),false);
assert.equal(buildRequest().controls.weapon_form,"single_two_hand");
syncWeaponFormChoice(spec,"dual_one_hand");
assert.equal(nondefaultWeaponForm(),null);
assert(optimizerNeedsSeasonPreparation());
assert.deepEqual(matchingInstalledGemVariants().map(v=>v.socket_profile_spec),[spec]);
""")

if __name__=="__main__":
    unittest.main()
