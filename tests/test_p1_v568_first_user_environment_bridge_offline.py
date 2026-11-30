"""v568: first-user browser season bridge, offline only, no actual Native/HTTP."""
import pathlib,shutil,subprocess,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class FirstUserBridge(unittest.TestCase):
    def test_static_start_source_and_user_consent_boundary(self):
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        self.assertIn('id="season-auto-core" type="checkbox" checked',html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";
let builds=0,consents=0,posts=[];
window.confirm=()=>{consents++;return true;};
api=async(path,opt)=>{posts.push([path,opt]);return {session_id:"a".repeat(20)};};
pollOnce=async()=>{};
const original=state.seasonGear;
let mode="cancel";
buildSeasonEnvironment=async()=>{
 builds++;
 if(mode==="cancel")return null;
 if(mode==="pending")return {web_environment_scope:{environment_ready:false,environment_installed:false}};
 state.seasonGear=original;state.seasonGearTargetIlevel=334;
 if(mode==="changed")node("trinket2").value="";
 return {web_environment_scope:{environment_ready:true,environment_installed:true}};
};
assert.equal(posts.length,0);assert.equal(builds,0);
for(const m of ["cancel","pending","changed","ready"]){
 mode=m;state.seasonGearTargetIlevel=null;node("trinket2").value="270173";
 await emitControlEvent("start-btn","click");
 if(m!=="ready"){assert.equal(posts.length,0);assert.equal(consents,0);}
}
assert.equal(builds,4);assert.equal(consents,1);assert.equal(posts.length,1);
assert.equal(posts[0][0],"/api/v1/longrun/start");
assert.equal(posts[0][1].payload.installed_manifest_sha256,f.sha);
assert.deepEqual(posts[0][1].payload.controls.trinket_ids,[270175,270173]);
""")

    def test_actual_js_helper_ready_reuse_pending_cancel_no_dps(self):
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        harness=r"""
const fs=require("fs"), assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function explicitOilPreparationRequested()");
const b=raw.indexOf("\nfunction buildRequest()",a);
assert(a>=0 && b>a);
// The real UI now shares nonthrowing ilvl validation between button state
// and first-click preparation; load that actual helper into this isolated test.
const helperA=raw.indexOf("function validTargetIlevel()");
const helperB=raw.indexOf("\nfunction hasRequiredSelections()",helperA);
assert(helperA>=0 && helperB>helperA);
// Load the complete actual preparation dependency chain, not a stub for
// the newly introduced oil predicate. Default-on with NO explicit physical
// ID must still use the normal initial season Build.
const src=raw.slice(helperA,helperB)+"\nlet oilUseIntent=true;\n"+raw.slice(a,b);
assert(!src.includes("/api/v1/longrun/start"));
const factory=Function("field","valueInt","state",
  "verifiedInstalledGearScopeMatchesRun","buildSeasonEnvironment",
  "switchView","setNotice",src+
  "\nreturn {optimizerNeedsSeasonPreparation,prepareSeasonBeforeOptimizerStart};");
const good={web_environment_scope:{environment_ready:true,environment_installed:true}};
const pending={web_environment_scope:{environment_ready:false,environment_installed:false}};
(async()=>{
  let calls=0,views=[],notices=[],response=good,linkReady=true;
  const state={verifiedInstalledBuildFromThisPage:null,ready:false};
  const f=factory(id=>id==="ilevel"?"334":"",
    ()=>334,state,
    (build,ilvl)=>state.ready && build==="12.1.5.70783" && ilvl===334,
    async selected=>{assert.strictEqual(selected,false,
      "default-on without a physical oil ID must use base Build");
      calls++;if(linkReady&&response===good){
      state.ready=true;state.verifiedInstalledBuildFromThisPage="12.1.5.70783";
    }return response;},
    v=>views.push(v),v=>notices.push(v));
  assert.strictEqual(f.optimizerNeedsSeasonPreparation(),true);
  assert.strictEqual(await f.prepareSeasonBeforeOptimizerStart(),true);
  assert.strictEqual(calls,1);assert.strictEqual(views.at(-1),"optimizer");
  assert.strictEqual(await f.prepareSeasonBeforeOptimizerStart(),false);
  assert.strictEqual(calls,1,"same installed build must not rebuild");
  state.ready=false;state.verifiedInstalledBuildFromThisPage=null;
  response=pending;linkReady=false;
  await assert.rejects(f.prepareSeasonBeforeOptimizerStart(),
    /SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
  assert.strictEqual(views.at(-1),"settings");
  response=good;
  await assert.rejects(f.prepareSeasonBeforeOptimizerStart(),
    /SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
  response=null;
  assert.strictEqual(await f.prepareSeasonBeforeOptimizerStart(),true);
  assert.strictEqual(calls,4);
  assert.strictEqual(notices.length,1);
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
    def test_v836_selected_layout_main_start_reuses_or_builds_exact_intent(self):
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function explicitOilPreparationRequested()");
const b=raw.indexOf("\nfunction buildRequest()",a);
const ha=raw.indexOf("function validTargetIlevel()");
const hb=raw.indexOf("\nfunction hasRequiredSelections()",ha);
const ca=raw.indexOf("function installedConsumableScopeMatches(data)");
const cb=raw.indexOf("function renderInstalledFlaskChoices(data)",ca);
assert(ca>=0&&cb>ca);
const src=raw.slice(ha,hb)+"\n"+raw.slice(ca,cb)+"\n"+raw.slice(a,b);
const factory=Function("field","$","valueInt","state","oilUseIntent",
  "verifiedInstalledGearScopeMatchesRun","matchingInstalledGemVariants",
  "reuseVerifiedGemVariant","prepareSelectedExistingEnvironment",
  "buildSeasonEnvironment","switchView","setNotice",src+
  "\nreturn {optimizerNeedsSeasonPreparation,prepareSeasonBeforeOptimizerStart};");
const A="a".repeat(64),B="b".repeat(64);
const base={installed_manifest_sha256:A,socket_total:4,special_gem_id:null};
const expanded={installed_manifest_sha256:B,socket_total:5,special_gem_id:240967};
function run({sockets="5",special="240967",ready=true,active=A,hit=false,
              staleBudget=false,allowed=true,reply="ready"}={}){
  const nodes={},calls=[];
  const $=id=>(nodes[id]??={value:"",checked:false});
  const field=id=>$(id).value;
  $("ilevel").value="334";
  $("season-game-build").value="12.1.5.70961";
  $("season-target-socket-count").value=sockets;
  $("season-existing-special-gem-id").value=special;
  $("season-verified-budget").value=staleBudget?A:"";
  const state={ready,seasonGear:{installed_manifest_sha256:active},
    oilCatalog:{schema:"v113_verified_installed_oil_loadouts_v1",
      game_build:"12.1.5.70961",target_ilevel:334,verified_gem_installs:[base,expanded]},
    verifiedExistingBudget:staleBudget?{}:null,verifiedBaseFlaskInstalls:[]};
  const chosen=()=>field("season-target-socket-count")==="4"?base:expanded;
  const bind=()=>{state.ready=true;state.seasonGear.installed_manifest_sha256=chosen().installed_manifest_sha256;};
  const f=factory(field,$,id=>Number(field(id)),state,false,()=>state.ready,
    ()=>allowed?[chosen()]:[],
    async()=>{calls.push("reuse");if(hit){bind();return true;}return false;},
    async()=>{calls.push("base-budget");return true;},
    async variant=>{calls.push(variant?"selected-build":"base-build");
      if(reply==="cancel")return null;
      if(reply==="ready")bind();
      return {web_environment_scope:{environment_ready:reply==="ready",
                                     environment_installed:reply==="ready"}};
    },()=>{},()=>{});
  return {f,calls,state,$};
}
(async()=>{
  let t=run({staleBudget:true,hit:true});
  assert(t.f.optimizerNeedsSeasonPreparation());
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),true);
  assert.deepStrictEqual(t.calls,["reuse"]);
  assert.equal(t.$("season-verified-budget").value,"");
  assert.equal(t.state.verifiedExistingBudget,null);
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),false);
  assert.deepStrictEqual(t.calls,["reuse"]);
  t=run({ready:false});
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),true);
  assert.deepStrictEqual(t.calls,["reuse","selected-build"]);
  t=run({sockets:"5",special:"",ready:false,reply:"cancel"});
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),true);
  assert.deepStrictEqual(t.calls,["reuse","selected-build"]);
  t=run({active:B,allowed:false,reply:"pending"});
  assert(t.f.optimizerNeedsSeasonPreparation());
  await assert.rejects(t.f.prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
  assert.deepStrictEqual(t.calls,["reuse","selected-build"]);
  t=run({sockets:"4",special:"",active:B,hit:true});
  assert(t.f.optimizerNeedsSeasonPreparation());
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),true);
  assert.deepStrictEqual(t.calls,["reuse"]);
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),false);
  t=run({sockets:"4",special:"",ready:false});
  assert.equal(await t.f.prepareSeasonBeforeOptimizerStart(),true);
  assert.deepStrictEqual(t.calls,["base-build"]);
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_v836_pending_default_oil_does_not_repeat_gem_preparation(self):
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf("function matchingInstalledGemVariants(");
const b=raw.indexOf("\nfunction renderVerifiedGemChoices()",a);
const c=raw.indexOf("function explicitOilPreparationRequested()");
const d=raw.indexOf("\nfunction explicitGemPreparationRequested()",c);
const nodes={},$=id=>nodes[id]??={value:"",checked:false};
const field=id=>$(id).value;
$("spec").value="mage/fire";
const A="a".repeat(64),B="b".repeat(64);
const base={installed_manifest_sha256:A,flask_item_id:1,
 reference_G_track:"general",socket_total:5,special_gem_id:240967,
 selected_oil_item_ids_by_hand:{}};
const oil={...base,installed_manifest_sha256:B,
 selected_oil_item_ids_by_hand:{main_hand:2}};
const state={seasonGear:{installed_manifest_sha256:A},
 oilCatalog:{verified_gem_installs:[base,oil]}};
let verified=false;
const f=Function("field","$","state","installedConsumableScopeMatches",
 "selectedFullVerifiedOil","oilUseIntent",raw.slice(a,b)+"\n"+raw.slice(c,d)+
 "\nreturn matchingInstalledGemVariants;")(field,$,state,()=>true,()=>verified,true);
assert.deepStrictEqual(f(),[]);
assert.deepStrictEqual(f({allowPendingOil:true}),[base]);
$("optimizer-oil-main-id").value="2";
assert.deepStrictEqual(f({allowPendingOil:true}),[]);
verified=true;
assert.deepStrictEqual(f({allowPendingOil:true}),[oil]);
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_real_start_handler_checks_simc_before_any_season_or_dps_work(self):
        """Execute production click handler: invalid SimC cannot spend API/Native."""
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const a=raw.indexOf('$("start-btn").addEventListener("click",');
const b=raw.indexOf('\n  $("resume-btn").addEventListener("click",',a);
assert(a>=0&&b>a);
const source=raw.slice(a,b);
assert(source.indexOf("checkValidity()")<
       source.indexOf("if(await prepareSeasonBeforeOptimizerStart(!equipmentOnly)||equipmentOnly)return;"));
function run(binaryOK,revisionOK,needsSeason) {
  let handler=null;
  const calls={season:0,dps:0,focus:null,view:null,reported:0};
  const fields={
    binary:{checkValidity:()=>binaryOK,
      reportValidity:()=>{calls.reported++;return binaryOK;},
      focus:()=>{calls.focus="binary";}},
    revision:{checkValidity:()=>revisionOK,
      reportValidity:()=>{calls.reported++;return revisionOK;},
      focus:()=>{calls.focus="revision";}},
    "simc-technical-panel":{open:false},
    "simc-auto-prepare-btn":{focus:()=>{calls.focus="auto-prepare";}},
    "filled-result":{hidden:false},"empty-result":{hidden:true},
    "start-btn":{addEventListener:(event,fn)=>{handler=fn;}}
  };
  const $=id=>fields[id];
  const params={
    $,withBusy:cb=>cb(),manualFinalTOrNull:()=>null,
    prepareSeasonBeforeOptimizerStart:async()=>{calls.season++;return needsSeason;},
    switchView:name=>{calls.view=name;},window:{confirm:()=>true},
    api:async()=>{calls.dps++;return {session_id:"mock-only"};},
    buildRequest:()=>({}),markSession:()=>{},setNotice:()=>{},pollOnce:async()=>{}
  };
  new Function(...Object.keys(params),source)(...Object.values(params));
  return {calls,invoke:()=>handler()};
}
(async()=>{
  let t=run(false,true,false);
  await assert.rejects(t.invoke(),/SimulationCraft/);
  assert.deepStrictEqual([t.calls.season,t.calls.dps,t.calls.view,t.calls.focus],
                         [0,0,"settings","auto-prepare"]);
  t=run(true,false,false);
  await assert.rejects(t.invoke(),/SimulationCraft/);
  assert.deepStrictEqual([t.calls.season,t.calls.dps,t.calls.focus],
                         [0,0,"auto-prepare"]);
  t=run(true,true,true);
  await t.invoke();assert.equal(t.calls.season,1);assert.equal(t.calls.dps,0);
  t=run(true,true,false);
  await t.invoke();assert.equal(t.calls.season,1);assert.equal(t.calls.dps,1);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_v925_one_click_prepare_then_dps_only_with_complete_inputs(self):
        node=shutil.which("node")
        if node is None:self.skipTest("node unavailable")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const src=fs.readFileSync(process.argv[1],"utf8");
const cut=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i+a.length);assert(i>=0&&j>i,a);return src.slice(i,j);};
const code="let oilUseIntent=false;oilIntent.setUse=v=>oilUseIntent=v;const selectedFullVerifiedOil=()=>oilIntent.verified?{}:null;"+cut("function selectedInstalledEnvironmentConflict() {","function optimizerNeedsSeasonPreparation()")+
 cut("async function prepareSeasonBeforeOptimizerStart(","function buildRequest()")+
 cut('  $("start-btn").addEventListener("click"','  $("resume-btn").addEventListener("click"');
const nodes={},$=id=>nodes[id]??={value:"",hidden:false,checkValidity:()=>true,reportValidity:()=>true,focus(){}};
const field=id=>$(id).value;
const state={};let ready=false,selected=true,result="ready",calls=[],click;
const oilIntent={use:false,verified:false};
$("start-btn").addEventListener=(name,fn)=>click=fn;
const hasRequiredSelections=()=>!!field("trinket1")&&!!field("trinket2")&&field("trinket1")!==field("trinket2");
const seasonChoice=(group,id)=>group==="trinket"&&[111,222].includes(id);
const prepare=async()=>{
 calls.push("prepare");
 if(result==="cancel")return null;
 if(result==="stale")return {web_environment_scope:{environment_ready:true,environment_installed:true}};
 if(result==="changed")$("trinket1").value="333";
 if(result==="missing")$("trinket2").value="";
 ready=true;
 return selected?true:{web_environment_scope:{environment_ready:true,environment_installed:true}};
};
Function("$","field","state","hasRequiredSelections","seasonChoice","optimizerNeedsSeasonPreparation",
 "explicitSelectedEnvironmentRequested","prepareUserSelectedEnvironment","buildSeasonEnvironment",
 "switchView","setNotice","withBusy","manualFinalTOrNull","buildRequest","window","api","markSession","pollOnce","oilIntent",
 code)($,field,state,hasRequiredSelections,seasonChoice,()=>!ready,()=>selected,prepare,prepare,()=>{},()=>{},
 fn=>fn(),()=>null,()=>{calls.push("validate");return {fixture:true};},
 {confirm(){calls.push("confirm");return result!=="decline";}},
 async(path,init)=>{assert.equal(path,"/api/v1/longrun/start");assert.equal(init.payload.continuous,true);calls.push("dps");return {session_id:"fixture"};},
 ()=>{},async()=>{},oilIntent);
const reset=(mode,opts={})=>{
 ready=false;selected=opts.selected??true;result=mode;calls=[];
 oilIntent.setUse(opts.oil??false);oilIntent.verified=opts.verifiedOil??false;
 state.equipmentPreparationOnly=opts.equipmentOnly??false;
 $("trinket1").value=opts.empty?"":"111";$("trinket2").value=opts.empty?"":"222";
};
(async()=>{
 reset("ready");await click();assert.deepStrictEqual(calls,["prepare","validate","confirm","dps"]);
 calls=[];await click();assert.deepStrictEqual(calls,["validate","confirm","dps"]);
 reset("ready",{selected:false});await click();assert.deepStrictEqual(calls,["prepare","validate","confirm","dps"]);
 reset("ready",{empty:true,selected:false});await click();assert.deepStrictEqual(calls,["prepare"]);
 reset("ready",{oil:true,selected:false});await click();assert.deepStrictEqual(calls,["prepare"],"pending oil stops before DPS validation");
 reset("ready",{oil:true,verifiedOil:true});await click();assert.deepStrictEqual(calls,["prepare","validate","confirm","dps"]);
 reset("ready",{equipmentOnly:true});await click();assert.deepStrictEqual(calls,["prepare"]);
 ready=true;calls=[];await click();assert.deepStrictEqual(calls,[]);
 for(const mode of ["cancel","changed","missing"]){reset(mode);await click();assert.deepStrictEqual(calls,["prepare"]);}
 reset("stale");await assert.rejects(()=>click(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);assert.deepStrictEqual(calls,["prepare"]);
 reset("decline");await click();assert.deepStrictEqual(calls,["prepare","validate","confirm"]);
 console.log("V925_SINGLE_CLICK_PREPARE_THEN_DPS_PASS");
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn("V925_SINGLE_CLICK_PREPARE_THEN_DPS_PASS",p.stdout)

if __name__=="__main__":unittest.main()
