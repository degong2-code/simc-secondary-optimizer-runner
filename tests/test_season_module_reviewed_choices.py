"""Focused data-driven module choice, import and replay tests. No Native."""
import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import shutil
import subprocess
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules

BUILD="12.1.7.71319"
REV="04e8e41dba7876cf9853224bf74fb7f7c60a8cab"

def fixture():
    return {"schema":modules.CHOICE_SCHEMA,"definition_id":"future_grouped_v2",
        "module_key":"future_content","label":"Future content","game_build":BUILD,
        "simc_revision":REV,"adapter":"REVIEWED_ORDERED_TOKEN_LIST",
        "off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_SOURCE_REVIEWED",
        "source_evidence":[{"path":"source.cpp","blob_sha":"1"*40}],
        "choice_model":{"option_key":"future_traits","separator":"/","supersedes":[],
        "scope_label":"Target unlocks","review_evidence":{"graph_sha256":"2"*64,
        "references":["https://example.com/source"]},"groups":[
        {"id":"a","label":"Required","required":True,"choices":[
            {"label":"First","token":"11:1"},{"label":"Second","token":"22:1"}]},
        {"id":"b","label":"Optional","required":False,"choices":[{"label":"Extra","token":"33:1"}]}]}}

class ReviewedChoices(unittest.TestCase):
    def test_grouped_selection_and_exact_import(self):
        doc=fixture()
        modules._validate(doc,doc["definition_id"])
        v=modules.variant_for(doc,"pick_2_1")
        self.assertEqual(v["assignments"],{"future_traits":"22:1/33:1"})
        self.assertEqual(modules.variant_from_assignments(doc,v["assignments"]),v)
        self.assertEqual(modules.variant_for(doc,"pick_1_0")["assignments"],{"future_traits":"11:1"})
        for bad in ("pick_0_1","pick_1_2","pick_3_0","pick_01_0","pick_1","pick_1_0_0"):
            self.assertIsNone(modules.variant_for(doc,bad))
        for bad in ("33:1/22:1","22:1/22:1","11:1/22:1","22:1/44:1","33:1"):
            self.assertIsNone(modules.variant_from_assignments(doc,{"future_traits":bad}))

    def test_reference_profile_and_replay(self):
        doc=fixture()
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            path=root/(doc["definition_id"]+".json")
            raw=json.dumps(doc).encode("utf8");path.write_bytes(raw)
            ref={"definition_id":doc["definition_id"],"definition_sha256":hashlib.sha256(raw).hexdigest(),
                 "variant_id":"pick_2_1"}
            selected=modules.resolve_choices([ref],root=root)
            self.assertEqual(modules.verify_scope(selected,BUILD,REV,root=root),selected)
            self.assertEqual(modules.apply_profile("mage=x\n",selected),"mage=x\nfuture_traits=22:1/33:1\n")
            self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")
            got=modules.import_choice("mage=x\nfuture_traits=22:1/33:1\n",definition_id=ref["definition_id"],
                 definition_sha256=ref["definition_sha256"],game_build=BUILD,revision=REV,
                 actor_keys={"mage"},root=root)
            self.assertEqual(got["choice"],ref)
            bad=copy.deepcopy(selected);bad[0]["assignments"]["future_traits"]="11:1"
            with self.assertRaises(modules.ModuleBlocked):
                modules.verify_scope(bad,BUILD,REV,root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([ref,ref],root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.apply_profile("mage=x\nfuture_traits=existing\n",selected)

    def test_manual_known_scope_accepts_exact_unregistered_values_without_preset_membership(self):
        doc=fixture()
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);path=root/(doc["definition_id"]+".json")
            raw=json.dumps(doc).encode("utf8");path.write_bytes(raw)
            scope=dict(definition_id=doc["definition_id"],definition_sha256=hashlib.sha256(raw).hexdigest(),
                       game_build=BUILD,revision=REV,actor_keys={"mage"},root=root)
            exact="33:1/99:2/11:1"
            text="mage=x\nfuture_traits="+exact+"\nthreads=99"
            self.assertIsNone(modules.import_choice(text,**scope)["choice"])
            result=modules.import_choice(text,allow_manual=True,**scope)
            self.assertEqual(result["status"],"MANUAL_OPTION_INPUT")
            ref=result["choice"]
            self.assertEqual(ref["manual_assignments"],{"future_traits":exact})
            selected=modules.resolve_choices([ref],root=root)
            self.assertEqual(modules.verify_scope(selected,BUILD,REV,root=root),selected)
            self.assertEqual(modules.apply_profile("mage=x\n",selected),"mage=x\nfuture_traits="+exact+"\n")
            for bad in ("x threads=99","x\nthreads=99","$(template)","x#comment",'"x"', "x\\"):
                with self.assertRaises(modules.ModuleBlocked):
                    modules.resolve_choices([{**ref,"manual_assignments":{"future_traits":bad}}],root=root)
            for key in ("threads","input","unknown_option"):
                with self.assertRaises(modules.ModuleBlocked):
                    modules.resolve_choices([{**ref,"manual_assignments":{key:"2"}}],root=root)
            bad=copy.deepcopy(selected);bad[0]["assignments"]["future_traits"]="11:1"
            with self.assertRaises(modules.ModuleBlocked):
                modules.verify_scope(bad,BUILD,REV,root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.verify_scope(selected,BUILD,"a"*40,root=root)
            other=modules.resolve_choices([{**ref,"manual_assignments":{"future_traits":"33:1"}}],root=root)
            self.assertNotEqual(selected,other)
            self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")

    def test_model_rejects_unsafe_keys_and_ambiguous_tokens(self):
        for field,value in (("option_key","threads"),("separator","\n")):
            doc=fixture();doc["choice_model"][field]=value
            with self.assertRaises(modules.ModuleBlocked):
                modules._validate(doc,doc["definition_id"])
        for value in ("11:1","44:1/55:1","x\nthreads=4"):
            doc=fixture();doc["choice_model"]["groups"][1]["choices"][0]["token"]=value
            with self.assertRaises(modules.ModuleBlocked):
                modules._validate(doc,doc["definition_id"])

    def test_actual_ui_keeps_old_ref_until_apply_and_off(self):
        node=shutil.which("node")
        if not node:
            self.skipTest("Node required")
        root=pathlib.Path(__file__).resolve().parents[1]
        catalog=modules.catalog(BUILD,REV)
        old=next(d for d in catalog["modules"] if d["definition_id"]=="midnight_folio_71319_04e8e41")
        new=next((d for d in catalog["modules"] if d.get("choice_model") and
                  old["definition_id"] in d["choice_model"]["supersedes"]),None)
        if new is None:
            self.skipTest("source-generated definition not yet packaged")
        oldref={"definition_id":old["definition_id"],"definition_sha256":old["definition_sha256"],
                "variant_id":"mage_fire"}
        script="const catalog="+json.dumps(catalog,ensure_ascii=True)+";const oldref="+json.dumps(oldref)+";\n"+r"""
const fixture=setupOptimizerRequestFixture();
state.seasonGear.season_build=catalog.game_build;
state.oilCatalog.game_build=catalog.game_build;
setFields({"season-game-build":catalog.game_build,revision:catalog.simc_revision,
  "season-module-intent":"[]",omnium:"source_default"});
updateBudgetPreview=()=>{};designRefreshOptimizer=()=>{};
state.lastUserBlocker=null;
seasonModuleCatalog=catalog;
const doc=catalog.modules.find(m=>m.choice_model);
const flatten=e=>[e,...e.children.flatMap(x=>x&&typeof x==="object"?flatten(x):[])];
function controls(){
  const rows=node("season-module-list").children;
  assert.equal(rows.length,1,"superseded legacy doc must not render duplicate module");
  const all=flatten(rows[0]);
  return {selects:all.filter(e=>e.tagName==="SELECT"),
    apply:all.find(e=>e.tagName==="BUTTON"&&e.textContent==="선택 적용"),
    off:all.find(e=>e.tagName==="BUTTON"&&e.textContent==="미사용")};
}
setSeasonModuleDraft([oldref]);
let c=controls();
assert.equal(c.selects.length,7);
assert.deepEqual(seasonModuleDraft(),[oldref]);
assert.equal(c.selects[0].value,"2");
assert.equal(c.selects[3].value,"4");
c.selects[0].value="0";c.selects[0].listeners.change[0]();
assert.equal(c.apply.disabled,false);
assert.deepEqual(seasonModuleDraft(),[oldref]);
c.apply.listeners.click[0]();
const partial=seasonModuleDraft()[0];
assert.equal(partial.variant_id,"manual");
assert.equal(partial.manual_assignments.omnium_talents,"136816:1/136817:1/136820:1/141201:1");
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.season_modules)),[partial]);
c=controls();assert.equal(c.selects[0].value,"0");assert.equal(c.selects[3].value,"4");
c.selects[0].value="1";c.selects[5].value="1";
c.selects[0].listeners.change[0]();
assert.equal(c.apply.disabled,false);
c.apply.listeners.click[0]();
const ref=seasonModuleDraft()[0];
assert.equal(seasonModuleDraft().length,1);
assert.equal(ref.definition_id,doc.definition_id);
assert.equal(ref.variant_id,"pick_1_2_1_4_1_1_0");
assert.equal(requireSeasonModuleChoices([ref]).length,1);
const applied=seasonModuleVariant(doc,ref.variant_id).assignments;
assert.equal(applied.omnium_talents,
  "136825:1/136816:1/136817:1/136820:1/141201:1/141294:1");
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.season_modules)),[ref]);
const saved={user:{schema:"v098_target_ilevel_user_scenario_v1",season_modules:[{...ref,assignments:applied}]}};
c=controls();assert.equal(c.selects[5].value,"1");assert.equal(c.apply.disabled,true);
c.off.listeners.click[0]();assert.deepEqual(seasonModuleDraft(),[]);
assert.equal(controls().selects.length,0);
const enable=flatten(node("season-module-list").children[0]).find(e=>e.tagName==="BUTTON"&&e.textContent==="사용");
assert(enable);enable.listeners.click[0]();assert.equal(controls().selects.length,7);
assert(!Object.hasOwn(buildRequest().controls,"season_modules"));
applySelectiveDraft(planSelectiveDraft(saved,["modules"],fixture.spec));
assert.deepEqual(seasonModuleDraft(),[ref]);
assert.equal(controls().selects[5].value,"1");
const manual={definition_id:doc.definition_id,definition_sha256:doc.definition_sha256,variant_id:"manual",
  manual_assignments:{omnium_talents:"141198:1/136822:1"}};
let calls=0;
api=async(path,opt)=>{calls++;assert(opt.payload.allow_manual);return {status:"MANUAL_OPTION_INPUT",choice:manual};};
await importSeasonModule(doc,"omnium_talents=141198:1/136822:1",true);
assert.equal(calls,1);
assert.deepEqual(seasonModuleDraft(),[manual]);
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.season_modules)),[manual]);
const savedManual={user:{schema:"v098_target_ilevel_user_scenario_v1",season_modules:[{...manual,assignments:manual.manual_assignments}]}};
controls().off.listeners.click[0]();assert.deepEqual(seasonModuleDraft(),[]);
applySelectiveDraft(planSelectiveDraft(savedManual,["modules"],fixture.spec));
assert.deepEqual(seasonModuleDraft(),[manual]);
const textarea=flatten(node("season-module-list").children[0]).find(e=>e.tagName==="TEXTAREA");
assert.equal(textarea.value,"omnium_talents=141198:1/136822:1");
node("revision").value="a".repeat(40);
renderSeasonModules();
assert.equal(seasonModuleDraft()[0].variant_id,manual.variant_id);
assert.throws(()=>requireSeasonModuleChoices(seasonModuleDraft()),/다시 확인/);
node("revision").value=catalog.simc_revision;
renderSeasonModules();
const discovery={status:"OPTION_INPUT_CANDIDATES",source_revision:catalog.simc_revision,
  game_build:catalog.game_build,examined_profiles:4,plan:{profile_count:24},candidate_count:1,
  candidates:[{option_key:"future_option",observed_values:[{operator:"=",value:"33:1/42:2"}],
    registration_evidence:[{path:"engine/player/player.cpp",line:123}]}]};
let discoveryCalls=0,resolveDiscovery;
api=async(path,opt)=>{
  discoveryCalls++;assert.equal(path,"/api/v1/season-content/inspect-source");
  assert.deepEqual(JSON.parse(JSON.stringify(opt.payload)),{game_build:catalog.game_build,
    revision:catalog.simc_revision,auto_discover:true});
  return new Promise(resolve=>{resolveDiscovery=resolve;});
};
const pending=discoverSeasonInputs();
await discoverSeasonInputs();
assert.equal(discoveryCalls,1);
assert.equal(node("season-module-discover").disabled,true);
resolveDiscovery(discovery);await pending;
assert(node("season-module-discovery-status").textContent.includes("입력 후보 1개"));
assert.equal(flatten(node("season-module-discovery-list")).find(e=>e.tagName==="TEXTAREA").value,
  "future_option=33:1/42:2");
// A finite callback observation is visible but cannot create or apply a module.
discovery.candidates.push({option_key:"future_callback",observed_values:[{operator:"=",value:"blue"}],
  registration_evidence:[{path:"engine/player/player.cpp",line:20}],local_input:{available:false},
  callback_observation:{status:"FINITE_ACTOR_ENUM_OBSERVED",admitted:false,target_member:"setting",
    source:{path:"engine/player/player.cpp"},consumer_lines:[1,19],input_model:{kind:"enum",
      choices:[{token:"blue",aliases:["azure"]},{token:"red",aliases:[]}]}}});
const callbackBefore=JSON.stringify(seasonModuleDraft());
const callbackPending=discoverSeasonInputs();resolveDiscovery(discovery);await callbackPending;
const callbackTree=flatten(node("season-module-discovery-list").children[1]);
assert(callbackTree.some(e=>e.textContent==="blue / azure"));
assert(callbackTree.some(e=>e.textContent==="red"));
assert(!callbackTree.some(e=>e.tagName==="BUTTON"&&e.textContent==="입력 모델 만들기"));
assert.equal(JSON.stringify(seasonModuleDraft()),callbackBefore);
discovery.candidates.pop();
assert.deepEqual(seasonModuleDraft(),[manual]);
assert.equal(node("season-module-discover").disabled,false);
const staleRequest=discoverSeasonInputs();
node("revision").value="a".repeat(40);renderSeasonModules();
resolveDiscovery(discovery);await staleRequest;
assert.equal(node("season-module-discovery-list").children.length,0);
assert.deepEqual(seasonModuleDraft(),[manual]);
node("revision").value=catalog.simc_revision;renderSeasonModules();
const localDoc={definition_id:"local_input_test",definition_sha256:"a".repeat(64),
  module_key:"local_future",label:"Future input",game_build:catalog.game_build,
  simc_revision:catalog.simc_revision,input_model:{fields:[{key:"future_option",label:"Sequence",
    separator:"/",examples:["33:1/42:2"]}]}};
discovery.candidates[0].local_input={available:true,separator:"/",examples:["33:1/42:2"]};
let localCalls=0;
api=async(path,opt)=>{
  if(path.endsWith("inspect-source"))return discovery;
  if(path.endsWith("register-local")){
    localCalls++;
    assert.equal(opt.payload.fields[0].key,"future_option");
    assert.equal(opt.payload.fields[0].separator,"|");
    return {status:"LOCAL_INPUT_DEFINITION_AVAILABLE",definition:localDoc};
  }
  assert(path.startsWith("/api/v1/season-content/modules?"));
  return {...catalog,status:"SOURCE_REVIEWED_MODULE_CATALOG",modules:[...catalog.modules,localDoc]};
};
await discoverSeasonInputs();
let tree=flatten(node("season-module-discovery-list"));
const modelSep=tree.find(e=>e.tagName==="SELECT");modelSep.value="|";
await tree.find(e=>e.tagName==="BUTTON"&&e.textContent==="입력 모델 만들기").listeners.click[0]();
assert.equal(localCalls,1);
assert.deepEqual(seasonModuleDraft(),[manual]); // registration is not selection
let localRow=node("season-module-list").children.find(r=>flatten(r).some(e=>e.textContent==="Future input"));
const moduleStatus=row=>row.querySelector(".lab88-module-state");
assert.equal(moduleStatus(localRow).dataset.state,"off");
assert.equal(moduleStatus(localRow).getAttribute("role"),"status");
tree=flatten(localRow);
const localInput=tree.find(e=>e.tagName==="TEXTAREA");
const examples=tree.find(e=>e.tagName==="SELECT");examples.value="1";examples.listeners.change[0]();
assert.equal(localInput.value,"33:1/42:2");
const split=tree.find(e=>e.tagName==="BUTTON"&&e.textContent==="현재 값 분리");
const join=tree.find(e=>e.tagName==="BUTTON"&&e.textContent==="수정 항목 연결");
const localSep=tree.find(e=>e.className==="season-record-delimiters");
const editor=()=>flatten(localRow);
const values=()=>editor().filter(e=>e.className==="season-record-value");
const press=label=>editor().find(e=>e.getAttribute("aria-label")===label).listeners.click[0]();
localSep.value="/";split.listeners.click[0]();
assert.equal(values().map(e=>e.value).join("|"),"33:1|42:2");
press("항목 2 위로");
values()[0].value="42:7";values()[0].listeners.input[0]();
localSep.value="|";press("구분자 통일");press("항목 추가");
values()[2].value="new:9";values()[2].listeners.input[0]();
assert.equal(localInput.value,"33:1/42:2");
join.listeners.click[0]();
assert.equal(localInput.value,"42:7|33:1|new:9");
for(const raw of ["", "a:1//b:2|", "/a|b/", "prefix,x:1|y:2:0/z", "a||b//"]){
  const records=sourceRecordSplit(raw,["/","|",","]);
  assert.equal(sourceRecordJoin(records),raw);
}
localInput.value="prefix,91:2:0|73//74:1/";
localSep.value="/|,";split.listeners.click[0]();
assert.equal(values().map(e=>e.value).join("~"),"prefix~91:2:0~73~~74:1~");
join.listeners.click[0]();
assert.equal(localInput.value,"prefix,91:2:0|73//74:1/");
values()[1].value="91:3:1";values()[1].listeners.input[0]();
localInput.value="newer:7";join.listeners.click[0]();
assert.equal(localInput.value,"newer:7"); // stale record draft cannot overwrite current raw
localInput.value="42:7|33:1|new:9";
localInput.listeners.input[0]();
assert.throws(()=>requireAppliedSeasonModuleInputs(),err=>err.localInputCode==="USER_SEASON_MODULE_EDIT_PENDING");
assert.throws(()=>buildRequest(),err=>err.localInputCode==="USER_SEASON_MODULE_EDIT_PENDING");
assert.deepEqual(seasonModuleDraft(),[manual]);
await refreshSeasonModules();
localRow=node("season-module-list").children.find(r=>flatten(r).some(e=>e.textContent==="Future input"));
assert.equal(moduleStatus(localRow).dataset.state,"pending");
tree=flatten(localRow);
assert.equal(tree.find(e=>e.tagName==="TEXTAREA").value,"42:7|33:1|new:9");
assert.deepEqual(seasonModuleDraft(),[manual]);
assert.throws(()=>requireAppliedSeasonModuleInputs(),/미적용/);
tree.find(e=>e.tagName==="BUTTON"&&e.textContent==="입력 적용").listeners.click[0]();
requireAppliedSeasonModuleInputs();
const localRef=seasonModuleDraft().find(r=>r.definition_id===localDoc.definition_id);
assert.equal(localRef.manual_assignments.future_option,"42:7|33:1|new:9");
const appliedRow=node("season-module-list").children.find(r=>flatten(r).some(e=>e.textContent==="Future input"));
assert.equal(moduleStatus(appliedRow).dataset.state,"applied");
assert.equal(seasonModuleDraft().length,2);
assert.deepEqual(JSON.parse(JSON.stringify(buildRequest().controls.season_modules)),seasonModuleDraft());
localRow=node("season-module-list").children.find(r=>flatten(r).some(e=>e.textContent==="Future input"));
tree=flatten(localRow);
const editAgain=tree.find(e=>e.tagName==="TEXTAREA");editAgain.value="unapplied:1";editAgain.listeners.input[0]();
assert.throws(()=>buildRequest(),/미적용/);
tree.find(e=>e.tagName==="BUTTON"&&e.textContent==="변경 취소").listeners.click[0]();
requireAppliedSeasonModuleInputs();
assert.equal(flatten(node("season-module-list").children.find(r=>flatten(r).some(e=>e.textContent==="Future input"))).find(e=>e.tagName==="TEXTAREA").value,"42:7|33:1|new:9");
assert.deepEqual(seasonModuleDraft().find(r=>r.definition_id===localDoc.definition_id),localRef);
const savedLocal={user:{schema:"v098_target_ilevel_user_scenario_v1",season_modules:seasonModuleDraft().map(r=>({...r,
  assignments:r.manual_assignments}))}};
setSeasonModuleDraft([]);
applySelectiveDraft(planSelectiveDraft(savedLocal,["modules"],fixture.spec));
assert.deepEqual(seasonModuleDraft().find(r=>r.definition_id===localDoc.definition_id),localRef);
let directCalls=0;
setFields({"season-local-key":"manual_future","season-local-source":"engine/player/player.cpp"});
api=async(path,opt)=>{
  if(path.endsWith("register-local")){
    directCalls++;
    assert.deepEqual(JSON.parse(JSON.stringify(opt.payload.fields)),[
      {key:"manual_future",label:"manual_future",separator:"",source_path:"engine/player/player.cpp"}]);
    return {status:"LOCAL_INPUT_DEFINITION_AVAILABLE",definition:localDoc};
  }
  assert(path.startsWith("/api/v1/season-content/modules?"));
  return {...catalog,status:"SOURCE_REVIEWED_MODULE_CATALOG",modules:[...catalog.modules,localDoc]};
};
const beforeDirect=JSON.stringify(seasonModuleDraft());
await createManualSeasonInputModel();
assert.equal(directCalls,1);
assert.equal(JSON.stringify(seasonModuleDraft()),beforeDirect);
// Automatic environment preparation owns a catalog read, not input application.
let prepareCalls=0;
api=async(path,opt)=>{
  if(path.endsWith("prepare-models")){
    prepareCalls++;assert.deepEqual(JSON.parse(JSON.stringify(opt.payload)),
      {game_build:catalog.game_build,revision:catalog.simc_revision});
    return {status:"OPTION_INPUT_CANDIDATES",scope:{game_build:catalog.game_build,
      revision:catalog.simc_revision},models:[{definition_id:localDoc.definition_id,
      definition_sha256:localDoc.definition_sha256}]};
  }
  assert(path.startsWith("/api/v1/season-content/modules?"));
  return {...catalog,status:"SOURCE_REVIEWED_MODULE_CATALOG",modules:[...catalog.modules,localDoc]};
};
const autoBefore=JSON.stringify(seasonModuleDraft());
await Promise.all([prepareSeasonModuleModels(),prepareSeasonModuleModels()]);
assert.equal(prepareCalls,1);
assert.equal(JSON.stringify(seasonModuleDraft()),autoBefore);
assert(node("season-module-list").children.every(r=>r.className==="season-module-card"));
// Distinct models may expose overlapping keys, but only effective
// assignments conflict. Never silently remove a partially overlapping model.
const multiDoc={...localDoc,definition_id:"local_input_multi",definition_sha256:"b".repeat(64),
  module_key:"local_multi",label:"Mixed source options",input_model:{fields:[
    {key:"FUTURE_OPTION",label:"Overlap",separator:"",examples:[]},
    {key:"other_setting",label:"Other",separator:"",examples:[]}]}};
seasonModuleCatalog={...seasonModuleCatalog,modules:[...seasonModuleCatalog.modules,multiDoc]};
const beforeOverlap=JSON.stringify(seasonModuleDraft());
assert.throws(()=>changeSeasonModule(multiDoc,"manual",{FUTURE_OPTION:"1",other_setting:"2"}),
  e=>e.localInputCode==="USER_SEASON_MODULE_OWNERSHIP_CONFLICT");
assert.equal(JSON.stringify(seasonModuleDraft()),beforeOverlap);
changeSeasonModule(multiDoc,"manual",{other_setting:"2"});
assert.equal(seasonModuleDraft().length,3);
assert.equal(requireSeasonModuleChoices(seasonModuleDraft()).length,3);
const conflictRef={definition_id:multiDoc.definition_id,definition_sha256:multiDoc.definition_sha256,
  variant_id:"manual",manual_assignments:{FUTURE_OPTION:"1",other_setting:"2"}};
setSeasonModuleDraft([...JSON.parse(beforeOverlap),conflictRef]);
assert.throws(()=>buildRequest(),e=>e.localInputCode==="USER_SEASON_MODULE_OWNERSHIP_CONFLICT");
changeSeasonModule(multiDoc,""); // removing one conflicting owner is allowed
assert.equal(JSON.stringify(seasonModuleDraft()),beforeOverlap);
requireSeasonModuleChoices(seasonModuleDraft());
console.log("REVIEWED_MODULE_UI_APPLY_RESTORE_OFF_PASS");
"""
        result=subprocess.run([node,str(root/"tests/webui_behavior_harness.js"),str(root/"runner/webui/app.js")],
            input=script,cwd=root,text=True,capture_output=True,timeout=30,encoding="utf8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("REVIEWED_MODULE_UI_APPLY_RESTORE_OFF_PASS",result.stdout)

    def test_v098_actual_source_composer_with_new_group_choice(self):
        # Same established synthetic environment seam as the old v1 test.
        # Actual production profile, budget, seed and replay path; no Native.
        from unittest import mock
        import v098_target_user_scenario_bootstrap as boot
        import v106_user_session_controller as sessions
        from tests.test_v287_zero_history_v222_user_budget_bridge import ZeroHistoryPreprofileUserBudget
        doc=next((d for d in modules.catalog(BUILD,REV)["modules"] if d.get("choice_model")),None)
        if doc is None:
            self.skipTest("source-generated definition not yet packaged")
        ref={"definition_id":doc["definition_id"],"definition_sha256":doc["definition_sha256"],
             "variant_id":"pick_1_2_1_4_3_1_1"}
        fx=ZeroHistoryPreprofileUserBudget()
        bundle=fx.synthetic_future_season_source_bundle()
        bundle["gear"]["season_build"]=BUILD
        bundle["tier"]["retail_build"]=BUILD
        bundle["budget"]["retail_build"]=BUILD
        bundle["settings"]["default_consumables"]["omnium_talents"]=None
        inp=fx.dynamic_season_profile_inputs(oil=False)
        inp["v216_numeric_preview"]["calculation"].update(game_build=BUILD,simc_revision=REV)
        controls=sessions.standard_controls(("mage","frost"))
        controls.update(final_T=3400,oil_hands=[])
        off=sessions.user_scenario(controls)
        on=sessions.user_scenario(dict(controls,season_modules=[ref]))
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);binary=root/"fake_simc"
            binary.write_bytes(b"OFFLINE_NOT_SIMC")
            def compose(user,name):
                with mock.patch.object(boot,"_v191_raw_gear_tier_link",return_value={}), \
                     mock.patch.object(boot,"_materialize_admitted_season_v096",
                         side_effect=lambda **kw:kw["source_only"]) as final:
                    result=boot.build(user,root/name,binary,REV,current_season_product=True,
                        season_source_bundle=bundle,season_profile_inputs=inp,season_original_source_paths={},
                        fresh_installed_environment_path=root/"synthetic-install.json")
                    final.assert_called_once()
                    return result
            a=compose(off,"off");b=compose(on,"on");c=compose(on,"replay")
            value=modules.variant_for(doc,ref["variant_id"])["assignments"]["omnium_talents"]
            line="omnium_talents="+value+"\n"
            self.assertEqual(b["profile_simc"].count(line),1)
            self.assertEqual(b["profile_simc"].replace(line,""),a["profile_simc"])
            self.assertEqual(b,c)
            self.assertEqual(a["budget_preview_unadmitted"],b["budget_preview_unadmitted"])
            for key in ("base_B","final_T","fixed_O","flask_F"):
                self.assertEqual(a["v096_typed_input_unadmitted"][key],b["v096_typed_input_unadmitted"][key])
            self.assertEqual(b["v096_typed_input_unadmitted"]["final_T"],3400)
            self.assertNotEqual(a["source_profile_sha256"],b["source_profile_sha256"])
            self.assertNotEqual(a["v096_typed_input_unadmitted"]["scenario_digest"],
                                b["v096_typed_input_unadmitted"]["scenario_digest"])
            self.assertEqual(a["v096_typed_input_unadmitted"]["adaptive_seed_plan_unadmitted"]["seed_targets_B"],
                             b["v096_typed_input_unadmitted"]["adaptive_seed_plan_unadmitted"]["seed_targets_B"])
            self.assertEqual(b["new_native_calls"],0)
            manual={**ref,"variant_id":"manual","manual_assignments":{"omnium_talents":"141198:1/136822:1"}}
            muser=sessions.user_scenario(dict(controls,season_modules=[manual]))
            m=compose(muser,"manual");replay=compose(muser,"manual_replay")
            exact="omnium_talents=141198:1/136822:1\n"
            self.assertEqual(m["profile_simc"].count(exact),1)
            self.assertEqual(m["profile_simc"].replace(exact,""),a["profile_simc"])
            self.assertEqual(m,replay)
            self.assertEqual(m["budget_preview_unadmitted"],a["budget_preview_unadmitted"])
            self.assertNotEqual(m["source_profile_sha256"],b["source_profile_sha256"])
            self.assertEqual(m["new_native_calls"],0)
            # Local model for a future option (synthetic source witness) goes
            # through the same v106/v098 route, no packaged entry or Native.
            from season_module_registration import register_local
            key="future_sequence"
            hit={"path":"engine/player/player.cpp","blob_sha":"1"*40}
            discovery={"source_revision":REV,"game_build":BUILD,"candidates":[{
                "option_key":key,"witnesses":[{"path":"profiles/sample.simc","blob_sha":"2"*40}],
                "local_input":{"available":True,"registrations":[hit],"examples":["a:1/b:2"]}}]}
            local_root=root/"local-definitions"
            new=register_local(discovery,revision=REV,game_build=BUILD,label="Future input",
                fields=[{"key":key,"label":"Sequence","separator":"/"}],root=local_root)["definition"]
            local_ref={k:new[k] for k in ("definition_id","definition_sha256")}
            local_ref.update(variant_id="manual",manual_assignments={key:"b:7/a:1"})
            with mock.patch.object(modules,"LOCAL_ROOT",local_root):
                local_user=sessions.user_scenario(dict(controls,season_modules=[local_ref]))
                d=compose(local_user,"local");e=compose(local_user,"local_replay")
                self.assertEqual(d,e)
                self.assertEqual(d["profile_simc"].replace("future_sequence=b:7/a:1\n",""),a["profile_simc"])
                self.assertEqual(d["profile_simc"].count("future_sequence=b:7/a:1\n"),1)
                self.assertEqual(d["budget_preview_unadmitted"],a["budget_preview_unadmitted"])
                self.assertNotEqual(d["source_profile_sha256"],a["source_profile_sha256"])
                self.assertEqual(d["new_native_calls"],0)

            # Exact previously observed source-generated v3 model, not a
            # hand-written trait model. Reuse immutable receipt bytes.
            actual=json.loads(r'''{"schema":"season_content_module_v3","label":"omnium_talents","game_build":"12.1.7.71319","simc_revision":"04e8e41dba7876cf9853224bf74fb7f7c60a8cab","adapter":"LOCAL_ACTOR_INPUT","off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_USER_ASSUMPTION","source_evidence":[{"path":"engine/dbc/generated/trait_data.inc","blob_sha":"a5a0a1d1114cba09f0916aca350c480a3d658ff0"},{"path":"engine/dbc/trait_data.cpp","blob_sha":"c03a9e0c54b1464cb6b2af1b28de7eb498f3bb1c"},{"path":"engine/dbc/trait_data.hpp","blob_sha":"f91716167e3cc040c3819e29edd1003edcd8de32"},{"path":"engine/player/player.cpp","blob_sha":"dc9604b6d3849d011ebc2e18deed08b8cecb3691"},{"path":"engine/player/unique_gear.cpp","blob_sha":"cfb8d765d9f099320071013cb365c3106aeb507c"},{"path":"engine/sc_enums.hpp","blob_sha":"ea596925b10056111f9812dbd2c0a0d25cfb18bc"},{"path":"profiles/MID2/MID2_Death_Knight_Frost.simc","blob_sha":"1d300486e23eeab2628915eb9bb99a79425529a6"},{"path":"profiles/MID2/MID2_Demon_Hunter_Devourer.simc","blob_sha":"957c23e14f7aca6951dc4e8998f65e8a96afb2d7"},{"path":"profiles/MID2/MID2_Druid_Feral.simc","blob_sha":"1ccbeb9ce7aa186a8bda97446407c846d067e19f"},{"path":"profiles/MID2/MID2_Hunter_Beast_Mastery.simc","blob_sha":"a1ebb90505f39e1d034339722e2d2d7a536db9db"}],"input_model":{"fields":[{"key":"omnium_talents","label":"omnium_talents","separator":"/","examples":["rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload","136822:1/136819:1/136817:1/136818:1/141201:1","141201:1/136821:1/136817:1/136823:1/136822:1","136822:1/136819:1/136817:1/136821:1/141294:1/141201:1/141198:1"],"structure":{"separator":"/","suffix_separator":":","groups":[{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Void-Touched Orbs","token":"136825","aliases":[]},{"label":"Rune of Unleashed Fire","token":"136822","aliases":["rune_of_unleashed_fire"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Self-Mending","token":"136819","aliases":[]},{"label":"Rune of Void-Tainted Shell","token":"136816","aliases":[]},{"label":"Rune of Lynxlike Reflexes","token":"136823","aliases":["rune_of_lynxlike_reflexes"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Lingering","token":"136817","aliases":["rune_of_lingering"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Critical Power","token":"136815","aliases":["rune_of_critical_power"]},{"label":"Rune of Burning Haste","token":"136821","aliases":["rune_of_burning_haste"]},{"label":"Rune of Masterful Cunning","token":"136818","aliases":["rune_of_masterful_cunning"]},{"label":"Rune of the Versatile Warrior","token":"136820","aliases":["rune_of_the_versatile_warrior"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Empowerment","token":"141294","aliases":["rune_of_empowerment"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Overload","token":"141201","aliases":["rune_of_overload"]},{"label":"Rune of Residual Energy","token":"141200","aliases":["rune_of_residual_energy"]},{"label":"Rune of Echoes","token":"141199","aliases":["rune_of_echoes"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Critical Mass","token":"141198","aliases":["rune_of_critical_mass"]}]}],"coverage":"TRAIT_GROUPS_OBSERVED"}}]},"module_key":"local_5a1ef5c54341a4cfdecb056371db44067a75419fd63ec97ee7fc4d1ce22523f2","definition_id":"local_input_8d6089ab9d02ad9536d957fc7c6ced083e30bd4c5c6105f8392745e715aea859","definition_sha256":"fdbfb5a01361591a20e8285aa8b7f2e8fe506b0d3a713e21a2d275196774c50e"}''')
            from season_module_registration import register
            definition={k:v for k,v in actual.items() if k!="definition_sha256"}
            saved=register(definition,root=local_root)
            self.assertEqual(saved["definition_sha256"],actual["definition_sha256"])
            actual_ref={k:actual[k] for k in ("definition_id","definition_sha256")}
            exact_value="136825/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload/141294"
            actual_ref.update(variant_id="manual",manual_assignments={"omnium_talents":exact_value})
            inp=fx.dynamic_season_profile_inputs(oil=True)
            inp["v216_numeric_preview"]["calculation"].update(game_build=BUILD,simc_revision=REV)
            both=dict(controls,oil_hands=["main_hand"],power_infusion=True)
            with mock.patch.object(modules,"LOCAL_ROOT",local_root):
                baseline_user=sessions.user_scenario(both)
                actual_user=sessions.user_scenario(dict(both,season_modules=[actual_ref]))
                restored=json.loads(json.dumps(actual_user))
                self.assertEqual(restored,actual_user)
                plain=compose(baseline_user,"oil_pi_off")
                applied=compose(restored,"oil_pi_on")
                exact_line="omnium_talents="+exact_value+"\n"
                self.assertEqual(applied["profile_simc"].count(exact_line),1)
                self.assertEqual(applied["profile_simc"].replace(exact_line,""),plain["profile_simc"])
                self.assertEqual(applied["profile_simc"].count("external_buffs.pool=power_infusion:120:1\n"),1)
                self.assertEqual(applied["profile_simc"].count("temporary_enchant=main_hand:thalassian_phoenix_oil_2\n"),1)
                self.assertEqual(applied["budget_preview_unadmitted"],plain["budget_preview_unadmitted"])
                budget=applied["v096_typed_input_unadmitted"]
                self.assertEqual(budget["base_B"],3367)
                self.assertEqual(budget["final_T"],3400)
                self.assertEqual(sum(budget["fixed_O"].values()),33)
                self.assertEqual(budget["scenario_digest"],applied["v096_typed_input_unadmitted"]["adaptive_seed_plan_unadmitted"]["scenario_digest"])
                self.assertNotEqual(budget["scenario_digest"],plain["v096_typed_input_unadmitted"]["scenario_digest"])
                self.assertEqual(hashlib.sha256(applied["profile_simc"].encode()).hexdigest(),applied["source_profile_sha256"])
                self.assertEqual(applied["new_native_calls"],0)

    def test_published_choice_model_if_present(self):
        # Run against actual registry only after source-derived publication.
        docs=modules.catalog(BUILD,REV)["modules"]
        old=next(d for d in docs if d["definition_id"]=="midnight_folio_71319_04e8e41")
        new=next((d for d in docs if d.get("choice_model") and
                  old["definition_id"] in d["choice_model"]["supersedes"]),None)
        if new is None:
            self.skipTest("reviewed source-generated definition not yet packaged")
        model=new["choice_model"]
        self.assertEqual(len(model["groups"]),7)
        self.assertEqual(sum(len(g["choices"]) for g in model["groups"]),15)
        for variant in old["variants"]:
            migrated=modules.variant_from_assignments(new,variant["assignments"])
            self.assertIsNotNone(migrated)
            self.assertEqual(migrated["assignments"],variant["assignments"])
        for value in ("pick_1_1_1_1_1_0_0","pick_2_3_1_4_3_1_1"):
            v=modules.variant_for(new,value)
            self.assertIsNotNone(v)
            self.assertEqual(modules.variant_from_assignments(new,v["assignments"]),v)
        self.assertNotEqual(old["definition_sha256"],new["definition_sha256"])


if __name__=="__main__":
    unittest.main()
