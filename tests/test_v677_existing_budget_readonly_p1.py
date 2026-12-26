"""v677: exact existing v212/v113 G/J/F/O reuse; no new SimC/Native/DB2.

The user chooses ONE independently verified original SHA. This test checks
read-only numeric budget authority and actual JS button wiring, not DPS.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as web


class ExistingBudgetReadOnlyHTTP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.app=web.create_app(root=self.root/"runs",token="fixture-local-only")
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.headers={"x-simc-local-token":"fixture-local-only",
                      "origin":"http://127.0.0.1:8765"}
        self.build="12.1.5.70961"
        self.ilevel=334
        self.sha="a"*64
        self.flask=241320
        self.oil={stat:0 for stat in web.environment_manifest.season_budget.STATS}
        docs=self.app.state.jobs.root/"_fresh_season_sources"/(
            "wago_"+self.build)/"fresh_source"
        docs.mkdir(parents=True)
        self.docs=docs
        self.installed={
            "manifest_sha256":self.sha,"game_build":self.build,
            "target_ilevel":self.ilevel,
            "official_G_reference_track":"general",
            "official_G":2850,"official_J":92,"official_F":165,
            "official_B":3107,"official_T":3107,
            "official_O":dict(self.oil),
            "official_O_physical_source":None,
            "official_F_physical_source":{
                "physical_item_id":self.flask,
                "crafting_quality":2,"F_rating":165,
                "simc_input_token":"flask_of_thalassian_resistance_2"
            }
        }
        stage_sha="b"*64
        preflight_sha="c"*64
        catalog_sha="d"*64
        self.installed.update(staged_source_environment_sha256=stage_sha,
            original_v216_preflight_sha256=preflight_sha,
            source_catalog_artifact_sha256=catalog_sha,
            original_v217_stage_receipts={})
        self.receipt=docs/("v212_installed_"+self.sha[:20]+".json")
        self.receipt.write_text(json.dumps(self.installed),encoding="utf8")
        stage_name="v212_environment_"+stage_sha[:20]+".json"
        stage_doc={"manifest_sha256":stage_sha,"game_build":self.build,
            "target_ilevel":self.ilevel,"original_v216_preflight_sha256":preflight_sha,
            "source_catalog_artifact_sha256":catalog_sha,
            "original_v217_stage_receipts":{}}
        web.stage_engine.execute_stage(
            root=docs.parent,stage_id="fresh-v212-environment-"+stage_sha[:20],
            stage_version="v212-fresh-source-environment-1",
            inputs={"manifest_sha256":stage_sha,"v216_preflight_sha256":preflight_sha},
            outputs={"environment":"fresh_source/"+stage_name},
            execute=lambda:(docs/stage_name).write_bytes(
                (web.stage_engine.canonical(stage_doc)+"\n").encode("utf8")))
        self.snapshot=docs/("v113_profile_"+self.sha[:20]+".json")
        profile={
            "schema":"v113_verified_v212_profile_source_snapshot_v1",
            "installed_manifest_sha256":self.sha,
            "source_catalog_artifact_sha256":catalog_sha,
            "environment_result":{"source_compilation":{
                "preflight_sha256":preflight_sha,
                "verified_environment_install":{"manifest_sha256":self.sha},
                "physical_gem_layout_unadmitted":{
                    "schema":"v271_user_socket_gem_layout_stage_v1",
                    "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                    "ordinary_gem_ids":[240890,240898,240906,240914],
                    "special_gem_id":None,"socket_total":4
                }
            }}
        }
        self.seal_profile(profile)
        # Synthetic source schema only. Real file SHA, canonical profile
        # bytes, v217 stage receipts and linked identity are exercised.
        patch=mock.patch.object(web.environment_manifest,
                                "verify_fresh_source_environment",return_value=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.matched={
            "environment_ready":True,"environment_installed":True,
            "installed_manifest_sha256":self.sha,
            "selected_oil_item_ids_by_hand":{},
            "G":2850,"J":92,"F":165,"O":dict(self.oil),
            "B":3107,"T":3107
        }
        self.url="/api/v1/environment/installed-budget"

    def seal_profile(self, profile):
        raw=(web.stage_engine.canonical(profile)+"\n").encode("utf8")
        sid="fresh-v113-profile-"+self.sha[:20]
        web.stage_engine.execute_stage(
            root=self.docs.parent,stage_id=sid,
            stage_version="v113-fresh-v212-profile-snapshot-1",
            inputs={"installed_manifest_sha256":self.sha,
                    "source_catalog_artifact_sha256":self.installed["source_catalog_artifact_sha256"],
                    "snapshot_sha256":web.stage_engine.digest(raw)},
            outputs={"snapshot":"fresh_source/"+self.snapshot.name},
            execute=lambda:self.snapshot.write_bytes(raw))

    def get(self,**kwargs):
        data={"game_build":self.build,"target_ilevel":self.ilevel,
              "installed_manifest_sha256":self.sha,
              "selected_flask_item_id":self.flask,
              "reference_G_track":"general"}
        data.update(kwargs)
        return self.client.get(self.url,params=data,headers=self.headers)

    def test_original_install_read_only_GJFO_T_no_native(self):
        before={p.name:p.read_bytes() for p in self.docs.iterdir()}
        def find(*args,**kwargs):
            self.assertEqual(kwargs["expected_game_build"],self.build)
            self.assertEqual(kwargs["expected_installed_manifest_sha256"],self.sha)
            self.assertEqual(kwargs["selected_oil_item_ids_by_hand"],{})
            self.assertEqual(kwargs["required_reference_G_track"],"general")
            return dict(self.matched)
        reads=[]
        original_read=pathlib.Path.read_bytes
        def count_read(path):
            if path==self.snapshot:
                reads.append(path)
            return original_read(path)
        with mock.patch.object(web.environment_build,
                               "find_verified_installed_season_environment",
                               side_effect=find), \
             mock.patch.object(web.environment_manifest,
                               "verify_fresh_installed_environment"), \
             mock.patch.object(web,
                               "_v672_verified_runtime_inputs_digest",
                               side_effect=AssertionError("NO_EQUIVALENCE_DIGEST")), \
             mock.patch.object(pathlib.Path,"read_bytes",count_read), \
             mock.patch.object(web.stage_engine,"verify_stage",
                               wraps=web.stage_engine.verify_stage) as verify, \
             mock.patch.object(web.subprocess,"Popen",
                               side_effect=AssertionError("NO_NATIVE")), \
             mock.patch.object(web.retail_build_source,"discover",
                               side_effect=AssertionError("NO_NETWORK")):
            response=self.get()
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(reads,[self.snapshot])
        self.assertEqual([c.kwargs["stage_id"] for c in verify.call_args_list],
                         ["fresh-v212-environment-"+"b"*20,
                          "fresh-v113-profile-"+self.sha[:20]])
        data=response.json()
        self.assertEqual(data["status"],"VERIFIED_EXISTING_INSTALLED_BUDGET")
        self.assertEqual((data["G"],data["J"],data["F"],data["B"],data["T"]),
                         (2850,92,165,3107,3107))
        self.assertEqual(data["O"],self.oil)
        self.assertEqual(data["installed_manifest_sha256"],self.sha)
        self.assertTrue(data["verified_saved_v113_profile"])
        self.assertFalse(data["current_retail_build_verified"])
        self.assertFalse(data["dps_optimization_started"])
        self.assertEqual(data["native_calls_now"],0)
        self.assertEqual(data["network_calls_now"],0)
        self.assertEqual(before,
                         {p.name:p.read_bytes() for p in self.docs.iterdir()},
                         "existing budget lookup cannot write to the receipt cache")

    def test_v1050_same_request_equivalence_reuses_authenticated_profile(self):
        # Real sealed fixture: verify once, then compare from the same
        # decoded snapshot. Source-stage proof and normal fresh reads remain.
        verified=web._verified_saved_profile_snapshot(
            self.docs,self.installed,self.snapshot)
        self.assertIsNotNone(verified)
        expected=web._v672_verified_runtime_inputs_digest(
            self.docs,self.installed,self.snapshot,return_component_digests=True)
        # The synthetic fixture does not provide every diagnostic field;
        # ordinary comparison digest must nevertheless be well-defined.
        ordinary=web._v672_verified_runtime_inputs_digest(
            self.docs,self.installed,self.snapshot)
        self.assertIsNotNone(ordinary)
        with mock.patch.object(web,"_verified_saved_profile_snapshot",
                side_effect=AssertionError("DUPLICATE_PROFILE_READ")), \
             mock.patch.object(web.stage_engine,"verify_stage",
                wraps=web.stage_engine.verify_stage) as verify:
            self.assertEqual(web._v672_verified_runtime_inputs_digest(
                self.docs,self.installed,self.snapshot,
                verified_profile=verified),ordinary)
            self.assertEqual(web._v672_verified_runtime_inputs_digest(
                self.docs,self.installed,self.snapshot,
                return_component_digests=True,verified_profile=verified),expected)
            self.assertTrue(all(c.kwargs["stage_id"].startswith(
                "fresh-v212-environment-") for c in verify.call_args_list))
            self.assertEqual(verify.call_count,2)
            wrong={**verified,"installed_manifest_sha256":"f"*64}
            self.assertIsNone(web._v672_verified_runtime_inputs_digest(
                self.docs,self.installed,self.snapshot,verified_profile=wrong))
        raw=self.snapshot.read_bytes()
        self.snapshot.write_bytes(raw+b" ")
        self.assertIsNone(web._v672_verified_runtime_inputs_digest(
            self.docs,self.installed,self.snapshot))

    def test_scope_stale_original_and_inconsistent_budget_all_rejected(self):
        def find(*args,**kwargs):
            return dict(self.matched)
        with mock.patch.object(web.environment_build,
                               "find_verified_installed_season_environment",
                               side_effect=find), \
             mock.patch.object(web.environment_manifest,
                               "verify_fresh_installed_environment"):
            for kwargs in ({"selected_flask_item_id":241321},
                           {"reference_G_track":"fury_dual_2h"},
                           {"game_build":"12.1.5.70575"},
                           {"target_ilevel":335},
                           {"installed_manifest_sha256":"b"*64}):
                with self.subTest(kwargs=kwargs):
                    self.assertEqual(self.get(**kwargs).status_code,409)
            self.assertEqual(self.get(game_build="bad").status_code,422)
            self.assertEqual(self.get(installed_manifest_sha256="abc").status_code,422)
            for key,value in (("official_T",3108),("official_B",3108),
                              ("official_J",93),
                              ("official_O",{**self.oil,"crit_rating":10})):
                prior=self.installed[key]
                self.installed[key]=value
                self.receipt.write_text(json.dumps(self.installed),
                                        encoding="utf8")
                with self.subTest(field=key):
                    self.assertEqual(self.get().status_code,409)
                self.installed[key]=prior
                self.receipt.write_text(json.dumps(self.installed),
                                        encoding="utf8")
        self.assertNotEqual(self.get().status_code,200,
                            "unmocked incomplete source cannot be admitted")
        self.assertNotEqual(
            self.client.get(self.url,params={"game_build":self.build},
                            headers={}).status_code,200)

    def test_missing_gem_proof_and_snapshot_stage_do_not_authorize_T(self):
        with mock.patch.object(web.environment_build,
                               "find_verified_installed_season_environment",
                               return_value=dict(self.matched)), \
             mock.patch.object(web.environment_manifest,
                               "verify_fresh_installed_environment"):
            self.assertEqual(self.get().status_code,200)
            original=self.snapshot.read_bytes()
            self.snapshot.write_bytes(original+b" ")
            changed=self.get()
            self.assertEqual(changed.status_code,409)
            self.assertEqual(changed.json()["detail"]["check"],"SAVED_PROFILE_INPUTS")
            self.snapshot.write_bytes(original)
            self.assertEqual(self.get().status_code,200)
            # A valid independently sealed but different gem layout must
            # still fail the budget's FOUR_GEM_LAYOUT check.
            profile=json.loads(original)
            profile["environment_result"]["source_compilation"][
                "physical_gem_layout_unadmitted"]["socket_total"]=5
            receipt=self.docs.parent/".stage_receipts"/(
                "fresh-v113-profile-"+self.sha[:20]+".json")
            self.snapshot.unlink()
            receipt.unlink()
            self.seal_profile(profile)
            wrong_layout=self.get()
            self.assertEqual(wrong_layout.status_code,409)
            self.assertEqual(wrong_layout.json()["detail"]["check"],"FOUR_GEM_LAYOUT")
            self.snapshot.unlink()
            self.assertEqual(self.get().status_code,409)


    def test_first_failed_original_check_code_without_native_or_paths(self):
        """One original verifier stage, not nine guessed root causes."""
        with mock.patch.object(web.subprocess,"Popen",
                               side_effect=AssertionError("NO_NATIVE")), \
             mock.patch.object(web.retail_build_source,"discover",
                               side_effect=AssertionError("NO_NETWORK")):
            invalid=self.get(game_build="not-a-build")
            self.assertEqual(invalid.status_code,422)
            self.assertEqual(invalid.json()["detail"]["check"],"SCOPE_INPUT")
            with mock.patch.object(web.environment_build,
                                   "find_verified_installed_season_environment",
                                   return_value=None):
                missing=self.get()
            self.assertEqual(missing.status_code,409)
            self.assertEqual(missing.json()["detail"]["check"],
                             "INSTALLED_ENVIRONMENT")
            with mock.patch.object(web.environment_build,
                                   "find_verified_installed_season_environment",
                                   return_value=dict(self.matched)), \
                 mock.patch.object(web.environment_manifest,
                                   "verify_fresh_installed_environment"):
                original_snapshot=self.snapshot.read_bytes()
                self.snapshot.unlink()
                missing_profile=self.get()
                self.assertEqual(missing_profile.json()["detail"]["check"],
                                 "INSTALL_OR_PROFILE_RECEIPT")
                self.snapshot.write_bytes(original_snapshot)
                wrong_flask=self.get(selected_flask_item_id=241321)
                self.assertEqual(wrong_flask.json()["detail"]["check"],
                                 "FLASK_OR_OIL_PHYSICAL_IDENTITY")
                with mock.patch.object(web,
                                       "_verified_runtime_inputs_snapshot",
                                       return_value=None):
                    mismatch=self.get()
                self.assertEqual(mismatch.json()["detail"]["check"],
                                 "SAVED_PROFILE_INPUTS")
                self.installed["official_T"]=3108
                self.receipt.write_text(json.dumps(self.installed),encoding="utf8")
                total=self.get()
                self.assertEqual(total.json()["detail"]["check"],
                                 "GJFO_TOTAL_CONSISTENCY")
                self.assertNotIn(str(self.root),total.text)
                self.assertNotIn("simc.exe",total.text)



class ExistingBudgetReadOnlyBrowser(unittest.TestCase):
    def test_actual_js_button_uses_only_exact_get_not_season_build(self):
        node=shutil.which("node")
        if node is None:
            self.skipTest("Node needed for browser JS execution")
        harness=r"""
const fs=require('fs'),assert=require('assert');
const src=fs.readFileSync(process.argv[1],'utf8');
const a=src.indexOf('async function prepareSelectedExistingEnvironment() {');
const b=src.indexOf('function optimizerNeedsSeasonPreparation() {',a);
assert(a>=0&&b>a);
function part(start,end){const i=src.indexOf(start),j=src.indexOf(end,i+1);assert(i>=0&&j>i);return src.slice(i,j);}
const nodes=Object.create(null),calls=[],notices=[];
const $=id=>(nodes[id]??={value:'',textContent:'',checked:false});
const field=id=>String($(id).value||'');
const A='a'.repeat(64),B='b'.repeat(64);
$('season-verified-budget').value=A;
$('season-game-build').value='12.1.5.70961';
$('ilevel').value='334';$('season-target-socket-count').value='4';
$('season-verified-flask').value='241320';
$('season-selected-flask-id').value='241320';
$('spec').value='mage/fire';
const O={crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0};
const report={
  schema:'v677_verified_existing_installed_budget_v1',
  status:'VERIFIED_EXISTING_INSTALLED_BUDGET',
  game_build:'12.1.5.70961',target_ilevel:334,
  installed_manifest_sha256:A,selected_flask_item_id:241320,
  reference_G_track:'general',verified_saved_v113_profile:true,
  current_retail_build_verified:false,native_calls_now:0,
  G:2850,J:92,F:165,O,B:3107,T:3107
};
const base={flask_item_id:241320,special_gem_id:null,socket_total:4,
  selected_oil_item_ids_by_hand:{},reference_G_track:'general'};
const state={
 verifiedBaseFlaskInstalls:[{installed_manifest_sha256:A,
   flask_item_id:241320,individually_verified:true}],
 oilCatalog:{schema:'v113_verified_installed_oil_loadouts_v1',
   game_build:'12.1.5.70961',target_ilevel:334,
   verified_gem_installs:[{...base,installed_manifest_sha256:A,automatic_reuse_group:A},
     {...base,installed_manifest_sha256:B,automatic_reuse_group:A}]},
 seasonGear:{installed_manifest_sha256:A},
 seasonGearTargetIlevel:334,verifiedInstalledBuildFromThisPage:null,
 verifiedExistingBudget:null
};
let oilUseIntent=false, native=0, previews=0, binds=0;
const api=async url=>{
  calls.push(url);
  assert(url.startsWith('/api/v1/environment/installed-budget?'));
  assert(url.includes('installed_manifest_sha256='+A));
  assert(url.includes('selected_flask_item_id=241320'));
  return report;
};
const seasonBuildInputScope=()=>JSON.stringify(
 ['season-game-build','ilevel','season-target-socket-count',
  'season-verified-budget','season-verified-flask','season-selected-flask-id']
 .map(id=>field(id)));
const verifiedInstalledGearScopeMatchesRun=(build,ilevel)=>
  build==='12.1.5.70961'&&ilevel===334&&
  state.seasonGear.installed_manifest_sha256===A;
const verifiedExistingBudgetScopeMatchesRun=()=>true;
const funcs=Function('state','field','$','oilUseIntent',
 'seasonBuildInputScope','api','verifiedInstalledGearScopeMatchesRun',
 'chooseInstalledFlask','verifiedExistingBudgetScopeMatchesRun',
 'updateBudgetPreview','number','setNotice','buildSeasonEnvironment',
 'valueInt','bindExactInstalledGearVariant',
 part('function selectedWeaponForm(','function syncWeaponFormChoice(')+
 part('function selectedSocketInputIssue(){','function updateSeasonSocketBreakdown() {')+
 part('function installedConsumableScopeMatches(data) {','function renderInstalledFlaskChoices')+
 part('function matchingInstalledGemVariants(','function renderVerifiedGemChoices')+
 part('async function reuseVerifiedGemVariant(','async function chooseVerifiedGem')+
 src.slice(a,b)+'\nreturn {prepareUserSelectedEnvironment};')(
 state,field,$,oilUseIntent,seasonBuildInputScope,api,
 verifiedInstalledGearScopeMatchesRun,async()=>{throw Error('NO_GEAR_REPEAT')},
 verifiedExistingBudgetScopeMatchesRun,()=>previews++,n=>String(n),
 msg=>notices.push(msg),async()=>{native++;throw Error('NO_NATIVE_BUILD');},
 id=>Number(field(id)),async args=>{assert.equal(args.sha,A);assert(args.stillMatches());binds++;return true;});
(async()=>{
 await funcs.prepareUserSelectedEnvironment();
 assert.equal(calls.length,1);
 assert.equal(native,0);
 assert.equal(previews,2);
 assert.equal(state.verifiedExistingBudget.T,3107);
 assert($('user-variant-status').textContent.includes('신규 Native 0회'));
 assert(!calls[0].includes('season-build'));
 // Explicit physical F with the already bound exact variant can reuse it.
 $('season-verified-budget').value='';
 assert(await funcs.prepareUserSelectedEnvironment());
 assert.equal(binds,1);
 // No explicit F or hidden budget selection: the active exact physical F
 // can still be resolved internally, without starting Native or a Build.
 $('season-selected-flask-id').value='';
 assert(await funcs.prepareUserSelectedEnvironment());
 assert.equal(binds,2);
 // Same F with two exact receipts and no active identity cannot be guessed
 // once the independently verified equivalence proof is unavailable.
 state.oilCatalog.verified_gem_installs.forEach(r=>delete r.automatic_reuse_group);
 $('season-selected-flask-id').value='241320';
 state.seasonGear.installed_manifest_sha256='c'.repeat(64);
 await assert.rejects(funcs.prepareUserSelectedEnvironment(),/여러 개/);
 assert.equal(native,0);
 assert.equal(calls.length,1);
 assert.equal(binds,2);
 console.log('V677_EXISTING_INSTALL_BUTTON_NATIVE0_PASS');
})().catch(e=>{console.error(e.stack||e);process.exitCode=1});
"""
        r=subprocess.run([node,"-e",harness,
                          str(ROOT/"runner/webui/app.js")],
                         cwd=ROOT,text=True,capture_output=True,timeout=20)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("V677_EXISTING_INSTALL_BUTTON_NATIVE0_PASS",r.stdout)

    def test_v763_exact_gem_variant_matches_selected_flask_oil_and_track(self):
        node=shutil.which("node")
        if node is None:self.skipTest("Node required")
        script=r"""
const fs=require("fs"),assert=require("assert");
const raw=fs.readFileSync(process.argv[1],"utf8");
const start=raw.indexOf("function matchingInstalledGemVariants(");
const end=raw.indexOf("function runeCompatibility()",start);
assert(start>=0&&end>start);
const A="a".repeat(64),B="b".repeat(64);
const base={special_gem_id:101,official_name_ko:"특수보석",socket_total:5,flask_item_id:241326,
  selected_oil_item_ids_by_hand:{},reference_G_track:"general"};
const state={seasonGear:{installed_manifest_sha256:B},
  oilCatalog:{verified_gem_installs:[
    {...base,installed_manifest_sha256:A},
    {...base,installed_manifest_sha256:B,special_gem_id:null,socket_total:4},
    {...base,installed_manifest_sha256:"c".repeat(64),flask_item_id:241327},
    {...base,installed_manifest_sha256:"d".repeat(64),reference_G_track:"fury_dual_2h"},
    {...base,installed_manifest_sha256:"e".repeat(64),selected_oil_item_ids_by_hand:{main_hand:22}}
  ]}};
const fields={"season-existing-special-gem-id":"101","season-target-socket-count":"5",
  "season-selected-flask-id":"241326","season-game-build":"12.1.5.70783",
  "ilevel":"334",spec:"paladin/retribution"};
const field=id=>fields[id]||"",valueInt=id=>Number(field(id));
let calls=[],stale=false;
const selector={options:[],value:"",
  replaceChildren(...xs){this.options=xs;this.value=xs[0]?.value||""},
  appendChild(x){this.options.push(x)}};
const $=id=>({checked:false,get value(){return fields[id]||""},
  set value(v){fields[id]=String(v)}});
const funcs=Function("state","field","valueInt","$","oilUseIntent",
 "installedConsumableScopeMatches","bindExactInstalledGearVariant",
 "document","option","updateSeasonSocketBreakdown","updateBudgetPreview","setNotice",
 raw.slice(raw.indexOf("function selectedWeaponForm("),raw.indexOf("function syncWeaponFormChoice("))+raw.slice(start,end)+"\nreturn {matchingInstalledGemVariants,reuseVerifiedGemVariant,renderVerifiedGemChoices,chooseVerifiedGem};")(
 state,field,valueInt,$,false,()=>true,
 async args=>{calls.push(args.sha);assert(args.stillMatches());return !stale;},
 {getElementById:()=>selector},(value,label)=>({value,label,dataset:{}}),()=>{},()=>{},()=>{});
(async()=>{
 assert(await funcs.reuseVerifiedGemVariant());
 assert.deepStrictEqual(calls,[A]);
 fields["season-existing-special-gem-id"]="";
 fields["season-target-socket-count"]="5";
 funcs.renderVerifiedGemChoices();
 assert(selector.options.some(x=>x.value==="gem:101"));
 fields["season-verified-special-gem"]="gem:101";
 await funcs.chooseVerifiedGem();
 assert.equal(fields["season-existing-special-gem-id"],"101");
 assert.equal(fields["season-target-socket-count"],"5");
 assert.deepStrictEqual(calls,[A,A]);
 stale=true;
 await assert.rejects(funcs.reuseVerifiedGemVariant(),/변경되었습니다/);
 stale=false;
 assert.deepStrictEqual(calls,[A,A,A]);
 fields["season-existing-special-gem-id"]="999";
 assert.strictEqual(await funcs.reuseVerifiedGemVariant(),false);
 fields["season-existing-special-gem-id"]="101";
 state.oilCatalog.verified_gem_installs.push({...base,installed_manifest_sha256:"f".repeat(64)});
 await assert.rejects(funcs.reuseVerifiedGemVariant(),/여러 개/);
 assert.equal(state.seasonGearTargetIlevel,null);
 assert.deepStrictEqual(calls,[A,A,A]);
})().catch(e=>{console.error(e.stack||e);process.exitCode=1});
"""
        result=subprocess.run([node,"-e",script,str(ROOT/"runner/webui/app.js")],
                              cwd=ROOT,capture_output=True,text=True,timeout=18)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_optimizer_and_UI_hooks_use_read_only_selected_source(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";
const O={crit_rating:0,haste_rating:0,mastery_rating:0,versatility_rating:0};
const report={schema:"v677_verified_existing_installed_budget_v1",status:"VERIFIED_EXISTING_INSTALLED_BUDGET",
 game_build:f.build,target_ilevel:334,installed_manifest_sha256:f.sha,selected_flask_item_id:241320,
 reference_G_track:"general",verified_saved_v113_profile:true,current_retail_build_verified:false,
 native_calls_now:0,G:2850,J:92,F:165,O,B:3107,T:3107};
state.verifiedBaseFlaskInstalls=[{installed_manifest_sha256:f.sha,flask_item_id:241320,individually_verified:true}];
setFields({"season-verified-budget":f.sha,"season-verified-flask":241320,"season-selected-flask-id":241320});
let response=report;
const calls=[];
api=async(path,opt)=>{calls.push([path,opt?.method||"GET"]);return response;};
refreshExistingSeasonTrinkets=async()=>{};
await emitControlEvent("user-variant-prepare-btn","click");
assert.deepEqual(calls,[["/api/v1/environment/installed-budget?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+f.sha+"&selected_flask_item_id=241320&reference_G_track=general","GET"]]);
assert.equal(state.verifiedExistingBudget,report);
assert.equal(verifiedExistingBudgetScopeMatchesRun(),true);
assert.match(node("budget-preview-total").textContent,/3,?107 rating \(검증된 설치본\)/);
node("ilevel").value="335";updateBudgetPreview();
assert.equal(verifiedExistingBudgetScopeMatchesRun(),false);
assert.match(node("budget-preview-total").textContent,/시즌 구성 검증 후 표시/);
node("ilevel").value="334";
response={...report,T:3108};
await emitControlEvent("user-variant-prepare-btn","click");
assert.equal(state.verifiedExistingBudget,null);
assert.equal(state.lastUserBlocker.technical,"EXISTING_INSTALLED_BUDGET_SCOPE_CHANGED");
assert.equal(calls.length,2);
""")

    def test_first_blocker_user_text_and_safe_codes_real_js(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const missing=describeUserBlocker({message:'EXISTING_INSTALLED_BUDGET_SOURCE_NOT_VERIFIED',
 safeCheck:'FOUR_GEM_LAYOUT',preparationStep:'BUDGET_READ',
 httpStatus:409},'environment');
assert(missing.message.includes('보석'));
assert(missing.message.includes('기존 예산 조회'));
assert(missing.message.includes('다음 조치'));
assert(missing.technical.includes('FOUR_GEM_LAYOUT'));
const unknown=describeUserBlocker({message:'LOCAL_SESSION_PRECHECK_BLOCKED',
 safeKind:'ValueError'},'optimizer');
assert(unknown.message.includes('내부 원인'));
assert(unknown.technical.includes('ValueError'));
const oil=describeUserBlocker({message:'WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED'},
 'optimizer');
assert(oil.message.includes('무기 기름'));
const b8=describeUserBlocker({message:'WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING'},
 'optimizer');
assert(b8.message.includes('정적 rating'));
const leaked=describeUserBlocker({message:'C:\\Users\\private\\secret-key'},
 'environment');
assert(!leaked.message.includes('private'));
assert(!leaked.technical.includes('private'));
""")
        html=(ROOT/"runner/webui/index.html").read_text(encoding="utf8")
        self.assertIn('id="user-variant-diagnostic"',html)
        self.assertIn('id="user-variant-diagnostic-text"',html)
        js=(ROOT/"runner/webui/app.js").read_text(encoding="utf8")
        self.assertIn("error.safeCheck=check",js)
        self.assertIn('err.preparationStep="BUDGET_READ"',js)
        self.assertIn('err.preparationStep="GEAR_BIND"',js)
        self.assertIn("state.lastUserBlocker.message",js)



if __name__=="__main__":
    unittest.main()
