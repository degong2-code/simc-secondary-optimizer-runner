"""v668: environment/settings dynamic values need visibly truthful labels.

Presentation-only. No new SimC, source lookup, cache eviction or Native DPS.
"""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]


class SettingsStatusReadability(unittest.TestCase):
    def test_settings_status_markup_and_typographic_hierarchy(self):
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        css=(ROOT/"runner/webui/styles.css").read_text("utf8")
        self.assertEqual(html.count('id="simc-connection-status-facts"'),1)
        self.assertEqual(html.count('id="season-environment-status-facts"'),1)
        self.assertRegex(html,r'<div(?=[^>]*role="group")(?=[^>]*aria-label="SimC 연결 검증 결과")[^>]*>')
        self.assertRegex(html,r'<div(?=[^>]*role="group")(?=[^>]*aria-label="시즌 계산 환경 확인 결과")[^>]*>')
        self.assertEqual(html.count('id="season-presentation-status-facts"'),1)
        self.assertRegex(html,r'<div(?=[^>]*role="group")(?=[^>]*aria-label="사용자용 표시 자료 확인 결과")[^>]*>')
        self.assertLess(html.index('id="season-environment-status-facts"'),
                        html.index('id="season-build-stage"'))
        self.assertLess(html.index('id="simc-connection-status-facts"'),
                        html.index('id="simc-connection-status"'))
        js=(ROOT/"runner/webui/app.js").read_text("utf8")
        self.assertIn("root.dataset.state=state",js)
        self.assertIn("value.dataset.state=fact.tone",js)
        for state,color in (("ok","ok"),("error","bad"),("pending","warn")):
            self.assertIn(f'.settings-status-value[data-state="{state}"],.settings-status-facts[data-state="{state}"] .settings-status-head{{color:var(--{color})}}',css)
        for token in (
           ".settings-status-head",".settings-status-label",
           ".settings-status-value",".settings-status-rows",
           '.settings-status-facts[data-state="ok"]',
           '.settings-status-facts[data-state="error"]',
           '.settings-status-facts[data-state="pending"]',
           '[hidden]{display:none!important}',
           ".settings-live-status",
           "@media(max-width:680px)",
           ".stat-bars,.alt-row-metrics,.settings-status-rows{grid-template-columns:repeat(2,minmax(0,1fr))"
        ):
            self.assertIn(token,css)

    def test_dynamic_result_states_are_grounded_and_no_html_injection(self):
        node=shutil.which("node")
        if not node:self.skipTest("Node unavailable")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const raw=fs.readFileSync(process.argv[1],'utf8');
const from=(a,b)=>{
  const i=raw.indexOf(a),j=raw.indexOf(b,i);
  assert(i>=0&&j>i,"Source fragment missing: "+a);
  return raw.slice(i,j);
};
const code=
 from('function renderSettingsStatusFacts(', 'function showSeasonEnvironmentBuild(')+
 from('function displaySimcConnectionFacts(', '// Confirm a manual SimC link explicitly;');
class Elem {
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.hidden=true;
    this.className='';this._text='';}
  get childElementCount(){return this.children.length;}
  querySelector(selector){return this.children.find(c=>c.className.split(" ").includes(selector.slice(1)))||null;}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;this._text='';}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return this._text+this.children.map(x=>x.textContent).join(' ');}
}
const roots={
 'simc-connection-status-facts':new Elem('div'),
 'season-environment-status-facts':new Elem('div')
};
const document={
 createElement: tag=>new Elem(tag),
 getElementById: id=>roots[id]||null
};
const funcs=Function('document','$','designEnvironmentSummary',code+
 '\nreturn {displaySeasonEnvironmentFacts,displaySeasonEnvironmentAttempt,displaySimcConnectionFacts,renderSettingsStatusFacts};')(document,id=>document.getElementById(id),()=>{});
const simc=roots['simc-connection-status-facts'];
const season=roots['season-environment-status-facts'];
const saved={
 revision:'710c240',observed_game_build:'12.1.5.70575',
 revision_identity:'USER_ENTERED_REVISION_NOT_ATTESTED'
};
funcs.displaySimcConnectionFacts({saved,verified_now:false},true);
assert.strictEqual(simc.dataset.state,'pending');
assert(simc.textContent.includes('현재 실행 검증 전'));
assert(simc.textContent.includes('저장 당시 게임 빌드'));
assert(simc.textContent.includes('12.1.5.70575'));
assert(!simc.textContent.includes('CLI 실행 확인 · 설정 저장 완료'));
funcs.displaySimcConnectionFacts({saved,verified_now:true},false);
assert.strictEqual(simc.dataset.state,'ok');
assert(simc.textContent.includes('SimC CLI 실행 확인'));
assert(simc.textContent.includes('입력값·파일명 확인 수준'));
assert(simc.textContent.includes('현재 게임·시즌 일치'));
assert(simc.textContent.includes('별도 원본 검증 필요'));
assert(!simc.textContent.includes('CLI 출력과 일치'));
funcs.displaySimcConnectionFacts({saved:{...saved,
 revision_identity:'SIMC_CLI_PRINTED_REVISION_VERIFIED'},verified_now:true},false);
assert(simc.textContent.includes('당시 CLI 출력과 일치'));
funcs.displaySimcConnectionFacts({saved:null},true);
assert.strictEqual(simc.dataset.state,'pending');
assert(simc.textContent.includes('연결 정보 없음'));

const full={status:'VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED',
 G:2850,J:92,F:165,B:3107,T:3107,
 O:{crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0},
 web_environment_scope:{
  environment_ready:true,environment_installed:true,
  game_build:'12.1.5.70961',target_ilevel:334
 }};
funcs.displaySeasonEnvironmentFacts(full,false);
assert.strictEqual(season.dataset.state,'ok');
assert(season.textContent.includes('기존 계산 환경 재사용'));
assert(season.textContent.includes('3,107 rating'));
assert(season.textContent.includes('G 2850 · J 92 · F 165 · O 0'));
const pending={...full,web_environment_scope:{...full.web_environment_scope,
 environment_ready:false}};
funcs.displaySeasonEnvironmentFacts(pending);
assert.strictEqual(season.dataset.state,'pending');
assert(season.textContent.includes('정식 확인 대기'));
assert(!season.textContent.includes('3,107 rating'));
funcs.displaySeasonEnvironmentAttempt('error','시즌 환경 요청 실패',
 '12.1.5.70961',334,'LOCAL_SESSION_PRECHECK_BLOCKED');
assert.strictEqual(season.dataset.state,'error');
assert(season.textContent.includes('READY 아님'));
assert(season.textContent.includes('LOCAL_SESSION_PRECHECK_BLOCKED'));
funcs.displaySeasonEnvironmentAttempt('pending','시즌 환경 확인 중',
 '12.1.5.70961',334);
assert.strictEqual(season.dataset.state,'pending');
assert(season.textContent.includes('서버 응답 확인 중'));
funcs.renderSettingsStatusFacts('season-environment-status-facts','ok',
 '<b>fake</b>',[{label:'이름',value:'<img onerror=x>'}]);
assert(season.textContent.includes('<b>fake</b>'));
assert(season.textContent.includes('<img onerror=x>'));
assert(season.children.every(x=>x.tag==='p'||x.tag==='div'));
console.log('V668_TRUTHFUL_STATUS_VALUES_PASS');
"""
        result=subprocess.run([node,"-e",harness,
                    str(ROOT/"runner/webui/app.js")],
                    cwd=ROOT,text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('V668_TRUTHFUL_STATUS_VALUES_PASS',result.stdout)

    def test_state_change_hooks_distinguish_verified_from_loading_and_failure(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupSeasonBuildFixture();
const season=node("season-environment-status-facts"),simc=node("simc-connection-status-facts");
const flatten=x=>[x.textContent,...Array.from(x.children||[],flatten)].join(" ");
f.onPost=()=>{
 assert.equal(season.dataset.state,"pending");
 assert.match(flatten(season),/시즌 환경 확인 중/);
 assert(!flatten(season).includes("3,107 rating"));
};
f.report={...f.ready,O:{crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0}};
await buildSeasonEnvironment(false);
assert.equal(season.dataset.state,"ok");
assert.match(flatten(season),/3,107 rating/);
f.report=f.pending;
await buildSeasonEnvironment(false);
assert.equal(season.dataset.state,"pending");
assert(!flatten(season).includes("3,107 rating"));
f.onPost=()=>{assert.equal(season.dataset.state,"pending");throw Error("LOCAL_SESSION_PRECHECK_BLOCKED");};
await assert.rejects(buildSeasonEnvironment(false),/LOCAL_SESSION_PRECHECK_BLOCKED/);
assert.equal(season.dataset.state,"error");
assert.match(flatten(season),/LOCAL_SESSION_PRECHECK_BLOCKED/);
assert(!flatten(season).includes("3,107 rating"));
assert.equal(node("season-build-remedy").hidden,false);
const saved={revision:"abcdef0",observed_game_build:f.build,revision_identity:"USER_ENTERED_REVISION_NOT_ATTESTED"};
displaySimcConnectionReceipt({saved,verified_now:true},true);
assert.equal(simc.dataset.state,"pending");
assert.match(flatten(simc),/현재 실행 검증 전/);
const path=field("binary"),revision=field("revision");
let count=0;
api=async(url,opt)=>{
 count++;
 assert.equal(url,"/api/v1/simc-connection/confirm");
 assert.equal(opt.method,"POST");
 assert.equal(opt.payload.binary,path);assert.equal(opt.payload.revision,revision);
 assert.equal(simc.dataset.state,"pending");
 assert.match(flatten(simc),/CLI 연결 확인 중/);
 if(count===2)throw Error("SIMC_CLI_PROBE_FAILED");
 return {saved,verified_now:true};
};
await confirmSimcConnection();
assert.equal(simc.dataset.state,"ok");
assert.match(flatten(simc),/CLI 실행 확인/);
assert.match(flatten(simc),/별도 원본 검증 필요/);
await assert.rejects(confirmSimcConnection,/SIMC_CLI_PROBE_FAILED/);
assert.equal(simc.dataset.state,"error");
assert.match(flatten(simc),/SIMC_CLI_PROBE_FAILED/);
assert.equal(field("binary"),path);assert.equal(field("revision"),revision);
assert.equal(node("simc-connection-confirm-btn").disabled,false);
node("revision").value="invalid";
await assert.rejects(confirmSimcConnection,/SIMC_CONNECTION_INPUTS_INVALID/);
assert.equal(count,2);assert.equal(simc.dataset.state,"error");
""")

if __name__=="__main__":unittest.main()
