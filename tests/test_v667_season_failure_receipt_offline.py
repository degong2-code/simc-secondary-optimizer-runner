"""v667: exact first failed season stage, safe public error type; no Native."""
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as web


class SeasonFailureReceipt(unittest.TestCase):
    def test_backend_generic_409_reports_type_and_fixed_stage_only(self):
        from fastapi.testclient import TestClient
        with tempfile.TemporaryDirectory() as folder:
            app=web.create_app(root=pathlib.Path(folder)/"runs",
                               token="local-only-testing")
            headers={"x-simc-local-token":"local-only-testing",
                     "origin":"http://127.0.0.1:8765"}
            with mock.patch.object(app.state.jobs,
                    "build_season_environment",
                    side_effect=RuntimeError("C:/Private/Secret/OAuth?value=42")) as runner:
                with TestClient(app,base_url="http://127.0.0.1:8765") as client:
                    resp=client.post("/api/v1/environment/season-build",
                        json={"game_build":"12.1.5.70961","target_ilevel":334},
                        headers=headers)
            self.assertEqual(resp.status_code,409,resp.text)
            detail=resp.json()["detail"]
            self.assertEqual(detail,{
                "code":"LOCAL_SESSION_PRECHECK_BLOCKED",
                "kind":"RuntimeError",
                "stage":"SEASON_ENVIRONMENT_BUILD",
                "season_request_observation":{"last_phase":"CHECK_REQUEST","evidence":{}}})
            self.assertNotIn("Secret",resp.text)
            self.assertNotIn("Private",resp.text)
            runner.assert_called_once()

    def test_known_block_code_stays_exact_and_no_new_authority(self):
        from fastapi.testclient import TestClient
        with tempfile.TemporaryDirectory() as folder:
            app=web.create_app(root=pathlib.Path(folder)/"runs",
                               token="local-only-testing")
            headers={"x-simc-local-token":"local-only-testing",
                     "origin":"http://127.0.0.1:8765"}
            with mock.patch.object(app.state.jobs,
                    "build_season_environment",
                    side_effect=web.environment_manifest.EnvironmentBlocked(
                        "V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA")):
                with TestClient(app,base_url="http://127.0.0.1:8765") as client:
                    response=client.post("/api/v1/environment/season-build",
                        json={"game_build":"12.1.5.70961","target_ilevel":334},
                        headers=headers)
            self.assertEqual(response.status_code,422)
            self.assertEqual(response.json()["detail"],{
                "code":"V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA",
                "stage":"SEASON_ENVIRONMENT_BUILD",
                "season_request_observation":{"last_phase":"CHECK_REQUEST","evidence":{}}})

    def test_js_safe_error_kind_stale_pending_cleared_and_copy_enabled(self):
        """Exercise actual API rejection, failure UI, copied diagnostic and selection vs internal collision recovery."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
state.token="local-only";state.autoSeasonTargetEnabled=false;
node("season-game-build").value="12.1.5.70961";
node("ilevel").value="334";
node("season-target-socket-count").value="4";
node("binary").value="C:/local/simc.exe";node("revision").value="abcdef0";
selectedOilInputIssue=()=>null;
window.confirm=()=>true;
const calls=[],copied=[];
navigator.clipboard.writeText=async value=>copied.push(value);
let detail={code:"LOCAL_SESSION_PRECHECK_BLOCKED",kind:"RuntimeError",
 stage:"SEASON_ENVIRONMENT_BUILD",private_path:"C:/Secret"};
fetch=async (path,options)=>{
 calls.push([path,options.method]);
 return {ok:false,status:409,json:async()=>({detail})};
};
node("season-build-pending").hidden=false;
await assert.rejects(buildSeasonEnvironment(true),/LOCAL_SESSION_PRECHECK_BLOCKED/);
assert.equal(calls.length,1);
assert.equal(calls[0].join("|"),"/api/v1/environment/season-build|POST");
assert.equal(node("season-build-pending").hidden,true);
assert.equal(node("season-build-running").hidden,true);
assert.equal(node("season-diagnostic-copy-btn").disabled,false);
assert.equal(node("season-build-remedy").hidden,false);
assert.match(node("user-variant-status").textContent,/실패/);
await copySeasonBuildDiagnostic();
const receipt=JSON.parse(copied[0]);
assert.equal(receipt.error_kind,"RuntimeError");
assert.equal(receipt.failure_stage,"SEASON_ENVIRONMENT_BUILD");
assert.equal(receipt.http_status,409);
assert.equal(receipt.environment_ready,false);
assert(!copied[0].includes("Secret"));
detail={code:"V216_UNQUALIFIED_MULTIPLE_INSTALLED_FJ_VARIANTS_SELECT_EXACT_SHA",
 kind:"RuntimeError",stage:"SEASON_ENVIRONMENT_BUILD",check:"DISTINCT_FLASK_CHOICES"};
recoverVerifiedFjSelection=async()=>false;
await assert.rejects(buildSeasonEnvironment(true),/V216_UNQUALIFIED/);
assert.match(node("season-build-summary").textContent,/영약/);
performSeasonBuildRecovery();
assert.equal(currentView,"optimizer");
assert.equal(node("season-verified-flask").focused,true);
detail={...detail,check:"SAME_PHYSICAL_INPUTS_CONFLICT"};
await assert.rejects(buildSeasonEnvironment(true),/V216_UNQUALIFIED/);
assert.match(node("season-build-summary").textContent,/내부/);
assert.match(node("season-build-summary").textContent,/보존/);
assert.equal(calls.length,3);
""")

    def test_exact_verified_fj_dropdown_is_read_only_and_never_guesses(self):
        from tests.webui_behavior import run_web_behavior
        from html.parser import HTMLParser
        class Ids(HTMLParser):
            ids=[]
            def handle_starttag(self,tag,attrs):
                if dict(attrs).get("id"):self.ids.append(dict(attrs)["id"])
        ids=Ids();ids.feed((ROOT/"runner/webui/index.html").read_text("utf8"))
        self.assertEqual(ids.ids.count("season-verified-budget"),1)
        self.assertIn("season-verified-budget-group",ids.ids)
        run_web_behavior(self, r"""
const build="12.1.5.70961",A="a".repeat(64),B="b".repeat(64);
node("season-game-build").value=build;
node("ilevel").value="334";
node("season-target-socket-count").value="4";
node("spec").value="hunter/survival";
oilUseIntent=false;
refreshDefaultConsumableSummaries=()=>{};
const base={flask_item_id:241324,flask_quality:2,J:92,F:165,socket_total:4,
 ordinary_gem_item_ids:[1,2,3,4],individually_verified:true};
const rows=[{...base,installed_manifest_sha256:A},{...base,installed_manifest_sha256:B},
 {...base,installed_manifest_sha256:"c".repeat(64),individually_verified:false}];
state.oilCatalog={schema:"v113_verified_installed_oil_loadouts_v1",game_build:build,
 target_ilevel:334,verified_base_flask_installs:rows,
 verified_flasks:[{physical_item_id:241324,crafting_quality:2,F_rating:165,simc_input_token:"flask_2"}]};
renderInstalledFlaskChoices(state.oilCatalog);
assert.equal(state.verifiedBaseFlaskInstalls.length,2);
const sel=node("season-verified-budget");
assert.equal(sel.options.map(o=>o.value).join("|"),"|"+A+"|"+B);
assert(sel.options.slice(1).every(o=>!o.disabled));
node("season-verified-flask").value="241324";
let calls=[],optionScopes=[];
const gear={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
 source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
 season_build:build,installed_manifest_sha256:A};
api=async (path,options)=>{calls.push([path,options?.method||"GET"]);return gear;};
installSeasonGearHints=value=>{state.seasonGear=value;};
setTrinketSelection=()=>{};
fillGearRows=()=>{};
renderSeasonOptionCatalog=()=>{};
restoreInstalledSeasonOptionCatalog=async x=>optionScopes.push(x);
updateBudgetPreview=()=>{};
state.seasonGearTargetIlevel=334;
await chooseInstalledFlask();
assert.equal(calls.length,0);
assert.equal(state.seasonGearTargetIlevel,null);
sel.value=A;
await chooseInstalledFlask();
assert.equal(calls.length,1);
assert.match(calls[0][0],new RegExp("installed_manifest_sha256="+A+"$"));
assert.equal(calls[0][1],"GET");
assert.equal(state.seasonGear.installed_manifest_sha256,A);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(optionScopes[0].installed_manifest_sha256,A);
sel.value=B;
await assert.rejects(chooseInstalledFlask(),/VERIFIED_FLASK_EXACT_INSTALLED_GEAR_UNAVAILABLE/);
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(calls.length,2);
assert(calls.every(c=>c[1]==="GET"));
""")

    def test_actual_browser_api_rejects_no_raw_exception_body(self):
        # Load the entire production script rather than extracting a function
        # body without its actual dependencies.
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
state.token="local-only";
fetch=async()=>({ok:false,status:409,json:async()=>({
  detail:{code:"LOCAL_SESSION_PRECHECK_BLOCKED",
    kind:"RuntimeError",stage:"SEASON_ENVIRONMENT_BUILD",
    private_path:"C:/Secret",
    season_request_observation:{last_phase:"SIMC_SOURCE",
      evidence:{CHECK_BUILD:"VERIFIED",SECRET_PATH:"C:/Secret"}}}})});
let err;
try{await api("/api/v1/environment/season-build",{method:"POST",payload:{}});}
catch(e){err=e;}
assert(err instanceof Error);
assert.equal(err.message,"LOCAL_SESSION_PRECHECK_BLOCKED");
assert.equal(err.safeKind,"RuntimeError");
assert.equal(err.safeStage,"SEASON_ENVIRONMENT_BUILD");
assert.equal(err.httpStatus,409);
assert.deepEqual(JSON.parse(JSON.stringify(err.seasonRequestObservation)),
  {last_phase:"SIMC_SOURCE",evidence:{CHECK_BUILD:"VERIFIED"}});
assert(!JSON.stringify(err).includes("Secret"));
// A legacy response without the new observation stays a valid rejection.
fetch=async()=>({ok:false,status:409,json:async()=>({
  detail:{code:"LOCAL_SESSION_PRECHECK_BLOCKED",kind:"RuntimeError",
    stage:"SEASON_ENVIRONMENT_BUILD",private_path:"C:/Secret"}})});
await assert.rejects(api("/api/v1/environment/season-build",{method:"POST",payload:{}}),
  e=>e.message==="LOCAL_SESSION_PRECHECK_BLOCKED"&&e.safeStage==="SEASON_ENVIRONMENT_BUILD"&&
     e.seasonRequestObservation===null&&!JSON.stringify(e).includes("Secret"));
""")


if __name__=="__main__":unittest.main()
