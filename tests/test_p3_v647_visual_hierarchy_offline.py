"""v647 UI editorial balance: retain section separators, reduce row-rule clutter.

Test actual HTML/CSS/JS feature names without browser screenshots or Native.
All existing DOM ids and programmatic accessibility/status behavior remain.
"""
from html.parser import HTMLParser
import pathlib
import shutil
import subprocess
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]


class HTMLIds(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids={}
    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if "id" in values:
            self.ids.setdefault(values["id"],[]).append((tag,values))


class ThreeViewEditorial(unittest.TestCase):
    def test_visual_contract_and_computation_targets_preserved(self):
        css=(ROOT/"runner/webui/styles.css").read_text("utf8")
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        js=(ROOT/"runner/webui/app.js").read_text("utf8")
        parser=HTMLIds()
        parser.feed(html)
        self.assertTrue(all(len(rows)==1 for rows in parser.ids.values()),
                        "Duplicate ID causes lost button/status bindings")
        required=["notice","view-settings","view-results","view-optimizer",
                  "season-build-summary","season-build-remedy",
                  "season-build-remedy-title","season-build-remedy-detail",
                  "season-build-remedy-action","source-credentials-save-btn",
                  "simc-check-btn","simc-connection-confirm-btn",
                  "optimizer-environment-state","manual-t-mode",
                  "budget-preview-total","season-build-pending",
                  "start-btn","dps","sem","conf95","budget","stat-bars",
                  "alt-count","alt-list","resume-btn","cancel-btn","run-label"]
        for elem in required:
            with self.subTest(id=elem):
                self.assertIn(elem,parser.ids)
        self.assertEqual(parser.ids["notice"][0][1].get("role"),"status")
        self.assertEqual(parser.ids["notice"][0][1].get("aria-live"),"polite")
        self.assertEqual(parser.ids["season-build-remedy"][0][1].get("role"),"status")
        self.assertIn('function setNotice(message, error=false, presentation="important")',js)
        self.assertIn('node.classList.toggle("error",Boolean(error))',js)
        self.assertIn('function seasonBuildRecoveryPlan(data,errorCode=null)',js)
        self.assertIn('function showSeasonEnvironmentBuild(data,forUserVariant=false)',js)
        self.assertIn('선택 후보 95% 비교',html)
        self.assertIn('선택된 두 후보의 방향 지지',js)
        self.assertIn('우열 미확정',js)
        self.assertIn('r.confirmation_pair_direction_supported_at_95',js)
        self.assertIn('r.confidence_level!==0.95',js)
        self.assertIn('r.global_optimum_proven!==false',js)
        self.assertIn('표준오차 (SEM)',html)
        self.assertIn('관측 1순위 · 전역 최적해 입증 아님',html)
        # Lab50O intentionally replaces historical border widths and layout.
        # Retain state distinction, result hierarchy, wrapping and focus contracts.
        for selector, required in (
            ('.notice', ('border-left:', 'white-space:pre-wrap')),
            ('.notice.error', ('var(--bad)', 'color:')),
            ('.rail-prepare', ('display:grid', 'min-width:0')),
            ('#view-settings>.panel', ('padding:', 'margin:')),
            ('.settings-status-facts', ('display:grid', 'gap:')),
            ('.season-remedy', ('var(--warn)', 'padding:')),
            ('.result-workspace', ('display:grid', 'min-width:0')),
            ('.metrics>div>strong', ('font-size:', 'font-variant-numeric:tabular-nums')),
            ('.alt-row', ('border-top:', 'min-width:0')),
            ('.alt-metric', ('display:grid', 'gap:')),
            ('.result-footer>div', ('display:grid', 'gap:')),
            ('.inline-item', ('min-height:', 'min-width:0')),
            ('.fold,.compact-guidance', ('min-width:0', 'padding:')),
            ('[hidden]', ('display:none!important',)),
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector+"{",css)
                declarations=css.split(selector+"{",1)[1].split("}",1)[0]
                for property in required:
                    self.assertIn(property,declarations)
        self.assertIn('select,textarea{width:100%;min-width:0;',css)
        self.assertIn(':focus-visible{outline:',css)
        self.assertIn('SimC 세트 효과 원본의 빌드 정보를 확인하지 못했습니다.',js)
        self.assertIn('게임 빌드 불일치가 확정된 것은 아닙니다.',js)
        self.assertIn('기술 진단:',js)
        self.assertIn('V229_SET_BONUS_BUILD_OR_HEADER_MISMATCH',js)

    def test_notice_is_live_and_error_toggle_works_on_actual_js(self):
        node=shutil.which("node")
        if node is None:
            self.skipTest("node not installed")
        script=r"""
const assert=require('assert'),fs=require('fs');
const raw=fs.readFileSync(process.argv[1],'utf8');
const start=raw.indexOf('function setNotice(message, error=false, presentation="important") {');
const end=raw.indexOf('\nfunction option(value,label) {',start);
assert(start>=0&&end>start);
const classes=new Set();
const element={textContent:'',classList:{toggle(name,enabled){
  if(enabled) classes.add(name); else classes.delete(name);
}}};
const calls=[];
const f=Function('
f('구축 단계 조회 완료 · READY 여부는 별도 검증');
assert(element.textContent.includes('READY 여부'));
assert.equal(classes.has('error'),false);
f('실제 원본 검증 차단',true);
assert.equal(classes.has('error'),true);
f('조회 정상',false);
assert.equal(classes.has('error'),false);
assert.equal(element.textContent,'조회 정상');
f('수정 가능한 입력 확인',true,'inline');
assert.equal(classes.has('error'),true);
assert.equal(calls[1].presentation,'important');
assert.equal(calls.at(-1).presentation,'inline');
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                 capture_output=True,text=True,encoding="utf8",errors="replace",
                 timeout=20,cwd=ROOT)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_v649_passive_polling_cadence_keeps_native_and_restore_live(self):
        """Whole production JS: actual status GET cadence, restore and backoff."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.session="a".repeat(20);
state.busy=false;state.pollBusy=false;state.pollTimer=null;
state.nextPollAt=0;state.nextPassivePollAt=0;state.pollFailures=0;
let now=500000,tick=null;
Date.now=()=>now;
globalThis.setInterval=(callback,ms)=>{
  assert.equal(ms,1400,"active polling cadence");
  tick=callback;return 1;
};
globalThis.clearInterval=()=>{};
const report=(active,status)=>({enabled:true,active,result_ready:false,
  progress:{completed_jobs:3,planned_jobs:64,
    progress_percent:4.6875,worker:{status}}});
let response=report(false,"PAUSED_USER_CANCEL"),failure=false;
const calls=[];
api=async(path,options)=>{
  assert.equal(options?.method||"GET","GET");
  assert.equal(path,"/api/v1/sessions/"+state.session+"/longrun/status");
  calls.push(path);
  if(failure)throw Error("SIMULATED_LOCAL_STATUS_FAILURE");
  return response;
};
const flush=()=>new Promise(done=>setTimeout(done,0));
const expectCalls=(n,label)=>assert.equal(calls.length,n,label);
const publish=(active,status)=>{
  response=report(active,status);
  renderProgress(response);
};
// Keep actual rendering, controls, session switching and pollOnce/readSession.
// Simulate only wall clock, timer delivery and the local API boundary.
publish(false,"PAUSED_USER_CANCEL");
assert.equal(state.nextPassivePollAt,now+15000);
assert.equal(node("resume-btn").disabled,false);
beginPolling();
tick();expectCalls(0,"paused immediately");
now+=14999;tick();expectCalls(0,"paused before cooldown");
now++;tick();expectCalls(1,"paused cooldown elapsed");await flush();
publish(true,"RUNNING");
assert.equal(state.nextPassivePollAt,0);
assert.equal(node("resume-btn").disabled,true);
assert.equal(node("cancel-btn").disabled,false);
now+=1400;tick();expectCalls(2,"active status cadence");await flush();
publish(false,"QUEUED");
assert.equal(state.nextPassivePollAt,now+5000);
now+=4999;tick();expectCalls(2,"queued before cooldown");
now++;tick();expectCalls(3,"queued cooldown elapsed");await flush();
publish(false,"PAUSED_ELAPSED_BUDGET");
assert(state.nextPassivePollAt>now);
// A previously expanded result must not survive switching saved sessions.
node("result-context").hidden=false;
node("result-context-rows").append(document.createElement("p"));
markSession("b".repeat(20));
assert.equal(state.nextPassivePollAt,0);
assert.equal(node("result-context").hidden,true);
assert.equal(node("result-context-rows").children.length,0);
now+=1400;tick();expectCalls(4,"restored session not delayed");await flush();
assert.equal(calls[3],"/api/v1/sessions/"+"b".repeat(20)+"/longrun/status");
// Exercise the actual failure handler's maximum backoff, not a fake timer gate.
publish(true,"RUNNING");
state.pollFailures=4;failure=true;
tick();expectCalls(5,"failing status GET");await flush();
assert.equal(state.pollFailures,5);
assert.equal(state.nextPollAt,now+30000);
failure=false;
publish(true,"RUNNING");
now+=1400;tick();expectCalls(5,"active cannot bypass error backoff");
now+=30000;tick();expectCalls(6,"retry after error backoff");await flush();
assert.equal(state.nextPollAt,0);
assert.equal(state.pollFailures,0);
""")


    def test_v650_item_catalog_sort_cache_reuses_exact_installed_scope(self):
        """No repeat sort per keystroke; real app VM, catalog replacement invalidates."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const choices=eligibleEquipment;
state.seasonGear=null;
node("spec").value="mage/fire";
assert.deepEqual(choices("trinket"),[]);
state.seasonGear={choices:{
  trinket:[{item_id:2,name_ko:"나"},{item_id:1,name_ko:"가",compatible_dps_specs:["mage/fire"]},
           {item_id:-1,name_ko:"무효"}],
  special_effect_gear_candidate:[{item_id:3,name_ko:"검"}]
}};
const first=choices("trinket");
assert.deepEqual(first.map(x=>x.item_id),[1,2]);
assert.strictEqual(choices("trinket"),first);
node("spec").value="warrior/fury";
const changed=choices("trinket");
assert.notStrictEqual(changed,first);
assert.deepEqual(changed.map(x=>x.item_id),[2]);
assert.strictEqual(choices("trinket"),changed);
node("spec").value="mage/fire";
assert.deepEqual(choices("trinket").map(x=>x.item_id),[1,2]);
assert.equal(choices("special_effect_gear_candidate")[0].item_id,3);
state.seasonGear.choices.trinket=[{item_id:4,name_ko:"바뀐 목록"}];
assert.notStrictEqual(choices("trinket"),first);
assert.deepEqual(choices("trinket").map(x=>x.item_id),[4]);
state.seasonGear={choices:{trinket:[{item_id:8,name_ko:"새 시즌"}]}};
assert.deepEqual(choices("trinket").map(x=>x.item_id),[8]);
state.seasonGear=null;assert.deepEqual(choices("trinket"),[]);
""")


if __name__=="__main__":
    unittest.main()
,'designRecordNotice',raw.slice(start,end)+'\nreturn setNotice;')(
  id=>{assert.equal(id,'notice');return element},(message,error,presentation)=>calls.push({message,error,presentation}));
f('구축 단계 조회 완료 · READY 여부는 별도 검증');
assert(element.textContent.includes('READY 여부'));
assert.equal(classes.has('error'),false);
f('실제 원본 검증 차단',true);
assert.equal(classes.has('error'),true);
f('조회 정상',false);
assert.equal(classes.has('error'),false);
assert.equal(element.textContent,'조회 정상');
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                 capture_output=True,text=True,encoding="utf8",errors="replace",
                 timeout=20,cwd=ROOT)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_v649_passive_polling_cadence_keeps_native_and_restore_live(self):
        """Whole production JS: actual status GET cadence, restore and backoff."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
setupOptimizerRequestFixture();
state.session="a".repeat(20);
state.busy=false;state.pollBusy=false;state.pollTimer=null;
state.nextPollAt=0;state.nextPassivePollAt=0;state.pollFailures=0;
let now=500000,tick=null;
Date.now=()=>now;
globalThis.setInterval=(callback,ms)=>{
  assert.equal(ms,1400,"active polling cadence");
  tick=callback;return 1;
};
globalThis.clearInterval=()=>{};
const report=(active,status)=>({enabled:true,active,result_ready:false,
  progress:{completed_jobs:3,planned_jobs:64,
    progress_percent:4.6875,worker:{status}}});
let response=report(false,"PAUSED_USER_CANCEL"),failure=false;
const calls=[];
api=async(path,options)=>{
  assert.equal(options?.method||"GET","GET");
  assert.equal(path,"/api/v1/sessions/"+state.session+"/longrun/status");
  calls.push(path);
  if(failure)throw Error("SIMULATED_LOCAL_STATUS_FAILURE");
  return response;
};
const flush=()=>new Promise(done=>setTimeout(done,0));
const expectCalls=(n,label)=>assert.equal(calls.length,n,label);
const publish=(active,status)=>{
  response=report(active,status);
  renderProgress(response);
};
// Keep actual rendering, controls, session switching and pollOnce/readSession.
// Simulate only wall clock, timer delivery and the local API boundary.
publish(false,"PAUSED_USER_CANCEL");
assert.equal(state.nextPassivePollAt,now+15000);
assert.equal(node("resume-btn").disabled,false);
beginPolling();
tick();expectCalls(0,"paused immediately");
now+=14999;tick();expectCalls(0,"paused before cooldown");
now++;tick();expectCalls(1,"paused cooldown elapsed");await flush();
publish(true,"RUNNING");
assert.equal(state.nextPassivePollAt,0);
assert.equal(node("resume-btn").disabled,true);
assert.equal(node("cancel-btn").disabled,false);
now+=1400;tick();expectCalls(2,"active status cadence");await flush();
publish(false,"QUEUED");
assert.equal(state.nextPassivePollAt,now+5000);
now+=4999;tick();expectCalls(2,"queued before cooldown");
now++;tick();expectCalls(3,"queued cooldown elapsed");await flush();
publish(false,"PAUSED_ELAPSED_BUDGET");
assert(state.nextPassivePollAt>now);
// A previously expanded result must not survive switching saved sessions.
node("result-context").hidden=false;
node("result-context-rows").append(document.createElement("p"));
markSession("b".repeat(20));
assert.equal(state.nextPassivePollAt,0);
assert.equal(node("result-context").hidden,true);
assert.equal(node("result-context-rows").children.length,0);
now+=1400;tick();expectCalls(4,"restored session not delayed");await flush();
assert.equal(calls[3],"/api/v1/sessions/"+"b".repeat(20)+"/longrun/status");
// Exercise the actual failure handler's maximum backoff, not a fake timer gate.
publish(true,"RUNNING");
state.pollFailures=4;failure=true;
tick();expectCalls(5,"failing status GET");await flush();
assert.equal(state.pollFailures,5);
assert.equal(state.nextPollAt,now+30000);
failure=false;
publish(true,"RUNNING");
now+=1400;tick();expectCalls(5,"active cannot bypass error backoff");
now+=30000;tick();expectCalls(6,"retry after error backoff");await flush();
assert.equal(state.nextPollAt,0);
assert.equal(state.pollFailures,0);
""")


    def test_v650_item_catalog_sort_cache_reuses_exact_installed_scope(self):
        """No repeat sort per keystroke; real app VM, catalog replacement invalidates."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const choices=eligibleEquipment;
state.seasonGear=null;
node("spec").value="mage/fire";
assert.deepEqual(choices("trinket"),[]);
state.seasonGear={choices:{
  trinket:[{item_id:2,name_ko:"나"},{item_id:1,name_ko:"가",compatible_dps_specs:["mage/fire"]},
           {item_id:-1,name_ko:"무효"}],
  special_effect_gear_candidate:[{item_id:3,name_ko:"검"}]
}};
const first=choices("trinket");
assert.deepEqual(first.map(x=>x.item_id),[1,2]);
assert.strictEqual(choices("trinket"),first);
node("spec").value="warrior/fury";
const changed=choices("trinket");
assert.notStrictEqual(changed,first);
assert.deepEqual(changed.map(x=>x.item_id),[2]);
assert.strictEqual(choices("trinket"),changed);
node("spec").value="mage/fire";
assert.deepEqual(choices("trinket").map(x=>x.item_id),[1,2]);
assert.equal(choices("special_effect_gear_candidate")[0].item_id,3);
state.seasonGear.choices.trinket=[{item_id:4,name_ko:"바뀐 목록"}];
assert.notStrictEqual(choices("trinket"),first);
assert.deepEqual(choices("trinket").map(x=>x.item_id),[4]);
state.seasonGear={choices:{trinket:[{item_id:8,name_ko:"새 시즌"}]}};
assert.deepEqual(choices("trinket").map(x=>x.item_id),[8]);
state.seasonGear=null;assert.deepEqual(choices("trinket"),[]);
""")


if __name__=="__main__":
    unittest.main()
