"""P3 v644: settings style and live JS 7-Zip/season diagnostic UI contract.

CSS/HTML-only changes must not disrupt IDs or results/optimizer semantics.
No external HTTPS, Native or real archive unpacking.
"""
import pathlib
import re
import shutil
import subprocess
import unittest
from html.parser import HTMLParser

ROOT=pathlib.Path(__file__).resolve().parents[1]

class IDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]
    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if values.get("id"):self.ids.append(values["id"])

class SettingsUI(unittest.TestCase):
    def test_existing_dom_bindings_and_settings_editorial_layout(self):
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        css=(ROOT/"runner/webui/styles.css").read_text("utf8")
        js=(ROOT/"runner/webui/app.js").read_text("utf8")
        parser=IDs();parser.feed(html)
        self.assertEqual(len(parser.ids),len(set(parser.ids)),
                         "Duplicate element IDs can break existing JS handlers")
        for id in ("view-settings","view-results","season-build-btn",
                   "season-build-running","season-build-summary",
                   "season-build-pending","simc-technical-panel",
                   "simc-update-panel","binary","revision",
                   "simc-check-btn","simc-install-btn","simc-rollback-btn",
                   "simc-local-archive","simc-install-local-btn",
                   "simc-update-candidate","simc-local-install-status",
                   "source-credentials-status","results-nav-btn",
                   "resume-btn","cancel-btn","recent-refresh-btn","dps",
                   "sem","conf95","budget","stat-bars","alt-list"):
            with self.subTest(id=id):self.assertIn(id,parser.ids)
        self.assertRegex(html,r'<p(?=[^>]*id="simc-local-install-status")(?=[^>]*class="hint settings-live-status")(?=[^>]*role="status")(?=[^>]*aria-live="polite")[^>]*>')
        self.assertIn('href="https://www.7-zip.org/download.html"',html)
        self.assertLess(html.index('id="simc-check-btn"'),
                        html.index('id="simc-update-candidate"'))
        self.assertLess(html.index('id="simc-install-local-btn"'),
                        html.index('id="simc-local-install-status"'))
        # Approved Lab50O has shared controls rather than per-view CSS copies.
        # Check the current presentation contracts and preserve live handler checks.
        for token in (
             '#view-settings>.panel{',
             '.panel{min-width:0;',
             '.section-head{display:flex;',
             '.fold,.compact-guidance{',
             '.fold[open]>summary{',
             '.actions,.restore-controls,.simc-update-actions,',
             '.btn:not(:disabled):hover{',
             'select,textarea{width:100%;min-width:0;',
             '[hidden]{display:none!important}',
             '.result-workspace .panel{',
             '#optimizer-form{'):
            self.assertIn(token,css)
        self.assertIn(':focus-visible{outline:',css)
        self.assertIn('@media(max-width:680px)',css)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const called=[];
withBusy=async fn=>await fn();
installLocalSimcUpdater=async()=>called.push("local");
checkSimcUpdater=async()=>called.push("check");
buildSeasonEnvironment=async variant=>called.push(variant?"variant":"season");
registerHandlers();
for(const id of ["simc-install-local-btn","simc-check-btn","season-build-btn"]){
  assert.equal(node(id).listeners.click.length,1);
  await node(id).listeners.click[0]();
}
assert.equal(called.join("|"),"local|check|season");
""")

    def test_actual_local_install_js_reports_missing_7zip_next_to_action(self):
        node=shutil.which("node")
        if not node:self.skipTest("node unavailable")
        harness=r"""
const assert=require('assert'),fs=require('fs');
const raw=fs.readFileSync(process.argv[1],'utf8');
const a=raw.indexOf('async function installLocalSimcUpdater() {');
const b=raw.indexOf('\nasync function rollbackSimcUpdater()',a);
assert(a>=0&&b>a);
const source=raw.slice(a,b);
function fixture(apiResult,path='C:\\\\Downloads\\\\simc-1210.01.0d19401-win64.7z'){
 const nodes={
  'simc-local-install-status':{textContent:'초기'},
  'simc-install-btn':{disabled:true},
  'simc-update-candidate':{textContent:''}
 };
 const calls=[];
 const api=(route,args)=>{
  calls.push({route,args});
  return typeof apiResult==='function'?apiResult():apiResult;
 };
 const maker=Function('$','field','api','window',
    'rememberPreManagedBinary','displaySimcUpdater','applyManagedSimc',
    'setNotice',
    'let simcOffer=null;'+source+'\nreturn installLocalSimcUpdater;');
 const fn=maker(id=>(nodes[id]??={textContent:''}),()=>path,api,
   {confirm:()=>true},()=>{},()=>{},()=>{},()=>{});
 return {fn,nodes,calls};
}
(async()=>{
 let f=fixture(Promise.reject(Error('SEVEN_ZIP_REQUIRED')));
 await assert.rejects(f.fn(),/SEVEN_ZIP_REQUIRED/);
 assert.equal(f.calls.length,1);
 assert.equal(f.calls[0].route,'/api/v1/simc-updates/install-local');
 assert.equal(f.calls[0].args.payload.archive_path,'C:\\\\Downloads\\\\simc-1210.01.0d19401-win64.7z');
 assert(f.nodes['simc-local-install-status'].textContent.includes('7z.exe'));
 assert(f.nodes['simc-local-install-status'].textContent.includes('PATH에 7z.exe'));
 f=fixture(Promise.resolve({active_binary:'C:/managed/simc.exe',installed:{revision_short:'abc1234'}}));
 await f.fn();
 assert(f.nodes['simc-local-install-status'].textContent.includes('설치 및 기동 검증 완료'));
 f=fixture(Promise.resolve({}),'/tmp/unrelated.zip');
 await assert.rejects(f.fn(),/\.7z/);
 assert.equal(f.calls.length,0);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        p=subprocess.run([node,"-e",harness,str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,text=True,capture_output=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_managed_source_revision_uses_full_40_sha_when_available(self):
        """Exercise valid and invalid SHA receipts, manual override, managed activation and rollback."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const short="abcdef0",full=short+"1".repeat(33);
const data={active_binary:"C:/managed/simc.exe",windows_supported:true,
 archive_extractor_available:true,installed:{filename:"simc.7z",revision_short:short,
 source_revision_full:full,sha256:"a".repeat(64)}};
assert.equal(managedFullSimcSourceRevision(data),full);
for(const invalid of [null,"b".repeat(40),short+"g".repeat(33),short+"1".repeat(32)])
 assert.equal(managedFullSimcSourceRevision({...data,installed:{...data.installed,
   source_revision_full:invalid}}),null);
assert.equal(applyManagedSimc(data),true);
assert.equal(field("binary"),data.active_binary);
assert.equal(field("revision"),full);
applyManagedSimc({...data,installed:{...data.installed,source_revision_full:null}});
assert.equal(field("revision"),short);
let calls=[];
let status=data;
api=async (path,options)=>{calls.push([path,options?.method||"GET"]);return status;};
await refreshSimcUpdater(false);
assert.equal(field("revision"),full);
assert.match(node("simc-connection-status").textContent,/저장/);
node("binary").value="C:/manual/simc.exe";
node("revision").value="1234567";
await refreshSimcUpdater(false);
assert.equal(field("binary"),"C:/manual/simc.exe");
assert.equal(field("revision"),"1234567");
await refreshSimcUpdater(true);
assert.equal(field("binary"),data.active_binary);
assert.equal(field("revision"),full);
status={windows_supported:true,archive_extractor_available:true,
 active_binary:null,installed:null,previous:{sha256:"a".repeat(64)}};
await refreshSimcUpdater(true,{binary_sha256:"a".repeat(64)});
assert.equal(field("binary"),"");
assert.equal(field("revision"),"");
assert.equal(calls.length,4);
assert(calls.every(([path,method])=>path==="/api/v1/simc-updates/status"&&method==="GET"));
assert.equal(storage.size,0);
""")

    def test_real_compiler_missing_diagnostic_is_collapsed_and_explained(self):
        from tests.webui_behavior import run_web_behavior
        parser=IDs()
        parser.feed((ROOT/"runner/webui/index.html").read_text("utf8"))
        self.assertIn("season-build-technical-panel",parser.ids)
        run_web_behavior(self, r"""
const data={web_environment_scope:{game_build:"12.1.5.70961",
 environment_ready:false,environment_installed:false},
 source_compilation:{missing:["TIER_V168","GENERATED_GEM"]},
 zero_history_build:{requires:["G_NATIVE_RATING_OBSERVATION_PENDING"]}};
node("season-build-technical-panel").open=false;
showSeasonEnvironmentBuild(data);
assert.match(node("season-build-summary").textContent,/보류/);
assert.match(node("season-build-summary").textContent,/연쇄/);
assert.match(node("season-build-stage").textContent,/2종/);
assert.match(node("season-build-stage").textContent,/대표 티어/);
assert.equal(node("season-build-technical-panel").hidden,false);
assert.equal(node("season-build-technical-panel").open,false);
assert.equal(node("season-build-missing").children.length,3);
assert(node("season-build-missing").children.some(row=>row.textContent.includes("GENERATED_GEM")));
assert.match(node("optimizer-environment-state").textContent,/준비 필요/);
assert.equal(node("season-build-remedy").hidden,false);
""")

if __name__=="__main__":unittest.main()
