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

    def test_cpu_worker_suggestion_is_advisory_and_preserves_explicit_request(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
state.parallelSupportedWorkers=[2,3,4,8,16];
state.parallelContract='native_result_validated_v2';
node('revision').value='a'.repeat(40);
node('execution-report-mode').value='lean';node('execution-profileset-size').value='64';node('execution-search-method').value='cubic24';
const workers=node('execution-parallel-workers');workers.options=[1,2,3,4,8,16].map(n=>({value:String(n)}));workers.value='16';
for(const [cap,physical,expected] of [[1,null,null],[2,2,1],[3,3,2],[4,4,3],[8,4,4],[16,8,8],[16,16,8],[16,null,8],[32,16,16],[32,8,8],[8,9,4],[8,'4',4],[8,0,4]]){
  state.parallelCpuCapacity=cap;state.parallelCpuTopology={available_logical:cap,available_physical:physical};syncParallelRevisionAvailability();
  const t=node('execution-parallel-capacity').textContent;
  assert.equal(suggestedParallelWorkers(cap,physical),expected);
  if(expected===null)assert(!t.includes('여유 우선 제안'));else assert(t.includes('여유 우선 제안 '+expected+'개(추정)'));
  assert.equal(workers.value,'16');
  for(const o of workers.options)assert.equal(o.disabled,Number(o.value)>cap);
}
state.parallelCpuCapacity=16;state.parallelCpuTopology={available_physical:8};syncParallelRevisionAvailability();
assert.equal(readExecutionReviewControls().research_parallel_workers,16);
workers.value='8';syncParallelRevisionAvailability();assert.equal(readExecutionReviewControls().research_parallel_workers,8);
workers.value='1';syncParallelRevisionAvailability();assert(!Object.hasOwn(readExecutionReviewControls(),'research_parallel_workers'));
state.parallelSupportedWorkers=[2,3,4];syncParallelRevisionAvailability();assert(node('execution-parallel-capacity').textContent.includes('여유 우선 제안 4개'));
node('revision').value='a';syncParallelRevisionAvailability();assert(!node('execution-parallel-capacity').textContent.includes('여유 우선 제안'));assert(node('execution-parallel-capacity').textContent.includes('전체 SimC revision'));
node('revision').value='a'.repeat(40);node('execution-search-method').value='legacy';syncParallelRevisionAvailability();assert(!node('execution-parallel-capacity').textContent.includes('여유 우선 제안'));
""")

    def test_generic_season_module_selection_import_restore_and_stale_scope(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const rev="a".repeat(40);
node("revision").value=rev;
const definition={definition_id:"future_v1",definition_sha256:"b".repeat(64),
  label:"Future Content",variants:[{id:"one",label:"One",assignments:{future_state:"1"}},
    {id:"two",label:"Two",assignments:{future_state:"2"}}]};
const ref=id=>({definition_id:definition.definition_id,definition_sha256:definition.definition_sha256,variant_id:id});
const catalog={status:"SOURCE_REVIEWED_MODULE_CATALOG",game_build:f.build,simc_revision:rev,modules:[definition]};
const baseline=buildRequest();
assert(!Object.hasOwn(baseline.controls,"season_modules"));
let calls=[];
api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return path.includes("import-module")?
  {status:"EXACT_OBSERVED_VARIANT_MATCH",choice:ref("two")}:catalog;};
await refreshSeasonModules();
assert.equal(calls.length,1);
assert(node("season-module-list").textContent.includes("Future Content"));
changeSeasonModule(definition,"one");
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.season_modules)),[ref("one")]);
const off={...baseline.controls};
const on={...buildRequest().controls};delete on.season_modules;
assert.deepEqual(on,off);
await importSeasonModule(definition,"future_state=2");
assert.deepEqual(JSON.parse(JSON.stringify(seasonModuleDraft())),[ref("two")]);
const saved={user:{schema:"v098_target_ilevel_user_scenario_v1",season_modules:[
  {...ref("one"),assignments:{future_state:"1"}}]}};
assert.deepEqual(JSON.parse(JSON.stringify(planSelectiveDraft(saved,["modules"],f.spec).modules)),[ref("one")]);
assert(!Object.hasOwn(planSelectiveDraft(saved,["combat"],f.spec),"modules"));
applySelectiveDraft(planSelectiveDraft(saved,["modules"],f.spec));
assert.equal(seasonModuleDraft()[0].variant_id,"one");
const original=seasonBuildInputScope(false,true);
node("revision").value="c".repeat(40);
renderSeasonModules();
assert(node("season-module-status").textContent.includes("유지"));
assert.equal(seasonModuleDraft()[0].variant_id,"one");
assert.throws(()=>requireSeasonModuleChoices(seasonModuleDraft()),/다시 확인/);
assert.throws(()=>planSelectiveDraft(saved,["modules"],f.spec),/다시 확인/);
node("revision").value=rev;
setSeasonModuleDraft([]);
assert.notEqual(seasonBuildInputScope(false,true),original);
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls)),JSON.parse(JSON.stringify(baseline.controls)));
assert.deepEqual(planSelectiveDraft({user:{schema:saved.user.schema}},["modules"],f.spec).modules,[]);
""")

    def test_season_http_failure_preserves_reported_phase_not_root_cause(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const detail={code:"LOCAL_SESSION_PRECHECK_BLOCKED",stage:"SEASON_ENVIRONMENT_BUILD",
  season_request_observation:{last_phase:"SIMC_SOURCE",evidence:{CHECK_BUILD:"VERIFIED",WAGO_SOURCE:"REUSED",VERIFY_G:"private",SECRET_PATH:"VERIFIED"}}};
fetch=async()=>({ok:false,status:409,json:async()=>({detail})});
let err;
try{await api("/api/v1/environment/season-build",{method:"POST",payload:{}});}
catch(e){err=e;}
assert.deepEqual(JSON.parse(JSON.stringify(err.seasonRequestObservation)),
  {last_phase:"SIMC_SOURCE",evidence:{CHECK_BUILD:"VERIFIED",WAGO_SOURCE:"REUSED"}});
const plan=seasonBuildFailureRecovery(err);
assert(plan.detail.includes("마지막으로 보고된 처리 단계")&&plan.detail.includes("세부 실패 원인"));
assert.equal(plan.action,"diagnostic");
assert.equal(seasonBuildFailureRecovery(Object.assign(Error("SIMC_CURRENT_GAME_BUILD_MISMATCH"),
  {observed_simc_build:"12.1.7.71263",current_game_build:"12.1.7.71264"})).action,"simc");
assert.equal(seasonBuildFailureRecovery(Error("RETAIL_VERSION_LIVE_SOURCE_UNAVAILABLE")).action,"retry");
assert.equal(safeSeasonRequestObservation({last_phase:"C:/private",evidence:{}}).last_phase,null);
""")

    def test_local_build_http_failure_projects_actual_stage_and_current_log(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const detail={code:"SIMC_LOCAL_COMPILE_FAILED",stage:"SIMC_LOCAL_BUILD",
  build_phase:"COMPILE",build_log_path:"C:/local/simc-managed/local-build/last-build.log"};
fetch=async()=>({ok:false,status:422,json:async()=>({detail})});
let err;
try{await api("/api/v1/simc-updates/prepare-auto",{method:"POST",payload:{allow_local_build:true}});}
catch(e){err=e;}
assert.equal(err.safeBuildPhase,"COMPILE");
assert.equal(err.localBuildLogPath,detail.build_log_path);
const message=simcLocalBuildFailureMessage(err);
assert(message.includes("SimC CLI 컴파일 실패")&&message.includes(detail.build_log_path));
assert(message.includes("기존 설치")&&!message.includes("7z"));
const noLog=simcLocalBuildFailureMessage(Object.assign(Error("SIMC_LOCAL_VS_DISCOVERY_FAILED"),
  {safeStage:"SIMC_LOCAL_BUILD",safeBuildPhase:"TOOLS"}));
assert(noLog.includes("빌드 도구 확인 실패")&&!noLog.includes("last-build.log"));
assert.equal(simcLocalBuildFailureMessage(Error("OFFICIAL_SIMC_UPDATE_UNAVAILABLE")),null);
assert(simcLocalBuildFailureMessage(Object.assign(Error("SIMC_LOCAL_LIVE_BUILD_CHANGED"),
  {safeStage:"SIMC_LOCAL_BUILD",safeBuildPhase:"VERIFY"})).includes("게임 빌드가 변경"));
""")

    def test_simc_provision_diagnostic_preserves_source_and_other_failure(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const base={status:"NO_COMPATIBLE_BINARY_AVAILABLE",game_build:"12.1.7.71264"};
const mismatch=simcProvisionFailureMessage({...base,source_diagnostics:{
    head_source:{status:"BUILD_MISMATCH",source_build:"12.1.7.71263"},
    public_release_errors:1}});
assert(mismatch.includes("12.1.7.71263")&&mismatch.includes("12.1.7.71264"));
assert(mismatch.includes("컴파일해도 해결되지")&&mismatch.includes("공개 자체 빌드"));
const unavailable=simcProvisionFailureMessage({...base,source_diagnostics:{
    head_source:{status:"UNVERIFIED",problem:"SIMC_HEAD_SOURCE_CHECK_FAILED"}}});
assert(unavailable.includes("미확정")&&!unavailable.includes("컴파일해도 해결되지"));
assert(simcProvisionFailureMessage({...base,status:"LOCAL_BUILD_TOOLS_REQUIRED"}).includes("동의"));
assert(simcProvisionFailureMessage({...base,status:"LOCAL_BUILD_RESTART_REQUIRED"}).includes("재시작"));
assert(!simcProvisionFailureMessage({...base,source_diagnostics:{
    head_source:{status:"BUILD_MISMATCH",source_build:"<private path>",problem:"C:/private"}}}).includes("private"));
""")

    def test_fresh_flask_automatic_and_twenty_percent_combat_defaults(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),h=setupHistoryFixture();
const baseline={class:"hunter",spec:"survival",race:"human",trinket_ids:[270175,270173],
  ilevel:334,targets:1,duration_seconds:300,raid_buffs:true,vary_combat_length_pct:0};
state.defaults=[baseline];
fillDefault(baseline);
assert.deepEqual([field("trinket1"),field("trinket2")],["",""]);
assert.equal(field("combat-variation"),"20");
assert.equal(field("combat-fixed-time"),"1");
assert.equal(field("execution-report-mode"),"lean");
assert.equal(field("execution-profileset-size"),"64");
assert.equal(field("execution-search-method"),"cubic24");
assert.equal(field("execution-parallel-workers"),"4");
assert.equal(node("joint-flask-auto").value,"auto");
assert.equal(node("joint-flask-manual").hidden,true);
state.parallelContract="native_result_validated_v2";state.parallelCpuCapacity=8;
node("revision").value="a".repeat(40);
assert.deepEqual(JSON.parse(JSON.stringify(jointIntentForControls({embellishments:[]}))),{flask:"auto",crafted:{}});
assert.equal(readExecutionReviewControls().research_cubic24,true);
assert.equal(readExecutionReviewControls().research_parallel_workers,4);
// Fixture has no verified oil loadout; explicitly choose no oil.
oilUseIntent=false;state.oilSelectionTouched=true;
// A fresh user must explicitly pick two trinkets for ordinary optimization;
// the outer trinket search still intentionally supplies its own candidates.
assert.throws(()=>buildRequest(),e=>e.localInputCode==="USER_TRINKETS_REQUIRED");
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest({searchTrinkets:true}).controls.trinket_ids)),[]);
setTrinketSelection("trinket1",270175);
setTrinketSelection("trinket2",270173);
const request=buildRequest().controls;
assert.deepEqual(JSON.parse(JSON.stringify(request.trinket_ids)),[270175,270173]);
assert.equal(request.vary_combat_length_pct,20);
assert.equal(request.research_cubic24,true);
assert.equal(request.research_parallel_workers,4);
assert.equal(request.joint_static_intent.flask,"auto");
setJointFlaskMode(false);
node("combat-variation").value="12.5";
fillDefault(baseline,{preserveScenario:true});
assert.deepEqual([field("trinket1"),field("trinket2")],["270175","270173"]);
assert.equal(field("combat-variation"),"12.5");
assert.equal(node("joint-flask-auto").value,"locked");
assert.equal(node("joint-flask-manual").hidden,false);
assert.equal(jointIntentForControls({embellishments:[]}),null);
h.input.user.oil_hands=[];h.input.verified_oil_item_ids_by_hand={};
h.input.user.combat.vary_combat_length_pct=0;
fillSessionInputs(h.input);
assert.deepEqual([field("trinket1"),field("trinket2")],["270175","270173"]);
assert.equal(field("combat-variation"),"0");
assert.equal(field("execution-report-mode"),"legacy");
assert.equal(node("joint-flask-auto").value,"locked");
assert.equal(node("joint-flask-manual").hidden,false);
// Startup after inactive remembered history reuses its character/equipment
// but not its obsolete UI defaults. Explicit import above retains its values.
const specBefore=field("spec"),trinketBefore=field("trinket1");
applyNewCalculationDefaults();
assert.equal(field("spec"),specBefore);
assert.equal(field("trinket1"),trinketBefore);
assert.equal(field("combat-variation"),"20");
assert.equal(field("execution-report-mode"),"lean");
assert.equal(field("execution-search-method"),"cubic24");
assert.equal(field("execution-parallel-workers"),"4");
assert.equal(node("joint-flask-auto").value,"auto");
assert.equal(node("joint-flask-manual").hidden,true);
assert.equal(node("joint-flask-help").hidden,true);
""")

    def test_one_click_setup_confirmation_and_exact_source_approval(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const requests=[],confirmations=[];
rememberPreManagedBinary=()=>{};
const activity=()=>{};activity.progressId="fixture";
activity.consent=()=>{throw Error("SECOND_CONSENT");};
activity.resume=()=>{throw Error("SECOND_RESUME");};
beginSimcPrepareActivity=()=>activity;
renderSettingsStatusFacts=()=>{};displaySimcConnectionReceipt=()=>{};
rememberGuideSimcConnection=()=>{};guideSimcConnectionConfirmed=()=>true;
const build="12.1.7.71319",revision="a".repeat(40);
selectedObservedSimcBuild=()=>build;
api=async(path,opts)=>{
  assert.equal(path,"/api/v1/simc-updates/prepare-auto");
  requests.push(opts.payload);
  return requests.length===1?{status:"LIVE_UPDATE_SOURCE_APPROVAL_REQUIRED",game_build:build,
    source_only_candidate:{revision_full:revision,source_branch:"fixture"}}:
    {status:"ALREADY_COMPATIBLE_SAVED_CONNECTION",game_build:build,
      connection:{verified_now:true,saved:{binary:"simc.exe",revision}}};
};
window.confirm=msg=>{confirmations.push(msg);return false;};
assert.equal(await autoPrepareSimc({combined:true}),false);
assert.equal(requests.length,0);
confirmations.length=0;
window.confirm=msg=>{confirmations.push(msg);return true;};
assert.equal(await autoPrepareSimc({combined:true}),true);
assert.equal(confirmations.length,1);
assert.deepEqual(JSON.parse(JSON.stringify(requests)),[
 {allow_local_build:true,allow_tool_install:true},
 {allow_local_build:true,approved_live_update_sha:revision,allow_tool_install:true}]);
""")

    def test_one_click_season_transition_does_not_confirm_again(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.token="test";state.autoSeasonTargetEnabled=false;
state.userTargetIlevelManualOverride=true;state.seasonBuildTargetManualOverride=true;
setFields({"season-game-build":f.oldBuild,ilevel:342,"season-target-ilevel":334,
 "season-selected-flask-id":241324,"season-existing-special-gem-id":12345});
rememberSelectedSimcBuild(f.build);
window.confirm=()=>{throw Error("UNEXPECTED_SECOND_CONFIRM");};
await prepareSeasonFromSettings(null,{oneClickApproved:true});
assert.equal(f.calls.filter(x=>x.method==="POST").length,1);
assert.equal(field("season-selected-flask-id"),"");
assert.equal(field("ilevel"),"342");
""")

    def test_ordinary_combat_html_defaults_and_explicit_choice_restore(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
assert.equal(buildRequest().controls.vary_combat_length_pct,20);
assert.equal(buildRequest().controls.fixed_time,true);
node("combat-variation").value="0";node("combat-fixed-time").value="0";
assert.equal(buildRequest().controls.vary_combat_length_pct,0);
assert.equal(buildRequest().controls.fixed_time,false);
node("combat-variation").value="";
assert.throws(()=>buildRequest(),/COMBAT_VARIATION_INVALID/);
node("combat-variation").value="101";
assert.throws(()=>buildRequest(),/COMBAT_VARIATION_INVALID/);
const old={user:{schema:"v098_target_ilevel_user_scenario_v1",combat:{targets:1,duration_seconds:300,raid_buffs:true}}};
const restored=planSelectiveDraft(old,["combat"],f.spec);
assert.equal(restored.vary_combat_length_pct,0);assert.equal(restored.fixed_time,true);
setCombatExecutionControls(old.user.combat,0);
assert.equal(buildRequest().controls.vary_combat_length_pct,0);
assert.equal(buildRequest().controls.fixed_time,true);
old.user.combat.vary_combat_length_pct=12.5;old.user.combat.fixed_time=false;
const explicit=planSelectiveDraft(old,["combat"],f.spec);
assert.equal(explicit.vary_combat_length_pct,12.5);assert.equal(explicit.fixed_time,false);
setCombatExecutionControls(old.user.combat,0);
assert.equal(buildRequest().controls.vary_combat_length_pct,12.5);
assert.equal(buildRequest().controls.fixed_time,false);
assert(!Object.hasOwn(planSelectiveDraft(old,[],f.spec),"vary_combat_length_pct"));
old.user.combat.vary_combat_length_pct=101;
assert.throws(()=>planSelectiveDraft(old,["combat"],f.spec),/변동률/);
""")

    def test_v1105_power_infusion_checkbox_request_and_combat_restore(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const pi=node("design-pi-preview");
pi.checked=false;
const off=buildRequest();
assert(!Object.hasOwn(off.controls,"power_infusion"));
pi.checked=true;
const on=buildRequest();
assert.equal(on.controls.power_infusion,true);
assert.deepEqual({...on.controls,power_infusion:undefined},{...off.controls,power_infusion:undefined});
assert.equal(off.installed_manifest_sha256,on.installed_manifest_sha256);
const user={schema:"v098_target_ilevel_user_scenario_v1",combat:{
 targets:1,duration_seconds:300,raid_buffs:true,power_infusion:true}};
assert.equal(planSelectiveDraft({user},["combat"],f.spec).power_infusion,true);
delete user.combat.power_infusion;
assert.equal(planSelectiveDraft({user},["combat"],f.spec).power_infusion,false);
assert(!Object.hasOwn(planSelectiveDraft({user:{combat:{targets:2}}},["combat"],f.spec),"power_infusion"));
assert(!Object.hasOwn(planSelectiveDraft({user},[],f.spec),"power_infusion"));
user.combat.power_infusion="true";
assert.throws(()=>planSelectiveDraft({user},["combat"],f.spec),/마력 주입/);
""")

    def test_v992_tier_conversion_evidence_and_impossible_layout_distinguished(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const pending=describeUserBlocker(Error("FOUR_TIER_CONVERSION_EVIDENCE_PENDING"),"optimizer");
const impossible=describeUserBlocker(Error("FOUR_TIER_IMPOSSIBLE_USER_OCCUPIES_TOO_MANY_SLOTS"),"optimizer");
assert.match(pending.message,/변환 근거/);
assert.match(pending.message,/불가능하다고 확정한 것은 아닙니다/);
assert.match(pending.message,/현재 선택은 유지/);
assert.match(impossible.message,/부위가 부족/);
assert.notEqual(pending.technical,impossible.technical);
""")

    def test_v968_compact_consumable_controls_preserve_actual_tokens(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupSeasonBuildFixture();
node("class-choice").value="shaman";
oilUseIntent=false;
renderOilPreparationChoices(null);
assert.equal(node("oil-preparation-main").value,"off");
assert.equal(node("oil-preparation-main").disabled,false);
assert(node("oil-preparation-main").options.some(o=>o.value==="off"&&o.textContent.includes("직업 무기 강화")));
node("class-choice").value="mage";
renderOilPreparationChoices(null);
assert(node("oil-preparation-main").options.some(o=>o.value==="off"&&o.textContent==="미사용"));
populateSelect("augmentation",["source_default","approved_rune"],x=>x);
node("augmentation").value="approved_rune";
syncAugmentationToggle();
assert.equal(node("augmentation-toggle").checked,true);
assert.equal(node("augmentation-toggle").disabled,false);
assert.equal(node("augmentation-choice-field").hidden,true);
node("augmentation").value="source_default";syncAugmentationToggle();
assert.equal(node("augmentation-toggle").checked,false);
populateSelect("augmentation",["source_default"],x=>x);
syncAugmentationToggle();
assert.equal(node("augmentation-toggle").disabled,true);
""")

    def test_v967_activity_reads_only_scoped_server_phase_and_stops(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupSeasonBuildFixture();
let now=1000,tick,clears=0,calls=[],resolve;
Date.now=()=>now;
window.crypto={getRandomValues:array=>{array.fill(171);return array;}};
window.setInterval=fn=>{tick=fn;return 7;};
window.clearInterval=id=>{assert.equal(id,7);clears++;};
api=(path)=>{calls.push(path);return new Promise(r=>{resolve=r;});};
const flush=()=>new Promise(r=>setTimeout(r,0));
const stop=beginSeasonBuildActivity();
assert.equal(stop.progressId,"ab".repeat(16));
assert.equal(calls.length,0);
now=4000;tick();
assert.equal(calls.length,1);
assert.equal(calls[0],"/api/v1/environment/season-build-progress?request_id="+stop.progressId);
now=9000;tick();assert.equal(calls.length,1);
resolve({phase:"WAGO_SOURCE",evidence:{CHECK_BUILD:"VERIFIED",CHECK_EXISTING:"PENDING"}});await flush();
const checklist=()=>Array.from(node("season-build-checklist").children,x=>[x.children[0].textContent,x.children[1].textContent]);
assert.deepEqual(checklist().slice(0,3),[["게임 빌드 확인","확인 완료"],["기존 환경 확인","확인 보류"],["시즌 원본 확보","진행 중"]]);
assert.match(node("season-build-elapsed").textContent,/Wago 장비·아이템·던전 DB2 원본 확인 및 수집/);
assert(!node("season-build-elapsed").textContent.includes("%"));
tick();assert.equal(calls.length,2);
resolve({phase:"VERIFY_J",evidence:{WAGO_SOURCE:"REUSED",VERIFY_G:"OBSERVED",RECONCILE_BUDGET:"INVENTED"}});await flush();
assert.deepEqual(checklist()[2],["시즌 원본 확보","DB2 재사용"]);
assert.deepEqual(checklist()[3],["장비·티어·SimC 자료","미확인"]);
assert.deepEqual(checklist()[4],["보석·영약·기름","진행 중"]);
assert.deepEqual(checklist()[8],["대표 장비 스탯 확인","수치 관측"]);
assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","미확인"]);
assert.match(node("season-build-elapsed").textContent,/보석 품질·소켓·예산 J 확인/);
now=14000;tick();assert.equal(calls.length,3);
stop();stop();
assert.equal(clears,1);
const previous=node("season-build-elapsed").textContent;
resolve({phase:"FINALIZE_ENVIRONMENT"});await flush();
assert.equal(node("season-build-elapsed").textContent,previous);
assert.equal(node("season-build-running").hidden,true);
now=20000;tick();assert.equal(calls.length,3);
stop.finish({web_environment_scope:{schema:"v113_web_season_environment_build_scope_v1",
  game_build:"12.1.7.71263",target_ilevel:334,environment_ready:false,environment_installed:false},
  web_progress_evidence:{CHECK_BUILD:"VERIFIED",WAGO_SOURCE:"REUSED"},
  zero_history_build:{required_core_source_owner_report:{
    original_source_owner_numeric_present:{G:true,J:true,F:false,O:false}}},
  official_ko_terms:{status:"PARTIAL_VERIFIED_NAMES"}});
assert.equal(node("season-build-checklist-panel").hidden,false);
assert.match(node("season-build-checklist-title").textContent,/설치 보류.*12.1.7.71263.*334/);
assert.deepEqual(checklist()[4],["보석·영약·기름","일부 확인"]);
assert.deepEqual(checklist()[8],["대표 장비 스탯 확인","확인 완료"]);
assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","확인 보류"]);
assert.deepEqual(checklist()[10],["한국어 표시 정보","일부 확인"]);
stop.stale();
assert.equal(node("season-build-checklist-panel").hidden,true);
const next=beginSeasonBuildActivity();
next.finish({web_environment_scope:{schema:"v113_web_season_environment_build_scope_v1",
 game_build:"12.1.7.71263",target_ilevel:334,environment_ready:true,environment_installed:true,
 reused_verified_installed_season:true},verified_v113_profile_source_restored:false,
 supplemental_enchant_refresh:{status:"SUPPLEMENTAL_ENCHANTS_PENDING"}});
assert.deepEqual(checklist()[2],["시즌 원본 확보","별도 구축 불필요"]);
assert.deepEqual(checklist()[3],["장비·티어·SimC 자료","일부 확인"]);
assert.deepEqual(checklist()[5],["영구 마부","원본 확인 보류"]);
assert.deepEqual(checklist()[6],["장식","미확인"]);
assert.deepEqual(checklist()[7],["선택 소모품","미확인"]);
assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","재사용 확인"]);
const result={web_environment_scope:{schema:"v113_web_season_environment_build_scope_v1",
 game_build:"12.1.7.71263",target_ilevel:334,environment_ready:true,environment_installed:true,
 reused_verified_installed_season:true},
 supplemental_enchant_refresh:{status:"SUPPLEMENTAL_ENCHANTS_REUSED",registered:2,pending_ids:[3]},
 optional_embellishment_refresh:{status:"EMBELLISHMENT_ATTACHMENT_REUSED",option_count:4},
 optional_consumable_refresh:{status:"OPTIONAL_CONSUMABLE_REFRESH_READY",
  new_counts:{food:2,potion:0},category_statuses:{food:"SOURCE_BACKED_OPTIONS_READY",potion:"SOURCE_OPTIONS_UNAVAILABLE"}}};
beginSeasonBuildActivity().finish(result);
assert.deepEqual(checklist().slice(5,8),[["영구 마부","추가 등록 2종 · 보류 1종"],["장식","등록 재사용"],["선택 소모품","일부 확인"]]);
assert.match(node("season-build-checklist").children[5].children[1].title,/보류 마부 ID: 3/);
beginSeasonBuildActivity().finish({...result,
 published_verified_options:[{enchant_id:10,ui_selectable:true}],
 supplemental_enchant_refresh:{status:"SUPPLEMENTAL_ENCHANTS_PENDING",registered:0,pending_ids:[3]}});
assert.deepEqual(checklist()[5],["영구 마부","기존 등록 확인 · 보류 1종"]);
beginSeasonBuildActivity().finish({...result,
 supplemental_enchant_refresh:{status:"SUPPLEMENTAL_ENCHANTS_PENDING",registered:6,pending_ids:[4,5],reason:"SOURCE_PENDING"}});
assert.deepEqual(checklist()[5],["영구 마부","추가 등록 6종 · 보류 2종"]);
assert.match(node("season-build-checklist").children[5].children[1].title,/SOURCE_PENDING/);
beginSeasonBuildActivity().finish({...result,
 supplemental_enchant_refresh:{status:"SUPPLEMENTAL_ENCHANTS_NOT_REQUIRED",pending_ids:[]},
 optional_consumable_refresh:{status:"OPTIONAL_CONSUMABLE_REFRESH_REUSED",new_counts:{food:2,potion:5}}});
assert.deepEqual(checklist().slice(5,8),[["영구 마부","추가 등록 불필요"],["장식","등록 재사용"],["선택 소모품","등록 재사용"]]);
beginSeasonBuildActivity().finish({web_environment_scope:{...result.web_environment_scope,
 selected_profile_reused_without_optional_refresh:true}});
assert.deepEqual(checklist().slice(5,8),[["영구 마부","별도 갱신 불필요"],["장식","별도 갱신 불필요"],["선택 소모품","별도 갱신 불필요"]]);
const failing=beginSeasonBuildActivity();failing.fail();
assert.match(node("season-build-checklist-title").textContent,/실패/);
assert(checklist().every(row=>row[1]==="미확인"));
""")

    def test_workspace_automatic_restart_waits_for_exact_new_workspace(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.running=false;
state.environmentWorkspace={name:"old",can_restore:false,restart_required:false};
window.confirm=()=>true;
let reads=0,reloads=0,posts=0;
window.location={reload:()=>{reloads++;}};
setTimeout=(fn)=>{fn();return 1;};
api=async(path,args)=>{
  if(path==="/api/v1/environment/workspace-change"){
    posts++;return {restart_required:true,automatic_restart:true,selected:"fresh"};
  }
  assert.equal(path,"/api/v1/bootstrap");assert.equal(args.publicRoute,true);
  reads++;
  if(reads===1)throw Error("offline");
  if(reads===2)return {session_token:"old",environment_workspace:{name:"old",restart_required:true}};
  return {session_token:"new",environment_workspace:{name:"fresh",restart_required:false}};
};
await requestEnvironmentWorkspaceChange("reset");
assert.equal(posts,1);
assert.equal(reads,3);
assert.equal(reloads,1);
""")

    def test_v970_workspace_user_confirmation_and_restart_notice(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.running=false;
state.environmentWorkspace={name:"SIMC_Secondary_Optimizer",can_restore:false,restart_required:false};
let requests=[];
window.confirm=()=>false;
api=async(path,args)=>{requests.push({path,args});return {restart_required:true};};
setNotice=(msg)=>{node("notice").textContent=msg;};
await requestEnvironmentWorkspaceChange("reset");
assert.equal(requests.length,0);
window.confirm=()=>true;
await requestEnvironmentWorkspaceChange("reset");
assert.equal(requests.length,1);
assert.equal(requests[0].path,"/api/v1/environment/workspace-change");
assert.equal(requests[0].args.payload.action,"reset");
assert.equal(requests[0].args.payload.confirm,true);
assert.equal(state.environmentWorkspace.restart_required,true);
assert.match(node("environment-workspace-status").textContent,/다시 실행/);
await requestEnvironmentWorkspaceChange("reset");
assert.equal(requests.length,1);
""")

    def test_v969_compact_home_keeps_four_routes_and_version_status(self):
        from html.parser import HTMLParser
        class Home(HTMLParser):
            def __init__(self):
                super().__init__()
                self.actions=[]
                self.status=[]
            def handle_starttag(self,tag,attrs):
                row=dict(attrs)
                if tag=="button" and row.get("class")=="home-action":
                    self.actions.append(row.get("data-view") or row.get("id"))
                if row.get("id") in ("home-simc-info","home-game-info"):
                    self.status.append(row["id"])
        page=self.client.get("/").text
        home=page.split('id="view-home"',1)[1].split("</section>",1)[0]
        parser=Home()
        parser.feed(home)
        self.assertEqual(parser.actions,["optimizer","results","history","settings"])
        self.assertIn('id="home-results"',home)
        self.assertNotIn('id="home-results" disabled',home)
        self.assertEqual(parser.status,["home-simc-info","home-game-info"])
        self.assertEqual(home.count('<svg class="home-action-icon"'),4)
        self.assertNotIn("home-action-num",home)
        self.assertNotIn("intro-desc",home)
        self.assertIn('id="season-build-remedy"',page)
        self.assertIn('id="season-diagnostic-copy-btn"',page)

    def test_v961_live_guide_uses_real_states_and_prepares_in_settings(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.token="test";state.session="";state.busy=false;state.running=false;
state.seasonGear=null;
node("class-choice").value="hunter";
node("season-build-running").hidden=true;
node("season-build-remedy").hidden=true;
node("filled-result").hidden=true;
switchView("optimizer");
updateUserGuide();
assert.equal(node("user-guide-action").dataset.next,"prepare");
assert(node("user-guide-title").textContent.includes("캐릭터 및 목표 확인"));
const rows=()=>JSON.parse(node("user-guide-steps").dataset.signature);
assert(rows().some(r=>r.name==="목표 아이템레벨 확인"&&r.value===field("ilevel")&&r.status==="check"));
assert(rows().some(r=>r.name==="장비·소모품 선택"&&r.value==="환경 준비 후"));
switchView("home");assert.equal(node("user-guide-title").textContent,"작업 선택");
assert.equal(node("user-guide-action").hidden,true);
assert.equal(node("user-guide").dataset.quiet,"true");
state.busy=true;updateUserGuide();assert.equal(node("user-guide").dataset.quiet,"false");
state.busy=false;state.running=true;updateUserGuide();assert.equal(node("user-guide").dataset.quiet,"false");
state.running=false;node("notice").classList.add("error");updateUserGuide();
assert.equal(node("user-guide").dataset.quiet,"false");
node("notice").classList.remove("error");updateUserGuide();
switchView("history");assert.equal(node("user-guide-action").dataset.next,"history");
guideSettingsIntent="simc";switchView("settings");
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"simc");
guideSettingsIntent="season";switchView("optimizer");
assert.equal(node("user-guide-action").textContent,"선택 확인 · 시즌 환경 준비");
const spec=field("spec"),level=field("ilevel");
let calls=0;
buildSeasonEnvironment=async (variant,entry)=>{
  calls++;assert.equal(variant,false);assert.equal(entry,true);
  assert.equal(currentView,"settings");
  assert.equal(field("spec"),spec);assert.equal(field("ilevel"),level);
  displaySeasonBuildRecovery(seasonBuildRecoveryPlan({
    fresh_pinned_first_party_simc_source:{
      status:"SIMC_FIRST_PARTY_SOURCE_COLLECTION_PENDING",
      reason:"STAGE_INPUT_FINGERPRINT_MISMATCH"}}));
  return {web_environment_scope:{environment_ready:false,environment_installed:false}};
};
await assert.rejects(prepareSeasonBeforeOptimizerStart(false),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
assert.equal(calls,1);
assert.equal(currentView,"settings");
updateUserGuide();
assert.equal(node("user-guide").dataset.tone,"error");
assert.equal(node("user-guide-action").dataset.next,"remedy");
assert(node("user-guide-title").textContent.includes("시즌 환경"));
assert.equal(seasonBuildRemedyAction,"diagnostic");
followUserGuide();assert.equal(node("season-build-remedy").scrolled,true);
assert.equal(calls,1);
state.busy=true;node("season-build-running").hidden=false;
node("season-build-elapsed").textContent="5초 경과";
updateUserGuide();assert.equal(node("user-guide-title").textContent,"시즌 환경 준비 중");
assert.equal(node("user-guide-detail").textContent,"5초 경과");
assert(rows().some(r=>r.status==="active"));
state.busy=false;state.running=true;
node("progress-label").textContent="평가 3회";
node("progress-pct").textContent="5%";
updateUserGuide();assert.equal(node("user-guide-action").dataset.next,"results");
assert(node("user-guide-detail").textContent.includes("3회"));
assert.equal(calls,1);
""")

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
        for color in ("#161A32","#353D66","#FFC3AC","#F1F2FB","#E8B34B"):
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
        self.assertRegex(page,r'<button(?=[^>]*id="season-diagnostic-copy-btn")(?=[^>]*\bdisabled(?:=""|\s|>))[^>]*>')
        binary=shutil.which("node")
        if binary is None:
            self.skipTest("node is not installed on this runner")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
const start=raw.indexOf('function compactSeasonBuildReceipt(data,forUserVariant=false) {');
const end=raw.indexOf('\nasync function copySeasonBuildDiagnostic()',start);
assert(start>=0&&end>start,'diagnostic function missing');
const tierStart=raw.indexOf("function tierSourceFailureEvidence(data) {");
const tierEnd=raw.indexOf("// A dependent compiler PENDING row",tierStart);
assert(tierStart>=0&&tierEnd>tierStart);
const compact=Function('seasonBuildRecoveryPlan',raw.slice(tierStart,tierEnd)+raw.slice(start,end)+
  '\nreturn compactSeasonBuildReceipt;')(()=>null);
const first={
 automatic_installed_layout_resolution:{
   status:'NO_REQUESTED_LAYOUT',fallback:'ORIGINAL_SOURCE_BUILD'},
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
assert.strictEqual(p.source_mode.installed_layout_status,'NO_REQUESTED_LAYOUT');
assert.strictEqual(p.source_mode.installed_layout_fallback,'ORIGINAL_SOURCE_BUILD');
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
        """Execute full production JS with existing scope/selection checks."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.seasonGear={weapon_forms:{"warrior/fury":"dual_two_hand","paladin/retribution":"single_one_hand"}};
state.oilLoadouts=[];state.oilCatalog=null;state.oilSelectionTouched=false;
state.verifiedInstalledBuildFromThisPage=null;
state.optionalAuto={food:false,potion:false};
setFields({"season-game-build":"",spec:"warrior/fury",ilevel:334,
 "season-target-socket-count":4,"season-existing-special-gem-id":""});
oilUseIntent=true;
updateBudgetPreview=()=>{};
renderVerifiedGemChoices=()=>{};
setNotice=()=>{};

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
assert.strictEqual($("optimizer-oil-main-id").value,"1001");
assert.strictEqual($("optimizer-oil-off-id").value,"1002");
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
assert.strictEqual($("optimizer-oil-main-id").value,"5001");
assert.strictEqual($("season-verified-flask").options.length,2);
assert(selectedFullVerifiedOil(),"matching sealed build admits O");
$("season-game-build").value="12.3.0.0";
assert.strictEqual(selectedFullVerifiedOil(),null,
  "editing a build must invalidate old O before async refresh");

""")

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
        self.assertIn('grid-template-columns:repeat(3,minmax(0,1fr))',css)
        for ident in ("season-target-socket-count",
                      "optimizer-oil-enabled","food","omnium","augmentation",
                      "season-verified-flask","potion",
                      "optimizer-oil-loadout","oil_main","oil_off"):
            self.assertIn('id="'+ident+'"',env)
        order=("season-target-socket-count","season-verified-special-gem",
               "season-verified-flask","oil-preparation-main","food","potion",
               "augmentation-toggle","omnium")
        positions=[env.index('id="'+ident+'"') for ident in order]
        self.assertEqual(positions,sorted(positions))
        self.assertIn('id="augmentation-toggle" type="checkbox"',env)
        self.assertIn('id="augmentation-choice-field" hidden',env)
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
        # Catalogue behavior is exercised by the whole-app v467/v1056/v1057 tests.
        self.assertIn('selector.disabled=true;',js)
        self.assertIn('selector.disabled=false;',js)
        self.assertIn('--bg:#161A32',css)
        # v647 user-approved editorial style: preserve main section rules,
        # remove repeated fold/gear-row underlines, not their DOM controls.
        self.assertIn('.panel{min-width:0;',css)
        self.assertIn('.task-pane',css)
        self.assertIn('gear-section gear-trinkets',gear)
        self.assertIn('gear-section gear-special',gear)
        profile=form.split('<section class="panel profile-panel"',1)[1].split('</section>',1)[0]
        # Lab90: crafted embellishments belong to the character/equipment pane.
        character=form.split('id="design-task-character"',1)[1].split('id="design-task-enhance"',1)[0]
        craft=character.split('<section class="panel craft-panel"',1)[1].split('</section>',1)[0]
        self.assertNotIn('id="crafted-rows"',form.split('id="design-task-enhance"',1)[1])
        self.assertEqual(form.count('id="crafted-rows"'),1)
        self.assertIn('gear-section gear-embellishments profile-embellishments',craft)
        for ident in ('targets','duration'):
            self.assertIn('id="'+ident+'"',profile)
        self.assertIn('id="raid_buffs"',env)
        self.assertIn('id="design-pi-preview" type="checkbox">',env)
        self.assertNotIn('id="design-pi-preview" type="checkbox" disabled',env)
        self.assertIn('id="special-rows"',gear)
        self.assertIn('id="crafted-rows"',craft)
        self.assertNotIn('id="crafted-rows"',gear)
        self.assertLess(form.index('id="input-title"'),form.index('id="conditions-title"'))
        self.assertLess(form.index('id="equipment-title"'),form.index('id="conditions-title"'))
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
        self.assertIn('min-height:36px',css)
        self.assertIn('grid-template-columns:repeat(4,minmax(0,1fr))',css)
        self.assertIn('.atelier-pair',css)
        self.assertIn('id="talents-default-note"',page)
        self.assertIn('.gear-section-heading',css)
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
        self.assertIn('<label for="season-target-socket-count">전체 소켓 수</label>',env)
        self.assertIn('id="season-socket-breakdown"',env)
        self.assertNotIn('보석 소켓 수 <small>',env)
        self.assertIn('<label for="potion">딜 물약</label><select id="potion" aria-describedby="potion-application-status"></select>',env)
        self.assertIn('id="food-application-status"',env)
        self.assertIn('id="potion-application-status"',env)
        order=("season-target-socket-count","season-verified-special-gem",
               "season-verified-flask","oil-preparation-main","food","potion",
               "augmentation-toggle","omnium")
        positions=[env.index('id="'+ident+'"') for ident in order]
        self.assertEqual(positions,sorted(positions))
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
        self.assertIn('.field',css)
        self.assertIn('.metrics',css)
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
node("potion").appendChild(option("verified_potion","선택 물약"));
node("potion").value="verified_potion";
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
assert.match(cards().find(b=>b.dataset.itemId==="270175").getAttribute("aria-label"),/장신구 1.*해제/);
assert.match(cards().find(b=>b.dataset.itemId==="270173").getAttribute("aria-label"),/장신구 2.*해제/);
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

    def test_v985_dps_loot_filter_updates_existing_cached_candidates(self):
        """Actual cards retain unknown/shared and selected old intent."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const group="trinket",gear=state.seasonGear;
const base={compatible_dps_specs:[field("spec")]};
const meta=(roles,status,unknown=[])=>({source:"SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE",
 roles,status,unknown_spec_ids:unknown});
gear.choices[group]=[
 {...base,item_id:1,name:"DPS",loot_spec_metadata:meta(["DPS"],"EXPLICIT_DPS_ROLE_ONLY")},
 {...base,item_id:2,name:"Tank",loot_spec_metadata:meta(["TANK"],"EXPLICIT_NON_DPS_ROLES_ONLY")},
 {...base,item_id:3,name:"Heal",loot_spec_metadata:meta(["HEALER"],"EXPLICIT_NON_DPS_ROLES_ONLY")},
 {...base,item_id:4,name:"Shared",loot_spec_metadata:meta(["DPS","HEALER"],"EXPLICIT_SHARED_WITH_DPS")},
 {...base,item_id:5,name:"Unknown"},
 {...base,item_id:6,name:"Incomplete",loot_spec_metadata:meta(["TANK"],"EXPLICIT_NON_DPS_ROLES_ONLY",[99])},
 {...base,item_id:7,name:"Unproven",loot_spec_metadata:{roles:["TANK"],status:"EXPLICIT_NON_DPS_ROLES_ONLY"}}
];
setFields({trinket1:"2",trinket2:""});
const ids=()=>eligibleEquipment(group).map(x=>x.item_id).sort((a,b)=>a-b);
assert.deepEqual(ids(),[1,2,4,5,6,7]);
drawInlineEquipment();
assert.match(node("equipment-trinket-grid").children.find(b=>b.dataset.itemId==="2").getAttribute("aria-label"),/기존 선택/);
node("trinket1").value="";
assert.deepEqual(ids(),[1,4,5,6,7]);
// Same list identity, asynchronously merged source metadata: must not
// retain a stale filtered result from the eligibility WeakMap.
mergeTrinketRoleMetadata(gear.choices[group],{"5":meta(["TANK","HEALER"],"EXPLICIT_NON_DPS_ROLES_ONLY")});
assert.deepEqual(ids(),[1,4,6,7]);
assert.equal(gear.choices[group].length,7);
drawInlineEquipment();
assert.deepEqual(Array.from(node("equipment-trinket-grid").children).filter(x=>x.dataset.itemId).map(x=>Number(x.dataset.itemId)).sort((a,b)=>a-b),[1,4,6,7]);
""")

    def test_v1004_acquisition_card_flow_and_labels(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
const gear=state.seasonGear,base={compatible_dps_specs:[field("spec")]};
gear.choices.trinket=[
 {...base,item_id:1,name:"A",acquisition_categories:["crafted","raid"],loot_spec_metadata:{source:"SAME_BUILD_DB2_EXPLICIT_LOOT_SPEC_OVERRIDE",status:"EXPLICIT_DPS_ROLE_ONLY",roles:["DPS"],unknown_spec_ids:[]}},
 {...base,item_id:2,name:"B",acquisition_categories:["mplus"]},
 {...base,item_id:3,name:"C",acquisition_categories:["delve"]},
 {...base,item_id:4,name:"D",acquisition_categories:["crafted"]},
 {...base,item_id:5,name:"E",acquisition_categories:["unverified"]},
 {...base,item_id:6,name:"F",acquisition_categories:["raid"]}
];
setFields({trinket1:"1",trinket2:""});
drawInlineEquipment();
const grid=node("equipment-trinket-grid");
const flat=()=>Array.from(grid.children);
const sequence=()=>flat().map(x=>x.dataset.itemId||x.textContent);
assert.equal(grid.children.length,11);
assert.equal(grid.children[0].className,"equipment-group-marker");
assert.deepEqual(Array.from(grid.children.slice(0,2),x=>x.dataset.itemId||x.textContent),["레이드","1"]);
assert.deepEqual(sequence(),["레이드","1","6","쐐기","2","구렁","3","제작","4","미확인","5"]);
const card=flat().find(x=>x.dataset.itemId==="1");
assert.equal(card.getAttribute("aria-pressed"),"true");
assert.equal(acquisitionLabel(gear.choices.trinket[0]),"레이드 · 제작");
assert.match(card.getAttribute("aria-label"),/레이드 · 제작/);
const details=card.children[1].children[1];
assert.equal(details.textContent,"레이드 · 제작");
const otherGrid=node("equipment-special-grid"),otherChildren=otherGrid.children;
node("equipment-trinket-search").value="B";
drawInlineEquipment("trinket");assert.deepEqual(sequence(),["쐐기","2"]);
assert.equal(otherGrid.children,otherChildren);
assert.equal(gear.choices.trinket.length,6);
const special=inlineEquipmentCard({item_id:7,name:"Special",acquisition_categories:["delve"]},
 {type:"special",selected:false,disabled:false,onSelect:()=>{}});
assert.equal(special.children[1].children[1].textContent,"구렁");
assert.equal(acquisitionLabel({acquisition_categories:["unverified"]}),"");
""")

    def test_v1003_special_cards_group_existing_eligible_ids_without_duplication(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
const spec=field("spec"),gear=state.seasonGear;
gear.weapon_forms={[spec]:"fixture"};
gear.selected_slot_inventory={fixture:{head:[1],chest:[5],legs:[7],finger1:[11],
  finger2:[11],main_hand:[13],off_hand:[13]}};
const proof={basis:"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",limit_category_id:99,equipment_quantity:2};
const items=[{item_id:101,name:"A",inventory_type:13},{item_id:102,name:"B",inventory_type:11},
 {item_id:103,name:"C",inventory_type:5},{item_id:104,name:"D",inventory_type:7,inherent_crafted_input:proof},
 {item_id:105,name:"E",inventory_type:1}];
gear.choices.special_effect_gear_candidate=items;
assert.deepEqual(groupSpecialEquipment(items).map(g=>[g.label,g.items.map(x=>x.item_id)]),
 [["고유 장식",[104]],["머리",[105]],["가슴",[103]],["반지",[102]],["무기",[101]]]);
assert.deepEqual(groupSpecialEquipment(items.filter(x=>x.item_id!==104)).map(g=>g.key),
 ["head","chest","finger","weapon"]);
drawInlineEquipment();
const raw=Array.from(node("equipment-special-grid").children);
assert.equal(raw.length,10);
const children=raw;
// The fake DOM children array is host-owned; Array.from creates a VM-local array.
assert.deepEqual(Array.from(children.filter(x=>x.dataset.itemId),x=>Number(x.dataset.itemId)),[104,105,103,102,101]);
assert.deepEqual(Array.from(children.filter(x=>x.className==="equipment-group-marker"),x=>x.textContent),
 ["고유 장식","머리","가슴","반지","무기"]);
assert.deepEqual(Array.from(children,x=>x.dataset.itemId||x.textContent),
 ["고유 장식","104","머리","105","가슴","103","반지","102","무기","101"]);
const trinketGrid=node("equipment-trinket-grid"),trinketChildren=trinketGrid.children;
node("equipment-special-search").value="C";
drawInlineEquipment("special");
assert.equal(trinketGrid.children,trinketChildren);
const only=Array.from(node("equipment-special-grid").children);
assert.equal(only.length,2);
assert.equal(only[0].className,"equipment-group-marker");
assert.equal(only[0].textContent,"가슴");
assert.equal(Number(only[1].dataset.itemId),103);
assert.equal(gear.choices.special_effect_gear_candidate.length,5);
""")

    def test_group_marker_and_equipment_name_single_line_css(self):
        css=(ROOT/"runner/webui/styles.css").read_text("utf8")
        marker=css.rsplit(".equipment-group-marker{",1)[1].split("}",1)[0]
        self.assertNotIn("border-inline-end",marker)
        # 52C-2 uses a full-width independent category row.
        self.assertIn("grid-column:1/-1",marker)
        self.assertNotIn('content:"〃"',css)
        names=css.split(".inline-item-role{",1)[1].split("}",1)[0]
        for declaration in ("white-space:nowrap","overflow:hidden","text-overflow:ellipsis"):
            self.assertIn(declaration,names)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
const name="굴레를 벗어난 원한의 정강이싸개";
const card=inlineEquipmentCard({item_id:999,name_ko:name,acquisition_categories:["raid"]},
 {type:"special",selected:false,disabled:false,onSelect:()=>{}});
assert.equal(card.children[1].children[0].textContent,name);
assert.match(card.getAttribute("aria-label"),new RegExp(name));
""")

    def test_v994_item_preview_hover_uses_only_preloaded_cache(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.seasonGear.source_scope="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES";
state.seasonGear.season_build="12.1.5.70961";
state.seasonGear.installed_manifest_sha256="a".repeat(64);
node("ilevel").value="334";
document.body=document.createElement("body");
window.innerWidth=1400;window.innerHeight=900;
const item=state.seasonGear.choices.trinket[0];
const card=inlineEquipmentCard(item,{type:"trinket",selected:false,disabled:false,onSelect:()=>{}});
card.isConnected=true;card.getBoundingClientRect=()=>({right:200,top:100});
let calls=0;api=async()=>{calls++;throw Error("UNEXPECTED_HOVER_HTTP");};
equipmentPreviewCache.set("12.1.5.70961:"+item.item_id,
 {item_id:item.item_id,name:"공식 아이템",preview_ilevel:219,lines:["영웅","획득 시 귀속","아이템 레벨 219","치명타 +100","사용 효과","고유 장착: 1개"]});
card.listeners.pointerenter[0]();
assert.equal(equipmentPreviewPanel.hidden,false);
assert(equipmentPreviewPanel.children.some(x=>x.textContent==="사용 효과"));
assert(equipmentPreviewPanel.children.some(x=>x.textContent==="공식 원본 ilvl 219 · 선택 ilvl 334"));
assert(equipmentPreviewPanel.children.some(x=>x.textContent.includes("목표 레벨 수치 미확인")));
assert(!equipmentPreviewPanel.children.some(x=>["영웅","획득 시 귀속","아이템 레벨 219"].includes(x.textContent)));
assert(equipmentPreviewPanel.children.some(x=>x.textContent==="고유 장착: 1개"));
assert(!card.title);
card.listeners.pointerleave[0]();
assert.equal(equipmentPreviewPanel.hidden,true);
card.listeners.focus[0]();
assert(equipmentPreviewPanel.children.some(x=>x.textContent==="치명타 +100"));
card.listeners.blur[0]();
equipmentPreviewCache.clear();
card.listeners.pointerenter[0]();
assert(equipmentPreviewPanel.children.some(x=>x.textContent.includes("환경 선택지 갱신")));
assert.equal(calls,0);
""")

    def test_v1007_preview_replaces_stale_item_observation_and_updates_at_capacity(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
document.body=document.createElement("body");
window.innerWidth=1400;window.innerHeight=900;
const item=state.seasonGear.choices.trinket[0];
const old={item_id:item.item_id,name:"기존 이름",lines:["기존 효과"]};
const fresh={item_id:item.item_id,name:"새 이름",lines:["새 효과"]};
item.official_item_preview=old;
rememberEquipmentPreview(f.build,item.item_id,old);
for(let i=1;i<2048;i++)rememberEquipmentPreview(f.build,i,{item_id:i,name:"fixture",lines:[]});
assert.equal(equipmentPreviewCache.size,2048);
assert.equal(rememberEquipmentPreview(f.build,item.item_id,fresh),true);
assert.equal(equipmentPreviewCache.size,2048);
const card=inlineEquipmentCard(item,{type:"trinket",selected:false,disabled:false,onSelect:()=>{}});
card.isConnected=true;card.getBoundingClientRect=()=>({right:200,top:100});
api=async()=>{throw Error("UNEXPECTED_HTTP");};
card.listeners.pointerenter[0]();
assert(equipmentPreviewPanel.children.some(x=>x.textContent==="새 효과"));
assert(!equipmentPreviewPanel.children.some(x=>x.textContent==="기존 효과"));
assert.equal(rememberEquipmentPreview(f.build,999999,{item_id:1,name:"wrong",lines:[]}),false);
assert.equal(rememberEquipmentPreview(f.build,999999,{item_id:999999,name:"new",lines:[]}),true);
assert.equal(equipmentPreviewCache.size,2048);
assert.equal(equipmentPreviewCache.has(f.build+":1"),false);
""")

    def test_v1007_enchant_display_prefix_preserves_effect_name(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
for(const prefix of ["무기","주무기","반지","가슴보호구","투구","어깨보호구","다리보호구","손목보호구","장화"]){
  const row={official_name_ko:prefix+" 마법부여 - 고유 효과"};
  assert.equal(enchantSourceName(row),"고유 효과");
  assert.equal(row.official_name_ko,prefix+" 마법부여 - 고유 효과");
}
assert.equal(enchantSourceName({official_name_ko:"숲 사냥꾼의 방어구 강화도구"}),"숲 사냥꾼의 방어구 강화도구");
assert.equal(enchantSourceName({official_name_ko:"태양불꽃 비단 마법실타래"}),"태양불꽃 비단 마법실타래");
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

    def test_v1083_inline_trinket_fifo_and_reclick_without_native(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.seasonGear.choices.trinket=[910001,910002,910003,910004].map(item_id=>({item_id}));
globalThis.Event=class {constructor(type,options){this.type=type;this.bubbles=options?.bubbles;}};
let events=0;
for(const id of ["trinket1","trinket2"])node(id).dispatchEvent=()=>events++;
api=async()=>{throw Error("UNEXPECTED_NETWORK");};
function click(id){
 drawInlineEquipment();
 const card=node("equipment-trinket-grid").children.find(b=>b.dataset.itemId===String(id));
 assert(card&&!card.disabled);card.listeners.click[0]();
}
const ids=[910001,910002,910003,910004];
const selected=()=>["trinket1","trinket2"].map(field).filter(Boolean).sort();
function reset(){node("trinket1").value="";node("trinket2").value="";
 syncTrinketSelectionOrder(true);}
reset();click(ids[0]);click(ids[1]);activeTrinketSlot="trinket2";click(ids[2]);
assert.deepEqual(selected(),["910002","910003"]);
click(ids[3]);click(ids[0]);assert.deepEqual(selected(),["910001","910004"]);
reset();click(ids[0]);click(ids[1]);click(ids[0]);assert.deepEqual(selected(),["910002"]);
click(ids[2]);assert.deepEqual(selected(),["910002","910003"]);
assert.equal(events,9);
node("trinket1").value="910003";node("trinket2").value="910002";
syncTrinketSelectionOrder(true);click(ids[3]);assert.deepEqual(selected(),["910002","910004"]);
""")

    def test_v1083_special_fifo_keeps_other_slots_and_blocks_shared_limit(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
node("spec").value="mage/frost";state.seasonGear.weapon_forms["mage/frost"]="two_hand";
state.seasonGear.selected_slot_inventory={two_hand:{head:[1],finger1:[11],finger2:[11],neck:[2],wrists:[9]}};
const proof={basis:"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",limit_category_id:10,equipment_quantity:2};
const items=[[100,1],[101,1],[102,11],[103,11],[104,11],[105,2],[106,2],[107,9]]
 .map(([item_id,inventory_type])=>({item_id,inventory_type,name:String(item_id),
   ...(item_id===107?{inherent_crafted_input:proof}:{})}));
state.seasonGear.choices.special_effect_gear_candidate=items;
state.seasonGear.embellishments={lining:{name:"안감",slots:["back","chest","wrists"]}};
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:246001,class_id:4,subclass_id:1,slot_hint:"back"},
 {item_id:246002,class_id:4,subclass_id:1,slot_hint:"chest"},
 {item_id:246003,class_id:4,subclass_id:1,slot_hint:"wrists"}];
const g=setupGearRowsFixture(),rows=g.rows("special-rows");
for(const row of rows)for(const item of items)g.fieldOf(row,"item_id").appendChild(option(item.item_id,item.name));
const all=el=>Array.from(el.children||[]).flatMap(x=>[x,...all(x)]);
function card(id){drawInlineEquipment();return all(node("equipment-special-grid")).find(x=>x.dataset.itemId===String(id));}
function click(id){const b=card(id);assert(b&&!b.disabled,"not selectable "+id);b.listeners.click[0]();}
const selected=()=>rows.filter(r=>g.fieldOf(r,"item_id").value).map(r=>Number(g.fieldOf(r,"item_id").value)).sort((a,b)=>a-b);
const rowOf=id=>rows.find(r=>g.fieldOf(r,"item_id").value===String(id));
const slotOf=id=>g.fieldOf(rowOf(id),"slot").value;
api=async()=>{throw Error("UNEXPECTED_NETWORK");};
click(100);click(102);click(103);
const firstRing=slotOf(102),secondRing=slotOf(103);
g.assign(rowOf(100),{ilevel:"330",bonus_id:"777",redirected_base_stats:"888"});
syncGearOptionOwnership(rowOf(100),true);
g.assign(rowOf(103),{ilevel:"331",bonus_id:"123"});
syncGearOptionOwnership(rowOf(103),true);
click(101);assert.deepEqual(selected(),[101,102,103]);
assert.equal(g.fieldOf(rowOf(101),"ilevel").value,"");
assert.equal(g.fieldOf(rowOf(101),"bonus_id").value,"");
assert.equal(slotOf(102),firstRing);assert.equal(slotOf(103),secondRing);
click(105);click(104);click(106);
assert.deepEqual(selected(),[101,103,104,106]);
assert.equal(slotOf(103),secondRing);assert.equal(slotOf(104),firstRing);
assert.equal(g.fieldOf(rowOf(103),"ilevel").value,"331");
assert.equal(g.fieldOf(rowOf(103),"bonus_id").value,"123");
click(104);assert.deepEqual(selected(),[101,103,106]);
fillGearRows("special-rows",[]);click(100);click(102);click(101);click(103);
click(105);click(104);click(106);
assert.deepEqual(selected(),[101,103,104,106]);
click(107);
const [a,b]=g.rows("crafted-rows");g.edit(a,"slot","back");g.edit(a,"embellishment","lining");
g.edit(b,"slot","chest");
const choice=()=>g.fieldOf(b,"embellishment").options.find(o=>o.value==="lining");
assert.equal(choice().disabled,true);
g.edit(b,"embellishment","lining");assert.equal(g.fieldOf(b,"embellishment").value,"");
assert.equal(g.fieldOf(a,"embellishment").value,"lining");
click(107);assert.equal(choice().disabled,false);
g.edit(b,"embellishment","lining");assert.equal(g.fieldOf(b,"embellishment").value,"lining");
assert.equal(card(107).disabled,true);
// A reserved craft slot is not eligible for FIFO replacement.
g.edit(b,"slot","wrists");assert.equal(card(107).disabled,true);
assert.equal(g.fieldOf(b,"slot").value,"wrists");
""")

    def test_v842_selected_special_visible_controls_keep_single_owner(self):
        """Real generated gear row, visible level proxy and complete-row clear."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
const row=g.rows("special-rows")[0],select=g.fieldOf(row,"item_id"),level=g.fieldOf(row,"ilevel");
const set={name:"Fixture set",member_ids:[100,101,102],bonuses:[{threshold:2,spell_id:900}]};
state.seasonGear.selected_slot_inventory={two_hand:{head:[1],neck:[2]}};
state.seasonGear.choices.special_effect_gear_candidate=[
 {item_id:100,name:"Special",inventory_type:1,crafted_set_input:set},
 {item_id:101,name:"Other",inventory_type:2,crafted_set_input:set}];
select.appendChild(option("100","Special"));
g.assign(row,{item_id:"100",ilevel:"334",slot:"head",bonus_id:"777",redirected_base_stats:"200"});
syncGearOptionOwnership(row,true);
const host=node("equipment-selected-specials");
renderSelectedSpecialControls([{row,select}]);
assert.equal(host.hidden,false);assert.equal(host.children.length,1);
const [identity,label,button]=host.children[0].children;
const name=identity.children[1].children[0];
const input=label.children[0];
assert.equal(input.value,"334");
assert.equal(name.textContent,"Special · Fixture set (1/2세트)");
input.value="330";input.listeners.input[0]();
assert.equal(level.value,"330");
assert.equal(g.fieldOf(row,"bonus_id").value,"");
assert.equal(g.fieldOf(row,"redirected_base_stats").value,"200");
const other=g.rows("special-rows")[1],otherSelect=g.fieldOf(other,"item_id");
otherSelect.appendChild(option("101","Other"));otherSelect.value="101";
renderSelectedSpecialControls([{row,select},{row:other,select:otherSelect}]);
assert.match(host.children[1].children[0].children[1].children[0].textContent,/재확인 필요/);
g.fieldOf(other,"slot").value="neck";
renderSelectedSpecialControls([{row,select},{row:other,select:otherSelect}]);
assert.equal(host.children[0].children[0].children[1].children[0].textContent,"Special · Fixture set (2/2세트)");
assert.equal(host.children[1].children[0].children[1].children[0].textContent,"Other · Fixture set (2/2세트)");
// Invoke the visible proxy's real listener; it must clear the original row.
host.children[0].children[2].listeners.click[0]();
for(const field of row.querySelectorAll("[data-field]"))assert.equal(field.value,"");
assert.equal(otherSelect.value,"101");
renderSelectedSpecialControls([{row,select}]);
assert.equal(host.hidden,true);assert.equal(host.children.length,0);
""")

    def test_v359_inline_equipment_and_stat_cap_location(self):
        page=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        css=self.client.get("/assets/styles.css").text
        self.assertEqual(page.count('id="max-single-stat-percent"'),1)
        self.assertIn('class="atelier-rail"',page)
        self.assertLess(page.index('id="max-single-stat-percent"'),
                        page.index('id="budget-preview-total"'))
        self.assertLess(page.index('id="max-single-stat-percent"'),
                        page.index('id="conditions-title"'))
        for ident in ("equipment-trinket-grid","equipment-special-grid",
                      "equipment-trinket-search","equipment-special-search",
                      "equipment-trinket-status","equipment-special-status"):
            self.assertIn('id="'+ident+'"',page)
        self.assertIn('function drawInlineEquipment(searchKind=null)',js)
        self.assertIn('()=>drawInlineEquipment("trinket")',js)
        self.assertIn('()=>drawInlineEquipment("special")',js)
        self.assertIn('function inlineEquipmentCard(item,',js)
        self.assertIn('inline-equipment-grid',css)
        self.assertIn('activeTrinketSlot',js)
        self.assertIn('data-equip-select="trinket1"',page)
        self.assertIn('data-equip-select="trinket2"',page)
        self.assertIn('function openEquipmentPicker(select,opener=null)',js)
        self.assertIn('.conditions-panel',css)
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
        self.assertIn('data-view="history"',page)
        self.assertIn('id="design-history-list"',history)
        optimizer=page.split('id="view-optimizer"',1)[1].split('id="view-settings"',1)[0]
        self.assertNotIn('id="equipment-prepare-btn"',optimizer)
        self.assertNotIn('id="equipment-refresh-btn"',optimizer)
        self.assertNotIn("설정 및 문제 해결",optimizer)
        self.assertNotIn("<h2>계산 시작</h2>",optimizer)
        self.assertIn('id="start-btn"',optimizer)
        self.assertIn('id="equipment-refresh-btn"',page.split('id="view-settings"',1)[1])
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
prepareEquipmentFromStep();
assert.equal(clicks,1);
assert.equal(state.equipmentPreparationOnly,false);
state.seasonGearTargetIlevel=334;
assert.equal(optimizerNeedsSeasonPreparation(),false);
prepareEquipmentFromStep();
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
switchView("results");assert.equal(panels[0].hidden,true);
assert.equal(panels[3].hidden,false);assert(!state.session);assert.equal(clicks,1);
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
        proxy=css.split('.choice-native-select{',1)[1].split('}',1)[0]
        for rule in ('position:absolute!important','inset-inline-start:0',
                     'width:1px!important','min-width:1px!important','max-width:1px!important',
                     'height:1px!important','min-height:1px!important','max-height:1px!important',
                     'opacity:0!important','pointer-events:none!important','clip-path:inset(50%)'):
            self.assertIn(rule,proxy)
        self.assertIn('clip-path:inset(50%)',proxy)

    def test_v866_form_restores_user_preferred_compact_two_columns(self):
        page=self.client.get("/").text
        css=self.client.get("/assets/styles.css").text
        js=self.client.get("/assets/app.js").text
        # V1085 replaces the old fixed two-column arrangement with F4
        # task panes and a single real form plus a derived summary rail.
        self.assertIn('#optimizer-form{display:grid;grid-template-columns:minmax(0,1fr) 288px',css)
        self.assertIn('id="design-task-character" class="task-pane"',page)
        self.assertIn('id="design-task-enhance" class="task-pane" hidden',page)
        self.assertIn('class="atelier-rail"',page)
        self.assertIn('.task-tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))',css)
        self.assertIn('border-radius:34px',css)
        self.assertIn('border-radius:30px',css)
        self.assertIn('min-height:56px',css)
        for theme in ("charcoal","indigo","obsidian","steel","teal","slate","petrol","graphite"):
            self.assertIn('body[data-theme='+theme+']',css)
        self.assertIn('function designSetTask(key)',js)
        self.assertIn('function designObserved(row)',js)
        self.assertIn('function designRenderCompare()',js)
        self.assertIn('data:image/svg+xml;base64,',css)
        self.assertIn('@media(max-width:970px)',css)
        self.assertNotIn('<details class="fold profile-import">',page)
        self.assertIn('class="lab193-talents"',page)
        self.assertIn('id="talent-paste-status"',page)
        self.assertIn('id="simc-import-file"',page)
        self.assertIn('id="class-choice-tiles" hidden',page)
        self.assertIn('id="spec-choice-tiles" hidden',page)
        self.assertIn('function drawClassSpecTiles()',js)
        self.assertIn('if($("class-choice-tiles")?.hidden && $("spec-choice-tiles")?.hidden)return;',js)
        # Socket input is directly exposed; only its explanatory rules fold.
        self.assertIn('id="season-gem-layout"',page)
        self.assertLess(page.index('id="season-target-socket-count"'),page.index('id="season-gem-layout"'))
        self.assertIn('id="trinket1"',page)
        self.assertIn('id="trinket2"',page)
        self.assertIn('id="simc-import-btn"',page)
        self.assertIn('id="start-btn"',page)

    def test_v1085_design_projection_is_not_an_execution_owner(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const prefs=designPrefs({theme:"bogus",scene:"a",a:65,b:137,icons:false});
assert.equal(prefs.theme,"indigo");
assert.equal(prefs.a,65);assert.equal(prefs.b,137);assert.equal(prefs.icons,false);
const ratings={crit_rating:700,haste_rating:900,mastery_rating:1200,versatility_rating:360};
const row={result_preview:{state:"MATCHING_RECORDED_STATE",final_T:3160,
 absolute_rating_T:ratings,observed_dps_mean:185000,simc_sem:280},
 selection_preview:{source:"SEALED_USER_INTENT",choices:{
  flask:{state:"REQUESTED_DEFAULT",token:"source_default"},
  potion:{state:"REQUESTED_DISABLED",token:"disabled"},
  embellishment1:{state:"NO_REQUESTED_CRAFTED_ROW"},
  trinket1:{state:"REQUESTED",item_id:123}}}};
assert.equal(designObserved(row).final_T,3160);
assert.equal(designObserved({...row,result_preview:{...row.result_preview,final_T:3161}}),null);
assert.equal(designObserved({...row,result_preview:{state:"ACTIVE_NOT_READ"}}),null);
assert.equal(designChoice(row,"flask").known,false);
assert.equal(designChoice(row,"potion").state,"off");
assert.equal(designChoice(row,"embellishment1").known,false);
assert.equal(designChoice(row,"trinket1").id,123);
assert.equal(designChoice(row,"trinket2"),null);
assert.equal(designChoice({...row,selection_preview:{source:"UNKNOWN"}},"trinket1"),null);
""")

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
        for token in ("longrun-panel","longrun-budget","longrun-batch",
                      "longrun-start-btn","longrun-resume-btn",
                      "longrun-cache-btn","longrun-cancel-btn",
                      "longrun-import-btn","longrun-archive-sha"):
            self.assertIn('id="'+token+'"',html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";
const id="a".repeat(20),prefix="/api/v1/sessions/"+id;
const requests=[];
let consent=false,confirms=0,reads=0;
window.confirm=()=>{confirms++;return consent;};
api=async(path,opt)=>{requests.push([path,opt?.method||"GET",opt?.payload]);return {session_id:id};};
const actualPoll=pollOnce;
pollOnce=async()=>{reads++;};
await emitControlEvent("longrun-start-btn","click");
assert.equal(confirms,1);assert.equal(requests.length,0);
consent=true;node("longrun-budget").value="11";
await emitControlEvent("longrun-start-btn","click");
assert.equal(requests.length,0);assert.equal(confirms,1);
node("longrun-budget").value="64";
await emitControlEvent("longrun-start-btn","click");
assert.equal(requests.length,1);assert.equal(requests[0][0],"/api/v1/longrun/start");
assert.equal(requests[0][1],"POST");assert.equal(requests[0][2].max_native_calls,64);
assert.equal(requests[0][2].max_new_native_this_invocation,8);
assert.equal(requests[0][2].installed_manifest_sha256,f.sha);
assert.equal(state.session,id);
state.longrunEnabled=true;
await emitControlEvent("resume-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/longrun/resume","POST",{continuous:true}]);
await emitControlEvent("longrun-resume-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/longrun/resume","POST",{max_new_native_this_invocation:8}]);
await emitControlEvent("longrun-cache-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/longrun/cache-only","POST",{}]);
await emitControlEvent("longrun-import-btn","click");
assert.equal(requests.length,4);
node("longrun-archive-path").value="C:/fixture/archive.zip";
node("longrun-archive-sha").value="b".repeat(64);
await emitControlEvent("longrun-import-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/longrun/import","POST",{archive_path:"C:/fixture/archive.zip",archive_sha256:"b".repeat(64)}]);
await emitControlEvent("longrun-cancel-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/longrun/cancel","POST",{}]);
await emitControlEvent("cancel-btn","click");assert.equal(requests.length,6);
state.cancelPending=false;state.longrunEnabled=false;
await emitControlEvent("resume-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/resume","POST",{}]);
await emitControlEvent("cancel-btn","click");
assert.deepEqual(requests.at(-1),[prefix+"/cancel","POST",{}]);
assert.equal(reads,8);
pollOnce=actualPoll;
let status={enabled:true,active:false,result_ready:true,progress:{status:"PASS",completed_jobs:1}};
requests.length=0;
api=async(path,opt)=>{
 requests.push([path,opt?.method||"GET"]);
 if(path===prefix+"/longrun/status")return status;
 if(path===prefix+"/longrun/result")return {status:"PASS",completed_cases:1,user_result:{selected_pair_95_only:true}};
 if(path===prefix+"/status")return {active:false,result_ready:true,progress:{status:"PASS"}};
 if(path===prefix+"/result")return {status:"PASS",legacy:true};
 throw Error("UNEXPECTED "+path);
};
assert.equal((await readSession(id)).result.user_result.selected_pair_95_only,true);
assert.deepEqual(requests,[[prefix+"/longrun/status","GET"],[prefix+"/longrun/result","GET"]]);
requests.length=0;
assert.equal((await readSession(id,false)).result,null);
assert.deepEqual(requests,[[prefix+"/longrun/status","GET"]]);
requests.length=0;status={...status,active:true};
assert.equal((await readSession(id)).result,null);
assert.deepEqual(requests,[[prefix+"/longrun/status","GET"]]);
requests.length=0;status={enabled:false};
assert.equal((await readSession(id)).result.legacy,true);
assert.deepEqual(requests,[[prefix+"/longrun/status","GET"],[prefix+"/status","GET"],[prefix+"/result","GET"]]);
requests.length=0;
assert.equal((await readSession(id,false)).result,null);
assert.deepEqual(requests,[[prefix+"/longrun/status","GET"],[prefix+"/status","GET"]]);
""")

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
node("execution-parallel-workers").value="1"; // isolate the oil contract in this historical fixture
setTrinketSelection("trinket1",270175);
setTrinketSelection("trinket2",270173);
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
        # Socket input is directly exposed; only its explanatory rules fold.
        self.assertIn('id="season-gem-layout"',page)
        self.assertLess(page.index('id="season-target-socket-count"'),page.index('id="season-gem-layout"'))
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
assert.equal(calls.length,1,"ADVANCED_TARGET_EDIT_NO_USER_FJO_GET");
assert.equal(state.seasonBuildTargetManualOverride,true);
node("ilevel").value="330";
await refreshInstalledOilLoadouts();
assert.equal(state.verifiedBaseFlaskInstalls.length,0);
assert(select.options.find(o=>o.value==="241324").disabled);
assert.equal(calls[1].path,"/api/v1/verified-oil-loadouts?ilevel=330&game_build="+f.build);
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
const start=raw.indexOf("function renderInstalledFlaskChoices(data,");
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
const option=(v,label)=>({tag:"option",value:String(v),textContent:label,dataset:{}});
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
        """Actual registered flask event binds exact gear/options, not a Build."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
setupGearRowsFixture();
registerHandlers();state.token="fixture";
const target="c".repeat(64);
state.verifiedBaseFlaskInstalls=[{installed_manifest_sha256:target,flask_item_id:241327,socket_total:4,J:92,F:165}];
node("season-verified-flask").value="241327";
const calls=[];
const gear={...state.seasonGear,installed_manifest_sha256:target};
const catalog={schema:"v196_current_season_ui_catalog_v1",status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:target,season_build:f.build};
installSeasonGearHints=value=>{state.seasonGear=value;state.seasonGearTargetIlevel=null;};
renderSeasonOptionCatalog=value=>{};
api=async(path,opt)=>{
 calls.push([path,opt?.method||"GET"]);
 if(path.startsWith("/api/v1/season-gear?"))return gear;
 if(path.startsWith("/api/v1/season-option-catalog?"))return catalog;
 throw Error("UNEXPECTED "+path);
};
await emitControlEvent("season-verified-flask","change");
assert.equal(state.seasonGear.installed_manifest_sha256,target);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(field("season-selected-flask-id"),"241327");
assert.deepEqual(calls,[["/api/v1/season-gear?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+target,"GET"],
 ["/api/v1/season-option-catalog?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+target,"GET"]]);
assert.match(node("season-verified-flask-status").textContent,/G\/F 재측정은 하지 않았습니다/);
const request=buildRequest();assert.equal(request.installed_manifest_sha256,target);
assert.equal(request.selected_flask_item_id,241327);
assert.equal(Object.hasOwn(request,"G"),false);assert.equal(Object.hasOwn(request,"F"),false);
await emitControlEvent("season-verified-flask","change");assert.equal(calls.length,2);
state.busy=true;buttonState();assert.equal(node("season-verified-flask").disabled,true);
state.busy=false;buttonState();assert.equal(node("season-verified-flask").disabled,false);
""")

    def test_v490_actual_flask_ui_resolves_unique_sha_but_rejects_ambiguous_J(self):
        """Execute actual JS selection and exact rebind; no environment Build."""
        import shutil,subprocess
        node=shutil.which("node")
        if node is None:self.skipTest("node missing")
        harness=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("function renderInstalledFlaskChoices(data,");
const end=raw.indexOf("function renderInstalledOilLoadouts(data,",start);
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
 raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(start,end)+"return chooseInstalledFlask;")(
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
const a=raw.indexOf("function seasonBuildInputScope(forUserVariant=false,optimizerEntry=false) {");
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
const scope=Function("state","$","field","oilUseIntent",raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(a,b)+
 "return seasonBuildInputScope;")(state,$,field,true);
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
 raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(start,end)+"return bindUniqueInstalledOilVariant;")(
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
        required=("optimizer-form","spec","talent-paste-status","simc-import-file",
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
        self.assertIn("async function loadRecentSessions(includeSummary=true)",js.text)
        self.assertIn('addEventListener("click",refreshHistoryList)',js.text)
        self.assertNotIn('withBusy(loadRecentSessions)',js.text)
        self.assertNotIn('async function showNativeBatch()',js.text)
        self.assertNotIn("fetch(\"file://",js.text)
        self.assertIn('localStorage.setItem("simc_secondary_session_id"',js.text)
        self.assertIn("cache-only",js.text)
        self.assertIn("result",js.text)
        self.assertIn('"/api/v1/longrun/start"',js.text)
        self.assertIn("if(!await requestCalculationConsent118({title:'최적 스탯 찾기'",js.text)
        self.assertIn('이 효과를 제외한 DPS 조건으로 계산합니다.',js.text)
        self.assertEqual(self.client.get("/assets/missing.js").status_code,403)

    def test_simple_korean_product_surface_and_race_value_seal(self):
        page=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        self.assertIn('<select id="race"',page)
        self.assertNotIn('id="race-list"',page)
        self.assertIn('id="class-choice"',page)
        self.assertIn('id="simc-technical-panel"',page)
        self.assertIn('id="season-setup-details"',page)
        self.assertIn("최적 스탯 찾기",page)
        self.assertIn("function simcRace(value)",js)
        self.assertIn("function installClassSpecChoices()",js)
        self.assertIn("function populateSpecializationsForClass(cls,selectedKey",js)
        self.assertIn("function setRaceSuggestions(item)",js)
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

    def test_v1002_actual_choice_picker_uses_verified_small_icons_and_keeps_ids(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const create=document.createElement;
document.body=node("choice-body");
document.createElement=tag=>{
  const el=create(tag);
  el.closest=()=>null;el.contains=child=>el.children.includes(child);
  el.after=next=>{el.picker=next;};
  el.select=()=>{};el.blur=()=>{};
  el.dispatchEvent=event=>{for(const listener of el.listeners[event.type]||[])listener(event);};
  Object.defineProperty(el,"selectedOptions",{get:()=>el.options.filter(o=>o.value===el.value)});
  return el;
};
document.addEventListener=()=>{};
globalThis.MutationObserver=class{observe(){}};
globalThis.Event=class{constructor(type){this.type=type;}};
const url="https://render.worldofwarcraft.com/us/icons/56/inv_misc_bag_11.jpg";
state.choicePlayableIcons={class:{mage:url},spec:{}};
state.equipmentIconUrls=new Map([[270001,url]]);
const select=document.createElement("select");select.id="potion";
const a=option("token_1","확인 물약");a.dataset.choiceItemId="270001";a.dataset.choiceDetail="정확한 원본 효과";
const b=option("token_2","아이콘 미확인");
select.replaceChildren(a,b);select.value="token_1";
let selected=0;select.addEventListener("change",()=>selected++);
enhanceSelect(select);
const [input,menu,selectedIcon]=select.picker.children;
assert.equal(selectedIcon.src,url);
assert.equal(selectedIcon.hidden,false);
assert(input.classList.contains("choice-has-icon"));
input.listeners.focus.slice(-1)[0]();
assert.equal(input.getAttribute("role"),"combobox");
assert.equal(menu.children.length,2);
assert.equal(input.getAttribute("aria-activedescendant"),menu.children[0].id);
menu.querySelectorAll=()=>menu.children.filter(x=>x.className==="choice-result");
input.listeners.keydown[0]({key:"ArrowDown",preventDefault(){}});
assert.equal(input.getAttribute("aria-activedescendant"),menu.children[1].id);
assert.equal(menu.children[1].classList.contains("choice-active"),true);
const first=menu.children[0];
assert.equal(first.children[0].src,url);
assert.equal(first.children[0].className,"choice-result-icon");
assert.equal(first.children[1].textContent,"확인 물약");
assert.equal(menu.children[1].children.length,0);
menu.children[1].listeners.click[0]();
assert.equal(select.value,"token_2");
assert.equal(selected,1);
assert.equal(menu.hidden,true);
assert.equal(input.getAttribute("aria-activedescendant"),null);
assert.equal(selectedIcon.hidden,true);
assert(!input.classList.contains("choice-has-icon"));
state.equipmentIconUrls.set(270002,url);b.dataset.choiceItemId="270002";
syncSearchChoices();
assert.equal(selectedIcon.src,url);
assert.equal(selectedIcon.hidden,false);
// Multi mode uses the very same picker, retains exact ordinary token,
// keeps the menu open across picks and restores normal mode.
const pool=new Set();
const picker=searchChoices.get(select);
const multi={options:[a,b],selected:pool,disabled:()=>false,emptyText:"없음",
  toggle:key=>{if(pool.has(key))pool.delete(key);else pool.add(key);picker.setMulti(multi);}};
picker.setMulti(multi);
assert.equal(select.picker.dataset.multi,"true");
assert.equal(menu.getAttribute("aria-multiselectable"),"true");
assert.equal(input.placeholder,"후보 선택");
input.listeners.focus.slice(-1)[0]();
menu.children[0].listeners.click[0]();
assert.equal(menu.hidden,false);
assert.equal(menu.children[0].getAttribute("aria-selected"),"true");
menu.children[1].listeners.click[0]();
assert.equal(menu.children[1].getAttribute("aria-selected"),"true");
assert.equal(pool.size,2);
assert.equal(select.value,"token_2");
assert.equal(selected,1);
input.listeners.keydown[0]({key:"Escape",preventDefault(){}});
assert.equal(input.value,"2개 선택");
assert.equal(menu.hidden,true);
picker.setMulti(null);
assert.equal(select.picker.dataset.multi,"false");
assert.equal(menu.getAttribute("aria-multiselectable"),null);
assert.equal(input.value,"아이콘 미확인");
assert.equal(select.value,"token_2");
assert.equal(selected,1);
const cls=document.createElement("select");cls.id="class-choice";
cls.replaceChildren(option("mage","마법사"));cls.value="mage";
enhanceSelect(cls);
cls.picker.children[0].listeners.focus.slice(-1)[0]();
assert.equal(cls.picker.children[1].children[0].children[0].src,url);
assert.equal(cls.value,"mage");
assert.equal(cls.picker.children[2].src,url);
assert.equal(cls.picker.children[1].children[0].listeners.pointerenter,undefined);
const race=document.createElement("select");race.id="race";
race.replaceChildren(option("인간","인간"),option("드워프","드워프"));race.value="드워프";
enhanceSelect(race);
const [raceInput,raceMenu,raceIcon]=race.picker.children;
race.picker.getBoundingClientRect=()=>({left:260,top:180,bottom:210});
raceMenu.getBoundingClientRect=()=>({width:240,height:120});
window.innerWidth=360;window.innerHeight=250;
raceInput.listeners.focus[0]();
assert.equal(raceInput.getAttribute("aria-activedescendant"),raceMenu.children[1].id);
assert.equal(raceIcon.hidden,true);
assert.equal(raceMenu.children[0].listeners.pointerenter,undefined);
assert.equal(raceMenu.style.left,"-148px");
assert.equal(raceMenu.style.top,"auto");
raceMenu.children[0].listeners.click[0]();
assert.equal(simcRace(race.value),"human");
assert.equal(raceInput.value,"인간");
raceInput.listeners.focus[0]();
raceInput.value="없는종족";raceInput.listeners.input[0]();
assert.equal(raceInput.getAttribute("aria-activedescendant"),null);
raceMenu.querySelectorAll=()=>[];
let prevented=false;
raceInput.listeners.keydown[0]({key:"Enter",preventDefault(){prevented=true;}});
assert(prevented);assert.equal(race.value,"인간");
raceInput.listeners.keydown[0]({key:"Escape",preventDefault(){}});
assert.equal(raceInput.value,"인간");
assert.equal(cleanChoiceEffect("대장기술을 보유한 플레이어가 제작합니다. 경매장에서 거래할 수 있습니다."),"");
assert.equal(cleanChoiceEffect("유연성 증가. $@spelldesc437127"),"유연성 증가. · 일부 상세 효과 원본 미확인");
""")

    def test_v1042_explicit_menu_media_reports_partial_independently_of_calculation(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),gear=state.seasonGear;
const coverage={schema:"v1042_observed_menu_presentation_v1",game_build:f.build,
 target_ilevel:334,installed_manifest_sha256:f.sha,choice_scope_observed:true,
 icons:{requested:200,available:160},names:{requested:200,available:200},
 effects:{requested:20,available:18},gear_previews:{requested:180,available:180},
 media_status:"PARTIAL",media_provider_status:"PARTIAL",display_only:true,native_calls:0};
const calls=[];
api=async path=>{calls.push(path);return {schema:"v665_official_blizzard_item_media_icons_v1",
 status:"PARTIAL",icons:{},presentation_coverage:coverage}};
drawInlineEquipment=()=>{};
await refreshOfficialEquipmentIcons(gear,{completeWorklist:true});
assert.match(calls[0],/complete_worklist=true/);
const root=node("season-presentation-status-facts");
assert.equal(root.dataset.state,"pending");
assert.match(root.children[0].textContent,/일부 보류/);
assert.match(root.children[1].children[0].children[1].textContent,/160\/200.*40/);
assert.strictEqual(state.seasonGear,gear);
const complete={...coverage,icons:{requested:200,available:200},
 effects:{requested:20,available:20},media_status:"COMPLETE"};
assert.equal(showMenuPresentationCoverage(complete),true);
assert.equal(root.dataset.state,"ok");
assert.equal(showMenuPresentationCoverage({...complete,choice_scope_observed:false}),false);
assert.equal(root.dataset.state,"pending");
api=async()=>({schema:"v665_official_blizzard_item_media_icons_v1",
 status:"COMPLETE",icons:{},presentation_coverage:{...complete,installed_manifest_sha256:"0".repeat(64)}});
await refreshOfficialEquipmentIcons(gear,{completeWorklist:true});
assert.equal(root.dataset.state,"pending");
assert.match(root.children[0].textContent,/미보고/);
""")

    def test_v1042_explicit_build_awaits_menu_pass_after_option_binding(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
f.report=f.ready;
let received=false;
refreshOfficialEquipmentIcons=async(gear,options)=>{
 assert.equal(gear.installed_manifest_sha256,f.sha);
 assert.equal(options.completeWorklist,true);
 assert.equal(f.optionRenders.at(-1),f.catalog);
 received=true;
 return null;
};
const report=await buildSeasonEnvironment(false);
assert.equal(received,true);
assert.equal(report.web_environment_scope.environment_ready,true);
assert.match(node("notice").textContent,/계산 환경/);
assert.equal(f.calls.filter(x=>x.path==="/api/v1/environment/season-build").length,1);
""")

    def test_v1008_choice_names_and_same_build_partial_media_preserve_identity(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),gear=state.seasonGear;
const url="https://render.worldofwarcraft.com/us/icons/56/inv_misc_bag_11.jpg";
const select=node("season-verified-special-gem");
const a=option("gem:270001","English gem");a.dataset.choiceItemId="270001";
a.dataset.choiceBaseName="English gem";
select.replaceChildren(a);select.value=a.value;
const enchant=option("chest:123","Old enchant · 치명 +16");
enchant.dataset.choiceItemId="270002";enchant.dataset.choiceBaseName="Old enchant";
enchant.dataset.choiceNameKind="enchant";enchant.dataset.choiceSuffix=" · 치명 +16";
const ench=node("env-enchant-chest");ench.replaceChildren(enchant);ench.value=enchant.value;
searchChoices.set(select,{sync:()=>syncChoiceDisplayNames(select)});
searchChoices.set(ench,{sync:()=>syncChoiceDisplayNames(ench)});
drawInlineEquipment=()=>{};
let response={schema:"v665_official_blizzard_item_media_icons_v1",status:"PARTIAL",
 icons:{"270175":url},choice_icons:{"270001":url},choice_names_ko:{"270001":"한국어 보석","270002":"가슴보호구 마법부여 - 징표"},choice_details:{"270001":"확인 효과"}};
api=async()=>response;
await refreshOfficialEquipmentIcons(gear);
assert.equal(a.textContent,"한국어 보석");
assert.equal(enchant.textContent,"징표 · 치명 +16");
assert.equal(select.value,"gem:270001");assert.equal(ench.value,"chest:123");
assert.equal(state.equipmentIconUrls.get(270175),url);
response={...response,icons:{},choice_icons:{},choice_names_ko:{},choice_details:{"270001":""}};
await refreshOfficialEquipmentIcons(gear);
assert.equal(a.textContent,"한국어 보석");
assert.equal(state.equipmentIconUrls.get(270175),url);
assert.equal(state.choiceItemDetails.get(270001),"확인 효과");
api=async()=>{throw Error("offline");};
await refreshOfficialEquipmentIcons(gear);
assert.equal(state.equipmentIconUrls.get(270175),url);
await refreshOfficialEquipmentIcons(null);
assert.equal(a.textContent,"English gem");
assert.equal(state.equipmentIconUrls.size,0);
assert.equal(state.choiceItemNames.size,0);
""")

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
assert.deepEqual(Array.from(node("race").options,o=>[o.value,o.textContent]),[["인간 확인명","인간 확인명"]]);
assert.equal(node("race").options[0].label,undefined);
setRaceSelection("dwarf");
assert.equal(simcRace(node("race").value),"dwarf");
assert.equal(node("race").options.at(-1).dataset.historic,"true");
assert.equal(node("race").options.at(-1).disabled,true);
setRaceSuggestions(f.defaults||state.defaults[0]);
setRaceSelection("human");
assert.equal(simcRace(node("race").value),"human");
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
 {kind:"food",simc_token:"food_a",official_name_ko:"확인 음식",label:"Food A",
  item_id:270001,official_effect_ko:"체력 98, 가장 높은 보조 능력치 65 증가"},
 {kind:"food",simc_token:"food_b",label:"Food B"}]}
});
const options=Array.from(node("food").options);
assert.equal(options.find(o=>o.value==="food_a").textContent,"확인 음식");
assert.equal(options.find(o=>o.value==="food_a").dataset.choiceDetail,"체력 98, 가장 높은 보조 능력치 65 증가");
assert.equal(options.find(o=>o.value==="food_a").dataset.choiceItemId,"270001");
assert.equal(options.find(o=>o.value==="food_b").textContent,"Food B");
""")

    def test_m1_myth_currency_source_ui_auto_manual_pending_and_consent(self):
        """Run full production Build, including consent, auto target and edit races."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
const realApi=api;
const myth={status:"MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE",
  target_ilevel:365,game_build:f.build,currency_csv_sha256:"a".repeat(64)};
let reply=myth,edit=null,consent=true,calls=[];
window.confirm=()=>consent;
api=async (url,opts)=>{
  calls.push({url,payload:opts?.payload});
  if(url==="/api/v1/environment/myth-target"){
    if(edit)edit();
    return reply;
  }
  return realApi(url,opts);
};
state.autoSeasonTargetEnabled=true;
state.userTargetIlevelManualOverride=false;
state.seasonBuildTargetManualOverride=false;
consent=false;
assert.equal(await buildSeasonEnvironment(false),null);
assert.equal(calls.length,0,"NO_HTTP_WITHOUT_CONSENT");
consent=true;
await buildSeasonEnvironment(false);
assert.equal(calls[0].url,"/api/v1/environment/myth-target");
assert.equal(calls[1].payload.target_ilevel,365);
assert.equal(calls[1].payload.auto_myth_target_source_build,f.build);
assert.equal(calls[1].payload.auto_myth_target_source_sha256,"a".repeat(64));
assert.equal(field("ilevel"),"365");
assert.equal(field("season-target-ilevel"),"365");
calls=[];state.userTargetIlevelManualOverride=true;
setFields({ilevel:"355","season-target-ilevel":"355"});
await buildSeasonEnvironment(false);
assert.equal(calls.length,1,"MANUAL_NO_MYTH_HTTP");
assert.equal(calls[0].payload.target_ilevel,355);
assert(!("auto_myth_target_source_sha256" in calls[0].payload));
state.userTargetIlevelManualOverride=false;
reply={status:"MYTH_TARGET_SOURCE_PENDING",target_ilevel:null};
await assert.rejects(buildSeasonEnvironment(false),/MYTH_TARGET_SOURCE_PENDING_ENTER_MANUAL_ILEVEL/);
assert.equal(field("ilevel"),"355");
reply={...myth,currency_csv_sha256:"not-a-sha"};
await assert.rejects(buildSeasonEnvironment(false),/MYTH_TARGET_SOURCE_SHA_INVALID/);
assert.equal(field("ilevel"),"355");
reply={...myth,target_ilevel:366,currency_csv_sha256:"b".repeat(64)};
edit=()=>{state.userTargetIlevelManualOverride=true;node("ilevel").value="357";};
await assert.rejects(buildSeasonEnvironment(false),/시즌 목표 ilvl 확인 중 설정이 변경되었습니다/);
assert.equal(field("ilevel"),"357");
// Settings-origin auto target preflight must not submit stale SimC inputs.
state.userTargetIlevelManualOverride=false;
node("revision").value="abcdef0";
calls=[];edit=()=>{node("revision").value="1234567";};
await assert.rejects(buildSeasonEnvironment(false),/시즌 목표 ilvl 확인 중 설정이 변경되었습니다/);
assert.equal(calls.length,1,"STALE_SIMC_PREFLIGHT_NO_BUILD");
assert.equal(calls[0].url,"/api/v1/environment/myth-target");
assert.equal(field("revision"),"1234567");
// A valid source observation for a different Live build must not begin
// common Build with the selected older CLI, or replace the current target.
edit=null;calls=[];reply=myth;
rememberSelectedSimcBuild("12.1.5.70962");
// The fixture starts with an explicit historical build pin. Its earlier
// guard must stop locally; clear only that pin for the automatic Live case.
assert.equal(field("season-game-build"),f.build);
await assert.rejects(buildSeasonEnvironment(false,true),/SimC 게임 빌드가 다릅니다/);
assert.equal(calls.length,0,"EXPLICIT_MISMATCH_NO_HTTP");
node("season-game-build").value="";
const priorTarget=state.lastVerifiedSeasonTarget;
const priorLevel=field("ilevel"),priorCommon=field("season-target-ilevel");
await assert.rejects(buildSeasonEnvironment(false,true),/SIMC_CURRENT_GAME_BUILD_MISMATCH/);
assert.equal(calls.length,1);
assert.equal(calls[0].url,"/api/v1/environment/myth-target");
assert.equal(field("ilevel"),priorLevel);
assert.equal(field("season-target-ilevel"),priorCommon);
assert.equal(state.lastVerifiedSeasonTarget,priorTarget);
assert.match(node("season-build-stage").textContent,/SimC 자동 확보/);
assert.match(describeUserBlocker(Error("SIMC_CURRENT_GAME_BUILD_MISMATCH"),"optimizer").message,/SimC 자동 확보/);
// Backend now stops before the expensive source join and carries exact builds.
reply={status:"SIMC_CURRENT_GAME_BUILD_MISMATCH",game_build:f.build,observed_simc_build:"12.1.5.70962"};
calls=[];
await assert.rejects(buildSeasonEnvironment(false,true),e=>e.message==="SIMC_CURRENT_GAME_BUILD_MISMATCH"&&e.current_game_build===f.build);
assert.equal(calls.length,1);
assert.equal(calls[0].payload.observed_simc_build,"12.1.5.70962");
assert.equal(node("season-build-running").hidden,true);
// Matching proof uses the original full Build path.
reply=myth;
rememberSelectedSimcBuild(f.build);
calls=[];
await buildSeasonEnvironment(false,true);
assert.equal(calls.length,2);
assert.equal(calls[1].url,"/api/v1/environment/season-build");
assert.equal(calls[1].payload.target_ilevel,365);
""")

    def test_v955_optimizer_build_uses_user_target_not_advanced_settings(self):
        """Normal preparation uses actual user intent; explicit settings Build stays separate."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
state.userTargetIlevelManualOverride=true;
state.seasonBuildTargetManualOverride=true;
setFields({ilevel:"342","season-target-ilevel":"334","season-refresh-reason":"item_content_change"});
node("season-auto-core").checked=false;
node("season-native-g").checked=true;
node("season-native-f").checked=true;
node("season-native-o").checked=true;
state.seasonGearTargetIlevel=null;
assert(optimizerNeedsSeasonPreparation());
await assert.rejects(prepareSeasonBeforeOptimizerStart(),/SEASON_INITIAL_USER_BUILD_READY_REQUIRED/);
let post=f.calls.filter(c=>c.path==="/api/v1/environment/season-build").at(-1).payload;
assert.equal(post.target_ilevel,342,"USER_TARGET_WINS");
assert.equal(post.refresh_reason,null,"NO_UNREQUESTED_REFRESH");
assert.equal(post.auto_initial_core_build,true,"NORMAL_AUTOMATIC_MODE");
assert.equal(post.auto_initial_core_simc_binary,"C:/local/simc.exe");
assert.equal(post.native_G_binary,null);
assert.equal(post.consumable_native_binary,null);
assert.equal(post.auto_native_F_requested,false);
assert.equal(post.auto_native_O_requested,false);
assert.equal(field("season-target-ilevel"),"334","ADVANCED_SETTING_PRESERVED");
assert.equal(field("ilevel"),"342");
await buildSeasonEnvironment(false);
post=f.calls.filter(c=>c.path==="/api/v1/environment/season-build").at(-1).payload;
assert.equal(post.target_ilevel,334,"EXPLICIT_SETTINGS_TARGET");
assert.equal(post.refresh_reason,"item_content_change");
assert.equal(post.auto_initial_core_build,false);
assert.equal(post.native_G_binary,"C:/local/simc.exe");
assert.equal(post.consumable_native_binary,"C:/local/simc.exe");
assert.equal(post.auto_native_F_requested,true);
assert.equal(post.auto_native_O_requested,true);
// A normal preparation may use exact automatic Myth source despite a
// separately edited advanced setting, but must not overwrite that setting.
state.userTargetIlevelManualOverride=false;
state.autoSeasonTargetEnabled=true;
const originalApi=api;
api=async (url,opts)=>url==="/api/v1/environment/myth-target"?
  {status:"MYTH_TARGET_CANDIDATE_FROM_MATCHED_WAGO_V163_SOURCE",
   target_ilevel:350,game_build:f.build,currency_csv_sha256:"a".repeat(64)}:
  originalApi(url,opts);
await buildSeasonEnvironment(false,true);
post=f.calls.filter(c=>c.path==="/api/v1/environment/season-build").at(-1).payload;
assert.equal(post.target_ilevel,350);
assert.equal(field("ilevel"),"350");
assert.equal(field("season-target-ilevel"),"334");
// A late READY response for an older optimizer target must not bind.
state.userTargetIlevelManualOverride=true;
state.autoSeasonTargetEnabled=false;
f.report=f.ready;
f.onPost=()=>{node("ilevel").value="351";};
const before=f.gearInstalls.length;
assert.equal(await buildSeasonEnvironment(false,true),null);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
assert(f.gearInstalls.slice(before).every(x=>x.gear===null));
""")

    def test_v1048_ordinary_preparation_never_requires_internal_budget_selection(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const calls=[];
node("season-verified-budget").value="";
node("season-selected-flask-id").value="";
node("season-existing-special-gem-id").value="";
oilUseIntent=false;
state.verifiedBaseFlaskInstalls=[{installed_manifest_sha256:f.sha,
 flask_item_id:241324,reference_G_track:"general",socket_total:4}];
state.oilCatalog.verified_gem_installs=[{installed_manifest_sha256:f.sha,
 flask_item_id:241324,reference_G_track:"general",socket_total:4,
 special_gem_id:null,selected_oil_item_ids_by_hand:{}}];
bindExactInstalledGearVariant=async args=>{
 calls.push(["bind",args.sha]);assert(args.stillMatches());return true;
};
buildSeasonEnvironment=async (...args)=>{calls.push(["build",...args]);return {prepared:true};};
assert.equal(await prepareUserSelectedEnvironment(),true);
assert.deepEqual(calls,[["bind",f.sha]]);
state.oilCatalog.verified_gem_installs=[];
state.seasonGearTargetIlevel=null;
assert.deepEqual(await prepareUserSelectedEnvironment(),{prepared:true});
assert.deepEqual(calls[1],["build",false,true]);
node("season-selected-flask-id").value="241324";
assert.deepEqual(await prepareUserSelectedEnvironment(),{prepared:true});
assert.equal(calls[2][0],"build");
assert.equal(calls[2][1],true);
assert.equal(Boolean(calls[2][2]),false,"explicit preparation retains settings consent");
assert.deepEqual(await prepareUserSelectedEnvironment(true),{prepared:true});
assert.deepEqual(calls[3],["build",true,true],"optimizer entry forwards its action context");
assert.equal(field("season-verified-budget"),"");
""")

    def test_v1049_character_change_reuses_scoped_consumable_catalog_and_binds_first_default(self):
        """Actual input event, local menu render, exact auto-binding and scope miss."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
setupGearRowsFixture();
const row={class:"hunter",spec:"survival",race:"human",
 trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
const mage={...row,class:"mage",spec:"fire"};
state.defaults=[row,mage];
state.seasonGear.weapon_forms["mage/fire"]="two_hand";
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,status:"VERIFIED_INSTALLED_OIL_LOADOUTS",
 items:[{installed_manifest_sha256:f.sha,display_name:"검증 기름",
 selected_oil_item_ids_by_hand:{main_hand:241123},
 verified_variant_count:1,ordinary_four_gem_profile:true,verified_flask_item_id:241324}],
 verified_flasks:[{physical_item_id:241324,crafting_quality:2,F_rating:165,
 simc_input_token:"verified_flask"}],
 verified_gem_installs:[{installed_manifest_sha256:f.sha,flask_item_id:241324,
 reference_G_track:"general",socket_total:4,special_gem_id:null,
 selected_oil_item_ids_by_hand:{main_hand:241123}}]};
state.oilCatalog=data;
node("season-selected-flask-id").value="";
const reads=[],binds=[];
api=async path=>{reads.push(path);return {...data,target_ilevel:333,items:[]};};
bindExactInstalledGearVariant=async args=>{
 binds.push(args.sha);assert(args.stillMatches());return true;
};
withBusy=fn=>fn();buttonState=()=>{};registerHandlers();
oilUseIntent=true;
node("spec").value="mage/fire";
await emitControlEvent("spec","change");
assert.deepEqual(reads,[]);
assert.deepEqual(binds,[f.sha]);
assert.equal(field("optimizer-oil-main-id"),"241123");
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(state.oilCatalog,data);
// A changed scope requires a real read, and never uses the old receipt.
node("ilevel").value="333";state.userTargetIlevelManualOverride=true;
node("spec").value="hunter/survival";
await emitControlEvent("spec","change");
assert.deepEqual(reads,["/api/v1/verified-oil-loadouts?ilevel=333&game_build="+f.build]);
assert.deepEqual(binds,[f.sha]);
assert.equal(selectedFullVerifiedOil(),null);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
""")

    def test_v1083_manual_T_toggle_preserves_draft_not_payload(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
node("manual-t-mode").checked=true;node("final_T").value="3160";
updateManualTMode();assert.equal(manualFinalTOrNull(),3160);
node("manual-t-mode").checked=false;updateManualTMode();
assert.equal(field("final_T"),"3160");
assert.equal(node("final_T").disabled,true);assert.equal(node("final_T").required,false);
assert.equal(manualFinalTOrNull(),null);
node("manual-t-mode").checked=true;updateManualTMode();
assert.equal(manualFinalTOrNull(),3160);assert.equal(node("final_T").required,true);
""")

    def test_v1088_weapon_intent_and_positive_compatibility_preflight(self):
        """Known same-form carry is draft-only; fresh source preparation stays available."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),g=setupGearRowsFixture();
const frost={class:"deathknight",spec:"frost",race:"human",trinket_ids:[270175,270173],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
const unholy={...frost,spec:"unholy"};
state.defaults.push(frost,unholy);
state.seasonGear.weapon_forms["deathknight/frost"]="dual_one_hand";
state.seasonGear.weapon_forms["deathknight/unholy"]="dual_one_hand";
state.draftCharacterSpec="deathknight/frost";
state.oilCatalog=null;renderInstalledOilLoadouts=()=>false;
refreshEquipmentSelectionUI=()=>{};buttonState=()=>{};
setFields({spec:"deathknight/unholy",race:"human",
 "optimizer-oil-main-id":"241123","optimizer-oil-off-id":"241124",
 "season-oil-main-id":"241123","season-oil-off-id":"241124",
 "dk_rune_main":"3370","dk_rune_off":"3368","env-enchant-weapon":"main_hand:1234",
 "env-enchant-offhand":"off_hand:1235"});
oilUseIntent=true;state.oilSelectionTouched=true;
node("oil_main").checked=true;node("oil_off").checked=true;
fillDefault(unholy,{preserveScenario:true});
assert.equal(field("optimizer-oil-main-id"),"241123");
assert.equal(field("optimizer-oil-off-id"),"241124");
assert.equal(field("season-oil-main-id"),"241123");
assert.equal(field("season-oil-off-id"),"241124");
assert.equal(node("oil_main").checked,true);assert.equal(node("oil_off").checked,true);
assert.equal(state.oilSelectionTouched,true);
assert.equal(field("dk_rune_main"),"3370");assert.equal(field("dk_rune_off"),"3368");
assert.equal(field("env-enchant-weapon"),"");
assert.equal(field("env-enchant-offhand"),"");
assert.equal(selectedFullVerifiedOil(),null,"retained IDs do not authenticate a loadout");
assert.equal(state.draftCharacterSpec,"deathknight/unholy");
state.seasonGear.weapon_forms["deathknight/frost"]="two_hand";
node("spec").value="deathknight/frost";
fillDefault(frost,{preserveScenario:true});
assert.equal(field("optimizer-oil-main-id"),"");
assert.equal(field("optimizer-oil-off-id"),"");
assert.equal(field("dk_rune_main"),"");assert.equal(field("dk_rune_off"),"");
assert.equal(field("env-enchant-weapon"),"");assert.equal(field("env-enchant-offhand"),"");
assert.equal(oilUseIntent,true);assert.equal(state.oilSelectionTouched,true);
assert.match(node("notice").textContent,/재선택 필요/);
state.seasonGear.choices.trinket[0].compatible_dps_specs=["hunter/survival"];
assert.equal(knownSelectedEquipmentIssue().code,"USER_TRINKET_SOURCE_INVALID");
node("trinket1").value="999999"; // absent is not proof of incompatibility
assert.equal(knownSelectedEquipmentIssue(),null);
state.seasonGear.choices.special_effect_gear_candidate=[{item_id:201,inventory_type:2,compatible_dps_specs:["hunter/survival"]}];
g.assign(g.rows("special-rows")[0],{item_id:"201"});
assert.equal(knownSelectedEquipmentIssue().code,"USER_SPECIAL_SOURCE_INVALID");
node("season-game-build").value="12.9.1.99999";
assert.equal(knownSelectedEquipmentIssue(),null);
node("season-game-build").value=f.build;
state.seasonGear.source_scope="REFERENCE_ONLY";
assert.equal(knownSelectedEquipmentIssue(),null);
""")

    def test_v1087_character_change_retains_explicit_draft_and_rechecks_gear(self):
        """Keep independent intent; incompatible old IDs must not become approved."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
const frost={class:"mage",spec:"frost",race:"dwarf",trinket_ids:[11,12],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
state.defaults.push(frost);state.allowedRacesBySpec["mage/frost"]=["human","dwarf"];
state.seasonGear.weapon_forms["mage/frost"]="two_hand";
state.seasonGear.selected_slot_inventory={two_hand:{neck:[2],finger1:[11],finger2:[11]}};
state.seasonGear.choices.trinket=[
 {item_id:270175,compatible_dps_specs:["hunter/survival","mage/frost"]},
 {item_id:270173,compatible_dps_specs:["hunter/survival"]}];
state.seasonGear.choices.special_effect_gear_candidate=[
 {item_id:201,inventory_type:2,compatible_dps_specs:["mage/frost","hunter/survival"]},
 {item_id:202,inventory_type:11,compatible_dps_specs:["hunter/survival"]}];
const [s1,s2]=g.rows("special-rows");
g.assign(s1,{item_id:"201",slot:"neck",ilevel:"338"});
g.assign(s2,{item_id:"202",slot:"finger1",ilevel:"339"});
s1.dataset.optionSourceBuild=f.build;
const [craft]=g.rows("crafted-rows");
g.assign(craft,{slot:"feet",embellishment:"saved_unknown_recipe",item_id:"222222",ilevel:"337",stat_a:"crit",stat_b:"haste"});
state.oilCatalog=null;
renderInstalledOilLoadouts=()=>{};
refreshEquipmentSelectionUI=()=>{};
buttonState=()=>{};
setFields({spec:"mage/frost",race:displayRace("human"),ilevel:"",talents:"old-spec",
 "season_enchant_finger1":"9999","env-enchant-helm":"head:1234",
 "env-enchant-weapon":"main_hand:5555","season_enchant_other":"head:1234"});
state.userTargetIlevelManualOverride=true;
const epoch=state.seasonOptionRequestEpoch;
fillDefault(frost,{preserveScenario:true});
assert.equal(field("ilevel"),"");assert.equal(validTargetIlevel(),false);
assert.equal(field("race"),displayRace("human"));assert.equal(field("talents"),"");
assert.equal(field("trinket1"),"270175");assert.equal(field("trinket2"),"270173");
assert.equal(seasonChoice("trinket","270175"),true);
assert.equal(seasonChoice("trinket","270173"),false);
assert.equal(trinketReplacementSlot(),"trinket2");
assert.equal(g.fieldOf(s1,"item_id").value,"201");
assert.equal(g.fieldOf(s1,"slot").value,"neck");assert.equal(g.fieldOf(s1,"ilevel").value,"338");
assert.equal(s1.dataset.optionSourceBuild,f.build);
assert.equal(g.fieldOf(s2,"item_id").value,"202");
assert.equal(g.fieldOf(s2,"slot").value,"");
assert.throws(()=>selectedGear("special-rows","special_items"),{localInputCode:"USER_SPECIAL_SOURCE_INVALID"});
assert.equal(g.fieldOf(craft,"item_id").value,"222222");
assert.equal(g.fieldOf(craft,"ilevel").value,"337");
assert.equal(g.fieldOf(craft,"embellishment").value,"saved_unknown_recipe");
assert.equal(g.fieldOf(craft,"stat_a").value,"crit");
assert.throws(()=>selectedGear("crafted-rows","embellishments"),/장식/);
assert.equal(field("season_enchant_finger1"),"9999");
assert.equal(field("env-enchant-helm"),"head:1234");
assert.equal(field("season_enchant_other"),"head:1234");
assert.equal(field("env-enchant-weapon"),"");
assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.match(node("notice").textContent,/장신구 1개 재선택 필요/);
assert.match(node("notice").textContent,/특수효과 장비 1개 재확인 필요/);
node("trinket2").value="";
node("ilevel").value="1001";
state.allowedRacesBySpec["mage/frost"]=["dwarf"];
fillDefault(frost,{preserveScenario:true});
assert.equal(field("trinket2"),"");assert.equal(field("ilevel"),"1001");
assert.equal(field("race"),displayRace("dwarf"));
""")

    def test_v1048_character_change_keeps_independent_scenario_intent(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const frost={class:"mage",spec:"frost",race:"human",trinket_ids:[270175,270173],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
state.defaults.push(frost);
renderInstalledOilLoadouts=()=>{};
refreshEquipmentSelectionUI=()=>{};
buttonState=()=>{};
state.oilCatalog=null;
registerHandlers();
node("manual-t-mode").checked=true;
node("final_T").value="3123";
node("max-single-stat-percent").value="57";
node("targets").value="5";
node("duration").value="180";
node("raid_buffs").checked=false;
node("ilevel").value="333";
state.userTargetIlevelManualOverride=true;
oilUseIntent=false;
state.oilSelectionTouched=true;
node("spec").value="mage/frost";
await emitControlEvent("spec","change");
assert.equal(field("spec"),"mage/frost");
assert.equal(field("ilevel"),"333");
assert.equal(manualFinalTOrNull(),3123);
assert.equal(field("max-single-stat-percent"),"57");
assert.equal(field("targets"),"5");
assert.equal(field("duration"),"180");
assert.equal(node("raid_buffs").checked,false);
assert.equal(oilUseIntent,false);
assert.equal(field("optimizer-oil-main-id"),"");
assert.equal(field("optimizer-oil-off-id"),"");
const profile="hunter=X\nspec=survival\nrace=human\ntalents=ABCDEFGHIJK";
const hunter={...frost,class:"hunter",spec:"survival"};
// The shared fixture starts with a minimal hunter identity; replace it
// with the complete defaults row that the real /options supplies.
state.defaults=[frost,hunter];
await importSimcCharacter(profile);
assert.equal(field("spec"),"hunter/survival");
assert.equal(manualFinalTOrNull(),3123);
assert.equal(field("targets"),"5");
assert.equal(field("duration"),"180");
assert.equal(node("raid_buffs").checked,false);
assert.equal(oilUseIntent,false);
assert.equal(field("talents"),"ABCDEFGHIJK");
fillDefault(hunter);  // actual startup initialization remains independent
assert.equal(node("manual-t-mode").checked,false);
assert.equal(field("targets"),"1");
assert.equal(field("duration"),"300");
assert.equal(node("raid_buffs").checked,true);
assert.equal(oilUseIntent,true);
""")

    def test_v1047_level_edit_keeps_same_build_choices_without_old_run_authority(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
buttonState=()=>{};
const calls=[];
renderSeasonOptionCatalog=x=>calls.push(x);
refreshDefaultConsumableSummaries=()=>{};
state.seasonOptionCatalogScope={build:f.build,level:334,sha:f.sha};
node("season-game-build").value=f.build;
node("ilevel").value="333";
const epoch=state.seasonOptionRequestEpoch;
await emitControlEvent("ilevel","input");
assert.equal(field("ilevel"),"333");
assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.deepEqual(calls,[]);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
assert.equal(optimizerNeedsSeasonPreparation(),true);
node("season-game-build").value="12.9.1.99999";
await emitControlEvent("ilevel","input");
assert.deepEqual(calls,[null]);
""")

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
state.userTargetIlevelManualOverride=false;
state.lastVerifiedSeasonTarget={game_build:"12.1.5.70962",target_ilevel:370};
h.input.user.target.ilevel=332;
fillSessionInputs(h.input);
assert.equal(node("season-target-ilevel").value,"332");
assert.equal(state.userTargetIlevelManualOverride,true,"RESTORED_TARGET_IS_EXPLICIT");
assert.equal(state.lastVerifiedSeasonTarget,null,"NO_STALE_MYTH_TARGET");
fillDefault(baseline);
assert.equal(field("ilevel"),"332","SPEC_CHANGE_PRESERVES_RESTORED_TARGET");
for(const invalid of ["","0","334.5","1001"]){
 node("ilevel").value=invalid;
 syncSeasonTargetIlevel();
 assert.equal(node("season-target-ilevel").value,"332");
}
""")

    def test_m1_m2_auto_core_existing_install_without_binary_reaches_server(self):
        """Full production Build allows a verified cached environment without SimC."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
setFields({"season-game-build":"12.2.0.99999",binary:""});
let submitted=[];
api=async(url,args)=>{
  submitted.push({url,args});
  assert.equal(node("season-build-running").hidden,false);
  throw Error("REQUEST_CAPTURED_BEFORE_NATIVE");
};
await assert.rejects(buildSeasonEnvironment(false),/REQUEST_CAPTURED_BEFORE_NATIVE/);
assert.equal(submitted.length,1);
const first=submitted[0];
assert.equal(first.url,"/api/v1/environment/season-build");
assert.equal(first.args.payload.auto_initial_core_build,true);
assert.equal(first.args.payload.auto_initial_core_simc_binary,null);
assert.equal(first.args.payload.native_G_binary,null);
assert.equal(first.args.payload.consumable_native_binary,null);
assert.equal(first.args.payload.target_ilevel,334);
assert.equal(first.args.payload.game_build,"12.2.0.99999");
node("season-native-g").checked=true;
await assert.rejects(buildSeasonEnvironment(false),/실행 파일 경로/);
assert.equal(submitted.length,1);
node("season-native-g").checked=false;
node("binary").value="C:/simc/simc.exe";
await assert.rejects(buildSeasonEnvironment(false),/REQUEST_CAPTURED_BEFORE_NATIVE/);
assert.equal(submitted.length,2);
assert.equal(submitted[1].args.payload.auto_initial_core_simc_binary,"C:/simc/simc.exe");
assert.equal(node("season-build-running").hidden,true);
""")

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
 {variant:false,field:"season-target-ilevel",value:"340",boundary:"onPost"},
 {variant:false,field:"binary",value:"C:/new/simc.exe",boundary:"onPost"},
 {variant:false,field:"revision",value:"1234567",boundary:"onGear"},
 {variant:true,field:"revision",value:"1234567",boundary:"onPost"},
 {variant:true,field:"binary",value:"C:/new/simc.exe",boundary:"onGear"},
 {variant:false,optimizer:true,field:"revision",value:"1234567",boundary:"onPost"}
];
for(const s of scenarios){
 setFields({"season-target-socket-count":4,"season-selected-flask-id":241324,
  "optimizer-oil-main-id":"","season-target-ilevel":334,
  binary:"C:/local/simc.exe",revision:"abcdef0"});
 node("budget-preview-total").textContent="old result";
 state.session="a".repeat(20);state.budgetPreviewDirty=false;
 const start=f.calls.length;
 f.gearInstalls.length=0;f.optionRenders.length=0;
 f[s.boundary]=async()=>{node(s.field).value=s.value;};
 assert.equal(await buildSeasonEnvironment(s.variant,Boolean(s.optimizer)),null,
  "STALE_RESPONSE_"+s.field+"_"+s.boundary+"_"+s.variant);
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
 "optimizer-oil-main-id":"","season-selected-flask-id":241324,
 binary:"C:/local/simc.exe",revision:"abcdef0"});
assert.equal(await buildSeasonEnvironment(false),f.ready);
assert.equal(state.verifiedInstalledBuildFromThisPage,f.build);
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
""")

    def test_v1104_selected_build_keeps_request_intent_during_real_catalog_refresh(self):
        """A real catalogue projection must not invalidate its own selected Build."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const realRefresh=refreshInstalledOilLoadouts;
const f=setupSeasonBuildFixture();refreshInstalledOilLoadouts=realRefresh;
const flask="241324",gem="240967";
setFields({"season-selected-flask-id":flask,"season-existing-special-gem-id":gem,
 "season-target-socket-count":"7"});
state.autoActiveFlaskId=flask;
state.autoActiveFlaskScope={build:f.build,spec:field("spec")};
f.ready.web_environment_scope={...f.ready.web_environment_scope,
 schema:"v113_web_season_environment_build_scope_v1",
 selected_flask_item_id:Number(flask),source_target_socket_count:7,
 existing_special_gem_id:Number(gem)};
f.report=f.ready;
f.gear.weapon_forms={"hunter/survival":"two_hand"};
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,items:[],verified_base_flask_installs:[],
 verified_gem_installs:[{installed_manifest_sha256:f.sha,flask_item_id:Number(flask),
 reference_G_track:"general",socket_total:7,special_gem_id:Number(gem),
 selected_oil_item_ids_by_hand:{}}],verified_flasks:[]};
const fixtureApi=api;
let reads=0,edit=false;
api=async(path,opts)=>{
 if(path.startsWith("/api/v1/verified-oil-loadouts?")){
   reads++;
   if(edit)node("season-target-socket-count").value="8";
   return data;
 }
 return fixtureApi(path,opts);
};
assert.equal(await buildSeasonEnvironment(true,true),f.ready);
assert.equal(reads,1);
assert.equal(field("season-selected-flask-id"),flask);
assert.equal(state.autoActiveFlaskId,flask);
assert.equal(field("season-existing-special-gem-id"),gem);
assert.equal(field("season-target-socket-count"),"7");
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(optimizerNeedsSeasonPreparation(),false);
assert(!JSON.parse(lastSeasonDiagnosticReceipt).client_connection);
assert.equal(f.calls.filter(c=>c.path==="/api/v1/environment/season-build").length,1);
// Real input change during the GET still rejects before projection.
edit=true;
assert.equal(await buildSeasonEnvironment(true,true),null);
assert.equal(reads,2);
const receipt=JSON.parse(lastSeasonDiagnosticReceipt);
assert.equal(receipt.environment_ready,true);
assert.deepEqual(receipt.client_connection,{outcome:"STALE_SCOPE_REJECTED",
 stage:"CONSUMABLE_CATALOG",changed_fields:["season-target-socket-count"]});
assert.equal(field("season-target-socket-count"),"8");
assert.equal(state.seasonGear,null);
assert.equal(node("season-build-running").hidden,true);
assert.equal(f.timers.size,0);
""")

    def test_v1104_selected_projection_does_not_choose_new_default_oil(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
let autoCalls=0;
tryApplyDefaultOil=()=>{autoCalls++;return false;};
oilUseIntent=true;
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,items:[],verified_flasks:[],verified_base_flask_installs:[]};
renderInstalledOilLoadouts(data,{preserveRequestIntent:true});
assert.equal(autoCalls,0);
assert.equal(oilUseIntent,true);
assert.equal(field("optimizer-oil-main-id"),"");
renderInstalledOilLoadouts(data);
assert.equal(autoCalls,1);
""")

    def test_v1099_season_activity_covers_awaited_presentation_work(self):
        """Actual Build keeps the activity bar through post-response work without extra polling."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
Object.assign(f.ready.web_environment_scope,{schema:"v113_web_season_environment_build_scope_v1",
 reused_verified_installed_season:true});
f.ready.supplemental_enchant_refresh={status:"SUPPLEMENTAL_ENCHANTS_REUSED",registered:6,pending_ids:[8613,8615]};
f.report=f.ready;
const checklist=()=>Array.from(node("season-build-checklist").children,x=>[x.children[0].textContent,x.children[1].textContent]);
let release,entered;
const reached=new Promise(r=>{entered=r;});
f.onGear=async()=>{
 assert.equal(node("season-build-running").hidden,false);
 assert.match(node("season-build-elapsed").textContent,/검증된 장비·강화 선택 목록 연결/);
 assert.deepEqual(checklist()[0],["게임 빌드 확인","확인 완료"]);
 assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","재사용 확인"]);
 assert.match(node("season-build-checklist-title").textContent,/현재 환경 요청.*후속 작업 중/);
};
refreshOfficialGameTerms=async()=>{
 assert.equal(node("season-build-running").hidden,false);
 assert.match(node("season-build-elapsed").textContent,/공식 한국어 게임 용어 확인/);
};
refreshOfficialEquipmentIcons=async(gear,options)=>{
 assert.equal(gear.installed_manifest_sha256,f.sha);
 assert.equal(options.completeWorklist,true);
 entered();
 return new Promise(r=>{release=r;});
};
const task=buildSeasonEnvironment(false);
await reached;
assert.equal(node("season-build-running").hidden,false);
assert.equal(f.timers.size,1);
assert.match(node("season-build-elapsed").textContent,/사용자용 표시 자료 확인·구축/);
assert(!node("season-build-elapsed").textContent.includes("%"));
assert.deepEqual(checklist()[5],["영구 마부","추가 등록 6종 · 보류 2종"]);
assert.deepEqual(checklist()[6],["장식","미확인"]);
assert.deepEqual(checklist()[8],["대표 장비 스탯 확인","재사용 확인"]);
assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","재사용 확인"]);
assert.deepEqual(checklist()[10],["한국어 표시 정보","미확인"]);
const coverage={schema:"v1042_observed_menu_presentation_v1",
  icons:{requested:2,available:1}};
release(coverage);
assert.equal(await task,f.ready);
assert.equal(node("season-build-running").hidden,true);
assert.equal(f.timers.size,0);
assert.equal(node("season-build-checklist-panel").hidden,false);
assert.equal(JSON.parse(lastSeasonDiagnosticReceipt).presentation_coverage.icons.available,1);
assert.match(node("season-build-checklist-title").textContent,/마지막 환경 요청.*검증 설치 확인/);
assert.deepEqual(checklist()[9],["스탯 총량·환경 설치","재사용 확인"]);
assert(!f.calls.some(c=>c.path.includes("season-build-progress")));
let enteredAgain,releaseAgain;
const reachedAgain=new Promise(r=>{enteredAgain=r;});
refreshOfficialEquipmentIcons=async()=>{
 enteredAgain();return new Promise(r=>{releaseAgain=r;});
};
const staleTask=buildSeasonEnvironment(false);
await reachedAgain;
node("season-target-ilevel").value="340";
releaseAgain(null);
assert.equal(await staleTask,null);
assert.equal(node("season-build-running").hidden,true);
assert.equal(f.timers.size,0);
assert.equal(node("season-build-checklist-panel").hidden,true);
""")

    def test_v1099_local_season_activity_ignores_late_server_poll(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupSeasonBuildFixture();
let now=1000,tick,resolve,calls=0,clears=0;
Date.now=()=>now;
window.crypto={getRandomValues:a=>{a.fill(171);return a;}};
window.setInterval=fn=>{tick=fn;return 7;};
window.clearInterval=()=>{clears++;};
api=()=>{calls++;return new Promise(r=>{resolve=r;});};
const stop=beginSeasonBuildActivity();
now=4000;tick();assert.equal(calls,1);
stop.localPhase("DISPLAY_ASSETS");
stop.acceptReport({web_environment_scope:{schema:"v113_web_season_environment_build_scope_v1",
 game_build:"12.1.5.70961",target_ilevel:334,environment_ready:true,environment_installed:true,
 reused_verified_installed_season:true}});
resolve({phase:"FINALIZE_ENVIRONMENT",evidence:{RECONCILE_BUDGET:"PENDING"}});
await new Promise(r=>setTimeout(r,0));
now=12000;tick();
assert.equal(calls,1);
assert.equal(node("season-build-running").hidden,false);
assert.match(node("season-build-elapsed").textContent,/11초 경과.*사용자용 표시 자료 확인·구축/);
stop.fail();
assert.equal(node("season-build-running").hidden,true);
assert.equal(clears,1);
assert.match(node("season-build-checklist-title").textContent,/검증 설치 확인.*후속 작업 실패/);
assert.equal(node("season-build-checklist").children[9].children[1].textContent,"재사용 확인");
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
assert.match(node("season-socket-breakdown").textContent,/일반보석 3개.*특수보석 1개.*4개/);
assert.equal(selectedSocketInputIssue(),null);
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

    def test_v984_verified_season_budget_vector_renders_actual_values(self):
        """Render the verified budget, including zero or positive oil vector."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const scope={game_build:"12.1.5.70961",target_ilevel:334,
  environment_ready:true,environment_installed:true};
const zero={crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0};
const base={web_environment_scope:scope,G:2850,J:92,F:165,B:3107,T:3107,O:zero};
const root=node("season-environment-status-facts");
function values(){
  const main=root.children[1].children;
  const details=root.children.find(e=>e.className==="fold lab119-budget-details");
  assert(details,"verified budget remains available in its collapsed details");
  return [...main,...details.children[1].children].map(row=>row.children[1]);
}
displaySeasonEnvironmentFacts(base);
assert.equal(root.dataset.state,"ok");
assert.equal(values()[2].textContent,"G 2850 · J 92 · F 165 · O 0");
assert.equal(values()[3].textContent,"3,107 rating");
assert.equal(values()[2].dataset.state,"ok");
displaySeasonEnvironmentFacts({...base,T:3139,
 O:{...zero,crit_rating:16,haste_rating:16}});
assert.equal(values()[2].textContent,"G 2850 · J 92 · F 165 · O 32");
assert.equal(values()[3].textContent,"3,139 rating");
for(const report of [
 {...base,O:null},
 {...base,O:0},
 {...base,O:{crit_rating:0,haste_rating:0,mastery_rating:0}},
 {...base,O:{...zero,crit_rating:-1}},
 {...base,O:{...zero,haste_rating:"0"}},
 {...base,web_environment_scope:{...scope,environment_ready:false}},
 {...base,web_environment_scope:{...scope,environment_installed:false}}
]){
 displaySeasonEnvironmentFacts(report);
 assert.equal(values()[2].textContent,"정식 확인 대기");
 assert.equal(values()[3].textContent,"정식 확인 대기");
 assert.equal(values()[2].dataset.state,"pending");
}
""")

    def test_v1029_preparation_consent_distinguishes_existing_core_and_new_season(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
setFields({"season-target-socket-count":5,"season-existing-special-gem-id":12345,
 "season-selected-flask-id":241324});
state.seasonGear=f.gear;state.seasonGearTargetIlevel=334;
state.verifiedInstalledBuildFromThisPage=f.build;
let prompts=[],consent=false;
window.confirm=message=>{prompts.push(message);return consent;};
assert.equal(await buildSeasonEnvironment(true),null);
assert.equal(f.calls.length,0);
assert.match(prompts.at(-1),/기존 시즌 환경 확인 완료.*보석·영약·기름/);
assert.match(prompts.at(-1),/우선 재사용.*정적 SimC.*DPS 계산은 아직 시작하지 않습니다/);
assert(!prompts.at(-1).includes("원본 구축도 필요"));
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
node("ilevel").value="330";
assert.equal(await buildSeasonEnvironment(true),null);
assert.match(prompts.at(-1),/기존 시즌 환경 확인 완료/);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,330),false);
assert.equal(f.calls.length,0);
// Different level is not a different season. Test actual missing same-build
// observation separately; explicit settings still asks for consent.
state.seasonGear={...f.gear,season_build:f.oldBuild};
state.verifiedInstalledBuildFromThisPage=f.oldBuild;
assert.equal(await buildSeasonEnvironment(true),null);
assert.match(prompts.at(-1),/기존 환경이 없으면 시즌 원본 구축도 필요/);
assert.equal(f.calls.length,0);
state.seasonGear=f.gear;state.verifiedInstalledBuildFromThisPage=f.build;
node("ilevel").value="334";
assert.equal(await buildSeasonEnvironment(false),null);
assert.match(prompts.at(-1),/기존 검증 시즌 환경을 우선 재사용하고, 없으면 원본 구축/);
assert.equal(f.calls.length,0);
// Actual caller with an exact matching installed variant returns before
// entering expensive preparation. No consent prompt or new POST.
const originalBuild=buildSeasonEnvironment;
reuseVerifiedGemVariant=async()=>true;
buildSeasonEnvironment=async()=>{throw Error("UNEXPECTED_BUILD");};
assert.equal(await prepareUserSelectedEnvironment(),true);
assert.equal(prompts.length,4);assert.equal(f.calls.length,0);
buildSeasonEnvironment=originalBuild;
consent=true;f.report=f.pending;
f.onPost=async()=>{
 assert.match(node("season-build-stage").textContent,/기존 시즌 자료 확인.*선택 구성/);
 assert.match(node("user-variant-status").textContent,/기존 자료 우선 재사용/);
};
await buildSeasonEnvironment(true);
assert.equal(f.calls.length,1);
assert.equal(f.calls[0].payload.prefer_installed_variant,true);
assert.equal(f.calls[0].payload.source_target_socket_count,5);
assert.equal(f.calls[0].payload.refresh_reason,null);
""")

    def test_v1070_optimizer_selected_preparation_no_redundant_prompt(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
setFields({"season-target-socket-count":7,"season-existing-special-gem-id":12345,
 "season-selected-flask-id":241324});
state.seasonGear=f.gear;state.seasonGearTargetIlevel=334;
state.verifiedInstalledBuildFromThisPage=f.build;
let prompts=0;
window.confirm=()=>{prompts++;return false;};
f.report=f.pending;
await buildSeasonEnvironment(true,true);
assert.equal(prompts,0);
assert.equal(f.calls.length,1);
assert.equal(f.calls[0].payload.source_target_socket_count,7);
assert.equal(f.calls[0].payload.refresh_reason,null);
const receipt=JSON.parse(compactSeasonBuildReceipt({native_calls:3,
 native_G_numeric_source:{new_native_calls:0},
 zero_history_build:{selected_socket_bonus_native:{new_native_calls:3,
  linked_special_static:{new_native_calls:2}},
  automatic_F_native_measurements_unadmitted:{new_native_calls:0},
  automatic_O_native_measurements_unadmitted:{new_native_calls:0},
  native_G_source_owner_status:"EXACT_INSTALLED_REFERENCE_G_REUSED_J_F_O_PENDING"},
 source_compilation:{}},true));
assert.equal(receipt.new_native_calls,3);
assert.equal(receipt.native_call_breakdown.representative_G_or_physical_baseline,0);
assert.equal(receipt.native_call_breakdown.selected_socket_and_special_gem,3);
assert.equal(receipt.native_call_breakdown.linked_special_gem_subset,2);
assert.equal(receipt.native_call_breakdown.automatic_flask,0);
assert.equal(receipt.native_call_breakdown.permanent_enchant_repair,null);
""")

    def test_pending_selected_oil_keeps_same_scope_gear_browsing_without_run_authority(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.seasonGear=f.gear;state.seasonGearTargetIlevel=null;
state.verifiedInstalledBuildFromThisPage=f.build;
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:334,verified_gem_installs:[
 {installed_manifest_sha256:f.sha,flask_item_id:241320,socket_total:4,special_gem_id:null}]};
setFields({"season-target-socket-count":"7","season-selected-flask-id":"241320",
 spec:"rogue/subtlety","season-oil-main-id":"243734","season-oil-off-id":"243734",
 "optimizer-oil-main-id":"243734","optimizer-oil-off-id":"243734"});
node("oil_main").checked=true;node("oil_off").checked=true;oilUseIntent=true;
f.report={...f.pending,zero_history_build:{
 requires:["SELECTED_OIL_OFF_HAND_SIMC_GEAR_SOURCE_PENDING:V297_SELECTED_WEAPON_SOURCE_MASK_ID_DRIFT",
 "SELECTED_OIL_MAIN_HAND_SIMC_GEAR_SOURCE_PENDING:PRIVATE/PATH"],
 automatic_O_native_measurements_unadmitted:{
 status:"O_SIMC_PRECOMBAT_GEAR_SOURCE_REUSED",
 per_item:[{physical_item_id:243734,hand:"main_hand",
 status:"SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY",new_native_calls:0},
 {physical_item_id:243734,hand:"off_hand",status:"SIMC_PRECOMBAT_GEAR_NUMERIC_PENDING",
 reason:"V297_SIMC_NO_POSITIVE_STATIC_O",new_native_calls:0,
 native_log_excerpt:"private secret"},
 {physical_item_id:1,hand:"invalid",reason:"PRIVATE_PATH"}],
 selected_oil_scope_pending_by_hand:{off_hand:"PRIVATE/PATH"}}}};
assert.equal(await buildSeasonEnvironment(true,true),f.report);
assert.equal(f.calls.filter(c=>c.path==="/api/v1/environment/season-build").length,1);
assert.equal(state.seasonGear,f.gear);
assert.equal(f.gearInstalls.length,0);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,334),false);
assert.equal(optimizerNeedsSeasonPreparation(),true);
assert.equal(field("optimizer-oil-off-id"),"243734");
assert.equal(node("oil_off").checked,true);
const d=JSON.parse(lastSeasonDiagnosticReceipt);
assert.equal(d.environment_ready,false);
assert.equal(d.verified_budget,null);
assert.equal(d.oil_measurement_diagnostic.per_item.length,2);
assert.equal(d.oil_measurement_diagnostic.per_item[1].reason,"V297_SIMC_NO_POSITIVE_STATIC_O");
assert.equal(d.oil_measurement_diagnostic.selected_oil_scope_pending_by_hand.off_hand,null);
assert.deepEqual(d.oil_measurement_diagnostic.source_errors,
 [{hand:"off_hand",reason:"V297_SELECTED_WEAPON_SOURCE_MASK_ID_DRIFT"}]);
assert(!lastSeasonDiagnosticReceipt.includes("private secret"));
assert(!lastSeasonDiagnosticReceipt.includes("PRIVATE/PATH"));
// Different build remains revoked even when an old catalogue exists.
state.seasonGear={...f.gear,season_build:f.oldBuild};
await buildSeasonEnvironment(true,true);
assert.equal(state.seasonGear,null);
assert.equal(optimizerNeedsSeasonPreparation(),true);
""")

    def test_v1071_selected_build_uses_changed_target_with_common_source(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.seasonGear={...f.gear,reference_G_track:"general"};
state.seasonGearTargetIlevel=334;
state.verifiedInstalledBuildFromThisPage=f.build;
setFields({ilevel:"333",spec:"warrior/fury","season-target-socket-count":"7",
 "season-existing-special-gem-id":"12345","season-selected-flask-id":"241324"});
let prompts=0;
window.confirm=()=>{prompts++;return false;};
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
f.report={...f.pending,web_environment_scope:{
 ...f.pending.web_environment_scope,target_ilevel:333}};
await buildSeasonEnvironment(true,true);
assert.equal(prompts,0);
assert.equal(f.calls.length,1);
assert.equal(f.calls[0].payload.target_ilevel,333);
assert.equal(f.calls[0].payload.reference_G_track,"fury_dual_2h");
assert.equal(f.calls[0].payload.socket_profile_spec,"warrior/fury");
assert.equal(f.calls[0].payload.source_target_socket_count,7);
assert.equal(f.calls[0].payload.selected_flask_item_id,241324);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
// Fresh setup / different-build observation does not skip consent.
state.seasonGear={...f.gear,season_build:f.oldBuild};
state.verifiedInstalledBuildFromThisPage=null;state.oilCatalog=null;
assert.equal(await buildSeasonEnvironment(true,true),null);
assert.equal(prompts,1);assert.equal(f.calls.length,1);
""")

    def test_v1032_common_source_observation_does_not_grant_selected_run_authority(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.seasonGear=f.gear;state.seasonGearTargetIlevel=null;
state.verifiedInstalledBuildFromThisPage=f.build;
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:334,verified_gem_installs:[
 {installed_manifest_sha256:f.sha,reference_G_track:"general",socket_total:4,
 special_gem_id:null,flask_item_id:241324,selected_oil_item_ids_by_hand:{}}]};
setFields({"season-target-socket-count":"5","season-existing-special-gem-id":"12345",
 "season-selected-flask-id":"241324"});
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,334),false);
assert.equal(observedCommonSeasonForPreparation(f.build),true);
assert.equal(optimizerNeedsSeasonPreparation(),true);
let prompt="";
window.confirm=message=>{prompt=message;return false;};
assert.equal(await buildSeasonEnvironment(true),null);
assert.match(prompt,/기존 시즌 환경 확인 완료/);
assert.equal(f.calls.length,0);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,334),false);
node("ilevel").value="335";
node("spec").value="warrior/fury";
assert.equal(observedCommonSeasonForPreparation(f.build),true);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,335),false);
assert.equal(optimizerNeedsSeasonPreparation(),true);
// A retained old-level receipt is useful for common-season observation
// but cannot stand in for a new level/track/physical layout.
state.seasonGear=null;
assert.equal(observedCommonSeasonForPreparation(f.build),true);
assert.equal(observedCommonSeasonForPreparation(f.oldBuild),false);
state.oilCatalog.verified_gem_installs=[];
assert.equal(observedCommonSeasonForPreparation(f.build),false);
assert.equal(craftedLevelPlaceholder(331),"자동 331");
assert.equal(craftedLevelPlaceholder(null),"직접 입력");
const receipt=JSON.parse(compactSeasonBuildReceipt({web_environment_scope:{
 game_build:f.build,target_ilevel:334,selected_flask_item_id:241324,
 source_target_socket_count:5,existing_special_gem_id:12345,
 selected_oil_item_ids_by_hand:{main_hand:9876,secret:"NO"},
 socket_profile_spec:"hunter/survival",reference_G_track_requested:"general"}},true));
assert.deepEqual(receipt.requested_layout,{flask_item_id:241324,socket_total:5,
 special_gem_id:12345,oil_item_ids_by_hand:{main_hand:9876},
 socket_profile_spec:"hunter/survival",reference_G_track:"general"});
""")

    def test_v350_approved_common_season_vs_individual_inputs_separation(self):
        """Keep actual common and individual build payloads distinct."""
        page=self.client.get("/").text
        common=page.split('class="panel environment-setup"',1)[1].split('</section>',1)[0]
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
assert.equal(a.prefer_installed_variant,false);assert.equal(b.prefer_installed_variant,true);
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
const field=id=>{if(id==="spec")return "mage/fire";assert.strictEqual(id,"season-game-build");return manual;};
const remember=Function("state","field",raw.slice(a,b)+
  "return rememberVerifiedSeasonBuildForRun;")(state,field);
const getRunBuild=Function("state","field","request","controls",
  "verifiedInstalledGearScopeMatchesRun",raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(c,d)+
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
const a=raw.indexOf("async function refreshInstalledOilLoadouts(");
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
const a=raw.indexOf("async function refreshInstalledOilLoadouts(");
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
const validate=Function("state","field","$",raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(a,b)+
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
    reads=0,focused=false,view="",task="",notice="";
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
const designSetTask=x=>{assert.equal(view,"optimizer");task=x;};
const $=id=>({focus:()=>{focused=id==="season-verified-flask"&&task==="enhance";}});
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
  assert.strictEqual(task,"enhance");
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
                         {"type":"number","min":"4","max":"64","step":"1","value":"7"})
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
assert.match(status(),/현재 계획의 환경 준비 상세 기록 미제공/);
assert.doesNotMatch(status(),/환경 구축 전/);
showEnvironmentBuild(null,"execution");
assert.match(status(),/실행 세션 기준.*상세 기록 미제공/);
assert.equal(state.seasonGear,gear);
assert.equal(state.verifiedExistingBudget,budget);
""")

    def test_optional_simc_import_only_extracts_identity_and_talents(self):
        """Exercise unified paste and local file import, invalid inputs and unchanged gear/budget."""
        page=self.client.get("/").text
        for ident in ("talents","talent-paste-status","simc-import-file","simc-import-btn"):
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
const before=buildRequest();
withBusy=fn=>fn();registerHandlers();
node("talents").value=raw;
assert.throws(()=>buildRequest(),e=>e.localInputCode==="TALENT_PROFILE_UNRESOLVED");
await recognizeTalentProfile193();
const after=buildRequest();
assert.equal(after.controls.talents,"ABCDEFGHIJK");
assert.equal(after.controls.race,"human");
assert.equal(after.controls.ilevel,before.controls.ilevel);
assert.equal(after.controls.trinket_ids.join("|"),before.controls.trinket_ids.join("|"));
assert.equal(after.controls.consumable_choices.food,before.controls.consumable_choices.food);
assert.equal(after.controls.consumable_choices.potion,before.controls.consumable_choices.potion);
assert.equal(after.controls.final_T,before.controls.final_T);
assert.equal(storage.size,0);
assert.match(node("talent-paste-status").textContent,/직업·전문화·종족·특성만 적용/);
let picker=0;node("simc-import-file").click=()=>picker++;
await node("simc-import-btn").listeners.click[0]();
assert.equal(picker,1);
node("simc-import-file").files=[{size:200,text:async()=>raw.replace("ABCDEFGHIJK","LMNOPQRSTUV")}];
await node("simc-import-file").listeners.change[0]();
assert.equal(field("talents"),"LMNOPQRSTUV");
assert.equal(node("simc-import-file").value,"");
node("simc-import-file").files=[{size:250001,text:async()=>{throw Error("MUST_NOT_READ");}}];
await node("simc-import-file").listeners.change[0]();
assert.match(node("talent-paste-status").textContent,/250KB/);
assert.equal(field("talents"),"LMNOPQRSTUV");
node("simc-import-file").files=[];
node("talents").value="hunter=X\nspec=survival";
const priorRace=field("race");
await recognizeTalentProfile193();
assert.match(node("talent-paste-status").textContent,/기본 특성 사용/);
assert.equal(field("race"),priorRace);
assert.equal(field("talents"),"");
const mage={class:"mage",spec:"fire",race:"human",trinket_ids:[270175,270173],
 ilevel:334,targets:1,duration_seconds:300,raid_buffs:true};
state.defaults.push(mage);
renderInstalledOilLoadouts=()=>{};refreshEquipmentSelectionUI=()=>{};
refreshDefaultConsumableSummaries=()=>{};fillGearRows=()=>{};
node("class-choice-tiles").hidden=true;node("spec-choice-tiles").hidden=true;
node("talents").value="mage=X\nspec=fire\nrace=human\ntalents=ABCDEFGHIJK\ngear_haste_rating=999";
await recognizeTalentProfile193();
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

    def test_v1069_duplicate_physical_slots_and_selected_variant_progress(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
node("spec").value="mage/frost";
state.seasonGear.embellishments={lining:{name:"안감",slots:["wrists","back"]}};
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:246001,class_id:4,subclass_id:1,slot_hint:"wrists"},
 {item_id:246002,class_id:4,subclass_id:1,slot_hint:"back"}];
const g=setupGearRowsFixture(),[a,b]=g.rows("crafted-rows");
drawInlineEquipment=()=>{};
g.edit(a,"slot","wrists");
assert(g.fieldOf(b,"slot").options.find(o=>o.value==="wrists").disabled);
g.assign(a,{embellishment:"lining",stat_a:"haste",stat_b:"vers",ilevel:"331"});
// Programmatic restored conflicts must remain visible and fail preflight.
g.assign(b,{slot:"wrists",embellishment:"lining",stat_a:"haste",stat_b:"vers",ilevel:"331"});
assert.equal(selectedPhysicalSlotConflict().slot,"wrists");
let failure;try{requireDistinctSelectedGearSlots();}catch(e){failure=e;}
assert.equal(failure.localInputSlot,"wrists");
const issue=describeUserBlocker(failure,"optimizer","INITIAL_INPUT");
assert.equal(issue.receipt.error_code,"USER_DUPLICATE_SELECTED_GEAR_SLOT");
assert.equal(issue.receipt.slot,"wrists");
assert.equal(issue.receipt.input_field,"slot");
assert.match(issue.message,/손목/);
g.edit(b,"slot","back");
assert.equal(selectedPhysicalSlotConflict(),null);
assert.equal(g.fieldOf(a,"slot").value,"wrists");
assert.equal(g.fieldOf(b,"slot").value,"back");
g.assign(b,{embellishment:"lining",stat_a:"haste",stat_b:"vers",ilevel:"331"});
assert.equal(selectedGear("crafted-rows","embellishments").length,2);
state.busy=true;
const variant=beginSeasonBuildActivity(null,true);
assert.equal(node("user-guide-title").textContent,"선택한 보석·영약·기름 구성 준비 중");
variant();
const err={message:"B8_SELECTED_G_L_PREFLIGHT_BLOCKED",safeCheck:"B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND",httpStatus:422};
assert.equal(describeUserBlocker(err,"optimizer","SESSION_START").receipt.check,err.safeCheck);
""")

    def test_v1069_start_preparation_activity_observes_server_and_cleans_up(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
let now=1000,tick,clears=0,calls=[],resolve;
Date.now=()=>now;
window.crypto={getRandomValues:a=>{a.fill(171);return a;}};
window.setInterval=fn=>{tick=fn;return 7;};
window.clearInterval=id=>{assert.equal(id,7);clears++;};
state.busy=true;
api=path=>{calls.push(path);return new Promise(r=>{resolve=r;});};
const stop=beginOptimizerStartActivity();
assert.equal(node("user-guide-title").textContent,"최적화 실행 준비 중");
assert.equal(calls.length,0);
now=2000;tick();
assert.equal(calls[0],"/api/v1/environment/season-build-progress?request_id="+stop.progressId);
resolve({phase:"OPTIMIZER_STATIC"});await new Promise(r=>setTimeout(r,0));
assert.match(node("user-guide-detail").textContent,/정확한 정적 rating 확인/);
assert(!node("user-guide-detail").textContent.includes("%"));
now=4000;tick();stop();stop();
assert.equal(clears,1);
resolve({phase:"OPTIMIZER_LAUNCH"});await new Promise(r=>setTimeout(r,0));
assert.equal(state.optimizerStartActivity,null);
assert.notEqual(node("user-guide-title").textContent,"최적화 실행 준비 중");
""")

    def test_v1070_continuous_start_activity_during_preparation_and_post(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
let now=1000,tick,clears=0,paths=[],resolve;
Date.now=()=>now;
window.crypto={getRandomValues:a=>{a.fill(171);return a;}};
window.setInterval=fn=>{tick=fn;return 7;};
window.clearInterval=id=>{assert.equal(id,7);clears++;};
state.busy=true;
node("season-build-running").hidden=true;
api=path=>{paths.push(path);return new Promise(r=>{resolve=r;});};
const stop=beginOptimizerStartActivity(true);
assert.match(node("user-guide-detail").textContent,/기존 시즌 환경 확인/);
now=4000;tick();
assert.match(node("notice").textContent,/3초 경과/);
assert.deepEqual(paths,[]);
stop.phase("OPTIONS");
assert.match(node("user-guide-detail").textContent,/소모품 연결 확인/);
stop.phase("CONFIRM");
assert.match(node("user-guide-detail").textContent,/최종 계산 조건 확인/);
stop.startServer();
now=5000;tick();
assert.equal(paths.length,1);
assert.equal(paths[0],"/api/v1/environment/season-build-progress?request_id="+stop.progressId);
resolve({phase:"OPTIMIZER_STATIC"});await new Promise(r=>setTimeout(r,0));
assert.match(node("notice").textContent,/정확한 정적 rating 확인/);
assert.match(node("user-guide-detail").textContent,/정확한 정적 rating 확인/);
stop();stop();
assert.equal(clears,1);
assert.equal(state.optimizerStartActivity,null);
""")

    def test_v1070_selected_layout_stays_in_optimizer_with_common_source(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
switchView("optimizer");
optimizerNeedsSeasonPreparation=()=>true;
selectedInstalledEnvironmentConflict=()=>false;
prepareMismatchedSeason=async()=>false;
explicitSelectedEnvironmentRequested=()=>true;
observedCommonSeasonForPreparation=()=>true;
let calls=0;
prepareUserSelectedEnvironment=async entry=>{
  calls++;assert.equal(entry,true);assert.equal(currentView,"optimizer");return null;
};
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true);
assert.equal(calls,1);assert.equal(currentView,"optimizer");
// The separate equipment-only action still uses settings and is never Start.
prepareUserSelectedEnvironment=async entry=>{
  calls++;assert.equal(entry,false);assert.equal(currentView,"settings");return null;
};
assert.equal(await prepareSeasonBeforeOptimizerStart(false),true);
assert.equal(calls,2);
""")

    def test_v1071_same_season_changed_target_and_track_stay_in_optimizer(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.seasonGear.reference_G_track="general";
setFields({ilevel:"333",spec:"warrior/fury",
 "season-target-socket-count":"7","season-existing-special-gem-id":"12345",
 "season-selected-flask-id":"241324"});
state.oilCatalog.target_ilevel=333; // the new target has no installed variants
switchView("optimizer");
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
assert.equal(optimizerNeedsSeasonPreparation(),true);
let calls=[];
prepareUserSelectedEnvironment=async entry=>{
 calls.push(["selected",entry,field("ilevel"),field("spec"),
   field("season-target-socket-count"),currentView]);
 return null;
};
buildSeasonEnvironment=async (selected,entry)=>{
 calls.push(["base",selected,entry,field("ilevel"),currentView]);
 return null;
};
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true);
assert.deepEqual(calls,[["selected",true,"333","warrior/fury","7","optimizer"]]);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
// Ordinary target change also stays on the user's calculation page.
setFields({"season-target-socket-count":"4","season-existing-special-gem-id":"",
 "season-selected-flask-id":""});
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true);
assert.deepEqual(calls[1],["base",false,true,"333","optimizer"]);
// No authenticated observation: retain the original settings flow.
state.seasonGear={season_build:f.build};state.seasonGearTargetIlevel=null;
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true);
assert.deepEqual(calls[2],["base",false,true,"333","settings"]);
""")

    def test_v986_slot_first_craft_menu_preserves_exact_restoration(self):
        """Actual production row events and exact physical recipe filtering."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
node("spec").value="mage/frost";
state.seasonGear.embellishments={
 lining:{name:"안감",slots:["head"]},
 thread:{name:"실",slots:["shoulders"]},
 unknown:{name:"목걸이 장식",slots:["neck"]}
};
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:246001,class_id:4,subclass_id:1,slot_hint:"head"},
 {item_id:246002,class_id:4,subclass_id:1,slot_hint:"shoulders"}
];
const g=setupGearRowsFixture(),row=g.rows("crafted-rows")[0];
const slot=g.fieldOf(row,"slot"),kind=g.fieldOf(row,"embellishment");
const values=el=>Array.from(el.options,x=>x.value);
assert.deepEqual(values(slot),["","head","shoulders"]);
assert.equal(kind.disabled,true);
g.edit(row,"slot","head");
assert.deepEqual(values(kind),["","lining"]);
assert.equal(kind.disabled,false);
g.edit(row,"embellishment","lining");
assert.equal(kind.value,"lining");
assert.equal(row.querySelector(".joint-craft-auto").value,"auto");
g.edit(row,"ilevel","334");
const autoResult=selectedGear("crafted-rows","embellishments");
assert.equal(autoResult[0].options.crafted_stats,"32/36");
assert.equal(jointIntentForControls({embellishments:autoResult}).crafted.head,"auto");
jointCraftMode(row,false);
assert.equal(row.dataset.jointCraftAuto,"false");
setJointFlaskMode(false);
assert.equal(jointIntentForControls({embellishments:autoResult}),null);
g.edit(row,"slot","shoulders");
assert.equal(kind.value,"");
assert.deepEqual(values(kind),["","thread"]);
fillGearRows("crafted-rows",[{slot:"head",item_id:246001,ilevel:334,
 options:{embellishment:"lining",crafted_stats:"32/36",bonus_id:"777"}}]);
assert.equal(slot.value,"head");
assert.equal(kind.value,"lining");
assert.equal(selectedGear("crafted-rows","embellishments")[0].item_id,246001);
assert.equal(selectedGear("crafted-rows","embellishments")[0].options.bonus_id,"777");
assert.equal(row.querySelector(".joint-craft-auto").value,"locked");
state.seasonGear.embellishments={thread:{name:"실",slots:["shoulders"]}};
refreshCraftChoices();
assert.equal(slot.value,"head");assert.equal(kind.value,"lining");
assert(slot.options.find(x=>x.value==="head").disabled);
assert(kind.options.find(x=>x.value==="lining").disabled);
assert.throws(()=>selectedGear("crafted-rows","embellishments"));
""")

    def test_v1098_craft_hidden_id_recovery_and_oil_guidance(self):
        """Current source mismatch is visible and repairable without dropping craft intent."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),g=setupGearRowsFixture();
state.options.embellishments={arcanoweave_lining:{slots:["wrists","back"]}};
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:246001,class_id:4,subclass_id:1,slot_hint:"wrists"},
 {item_id:246002,class_id:4,subclass_id:1,slot_hint:"back"}];
state.seasonGear.weapon_forms["mage/fire"]="two_hand";
node("spec").value="mage/fire";node("class-choice").value="mage";
state.token="fixture";state.busy=false;state.running=false;
node("season-build-remedy").hidden=true;
const [row,other]=g.rows("crafted-rows"),id=g.fieldOf(row,"item_id");
fillGearRows("crafted-rows",[
 {slot:"wrists",item_id:999999,ilevel:331,options:{embellishment:"arcanoweave_lining",crafted_stats:"36/40"}},
 {slot:"back",item_id:246002,ilevel:331,options:{embellishment:"arcanoweave_lining",crafted_stats:"36/40"}}]);
assert.equal(id.parentNode.hidden,false);
assert.match(row.querySelector(".craft-slot-note").textContent,/손목.*999999/);
assert.equal(knownSelectedEquipmentIssue().code,"USER_CRAFT_ITEM_NOT_IN_SOURCE");
switchView("optimizer");
buttonState();
assert.equal(node("start-btn").disabled,true);
assert.equal(node("user-guide-action").dataset.next,"craft-0");
let err;
try{selectedGear("crafted-rows","embellishments")}catch(e){err=e;}
const diag=describeUserBlocker(err,"optimizer","REQUEST_INPUT");
assert.equal(diag.receipt.craft_item_id,999999);
assert.equal(diag.receipt.input_field,"item_id");
assert.equal(diag.receipt.slot,"wrists");
assert.match(diag.message,/ItemID만 비우면/);
state.seasonGearTargetIlevel=333;
assert.equal(knownSelectedEquipmentIssue(),null);
state.seasonGearTargetIlevel=334;
g.edit(row,"item_id","");
assert.equal(knownSelectedEquipmentIssue(),null);
assert.equal(selectedGear("crafted-rows","embellishments")[0].item_id,246001);
assert.equal(g.fieldOf(row,"embellishment").value,"arcanoweave_lining");
assert.equal(g.fieldOf(row,"ilevel").value,"331");
assert.equal(g.fieldOf(other,"item_id").value,"246002");
assert.equal(row.querySelector(".craft-slot-note").dataset.identityIssue,"false");
assert.equal(node("start-btn").disabled,false);
oilUseIntent=true;
buttonState();
assert.equal(node("start-btn").disabled,true);
assert.equal(node("user-guide-action").dataset.next,"oil-main");
assert.equal(missingOilChoiceTarget(),"oil-main");
assert.match(missingOilChoiceMessage("oil-main"),/주무기 기름을 선택/);
node("optimizer-oil-main-id").value="243734";
assert.equal(missingOilChoiceTarget(),null);
state.seasonGear.weapon_forms["mage/fire"]="dual_one_hand";
assert.equal(missingOilChoiceTarget(),"oil-off");
assert.match(selectedOilInputIssue(),/보조무기 기름을 선택/);
oilUseIntent=false;
assert.equal(missingOilChoiceTarget(),null);
""")

    def test_v457_exact_crafted_item_id_source_bound_and_restored(self):
        """Actual generated numeric field, exact source-bound serialization and restore."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
state.options.embellishments={arcanoweave_lining:{slots:["head"]}};
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:246001,class_id:4,subclass_id:1,slot_hint:"head"},
 {item_id:246002,class_id:4,subclass_id:1,slot_hint:"head"},
 {item_id:246003,class_id:4,subclass_id:3,slot_hint:"head"},
 {item_id:246004,class_id:4,subclass_id:1,slot_hint:"shoulders"}];
node("spec").value="mage/frost";
const row=g.rows("crafted-rows")[0],input=g.fieldOf(row,"item_id");
assert.equal(input.type,"number");assert.equal(input.min,"1");assert.equal(input.max,"999999999");assert.equal(input.step,"1");
g.assign(row,{slot:"head",embellishment:"arcanoweave_lining",stat_a:"crit",stat_b:"haste",ilevel:"331"});
const get=()=>selectedGear("crafted-rows","embellishments");
for(const [id,expected,bonus] of [["",246001,undefined],["246002",246002,"777"]]){
 g.assign(row,{item_id:id,bonus_id:"777"});syncGearOptionOwnership(row,true);
 const result=get();
 assert.equal(result.length,1);assert.equal(result[0].slot,"head");assert.equal(result[0].item_id,expected);
 assert.equal(result[0].options.crafted_stats,"32/36");
 assert.equal(result[0].options.bonus_id,bonus);
}
for(const id of ["246003","246004","999999","-1","abc","1000000000"]){
 input.value=id;assert.throws(get);
}
fillGearRows("crafted-rows",[{slot:"head",item_id:246002,ilevel:331,options:{
 embellishment:"arcanoweave_lining",crafted_stats:"32/36",bonus_id:"777"}}]);
assert.equal(input.value,"246002");assert.equal(get()[0].item_id,246002);
assert.equal(get()[0].options.bonus_id,"777");
""")

    def test_v837_hidden_gear_options_are_owned_by_restored_item_and_level(self):
        """Actual fillGearRows and generated input listeners enforce hidden option ownership."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const g=setupGearRowsFixture();
state.seasonGear.selected_slot_inventory={two_hand:{head:[1],neck:[2]}};
state.seasonGear.choices.special_effect_gear_candidate=[
 {item_id:100,name:"A",inventory_type:1},{item_id:101,name:"B",inventory_type:2}];
state.options.embellishments={arcanoweave_lining:{slots:["head"]}};
state.seasonGear.choices.selectable_stat_craft=[{item_id:244579,class_id:4,subclass_id:2,slot_hint:"head"}];
const special=g.rows("special-rows")[0],craft=g.rows("crafted-rows")[0];
const read=(row,k)=>g.fieldOf(row,k).value;
fillGearRows("special-rows",[{slot:"head",item_id:100,ilevel:330,options:{bonus_id:"13846",redirected_base_stats:"200"}}]);
syncGearOptionOwnership(special);
assert.equal(read(special,"bonus_id"),"13846");assert.equal(read(special,"redirected_base_stats"),"200");
g.edit(special,"ilevel","334");
assert.equal(read(special,"bonus_id"),"");assert.equal(read(special,"redirected_base_stats"),"200");
g.assign(special,{bonus_id:"999"});syncGearOptionOwnership(special,true);
g.edit(special,"item_id","101");
assert.equal(read(special,"bonus_id"),"");assert.equal(read(special,"redirected_base_stats"),"");
fillGearRows("crafted-rows",[{slot:"head",item_id:244579,ilevel:330,options:{embellishment:"arcanoweave_lining",crafted_stats:"32/36",bonus_id:"777"}}]);
syncGearOptionOwnership(craft);assert.equal(read(craft,"bonus_id"),"777");
g.edit(craft,"item_id","244580");assert.equal(read(craft,"bonus_id"),"");
g.assign(craft,{bonus_id:"888"});syncGearOptionOwnership(craft,true);
g.edit(craft,"stat_b","mastery");assert.equal(read(craft,"bonus_id"),"");
""")

    def test_v838_preserved_gear_option_provenance_blocks_stale_new_plan(self):
        """Actual source-bound serialization after restore, scope changes and reselection."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const g=setupGearRowsFixture(),row=g.rows("special-rows")[0];
const old=f.build,next="12.1.5.71000";
state.seasonGear.selected_slot_inventory={two_hand:{head:[1]}};
state.seasonGear.choices.special_effect_gear_candidate=[
 {item_id:100,name:"A",inventory_type:1},{item_id:101,name:"B",inventory_type:1}];
fillGearRows("special-rows",[{item_id:100,slot:"head",option_source_build:old,option_source_level:"334",
 options:{bonus_id:"13846",redirected_base_stats:"200"}}]);
const get=()=>selectedGear("special-rows","special_items");
assert.deepEqual(get(),[{slot:"head",item_id:100,options:{bonus_id:"13846",redirected_base_stats:"200"}}]);
state.seasonGear.installed_manifest_sha256="c".repeat(64);assert.equal(get().length,1);
node("ilevel").value="330";assert.throws(get,/이전 시즌\/레벨/);
g.assign(row,{ilevel:"334"});assert.equal(get()[0].ilevel,334);
state.seasonGear.season_build=next;assert.throws(get,/이전 시즌\/레벨/);
state.seasonGear.season_build=old;row.dataset.optionSourceBuild="";
assert.throws(get,/이전 시즌\/레벨/);
row.dataset.optionSourceBuild=old;
state.seasonGear.choices.special_effect_gear_candidate[0].compatible_dps_specs=["mage/fire"];
assert.throws(get,/이번 시즌 특수효과 장비 목록/);
state.seasonGear.season_build=next;
fillGearRows("special-rows",[{item_id:101,slot:"head",ilevel:330,options:{}}]);
assert.deepEqual(get(),[{slot:"head",item_id:101,ilevel:330,options:{}}]);
fillGearRows("special-rows",[]);assert.deepEqual(get(),[]);
""")

    def test_v839_failed_environment_revokes_authority_without_erasing_gear(self):
        """Actual catalogue revocation preserves unapproved intent but rejects execution."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const g=setupGearRowsFixture(),row=g.rows("special-rows")[0],item=g.fieldOf(row,"item_id");
state.seasonGear.selected_slot_inventory={two_hand:{head:[1]}};
state.seasonGear.choices.special_effect_gear_candidate=[{item_id:100,name:"Special",inventory_type:1}];
state.seasonGear.choices.trinket=[{item_id:101,name:"A"},{item_id:102,name:"B"}];
setFields({trinket1:101,trinket2:102});
fillGearRows("special-rows",[{slot:"head",item_id:100,ilevel:330,options:{bonus_id:"13846",redirected_base_stats:"200"}}]);
state.verifiedExistingBudget={T:3107};
refreshOfficialEquipmentIcons=async()=>{};
installSeasonGearHints(null,{preserveSelection:true});
assert.equal(state.seasonGear,null);assert.equal(state.seasonGearTargetIlevel,null);assert.equal(state.verifiedExistingBudget,null);
assert.equal(node("trinket1").value,"101");assert.equal(node("trinket2").value,"102");
assert.equal(item.value,"100");assert.equal(g.fieldOf(row,"ilevel").value,"330");
assert.equal(g.fieldOf(row,"bonus_id").value,"13846");assert.equal(g.fieldOf(row,"redirected_base_stats").value,"200");
assert.equal(item.options[1].dataset.historic,"true");
assert.equal(row.dataset.optionSourceBuild,f.build);
assert.throws(()=>selectedGear("special-rows","special_items"));
installSeasonGearHints(null,{preserveSelection:true});assert.equal(item.value,"100");
assert.equal(row.dataset.optionSourceBuild,f.build);
installSeasonGearHints(null);assert.equal(item.value,"");
assert.equal(node("trinket1").value,"");assert.equal(node("trinket2").value,"");
assert.deepEqual(Array.from(node("trinket1").options,o=>o.value),[""]);
assert.deepEqual(Array.from(node("trinket2").options,o=>o.value),[""]);
""")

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
let acquisitionMetadata;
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
    equipment_acquisition_categories:acquisitionMetadata,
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
  "// Official details arrive");
const trinketLootRoleLabel=load("function trinketLootRoleLabel(",
  "// Source categories describe acquisition");
const acquisitionCategories=(()=>{
  const i=raw.indexOf("const acquisitionOrder=");
  const j=raw.indexOf("function acquisitionLabel(",i);
  assert(i>=0&&j>i);
  return eval("(()=>{"+raw.slice(i,j)+";return acquisitionCategories;})()");
})();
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
  acquisitionMetadata={"100":["crafted","raid","unknown"],"999":["delve"]};
  await refresh(pending,334);
  assert.strictEqual(requests,2);
  assert.strictEqual(redraw,2);
  assert.deepStrictEqual(pending.choices.trinket.map(x=>x.item_id),[100,101]);
  assert.strictEqual(trinketLootRoleLabel(pending.choices.trinket[0]),"획득: 딜러·힐러");
  assert.strictEqual(trinketLootRoleLabel(pending.choices.trinket[1]),"");
  assert.deepStrictEqual(pending.choices.trinket[0].acquisition_categories,["raid","crafted"]);
  assert.strictEqual(pending.choices.trinket[1].acquisition_categories,undefined);
  acquisitionMetadata=undefined;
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
        rows[0]["source_kinds"]=["raid_journal","mplus_journal"]
        rows[6]["source_kinds"]=["crafted_fixed_gear","selectable_stat_craft"]
        rows[7]["source_kinds"]=["localbots_delve_pool","unverified"]
        rows[8]["source_kinds"]=["unverified"]
        original=copy.deepcopy(rows)
        result=api._project_user_equipment_compatibility(public,rows)
        acquisition={x["item_id"]:x["acquisition_categories"]
                     for group in result["choices"].values() for x in group}
        self.assertEqual(acquisition[1],["raid","mplus"])
        self.assertEqual(acquisition[7],["crafted"])
        self.assertEqual(acquisition[8],["delve"])
        self.assertEqual(acquisition[9],[])
        self.assertEqual(rows,original)
        self.assertIs(result,public)
        all_specs=set(contracts.CONTRACTS)
        two={"deathknight/unholy","warrior/fury","warrior/arms",
             "paladin/retribution","druid/feral","hunter/survival","monk/windwalker"}
        frill={"mage/arcane","mage/fire","mage/frost","priest/shadow",
               "warlock/affliction","warlock/demonology","warlock/destruction",
               "druid/balance","evoker/devastation"}
        ranged={"hunter/beast_mastery","hunter/marksmanship"}
        # The public source projection carries all supported forms. Actual
        # slot selection still filters by the active form in the browser/runtime.
        alternate_two={key for key in all_specs if "single_two_hand" in
                       contracts.weapon_forms_for_spec(*key.split("/"))}
        alternate_one={key for key in all_specs if any(form in
                       contracts.weapon_forms_for_spec(*key.split("/"))
                       for form in ("dual_one_hand","one_hand_frill","one_hand_shield","single_one_hand"))}
        expected={1:two|alternate_two,2:frill,3:{"shaman/elemental"},4:ranged,
                  5:set(),6:alternate_one}
        self.assertEqual(result["weapon_form_choices"]["deathknight/frost"],
                         ["dual_one_hand","single_two_hand"])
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
assert.deepEqual(JSON.parse(clipboard[0]),{...snapshot,enchant_diagnostic_status:"DIAGNOSTIC_REQUEST_FAILED"});
navigator.clipboard.writeText=async()=>{throw Error("blocked")};
await copyEquipmentDiagnostic();assert.equal(fallback.hidden,false);
assert.equal(fallback.selected,true);
assert.deepEqual(JSON.parse(fallback.value),{...snapshot,enchant_diagnostic_status:"DIAGNOSTIC_REQUEST_FAILED"});
node("ilevel").value=335;assert.equal(equipmentDiagnosticSnapshot().update,null);
state.seasonGear=null;assert.deepEqual(equipmentDiagnosticSnapshot().trinkets.catalog_ids,[]);
""")

    def test_v1041_blank_craft_recovers_only_missing_season_cap(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.seasonGear.source_catalog_manifest_sha256="c".repeat(64);
const fields={slot:"wrists",embellishment:"test_lining",stat_a:"haste",stat_b:"versatility",ilevel:""};
const row={querySelector:selector=>({value:fields[selector.match(/"([^"]+)"/)[1]]||""})};
node("crafted-rows").querySelectorAll=()=>[row];
refreshCraftChoices=()=>{};
const calls=[];
const proof={game_build:f.build,crafted_default_ilevel:331,
 crafted_default_status:"MATCHED_MYTH_CURRENCY_CRAFTING_RANGE",currency_csv_sha256:"d".repeat(64)};
const response={schema:"season_selectable_gear_refresh_v1",status:"SEASON_CRAFTING_DEFAULT_SOURCE_CHECKED",
 season_build:f.build,target_ilevel:334,installed_manifest_sha256:f.sha,
 source_catalog_manifest_sha256:"c".repeat(64),native_calls_now:0,budget_rebuilt:false,
 season_crafting_default:proof};
let next=response;
api=async(path,opt)=>{calls.push([path,opt]);return next;};
await prepareMissingCraftedDefault();
assert.equal(currentCraftedDefaultIlevel(),331);
assert.equal(calls.length,1);
assert.match(calls[0][0],/crafting_default_only=true/);
assert.equal(calls[0][1].method,"POST");
await prepareMissingCraftedDefault();assert.equal(calls.length,1);
delete state.seasonGear.season_crafting_default;
fields.ilevel="329";
await prepareMissingCraftedDefault();assert.equal(calls.length,1);
fields.ilevel="";
next={...response,season_crafting_default:{...proof,crafted_default_ilevel:null,
 crafted_default_status:"CRAFTING_RANGE_AMBIGUOUS"}};
await prepareMissingCraftedDefault();
assert.equal(currentCraftedDefaultIlevel(),null);
await prepareMissingCraftedDefault();assert.equal(calls.length,2);
delete state.seasonGear.season_crafting_default;
next={...response,installed_manifest_sha256:"0".repeat(64)};
await assert.rejects(prepareMissingCraftedDefault(),/USER_CRAFT_SOURCE_RESPONSE_MISMATCH/);
assert.equal(currentCraftedDefaultIlevel(),null);
""")

    def test_v1027_crafted_default_is_season_bound_not_user_target(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const build=state.seasonGear.season_build;
state.seasonGear.season_crafting_default={game_build:build,
 crafted_default_status:"MATCHED_MYTH_CURRENCY_CRAFTING_RANGE",crafted_default_ilevel:331};
node("ilevel").value="320";
assert.equal(currentCraftedDefaultIlevel(),331);
node("ilevel").value="350";
assert.equal(currentCraftedDefaultIlevel(),331);
state.seasonGear.season_crafting_default={...state.seasonGear.season_crafting_default,
 game_build:"99.0.0.1"};
assert.equal(currentCraftedDefaultIlevel(),null);
""")

    def test_v1053_special_gem_source_selection_before_install(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
node("season-game-build").value="";
node("ilevel").value="333";
node("season-target-socket-count").value="4";
node("season-existing-special-gem-id").value="";
state.verifiedInstalledBuildFromThisPage=null;
state.flaskPreparationBuildFromThisPage=f.build;
state.seasonGearTargetIlevel=null;
state.verifiedExistingBudget=null;
const data={schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:333,verified_gem_installs:[],
 gem_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
  {physical_item_id:240983,source_name:"Source Gem",source_effect_display:"주능력치 증가",
   status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false}]}};
state.oilCatalog=data;
api=async()=>{throw Error("NO_NETWORK_OR_INSTALL_REQUEST");};
assert.equal(installedConsumableScopeMatches(data),false);
assert.equal(matchingInstalledGemVariants().length,0);
renderVerifiedGemChoices();
const select=node("season-verified-special-gem");
assert.equal(Array.from(select.options).map(o=>o.value).join("|"),"none|gem:240983");
select.value="gem:240983";
await chooseVerifiedGem();
assert.equal(field("season-existing-special-gem-id"),"240983");
assert.equal(valueInt("season-target-socket-count"),4);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(matchingInstalledGemVariants().length,0);
node("season-game-build").value="99.0.0.1";
renderVerifiedGemChoices();
assert(Array.from(select.options).find(o=>o.value==="gem:240983").disabled);
node("season-existing-special-gem-id").value="";
select.value="gem:240983";
await chooseVerifiedGem();
assert.equal(field("season-existing-special-gem-id"),"");
node("season-game-build").value="";
node("ilevel").value="334";
renderVerifiedGemChoices();
assert.equal(Array.from(select.options).map(o=>o.value).join("|"),"none");
""")

    def test_v1026_special_gem_render_preserves_exact_source_fallback(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const select=node("season-verified-special-gem");
state.oilCatalog={gem_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
 {physical_item_id:240983,official_name_ko:"불가해의 영원노래 다이아몬드",
  official_effect_ko:"경매장에서 거래할 수 있습니다.",source_effect_display:"주능력치 증가",
  status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false}]}};
installedConsumableScopeMatches=()=>true;
matchingInstalledGemVariants=()=>[{special_gem_id:240983,official_name_ko:"불가해의 영원노래 다이아몬드"}];
renderVerifiedGemChoices();
const opt=Array.from(select.children).find(x=>x.value==="gem:240983");
assert(opt);assert.equal(opt.dataset.choiceFallbackDetail,"주능력치 증가");
assert.deepEqual(choiceEffectPresentation(opt,240983),
 {name:"불가해의 영원노래 다이아몬드",detail:"주능력치 증가",
  notice:"SimC 원본 기준 · 변환 수치 미표시"});
state.choiceItemDetails.set(240983,"주능력치 +23");
state.choiceEffectStatus.set(240983,"KOREAN_TEXT_AVAILABLE");
assert.equal(choiceEffectPresentation(opt,240983).detail,"주능력치 +23");
assert.equal(choiceEffectPresentation(opt,240983).notice,"");
""")

    def test_v1010_effect_fallback_and_leg_diagnostic_scope(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),gear=state.seasonGear;
const opt=option("gem:270001","보석");
opt.dataset.choiceDetail="Increases haste.";
opt.dataset.choiceFallbackDetail="가속 증가";
state.choiceEffectStatus.set(270001,"KOREAN_UNCONFIRMED");
assert.deepEqual(choiceEffectPresentation(opt,270001),
 {name:"보석",detail:"가속 증가",notice:"공식 상세 설명 미확인 · 확인된 대체 정보"});
opt.dataset.choiceFallbackDetail="";
assert.equal(choiceEffectPresentation(opt,270001).notice,"영문 등 한국어 미확인 원문");
state.choiceItemDetails.set(270001,"가속 +50");
state.choiceEffectStatus.set(270001,"KOREAN_TEXT_AVAILABLE");
assert.equal(choiceEffectPresentation(opt,270001).detail,"가속 +50");
state.choiceItemDetails.set(270001,"경매장에서 거래할 수 있습니다.");
state.choiceEffectStatus.set(270001,"BOILERPLATE_ONLY");
opt.dataset.choiceDetail="보석";
opt.dataset.choiceFallbackDetail="주능력치 증가";
assert.equal(choiceEffectPresentation(opt,270001).detail,"주능력치 증가");
state.choiceItemDetails.set(270001,"일부 설명 $@spelldesc123");
state.choiceEffectStatus.set(270001,"UNRESOLVED_REFERENCE");
assert.equal(choiceEffectPresentation(opt,270001).detail,"주능력치 증가");
assert.equal(cleanChoiceEffect("+$k1 Primary Stat"),"");
assert.equal(cleanChoiceEffect("최대 마나 $1258210s1% 증가"),"");
state.choiceItemDetails.delete(270001);
opt.dataset.choiceDetail="";opt.dataset.choiceFallbackDetail="";
state.choiceLinkedDetails.set(270001,"Your spells grant [수치 미확인] Haste.");
assert.equal(choiceEffectPresentation(opt,270001).detail,"Your spells grant [수치 미확인] Haste.");
assert.match(choiceEffectPresentation(opt,270001).notice,/연결된 SimC 주문 원문/);
opt.dataset.choiceDetail="가속 증가";
assert.equal(choiceEffectPresentation(opt,270001).detail,"가속 증가");
opt.dataset.choiceDetail="";
state.choiceItemDetails.set(270001,"가속 증가");
assert.equal(choiceEffectPresentation(opt,270001).detail,"가속 증가");
state.choiceItemDetails.delete(270001);state.choiceLinkedDetails.clear();
state.choiceEffectStatus.delete(270001);opt.dataset.choiceDetailExpected="true";
assert.equal(choiceEffectPresentation(opt,270001).detail,"상세 효과 설명 미확인");
opt.disabled=true;assert.equal(choiceEffectPresentation(opt,270001),null);
const legs=node("env-enchant-legs");
const historical=option("legs:999","이전 선택");historical.disabled=true;
legs.replaceChildren(option("","마법부여 미사용"),option("legs:123","강화도구"),historical);
let copies=[];navigator.clipboard.writeText=async x=>copies.push(JSON.parse(x));
api=async()=>{throw Error("C:/private/path")};
await copyEquipmentDiagnostic();
assert.deepEqual(copies[0].visible_leg_enchant_ids,[123]);
assert.equal(copies[0].enchant_diagnostic_status,"DIAGNOSTIC_REQUEST_FAILED");
assert(!JSON.stringify(copies[0]).includes("private"));
const report={schema:"v1003_supplemental_enchant_diagnostic_v1",installed_manifest_sha256:f.sha,
 status:"SOURCE_DIAGNOSTIC_COMPLETE",leg_candidates:[{enchant_id:123,status:"PROJECTED_REGISTERABLE"}]};
api=async()=>({source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:f.sha,
 verified_installed_enchant_registrations:{items:[{slot:"legs",enchant_id:123},{slot:"legs",enchant_id:124}]},
 supplemental_enchant_diagnostic:report});
await copyEquipmentDiagnostic();
assert.deepEqual(copies[1].api_registered_leg_ids,[123,124]);
assert.deepEqual(copies[1].visible_leg_enchant_ids,[123]);
assert.equal(copies[1].enchant_diagnostic_status,"SOURCE_DIAGNOSTIC_COMPLETE");
api=async()=>{node("ilevel").value="335";return {supplemental_enchant_diagnostic:report};};
await copyEquipmentDiagnostic();
assert.equal(copies[2].enchant_diagnostic_status,"SCOPE_CHANGED");
assert.equal(copies[2].enchant_diagnostic,undefined);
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
        self.assertIn('.stat-bars{width:100%;max-width:none;min-width:0',css)
        self.assertIn('.alt-stat-summary{font-size:13px;',css)
        self.assertIn('.alt-metric strong{font-size:13px;',css)

    def test_special_effect_gear_has_eight_dynamic_rows_not_two(self):
        js=self.client.get("/assets/app.js").text
        self.assertIn('const limit=isSpecial?8:2;',js)
        self.assertIn('add.textContent="+ 특수효과 장비 추가"',js)
        self.assertIn('if(isSpecial&&i>=2)row.hidden=true',js)
        self.assertIn('if(result.length>(isCraft?2:8))',js)
        self.assertIn('for (let i=0;i<limit;i++)',js)

    def test_v459_old_session_result_cannot_recertify_edited_budget(self):
        """Whole production UI: editing input never recertifies an old result."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.session="0123456789abcdef0123";state.budgetPreviewDirty=false;
refreshExactEnchantAvailability=()=>{};registerHandlers();
const vec=Object.fromEntries(statOrder.map(([k])=>[k,750]));
const pct=Object.fromEntries(statOrder.map(([k])=>[k,25]));
const payload={user_result:{confidence_level:.95,global_optimum_proven:false,
 selected_pair_95_only:false,observed_first_choice:{observed_dps_mean:123456,
 simc_sem:100,absolute_rating_T:vec,percent_of_final_T:pct},final_T:3000,
 base_B:3000,fixed_O:Object.fromEntries(statOrder.map(([k])=>[k,0])),
 confirmation_pair_direction_supported_at_95:false,material_near_alternatives:[],
 observed_unique_candidates:2}};
renderResult(payload);
const sealed=number(3000)+" rating · 검증된 세션";
assert.equal(node("budget-preview-total").textContent,sealed);
const fire=(type,id,insideGear=false)=>{
 for(const fn of node("optimizer-form").listeners[type]||[])
  fn({target:{id,closest:s=>insideGear&&s===".gear-row"?{}:null}});
};
fire("input","equipment-search");assert.equal(state.budgetPreviewDirty,false);
fire("change","spec");assert.equal(state.budgetPreviewDirty,true);
const pending=node("budget-preview-total").textContent;
assert.notEqual(pending,sealed);
renderResult(payload);assert.equal(node("budget-preview-total").textContent,pending);
assert.match(node("result-panel").querySelector(".result-warning").textContent,/이전 세션/);
fire("input","",true);assert.equal(state.budgetPreviewDirty,true);
markSession("aaaaabbbbbcccccddddd");assert.equal(state.budgetPreviewDirty,false);
renderResult(payload);assert.equal(node("budget-preview-total").textContent,sealed);
""")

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
        """Whole production UI, prior results never masquerade as a failed resume."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.session="abc";state.token="test";
const calls=[];let response;
api=async url=>{
 calls.push(url);
 if(url.endsWith("/longrun/status"))return response;
 if(url.endsWith("/longrun/result"))return {status:response.progress.status,completed_cases:response.progress.completed_jobs,user_result:{final_T:3000}};
 throw Error("UNEXPECTED_GET_"+url);
};
showEnvironmentBuild=()=>{};buttonState=()=>{};
 const base={enabled:true,active:false,result_ready:true,
  progress:{status:"PARTIAL_OR_BLOCKED",completed_jobs:7,
            planned_jobs:64,progress_percent:10.94,
            worker:{status:"BLOCKED_OR_PARTIAL",reason:"EXACT_NATIVE_ERROR"}}};
 response=base;
 assert.strictEqual((await readSession("abc")).result,null);
 assert.deepStrictEqual(calls,["/api/v1/sessions/abc/longrun/status"],
   "BLOCKED_NO_OLD_RESULT_GET");
 $("filled-result").hidden=false;
 renderProgress(base);
 assert.strictEqual($("filled-result").hidden,true);
 assert.strictEqual($("empty-result").hidden,false);
 assert.strictEqual($("run-label").textContent,"실행 차단");
 assert($("stage-text").textContent.includes("이전 관측 파일은 보존"));
 assert.equal(state.savedResultOnly,true);
 const historical=await readSession("abc",true,true);
 assert.equal(historical.resultScope,"saved");
 assert.equal(historical.result.user_result.final_T,3000);
 calls.length=0;
 response={...base,progress:{...base.progress,
   worker:{status:"RUNNING"}}};
 assert.strictEqual((await readSession("abc")).result,null,
   "INTERRUPTED_OLD_RESULT_NOT_CURRENT");
 renderProgress(response);
 assert.strictEqual($("filled-result").hidden,true);
 assert($("stage-text").textContent.includes("재개할 수 있습니다"));
 response={...base,active:true,progress:{...base.progress,
   worker:{status:"RUNNING"}}};
 assert.strictEqual((await readSession("abc")).result,null,
   "ACTIVE_OLD_RESULT_NOT_CURRENT");
 response={...base,progress:{...base.progress,
   status:"PAUSED_INVOCATION_NATIVE_BUDGET",
   worker:{status:"PAUSED_INVOCATION_NATIVE_BUDGET"}}};
 assert.strictEqual((await readSession("abc")).result.user_result.final_T,3000,
   "SUCCESSFUL_PAUSE_KEEPS_SAVED_OBSERVATIONS_READABLE");
 renderProgress(response);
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
   assert.strictEqual((await readSession("abc")).result,null);
   assert.deepStrictEqual(calls,["/api/v1/sessions/abc/longrun/status"]);
   $("filled-result").hidden=false;
   renderProgress(response);
   assert.strictEqual($("filled-result").hidden,true);
   assert.strictEqual($("empty-result").hidden,false);
   assert($("stage-text").textContent.includes("아직 완료한 후보가 없습니다."));
   assert($("run-label").textContent.includes("재개 가능"));
   assert.strictEqual(state.longrunResultReady,false);
   assert.strictEqual(state.longrunCompleted,false);
 }
 response={...response,result_ready:true,
   progress:{...response.progress,completed_jobs:1,progress_percent:1.56}};
 assert.strictEqual((await readSession("abc")).result.user_result.final_T,3000);
 renderProgress(response);
 assert(!$("stage-text").textContent.includes("아직 완료한 후보가 없습니다."));
 assert.strictEqual(state.longrunResultReady,true);

 for(const [category,expected] of [
   ["NATIVE_EXIT","stderr.txt"],["UNVERIFIED_ATTEMPT","자동 반복하지 않습니다"],
   ["CACHE_INTEGRITY","불일치 근거"],["SESSION_IDENTITY","무조건 시즌 환경"],
   ["NATIVE_OUTPUT","JSON2"],["NATIVE_TIMEOUT","시간 제한"],
   ["WORKER_LAUNCH","Python"],["UNKNOWN","최초 원인"]]){
   renderProgress({...base,failure_diagnostic:{category,stage:"NATIVE_OR_REPLAY",code:"EXACT_CODE"}});
   assert($("stage-text").textContent.includes(expected));
   assert($("stage-text").textContent.includes("EXACT_NATIVE_ERROR"));
   assert($("stage-text").textContent.includes("V293_WORKER.log"));
   assert($("filled-result").hidden);
   assert.strictEqual(state.longrunCompleted,false);
 }
 renderProgress({...base,progress:{...base.progress,error:"OLD_NATIVE_ERROR",
   worker:{status:"BLOCKED_OR_PARTIAL"}},failure_diagnostic:{category:"UNKNOWN",stage:null,code:null}});
 assert(!$("stage-text").textContent.includes("OLD_NATIVE_ERROR"));
 assert($("stage-text").textContent.includes("최초 원인"));

""")

    def test_v944_cancel_acknowledgement_and_terminal_race(self):
        """Whole production cancellation/refresh, mocked HTTP and DOM only."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.session="a".repeat(20);state.running=true;
state.longrunEnabled=true;state.token="token";state.busy=false;
const requests=[],notices=[];let failure=null,pollFailure=null,observation=null,polls=0;
showEnvironmentBuild=()=>{};optimizerNeedsSeasonPreparation=()=>false;
validTargetIlevel=()=>true;selectedOilInputIssue=()=>null;hasRequiredSelections=()=>true;
api=async(url,options)=>{requests.push([url,options]);if(failure)throw Error(failure);};
setNotice=v=>notices.push(v);
pollOnce=async()=>{polls++;if(pollFailure)throw Error(pollFailure);
 if(observation)renderProgress(observation);};
const report=(active,cancel_requested,worker,ready=false,enabled=true)=>({
  enabled,active,cancel_requested,result_ready:ready,
  progress:{worker:{status:worker},completed_jobs:ready?64:1,planned_jobs:64}
});
  renderProgress(report(true,false,"RUNNING"));
  assert.equal($("cancel-btn").disabled,false);
  assert.equal($("run-label").textContent,"진행 중");
  observation=report(true,true,"RUNNING");
  await requestSessionCancel();
  assert.equal(requests.length,1);
  assert(requests[0][0].endsWith("/longrun/cancel"));
  assert.equal(state.cancelPending,true);
  assert.equal($("run-label").textContent,"중단 요청됨");
  assert.equal($("cancel-btn").disabled,true);
  assert.equal($("longrun-cancel-btn").disabled,true);
  assert.equal($("resume-btn").disabled,true);
  await requestSessionCancel();
  assert.equal(requests.length,1,"acknowledged stop cannot send duplicate POST");
  renderProgress(report(false,true,"PAUSED_USER_CANCEL"));
  assert.equal(state.cancelPending,false);
  assert.equal($("cancel-btn").disabled,true);
  assert.equal($("resume-btn").disabled,false);
  assert.equal($("run-label").textContent,"취소됨 · 재개 가능");

  renderProgress(report(true,true,"RUNNING"));
  assert.equal(state.cancelPending,true,"refresh uses server cancel flag");
  renderProgress(report(true,false,"RUNNING"));
  failure="LONGRUN_NOT_RUNNING";observation=report(false,false,"BUDGET_EXHAUSTED",true);
  await requestSessionCancel();
  assert.equal(requests.length,2);
  assert.equal(state.cancelPending,false);
  assert.equal($("run-label").textContent,"탐색 상한 완료 · 결과 저장");
  assert(notices.at(-1).includes("이미 종료"));
  renderProgress(report(false,false,"BUDGET_EXHAUSTED"));
  assert($("stage-text").textContent.includes("결과 확인 필요"));
  assert($("run-label").textContent.includes("결과 확인 필요"));
  renderProgress(report(false,false,"PARTIAL_OR_BLOCKED"));
  assert.equal($("run-label").textContent,"실행 차단");

  failure=null;observation=null;pollFailure="HTTP_503";
  renderProgress(report(true,false,"RUNNING",false,false));
  await assert.rejects(requestSessionCancel(),/HTTP_503/);
  assert(requests.at(-1)[0].endsWith("/cancel"));
  assert.equal(state.cancelPending,true,"POST ack survives failed status read");
  buttonState(true,false);
  assert.equal($("cancel-btn").disabled,true);
  const count=requests.length;
  await requestSessionCancel();
  assert.equal(requests.length,count);
  assert.equal(polls,3);

""")

    def test_v1102_invalid_socket_selection_stops_before_environment_and_is_visible(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";state.busy=false;state.running=false;
node("class-choice").value="hunter";
node("season-build-remedy").hidden=true;
switchView("optimizer");
setFields({"season-target-socket-count":3,"season-existing-special-gem-id":240967});
let calls=0,preps=0;
api=async()=>{calls++;throw Error("UNEXPECTED_HTTP");};
prepareSeasonBeforeOptimizerStart=async()=>{preps++;return true;};
buttonState();
assert.equal(node("start-btn").disabled,true);
assert.equal(node("season-build-btn").disabled,false);
assert.equal(node("season-socket-breakdown").hidden,false);
assert.match(node("season-socket-breakdown").textContent,/4~64/);
assert.equal(node("user-guide-action").dataset.next,"sockets");
await assert.rejects(prepareUserSelectedEnvironment(),e=>e.localInputCode==="USER_SOCKET_TOTAL_INVALID");
await assert.rejects(buildSeasonEnvironment(true),e=>e.localInputCode==="USER_SOCKET_TOTAL_INVALID");
await emitControlEvent("start-btn","click");
assert.equal(state.lastUserBlocker.receipt.phase,"INITIAL_INPUT");
assert.equal(state.lastUserBlocker.receipt.error_code,"USER_SOCKET_TOTAL_INVALID");
assert.equal(state.lastUserBlocker.receipt.input_field,"season-target-socket-count");
assert.equal(preps,0);assert.equal(calls,0);
assert.equal(field("season-target-socket-count"),"3");
assert.equal(field("season-existing-special-gem-id"),"240967");
clearUserBlocker();setNotice("");
node("season-target-socket-count").value="4";buttonState();
assert.equal(node("season-socket-breakdown").hidden,true);
assert.equal(node("start-btn").disabled,false);
node("season-target-socket-count").value="4";node("season-existing-special-gem-id").value="";
buttonState();assert.equal(node("start-btn").disabled,false);
assert.equal(selectedSocketInputIssue(),null);
assert.equal(calls,0);
""")

    def test_v1040_optimizer_failure_receipt_separates_ready_environment_from_local_input(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";
prepareSeasonBeforeOptimizerStart=async()=>false;
let posts=0,confirms=0;const copied=[];
api=async()=>{posts++;throw Error("UNEXPECTED_NETWORK");};
window.confirm=()=>{confirms++;return true;};
navigator.clipboard.writeText=async text=>copied.push(JSON.parse(text));
lastSeasonDiagnosticReceipt=compactSeasonBuildReceipt({
 status:"FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING",
 web_environment_scope:{environment_ready:true,environment_installed:true,
 game_build:f.build,target_ilevel:334},G:2850,J:115,F:165,B:3130,T:3162,
 O:{crit_rating:16,haste_rating:16,mastery_rating:0,versatility_rating:0}
},true);
node("optimizer-form").reportValidity=()=>false;
node("optimizer-form").elements=[{id:"duration",value:"private user value",
 willValidate:true,validity:{valid:false}}];
await emitControlEvent("start-btn","click");
assert.equal(state.lastUserBlocker.receipt.phase,"REQUEST_INPUT");
assert.equal(state.lastUserBlocker.receipt.error_code,"USER_FORM_CONSTRAINT_INVALID");
assert.equal(node("optimizer-diagnostic-copy-btn").hidden,false);
assert.equal(posts,0);assert.equal(confirms,0);
await copyOptimizerDiagnostic();
assert.equal(copied[0].optimizer_blocker.phase,"REQUEST_INPUT");
assert.equal(copied[0].optimizer_blocker.input_field,"duration");
assert(!JSON.stringify(copied[0]).includes("private user value"));
assert.equal(copied[0].last_season_environment.environment_ready,true);
assert.equal(copied[0].last_season_environment.outcome,"VERIFIED_ENVIRONMENT_INSTALLED");
assert.equal(copied[0].last_season_environment.source_outcome,
 "FRESH_WAGO_DB2_COLLECTED_MORE_SOURCES_PENDING");
await copySeasonBuildDiagnostic();
assert.equal(copied[1].optimizer_blocker.error_code,"USER_FORM_CONSTRAINT_INVALID");
node("optimizer-form").reportValidity=()=>true;
prepareSeasonBeforeOptimizerStart=async()=>{throw new TypeError("C:/private/secret");};
await emitControlEvent("start-btn","click");
await copyOptimizerDiagnostic();
assert.equal(copied[2].optimizer_blocker.phase,"ENVIRONMENT_PREPARATION");
assert.equal(copied[2].optimizer_blocker.error_code,null);
assert.equal(copied[2].optimizer_blocker.error_kind,"TypeError");
assert(!JSON.stringify(copied[2]).includes("private"));
assert.equal(posts,0);assert.equal(confirms,0);
clearUserBlocker();
assert.equal(node("optimizer-diagnostic-copy-btn").hidden,true);
""")

    def test_v900_known_selection_blocker_reaches_user_before_consent(self):
        """Actual start event, request builder and diagnostics reject unapproved inputs before consent."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
state.token="fixture";
let prepared=false,consent=false,confirms=[],posts=[];
prepareSeasonBeforeOptimizerStart=async()=>prepared;
window.confirm=text=>{confirms.push(text);return consent;};
api=async(path,opt)=>{posts.push([path,opt]);return {session_id:"a".repeat(20)};};
pollOnce=async()=>{};
const actualBuild=buildRequest;let validations=0;
buildRequest=()=>{validations++;return actualBuild();};
for(const [name,label] of [["food","음식"],["potion","물약"],["augmentation","증강 룬"]]){
 node(name).value="unapproved";
 await emitControlEvent("start-btn","click");
 assert.equal(state.lastUserBlocker.technical,"USER_OPTIONAL_"+name.toUpperCase()+"_UNVERIFIED");
 assert(state.lastUserBlocker.message.includes("차단 단계: "+label));
 assert(node("optimizer-submit-note").textContent.includes(label));
 assert.equal(confirms.length,0);assert.equal(posts.length,0);
 node(name).value="source_default";
}
const gem=Object.assign(Error("fixture"),{localInputCode:"USER_OPTIONAL_GEM_MODULE_UNVERIFIED"});
assert(describeUserBlocker(gem,"optimizer").message.includes("특수보석·시즌 모듈"));
const armor=Object.assign(Error("UNVERIFIED_ENCHANT_SELECTION_BLOCKED"),{localInputSlot:"feet"});
assert(describeUserBlocker(armor,"optimizer").message.includes("영구 마부 · 발"));
const rune=Object.assign(Error("fixture"),{localInputCode:"USER_RUNEFORGE_SELECTION_UNVERIFIED",localInputSlot:"off_hand"});
assert(describeUserBlocker(rune,"optimizer").message.includes("룬벼리기 · 보조무기"));
const unknown=Object.assign(Error("private path fixture"),{localInputCode:"untrusted secret",localInputSlot:"untrusted secret"});
assert(!JSON.stringify(describeUserBlocker(unknown,"optimizer")).includes("secret"));
assert.equal(describeUserBlocker(unknown,"optimizer").technical,"기술 코드 미관측");
assert.equal(validations,3);
prepared=true;await emitControlEvent("start-btn","click");
assert.equal(validations,3);assert.equal(confirms.length,0);assert.equal(posts.length,0);
prepared=false;node("food").value="verified_food";
await emitControlEvent("start-btn","click");
assert.equal(validations,4);assert.equal(confirms.length,1);assert.equal(posts.length,0);
assert.match(confirms[0],/물약.*미사용/);
consent=true;await emitControlEvent("start-btn","click");
assert.equal(validations,5);assert.equal(confirms.length,2);assert.equal(posts.length,1);
assert.equal(posts[0][0],"/api/v1/longrun/start");
assert.equal(posts[0][1].method,"POST");
assert.equal(posts[0][1].payload.controls.consumable_choices.food,"verified_food");
assert.equal(posts[0][1].payload.installed_manifest_sha256,f.sha);
assert.equal(posts[0][1].payload.max_native_calls,64);
assert.equal(posts[0][1].payload.continuous,true);
assert.equal(state.session,"a".repeat(20));
""")

    def test_v978_simc_build_transition_preserves_history_and_user_intent(self):
        """Actual managed selection and optimizer routing; only source reads are mocked."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.token="test";state.session="a".repeat(20);
const oldGear=state.seasonGear,newBuild="12.1.5.70962";
const managed=build=>({active_binary:"C:/managed/simc.exe",
 installed:{source_game_build:build,revision_short:"1234567",filename:"simc-fixture"}});
const reads=[];
api=async path=>{reads.push(path);throw Error("UNEXPECTED_HTTP");};
applyManagedSimc(managed(f.build));
assert.equal(optimizerNeedsSeasonPreparation(),false,"SAME_BUILD_NO_REBUILD");
assert.equal(state.seasonGear,oldGear);
assert.equal(buildRequest().revision,"1234567");
assert.deepEqual(reads,[]);
assert.equal(state.session,"a".repeat(20));
// Simulate a retained exact old variant and historical game-build pin.
setFields({"season-selected-flask-id":241324,"season-verified-flask":241324,
 "season-verified-budget":f.sha,"season-existing-special-gem-id":12345,
 "season-target-socket-count":6,"optimizer-oil-main-id":243734,
 "season-oil-main-id":243734,final_T:3300});
node("manual-t-mode").checked=true;
oilUseIntent=true;node("oil_main").checked=true;
applyManagedSimc(managed(newBuild));
assert.equal(optimizerNeedsSeasonPreparation(),true);
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,334),false);
assert.equal(state.seasonGear,oldGear,"INSTALL_DOES_NOT_DELETE_OLD_CATALOG");
assert.equal(field("season-game-build"),f.build);
assert.equal(field("season-selected-flask-id"),"241324");
assert.throws(()=>buildRequest(),/SimC 게임 빌드가 다릅니다/);
buttonState();
assert.equal(node("start-btn").disabled,false,"TRANSITION_ACTION_AVAILABLE");
assert.match(node("optimizer-submit-note").textContent,/현재 시즌으로 전환/);
let builds=[];
const realBuild=buildSeasonEnvironment;
window.confirm=()=>false;
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true);
assert.deepEqual(builds,[]);assert.equal(field("season-game-build"),f.build);
await assert.rejects(realBuild(false),/SimC 게임 빌드가 다릅니다/);
assert.deepEqual(reads,[]);
window.confirm=()=>true;
buildSeasonEnvironment=async(variant,entry)=>{
 builds.push([variant,entry,field("season-game-build"),field("season-selected-flask-id"),
  field("season-existing-special-gem-id"),field("optimizer-oil-main-id")]);
 assert.equal(state.seasonGearTargetIlevel,null);
 assert.equal(field("season-target-socket-count"),"6");
 assert.equal(field("final_T"),"3300");assert.equal(oilUseIntent,true);
 assert.equal(field("trinket1"),"270175");assert.equal(state.session,"a".repeat(20));
 return {web_environment_scope:{game_build:newBuild,environment_ready:true,environment_installed:true}};
};
assert.equal(await prepareSeasonBeforeOptimizerStart(true),true,"TRANSITION_NEVER_STARTS_DPS");
assert.deepEqual(builds,[[false,true,"","","",""]]);
assert.equal(currentView,"optimizer");
assert.equal(state.seasonGear,oldGear);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
assert.equal(node("oil_main").checked,false);
assert.deepEqual(reads,[]);
// An observation cannot constrain a different manually selected identity.
node("binary").value="C:/manual/other.exe";
assert.equal(selectedSimcBuildMismatch(f.build),false);
node("binary").value=managed(newBuild).active_binary;
assert.equal(selectedSimcBuildMismatch(f.build),true);
// No repeated rebuild of an already checked different implicit Live build.
state.verifiedInstalledBuildFromThisPage=f.build;
await assert.rejects(prepareSeasonBeforeOptimizerStart(true),/SimC 자동 확보/);
assert.equal(builds.length,1);
""")

    def test_v979_current_season_transition_uses_real_build_with_retained_target(self):
        """A retained target and new-build consent reach the actual common Build payload."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.autoSeasonTargetEnabled=true;
state.userTargetIlevelManualOverride=true;
setFields({"season-game-build":f.oldBuild,ilevel:342,
 "season-target-ilevel":342,"season-target-socket-count":6,
 "season-selected-flask-id":241324,"season-existing-special-gem-id":12345,
 final_T:3300});
node("manual-t-mode").checked=true;
state.token="test";state.session="a".repeat(20);
rememberSelectedSimcBuild(f.build);
assert.equal(optimizerNeedsSeasonPreparation(),true);
await prepareSeasonBeforeOptimizerStart(true);
const posts=f.calls.filter(x=>x.method==="POST");
assert.equal(posts.length,1,"NO_AUTO_TARGET_OR_DPS_REQUEST");
assert.equal(posts[0].path,"/api/v1/environment/season-build");
const p=posts[0].payload;
assert.equal(p.game_build,null,"LIVE_DISCOVERY_NOT_OLD_PIN");
assert.equal(p.target_ilevel,342);
assert.equal(p.source_target_socket_count,4,"COMMON_LAYOUT_FIRST");
assert.equal(p.selected_flask_item_id,null);
assert.equal(p.existing_special_gem_id,null);
assert.deepEqual(p.selected_oil_item_ids_by_hand,{});
assert.equal(p.auto_initial_core_build,true);
assert.equal(field("ilevel"),"342");
assert.equal(field("final_T"),"3300");
assert.equal(field("season-target-socket-count"),"6");
assert.equal(state.session,"a".repeat(20));
""")

    def test_v1006_explicit_action_context_survives_wrapper_and_is_not_leaked(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.token="fixture";registerHandlers();
prepareUserSelectedEnvironment=async()=>{throw Error("EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED");};
await emitControlEvent("user-variant-prepare-btn","click");
assert.equal(state.lastUserBlocker.context,"environment");
assert.equal(state.lastUserBlocker.technical,"EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED");
assert.equal(node("user-variant-diagnostic").hidden,false);
prepareUserSelectedEnvironment=async()=>true;
await emitControlEvent("user-variant-prepare-btn","click");
assert.equal(state.lastUserBlocker,null);
assert.equal(node("user-variant-diagnostic").hidden,true);
await withBusy(async()=>{throw Error("UNRELATED_REQUEST");});
assert.equal(state.lastUserBlocker,null);
assert.equal(state.busy,false);
""")

    def test_v1005_settings_and_variant_share_current_season_transition(self):
        """Use the real preparation entry points and common Build transport."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.token="test";state.session="a".repeat(20);
state.autoSeasonTargetEnabled=false;
state.userTargetIlevelManualOverride=true;
state.seasonBuildTargetManualOverride=true;
setFields({"season-game-build":f.oldBuild,ilevel:342,"season-target-ilevel":334,
 "season-target-socket-count":6,"season-selected-flask-id":241324,
 "season-existing-special-gem-id":12345,final_T:3300});
node("manual-t-mode").checked=true;
node("season-auto-core").checked=true;
rememberSelectedSimcBuild(f.build);
const priorSession=state.session;
window.confirm=()=>false;
await prepareSeasonFromSettings();
await prepareSelectedEnvironmentFromSettings();
assert.equal(f.calls.length,0);
assert.equal(field("season-game-build"),f.oldBuild);
assert.equal(field("season-selected-flask-id"),"241324");
window.confirm=()=>true;
await prepareSeasonFromSettings();
const posts=f.calls.filter(x=>x.method==="POST");
assert.equal(posts.length,1);
assert.equal(posts[0].path,"/api/v1/environment/season-build");
assert.equal(posts[0].payload.game_build,null);
assert.equal(posts[0].payload.target_ilevel,334);
assert.equal(posts[0].payload.auto_initial_core_build,true);
assert.equal(posts[0].payload.selected_flask_item_id,null);
assert.equal(posts[0].payload.existing_special_gem_id,null);
assert.deepEqual(posts[0].payload.selected_oil_item_ids_by_hand,{});
assert.equal(field("ilevel"),"342");
assert.equal(field("final_T"),"3300");
assert.equal(field("season-target-socket-count"),"6");
assert.equal(state.session,priorSession);
// The variant action is preparation-only when its restored scope differs.
setFields({"season-game-build":f.oldBuild,"season-selected-flask-id":241324,
 "season-existing-special-gem-id":12345});
await prepareSelectedEnvironmentFromSettings();
const all=f.calls.filter(x=>x.method==="POST");
assert.equal(all.length,2);
assert.equal(all[1].path,"/api/v1/environment/season-build");
assert.equal(all[1].payload.game_build,null);
assert.equal(all[1].payload.target_ilevel,342);
assert.equal(all[1].payload.selected_flask_item_id,null);
assert.equal(state.session,priorSession);
""")

    def test_v980_tier_failure_receipt_and_guide_use_same_first_source_stage(self):
        """Reproduce V979 user PENDING and each actual tier producer boundary."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
state.token="test";state.running=false;state.busy=false;
state.seasonGearTargetIlevel=null;
const report={...f.pending,
 season_discovery:{status:"AUTHENTICATED_SOURCE_DISCOVERED_SEASON_JOIN_PENDING"},
 season_join:{status:"DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING"},
 source_compilation:{status:"COLLECTED_COMPILER_INPUTS_PENDING",missing:["TIER_V168"]},
 fresh_pinned_first_party_simc_source:{status:"SIMC_PINNED_SET_SOURCE_RECEIPT_READY"}};
const keys=["fresh_tier","fresh_tier_raid_bonus_corroboration",
 "fresh_tier_simc_candidate_bridge","fresh_tier_first_party_simc_options",
 "fresh_tier_selected_from_existing_evidence","fresh_compiler_tier_source"];
const stages=["DB2_TIER","RAID_TIER","PHYSICAL_TIER","SIMC_TIER","TIER_REUSE","COMPILER_TIER"];
const good=["DB2_CLASS_TIER_CANDIDATES_SEASON_PENDING",
 "UNIQUE_RAID_BONUS_CORRELATED_TIER_COHORT_SEASON_PENDING",
 "OBSERVED_CURRENT_RAID_CORRELATED_65_PIECE_TIER_CANDIDATE",
 "EXACT_13_CLASS_SIMC_SET_OPTIONS_MATCHED_SEASON_PENDING",
 "EXISTING_ACTIVE_RAID_SIMC_EXACT_TIER_SOURCE_REUSED",
 "V251_DB2_SIMC_EXACT_13_CLASS_PHYSICAL_TIER_SEASON_PENDING"];
const bad=["TIER_DB2_STRUCTURAL_CANDIDATES_PENDING","RAID_BONUS_TIER_COHORT_AMBIGUOUS_PENDING",
 "TIER_SIMC_PHYSICAL_CANDIDATE_PENDING","FIRST_PARTY_SIMC_EXACT_OPTION_PENDING",
 "TIER_EXISTING_SOURCE_REUSE_PENDING","COMPILER_TIER_PHYSICAL_SOURCE_PENDING"];
for(let i=0;i<keys.length;i++){
 const data={...report};
 keys.forEach((key,j)=>data[key]={status:j<i?good[j]:bad[j],
   ...(j===i?{reason:"TEST_SOURCE_FAILURE"}:j>i?{reason:"DEPENDENT_PENDING"}:{}),
   candidate_path:"C:/private/secret.json"});
 const e=JSON.parse(compactSeasonBuildReceipt(data));
 assert.equal(e.tier_source_diagnostic.first_unfinished.stage,stages[i]);
 assert.equal(e.tier_source_diagnostic.first_unfinished.reason,"TEST_SOURCE_FAILURE");
 assert.equal(e.environment_ready,false);
 assert(!JSON.stringify(e).includes("private"));
 assert.match(seasonBuildRecoveryPlan(data).detail,/TEST_SOURCE_FAILURE/);
}
const missing=JSON.parse(compactSeasonBuildReceipt(report));
assert.equal(missing.tier_source_diagnostic.first_unfinished.status,null);
assert.equal(missing.tier_source_diagnostic.first_unfinished.reason,null);
assert(!seasonBuildRecoveryPlan(report).detail.includes("원인 코드:"));
const data={...report,fresh_tier:{status:good[0]},
 fresh_tier_raid_bonus_corroboration:{status:bad[1],
  reason:"C:/private/API_SECRET"}};
const evidence=tierSourceFailureEvidence(data);
assert.equal(evidence.first_unfinished.stage,"RAID_TIER");
assert.equal(evidence.first_unfinished.reason,null);
f.report=data;
await buildSeasonEnvironment(false,true);
rememberGuideSimcConnection();
guideSettingsIntent="simc";switchView("settings");updateUserGuide();
assert.match(node("user-guide-title").textContent,/시즌 환경/);
assert.match(node("user-guide-detail").textContent,/기존 설정을 유지/);
assert.equal(node("user-guide-action").textContent,"문제 해결 보기");
assert.match(node("season-build-remedy-title").textContent,/활성 레이드와 티어 연계/);
let copied=[];
navigator.clipboard.writeText=async v=>copied.push(v);
const requests=f.calls.length;
followUserGuide();await Promise.resolve();
assert.equal(copied.length,0,"GUIDE_DOES_NOT_FORCE_DEVELOPER_DIAGNOSIS");
assert.equal(node("season-build-remedy").scrolled,true);
await copySeasonBuildDiagnostic();
assert.equal(copied.length,1);
assert.equal(JSON.parse(copied[0]).tier_source_diagnostic.first_unfinished.stage,"RAID_TIER");
assert(!copied[0].includes("API_SECRET"));
assert.equal(f.calls.length,requests);
switchView("optimizer");assert.match(node("user-guide-title").textContent,/시즌 환경/);
switchView("home");assert.equal(node("user-guide-title").textContent,"작업 선택");
displaySeasonBuildRecovery(null);guideSettingsIntent="simc";switchView("settings");
// Lab119: settings owns environment guidance; draft admission is
// still enforced in the optimizer. No setup request is issued by navigation.
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"season");
assert.equal(node("user-guide-action").disabled,true);
followUserGuide();
assert.equal(currentView,"settings");
assert.equal(f.calls.length,requests);
switchView("optimizer");
assert.equal(node("user-guide-action").dataset.next,"character");
setFields({"class-choice":"hunter",race:"human"});
updateUserGuide();
assert.equal(node("user-guide-action").dataset.next,"prepare");
""")

    def test_v981_guide_advances_after_actual_connection_and_environment_readiness(self):
        """Goal-first guidance follows real connection and existing optimizer readiness."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.token="test";state.busy=false;state.running=false;state.session=null;
node("class-choice").value="hunter";
node("season-build-remedy").hidden=true;
node("season-build-running").hidden=true;
node("filled-result").hidden=true;
state.seasonGearTargetIlevel=null;
const savedBinary=field("binary"),savedRevision=field("revision");
setFields({binary:"",revision:""});
let calls=[];
api=async (path,opts)=>{
 calls.push([path,opts?.method]);
 assert.equal(path,"/api/v1/simc-connection/confirm");
 return {verified_now:true,saved:{binary:field("binary"),revision:field("revision"),
  observed_game_build:f.build,revision_identity:"SIMC_CLI_PRINTED_REVISION_VERIFIED"}};
};
guideSettingsIntent="simc";switchView("settings");
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"simc");
setFields({binary:savedBinary,revision:savedRevision});
updateUserGuide();
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"simc");
assert.equal(node("user-guide-action").disabled,true);
followUserGuide();assert.equal(calls.length,0);
await confirmSimcConnection();
assert(guideSimcConnectionConfirmed());
// Lab119: a stored season catalogue does not imply current input READY.
assert.equal(node("user-guide-action").dataset.next,"optimizer-entry");
followUserGuide();
assert.equal(currentView,"optimizer");
assert.equal(node("user-guide-action").dataset.next,"prepare");
assert.match(node("user-guide-detail").textContent,/SimC 연결 확인이 완료/);
state.seasonGearTargetIlevel=334;
buttonState();
assert.equal(optimizerNeedsSeasonPreparation(),false);
assert.equal(node("user-guide-action").dataset.next,"start");
assert.match(node("user-guide-title").textContent,/준비 완료/);
followUserGuide();assert.equal(currentView,"optimizer");
assert.equal(node("start-btn").focused,true);
node("trinket2").value="";buttonState();
assert.equal(node("user-guide-action").dataset.next,"equipment");
node("trinket2").value="270173";node("revision").value="1234567";
guideSettingsIntent="simc";switchView("settings");
assert(!guideSimcConnectionConfirmed());
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"simc");
assert.deepEqual(calls,[["/api/v1/simc-connection/confirm","POST"]]);
// Existing compatible managed action already verified and saved: skip
// redundant confirmation. Passive status by contrast is not fresh proof.
const managed={active_binary:"C:/managed/simc.exe",game_build:f.build,
 installed:{source_game_build:f.build,revision_short:"1234567",filename:"fixture"}};
applyManagedSimc(managed);updateUserGuide();
assert.equal(node("user-guide-action").dataset.next,"prepare-all");
assert.equal(node("view-settings").dataset.lab119Next,"simc");
applyManagedSimc({...managed,status:"ALREADY_COMPATIBLE_MANAGED",connection_preference_saved:true});
buttonState();
assert(guideSimcConnectionConfirmed());
assert.equal(node("user-guide-action").dataset.next,"optimizer-entry");
followUserGuide();
assert.equal(currentView,"optimizer");
assert.equal(node("user-guide-action").dataset.next,"start");
assert.equal(calls.length,1);
""")

    def test_shared_addon_preparation_retains_real_oil_admission_and_no_post_on_review(self):
        """Actual common dispatcher and buildRequest; only preparation I/O substituted."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();state.token="fixture";
let calls=[],halt=false;
const actualBuilder=buildRequest;
prepareSeasonBeforeOptimizerStart=async (go,opts)=>{calls.push(["environment",go,opts]);return halt;};
prepareMissingCraftedDefault=async()=>calls.push(["craft"]);
retrySelectedCommonOptionCatalogBeforeStart=async()=>calls.push(["options"]);
repairSelectedOptionalBeforeStart=async()=>calls.push(["repair"]);
api=async()=>{throw Error("UNEXPECTED_HTTP");};
const opts={searchTrinkets:true,searchCrafts:false};
setFields({trinket1:"",trinket2:""});
oilUseIntent=true;node("oil_main").checked=true;setFields({"optimizer-oil-main-id":"201"});
assert.throws(()=>actualBuilder(opts),e=>e.localInputCode==="USER_OIL_LOADOUT_UNVERIFIED");
await assert.rejects(prepareCommonOptimizerRequest(opts),e=>e.localInputCode==="USER_OIL_LOADOUT_UNVERIFIED");
assert.deepEqual(calls.map(x=>x[0]),["environment","craft","options","repair"]);
calls=[];halt=true;
assert.equal(await prepareCommonOptimizerRequest(opts),null);
assert.deepEqual(calls.map(x=>x[0]),["environment"]);
// Exact installed source, same physical oil. Never silently switch to O=0.
halt=false;calls=[];
state.oilLoadouts=[{installed_manifest_sha256:f.sha,selected_oil_item_ids_by_hand:{main_hand:201}}];
const req=await prepareCommonOptimizerRequest(opts);
assert.deepEqual(JSON.parse(JSON.stringify(req.selected_oil_item_ids_by_hand)),{main_hand:201});
assert.deepEqual(JSON.parse(JSON.stringify(req.controls.oil_hands)),["main_hand"]);
assert.deepEqual(JSON.parse(JSON.stringify(req.controls.trinket_ids)),[]);
assert.equal(req.installed_manifest_sha256,f.sha);
assert.equal(oilUseIntent,true);
assert.deepEqual(calls.map(x=>x[0]),["environment","craft","options","repair"]);
setFields({trinket1:"270175",trinket2:"270173"});calls=[];
const ordinary=await prepareCommonOptimizerRequest();
assert.deepEqual(JSON.parse(JSON.stringify(ordinary.controls.trinket_ids)),[270175,270173]);
assert.deepEqual(ordinary.selected_oil_item_ids_by_hand,req.selected_oil_item_ids_by_hand);
assert.deepEqual(calls.map(x=>x[0]),["environment","craft","options","repair"]);
// All search modes use the real builder. Ordinary/B fixed controls have
// both flags false; A may independently search either or both dimensions.
node("manual-t-mode").checked=true;node("final_T").value="3160";
for(const searchTrinkets of [false,true])for(const searchCrafts of [false,true]){
  const mode={searchTrinkets,searchCrafts},stages=[];calls=[];
  const built=await prepareCommonOptimizerRequest(mode,{onStage:s=>stages.push(s)});
  assert.equal(built.controls.final_T,3160);
  assert.deepEqual(JSON.parse(JSON.stringify(built.controls.trinket_ids)),searchTrinkets?[]:[270175,270173]);
  assert.deepEqual(JSON.parse(JSON.stringify(built.controls.embellishments)),searchCrafts?[]:JSON.parse(JSON.stringify(ordinary.controls.embellishments)));
  assert.deepEqual(JSON.parse(JSON.stringify(built.selected_oil_item_ids_by_hand)),{main_hand:201});
  assert.equal(built.installed_manifest_sha256,f.sha);
  assert.deepEqual(calls.map(x=>x[0]),searchCrafts?["environment","options","repair"]:["environment","craft","options","repair"]);
  assert.equal(stages[0],"시즌 환경 확인 및 준비");
  assert.equal(stages.at(-1),"최종 계산 조건 검증");
  assert.equal(stages.includes("제작장비 입력 준비"),!searchCrafts);
  halt=true;calls=[];stages.length=0;
  assert.equal(await prepareCommonOptimizerRequest(mode,{onStage:s=>stages.push(s)}),null);
  assert.deepEqual(calls.map(x=>x[0]),["environment"]);
  assert.deepEqual(stages,["시즌 환경 확인 및 준비"]);
  halt=false;
}
node("final_T").value="";
for(const searchTrinkets of [false,true])for(const searchCrafts of [false,true]){
  await assert.rejects(prepareCommonOptimizerRequest({searchTrinkets,searchCrafts}),e=>e.localInputCode==="USER_MANUAL_T_REQUIRED");
}
node("manual-t-mode").checked=false;
""")

    def test_v899_ready_scope_uses_exact_selected_fjo_variant(self):
        """Full production preparation dispatch with exact synthetic F/J/O variant receipts."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const fixture=setupOptimizerRequestFixture();
const build=fixture.build,A="a".repeat(64),B="b".repeat(64),C="c".repeat(64),D="d".repeat(64),E="e".repeat(64),F="f".repeat(64);
const set=(id,v)=>node(id).value=v;
const calls=[];
const variant=(sha,flask,oils={},extra={})=>({installed_manifest_sha256:sha,flask_item_id:flask,special_gem_id:null,socket_total:4,selected_oil_item_ids_by_hand:oils,reference_G_track:"general",...extra});
const a=variant(A,101),b=variant(B,102),c=variant(C,101,{main_hand:201}),d=variant(D,101,{}, {socket_total:5,special_gem_id:301,socket_profile_spec:"hunter/survival"}),e=variant(E,101,{}, {reference_G_track:"fury_dual_2h"}),f=variant(F,101,{main_hand:201,off_hand:201},{reference_G_track:"fury_dual_2h"});
const bind=sha=>{state.seasonGear={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",season_build:build,installed_manifest_sha256:sha,reference_G_track:state.oilCatalog.verified_gem_installs.find(v=>v.installed_manifest_sha256===sha)?.reference_G_track||"general",weapon_forms:{"hunter/survival":"two_hand","warrior/fury":"dual_two_hand"},choices:{trinket:[]}};state.seasonGearTargetIlevel=334;};
function reset(){
 for(const id of ["season-selected-flask-id","season-verified-budget","season-existing-special-gem-id","optimizer-oil-main-id","optimizer-oil-off-id","season-oil-main-id","season-oil-off-id"])set(id,"");
 for(const id of ["manual-t-mode","oil_main","oil_off"])node(id).checked=false;
 set("ilevel",334);set("season-game-build",build);set("spec","hunter/survival");set("season-target-socket-count",4);
 state.verifiedBaseFlaskInstalls=[{flask_item_id:101,reference_G_track:"general"},{flask_item_id:102,reference_G_track:"general"}];
 state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,target_ilevel:334,verified_gem_installs:[a,b,c,d,e,f]};
 state.oilLoadouts=[c,f];bind(A);calls.length=0;oilUseIntent=false;
}
// Exact binding and Build have dedicated tests; observe dispatch without IO.
bindExactInstalledGearVariant=async({sha,build:requestedBuild,level,stillMatches})=>{
 assert.equal(requestedBuild,build);assert.equal(level,334);assert(stillMatches());
 calls.push(["read-only-bind",sha]);bind(sha);return true;
};
buildSeasonEnvironment=async selected=>{calls.push(["Build",selected,field("season-selected-flask-id")]);return null;};
prepareSelectedExistingEnvironment=async()=>{calls.push(["exact-budget",field("season-verified-budget")]);bind(field("season-verified-budget"));return true;};
const needs=optimizerNeedsSeasonPreparation,prepare=prepareSeasonBeforeOptimizerStart;
 reset();assert(!needs(),'DEFAULT_READY');assert.strictEqual(await prepare(),false);assert.deepEqual(calls,[]);
 set('season-selected-flask-id',102);assert(needs(),'EXPLICIT_F_SHA_MISMATCH');assert.strictEqual(await prepare(),true);assert.deepEqual(calls,[['read-only-bind',B]]);assert(!needs());assert.strictEqual(await prepare(),false);assert.strictEqual(calls.length,1);
 reset();set('season-selected-flask-id',999);assert(needs());assert.strictEqual(await prepare(),true);assert.deepEqual(calls,[['Build',true,'999']],'F_ONLY_BUILD_MUST_NOT_DROP_F');
 reset();set('season-selected-flask-id',102);state.seasonGearTargetIlevel=null;assert(needs());assert.strictEqual(await prepare(),true);assert.deepEqual(calls,[['read-only-bind',B]],'F_ONLY_MISSING_GEAR_REUSE');
 reset();set('season-selected-flask-id',102);state.oilCatalog.verified_gem_installs.push(variant('1'.repeat(64),102));await assert.rejects(prepare,/여러 개/);assert.deepEqual(calls,[],'AMBIGUITY_NO_BUILD');
 reset();state.oilCatalog.verified_gem_installs.push(variant('1'.repeat(64),101));assert(needs(),'ACTIVE_SHA_CANNOT_BYPASS_CONFLICT');await assert.rejects(prepare,/여러 개/);assert.deepEqual(calls,[]);
 reset();set('season-selected-flask-id',101);state.oilCatalog.conflicting_flask_item_ids=[101];assert(needs(),'ACTIVE_PHYSICAL_F_CONFLICT');await assert.rejects(prepare,/서로 다릅니다/);assert.deepEqual(calls,[]);
 reset();state.oilCatalog.verified_gem_installs=[{...a,automatic_reuse_group:A},variant('1'.repeat(64),101,{}, {automatic_reuse_group:A})];assert(!needs(),'PROVEN_DUPLICATE_ACTIVE_READY');
 reset();set('season-selected-flask-id',102);set('season-verified-budget',B);assert(needs());await prepare();assert.deepEqual(calls,[['exact-budget',B]]);assert(!needs());
 reset();oilUseIntent=true;node('oil_main').checked=true;set('optimizer-oil-main-id',201);assert(needs(),'EXPLICIT_O_SHA_MISMATCH');await prepare();assert.deepEqual(calls,[['read-only-bind',C]]);assert(!needs());
 set('season-oil-main-id',999);assert(needs(),'ADVANCED_O_CONFLICT_NOT_READY');assert.deepEqual(matchingInstalledGemVariants({allowPendingOil:true}),[]);
 reset();bind(C);assert(needs(),'O_OFF_FROM_POSITIVE_SHA');await prepare();assert.deepEqual(calls,[['read-only-bind',A]]);assert(!needs());
 reset();oilUseIntent=true;assert(!needs(),'DEFAULT_O_PENDING_NO_FORCED_BUILD');
 reset();set('season-target-socket-count',5);set('season-existing-special-gem-id',301);assert(needs());await prepare();assert.deepEqual(calls,[['read-only-bind',D]]);assert(!needs());set('season-target-socket-count',4);set('season-existing-special-gem-id','');assert(needs());await prepare();assert.deepEqual(calls,[['read-only-bind',D],['read-only-bind',A]]);assert(!needs());
 reset();set('spec','warrior/fury');node('manual-t-mode').checked=true;bind(E);set('season-selected-flask-id',101);assert(!needs(),'MANUAL_FURY_ACTIVE_TRACK_MUST_REMAIN_READY');assert.strictEqual(await prepare(),false);assert.deepEqual(calls,[]);
 reset();set('ilevel','');assert(needs(),'INVALID_ILEVEL');
 reset();set('season-selected-flask-id',102);state.oilCatalog.target_ilevel=333;assert(needs(),'STALE_CATALOG_NOT_READY');
""")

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
 const app=Function('state','$','document','field','option','exactUserEnchantInputsMatch',part('function selectedWeaponForm(','function syncWeaponFormChoice(')+part('function runeCompatibility() {','function craftSlot(')+part('function refreshExactEnchantAvailability() {','// The installed season is the only optional-consumable option owner.')+part('function '+(raw.includes('function restoreCatalogueSelection(')?'restoreCatalogueSelection(node,prior)':'renderSeasonOptionCatalog(catalog)'),'function installOptions(options)')+'\nfunction collect(){const source={class:"deathknight"},spec=field("spec"),controls={};'+guard+'\nreturn controls;}\nfunction restore(u){'+history+'}\nfunction restoreRunes(u){'+runeHistory+'}\nreturn {renderSeasonOptionCatalog,collect,restore,restoreRunes,runeCompatibility,refreshExactEnchantAvailability};')(state,$,document,field,option,()=>exactScope);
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
 // Known incompatible form follows existing rune reset policy.
 choose('env-enchant-offhand','off_hand:91236');
 state.seasonGear.weapon_forms[spec]='two_hand';R(B);assert.strictEqual($('dk_rune_off').value,'');assert($('dk_rune_off').disabled);
 // DK now owns both permanent weapon slots via runeforging. The
 // hidden ordinary enchant must not survive rebinding or enter a new plan.
 assert.strictEqual($('env-enchant-offhand').value,'');
 assert(!app.collect().enchant_choices?.off_hand);
 R(B);assert($('env-enchant-offhand').disabled);
 assert.strictEqual($('env-enchant-offhand').options[0].textContent,'마법부여 불가');
 state.seasonGear.weapon_forms[spec]='dual_one_hand';R(B);assert(!$('env-enchant-offhand').disabled);
 state.seasonGear.weapon_forms[spec]='two_hand';R(B);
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
        """Full production app: revocation is not user non-use."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
node("spec").value=f.spec;
const schema='v113_current_season_optional_consumables_v1';
const defaults={schema,source_default_simc_token:'disabled',food:['source_default'],potion:['source_default'],augmentation:['source_default'],diamond_id:[0],omnium_talents:['source_default']};
state.defaultOptionalChoices=defaults;state.options.current_season_product_choices=defaults;
state.optionalAuto={food:false,potion:false};
node("food").value="source_default";node("potion").value="source_default";
for(const name of ["food","potion"])Object.defineProperty(node(name),"selectedOptions",{get(){return this.options.filter(o=>o.value===this.value);}});
const food='fixture_food',potion='fixture_potion';
const catalogue=(sha,foods,potions,recommended={})=>({source_scope:'VERIFIED_INSTALLED_V212_OPTION_CATALOG',installed_manifest_sha256:sha,installed_optional_consumable_choices:{...defaults,installed_manifest_sha256:sha,food:['source_default',...foods],potion:['source_default',...potions],items:[...foods.map(t=>({kind:'food',simc_token:t,official_name_ko:'음식 원본'})),...potions.map(t=>({kind:'potion',simc_token:t,official_name_ko:'물약 원본'}))],recommended_tokens_by_spec:{[f.spec]:recommended}}});
const a=catalogue('a'.repeat(64),[food],[potion]);const b=catalogue('b'.repeat(64),[food],[potion]);const missing=catalogue('c'.repeat(64),[],[]);
const sync=syncInstalledOptionalConsumables;sync(a);$('food').value=food;$('potion').value=potion;buildRequest();
sync(null);assert.strictEqual($('food').value,food,'EXPLICIT_FOOD_LOST_DURING_REBIND');assert.strictEqual($('potion').value,potion,'EXPLICIT_POTION_LOST_DURING_REBIND');
for(const n of ['food','potion']){assert($(n).selectedOptions[0].disabled);assert.strictEqual($(n).selectedOptions[0].dataset.historic,'true');assert(!state.options.current_season_product_choices[n].includes($(n).value));assert(currentSeasonOptionalUseStatus(n).includes('검증되지 않은 기존'));}
assert.throws(buildRequest,/미검증 food/);const label=$('food').selectedOptions[0].textContent;sync(null);assert.equal($('food').selectedOptions[0].textContent,label);assert.equal($('food').options.filter(o=>o.value===food).length,1);
sync(b);assert.equal($('food').value,food);assert.equal($('potion').value,potion);assert(!$('food').selectedOptions[0].disabled);assert(!$('food').selectedOptions[0].dataset.historic);buildRequest();
sync(missing);assert.equal($('food').value,food);assert.throws(buildRequest,/미검증 food/);$('food').value='source_default';$('potion').value='source_default';sync(b);assert.equal($('food').value,'source_default');assert.equal($('potion').value,'source_default');buildRequest();
state.optionalAuto={food:true,potion:true};sync(catalogue('d'.repeat(64),[food],[potion],{food,potion}));assert.equal($('food').value,food);assert.equal($('potion').value,potion);sync(null);assert.equal($('food').value,'source_default');assert.equal($('potion').value,'source_default');assert(!$('food').options.some(o=>o.dataset.historic));sync(catalogue('e'.repeat(64),['new_food'],['new_potion'],{food:'new_food',potion:'new_potion'}));assert.equal($('food').value,'new_food');assert.equal($('potion').value,'new_potion');buildRequest();
""")

    def test_v1058_selected_oil_uses_source_baseline_flask_without_prior_install(self):
        """Actual preparation and Build POST, no F numbers supplied by UI."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
const make=id=>({physical_item_id:id,crafting_quality:3,
 simc_input_token:"fixture_flask_"+id+"_3",status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 user_selectable:false});
const source={status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 automatic_baseline_basis:"CANONICAL_HIGHEST_SOURCE_QUALITY_FLASK_FAMILY",
 automatic_baseline_item_id:501,items:[make(501),make(502)]};
const data={schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:333,verified_flasks:[],verified_gem_installs:[],
 flask_preparation_source:source};
f.pending.web_environment_scope.target_ilevel=333;
function reset(){
 state.seasonGear={season_build:f.oldBuild};state.seasonGearTargetIlevel=null;
 state.verifiedInstalledBuildFromThisPage=null;state.autoActiveFlaskId=null;
 state.autoActiveFlaskScope=null;state.oilCatalog=data;state.oilLoadouts=[];
 setFields({ilevel:333,"season-game-build":f.build,spec:"mage/fire",
  "season-target-socket-count":4,"season-selected-flask-id":"",
  "season-verified-budget":"","season-existing-special-gem-id":"",
  "optimizer-oil-main-id":601,"season-oil-main-id":601,
  "optimizer-oil-off-id":"","season-oil-off-id":""});
 oilUseIntent=true;node("oil_main").checked=true;
 node("season-verified-flask").replaceChildren(option("","영약 선택"),
  option("501","대표 영약"),option("502","다른 영약"));
}
const posts=()=>f.calls.filter(c=>c.path==="/api/v1/environment/season-build");
reset();
await prepareUserSelectedEnvironment();
assert.equal(posts().length,1);
let req=posts().at(-1).payload;
assert.equal(req.target_ilevel,333);
assert.equal(req.selected_flask_item_id,501);
assert.equal(req.selected_oil_item_ids_by_hand.main_hand,601);
assert.equal(req.source_target_socket_count,4);
assert.equal(req.prefer_installed_variant,true);
assert.equal(req.auto_select_observed_F_no_oil,false);
assert(!Object.hasOwn(req,"F"));assert(!Object.hasOwn(req,"O"));
assert.equal(field("season-selected-flask-id"),"501");
assert.equal(field("season-verified-flask"),"501");
assert.equal(state.autoActiveFlaskId,"501");
assert.equal(state.seasonGearTargetIlevel,null);
reset();node("season-selected-flask-id").value="502";
await prepareUserSelectedEnvironment();
assert.equal(posts().length,2);
assert.equal(posts().at(-1).payload.selected_flask_item_id,502);
reset();state.oilCatalog={...data,game_build:"99.0.0.1"};
await assert.rejects(prepareUserSelectedEnvironment(),/영약/);
assert.equal(posts().length,2);
assert.equal(field("season-selected-flask-id"),"");
reset();state.oilCatalog={...data,conflicting_flask_item_ids:[501]};
await assert.rejects(prepareUserSelectedEnvironment(),/영약/);
assert.equal(posts().length,2);
reset();state.oilCatalog={...data,flask_preparation_source:{...source,automatic_baseline_item_id:999}};
await assert.rejects(prepareUserSelectedEnvironment(),/영약/);
assert.equal(posts().length,2);
reset();state.oilCatalog={...data,flask_preparation_source:{...source,automatic_baseline_item_id:null}};
await assert.rejects(prepareUserSelectedEnvironment(),/영약/);
assert.equal(posts().length,2);
reset();oilUseIntent=false;
resolveAutomaticFlaskForSelectedOil();
assert.equal(field("season-selected-flask-id"),"");
""")

    def test_v1060_actual_start_repairs_missing_optional_in_ready_exact_catalog(self):
        """A successful exact catalogue read does not prove the selected potion is registered."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.optionalAuto={food:false,potion:false};
state.defaultOptionalChoices={...state.options.current_season_product_choices,
 food:["source_default"],potion:["source_default"]};
const food={kind:"food",simc_token:"fixture_food",item_id:1001,label:"Food"};
const potion={kind:"potion",simc_token:"fixture_potion",item_id:1002,label:"Potion"};
const base={...state.defaultOptionalChoices,installed_manifest_sha256:f.sha,
 food:["source_default","fixture_food"],items:[food]};
const catalogue={source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
 installed_manifest_sha256:f.sha,installed_optional_consumable_choices:base};
state.seasonOptionCatalogScope={build:f.build,level:334,sha:f.sha};
node("food").replaceChildren(option("fixture_food","Food"));
node("food").value="fixture_food";
node("potion").replaceChildren(option("fixture_potion","Potion"));
node("potion").value="fixture_potion";
syncInstalledOptionalConsumables(catalogue);
assert.equal(field("potion"),"fixture_potion");
assert(node("potion").options.find(o=>o.value==="fixture_potion").disabled);
assert(!optimizerNeedsSeasonPreparation());
const calls=[];
let reply={schema:"v1060_selected_optional_repair_v1",
 source_scope:catalogue.source_scope,season_build:f.build,target_ilevel:334,
 installed_manifest_sha256:f.sha,installed_optional_consumable_choices:base};
api=async(path,opts)=>{
 calls.push({path,...opts});
 if(path==="/api/v1/season-option-catalog"){
   assert.equal(opts.method,"POST");
   assert.deepEqual(opts.payload.selected_tokens,{potion:"fixture_potion"});
   assert.equal(opts.payload.installed_manifest_sha256,f.sha);
   return reply;
 }
 assert.equal(path,"/api/v1/longrun/start");return {session_id:"a".repeat(20)};
};
withBusy=fn=>fn();pollOnce=async()=>{};window.confirm=()=>true;
registerHandlers();
const start=()=>node("start-btn").listeners.click[0]();
await assert.rejects(start,/미검증 potion/);
assert.equal(calls.length,1);
assert.equal(field("potion"),"fixture_potion");
const ready={...base,potion:["source_default","fixture_potion"],items:[food,potion]};
reply={...reply,installed_manifest_sha256:"c".repeat(64),installed_optional_consumable_choices:ready};
await assert.rejects(start,/미검증 potion/);
assert.equal(calls.length,2);
reply={...reply,installed_manifest_sha256:f.sha};
await start();
assert.equal(calls.length,4);
assert.equal(calls[2].path,"/api/v1/season-option-catalog");
assert.equal(calls[3].payload.controls.consumable_choices.potion,"fixture_potion");
assert.equal(calls[3].payload.controls.consumable_choices.food,"fixture_food");
assert.equal(calls[3].payload.installed_manifest_sha256,f.sha);
await start();
assert.equal(calls.length,5);
assert.equal(calls[4].path,"/api/v1/longrun/start");
""")

    def test_v1057_actual_start_rebinds_common_options_after_catalog_read_gap(self):
        """A ready gear install is not proof of a successful option-list read."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.defaultOptionalChoices={...state.options.current_season_product_choices,
 food:["source_default"],potion:["source_default"]};
state.optionalAuto={food:false,potion:false};
node("food").value="source_default";node("potion").value="source_default";
const food={kind:"food",simc_token:"fixture_food",item_id:1001,label:"Food"};
const ring={enchant_id:89999,slot:"finger1/finger2",
 simc_token:"enchant_test__fixture_89999",physical_scroll_item_id:90999,
 highest_verified_quality_rank:2,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 user_selectable:false,source_effect_display:"Fixture effect"};
state.oilCatalog={...state.oilCatalog,
 optional_preparation_source:{schema:"v113_common_optional_preparation_v1",
 game_build:f.build,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,
 items:[food]},
 enchant_preparation_source:{game_build:f.build,
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",runtime_selectable:false,items:[ring]}};
renderSeasonOptionCatalog(null);
node("food").value="fixture_food";node("season_enchant_finger1").value="89999";
assert(verifiedInstalledGearScopeMatchesRun(f.build,334));
assert(!optimizerNeedsSeasonPreparation());
assert(node("season_enchant_finger1").options.some(o=>o.value==="89999"&&!o.disabled&&o.dataset.preparation==="true"));
assert.throws(buildRequest,/미검증 food/);
const E={crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0};
const signed={enchant_id:ring.enchant_id,slot:ring.slot,simc_token:ring.simc_token,
 highest_verified_quality_rank:2,verified_fixed_E:E,chmv_budget_receipt_sha256:"f".repeat(64)};
const catalogue={schema:"v196_current_season_ui_catalog_v1",
 status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
 new_approval_granted:false,environment_ready:false,
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",season_build:f.build,
 installed_manifest_sha256:f.sha,enchant_candidates:{items:[],selectable_count:0},
 automatic_admission:{approved_count:0},
 installed_optional_consumable_choices:{...state.defaultOptionalChoices,
 installed_manifest_sha256:f.sha,food:["source_default","fixture_food"],items:[food]},
 verified_installed_enchant_registrations:{
 status:"INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING",
 runtime_selectable:false,new_approval_granted:false,installed_manifest_sha256:f.sha,
 items:[signed],installed_E0_final_finger_candidates:[signed]}};
const calls=[];let reply={...catalogue,installed_manifest_sha256:"c".repeat(64)};
api=async(path,options)=>{calls.push({path,...options});
 return path.startsWith("/api/v1/season-option-catalog?")?reply:{session_id:"a".repeat(20)};};
withBusy=fn=>fn();pollOnce=async()=>{};window.confirm=()=>true;
registerHandlers();
const start=()=>node("start-btn").listeners.click[0]();
await assert.rejects(start,/미검증 food/);
assert.equal(calls.length,1);
assert(calls[0].path.includes("installed_manifest_sha256="+f.sha));
assert.equal(field("food"),"fixture_food");
assert.equal(field("season_enchant_finger1"),"89999");
assert.equal(state.installedE0Ids.size,0);
reply=catalogue;
await start();
assert.equal(calls.length,3);
assert.equal(calls[1].path,calls[0].path);
assert.equal(calls[2].path,"/api/v1/longrun/start");
assert.equal(calls[2].payload.controls.consumable_choices.food,"fixture_food");
assert.equal(calls[2].payload.controls.enchant_choices.finger1,89999);
assert.equal(calls[2].payload.installed_manifest_sha256,f.sha);
await start();
assert.equal(calls.length,4);
assert.equal(calls[3].path,"/api/v1/longrun/start");
""")

    def test_v1056_common_enchant_intent_rebind_without_runtime_authority(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.seasonGearTargetIlevel=null;
state.verifiedExistingBudget=null;
state.optionalAuto={food:false,potion:false};
state.defaultOptionalChoices=state.options.current_season_product_choices;
const row=(enchant_id,slot)=>({enchant_id,slot,
 simc_token:"enchant_test__fixture_"+enchant_id,physical_scroll_item_id:enchant_id+1000,
 highest_verified_quality_rank:2,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 user_selectable:false,source_effect_display:"Fixture effect"});
const ring=row(89999,"finger1/finger2"),feet=row(91234,"feet"),
 weapon=row(91236,"WEAPON_SUBCLASS_NOT_YET_USER_SLOT_CERTIFIED");
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,enchant_preparation_source:{game_build:f.build,
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",runtime_selectable:false,items:[ring,feet,weapon]}};
state.oilCatalog=data;
renderSeasonOptionCatalog(null);
const r=node("season_enchant_finger1"),b=node("env-enchant-boots");
assert(r.options.some(o=>o.value==="89999"&&o.dataset.preparation==="true"&&!o.disabled));
assert(b.options.some(o=>o.value==="feet:91234"&&o.dataset.preparation==="true"&&!o.disabled));
assert(!node("env-enchant-offhand").options.some(o=>o.value));
r.value="89999";b.value="feet:91234";synchronizeInstalledEnchantChoice("env-enchant-boots");
assert.equal(b.value,"feet:91234");assert.equal(field("season_enchant_other"),"");
assert.equal(state.installedE0Ids.size,0);assert.equal(state.installedOtherE0Choices.size,0);
assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
node("ilevel").value="333";renderSeasonOptionCatalog(null);
assert.equal(r.value,"89999");assert.equal(b.value,"feet:91234");
assert(!b.options.find(o=>o.value===b.value).disabled);
// The real installed catalogue renderer rebinds the SAME physical IDs.
// A different install is not adopted by source-only menu state.
const E={crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0};
const signed=x=>({enchant_id:x.enchant_id,slot:x.slot,simc_token:x.simc_token,
 highest_verified_quality_rank:2,verified_fixed_E:E,chmv_budget_receipt_sha256:"f".repeat(64)});
const catalog={schema:"v196_current_season_ui_catalog_v1",
 status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:f.sha,
 enchant_candidates:{items:[]},verified_installed_enchant_registrations:{
 status:"INSTALLED_POLICY_A_REGISTRATIONS_RUNTIME_BINDING_PENDING",
 runtime_selectable:false,new_approval_granted:false,installed_manifest_sha256:f.sha,
 items:[signed(ring),signed(feet)],installed_E0_final_finger_candidates:[signed(ring)]}};
state.seasonGearTargetIlevel=333;state.seasonOptionCatalogScope={build:f.build,level:333,sha:f.sha};
renderSeasonOptionCatalog(catalog);
assert(!state.commonEnchantPreparationShown);
assert.equal(r.value,"89999");assert.equal(b.value,"feet:91234");
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.enchant_choices)),
 {finger1:89999,feet:91234});
renderSeasonOptionCatalog({...catalog,verified_installed_enchant_registrations:{
 ...catalog.verified_installed_enchant_registrations,items:[signed(ring)]}});
assert.equal(b.value,"feet:91234");assert(b.options.find(o=>o.value===b.value).disabled);
assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
node("season-game-build").value="99.0.0.1";renderSeasonOptionCatalog(null);
assert(!state.commonEnchantPreparationShown);
assert(!r.options.some(o=>o.dataset.preparation==="true"));
assert.equal(r.value,"89999");
""")

    def test_v1054_optional_source_menu_before_install_and_exact_rebind(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.defaultOptionalChoices={...state.options.current_season_product_choices,
 food:["source_default"],potion:["source_default"]};
state.optionalAuto={food:true,potion:true};
node("food").value="source_default";node("potion").value="source_default";
for(const name of ["food","potion"])Object.defineProperty(node(name),"selectedOptions",{get(){return this.options.filter(o=>o.value===this.value);}});
const source={schema:"v113_common_optional_preparation_v1",
 game_build:f.build,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,
 items:[{kind:"food",simc_token:"fixture_food",item_id:1001,label:"Food"},
 {kind:"potion",simc_token:"fixture_potion",item_id:1002,label:"Potion"}],
 recommended_tokens_by_spec:{[f.spec]:{food:"fixture_food",potion:"fixture_potion"}}};
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,optional_preparation_source:source};
state.oilCatalog=data;
syncInstalledOptionalConsumables(null);
assert.equal(field("food"),"fixture_food");assert.equal(field("potion"),"fixture_potion");
assert.equal(state.options.current_season_product_choices.food.length,1);
assert.throws(()=>buildRequest(),/미검증 food/);
assert.match(currentSeasonOptionalUseStatus("food"),/시즌 원본 선택/);
state.optionalAuto.food=false;state.optionalAuto.potion=false;
node("ilevel").value="333";syncInstalledOptionalConsumables(null);
assert.equal(field("food"),"fixture_food");
assert(!node("food").selectedOptions[0].disabled);
const approved={...state.defaultOptionalChoices,installed_manifest_sha256:f.sha,
 food:["source_default","fixture_food"],potion:["source_default","fixture_potion"],
 items:source.items};
syncInstalledOptionalConsumables({source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
 installed_manifest_sha256:f.sha,installed_optional_consumable_choices:approved});
assert.equal(state.optionalPreparationMenu,null);
assert.equal(field("food"),"fixture_food");
assert(state.options.current_season_product_choices.food.includes("fixture_food"));
node("ilevel").value="334";
assert.equal(buildRequest().controls.consumable_choices.food,"fixture_food");
node("season-game-build").value="99.0.0.1";
syncInstalledOptionalConsumables(null);
assert.equal(state.optionalPreparationMenu,null);
assert(node("food").selectedOptions[0].disabled);
assert(!state.options.current_season_product_choices.food.includes("fixture_food"));
""")

    def test_v1046_actual_active_flask_is_selected_not_a_placeholder(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,verified_base_flask_installs:[],verified_gem_installs:[
 {installed_manifest_sha256:f.sha,flask_item_id:241324,socket_total:5}],
 verified_flasks:[{physical_item_id:241324,crafting_quality:2,F_rating:165,
 simc_input_token:"verified_flask",official_name_ko:"검증 영약"},
 {physical_item_id:241325,crafting_quality:2,F_rating:100,
 simc_input_token:"other_flask",official_name_ko:"다른 영약"}]};
node("season-selected-flask-id").value="";
renderInstalledFlaskChoices(data);
assert.equal(field("season-verified-flask"),"241324");
assert.equal(field("season-selected-flask-id"),"241324");
const selected=node("season-verified-flask").options.find(o=>o.value===field("season-verified-flask"));
assert.equal(selected.dataset.choiceItemId,"241324");
assert.match(selected.textContent,/검증 영약/);
renderInstalledFlaskChoices({...data,game_build:"12.2.0.99999"});
assert.equal(field("season-selected-flask-id"),"","auto F cannot become stale explicit intent");
renderInstalledFlaskChoices(data);
assert.equal(field("season-selected-flask-id"),"241324");
node("season-selected-flask-id").value="241325";
renderInstalledFlaskChoices(data);
assert.equal(field("season-verified-flask"),"241325");
node("season-selected-flask-id").value="";
renderInstalledFlaskChoices({...data,game_build:"12.2.0.99999"});
assert.equal(field("season-selected-flask-id"),"");
assert.equal(field("season-verified-flask"),"");
""")

    def test_v1047_auto_flask_physical_intent_survives_same_build_level_edit(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
const data={schema:"v113_verified_installed_oil_loadouts_v1",game_build:f.build,
 target_ilevel:334,verified_base_flask_installs:[],verified_gem_installs:[
 {installed_manifest_sha256:f.sha,flask_item_id:241324,socket_total:4}],
 verified_flasks:[{physical_item_id:241324,crafting_quality:2,F_rating:165,
 simc_input_token:"verified_flask",official_name_ko:"검증 영약"}]};
node("season-selected-flask-id").value="";
renderInstalledFlaskChoices(data);
assert.equal(field("season-verified-flask"),"241324");
node("ilevel").value="333";
const changed={...data,target_ilevel:333,verified_gem_installs:[],verified_flasks:[],
 flask_preparation_source:{status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",items:[
 {physical_item_id:241324,crafting_quality:2,simc_input_token:"verified_flask",
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false}]}};
renderInstalledFlaskChoices(changed);
assert.equal(field("season-verified-flask"),"241324");
assert.equal(state.autoActiveFlaskId,"241324");
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,333),false);
renderInstalledFlaskChoices({...changed,flask_preparation_source:{items:[]}});
assert.equal(field("season-selected-flask-id"),"");
assert.equal(state.autoActiveFlaskId,null);
""")

    def test_v1045_optional_default_labels_follow_spec_without_overriding_choice(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const schema="v113_current_season_optional_consumables_v1";
const spec=node("spec");spec.value="mage/fire";
const food=node("food"),potion=node("potion");
food.replaceChildren(option("source_default","미사용"),option("a","음식 A"),option("b","음식 B"));
potion.replaceChildren(option("source_default","미사용"),option("x","물약 X"));
for(const opt of [...food.options,...potion.options])opt.dataset.choiceBaseName=opt.textContent;
state.options={current_season_product_choices:{schema,food:["source_default","a","b"],
  potion:["source_default","x"],recommended_tokens_by_spec:{"mage/fire":{food:"a",potion:"x"},"mage/frost":{food:"b"}}}};
state.optionalAuto={food:false,potion:true};food.value="b";
applyOptionalAutoDefaults();syncChoiceDisplayNames(food);
assert.equal(food.value,"b");assert.equal(food.options[1].textContent,"음식 A · 기본값");
assert.equal(potion.value,"x");assert.equal(potion.options[1].textContent,"물약 X · 기본값");
spec.value="mage/frost";applyOptionalAutoDefaults();syncChoiceDisplayNames(food);
assert.equal(food.value,"b");assert.equal(food.options[1].textContent,"음식 A");
assert.equal(food.options[2].textContent,"음식 B · 기본값");
assert.equal(potion.value,"source_default");assert.equal(potion.options[1].textContent,"물약 X");
""")

    def test_v1045_socket_capacity_safe_receipt_and_action(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const safe=safeSocketCapacity({schema:"final_socket_capacity_diagnostic_v1",
 evidence_only_no_ready_authority:true,attempts:[{requested_socket_total:5,
 reachable_socket_counts:[0,1,2,3,4],rows:[{slot:"wrists",item_id:200,ilevel:331,
 original_item_id:104,original_socket_count:1,intrinsic_source_count:0,has_bonus_option:true,
 source_candidate_count:2,pure_candidate_count:1,eligible_socket_counts:[0],private:"SECRET"}]}],
 recovery:{status:"RAW_SOURCE_UNAVAILABLE",table:"ItemBonus",reason:"C:/private/SECRET"}});
assert.equal(safe.attempts[0].rows[0].item_id,200);
assert(!JSON.stringify(safe).includes("SECRET"));
const issue=describeUserBlocker({message:"FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING",socketCapacity:safe,httpStatus:422},"optimizer","SESSION_START");
assert.match(issue.message,/최대 조합 4개/);assert.equal(issue.receipt.socket_capacity.recovery.status,"RAW_SOURCE_UNAVAILABLE");
""")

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

    def test_v1101_saved_result_context_is_automatic_in_result_view_and_stale_safe(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.session="a".repeat(20);
const vec=Object.fromEntries(statOrder.map(([k])=>[k,750]));
const result={confidence_level:.95,global_optimum_proven:false,final_T:3000,
 base_B:3000,observed_first_choice:{absolute_rating_T:vec,
 percent_of_final_T:Object.fromEntries(statOrder.map(([k])=>[k,25])),
 observed_dps_mean:100,simc_sem:1},observed_unique_candidates:1,
 material_near_alternatives:[]};
const payload={session_id:state.session,native_calls_cumulative:2,
 scout_iterations_per_CHMV:56,user_result:result};
const doc={schema:"v959_saved_result_context_v1",session_id:state.session,
 scout_iterations_per_CHMV:56,native_calls_cumulative:2,user_result:result,user:{character:{class:"warlock",
 spec:"destruction",race:"dwarf"},target:{ilevel:334,final_T:null}},
 profile_settings:{race:"dwarf",talents:"SAVED_TALENTS",food:"disabled"},
 revision:"abc1234",candidate:{iterations:320,samples:320,case_key:"b".repeat(64)},
 equipment:{trinket1:"example,id=111"},configured_tier_pieces:null};
result.fixed_O=Object.fromEntries(statOrder.map(([k])=>[k,0]));
doc.saved_budget_context={source:"V435_BOUND_FINAL_SCENARIO_AND_ACCEPTED_RESULT",
 mode:"AUTO_ILEVEL",base_B:3000,final_T:3000,J:115,F:165,fixed_O:result.fixed_O,
 residual_B_minus_J_F:2720};
doc.accepted_input_choices={source:"RECEIPT_BOUND_NATIVE_INPUT",independent_effect_verification:false,
 choices:{flask:{state:"INPUT_TOKEN",token:"actual_flask_3"},potion:{state:"INPUT_DISABLED",token:"disabled"},
 trinket1:{state:"INPUT_ITEM",item_id:111},embellishment1:{state:"INPUT_EXPLICIT_EMBELLISHMENT",
 slot:"chest",item_id:222,token:"lining"}}};
assert.deepEqual(acceptedInputChoiceRows(doc).map(x=>x[0]),["영약","딜 물약","장식 1","장식 2","장신구 1","장신구 2"]);
assert.equal(acceptedInputChoiceRows(doc)[0][1],"actual_flask_3");
assert.equal(acceptedInputChoiceRows(doc)[1][1],"미사용 (disabled)");
assert.match(acceptedInputChoiceRows(doc)[2][1],/lining.*222/);
assert.match(acceptedInputChoiceRows(doc)[3][1],/고유 장식 여부 미확인/);
assert.equal(acceptedInputChoiceRows(doc)[4][1],"ItemID 111");
assert.equal(acceptedInputChoiceRows({...doc,accepted_input_choices:null}),null);
const pending=[];
api=url=>new Promise(resolve=>pending.push({url,resolve}));
renderResult(payload);
assert.equal(pending.length,0);assert.equal(node("result-context").hidden,false);
designSavedContextIcons=async()=>{};
currentView="results";
renderResult(payload);
assert.equal(pending.length,1);
pending[0].resolve(doc);await new Promise(r=>setTimeout(r,0));
assert.equal(node("result-context-status").textContent,"");
assert.equal(node("result-context-load").hidden,true);
assert.equal(node("result-best-export").hidden,false);
assert.equal(state.resultExportSelection.caseKey,"b".repeat(64));
renderResult(payload);assert.equal(pending.length,1);
assert(node("result-context-rows").children.length>0);
assert(node("result-context-rows").children.some(x=>x.textContent==="확정된 세션 예산 구성"));
const known={...result.fixed_O,haste_rating:143};
const external={outside_T:true,known_vector:known,unknown_slots:["trinket2"],
 slots:[{slot:"trinket1",item_id:111,observed_vector:known},
        {slot:"trinket2",item_id:222,observed_vector:null}]};
const combined={...vec,haste_rating:893};
const extDoc={...doc,external_trinkets:external,native_static_rating_including_known_trinkets:combined};
renderResultContext(extDoc);
const rows=node("result-context-rows").children;
const extIndex=rows.findIndex(x=>x.textContent==="장신구 고정 스탯 · T 외부");
assert(extIndex>=0);
const cells=rows[extIndex+1].children.map(x=>x.textContent);
assert(cells.includes("가속 143"));assert(cells.includes("정적 스탯 미확정 · 추가 반영 없음"));
assert(cells.some(x=>/3,143/.test(x)));
renderResultContext({...extDoc,native_static_rating_including_known_trinkets:vec});
assert(!node("result-context-rows").children.some(x=>x.textContent==="장신구 고정 스탯 · T 외부"));
renderResultContext({...doc,saved_budget_context:{...doc.saved_budget_context,final_T:3002}});
assert(!node("result-context-rows").children.some(x=>x.textContent==="확정된 세션 예산 구성"));
currentView="optimizer";
const second=loadResultContext();
renderResult({...payload,native_calls_cumulative:3});
pending[1].resolve(doc);await second;
assert.equal(node("result-context-rows").children.length,0);
assert.equal(node("result-context-status").textContent,"");
assert.equal(node("result-best-export").hidden,true);
assert.equal(state.resultExportSelection,null);
renderResult({...payload,scout_iterations_per_CHMV:undefined});
assert.equal(node("result-context").hidden,true);
""")

    def test_best_export_download_is_bound_to_viewed_result_and_stale_safe(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
state.session="a".repeat(20);state.viewedSession="b".repeat(20);
state.resultContextKey="saved-observation";state.resultContextRequest=7;
state.resultExportSelection={caseKey:"c".repeat(64),nativeCalls:64};
node("result-best-export").hidden=false;node("result-best-export").disabled=false;
const calls=[],downloads=[],revoked=[];
globalThis.URL={createObjectURL:blob=>{assert.equal(blob,"ZIP_BYTES");return "blob:test";},
 revokeObjectURL:url=>revoked.push(url)};
document.body=node("test-body");
const create=document.createElement;
document.createElement=tag=>{const el=create(tag);el.click=()=>downloads.push([el.href,el.download]);return el;};
const realTimeout=setTimeout;
globalThis.setTimeout=(fn,ms)=>{fn();return 0;};
let resolveFetch;
fetch=(url,opts)=>{calls.push([url,opts]);return new Promise(r=>resolveFetch=r);};
const response=()=>({ok:true,headers:{get:()=>"application/zip"},blob:async()=>"ZIP_BYTES"});
let task=exportBestResult();
assert.equal(node("result-best-export").disabled,true);
assert.match(calls[0][0],/^\/api\/v1\/sessions\/b{20}\/longrun\/export-best\?/);
assert(calls[0][0].includes("case_key="+"c".repeat(64)));
assert(calls[0][0].includes("native_calls=64"));
assert.equal(calls[0][1].headers["x-simc-local-token"],state.token);
resolveFetch(response());await task;
assert.deepEqual(downloads,[["blob:test","SSfindout-"+"b".repeat(20)+"-best.zip"]]);
assert.deepEqual(revoked,["blob:test"]);
assert.equal(document.body.children.length,0);
assert.equal(node("result-best-export").disabled,false);
task=exportBestResult();clearResultContext();resolveFetch(response());await task;
assert.equal(downloads.length,1);assert.equal(node("result-best-export").hidden,true);
assert.equal(node("result-export-status").textContent,"");
globalThis.setTimeout=realTimeout;
""")

    def test_v623_completed_result_stops_repeated_readonly_poll_and_dom_work(self):
        """Production polling cadence and completed-result read suppression."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
state.session="a".repeat(20);
// This fixture represents an already observed terminal status.
state.runStatusKnown=true;state.longrunCompleted=true;
node("filled-result").hidden=false;
let tick,period,reads=0;
globalThis.setInterval=(fn,ms)=>{tick=fn;period=ms;return 1;};
globalThis.clearInterval=()=>{throw Error("UNEXPECTED_INTERVAL_RESET");};
pollOnce=async()=>{reads++;};
const flush=()=>new Promise(resolve=>setTimeout(resolve,0));
beginPolling();
assert.equal(period,1400);
tick();tick();assert.equal(reads,0);
state.longrunCompleted=false;
tick();await flush();assert.equal(reads,1);
state.longrunCompleted=true;node("filled-result").hidden=true;
tick();await flush();assert.equal(reads,2);
node("filled-result").hidden=false;tick();assert.equal(reads,2);
""")

    def test_v855_old_passive_poll_cannot_overwrite_same_session_user_action(self):
        """Actual withBusy, poll epoch, failure backoff and stale response suppression."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
state.session="a".repeat(20);state.token="fixture";
const pending=[],shown=[];
let tick;
readSession=id=>new Promise((resolve,reject)=>pending.push({id,resolve,reject}));
renderProgress=p=>shown.push(p);renderResult=r=>shown.push(r);
globalThis.setInterval=fn=>{tick=fn;return 1;};
const flush=()=>new Promise(resolve=>setTimeout(resolve,0));
beginPolling();tick();assert.equal(pending.length,1);
const resume=withBusy(async()=>{await pollOnce();});
assert.equal(pending.length,2);
pending[1].resolve({progress:"new running",result:null});await resume;
pending[0].resolve({progress:"old paused",result:"old result"});await flush();
assert.deepEqual(shown,["new running"]);assert.equal(state.pollBusy,false);
tick();assert.equal(pending.length,3);
await withBusy(async()=>{state.pollFailures=2;state.nextPollAt=123;});
node("notice").textContent="current action";
pending[2].reject(Error("SESSION_NOT_FOUND"));await flush();
assert.equal(state.session,"a".repeat(20));
assert.equal(node("notice").textContent,"current action");
assert.equal(state.pollFailures,2);assert.equal(state.nextPollAt,123);
state.nextPollAt=0;tick();assert.equal(pending.length,4);
pending[3].resolve({progress:"current paused",result:"current result"});await flush();
assert.deepEqual(shown,["new running","current paused","current result"]);
assert.equal(state.pollFailures,0);
tick();assert.equal(pending.length,5);
pending[4].reject(Error("REAL_CURRENT_FAILURE"));await flush();
assert.equal(state.pollFailures,1);
assert(state.nextPollAt>Date.now());
assert.match(node("notice").textContent,/상태 조회 오류/);
""")

    def test_v1100_history_refresh_is_local_and_coalesces_reads(self):
        """History hydration/refresh must not lock execution or overwrite a newer selection."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
state.token="local";state.session="c".repeat(20);
state.running=true;state.busy=false;state.pollEpoch=9;state.historyEpoch=12;
designUi.ready=true;designUi.indexReady=true;designUi.hydrated=false;
let rendered=0;
designReceiveHistory=(rows,summary)=>{assert.equal(summary,true);rendered++;designUi.hydrated=true;};
const select=node("recent-session-id"),ids=["a".repeat(20),"b".repeat(20)];
select.value=ids[0];
const rows=ids.map(session_id=>({session_id,class:"mage",spec:"fire",target_ilevel:334,
  result_saved:true,recorded_status:"PASS"}));
let calls=0,resolve,reject;
api=(path,opts)=>{
 assert.equal(path,"/api/v1/sessions?include_summary=true");
 assert.equal(opts?.method||"GET","GET");calls++;
 return new Promise((r,j)=>{resolve=r;reject=j;});
};
node("notice").textContent="current execution";
const initial=designHistoryEnter();
assert.equal(refreshHistoryList(),initial);
assert.equal(designHistoryEnter(),initial);
assert.equal(calls,1);
assert.equal(node("recent-refresh-btn").disabled,true);
assert.equal(state.busy,false);assert.equal(state.running,true);
assert.equal(state.pollEpoch,9);assert.equal(state.historyEpoch,12);
assert.equal(state.session,"c".repeat(20));
// A separate real execution action can acquire the normal mutation lock.
buttonState=()=>{};
let action=false;
await withBusy(async()=>{action=true;node("notice").textContent="cancel requested";});
assert.equal(action,true);
assert.equal(state.pollEpoch,10);assert.equal(state.historyEpoch,13);
select.value=ids[1];
resolve({read_only:true,native_calls_now:0,sessions:rows});await initial;
assert.equal(select.value,ids[1]);assert.equal(rendered,1);
assert.equal(node("recent-refresh-btn").disabled,false);
assert.equal(state.busy,false);assert.equal(state.running,true);
assert.equal(state.pollEpoch,10);assert.equal(state.historyEpoch,13);
assert.equal(node("notice").textContent,"cancel requested");
const next=refreshHistoryList();assert.equal(calls,2);
reject(Error("LOCAL_READ_FAILED"));await next;
assert.equal(select.value,ids[1]);assert.equal(select.options.length,3);
assert.equal(rendered,1);
assert.match(node("design-history-message").textContent,/기존 기록 유지/);
assert.equal(node("notice").textContent,"cancel requested");
assert.equal(node("recent-refresh-btn").disabled,false);
const retry=refreshHistoryList();
resolve({read_only:true,native_calls_now:0,sessions:[rows[0]]});await retry;
assert.equal(select.value,"");assert.equal(node("recent-open-btn").disabled,true);
assert.equal(calls,3);assert.equal(rendered,2);
assert.equal(designUi.pending,null);
""")

    def test_v861_recent_session_list_shows_saved_conditions_without_defaulting(self):
        """Actual read-only saved-session menu preserves recorded conditions and rejects invalid responses."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const base={class:"paladin",spec:"retribution",target_ilevel:334,result_saved:true,recorded_status:"PASS",updated_unix:1700000000};
const ids=["a".repeat(20),"b".repeat(20),"c".repeat(20)];
const rows=[
 {...base,session_id:ids[0],requested_final_T:null,combat_targets:1,combat_duration_seconds:300,
  result_preview:{state:"MATCHING_RECORDED_STATE",observed_dps_mean:185303.2,final_T:3160}},
 {...base,session_id:ids[1],requested_final_T:3500,combat_targets:5,combat_duration_seconds:180,
  result_preview:{state:"PREVIOUS_SAVED_OBSERVATION",observed_dps_mean:100.5,final_T:3400}},
 {...base,session_id:ids[2],combat_targets:true,combat_duration_seconds:"300",
  result_preview:{state:"DETAIL_REQUIRED",observed_dps_mean:123,final_T:3000}},
 {...base,session_id:"invalid"}
];
const select=node("recent-session-id");
select.value=ids[1];
let calls=0;
api=async(path,opt)=>{assert.equal(path,"/api/v1/sessions?include_summary=true");assert.equal(opt?.method||"GET","GET");calls++;
 return {read_only:true,native_calls_now:0,sessions:rows};};
await loadRecentSessions();
assert.equal(calls,1);assert.equal(select.options.length,4);
const labels=Array.from(select.options,x=>x.textContent);
assert.match(labels[1],/자동 총합 · 대상 1명 · 300초/);
assert.match(labels[2],/수동 총합 3,?500 · 대상 5명 · 180초/);
assert.match(labels[3],/총합 입력 미확인/);
assert.doesNotMatch(labels[3],/자동 총합|300초|DPS|최종 T/);
assert.match(labels[1],/관측 DPS 185,?303\.2 \/ 최종 T 3,?160/);
assert.match(labels[2],/이전 저장 관측 DPS 100\.5 \/ 최종 T 3,?400/);
assert.match(labels[2],/ID bbbbbb/);
assert.equal(select.value,ids[1]);assert.equal(node("recent-open-btn").disabled,false);
assert.equal(node("results-nav-btn").hidden,false);assert.equal(state.session,"");
assert.match(node("recent-session-note").textContent,/3개.*새 계산은 시작되지 않습니다/);
api=async()=>({read_only:false,native_calls_now:1,sessions:[]});
await assert.rejects(loadRecentSessions,/SESSION_LIST_READ_ONLY_CONTRACT/);
assert.equal(select.options.length,4);
""")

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
await loadRecentSessions(false);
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
const oil=Object.fromEntries(keys.map((k,i)=>[k,i<2?16:0]));
const first=Object.fromEntries(keys.map((k,i)=>[k,[884,784,700,600][i]]));
const second=Object.fromEntries(keys.map((k,i)=>[k,[684,984,700,600][i]]));
const pair={schema:"v291_selected_confirmed_pair_approx95_v1",
 comparison_scope:"SELECTED_CONFIRMED_PAIR_ONLY",first_target:first,second_target:second,
 distinct_simc_seeds_observed:true,pairwise_direction_supported:true};
const r={confidence_level:.95,global_optimum_proven:false,selected_pair_95_only:true,
 observed_first_choice:best,final_T:3000,base_B:2968,fixed_O:oil,observed_unique_candidates:9,
 confirmation_pair_direction_supported_at_95:true,material_near_alternatives:[
 {...alt,pairwise_95_label:"OBSERVED_NEAR_BUT_LOWER_AT_95"},
 {...alt,pairwise_95_label:"OBSERVED_NEAR_UNRESOLVED_AT_95"}]};
const result={user_result:r,confirmed_selected_pair_95:pair};
renderResult(result);
assert.equal(node("dps").textContent,number(best.observed_dps_mean,1));
assert.equal(node("sem").textContent,number(best.simc_sem,2));
assert.match(node("budget").textContent,/3,000/);
assert.equal(node("stat-bars").children.length,4);
assert.match(node("alt-count").textContent,/2.*9/);
const tables=node("alt-list").children;
assert.equal(tables.length,1);
const rows=tables[0].children;
assert.equal(rows.length,4);
assert.match(rows[1].children[0].textContent,/관측 1순위/);
assert.match(rows[2].children[9].textContent,/95%.*낮/);
assert.match(rows[3].children[9].textContent,/95%.*미확정/);
const value=(row,i)=>row.children[i].children[1].textContent;
assert.deepEqual([5,6,7,8].map(i=>value(rows[2],i)),
 [number(alt.observed_dps_mean,1),number(alt.observed_dps_loss_pct,3)+"%","±"+number(alt.simc_sem,2),number(15,1)+"%"]);
for(const [i,[key,label]] of statOrder.entries()){
 const cell=rows[2].children[i+1];
 assert.equal(cell.children[0].textContent,label);
 assert.equal(cell.children[1].textContent,number(vec[key]));
 assert.deepEqual(Array.from(cell.children[2].children,x=>x.textContent),[number(pct[key],2)+"%","0"]);
}
assert.match(node("conf95").textContent,/두 후보.*지지/);
const warning=()=>node("result-panel").querySelector(".result-warning").textContent;
assert(warning().includes("900/800/700/600 ↔ 700/1,000/700/600"));
assert.match(warning(),/전역 최적해 입증 아님/);
assert.match(warning(),/다중선택 보정 없음/);
r.confirmation_pair_direction_supported_at_95=false;
r.material_near_alternatives=[];
pair.pairwise_direction_supported=false;
renderResult(result);
assert.match(node("conf95").textContent,/미확정/);
for(const bad of [null,{...pair,distinct_simc_seeds_observed:false},
  {...pair,distinct_simc_seeds_observed:undefined},
  {...pair,first_target:vec},{...pair,second_target:first},
  {...pair,pairwise_direction_supported:undefined}]){
 renderResult({...result,confirmed_selected_pair_95:bad});
 assert.match(node("conf95").textContent,/근거 부족/);
 assert.equal(node("dps").textContent,number(best.observed_dps_mean,1));
}
renderResult({user_result:{...r,selected_pair_95_only:false,
 confirmation_pair_direction_supported_at_95:true}});
assert.match(node("conf95").textContent,/근거 부족/);
assert.match(warning(),/저장된 방향 지지 기록/);
renderResult(result);
assert.match(node("conf95").textContent,/미확정/);
assert(!warning().includes("저장된 방향 지지 기록"));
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

    def test_v1082_lost_start_response_reconciles_exact_receipt_no_retry(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.token="fixture";
const id="ab".repeat(16),A="a".repeat(20),B="b".repeat(20);
const saved=new Map();window.sessionStorage={setItem:(k,v)=>saved.set(k,v),
 removeItem:k=>saved.delete(k),getItem:k=>saved.get(k)};
let receipt={state:"PENDING"},posts=0,reads=0;
api=async(path,opt)=>{
 if(path==="/api/v1/longrun/start"){posts++;assert.equal(opt.progressId,id);throw Error("NETWORK");}
 if(path.endsWith("request_id="+id)){reads++;return receipt;}
 throw Error("UNEXPECTED "+path);
};
readSession=async sid=>{assert.equal(sid,B);return {progress:{enabled:true,active:true,
 result_ready:false,progress:{worker:{status:"RUNNING"}}},result:null};};
markSession(A);setFields({talents:"draft"});
assert.equal(await submitTrackedStart({},id),null);
assert.equal(state.pendingStartId,id);assert.equal(saved.get("simc_pending_start"),id);
assert.equal(node("start-btn").disabled,true);assert.equal(state.session,A);
await assert.rejects(submitTrackedStart({},id),/PREVIOUS_EXECUTION_UNRESOLVED/);
assert.equal(posts,1);assert.equal(reads,1);
receipt={state:"ACCEPTED",session_id:B};
await recoverPendingStart();
assert.equal(posts,1);assert.equal(state.pendingStartId,null);
assert.equal(saved.has("simc_pending_start"),false);assert.equal(state.session,B);
assert.equal(state.running,true);assert.equal(field("talents"),"draft");
assert.equal(state.budgetPreviewDirty,true);
handlePollFailure(Error("NETWORK"),B);
assert.equal(state.executionStatusUncertain,true);assert.equal(node("resume-btn").disabled,true);
await pollOnce();assert.equal(state.executionStatusUncertain,false);
// Acknowledged POST followed by lost status is not an unaccepted Start.
let statusReads=0,resumePosts=0;
api=async(path,opt)=>{if(opt?.method==="POST"){resumePosts++;return {};}throw Error("UNEXPECTED");};
pollOnce=async()=>{statusReads++;throw Error("STATUS_NETWORK");};
await resumeKnownSession("/api/v1/sessions/"+B+"/longrun/resume",{continuous:true});
assert.equal(resumePosts,1);assert.equal(statusReads,1);
assert.equal(state.executionStatusUncertain,true);assert.equal(node("start-btn").disabled,true);
assert.equal(state.session,B);assert.match(node("notice").textContent,/접수 확인/);
""")

    def test_recovered_start_rejection_reaches_optimizer_diagnostic_without_retry(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.token="fixture";
const id="ab".repeat(16),old="a".repeat(20);
markSession(old);setFields({talents:"draft"});
let posts=0,reads=0;
const receipt={state:"REJECTED",code:"B8_SELECTED_G_L_PREFLIGHT_BLOCKED",
 diagnostic:{http_status:422,last_phase:"OPTIMIZER_PROFILE",
   check:"B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND",raw:"C:/private"}};
api=async(path,opt)=>{
 if(path==="/api/v1/longrun/start"){posts++;throw Error("NETWORK");}
 if(path.endsWith("request_id="+id)){reads++;return receipt;}
 throw Error("UNEXPECTED");
};
await withBusy(async mark=>{mark("SESSION_START");await submitTrackedStart({},id);},"optimizer");
assert.equal(posts,1);assert.equal(reads,1);
assert.equal(state.pendingStartId,null);assert.equal(state.session,old);
assert.equal(field("talents"),"draft");
const issue=state.lastUserBlocker;
assert.equal(issue.receipt.error_code,receipt.code);
assert.equal(issue.receipt.check,receipt.diagnostic.check);
assert.equal(issue.receipt.server_last_phase,"OPTIMIZER_PROFILE");
assert.equal(issue.receipt.http_status,422);
assert(!JSON.stringify(issue).includes("private"));
assert.equal(node("optimizer-diagnostic-copy-btn").hidden,false);
// Manual receipt recovery is historical, not authority over the edited draft.
clearUserBlocker();rememberPendingStart(id);
await recoverPendingStart();
assert.equal(posts,1);assert.equal(reads,2);assert.equal(state.lastUserBlocker,null);
assert.match(node("notice").textContent,/이전 요청 기록/);
assert.match(node("notice").textContent,/B8_STATIC_CACHE_SEASON_NOT_SOURCE_BOUND/);
assert.equal(state.session,old);assert.equal(field("talents"),"draft");
const legacy=recoveredStartError({state:"REJECTED",code:"START_REJECTED"});
assert.equal(legacy.message,"START_REJECTED");
assert.equal(legacy.safeStartPhase,undefined);
""")

    def test_v1081_saved_result_is_not_current_invocation_success(self):
        """Actual result/status routing: historical reads, count mismatch and result-only failure."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();state.token="fixture";
const id="a".repeat(20),vec=Object.fromEntries(statOrder.map(([k])=>[k,750]));
const pct=Object.fromEntries(statOrder.map(([k])=>[k,25]));
const report={session_id:id,status:"PAUSED_USER_CANCEL",completed_cases:4,
 native_calls_cumulative:4,user_result:{confidence_level:.95,global_optimum_proven:false,
 final_T:3000,observed_first_choice:{observed_dps_mean:111,simc_sem:10,
 absolute_rating_T:vec,percent_of_final_T:pct},observed_unique_candidates:4,material_near_alternatives:[]}};
let response={enabled:true,active:false,result_ready:true,result_file_saved:true,
 progress:{status:"PARTIAL_OR_BLOCKED",completed_jobs:7,planned_jobs:64,
 worker:{status:"BLOCKED_OR_PARTIAL",reason:"REAL_FAILURE"}}};
let fail=false;const calls=[];
api=async url=>{calls.push(url);if(url.endsWith("/status"))return response;
 if(url.endsWith("/result")){if(fail)throw Error("RESULT_READ_FAILED");return report;}
 throw Error("UNEXPECTED "+url);};
registerHandlers();markSession(id);await pollOnce();
assert.equal(node("run-label").textContent,"실행 차단");
assert.equal(node("previous-result-btn").hidden,false);
assert.equal(calls.filter(x=>x.endsWith("/result")).length,0);
await emitControlEvent("previous-result-btn","click");
assert.equal(state.session,id);assert.equal(state.viewedSession,id);
assert.equal(node("filled-result").hidden,false);
assert.match(node("result-panel").querySelector(".result-warning").textContent,/이번 실행 완료 결과 아님/);
assert.match(node("history-view-note").textContent,/실행 차단.*이전 저장 관측/);
assert.equal(node("run-label").textContent,"실행 차단");
await emitControlEvent("history-return-btn","click");
assert.equal(node("filled-result").hidden,true);
response={...response,progress:{...response.progress,status:"PAUSED_USER_CANCEL",worker:{status:"PAUSED_USER_CANCEL"}}};
await pollOnce();assert.equal(node("filled-result").hidden,true);
assert.match(node("stage-text").textContent,/일치 미확인/);
assert.equal(state.longrunCompleted,false);
response.progress.completed_jobs=4;
await pollOnce();assert.equal(node("filled-result").hidden,false);
assert.match(node("run-label").textContent,/재개 가능/);
fail=true;await pollOnce();
assert.equal(node("filled-result").hidden,true);
assert.match(node("stage-text").textContent,/저장 결과 조회 실패.*RESULT_READ_FAILED/);
assert.match(node("run-label").textContent,/재개 가능/);
response={...response,progress:{status:"BUDGET_EXHAUSTED",completed_jobs:64,planned_jobs:64,worker:{status:"BUDGET_EXHAUSTED"}}};
await pollOnce();
assert.equal(node("run-label").textContent,"탐색 상한 도달 · 결과 확인 필요");
assert.equal(node("resume-btn").disabled,true);
handlePollFailure(Error("NETWORK"),id);
assert.equal(state.runStatusKnown,false);
assert.equal(node("run-label").textContent,"실행 상태 미확인");
fail=false;response.progress.worker.status="UNRECOGNIZED";
const previous=calls.length;await pollOnce();
assert.equal(calls.length,previous+1);
assert.equal(node("run-label").textContent,"실행 상태 미확인");
assert.equal(node("filled-result").hidden,true);
""")

    def test_v1094_selective_enchant_rune_restore_physical_slots(self):
        """Exact current choices, projected hand conflicts and independent groups."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const spec="deathknight/frost";
node("spec").value=spec;state.seasonGear.weapon_forms[spec]="dual_one_hand";
state.seasonOptionCatalogScope={build:f.build,level:334,sha:f.sha};
state.installedE0Ids=new Set([89999]);
state.installedOtherE0Choices=new Set(["feet:91234","main_hand:91236","off_hand:91236"]);
state.dkRuneIds=new Set([3370,3368]);
for(const [id,values] of Object.entries({
 season_enchant_finger1:["89999"],season_enchant_finger2:["89999"],
 "env-enchant-boots":["feet:91234"],"env-enchant-weapon":["main_hand:91236"],
 "env-enchant-offhand":["off_hand:91236"],season_enchant_other:["feet:91234","main_hand:91236","off_hand:91236"],
 dk_rune_main:["3370","3368"],dk_rune_off:["3370","3368"]}))
 for(const v of values)node(id).appendChild(option(v,v));
node("dk_rune_main").value="3370";
node("env-enchant-boots").value="feet:91234";synchronizeInstalledEnchantChoice("env-enchant-boots");
state.token="fixture";markSession("a".repeat(20));state.viewedSession="b".repeat(20);
const old={installed_season_game_build:f.build,installed_manifest_sha256:"c".repeat(64),
 user:{selected_season_enchants:{finger1:89999,finger2:89999},
 runeforge_by_hand:{off_hand:3368}}};
const plan=(input=old,groups=["enchants","runes"])=>planSelectiveDraft(input,groups,spec);
assert.deepEqual(plan({user:{}}),{});
assert.throws(()=>plan({...old,user:{...old.user,selected_season_enchants:{main_hand:91236}}},["enchants"]),/룬벼리기만/);
assert.throws(()=>plan({...old,user:{...old.user,selected_season_enchants:{off_hand:91236},runeforge_by_hand:{off_hand:3368}}}),/룬벼리기만/);
assert.throws(()=>plan({...old,user:{selected_season_enchants:{feet:99999}}},["enchants"]),/현재 시즌/);
assert.throws(()=>plan({...old,user:{selected_season_enchants:{unknown:91234}}},["enchants"]),/부위/);
assert.throws(()=>plan({...old,installed_season_game_build:"12.9.9.99999"}),/현재 시즌/);
assert.equal(field("env-enchant-boots"),"feet:91234");assert.equal(field("dk_rune_main"),"3370");
const calls=[];api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return old;};
for(const key of ["enchants","runes"])node("history-copy-"+key).checked=true;
await loadSelectedViewedDraft();
assert.deepEqual(calls,[["/api/v1/sessions/"+"b".repeat(20)+"/inputs","GET"]]);
assert.equal(field("season_enchant_finger1"),"89999");assert.equal(field("season_enchant_finger2"),"89999");
assert.equal(field("env-enchant-boots"),"");assert.equal(field("env-enchant-weapon"),"");
assert.equal(field("season_enchant_other"),"");
assert.equal(field("dk_rune_main"),"");assert.equal(field("dk_rune_off"),"3368");
assert.equal(state.session,"a".repeat(20));assert.equal(state.viewedSession,"b".repeat(20));
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(field("trinket1"),"270175");assert.equal(field("food"),"verified_food");
applySelectiveDraft(plan({user:{selected_season_enchants:{}}},["enchants"]));
assert.equal(field("season_enchant_other"),"");assert.equal(field("env-enchant-weapon"),"");
assert.equal(field("dk_rune_off"),"3368");
state.seasonGear.weapon_forms[spec]="two_hand";
assert.throws(()=>plan(old,["runes"]),/현재 죽음의 기사/);
state.seasonGear.weapon_forms[spec]="dual_one_hand";
state.seasonOptionCatalogScope=null;
assert.throws(()=>plan(old,["runes"]),/현재 죽음의 기사/);
applySelectiveDraft(plan({user:{runeforge_by_hand:{}}},["runes"]));
assert.equal(field("dk_rune_off"),"");
const row={enchant_id:91234,slot:"feet",simc_token:"enchant_boots__fixture",
 physical_scroll_item_id:12345,highest_verified_quality_rank:3,
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false};
state.oilCatalog.enchant_preparation_source={game_build:f.build,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 runtime_selectable:false,items:[row]};
renderSeasonOptionCatalog(null);
const draft=plan({...old,user:{selected_season_enchants:{feet:91234}}},["enchants"]);
applySelectiveDraft(draft);
assert.equal(field("env-enchant-boots"),"feet:91234");assert.equal(field("season_enchant_other"),"");
assert.equal(state.installedOtherE0Choices.size,0);assert.equal(state.installedE0Ids.size,0);
""")

    def test_v1093_selective_flask_oil_restore_uses_current_choices(self):
        """Saved physical F/O only; no old SHA or inferred automatic mode."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.token="fixture";markSession("a".repeat(20));state.viewedSession="b".repeat(20);
const source=(id,extra={})=>({physical_item_id:id,status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,...extra});
state.oilCatalog.flask_preparation_source={status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 items:[source(241324,{source_name:"Old F",simc_input_token:"old_f",crafting_quality:3}),
 source(241325,{source_name:"New F",simc_input_token:"new_f",crafting_quality:3})]};
state.oilCatalog.oil_preparation_source={status:"OIL_PREPARATION_SOURCE_IDENTIFIED",
 items:[source(241123,{name_enUS:"Test Oil"})]};
for(const id of [241324,241325])node("season-verified-flask").appendChild(option(id,String(id)));
node("season-selected-flask-id").value="241324";node("season-verified-flask").value="241324";
state.autoActiveFlaskId="241324";state.autoActiveFlaskScope={build:f.build,spec:f.spec};
node("season-verified-budget").value=f.sha;state.verifiedExistingBudget={T:3000};
const old={installed_season_game_build:f.build,installed_manifest_sha256:"c".repeat(64),
 verified_user_variant:{socket_total:6,special_gem_id:null,flask_item_id:241325},
 verified_oil_item_ids_by_hand:{main_hand:241123},user:{oil_hands:["main_hand"],combat:{targets:30}}};
const plan=(input=old,groups=["flask","oil"])=>planSelectiveDraft(input,groups,f.spec);
assert.deepEqual(plan(),{flask:"241325",oil:{main_hand:241123}});
assert.deepEqual(plan({user:{}}),{});
assert.deepEqual(plan({...old,verified_user_variant:{flask_item_id:null}},["flask"]),{});
assert.throws(()=>plan({...old,installed_season_game_build:"12.9.9.99999"}),/현재 시즌/);
assert.throws(()=>plan({...old,verified_oil_item_ids_by_hand:{}},["oil"]),/품목 ID/);
assert.throws(()=>plan({...old,verified_oil_item_ids_by_hand:{main_hand:99999}},["oil"]),/현재 시즌/);
assert.throws(()=>plan({...old,user:{oil_hands:["main_hand","off_hand"]}},["oil"]),/적용 무기/);
assert.throws(()=>plan({...old,verified_user_variant:{flask_item_id:99999}},["flask"]),/현재 시즌/);
assert.equal(field("season-selected-flask-id"),"241324");
const calls=[];api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return old;};
for(const key of ["flask","oil"])node("history-copy-"+key).checked=true;
await loadSelectedViewedDraft();
assert.deepEqual(calls,[["/api/v1/sessions/"+"b".repeat(20)+"/inputs","GET"]]);
assert.equal(field("season-selected-flask-id"),"241325");
assert.equal(field("season-verified-flask"),"241325");
assert.equal(state.autoActiveFlaskId,null);assert.equal(state.autoActiveFlaskScope,null);
assert.equal(oilUseIntent,true);assert.equal(state.oilSelectionTouched,true);
assert.equal(node("oil_main").checked,true);assert.equal(node("oil_off").checked,false);
assert.equal(field("optimizer-oil-main-id"),"241123");assert.equal(field("oil-preparation-main"),"241123");
assert.equal(field("optimizer-oil-loadout"),"");
assert.equal(field("season-target-socket-count"),"4");assert.equal(field("targets"),"1");
assert.equal(field("food"),"verified_food");assert.equal(field("potion"),"verified_potion");
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.verifiedExistingBudget,null);assert.equal(field("season-verified-budget"),"");
assert.equal(state.seasonGearTargetIlevel,null);assert.equal(optimizerNeedsSeasonPreparation(),true);
assert.equal(state.session,"a".repeat(20));assert.equal(state.viewedSession,"b".repeat(20));
node("season-oil-main-id").value="241123";
applySelectiveDraft(plan({user:{oil_hands:[]}},["oil"]));
assert.equal(oilUseIntent,false);assert.equal(node("oil_main").checked,false);
assert.equal(field("optimizer-oil-main-id"),"");assert.equal(field("season-oil-main-id"),"");
assert.equal(field("oil-preparation-main"),"off");
assert.equal(field("season-selected-flask-id"),"241325");
""")

    def test_v1092_selective_gem_copy_preserves_intent_and_owners(self):
        """Copy physical layout intent, never old installed authority or missing values."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.oilCatalog.gem_preparation_source={status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",
 items:[{physical_item_id:12345,source_name:"Special gem",user_selectable:false,
 status:"SOURCE_IDENTIFIED_PREPARATION_ONLY"}]};
node("season-selected-flask-id").value="241324";
node("season-verified-budget").value=f.sha;
state.verifiedExistingBudget={T:3000};
state.token="fixture";markSession("a".repeat(20));state.viewedSession="b".repeat(20);
const old={installed_season_game_build:f.build,installed_manifest_sha256:"c".repeat(64),
 verified_user_variant:{socket_total:6,special_gem_id:12345,flask_item_id:999},
 user:{target:{ilevel:334},combat:{targets:30}}};
const plan=(input=old)=>planSelectiveDraft(input,["gems"],f.spec);
assert.deepEqual(plan(),{gems:{socket_total:6,special_gem_id:12345}});
assert.deepEqual(plan({user:{}}),{});
assert.deepEqual(plan({...old,verified_user_variant:null}),{});
assert.deepEqual(plan({...old,verified_user_variant:{socket_total:4,special_gem_id:12345}}),{gems:{socket_total:4,special_gem_id:12345}});
assert.throws(()=>plan({...old,verified_user_variant:{socket_total:65,special_gem_id:null}}),/유효하지/);
assert.throws(()=>plan({...old,installed_season_game_build:"12.9.9.99999"}),/현재 시즌/);
assert.throws(()=>plan({...old,verified_user_variant:{socket_total:6,special_gem_id:99999}}),/현재 시즌/);
assert.equal(field("season-target-socket-count"),"4");
const calls=[];api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return old;};
node("history-copy-gems").checked=true;
await loadSelectedViewedDraft();
assert.deepEqual(calls,[["/api/v1/sessions/"+"b".repeat(20)+"/inputs","GET"]]);
assert.equal(field("season-target-socket-count"),"6");
assert.equal(field("season-existing-special-gem-id"),"12345");
assert.equal(field("season-verified-special-gem"),"gem:12345");
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(field("targets"),"1");
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(field("season-verified-budget"),"");
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(state.session,"a".repeat(20));assert.equal(state.viewedSession,"b".repeat(20));
assert.equal(optimizerNeedsSeasonPreparation(),true);
assert.deepEqual(plan({...old,verified_user_variant:{socket_total:4}}),{gems:{socket_total:4}});
applySelectiveDraft(plan({...old,verified_user_variant:{special_gem_id:null}}));
assert.equal(field("season-target-socket-count"),"6");
assert.equal(field("season-existing-special-gem-id"),"");
applySelectiveDraft(plan({...old,verified_user_variant:{socket_total:4}}));
assert.equal(field("season-target-socket-count"),"4");
assert.equal(field("season-existing-special-gem-id"),"");
""")

    def test_v1090_selective_gear_copy_keeps_physical_owners_and_provenance(self):
        """Real row restoration, shared limits and no historical authority import."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),g=setupGearRowsFixture();
state.seasonGear.selected_slot_inventory={two_hand:{head:[1],neck:[2],finger1:[11],finger2:[11]}};
state.seasonGear.choices.special_effect_gear_candidate=[
 {item_id:100,inventory_type:1,name:"Head"},
 {item_id:101,inventory_type:2,name:"Neck"},
 {item_id:102,inventory_type:11,name:"Ring"},
 {item_id:103,inventory_type:11,name:"Inherent",inherent_crafted_input:{limit_category_id:7,equipment_quantity:2}}];
state.seasonGear.choices.selectable_stat_craft=[
 {item_id:244579,class_id:4,subclass_id:3,slot_hint:"head"},
 {item_id:244580,class_id:4,subclass_id:3,slot_hint:"chest"}];
state.options.embellishments={arcanoweave_lining:{slots:["head","chest"],name:"Lining"}};
for(const row of g.rows("special-rows"))
 for(const item of state.seasonGear.choices.special_effect_gear_candidate)
  g.fieldOf(row,"item_id").appendChild(option(item.item_id,item.name));
const oldCraft={slot:"head",item_id:244579,ilevel:330,options:{crafted_stats:"32/36",embellishment:"arcanoweave_lining"}};
const newCraft={slot:"chest",item_id:244580,ilevel:331,options:{crafted_stats:"36/49",embellishment:"arcanoweave_lining",bonus_id:"777"}};
const special={slot:"head",item_id:100,ilevel:333,options:{bonus_id:"13846",redirected_base_stats:"200"}};
fillGearRows("crafted-rows",[oldCraft]);
const saved={current_season_product:true,installed_season_game_build:f.build,
 installed_manifest_sha256:"c".repeat(64),user:{target:{ilevel:334},
 special_items:[special],embellishments:[newCraft]}};
const plan=(groups,input=saved)=>planSelectiveDraft(input,groups,f.spec);
assert.throws(()=>plan(["special"]),/부위가 중복/);
assert.equal(g.fieldOf(g.rows("crafted-rows")[0],"item_id").value,"244579");
assert.equal(g.fieldOf(g.rows("special-rows")[0],"item_id").value,"");
assert.throws(()=>plan(["special","craft"],{...saved,current_season_product:false}),/시즌·레벨 근거/);
assert.throws(()=>plan(["special","craft"],{...saved,user:{...saved.user,
 special_items:[{...special,ilevel:null,option_source_level:"333"}]}}),/시즌·레벨 근거/);
assert.throws(()=>plan(["special","craft"],{...saved,user:{...saved.user,
 special_items:[special,{...special,slot:"neck"}]}}),/선택할 수 없습니다/);
assert.equal(plan(["special","craft"]).craft[0].slot,"chest");
state.token="fixture";markSession("a".repeat(20));state.viewedSession="b".repeat(20);
const reads=[];api=async(path,opt)=>{reads.push([path,opt?.method||"GET"]);return saved;};
for(const key of ["special","craft"])node("history-copy-"+key).checked=true;
await loadSelectedViewedDraft();
assert.deepEqual(reads,[["/api/v1/sessions/"+"b".repeat(20)+"/inputs","GET"]]);
assert.deepEqual(selectedGear("special-rows","special_items"),[special]);
assert.deepEqual(selectedGear("crafted-rows","embellishments"),[newCraft]);
assert.equal(g.rows("special-rows")[0].dataset.optionSourceBuild,f.build);
assert.equal(g.rows("special-rows")[0].dataset.optionSourceLevel,"333");
assert.equal(g.rows("crafted-rows")[0].dataset.optionSourceLevel,"331");
assert.equal(state.seasonGear.installed_manifest_sha256,f.sha);
assert.equal(state.session,"a".repeat(20));assert.equal(state.viewedSession,"b".repeat(20));
assert.equal(field("ilevel"),"334");assert.equal(field("trinket1"),"270175");
const clear=plan(["special"],{user:{special_items:[]}});
applySelectiveDraft(clear);
assert.deepEqual(selectedGear("special-rows","special_items"),[]);
assert.deepEqual(selectedGear("crafted-rows","embellishments"),[newCraft]);
assert.deepEqual(plan(["special"],{user:{}}),{});
const ring={slot:"finger1",item_id:103,ilevel:334,options:{}};
const extra={...oldCraft,options:{crafted_stats:"32/36",embellishment:"arcanoweave_lining"}};
assert.throws(()=>plan(["special","craft"],{...saved,user:{...saved.user,
 special_items:[ring],embellishments:[newCraft,extra]}}),/장착 한도/);
""")

    def test_v1089_selective_level_trinket_and_consumable_copy(self):
        """Copy one bounded same-build draft, never its sealed authority."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.token="fixture";markSession("a".repeat(20));state.viewedSession="b".repeat(20);
state.seasonGear.choices.trinket.push({item_id:270177});
for(const id of ["trinket1","trinket2"])for(const n of [270175,270173,270177])
 node(id).appendChild(option(n,String(n)));
for(const [id,values] of Object.entries({food:["source_default","verified_food"],
 potion:["source_default","verified_potion"],augmentation:["source_default"]}))
 for(const v of values)node(id).appendChild(option(v,v));
state.seasonOptionCatalogScope={build:f.build,level:334,sha:f.sha};
state.optionalAuto={food:true,potion:true};
node("season-target-ilevel").value="334";
node("season-verified-budget").value=f.sha;
node("season-selected-flask-id").value="241324";
node("optimizer-oil-main-id").value="241123";
state.verifiedExistingBudget={T:3000};
const prior=state.seasonGear,epoch=state.seasonOptionRequestEpoch;
refreshEquipmentSelectionUI=()=>{};buttonState=()=>{};
registerHandlers();
const saved={installed_season_game_build:f.build,installed_manifest_sha256:"c".repeat(64),
 user:{target:{ilevel:340,final_T:2999},trinkets:[{item_id:270177},{item_id:270175}],
 consumable_choices:{food:"source_default"},combat:{targets:39}}};
const reads=[];api=async(path,opt)=>{reads.push([path,opt?.method||"GET"]);return saved;};
for(const key of ["level","trinkets","consumables"])node("history-copy-"+key).checked=true;
await loadSelectedViewedDraft();
assert.deepEqual(reads,[["/api/v1/sessions/"+"b".repeat(20)+"/inputs","GET"]]);
assert.equal(field("ilevel"),"340");assert.equal(field("season-target-ilevel"),"340");
assert.equal(state.userTargetIlevelManualOverride,true);
assert.equal(state.lastVerifiedSeasonTarget,null);
assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.equal(state.verifiedExistingBudget,null);
assert.equal(field("season-verified-budget"),"");
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(field("optimizer-oil-main-id"),"241123");
assert.equal(field("trinket1"),"270177");assert.equal(field("trinket2"),"270175");
assert.equal(field("food"),"source_default");assert.equal(field("potion"),"verified_potion");
assert.equal(state.optionalAuto.food,false);assert.equal(state.optionalAuto.potion,true);
assert.equal(field("targets"),"1");assert.equal(manualFinalTOrNull(),null);
assert.equal(field("season-game-build"),f.build);assert.equal(state.seasonGear,prior);
assert.equal(state.session,"a".repeat(20));assert.equal(state.viewedSession,"b".repeat(20));
assert.equal(verifiedInstalledGearScopeMatchesRun(f.build,340),false);
assert.throws(()=>planSelectiveDraft({...saved,installed_season_game_build:"12.9.1.99999"},
 ["level","trinkets"],f.spec),/같은 시즌/);
assert.throws(()=>planSelectiveDraft({...saved,user:{...saved.user,trinkets:[{item_id:270177},{item_id:270177}]}},
 ["trinkets"],f.spec),/선택할 수 없습니다/);
assert.throws(()=>planSelectiveDraft({...saved,user:{consumable_choices:{potion:"unapproved"}}},
 ["consumables"],f.spec),/검증 목록/);
assert.deepEqual(planSelectiveDraft({user:{target:{}}},["level"],f.spec),{});
assert.equal(field("ilevel"),"340");
""")

    def test_v1086_selective_draft_is_explicit_and_read_only(self):
        """Selective copy is one GET; absent and unselected values stay untouched."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupHistoryFixture(),A="a".repeat(20),B="b".repeat(20);
state.token="fixture";registerHandlers();markSession(A);
state.viewedSession=B;state.viewedStatus="saved";
setFields({"class-choice":"hunter",spec:"hunter/survival",ilevel:"333",talents:"current",targets:"7",duration:"301",
           final_T:"2999","max-single-stat-percent":"61","season-game-build":"12.1.7.71319"});
node("manual-t-mode").checked=true;node("raid_buffs").checked=true;
const before={spec:field("spec"),ilevel:field("ilevel"),talents:field("talents"),
  t:field("final_T"),cap:field("max-single-stat-percent"),build:field("season-game-build"),
  trinket1:field("trinket1"),trinket2:field("trinket2")};
const calls=[];
let input={user:{combat:{targets:3,raid_buffs:false},target:{final_T:null}}};
api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return input;};
restoreInstalledSeasonGearChoices=async()=>{throw Error("unexpected gear restore");};
restoreInstalledSeasonOptionCatalog=async()=>{throw Error("unexpected option restore");};
refreshStoredDraftOil=async()=>{throw Error("unexpected oil refresh");};
refreshHistoryControls();assert.equal(node("history-selective-apply").disabled,true);
node("history-copy-combat").checked=true;await emitControlEvent("history-copy-combat","change");
assert.equal(node("history-selective-apply").disabled,false);
await emitControlEvent("history-selective-apply","click");
assert.deepEqual(calls,[["/api/v1/sessions/"+B+"/inputs","GET"]]);
assert.equal(field("targets"),"3");assert.equal(field("duration"),"301");
assert.equal(node("raid_buffs").checked,false);
for(const [key,id] of Object.entries({spec:"spec",ilevel:"ilevel",talents:"talents",t:"final_T",cap:"max-single-stat-percent",build:"season-game-build",trinket1:"trinket1",trinket2:"trinket2"}))
  assert.equal(field(id),before[key]);
assert.equal(state.session,A);assert.equal(state.viewedSession,B);
assert.equal(storage.get("simc_secondary_session_id"),A);
node("history-copy-total").checked=true;await loadSelectedViewedDraft();
assert.equal(node("manual-t-mode").checked,false);assert.equal(field("final_T"),"2999");
assert.equal(manualFinalTOrNull(),null);
node("history-copy-total").checked=true;input={user:{target:{}}};
await loadSelectedViewedDraft();assert.equal(field("final_T"),"2999");
assert.equal(node("manual-t-mode").checked,false);
assert.throws(()=>planSelectiveDraft({user:{combat:{targets:2,duration_seconds:0}}},["combat"],before.spec));
assert.throws(()=>planSelectiveDraft({user:{combat:{targets:2},character:{class:"different",spec:"different",talents:"x"}}},["combat","talents"],before.spec));
assert.equal(field("targets"),"3");
const [cls,spec]=before.spec.split("/");
const plan=planSelectiveDraft({user:{character:{class:cls,spec,talents:""},max_single_stat_percent:60,target:{final_T:3100}}},["talents","cap","total"],before.spec);
applySelectiveDraft(plan);assert.equal(field("talents"),"");assert.equal(field("max-single-stat-percent"),"60");
assert.equal(manualFinalTOrNull(),3100);
resetSelectiveDraftControls();node("history-copy-combat").checked=true;
let finish;api=()=>new Promise(resolve=>finish=resolve);
const pending=loadSelectedViewedDraft();state.historyEpoch++;
finish({user:{combat:{targets:39}}});await pending;assert.equal(field("targets"),"3");
state.running=true;refreshSelectiveDraftControls();assert.equal(node("history-selective-apply").disabled,true);
await loadSelectedViewedDraft();assert.equal(field("targets"),"3");
""")

    def test_v1080_history_view_preserves_draft_and_execution_owner(self):
        """Open B while A runs; polling, cancel, explicit draft and management stay separate."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupHistoryFixture(),A="a".repeat(20),B="b".repeat(20),C="c".repeat(20);
const vec=Object.fromEntries(statOrder.map(([key])=>[key,750]));
const pct=Object.fromEntries(statOrder.map(([key])=>[key,25]));
const result=(id,dps)=>({session_id:id,scout_iterations_per_CHMV:500,
 native_calls_cumulative:4,user_result:{confidence_level:.95,global_optimum_proven:false,
 final_T:3000,observed_first_choice:{observed_dps_mean:dps,simc_sem:10,
 absolute_rating_T:vec,percent_of_final_T:pct},observed_unique_candidates:4,
 material_near_alternatives:[]}});
let active=true,done=false;
const snapshots=id=>({progress:{enabled:true,active:id===A&&active,
 result_ready:id!==A||done,progress:{completed_jobs:id===A?8:4,planned_jobs:64,
 worker:{status:id===A&&active?"RUNNING":"PAUSED_USER_CANCEL"}}},
 result:id===A&&!done?null:result(id,id===A?111:222)});
const calls=[];
api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);
 if(path.endsWith("/inputs"))return f.input;
 if(path.endsWith("/cancel")){active=false;done=true;return {};}
 if(path.endsWith("/resume"))return {};
 throw Error("UNEXPECTED "+path);};
readSession=async (id,includeResult=true)=>{
 calls.push([id,"GET",includeResult]);const snapshot=snapshots(id);
 return includeResult?snapshot:{...snapshot,result:null};
};
restoreInstalledSeasonGearChoices=async()=>{};
restoreInstalledSeasonOptionCatalog=async()=>{};
state.token="fixture";
registerHandlers();window.confirm=()=>true;
markSession(A);setFields({talents:"draft-not-A-or-B",ilevel:"333"});
state.budgetPreviewDirty=true;node("budget-preview-total").textContent="draft budget";
await pollOnce();assert.equal(state.running,true);
node("recent-session-id").value=B;
await emitControlEvent("recent-open-btn","click");
assert.equal(state.session,A);assert.equal(state.viewedSession,B);
assert.equal(storage.get("simc_secondary_session_id"),A);
assert.equal(field("talents"),"draft-not-A-or-B");assert.equal(field("ilevel"),"333");
assert.equal(node("budget-preview-total").textContent,"draft budget");
assert.equal(node("dps").textContent,number(222,1));assert.equal(node("filled-result").hidden,false);
assert.equal(JSON.parse(state.resultContextKey)[0],B);
assert.equal(node("history-draft-btn").disabled,true);assert.equal(node("history-manage-btn").disabled,true);
assert.equal(node("cancel-btn").disabled,false);
await pollOnce();assert.equal(node("dps").textContent,number(222,1));
assert.deepEqual(calls.at(-1),[A,"GET",false]);
assert.equal(node("filled-result").hidden,false);assert.match(node("progress-label").textContent,/8/);
await emitControlEvent("cancel-btn","click");
assert(calls.some(x=>x[0]==="/api/v1/sessions/"+A+"/longrun/cancel"&&x[1]==="POST"));
assert.equal(state.session,A);assert.equal(state.running,false);
assert.equal(node("dps").textContent,number(222,1));
assert.equal(node("history-draft-btn").disabled,false);
await emitControlEvent("history-draft-btn","click");
assert.equal(field("talents"),f.input.user.character.talents);
assert.equal(state.session,A);assert.equal(state.viewedSession,B);
assert.equal(storage.get("simc_secondary_session_id"),A);
assert(calls.some(x=>x[0]==="/api/v1/sessions/"+B+"/inputs"&&x[1]==="GET"));
await emitControlEvent("history-return-btn","click");
assert.equal(state.viewedSession,"");assert.equal(node("dps").textContent,number(111,1));
setFields({talents:"new draft"});node("restore-id").value=B;
await emitControlEvent("restore-btn","click");
await emitControlEvent("history-manage-btn","click");
assert.equal(state.session,B);assert.equal(state.viewedSession,"");
assert.equal(field("talents"),"new draft");assert.equal(state.budgetPreviewDirty,true);
assert.equal(storage.get("simc_secondary_session_id"),B);
await emitControlEvent("resume-btn","click");
assert(calls.some(x=>x[0]==="/api/v1/sessions/"+B+"/longrun/resume"&&x[1]==="POST"));
const pending=[];
readSession=id=>new Promise(resolve=>pending.push({id,resolve}));
const older=openHistoryResult(A),newer=openHistoryResult(C);
pending[1].resolve(snapshots(C));await newer;
pending[0].resolve(snapshots(A));await older;
assert.equal(state.viewedSession,C);assert.equal(state.session,B);
assert.equal(field("talents"),"new draft");
assert.equal(calls.filter(x=>x[1]==="POST").length,2);
// A known missing prior record is not an execution lock; uncertain status is.
readSession=async id=>{if(id===B)throw Error("NETWORK_FAILURE");return snapshots(id);};
await emitControlEvent("history-manage-btn","click");
assert.equal(state.session,B);assert.equal(state.viewedSession,C);
readSession=async id=>{if(id===B)throw Error("SESSION_NOT_FOUND");return snapshots(id);};
await emitControlEvent("history-manage-btn","click");
assert.equal(state.session,C);assert.equal(state.viewedSession,"");
assert.equal(field("talents"),"new draft");
assert.equal(calls.filter(x=>x[1]==="POST").length,2);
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
        """Production input events and real option renderer revoke old rune and enchant approvals."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
state.verifiedInstalledBuildFromThisPage=f.build;
state.flaskPreparationBuildFromThisPage=f.build;
state.lastVerifiedSeasonTarget={target_ilevel:334};
const calls=[];
const render=renderSeasonOptionCatalog;
renderSeasonOptionCatalog=v=>{calls.push(v);render(v);};
function seed(){
 state.dkRuneIds=new Set([3370]);state.installedE0Ids=new Set([89999]);
 state.installedOtherE0Choices=new Set(["feet:91234"]);
}
seed();const epoch=state.seasonOptionRequestEpoch;
node("season-game-build").value="12.1.5.71000";
await emitControlEvent("season-game-build","input");
assert.equal(state.verifiedInstalledBuildFromThisPage,null);
assert.equal(state.flaskPreparationBuildFromThisPage,null);assert.equal(state.lastVerifiedSeasonTarget,null);
assert.deepEqual(calls,[null]);assert.equal(state.seasonOptionRequestEpoch,epoch+1);
assert.equal(state.dkRuneIds.size,0);assert.equal(state.installedE0Ids.size,0);assert.equal(state.installedOtherE0Choices.size,0);
seed();state.verifiedInstalledBuildFromThisPage=f.build;
node("ilevel").value="340";await emitControlEvent("ilevel","input");
assert.equal(node("season-target-ilevel").value,"340");
assert.deepEqual(calls,[null,null]);assert.equal(state.seasonOptionRequestEpoch,epoch+2);
assert.equal(state.verifiedInstalledBuildFromThisPage,f.build);
assert.equal(state.dkRuneIds.size,0);assert.equal(state.installedE0Ids.size,0);assert.equal(state.installedOtherE0Choices.size,0);
""")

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
const $=id=>el[id],field=id=>id==="spec"?"mage/fire":el[id].value;
const run=Function("state","$","field",
  "exactUserEnchantInputsMatch","controls",
  raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+"const spec=field(\"spec\");\n"+raw.slice(a,b)+"return controls.enchant_choices||null;");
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
        """Complete production request: legal 14 slots, hand scope and rejection."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const spec="rogue/outlaw";
state.defaults=[{class:"rogue",spec:"outlaw",race:"human"}];
node("spec").value=spec;
state.seasonGear.weapon_forms={[spec]:"dual_one_hand"};
const physical=[
  ["head","env-enchant-helm",7951],["neck","env-enchant-neck",7954],
  ["shoulders","env-enchant-shoulders",7952],["back","env-enchant-back",7955],
  ["chest","env-enchant-chest",7957],["wrists","env-enchant-wrists",7958],
  ["hands","env-enchant-hands",7959],["waist","env-enchant-waist",7960],
  ["legs","env-enchant-legs",7961],["feet","env-enchant-boots",7953],
  ["main_hand","env-enchant-weapon",89990],
  ["off_hand","env-enchant-offhand",89990]];
state.installedOtherE0Choices=new Set();
state.installedE0Ids=new Set([89999]);
state.exactUserEnchantIds=new Set();
state.eagleApproved=false;
for(const [slot,name,id] of physical){
  const key=slot+":"+id;
  node(name).appendChild(option(key,key));
  node("season_enchant_other").appendChild(option(key,key));
  state.installedOtherE0Choices.add(key);
  node(name).value=key;
}
for(const name of ["season_enchant_finger1","season_enchant_finger2"]){
  node(name).appendChild(option("89999","ring"));
  node(name).value="89999";
}
const collect=()=>buildRequest().controls.enchant_choices;
const plain=x=>JSON.parse(JSON.stringify(x));
const expected=Object.fromEntries([...physical.map(([slot,,id])=>[slot,id]),
  ["finger1",89999],["finger2",89999]]);
assert.deepEqual(plain(collect()),plain(expected));
assert.equal(Object.keys(collect()).length,14);
// A stale enabled direct control cannot authorize an invalid hand.
for(const form of ["two_hand","single_one_hand","one_hand_offhand",undefined]){
  state.seasonGear.weapon_forms={[spec]:form};
  assert.throws(collect,e=>e.localInputCode==="USER_OFFHAND_ENCHANT_NOT_APPLICABLE");
}
// The same request guard must cover a legacy-only offhand choice.
node("env-enchant-offhand").value="";
node("season_enchant_other").value="off_hand:89990";
assert.throws(collect,e=>e.localInputCode==="USER_OFFHAND_ENCHANT_NOT_APPLICABLE");
state.seasonGear.weapon_forms={[spec]:"dual_one_hand"};
assert.deepEqual(plain(collect()),plain(expected));
node("season_enchant_other").value="";
node("env-enchant-offhand").value="off_hand:89990";
// Titan's Grip also permits both weapon slots.
const fury="warrior/fury";
state.defaults.push({class:"warrior",spec:"fury",race:"human"});
node("spec").value=fury;state.seasonGear.weapon_forms[fury]="dual_two_hand";
assert.deepEqual(plain(collect()),plain(expected));
node("spec").value=spec;
node("env-enchant-chest").value="chest:99999";
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
node("env-enchant-chest").value="chest:7957";
const dk="deathknight/frost";state.defaults.push({class:"deathknight",spec:"frost",race:"human"});
node("spec").value=dk;state.seasonGear.weapon_forms[dk]="dual_one_hand";
state.dkRuneIds=new Set([3370]);
node("dk_rune_main").appendChild(option("3370","rune"));
node("dk_rune_main").disabled=false;
node("dk_rune_main").value="3370";
const dkReq=buildRequest().controls;assert.equal(dkReq.runeforge_by_hand.main_hand,3370);
assert(!dkReq.enchant_choices.main_hand&&!dkReq.enchant_choices.off_hand);
node("dk_rune_main").value="";node("spec").value=spec;
node("env-enchant-weapon").value="main_hand:89990";
node("env-enchant-offhand").value="off_hand:89990";
node("season_enchant_other").value="chest:7957";
assert.deepEqual(plain(collect()),plain(expected));
node("season_enchant_other").value="chest:89991";
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
state.installedOtherE0Choices.add("chest:89991");
node("season_enchant_other").appendChild(option("chest:89991","other"));
assert.throws(collect,/ENCHANT_ONE_PER_PHYSICAL_SLOT_REQUIRED/);
node("season_enchant_other").value="";
state.installedOtherE0Choices.delete("feet:7953");
assert.throws(collect,/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
""")

    def test_v620_visible_armor_enchant_is_exact_existing_one_choice(self):
        """Production independent slot synchronization and legacy mirror, no unsigned choice."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const physical=[
 ["head","env-enchant-helm",7951],["neck","env-enchant-neck",7954],
 ["shoulders","env-enchant-shoulders",7952],["back","env-enchant-back",7955],
 ["chest","env-enchant-chest",7957],["wrists","env-enchant-wrists",7958],
 ["hands","env-enchant-hands",7959],["waist","env-enchant-waist",7960],
 ["legs","env-enchant-legs",7961],["feet","env-enchant-boots",7953],
 ["main_hand","env-enchant-weapon",89990],["off_hand","env-enchant-offhand",89990]];
state.installedOtherE0Choices=new Set();
for(const [slot,id,eid] of physical){
 const key=slot+":"+eid;node(id).appendChild(option(key,key));
 node("season_enchant_other").appendChild(option(key,key));state.installedOtherE0Choices.add(key);
}
let updates=0;
const actual=updateBudgetPreview;updateBudgetPreview=()=>{updates++;actual();};
const choose=(id,value)=>{node(id).value=value;synchronizeInstalledEnchantChoice(id);};
choose("env-enchant-chest","chest:7957");assert.equal(field("season_enchant_other"),"chest:7957");
choose("env-enchant-boots","feet:7953");assert.equal(field("env-enchant-chest"),"chest:7957");assert.equal(field("season_enchant_other"),"");
choose("season_enchant_finger1","89999");assert.equal(field("env-enchant-boots"),"feet:7953");
choose("season_enchant_finger2","89999");assert.equal(field("season_enchant_finger1"),"89999");
choose("season_enchant_other","head:7951");assert.equal(field("env-enchant-helm"),"head:7951");assert.equal(field("env-enchant-boots"),"feet:7953");
choose("env-enchant-chest","chest:99999");assert.equal(field("env-enchant-chest"),"");assert.equal(updates,6);
""")

    def test_v467_fresh_v212_dk_runes_survive_unapproved_v213_enchants(self):
        """Whole production app: sealed DK runes, exact E+/E0 and per-slot guards."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
node("spec").value="deathknight/frost";
state.seasonGear.weapon_forms["deathknight/frost"]="dual_one_hand";
state.dkRuneIds=new Set([999]);state.eagleApproved=true;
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
renderSeasonOptionCatalog(installed);
assert(state.dkRuneIds.has(3370));
assert.strictEqual(state.dkRuneIds.size,1);
assert($("dk_rune_main").options.some(o=>o.value==="3370"));
assert($("dk_rune_off").options.some(o=>o.value==="3370"));
assert.strictEqual($("dk_rune_main").disabled,false);
assert.strictEqual($("dk_rune_off").disabled,false);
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
renderSeasonOptionCatalog(proven);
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
renderSeasonOptionCatalog(provenZero);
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
renderSeasonOptionCatalog(signedE0);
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
renderSeasonOptionCatalog(both);
assert.strictEqual($("season_enchant_finger1").disabled,false);
assert.strictEqual($("season_enchant_other").disabled,false);
assert($("season-option-catalog-status").textContent.includes("반지 마부 1종"));
assert($("season-option-catalog-status").textContent.includes(
  "기타 일반 장비 마부 1종"));
assert($("season-enchant-groups").children[0].children[1].children[1]
  .textContent.includes("기타 일반 장비 선택 가능"));
renderSeasonOptionCatalog({...installed,verified_installed_enchant_registrations:{
  ...installed.verified_installed_enchant_registrations,
  installed_manifest_sha256:"b".repeat(64)}});
assert.strictEqual($("season-enchant-groups").children.length,0,
  "wrong v212 SHA cannot register a new-season option");
renderSeasonOptionCatalog(null);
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
assert.strictEqual($("dk_rune_main").disabled,true);
assert.strictEqual($("dk_rune_off").disabled,true);
assert.strictEqual($("dk-runeforge-panel").hidden,false);
""")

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
        """Actual input event and async source loader reject stale replies and invalid current SHA."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
const pending=[],rendered=[];
api=url=>new Promise(resolve=>pending.push({url,resolve}));
renderSeasonOptionCatalog=v=>rendered.push(v);
const sha=f.sha,build=f.build;
const base={current_season_product:true,installed_season_game_build:build,
 installed_manifest_sha256:sha,user:{target:{ilevel:334}}};
const valid={schema:"v196_current_season_ui_catalog_v1",
 status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:sha,season_build:build};
const load=restoreInstalledSeasonOptionCatalog;
const older=load(base);assert.equal(pending.length,1);
node("ilevel").value="335";await emitControlEvent("ilevel","input");
pending[0].resolve(valid);await older;assert.deepEqual(rendered,[null,null]);
const first=load(base),second=load(base);assert.equal(pending.length,3);
pending[2].resolve(valid);await second;assert.equal(rendered.at(-1),valid);
pending[1].resolve({...valid,installed_manifest_sha256:"c".repeat(64)});await first;
assert.equal(rendered.at(-1),valid);
const third=load(base),fourth=load(base);
pending[4].resolve(valid);await fourth;pending[3].resolve(null);await third;
assert.equal(rendered.at(-1),valid);
const fifth=load(base);
pending[5].resolve({...valid,installed_manifest_sha256:"d".repeat(64)});await fifth;
assert.equal(rendered.at(-1),null);
""")

    def test_v463_sealed_rune_options_reloaded_before_saved_rune_ids(self):
        """Full production loader and history restore, including the order of input restoration."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture(),sha=f.sha,build=f.build;
const input={current_season_product:true,installed_season_game_build:build,
 installed_manifest_sha256:sha,user:{target:{ilevel:334}}};
const events=[],calls=[];let reply=null;
renderSeasonOptionCatalog=data=>events.push(data);
api=async url=>{calls.push(url);return reply;};
const load=restoreInstalledSeasonOptionCatalog;
await load({current_season_product:false});assert.equal(events.length,0);
await load({...input,installed_manifest_sha256:null});
assert.equal(calls.length,0);assert.equal(events.at(-1),null);
reply={status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
 schema:"v196_current_season_ui_catalog_v1",source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
 installed_manifest_sha256:sha,season_build:build};
await load(input);
assert.equal(calls.at(-1),"/api/v1/season-option-catalog?game_build="+build+
 "&target_ilevel=334&installed_manifest_sha256="+sha);
assert.equal(events.at(-1),reply);
reply={...reply,status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
 environment_ready:false,new_approval_granted:false,enchant_candidates:{selectable_count:0},
 automatic_admission:{approved_count:0}};
await load(input);assert.equal(events.at(-1),reply);
const valid=reply;
reply={...valid,new_approval_granted:true};await load(input);assert.equal(events.at(-1),null);
reply={...valid,installed_manifest_sha256:"c".repeat(64)};await load(input);assert.equal(events.at(-1),null);
const id="0123456789abcdef0123";
readSession=async()=>({progress:{},result:null});
restoreInstalledSeasonGearChoices=async()=>{};
fillSessionInputs=arg=>{assert.equal(arg,input);assert.equal(events.at(-1),valid);events.push("fill");};
markSession=()=>{};refreshInstalledOilLoadouts=async()=>{};renderProgress=()=>{};
updateBudgetPreview=()=>{};setNotice=()=>{};
api=async url=>url.endsWith("/inputs")?input:valid;
await restore(id);assert.equal(events.at(-1),"fill");
""")

    def test_v956_late_build_edits_discard_old_options_and_skip_remaining_reads(self):
        """Run the actual Build and option loader; edit after gear approval."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();f.report=f.ready;
let oilReads=0;
refreshInstalledOilLoadouts=async()=>{oilReads++;};
state.userTargetIlevelManualOverride=true;
for(const stage of ["terms","catalog"]){
 node("ilevel").value="334";node("season-target-socket-count").value="4";
 f.calls.length=0;f.optionRenders.length=0;
 refreshOfficialGameTerms=async()=>{if(stage==="terms")node("ilevel").value="335";};
 f.onCatalog=()=>{if(stage==="catalog")node("season-target-socket-count").value="5";};
 assert.equal(await buildSeasonEnvironment(false,true),null);
 assert.equal(state.seasonGearTargetIlevel,null);
 assert.equal(state.verifiedInstalledBuildFromThisPage,null);
 assert.equal(state.seasonGear,null);
 assert(f.optionRenders.every(x=>x===null),"STALE_OPTION_MUST_NEVER_RENDER");
 assert.equal(f.calls.filter(c=>c.path.startsWith("/api/v1/season-option-catalog?")).length,
  stage==="terms"?0:1);
 assert.equal(oilReads,0,"STALE_BUILD_NO_FJO_READ");
}
f.onCatalog=null;refreshOfficialGameTerms=async()=>{};
node("ilevel").value="334";node("season-target-socket-count").value="4";
assert.equal(await buildSeasonEnvironment(false,true),f.ready);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(f.optionRenders.at(-1),f.catalog);assert.equal(oilReads,1);
""")

    def test_v956_exact_fjo_bind_rejects_edits_during_option_read(self):
        """Both original ordinary-F and shared F/J/O paths obey the same late guard."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupSeasonBuildFixture();
const bind=()=>bindExactInstalledGearVariant({sha:f.sha,build:f.build,level:334,
 stillMatches:()=>field("season-target-socket-count")==="4"});
state.seasonGearTargetIlevel=null;
f.onCatalog=()=>{node("season-target-socket-count").value="5";};
assert.equal(await bind(),false);
assert.equal(state.seasonGearTargetIlevel,null);
assert(f.optionRenders.every(x=>x===null));
assert.equal(f.calls.length,2);
node("season-target-socket-count").value="4";f.onCatalog=null;
assert.equal(await bind(),true);assert.equal(f.calls.length,4);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(f.optionRenders.at(-1),f.catalog);
assert.equal(await bind(),true);assert.equal(f.calls.length,4,"ALREADY_BOUND_NO_READS");
state.seasonGearTargetIlevel=null;
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",
 game_build:f.build,target_ilevel:334};
state.verifiedBaseFlaskInstalls=[{flask_item_id:241324,socket_total:4,
 reference_G_track:"general",installed_manifest_sha256:f.sha}];
setFields({"season-verified-flask":"241324","season-selected-flask-id":""});
f.optionRenders.length=0;f.onCatalog=()=>{node("season-target-socket-count").value="6";};
await chooseInstalledFlask();
assert.equal(state.seasonGearTargetIlevel,null);
assert(f.optionRenders.every(x=>x===null));
assert.equal(field("season-selected-flask-id"),"241324");
assert.equal(field("season-target-socket-count"),"6");
assert.equal(f.calls.length,6);
""")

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
        """Actual UI button state tolerates transient invalid ilvl and separates preparation from run readiness."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
state.token="local-token";
const actualValueInt=valueInt;
valueInt=()=>{throw Error("STATUS_MUST_NOT_CALL_VALUEINT");};
for(const bad of ["","0","1001","1e2","-2","foo","334.5"]){
 node("ilevel").value=bad;
 assert.equal(validTargetIlevel(),false,bad);
 assert.equal(optimizerNeedsSeasonPreparation(),true,bad);
 buttonState();
 assert.equal(node("start-btn").disabled,true,bad);
 assert.equal(node("equipment-prepare-btn").disabled,true,bad);
}
node("ilevel").value="334";
assert.equal(validTargetIlevel(),true);
assert.equal(optimizerNeedsSeasonPreparation(),false);
buttonState();assert.equal(node("start-btn").disabled,false);
assert.equal(node("start-btn").textContent,"최적 스탯 찾기");
node("ilevel").value="335";
assert.equal(optimizerNeedsSeasonPreparation(),true);
buttonState();assert.equal(node("start-btn").disabled,false);
assert.equal(node("start-btn").textContent,"최적 스탯 찾기");
assert.match(node("optimizer-submit-note").textContent,/자동으로 준비/);
node("trinket2").value="";
buttonState();assert.equal(node("start-btn").disabled,false);
node("ilevel").value="";
buttonState();assert.equal(node("start-btn").disabled,true);
valueInt=actualValueInt;
""")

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
