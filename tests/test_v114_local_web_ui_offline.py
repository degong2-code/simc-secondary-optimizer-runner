"""P1-WEB-2 static HTML/UI/HTTP regression. Strictly no SimC Native calls."""
from html.parser import HTMLParser
import pathlib,sys,unittest
from fastapi.testclient import TestClient
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as api

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set();self.scripts=[];self.links=[]
        self.forms=0
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if "id" in d:
            if d["id"] in self.ids:raise AssertionError("DUPLICATE_ID "+d["id"])
            self.ids.add(d["id"])
        if tag=="script":self.scripts.append(d)
        if tag=="link":self.links.append(d)
        if tag=="form":self.forms+=1

class RealHTTPPageOffline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(api.create_app(token="ui-offline-token"),
              base_url="http://127.0.0.1:8765")
        cls.head={"x-simc-local-token":"ui-offline-token",
                  "origin":"http://127.0.0.1:8765"}

    def test_v353_task_first_view_and_dark_tactical_accessibility(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        self.assertIn('<meta name="color-scheme" content="dark">',page)
        self.assertIn('aria-label="화면 구획 이동"',page)
        for dest in ("optimizer","settings","results","history"):
            self.assertIn('data-view-panel="'+dest+'"',page)
            self.assertIn('data-view="'+dest+'"',page)
        for ident in ("manual-t-mode","budget-preview-total","equipment-dialog",
                      "equipment-gallery","optimizer-form","season-build-btn",
                      "simc-technical-panel","start-btn","resume-btn","result-panel"):
            self.assertIn('id="'+ident+'"',page)
        self.assertEqual(page.count('id="optimizer-form"'),1)
        self.assertIn('function switchView(view)',js)
        self.assertIn('function openEquipmentPicker(select,opener=null)',js)
        self.assertIn('function renderEquipmentGallery(query)',js)
        self.assertIn('function drawClassSpecTiles()',js)
        self.assertIn('function hasRequiredSelections()',js)
        self.assertIn('function refreshEquipmentSelectionUI()',js)
        self.assertIn('class-choice-tile',css)
        self.assertIn('equipment-card',css)
        self.assertIn('alt-row-metrics',css)
        for ident in ("class-choice-tiles","spec-choice-tiles","equipment-dialog-clear"):
            self.assertIn('id="'+ident+'"',page)
        self.assertIn('function updateManualTMode()',js)
        self.assertIn('switchView("settings");',js)
        self.assertIn('switchView("results");',js)
        self.assertIn('$("binary").checkValidity()',js)
        self.assertIn('$("optimizer-environment-state").textContent=ready?',js)
        self.assertIn('Number.isSafeInteger(Number(data?.T))',js)
        self.assertIn('selected_pair_95_only',js)
        for color in ("#1D1F24","#09090B","#24262B","#E8B34B"):
            self.assertIn(color,css)
        self.assertIn(':focus-visible',css)
        self.assertIn('@media(max-width:680px)',css)
        self.assertIn('@media(prefers-reduced-motion:reduce)',css)
        self.assertNotIn('--bg:#f5f6f4',css)
        self.assertNotIn('https://fonts.googleapis.com',css)

    def test_v379_source_candidate_join_is_not_presented_as_global_install_gate(self):
        """Execute the actual UI diagnosis against v343-like and pending cases."""
        import shutil,subprocess
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
const start=raw.indexOf('function diagnoseSeasonBuildEvidence(data) {');
const end=raw.indexOf('\nfunction showSeasonEnvironmentBuild(',start);
assert(start>=0&&end>start,'UI diagnosis function is missing');
const diagnose=Function(raw.slice(start,end)+
    '\nreturn diagnoseSeasonBuildEvidence;')();
const joined='DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING';
const base={
 web_environment_scope:{auto_initial_core_build_requested:true,
                        environment_ready:false,environment_installed:false},
 season_join:{status:joined},
 zero_history_build:{
    season_content_candidate_join_sealed:true,
    requires:['SOURCE_SEASON_JOIN_PENDING',
              'HIGHEST_QUALITY_GEM_J_SOURCE_PENDING']},
 source_compilation:{status:'COLLECTED_COMPILER_INPUTS_PENDING',
                     missing:['SIMC_PERMANENT_ENCHANT_SOURCE']}};
const one=diagnose(base);
assert.strictEqual(one.contentCandidatesJoined,true);
assert.strictEqual(one.sourceSealed,true);
assert.strictEqual(one.mode,'기본 자동 G/F 구축 요청');
assert.strictEqual(one.compilerMissingCount,1);
assert(one.firstMissing.includes('SIMC_PERMANENT_ENCHANT_SOURCE'));
assert.strictEqual(one.requiredMissingCount,1);
assert.strictEqual(one.isEnvironmentReady,false);
const noCompiler={...base,
  source_compilation:{status:'FRESH_V191_V211_V213_COMPILED_UNADMITTED',
                      missing:[]}};
assert(diagnose(noCompiler).firstMissing.includes(
    'HIGHEST_QUALITY_GEM_J_SOURCE_PENDING'));
const ready={...noCompiler,web_environment_scope:{
  auto_initial_core_build_requested:true,
  environment_ready:true,environment_installed:true}};
assert.strictEqual(diagnose(ready).isEnvironmentReady,true);
const advanced={...base,web_environment_scope:{
  local_native_G_requested:true,auto_initial_core_build_requested:false}};
assert.strictEqual(diagnose(advanced).mode,'고급 선택 Native 요청');
const sourceOnly={...base,web_environment_scope:{
  auto_initial_core_build_requested:false}};
assert.strictEqual(diagnose(sourceOnly).mode,'원본 확인·수집 요청');
const noSeal={...base,zero_history_build:{
  season_content_candidate_join_sealed:false,
  requires:['SOURCE_SEASON_JOIN_PENDING']}};
assert.strictEqual(diagnose(noSeal).requiredMissingCount,1);
const coreOwners={...base,zero_history_build:{
  ...base.zero_history_build,
  required_core_source_owner_report:{
    original_source_owner_numeric_present:{
      G:true,J:false,F:true,O:false},
    explicit_no_oil_awaits_v222:true
  }}};
const ownerStatus=diagnose(coreOwners).coreOwnerSummary;
assert(ownerStatus.includes('G=원본 확인'));
assert(ownerStatus.includes('J=증거 대기'));
assert(ownerStatus.includes('F=원본 확인'));
assert(ownerStatus.includes('O=기름 미사용·v222 확정 전'));
assert.strictEqual(diagnose(base).coreOwnerSummary,null);
assert(!raw.includes('활성 시즌·레이드 적용 조건 미확정으로 설치를 보류합니다.'));
assert(raw.includes('diagnosed.firstMissing'));
"""
        result=subprocess.run([binary,"-e",harness,
              str(ROOT/"runner/webui/app.js")],
              capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_v384_source_diagnostic_copy_is_explicit_bounded_and_read_only(self):
        """Actual UI JS: pending/READY/unknown evidence without path/secret echo."""
        import shutil,subprocess
        page=self.client.get("/").text
        self.assertIn('id="season-diagnostic-copy-btn"',page)
        self.assertIn('id="season-diagnostic-copy-btn" class="btn secondary" disabled',page)
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
const start=raw.indexOf('function compactSeasonBuildReceipt(data,forUserVariant=false) {');
const end=raw.indexOf('\nasync function copySeasonBuildDiagnostic()',start);
assert(start>=0&&end>start,'diagnostic function missing');
const compact=Function('seasonBuildRecoveryPlan',raw.slice(start,end)+
  '\nreturn compactSeasonBuildReceipt;')(()=>null);
const first={
 web_environment_scope:{
   game_build:'12.1.5.70783',target_ilevel:334,
   environment_ready:false,environment_installed:false,
   auto_initial_core_build_requested:true},
 source_compilation:{
   status:'COLLECTED_COMPILER_INPUTS_PENDING',
   missing:['GENERATED_PERMANENT'],
   source_catalog_path:'C:\\private\\source\\credential.json'},
 zero_history_build:{
   native_G_status:'G_NATIVE_RATING_OBSERVATION_PENDING',
   requires:['SOURCE_SEASON_JOIN_PENDING','G_NATIVE_RATING_OBSERVATION_PENDING'],
   required_core_source_owner_report:{
     original_source_owner_numeric_present:{G:true,J:false,F:true,O:false},
     original_source_owner_missing_for_selected_request:['J','O'],
     oil_selection_status:'EXPLICIT_NO_OIL_AWAITING_V222',
     explicit_no_oil_awaits_v222:true,
     full_environment_installed_verified_by_v212:false}},
 blizzard_client_secret:'THIS_SHOULD_NOT_LEAK',
 native_G_binary:'C:\\private\\simc.exe'
};
const p=JSON.parse(compact(first));
assert.strictEqual(p.game_build,'12.1.5.70783');
assert.strictEqual(p.target_ilevel,334);
assert.deepStrictEqual(p.compiler_missing,['GENERATED_PERMANENT']);
assert.deepStrictEqual(p.core_numeric_owner_missing,['J','O']);
assert.strictEqual(p.core_numeric_owner_present.G,true);
assert.strictEqual(p.core_numeric_owner_present.J,false);
assert.strictEqual(p.installed_by_v212,false);
assert.strictEqual(p.explicit_no_oil_awaits_v222,true);
assert.strictEqual(p.verified_budget,null);
assert.strictEqual(p.environment_ready,false);
assert.strictEqual(p.source_mode.native_O,null);
assert(!compact(first).includes('private'));
assert(!compact(first).includes('THIS_SHOULD_NOT_LEAK'));
assert(!compact(first).includes('simc.exe'));
const cached=JSON.parse(compact({
 web_environment_scope:{
   environment_ready:true,environment_installed:true,
   reused_verified_installed_season:true},
 status:'VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED',
 installed_manifest_sha256:'a'.repeat(64),
 G:2850,J:92,F:165,B:3107,T:3107,
 O:{crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0}
}));
assert.strictEqual(cached.environment_ready,true);
assert.strictEqual(cached.compiler_missing,null);
assert.strictEqual(cached.core_numeric_owner_present,null);
assert.strictEqual(cached.installed_by_v212,null);
assert.strictEqual(cached.verified_budget.T,3107);
assert.strictEqual(cached.installed_manifest_sha256,'a'.repeat(64));
assert.strictEqual(cached.new_native_calls,null);
const invalid=JSON.parse(compact({
 source_compilation:{missing:['C:\\PRIVATE\\TOKEN','GENERATED_GEM']},
 zero_history_build:{requires:['V216_INTERNAL:TOPSECRET','J_SOURCE_PENDING']}
}));
assert.deepStrictEqual(invalid.compiler_missing,['GENERATED_GEM']);
assert.deepStrictEqual(invalid.requires,['J_SOURCE_PENDING']);
assert(!compact(invalid).includes('TOPSECRET'));
assert(raw.includes('lastSeasonDiagnosticReceipt=null;'));
assert(raw.includes('navigator.clipboard.writeText(lastSeasonDiagnosticReceipt)'));
assert(raw.includes('$("season-diagnostic-copy-btn").addEventListener("click",copySeasonBuildDiagnostic)'));
assert(raw.includes('"REQUEST_FAILED_NO_SOURCE_REPORT"'));
"""
        result=subprocess.run([binary,"-e",harness,
              str(ROOT/"runner/webui/app.js")],
              capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_v357_client_javascript_syntax_and_contract_when_node_available(self):
        import shutil,subprocess
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        result=subprocess.run([binary,"--check",
              str(ROOT/"runner/webui/app.js")],
              capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_v363_oil_default_on_verified_full_hand_real_js_functions(self):
        """Execute the actual source-bound JS functions with a minimal DOM."""
        import shutil,subprocess
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
const start=raw.indexOf('let oilUseIntent=true;');
const end=raw.indexOf('\nfunction runeCompatibility()',start);
assert(start>=0 && end>start,'oil function block not found');
const context=String.raw`
const state={seasonGear:{weapon_forms:{
  "warrior/fury":"dual_two_hand","paladin/retribution":"single_one_hand"
}},oilLoadouts:[],oilCatalog:null};
const nodes=Object.create(null);
function $(id){
  return nodes[id]||(nodes[id]={
    value:"",checked:false,disabled:false,textContent:"",open:false,options:[],
    replaceChildren(...xs){this.options=[...xs];this.value=xs[0]?.value||"";},
    appendChild(o){this.options.push(o);}
  });
}
function field(id){return String($(id).value).trim()}
function valueInt(id){return Number(field(id))}
function option(value,label){return {value:String(value),textContent:String(label)}}
function updateBudgetPreview(){}
function setNotice(){}
const document={querySelector(){return {open:false}}};
$("spec").value="warrior/fury";
$("ilevel").value="334";
$("season-target-socket-count").value="4";
`;
const test=String.raw`
const source=items=>({schema:"v113_verified_installed_oil_loadouts_v1",
 status:"VERIFIED_INSTALLED_OIL_LOADOUTS",target_ilevel:334,
 game_build:"12.2.0.0",items});
const item=(id,ids)=>({
  installed_manifest_sha256:id.repeat(64),display_name:id,
  selected_oil_item_ids_by_hand:ids
});
// No explicit or verified build: a sole installed old-season receipt cannot
// authorize F/O choices, even when game_build and target ilvl look valid.
const unbound=source([item("z",{main_hand:1999,off_hand:1998})]);
unbound.verified_flasks=[{physical_item_id:220001,
  simc_input_token:"unbound_flask",crafting_quality:3,F_rating:180}];
renderInstalledOilLoadouts(unbound);
renderInstalledFlaskChoices(unbound);
assert.strictEqual(state.oilLoadouts.length,0,"unbound build cannot approve O");
assert.strictEqual($("oil_main").checked,false,"unbound build never auto-selects O");
assert.strictEqual($("season-verified-flask").options.length,1,
  "unbound build cannot approve F");
assert.strictEqual(selectedFullVerifiedOil(),null);
state.verifiedInstalledBuildFromThisPage="12.2.0.0";
renderInstalledOilLoadouts(source([item("a",{main_hand:1001,off_hand:1002})]));
assert.strictEqual($("optimizer-oil-enabled").checked,true);
assert.strictEqual($("oil_main").checked,true);
assert.strictEqual($("oil_off").checked,true);
assert.strictEqual($("optimizer-oil-main-id").value,1001);
assert.strictEqual($("optimizer-oil-off-id").value,1002);
assert(selectedFullVerifiedOil());
// Deliberately clearing named selections must survive catalogue refresh.
state.oilSelectionTouched=true;
$("oil_main").checked=false;$("oil_off").checked=false;
$("optimizer-oil-main-id").value="";$("optimizer-oil-off-id").value="";
renderInstalledOilLoadouts(source([item("a",{main_hand:1001,off_hand:1002})]));
assert.equal($("oil_main").checked,false);
assert.equal($("oil_off").checked,false);
assert.equal(selectedFullVerifiedOil(),null);
$("optimizer-oil-enabled").checked=false;
applyOilUseToggle();
assert.strictEqual($("oil_main").checked,false);
assert.strictEqual($("oil_off").checked,false);
assert.strictEqual($("optimizer-oil-enabled").checked,false);
$("spec").value="paladin/retribution";
oilUseIntent=true;
renderInstalledOilLoadouts(source([item("b",{main_hand:2001})]));
assert.strictEqual($("optimizer-oil-enabled").checked,true);
assert.strictEqual($("oil_main").checked,true);
assert.strictEqual($("oil_off").checked,false);
assert(selectedFullVerifiedOil());
$("spec").value="warrior/fury";
$("oil_main").checked=false;$("oil_off").checked=false;
$("optimizer-oil-main-id").value="";
$("optimizer-oil-off-id").value="";
oilUseIntent=true;
renderInstalledOilLoadouts(source([item("a",{main_hand:1001,off_hand:1002}),
  item("c",{main_hand:1003,off_hand:1004})]));
assert.strictEqual($("optimizer-oil-enabled").checked,true);
assert.strictEqual($("oil_main").checked,false);
assert.strictEqual($("oil_off").checked,false);
assert.strictEqual(selectedFullVerifiedOil(),null);
$("oil_main").checked=false;$("oil_off").checked=false;
oilUseIntent=true;
renderInstalledOilLoadouts(source([item("d",{main_hand:1005})]));
assert.strictEqual($("optimizer-oil-enabled").checked,true);
assert.strictEqual(selectedFullVerifiedOil(),null);
assert.strictEqual($("oil_main").checked,false);

// v470: same ilvl does NOT authorize an old build's verified oil/flask.
$("season-game-build").value="12.1.5.70783";
$("oil_main").checked=false;$("oil_off").checked=false;
$("optimizer-oil-main-id").value="";
$("optimizer-oil-off-id").value="";
$("spec").value="paladin/retribution";
oilUseIntent=true;
const oldBuild=source([item("e",{main_hand:5001})]);
oldBuild.verified_flasks=[{physical_item_id:220001,
  simc_input_token:"old_season_flask",crafting_quality:3,F_rating:180}];
renderInstalledOilLoadouts(oldBuild);
renderInstalledFlaskChoices(oldBuild);
assert.strictEqual(state.oilLoadouts.length,0,"no stale oil source");
assert.strictEqual($("oil_main").checked,false,"restore never auto-fills stale oil");
assert.strictEqual($("optimizer-oil-loadout").options.length,1);
assert.strictEqual($("season-verified-flask").options.length,1,
  "old-build F is not a verified current F choice");
assert.strictEqual(selectedFullVerifiedOil(),null);
$("season-game-build").value="12.2.0.0";
renderInstalledOilLoadouts(oldBuild);
renderInstalledFlaskChoices(oldBuild);
assert.strictEqual(state.oilLoadouts.length,1);
assert.strictEqual($("oil_main").checked,true);
assert.strictEqual($("optimizer-oil-main-id").value,5001);
assert.strictEqual($("season-verified-flask").options.length,2);
assert(selectedFullVerifiedOil(),"matching sealed build admits O");
$("season-game-build").value="12.3.0.0";
assert.strictEqual(selectedFullVerifiedOil(),null,
  "editing a build must invalidate old O before async refresh");

`;
eval(context+raw.slice(start,end)+"\n"+test);
"""
        result=subprocess.run([binary,"-e",harness,
              str(ROOT/"runner/webui/app.js")],
              capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_m3_oil_disabled_reuses_exact_existing_zero_o_flask_or_blocks(self):
        """Only an unambiguous already-installed O=0 SHA may replace a positive O."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("function applyOilUseToggle(){");
const end=raw.indexOf("\nfunction oilCompatibility()",start);
assert(start>=0&&end>start);
const O="a".repeat(64),ZERO="b".repeat(64),OTHER="c".repeat(64);
const elements={
 "optimizer-oil-enabled":{checked:false},
 "optimizer-oil-loadout":{value:O},
 "oil_main":{checked:true},"oil_off":{checked:false},
 "optimizer-oil-main-id":{value:"243734"},
 "optimizer-oil-off-id":{value:""},
 "season-selected-flask-id":{value:""},
 "season-target-socket-count":{value:"4"},
 "season-existing-special-gem-id":{value:""},
 "season-verified-flask":{value:"",options:[{value:"241327"}]}
};
const $=id=>(elements[id]??={value:"",checked:false,options:[]});
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const state={oilLoadouts:[{installed_manifest_sha256:O,
 verified_flask_item_id:241327}],seasonGear:{installed_manifest_sha256:O},
 seasonGearTargetIlevel:334,
 verifiedBaseFlaskInstalls:[{installed_manifest_sha256:ZERO,
 flask_item_id:241327,socket_total:4,J:92,F:165}]};
const calls=[],notices=[],positiveRebind=[];
const apply=Function("state","$","field","valueInt",
 "oilCompatibility","syncOilUseToggle","updateBudgetPreview",
 "installedConsumableScopeMatches","chooseInstalledFlask","setNotice",
 "tryApplyDefaultOil","fullVerifiedOilMatch","selectedFullVerifiedOil",
 "bindUniqueInstalledOilVariant",
 "let oilUseIntent=true;\n"+raw.slice(start,end)+
 "\nreturn applyOilUseToggle;")(state,$,field,valueInt,()=>{},()=>{},()=>{},
 ()=>true,()=>{calls.push(field("season-verified-flask"));return Promise.resolve()},
 message=>notices.push(message),
 ()=>{$("optimizer-oil-loadout").value=O;
     $("oil_main").checked=true;
     $("optimizer-oil-main-id").value="243734";},
 ()=>true,()=>({installed_manifest_sha256:O}),
 ()=>{positiveRebind.push(field("optimizer-oil-loadout"));return Promise.resolve();});
(async()=>{
 await apply();
 assert.deepStrictEqual(calls,["241327"],
   "OFF_MUST_REUSE_EXISTING_VERIFIED_F_BINDING");
 assert.strictEqual($("oil_main").checked,false);
 assert.strictEqual($("optimizer-oil-main-id").value,"");
 assert.strictEqual($("season-verified-flask").value,"241327");
 // A second valid O=0 J budget cannot be guessed from the same flask ID.
 state.verifiedBaseFlaskInstalls.push({installed_manifest_sha256:OTHER,
 flask_item_id:241327,socket_total:4,J:108,F:165});
 state.seasonGearTargetIlevel=334;
 $("oil_main").checked=true;
 $("optimizer-oil-enabled").checked=false;
 await apply();
 assert.strictEqual(calls.length,1,"AMBIGUOUS_MUST_NOT_BIND_OR_GET");
 assert.strictEqual(state.seasonGearTargetIlevel,null);
 assert(notices.at(-1).includes("O=0 구성 검증"),
   "AMBIGUOUS_O_ZERO_MUST_REQUIRE_EXACT_VERIFIED_BUDGET");
 // If the user edited F, do not silently restore the old oil-install F.
 state.verifiedBaseFlaskInstalls.pop();
 state.seasonGearTargetIlevel=334;
 $("season-selected-flask-id").value="241328";
 $("oil_main").checked=true;
 await apply();
 assert.strictEqual(calls.length,1);
 assert.strictEqual(state.seasonGearTargetIlevel,null);
 // A previously bound no-oil SHA is not invalidated unnecessarily.
 state.seasonGear={installed_manifest_sha256:ZERO};
 state.seasonGearTargetIlevel=334;
 $("season-selected-flask-id").value="";
 await apply();
 assert.strictEqual(state.seasonGearTargetIlevel,334);
 // Reverse flow: verified unique positive O must also rebind the installed
 // source after the oil toggle is enabled (without new G/F or DPS Native).
 $("optimizer-oil-enabled").checked=true;
 await apply();
 assert.deepStrictEqual(positiveRebind,[O],
   "OIL_ON_MUST_CALL_EXISTING_EXACT_SHA_BINDER");
 assert.strictEqual(calls.length,1,"POSITIVE_O_MUST_NOT_REUSE_O_ZERO_FLASK");
 // Missing/stale installed gear authority does not request a positive rebind.
 state.seasonGear={};
 await apply();
 assert.strictEqual(positiveRebind.length,1,
   "MISSING_INSTALLED_SHA_CANNOT_REBIND_POSITIVE_O");
 console.log("M3_OIL_OFF_ON_VERIFIED_INSTALL_REBIND_NO_NATIVE_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",harness,
            str(ROOT/"runner/webui/app.js")],
            capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("M3_OIL_OFF_ON_VERIFIED_INSTALL_REBIND_NO_NATIVE_PASS",
                      result.stdout)

    def test_v361_linear_layout_and_approved_input_boundaries(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        form=page.split('<form id="optimizer-form"',1)[1].split('</form>',1)[0]
        env=form.split('<section class="panel conditions-panel"',1)[1].split('</section>',1)[0]
        gear=form.split('<section class="panel fixed-gear-panel"',1)[1].split('</section>',1)[0]
        self.assertIn('class="env-input-grid"',env)
        self.assertIn('grid-template-columns:repeat(12,minmax(0,1fr))',css)
        for ident in ("targets","season-target-socket-count","duration",
                      "optimizer-oil-enabled","food","omnium","augmentation",
                      "raid_buffs","season-verified-flask","potion",
                      "optimizer-oil-loadout","oil_main","oil_off"):
            self.assertIn('id="'+ident+'"',env)
        self.assertLess(env.index('id="targets"'),env.index('id="duration"'))
        self.assertLess(env.index('id="duration"'),env.index('id="season-target-socket-count"'))
        self.assertLess(env.index('id="season-target-socket-count"'),env.index('id="optimizer-oil-enabled"'))
        self.assertLess(env.index('id="optimizer-oil-enabled"'),env.index('id="food"'))
        # v652 approved row two: food / flask / potion / augmentation.
        # Season-specific Omnium is a separate full-width optional row.
        self.assertLess(env.index('id="food"'),env.index('id="season-verified-flask"'))
        self.assertLess(env.index('id="season-verified-flask"'),env.index('id="potion"'))
        self.assertLess(env.index('id="potion"'),env.index('id="augmentation"'))
        self.assertLess(env.index('id="augmentation"'),env.index('id="omnium"'))
        self.assertLess(env.index('id="omnium"'),env.index('id="raid_buffs"'))
        self.assertIn('id="env-enchant-panel" open',env)
        self.assertIn('id="season_enchant_finger1" disabled',env)
        self.assertIn('id="season_enchant_finger2" disabled',env)
        for slot in ("weapon","helm","shoulders","chest","boots"):
            self.assertIn('id="env-enchant-'+slot+'" disabled',env)
        self.assertIn('id="optimizer-season-itemid-expert"',env)
        self.assertIn('id="season-existing-special-gem-id"',env)
        self.assertIn('id="dk-runeforge-panel" hidden',env)
        self.assertIn('id="env-oil-options"',env)
        self.assertIn('function syncOilUseToggle()',js)
        self.assertIn('function applyOilUseToggle()',js)
        self.assertIn('if(matches.length!==1)',js)
        self.assertIn('Number.isSafeInteger(item.physical_item_id)',js)
        self.assertIn('function renderSeasonOptionCatalog(catalog)',js)
        self.assertIn('selector.disabled=true;',js)
        self.assertIn('selector.disabled=false;',js)
        self.assertIn('--bg:#24252B',css)
        # v647 user-approved editorial style: preserve main section rules,
        # remove repeated fold/gear-row underlines, not their DOM controls.
        self.assertIn('#optimizer-form .section-head{border:0;border-bottom:1px solid #5D554D;',css)
        self.assertIn('#optimizer-form .condition-group,#optimizer-form .gear-row{\n border:0!important',css)
        self.assertIn('gear-section gear-trinkets',gear)
        self.assertIn('gear-section gear-special',gear)
        profile=form.split('<section class="panel profile-panel"',1)[1].split('</section>',1)[0]
        self.assertIn('gear-section gear-embellishments profile-embellishments',profile)
        self.assertIn('id="special-rows"',gear)
        self.assertIn('id="crafted-rows"',profile)
        self.assertNotIn('id="crafted-rows"',gear)
        self.assertLess(form.index('id="input-title"'),form.index('id="conditions-title"'))
        self.assertLess(form.index('id="conditions-title"'),form.index('id="equipment-title"'))
        self.assertLess(form.index('id="equipment-title"'),form.index('id="start-btn"'))
        self.assertIn('class="equipment-source-controls"',gear)
        self.assertNotIn('https://fonts.googleapis.com',css)
        self.assertEqual(form.count('id="season-verified-flask"'),1)
        self.assertEqual(form.count('id="potion"'),1)

    def test_v364_field_baselines_single_separator_and_preserved_enchants(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        self.assertLess(page.index('id="season_enchant_finger1"'),
                        page.index('id="season_enchant_finger2"'))
        self.assertIn('grid-template-rows:17px 33px;',css)
        self.assertIn('grid-template-columns:repeat(4,minmax(0,1fr))',css)
        self.assertIn('border-top:0!important;border-bottom:0!important',css)
        self.assertIn('#optimizer-form #talents-default-note',css)
        self.assertIn('#optimizer-form .gear-section-heading{margin-bottom:10px}',css)
        self.assertIn('@media(max-width:400px)',css)
        self.assertIn('id="trinket1"',page)
        self.assertIn('id="trinket2"',page)
        self.assertIn('id="oil_main"',page)
        self.assertIn('id="optimizer-oil-enabled" type="checkbox" checked',page)

    def test_v363_requested_inputs_and_oil_on_source_contract(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        form=page.split('<form id="optimizer-form"',1)[1].split('</form>',1)[0]
        env=form.split('<section class="panel conditions-panel"',1)[1].split('</section>',1)[0]
        self.assertIn('id="optimizer-oil-enabled" type="checkbox" checked',env)
        self.assertIn('<label for="season-target-socket-count">보석 소켓 수</label>',env)
        self.assertIn('id="season-socket-breakdown"',env)
        self.assertNotIn('보석 소켓 수 <small>',env)
        self.assertIn('<label for="potion">물약</label><select id="potion" aria-describedby="potion-application-status"></select>',env)
        self.assertIn('id="food-application-status"',env)
        self.assertIn('id="potion-application-status"',env)
        self.assertLess(env.index('id="targets"'),env.index('id="duration"'))
        self.assertLess(env.index('id="duration"'),env.index('id="season-target-socket-count"'))
        self.assertLess(env.index('id="season-target-socket-count"'),env.index('id="optimizer-oil-enabled"'))
        self.assertIn('let oilUseIntent=true;',js)
        self.assertIn('oilUseIntent=true;',js)
        self.assertIn('oilUseIntent=u.oil_hands.length>0;',js)
        self.assertIn('function selectedFullVerifiedOil()',js)
        self.assertIn('if(oilUseIntent&&!selectedFullVerifiedOil())',js)
        self.assertIn('function tryApplyDefaultOil()',js)
        self.assertIn('const matches=state.oilLoadouts.filter(fullVerifiedOilMatch);',js)
        self.assertIn('item.selected_oil_item_ids_by_hand.main_hand===main',js)
        self.assertIn('controls.consumable_choices',js) if False else None
        self.assertIn('food:field("food"),potion:field("potion")',js)
        self.assertIn('potion:field("potion")',js)
        self.assertIn('selected_oil_item_ids_by_hand=exactOils',js)
        self.assertIn('#view-settings .field input',css)
        self.assertIn('#view-results .metrics>div',css)
        self.assertIn('grid-template-columns:repeat(5,minmax(0,1fr))',css)
        self.assertIn('grid-template-columns:repeat(4,minmax(0,1fr))',css)
        self.assertIn('grid-template-columns:repeat(3,minmax(0,1fr))',css)
        self.assertEqual(page.count('id="potion"'),1)

    def test_v362_default_consumable_summaries_reflect_restored_choices(self):
        page=self.client.get("/").text
        for ident in ("env-flask-summary","env-potion-summary","env-oil-options"):
            self.assertIn('id="'+ident+'"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
renderVerifiedGemChoices=()=>{}; // Separate gem renderer has its own coverage.
state.optionalAuto={food:false,potion:false};
node("season-verified-flask").appendChild(option("241324","선택 영약"));
node("season-selected-flask-id").value="241324";
node("potion").selectedOptions=[option("verified_potion","선택 물약")];
refreshDefaultConsumableSummaries();
assert.equal(node("env-flask-summary").textContent,"선택 영약");
assert.equal(node("env-potion-summary").textContent,"선택 물약");
assert.match(node("potion-application-status").textContent,/선택한 물약/);
node("season-selected-flask-id").value="999999";
node("potion").value="source_default";
refreshDefaultConsumableSummaries();
assert.match(node("env-flask-summary").textContent,/999999.*검증 필요/);
assert.equal(node("env-potion-summary").textContent,"미사용");
assert.equal(node("potion").value,"source_default");
node("season-selected-flask-id").value="";
refreshDefaultConsumableSummaries();
assert.equal(node("env-flask-summary").textContent,"시즌 기본값");
// Ambiguous or missing oil opens the ordinary selection, not technical settings.
updateBudgetPreview=()=>{};
for(const loadouts of [[],[1,2].map(i=>({
 installed_manifest_sha256:String(i).repeat(64),
 selected_oil_item_ids_by_hand:{main_hand:241123+i}
}))]){
 state.oilLoadouts=loadouts;
 node("optimizer-oil-enabled").checked=true;
 node("env-oil-options").open=false;
 node("simc-technical-panel").open=false;
 await applyOilUseToggle();
 assert.equal(node("env-oil-options").open,true);
 assert.equal(node("simc-technical-panel").open,false);
 assert.equal(node("optimizer-oil-main-id").value,"");
 assert.equal(node("optimizer-oil-loadout").value,"");
 assert.match(node("optimizer-oil-toggle-status").textContent,/검증·선택 필요/);
}
""")

    def test_v361_trinket_toggle_uses_owning_slot_not_current_focus(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
// Missing optional category is an empty list, not an existing cache entry.
// A later source-list replacement must invalidate the cached empty result.
const group="special_effect_gear_candidate";
assert.equal(eligibleEquipment(group).length,0);
const cachedEmpty=eligibleEquipment(group);
assert.equal(eligibleEquipment(group),cachedEmpty);
state.seasonGear.choices[group]=[];
assert.notEqual(eligibleEquipment(group),cachedEmpty);
assert.equal(eligibleEquipment(group).length,0);
delete state.seasonGear.choices[group];
assert.equal(eligibleEquipment(group).length,0);
const events=[];
globalThis.Event=class {constructor(type,options){this.type=type;this.bubbles=options?.bubbles;}};
for(const id of ["trinket1","trinket2"])
 node(id).dispatchEvent=e=>events.push([id,e.type,e.bubbles]);
const cards=()=>node("equipment-trinket-grid").children;
function click(id){
 drawInlineEquipment();
 const card=cards().find(b=>b.dataset.itemId===String(id));
 assert(card,"missing trinket card "+id);
 assert.equal(card.disabled,false);
 card.listeners.click[0]();
}
activeTrinketSlot="trinket2";
drawInlineEquipment();
assert.match(cards().find(b=>b.dataset.itemId==="270175").title,/장신구 1.*해제/);
assert.match(cards().find(b=>b.dataset.itemId==="270173").title,/장신구 2.*해제/);
click(270175);
assert.equal(node("trinket1").value,"");
assert.equal(node("trinket2").value,"270173");
assert.deepEqual(events.at(-1),["trinket1","change",true]);
click(270175);
assert.equal(node("trinket1").value,"270175");
activeTrinketSlot="trinket1";
click(270173);
assert.equal(node("trinket1").value,"270175");
assert.equal(node("trinket2").value,"");
assert.deepEqual(events.at(-1),["trinket2","change",true]);
""")

    def test_v841_historic_trinkets_replaced_in_distinct_slots(self):
        """Actual rendered card actions replace both stale selections independently."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
state.seasonGear.choices.trinket=[910001,910002,910003].map(item_id=>({item_id}));
globalThis.Event=class {constructor(type,options){this.type=type;this.bubbles=options?.bubbles;}};
const events=[];
for(const id of ["trinket1","trinket2"])
 node(id).dispatchEvent=e=>events.push([id,e.type,e.bubbles]);
activeTrinketSlot="trinket2";
assert.equal(nextUnapprovedTrinketSlot("trinket2"),"trinket1");
function click(id){
 drawInlineEquipment();
 const card=node("equipment-trinket-grid").children.find(b=>b.dataset.itemId===String(id));
 assert(card&&!card.disabled,"missing selectable trinket "+id);
 card.listeners.click[0]();
}
click(910001);
assert.equal(node("trinket1").value,"910001");
assert.equal(node("trinket2").value,"270173");
assert.equal(nextUnapprovedTrinketSlot("trinket1"),"trinket2");
click(910002);
assert.equal(node("trinket1").value,"910001");
assert.equal(node("trinket2").value,"910002");
assert.equal(nextUnapprovedTrinketSlot("trinket2"),"trinket2");
assert.deepEqual(events,[["trinket1","change",true],["trinket2","change",true]]);
node("trinket1").value="";
assert.equal(nextUnapprovedTrinketSlot("trinket2"),"trinket1");
""")

    def test_v842_selected_special_visible_controls_keep_single_owner(self):
        """The visible per-item level and clear operate on the original row."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function renderSelectedSpecialControls(");
const b=raw.indexOf("/* v354",a);
assert(a>=0&&b>a);
const make=()=>({dataset:{},children:[],listeners:{},
 appendChild(x){this.children.push(x)},append(...x){this.children.push(...x)},
 replaceChildren(){this.children=[]},setAttribute(){},
 addEventListener(k,f){this.listeners[k]=f}});
const host=make(),level={value:"334",dispatchEvent(e){events.push(e.type)}};
const events=[];let cleared=0,preview=0;
const row={querySelector(q){return q===".gear-clear"?{click(){cleared++}}:level}};
const select={value:"100",selectedOptions:[{textContent:"Special"}]};
const state={};
const render=Function("$","document","state","updateBudgetPreview","buttonState",
 "Event",raw.slice(a,b)+"\nreturn renderSelectedSpecialControls;")(
 ()=>host,{createElement:make},state,()=>preview++,()=>{},class{constructor(type){this.type=type}});
render([{row,select}]);
assert(!host.hidden);assert.equal(host.children.length,1);
const [name,label,button]=host.children[0].children;
const input=label.children[0];
assert.equal(input.value,"334");assert.equal(name.textContent,"Special");
input.value="330";input.listeners.input();
assert.equal(level.value,"330");assert.deepStrictEqual(events,["input"]);
assert.equal(preview,1);button.listeners.click();assert.equal(cleared,1);
const set={name:"Fixture set",member_ids:[100,101,102],bonuses:[{threshold:2,spell_id:900}]};
state.seasonGear={choices:{special_effect_gear_candidate:[
 {item_id:100,crafted_set_input:set},{item_id:101,crafted_set_input:set}]}};
render([{row,select}]);
assert.equal(host.children[0].children[0].textContent,"Special · Fixture set (1/2세트)");
render([{row,select},{row,select:{value:"101",selectedOptions:[{textContent:"Other"}]}}]);
assert.equal(host.children[0].children[0].textContent,"Special · Fixture set (2/2세트)");
assert.equal(host.children[1].children[0].textContent,"Other · Fixture set (2/2세트)");
render([{row,select:{value:""}}]);assert(host.hidden);assert.equal(host.children.length,0);
console.log("V842_SELECTED_SPECIAL_CONTROL_PASS");
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V842_SELECTED_SPECIAL_CONTROL_PASS",result.stdout)

    def test_v359_inline_equipment_and_stat_cap_location(self):
        page=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        css=self.client.get("/assets/styles.css").text
        self.assertEqual(page.count('id="max-single-stat-percent"'),1)
        self.assertLess(page.index('id="budget-preview-total"'),
                        page.index('id="max-single-stat-percent"'))
        self.assertLess(page.index('id="max-single-stat-percent"'),
                        page.index('id="conditions-title"'))
        for ident in ("equipment-trinket-grid","equipment-special-grid",
                      "equipment-trinket-search","equipment-special-search",
                      "equipment-trinket-status","equipment-special-status"):
            self.assertIn('id="'+ident+'"',page)
        self.assertIn('function drawInlineEquipment()',js)
        self.assertIn('function inlineEquipmentCard(item,',js)
        self.assertIn('inline-equipment-grid',css)
        self.assertIn('activeTrinketSlot',js)
        self.assertIn('data-equip-select="trinket1"',page)
        self.assertIn('data-equip-select="trinket2"',page)
        self.assertIn('function openEquipmentPicker(select,opener=null)',js)
        self.assertIn('#optimizer-form .conditions-panel .hint:not([role="status"])',css)
        self.assertIn('role="status"',page)
        self.assertIn('document.createElement("button")',js)
        self.assertIn('item.name_ko||item.name',js)
        self.assertNotIn('https://wow.zamimg.com/images/wow/icons',js)

    def test_v865_history_separate_and_early_preparation_never_starts_ready_dps(self):
        page=self.client.get("/").text
        history=page.split('id="view-history"',1)[1].split('id="view-results"',1)[0]
        self.assertIn('id="recent-session-id" size="6"',history)
        self.assertIn('id="recent-open-btn"',history)
        self.assertIn('id="restore-id"',history)
        self.assertEqual(page.count('id="recent-session-id"'),1)
        self.assertIn('data-view="history">이전 계산 기록',page)
        self.assertLess(page.index('id="equipment-prepare-btn"'),page.index('id="trinket1"'))
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
state.token="test";
let clicks=0;
node("start-btn").click=()=>{
 assert.equal(state.equipmentPreparationOnly,true);
 clicks++;
};
state.seasonGearTargetIlevel=null;
await emitControlEvent("equipment-prepare-btn","click");
assert.equal(clicks,1);
assert.equal(state.equipmentPreparationOnly,false);
state.seasonGearTargetIlevel=334;
assert.equal(optimizerNeedsSeasonPreparation(),false);
await emitControlEvent("equipment-prepare-btn","click");
assert.equal(clicks,1);
state.seasonGearTargetIlevel=null;
for(const level of ["","0","334.5","1001"]){
 node("ilevel").value=level;
 prepareEquipmentFromStep();assert.equal(clicks,1);
}
node("ilevel").value=334;
for(const key of ["busy","running"]){
 state[key]=true;prepareEquipmentFromStep();
 assert.equal(clicks,1);state[key]=false;
}
state.token="";prepareEquipmentFromStep();assert.equal(clicks,1);
const panels=["optimizer","history","settings","results"].map(view=>{
 const p=document.createElement("div");p.dataset.viewPanel=view;
 p.hidden=view!=="optimizer";return p;
});
const buttons=panels.map(p=>{
 const b=document.createElement("button");b.dataset.view=p.dataset.viewPanel;return b;
});
document.querySelectorAll=q=>q==="[data-view-panel]"?panels:buttons;
switchView("history");
assert.equal(panels[1].hidden,false);assert.equal(panels[0].hidden,true);
assert.equal(buttons[1].classList.contains("is-active"),true);
switchView("optimizer");
assert.equal(panels[0].hidden,false);assert.equal(panels[1].hidden,true);
switchView("results");assert.equal(panels[0].hidden,false);
state.session="a".repeat(20);
switchView("results");assert.equal(panels[3].hidden,false);
assert.equal(panels[0].hidden,true);
""")

    def test_v867_native_select_proxy_does_not_inherit_full_width_grid(self):
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        # Keep native form ownership and validity; only its visual proxy
        # is clipped. Full-size environment rules must not override it.
        self.assertIn('select.classList.add("choice-native-select")',js)
        self.assertIn('select.setAttribute("aria-hidden","true")',js)
        final=css.split('/* v867: visual-only proxy selects',1)[1]
        proxy=final.split('#optimizer-form select.choice-native-select[aria-hidden="true"]{',1)[1].split('}',1)[0]
        for rule in ('position:absolute!important','inset-inline-start:0',
                     'width:1px!important','min-width:1px!important','max-width:1px!important',
                     'height:1px!important','min-height:1px!important','max-height:1px!important',
                     'opacity:0!important','pointer-events:none!important','clip-path:inset(50%)'):
            self.assertIn(rule,proxy)
        self.assertIn('.equipment-preparation .actions .btn{flex:0 0 auto;white-space:nowrap',final)

    def test_v866_form_restores_user_preferred_compact_two_columns(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        self.assertIn('#optimizer-form{\n  display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)',css)
        self.assertIn('#optimizer-form>.profile-panel{grid-column:1;grid-row:1}',css)
        self.assertIn('#optimizer-form>.conditions-panel{grid-column:2;grid-row:1}',css)
        self.assertIn('#optimizer-form>.fixed-gear-panel{grid-column:1/-1;grid-row:2}',css)
        self.assertIn('#optimizer-form>.submit-panel{grid-column:1/-1;grid-row:3',css)
        editorial=css.split('/* v866 — retain',1)[1]
        self.assertIn('font-size:13px!important;min-height:36px!important',editorial)
        self.assertIn('border-left-color:#E8B34B!important',editorial)
        self.assertIn('max-height:none;overflow:visible',editorial)
        self.assertIn('white-space:normal;overflow:visible;text-overflow:clip',editorial)
        self.assertIn('#view-results .stat-heading>span:last-child{font-size:16px;font-weight:750}',editorial)
        self.assertIn('@media(max-width:970px)',css)
        self.assertIn('<details class="fold profile-import">',page)
        self.assertIn('id="class-choice-tiles" hidden',page)
        self.assertIn('id="spec-choice-tiles" hidden',page)
        self.assertIn('function drawClassSpecTiles()',js)
        self.assertIn('if($("class-choice-tiles")?.hidden && $("spec-choice-tiles")?.hidden)return;',js)
        self.assertIn('id="season-gem-layout" open',page)
        self.assertIn('id="trinket1"',page)
        self.assertIn('id="trinket2"',page)
        self.assertIn('id="simc-import-btn"',page)
        self.assertIn('id="start-btn"',page)

    def test_v357_single_form_and_exact_controls_preserved_across_views(self):
        page=self.client.get("/").text
        p=PageParser();p.feed(page)
        self.assertEqual(p.forms,1)
        self.assertGreaterEqual(len(p.ids),193)
        for ident in ("class-choice","spec","race","ilevel","talents","final_T",
                      "trinket1","trinket2","special-rows","crafted-rows",
                      "season-target-socket-count","season-verified-flask",
                      "optimizer-oil-loadout","optimizer-oil-apply-btn",
                      "binary","revision","start-btn",
                      "run-label","progress-label","dps","sem","conf95",
                      "result-panel","results-nav-btn","equipment-dialog",
                      "season_enchant_other",
                       "env-enchant-neck","env-enchant-back",
                       "env-enchant-wrists","env-enchant-hands",
                       "env-enchant-waist","env-enchant-legs",
                       "env-enchant-offhand"):
            self.assertIn(ident,p.ids)
        self.assertIn('data-view-panel="optimizer"',page)
        self.assertIn('data-view-panel="settings" hidden',page)
        self.assertIn('data-view-panel="results" hidden',page)

    def test_configurable_stat_cap_is_visible_and_restores_old_sessions(self):
        """Old and new defaults plus explicit cap carried into actual request."""
        from html.parser import HTMLParser
        class Control(HTMLParser):
            attrs=None
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if a.get("id")=="max-single-stat-percent":self.attrs=a
        p=Control();p.feed(self.client.get("/").text)
        self.assertIsNotNone(p.attrs)
        self.assertEqual(p.attrs["value"],"60")
        self.assertIn("required",p.attrs)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture(),h=setupHistoryFixture();
const baseline={class:"hunter",spec:"survival",race:"human",trinket_ids:[270175,270173],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
state.defaults=[baseline];
fillDefault(baseline);
assert.equal(field("max-single-stat-percent"),"60");
fillDefault({...baseline,max_single_stat_percent:65});
assert.equal(field("max-single-stat-percent"),"65");
h.input.user.oil_hands=[];h.input.verified_oil_item_ids_by_hand={};
fillSessionInputs(h.input);
assert.equal(field("max-single-stat-percent"),"50");
h.input.user.max_single_stat_percent=57;
fillSessionInputs(h.input);
assert.equal(field("max-single-stat-percent"),"57");
assert.equal(buildRequest().controls.max_single_stat_percent,57);
node("max-single-stat-percent").value="63";
assert.equal(buildRequest().controls.max_single_stat_percent,63);
""")

    def test_p3_hah_longrun_controls_and_http_routes_are_explicit_only(self):
        html=(ROOT/"runner/webui/index.html").read_text(encoding="utf8")
        js=(ROOT/"runner/webui/app.js").read_text(encoding="utf8")
        for token in ("longrun-panel","longrun-budget","longrun-batch",
                      "longrun-start-btn","longrun-resume-btn",
                      "longrun-cache-btn","longrun-cancel-btn",
                      "longrun-import-btn","longrun-archive-sha"):
            self.assertIn('id="'+token+'"',html)
        for token in ("/api/v1/longrun/start","/longrun/resume",
                      "/longrun/cancel","/longrun/cache-only",
                      "/longrun/import","/longrun/status",
                      "/longrun/result",
                      "selected_pair_95_only"):
            self.assertIn(token,js)
        self.assertIn("const longrun=await api(",js)
        self.assertIn("if(longrun.enabled===true)",js)
        self.assertIn("max_native_calls:64,continuous:true",js)
        self.assertIn('state.longrunEnabled?"/longrun/resume":"/resume"',js)
        self.assertIn('state.longrunEnabled?"/longrun/cancel":"/cancel"',js)
        self.assertIn('''$("start-btn").addEventListener''',js)

    def test_default_oil_on_does_not_invent_fixed_O_or_override_restored_zero_o(self):
        """Fresh default is intent only; exact restored zero-oil survives catalogue refresh."""
        from html.parser import HTMLParser
        class Tags(HTMLParser):
            def __init__(self):super().__init__();self.attrs={}
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if a.get("id"):self.attrs[a["id"]]=a
        p=Tags();p.feed(self.client.get("/").text)
        self.assertEqual(p.attrs["oil_main"]["type"],"checkbox")
        self.assertNotIn("checked",p.attrs["oil_main"])
        self.assertIn("checked",p.attrs["optimizer-oil-enabled"])
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const actualOilRenderer=renderInstalledOilLoadouts;
const h=setupHistoryFixture();
const baseline={class:"hunter",spec:"survival",race:"human",
 trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,
 raid_buffs:true,oil_hands:["main_hand"]};
state.defaults=[baseline];
node("oil_main").checked=true;node("oil_off").checked=true;
setFields({"optimizer-oil-main-id":123,"optimizer-oil-off-id":124,
 "season-oil-main-id":123,"season-oil-off-id":124});
fillDefault(baseline);
assert.equal(oilUseIntent,true);
assert.equal(node("optimizer-oil-enabled").checked,true);
assert.equal(node("oil_main").checked,false);assert.equal(node("oil_off").checked,false);
assert.equal(field("optimizer-oil-main-id"),"");assert.equal(field("optimizer-oil-off-id"),"");
assert.equal(field("season-oil-main-id"),"");assert.equal(field("season-oil-off-id"),"");
assert.throws(()=>buildRequest(),/기름/);
h.input.user.oil_hands=[];h.input.verified_oil_item_ids_by_hand={};
fillSessionInputs(h.input);
assert.equal(oilUseIntent,false);assert.equal(state.oilSelectionTouched,true);
assert.equal(node("oil_main").checked,false);assert.equal(node("oil_off").checked,false);
const verified={installed_manifest_sha256:f.sha,display_name:"검증 기름",
 selected_oil_item_ids_by_hand:{main_hand:241123}};
actualOilRenderer({schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:334,status:"VERIFIED_INSTALLED_OIL_LOADOUTS",items:[verified]});
assert.equal(oilUseIntent,false);assert.equal(field("optimizer-oil-main-id"),"");
assert.equal(node("optimizer-oil-enabled").checked,false);
assert.equal(state.oilLoadouts.length,1);
buttonState=()=>{};
await withBusy(async()=>{throw Error("SEASON_PROFILE_OIL_PHYSICAL_ITEMS_OR_HANDS_DRIFT");});
assert.match(node("notice").textContent,/검증되지 않은 O를 0으로 처리하지 않/);
""")

    def test_verified_installed_flask_selects_existing_F_id_without_new_proof(self):
        """Use physical F selection and read-only exact scope without submitting numeric proof."""
        page=self.client.get("/").text
        for ident in ("season-verified-flask","season-verified-flask-status","season-selected-flask-id"):
            self.assertIn('id="'+ident+'"',page)
        self.assertIn('id="season-gem-layout" open',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,verified_base_flask_installs:[{
  installed_manifest_sha256:f.sha,individually_verified:true,flask_item_id:241324,
  flask_quality:2,J:92,F:165,socket_total:4,ordinary_gem_item_ids:[1,2,3,4]}],
 verified_flasks:[{physical_item_id:241324,crafting_quality:2,F_rating:165,
  simc_input_token:"verified_flask",official_name_ko:"검증 영약"}]};
const calls=[];
api=async (path,options)=>{calls.push({path,method:options?.method||"GET"});return data;};
await refreshInstalledOilLoadouts();
const select=node("season-verified-flask");
assert.equal(select.options.map(o=>o.value).join("|"),"|241324");
assert.match(select.options[1].textContent,/검증 영약/);
withBusy=fn=>fn();registerHandlers();
select.value="241324";
await emitControlEvent("season-verified-flask","change");
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(calls.length,1);
const req=buildRequest();
assert.equal(req.selected_flask_item_id,241324);
assert(!Object.hasOwn(req,"F_rating"));
assert(!Object.hasOwn(req,"verified_flasks"));
node("season-target-ilevel").value="340";
await emitControlEvent("season-target-ilevel","change");
assert.equal(calls[1].path,"/api/v1/verified-oil-loadouts?ilevel=334&game_build="+f.build);
node("ilevel").value="330";
await refreshInstalledOilLoadouts();
assert.equal(state.verifiedBaseFlaskInstalls.length,0);
assert(select.options.find(o=>o.value==="241324").disabled);
assert.equal(calls[2].path,"/api/v1/verified-oil-loadouts?ilevel=330&game_build="+f.build);
assert(calls.every(x=>x.method==="GET"));
""")

    def test_v843_group_installed_budget_display_preserves_each_exact_sha(self):
        """Actual JS projection: grouped display never merges or admits installs."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("function renderInstalledFlaskChoices(data) {");
const end=raw.indexOf("async function copyVerifiedFjCollisionDiagnostic()",start);
assert(start>=0&&end>start);
const nodes={};
function make(tag){
  return {tag,value:"",children:[],hidden:false,checked:false,
    replaceChildren(...xs){this.children=xs;this.value=xs[0]?.value||"";},
    appendChild(x){this.children.push(x);},
    get options(){return this.children.flatMap(x=>x.tag==="optgroup"?x.children:[x]);}
  };
}
const $=id=>nodes[id]||(nodes[id]=make("node"));
const document={getElementById:$,createElement:make};
const option=(v,label)=>({tag:"option",value:String(v),textContent:label});
const field=id=>String($(id).value);
const A="a".repeat(64),B="b".repeat(64),C="c".repeat(64),D="d".repeat(64);
const state={seasonGearTargetIlevel:334,seasonGear:{
  season_build:"12.1.5.70961",
  source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
  installed_manifest_sha256:B}};
$("ilevel").value="334";$("spec").value="mage/fire";
$("season-verified-budget").value=B;
const render=Function("state","$","document","option","field",
 "installedConsumableScopeMatches","refreshDefaultConsumableSummaries",
 raw.slice(start,end)+"return renderInstalledFlaskChoices;")(
 state,$,document,option,field,d=>d?.game_build==="12.1.5.70961",()=>{});
const row=(sha,ids,J=92)=>({installed_manifest_sha256:sha,
 flask_item_id:241327,flask_quality:3,J,F:165,socket_total:4,
 ordinary_gem_item_ids:ids,individually_verified:true,simc_revision:"1234567890"});
const data={game_build:"12.1.5.70961",verified_flasks:[
 {physical_item_id:241327,official_name_ko:"테스트 영약",
  simc_input_token:"test_flask",crafting_quality:3,F_rating:165}],
 verified_base_flask_installs:[row(A,[1,2,3,4]),row(B,[1,2,3,4]),
  row(C,[1,2,4,3]),row(D,[1,2,3,4],108)]};
const before=JSON.stringify(data);
render(data);
const select=$("season-verified-budget");
const groups=select.children.filter(x=>x.tag==="optgroup");
assert.equal(groups.length,3,"ordered gem identity and J must remain distinct");
assert.deepEqual(groups[0].children.map(x=>x.value),[A,B]);
assert(groups[0].children[1].textContent.includes("현재 연결"));
assert(!groups[0].children[0].textContent.includes("현재 연결"));
assert.equal(select.value,B,"preserve explicit exact SHA");
assert.deepEqual(select.options.slice(1).map(x=>x.value),[A,B,C,D]);
assert.equal(state.verifiedBaseFlaskInstalls.length,4);
assert.equal(JSON.stringify(data),before,"no source mutation");
assert($("season-verified-budget-status").textContent.includes("구성 3종 · 저장본 4개"));
assert.equal($("season-verified-budget-group").hidden,false);
render({...data,game_build:"12.1.5.99999"});
assert.equal(select.options.length,1,"stale build no choices");
assert.equal(select.value,"");
assert.equal($("season-verified-budget-group").hidden,true);
render({...data,verified_base_flask_installs:[row(A,[1,2,3,4])]});
assert.equal(select.value,"","do not automatically choose a new SHA");
assert.equal($("season-verified-budget-group").hidden,true);
// Source-only names remain usable without any verified installed receipt.
state.flaskPreparationBuildFromThisPage="12.1.5.99999";
render({schema:"v113_verified_installed_oil_loadouts_v1",game_build:"12.1.5.99999",
 target_ilevel:334,verified_flasks:data.verified_flasks,verified_base_flask_installs:[],
 flask_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
 {physical_item_id:501,source_name:"Source Flask",simc_input_token:"source_flask_3",
  crafting_quality:3,user_selectable:false,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY"}]}});
const flaskSelect=$("season-verified-flask");
assert.deepStrictEqual(flaskSelect.options.map(o=>o.value),["","501"]);
assert.equal(flaskSelect.options[1].textContent,"Source Flask");
assert.equal(state.verifiedBaseFlaskInstalls.length,0);
$("season-game-build").value="12.1.5.88888";
render({schema:"v113_verified_installed_oil_loadouts_v1",game_build:"12.1.5.99999",
 target_ilevel:334,flask_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
 {physical_item_id:501,source_name:"Source Flask",simc_input_token:"source_flask_3",
  crafting_quality:3,user_selectable:false,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY"}]}});
assert.equal(flaskSelect.options.length,1,"stale source scope must not publish choices");
console.log("V843_GROUPED_EXACT_INSTALL_DISPLAY_PASS");
"""
        result=subprocess.run([node,"-e",harness,
              str(ROOT/"runner/webui/app.js")],
              capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V843_GROUPED_EXACT_INSTALL_DISPLAY_PASS",result.stdout)

    def test_v490_verified_base_F_rebinds_exact_v212_without_new_native(self):
        """The user's flask selector must bind the same installed SHA as gear."""
        js=self.client.get("/assets/app.js").text
        for needle in (
            "verified_base_flask_installs||[]",
            "async function chooseInstalledFlask()",
            "const equivalent=exact.length>1",
            "if(!chosen) {",
            "state.seasonGearTargetIlevel=null",
            "verifiedInstalledGearScopeMatchesRun(build,level)",
            '"/api/v1/season-gear?game_build="+',
            '"&installed_manifest_sha256="+sha',
            "gear.installed_manifest_sha256!==sha",
            "restoreInstalledSeasonOptionCatalog({",
            "G/F 재측정은 하지 않았습니다.",
            'await chooseInstalledFlask();',
            '$("season-verified-flask").disabled=busy'):
            self.assertIn(needle,js)
        self.assertNotIn("request.G=",js)
        self.assertNotIn("request.F=",js)

    def test_v490_actual_flask_ui_resolves_unique_sha_but_rejects_ambiguous_J(self):
        """Execute actual JS selection and exact rebind; no environment Build."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("function renderInstalledFlaskChoices(data) {");
const end=raw.indexOf("function renderInstalledOilLoadouts(data) {",start);
assert(start>=0&&end>start);
const A="a".repeat(64),B="b".repeat(64),C="c".repeat(64);
const el={
  "spec":{value:"mage/fire"},
  "manual-t-mode":{checked:false},
  "season-verified-flask":{value:"241327"},
  "season-selected-flask-id":{value:""},
  "season-verified-budget":{value:""},
  "season-verified-flask-status":{textContent:""},
  "season-game-build":{value:"12.1.5.70783"},
  "ilevel":{value:"334"},
  "season-target-socket-count":{value:"4"},
  "season-existing-special-gem-id":{value:""},
  "trinket1":{value:"101"},"trinket2":{value:"102"},
  "special-rows":{querySelectorAll:()=>[]}
};
const $=k=>{if(!el[k])throw Error("MISSING_CONTROL_"+k);return el[k]};
const field=k=>String($(k).value).trim(),valueInt=k=>Number(field(k));
const state={
  oilCatalog:{game_build:"12.1.5.70783",target_ilevel:334},
  verifiedInstalledBuildFromThisPage:null,seasonOptionRequestEpoch:0,
  seasonGear:{installed_manifest_sha256:A},seasonGearTargetIlevel:334,
  verifiedBaseFlaskInstalls:[{installed_manifest_sha256:B,
    flask_item_id:241327,socket_total:4,J:92,F:165}]
};
const calls=[],restored=[];
let changeSocketsDuringFetch=false,changeTrinketsDuringFetch=false;
const api=async u=>{
 calls.push(u);
 if(changeSocketsDuringFetch)$("season-target-socket-count").value="5";
 if(changeTrinketsDuringFetch){
   $("trinket1").value="103";$("trinket2").value="104";
 }
 return {status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
   source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
   season_build:"12.1.5.70783",installed_manifest_sha256:B,
   choices:{special_effect_gear_candidate:[]}};
};
const make=(oilUseIntent=false)=>Function(
 "state","$","field","valueInt","oilUseIntent",
 "installedConsumableScopeMatches","refreshDefaultConsumableSummaries",
 "verifiedInstalledGearScopeMatchesRun","api","installSeasonGearHints",
 "setTrinketSelection","fillGearRows","specialAllowedSlots",
 "renderSeasonOptionCatalog","restoreInstalledSeasonOptionCatalog",
 "updateBudgetPreview","setNotice",
 raw.slice(start,end)+"return chooseInstalledFlask;")(
 state,$,field,valueInt,oilUseIntent,
 ()=>true,()=>{},
 (build,level)=>state.seasonGearTargetIlevel===level,
 api,gear=>{state.seasonGear=gear;state.seasonGearTargetIlevel=null;},
 (kind,id)=>{$(kind).value=id},()=>{},()=>["head"],
 ()=>{},async src=>{restored.push(src)},()=>{},()=>{});
(async()=>{
 await make()();
 assert.strictEqual($("season-selected-flask-id").value,"241327");
 assert.strictEqual(calls.length,1);
 assert(calls[0].endsWith("&installed_manifest_sha256="+B));
 assert.strictEqual(state.seasonGear.installed_manifest_sha256,B);
 assert.strictEqual(state.seasonGearTargetIlevel,334);
 assert.deepStrictEqual(
   restored.map(x=>x.installed_manifest_sha256),[B]);
 assert.strictEqual($("trinket1").value,"101");
 assert.strictEqual($("trinket2").value,"102");
 // Blank dropdown explicitly preserves the advanced physical Flask ID.
 // Dropping the ID would bypass the server's exact F-to-v212 check.
 $("season-verified-flask").value="";
 await make()();
 assert.strictEqual($("season-selected-flask-id").value,"241327",
    "BLANK_UI_OPTION_MUST_KEEP_ADVANCED_EXACT_F");
 assert.strictEqual(calls.length,1,"BLANK_OPTION_NO_SOURCE_REQUEST");
 $("season-verified-flask").value="241327";
 // Same F ItemID with two distinct J installs: never pick a newest file.
 state.verifiedBaseFlaskInstalls=[
   {installed_manifest_sha256:B,flask_item_id:241327,
    socket_total:4,J:92,F:165},
   {installed_manifest_sha256:C,flask_item_id:241327,
    socket_total:4,J:108,F:165}];
 await make()();
 assert.strictEqual(calls.length,1,"AMBIGUOUS_NO_HTTP_OR_NATIVE");
 assert.strictEqual(state.seasonGearTargetIlevel,null,
    "AMBIGUOUS_CANNOT_REUSE_OLD_GEAR_SHA");
 assert($("season-verified-flask-status").textContent.includes(
    "자동 연결하지 못했습니다"));
 // Distinct G tracks are not ambiguous F/J variants for one spec.
 state.verifiedBaseFlaskInstalls[1].reference_G_track="fury_dual_2h";
 state.seasonGearTargetIlevel=334;
 await make()();
 assert.strictEqual(calls.length,1,"GENERAL_TRACK_REUSES_ACTIVE_GENERAL");
 // A socket edit while the exact SHA source is in flight must not publish
 // yesterday's O=0/four-gem gear, even though the server would reject it.
 state.verifiedBaseFlaskInstalls=[
   {installed_manifest_sha256:B,flask_item_id:241327,
    socket_total:4,J:92,F:165}];
 state.seasonGear={installed_manifest_sha256:A};
 state.seasonGearTargetIlevel=334;
 $("season-target-socket-count").value="4";
 changeSocketsDuringFetch=true;
 await make()();
 assert.strictEqual(calls.length,2,"STALE_UI_READ_ONLY_SINGLE_GET");
 assert.strictEqual(state.seasonGear.installed_manifest_sha256,A,
    "STALE_GEM_SELECTION_CANNOT_INSTALL_OLD_F_SOURCE");
 assert.strictEqual(state.seasonGearTargetIlevel,null,
    "STALE_SOURCE_CANNOT_AUTHORIZE_A_NEW_RUN");
 assert.deepStrictEqual(restored.map(x=>x.installed_manifest_sha256),[B],
    "STALE_SOURCE_MUST_NOT_APPLY_OPTION_CATALOG");
 assert($("season-verified-flask-status").textContent.includes(
    "조회 중 영약"));
 // Changing equipment during the in-flight GET must win over its snapshot.
 // This was a real UI race: the previous pre-await 101/102 silently returned.
 changeSocketsDuringFetch=false;
 changeTrinketsDuringFetch=true;
 $("season-target-socket-count").value="4";
 state.seasonGear={installed_manifest_sha256:A};
 state.seasonGearTargetIlevel=334;
 await make()();
 assert.strictEqual(calls.length,3,"ONE_NEW_READ_ONLY_GEAR_GET");
 assert.strictEqual($("trinket1").value,"103",
   "LATEST_TRINKET_1_EDIT_MUST_SURVIVE_INSTALLED_F_BIND");
 assert.strictEqual($("trinket2").value,"104",
   "LATEST_TRINKET_2_EDIT_MUST_SURVIVE_INSTALLED_F_BIND");
 console.log("V490_EXACT_F_J_BIND_NO_NATIVE_AND_AMBIGUOUS_BLOCK_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        r=subprocess.run([node,"-e",harness,
            str(ROOT/"runner/webui/app.js")],capture_output=True,
            text=True,timeout=15,check=False)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("V490_EXACT_F_J_BIND_NO_NATIVE_AND_AMBIGUOUS_BLOCK_PASS",
                      r.stdout)

    def test_m3_unique_verified_oil_exact_FJ_gear_rebind_without_native(self):
        """Actual oil choice JS reuses one exact v212 gear SHA, rejects ambiguity."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("async function bindUniqueInstalledOilVariant() {");
const end=raw.indexOf("function runeCompatibility() {",start);
const a=raw.indexOf("function seasonBuildInputScope(forUserVariant=false) {");
const b=raw.indexOf("async function buildSeasonEnvironment(",a);
assert(start>0&&end>start&&a>0&&b>a);
const nodes={};
const $=id=>(nodes[id]??={type:"text",value:"",checked:false,
  querySelectorAll:()=>[]});
const field=id=>String($(id).value).trim();
const valueInt=id=>Number(field(id));
for(const id of ["oil_main","oil_off","optimizer-oil-enabled"])
  $(id).type="checkbox";
Object.assign($("optimizer-oil-loadout"),{value:"b".repeat(64)});
$("ilevel").value="334";
$("season-game-build").value="12.1.5.70783";
$("season-target-socket-count").value="4";
$("season-selected-flask-id").value="241327";
$("optimizer-oil-main-id").value="243734";
$("oil_main").checked=true;
$("optimizer-oil-enabled").checked=true;
$("trinket1").value="111";$("trinket2").value="222";
const sha="b".repeat(64);
const row={installed_manifest_sha256:sha,
 selected_oil_item_ids_by_hand:{main_hand:243734},
 verified_flask_item_id:241327,
 ordinary_four_gem_profile:true,verified_variant_count:1};
const state={oilLoadouts:[row],seasonGearTargetIlevel:334,
  seasonOptionRequestEpoch:0,
  seasonGear:{installed_manifest_sha256:"a".repeat(64),
    weapon_forms:{"paladin/retribution":"two_hand"}}};
const scope=Function("$","field","oilUseIntent",raw.slice(a,b)+
 "return seasonBuildInputScope;")($,field,true);
const received=[],installed=[],notes=[],restored=[];
let changing=false,changeTrinketsDuringFetch=false;
const api=async url=>{
 received.push(url);
 if(changing)$("season-target-socket-count").value="5";
 if(changeTrinketsDuringFetch){
   $("trinket1").value="333";$("trinket2").value="444";
 }
 return {status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
  source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
  season_build:"12.1.5.70783",installed_manifest_sha256:sha,
  choices:{special_effect_gear_candidate:[]}};
};
const bind=Function("state","$","field","valueInt",
 "installedConsumableScopeMatches","fullVerifiedOilMatch",
 "verifiedInstalledGearScopeMatchesRun","seasonBuildInputScope",
 "api","installSeasonGearHints","setTrinketSelection","fillGearRows",
 "specialAllowedSlots","renderSeasonOptionCatalog",
 "restoreInstalledSeasonOptionCatalog","syncOilUseToggle",
 "updateBudgetPreview","setNotice",
 raw.slice(start,end)+"return bindUniqueInstalledOilVariant;")(
 state,$,field,valueInt,()=>true,()=>true,()=>false,scope,api,
 gear=>{installed.push(gear);state.seasonGear=gear;state.seasonGearTargetIlevel=null},
 (k,v)=>$(k).value=v,()=>{},()=>["head"],()=>{},
 async x=>restored.push(x),()=>{},()=>{},x=>notes.push(x));
(async()=>{
 await bind();
 assert.strictEqual(received.length,1,"ONE_LOCAL_INSTALLED_GEAR_GET");
 assert(received[0].endsWith("&installed_manifest_sha256="+sha));
 assert.strictEqual(installed.length,1);
 assert.strictEqual(state.seasonGearTargetIlevel,334);
 assert.deepStrictEqual(restored.map(x=>x.installed_manifest_sha256),[sha]);
 assert.strictEqual($("trinket1").value,"111");
 state.oilLoadouts=[{...row,verified_variant_count:2}];
 state.seasonGearTargetIlevel=334;
 await bind();
 assert.strictEqual(received.length,1,"AMBIGUOUS_FJ_MUST_NOT_AUTO_REBIND");
 assert.strictEqual(state.seasonGearTargetIlevel,null);
 assert(notes.at(-1).includes("둘 이상"));
 state.oilLoadouts=[row];
 $("season-selected-flask-id").value="241328";
 await bind();
 assert.strictEqual(received.length,1,"DIFFERENT_FLASK_MUST_NOT_REBIND");
 $("season-selected-flask-id").value="241327";
 changing=true;
 const oldCount=installed.length;
 await bind();
 assert.strictEqual(received.length,2);
 assert.strictEqual(installed.length,oldCount,
   "SOCKET_CHANGE_DURING_GET_CANNOT_INSTALL_OLD_SHA");
 assert.strictEqual(state.seasonGearTargetIlevel,null);
 assert(notes.at(-1).includes("조회 중"));
 // Still the same F/J/O source, but the user edited equipment during GET.
 changing=false;
 changeTrinketsDuringFetch=true;
 $("season-target-socket-count").value="4";
 state.seasonGearTargetIlevel=334;
 await bind();
 assert.strictEqual(received.length,3);
 assert.strictEqual($("trinket1").value,"333",
   "OIL_REBIND_MUST_PRESERVE_LATEST_TRINKET_1");
 assert.strictEqual($("trinket2").value,"444",
   "OIL_REBIND_MUST_PRESERVE_LATEST_TRINKET_2");
 console.log("M3_EXACT_SINGLE_OIL_FJ_INSTALL_AND_AMBIGUITY_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("M3_EXACT_SINGLE_OIL_FJ_INSTALL_AND_AMBIGUITY_PASS",
                      result.stdout)

    def test_verified_oil_dropdown_reuses_exact_id_web_request(self):
        """Read actual installed menu, filter source/hand scope, apply selection and build actual request."""
        page=self.client.get("/").text
        for ident in ("optimizer-oil-loadout","optimizer-oil-loadout-status","optimizer-oil-apply-btn"):
            self.assertIn('id="'+ident+'"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const calls=[];
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,status:"VERIFIED_INSTALLED_OIL_LOADOUTS",
 items:[{installed_manifest_sha256:f.sha,display_name:"검증 기름",
 selected_oil_item_ids_by_hand:{main_hand:241123},
 verified_variant_count:1,ordinary_four_gem_profile:true,verified_flask_item_id:241324},
 {installed_manifest_sha256:"c".repeat(64),display_name:"다른 손",
 selected_oil_item_ids_by_hand:{main_hand:241123,off_hand:241124}},
 {installed_manifest_sha256:"invalid",display_name:"미검증",
 selected_oil_item_ids_by_hand:{main_hand:241125}}]};
api=async (path,options)=>{calls.push({path,method:options?.method||"GET"});return data;};
await refreshInstalledOilLoadouts();
assert.equal(state.oilLoadouts.length,1);
assert.equal(calls[0].path,"/api/v1/verified-oil-loadouts?ilevel=334&game_build="+f.build);
assert.equal(node("optimizer-oil-loadout").options.length,2);
node("optimizer-oil-loadout").value=f.sha;
node("season-oil-main-id").value="999";
withBusy=fn=>fn();registerHandlers();
await node("optimizer-oil-apply-btn").listeners.click[0]();
assert.equal(oilUseIntent,true);
assert.equal(field("optimizer-oil-main-id"),"241123");
assert.equal(field("optimizer-oil-off-id"),"");
assert.equal(field("season-oil-main-id"),"");
assert.equal(node("oil_main").checked,true);
assert.equal(node("oil_off").checked,false);
assert.equal(selectedFullVerifiedOil().installed_manifest_sha256,f.sha);
const payload=buildRequest();
assert.equal(payload.selected_oil_item_ids_by_hand.main_hand,241123);
assert(!Object.hasOwn(payload,"fixed_O"));
assert.equal(calls.length,1,"already-bound exact install needs no new request");
node("ilevel").value="330";
await refreshInstalledOilLoadouts();
assert.equal(state.oilLoadouts.length,0);
assert.equal(selectedFullVerifiedOil(),null);
assert.equal(calls.length,2);
assert(calls.every(x=>x.method==="GET"));
""")

    def test_installed_build_is_a_bound_session_choice_not_collection(self):
        """Exercise explicit and remembered build scope and refusal of unbound or stale installation."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
let request=buildRequest();
assert.equal(request.installed_season_game_build,f.build);
assert.equal(request.installed_manifest_sha256,f.sha);
assert(!Object.hasOwn(request,"fresh_season_build"));
node("season-game-build").value="";
state.verifiedInstalledBuildFromThisPage=f.build;
request=buildRequest();
assert.equal(request.installed_season_game_build,f.build);
assert.equal(request.installed_manifest_sha256,f.sha);
node("season-game-build").value="12.1.5.70575";
assert.throws(()=>buildRequest(),/검증 설치 장비/);
node("season-game-build").value="";
state.verifiedInstalledBuildFromThisPage=null;
assert.throws(()=>buildRequest(),/검증 설치 장비/);
assert.equal(storage.size,0);
""")

    def test_exact_verified_oil_ids_reach_both_web_optimizer_routes(self):
        """Execute real plan, preparation and start handlers with exact physical oil IDs."""
        html=self.client.get("/").text
        for ident in ("optimizer-oil-exact-panel","optimizer-oil-main-id","optimizer-oil-off-id"):
            self.assertIn('id="'+ident+'"',html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
oilUseIntent=true;
state.seasonGear.weapon_forms[f.spec]="dual_one_hand";
state.oilLoadouts=[{installed_manifest_sha256:f.sha,
 selected_oil_item_ids_by_hand:{main_hand:241123,off_hand:241124}}];
node("oil_main").checked=true;node("oil_off").checked=true;
setFields({"optimizer-oil-main-id":241123,"optimizer-oil-off-id":241124});
const calls=[];
api=async (path,options)=>{calls.push({path,...options});return {session_id:"a".repeat(20)};};
withBusy=fn=>fn();pollOnce=async()=>{};
prepareSeasonBeforeOptimizerStart=async()=>false;
window.confirm=()=>true;registerHandlers();
for(const id of ["plan-btn","longrun-prepare-btn","longrun-start-btn","start-btn"])
 await node(id).listeners.click[0]();
assert.equal(calls.map(x=>x.path).join("|"),
 "/api/v1/sessions/plan|/api/v1/longrun/prepare|/api/v1/longrun/start|/api/v1/longrun/start");
for(const c of calls){
 assert.equal(c.method,"POST");
 assert.equal(c.payload.selected_oil_item_ids_by_hand.main_hand,241123);
 assert.equal(c.payload.selected_oil_item_ids_by_hand.off_hand,241124);
 assert.equal(c.payload.controls.oil_hands.join("|"),"main_hand|off_hand");
 assert.equal(c.payload.installed_manifest_sha256,f.sha);
 assert(!Object.hasOwn(c.payload.controls,"fixed_O"));
 assert(!Object.hasOwn(c.payload,"static_CHMV_vector"));
}
node("optimizer-oil-off-id").value="";
await assert.rejects(node("plan-btn").listeners.click[0](),/기름/);
assert.equal(calls.length,4);
node("optimizer-oil-off-id").value="241124";
node("oil_off").checked=false;
await assert.rejects(node("longrun-start-btn").listeners.click[0](),/기름/);
assert.equal(calls.length,4);
oilUseIntent=false;
node("oil_main").checked=false;node("oil_off").checked=false;
node("optimizer-oil-main-id").value="";node("optimizer-oil-off-id").value="";
const request=buildRequest();
assert.equal(request.controls.oil_hands.length,0);
assert(!Object.hasOwn(request,"selected_oil_item_ids_by_hand"));
""")

    def test_dk_runeforge_ui_selection_restore_and_distinct_oil(self):
        """Validate actual installed rune catalogue, hand eligibility, request and historical preservation."""
        page=self.client.get("/").text
        for ident in ("dk-runeforge-panel","dk_rune_main","dk_rune_off"):
            self.assertIn('id="'+ident+'"',page)
        self.assertNotIn('value="3368"',page)
        catalog=self.client.get("/api/v1/season-option-catalog",headers=self.head)
        self.assertEqual(catalog.status_code,200,catalog.text)
        self.assertIn("verified_weapon_enhancements",catalog.json())
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const dk="deathknight/frost";
const baseline={class:"deathknight",spec:"frost",race:"human"};
state.defaults=[baseline];
node("spec").value=dk;
state.seasonGear.weapon_forms[dk]="dual_one_hand";
syncInstalledOptionalConsumables=()=>{};
const data={schema:"v196_current_season_ui_catalog_v1",
 status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
 verified_weapon_enhancements:{dk_runeforges:{status:"PINNED_DK_RUNES_INSTALLED",items:[
 {enchant_id:3368,display_name:"Rune A",class:"deathknight",weapon_hands:["main_hand","off_hand"]},
 {enchant_id:3370,display_name:"Rune B",class:"deathknight",weapon_hands:["main_hand"]},
 {enchant_id:9999,display_name:"Other class",class:"mage",weapon_hands:["main_hand"]}]}}};
renderSeasonOptionCatalog(data);
assert.equal(node("dk-runeforge-panel").hidden,false);
assert.equal(node("dk_rune_main").options.map(o=>o.value).join("|"),"|3368|3370");
assert.equal(node("dk_rune_off").options.map(o=>o.value).join("|"),"|3368");
setFields({dk_rune_main:3370,dk_rune_off:3368});
let req=buildRequest();
assert.equal(req.controls.runeforge_by_hand.main_hand,3370);
assert.equal(req.controls.runeforge_by_hand.off_hand,3368);
assert.equal(req.controls.oil_hands.length,0);
node("dk_rune_off").value=3370;
assert.throws(()=>buildRequest(),e=>e.localInputCode==="USER_RUNEFORGE_SELECTION_UNVERIFIED");
state.seasonGear.weapon_forms[dk]="two_hand";
runeCompatibility();
assert.equal(node("dk_rune_off").disabled,true);
assert.equal(field("dk_rune_off"),"");
state.seasonGear.weapon_forms[dk]="dual_one_hand";
const h=setupHistoryFixture();
state.defaults=[baseline];h.input.user.character={...baseline,talents:""};
h.input.user.oil_hands=[];h.input.verified_oil_item_ids_by_hand={};
h.input.user.runeforge_by_hand={main_hand:3370,off_hand:9999};
fillSessionInputs(h.input);
assert.equal(field("dk_rune_main"),"3370");assert.equal(field("dk_rune_off"),"9999");
assert(node("dk_rune_off").options.find(o=>o.value==="9999").disabled);
assert.throws(()=>buildRequest(),e=>e.localInputCode==="USER_RUNEFORGE_SELECTION_UNVERIFIED");
""")

    def test_browser_root_local_static_no_auth_but_guarded_by_host_and_origin(self):
        result=self.client.get("/")
        self.assertEqual(result.status_code,200)
        self.assertIn("text/html",result.headers["content-type"])
        self.assertIn("no-store",result.headers["cache-control"])
        self.assertIn("script-src 'self'",result.headers["content-security-policy"])
        self.assertEqual(result.headers["x-frame-options"],"DENY")
        self.assertEqual(result.headers["x-content-type-options"],"nosniff")
        page=PageParser();page.feed(result.text)
        self.assertEqual(page.forms,1)
        self.assertIn("gear-section gear-special",result.text)
        self.assertIn("gear-section gear-embellishments",result.text)
        self.assertEqual(page.scripts,[{"src":"/assets/app.js","defer":None}])
        self.assertEqual(page.links,[{"rel":"stylesheet","href":"/assets/styles.css"}])
        required=("optimizer-form","spec","simc-import-text","simc-import-file",
          "simc-import-btn","class-choice","race","talents","trinket1",
          "trinket2","ilevel","final_T","targets","duration",
          "raid_buffs","oil_main","oil_off","binary","revision","static_cache",
          "special-rows","crafted-rows","food","potion","augmentation",
          "diamond","omnium","plan-btn","start-btn","resume-btn","cache-btn",
          "cancel-btn","restore-btn","restore-id","notice","session-id",
          "stage-text","progress-label","progress-pct","progress-bar",
          "filled-result","empty-result","dps","sem","budget","stat-bars",
          "conf95","alt-count","alt-list","recent-session-id","recent-open-btn",
          "recent-refresh-btn","recent-session-note")
        self.assertTrue(set(required)<=page.ids,set(required)-page.ids)
        for path in ("/","/assets/app.js","/assets/styles.css"):
            self.assertEqual(self.client.get(path,headers={"host":"evil.test:8765"}).status_code,403)
            self.assertEqual(self.client.get(path,headers={"origin":"https://evil.test"}).status_code,403)

    def test_css_and_javascript_are_exact_local_assets_no_external_framework(self):
        css=self.client.get("/assets/styles.css")
        js=self.client.get("/assets/app.js")
        self.assertEqual(css.status_code,200)
        self.assertEqual(js.status_code,200)
        self.assertIn("text/css",css.headers["content-type"])
        self.assertTrue(js.headers["content-type"].startswith(("text/javascript","application/javascript")))
        self.assertIn("P1-WEB-2",js.text)
        self.assertNotIn("innerHTML",js.text)
        self.assertNotIn("eval(",js.text)
        self.assertNotIn("window.open(",js.text)
        self.assertNotIn("@import",css.text)
        self.assertNotIn("https://",css.text)
        self.assertIn('"/api/v1/bootstrap"',js.text)
        self.assertIn('"/api/v1/options"',js.text)
        self.assertNotIn('"/api/v1/native-batches"',js.text)
        self.assertIn('"/api/v1/sessions"',js.text)
        self.assertIn("async function loadRecentSessions()",js.text)
        self.assertIn('withBusy(loadRecentSessions)',js.text)
        self.assertNotIn('async function showNativeBatch()',js.text)
        self.assertNotIn("fetch(\"file://",js.text)
        self.assertIn('localStorage.setItem("simc_secondary_session_id"',js.text)
        self.assertIn("cache-only",js.text)
        self.assertIn("result",js.text)
        self.assertIn('"/api/v1/longrun/start"',js.text)
        self.assertIn('if(!window.confirm(warning+"이 PC에서 최적화를 시작할까요?',js.text)
        self.assertIn('이 효과를 제외한 DPS 조건으로 계산합니다.',js.text)
        self.assertEqual(self.client.get("/assets/missing.js").status_code,403)

    def test_simple_korean_product_surface_and_race_value_seal(self):
        page=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        self.assertIn('id="race-list"',page)
        self.assertIn('id="class-choice"',page)
        self.assertIn('value="드랙티르"',page)
        self.assertIn('id="simc-technical-panel"',page)
        self.assertIn('id="season-setup-details"',page)
        self.assertIn("최적 스탯 찾기",page)
        self.assertIn("function simcRace(value)",js)
        self.assertIn("function installClassSpecChoices()",js)
        self.assertIn("function populateSpecializationsForClass(cls,selectedKey",js)
        self.assertIn("function setRaceSuggestions(item)",js)
        self.assertIn('$("race").value=displayRace(item.race)',js)
        self.assertIn('$("simc-technical-panel").open=true',js)
        self.assertIn("race:resolvedRace",js)
        self.assertIn("이번 시즌 장신구 선택",js)
        self.assertIn('"/api/v1/longrun/start"',js)

    def test_searchable_choices_preserve_exact_ids_and_keyboard(self):
        js=self.client.get("/assets/app.js").text
        css=self.client.get("/assets/styles.css").text
        self.assertIn("function enhanceSelect(select)",js)
        self.assertIn("function initializeSearchChoices()",js)
        self.assertIn('select.dispatchEvent(new Event("change",{bubbles:true}))',js)
        self.assertIn('input.setAttribute("role","combobox")',js)
        self.assertIn('menu.className="choice-results"',js)
        self.assertIn('e.key==="ArrowDown"',js)
        self.assertIn(".choice-native-select",css)
        self.assertIn("fieldWrap.className=\"gear-choice-field\"",js)
        self.assertIn("gearLabel.before(fieldWrap);fieldWrap.append(gearLabel,box)",js)
        self.assertIn('textContent="평가 "+n+"회 · 최대 "+limit+"회"',js)

    def test_official_item_names_bound_to_current_ids(self):
        response=self.client.get("/api/v1/season-gear",headers=self.head)
        self.assertEqual(response.status_code,200)
        data=response.json()
        self.assertEqual(data["verified_ko_item_names"],77)
        visible=data["choices"]["trinket"]+data["choices"]["special_effect_gear_candidate"]
        self.assertEqual(len(visible),77)
        self.assertTrue(all("name_ko" in item for item in visible))
        self.assertEqual(next(x["name_ko"] for x in visible if x["item_id"]==158367),
                         "메레크타의 송곳니")

    def test_v336_official_source_terms_are_not_simc_control_tokens(self):
        page=self.client.get("/").text
        self.assertIn('id="season-terms-status"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
setFields({"class-choice":"hunter",race:"인간"});
state.allowedRacesBySpec[f.spec]=["human"];
const calls=[];
const names={class:{hunter:"사냥꾼 확인명",unknown:"가짜 직업"},
 spec:{[f.spec]:"생존 확인명","hunter/unknown":"가짜 전문화"},
 race:{human:"인간 확인명",unknown:"가짜 종족"}};
api=async path=>{
 calls.push(path);
 return {schema:"v336_verified_official_playable_terms_ko_KR_v1",
   status:"PARTIAL_VERIFIED_NAMES",names};
};
await refreshOfficialGameTerms("invalid");
assert.equal(calls.length,0);
await refreshOfficialGameTerms(f.build);
assert.deepEqual(calls,["/api/v1/environment/official-game-terms?game_build="+f.build]);
assert.equal(node("class-choice").value,"hunter");
assert.equal(node("spec").value,f.spec);
assert.equal(node("class-choice").options[0].textContent,"사냥꾼 확인명");
assert.equal(node("spec").options[0].textContent,"생존 확인명");
assert.equal(node("race").value,"인간 확인명");
assert.equal(simcRace(node("race").value),"human");
assert.equal(simcRace("인간"),"human");
assert.deepEqual(Array.from(node("race-list").options,o=>[o.value,o.label]),[["인간 확인명","human"]]);
assert.equal(classLabel("unknown"),"unknown");
assert.equal(specLabel("hunter/unknown"),"hunter/unknown");
assert.equal(displayRace("unknown"),"unknown");
assert.match(node("season-terms-status").textContent,/공식 한국어.*확인/);
api=async()=>({schema:"wrong",status:"COMPLETE",names:{race:{human:"잘못된 이름"}}});
await refreshOfficialGameTerms(f.build);
assert.equal(node("race").value,"인간 확인명");
assert.equal(simcRace(node("race").value),"human");
assert.match(node("season-terms-status").textContent,/보류/);
""")

    def test_official_korean_names_are_environment_build_stage(self):
        self.assertIn('id="season-locale-status"',self.client.get("/").text)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
const termBuilds=[];
refreshOfficialGameTerms=async build=>termBuilds.push(build);
f.report={...f.pending,official_ko_localization:{
 status:"PARTIAL_VERIFIED_NAMES",verified_names:7,pending_names:2}};
await buildSeasonEnvironment(false);
const status=()=>node("season-locale-status").textContent;
assert.match(status(),/7종 확인.*2종 확인 보류/);
assert.match(status(),/미확정 명칭은 원본 이름/);
assert.equal(state.seasonGear,null);
f.report={...f.ready,official_ko_localization:{
 status:"VERIFIED_OFFICIAL_NAMES_COMPLETE",verified_names:9,
 existing_same_build_name_records_reused:7}};
await buildSeasonEnvironment(false);
assert.match(status(),/한국어 명칭 9종 확인 완료.*기존 이름 재사용 7종/);
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.deepEqual(termBuilds,[f.build,f.build]);
// Actual source-bound name rendering retains exact token and English fallback.
state.options={};
state.optionalAuto={food:false,potion:false};
syncInstalledOptionalConsumables({
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:f.sha,
 installed_optional_consumable_choices:{
 schema:"v113_current_season_optional_consumables_v1",
 installed_manifest_sha256:f.sha,source_default_simc_token:"disabled",
 food:["source_default","food_a","food_b"],potion:["source_default"],
 augmentation:["source_default"],items:[
 {kind:"food",simc_token:"food_a",official_name_ko:"확인 음식",label:"Food A"},
 {kind:"food",simc_token:"food_b",label:"Food B"}]}
});
const options=Array.from(node("food").options);
assert.equal(options.find(o=>o.value==="food_a").textContent,"확인 음식");
assert.equal(options.find(o=>o.value==="food_b").textContent,"Food B");
""")

    def test_m1_myth_currency_source_ui_auto_manual_pending_and_consent(self):
        """Run actual source branch in JS: never guess the new level or skip consent."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const begin=raw.indexOf("async function buildSeasonEnvironment(forUserVariant=false)");
const consent=raw.indexOf("if(!window.confirm(",begin);
const auto=raw.indexOf("  if(autoTarget) {",begin);
const end=raw.indexOf("  // A new build attempt revokes",auto);
assert(begin>0&&consent>begin&&auto>consent&&end>auto,
       "SOURCE_HTTP_MUST_FOLLOW_USER_CONFIRMATION");
const source=raw.slice(auto,end);
const nodes={"ilevel":{value:"334"},"season-target-ilevel":{value:"334"},
             "season-build-stage":{textContent:""}};
const $=id=>nodes[id];
const field=id=>String(nodes[id]?.value||"").trim();
const state={userTargetIlevelManualOverride:false,
             seasonBuildTargetManualOverride:false,
             seasonOptionRequestEpoch:0,lastVerifiedSeasonTarget:null};
let calls=0, reply={status:"MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE",
  target_ilevel:365,game_build:"13.0.0.99999",currency_csv_sha256:"a".repeat(64)},
  onFetch=()=>{};
const api=async (...args)=>{calls++;onFetch();return reply};
const seasonBuildInputScope=()=>JSON.stringify([nodes.ilevel.value,
  nodes["season-target-ilevel"].value,state.userTargetIlevelManualOverride,
  state.seasonBuildTargetManualOverride]);
const renderSeasonOptionCatalog=()=>{},updateBudgetPreview=()=>{};
const run=Function("api","$","field","state","seasonBuildInputScope",
  "renderSeasonOptionCatalog","updateBudgetPreview",
  "return async (autoTarget)=>{let autoMythTargetSourceBuild=null;"+
  "let autoMythTargetSourceSha256=null;"+
  "let target_ilevel=Number(field('season-target-ilevel'));"+
  "const game_build=null;"+source+
  "return {target_ilevel,autoMythTargetSourceBuild,autoMythTargetSourceSha256};};")(
    api,$,field,state,seasonBuildInputScope,
    renderSeasonOptionCatalog,updateBudgetPreview);
(async()=>{
  const got=await run(true);
  assert.strictEqual(got.target_ilevel,365);
  assert.strictEqual(got.autoMythTargetSourceBuild,"13.0.0.99999");
  assert.strictEqual(got.autoMythTargetSourceSha256,"a".repeat(64));
  assert.strictEqual(nodes.ilevel.value,"365");
  assert.strictEqual(nodes["season-target-ilevel"].value,"365");
  assert.strictEqual(calls,1);
  state.userTargetIlevelManualOverride=true;
  nodes.ilevel.value="355";nodes["season-target-ilevel"].value="355";
  const manual=await run(false);
  assert.strictEqual(manual.target_ilevel,355);
  assert.strictEqual(manual.autoMythTargetSourceBuild,null);
  assert.strictEqual(manual.autoMythTargetSourceSha256,null);
  assert.strictEqual(calls,1,"MANUAL_MUST_NOT_FETCH");
  state.userTargetIlevelManualOverride=false;
  reply={status:"MYTH_TARGET_SOURCE_PENDING",target_ilevel:null};
  await assert.rejects(run(true),/MYTH_TARGET_SOURCE_PENDING_ENTER_MANUAL_ILEVEL/);
  assert.strictEqual(nodes.ilevel.value,"355","PENDING_MUST_NOT_REPLACE_USER_TARGET");
  reply={status:"MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE",
    target_ilevel:365,game_build:"13.0.0.99999",
    currency_csv_sha256:"not-a-sha"};
  await assert.rejects(run(true),/MYTH_TARGET_SOURCE_SHA_INVALID/);
  assert.strictEqual(nodes.ilevel.value,"355","INVALID_SHA_MUST_NOT_UPDATE_TARGET");
  reply={status:"MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE",
    target_ilevel:366,game_build:"13.0.0.99999",currency_csv_sha256:"b".repeat(64)};
  onFetch=()=>{state.userTargetIlevelManualOverride=true;nodes.ilevel.value="357"};
  await assert.rejects(run(true),/시즌 목표 ilvl 확인 중 설정이 변경되었습니다/);
  assert.strictEqual(nodes.ilevel.value,"357","MIDFLIGHT_MANUAL_EDIT_WINS");
  console.log("M1_MYTH_DEFAULT_UI_SOURCE_MANUAL_PENDING_AND_CONSENT_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        outcome=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],capture_output=True,
            text=True,timeout=15,check=False)
        self.assertEqual(outcome.returncode,0,outcome.stderr)
        self.assertIn("M1_MYTH_DEFAULT_UI_SOURCE_MANUAL_PENDING_AND_CONSENT_PASS",
                      outcome.stdout)

    def test_m1_m2_default_season_build_level_tracks_user_target_without_overriding_advanced(self):
        """Actual input, default and restore paths keep the intended build level."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
const h=setupHistoryFixture();
const baseline={class:"hunter",spec:"survival",race:"human",
 trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,
 raid_buffs:true,oil_hands:["main_hand"]};
state.defaults=[baseline];
// Other renderers and button state are independently covered.
const catalogCalls=[];
renderSeasonOptionCatalog=x=>catalogCalls.push(x);
buttonState=()=>{};
node("season-target-ilevel").value=334;
node("ilevel").value=340;
const epoch=state.seasonOptionRequestEpoch;
await emitControlEvent("ilevel","input");
assert.equal(node("season-target-ilevel").value,"340");
assert.equal(state.userTargetIlevelManualOverride,true);
assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.deepEqual(catalogCalls,[null]);
fillDefault(baseline);
assert.equal(node("ilevel").value,"340");
assert.equal(node("season-target-ilevel").value,"340");
node("season-target-ilevel").value=334;
await emitControlEvent("season-target-ilevel","input");
node("ilevel").value=342;
await emitControlEvent("ilevel","input");
assert.equal(node("season-target-ilevel").value,"334");
h.input.user.target.ilevel=330;
fillSessionInputs(h.input);
assert.equal(node("ilevel").value,"330");
assert.equal(node("season-target-ilevel").value,"334");
state.seasonBuildTargetManualOverride=false;
h.input.user.target.ilevel=332;
fillSessionInputs(h.input);
assert.equal(node("season-target-ilevel").value,"332");
for(const invalid of ["","0","334.5","1001"]){
 node("ilevel").value=invalid;
 syncSeasonTargetIlevel();
 assert.equal(node("season-target-ilevel").value,"332");
}
""")

    def test_m1_m2_auto_core_existing_install_without_binary_reaches_server(self):
        """Actual Build JS allows an exact cached environment without SimC."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        code=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const start=src.indexOf("async function buildSeasonEnvironment(forUserVariant=false) {");
const end=src.indexOf("function showEnvironmentBuild(",start);
assert(start>0&&end>start);
const nodes={};
const $=id=>(nodes[id]??={value:"",checked:false,type:"text",
                              disabled:false,hidden:false,textContent:""});
const field=id=>String($(id).value).trim();
const valueInt=id=>Number(field(id));
$("season-game-build").value="12.2.0.99999";
$("season-target-ilevel").value="334";
$("ilevel").value="334";
$("season-target-socket-count").value="4";
$("season-auto-core").checked=true;
let confirmed=0,submitted=[];
const window={confirm:()=>{confirmed++;return true;}};
const state={verifiedInstalledBuildFromThisPage:"12.2.0.99999"};
const api=async (url,args)=>{
  submitted.push({url,args});
  throw Error("REQUEST_CAPTURED_BEFORE_NATIVE");
};
const run=Function("$","field","valueInt","state","window","api",
 "beginSeasonBuildActivity","seasonBuildInputScope","oilUseIntent",
 "displaySeasonBuildRecovery","seasonBuildRecoveryPlan",
 "displaySeasonEnvironmentAttempt",
 "let lastSeasonDiagnosticReceipt=null;"+src.slice(start,end)+
 "return buildSeasonEnvironment;")(
  $,field,valueInt,state,window,api,()=>()=>{},()=>JSON.stringify(["inputs"]),
  false,()=>{},()=>null,()=>{});
(async()=>{
 await assert.rejects(run(false),/REQUEST_CAPTURED_BEFORE_NATIVE/);
 assert.strictEqual(submitted.length,1,
   "NO_BINARY_MUST_NOT_PREVENT_VERIFIED_INSTALL_LOOKUP");
 const first=submitted[0];
 assert.strictEqual(first.url,"/api/v1/environment/season-build");
 assert.strictEqual(first.args.payload.auto_initial_core_build,true);
 assert.strictEqual(first.args.payload.auto_initial_core_simc_binary,null);
 assert.strictEqual(first.args.payload.native_G_binary,null);
 assert.strictEqual(first.args.payload.consumable_native_binary,null);
 assert.strictEqual(first.args.payload.target_ilevel,334);
 assert.strictEqual(first.args.payload.game_build,"12.2.0.99999");
 // Explicit G Native is never allowed without the real executable.
 $("season-native-g").checked=true;
 await assert.rejects(run(false),/G\/F .*실행 파일 경로/);
 assert.strictEqual(submitted.length,1,
   "EXPLICIT_NATIVE_REQUIRES_BINARY_BEFORE_HTTP");
 $("season-native-g").checked=false;
 $("binary").value="C:/simc/simc.exe";
 await assert.rejects(run(false),/REQUEST_CAPTURED_BEFORE_NATIVE/);
 assert.strictEqual(submitted.length,2);
 assert.strictEqual(submitted[1].args.payload.auto_initial_core_simc_binary,
                    "C:/simc/simc.exe");
 assert(src.includes("SEASON_INITIAL_CORE_SIMC_BINARY_REQUIRED"));
 console.log("M1_M2_AUTO_CORE_CACHE_HIT_WITHOUT_SIMC_BINARY_REQUEST_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",code,
             str(ROOT/"runner/webui/app.js")],
             capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("M1_M2_AUTO_CORE_CACHE_HIT_WITHOUT_SIMC_BINARY_REQUEST_PASS",
                      result.stdout)

    def test_m1_m2_completed_build_response_cannot_bind_changed_gjfo_inputs(self):
        """Run complete async build twice-boundary guard with actual input edits, not extracted snippets."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
node("season-game-build").value="";
f.report=f.ready;
const scenarios=[
 {variant:true,field:"season-target-socket-count",value:"5",boundary:"onPost"},
 {variant:true,field:"season-selected-flask-id",value:"241328",boundary:"onPost"},
 {variant:true,field:"optimizer-oil-main-id",value:"241123",boundary:"onGear"},
 {variant:false,field:"season-target-ilevel",value:"340",boundary:"onPost"}
];
for(const s of scenarios){
 setFields({"season-target-socket-count":4,"season-selected-flask-id":241324,
  "optimizer-oil-main-id":"","season-target-ilevel":334});
 node("budget-preview-total").textContent="old result";
 state.session="a".repeat(20);state.budgetPreviewDirty=false;
 const start=f.calls.length;
 f.gearInstalls.length=0;f.optionRenders.length=0;
 f[s.boundary]=async()=>{node(s.field).value=s.value;};
 assert.equal(await buildSeasonEnvironment(s.variant),null);
 f[s.boundary]=null;
 assert.equal(f.calls.length-start,s.boundary==="onGear"?2:1);
 assert.equal(state.verifiedInstalledBuildFromThisPage,null);
 assert.equal(state.seasonGear,null);
 assert.equal(state.seasonGearTargetIlevel,null);
 assert(f.gearInstalls.every(x=>x.gear===null));
 assert(f.optionRenders.every(x=>x===null));
 assert.equal(state.budgetPreviewDirty,true);
 assert.match(node("season-build-summary").textContent,/변경/);
 assert(!node("budget-preview-total").textContent.includes("3107"));
 assert.equal(f.timers.size,0);
}
setFields({"season-target-ilevel":334,"season-target-socket-count":4,
 "optimizer-oil-main-id":"","season-selected-flask-id":241324});
assert.equal(await buildSeasonEnvironment(false),f.ready);
assert.equal(state.verifiedInstalledBuildFromThisPage,f.build);
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
""")

    def test_v349_season_build_activity_socket_total_and_advanced_ids(self):
        """Exercise socket validation and real indeterminate activity start/stop."""
        html=self.client.get("/").text
        for ident in ("season-build-running","season-build-elapsed","season-build-summary",
                      "season-socket-breakdown","season-gem-layout","optimizer-season-itemid-expert"):
            self.assertIn('id="'+ident+'"',html)
        self.assertNotIn('id="season-build-percent"',html)
        self.assertIn("특수보석을 포함한 전체 소켓 수",html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
setFields({"season-target-socket-count":6,"season-existing-special-gem-id":12345});
updateSeasonSocketBreakdown();
assert.match(node("season-socket-breakdown").textContent,/일반보석 5개.*특수보석 1개.*6개/);
node("season-target-socket-count").value=4;updateSeasonSocketBreakdown();
assert.match(node("season-socket-breakdown").textContent,/5개 이상/);
node("season-existing-special-gem-id").value="";updateSeasonSocketBreakdown();
assert.match(node("season-socket-breakdown").textContent,/일반보석 4개.*특수보석 0개/);
node("season-target-socket-count").value=65;updateSeasonSocketBreakdown();
assert.match(node("season-socket-breakdown").textContent,/4~64/);
let started=0,stopped=0,redraw;
let now=1000;
Date.now=()=>now;
window.setInterval=(fn,ms)=>{assert.equal(ms,1000);started++;redraw=fn;return 7;};
window.clearInterval=id=>{assert.equal(id,7);stopped++;};
const stop=beginSeasonBuildActivity();
assert.equal(node("season-build-running").hidden,false);
now=4000;redraw();
assert.match(node("season-build-elapsed").textContent,/3초/);
assert(!node("season-build-elapsed").textContent.includes("%"));
stop();
assert.equal(node("season-build-running").hidden,true);
assert.equal(started,1);assert.equal(stopped,1);
node("season-target-socket-count").value=4;
await buildSeasonEnvironment(false);
assert.equal(node("season-build-running").hidden,true);
assert.match(node("season-build-summary").textContent,/보류/);
assert.equal(f.calls.length,1);
""")

    def test_v350_approved_common_season_vs_individual_inputs_separation(self):
        """Keep actual common and individual build payloads distinct."""
        page=self.client.get("/").text
        common=page.split('<section class="panel environment-setup"',1)[1].split('</section>',1)[0]
        optimization=page.split('<form id="optimizer-form"',1)[1].split('</form>',1)[0]
        for ident in ("season-target-socket-count","season-existing-special-gem-id",
                      "season-verified-flask","season-selected-flask-id",
                      "optimizer-season-itemid-expert","user-variant-prepare-btn"):
            self.assertNotIn('id="'+ident+'"',common)
            self.assertIn('id="'+ident+'"',optimization)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
setFields({ilevel:330,"season-target-ilevel":334,"season-refresh-reason":"season_change",
 "season-target-socket-count":6,"season-existing-special-gem-id":12345,
 "season-selected-flask-id":241324});
await buildSeasonEnvironment(false);
await buildSeasonEnvironment(true);
const [a,b]=f.calls.map(x=>x.payload);
assert.equal(f.calls.length,2);
assert.equal(a.target_ilevel,334);assert.equal(b.target_ilevel,330);
assert.equal(a.refresh_reason,"season_change");assert.equal(b.refresh_reason,null);
assert.equal(a.source_target_socket_count,4);assert.equal(b.source_target_socket_count,6);
assert.equal(a.existing_special_gem_id,null);assert.equal(b.existing_special_gem_id,12345);
assert.equal(a.selected_flask_item_id,null);assert.equal(b.selected_flask_item_id,241324);
assert.equal(b.socket_profile_spec,"hunter/survival");
assert.equal(f.report.web_environment_scope.environment_ready,false);
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
setupOptimizerRequestFixture();
setFields({"season-target-socket-count":6,"season-existing-special-gem-id":12345,
 "season-selected-flask-id":241324});
const request=buildRequest();
assert.equal(request.user_socket_total,6);
assert.equal(request.user_special_gem_id,12345);
assert.equal(request.selected_flask_item_id,241324);
assert.equal(request.controls.final_T,null);
assert(!Object.hasOwn(request,"F_rating"));
""")

    def test_v347_unscoped_credentialless_season_is_pending_not_ready(self):
        """Real missing-season report cannot publish a ready environment; explain the actual blocker."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
f.report={...f.pending,
 season_discovery:{status:"AUTHENTICATED_SEASON_CREDENTIALS_MISSING"},
 season_join:{status:"AUTHENTICATED_SEASON_JOIN_NOT_READY"}};
await buildSeasonEnvironment(false);
assert.equal(node("season-environment-status-facts").dataset.state,"pending");
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
assert.equal(state.seasonGear,null);
assert.match(node("season-build-technical").textContent,/시즌·레이드 범위 미검증/);
assert(node("season-build-missing").children.some(x=>/환경 READY 전.*계산.*없습니다/.test(x.textContent)));
assert.equal(f.report.web_environment_scope.environment_ready,false);
buttonState=()=>{};
await withBusy(async()=>{throw Error("WEB_PRIMARY_VERIFIED_SEASON_INSTALL_REQUIRED");});
assert.match(node("notice").textContent,/검증 시즌 환경.*설치/);
assert.equal(node("notice").classList.contains("error"),true);
assert.equal(f.calls.length,1);
""")

    def test_v458_verified_retail_build_binds_run_but_not_season_refresh(self):
        """Execute real JS: READY+fresh Retail only, no stale-build guesses."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function rememberVerifiedSeasonBuildForRun(report) {");
const b=raw.indexOf("async function buildSeasonEnvironment(",a);
const c=raw.indexOf("  const installedBuild=field(\"season-game-build\")");
const d=raw.indexOf("  if(Object.keys(exactOils).length)",c);
assert(a>=0&&b>a&&c>=0&&d>c,"actual build result/run request JS required");
let manual="";
const state={verifiedInstalledBuildFromThisPage:null,
  seasonGear:{installed_manifest_sha256:"a".repeat(64)}};
const field=id=>{assert.strictEqual(id,"season-game-build");return manual;};
const remember=Function("state","field",raw.slice(a,b)+
  "return rememberVerifiedSeasonBuildForRun;")(state,field);
const getRunBuild=Function("state","field","request","controls",
  "verifiedInstalledGearScopeMatchesRun",raw.slice(c,d)+
  "return request.installed_season_game_build ?? null;");
const run=()=>getRunBuild(state,field,{},{ilevel:334},
  (build,ilevel)=>Boolean(build)&&ilevel===334);
const scope={game_build:"12.1.5.70783",environment_ready:true,
  environment_installed:true,active_season_reverified_in_this_lookup:true};
const ready={web_environment_scope:scope,
  installed_source_game_build:"12.1.5.70783",
  verified_v113_profile_source_restored:true};
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,web_environment_scope:
  {...scope,environment_ready:false}}),false);
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,web_environment_scope:
  {...scope,environment_installed:false}}),false);
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,web_environment_scope:
  {...scope,active_season_reverified_in_this_lookup:false}}),false);
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,
  verified_v113_profile_source_restored:false}),false);
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,
  installed_source_game_build:"12.1.5.70782"}),false);
assert.throws(run,/새 최적화에는/);
assert.strictEqual(remember({...ready,web_environment_scope:
  {...scope,game_build:"untrusted"}}),false);
assert.strictEqual(remember(ready),true);
assert.strictEqual(run(),"12.1.5.70783");
assert.strictEqual(manual,"","do not pin the season-build text field");
// Cold source compile also persists a profile; it need not carry the
// reuse-specific restored-profile boolean.
assert.strictEqual(remember({...ready,
  verified_v113_profile_source_restored:undefined}),true);
assert.strictEqual(run(),"12.1.5.70783");
manual="12.1.5.70781";
assert.strictEqual(remember(ready),false);
assert.strictEqual(run(),"12.1.5.70781","explicit user build wins");
manual="";
assert.throws(run,/새 최적화에는/);
assert(raw.includes("state.verifiedInstalledBuildFromThisPage=null;"));
assert(raw.includes('    rememberVerifiedSeasonBuildForRun(report);'));
assert(raw.includes('  const game_build=supplied_build||null;'),
  "future season-build must still discover current Retail when field blank");
console.log("V458_VERIFIED_RETAIL_BUILD_RUN_BINDING_PASS");
"""
        result=subprocess.run(
            [node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V458_VERIFIED_RETAIL_BUILD_RUN_BINDING_PASS",
                      result.stdout)

    def test_v461_verified_season_build_scopes_oil_and_flask_lookup(self):
        """Execute actual JS: oil/F list and optimizer share one season build."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function refreshInstalledOilLoadouts() {");
const b=raw.indexOf("function chooseInstalledOilLoadout()",a);
assert(a>=0&&b>a,"actual v461 installed choices JS required");
let userBuild="",ilevel=334;
const state={verifiedInstalledBuildFromThisPage:null};
const field=id=>{
  assert.strictEqual(id,"season-game-build");
  return userBuild;
};
const calls=[],oil=[],flask=[];
const api=async url=>{
  calls.push(url);
  return {schema:"v113_verified_installed_oil_loadouts_v1",items:[]};
};
const refresh=Function("state","field","valueInt","api",
   "renderInstalledOilLoadouts","renderInstalledFlaskChoices",
   raw.slice(a,b)+"return refreshInstalledOilLoadouts;")(
   state,field,id=>{assert.strictEqual(id,"ilevel");return ilevel;},
   api,row=>{oil.push(row);return false;},row=>flask.push(row));
(async()=>{
  await refresh();
  assert.strictEqual(calls.pop(),"/api/v1/verified-oil-loadouts?ilevel=334",
    "no implicit historical build is current");
  state.verifiedInstalledBuildFromThisPage="12.1.5.70783";
  await refresh();
  assert.strictEqual(calls.pop(),
    "/api/v1/verified-oil-loadouts?ilevel=334&game_build=12.1.5.70783",
    "current verified season must own the oil/F list");
  userBuild="12.1.5.70782";
  await refresh();
  assert.strictEqual(calls.pop(),
    "/api/v1/verified-oil-loadouts?ilevel=334&game_build=12.1.5.70782",
    "explicit user build overrides remembered build");
  userBuild="";ilevel=340;
  await refresh();
  assert.strictEqual(calls.pop(),
    "/api/v1/verified-oil-loadouts?ilevel=340&game_build=12.1.5.70783",
    "lookup must retain exact optimization level");
  assert.strictEqual(oil.length,4);
  assert.strictEqual(flask.length,4);
  console.log("V461_SEASON_SCOPED_OIL_FLASK_LOOKUP_PASS");
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        completed=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(completed.returncode,0,completed.stderr)
        self.assertIn("V461_SEASON_SCOPED_OIL_FLASK_LOOKUP_PASS",
                      completed.stdout)

    def test_v494_installed_flask_oil_get_discards_stale_scope_and_retries_once(self):
        """Execute actual UI function: the busy GET cannot overwrite edited F/O."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function refreshInstalledOilLoadouts() {");
const b=raw.indexOf("function chooseInstalledOilLoadout()",a);
assert(a>=0&&b>a,"actual F/O refresh JS required");
let build="12.1.5.70783",ilevel=334;
const state={verifiedInstalledBuildFromThisPage:null};
const urls=[],pending=[],oil=[],flask=[],notices=[];
const api=url=>new Promise((resolve,reject)=>{
  urls.push(url);pending.push({resolve,reject});
});
const refresh=Function(
 "state","field","valueInt","api","renderInstalledOilLoadouts",
 "renderInstalledFlaskChoices","setNotice",
 raw.slice(a,b)+"return refreshInstalledOilLoadouts;")(
 state,id=>{assert.strictEqual(id,"season-game-build");return build;},
 id=>{assert.strictEqual(id,"ilevel");return ilevel;},api,
 data=>{oil.push(data);return false;},data=>flask.push(data),message=>notices.push(message));
const ticks=async()=>{for(let i=0;i<5;i++)await Promise.resolve();};
(async()=>{
  const first=refresh();
  assert.deepStrictEqual(urls,[
    "/api/v1/verified-oil-loadouts?ilevel=334&game_build=12.1.5.70783"]);
  // The change event's withBusy callback is skipped while first is pending.
  ilevel=340;build="12.1.5.88888";
  pending[0].resolve({id:"STALE"});
  await ticks();
  assert.deepStrictEqual(urls,[
    "/api/v1/verified-oil-loadouts?ilevel=334&game_build=12.1.5.70783",
    "/api/v1/verified-oil-loadouts?ilevel=340&game_build=12.1.5.88888"]);
  assert.strictEqual(oil.length,0,"must not render old F/O");
  assert.strictEqual(flask.length,0,"must not render old F/J");
  pending[1].resolve({id:"CURRENT"});
  await first;
  assert.deepStrictEqual(oil,[{id:"CURRENT"}]);
  assert.deepStrictEqual(flask,[{id:"CURRENT"}]);
  assert.strictEqual(notices.length,0);
  // Repeated edits cannot generate unbounded local GET or publish stale data.
  const second=refresh();
  assert.strictEqual(urls.length,3);
  ilevel=350;
  pending[2].resolve({id:"STALE_AGAIN"});
  await ticks();
  assert.strictEqual(urls.length,4);
  build="12.1.5.99999";
  pending[3].resolve({id:"ALSO_STALE"});
  await second;
  assert.strictEqual(urls.length,4,"at most one bounded retry");
  assert.deepStrictEqual(oil,[{id:"CURRENT"},null]);
  assert.deepStrictEqual(flask,[{id:"CURRENT"},null]);
  assert.strictEqual(notices.length,1);
  // Errors from the discarded request likewise cannot abort the new scope.
  const third=refresh();
  assert.strictEqual(urls.length,5);
  ilevel=355;
  pending[4].reject(Error("OLD_SCOPE_HTTP_ERROR"));
  await ticks();
  assert.strictEqual(urls.length,6);
  pending[5].resolve({id:"CURRENT_AFTER_ERROR"});
  await third;
  assert.deepStrictEqual(oil.at(-1),{id:"CURRENT_AFTER_ERROR"});
  assert.deepStrictEqual(flask.at(-1),{id:"CURRENT_AFTER_ERROR"});
  console.log("V494_INSTALLED_FO_ASYNC_SCOPE_RETRY_PASS");
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V494_INSTALLED_FO_ASYNC_SCOPE_RETRY_PASS",
                      result.stdout)

    def test_v477_new_run_requires_exact_v212_gear_sha_build_and_level(self):
        """Actual browser preflight must refuse packaged or stale trinkets."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const assert=require("assert"),fs=require("fs");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function verifiedInstalledGearScopeMatchesRun(build,ilevel) {");
const b=raw.indexOf("function buildRequest() {",a);
assert(a>=0&&b>a,"real new-run gear guard required");
const state={seasonGear:null,seasonGearTargetIlevel:null};
let spec="mage/fire",manual=false;
const validate=Function("state","field","$",raw.slice(a,b)+
   "return verifiedInstalledGearScopeMatchesRun;")(
     state,id=>spec,id=>({checked:manual}));
const sha="a".repeat(64),build="12.1.5.70783";
const physical={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
  source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
  season_build:build,installed_manifest_sha256:sha};
const legacy={...physical,source_scope:"PACKAGED_V167_LEGACY"};
assert.strictEqual(validate(build,334),false,"no gear cannot plan");
state.seasonGear=legacy;state.seasonGearTargetIlevel=334;
assert.strictEqual(validate(build,334),false,"old packaged candidates have no v212 authority");
state.seasonGear=physical;
assert.strictEqual(validate(build,334),true,"exact installed build/level/SHA admitted");
state.seasonGear={...physical,reference_G_track:"general"};
spec="warrior/fury";
assert.strictEqual(validate(build,334),false,"auto Fury cannot reuse general G");
state.seasonGear={...physical,reference_G_track:"fury_dual_2h"};
assert.strictEqual(validate(build,334),true,"auto Fury exact track");
manual=true;
state.seasonGear={...physical,reference_G_track:"general"};
assert.strictEqual(validate(build,334),true,"manual T does not depend on auto G");
spec="mage/fire";manual=false;
state.seasonGear={...physical,reference_G_track:"fury_dual_2h"};
assert.strictEqual(validate(build,334),false,"general spec cannot reuse Fury G");
state.seasonGear=physical;
assert.strictEqual(validate("",334),false,"no build cannot start");
assert.strictEqual(validate("12.1.5.70782",334),false,"other build blocked");
assert.strictEqual(validate(build,340),false,"other ilvl blocked");
state.seasonGear={...physical,installed_manifest_sha256:"bad"};
assert.strictEqual(validate(build,334),false,"unsealed gear blocked");
state.seasonGear=physical;state.seasonGearTargetIlevel=null;
assert.strictEqual(validate(build,334),false,"source-level not bound");
const request=raw.slice(raw.indexOf("function buildRequest() {"),
  raw.indexOf("async function api(",raw.indexOf("function buildRequest() {")));
assert(request.includes("if(!verifiedInstalledGearScopeMatchesRun(installedBuild,controls.ilevel))"),
  "normal plan and longrun must use identical source scope");
assert(request.includes("request.installed_manifest_sha256=state.seasonGear.installed_manifest_sha256"),
  "both runs must carry exact gear v212 SHA into backend variant selection");
assert(request.includes("request.installed_season_game_build=installedBuild"),
  "no inferred build or free-form budget");
console.log("V477_PINNED_TRINKET_GEAR_PREFLIGHT_PASS");
"""
        done=subprocess.run([node,"-e",script,str(source)],capture_output=True,
                            text=True,timeout=20,check=False)
        self.assertEqual(done.returncode,0,done.stderr)
        self.assertIn("V477_PINNED_TRINKET_GEAR_PREFLIGHT_PASS",done.stdout)

    def test_v460_new_installed_season_replaces_packaged_gear_candidates(self):
        """Check exact installed gear source, latest user edits and no old packaged fallback."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
f.report=f.ready;
node("special-rows").querySelectorAll=()=>[row];
const values={item_id:"123456",slot:"neck",ilevel:"330",bonus_id:"123",redirected_base_stats:""};
const row={dataset:{optionSourceBuild:f.oldBuild,optionSourceLevel:"330"},
 querySelector(selector){const k=selector.match(/data-field="([^"]+)"/)?.[1];return {value:values[k]||""};}};
f.onGear=async()=>{
 node("trinket1").value="270176";
 values.item_id="654321";
 values.bonus_id="456";
};
await buildSeasonEnvironment(false);
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(f.trinkets.map(x=>x.value).join("|"),"270176|270173");
assert(f.trinkets.every(x=>x.restored));
const restored=f.preservedGear[0].rows[0];
assert.equal(restored.item_id,654321);
assert.equal(restored.ilevel,330);
assert.equal(restored.option_source_build,f.oldBuild);
assert.equal(restored.option_source_level,"330");
assert.equal(restored.options.bonus_id,"456");
assert.equal(f.calls[1].path,"/api/v1/season-gear?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+f.sha);
assert.equal(f.calls[1].method,"GET");
assert.match(node("season-build-stage").textContent,/재사용/);
assert.equal(node("season-build-pending").hidden,true);
f.onGear=null;
f.gear={...f.gear,season_build:f.oldBuild,source_scope:"PACKAGED_V167_LEGACY"};
await buildSeasonEnvironment(false);
assert.equal(state.seasonGear,null);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(f.gearInstalls.at(-1).options.preserveSelection,true);
assert.match(node("season-gear-note").textContent,/다른 시즌/);
""")

    def test_v489_ambiguous_base_budget_guides_existing_user_variant(self):
        """Recover distinct flask choices via read-only GET; internal collisions cannot choose a source."""
        page=self.client.get("/").text
        for ident in ("season-verified-flask","user-variant-prepare-btn"):
            self.assertIn('id="'+ident+'"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
state.autoSeasonTargetEnabled=false;
node("season-target-ilevel").value="334";
window.confirm=()=>true;
const base={individually_verified:true,flask_quality:2,J:92,F:165,socket_total:4,
 ordinary_gem_item_ids:[1,2,3,4]};
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,target_ilevel:334,
 verified_base_flask_installs:[{...base,installed_manifest_sha256:f.sha,flask_item_id:241324},
 {...base,installed_manifest_sha256:"a".repeat(64),flask_item_id:241325}],
 verified_flasks:[{physical_item_id:241324,F_rating:165,crafting_quality:2,simc_input_token:"flask_a"},
 {physical_item_id:241325,F_rating:165,crafting_quality:2,simc_input_token:"flask_b"}]};
const calls=[],copied=[];
navigator.clipboard.writeText=async text=>copied.push(JSON.parse(text));
const code="V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA";
let check="DISTINCT_FLASK_CHOICES";
api=async (path,options)=>{
 calls.push({path,method:options?.method||"GET",payload:options?.payload});
 if(path==="/api/v1/environment/season-build")throw Object.assign(Error(code),{safeCheck:check});
 if(path.startsWith("/api/v1/verified-oil-loadouts?"))return data;
 throw Error("UNEXPECTED_REQUEST "+path);
};
assert.equal(await buildSeasonEnvironment(false),null);
assert.equal(calls.length,2);
assert.equal(calls[1].method,"GET");
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(currentView,"optimizer");
assert.equal(node("season-verified-flask").focused,true);
assert.equal(node("season-verified-flask").options.length,3);
assert.equal(field("season-selected-flask-id"),"");
assert.match(node("notice").textContent,/영약.*선택/);
await copySeasonBuildDiagnostic();
assert.equal(copied[0].outcome,"REQUEST_FAILED_NO_SOURCE_REPORT");
assert.equal(copied[0].environment_ready,false);
check="SAME_PHYSICAL_INPUTS_CONFLICT";
await assert.rejects(buildSeasonEnvironment(false),new RegExp(code));
assert.equal(calls.length,3);
assert.match(node("season-build-summary").textContent,/내부.*보존/);
assert.equal(state.seasonGearTargetIlevel,null);
assert(calls.filter(c=>c.method==="POST").every(c=>!Object.hasOwn(c.payload,"require_unique_unqualified")));
""")

    def test_v696_ambiguous_live_build_recovers_existing_selection_without_native(self):
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node is not installed")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("async function recoverVerifiedFjSelection(");
const end=raw.indexOf("async function buildSeasonEnvironment(",start);
assert(start>=0 && end>start);
let values={"season-game-build":"","ilevel":"334"},scope="scope",
    reads=0,focused=false,view="",notice="";
const state={verifiedInstalledBuildFromThisPage:null,
  verifiedExistingBudget:{},seasonGearTargetIlevel:334,
  verifiedBaseFlaskInstalls:[]};
const field=id=>values[id]||"";
const seasonBuildInputScope=()=>scope;
const refreshInstalledOilLoadouts=async()=>{
  reads++;
  assert.strictEqual(state.verifiedInstalledBuildFromThisPage,"12.1.5.70961");
  state.verifiedBaseFlaskInstalls=[{flask_item_id:101},{flask_item_id:102}];
};
const updateBudgetPreview=()=>{};
const switchView=x=>{view=x;};
const $=id=>({focus:()=>{focused=id==="season-verified-flask";}});
const setNotice=x=>{notice=x;};
const recover=eval("("+raw.slice(start,end).trim()+")");
(async()=>{
  const err={message:"V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA",
    verifiedRetailSelectionBuild:"12.1.5.70961",verifiedRetailSelectionLevel:334};
  assert.strictEqual(await recover({message:err.message},334,scope,false),false);
  assert.strictEqual(await recover(err,335,scope,false),false);
  assert.strictEqual(await recover(err,334,"stale",false),false);
  assert.strictEqual(await recover({...err,safeCheck:"DIFFERENT_VERIFIED_RUNTIME_INPUTS"},334,scope,false),false);
  assert.strictEqual(await recover({...err,safeCheck:"INSTALLED_LAYOUT_PROOF_UNAVAILABLE"},334,scope,false),false);
  assert.strictEqual(reads,0);
  assert.strictEqual(await recover({...err,safeCheck:"DISTINCT_FLASK_CHOICES"},334,scope,false),true);
  assert.strictEqual(reads,1);
  assert.strictEqual(values["season-game-build"],"");
  assert.strictEqual(state.verifiedExistingBudget,null);
  assert.strictEqual(state.seasonGearTargetIlevel,null);
  assert.strictEqual(view,"optimizer");
  assert(focused&&notice.includes("새 측정은 시작하지 않았습니다"));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(source)],
                              capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_environment_build_surface_is_not_optimizer_plan(self):
        """Verify actual build request separation, native input ownership, and unadmitted diagnostics."""
        from html.parser import HTMLParser
        class Controls(HTMLParser):
            def __init__(self):
                super().__init__()
                self.attrs={}
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if a.get("id"):self.attrs[a["id"]]=(tag,a)
        page=self.client.get("/").text
        parser=Controls()
        parser.feed(page)
        for ident in ("season-game-build","season-target-ilevel","season-native-g",
                      "season-native-f","season-native-o","season-auto-core",
                      "season-build-btn","season-build-stage","season-build-missing",
                      "season-refresh-reason","season-existing-special-gem-id",
                      "season-target-socket-count","season-selected-flask-id",
                      "season-build-technical-panel","season-build-technical"):
            self.assertIn(ident,parser.attrs)
        self.assertIn("checked",parser.attrs["season-auto-core"][1])
        sockets=parser.attrs["season-target-socket-count"][1]
        self.assertEqual({k:sockets.get(k) for k in ("type","min","max","step","value")},
                         {"type":"number","min":"4","max":"64","step":"1","value":"4"})
        self.assertNotIn("season-optimizer-submit",parser.attrs)
        self.assertIn("모든 효과 계산은 SimC",page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
node("season-game-build").value="";
node("binary").value="";
node("season-refresh-reason").value="season_change";
node("season-target-socket-count").value="6";
node("season-existing-special-gem-id").value="12345";
node("season-selected-flask-id").value="241324";
window.confirm=()=>false;
assert.equal(await buildSeasonEnvironment(false),null);
assert.equal(f.calls.length,0);
window.confirm=()=>true;
f.report={...f.pending,
 web_environment_scope:{...f.pending.web_environment_scope,
  game_build_source:"BLIZZARD_PUBLIC_RETAIL_KR",
  user_character_or_trinkets_required:false,
  four_stat_ordinary_default_requested:true},
 season_join:{status:"AUTHENTICATED_SEASON_JOIN_NOT_READY"},
 source_compilation:{missing:["TIER_V168"],
  automatic_F_O_measurement_candidates_unadmitted:{source_only:true,candidate_count:2},
  automatic_F_native_measurements_unadmitted:{status:"AUTO_F_NATIVE_MEASURED_SOURCE_ONLY",attempted:2,total_source_candidates:3},
  automatic_O_native_measurements_unadmitted:{status:"AUTO_O_NATIVE_MEASURED_SOURCE_ONLY",attempted:1,total_source_candidates:2},
  auto_observed_flask_budget_preview_unadmitted:{status:"ONE_OBSERVED_FLASK_NO_OIL_NUMERIC_PREVIEW_UNADMITTED"},
  selected_J_F_source_owner_numeric_unadmitted:{missing:["F_NUMERIC"]},
  selected_J_F_source_owner_quality_unadmitted:{missing:["J_QUALITY"]}},
 zero_history_build:{selected_auto_v222_numeric_preview_unadmitted:{calculation:{
  numeric_preview_only:true,environment_ready:false,reference_G:2850,J:92,F:165,
  fixed_O:{crit_rating:16},base_B:3107,final_T:3123}}}};
await buildSeasonEnvironment(false);
assert.equal(f.calls.length,1);
const first=f.calls[0];
assert.equal(first.path,"/api/v1/environment/season-build");
assert.equal(first.method,"POST");
assert.equal(first.payload.game_build,null);
assert.equal(first.payload.refresh_reason,"season_change");
assert.equal(first.payload.source_target_socket_count,4);
assert.equal(first.payload.existing_special_gem_id,null);
assert.equal(first.payload.selected_flask_item_id,null);
assert.equal(first.payload.auto_initial_core_build,true);
assert.equal(first.payload.auto_initial_core_simc_binary,null);
assert.equal(first.payload.native_G_binary,null);
assert.equal(first.payload.consumable_native_binary,null);
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
const diagnostic=node("season-build-technical").textContent;
for(const pattern of [/Retail 자동/,/사용자 장비 입력 없음/,/DPS 최적화 0회/,
 /관측 수치.*미승인/,/F\/O 자동 발견.*2/,/F Native 2\/3/,/O Native 1\/2/,
 /일반보석 4종/,/공식 선택 아님/])assert.match(diagnostic,pattern);
const missing=node("season-build-missing").children.map(x=>x.textContent).join("|");
assert.match(missing,/F_NUMERIC/);assert.match(missing,/J_QUALITY/);
assert.equal(node("season-environment-status-facts").dataset.state,"pending");
assert(!node("budget-preview-total").textContent.includes("3123"));
node("binary").value="C:/local/simc.exe";
node("season-native-f").checked=true;
node("season-native-o").checked=true;
await buildSeasonEnvironment(false);
const second=f.calls[1].payload;
assert.equal(second.native_G_binary,null);
assert.equal(second.consumable_native_binary,"C:/local/simc.exe");
assert.equal(second.auto_native_F_requested,true);
assert.equal(second.auto_native_O_requested,true);
assert.equal(second.auto_initial_core_build,false);
assert.equal(second.auto_initial_core_simc_binary,null);
assert.equal(f.timers.size,0);
assert(f.calls.every(c=>c.path==="/api/v1/environment/season-build"));
""")

    def test_all_26_spec_labels_are_neutral_not_historical_native_claims(self):
        import json
        from tests.webui_behavior import run_web_behavior
        supported=sorted(cl+"/"+sp for cl,sp in api.sessions.SUPPORTED)
        self.assertEqual(len(supported),26)
        run_web_behavior(self, "const supported="+json.dumps(supported)+";\n"+r"""
state.defaults=supported.map(key=>{
 const [cls,spec]=key.split("/");return {class:cls,spec,race:"human"};
});
installClassSpecChoices();
const seen=[];
for(const cls of node("class-choice").options){
 populateSpecializationsForClass(cls.value);
 for(const opt of node("spec").options){
  seen.push(opt.value);
  assert.match(opt.textContent,/[가-힣]/,"missing Korean label: "+opt.value);
  assert.doesNotMatch(opt.textContent,/최적화 미검증|목표 프로필 Native 시험 전|기본334 단발/);
 }
}
assert.deepEqual(seen.sort(),supported);
assert.deepEqual(Object.keys(specLabels).sort(),supported);
assert.equal(classLabel("demonhunter")+" · "+specLabel("demonhunter/havoc"),"악마사냥꾼 · 파멸");
assert.equal(classLabel("druid")+" · "+specLabel("druid/balance"),"드루이드 · 조화");
assert.equal(classLabel("evoker")+" · "+specLabel("evoker/devastation"),"기원사 · 황폐");
""")

    def test_environment_source_join_audit_is_visible_without_new_approvals(self):
        # Preserve the raw HTML injection security contract.
        self.assertNotIn("innerHTML",self.client.get("/assets/app.js").text)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const gear=state.seasonGear;
const budget={T:3107};state.verifiedExistingBudget=budget;
const build={status:"READY_WITH_LIMITATIONS",readiness:{
 source_join_audit:{schema:"v213_source_join_audit_v1",families:{
  gear_inventory_slot:{pending_rows:0},gem_property_item:{pending_rows:3},
  permanent_enchant_slot:{pending_rows:2}}},
 profile_plan_suppliers:{count:2,total:3,adaptive_native_evidence_complete:false}
}};
const initial=JSON.stringify(build);
showEnvironmentBuild(build);
const status=()=>node("environment-build-status").textContent;
assert.match(status(),/제한 사항 포함 준비 완료/);
assert.match(status(),/DB 연결 근거 보류/);
assert.match(status(),/보석 아이템 ID 3/);
assert.match(status(),/무기 마부 손·부위 2/);
assert.doesNotMatch(status(),/일반 장비 부위 0/);
assert.match(status(),/계획 공급원 2\/3.*미완료/);
assert.equal(JSON.stringify(build),initial);
build.readiness.source_join_audit.families.gem_property_item.pending_rows=0;
build.readiness.source_join_audit.families.permanent_enchant_slot.pending_rows=0;
showEnvironmentBuild(build);
assert.match(status(),/미해결 없음.*조사 범위 한정/);
delete build.readiness.source_join_audit;
showEnvironmentBuild(build);
assert.match(status(),/DB Join Audit 없음/);
showEnvironmentBuild(null);
assert.match(status(),/환경 구축 전/);
assert.equal(state.seasonGear,gear);
assert.equal(state.verifiedExistingBudget,budget);
""")

    def test_optional_simc_import_only_extracts_identity_and_talents(self):
        """Exercise actual local parser and import button, file priority, invalid inputs and unchanged gear/budget."""
        page=self.client.get("/").text
        for ident in ("simc-import-text","simc-import-file","simc-import-btn"):
            self.assertIn('id="'+ident+'"',page)
        self.assertIn("현재 장비·스탯은 가져오지 않음",page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const raw="hunter=Player\nspec=survival\nrace=HUMAN\ntalents=ABCDEFGHIJK\n"+
 "trinket1=id=999999\nhead=id=111111\ngear_crit_rating=98765\nilevel=999\n"+
 "food=unapproved\npotion=unapproved\n# race=orc";
const parsed=parseSimcCharacter(raw);
assert.equal(parsed.key,f.spec);assert.equal(parsed.race,"human");
assert.equal(parsed.talents,"ABCDEFGHIJK");
assert.equal(Object.keys(parsed).sort().join("|"),"defaults|key|race|talents");
for(const bad of ["",raw+"\ncopy=other",raw+"\nhunter=Other",raw+"\nrace=orc",
 "hunter=X\nspec=unknown","hunter=X","hunter=X\nspec=survival\ntalents=!!!",
 "hunter=X\nspec=survival\nrace=bad race","x".repeat(250001)])
 assert.throws(()=>parseSimcCharacter(bad));
node("simc-import-text").value=raw;
node("simc-import-file").files=[];
const before=buildRequest();
withBusy=fn=>fn();registerHandlers();
await node("simc-import-btn").listeners.click[0]();
const after=buildRequest();
assert.equal(after.controls.talents,"ABCDEFGHIJK");
assert.equal(after.controls.race,"human");
assert.equal(after.controls.ilevel,before.controls.ilevel);
assert.equal(after.controls.trinket_ids.join("|"),before.controls.trinket_ids.join("|"));
assert.equal(after.controls.consumable_choices.food,before.controls.consumable_choices.food);
assert.equal(after.controls.consumable_choices.potion,before.controls.consumable_choices.potion);
assert.equal(after.controls.final_T,before.controls.final_T);
assert.equal(storage.size,0);
assert.match(node("notice").textContent,/장비\/스탯.*가져오지 않/);
node("simc-import-file").files=[{size:200,text:async()=>raw.replace("ABCDEFGHIJK","LMNOPQRSTUV")}];
await importSimcCharacter();
assert.equal(field("talents"),"LMNOPQRSTUV");
node("simc-import-file").files=[{size:250001,text:async()=>{throw Error("MUST_NOT_READ");}}];
await assert.rejects(importSimcCharacter(),/250KB/);
node("simc-import-file").files=[];
node("simc-import-text").value="hunter=X\nspec=survival";
const priorRace=field("race");
await importSimcCharacter();
assert.equal(field("race"),priorRace);
assert.equal(field("talents"),"");
const mage={class:"mage",spec:"fire",race:"human",trinket_ids:[270175,270173],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
state.defaults.push(mage);
renderInstalledOilLoadouts=()=>{};refreshEquipmentSelectionUI=()=>{};
refreshDefaultConsumableSummaries=()=>{};fillGearRows=()=>{};
node("class-choice-tiles").hidden=true;node("spec-choice-tiles").hidden=true;
node("simc-import-text").value="mage=X\nspec=fire\nrace=human\ntalents=ABCDEFGHIJK\ngear_haste_rating=999";
await importSimcCharacter();
assert.equal(field("class-choice"),"mage");
assert.equal(field("spec"),"mage/fire");
assert.equal(field("talents"),"ABCDEFGHIJK");
assert.equal(field("ilevel"),"334");
assert.equal(storage.size,0);
""")

    def test_local_cache_is_optional_and_auto_use_is_explained(self):
        """Actual optional path payload and cache receipt notice; no new cache writes."""
        page=self.client.get("/").text
        self.assertIn('id="static_cache"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
assert.equal(buildRequest().static_cache,null);
node("static_cache").value="C:/cache/static.json";
assert.equal(buildRequest().static_cache,"C:/cache/static.json");
const plan={plan:{fixed_O:{crit_rating:0},base_B:3000,final_T:3000,native_limit:6},
 static_cache_auto_used:true};
showPlan(plan);
assert.match(node("notice").textContent,/정적 캐시.*자동 적용/);
assert.match(node("notice").textContent,/지금 실행 0회/);
showPlan({...plan,static_cache_auto_used:false});
assert(!node("notice").textContent.includes("정적 캐시 자동 적용"));
assert.equal(storage.size,0);
""")

    def test_special_cache_and_five_tier_errors_have_actionable_ui_guidance(self):
        """Execute the actual error mapping and cleanup rather than searching for error strings."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
buttonState=()=>{};
const scenarios=[
 ["SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT",[/정확한 L/,/다른 레벨.*대신 적용하지 않/]],
 ["REFERENCE_FIXED_L_CONSTRAINT_UNRESOLVED",[/고정 스탯 L.*하한/]],
 ["SELECTED_SPECIAL_FLOOR_UNFEASIBLE",[/하한 L.*총량 T.*충돌/]],
 ["FIVE_TIER_LAYOUT_OUTSIDE_FOUR_ROW_CONTRACT",[/다섯 번째 티어 아이템/,/다른 특수장비 슬롯/]],
 ["WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED",[/물리 기름 ItemID/,/검증/]]
];
for(const [code,patterns] of scenarios){
 let calls=0;
 await withBusy(async()=>{calls++;throw Error(code);});
 assert.equal(calls,1);
 assert.equal(state.busy,false);
 assert.equal(node("notice").classList.contains("error"),true);
 for(const pattern of patterns)assert.match(node("notice").textContent,pattern);
}
assert.equal(storage.size,0);
""")

    def test_representative_gear_limit_is_permanent_on_form_and_restore(self):
        page=self.client.get("/").text
        self.assertIn('id="gear-scope-note"',page)
        self.assertNotIn('id="current_season_product"',page)
        # The security boundary (no raw HTML injection) is a static contract.
        self.assertNotIn("innerHTML",self.client.get("/assets/app.js").text)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupHistoryFixture();
node("spec").value="hunter/survival";
node("ilevel").value="334";
showRepresentativeScope();
assert.equal(node("gear-scope-note").hidden,false);
assert.match(node("gear-scope-note").textContent,/일반 장비·무기·티어 4세트.*자동 구성/);
node("ilevel").value="330";
showRepresentativeScope();
assert.match(node("gear-scope-note").textContent,/대표 장비.*자동 구성/);
node("spec").value="";
showRepresentativeScope();
assert.equal(node("gear-scope-note").hidden,true);
fillSessionInputs(f.input);
assert.equal(node("gear-scope-note").hidden,false);
assert.match(node("gear-scope-note").textContent,/일반 장비·무기·티어 4세트.*자동 구성/);
f.input.user.target.ilevel=330;
fillSessionInputs(f.input);
assert.equal(node("ilevel").value,"330");
assert.match(node("gear-scope-note").textContent,/대표 장비.*자동 구성/);
""")

    def test_v457_exact_crafted_item_id_source_bound_and_restored(self):
        """Actual JS: manual/saved craft ID never silently falls back."""
        import shutil,subprocess
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function craftSlot(item) {");
const b=raw.indexOf("function gearInputs(",a);
const c=raw.indexOf("function selectedGear(nodeId, group) {",b);
const d=raw.indexOf("function buildRequest()",c);
assert(a>=0&&b>a&&c>b&&d>c,"actual crafted JS required");
const harness=String.raw`
const state={
  options:{embellishments:{arcanoweave_lining:{slots:["head"]}}},
  seasonGear:{choices:{selectable_stat_craft:[
    {item_id:246001,class_id:4,subclass_id:1,slot_hint:"head"},
    {item_id:246002,class_id:4,subclass_id:1,slot_hint:"head"},
    {item_id:246003,class_id:4,subclass_id:3,slot_hint:"head"},
    {item_id:246004,class_id:4,subclass_id:1,slot_hint:"shoulders"}
  ]}}
};
const classArmor={mage:1};
const craftStats={crit:"32",haste:"36",mastery:"49",vers:"40"};
function field(name){if(name==="spec")return "mage/frost";throw Error(name);}
let exactId="",bonus="";
const row={querySelectorAll(){
  return [["slot","head"],["embellishment","arcanoweave_lining"],
    ["stat_a","crit"],["stat_b","haste"],["item_id",exactId],
    ["bonus_id",bonus]].map(([field,value])=>({dataset:{field},value}));
}};
function $(name){
  if(name!=="crafted-rows")throw Error(name);
  return {querySelectorAll(){return [row]}};
}
function check(id,expected,expectBonus){
  exactId=id;bonus="777";
  const got=selectedGear("crafted-rows","embellishments");
  assert.strictEqual(got.length,1);
  assert.strictEqual(got[0].slot,"head");
  assert.strictEqual(got[0].item_id,expected);
  assert.strictEqual(got[0].options.crafted_stats,"32/36");
  assert.strictEqual(got[0].options.bonus_id,expectBonus);
}
check("",246001,undefined);
check("246002",246002,"777");
for(const id of ["246003","246004","999999","-1","abc","1000000000"]){
  exactId=id;
  assert.throws(()=>selectedGear("crafted-rows","embellishments"));
}
console.log("V457_EXACT_CRAFT_ITEM_ID_SOURCE_BOUND_PASS");
`;
const fn=Function("assert",harness+raw.slice(a,b)+raw.slice(c,d)+"return true;");
assert.strictEqual(fn(assert),true);
"""
        result=subprocess.run(
            [binary,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V457_EXACT_CRAFT_ITEM_ID_SOURCE_BOUND_PASS",result.stdout)
        self.assertIn('input.type="number";input.min="1";input.max="999999999";',
                      source.read_text(encoding="utf8"))

    def test_v837_hidden_gear_options_are_owned_by_restored_item_and_level(self):
        """Actual edit helper: do not transfer sealed options to another selection."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function syncGearOptionOwnership(");
const b=raw.indexOf("function gearInputs(",a);
assert(a>=0&&b>a);
const sync=Function(raw.slice(a,b)+"\nreturn syncGearOptionOwnership;")();
function row(group,values){
 const nodes=Object.fromEntries(Object.entries(values).map(([k,value])=>[k,{value}]));
 return {nodes,dataset:{group},querySelector(sel){return nodes[sel.split('"')[1]];}};
}
const special=row("special-rows",{item_id:"100",ilevel:"330",bonus_id:"13846",
 redirected_base_stats:"200"});
const n=special.nodes;
sync(special,true);sync(special);
assert.equal(n.bonus_id.value,"13846");assert.equal(n.redirected_base_stats.value,"200");
n.ilevel.value="334";sync(special);
assert.equal(n.bonus_id.value,"");assert.equal(n.redirected_base_stats.value,"200");
n.bonus_id.value="999";sync(special,true);
n.item_id.value="101";sync(special);
assert.equal(n.bonus_id.value,"");assert.equal(n.redirected_base_stats.value,"");
const crafted=row("crafted-rows",{item_id:"244579",ilevel:"330",slot:"head",
 embellishment:"arcanoweave_lining",stat_a:"crit",stat_b:"haste",bonus_id:"777"});
sync(crafted,true);sync(crafted);
assert.equal(crafted.nodes.bonus_id.value,"777");
crafted.nodes.item_id.value="244580";sync(crafted);
assert.equal(crafted.nodes.bonus_id.value,"");
crafted.nodes.bonus_id.value="888";sync(crafted,true);
crafted.nodes.stat_b.value="mastery";sync(crafted);
assert.equal(crafted.nodes.bonus_id.value,"");
assert(raw.includes('()=>syncGearOptionOwnership(row)'));
assert(raw.includes('syncGearOptionOwnership(row,true);'));
console.log("V837_GEAR_OPTION_OWNERSHIP_PASS");
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V837_GEAR_OPTION_OWNERSHIP_PASS",result.stdout)

    def test_v838_preserved_gear_option_provenance_blocks_stale_new_plan(self):
        """Actual serialization: saved source/level never silently becomes current."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function selectedGear(nodeId, group) {");
const b=raw.indexOf("function verifiedInstalledGearScopeMatchesRun(",a);
assert(a>=0&&b>a);
const old="12.1.5.70961",next="12.1.5.71000";
const state={seasonGear:{season_build:old}};
let level="334",values={item_id:"100",slot:"head",ilevel:"",
  bonus_id:"13846",redirected_base_stats:"200"},compatible=true;
const row={dataset:{optionSourceBuild:old,optionSourceLevel:"334"},
 querySelectorAll:()=>Object.entries(values).map(([field,value])=>({dataset:{field},value}))};
const $=()=>({querySelectorAll:()=>[row]});
const f=Function("state","$","field","refreshSpecialSlots","seasonChoice",
 raw.slice(a,b)+"\nreturn selectedGear;")(state,$,()=>level,()=>{},()=>compatible);
const get=()=>f("special-rows","special_items");
assert.deepStrictEqual(get(),[{slot:"head",item_id:100,
 options:{bonus_id:"13846",redirected_base_stats:"200"}}]);
state.seasonGear={season_build:old,installed_manifest_sha256:"b".repeat(64)};
assert.equal(get().length,1); // F/J/O SHA changes are not source build changes.
level="330";assert.throws(get,/이전 시즌\/레벨/);
values.ilevel="334";assert.equal(get()[0].ilevel,334);
state.seasonGear.season_build=next;assert.throws(get,/이전 시즌\/레벨/);
state.seasonGear.season_build=old;row.dataset.optionSourceBuild="";
assert.throws(get,/이전 시즌\/레벨/);
row.dataset.optionSourceBuild=old;
compatible=false;assert.throws(get,/이번 시즌 특수효과 장비 목록/);
compatible=true;values={item_id:"101",slot:"head",ilevel:"330",
 bonus_id:"",redirected_base_stats:""};
state.seasonGear.season_build=next;
assert.deepStrictEqual(get(),[{slot:"head",item_id:101,ilevel:330,options:{}}]);
values={item_id:"",slot:"",ilevel:"",bonus_id:"",redirected_base_stats:""};
assert.deepStrictEqual(get(),[]);
console.log("V838_GEAR_OPTION_SOURCE_SCOPE_PASS");
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V838_GEAR_OPTION_SOURCE_SCOPE_PASS",result.stdout)

    def test_v839_failed_environment_revokes_authority_without_erasing_gear(self):
        """Real catalogue replacement with mock DOM; stale intent cannot approve a run."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function installSeasonGearHints(");
const b=raw.indexOf("// Item.InventoryType",a);
assert(a>=0&&b>a);
const opt=(value,textContent)=>({value:String(value),textContent,dataset:{}});
function select(value){
 return {value,options:[],replaceChildren(...items){this.options=items;this.value=items[0]?.value||"";},
 appendChild(x){this.options.push(x);}};
}
const item=select("100"),level={value:"330"},bonus={value:"13846"},redirect={value:"200"};
const row={dataset:{optionSourceBuild:"12.1.5.70961",optionSourceLevel:"330"},
 querySelector(sel){return {"item_id":item,ilevel:level,bonus_id:bonus,redirected_base_stats:redirect}[sel.split('"')[1]];}};
const controls={trinket1:select("101"),trinket2:select("102"),
 "season-gear-note":{},"special-rows":{querySelectorAll:()=>[row]}};
const state={seasonGear:{season_build:"12.1.5.70961"},seasonGearTargetIlevel:334,
 verifiedExistingBudget:{T:3107}};
const install=Function("state","$","option","field","refreshOfficialEquipmentIcons",
 "refreshSpecialSlots","refreshEquipmentSelectionUI","refreshCraftChoices",raw.slice(a,b)+
 "\nreturn installSeasonGearHints;")(state,id=>controls[id],opt,()=>"334",()=>{},()=>{},()=>{},()=>{});
install(null,{preserveSelection:true});
assert.equal(state.seasonGear,null);assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(controls.trinket1.value,"101");assert.equal(controls.trinket2.value,"102");
assert.equal(item.value,"100");assert.equal(level.value,"330");
assert.equal(bonus.value,"13846");assert.equal(redirect.value,"200");
assert.equal(item.options[1].dataset.historic,"true");
assert.equal(row.dataset.optionSourceBuild,"12.1.5.70961");
install(null,{preserveSelection:true});assert.equal(item.value,"100");
assert.equal(row.dataset.optionSourceBuild,"12.1.5.70961");
install(null);assert.equal(item.value,"");assert.equal(controls.trinket1.value,"");
assert.equal((raw.match(/installSeasonGearHints\(null,\{preserveSelection:true\}\)/g)||[]).length,3);
console.log("V839_FAILED_BUILD_GEAR_INTENT_PASS");
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V839_FAILED_BUILD_GEAR_INTENT_PASS",result.stdout)

    def test_v7002_real_browser_refresh_posts_json_and_preserves_budget(self):
        """Execute the production refresh AND api transport, not a mocked api."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node is not installed")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
function load(start,end){
  const i=raw.indexOf(start),j=raw.indexOf(end,i);
  assert(i>=0&&j>i);
  return eval("("+raw.slice(i,j).trim()+")");
}
const gear={source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
  season_build:"12.2.0.99999",installed_manifest_sha256:"a".repeat(64),
  source_catalog_manifest_sha256:"b".repeat(64),embellishments:{},
  choices:{trinket:[{item_id:100,name:"Original",inventory_type:12}],
    special_effect_gear_candidate:[],selectable_stat_craft:[]}};
const budget={T:3107};
const state={token:"offline-test",seasonGear:gear,seasonGearTargetIlevel:334,
  verifiedExistingBudget:budget};
const field=id=>id==="ilevel"?"334":"";
function option(value,text){return {value:String(value),textContent:text,dataset:{}}}
const nodes={};
for(const id of ["trinket1","trinket2"]){
  nodes[id]={value:"100",options:[option("100","Original")],
    appendChild(x){this.options.push(x)}};
}
nodes["season-gear-note"]={textContent:""};
const $=id=>nodes[id];
let redraw=0,requests=0,stale=false,mode="trinket",specialSlots=0,mediaRefresh=0;
const refreshOfficialEquipmentIcons=async current=>{assert.strictEqual(state.seasonGear,current);mediaRefresh++};
let roleStatus="TRINKET_LOOT_SPEC_SOURCE_OBSERVED",roleMetadata,embOptions,craftRedraw=0;
let bonusStatus="POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED",overlayPending=false,compatibilityCorrection=false;
let sourceRetryPending;
const refreshCraftChoices=()=>{craftRedraw++};
const role={source:"SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE",
  status:"EXPLICIT_SHARED_WITH_DPS",roles:["DPS","HEALER"]};
const refreshSpecialSlots=()=>{specialSlots++};
const refreshEquipmentSelectionUI=()=>{redraw++};
const fetch=async(url,opts)=>{
  requests++;
  assert(url.startsWith("/api/v1/season-gear/refresh?"));
  assert(url.includes("target_ilevel=334"));
  assert.strictEqual(opts.method,"POST");
  assert.strictEqual(opts.headers["Content-Type"],"application/json");
  assert.strictEqual(opts.headers["x-simc-local-token"],"offline-test");
  assert.strictEqual(opts.body,"{}");
  if(stale)state.seasonGearTargetIlevel=335;
  return {ok:true,json:async()=>({
    schema:"season_selectable_gear_refresh_v1",
    status:mode==="emb"?"SEASON_SELECTABLE_GEAR_REFRESH_PENDING":"SEASON_TRINKET_SOURCE_REFRESHED",
    ...(embOptions?{embellishments:embOptions,embellishment_source_status:"EMBELLISHMENT_ATTACHMENT_READY"}:{}),
    season_build:gear.season_build,target_ilevel:334,
    installed_manifest_sha256:gear.installed_manifest_sha256,
    source_catalog_manifest_sha256:gear.source_catalog_manifest_sha256,
    supplementary_delve_status:"SUPPLEMENTARY_SOURCE_OBSERVED",
    bonus_effect_source_status:bonusStatus,special_generation_verified:true,
    bonus_effect_overlay_pending:overlayPending,equipment_source_retry_pending:sourceRetryPending,
    loot_spec_source_status:roleStatus,trinket_loot_spec_metadata:roleMetadata,
    native_calls_now:0,budget_rebuilt:false,
    new_trinkets:compatibilityCorrection?[{
      item_id:100,name:"Original",inventory_type:12,compatible_dps_specs:["warrior/fury"],
      source_primary_codes:[72],source_allowed_class_mask:-1,primary_source_observed:true
    }]:mode==="trinket"||mode==="mixed"?[
      {item_id:100,name:"Duplicate",inventory_type:12},
      {item_id:101,name:"New",inventory_type:12},
      {item_id:102,name:"Wrong slot",inventory_type:11}]:[],
    ...(mode==="trinket"?{}:{new_special_items:mode==="special"||mode==="mixed"?[
      {item_id:200,name:"Duplicate special",inventory_type:11},
      {item_id:201,name:"New special",name_ko:"신규 특수장비",inventory_type:11},
      {item_id:201,name:"Repeated special",inventory_type:11},
      {item_id:202,name:"Wrong slot",inventory_type:12}]:[]})})};
};
const api=load("async function api(","function markSession(");
const mergeTrinketRoleMetadata=load("function mergeTrinketRoleMetadata(",
  "function inlineEquipmentCard(");
const trinketLootRoleLabel=load("function trinketLootRoleLabel(",
  "function mergeTrinketRoleMetadata(");
const refresh=load("async function refreshExistingSeasonTrinkets(",
                   "const explicitEquipmentUpdates=new WeakMap()");
(async()=>{
  stale=true;
  roleMetadata={"100":role};
  await refresh(gear,334);
  assert.strictEqual(redraw,0);
  assert.strictEqual(gear.choices.trinket.length,1);
  assert.strictEqual(gear.choices.trinket[0].loot_spec_metadata,undefined);
  roleMetadata=undefined;
  state.seasonGearTargetIlevel=334;
  stale=false;
  await refresh(gear,334);
  assert.deepStrictEqual(gear.choices.trinket.map(x=>x.item_id),[100,101]);
  assert.strictEqual(state.verifiedExistingBudget,budget);
  assert.strictEqual(state.verifiedExistingBudget.T,3107);
  assert.strictEqual(nodes.trinket1.value,"100");
  assert.strictEqual(nodes.trinket2.value,"100");
  assert.strictEqual(nodes.trinket1.options.length,2);
  assert.strictEqual(redraw,1);
  assert.strictEqual(mediaRefresh,1);
  await refresh(gear,334);
  assert.strictEqual(requests,2);
  assert.strictEqual(specialSlots,0);
  // Keep the original trinket-only fixture without special DOM. Then exercise
  // the remaining categories independently using the same production transport.
  for(const kind of ["special","mixed","none"]){
    mode=kind;redraw=0;specialSlots=0;requests=0;
    const current={...gear,trinket_source_refresh:undefined,
      choices:{trinket:[{item_id:100,name:"Original",inventory_type:12}],
        special_effect_gear_candidate:[{item_id:200,name:"Original special",inventory_type:11}],
        selectable_stat_craft:[]}};
    state.seasonGear=current;
    for(const id of ["trinket1","trinket2"]){
      delete nodes[id];
      if(kind==="mixed")nodes[id]={value:"100",options:[option("100","Original")],
        appendChild(x){this.options.push(x)}};
    }
    const special={value:"200",options:[option("200","Original special")],
      appendChild(x){this.options.push(x)}};
    delete nodes["special-rows"];
    if(kind!=="none")nodes["special-rows"]={querySelectorAll(selector){
      assert.strictEqual(selector,".gear-row");
      return [{querySelector(selector){
        assert.strictEqual(selector,'select[data-field="item_id"]');
        return special;
      }}];
    }};
    await refresh(current,334);
    assert.deepStrictEqual(current.choices.trinket.map(x=>x.item_id),
      kind==="mixed"?[100,101]:[100]);
    assert.deepStrictEqual(current.choices.special_effect_gear_candidate.map(x=>x.item_id),
      kind==="none"?[200]:[200,201]);
    assert.strictEqual(specialSlots,kind==="none"?0:1);
    assert.strictEqual(redraw,kind==="none"?0:1);
    assert.strictEqual(special.value,"200");
    assert.deepStrictEqual(special.options.map(x=>x.value),kind==="none"?["200"]:["200","201"]);
    if(kind!=="none")assert.strictEqual(special.options[1].textContent,"신규 특수장비");
    if(kind==="mixed")for(const id of ["trinket1","trinket2"]){
      assert.strictEqual(nodes[id].value,"100");
      assert.strictEqual(nodes[id].options.length,2);
    }
    assert.strictEqual(state.verifiedExistingBudget,budget);
    assert.strictEqual(budget.T,3107);
    assert.strictEqual(current.installed_manifest_sha256,gear.installed_manifest_sha256);
    assert.strictEqual(current.source_catalog_manifest_sha256,gear.source_catalog_manifest_sha256);
    await refresh(current,334);
    assert.strictEqual(requests,1);
  }
  // Optional metadata failure must not block new choices; a later explicit
  // refresh can update labels alone without resetting choices or budget.
  const pending={...gear,trinket_source_refresh:undefined,
    loot_spec_source_status:undefined,
    choices:{trinket:[{item_id:100,name:"Original",inventory_type:12}],
      special_effect_gear_candidate:[],selectable_stat_craft:[]}};
  state.seasonGear=pending;
  for(const id of ["trinket1","trinket2"]){
    nodes[id]={value:"100",options:[option("100","Original")],
      appendChild(x){this.options.push(x)}};
  }
  mode="trinket";requests=0;redraw=0;
  roleStatus="TRINKET_LOOT_SPEC_SOURCE_PENDING";roleMetadata=[null];
  await refresh(pending,334);
  assert.deepStrictEqual(pending.choices.trinket.map(x=>x.item_id),[100,101]);
  assert.strictEqual(pending.choices.trinket[0].loot_spec_metadata,undefined);
  assert.strictEqual(pending.loot_spec_source_status,roleStatus);
  assert.strictEqual(redraw,1);
  mode="none";roleStatus="TRINKET_LOOT_SPEC_SOURCE_OBSERVED";
  roleMetadata={"100":role,"101":{source:role.source,
    status:"NO_EXPLICIT_OVERRIDE_UNKNOWN",roles:[]},"999":role};
  await refresh(pending,334);
  assert.strictEqual(requests,2);
  assert.strictEqual(redraw,2);
  assert.deepStrictEqual(pending.choices.trinket.map(x=>x.item_id),[100,101]);
  assert.strictEqual(trinketLootRoleLabel(pending.choices.trinket[0]),"획득: 딜러·힐러");
  assert.strictEqual(trinketLootRoleLabel(pending.choices.trinket[1]),"");
  assert.strictEqual(pending.loot_spec_source_status,roleStatus);
  assert.strictEqual(state.verifiedExistingBudget,budget);
  assert.strictEqual(budget.T,3107);
  for(const id of ["trinket1","trinket2"]){
    assert.strictEqual(nodes[id].value,"100");
    assert.deepStrictEqual(nodes[id].options.map(x=>x.value),["100","101"]);
  }
  await refresh(pending,334);
  assert.strictEqual(requests,2);
  assert.strictEqual(redraw,2);
  // Same exact scope, previously missing optional source, no trinket refresh
  // success required; retain original selection and numeric budget.
  pending.embellishments_source_pending=true;
  mode="emb";embOptions={new_reagent:{item_ids:[201],name:"New Reagent"}};
  await refresh(pending,334,false);
  assert.strictEqual(requests,2);
  await refresh(pending,334);
  assert.strictEqual(requests,3);
  assert.strictEqual(craftRedraw,1);
  assert.deepStrictEqual(pending.embellishments,embOptions);
  assert.strictEqual(pending.embellishments_source_pending,false);
  assert.strictEqual(state.verifiedExistingBudget,budget);
  // Optional embellishment success does not settle pending gear sources.
  assert.strictEqual(pending.special_source_refresh_pending,true);
  mode="none";embOptions=undefined;
  await refresh(pending,334);
  assert.strictEqual(requests,4);
  assert.strictEqual(pending.special_source_refresh_pending,false);
  await refresh(pending,334);
  assert.strictEqual(requests,4);
  // Explicit gear refresh bypasses the prior completed display marker.
  bonusStatus="BONUS_SOURCE_PENDING";
  await refresh(pending,334,true,true);
  assert.strictEqual(requests,5);
  assert.strictEqual(pending.special_source_refresh_pending,true);
  bonusStatus="POTENTIAL_BONUS_EFFECT_LINKS_OBSERVED";
  await refresh(pending,334);
  assert.strictEqual(requests,6);
  assert.strictEqual(pending.special_source_refresh_pending,false);
  await refresh(pending,334);
  assert.strictEqual(requests,6);
  overlayPending=true;
  await refresh(pending,334,true,true);
  assert.strictEqual(requests,7);
  assert.strictEqual(pending.special_source_refresh_pending,true);
  overlayPending=false;
  await refresh(pending,334);
  assert.strictEqual(requests,8);
  assert.strictEqual(pending.special_source_refresh_pending,false);
  await refresh(pending,334);
  assert.strictEqual(requests,8);
  assert.strictEqual(state.verifiedExistingBudget,budget);
  assert.strictEqual(pending.choiceRefreshInFlight,false);
  const beforeRows=pending.choices.trinket,previousRedraw=redraw;
  compatibilityCorrection=true;
  await refresh(pending,334,true,true);
  assert.strictEqual(requests,9);
  assert(pending.choices.trinket!==beforeRows);
  assert.deepStrictEqual(pending.choices.trinket.map(x=>x.item_id),[100,101]);
  assert.deepStrictEqual(pending.choices.trinket[0].source_primary_codes,[72]);
  assert.deepStrictEqual(pending.choices.trinket[0].compatible_dps_specs,["warrior/fury"]);
  assert.strictEqual(redraw,previousRedraw+1);
  assert.strictEqual(nodes.trinket1.value,"100");
  assert.strictEqual(state.verifiedExistingBudget,budget);
  await refresh(pending,334,true,true);
  assert.strictEqual(redraw,previousRedraw+1);
  // All legacy status flags look healthy; a dependent source still needs
  // recovery. Follow the server retry contract, then stop after recovery.
  compatibilityCorrection=false;
  sourceRetryPending=true;
  const beforeRetry=requests;
  await refresh(pending,334,true,true);
  assert.strictEqual(pending.special_source_refresh_pending,true);
  sourceRetryPending=false;
  await refresh(pending,334);
  assert.strictEqual(pending.special_source_refresh_pending,false);
  await refresh(pending,334);
  assert.strictEqual(requests,beforeRetry+2);
  assert.strictEqual(state.verifiedExistingBudget,budget);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",code,str(source)],capture_output=True,
                              text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_v870_public_projection_preserves_raw_source_and_matches_slot_forms(self):
        import copy
        import v143_specialization_contracts as contracts
        import v167_product_season_gear_adapter as adapter
        rows=[]
        for i,slot,cl,sub,codes in (
            (1,17,2,8,[71]),(2,23,4,0,[71]),(3,14,4,6,[71]),
            (4,15,2,2,[71]),(5,26,2,19,[71]),(6,13,2,15,[71]),
            (7,12,4,0,[72]),(8,12,4,0,[-1,32]),(9,12,4,0,None)):
            rows.append({"item_id":i,"inventory_type":slot,"class_id":cl,
                         "subclass_id":sub,"allowed_class_mask":-1,
                         "category":"trinket" if slot==12 else "special_effect_gear_candidate",
                         "stat_modifier_codes":codes})
        public={"choices":{group:[{**row,**adapter.equipment_primary_armor_compatibility(row)}
                    for row in rows if row["category"]==group]
                    for group in ("trinket","special_effect_gear_candidate")},
                "weapon_forms":{k:v["weapon_form"] for k,v in contracts.CONTRACTS.items()},
                "selected_slot_inventory":contracts.public_selected_slot_inventory()}
        original=copy.deepcopy(rows)
        result=api._project_user_equipment_compatibility(public,rows)
        self.assertEqual(rows,original)
        self.assertIs(result,public)
        all_specs=set(contracts.CONTRACTS)
        two={"deathknight/unholy","warrior/fury","warrior/arms",
             "paladin/retribution","druid/feral","hunter/survival","monk/windwalker"}
        frill={"mage/arcane","mage/fire","mage/frost","priest/shadow",
               "warlock/affliction","warlock/demonology","warlock/destruction",
               "druid/balance","evoker/devastation"}
        ranged={"hunter/beast_mastery","hunter/marksmanship"}
        expected={1:two,2:frill,3:{"shaman/elemental"},4:ranged,
                  5:set(),6:all_specs-two-ranged}
        for row in result["choices"]["special_effect_gear_candidate"]:
            self.assertEqual(set(row["compatible_dps_specs"]),expected[row["item_id"]])
            self.assertEqual(row["source_primary_codes"],[71])
        trinkets=result["choices"]["trinket"]
        self.assertEqual([x["source_primary_codes"] for x in trinkets],[[72],[],None])
        self.assertNotIn("warlock/destruction",trinkets[0]["compatible_dps_specs"])
        self.assertIn("warlock/destruction",trinkets[1]["compatible_dps_specs"])
        self.assertIn("warlock/destruction",trinkets[2]["compatible_dps_specs"])

    def test_v868_equipment_diagnostic_reports_only_observed_public_ids(self):
        page=self.client.get("/").text
        self.assertIn('id="equipment-diagnostic-copy"',page)
        self.assertIn('id="equipment-diagnostic-fallback"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const gear=state.seasonGear;
Object.assign(gear,{private_path:"C:/secret/path",secret:"never export",
 special_source_refresh_pending:true,
 choices:{trinket:[17,18].map(item_id=>({item_id,source_primary_codes:[72],
 source_allowed_class_mask:-1,inventory_type:12,class_id:4,subclass_id:0,
 compatible_dps_specs:item_id===17?[f.spec]:["mage/fire"]})),
 special_effect_gear_candidate:[{item_id:19,compatible_dps_specs:[f.spec],allowed_slots:["neck"]},
 {item_id:20,compatible_dps_specs:["mage/fire"],allowed_slots:["neck"]}]}});
state.token="secret token";
node("equipment-trinket-search").value="private query";
const trinketGrid=node("equipment-trinket-grid"),specialGrid=node("equipment-special-grid");
trinketGrid.querySelectorAll=()=>[{dataset:{itemId:"17"}}];
specialGrid.querySelectorAll=()=>[{dataset:{itemId:"19"}}];
const fallback=node("equipment-diagnostic-fallback");
fallback.select=()=>{fallback.selected=true;};
let clipboard=[];
navigator.clipboard.writeText=async x=>clipboard.push(x);
assert.equal(equipmentDiagnosticSnapshot().update,null);
rememberEquipmentUpdate(gear,334,f.build,{status:"SEASON_TRINKET_SOURCE_REFRESHED",
 reason:"C:/private/path",new_trinkets:[{item_id:18}],new_special_items:[{item_id:20}],
 bonus_effect_reason:"SEASON_RAW_SOURCE_INVALID",bonus_effect_source_table:"ItemBonusTreeNode",
 equipment_source_retry_pending:true,inherent_variable_craft_input_source_status:"INHERENT_VARIABLE_CRAFT_INPUT_SOURCE_PENDING",
 special_generation_verified:false,bonus_effect_overlay_pending:true,new_special_pending_count:1,api_key:"secret"});
const snapshot=equipmentDiagnosticSnapshot();
assert.deepEqual(snapshot.trinkets.catalog_ids,[17,18]);
assert.deepEqual(snapshot.trinkets.eligible_ids,[17]);
assert.deepEqual(snapshot.trinkets.rendered_ids,[17]);
assert.deepEqual(snapshot.trinkets.source_compatibility_groups,[{
 inventory_type:12,class_id:4,subclass_id:0,allowed_class_mask:-1,primary_codes:[72],item_ids:[17,18]}]);
assert.equal(snapshot.trinkets.search_active,true);
assert.equal(snapshot.update.reason,null);
assert.equal(snapshot.update.bonus_effect_reason,"SEASON_RAW_SOURCE_INVALID");
assert.equal(snapshot.update.bonus_effect_source_table,"ItemBonusTreeNode");
assert.equal(snapshot.update.equipment_source_retry_pending,true);
assert.equal(snapshot.update.variable_craft_status,"INHERENT_VARIABLE_CRAFT_INPUT_SOURCE_PENDING");
assert.deepEqual(snapshot.update.new_special_ids,[20]);
assert.equal(snapshot.update.special_pending_count,1);
const text=JSON.stringify(snapshot);
for(const secret of ["secret","private query","C:/","api_key","token"])assert(!text.includes(secret));
await copyEquipmentDiagnostic();assert.equal(clipboard.length,1);assert(fallback.hidden);
assert.deepEqual(JSON.parse(clipboard[0]),snapshot);
navigator.clipboard.writeText=async()=>{throw Error("blocked")};
await copyEquipmentDiagnostic();assert.equal(fallback.hidden,false);
assert.equal(fallback.selected,true);
assert.deepEqual(JSON.parse(fallback.value),snapshot);
node("ilevel").value=335;assert.equal(equipmentDiagnosticSnapshot().update,null);
state.seasonGear=null;assert.deepEqual(equipmentDiagnosticSnapshot().trinkets.catalog_ids,[]);
""")

    def test_v862_explicit_equipment_update_reuses_existing_scope(self):
        page=self.client.get("/").text
        self.assertIn('id="equipment-refresh-btn"',page)
        self.assertIn('id="equipment-refresh-status"',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const h=setupHistoryFixture();
const gear=state.seasonGear;
gear.choices.special_effect_gear_candidate=[];
gear.source_catalog_manifest_sha256="c".repeat(64);
const budget={T:3107};state.verifiedExistingBudget=budget;
state.token="test";
state.session="a".repeat(20);
buttonState=()=>{}; // This test owns source request/admission, not run controls.
refreshOfficialEquipmentIcons=async()=>{};
let calls=[],release;
const good={schema:"season_selectable_gear_refresh_v1",
 status:"SEASON_TRINKET_SOURCE_REFRESHED",season_build:f.build,target_ilevel:334,
 installed_manifest_sha256:f.sha,source_catalog_manifest_sha256:gear.source_catalog_manifest_sha256,
 native_calls_now:0,budget_rebuilt:false,equipment_source_retry_pending:false,
 new_trinkets:[{item_id:910001,name:"New trinket",inventory_type:12}],
 new_special_items:[]};
let reply=good;
api=async(path,opt)=>{
 calls.push({path,method:opt?.method||"GET",payload:opt?.payload});
 assert.equal(path,"/api/v1/season-gear/refresh?game_build="+f.build+
  "&target_ilevel=334&installed_manifest_sha256="+f.sha+"&refresh_embellishments=true");
 assert.equal(opt.method,"POST");
 if(release===null)await new Promise(resolve=>release=resolve);
 return reply;
};
node("ilevel").value=335;
await updateVisibleEquipmentChoices();
assert.equal(calls.length,0);
node("ilevel").value=334;
release=null;
const pending=updateVisibleEquipmentChoices();
assert.equal(calls.length,1);
assert.equal(gear.choiceRefreshInFlight,true);
await updateVisibleEquipmentChoices();
assert.equal(calls.length,1);
release();await pending;
assert.equal(gear.choiceRefreshInFlight,false);
assert.equal(gear.choices.trinket.filter(x=>x.item_id===910001).length,1);
for(const id of ["trinket1","trinket2"])
 assert.equal(node(id).options.filter(o=>o.value==="910001").length,1);
assert.equal(node("trinket1").value,"270175");
assert.equal(node("trinket2").value,"270173");
assert.equal(state.verifiedExistingBudget,budget);
assert.equal(state.session,"a".repeat(20));
assert.match(node("equipment-refresh-status").textContent,/기존 예산 유지/);
reply={...good,installed_manifest_sha256:"d".repeat(64),
 new_trinkets:[{item_id:910002,name:"Wrong scope",inventory_type:12}]};
await updateVisibleEquipmentChoices();
assert.equal(gear.choices.trinket.some(x=>x.item_id===910002),false);
assert.match(node("equipment-refresh-status").textContent,/기존 목록과 결과는 유지/);
reply={...good,new_trinkets:[{item_id:910003,name:"Stale scope",inventory_type:12}]};
release=null;
const stale=updateVisibleEquipmentChoices();
node("ilevel").value=335;release();await stale;
assert.equal(gear.choices.trinket.some(x=>x.item_id===910003),false);
assert.equal(gear.choiceRefreshInFlight,false);
assert.equal(state.verifiedExistingBudget,budget);
// Read actual restore request and source-admission paths. Only the separate
// renderers are substituted, not restore, readSession or their GET handlers.
node("ilevel").value=334;
h.input.current_season_product=true;h.input.installed_manifest_sha256=f.sha;
installSeasonGearHints=value=>{state.seasonGear=value;state.seasonGearTargetIlevel=null;};
renderSeasonOptionCatalog=()=>{};
const id="b".repeat(20);
calls=[];
api=async(path,opt)=>{
 calls.push({path,method:opt?.method||"GET"});
 if(path==="/api/v1/sessions/"+id+"/inputs")return h.input;
 if(path==="/api/v1/sessions/"+id+"/longrun/status")
  return {enabled:true,active:false,result_ready:false,progress:{status:"NOT_STARTED"}};
 const suffix="?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+f.sha;
 if(path==="/api/v1/season-gear"+suffix)return gear;
 if(path==="/api/v1/season-option-catalog"+suffix)return {
  schema:"v196_current_season_ui_catalog_v1",
  status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",season_build:f.build,
  source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:f.sha};
 throw Error("UNEXPECTED_API "+path);
};
await restore(id);
assert.equal(calls.length,4);
assert(calls.every(x=>x.method==="GET"));
assert(calls.some(x=>x.path.startsWith("/api/v1/season-gear?")));
assert(calls.some(x=>x.path.startsWith("/api/v1/season-option-catalog?")));
assert.equal(state.session,id);
assert.equal(state.seasonGear,gear);
assert.equal(state.seasonGearTargetIlevel,334);
""")

    def test_v695_inline_equipment_only_and_full_width_result(self):
        page=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        css=self.client.get("/assets/styles.css").text
        self.assertIn('<div hidden class="gear-special-details" aria-hidden="true">',page)
        self.assertIn('id="special-rows"',page)
        self.assertNotIn('<summary>부위별 상세 설정</summary>',page)
        self.assertIn('const limit=isSpecial?8:2;',js)
        self.assertIn('seasonChoice("trinket",field(id))).length)+"/2 현재 시즌 선택"',js)
        self.assertIn('id="equipment-selected-specials"',page)
        self.assertIn('renderSelectedSpecialControls(selectedRows);',js)
        self.assertIn('row.querySelector(".gear-clear").click()',js)
        self.assertIn('.result-workspace .stat-bars{width:100%;max-width:none;min-width:0}',css)
        self.assertIn('.alt-stat-summary{color:#D7D0C5;font-size:13px;',css)
        self.assertIn('.alt-metric strong{font-size:13px;',css)

    def test_special_effect_gear_has_eight_dynamic_rows_not_two(self):
        js=self.client.get("/assets/app.js").text
        self.assertIn('const limit=isSpecial?8:2;',js)
        self.assertIn('add.textContent="+ 특수효과 장비 추가"',js)
        self.assertIn('if(isSpecial&&i>=2)row.hidden=true',js)
        self.assertIn('if(result.length>(isCraft?2:8))',js)
        self.assertIn('for (let i=0;i<limit;i++)',js)

    def test_v459_old_session_result_cannot_recertify_edited_budget(self):
        """Run actual JS render/edit behavior with fake DOM; no Native."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),vm=require("vm"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const take=(start,end)=>{
  const a=raw.indexOf(start),b=raw.indexOf(end,a+start.length);
  assert(a>=0&&b>a,start+" missing");return raw.slice(a,b);
};
const update=take("function updateBudgetPreview() {","/* v359:");
const result=take("function renderResult(payload) {","async function readSession(id)");
const mark=take("function markSession(id) {","function buttonState(");
const events=take("  const resultBoundInputIds=new Set([",
                  '  $("optimizer-oil-enabled").addEventListener');
const nodes={};
function n(){
  return {value:"",checked:false,hidden:false,style:{},textContent:"",
    listeners:{},append(){},appendChild(){},replaceChildren(){},
    querySelector(){return n();},
    addEventListener(name,fn){(this.listeners[name]??=[]).push(fn);}};
}
const $=id=>(nodes[id]??=(n()));
const stats=["crit_rating","haste_rating","mastery_rating","versatility_rating"];
const vec=Object.fromEntries(stats.map(k=>[k,750]));
const pct=Object.fromEntries(stats.map(k=>[k,25]));
const state={session:"0123456789abcdef0123",budgetPreviewDirty:false};
const context={state,$,field:id=>$(id).value,
  number:value=>String(value),document:{createElement:n,createTextNode:s=>({textContent:s})},
  statOrder:stats.map(k=>[k,k,"#abc"]),setNotice(){},
  switchView(){},refreshResultNavigation(){},
  refreshExactEnchantAvailability(){},localStorage:{setItem(){}},
  performSeasonBuildRecovery(){},
  Error,Number,Object,String,Math,Array,Set};
vm.createContext(context);
vm.runInContext(update+result+mark+"function attachUserEdits(){"+events+"}",context);
const payload={user_result:{
  confidence_level:0.95,global_optimum_proven:false,selected_pair_95_only:false,
  observed_first_choice:{
    observed_dps_mean:123456,simc_sem:100,
    absolute_rating_T:vec,percent_of_final_T:pct},
  final_T:3000,base_B:3000,fixed_O:Object.fromEntries(stats.map(k=>[k,0])),
  confirmation_pair_direction_supported_at_95:false,
  material_near_alternatives:[],observed_unique_candidates:2
}};
context.renderResult(payload);
assert.strictEqual($("budget-preview-total").textContent,"3000 rating · 검증된 세션");
context.attachUserEdits();
const fire=(type,id,insideGear=false)=>{
  for(const fn of $("optimizer-form").listeners[type]||[])
    fn({target:{id,closest:selector=>insideGear&&selector===".gear-row"?{}:null}});
};
fire("input","equipment-search");
assert.strictEqual(state.budgetPreviewDirty,false,"search is not a user scenario");
fire("change","spec");
assert.strictEqual(state.budgetPreviewDirty,true);
assert.strictEqual($("budget-preview-total").textContent,"시즌 구성 검증 후 표시");
context.renderResult(payload);
assert.strictEqual($("budget-preview-total").textContent,
                   "시즌 구성 검증 후 표시","poll must not certify old T");
fire("input","",true);
assert.strictEqual(state.budgetPreviewDirty,true,"crafted gear marks input dirty");
context.markSession("aaaaabbbbbcccccddddd");
assert.strictEqual(state.budgetPreviewDirty,false,"new plan owns fresh input");
context.renderResult(payload);
assert.strictEqual($("budget-preview-total").textContent,"3000 rating · 검증된 세션");
assert(raw.includes("!state.budgetPreviewDirty"));
assert(raw.includes("현재 입력이 변경됨: 이 결과는 이전 세션 기준"));
assert(raw.includes("updateBudgetPreview();\n  drawClassSpecTiles();"));
console.log("V459_STALE_SESSION_BUDGET_PREVIEW_PASS");
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V459_STALE_SESSION_BUDGET_PREVIEW_PASS",result.stdout)

    def test_new_plan_does_not_display_previous_specialization_dps(self):
        """Session change invalidates prior result and polling cooldown."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
state.session="a".repeat(20);
state.nextPassivePollAt=50000;
state.longrunCompleted=true;
state.cancelPending=true;
node("filled-result").hidden=false;
node("empty-result").hidden=true;
markSession("b".repeat(20));
assert.equal(state.session,"b".repeat(20));
assert.equal(state.nextPassivePollAt,0);
assert.equal(state.longrunCompleted,false);
assert.equal(state.cancelPending,false);
assert.equal(node("filled-result").hidden,true);
assert.equal(node("empty-result").hidden,false);
assert.equal(storage.get("simc_secondary_session_id"),state.session);
const shown=[];
readSession=async id=>({progress:{session_id:id},result:null});
renderProgress=data=>shown.push(data.session_id);
renderResult=()=>{throw Error("NO_OLD_RESULT_RENDER");};
await pollOnce();
assert.equal(shown.length,1);
assert.equal(shown[0],state.session);

""")

    def test_m3_blocked_or_interrupted_resume_retains_but_hides_old_v291_result(self):
        """Real UI JS: prior result cannot masquerade as the failed new run."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const p=raw.indexOf("function longrunSavedResultDisplayable(data) {");
const e=raw.indexOf("function renderResult(payload) {",p);
const a=raw.indexOf("async function readSession(id) {",e);
const b=raw.indexOf("async function pollOnce() {",a);
assert(p>=0&&e>p&&a>e&&b>a);
const nodes={};
const $=id=>(nodes[id]??={hidden:false,textContent:"",style:{}});
const state={longrunEnabled:false,longrunCompleted:false,
  longrunResultReady:false,busy:false,token:"test",session:"abc"};
const calls=[];
let response;
const api=async url=>{
 calls.push(url);
 if(url.endsWith("/longrun/status"))return response;
 if(url.endsWith("/longrun/result"))return {user_result:{final_T:3000}};
 throw Error("UNEXPECTED_GET_"+url);
};
const app=Function("state","$","api","showEnvironmentBuild","buttonState","number",
 raw.slice(p,e)+raw.slice(a,b)+"return {renderProgress,readSession};")(
 state,$,api,()=>{},()=>{},v=>String(v));
(async()=>{
 const base={enabled:true,active:false,result_ready:true,
  progress:{status:"PARTIAL_OR_BLOCKED",completed_jobs:7,
            planned_jobs:64,progress_percent:10.94,
            worker:{status:"BLOCKED_OR_PARTIAL",reason:"EXACT_NATIVE_ERROR"}}};
 response=base;
 assert.strictEqual((await app.readSession("abc")).result,null);
 assert.deepStrictEqual(calls,["/api/v1/sessions/abc/longrun/status"],
   "BLOCKED_NO_OLD_RESULT_GET");
 $("filled-result").hidden=false;
 app.renderProgress(base);
 assert.strictEqual($("filled-result").hidden,true);
 assert.strictEqual($("empty-result").hidden,false);
 assert.strictEqual($("run-label").textContent,"실행 차단");
 assert($("stage-text").textContent.includes("이전 관측 파일은 보존"));
 response={...base,progress:{...base.progress,
   worker:{status:"RUNNING"}}};
 assert.strictEqual((await app.readSession("abc")).result,null,
   "INTERRUPTED_OLD_RESULT_NOT_CURRENT");
 app.renderProgress(response);
 assert.strictEqual($("filled-result").hidden,true);
 assert($("stage-text").textContent.includes("재개할 수 있습니다"));
 response={...base,active:true,progress:{...base.progress,
   worker:{status:"RUNNING"}}};
 assert.strictEqual((await app.readSession("abc")).result,null,
   "ACTIVE_OLD_RESULT_NOT_CURRENT");
 response={...base,progress:{...base.progress,
   status:"PAUSED_INVOCATION_NATIVE_BUDGET",
   worker:{status:"PAUSED_INVOCATION_NATIVE_BUDGET"}}};
 assert.strictEqual((await app.readSession("abc")).result.user_result.final_T,3000,
   "SUCCESSFUL_PAUSE_KEEPS_SAVED_OBSERVATIONS_READABLE");
 app.renderProgress(response);
 assert.strictEqual($("run-label").textContent,"회차 중단 · 재개 가능");
 assert.strictEqual(calls.filter(x=>x.endsWith("/longrun/result")).length,1);
 // A real saved report may have summary=null before the first observation.
 // Status must remain readable, no result GET, no fake result or completion.
 for(const status of ["PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
                      "PAUSED_CACHE_ONLY","PAUSED_INVOCATION_NATIVE_BUDGET"]){
   calls.length=0;
   response={...base,result_file_saved:true,result_ready:false,
     progress:{status,completed_jobs:0,planned_jobs:64,progress_percent:0,
               worker:{status}}};
   assert.strictEqual((await app.readSession("abc")).result,null);
   assert.deepStrictEqual(calls,["/api/v1/sessions/abc/longrun/status"]);
   $("filled-result").hidden=false;
   app.renderProgress(response);
   assert.strictEqual($("filled-result").hidden,true);
   assert.strictEqual($("empty-result").hidden,false);
   assert($("stage-text").textContent.includes("아직 완료한 후보가 없습니다."));
   assert($("run-label").textContent.includes("재개 가능"));
   assert.strictEqual(state.longrunResultReady,false);
   assert.strictEqual(state.longrunCompleted,false);
 }
 response={...response,result_ready:true,
   progress:{...response.progress,completed_jobs:1,progress_percent:1.56}};
 assert.strictEqual((await app.readSession("abc")).result.user_result.final_T,3000);
 app.renderProgress(response);
 assert(!$("stage-text").textContent.includes("아직 완료한 후보가 없습니다."));
 assert.strictEqual(state.longrunResultReady,true);

 for(const [category,expected] of [
   ["NATIVE_EXIT","stderr.txt"],["UNVERIFIED_ATTEMPT","자동 반복하지 않습니다"],
   ["CACHE_INTEGRITY","불일치 근거"],["SESSION_IDENTITY","무조건 시즌 환경"],
   ["NATIVE_OUTPUT","JSON2"],["NATIVE_TIMEOUT","시간 제한"],
   ["WORKER_LAUNCH","Python"],["UNKNOWN","최초 원인"]]){
   app.renderProgress({...base,failure_diagnostic:{category,stage:"NATIVE_OR_REPLAY",code:"EXACT_CODE"}});
   assert($("stage-text").textContent.includes(expected));
   assert($("stage-text").textContent.includes("EXACT_NATIVE_ERROR"));
   assert($("stage-text").textContent.includes("V293_WORKER.log"));
   assert($("filled-result").hidden);
   assert.strictEqual(state.longrunCompleted,false);
 }
 app.renderProgress({...base,progress:{...base.progress,error:"OLD_NATIVE_ERROR",
   worker:{status:"BLOCKED_OR_PARTIAL"}},failure_diagnostic:{category:"UNKNOWN",stage:null,code:null}});
 assert(!$("stage-text").textContent.includes("OLD_NATIVE_ERROR"));
 assert($("stage-text").textContent.includes("최초 원인"));
 console.log("M3_STALE_BLOCKED_RESUME_RESULT_HIDDEN_WITH_NO_NATIVE_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("M3_STALE_BLOCKED_RESUME_RESULT_HIDDEN_WITH_NO_NATIVE_PASS",
                      result.stdout)

    def test_v944_cancel_acknowledgement_and_terminal_race(self):
        """Production cancellation/refresh path, mocked HTTP and DOM, no worker."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
function cut(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i+a.length);
  assert(i>=0&&j>i,a);return raw.slice(i,j);}
const code=cut("function longrunSavedResultDisplayable(data) {","function renderResult(payload) {")
 +cut("async function requestSessionCancel() {","function registerHandlers() {")
 +cut("function buttonState(active=false,ready=false) {","async function withBusy(");
const nodes={};
const $=id=>nodes[id]??={value:"",textContent:"",style:{},hidden:false};
const field=id=>$(id).value;
const state={session:"a".repeat(20),running:true,longrunEnabled:true,
  token:"token",busy:false,cancelPending:false};
const requests=[],notices=[];
let failure=null,pollFailure=null,observation=null,polls=0;
const params={state,$,field,number:String,showEnvironmentBuild:()=>{},
  optimizerNeedsSeasonPreparation:()=>false,validTargetIlevel:()=>true,
  selectedOilInputIssue:()=>null,hasRequiredSelections:()=>true,
  api:async(url,options)=>{requests.push([url,options]);if(failure)throw Error(failure);},
  setNotice:v=>notices.push(v),
  pollOnce:async()=>{polls++;if(pollFailure)throw Error(pollFailure);
    if(observation)app.renderProgress(observation);}};
const app=Function(...Object.keys(params),code+
  "\nreturn {requestSessionCancel,renderProgress,buttonState};")(...Object.values(params));
const report=(active,cancel_requested,worker,ready=false,enabled=true)=>({
  enabled,active,cancel_requested,result_ready:ready,
  progress:{worker:{status:worker},completed_jobs:ready?64:1,planned_jobs:64}
});
(async()=>{
  app.renderProgress(report(true,false,"RUNNING"));
  assert.equal($("cancel-btn").disabled,false);
  assert.equal($("run-label").textContent,"진행 중");
  observation=report(true,true,"RUNNING");
  await app.requestSessionCancel();
  assert.equal(requests.length,1);
  assert(requests[0][0].endsWith("/longrun/cancel"));
  assert.equal(state.cancelPending,true);
  assert.equal($("run-label").textContent,"중단 요청됨");
  assert.equal($("cancel-btn").disabled,true);
  assert.equal($("longrun-cancel-btn").disabled,true);
  assert.equal($("resume-btn").disabled,true);
  await app.requestSessionCancel();
  assert.equal(requests.length,1,"acknowledged stop cannot send duplicate POST");
  app.renderProgress(report(false,true,"PAUSED_USER_CANCEL"));
  assert.equal(state.cancelPending,false);
  assert.equal($("cancel-btn").disabled,true);
  assert.equal($("resume-btn").disabled,false);
  assert.equal($("run-label").textContent,"취소됨 · 재개 가능");

  app.renderProgress(report(true,true,"RUNNING"));
  assert.equal(state.cancelPending,true,"refresh uses server cancel flag");
  app.renderProgress(report(true,false,"RUNNING"));
  failure="LONGRUN_NOT_RUNNING";observation=report(false,false,"BUDGET_EXHAUSTED",true);
  await app.requestSessionCancel();
  assert.equal(requests.length,2);
  assert.equal(state.cancelPending,false);
  assert.equal($("run-label").textContent,"탐색 상한 완료 · 결과 저장");
  assert(notices.at(-1).includes("이미 종료"));
  app.renderProgress(report(false,false,"BUDGET_EXHAUSTED"));
  assert($("stage-text").textContent.includes("결과 확인 필요"));
  assert($("run-label").textContent.includes("결과 확인 필요"));
  app.renderProgress(report(false,false,"PARTIAL_OR_BLOCKED"));
  assert.equal($("run-label").textContent,"실행 차단");

  failure=null;observation=null;pollFailure="HTTP_503";
  app.renderProgress(report(true,false,"RUNNING",false,false));
  await assert.rejects(app.requestSessionCancel(),/HTTP_503/);
  assert(requests.at(-1)[0].endsWith("/cancel"));
  assert.equal(state.cancelPending,true,"POST ack survives failed status read");
  app.buttonState(true,false);
  assert.equal($("cancel-btn").disabled,true);
  const count=requests.length;
  await app.requestSessionCancel();
  assert.equal(requests.length,count);
  assert.equal(polls,3);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
            cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_v900_known_selection_blocker_reaches_user_before_consent(self):
        """Real UI guard, diagnostic and start handler; no server or Native."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
function cut(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i+1);assert(i>=0&&j>i,a);return raw.slice(i,j);}
const nodes={},$=id=>nodes[id]??={value:'source_default',checkValidity:()=>true,reportValidity:()=>true,focus:()=>{},hidden:true,textContent:''};
const field=id=>$(id).value;
const approved={schema:'v113_current_season_optional_consumables_v1',source_default_simc_token:'disabled',food:['source_default','approved_food'],potion:['source_default','approved_potion'],augmentation:['source_default'],diamond_id:[0],omnium_talents:['source_default']};
const state={options:{current_season_product_choices:approved}};$('diamond').value='0';
const guard=Function('state','field',cut('  const approvedOptional=state.options?.current_season_product_choices;','  const controls={'));
const explain=Function('slotNames',cut('function describeUserBlocker(err,context) {','function clearUserBlocker()')+'return describeUserBlocker;')({feet:'발',off_hand:'보조무기'});
for(const [name,label] of [['food','음식'],['potion','물약'],['augmentation','증강 룬']]){
 $(name).value='unapproved';let error;try{guard(state,field);}catch(e){error=e;}assert(error);const result=explain(error,'optimizer');assert(result.message.includes('차단 단계: '+label));assert(result.technical.includes('USER_OPTIONAL_'+name.toUpperCase()+'_UNVERIFIED'));$(name).value='source_default';
}
const gem=Object.assign(Error('fixture'),{localInputCode:'USER_OPTIONAL_GEM_MODULE_UNVERIFIED'});assert(explain(gem,'optimizer').message.includes('특수보석·시즌 모듈'));
const armor=Object.assign(Error('UNVERIFIED_ENCHANT_SELECTION_BLOCKED'),{localInputSlot:'feet'});assert(explain(armor,'optimizer').message.includes('영구 마부 · 발'));
const rune=Object.assign(Error('fixture'),{localInputCode:'USER_RUNEFORGE_SELECTION_UNVERIFIED',localInputSlot:'off_hand'});assert(explain(rune,'optimizer').message.includes('룬벼리기 · 보조무기'));
const unknown=Object.assign(Error('private path fixture'),{localInputCode:'untrusted secret',localInputSlot:'untrusted secret'});assert(!JSON.stringify(explain(unknown,'optimizer')).includes('secret'));assert(explain(unknown,'optimizer').technical==='기술 코드 미관측');
let click,prepared=false,confirm=true,confirms=0,validations=0,posts=[],marked=[],failure=null;
$('start-btn').addEventListener=(name,fn)=>{assert(name==='click');click=fn;};
const withBusy=async fn=>{failure=null;try{await fn();}catch(e){failure=e;}};
const buildRequest=()=>{validations++;guard(state,field);return {controls:{consumable_choices:{food:field('food')}},installed_manifest_sha256:'b'.repeat(64)};};
const api=async(path,init)=>{posts.push([path,init]);return {session_id:'a'.repeat(20)}};
Function('$','state','withBusy','manualFinalTOrNull','switchView','prepareSeasonBeforeOptimizerStart','buildRequest','field','window','api','markSession','setNotice','pollOnce',cut('  $("start-btn").addEventListener("click"','  $("resume-btn").addEventListener("click"'))($,state,withBusy,()=>null,()=>{},async()=>prepared,buildRequest,field,{confirm(){confirms++;return confirm;}},api,id=>marked.push(id),()=>{},async()=>{});
(async()=>{
 $('food').value='unapproved';await click();assert(failure);assert(explain(failure,'optimizer').technical==='USER_OPTIONAL_FOOD_UNVERIFIED');assert.strictEqual(confirms,0);assert.strictEqual(posts.length,0);assert.strictEqual(validations,1);
 prepared=true;await click();assert.strictEqual(validations,1);assert.strictEqual(confirms,0);prepared=false;
 $('food').value='approved_food';confirm=false;await click();assert.strictEqual(confirms,1);assert.strictEqual(posts.length,0);assert.strictEqual(validations,2);
 confirm=true;await click();assert.strictEqual(confirms,2);assert.strictEqual(validations,3);assert.strictEqual(posts.length,1);assert.strictEqual(posts[0][0],'/api/v1/longrun/start');assert.strictEqual(posts[0][1].payload.controls.consumable_choices.food,'approved_food');assert.strictEqual(posts[0][1].payload.max_native_calls,64);assert.strictEqual(posts[0][1].payload.continuous,true);assert.deepStrictEqual(marked,['a'.repeat(20)]);
 console.log('V900_TYPED_LOCAL_SELECTION_BLOCKER_AND_PRECONFIRM_PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V900_TYPED_LOCAL_SELECTION_BLOCKER_AND_PRECONFIRM_PASS",result.stdout)

    def test_v899_ready_scope_uses_exact_selected_fjo_variant(self):
        """Actual browser preparation dispatch, synthetic verified receipts; no HTTP/Native."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
function cut(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i+1);assert(i>=0&&j>i,a);return raw.slice(i,j)+'\n';}
const build='12.1.5.70961',A='a'.repeat(64),B='b'.repeat(64),C='c'.repeat(64),D='d'.repeat(64),E='e'.repeat(64),F='f'.repeat(64);
const nodes={},$=id=>nodes[id]??={value:'',checked:false,disabled:false,textContent:''};
const field=id=>String($(id).value).trim(),valueInt=id=>Number(field(id));
const set=(id,v)=>$(id).value=String(v);
const calls=[];const state={verifiedInstalledBuildFromThisPage:build,verifiedBaseFlaskInstalls:[],token:'fixture',seasonGearTargetIlevel:334};
const variant=(sha,flask,oils={},extra={})=>({installed_manifest_sha256:sha,flask_item_id:flask,special_gem_id:null,socket_total:4,selected_oil_item_ids_by_hand:oils,reference_G_track:'general',...extra});
const a=variant(A,101),b=variant(B,102),c=variant(C,101,{main_hand:201}),d=variant(D,101,{}, {socket_total:5,special_gem_id:301,socket_profile_spec:'hunter/survival'}),e=variant(E,101,{}, {reference_G_track:'fury_dual_2h'}),f=variant(F,101,{main_hand:201,off_hand:201},{reference_G_track:'fury_dual_2h'});
const bind=(sha)=>{state.seasonGear={status:'CURRENT_SEASON_CANDIDATE_SELECTION_ONLY',source_scope:'VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES',season_build:build,installed_manifest_sha256:sha,reference_G_track:state.oilCatalog.verified_gem_installs.find(v=>v.installed_manifest_sha256===sha)?.reference_G_track||'general',weapon_forms:{'hunter/survival':'two_hand','warrior/fury':'dual_two_hand'}};state.seasonGearTargetIlevel=334;};
function reset(){for(const n of Object.values(nodes)){n.value='';n.checked=false;}
 set('ilevel',334);set('season-game-build',build);set('spec','hunter/survival');set('season-target-socket-count',4);state.verifiedBaseFlaskInstalls=[{flask_item_id:101,reference_G_track:'general'},{flask_item_id:102,reference_G_track:'general'}];state.oilCatalog={schema:'v113_verified_installed_oil_loadouts_v1',game_build:build,target_ilevel:334,verified_gem_installs:[a,b,c,d,e,f]};state.oilLoadouts=[c,f];bind(A);calls.length=0;app.setOil(false);}
const code=[cut('function validTargetIlevel() {','function hasRequiredSelections'),cut('function oilNeedsOffhand() {','function syncOilUseToggle()'),cut('function installedConsumableScopeMatches(data) {','function renderInstalledFlaskChoices'),cut('function matchingInstalledGemVariants(','function renderVerifiedGemChoices'),cut('async function reuseVerifiedGemVariant(','async function chooseVerifiedGem'),cut('function verifiedInstalledGearScopeMatchesRun(','function verifiedExistingBudgetScopeMatchesRun'),cut('function explicitOilPreparationRequested()','function buildRequest()')].join('\n');
const app=Function('state','$','field','valueInt','calls','bind','assert',
 'let oilUseIntent=false;const setNotice=()=>{},switchView=()=>{};async function bindExactInstalledGearVariant({sha,build,level,stillMatches}){assert(stillMatches());calls.push(["read-only-bind",sha]);bind(sha);return true;} async function buildSeasonEnvironment(selected){calls.push(["Build",selected,field("season-selected-flask-id")]);return null;} async function prepareSelectedExistingEnvironment(){calls.push(["exact-budget",field("season-verified-budget")]);bind(field("season-verified-budget"));return true;}'+code+'return {setOil:v=>oilUseIntent=v,optimizerNeedsSeasonPreparation,prepareSeasonBeforeOptimizerStart,matchingInstalledGemVariants};')(state,$,field,valueInt,calls,bind,assert);
(async()=>{
 const needs=app.optimizerNeedsSeasonPreparation,prepare=app.prepareSeasonBeforeOptimizerStart;
 reset();assert(!needs(),'DEFAULT_READY');assert.strictEqual(await prepare(),false);assert.deepStrictEqual(calls,[]);
 set('season-selected-flask-id',102);assert(needs(),'EXPLICIT_F_SHA_MISMATCH');assert.strictEqual(await prepare(),true);assert.deepStrictEqual(calls,[['read-only-bind',B]]);assert(!needs());assert.strictEqual(await prepare(),false);assert.strictEqual(calls.length,1);
 reset();set('season-selected-flask-id',999);assert(needs());assert.strictEqual(await prepare(),true);assert.deepStrictEqual(calls,[['Build',true,'999']],'F_ONLY_BUILD_MUST_NOT_DROP_F');
 reset();set('season-selected-flask-id',102);state.seasonGearTargetIlevel=null;assert(needs());assert.strictEqual(await prepare(),true);assert.deepStrictEqual(calls,[['read-only-bind',B]],'F_ONLY_MISSING_GEAR_REUSE');
 reset();set('season-selected-flask-id',102);state.oilCatalog.verified_gem_installs.push(variant('1'.repeat(64),102));await assert.rejects(prepare,/여러 개/);assert.deepStrictEqual(calls,[],'AMBIGUITY_NO_BUILD');
 reset();state.oilCatalog.verified_gem_installs.push(variant('1'.repeat(64),101));assert(needs(),'ACTIVE_SHA_CANNOT_BYPASS_CONFLICT');await assert.rejects(prepare,/여러 개/);assert.deepStrictEqual(calls,[]);
 reset();set('season-selected-flask-id',101);state.oilCatalog.conflicting_flask_item_ids=[101];assert(needs(),'ACTIVE_PHYSICAL_F_CONFLICT');await assert.rejects(prepare,/서로 다릅니다/);assert.deepStrictEqual(calls,[]);
 reset();state.oilCatalog.verified_gem_installs=[{...a,automatic_reuse_group:A},variant('1'.repeat(64),101,{}, {automatic_reuse_group:A})];assert(!needs(),'PROVEN_DUPLICATE_ACTIVE_READY');
 reset();set('season-selected-flask-id',102);set('season-verified-budget',B);assert(needs());await prepare();assert.deepStrictEqual(calls,[['exact-budget',B]]);assert(!needs());
 reset();app.setOil(true);$('oil_main').checked=true;set('optimizer-oil-main-id',201);assert(needs(),'EXPLICIT_O_SHA_MISMATCH');await prepare();assert.deepStrictEqual(calls,[['read-only-bind',C]]);assert(!needs());
 set('season-oil-main-id',999);assert(needs(),'ADVANCED_O_CONFLICT_NOT_READY');assert.deepStrictEqual(app.matchingInstalledGemVariants({allowPendingOil:true}),[]);
 reset();bind(C);assert(needs(),'O_OFF_FROM_POSITIVE_SHA');await prepare();assert.deepStrictEqual(calls,[['read-only-bind',A]]);assert(!needs());
 reset();app.setOil(true);assert(!needs(),'DEFAULT_O_PENDING_NO_FORCED_BUILD');
 reset();set('season-target-socket-count',5);set('season-existing-special-gem-id',301);assert(needs());await prepare();assert.deepStrictEqual(calls,[['read-only-bind',D]]);assert(!needs());set('season-target-socket-count',4);set('season-existing-special-gem-id','');assert(needs());await prepare();assert.deepStrictEqual(calls,[['read-only-bind',D],['read-only-bind',A]]);assert(!needs());
 reset();set('spec','warrior/fury');$('manual-t-mode').checked=true;bind(E);set('season-selected-flask-id',101);assert(!needs(),'MANUAL_FURY_ACTIVE_TRACK_MUST_REMAIN_READY');assert.strictEqual(await prepare(),false);assert.deepStrictEqual(calls,[]);
 reset();set('ilevel','');assert(needs(),'INVALID_ILEVEL');
 reset();set('season-selected-flask-id',102);state.oilCatalog.target_ilevel=333;assert(needs(),'STALE_CATALOG_NOT_READY');
 console.log('V899_READY_SCOPE_PREPARE_ROUTING_PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V899_READY_SCOPE_PREPARE_ROUTING_PASS",result.stdout)

    def test_v898_enchant_rune_selection_rebind_and_history(self):
        """Actual catalogue renderer, physical-slot/rune guards and history restoration."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
function part(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i+1);assert(i>=0&&j>i,a);return raw.slice(i,j);}
function exercise(raw,document,$,assert){
 function part(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i+1);assert(i>=0&&j>i,a);return raw.slice(i,j);}
 const spec='deathknight/frost';
 const state={dkRuneIds:new Set(),exactUserEnchantIds:new Set(),installedE0Ids:new Set(),seasonGear:{weapon_forms:{[spec]:'dual_one_hand'}}};
 $('spec').appendChild(Object.assign(document.createElement('option'),{value:spec,textContent:spec}));$('spec').value=spec;
 const field=id=>$(id).value.trim();
 const option=(value,label)=>Object.assign(document.createElement('option'),{value:String(value),textContent:label});
 let exactScope=false;
 const guard=part('  if(source.class==="deathknight") {','  if(!Number.isInteger(controls.ilevel)');
 const history=part('  const restoredId=u.selected_season_enchants?.finger1;','  // Historical execution identity belongs');
 const runeHistory=part('  // Saved historical choices remain legible','  const choices=u.consumable_choices||{};');
 const app=Function('state','$','document','field','option','exactUserEnchantInputsMatch',part('function runeCompatibility() {','function craftSlot(')+part('function refreshExactEnchantAvailability() {','// The installed season is the only optional-consumable option owner.')+part('function '+(raw.includes('function restoreCatalogueSelection(')?'restoreCatalogueSelection(node,prior)':'renderSeasonOptionCatalog(catalog)'),'function installOptions(options)')+'\nfunction collect(){const source={class:"deathknight"},spec=field("spec"),controls={};'+guard+'\nreturn controls;}\nfunction restore(u){'+history+'}\nfunction restoreRunes(u){'+runeHistory+'}\nreturn {renderSeasonOptionCatalog,collect,restore,restoreRunes,runeCompatibility,refreshExactEnchantAvailability};')(state,$,document,field,option,()=>exactScope);
 const E={crit_rating:0,haste_rating:30,mastery_rating:0,versatility_rating:0};
 const row=(enchant_id,slot)=>({enchant_id,slot,simc_token:'enchant_test__fixture_'+enchant_id,verified_fixed_E:E,chmv_budget_receipt_sha256:'f'.repeat(64),highest_verified_quality_rank:3});
 const ring=row(89999,'finger1/finger2'),boots=row(91234,'feet'),chest=row(91235,'chest'),weapon=row(91236,'WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED');
 const rune=(enchant_id,weapon_hands)=>({enchant_id,class:'deathknight',display_name:'Rune '+enchant_id,weapon_hands});
 const catalog=(sha,items,runes)=>({schema:'v196_current_season_ui_catalog_v1',status:'FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY',source_scope:'VERIFIED_INSTALLED_V212_OPTION_CATALOG',installed_manifest_sha256:sha,enchant_candidates:{items:[]},verified_installed_enchant_registrations:{status:'INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING',runtime_selectable:false,new_approval_granted:false,installed_manifest_sha256:sha,items,installed_E0_final_finger_candidates:items.filter(i=>i.slot==='finger1/finger2')},verified_weapon_enhancements:{dk_runeforges:{status:'PINNED_DK_RUNES_INSTALLED',items:runes}}});
 const A=catalog('a'.repeat(64),[ring,boots,chest,weapon],[rune(3370,['main_hand']),rune(3371,['off_hand'])]);
 const B=catalog('b'.repeat(64),[ring,boots,chest,weapon],[rune(3370,['main_hand']),rune(3371,['off_hand'])]);
 const R=app.renderSeasonOptionCatalog;
 const choose=(id,v)=>{$(id).value=v;assert.strictEqual($(id).value,v);};
 const values={'season_enchant_finger1':'89999','season_enchant_finger2':'89999','env-enchant-boots':'feet:91234','env-enchant-chest':'chest:91235','dk_rune_main':'3370','dk_rune_off':'3371'};
 R(A);for(const [id,v] of Object.entries(values))choose(id,v);assert.deepStrictEqual(app.collect(),{runeforge_by_hand:{main_hand:3370,off_hand:3371},enchant_choices:{finger1:89999,finger2:89999,chest:91235,feet:91234}});
 R(null);for(const [id,v] of Object.entries(values)){assert.strictEqual($(id).value,v,'LOST_INTENT_'+id);assert($(id).selectedOptions[0].disabled);assert(!$(id).disabled);}
 assert(!state.installedE0Ids.size&&!state.installedOtherE0Choices.size&&!state.dkRuneIds.size);assert.throws(app.collect,/룬만/);
 const label=$('env-enchant-boots').selectedOptions[0].textContent;R(null);assert.strictEqual($('env-enchant-boots').selectedOptions[0].textContent,label);assert.strictEqual(Array.from($('env-enchant-boots').options).filter(o=>o.value==='feet:91234').length,1);
 R(B);assert.deepStrictEqual(app.collect(),{runeforge_by_hand:{main_hand:3370,off_hand:3371},enchant_choices:{finger1:89999,finger2:89999,chest:91235,feet:91234}});
 // Wrong hand remains selected but cannot be submitted even though ID is in the union.
 R(catalog('c'.repeat(64),[ring,boots,chest],[rune(3370,['main_hand']),rune(3371,['main_hand'])]));assert.strictEqual($('dk_rune_off').value,'3371');assert(state.dkRuneIds.has(3371));assert.throws(app.collect,/룬만/);choose('dk_rune_off','');assert(app.collect().runeforge_by_hand.main_hand===3370);
 R(B);choose('dk_rune_off','3371');state.seasonGear=null;R(null);app.runeCompatibility();assert.strictEqual($('dk_rune_off').value,'3371');R(B);assert.throws(app.collect,/룬만/);state.seasonGear={weapon_forms:{[spec]:'dual_one_hand'}};R(B);assert.strictEqual(app.collect().runeforge_by_hand.off_hand,3371);
 // Known incompatible form follows existing reset policy.
 state.seasonGear.weapon_forms[spec]='two_hand';R(B);assert.strictEqual($('dk_rune_off').value,'');assert($('dk_rune_off').disabled);
 choose('dk_rune_main','');R(null);assert.throws(app.collect,/UNVERIFIED_ENCHANT/);for(const id of Object.keys(values).filter(x=>!x.startsWith('dk_')))choose(id,'');assert.deepStrictEqual(app.collect(),{});
 // Hidden mirror cannot create a second slot. Legacy-only intent migrates to actual visible slot.
 R(A);choose('season_enchant_other','feet:91234');R(null);assert.strictEqual($('env-enchant-boots').value,'feet:91234');assert.strictEqual($('season_enchant_other').value,'');assert.throws(app.collect,/UNVERIFIED_ENCHANT/);R(B);assert.strictEqual($('season_enchant_other').value,'feet:91234');assert.deepStrictEqual(app.collect().enchant_choices,{feet:91234});choose('env-enchant-chest','chest:91235');R(B);assert.strictEqual($('season_enchant_other').value,'');assert.deepStrictEqual(app.collect().enchant_choices,{chest:91235,feet:91234});
 // History restoration: unknown arbitrary ring and one ordinary slot stay visible, not hidden or approved.
 R(null);app.restore({selected_season_enchants:{finger1:123456,feet:654321}});assert.strictEqual($('season_enchant_finger1').value,'123456');assert.strictEqual($('env-enchant-boots').value,'feet:654321');assert.strictEqual($('season_enchant_other').value,'');assert($('env-enchant-boots').selectedOptions[0].disabled);assert(!$('env-enchant-boots').disabled);assert.throws(app.collect,/UNVERIFIED_ENCHANT/);app.restore({selected_season_enchants:{finger2:123457,chest:654322}});assert.strictEqual($('env-enchant-boots').value,'');assert(!Array.from($('env-enchant-boots').options).some(o=>o.dataset.historic));assert.strictEqual($('env-enchant-chest').value,'chest:654322');assert.strictEqual($('season_enchant_finger1').value,'');
 app.restore({selected_season_enchants:{}});assert.deepStrictEqual(app.collect(),{});
 // Exact legacy scope no longer clears intent when input changes; existing build guard still rejects.
 R(null);const exact=$('season_enchant_finger1');exact.appendChild(option('7967','exact'));state.exactUserEnchantIds.add(7967);choose('season_enchant_finger1','7967');exactScope=true;app.refreshExactEnchantAvailability();assert.deepStrictEqual(app.collect().enchant_choices,{finger1:7967});exactScope=false;app.refreshExactEnchantAvailability();assert.strictEqual(exact.value,'7967');assert(exact.selectedOptions[0].disabled);assert(!exact.disabled);assert.throws(app.collect,/UNVERIFIED_ENCHANT/);choose('season_enchant_finger1','');assert.deepStrictEqual(app.collect(),{});
 return 'V898_SELECTION_REBIND_PASS';
}
function mock(){const nodes={};function element(tag){return {tag,dataset:{},disabled:false,children:[],options:[],textContent:'',value:'',get selectedOptions(){return this.options.filter(o=>o.value===this.value)},replaceChildren(...items){this.children=[];this.options=[];this.value='';for(const x of items)this.appendChild(x)},appendChild(x){this.children.push(x);if(x.tag==='option'){this.options.push(x);x.parent=this;if(this.options.length===1)this.value=x.value;}},remove(){if(this.parent){this.parent.options=this.parent.options.filter(x=>x!==this);if(this.parent.value===this.value)this.parent.value=this.parent.options[0]?.value||'';}}};}return {document:{createElement:element},$:id=>nodes[id]??=element('select')};}
const {document,$}=mock();console.log(exercise(raw,document,$,assert));
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V898_SELECTION_REBIND_PASS",result.stdout)

    def test_v897_explicit_optional_intent_survives_catalog_rebind(self):
        """Actual JS source: revocation is not a user decision to disable an effect."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
function slice(a,b){const i=raw.indexOf(a),j=raw.indexOf(b,i);assert(i>=0&&j>i,a);return raw.slice(i,j);}
const schema='v113_current_season_optional_consumables_v1';
const defaults={schema,source_default_simc_token:'disabled',food:['source_default'],potion:['source_default'],augmentation:['source_default'],diamond_id:[0],omnium_talents:['source_default']};
const state={options:{current_season_product_choices:defaults},defaultOptionalChoices:defaults,optionalAuto:{food:false,potion:false}};
const nodes={};
function $(id){return nodes[id]??={options:[],value:'',textContent:'',get selectedOptions(){return this.options.filter(o=>o.value===this.value)},replaceChildren(...opts){this.options=opts;this.value=opts[0]?.value??''},appendChild(o){this.options.push(o);if(this.options.length===1)this.value=o.value;}};}
const document={createElement:()=>({dataset:{},disabled:false})};
$('spec').value='warlock/destruction';$('diamond').value='0';$('omnium').value='source_default';
const guard=slice('  const approvedOptional=state.options?.current_season_product_choices;','  const controls={');
const app=Function('state','$','document',slice('function option(value,label)','// Exact original SELECT')+slice('function populateSelect(id, values, labeler)','function valueInt(id)')+slice('function currentSeasonOptionalUseStatus(name)','function refreshDefaultConsumableSummaries()')+slice('function syncInstalledOptionalConsumables(catalog)','function renderSeasonOptionCatalog(catalog)')+'\nfunction refreshDefaultConsumableSummaries(){applyOptionalAutoDefaults();}\nfunction checkBuildRequest(){'+guard+'}\nreturn {syncInstalledOptionalConsumables,currentSeasonOptionalUseStatus,checkBuildRequest};')(state,$,document);
const food='fixture_food',potion='fixture_potion';
const catalogue=(sha,foods,potions,recommended={})=>({source_scope:'VERIFIED_INSTALLED_V212_OPTION_CATALOG',installed_manifest_sha256:sha,installed_optional_consumable_choices:{...defaults,installed_manifest_sha256:sha,food:['source_default',...foods],potion:['source_default',...potions],items:[...foods.map(t=>({kind:'food',simc_token:t,official_name_ko:'음식 원본'})),...potions.map(t=>({kind:'potion',simc_token:t,official_name_ko:'물약 원본'}))],recommended_tokens_by_spec:{'warlock/destruction':recommended}}});
const a=catalogue('a'.repeat(64),[food],[potion]);const b=catalogue('b'.repeat(64),[food],[potion]);const missing=catalogue('c'.repeat(64),[],[]);
const sync=app.syncInstalledOptionalConsumables;sync(a);$('food').value=food;$('potion').value=potion;app.checkBuildRequest();
sync(null);assert.strictEqual($('food').value,food,'EXPLICIT_FOOD_LOST_DURING_REBIND');assert.strictEqual($('potion').value,potion,'EXPLICIT_POTION_LOST_DURING_REBIND');
for(const n of ['food','potion']){assert($(n).selectedOptions[0].disabled);assert.strictEqual($(n).selectedOptions[0].dataset.historic,'true');assert(!state.options.current_season_product_choices[n].includes($(n).value));assert(app.currentSeasonOptionalUseStatus(n).includes('검증되지 않은 기존'));}
assert.throws(app.checkBuildRequest,/미검증 food/);const label=$('food').selectedOptions[0].textContent;sync(null);assert.equal($('food').selectedOptions[0].textContent,label);assert.equal($('food').options.filter(o=>o.value===food).length,1);
sync(b);assert.equal($('food').value,food);assert.equal($('potion').value,potion);assert(!$('food').selectedOptions[0].disabled);assert(!$('food').selectedOptions[0].dataset.historic);app.checkBuildRequest();
sync(missing);assert.equal($('food').value,food);assert.throws(app.checkBuildRequest,/미검증 food/);$('food').value='source_default';$('potion').value='source_default';sync(b);assert.equal($('food').value,'source_default');assert.equal($('potion').value,'source_default');app.checkBuildRequest();
state.optionalAuto={food:true,potion:true};sync(catalogue('d'.repeat(64),[food],[potion],{food,potion}));assert.equal($('food').value,food);assert.equal($('potion').value,potion);sync(null);assert.equal($('food').value,'source_default');assert.equal($('potion').value,'source_default');assert(!$('food').options.some(o=>o.dataset.historic));sync(catalogue('e'.repeat(64),['new_food'],['new_potion'],{food:'new_food',potion:'new_potion'}));assert.equal($('food').value,'new_food');assert.equal($('potion').value,'new_potion');app.checkBuildRequest();
console.log('V897_EXPLICIT_OPTIONAL_INTENT_REBIND_PASS');
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V897_EXPLICIT_OPTIONAL_INTENT_REBIND_PASS",result.stdout)

    def test_running_resume_never_shows_saved_partial_result_as_current(self):
        """Old completed observation must not display while resumed worker is active."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const seen=[];
api=async path=>{seen.push(path);return {enabled:true,active:true,result_ready:true,
  progress:{worker:{status:"RUNNING"},completed_jobs:5,planned_jobs:64}};};
const saved=await readSession("a".repeat(20));
assert.equal(saved.result,null);
assert.equal(seen.length,1);
assert(seen[0].endsWith("/longrun/status"));
buttonState=()=>{};
node("filled-result").hidden=false;
renderProgress(saved.progress);
assert.equal(node("filled-result").hidden,true);
assert.equal(node("empty-result").hidden,false);

""")

    def test_blocked_worker_is_not_shown_as_idle_waiting(self):
        """Both worker failures and legacy cancellation are semantically distinct from idle."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
buttonState=()=>{};
for(const worker of ["BLOCKED_OR_PARTIAL","PARTIAL_OR_BLOCKED"]){
  renderProgress({enabled:true,active:false,result_ready:true,
    progress:{worker:{status:worker,reason:"EXACT_NATIVE_ERROR"},error:"OLD_ERROR"}});
  assert.match(node("run-label").textContent,/차단/);
  assert.match(node("stage-text").textContent,/EXACT_NATIVE_ERROR/);
  assert.equal(node("filled-result").hidden,true);
  assert.equal(state.longrunCompleted,false);
  assert(!node("stage-text").textContent.includes("OLD_ERROR"));
  renderProgress({enabled:true,active:false,result_ready:true,
    progress:{worker:{status:worker},error:"OLD_ERROR"}});
  assert(!node("stage-text").textContent.includes("OLD_ERROR"),
    "new worker failure without a reason must not inherit a previous failure");
}
renderProgress({enabled:true,active:false,result_ready:false,
  progress:{worker:{status:"CANCELLED_PARTIAL"},completed_jobs:3}});
assert.match(node("run-label").textContent,/재개/);
assert.match(node("stage-text").textContent,/보존/);

""")

    def test_inactive_stale_running_longrun_is_resumable_not_idle(self):
        """OS inactivity overrides stale persisted running or queued state."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
buttonState=()=>{};
for(const status of ["RUNNING","QUEUED"]){
  renderProgress({enabled:true,active:false,result_ready:true,progress:{worker:{status}}});
  assert.match(node("run-label").textContent,/재개/);
  assert.match(node("stage-text").textContent,/재개/);
  assert.equal(node("filled-result").hidden,true);
  assert.equal(state.longrunCompleted,false);
}

""")

    def test_v623_completed_result_stops_repeated_readonly_poll_and_dom_work(self):
        """Actual UI interval logic; never stop if result rendering is missing."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function beginPolling() {");
const b=raw.indexOf("async function loadRecentSessions() {",a);
assert(a>=0 && b>a,"polling JS source not found");
const state={pollTimer:null,pollBusy:false,busy:false,
    session:"a".repeat(20),longrunCompleted:true,
    pollFailures:0,nextPollAt:0};
const filled={hidden:false},$=id=>filled;
let tick=null,reads=0,period=null;
const setInterval=(f,ms)=>{tick=f;period=ms;return 1;};
const clearInterval=()=>{throw Error("UNEXPECTED_INTERVAL_RESET")};
const pollOnce=()=>{reads++;return Promise.resolve();};
const handlePollFailure=e=>{throw e;};
const begin=Function("state","$","setInterval","clearInterval",
    "Date","pollOnce","handlePollFailure",
    raw.slice(a,b)+"return beginPolling;")(
    state,$,setInterval,clearInterval,Date,pollOnce,handlePollFailure);
(async()=>{
  begin();
  assert.strictEqual(period,1400,"active run cadence must not change");
  tick();tick();
  assert.strictEqual(reads,0,
    "full-budget rendered result cannot trigger repeated status/DOM");
  state.longrunCompleted=false;
  tick();await new Promise(resolve=>setImmediate(resolve));
  assert.strictEqual(reads,1,"active or paused session stays observable");
  state.longrunCompleted=true;
  filled.hidden=true;
  tick();await new Promise(resolve=>setImmediate(resolve));
  assert.strictEqual(reads,2,
    "missing rendered result must retry rather than silently stop");
  filled.hidden=false;
  tick();
  assert.strictEqual(reads,2,"completed visible result stops again");
  console.log("V623_FINAL_RESULT_POLL_STOP_ZERO_NATIVE_PASS");
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        r=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],
            capture_output=True,text=True,timeout=15,check=False)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("V623_FINAL_RESULT_POLL_STOP_ZERO_NATIVE_PASS",r.stdout)

    def test_v855_old_passive_poll_cannot_overwrite_same_session_user_action(self):
        """Actual JS, deferred status/response ordering; no Native or server."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
function part(a,b){
  const start=raw.indexOf(a),end=raw.indexOf(b,start);
  assert(start>=0&&end>start);return raw.slice(start,end);
}
const state={session:"a".repeat(20),pollEpoch:0,pollTimer:null,
  pollBusy:false,busy:false,running:false,longrunCompleted:false,
  pollFailures:0,nextPollAt:0,nextPassivePollAt:0};
const nodes={},$=id=>(nodes[id]??={hidden:false});
const pending=[],shown=[],errors=[];
let tick;
const readSession=id=>new Promise((resolve,reject)=>pending.push({id,resolve,reject}));
const app=Function("state","$","readSession","renderProgress","renderResult",
  "setInterval","clearInterval","handlePollFailure","buttonState","setNotice",
  "clearUserBlocker","prepareUserSelectedEnvironment",
  part("async function withBusy(fn) {"," // An explicitly copied diagnosis")+
  part("async function pollOnce() {","function handlePollFailure(err,id) {")+
  part("function beginPolling() {","async function loadRecentSessions() {")+
  "return {withBusy,pollOnce,beginPolling};")(
    state,$,readSession,p=>shown.push(p),r=>shown.push(r),
    f=>{tick=f;return 1;},()=>{},e=>errors.push(e),
    ()=>{},()=>{},()=>{},()=>{});
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
  app.beginPolling();tick();
  assert.strictEqual(pending.length,1);
  const resume=app.withBusy(async()=>{await app.pollOnce();});
  assert.strictEqual(pending.length,2);
  pending[1].resolve({progress:"new running",result:null});
  await resume;
  pending[0].resolve({progress:"old paused",result:"old result"});
  await flush();
  assert.deepStrictEqual(shown,["new running"]);
  assert.strictEqual(state.pollBusy,false);
  tick();
  assert.strictEqual(pending.length,3);
  await app.withBusy(async()=>{state.pollFailures=2;state.nextPollAt=123;});
  pending[2].reject(Error("SESSION_NOT_FOUND"));
  await flush();
  assert.deepStrictEqual(errors,[]);
  assert.strictEqual(state.pollFailures,2);
  assert.strictEqual(state.nextPollAt,123);
  state.nextPollAt=0;
  tick();assert.strictEqual(pending.length,4);
  pending[3].resolve({progress:"current paused",result:"current result"});
  await flush();
  assert.deepStrictEqual(shown,["new running","current paused","current result"]);
  assert.strictEqual(state.pollFailures,0);
  tick();assert.strictEqual(pending.length,5);
  pending[4].reject(Error("REAL_CURRENT_FAILURE"));await flush();
  assert.strictEqual(errors.length,1);
  assert.strictEqual(errors[0].message,"REAL_CURRENT_FAILURE");
  console.log("V855_SAME_SESSION_POLL_EPOCH_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V855_SAME_SESSION_POLL_EPOCH_PASS",result.stdout)

    def test_v861_recent_session_list_shows_saved_conditions_without_defaulting(self):
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function loadRecentSessions() {");
const b=raw.indexOf("// A restored new-season session",a);
assert(a>=0&&b>a);
const base={class:"paladin",spec:"retribution",target_ilevel:334,
  result_saved:true,recorded_status:"PASS",updated_unix:1700000000};
const ids=["a".repeat(20),"b".repeat(20),"c".repeat(20)];
const rows=[
 {...base,session_id:ids[0],requested_final_T:null,combat_targets:1,combat_duration_seconds:300},
 {...base,session_id:ids[1],requested_final_T:3500,combat_targets:5,combat_duration_seconds:180},
 {...base,session_id:ids[2],combat_targets:true,combat_duration_seconds:"300"}
];
const select={value:ids[1],options:[],replaceChildren(...x){this.options=x;this.value=x[0].value;},
 appendChild(x){this.options.push(x)}};
const button={},note={};
const nodes={"recent-session-id":select,"recent-open-btn":button,"recent-session-note":note};
let calls=0;
const get=Function("$","api","option","specLabels","number","refreshResultNavigation",
 raw.slice(a,b)+"\nreturn loadRecentSessions;")(
 id=>nodes[id],async path=>{assert.equal(path,"/api/v1/sessions");calls++;
 return {read_only:true,native_calls_now:0,sessions:rows};},
 (value,text)=>({value,text}),{"paladin/retribution":"징벌 성기사"},x=>String(x),()=>{});
(async()=>{
 await get();
 assert.equal(calls,1);
 const labels=select.options.map(x=>x.text);
 assert(labels[1].includes("자동 총합 · 대상 1명 · 300초"));
 assert(labels[2].includes("수동 총합 3500 · 대상 5명 · 180초"));
 assert(labels[3].includes("총합 입력 미확인"));
 assert(!labels[3].includes("자동 총합")&&!labels[3].includes("300초"));
 assert(labels[2].includes("ID bbbbbb"));
 assert.equal(select.value,ids[1]);assert.equal(button.disabled,false);
 console.log("V861_SAVED_SESSION_CONDITIONS_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V861_SAVED_SESSION_CONDITIONS_PASS",result.stdout)

    def test_v622_recent_session_index_uses_readable_status_not_raw_worker_code(self):
        """Check actual populated history labels; no dependency on source formatting."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const statuses=["PAUSED_USER_CANCEL","PAUSED_ELAPSED_BUDGET",
 "PAUSED_INVOCATION_NATIVE_BUDGET","BLOCKED_OR_PARTIAL","BUDGET_EXHAUSTED"];
const expected=[/중단.*재개/,/시간.*재개/,/중단.*재개/,/차단/,/상한.*미확인/];
const entries=statuses.map((recorded_status,i)=>({session_id:String(i+1).repeat(20),
 class:"paladin",spec:"retribution",target_ilevel:334,result_saved:false,recorded_status}));
entries.push({...entries[4],session_id:"f".repeat(20),result_saved:true});
const list=node("recent-session-id");list.appendChild=function(o){this.options.push(o);};
let calls=0;
api=async path=>{assert.equal(path,"/api/v1/sessions");calls++;
 return {read_only:true,native_calls_now:0,sessions:entries};};
await loadRecentSessions();
assert.equal(calls,1);
assert.equal(list.options.length,7);
for(let i=0;i<statuses.length;i++){
  assert.match(list.options[i+1].textContent,expected[i]);
  assert(!list.options[i+1].textContent.includes(statuses[i]));
}
assert.match(list.options[6].textContent,/결과.*저장/);

""")

    def test_v342_cancelled_and_full_budget_are_distinct_from_idle(self):
        """Resume eligibility follows actual terminal state, not a source ternary."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
state.token="local";state.session="a".repeat(20);
optimizerNeedsSeasonPreparation=()=>false;validTargetIlevel=()=>true;
selectedOilInputIssue=()=>null;hasRequiredSelections=()=>true;
refreshCombinedEmbellishmentStatus=()=>null;selectedFullVerifiedOil=()=>true;
const report=(status,ready)=>({enabled:true,active:false,result_ready:ready,
 progress:{worker:{status},completed_jobs:ready?64:0,planned_jobs:64}});
renderProgress(report("PAUSED_USER_CANCEL",false));
assert.equal(state.longrunCompleted,false);
assert.match(node("run-label").textContent,/재개/);
assert.equal(node("resume-btn").disabled,false);
renderProgress(report("BUDGET_EXHAUSTED",true));
assert.equal(state.longrunCompleted,true);
assert.equal(node("resume-btn").disabled,true);
assert.equal(node("longrun-resume-btn").disabled,true);
renderProgress(report("BUDGET_EXHAUSTED",false));
assert.equal(state.longrunCompleted,false);
assert.match(node("run-label").textContent,/결과 확인/);
state.longrunCompleted=true;
markSession("b".repeat(20));
assert.equal(state.longrunCompleted,false);

""")

    def test_near_alternative_presentation_reuses_native_result_statistics(self):
        """Check actual rendered statistics, alternatives, and rejection of invalid confidence claims."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const keys=statOrder.map(x=>x[0]);
const vec=Object.fromEntries(keys.map((k,i)=>[k,[900,800,700,600][i]]));
const pct=Object.fromEntries(keys.map(k=>[k,100*vec[k]/3000]));
const best={observed_dps_mean:123456.7,simc_sem:123.45,absolute_rating_T:vec,percent_of_final_T:pct};
const alt={...best,observed_dps_mean:122222.2,simc_sem:99.12,
 observed_dps_loss_pct:1.234,rating_moved_fraction_B:0.15};
const r={confidence_level:.95,global_optimum_proven:false,selected_pair_95_only:true,
 observed_first_choice:best,final_T:3000,observed_unique_candidates:9,
 confirmation_pair_direction_supported_at_95:true,material_near_alternatives:[
 {...alt,pairwise_95_label:"OBSERVED_NEAR_BUT_LOWER_AT_95"},
 {...alt,pairwise_95_label:"OBSERVED_NEAR_UNRESOLVED_AT_95"}]};
renderResult({user_result:r});
assert.equal(node("dps").textContent,number(best.observed_dps_mean,1));
assert.equal(node("sem").textContent,number(best.simc_sem,2));
assert.match(node("budget").textContent,/3,000/);
assert.equal(node("stat-bars").children.length,4);
assert.match(node("alt-count").textContent,/2.*9/);
const rows=node("alt-list").children;
assert.equal(rows.length,2);
assert.match(rows[0].children[0].children[1].textContent,/95%.*낮/);
assert.match(rows[1].children[0].children[1].textContent,/95%.*미확정/);
const values=rows[0].children[1].children.map(kv=>kv.children[1].textContent);
assert.equal(values.join("|"),[number(alt.observed_dps_mean,1),"±"+number(alt.simc_sem,2),
 number(alt.observed_dps_loss_pct,3)+"%",number(15,1)+"%"].join("|"));
for(const [key,label] of statOrder)
 assert(rows[0].children[2].textContent.includes(label+" "+number(vec[key])+" ("+number(pct[key],2)+"%)"));
assert.match(node("conf95").textContent,/두 후보.*지지/);
r.confirmation_pair_direction_supported_at_95=false;
r.material_near_alternatives=[];
renderResult({user_result:r});
assert.match(node("conf95").textContent,/미확정/);
assert.match(node("alt-list").children[0].textContent,/미탐색/);
assert.throws(()=>renderResult({user_result:{...r,confidence_level:.97}}),/ONLY_95_RESULT_ALLOWED/);
assert.throws(()=>renderResult({user_result:{...r,global_optimum_proven:true}}),/ONLY_95_RESULT_ALLOWED/);

""")

    def test_missing_session_returns_read_only_404_with_precise_code(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/"runs"
            client=TestClient(api.create_app(root=root,token="offline"),
                base_url="http://127.0.0.1:8765")
            r=client.get("/api/v1/sessions/abca493c00d6ee2599f1/status",
                headers={"x-simc-local-token":"offline"})
            self.assertEqual(r.status_code,404)
            self.assertEqual(r.json()["detail"]["code"],"SESSION_NOT_FOUND")
            self.assertFalse(root.exists())

    def test_missing_session_is_not_saved_as_verified_and_polling_backs_off(self):
        """Execute failed restore and passive polling, verify bounded backoff, overlap prevention and no missing-session promotion."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const id="a".repeat(20),missing="b".repeat(20);
state.session=id;state.token="local";
storage.set("simc_secondary_session_id",id);
const calls=[];
api=async path=>{calls.push(path);throw Error("SESSION_NOT_FOUND");};
await assert.rejects(restore(missing),/SESSION_NOT_FOUND/);
assert.equal(state.session,id);
assert.equal(storage.get("simc_secondary_session_id"),id);
assert.equal(calls.length,2);
assert(calls.some(x=>x.endsWith("/"+missing+"/inputs")));
assert(calls.some(x=>x.endsWith("/"+missing+"/longrun/status")));
let now=10000;Date.now=()=>now;
state.pollFailures=0;state.nextPassivePollAt=0;
buttonState=()=>{};
handlePollFailure(Error("HTTP_503"),missing);
assert.equal(state.pollFailures,0);
let previous=0;
for(let i=0;i<8;i++){
 handlePollFailure(Error("HTTP_503"),id);
 assert(state.nextPollAt-now>=previous);
 assert(state.nextPollAt-now<=30000);
 previous=state.nextPollAt-now;
}
assert.equal(state.pollFailures,5);
let tick,reads=0,finish;
setInterval=fn=>{tick=fn;return 1;};
clearInterval=()=>{};
pollOnce=()=>{reads++;return new Promise(resolve=>finish=resolve);};
beginPolling();
tick();assert.equal(reads,0);
now=state.nextPollAt+1;tick();tick();
assert.equal(reads,1);assert.equal(state.pollBusy,true);
finish();await new Promise(resolve=>setTimeout(resolve,0));
assert.equal(state.pollBusy,false);assert.equal(state.pollFailures,0);
node("filled-result").hidden=false;state.cancelPending=true;
handlePollFailure(Error("SESSION_NOT_FOUND"),id);
assert.equal(state.session,"");assert.equal(state.cancelPending,false);
assert.equal(storage.has("simc_secondary_session_id"),false);
assert.equal(node("filled-result").hidden,true);
assert.equal(node("empty-result").hidden,false);
tick();assert.equal(reads,1);
assert.match(node("notice").textContent,/없습니다/);
""")

    def test_v943_history_keeps_current_connection_and_resumes_sealed_session(self):
        """Run actual history input restoration and resume click for all connection identities."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupHistoryFixture(),id="0123456789abcdef0123";
const calls=[];
const historical=f.input;
const originalUpdate=updateBudgetPreview;
let previewUpdates=0;
updateBudgetPreview=()=>{previewUpdates++;originalUpdate();};
let longrun=true;
restoreInstalledSeasonGearChoices=async()=>{};
restoreInstalledSeasonOptionCatalog=async()=>{};
const vec=Object.fromEntries(statOrder.map(([key])=>[key,750]));
const pct=Object.fromEntries(statOrder.map(([key])=>[key,25]));
const savedResult={user_result:{confidence_level:.95,global_optimum_proven:false,
 final_T:3000,observed_first_choice:{observed_dps_mean:123456.7,simc_sem:100,
 absolute_rating_T:vec,percent_of_final_T:pct},
 confirmation_pair_direction_supported_at_95:false,observed_unique_candidates:2,
 material_near_alternatives:[]}};
readSession=async sid=>{assert.equal(sid,id);return {progress:{enabled:longrun,
 active:false,result_ready:true,progress:{worker:{status:longrun?"PAUSED_USER_CANCEL":"PASS"}}},
 result:savedResult};};
api=async (path,options)=>{calls.push({path,options});return historical;};
withBusy=fn=>fn();pollOnce=async()=>{};buttonState=()=>{};
window.confirm=()=>true;registerHandlers();
for(const [current,dirty,isLongrun] of [
 [{binary:"C:/new/simc.exe",revision:"abcdef0",static_cache:"new.json"},true,true],
 [{binary:"",revision:"",static_cache:""},true,false],
 [{binary:historical.binary,revision:historical.revision,static_cache:historical.static_cache},false,true],
 [{binary:historical.binary,revision:historical.revision,static_cache:"new.json"},true,false]
]){
 longrun=isLongrun;state.session="b".repeat(20);previewUpdates=0;
 setFields(current);
 f.gearRows.length=0;
 await restore(id);
 for(const [key,value] of Object.entries(current))assert.equal(field(key),value);
 assert.equal(state.session,id);assert.equal(state.budgetPreviewDirty,dirty);
 assert.equal(node("filled-result").hidden,false);
 assert.equal(node("dps").textContent,number(123456.7,1));
 if(dirty){
   assert(!node("budget-preview-total").textContent.includes(number(3000)));
   assert.match(node("result-panel").querySelector(".result-warning").textContent,/이전 세션/);
 }else assert.match(node("budget-preview-total").textContent,/검증된 세션/);
 assert.equal(field("spec"),"hunter/survival");
 assert.equal(field("talents"),historical.user.character.talents);
 assert.equal(field("ilevel"),"334");
 assert.equal(field("trinket1"),"270175");assert.equal(field("trinket2"),"270173");
 assert.equal(field("targets"),"5");assert.equal(field("duration"),"180");
 assert.equal(field("season-target-socket-count"),"5");
 assert.equal(field("season-existing-special-gem-id"),"12345");
 assert.equal(field("season-selected-flask-id"),"241324");
 assert.equal(field("optimizer-oil-main-id"),"241123");
 assert.equal(field("optimizer-oil-off-id"),"");
 assert(f.gearRows.some(x=>x.id==="special-rows"&&x.rows===f.special));
 assert(f.gearRows.some(x=>x.id==="crafted-rows"&&x.rows===f.crafted));
 assert.equal(calls.at(-1).path,"/api/v1/sessions/"+id+"/inputs");
 await node("resume-btn").listeners.click[0]();
 assert.equal(calls.at(-1).path,"/api/v1/sessions/"+id+(longrun?"/longrun/resume":"/resume"));
 assert.equal(calls.at(-1).options.method,"POST");
 assert.equal(JSON.stringify(calls.at(-1).options.payload),longrun?'{"continuous":true}':'{}');
}
assert.equal(storage.size,1);
assert.equal(storage.get("simc_secondary_session_id"),id);
""")

    def test_v464_unapproved_saved_enchant_is_read_only_not_restore_failure(self):
        """Execute real restored-enchant JS, keep new-plan approval separate."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("  const restoredId=u.selected_season_enchants?.finger1;");
const b=raw.indexOf("  // Historical execution identity belongs",a);
assert(a>=0&&b>a,"real saved enchant restore block missing");
const input={options:[],value:"",appendChild(v){this.options.push(v);}};
const input2={options:[],value:"",appendChild(v){this.options.push(v);}};
const direct={};
for(const id of ["env-enchant-helm","env-enchant-neck",
                 "env-enchant-shoulders","env-enchant-back",
                 "env-enchant-chest","env-enchant-wrists",
                 "env-enchant-hands","env-enchant-waist",
                 "env-enchant-legs","env-enchant-boots",
                 "env-enchant-weapon","env-enchant-offhand"])
  direct[id]={options:[],value:""};
const $=id=>id==="season_enchant_finger1"?input:
  id==="season_enchant_finger2"?input2:
  id==="season_enchant_other"?{options:[],value:"",appendChild(){}}
  :direct[id]??assert.fail("BAD_INPUT_ID_"+id);
const option=(v,textContent)=>({value:v,textContent,dataset:{},
  remove(){for(const x of [input,input2]) {
    const at=x.options.indexOf(this);if(at>=0)x.options.splice(at,1);
  }}});
const state={eagleApproved:false,exactUserEnchantIds:new Set(),
  installedE0Ids:new Set()};
const restore=Function("u","state","$","option",raw.slice(a,b));
const u={selected_season_enchants:{finger1:7967}};
restore(u,state,$,option);
assert.strictEqual(input.value,"7967","old selected enchant remains visible");
assert.strictEqual(input.options.length,1);
assert.strictEqual(input.options[0].dataset.historic,"true");
assert(input.options[0].textContent.includes("새 최적화는 원본 검증 필요"));
restore({selected_season_enchants:{finger2:89999}},state,$,option);
assert.strictEqual(input2.value,"89999");
assert.strictEqual(input2.options[0].dataset.historic,"true");
assert(input2.options[0].textContent.includes("새 최적화는 원본 검증 필요"));
restore({selected_season_enchants:{}},state,$,option);
assert.strictEqual(input.value,"");
assert.strictEqual(input.options.length,0,"historical selection must not leak");
assert.strictEqual(input2.value,"");
assert.strictEqual(input2.options.length,0,"historical finger2 must not leak");
const body=raw.slice(raw.indexOf("function buildRequest() {"),
                     raw.indexOf("async function api(",raw.indexOf("function buildRequest() {")));
assert(body.includes('state.exactUserEnchantIds?.has(eid)') &&
       body.includes('exactUserEnchantInputsMatch()') &&
       body.includes('UNVERIFIED_ENCHANT_SELECTION_BLOCKED'),
       "fresh run must still block unapproved or out-of-scope enchant");
console.log("V464_HISTORICAL_ENCHANT_READONLY_RESTORE_PASS");
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V464_HISTORICAL_ENCHANT_READONLY_RESTORE_PASS",
                      result.stdout)

    def test_v473_edit_build_or_ilevel_revokes_rune_enchant_ui_authority(self):
        """Actual registered browser handlers revoke source-bound approvals."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const buildA=raw.indexOf('  $("season-game-build").addEventListener("input",()=>{');
const buildB=raw.indexOf('  $("season-game-build").addEventListener("change"',buildA);
const levelA=raw.indexOf('  $("ilevel").addEventListener("input",()=>{');
const levelB=raw.indexOf('  $("ilevel").addEventListener("change"',levelA);
assert(buildA>=0&&buildB>buildA&&levelA>=0&&levelB>levelA);
const events={},calls=[];
const nodes={ilevel:{value:"340"},"season-target-ilevel":{value:"334"}};
const $=id=>{
  if(!nodes[id])nodes[id]={value:""};
  nodes[id].addEventListener=(name,callback)=>{events[id+":"+name]=callback;};
  return nodes[id];
};
const field=id=>String($(id).value||"").trim();
const state={verifiedInstalledBuildFromThisPage:"12.1.5.70783",
             seasonBuildTargetManualOverride:false,
             seasonOptionRequestEpoch:0,running:false,longrunResultReady:false};
const syncA=raw.indexOf("function syncSeasonTargetIlevel() {");
const syncB=raw.indexOf("function updateBudgetPreview() {",syncA);
assert(syncA>=0&&syncB>syncA);
const syncSeasonTargetIlevel=Function("state","$","field",
   raw.slice(syncA,syncB)+"return syncSeasonTargetIlevel;")(state,$,field);
const renderSeasonOptionCatalog=v=>calls.push(v);
const buttonState=()=>{};
Function("state","$","renderSeasonOptionCatalog","buttonState",
         "syncSeasonTargetIlevel",
    raw.slice(buildA,buildB)+"\n"+raw.slice(levelA,levelB))(
    state,$,renderSeasonOptionCatalog,buttonState,syncSeasonTargetIlevel);
events["season-game-build:input"]();
assert.strictEqual(state.verifiedInstalledBuildFromThisPage,null);
assert.deepStrictEqual(calls,[null],"build edit revokes prior E and DK");
assert.strictEqual(state.seasonOptionRequestEpoch,1,
    "build edit invalidates in-flight option catalogue");
state.verifiedInstalledBuildFromThisPage="12.1.5.70783";
events["ilevel:input"]();
assert.strictEqual(nodes["season-target-ilevel"].value,"340",
    "changing user ilvl also updates the default season Build scope");
assert.deepStrictEqual(calls,[null,null],"ilevel edit revokes prior E and DK");
assert.strictEqual(state.seasonOptionRequestEpoch,2,
    "ilevel edit invalidates in-flight option catalogue");
assert.strictEqual(state.verifiedInstalledBuildFromThisPage,"12.1.5.70783",
    "ilevel edit does not silently change pinned build identity");
// v467 executes renderSeasonOptionCatalog(null) and proves it clears
// both rune IDs and the eagle-enchant selectable state.
console.log("V473_BUILD_ILEVEL_REVOKE_ENCHANT_RUNE_PASS");
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V473_BUILD_ILEVEL_REVOKE_ENCHANT_RUNE_PASS",
                      result.stdout)

    def test_v600_signed_E0_single_finger2_real_browser_request(self):
        """Original single-ring, now also same-ID two-ring and armor options."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const scope=raw.indexOf("function buildRequest() {");
const a=raw.indexOf("  // Each physical slot can have one registered permanent enchant.",scope);
const b=raw.indexOf("  if(!Number.isInteger(controls.ilevel)",a);
assert(scope>=0&&a>scope&&b>a);
const ids=["env-enchant-helm","env-enchant-neck",
  "env-enchant-shoulders","env-enchant-back","env-enchant-chest",
  "env-enchant-wrists","env-enchant-hands","env-enchant-waist",
  "env-enchant-legs","env-enchant-boots","env-enchant-weapon",
  "env-enchant-offhand"];
const el={};
for(const id of [...ids,"season_enchant_finger1",
    "season_enchant_finger2","season_enchant_other"])
  el[id]={value:"",options:[]};
for(const id of ["season_enchant_finger1","season_enchant_finger2"])
  el[id].options.push({value:"89999",disabled:false});
el.season_enchant_other.options.push({value:"legs:89998",disabled:false});
const state={installedE0Ids:new Set([89999]),
  installedOtherE0Choices:new Set(["legs:89998"]),
  exactUserEnchantIds:new Set(),eagleApproved:false};
const $=id=>el[id],field=id=>el[id].value;
const run=Function("state","$","field",
  "exactUserEnchantInputsMatch","controls",
  raw.slice(a,b)+"return controls.enchant_choices||null;");
const read=()=>run(state,$,field,()=>false,{});
assert.strictEqual(read(),null);
el.season_enchant_finger2.value="89999";
assert.deepStrictEqual(read(),{finger2:89999});
el.season_enchant_finger1.value="89999";
assert.deepStrictEqual(read(),{finger1:89999,finger2:89999});
el.season_enchant_other.value="legs:89998";
assert.deepStrictEqual(read(),{finger1:89999,finger2:89999,legs:89998});
state.installedOtherE0Choices.clear();
assert.throws(read,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
el.season_enchant_other.value="";
el.season_enchant_finger2.options[0].disabled=true;
assert.throws(read,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
el.season_enchant_finger2.options[0].disabled=false;
state.installedE0Ids.clear();
assert.throws(read,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
console.log("V600_SIGNED_RING_BOTH_HANDS_AND_SINGLE_INPUT_PASS");
"""
        res=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(res.returncode,0,res.stderr)
        self.assertIn("V600_SIGNED_RING_BOTH_HANDS_AND_SINGLE_INPUT_PASS",
                      res.stdout)

    def test_v625_multi_signed_armor_request_and_unsigned_rejection(self):
        """Real JS: 14 slots coexist and still reject unsigned and overlap."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        script=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const start=src.indexOf("  // Each physical slot can have one registered permanent enchant.",
  src.indexOf("function buildRequest() {"));
const end=src.indexOf("  if(!Number.isInteger(controls.ilevel)",start);
assert(start>=0&&end>start);
const physical=[
  ["head","env-enchant-helm",7951],["neck","env-enchant-neck",7954],
  ["shoulders","env-enchant-shoulders",7952],["back","env-enchant-back",7955],
  ["chest","env-enchant-chest",7957],["wrists","env-enchant-wrists",7958],
  ["hands","env-enchant-hands",7959],["waist","env-enchant-waist",7960],
  ["legs","env-enchant-legs",7961],["feet","env-enchant-boots",7953],
  ["main_hand","env-enchant-weapon",89990],
  ["off_hand","env-enchant-offhand",89990]];
const el={};
for(const name of [...physical.map(x=>x[1]),"season_enchant_finger1",
  "season_enchant_finger2","season_enchant_other"])
  el[name]={value:"",options:[]};
const valid=new Set();
for(const [slot,name,id] of physical){
  const key=slot+":"+id;
  el[name].options.push({value:key,disabled:false});
  el.season_enchant_other.options.push({value:key,disabled:false});
  valid.add(key);
}
for(const name of ["season_enchant_finger1","season_enchant_finger2"])
  el[name].options.push({value:"89999",disabled:false});
const state={installedOtherE0Choices:valid,
  installedE0Ids:new Set([89999]),exactUserEnchantIds:new Set(),
  eagleApproved:false};
const $=id=>el[id],field=id=>el[id].value;
const parser=Function("state","$","field","controls",
  "exactUserEnchantInputsMatch",
  src.slice(start,end)+"return controls.enchant_choices||null;");
const collect=(controls={})=>parser(state,$,field,controls,()=>false);
for(const [slot,name,id] of physical)el[name].value=slot+":"+id;
el.season_enchant_finger1.value="89999";
el.season_enchant_finger2.value="89999";
let found=collect();
assert.strictEqual(Object.keys(found).length,14);
assert.deepStrictEqual([found.finger1,found.finger2],[89999,89999]);
assert.deepStrictEqual([found.main_hand,found.off_hand],[89990,89990]);
el["env-enchant-chest"].value="chest:99999";
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
el["env-enchant-chest"].value="chest:7957";
assert.throws(()=>collect({runeforge_by_hand:{main_hand:3370}}),
  /같은 무기에/);
el.season_enchant_other.value="chest:7957";
assert.strictEqual(Object.keys(collect()).length,14,
  "legacy mirror must not duplicate an already selected slot");
el.season_enchant_other.value="chest:89991";
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
el.season_enchant_other.value="";
state.installedOtherE0Choices.delete("feet:7953");
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
console.log("V626_ALL_SIGNED_SLOTS_SAME_ID_RINGS_WEAPONS_FAIL_CLOSED_PASS");
"""
        r=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],capture_output=True,
            text=True,timeout=20,check=False)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("V626_ALL_SIGNED_SLOTS_SAME_ID_RINGS_WEAPONS_FAIL_CLOSED_PASS",
                      r.stdout)

    def test_v620_visible_armor_enchant_is_exact_existing_one_choice(self):
        """Legacy single-select remains a mirror; no slot erases a different one."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function synchronizeInstalledEnchantChoice(sourceId) {");
const b=raw.indexOf("function registerHandlers() {",a);
assert(a>=0&&b>a);
const physical=[
  ["head","env-enchant-helm",7951],["neck","env-enchant-neck",7954],
  ["shoulders","env-enchant-shoulders",7952],["back","env-enchant-back",7955],
  ["chest","env-enchant-chest",7957],["wrists","env-enchant-wrists",7958],
  ["hands","env-enchant-hands",7959],["waist","env-enchant-waist",7960],
  ["legs","env-enchant-legs",7961],["feet","env-enchant-boots",7953],
  ["main_hand","env-enchant-weapon",89990],
  ["off_hand","env-enchant-offhand",89990]];
const el={};
for(const name of [...physical.map(x=>x[1]),"season_enchant_other",
  "season_enchant_finger1","season_enchant_finger2"])
  el[name]={value:"",options:[]};
const allowed=new Set();
for(const [slot,name,id] of physical){
  const key=slot+":"+id;
  el[name].options.push({value:key,disabled:false});
  el.season_enchant_other.options.push({value:key,disabled:false});
  allowed.add(key);
}
const $=name=>el[name],field=name=>el[name].value;
let updates=0;
const state={installedOtherE0Choices:allowed};
const sync=Function("state","$","field","updateBudgetPreview",
  raw.slice(a,b)+"return synchronizeInstalledEnchantChoice;")(
    state,$,field,()=>updates++);
el["env-enchant-chest"].value="chest:7957";
sync("env-enchant-chest");
assert.strictEqual(el.season_enchant_other.value,"chest:7957");
el["env-enchant-boots"].value="feet:7953";
sync("env-enchant-boots");
assert.strictEqual(el["env-enchant-chest"].value,"chest:7957");
assert.strictEqual(el.season_enchant_other.value,"");
el.season_enchant_finger1.value="89999";
sync("season_enchant_finger1");
assert.strictEqual(el["env-enchant-boots"].value,"feet:7953");
el.season_enchant_finger2.value="89999";
sync("season_enchant_finger2");
assert.strictEqual(el.season_enchant_finger1.value,"89999");
el.season_enchant_other.value="head:7951";
sync("season_enchant_other");
assert.strictEqual(el["env-enchant-helm"].value,"head:7951");
assert.strictEqual(el["env-enchant-boots"].value,"feet:7953");
el["env-enchant-chest"].value="chest:99999";
sync("env-enchant-chest");
assert.strictEqual(el["env-enchant-chest"].value,"",
  "unsigned ID must never persist in a per-slot selector");
assert.strictEqual(updates,6);
console.log("V620_ALL_VISIBLE_ENCHANT_SLOTS_INDEPENDENT_PASS");
"""
        result=subprocess.run([node,"-e",script,
            str(ROOT/"runner/webui/app.js")],capture_output=True,
            text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V620_ALL_VISIBLE_ENCHANT_SLOTS_INDEPENDENT_PASS",
                      result.stdout)

    def test_v467_fresh_v212_dk_runes_survive_unapproved_v213_enchants(self):
        """Real UI: sealed installed DK runes stay usable; E stays blocked."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const avail=raw.indexOf("function refreshExactEnchantAvailability() {");
const begin=raw.indexOf("function renderSeasonOptionCatalog(catalog) {");
const end=raw.indexOf("function installOptions(options) {",begin);
assert(avail>=0&&begin>avail&&end>begin);
const elements={};
const $=id=>elements[id]??={options:[],children:[],textContent:"",disabled:false,
  replaceChildren(...items){this.options=items;this.children=[];},
  appendChild(item){this.children.push(item);this.options.push(item);}};
const option=(value,label)=>({value:String(value),textContent:label});
let compatibility=0;
const runeCompatibility=()=>compatibility++;
const state={dkRuneIds:new Set([999]),eagleApproved:true};
const document={createElement(tag){return {tag,children:[],textContent:"",
   appendChild(item){this.children.push(item);}};}};
// Exercise the REAL availability function next to render, not a fake
// toggle: E0 must work even without an old exact v528 user scope.
const render=Function("state","$","option","runeCompatibility","document",
 "exactUserEnchantInputsMatch",
 raw.slice(avail,end)+"return renderSeasonOptionCatalog;")(
 state,$,option,runeCompatibility,document,()=>false);
const installed={
  schema:"v196_current_season_ui_catalog_v1",
  status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
  enchant_candidates:{selectable_count:0},
  source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
  installed_manifest_sha256:"a".repeat(64),
  verified_installed_enchant_registrations:{
    status:"INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING",
    installed_manifest_sha256:"a".repeat(64),
    runtime_selectable:false,new_approval_granted:false,
    items:[{enchant_id:91234,slot:"feet",
       simc_token:"enchant_boots__example",
       highest_verified_quality_rank:3}]},
  verified_weapon_enhancements:{dk_runeforges:{
    status:"PINNED_DK_RUNES_INSTALLED",
    items:[{enchant_id:3370,class:"deathknight",display_name:"검증 룬",
      weapon_hands:["main_hand","off_hand"]}]}}
};
render(installed);
assert(state.dkRuneIds.has(3370));
assert.strictEqual(state.dkRuneIds.size,1);
assert($("dk_rune_main").options.some(o=>o.value==="3370"));
assert($("dk_rune_off").options.some(o=>o.value==="3370"));
assert.strictEqual(state.eagleApproved,false);
assert.strictEqual($("season_enchant_finger1").disabled,true);
assert.strictEqual($("season_enchant_finger1").options.length,1);
assert.strictEqual($("season_enchant_finger2").disabled,true);
assert.strictEqual($("season_enchant_finger2").options.length,1);
assert.strictEqual($("season_enchant_other").disabled,true);
assert.strictEqual($("season_enchant_other").options.length,1);
assert($("season-option-catalog-status").textContent.includes("미승인"));
assert($("season-option-catalog-status").textContent.includes("실행 선택 불가"));
assert.strictEqual($("season-enchant-groups").children.length,1);
assert($("season-enchant-groups").children[0].children[1].children[0]
  .textContent.includes("고정 E 미확정"));
const proven={...installed,verified_installed_enchant_registrations:{
  ...installed.verified_installed_enchant_registrations,
  items:[{...installed.verified_installed_enchant_registrations.items[0],
    verified_fixed_E:{crit_rating:0,haste_rating:30,
      mastery_rating:0,versatility_rating:0},
    chmv_budget_receipt_sha256:"f".repeat(64)}]}};
render(proven);
assert($("season-enchant-groups").children[0].children[1].children[0]
  .textContent.includes("고정 E 원본 확인"));
assert.strictEqual($("season_enchant_finger1").disabled,true,
  "a signed feet enchant never unlocks the physical finger slot");
assert.strictEqual($("season_enchant_finger1").options.length,1);
assert.strictEqual($("season_enchant_other").disabled,false,
  "source-installed fixed E+ may select its exact physical feet slot");
assert($("season_enchant_other").options.some(x=>x.value==="feet:91234"));
assert($("env-enchant-boots").options.some(x=>x.value==="feet:91234"));
assert(!$("env-enchant-boots").disabled);
assert($("env-enchant-boots").options.some(x=>
  x.textContent.includes("가속 +30")));
const provenZero={...proven,verified_installed_enchant_registrations:{
  ...proven.verified_installed_enchant_registrations,
  items:[{...proven.verified_installed_enchant_registrations.items[0],
    verified_fixed_E:{crit_rating:0,haste_rating:0,
      mastery_rating:0,versatility_rating:0}}]}};
render(provenZero);
assert($("season-enchant-groups").children[0].children[1].children[0]
  .textContent.includes("정적 CHMV E=0 (정상, 효과는 SimC 처리)"));
assert.strictEqual($("season_enchant_finger1").disabled,true,
  "other-gear E0 does not unlock finger1");
assert.strictEqual($("season_enchant_other").disabled,false);
assert($("season_enchant_other").options.some(x=>x.value==="feet:91234"));
assert.strictEqual($("env-enchant-boots").disabled,false,
  "same signed v212 E0 feet item enables visible individual slot");
assert($("env-enchant-boots").options.some(x=>x.value==="feet:91234"));
for(const id of ["env-enchant-helm","env-enchant-shoulders",
                 "env-enchant-chest"])
  assert.strictEqual($(id).disabled,true,"unregistered slot remains locked");
assert($("season-option-catalog-status").textContent.includes(
  "기타 일반 장비 마부 1종 선택 가능"));
assert(!$("season-option-catalog-status").textContent.includes(
  "일반 마부는 잠금 유지"));
assert($("season-enchant-groups").children[0].children[1].children[0]
  .textContent.includes("기타 일반 장비 선택 가능"));
const ready={
  enchant_id:89999,slot:"finger1/finger2",
  simc_token:"enchant_ring__synthetic_e0",
  highest_verified_quality_rank:2,
  verified_fixed_E:{crit_rating:0,haste_rating:0,
    mastery_rating:0,versatility_rating:0},
  chmv_budget_receipt_sha256:"e".repeat(64)};
const signedE0={...installed,verified_installed_enchant_registrations:{
  ...installed.verified_installed_enchant_registrations,
  items:[ready],
  installed_E0_final_finger_candidates:[{
    enchant_id:89999,slot:"finger1/finger2",
    simc_token:ready.simc_token,
    highest_verified_quality_rank:2,
    chmv_budget_receipt_sha256:"e".repeat(64)}]}};
render(signedE0);
assert.strictEqual($("season_enchant_finger1").disabled,false,
  "only installed authenticated v212 Policy A E0 may choose a final ring");
assert($("season_enchant_finger1").options.some(x=>x.value==="89999"));
assert.strictEqual($("season_enchant_finger2").disabled,false);
assert($("season_enchant_finger2").options.some(x=>x.value==="89999"),
 "a verified E0 may be selected on the other actual ring");
assert(state.installedE0Ids.has(89999));
assert($("season-option-catalog-status").textContent.includes("정적 CHMV E 확인"));
assert.strictEqual(state.eagleApproved,false);
const both={...signedE0,verified_installed_enchant_registrations:{
  ...signedE0.verified_installed_enchant_registrations,
  items:[ready,...provenZero.verified_installed_enchant_registrations.items]}};
render(both);
assert.strictEqual($("season_enchant_finger1").disabled,false);
assert.strictEqual($("season_enchant_other").disabled,false);
assert($("season-option-catalog-status").textContent.includes("반지 마부 1종"));
assert($("season-option-catalog-status").textContent.includes(
  "기타 일반 장비 마부 1종"));
assert($("season-enchant-groups").children[0].children[1].children[1]
  .textContent.includes("기타 일반 장비 선택 가능"));
render({...installed,verified_installed_enchant_registrations:{
  ...installed.verified_installed_enchant_registrations,
  installed_manifest_sha256:"b".repeat(64)}});
assert.strictEqual($("season-enchant-groups").children.length,0,
  "wrong v212 SHA cannot register a new-season option");
render(null);
assert.strictEqual(state.dkRuneIds.size,0);
assert.strictEqual(state.eagleApproved,false);
assert.strictEqual($("season_enchant_finger2").disabled,true);
assert.strictEqual($("season_enchant_finger2").options.length,1);
assert.strictEqual($("season_enchant_other").disabled,true);
assert.strictEqual($("season_enchant_other").options.length,1);
for(const id of ["env-enchant-helm","env-enchant-shoulders",
                 "env-enchant-chest","env-enchant-boots"]){
  assert.strictEqual($(id).disabled,true,
    "stale signed E0 slots must relock when v212 SHA disappears");
  assert.strictEqual($(id).options.length,1);
}
assert.strictEqual($("dk_rune_main").options.length,1);
assert.strictEqual(compatibility,7,
  "signed E0 option render also recomputes DK rune compatibility");
console.log("V467_FRESH_DK_RUNES_NO_ENCHANT_APPROVAL_PASS");
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V467_FRESH_DK_RUNES_NO_ENCHANT_APPROVAL_PASS",
                      result.stdout)

    def test_v467_build_restores_exact_v212_dk_not_unscoped_v196(self):
        """Exercise exact catalog lookup and reject stale or promoted catalog replies."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();f.report=f.ready;
await buildSeasonEnvironment(false);
const route="/api/v1/season-option-catalog?game_build="+f.build+
 "&target_ilevel=334&installed_manifest_sha256="+f.sha;
assert.equal(f.calls[2].path,route);assert.equal(f.calls[2].method,"GET");
assert.equal(f.optionRenders.at(-1),f.catalog);
const original=f.catalog;
for(const changed of [
 {...original,source_scope:"PACKAGED_V196"},
 {...original,installed_manifest_sha256:"c".repeat(64)},
 {...original,season_build:f.oldBuild},
 {...original,automatic_admission:{approved_count:1}},
 {...original,enchant_candidates:{selectable_count:1}},
 {...original,environment_ready:true}
]){
 f.catalog=changed;f.optionRenders.length=0;
 await buildSeasonEnvironment(false);
 assert(f.optionRenders.length>0&&f.optionRenders.every(x=>x===null));
}
f.catalog=original;f.report=f.pending;
const n=f.calls.length;f.optionRenders.length=0;
await buildSeasonEnvironment(false);
assert.equal(f.calls.length,n+1);
assert.equal(f.optionRenders.at(-1),null);
assert(!f.calls.some(c=>c.path==="/api/v1/season-option-catalog"));
""")

    def test_v474_stale_installed_option_response_cannot_restore_old_approval(self):
        """Use actual async JS: edits and newer restores supersede stale SHA replies."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function restoreInstalledSeasonOptionCatalog(inputs) {");
const b=raw.indexOf("async function restore(id) {",a);
assert(a>=0&&b>a);
const pending=[],rendered=[];
const state={seasonOptionRequestEpoch:0};
const api=url=>new Promise(resolve=>pending.push({url,resolve}));
const renderSeasonOptionCatalog=v=>rendered.push(v);
const load=Function("state","api","renderSeasonOptionCatalog",
  raw.slice(a,b)+"return restoreInstalledSeasonOptionCatalog;")(
  state,api,renderSeasonOptionCatalog);
const sha="a".repeat(64),build="12.1.5.70783";
const base={current_season_product:true,
  installed_season_game_build:build,
  installed_manifest_sha256:sha,user:{target:{ilevel:334}}};
const valid={schema:"v196_current_season_ui_catalog_v1",
  status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
  source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
  installed_manifest_sha256:sha,season_build:build};
(async()=>{
  const older=load(base);
  assert.strictEqual(pending.length,1);
  // Mimic the registered v473 build/ilevel input handler: revoke immediately.
  state.seasonOptionRequestEpoch++;
  renderSeasonOptionCatalog(null);
  pending[0].resolve(valid);
  await older;
  assert.deepStrictEqual(rendered,[null,null],
    "stale async reply cannot re-authorize old E or DK choices");
  const first=load(base), second=load(base);
  assert.strictEqual(pending.length,3);
  pending[2].resolve(valid);
  await second;
  assert.strictEqual(rendered.at(-1),valid,
    "latest verified sealed source can populate its own choices");
  pending[1].resolve({...valid,installed_manifest_sha256:"b".repeat(64)});
  await first;
  assert.strictEqual(rendered.at(-1),valid,
    "older restore cannot revoke the newer valid choice");
  const third=load(base), fourth=load(base);
  pending[4].resolve(valid);
  await fourth;
  pending[3].resolve(null);
  await third;
  assert.strictEqual(rendered.at(-1),valid,
    "older failed request cannot clear newer verified options");
  console.log("V474_STALE_OPTIONS_RESPONSE_IGNORED_PASS");
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V474_STALE_OPTIONS_RESPONSE_IGNORED_PASS",
                      result.stdout)

    def test_v463_sealed_rune_options_reloaded_before_saved_rune_ids(self):
        """Execute actual JS; never reuse packaged DK rune IDs on restore."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function restoreInstalledSeasonOptionCatalog(inputs) {");
const b=raw.indexOf("async function restore(id) {",a);
assert(a>=0&&b>a,"source-bound option restoration code missing");
let reply=null;
const events=[], calls=[];
const api=async url=>{calls.push(url);return reply;};
const renderSeasonOptionCatalog=data=>events.push(data);
const state={seasonOptionRequestEpoch:0};
const load=Function("state","api","renderSeasonOptionCatalog",
  raw.slice(a,b)+"return restoreInstalledSeasonOptionCatalog;")(
  state,api,renderSeasonOptionCatalog);
const sha="a".repeat(64),build="12.1.5.70783";
const input={current_season_product:true,
  installed_season_game_build:build,
  installed_manifest_sha256:sha,user:{target:{ilevel:334}}};
(async()=>{
  await load({current_season_product:false});
  assert.strictEqual(events.length,0);
  await load({...input,installed_manifest_sha256:null});
  assert.strictEqual(calls.length,0,"missing SHA must not borrow packaged data");
  assert.strictEqual(events.at(-1),null);
  reply={status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
    schema:"v196_current_season_ui_catalog_v1",
    source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
    installed_manifest_sha256:sha,season_build:build};
  await load(input);
  assert.strictEqual(calls.at(-1),
    "/api/v1/season-option-catalog?game_build="+build+
    "&target_ilevel=334&installed_manifest_sha256="+sha);
  assert.strictEqual(events.at(-1),reply);
  reply={...reply,
    status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
    environment_ready:false,new_approval_granted:false,
    enchant_candidates:{selectable_count:0},
    automatic_admission:{approved_count:0}};
  await load(input);
  assert.strictEqual(events.at(-1),reply,
    "signed installed DK runes must survive unapproved v213 enchants");
  reply={...reply,new_approval_granted:true};
  await load(input);
  assert.strictEqual(events.at(-1),null,
    "candidate-level approval is not an installed user choice");
  reply={...reply,new_approval_granted:false,
    installed_manifest_sha256:"b".repeat(64)};
  await load(input);
  assert.strictEqual(events.at(-1),null);
  const restore=raw.slice(raw.indexOf("async function restore(id) {"),
    raw.indexOf("function renderSeasonOptionCatalog(",b));
  assert(restore.indexOf("await restoreInstalledSeasonOptionCatalog(inputs);")<
         restore.indexOf("fillSessionInputs(inputs);"),
         "rune list must exist before restoring user's saved exact rune ID");
  console.log("V463_SEALED_RUNE_OPTION_RESTORE_PASS");
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V463_SEALED_RUNE_OPTION_RESTORE_PASS",result.stdout)

    def test_v462_session_inputs_expose_only_verified_install_sha(self):
        """Existing signed session metadata is projected read-only, zero Native."""
        import json,tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            home=pathlib.Path(td)
            binary=home/"simc.exe"
            binary.write_bytes(b"no native execution")
            user=api.sessions.user_scenario(api.sessions.standard_controls(
                ("paladin","retribution")))
            folder=api.sessions.store_session(user,home/"runs",binary,"7bc1071")
            generated=folder/"generated"
            generated.mkdir()
            (generated/"manifest.json").write_text(json.dumps({
                "native_binary":str(binary),"native_revision":"7bc1071",
                "static_cache_json":None}),encoding="utf8")
            jobs=api.LocalJobs(home/"runs")
            old=jobs.inputs(folder)
            self.assertIsNone(old["installed_manifest_sha256"])
            digest="a"*64
            identity=folder/"V106_SESSION_IDENTITY.json"
            recorded=json.loads(identity.read_text("utf8"))
            recorded["fresh_v212_installed_manifest_sha256"]=digest
            identity.write_text(json.dumps(recorded),encoding="utf8")
            with (mock.patch.object(jobs,"_read_environment_summary",
                    return_value={"game_build":"12.1.5.70783"}) as read,
                  mock.patch.object(jobs,"_verify_environment_dependencies",
                    return_value={}) as verify,
                  mock.patch.object(api.subprocess,"Popen",
                    side_effect=AssertionError("NO_NATIVE"))):
                restored=jobs.inputs(folder)
            self.assertEqual(restored["installed_manifest_sha256"],digest)
            self.assertEqual(restored["installed_season_game_build"],
                             "12.1.5.70783")
            self.assertIsNone(restored["verified_user_variant"])
            self.assertFalse(restored["native_called"])
            read.assert_called_once_with(folder)
            verify.assert_called_once()

    def test_v462_restore_reloads_sealed_season_gear_before_input_ids(self):
        """Real JS candidate loader; no latest-build fallback or Native."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        code=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("async function restoreInstalledSeasonGearChoices(inputs) {");
const b=raw.indexOf("async function restore(id) {",a);
assert(a>=0&&b>a,"exact restore source loader must exist");
const calls=[], installed=[],notes={};
const $=id=>(notes[id]??={textContent:""});
let reply=null;
const api=async url=>{calls.push(url);return reply;};
const state={seasonGearTargetIlevel:null};
const installSeasonGearHints=catalog=>{
  installed.push(catalog);
  state.seasonGearTargetIlevel=null;
};
const load=Function("state","$","api","installSeasonGearHints",
   raw.slice(a,b)+"return restoreInstalledSeasonGearChoices;")(
   state,$,api,installSeasonGearHints);
const sha="b".repeat(64),build="12.1.5.70783";
const inputs={current_season_product:true,
  installed_season_game_build:build,installed_manifest_sha256:sha,
  user:{target:{ilevel:334}}};
(async()=>{
  await load({current_season_product:false});
  assert.strictEqual(calls.length,0,"legacy sessions remain unchanged");
  await load({...inputs,installed_manifest_sha256:null});
  assert.strictEqual(calls.length,0,"missing seal does not fetch guessed catalog");
  assert.strictEqual(installed.at(-1),null);
  reply={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
    source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
    season_build:build,installed_manifest_sha256:sha,
    choices:{trinket:[{item_id:269999}]}};
  await load(inputs);
  assert.strictEqual(calls.at(-1),
    "/api/v1/season-gear?game_build="+build+
    "&target_ilevel=334&installed_manifest_sha256="+sha);
  assert.strictEqual(installed.at(-1),reply);
  assert.strictEqual(state.seasonGearTargetIlevel,334,
    "sealed saved user target ilvl is restored with installed SHA");
  assert(notes["season-gear-note"].textContent.includes("현재 Retail 재확인"));
  reply={...reply,installed_manifest_sha256:"c".repeat(64)};
  await load(inputs);
  assert.strictEqual(installed.at(-1),null,"wrong installed SHA cannot populate UI");
  assert.strictEqual(state.seasonGearTargetIlevel,null,
    "failed restore cannot keep prior target ilvl approval");
  reply=null;
  await load(inputs);
  assert.strictEqual(installed.at(-1),null,"unavailable source fails closed");
  const restoreBody=raw.slice(raw.indexOf("async function restore(id) {"),
                         raw.indexOf("function renderSeasonOptionCatalog(",b));
  assert(restoreBody.indexOf("await restoreInstalledSeasonGearChoices(inputs);")<
         restoreBody.indexOf("fillSessionInputs(inputs);"),
         "source choices must precede exact old item selection");
  console.log("V462_SEALED_SESSION_GEAR_RESTORE_PASS");
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        result=subprocess.run([node,"-e",code,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V462_SEALED_SESSION_GEAR_RESTORE_PASS",result.stdout)

    def test_session_inputs_restore_requires_token_and_is_read_only(self):
        import json,tempfile
        with tempfile.TemporaryDirectory() as td:
            home=pathlib.Path(td)
            root=home/"runs"
            binary=home/"simc.exe"
            binary.write_bytes(b"fake native, never executed")
            controls=api.sessions.standard_controls(("paladin","retribution"))
            user=api.sessions.user_scenario(controls)
            folder=api.sessions.store_session(user,root,binary,"7bc1071")
            generated=folder/"generated"
            generated.mkdir()
            manifest={"native_binary":str(binary),"native_revision":"7bc1071",
                      "static_cache_json":None}
            (generated/"manifest.json").write_text(json.dumps(manifest),
                                                   encoding="utf8")
            client=TestClient(api.create_app(root=root,token="local-form"),
                base_url="http://127.0.0.1:8765")
            url="/api/v1/sessions/"+folder.name+"/inputs"
            self.assertEqual(client.get(url).status_code,403)
            resp=client.get(url,headers={"x-simc-local-token":"local-form"})
            self.assertEqual(resp.status_code,200)
            payload=resp.json()
            self.assertEqual(payload["user"],user)
            self.assertEqual(payload["binary"],str(binary))
            self.assertEqual(payload["revision"],"7bc1071")
            self.assertIsNone(payload["static_cache"])
            self.assertIs(payload["native_called"],False)
            self.assertFalse((folder/"V106_WORKER_STATE.json").exists())
            self.assertFalse((folder/"generated"/"simc_results").exists())
            self.assertFalse((folder/"V106_WORKER.log").exists())

    def test_session_input_manifest_drift_fails_closed(self):
        import json,tempfile
        with tempfile.TemporaryDirectory() as td:
            home=pathlib.Path(td)
            binary=home/"simc.exe"
            binary.write_bytes(b"fake")
            user=api.sessions.user_scenario(
                api.sessions.standard_controls(("paladin","retribution")))
            folder=api.sessions.store_session(user,home/"runs",binary,"7bc1071")
            generated=folder/"generated"
            generated.mkdir()
            (generated/"manifest.json").write_text(json.dumps({
                "native_binary":str(binary),"native_revision":"wrong",
                "static_cache_json":None}),encoding="utf8")
            client=TestClient(api.create_app(root=home/"runs",token="drift"),
                base_url="http://127.0.0.1:8765")
            resp=client.get("/api/v1/sessions/"+folder.name+"/inputs",
                            headers={"x-simc-local-token":"drift"})
            self.assertEqual(resp.status_code,422)
            self.assertEqual(resp.json()["detail"]["code"],
                             "SESSION_INPUTS_OR_MANIFEST_DRIFT")

    def test_source_observed_options_are_official_contract_not_user_invented(self):
        self.assertEqual(self.client.get("/api/v1/options").status_code,403)
        r=self.client.get("/api/v1/options",headers=self.head)
        self.assertEqual(r.status_code,200)
        options=r.json()
        self.assertEqual(set(options),{"food","potion","augmentation","diamond_id","omnium_talents","display_labels","embellishments","current_season_product_choices"})
        selected=options["current_season_product_choices"]
        self.assertEqual(selected["status"],
                         "NONDEFAULT_UNADMITTED_UNTIL_VERIFIED_SEASON_BINDING")
        self.assertEqual(selected["source_default_simc_token"],"disabled")
        self.assertFalse(selected["nondefault_user_selectable"])
        for kind in ("food","potion","augmentation"):
            self.assertEqual(selected[kind],["source_default"])
            self.assertGreater(len(options[kind]),len(selected[kind]))
        self.assertEqual(options["diamond_id"],[0,240967,240983])
        self.assertEqual(len(options["omnium_talents"]),16)
        self.assertIn("136822:1/136823:1/136817:1/136820:1/136814:1",
                      options["omnium_talents"])
        self.assertEqual(options["food"][0],"source_default")
        self.assertEqual(options["augmentation"][0],"source_default")
        self.assertNotIn("flask",options)
        self.assertNotIn("bis",str(options).lower())

    def test_v598_invalid_target_ilevel_does_not_throw_during_button_refresh(self):
        """Real UI functions: editing/blank ilvl must not break buttonState."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:
            self.skipTest("node is not installed on this runner")
        source=ROOT/"runner/webui/app.js"
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
function cut(start,end) {
  const a=raw.indexOf(start);
  const b=raw.indexOf(end,a);
  assert(a>=0&&b>a,"real UI source block missing: "+start);
  return raw.slice(a,b)+"\n";
}
const code=[
  cut("function validTargetIlevel() {","function setNotice("),
  cut("function explicitOilPreparationRequested()","async function prepareUserSelectedEnvironment()"),
  cut("function selectedInstalledEnvironmentConflict() {","// v568:"),
  cut("function buttonState(active=false,ready=false) {","async function withBusy(")
].join("\n");
const nodes={};
const $=id=>nodes[id]??={value:"",textContent:"",disabled:false};
const field=id=>String($(id).value).trim();
for(const [id,value] of Object.entries({
  "season-game-build":"12.1.5.70783","spec":"hunter/survival",
  "race":"human","trinket1":"270175","trinket2":"270173"
}))$(id).value=value;
const state={token:"local-token",verifiedInstalledBuildFromThisPage:
 "12.1.5.70783",busy:false,session:"",longrunEnabled:false,
 longrunResultReady:false,longrunCompleted:false};
const matches=(build,level)=>build==="12.1.5.70783"&&level===334;
const funcs=Function("state","$","field","verifiedInstalledGearScopeMatchesRun",
 "valueInt",code+
 "return {validTargetIlevel,hasRequiredSelections,"+
 "optimizerNeedsSeasonPreparation,buttonState};")(
  state,$,field,matches,()=>{throw Error("STATUS_MUST_NOT_CALL_VALUEINT");});
for(const bad of ["","0","1001","1e2","-2","foo","334.5"]) {
  $("ilevel").value=bad;
  assert.strictEqual(funcs.validTargetIlevel(),false,bad);
  assert.strictEqual(funcs.optimizerNeedsSeasonPreparation(),true,bad);
  funcs.buttonState();
  assert.strictEqual($("start-btn").disabled,true,
     "invalid ilvl must not enable a season Build: "+bad);
}
$("ilevel").value="334";
assert.strictEqual(funcs.validTargetIlevel(),true);
assert.strictEqual(funcs.optimizerNeedsSeasonPreparation(),false);
funcs.buttonState();
assert.strictEqual($("start-btn").disabled,false);
assert.strictEqual($("start-btn").textContent,"최적 스탯 찾기");
$("ilevel").value="335";
assert.strictEqual(funcs.optimizerNeedsSeasonPreparation(),true);
funcs.buttonState();
assert.strictEqual($("start-btn").disabled,false);
assert.strictEqual($("start-btn").textContent,"최적 스탯 찾기");
assert($("optimizer-submit-note").textContent.includes("자동으로 준비"));
$("trinket2").value="";
funcs.buttonState();
assert.strictEqual($("start-btn").disabled,false,
 "preparation may start before two trinkets are chosen");
$("ilevel").value="";
funcs.buttonState();
assert.strictEqual($("start-btn").disabled,true);
console.log("V598_TARGET_ILEVEL_INPUT_REFRESH_PASS");
"""
        result=subprocess.run([node,"-e",script,str(source)],
            capture_output=True,text=True,timeout=20,check=False)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("V598_TARGET_ILEVEL_INPUT_REFRESH_PASS",result.stdout)

    def test_ui_static_get_and_options_do_not_touch_user_sessions(self):
        # API test uses a different root and no configured SimC binary.
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/"runs"
            client=TestClient(api.create_app(root=root,token="private"),
                base_url="http://127.0.0.1:8765")
            for path in ("/","/assets/app.js","/assets/styles.css",
                         "/api/v1/bootstrap"):
                self.assertEqual(client.get(path).status_code,200)
            self.assertEqual(client.get("/api/v1/options",
                headers={"x-simc-local-token":"private"}).status_code,200)
            self.assertFalse(root.exists())

if __name__=="__main__":
    unittest.main()
