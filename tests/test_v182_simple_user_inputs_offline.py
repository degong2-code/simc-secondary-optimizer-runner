"""v182: user-friendly controls, source-first gear, no SimC Native."""
import json,pathlib,sys,tempfile,unittest
from unittest import mock
from fastapi.testclient import TestClient
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v108_native_consumable_inputs as consumables
import v106_user_session_controller as sessions
import v098_target_user_scenario_bootstrap as bootstrap
import v167_product_season_gear_adapter as seasons
import v113_local_web_api as web

class SimpleUserInputs(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
        self.binary=self.root/"NO_NATIVE";self.binary.write_bytes(b"NO_ACTUAL_SIMC")
        self.revision="7bc10711b5"

    def test_pending_equipment_diagnostic_exact_rows_and_privacy(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node:self.skipTest("node unavailable")
        js=(ROOT/"runner/webui/app.js").read_text("utf8")
        a=js.index("function equipmentDiagnosticPendingItems(")
        b=js.index("function equipmentDiagnosticSnapshot(",a)
        probe=r"""
const assert=require("assert");
const row={item_id:270002,inventory_type:11,source_kinds:["crafted_fixed_gear"],
reason:"CRAFTED_ONLY_SOURCE_NOT_ADMITTED",private_path:"DO_NOT_EXPORT"};
assert.deepStrictEqual(equipmentDiagnosticPendingItems([row],1),
 [{item_id:270002,inventory_type:11,source_kinds:["crafted_fixed_gear"],
 reason:"CRAFTED_ONLY_SOURCE_NOT_ADMITTED"}]);
assert.strictEqual(equipmentDiagnosticPendingItems([row],2),null);
assert.strictEqual(equipmentDiagnosticPendingItems([row,row],2),null);
assert.strictEqual(equipmentDiagnosticPendingItems([{...row,source_kinds:["PRIVATE"]}],1),null);
assert.strictEqual(equipmentDiagnosticPendingItems(undefined,0),null);
assert.deepStrictEqual(equipmentDiagnosticPendingItems([],0),[]);
const detail="CRAFT_SKILL_REQUIREMENT_REQUIRES_RESOLUTION";
assert.equal(equipmentDiagnosticPendingItems([{...row,source_reason:detail}],1)[0].source_reason,detail);
assert(!("source_reason" in equipmentDiagnosticPendingItems([{...row,source_reason:"C:/PRIVATE"}],1)[0]));
const craft={item_id:270006,reason:"CRAFT_DIRECT_FIXED_EFFECT_SCOPE_PENDING",
  source_category:"selectable_stat_craft",stat_mode:"VARIABLE_STAT_PLACEHOLDERS"};
assert.deepStrictEqual(equipmentDiagnosticCraftPending([{...craft,private_path:"DO_NOT_EXPORT"}]),[craft]);
assert.strictEqual(equipmentDiagnosticCraftPending([{...craft,reason:"/private/path"}]),null);
assert.strictEqual(equipmentDiagnosticCraftPending([craft,craft]),null);
assert.strictEqual(equipmentDiagnosticCraftPending(undefined),null);
"""
        result=subprocess.run([node,"-e",js[a:b]+probe],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        self.assertIn("special_pending_items:equipmentDiagnosticPendingItems(",js)

    def test_all_26_weapon_forms_disable_incompatible_offhand(self):
        doc=seasons.public_options(seasons.read())
        self.assertEqual(len(doc["weapon_forms"]),26)
        self.assertEqual(doc["weapon_forms"]["mage/frost"],"one_hand_frill")
        self.assertEqual(doc["weapon_forms"]["warrior/fury"],"dual_two_hand")
        for key,form in doc["weapon_forms"].items():
            cl,sp=key.split("/")
            controls=sessions.standard_controls((cl,sp))
            controls["oil_hands"]=["main_hand","off_hand"]
            if form in sessions.DUAL_FORMS:
                self.assertEqual(len(sessions.user_scenario(controls)["oil_hands"]),2)
            else:
                with self.assertRaisesRegex(sessions.SessionBlocked,
                    "OIL_HANDS_INCOMPATIBLE_WITH_SOURCE_WEAPON_FORM"):
                    sessions.user_scenario(controls)

    def test_public_selected_slot_contract_matches_backend_for_all_26_specs(self):
        import v143_specialization_contracts as contracts
        doc=seasons.public_options(seasons.read())
        self.assertTrue(contracts.validate_contracts())
        self.assertEqual(set(doc["selected_slot_inventory"]),set(contracts.WEAPON_FORMS))
        for spec,form in doc["weapon_forms"].items():
            actual=doc["selected_slot_inventory"][form]
            self.assertEqual(actual,{slot:list(types) for slot,types in
                                     contracts.selected_slot_inventory(form).items()})
            self.assertEqual(actual["finger1"],[11])
            self.assertEqual(actual["finger2"],[11])
            self.assertEqual(tuple(s for s in actual if s in contracts.WEAPON_SLOTS),
                             contracts.WEAPON_FORMS[form])
        self.assertEqual(doc["selected_slot_inventory"]["ranged"]["main_hand"],[15,26])
        self.assertEqual(doc["selected_slot_inventory"]["one_hand_frill"]["off_hand"],[23])
        self.assertEqual(doc["selected_slot_inventory"]["dual_two_hand"]["off_hand"],[17])
        from tests.webui_behavior import run_web_behavior
        catalog={k:doc[k] for k in ("weapon_forms","selected_slot_inventory")}
        catalog["choices"]={}
        run_web_behavior(self, "const catalog="+json.dumps(catalog)+";\n"+r"""
setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
state.seasonGear=catalog;
const rows=g.rows("special-rows");
for(const [spec,form] of Object.entries(catalog.weapon_forms)){
 node("spec").value=spec;
 const rules=catalog.selected_slot_inventory[form];
 for(let type=0;type<=35;type++){
  const expected=Object.entries(rules).filter(([,types])=>types.includes(type)).map(([slot])=>slot);
  assert.deepEqual(specialAllowedSlots({inventory_type:type}),expected,spec+" inventory "+type);
 }
 // Actual row assignment: two distinct rings use distinct slots, a third
 // or duplicate ID cannot occupy a nonexistent/free slot.
 state.seasonGear.choices.special_effect_gear_candidate=[
  {item_id:900001,inventory_type:11},{item_id:900002,inventory_type:11},
  {item_id:900003,inventory_type:11}];
 for(const [i,id] of [900001,900002,900003,900001].entries())
  g.assign(rows[i],{item_id:String(id)});
 refreshSpecialSlots();
 assert.deepEqual(rows.slice(0,4).map(r=>g.fieldOf(r,"slot").value),["finger1","finger2","",""]);
 for(const row of rows)g.assign(row,{item_id:""});
}
assert.equal(Object.keys(catalog.weapon_forms).length,26);
node("spec").value="unsupported/spec";
assert.deepEqual(specialAllowedSlots({inventory_type:11}),[]);
assert.deepEqual(specialAllowedSlots(null),[]);
""")

    def test_four_stat_runes_leave_source_rows_except_fourth(self):
        # An actual pinned-SimC execution rejected the invented name
        # rune_of_versatile_warrior; the source-observed numeric token
        # 136820:1 passed in a one-case corrective Native measurement.
        self.assertEqual(consumables.OMNIUM_ROW4_BY_STAT["row4_vers"],
                         "136820:1")
        self.assertNotIn("rune_of_versatile_warrior",
                         consumables.OMNIUM_ROW4_BY_STAT.values())
        for base in (
          "136822:1/136816:1/136817:1/136815:1/136814:1",
          "136822:1/136817:1/136821:1/136814:1",
          "rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload",
        ):
            for stat in consumables.OMNIUM_ROW4_BY_STAT:
                with self.subTest(base=base,stat=stat):
                    updated=consumables.change_row_four(base,stat)
                    self.assertEqual(len(base.split("/")),len(updated.split("/")))
                    self.assertEqual(sum(a!=b for a,b in zip(base.split("/"),updated.split("/"))),int(consumables.OMNIUM_ROW4_BY_STAT[stat] not in base.split("/")))
                    self.assertIn(consumables.OMNIUM_ROW4_BY_STAT[stat],updated)
        with self.assertRaisesRegex(consumables.ConsumableBlocked,
                                    "OMNIUM_SOURCE_ROW4_AMBIGUOUS"):
            consumables.change_row_four("bad:1/invalid:1","row4_crit")

    def test_real_334_season_profile_four_stats_and_distinct_session_ids(self):
        keys=[]
        for stat in consumables.OMNIUM_ROW4_BY_STAT:
            controls=sessions.standard_controls(("mage","frost"))
            controls["consumable_choices"]["omnium_talents"]=stat
            user=sessions.user_scenario(controls)
            sid,_=sessions.session_key(user,self.binary,self.revision,
                                       current_season_product=True)
            keys.append(sid)
            with mock.patch.object(bootstrap.entry.durable,"run") as native:
                prepared=bootstrap.build(user,self.root/stat,self.binary,
                                          self.revision,current_season_product=True)
                native.assert_not_called()
            profile=(self.root/stat/"profile.simc").read_text("utf8")
            self.assertIn(consumables.OMNIUM_ROW4_BY_STAT[stat],profile)
            self.assertEqual(prepared["plan"]["native_limit"],6)
        self.assertEqual(len(set(keys)),4)

    def test_current_season_craft_base_is_source_derived_and_explicit_id_safe(self):
        options=seasons.public_options(seasons.read())["choices"]
        crafts=options["selectable_stat_craft"]
        self.assertEqual(len(crafts),106)
        self.assertTrue(all("class_id" in x and "subclass_id" in x for x in crafts))
        for family in (1,2,3,4):
            self.assertTrue(any(x["class_id"]==4 and
                      x["subclass_id"]==family and x["slot_hint"]=="wrists"
                      for x in crafts))
        self.assertTrue(any(x["item_id"]==239656 for x in crafts))
        controls=sessions.standard_controls(("mage","frost"))
        controls["embellishments"]=[{"slot":"back","item_id":239656,
              "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        scenario=sessions.user_scenario(controls)
        self.assertEqual(scenario["embellishments"][0]["item_id"],239656)
        with mock.patch.object(bootstrap.entry.durable,"run") as native:
            prepared=bootstrap.build(scenario,self.root/"craft",
                            self.binary,self.revision,current_season_product=True)
            native.assert_not_called()
        profile=(self.root/"craft"/"profile.simc").read_text("utf8")
        self.assertIn("embellishment=arcanoweave_lining",profile)
        self.assertIn("crafted_stats=32/36",profile)
        from tests.webui_behavior import run_web_behavior
        public={"choices":{"selectable_stat_craft":crafts}}
        run_web_behavior(self, "const source="+json.dumps(public)+";\n"+r"""
setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
state.seasonGear=source;
state.options.embellishments={arcanoweave_lining:{slots:["back"]}};
node("spec").value="mage/frost";
const row=g.rows("crafted-rows")[0],id=g.fieldOf(row,"item_id");
g.assign(row,{slot:"back",item_id:"239656",embellishment:"arcanoweave_lining",stat_a:"crit",stat_b:"haste"});
assert.equal(id.tagName,"INPUT");assert.equal(id.type,"number");
assert.equal(id.min,"1");assert.equal(id.max,"999999999");
assert.equal(id.parentNode.hidden,false);
assert.equal(g.fieldOf(row,"bonus_id").parentNode.hidden,true);
const actual=selectedGear("crafted-rows","embellishments");
assert.deepEqual(actual,[{slot:"back",item_id:239656,options:{embellishment:"arcanoweave_lining",crafted_stats:"32/36"}}]);
id.value="999999999";assert.throws(()=>selectedGear("crafted-rows","embellishments"),/대체하지 않습니다/);
fillGearRows("crafted-rows",actual);
assert.equal(id.value,"239656");
assert.deepEqual(selectedGear("crafted-rows","embellishments"),actual);
""")
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        self.assertIn('class="gear-section gear-trinkets"',html)
        self.assertIn('class="gear-section gear-special"',html)
        self.assertIn('class="gear-section gear-embellishments profile-embellishments"',html)
        self.assertLess(html.index('id="crafted-rows"'),html.index('id="conditions-title"'))
        self.assertIn("Omnium Folio · 4열 스탯",html)


    def test_v852_actual_craft_choice_respects_recipe_item_and_weapon_form(self):
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function craftSlot(");
const b=raw.indexOf("// Restored hidden options",a);
assert(a>=0&&b>a);
let spec="mage/frost";
const state={options:{embellishments:{legacy:{slots:["head"]}}},
 seasonGear:{embellishments:{lining:{item_ids:[102,103,104]}},
 weapon_forms:{"mage/frost":"one_hand_frill","warrior/fury":"dual_two_hand"},
 selected_slot_inventory:{one_hand_frill:{head:[1],main_hand:[13],off_hand:[23]},
 dual_two_hand:{main_hand:[17],off_hand:[17]}},
 choices:{selectable_stat_craft:[
 {item_id:101,class_id:4,subclass_id:1,inventory_type:1,compatible_dps_specs:["mage/frost"]},
 {item_id:102,class_id:4,subclass_id:1,inventory_type:1,compatible_dps_specs:["mage/frost"]},
 {item_id:103,class_id:2,subclass_id:7,inventory_type:13,compatible_dps_specs:["mage/frost"]},
 {item_id:104,class_id:2,subclass_id:8,inventory_type:17,compatible_dps_specs:["warrior/fury"]}]}}};
const choose=Function("state","field","classArmor",raw.slice(a,b)+"\nreturn {chosenCraft,craftMetadata};")(
 state,()=>spec,{mage:1,warrior:4});
assert.equal(choose.chosenCraft("head",null,"lining").item_id,102);
assert.equal(choose.chosenCraft("head",101,"lining"),null);
assert.equal(choose.chosenCraft("main_hand",null,"lining").item_id,103);
assert.equal(choose.chosenCraft("off_hand",null,"lining"),null);
spec="warrior/fury";
assert.equal(choose.chosenCraft("main_hand",null,"lining").item_id,104);
assert.equal(choose.chosenCraft("off_hand",104,"lining").item_id,104);
state.seasonGear.embellishments={};
assert.deepStrictEqual(choose.craftMetadata(),{});
assert.equal(choose.chosenCraft("main_hand",104,"lining"),null);
console.log("V852_EXACT_CRAFT_CHOICE_PASS");
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V852_EXACT_CRAFT_CHOICE_PASS",result.stdout)

    def test_loot_role_display_and_metadata_only_refresh_preserve_all_items(self):
        import shutil, subprocess
        if shutil.which("node") is None:
            self.skipTest("node unavailable")
        code=r"""
const fs=require("fs"),vm=require("vm"),assert=require("assert");
const src=fs.readFileSync("runner/webui/app.js","utf8");
const a=src.indexOf("function trinketLootRoleLabel(");
const b=src.indexOf("function inlineEquipmentCard(",a);
assert(a>=0&&b>a);
const helpers=vm.runInNewContext(src.slice(a,b)+"\n({trinketLootRoleLabel,mergeTrinketRoleMetadata})");
const make=(status,roles)=>({source:"SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE",status,roles});
const tank=make("EXPLICIT_NON_DPS_ROLES_ONLY",["TANK"]);
const shared=make("EXPLICIT_SHARED_WITH_DPS",["HEALER","DPS"]);
const unknown=make("NO_EXPLICIT_OVERRIDE_UNKNOWN",[]);
const items=[{item_id:1,name:"Tank"},{item_id:2,name:"Shared"},{item_id:3,name:"Unknown"}];
assert(helpers.mergeTrinketRoleMetadata(items,{"1":tank,"2":shared,"3":unknown,"4":tank}));
assert.equal(helpers.trinketLootRoleLabel(items[0]),"획득: 탱커");
assert.equal(helpers.trinketLootRoleLabel(items[1]),"획득: 딜러·힐러");
assert.equal(helpers.trinketLootRoleLabel(items[2]),"");
assert.equal(helpers.trinketLootRoleLabel({}),"");
assert.equal(helpers.trinketLootRoleLabel({loot_spec_metadata:make("OVERRIDE_REFERENCE_OR_ROLE_PENDING",["DPS"])}),"");
assert.deepStrictEqual(items.map(x=>x.item_id),[1,2,3]);
assert(!helpers.mergeTrinketRoleMetadata(items,{"1":tank,"2":shared,"3":unknown}));
assert(src.includes("if(rolesChanged||corrections.size)refreshEquipmentSelectionUI();"));
assert(src.includes("gear.loot_spec_source_status===\"TRINKET_LOOT_SPEC_SOURCE_OBSERVED\""));
"""
        completed=subprocess.run(["node","-e",code],cwd=ROOT,
                                 capture_output=True,text=True)
        self.assertEqual(completed.returncode,0,completed.stdout+"\n"+completed.stderr)

    def test_season_source_missing_owner_and_skipped_g_are_diagnostic_only(self):
        # Execute the existing two pure JS projections, without DOM, HTTP,
        # source collection, Native, AI or creating an environment manifest.
        import shutil, subprocess
        if shutil.which("node") is None:
            self.skipTest("node unavailable")
        code=r"""
const fs=require("fs"),vm=require("vm"),assert=require("assert");
const src=fs.readFileSync("runner/webui/app.js","utf8");
function section(start,end,name){
  const a=src.indexOf(start),b=src.indexOf(end,a);
  assert(a>=0&&b>a,"source function boundary "+name);
  // This pure projection now calls a separate UI navigation helper.
  // Keep the diagnostic regression isolated from DOM and navigation logic.
  return vm.runInNewContext(src.slice(a,b)+"\n"+name,
    {seasonBuildRecoveryPlan:()=>null});
}
const receipt=section("function compactSeasonBuildReceipt(",
  "async function copySeasonBuildDiagnostic", "compactSeasonBuildReceipt");
const diagnose=section("function diagnoseSeasonBuildEvidence(",
  "function showSeasonEnvironmentBuild(", "diagnoseSeasonBuildEvidence");
const pending={
  web_environment_scope:{game_build:"13.0.0.70000",target_ilevel:345,
    environment_ready:false,environment_installed:false},
  source_compilation:{
    status:"COLLECTED_COMPILER_INPUTS_PENDING",
    missing:["GENERATED_PERMANENT"],
    compiler_input_impact:{catalog_input_missing:[{
      input:"GENERATED_PERMANENT",existing_producer:"v275",
      catalog_role:"OPTIONAL_PERMANENT_ENCHANT_CATALOG"}]}},
  zero_history_build:{
    default_G_native_skipped_missing_compiler_inputs:["GENERATED_PERMANENT"],
    native_G_status:"G_NATIVE_PENDING",requires:["G_NATIVE_RATING_OBSERVATION_PENDING"]}
};
const report=JSON.parse(receipt(pending));
assert.deepStrictEqual(Array.from(report.compiler_missing),
  ["GENERATED_PERMANENT"]);
assert.deepStrictEqual(JSON.parse(JSON.stringify(report.compiler_missing_existing_producers)),
  [{input:"GENERATED_PERMANENT",existing_producer:"v275"}]);
assert.deepStrictEqual(Array.from(report.default_G_native_skipped_missing_compiler_inputs),
  ["GENERATED_PERMANENT"]);
assert.strictEqual(report.environment_ready,false);
assert.strictEqual(report.verified_budget,null);
assert(diagnose(pending).firstMissing.includes("영구 마부 원본"));
assert.strictEqual(diagnose(pending).compilerMissingCount,1);
const cached=JSON.parse(receipt({
  web_environment_scope:{game_build:"12.1.5.70783",target_ilevel:334,
    environment_ready:true,environment_installed:true}
}));
assert.strictEqual(cached.compiler_missing,null);
assert.strictEqual(cached.compiler_missing_existing_producers,null);
assert.strictEqual(cached.default_G_native_skipped_missing_compiler_inputs,null);
const malicious=JSON.parse(receipt({
  source_compilation:{compiler_input_impact:{catalog_input_missing:[
    {input:"GENERATED_PERMANENT",existing_producer:"/home/secrets/key"}]}}
}));
assert.deepStrictEqual(malicious.compiler_missing_existing_producers,[]);
assert(!diagnose({source_compilation:{missing:["GENERATED_PERMANENT"],
  compiler_input_impact:{catalog_input_missing:[
    {input:"GENERATED_PERMANENT",existing_producer:"/home/secrets/key"}]}}}
  ).firstMissing.includes("/home/"));
"""
        completed=subprocess.run(["node","-e",code],cwd=ROOT,
                                 capture_output=True,text=True)
        self.assertEqual(completed.returncode,0,
                         completed.stdout+"\\n"+completed.stderr)


class SelectedOilPreparationRouting(unittest.TestCase):
    def test_oil_name_selection_is_outside_expert_itemid_panel(self):
        from pathlib import Path
        html=(Path(__file__).resolve().parents[1]/"runner/webui/index.html").read_text("utf8")
        start=html.index('id="conditions-title"')
        expert=html.index('id="optimizer-season-itemid-expert"',start)
        prepare=html.index('id="user-variant-prepare-btn"',start)
        for ident in ("env-oil-options","optimizer-oil-loadout",
                      "oil-preparation-main","oil-preparation-off"):
            marker='id="'+ident+'"'
            self.assertEqual(html.count(marker),1,ident+" duplicate DOM ID")
            self.assertLess(html.index(marker,start),prepare,
                            ident+" must be before ordinary preparation action")
            self.assertLess(html.index(marker,start),expert,
                            ident+" must not require expert ItemID panel")
        self.assertGreater(html.index('id="season-oil-main-id"',start),expert)


    def test_actual_build_consumable_flags_are_scoped_to_selected_variant(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const start=src.indexOf("async function buildSeasonEnvironment(forUserVariant=false)");
const a=src.indexOf("let reference_G_track=",start);
const b=src.indexOf("const existingSpecial=",a);
assert(start>=0&&a>start&&b>a,"missing Build request source");
const nodes={},$=id=>nodes[id]??=({value:"",checked:false});
const field=id=>String($(id).value).trim();
const run=Function("$","field","forUserVariant",src.slice(a,b)+
 "return {selected_flask_item_id,selected_oil_item_ids_by_hand,auto_native_F_requested,auto_native_O_requested,auto_select_observed_F_no_oil};");
$("season-auto-f-no-oil").checked=true;
$("season-native-f").checked=true;
$("season-selected-flask-id").value="241324";
$("season-oil-main-id").value="243734";
$("optimizer-oil-main-id").value="243734";
const selected=run($,field,true);
assert.equal(selected.selected_flask_item_id,241324,"explicit F retained");
assert.deepStrictEqual(selected.selected_oil_item_ids_by_hand,{main_hand:243734},"selected oil");
assert.equal(selected.auto_native_O_requested,true,"selected O measured");
assert.equal(selected.auto_select_observed_F_no_oil,false,"base no-oil flag must not leak");
const baseline=run($,field,false);
assert.equal(baseline.selected_flask_item_id,null,"default Build not user F");
assert.deepStrictEqual(baseline.selected_oil_item_ids_by_hand,{},"default Build not user oil");
assert.equal(baseline.auto_select_observed_F_no_oil,true,"default F flag retained");
assert.equal(baseline.auto_native_O_requested,false,"base O flag retained");
$("season-oil-main-id").value="";$("optimizer-oil-main-id").value="";
$("season-native-o").checked=true;
const noOil=run($,field,true);
assert.equal(noOil.auto_native_O_requested,false,"base O flag must not leak");
assert.equal(noOil.auto_select_observed_F_no_oil,false,"explicit F not auto-selected");
$("season-selected-flask-id").value="";
const autoF=run($,field,true);
assert.equal(autoF.auto_select_observed_F_no_oil,true,"selected no-F/no-O fallback");
$("season-oil-main-id").value="243734";
assert.throws(()=>run($,field,true),/정확한 영약 ItemID/,"missing F not guessed");
$("optimizer-oil-main-id").value="999999";
assert.throws(()=>run($,field,true),/서로 다릅니다/,"different IDs not silently replaced");
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)


    def test_v832_named_special_gem_preparation_preserves_socket_intent(self):
        import shutil,subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const a=src.indexOf("async function chooseVerifiedGem()");
const b=src.indexOf("function runeCompatibility()",a);
const nodes={},$=id=>nodes[id]??=({value:""});
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const state={oilCatalog:{gem_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 items:[{physical_item_id:240983,user_selectable:false,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY"}]}},
 verifiedExistingBudget:{},seasonGearTargetIlevel:334};
let calls=0;
const run=Function("$","field","valueInt","state","installedConsumableScopeMatches",
 "matchingInstalledGemVariants","reuseVerifiedGemVariant","updateSeasonSocketBreakdown",
 "updateBudgetPreview","setNotice","renderVerifiedGemChoices",
 src.slice(a,b)+"return chooseVerifiedGem();");
const execute=()=>run($,field,valueInt,state,()=>true,()=>[],async()=>{calls++;return false;},
 ()=>{},()=>{},()=>{},()=>{});
(async()=>{
 $("season-verified-special-gem").value="gem:240983";
 $("season-target-socket-count").value="7";
 await execute();
 assert.equal(field("season-existing-special-gem-id"),"240983");
 assert.equal(valueInt("season-target-socket-count"),7);
 assert.equal(state.verifiedExistingBudget,null);
 assert.equal(state.seasonGearTargetIlevel,null);
 $("season-target-socket-count").value="4";
 await execute();assert.equal(valueInt("season-target-socket-count"),4);
 $("season-verified-special-gem").value="gem:240967";
 await execute();assert.equal(calls,1);
 assert.equal(field("season-existing-special-gem-id"),"240983");
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)

    def test_v831_actual_js_expanded_socket_scope_and_fury_track(self):
        import shutil,subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const start=src.indexOf("async function buildSeasonEnvironment(forUserVariant=false)");
const a=src.indexOf("let reference_G_track=",start);
const b=src.indexOf("if(auto_select_observed_F_no_oil&&(!auto_native_F_requested",a);
assert(start>=0&&a>start&&b>a);
const nodes={},$=id=>nodes[id]??=({value:"",checked:false});
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const run=Function("$","field","valueInt","forUserVariant",src.slice(a,b)+
 "return {reference_G_track,socket_profile_spec,source_target_socket_count};");
$("spec").value="mage/fire";$("season-target-socket-count").value="5";
assert.deepStrictEqual(run($,field,valueInt,true),{
 reference_G_track:"general",socket_profile_spec:"mage/fire",source_target_socket_count:5});
$("spec").value="warrior/fury";$("final_T").value="4000";
assert.deepStrictEqual(run($,field,valueInt,true),{
 reference_G_track:"fury_dual_2h",socket_profile_spec:"warrior/fury",source_target_socket_count:5});
assert.deepStrictEqual(run($,field,valueInt,false),{
 reference_G_track:"general",socket_profile_spec:null,source_target_socket_count:4});
$("season-target-socket-count").value="4";
assert.deepStrictEqual(run($,field,valueInt,true),{
 reference_G_track:"general",socket_profile_spec:null,source_target_socket_count:4});
"""
        result=subprocess.run([node,"-e",code,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)

    def test_v919_expanded_fjo_menu_changes_rebind_exact_existing_layout(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const block=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i+a.length);assert(i>=0&&j>i,a);return src.slice(i,j);};
const sections=[
 block("let oilUseIntent=true;","function oilCompatibility()"),
 block("function installedConsumableScopeMatches(data)","function renderInstalledFlaskChoices(data)"),
 block("async function chooseInstalledFlask()","function renderOilPreparationChoices("),
 block("function chooseInstalledOilLoadout()","function renderVerifiedGemChoices()"),
 block("async function reuseVerifiedGemVariant(","async function chooseVerifiedGem()"),
 block("function verifiedInstalledGearScopeMatchesRun(","function verifiedExistingBudgetScopeMatchesRun()"),
 block("function explicitOilPreparationRequested()","function explicitGemPreparationRequested()"),
 block("function seasonBuildInputScope(forUserVariant=false)","async function recoverVerifiedFjSelection(")
].join("\n");
const nodes={},$=id=>nodes[id]??={value:"",checked:false,type:"text",options:[],querySelectorAll:()=>[]};
for(const k of ["oil_main","oil_off","optimizer-oil-enabled","manual-t-mode"])$(k).type="checkbox";
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const build="12.1.5.70961",A="a".repeat(64),B="b".repeat(64),C="c".repeat(64),D="d".repeat(64),X="e".repeat(64);
const make=(sha,F,oil)=>({installed_manifest_sha256:sha,flask_item_id:F,
 reference_G_track:"general",socket_profile_spec:"mage/frost",socket_total:5,
 special_gem_id:240983,selected_oil_item_ids_by_hand:oil?{main_hand:243734}:{}});
const a=make(A,241324,true),b=make(B,241325,true),c=make(C,241325,false),d=make(D,241324,false);
const menu={...a,verified_variant_count:2,display_name:"oil"};
const gear=sha=>({installed_manifest_sha256:sha,season_build:build,
 status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
 reference_G_track:"general",weapon_forms:{"mage/frost":"one_hand"}});
const state={seasonGear:gear(A),seasonGearTargetIlevel:334,seasonOptionRequestEpoch:0,
 verifiedExistingBudget:{old:true},verifiedBaseFlaskInstalls:[],oilLoadouts:[menu],
 oilCatalog:{schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,target_ilevel:334,verified_gem_installs:[a,b,c,d]}};
for(const [id,val] of Object.entries({"season-game-build":build,"ilevel":"334",spec:"mage/frost",
 "season-target-socket-count":"5","season-existing-special-gem-id":"240983","season-selected-flask-id":"241324",
 "season-verified-flask":"241324","optimizer-oil-loadout":A,"optimizer-oil-main-id":"243734",
 "season-verified-budget":"f".repeat(64),final_T:"3500",trinket1:"111",trinket2:"222"}))$(id).value=val;
$("oil_main").checked=true;$("optimizer-oil-enabled").checked=true;$("manual-t-mode").checked=true;
const calls=[],notices=[];let stale=false;
const run=Function("state","$","field","valueInt","api","installSeasonGearHints","setTrinketSelection","fillGearRows",
 "renderSeasonOptionCatalog","restoreInstalledSeasonOptionCatalog","updateBudgetPreview","setNotice","oilCompatibility",
 "refreshDefaultConsumableSummaries",sections+"\nreturn {chooseInstalledFlask,applyOilUseToggle,bindUniqueInstalledOilVariant};"
)(state,$,field,valueInt,async url=>{
 assert(url.startsWith("/api/v1/season-gear?"));const sha=url.split("installed_manifest_sha256=")[1];
 calls.push("gear:"+sha);if(stale)$("season-target-socket-count").value="6";return gear(sha);
},g=>{state.seasonGear=g;state.seasonGearTargetIlevel=null;},(id,v)=>$(id).value=v,()=>{},()=>{},
 async obj=>{calls.push("options:"+obj.installed_manifest_sha256);},()=>{},s=>notices.push(s),()=>{},()=>{});
const expected=sha=>["gear:"+sha,"options:"+sha];
(async()=>{
 $("season-verified-flask").value="241325";await run.chooseInstalledFlask();
 assert.equal(state.seasonGear.installed_manifest_sha256,B);assert.deepStrictEqual(calls,expected(B));
 assert.equal(field("season-verified-budget"),"");assert.equal(state.verifiedExistingBudget,null);
 calls.length=0;await run.chooseInstalledFlask();assert.deepStrictEqual(calls,[]);
 $("optimizer-oil-enabled").checked=false;await run.applyOilUseToggle();
 assert.equal(state.seasonGear.installed_manifest_sha256,C);assert.deepStrictEqual(calls,expected(C));
 calls.length=0;$("optimizer-oil-enabled").checked=true;await run.applyOilUseToggle();
 assert.equal(state.seasonGear.installed_manifest_sha256,B);assert.deepStrictEqual(calls,expected(B));
 assert.equal(field("season-existing-special-gem-id"),"240983");assert.equal(field("season-target-socket-count"),"5");
 assert.equal(field("final_T"),"3500");assert.deepStrictEqual([field("trinket1"),field("trinket2")],["111","222"]);
 calls.length=0;$("season-verified-flask").value="999999";await run.chooseInstalledFlask();
 assert.equal(state.seasonGearTargetIlevel,null);assert.deepStrictEqual(calls,[]);
 assert(notices.at(-1).includes("계산 시작 시 준비합니다"));
 $("season-verified-flask").value="241324";state.oilCatalog.verified_gem_installs.push(make(X,241324,true));
 await assert.rejects(()=>run.chooseInstalledFlask(),/환경 데이터가 여러 개/);assert.deepStrictEqual(calls,[]);
 state.oilCatalog.verified_gem_installs.pop();stale=true;
 await assert.rejects(()=>run.chooseInstalledFlask(),/조회 중 선택 조건/);
 assert.deepStrictEqual(calls,["gear:"+A]);assert.equal(state.seasonGearTargetIlevel,null);
 console.log("V919_EXPANDED_FJO_EXACT_MENU_REUSE_PASS");
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        self.assertIn("V919_EXPANDED_FJO_EXACT_MENU_REUSE_PASS",result.stdout)

    def test_v924_named_gem_choice_no_receipt_or_socket_override(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const block=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i+a.length);assert(i>=0&&j>i,a);return src.slice(i,j);};
const sections=[
 block("function installedConsumableScopeMatches(data)","function renderInstalledFlaskChoices(data)"),
 block("function matchingInstalledGemVariants(","function runeCompatibility()"),
 block("function explicitOilPreparationRequested()","function explicitGemPreparationRequested()")
].join("\n");
const nodes={},$=id=>nodes[id]??={value:"",checked:false,options:[],
 replaceChildren(...xs){this.options=[...xs];this.value=xs[0]?.value||"";},
 appendChild(x){this.options.push(x);}};
const field=id=>String($(id).value??"").trim(),valueInt=id=>Number(field(id));
const option=(value,textContent)=>({value:String(value),textContent});
const build="12.1.5.70961",A="a".repeat(64),B="b".repeat(64),C="c".repeat(64),
 D="d".repeat(64),E="e".repeat(64),F="f".repeat(64),X="1".repeat(64);
const make=(sha,overrides={})=>({installed_manifest_sha256:sha,flask_item_id:241324,
 reference_G_track:"general",socket_profile_spec:"mage/frost",socket_total:5,
 special_gem_id:240983,official_name_ko:"특수보석 A",selected_oil_item_ids_by_hand:{main_hand:243734},
 J:92,F:165,simc_revision:"revision-"+sha[0],ordinary_gem_item_ids:[11,12,13,14],...overrides});
const a=make(A,{automatic_reuse_group:A}),b=make(B,{automatic_reuse_group:A,simc_revision:"revision-a"}),
 c=make(C,{special_gem_id:null,socket_total:4,socket_profile_spec:undefined}),
 d=make(D,{special_gem_id:null,socket_total:6}),
 e=make(E,{flask_item_id:241325}),f=make(F,{socket_profile_spec:"mage/fire"}),
 x=make(X,{selected_oil_item_ids_by_hand:{}});
const state={seasonGear:{installed_manifest_sha256:A},seasonGearTargetIlevel:334,
 verifiedExistingBudget:{old:true},oilCatalog:{schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:build,target_ilevel:334,verified_gem_installs:[a,b,c,d,e,f,x]}};
for(const [id,val] of Object.entries({"season-game-build":build,"ilevel":"334",spec:"mage/frost",
 "season-target-socket-count":"5","season-existing-special-gem-id":"240983",
 "season-selected-flask-id":"241324","optimizer-oil-main-id":"243734",
 "season-verified-budget":"9".repeat(64),final_T:"3500"}))$(id).value=val;
$("manual-t-mode").checked=true;
const calls=[],notices=[];let stale=false,oil=true;
const run=Function("state","$","field","valueInt","option","document",
 "selectedFullVerifiedOil","bindExactInstalledGearVariant","setNotice","updateSeasonSocketBreakdown",
 "updateBudgetPreview","let oilUseIntent=true;"+sections+
 "\nreturn {renderVerifiedGemChoices,chooseVerifiedGem,reuseVerifiedGemVariant,setOil:v=>oilUseIntent=v};"
)(state,$,field,valueInt,option,{getElementById:$},()=>oil?{ok:true}:null,
 async ({sha,build:scope,level,stillMatches})=>{
   calls.push(sha);assert.equal(scope,build);assert.equal(level,334);assert(stillMatches());
   if(stale){$("season-target-socket-count").value="7";assert(!stillMatches());state.seasonGearTargetIlevel=null;return false;}
   state.seasonGear.installed_manifest_sha256=sha;state.seasonGearTargetIlevel=334;return true;
 },s=>notices.push(s),()=>{},()=>{});
const selector=$("season-verified-special-gem");
const entries=()=>selector.options.map(o=>o.value);
(async()=>{
 run.renderVerifiedGemChoices();
 assert.deepStrictEqual(entries(),["none","gem:240983"]);
 assert.equal(selector.value,"gem:240983");
 assert.equal(selector.options[1].textContent,"특수보석 A");
 // Same name once; existing active exact A is retained internally.
 selector.value="gem:240983";await run.chooseVerifiedGem();
 assert.deepStrictEqual(calls,[A]);
 assert.equal(field("season-verified-budget"),"");
 assert.equal(state.verifiedExistingBudget,null);assert.equal(field("final_T"),"3500");
 // A genuinely conflicting same-intent row cannot ride the active SHA.
 delete b.automatic_reuse_group;b.J=96;b.ordinary_gem_item_ids=[21,22,23,24];
 await assert.rejects(()=>run.reuseVerifiedGemVariant(),/여러 개/);
 assert.deepStrictEqual(calls,[A]);assert.equal(state.seasonGearTargetIlevel,null);
 // Count is independent; removing the special gem does not change it.
 $("season-target-socket-count").value="6";
 selector.value="none";await run.chooseVerifiedGem();
 assert.equal(field("season-existing-special-gem-id"),"");assert.equal(field("season-target-socket-count"),"6");
 assert.deepStrictEqual(calls,[A,D]);
 // Explicit internal SHA values are not accepted as user input.
 selector.value="exact:"+B;await run.chooseVerifiedGem();
 assert.deepStrictEqual(calls,[A,D]);
 // Choosing a gem at an insufficient socket count does not change count or bind.
 $("season-target-socket-count").value="4";
 selector.value="gem:240983";await run.chooseVerifiedGem();
 assert.equal(field("season-target-socket-count"),"4");assert.equal(state.seasonGearTargetIlevel,null);
 assert.deepStrictEqual(calls,[A,D]);
 $("season-target-socket-count").value="5";
 await assert.rejects(()=>run.chooseVerifiedGem(),/여러 개/);
 assert.deepStrictEqual(calls,[A,D]);
 // Source conflict remains internal; there is no extra saved-receipt choice.
 assert.deepStrictEqual(entries(),["none","gem:240983"]);
 // A later unique verified match still uses the old exact binding.
 state.oilCatalog.verified_gem_installs=state.oilCatalog.verified_gem_installs.filter(v=>v.installed_manifest_sha256!==B);
 stale=true;
 await assert.rejects(()=>run.chooseVerifiedGem(),/조회 중 선택 조건/);
 assert.deepStrictEqual(calls,[A,D,A]);assert.equal(state.seasonGearTargetIlevel,null);
 $("season-game-build").value="12.1.5.70960";run.renderVerifiedGemChoices();
 assert(selector.options.every(o=>o.value==="none"||o.disabled));
 console.log("V924_NAMED_GEM_USER_INTENT_PASS");
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        self.assertIn("V924_NAMED_GEM_USER_INTENT_PASS",result.stdout)

    def test_v926_named_oil_union_preserves_physical_intent(self):
        import shutil,subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const a=src.indexOf("function renderOilPreparationChoices(data)"),b=src.indexOf("function renderInstalledOilLoadouts(data)",a);
assert(a>=0&&b>a);
const nodes={},$=id=>nodes[id]??={value:"",checked:false,options:[],
 replaceChildren(...xs){this.options=xs;this.value=xs[0]?.value||"";},
 appendChild(x){this.options.push(x);}};
const field=id=>String($(id).value??"").trim(),option=(value,textContent)=>({value:String(value),textContent});
const A="a".repeat(64),B="b".repeat(64),build="12.1.5.70961";
const raw=(id,name)=>({physical_item_id:id,name_enUS:name,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,source_quality_rank:2});
const data={status:"VERIFIED_INSTALLED_OIL_LOADOUTS",game_build:build,
 oil_preparation_source:{status:"OIL_PREPARATION_SOURCE_IDENTIFIED",items:[raw(11,"Oil A"),raw(22,"Oil B")]},
 items:[{installed_manifest_sha256:A,selected_oil_item_ids_by_hand:{main_hand:11},oil_item_names_by_id:{"11":"기름 A"}},
 {installed_manifest_sha256:B,selected_oil_item_ids_by_hand:{main_hand:33,off_hand:11},oil_item_names_by_id:{"33":"기름 C","11":"기름 A"}}],
 verified_gem_installs:[{installed_manifest_sha256:A,flask_item_id:241324}]};
const state={oilCatalog:data,seasonGear:{installed_manifest_sha256:A},seasonGearTargetIlevel:334,verifiedExistingBudget:{}};
let scoped=true,dual=false,updates=0;
const run=Function("$","field","option","document","state","installedConsumableScopeMatches",
 "oilNeedsOffhand","syncOilUseToggle","updateBudgetPreview","buttonState","setNotice",
 "let oilUseIntent=true;"+src.slice(a,b)+"return {renderOilPreparationChoices,chooseOilPreparationCandidate,setUse:v=>oilUseIntent=v};")
 ($,field,option,{getElementById:$},state,()=>scoped,()=>dual,()=>{},()=>updates++,()=>{},()=>{});
const values=hand=>$("oil-preparation-"+hand).options.map(o=>o.value).sort();
run.renderOilPreparationChoices(data);
assert.deepStrictEqual(values("main"),["","11","22","33"]);
assert.equal($("oil-choice-off-field").hidden,true);
assert.equal($("oil-preparation-off").disabled,true);
$("oil-preparation-main").value="11";run.chooseOilPreparationCandidate("main");
assert.equal(field("optimizer-oil-main-id"),"11");assert.equal(field("season-oil-main-id"),"11");
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedExistingBudget,null);
run.renderOilPreparationChoices(data);
assert.equal($("oil-preparation-main").value,"11");
run.chooseOilPreparationCandidate("main");assert.equal(updates,1);
$("oil-preparation-main").value="22";run.chooseOilPreparationCandidate("main");
assert.equal(field("optimizer-oil-main-id"),"22");assert.equal(updates,2);
dual=true;run.renderOilPreparationChoices(data);
assert.equal($("oil-choice-off-field").hidden,false);
$("oil-preparation-off").value="11";run.chooseOilPreparationCandidate("off");
assert.equal(field("optimizer-oil-off-id"),"11");assert.equal(updates,3);
$("oil-preparation-main").value="999";run.chooseOilPreparationCandidate("main");assert.equal(updates,3);
scoped=false;$("oil-preparation-main").value="33";run.chooseOilPreparationCandidate("main");assert.equal(updates,3);
run.renderOilPreparationChoices(data);assert.equal($("oil-preparation-main").options.filter(x=>!x.disabled).length,1);
assert.equal(field("optimizer-oil-main-id"),"22");
run.setUse(false);run.renderOilPreparationChoices(data);
assert.equal($("oil-preparation-main").disabled,true);
console.log("V926_NAMED_OIL_UNION_PASS");
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        self.assertIn("V926_NAMED_OIL_UNION_PASS",result.stdout)

    def test_v936_incomplete_oil_intent_never_starts_preparation(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const cut=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i+a.length);assert(i>=0&&j>i,a);return src.slice(i,j);};
const nodes={},$=id=>nodes[id]??={value:"",checked:false};
const field=id=>String($(id).value).trim();
const state={seasonGear:{weapon_forms:{"warrior/fury":"dual_two_hand","mage/fire":"one_hand"}}};
let calls=0;
const run=Function("state","$","field","installedConsumableScopeMatches","explicitGemPreparationRequested","reuseVerifiedGemVariant","buildSeasonEnvironment",
 "let oilUseIntent=true;"+cut("function explicitOilPreparationRequested()","function explicitGemPreparationRequested()")+
 cut("async function prepareUserSelectedEnvironment()","function selectedInstalledEnvironmentConflict()")+
 "return {selectedOilInputIssue,prepareUserSelectedEnvironment,setUse:v=>oilUseIntent=v};")
 (state,$,field,()=>false,()=>false,async()=>false,async()=>{calls++;return true;});
(async()=>{
 $("spec").value="warrior/fury";$("season-selected-flask-id").value="101";
 assert.equal(run.selectedOilInputIssue(),"","initial list preparation remains possible");
 $("season-oil-main-id").value="11";
 assert.match(run.selectedOilInputIssue(),/보조무기/);
 await assert.rejects(run.prepareUserSelectedEnvironment(),/보조무기/);
 assert.equal(calls,0);
 $("season-oil-off-id").value="22";
 assert.equal(run.selectedOilInputIssue(),"");
 await run.prepareUserSelectedEnvironment();assert.equal(calls,1);
 $("season-oil-main-id").value="";
 await assert.rejects(run.prepareUserSelectedEnvironment(),/주무기/);assert.equal(calls,1);
 $("spec").value="mage/fire";$("season-oil-main-id").value="11";
 await assert.rejects(run.prepareUserSelectedEnvironment(),/보조무기/);assert.equal(calls,1);
 $("season-oil-off-id").value="";
 await run.prepareUserSelectedEnvironment();assert.equal(calls,2);
 run.setUse(false);assert.equal(run.selectedOilInputIssue(),"");
 console.log("V936_OIL_INTENT_PRECHECK_PASS");
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        self.assertIn("V936_OIL_INTENT_PRECHECK_PASS",result.stdout)

    def test_actual_js_select_and_start_reuse_or_build_selected_only(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const block=(a,b)=>{
 const start=src.indexOf(a),end=src.indexOf(b,start+a.length);
 assert(start>=0&&end>start,"missing JS block: "+a);return src.slice(start,end);
};
const sections=[
 block("function validTargetIlevel()","function hasRequiredSelections()"),
 block("function oilNeedsOffhand()","function syncOilUseToggle()"),
 block("function installedConsumableScopeMatches(data)","function renderInstalledFlaskChoices(data)"),
 block("function chooseOilPreparationCandidate(hand) {","function renderInstalledOilLoadouts(data)"),
 block("function matchingInstalledGemVariants(","function renderVerifiedGemChoices()"),
 block("async function reuseVerifiedGemVariant(","async function chooseVerifiedGem()"),
 block("function verifiedInstalledGearScopeMatchesRun(","function verifiedExistingBudgetScopeMatchesRun()"),
 block("function explicitOilPreparationRequested() {","function buildRequest()")
].join("\n");
const nodes={},$=id=>nodes[id]??=({value:"",checked:false});
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const sha="a".repeat(64),newSha="b".repeat(64),wrongSha="c".repeat(64),build="12.1.5.70961";
const base={installed_manifest_sha256:sha,flask_item_id:241324,
 reference_G_track:"general",socket_total:4,special_gem_id:null,
 selected_oil_item_ids_by_hand:{}};
const oil={...base,installed_manifest_sha256:newSha,
 selected_oil_item_ids_by_hand:{main_hand:243734}};
const gear=id=>({installed_manifest_sha256:id,season_build:build,
 status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
 source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
 reference_G_track:"general",weapon_forms:{"mage/frost":"one_hand"}});
const state={seasonGearTargetIlevel:334,seasonGear:gear(sha),
 verifiedExistingBudget:{sha},verifiedBaseFlaskInstalls:[],oilLoadouts:[],
 oilCatalog:{schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,
 target_ilevel:334,verified_gem_installs:[base],
 oil_preparation_source:{status:"OIL_PREPARATION_SOURCE_IDENTIFIED",
 items:[{physical_item_id:243734,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 user_selectable:false}]}}};
$("season-game-build").value=build;
$("spec").value="mage/frost";
$("season-verified-budget").value=sha;
$("season-selected-flask-id").value="241324";
$("oil-preparation-main").value="243734";
$("ilevel").value="334";
$("season-target-socket-count").value="4";
const calls=[];let buildMode="exact",bindMode="exact";
const bind=id=>{state.seasonGear=gear(id);state.seasonGearTargetIlevel=334;};
const run=Function("state","$","field","valueInt","syncOilUseToggle",
 "updateBudgetPreview","buttonState","setNotice","buildSeasonEnvironment",
 "prepareSelectedExistingEnvironment","bindExactInstalledGearVariant","switchView",
 "let oilUseIntent=true;"+sections+"\nreturn {chooseOilPreparationCandidate,prepareSeasonBeforeOptimizerStart,optimizerNeedsSeasonPreparation,matchingInstalledGemVariants};"
)(state,$,field,valueInt,()=>{},()=>{},()=>{},()=>{},
 async selected=>{
   calls.push("build:"+selected);
   // A READY response alone is not enough: model the subsequent exact
   // gear binding and refreshed independently verified F/J/O rows.
   if(buildMode==="exact"){
     state.oilCatalog.verified_gem_installs=[base,oil];
     state.oilLoadouts=[oil];bind(newSha);
   }else bind(wrongSha);
   return {web_environment_scope:{environment_ready:true,environment_installed:true}};
 },
 async()=>{throw Error("UNEXPECTED_OLD_BUDGET");},
 async ({sha,stillMatches})=>{
   calls.push("bind:"+sha);
   assert(stillMatches(),"exact variant predicate");
   if(bindMode==="stale")return false;
   bind(sha);return true;
 },()=>{});
(async()=>{
 run.chooseOilPreparationCandidate("main");
 assert.equal(field("optimizer-oil-main-id"),"243734","physical oil intent");
 assert.equal(field("season-oil-main-id"),"243734","Build physical oil");
 assert.equal(field("season-selected-flask-id"),"241324","explicit F preserved");
 assert.equal(field("season-verified-budget"),"","old O=0 SHA cleared");
 assert.equal(state.verifiedExistingBudget,null,"old budget object cleared");
 assert.equal(state.seasonGearTargetIlevel,null,"old ready scope revoked");
 assert.deepStrictEqual(run.matchingInstalledGemVariants({allowPendingOil:true}),[],
   "explicit unverified oil cannot borrow O=0");
 assert.equal(await run.prepareSeasonBeforeOptimizerStart(),true);
 assert.deepStrictEqual(calls,["build:true"],"selected-only Build on real miss");
 assert.equal(state.seasonGear.installed_manifest_sha256,newSha);
 assert.equal(run.optimizerNeedsSeasonPreparation(),false);
 calls.length=0;
 assert.equal(await run.prepareSeasonBeforeOptimizerStart(),false,"already bound");
 assert.deepStrictEqual(calls,[],"no repeated Build or binding");
 state.seasonGearTargetIlevel=null;
 assert.equal(await run.prepareSeasonBeforeOptimizerStart(),true);
 assert.deepStrictEqual(calls,["bind:"+newSha],"exact existing layout, no Build");
 // Stale scope during the read must not become an expensive cache miss.
 calls.length=0;state.seasonGearTargetIlevel=null;bindMode="stale";
 await assert.rejects(()=>run.prepareSeasonBeforeOptimizerStart(),/보석 구성 조회 중 선택 조건/);
 assert.deepStrictEqual(calls,["bind:"+newSha],"no Build after stale bind");
 bindMode="exact";
 // READY receipt with wrong installed identity must fail closed.
 calls.length=0;state.seasonGearTargetIlevel=null;
 state.oilCatalog.verified_gem_installs=[base];state.oilLoadouts=[];
 buildMode="wrong";
 await assert.rejects(()=>run.prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
 assert.deepStrictEqual(calls,["build:true"]);
 assert.equal(run.optimizerNeedsSeasonPreparation(),true);
 // A stale catalogue must not alter previously chosen physical intent.
 calls.length=0;state.oilCatalog.game_build="12.1.5.70960";
 $("oil-preparation-main").value="999999";
 run.chooseOilPreparationCandidate("main");
 assert.equal(field("optimizer-oil-main-id"),"243734","stale catalog cannot replace intent");
 assert.deepStrictEqual(calls,[]);
 console.log("V916_EXACT_SELECTED_OIL_ROUTING_PASS");
})().catch(e=>{console.error(e.stack);process.exit(1)});
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)



class CombinedEmbellishmentUI(unittest.TestCase):
    def test_server_marker_combined_count_and_selection_removal(self):
        import shutil, subprocess
        from pathlib import Path
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        raw=Path(__file__).resolve().parents[1]/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),vm=require("vm"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const a=src.indexOf("function combinedEmbellishmentStatus(");
const b=src.indexOf("function refreshEquipmentSelectionUI(",a);
assert(a>=0&&b>a,"missing combined UI projection");
const marker=(id,cap)=>({limit_category_id:id,equipment_quantity:cap});
const fixed={item_id:91,inherent_crafted_input:marker(42,2)};
const strict={item_id:92,inherent_crafted_input:marker(42,1)};
const other={item_id:93,inherent_crafted_input:marker(43,2)};
const ordinary={item_id:94};
const variable={item_id:95,inherent_crafted_input:marker(42,2)};
const state={seasonGear:{choices:{special_effect_gear_candidate:[fixed,strict,other,ordinary],
 selectable_stat_craft:[variable]}}};
let specials=[],crafts=[];
const note={textContent:""};
const row=value=>({querySelector:()=>({value})});
const $=id=>id==="combined-embellishment-note"?note:{querySelectorAll:()=>
  (id==="special-rows"?specials:crafts).map(row)};
const run=vm.runInNewContext(src.slice(a,b)+"\nrefreshCombinedEmbellishmentStatus",{state,$});
function check(s,c,want,label){
  specials=s.map(String);crafts=c;
  const result=run();
  assert.deepStrictEqual([result.inherent,result.added,result.total,result.cap,result.remaining,result.blocked],want,label);
  assert(note.textContent.includes("합계 "+result.total+"/"+result.cap+"개"),label+" display");
  return result;
}
check([94],["a","b"],[0,2,2,2,0,false],"ordinary plus two");
check([91],["a",""],[1,1,2,2,0,false],"one plus one");
assert(check([91],["a","b"],[1,2,3,2,0,true],"over cap").reason);
check([],["a","b"],[0,2,2,2,0,false],"remove inherent");
check([91,91],[],[2,0,2,2,0,false],"two inherent count (slot duplicate validated separately)");
check([92],["a"],[1,1,2,1,0,true],"source-specific smaller limit");
check([91,93],[],[2,0,2,2,0,true],"category conflict");
check([999],[],[0,0,0,2,2,false],"unknown not invented");
check([],["inherent_craft_95"],[1,0,1,2,1,false],"variable inherent once");
check([91],["inherent_craft_95"],[2,0,2,2,0,false],"variable and fixed");
check([91],["inherent_craft_95","a"],[2,1,3,2,0,true],"variable fixed added over cap");
assert(src.includes("!hasRequiredSelections()||oilPending||combined?.blocked===true"),"button preflight");
assert(src.includes("if(combined?.blocked)throw Error(combined.reason)"),"request preflight");
"""
        result=subprocess.run([node,"-e",script,str(raw)],capture_output=True,
                              text=True,encoding="utf8",timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)

if __name__=="__main__":unittest.main()
