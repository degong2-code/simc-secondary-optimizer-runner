"""Offline actual Chrome presentation test using the exact prior source receipt.
No new source investigation, DB2, Native or full optimizer.
"""
import json, os, pathlib, socket, subprocess, sys, tempfile, time
from urllib.request import urlopen
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import season_module_registration as registration

# Exact model objects from prior actual source-only receipts (test inputs only).
MODELS=json.loads(r'''{"old":{"schema":"season_content_module_v3","label":"omnium_talents","game_build":"12.1.7.71319","simc_revision":"04e8e41dba7876cf9853224bf74fb7f7c60a8cab","adapter":"LOCAL_ACTOR_INPUT","off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_USER_ASSUMPTION","source_evidence":[{"path":"engine/player/player.cpp","blob_sha":"dc9604b6d3849d011ebc2e18deed08b8cecb3691"},{"path":"profiles/MID2/MID2_Death_Knight_Frost.simc","blob_sha":"1d300486e23eeab2628915eb9bb99a79425529a6"},{"path":"profiles/MID2/MID2_Demon_Hunter_Devourer.simc","blob_sha":"957c23e14f7aca6951dc4e8998f65e8a96afb2d7"},{"path":"profiles/MID2/MID2_Druid_Feral.simc","blob_sha":"1ccbeb9ce7aa186a8bda97446407c846d067e19f"},{"path":"profiles/MID2/MID2_Hunter_Beast_Mastery.simc","blob_sha":"a1ebb90505f39e1d034339722e2d2d7a536db9db"}],"input_model":{"fields":[{"key":"omnium_talents","label":"omnium_talents","separator":"/","examples":["rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload","136822:1/136819:1/136817:1/136818:1/141201:1","141201:1/136821:1/136817:1/136823:1/136822:1","136822:1/136819:1/136817:1/136821:1/141294:1/141201:1/141198:1"]}]},"module_key":"local_5a1ef5c54341a4cfdecb056371db44067a75419fd63ec97ee7fc4d1ce22523f2","definition_id":"local_input_1cea6df67815dce56d832f13a3c9a5984eb8d4ce975b1406b89ebecd945ce9d3","definition_sha256":"356bf361de2792f28d9dfe47f61943df6c61a8e0ad58ad62d9c4f3dc77e46b56"},"new":{"schema":"season_content_module_v3","label":"omnium_talents","game_build":"12.1.7.71319","simc_revision":"04e8e41dba7876cf9853224bf74fb7f7c60a8cab","adapter":"LOCAL_ACTOR_INPUT","off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_USER_ASSUMPTION","source_evidence":[{"path":"engine/dbc/generated/trait_data.inc","blob_sha":"a5a0a1d1114cba09f0916aca350c480a3d658ff0"},{"path":"engine/dbc/trait_data.cpp","blob_sha":"c03a9e0c54b1464cb6b2af1b28de7eb498f3bb1c"},{"path":"engine/dbc/trait_data.hpp","blob_sha":"f91716167e3cc040c3819e29edd1003edcd8de32"},{"path":"engine/player/player.cpp","blob_sha":"dc9604b6d3849d011ebc2e18deed08b8cecb3691"},{"path":"engine/player/unique_gear.cpp","blob_sha":"cfb8d765d9f099320071013cb365c3106aeb507c"},{"path":"engine/sc_enums.hpp","blob_sha":"ea596925b10056111f9812dbd2c0a0d25cfb18bc"},{"path":"profiles/MID2/MID2_Death_Knight_Frost.simc","blob_sha":"1d300486e23eeab2628915eb9bb99a79425529a6"},{"path":"profiles/MID2/MID2_Demon_Hunter_Devourer.simc","blob_sha":"957c23e14f7aca6951dc4e8998f65e8a96afb2d7"},{"path":"profiles/MID2/MID2_Druid_Feral.simc","blob_sha":"1ccbeb9ce7aa186a8bda97446407c846d067e19f"},{"path":"profiles/MID2/MID2_Hunter_Beast_Mastery.simc","blob_sha":"a1ebb90505f39e1d034339722e2d2d7a536db9db"}],"input_model":{"fields":[{"key":"omnium_talents","label":"omnium_talents","separator":"/","examples":["rune_of_unleashed_fire/rune_of_lynxlike_reflexes/rune_of_lingering/rune_of_burning_haste/rune_of_overload","136822:1/136819:1/136817:1/136818:1/141201:1","141201:1/136821:1/136817:1/136823:1/136822:1","136822:1/136819:1/136817:1/136821:1/141294:1/141201:1/141198:1"],"structure":{"separator":"/","suffix_separator":":","groups":[{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Void-Touched Orbs","token":"136825","aliases":[]},{"label":"Rune of Unleashed Fire","token":"136822","aliases":["rune_of_unleashed_fire"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Self-Mending","token":"136819","aliases":[]},{"label":"Rune of Void-Tainted Shell","token":"136816","aliases":[]},{"label":"Rune of Lynxlike Reflexes","token":"136823","aliases":["rune_of_lynxlike_reflexes"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Lingering","token":"136817","aliases":["rune_of_lingering"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Critical Power","token":"136815","aliases":["rune_of_critical_power"]},{"label":"Rune of Burning Haste","token":"136821","aliases":["rune_of_burning_haste"]},{"label":"Rune of Masterful Cunning","token":"136818","aliases":["rune_of_masterful_cunning"]},{"label":"Rune of the Versatile Warrior","token":"136820","aliases":["rune_of_the_versatile_warrior"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Empowerment","token":"141294","aliases":["rune_of_empowerment"]}]},{"mode":"OPTIONAL_SINGLE","choices":[{"label":"Rune of Overload","token":"141201","aliases":["rune_of_overload"]},{"label":"Rune of Residual Energy","token":"141200","aliases":["rune_of_residual_energy"]},{"label":"Rune of Echoes","token":"141199","aliases":["rune_of_echoes"]}]},{"mode":"OPTIONAL_INDEPENDENT","choices":[{"label":"Rune of Critical Mass","token":"141198","aliases":["rune_of_critical_mass"]}]}],"coverage":"TRAIT_GROUPS_OBSERVED"}}]},"module_key":"local_5a1ef5c54341a4cfdecb056371db44067a75419fd63ec97ee7fc4d1ce22523f2","definition_id":"local_input_8d6089ab9d02ad9536d957fc7c6ced083e30bd4c5c6105f8392745e715aea859","definition_sha256":"fdbfb5a01361591a20e8285aa8b7f2e8fe506b0d3a713e21a2d275196774c50e"}}''')

def need(ok,code):
    if not ok:raise RuntimeError(code)

def main():
    out=ROOT/"out"/"structured-module-ui";out.mkdir(parents=True,exist_ok=True)
    report={"status":"STARTED","source_api_calls":0,"native_calls":0}
    with tempfile.TemporaryDirectory() as home:
        registry=pathlib.Path(home)/"SIMC_Secondary_Optimizer_control"/"season-module-definitions"
        old,new=MODELS["old"],MODELS["new"]
        for model in (old,new):
            content={k:v for k,v in model.items() if k!="definition_sha256"}
            got=registration.register(content,root=registry)
            need(got["definition_sha256"]==model["definition_sha256"],"SOURCE_RECEIPT_BYTES_MISMATCH")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}/"
        env={**os.environ,"HOME":home,"USERPROFILE":home,"PYTHONIOENCODING":"utf8"}
        server=subprocess.Popen([sys.executable,"-u",str(ROOT/"runner/v113_local_web_api.py"),"--port",str(port)],
            cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        driver=None
        try:
            for _ in range(120):
                need(server.poll() is None,"SERVER_EXITED")
                try:
                    with urlopen(url+"api/v1/health",timeout=1):break
                except OSError:time.sleep(.1)
            else:need(False,"SERVER_NOT_READY")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage","--window-size=1440,1000"):options.add_argument(arg)
            driver=webdriver.Chrome(options=options);driver.set_script_timeout(45)
            driver.get(url)
            # Defaults are not fully initialized merely because their list was fetched:
            # fillDefault() clears startup draft after several subsequent local GETs.
            WebDriverWait(driver,45).until(lambda d:d.execute_script(
                "return !!state.token && state.defaults.length===26 && state.pollTimer!==null && currentView==='optimizer'"))
            field=new["input_model"]["fields"][0]
            key=field["key"];value=field["examples"][1]
            ref={"definition_id":old["definition_id"],"definition_sha256":old["definition_sha256"],
                 "variant_id":"manual","manual_assignments":{key:value}}
            got=driver.execute_async_script("""
                const model=arguments[0],old=arguments[1],done=arguments[2];
                $("season-game-build").value=model.game_build;$("revision").value=model.simc_revision;
                switchView("optimizer");designSetTask("enhance");
                refreshSeasonModules().then(()=>{
                  applySelectiveDraft(planSelectiveDraft({user:{schema:"v098_target_ilevel_user_scenario_v1",season_modules:[{...old,assignments:old.manual_assignments}]}},["modules"],field("spec")));
                  document.querySelector(".season-module-section").open=true;
                  const card=document.querySelector('[data-definition-id="'+model.definition_id+'"]');
                  const root=$("season-module-list");
                  done({visible:!!card,cards:root.querySelectorAll(".season-module-card").length,
                    preserved:JSON.stringify(seasonModuleDraft())===JSON.stringify(seasonModuleReferences([old])),
                    raw:card?.querySelector(".season-source-raw textarea")?.value,
                    rawClosed:!card?.querySelector(".season-source-raw")?.open,
                    selected:[...card.querySelectorAll(".season-source-choices select")].map(x=>x.value),
                    independent:[...card.querySelectorAll(".season-source-check input")].map(x=>x.checked),
                    oldVisible:!!root.querySelector('[data-definition-id="'+old.definition_id+'"]'),
                    applyDisabled:[...card.querySelectorAll("button")].find(b=>b.textContent==="선택 적용")?.disabled});
                }).catch(e=>done({error:String(e)}));
            """,new,ref)
            report["restored"]=got
            need(not got.get("error") and got["visible"] and got["preserved"] and not got["oldVisible"] and got["raw"]==value and got["rawClosed"] and got["applyDisabled"],"OLD_RESTORE:"+str(got))
            need(len(got["selected"])==4 and len(got["independent"])==3,"CONTROL_COUNT")
            geometry=[]
            for width in (1440,1024,390):
                driver.set_window_size(width,1000)
                driver.execute_script("document.querySelector('.season-module-section').scrollIntoView({block:'center'})")
                time.sleep(.2)
                g=driver.execute_script("""
                    const card=document.querySelector('[data-definition-id="'+arguments[0]+'"]');
                    const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height};};
                    const rows=[...card.querySelectorAll(".season-source-choices>.field")];
                    const fields=rows.filter(e=>e.querySelector("select")).map(e=>({row:rect(e),label:rect(e.querySelector("label")),control:rect(e.querySelector("select"))}));
                    const ordered=rows.map(e=>({row:rect(e),index:Number(e.dataset.sourceGroupIndex),mode:e.dataset.sourceGroupMode,label:e.firstElementChild.textContent,choices:e.querySelector("select")?[...e.querySelector("select").options].slice(1).map(o=>o.value):[e.querySelector(".season-source-check span").textContent]}));
                    const checks=[...card.querySelectorAll(".season-source-check")].map(e=>({row:rect(e),input:rect(e.querySelector("input")),label:rect(e.querySelector("span"))}));
                    return {card:rect(card),fields,checks,ordered,guide:card.querySelector(".season-source-guide").textContent,viewport:innerWidth};
                """,new["definition_id"])
                need(len(g["fields"])==4 and len(g["checks"])==3 and all(x["control"]["w"]>=110 and x["control"]["right"]<=g["card"]["right"]+1 and
                    (x["label"]["right"]<=x["control"]["x"]+1 or x["label"]["bottom"]<=x["control"]["y"]+1) for x in g["fields"]), "FIELD_LAYOUT:"+str(g))
                need(all(x["input"]["right"]<=x["label"]["x"]+1 and x["label"]["right"]<=g["card"]["right"]+1 for x in g["checks"]), "CHECK_LAYOUT:"+str(g))
                expected=field["structure"]["groups"]
                need(len(g["ordered"])==len(expected) and g["guide"]=="각 항목은 선택 사항입니다.","EQUAL_OPTIONAL_ROWS")
                for i,(actual,group) in enumerate(zip(g["ordered"],expected)):
                    choices=[c["token"] for c in group["choices"]] if group["mode"]=="OPTIONAL_SINGLE" else [group["choices"][0]["label"]]
                    need(actual["index"]==i and actual["label"]==f"항목 {i+1}" and actual["mode"]==group["mode"] and actual["choices"]==choices,"SOURCE_GROUP_ORDER:"+str(actual))
                need(all(a["row"]["bottom"]<=b["row"]["y"]+1 for a,b in zip(g["ordered"],g["ordered"][1:])), "ROW_OVERLAP")
                geometry.append({"width":width,"select_min":min(x["control"]["w"] for x in g["fields"]),"checkboxes":len(g["checks"]),"source_order":[x["mode"] for x in g["ordered"]]})
                driver.save_screenshot(str(out/f"structured-{width}.png"))
            report["geometry"]=geometry
            behavior=driver.execute_script("""
                const model=arguments[0],old=arguments[1];
                const card=()=>document.querySelector('[data-definition-id="'+model.definition_id+'"]');
                const raw=()=>card().querySelector(".season-source-raw textarea");
                const button=text=>[...card().querySelectorAll("button")].find(b=>b.textContent===text);
                const first=card().querySelector(".season-source-choices select");
                const before=raw().value;
                const next=[...first.options].find(o=>o.value&&o.value!==first.value).value;
                first.value=next;first.dispatchEvent(new Event("change"));
                const edited=raw().value;
                const pending=seasonModuleDraft()[0]?.definition_id===old.definition_id;
                button("선택 적용").click();
                const migrated=seasonModuleDraft();
                const restored=raw().value===edited;
                raw().value=edited+"/unknown_entry";raw().dispatchEvent(new Event("input"));
                const unknown=card().querySelector(".season-source-raw").open&&
                  [...card().querySelectorAll(".season-source-choices select")].every(x=>x.disabled);
                setSeasonModuleDraft([old]);
                button("미사용").click();
                const off=seasonModuleDraft().length===0&&!card().querySelector("textarea");
                button("사용").click();
                const empty=raw().value==="";
                setSeasonModuleDraft([old]);
                const controls=[...card().querySelectorAll(".season-source-choices select,.season-source-check input")];
                controls.forEach(x=>{if(x.type==="checkbox")x.checked=false;else x.value="";x.dispatchEvent(new Event("change"));});
                const emptyDraft=raw().value===""&&!!button("선택 해제")&&!button("선택 해제").disabled;
                button("선택 해제").click();
                return {before,edited,next,pending,migrated,restored,unknown,off,empty,emptyDraft,clear:seasonModuleDraft().length===0};
            """,new,ref)
            report["behavior"]=behavior
            need(behavior["pending"] and behavior["restored"] and behavior["unknown"] and behavior["off"] and behavior["empty"] and behavior["emptyDraft"] and behavior["clear"],"UI_BEHAVIOR:"+str(behavior))
            need(behavior["migrated"][0]["definition_id"]==new["definition_id"] and behavior["migrated"][0]["manual_assignments"][key]==behavior["edited"],"EXPLICIT_EDIT_MIGRATION")
            need(behavior["edited"].split("/")[1:]==value.split("/")[1:] and behavior["edited"].split("/")[0]==behavior["next"],"RAW_ORDER_CHANGED")
            # Different source shapes, no historical feature name dependency.
            # This fixture tests presentation/serializer integration, not upstream discovery.
            fixture_fields=[
                {"key":"future_flag","label":"Toggle","separator":"","examples":["0","1"],"presentation":{"kind":"scalar","value_type":"boolean"}},
                {"key":"future_level","label":"Level","separator":"","examples":["+003"],"presentation":{"kind":"scalar","value_type":"integer","bounds":{"min":"0","max":"9"}}},
                {"key":"future_ratio","label":"Ratio","separator":"","examples":["2.5e-1"],"presentation":{"kind":"scalar","value_type":"decimal"}},
                {"key":"future_series","label":"Series","separator":"/","examples":["91:2/73:1"],
                 "structure":{"separator":"/","suffix_separator":":","coverage":"TRAIT_GROUPS_OBSERVED","groups":[
                    {"mode":"OPTIONAL_INDEPENDENT","position":{"row":1,"col":2},"choices":[{"token":"91","aliases":[],"label":"Effect D","selection_index":100}]},
                    {"mode":"OPTIONAL_SINGLE","position":{"row":2,"col":1},"choices":[{"token":"73","aliases":[],"label":"Effect A","selection_index":100},{"token":"74","aliases":[],"label":"Effect B","selection_index":200}]}]}},
                {"key":"future_custom","label":"Custom input","separator":"|","examples":["x:2|y:4"]}
            ]
            import hashlib
            fixture={"schema":"season_content_module_v3","module_key":"synthetic_mixed","label":"Synthetic mixed input",
                "game_build":new["game_build"],"simc_revision":new["simc_revision"],"adapter":"LOCAL_ACTOR_INPUT",
                "off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_USER_ASSUMPTION",
                "source_evidence":[{"path":"synthetic/fixture.cpp","blob_sha":"a"*40}],"input_model":{"fields":fixture_fields}}
            fixture["definition_id"]="local_input_"+hashlib.sha256(json.dumps(fixture,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
            registered=registration.register(fixture,root=registry)
            fixture["definition_sha256"]=registered["definition_sha256"]
            driver.set_window_size(1024,1000)
            mixed=driver.execute_async_script("""
                const m=arguments[0],done=arguments[1];
                refreshSeasonModules().then(()=>{
                  const root=()=>document.querySelector('[data-definition-id="'+m.definition_id+'"]');
                  const ref={definition_id:m.definition_id,definition_sha256:m.definition_sha256,variant_id:"manual",
                    manual_assignments:{future_flag:"0",future_level:"+003",future_ratio:"2.5e-1",future_series:"91:2/73:1",future_custom:"x:2|y:4"}};
                  setSeasonModuleDraft([ref]);
                  const fields=()=>[...root().querySelectorAll(".season-source-choices")];
                  const types=fields().map(x=>x.dataset.inputKind);
                  const raw=()=>[...root().querySelectorAll(".season-source-raw textarea")].map(e=>e.value);
                  const before=raw();
                  const flag=fields()[0].querySelector("select");
                  const count=fields()[1].querySelector("input");
                  const ratio=fields()[2].querySelector("input");
                  const position=[...fields()[3].querySelectorAll("[data-source-group-index]")].map(e=>[e.dataset.sourceRow,e.dataset.sourceCol]);
                  const preserved=JSON.stringify(seasonModuleDraft())===JSON.stringify(seasonModuleReferences([ref]))&&
                    flag.value==="0"&&count.value==="+003"&&ratio.value==="2.5e-1";
                  const compact=root().querySelectorAll(".season-source-guide").length===1&&
                    root().querySelectorAll(".season-source-advanced").length===1&&
                    !root().querySelector(".season-source-advanced").open&&
                    [...root().querySelectorAll('select[aria-label$="원본 예시"]')].every(x=>x.closest(".season-source-advanced"))&&
                    fields().slice(0,3).map(x=>x.querySelector(".field>label").textContent).join("|")==="Toggle|Level|Ratio";
                  flag.value="";flag.dispatchEvent(new Event("change"));
                  count.value="0";count.dispatchEvent(new Event("input"));
                  const list=fields()[3].querySelector("select");
                  list.value="74";list.dispatchEvent(new Event("change"));
                  const pending=seasonModuleDraft()[0].manual_assignments.future_flag==="0";
                  [...root().querySelectorAll("button")].find(b=>b.textContent==="선택 적용").click();
                  const applied=seasonModuleDraft()[0].manual_assignments;
                  const ratioRaw=root().querySelector('textarea[aria-label="future_ratio"]');
                  ratioRaw.value="unknown";ratioRaw.dispatchEvent(new Event("input"));
                  const fallback=ratioRaw.parentElement.open&&ratioRaw.closest(".season-source-advanced").open&&
                    fields()[2].querySelector("input").getAttribute("aria-invalid")==="true";
                  ratioRaw.value=applied.future_ratio;ratioRaw.dispatchEvent(new Event("input"));
                  ratioRaw.parentElement.open=false;ratioRaw.closest(".season-source-advanced").open=false;
                  done({types,before,position,preserved,pending,applied,fallback,compact});
                }).catch(e=>done({error:String(e)}));
            """,fixture)
            report["mixed_fixture"]=mixed
            need(not mixed.get("error") and mixed["types"]==["scalar","scalar","scalar","ordered_choices"] and
                 mixed["preserved"] and mixed["pending"] and mixed["fallback"] and mixed["compact"] and mixed["position"]==[["1","2"],["2","1"]],"MIXED_RENDER:"+str(mixed))
            expected={"future_level":"0","future_ratio":"2.5e-1","future_series":"91:2/74","future_custom":"x:2|y:4"}
            need(mixed["applied"]==expected,"MIXED_EXACT_INPUT:"+str(mixed))
            import season_module_inputs as module_inputs
            ref={k:fixture[k] for k in ("definition_id","definition_sha256")}
            ref.update(variant_id="manual",manual_assignments=mixed["applied"])
            sealed=module_inputs.resolve_choices([ref],root=registry)
            need(module_inputs.apply_profile("mage=x\n",sealed)=="mage=x\n"+"".join(k+"="+v+"\n" for k,v in sorted(expected.items())),"MIXED_SERIALIZER")
            mixed_geometry=[]
            for width in (1440,1024,390):
                driver.set_window_size(width,1150)
                g=driver.execute_script("""
                    const card=document.querySelector('[data-definition-id="'+arguments[0]+'"]');
                    card.scrollIntoView({block:"start"});window.scrollBy(0,-175);
                    const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height}};
                    const rows=[...card.querySelectorAll(".season-source-choices>.field,.season-source-raw-primary")];
                    return {card:rect(card),rows:rows.map(e=>({row:rect(e),label:rect(e.children[0]),value:rect(e.children[1])})),
                      advancedClosed:!card.querySelector(".season-source-advanced").open};
                """,fixture["definition_id"])
                need(g["advancedClosed"] and len(g["rows"])==6 and all(x["value"]["w"]>=100 and
                    x["value"]["right"]<=g["card"]["right"]+1 and
                    (x["label"]["right"]<=x["value"]["x"]+1 or x["label"]["bottom"]<=x["value"]["y"]+1)
                    for x in g["rows"]),"MIXED_GEOMETRY:"+str(g))
                need(all(a["row"]["bottom"]<=b["row"]["y"]+1 for a,b in zip(g["rows"],g["rows"][1:])),"MIXED_ROW_OVERLAP")
                mixed_geometry.append({"width":width,"rows":len(g["rows"]),"min_value_width":min(x["value"]["w"] for x in g["rows"]),"advanced_closed":True})
                time.sleep(.15)
                driver.save_screenshot(str(out/f"synthetic-mixed-{width}.png"))
            report["mixed_geometry"]=mixed_geometry
            # Historical real parser shape, synthetic tokens, exact lexical editing only.
            # No historical callback or actual game rules are registered.
            record_behavior=driver.execute_script("""
                const card=document.querySelector('[data-definition-id="'+arguments[0]+'"]');
                const raw=card.querySelector('textarea[aria-label="future_custom"]');
                const detail=[...card.querySelectorAll(".season-record-editor")].find(e=>e.querySelector('[aria-label="future_custom 구분자"]'));
                detail.closest(".season-source-advanced").open=true;
                detail.parentElement.open=true;detail.open=true;
                const sep=detail.querySelector(".season-record-delimiters");
                const btn=s=>[...detail.querySelectorAll("button")].find(e=>e.textContent===s);
                const values=()=>[...detail.querySelectorAll(".season-record-value")];
                const boundaries=()=>[...detail.querySelectorAll(".season-record-boundary")].map(x=>x.value);
                const initial="tree,91:2:0|73//74:1/";
                raw.value=initial;raw.dispatchEvent(new Event("input"));
                sep.value="/|,";btn("현재 값 분리").click();
                const parsed=values().map(x=>x.value),separators=boundaries();
                btn("수정 항목 연결").click();
                const roundtrip=raw.value===initial;
                values()[1].value="91:3:1";values()[1].dispatchEvent(new Event("input"));
                const pending=raw.value===initial;
                btn("수정 항목 연결").click();
                const edited=raw.value;
                detail.querySelector('[aria-label="항목 3 위로"]').click();
                btn("수정 항목 연결").click();
                const moved=raw.value;
                raw.value="newer:7";raw.dispatchEvent(new Event("input"));
                btn("수정 항목 연결").click();
                const stale=raw.value==="newer:7";
                sep.value="/";btn("현재 값 분리").click();btn("항목 추가").click();
                values()[1].value="new:9";values()[1].dispatchEvent(new Event("input"));
                sep.value="|";btn("구분자 통일").click();btn("수정 항목 연결").click();
                const unified=raw.value;
                // Explicit module application, not a side effect of record editor.
                const draftBefore=seasonModuleDraft()[0].manual_assignments.future_custom;
                [...card.querySelectorAll("button")].find(e=>e.textContent==="선택 적용").click();
                return {parsed,separators,roundtrip,pending,edited,moved,stale,unified,draftBefore,
                    applied:seasonModuleDraft()[0].manual_assignments.future_custom};
            """,fixture["definition_id"])
            report["record_editor"]=record_behavior
            need(record_behavior["parsed"]==["tree","91:2:0","73","","74:1",""] and
                record_behavior["separators"]==["",",","|","/","/","/"] and
                record_behavior["roundtrip"] and record_behavior["pending"] and record_behavior["stale"] and
                record_behavior["edited"]=="tree,91:3:1|73//74:1/" and
                record_behavior["moved"]=="tree,73|91:3:1//74:1/" and
                record_behavior["unified"]=="newer:7|new:9" and
                record_behavior["draftBefore"]=="x:2|y:4" and
                record_behavior["applied"]=="newer:7|new:9","LOSSLESS_RECORD_EDITOR:"+str(record_behavior))
            draft_behavior=driver.execute_async_script("""
                const definitionId=arguments[0],done=arguments[1];
                const card=()=>document.querySelector('[data-definition-id="'+definitionId+'"]');
                const raw=()=>card().querySelector('textarea[aria-label="future_custom"]');
                const before=JSON.stringify(seasonModuleDraft());
                raw().value="pending:9|next:2";raw().dispatchEvent(new Event("input"));
                let blocked=false;
                try{buildRequest();}catch(e){blocked=e.localInputCode==="USER_SEASON_MODULE_EDIT_PENDING";}
                refreshSeasonModules().then(()=>{
                  const preserved=raw().value==="pending:9|next:2";
                  const refUnchanged=JSON.stringify(seasonModuleDraft())===before;
                  const undo=[...card().querySelectorAll("button")].find(b=>b.textContent==="변경 취소"&&!b.hidden);
                  undo.click();
                  let cleared=true;
                  try{requireAppliedSeasonModuleInputs();}catch(e){cleared=false;}
                  done({blocked,preserved,refUnchanged,cleared,restored:raw().value,
                    afterUndoRef:JSON.stringify(seasonModuleDraft())===before});
                }).catch(e=>done({error:String(e)}));
            """,fixture["definition_id"])
            report["pending_draft"]=draft_behavior
            need(draft_behavior=={"blocked":True,"preserved":True,"refUnchanged":True,"cleared":True,
                "restored":"newer:7|new:9","afterUndoRef":True},"PENDING_DRAFT:"+str(draft_behavior))
            report["status"]="PASS"
        finally:
            if driver:driver.quit()
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill()
            (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
            print("STRUCTURED_UI_RECEIPT",json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":main()
