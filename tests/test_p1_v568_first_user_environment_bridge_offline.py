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
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),gear=state.seasonGear;
oilUseIntent=true;
node("season-game-build").value="";
state.verifiedInstalledBuildFromThisPage=null;
state.seasonGearTargetIlevel=null;
const good={web_environment_scope:{environment_ready:true,environment_installed:true}};
const pending={web_environment_scope:{environment_ready:false,environment_installed:false}};
let calls=0,response=good,linkReady=true,notices=[];
setNotice=v=>notices.push(v);
api=async()=>{throw Error("UNEXPECTED_HTTP_OR_DPS");};
buildSeasonEnvironment=async variant=>{
 assert.equal(variant,false,"default-on without physical oil ID uses base Build");
 calls++;
 if(linkReady&&response===good){
   state.seasonGear=gear;state.seasonGearTargetIlevel=334;
   state.verifiedInstalledBuildFromThisPage=f.build;
 }
 return response;
};
assert.equal(optimizerNeedsSeasonPreparation(),true);
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.equal(calls,1);assert.equal(currentView,"optimizer");
assert.equal(await prepareSeasonBeforeOptimizerStart(),false);
assert.equal(calls,1,"same installed build must not rebuild");
state.seasonGearTargetIlevel=null;state.verifiedInstalledBuildFromThisPage=null;
response=pending;linkReady=false;
await assert.rejects(prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
assert.equal(currentView,"settings");
response=good;
await assert.rejects(prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
response=null;
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.equal(calls,4);assert.equal(notices.length,1);
""")

    def test_v836_selected_layout_main_start_reuses_or_builds_exact_intent(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),A=f.sha,B="c".repeat(64);
const base={installed_manifest_sha256:A,socket_total:4,special_gem_id:null};
const expanded={installed_manifest_sha256:B,socket_total:5,special_gem_id:240967};
api=async()=>{throw Error("UNEXPECTED_HTTP_OR_DPS");};
function run({sockets="5",special="240967",ready=true,active=A,hit=false,
              staleBudget=false,allowed=true,reply="ready"}={}){
 const calls=[];
 setFields({"season-game-build":f.build,"season-target-socket-count":sockets,
  "season-existing-special-gem-id":special,"season-verified-budget":staleBudget?A:""});
 state.seasonGear.installed_manifest_sha256=active;
 state.seasonGearTargetIlevel=ready?334:null;
 state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
  target_ilevel:334,verified_gem_installs:[base,expanded]};
 state.verifiedExistingBudget=staleBudget?{}:null;state.verifiedBaseFlaskInstalls=[];
 const chosen=()=>field("season-target-socket-count")==="4"?base:expanded;
 const bind=()=>{state.seasonGearTargetIlevel=334;
   state.seasonGear.installed_manifest_sha256=chosen().installed_manifest_sha256;};
 matchingInstalledGemVariants=()=>allowed?[chosen()]:[];
 reuseVerifiedGemVariant=async()=>{calls.push("reuse");if(hit){bind();return true;}return false;};
 prepareSelectedExistingEnvironment=async()=>{calls.push("base-budget");return true;};
 buildSeasonEnvironment=async variant=>{
  calls.push(variant?"selected-build":"base-build");
  if(reply==="cancel")return null;
  if(reply==="ready")bind();
  return {web_environment_scope:{environment_ready:reply==="ready",environment_installed:reply==="ready"}};
 };
 return calls;
}
let calls=run({staleBudget:true,hit:true});
assert(optimizerNeedsSeasonPreparation());
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.deepEqual(calls,["reuse"]);
assert.equal(field("season-verified-budget"),"");
assert.equal(state.verifiedExistingBudget,null);
assert.equal(await prepareSeasonBeforeOptimizerStart(),false);
assert.deepEqual(calls,["reuse"]);
calls=run({ready:false});
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.deepEqual(calls,["reuse","selected-build"]);
calls=run({sockets:"5",special:"",ready:false,reply:"cancel"});
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.deepEqual(calls,["reuse","selected-build"]);
calls=run({active:B,allowed:false,reply:"pending"});
assert(optimizerNeedsSeasonPreparation());
await assert.rejects(prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
assert.deepEqual(calls,["reuse","selected-build"]);
calls=run({sockets:"4",special:"",active:B,hit:true});
assert(optimizerNeedsSeasonPreparation());
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.deepEqual(calls,["reuse"]);
assert.equal(await prepareSeasonBeforeOptimizerStart(),false);
calls=run({sockets:"4",special:"",ready:false});
assert.equal(await prepareSeasonBeforeOptimizerStart(),true);
assert.deepEqual(calls,["base-build"]);
""")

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
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.token="fixture";
registerHandlers();
let ready=false,selected=true,result="ready",calls=[],verifiedOil=false;
optimizerNeedsSeasonPreparation=()=>!ready;
explicitSelectedEnvironmentRequested=()=>selected;
selectedFullVerifiedOil=()=>verifiedOil?{}:null;
const prepare=async()=>{
 calls.push("prepare");
 if(result==="cancel")return null;
 if(result==="stale")return {web_environment_scope:{environment_ready:true,environment_installed:true}};
 if(result==="changed")node("trinket1").value="333";
 if(result==="missing")node("trinket2").value="";
 ready=true;
 return selected?true:{web_environment_scope:{environment_ready:true,environment_installed:true}};
};
prepareUserSelectedEnvironment=prepare;buildSeasonEnvironment=prepare;
withBusy=fn=>fn();
buildRequest=()=>{calls.push("validate");return {fixture:true};};
window.confirm=()=>{calls.push("confirm");return result!=="decline";};
api=async(path,init)=>{assert.equal(path,"/api/v1/longrun/start");
 assert.equal(init.payload.continuous,true);calls.push("dps");return {session_id:"fixture"};};
markSession=()=>{};pollOnce=async()=>{};
const click=()=>emitControlEvent("start-btn","click");
const reset=(mode,opts={})=>{
 ready=false;selected=opts.selected??true;result=mode;calls=[];
 oilUseIntent=opts.oil??false;verifiedOil=opts.verifiedOil??false;
 state.equipmentPreparationOnly=opts.equipmentOnly??false;
 node("trinket1").value=opts.empty?"":"270175";node("trinket2").value=opts.empty?"":"270173";
};
reset("ready");await click();assert.deepEqual(calls,["prepare","validate","confirm","dps"]);
calls=[];await click();assert.deepEqual(calls,["validate","confirm","dps"]);
reset("ready",{selected:false});await click();assert.deepEqual(calls,["prepare","validate","confirm","dps"]);
reset("ready",{empty:true,selected:false});await click();assert.deepEqual(calls,["prepare"]);
reset("ready",{oil:true,selected:false});await click();assert.deepEqual(calls,["prepare"]);
reset("ready",{oil:true,verifiedOil:true});await click();assert.deepEqual(calls,["prepare","validate","confirm","dps"]);
reset("ready",{equipmentOnly:true});await click();assert.deepEqual(calls,["prepare"]);
ready=true;calls=[];await click();assert.deepEqual(calls,[]);
for(const mode of ["cancel","changed","missing"]){reset(mode);await click();assert.deepEqual(calls,["prepare"]);}
reset("stale");await assert.rejects(click(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);assert.deepEqual(calls,["prepare"]);
reset("decline");await click();assert.deepEqual(calls,["prepare","validate","confirm"]);
""")

if __name__=="__main__":unittest.main()
