"""Actual Chrome + same localhost app; synthetic installed input selection.

Only browser plan/cancel/restore, no actual SimC or source admission.
"""
import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from test_ssfindout_addon_a import craft_pair, AddonAExecution
import v106_user_session_controller as ux
import sqlite3


def fixture_server(home):
    """Actual HTTP/SQLite server; only the core worker boundary is synthetic."""
    import uvicorn
    import v113_local_web_api as web
    import ssfindout_addon_a_web as addon
    app=web.create_app(root=pathlib.Path(home)/"runs",optional_web_extension=addon)
    jobs=app.state.jobs
    fixture=AddonAExecution()
    fixture.setUp()
    prepares=0
    launches=0

    def prepare(request,**kwargs):
        assert kwargs.get("defer_worker_validation") is True
        assert callable(kwargs.get("progress"))
        nonlocal prepares,launches
        prepares+=1
        launches=0
        fixture.sid=("%020x"%prepares)
        fixture.core_state("NOT_STARTED")
        folder=jobs.root/fixture.sid
        folder.mkdir(parents=True,exist_ok=True)
        (folder/"V106_SESSION_IDENTITY.json").write_text("{}",encoding="utf8")
        fixture.jobs.longrun_prepare.return_value={
            "session_id":fixture.sid,"native_attempt_ceiling_cumulative":64,
            "new_dps_native_calls":0}
        return fixture.jobs.longrun_prepare(request)

    def launch(folder,**kwargs):
        nonlocal launches
        assert folder.name==fixture.sid
        launches+=1
        if prepares==1 and launches==1:
            fixture.core_state("CHECKPOINTED",active=True,worker="RUNNING",
                               completed=2,attempts=2)
        else:
            fixture.complete_core(mean=123456.0 if prepares==1 else 123400.0,
                                  sem=100.0,T=3150)
        return {"session_id":folder.name}

    def cancel(folder):
        assert folder.name==fixture.sid
        fixture.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",
                           completed=2,attempts=2)
        return {"session_id":folder.name}

    jobs.longrun_prepare=prepare
    jobs.longrun_launch=launch
    jobs.longrun_cancel=cancel
    jobs.inputs=fixture.jobs.inputs
    jobs.is_active=fixture.jobs.is_active
    jobs.longrun_status=fixture.jobs.longrun_status
    jobs.longrun_result=fixture.jobs.longrun_result
    jobs.longrun_result_context=fixture.jobs.longrun_result_context
    try:
        uvicorn.run(app,host="127.0.0.1",port=8765,access_log=False)
    finally:
        fixture.doCleanups()


def main():
    controls=ux.standard_controls()
    controls.update(trinket_ids=[],embellishments=craft_pair(),
                    final_T=3150,power_infusion=True)
    request={"controls":controls,"binary":"fixture/simc","revision":"a"*40,
             "installed_season_game_build":"12.1.7.71319",
             "installed_manifest_sha256":"b"*64}
    url="http://127.0.0.1:8765/"
    with tempfile.TemporaryDirectory(prefix="addon-a-browser-") as home:
        env=dict(os.environ,HOME=home,USERPROFILE=home)
        server=subprocess.Popen([sys.executable,"-u",
            str(pathlib.Path(__file__).resolve()),"--fixture-server",home],
            cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        driver=None
        try:
            for _ in range(100):
                assert server.poll() is None,"server exited"
                try:
                    with urlopen(url+"api/v1/health",timeout=1) as response:
                        if response.status==200:break
                except OSError:time.sleep(.1)
            else:raise AssertionError("server not ready")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage",
                        "--window-size=1440,1000"):
                options.add_argument(arg)
            driver=webdriver.Chrome(options=options)
            wait=WebDriverWait(driver,40)
            def click(element):
                # A tall sticky rail can be only partly in the viewport after
                # scrollIntoView. Try normal scroll positions, never JS-click.
                probe="""
                    const e=arguments[0],r=e.getBoundingClientRect();
                    const l=Math.max(0,r.left),t=Math.max(0,r.top);
                    const right=Math.min(innerWidth,r.right),bottom=Math.min(innerHeight,r.bottom);
                    const hit=right>l&&bottom>t?document.elementFromPoint((l+right)/2,(t+bottom)/2):null;
                    return {ok:!!hit&&(hit===e||e.contains(hit)),rect:r.toJSON(),
                      viewport:[innerWidth,innerHeight],scrollY,hit:hit?.outerHTML.slice(0,240),
                      hidden:!!e.closest('[hidden]'),disabled:!!e.disabled};
                """
                driver.execute_script("arguments[0].scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})",element)
                for where in ("center","end","bottom"):
                    if where=="end":
                        driver.execute_script("arguments[0].scrollIntoView({block:'end',inline:'nearest',behavior:'instant'})",element)
                    elif where=="bottom":
                        driver.execute_script("window.scrollTo({top:document.scrollingElement.scrollHeight,behavior:'instant'})")
                    try:
                        WebDriverWait(driver,3).until(lambda d:d.execute_script(probe,element)["ok"])
                        element.click()
                        return
                    except TimeoutException:
                        continue
                raise AssertionError("Actual click target unreachable: "+json.dumps(
                    driver.execute_script(probe,element),ensure_ascii=False))
            def ready():
                wait.until(lambda d:d.execute_script(
                    "return !!state.token&&state.pollTimer!==null&&!state.busy"))
                driver.execute_script("switchView('optimizer')")
                p=wait.until(lambda d:d.find_element(By.ID,"addon-a-panel"))
                return p
            driver.get(url)
            panel=ready()
            # The base mode must expose the saved-campaign entry without
            # enabling a new search or replacing the ordinary Start action.
            assert not driver.find_elements(By.ID,"addon-a-open")
            assert driver.execute_script("return !!document.querySelector('#view-history #addon-a-panel')")
            assert driver.find_element(By.ID,"start-btn").is_displayed()
            assert not driver.find_element(By.CSS_SELECTOR,".lab65-plan-actions").is_displayed()
            # Fresh UI defaults are compatible with default automatic flask.
            # The legacy field-absence and details/action fallback are checked
            # below after explicitly selecting those modes.
            assert driver.execute_script("return $('execution-parallel-workers').value")=="4"
            # The actual startup path must not let the remembered inactive
            # session overwrite new-calculation defaults. Only the two saved
            # session GET responses are synthetic; the page reload is real.
            remembered="a"*20
            past={"user":{"character":{"class":"warlock","spec":"destruction","race":"dwarf","talents":""},
                    "target":{"ilevel":334,"final_T":None},"trinkets":[{"item_id":270175},{"item_id":270173}],
                    "combat":{"targets":1,"duration_seconds":300,"raid_buffs":True,"vary_combat_length_pct":0},
                    "oil_hands":[],"special_items":[],"embellishments":[]},
                  "binary":"fixture/old-simc","revision":"1234567","static_cache":"fixture/old.json"}
            override=driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument",{"source":"""
                (()=>{const past="""+json.dumps(past)+""",id="""+json.dumps(remembered)+""";
                  const original=window.fetch;
                  window.fetch=(url,options)=>{const path=String(url);
                    const base='/api/v1/sessions/'+id;
                    if(path===base+'/inputs')return Promise.resolve(new Response(JSON.stringify(past)));
                    if(path===base+'/longrun/status')return Promise.resolve(new Response(JSON.stringify({
                      enabled:true,active:false,result_ready:false,progress:{status:'NOT_STARTED'}})));
                    return original(url,options);
                  };
                })();
            """})["identifier"]
            driver.execute_script("localStorage.setItem('simc_secondary_session_id',arguments[0])",remembered)
            driver.refresh()
            wait.until(lambda d:d.execute_script("return state.session===arguments[0]&&field('execution-report-mode')==='lean'&&field('joint-flask-auto')==='auto'",remembered))
            assert driver.execute_script("return [field('spec'),field('combat-variation'),field('execution-method-choice'),field('execution-parallel-workers')]")==["warlock/destruction","20","cubic24:64","4"]
            # Explicit restore is still exact, including the old manual flask.
            restored=driver.execute_async_script("const done=arguments[arguments.length-1];restore(arguments[0]).then(()=>done(true),e=>done(e.message))",remembered)
            assert restored is True,restored
            assert driver.execute_script("return [field('combat-variation'),field('execution-report-mode'),field('joint-flask-auto')]")==["0","legacy","locked"]
            driver.execute_script("localStorage.removeItem('simc_secondary_session_id')")
            driver.execute_cdp_cmd("Page.removeScriptToEvaluateOnNewDocument",{"identifier":override})
            driver.refresh()
            panel=ready()
            driver.execute_script("designSetTask('enhance')")
            assert driver.find_element(By.ID,"addon-a-search-gems").is_displayed()
            assert driver.find_element(By.ID,"addon-a-search-potions").is_displayed()
            Select(driver.find_element(By.ID,"joint-flask-auto")).select_by_value("locked")
            assert driver.find_element(By.ID,"joint-flask-manual").is_displayed()
            assert driver.execute_script("return $('joint-flask-manual').parentElement === $('joint-flask-auto').closest('.env-grid-cell') && $('joint-flask-manual').getBoundingClientRect().width >= $('joint-flask-auto').getBoundingClientRect().width")
            Select(driver.find_element(By.ID,"joint-flask-auto")).select_by_value("auto")
            assert not driver.find_element(By.ID,"joint-flask-manual").is_displayed()
            driver.execute_script("designSetTask('character')")
            print("APPROVED_STARTUP_DEFAULTS_AND_CONSUMABLE_CONTROL_LAYOUT_CHROME_PASS")
            # Fresh connection may not have full revision / >=4 CPUs yet.
            # Make only the synthetic capacity boundary available for request readback.
            driver.execute_script("""
                state.parallelContract='native_result_validated_v2';state.parallelCpuCapacity=8;
                $('revision').value='a'.repeat(40);syncParallelRevisionAvailability();
            """)
            assert driver.execute_script("return readExecutionReviewControls()")=={
                "report_options":{"report_details":False,"collect_action_sequence":False},
                "research_profileset_group_size":64,"research_cubic24":True,"research_parallel_workers":4}
            assert driver.execute_script("return readCombatExecutionControls()")=={
                "vary_combat_length_pct":20,"fixed_time":True}
            assert Select(driver.find_element(By.ID,"joint-flask-auto")).first_selected_option.get_attribute("value")=="auto"
            review=driver.find_element(By.ID,"execution-review-settings")
            assert review.is_displayed()
            def report_mode(target):
                driver.execute_script("designSetTask('character')")
                Select(driver.find_element(By.ID,"execution-report-mode")).select_by_value(target)
                assert driver.execute_script("return $('execution-report-mode').value")==target
            def search_mode(target):
                Select(driver.find_element(By.ID,"execution-method-choice")).select_by_value(target)
                assert driver.execute_script("return $('execution-method-choice').value")==target
            def read_controls():
                return driver.execute_script("return readExecutionReviewControls()")
            def conflict():
                return driver.execute_script("""
                    try{readExecutionReviewControls();return null;}
                    catch(e){return e.localInputCode;}
                """)
            def consent(approve,title):
                dialog=wait.until(lambda d:d.find_element(By.CSS_SELECTOR,"dialog.lab118-consent[open]"))
                assert title in dialog.text,dialog.text
                facts=dialog.text
                click(dialog.find_element(By.CSS_SELECTOR,".lab118-actions .primary" if approve else ".lab118-actions button:not(.primary)"))
                return facts
            # The approved Lab213 projection keeps hidden serialized owners,
            # with visible report/method selections and an explicit conflict
            # instead of silently changing the saved batch/worker intent.
            assert not driver.find_element(By.ID,"execution-profileset-size").is_displayed()
            assert not driver.find_element(By.ID,"execution-search-method").is_displayed()
            report_mode("lean")
            search_mode("legacy:14")
            lean={"report_options":{"report_details":False,"collect_action_sequence":False},
                  "research_profileset_group_size":14}
            assert read_controls()==lean
            report_mode("details")
            assert conflict()=="EXECUTION_SETTINGS_CONFLICT"
            assert driver.find_element(By.ID,"execution-setting-conflict").is_displayed()
            assert driver.execute_script("return $('execution-profileset-size').value")=="14"
            search_mode("legacy:0")
            assert read_controls()=={"report_options":{"report_details":True,"collect_action_sequence":False}}
            report_mode("full")
            assert read_controls()=={"report_options":{"report_details":True,"collect_action_sequence":True}}
            report_mode("legacy")
            assert read_controls()=={}
            restored={**lean,"research_profileset_group_size":4}
            driver.execute_script("setExecutionReviewControls(arguments[0])",restored)
            assert read_controls()==restored
            assert driver.execute_script("return $('execution-method-choice').value")=="legacy:4"
            driver.execute_script("setExecutionReviewControls({})")
            assert read_controls()=={}
            report_mode("lean")
            search_mode("legacy:14")
            assert read_controls()==lean
            search_mode("legacy:64")
            assert read_controls()=={**lean,"research_profileset_group_size":64}
            search_mode("cubic24:64")
            cubic={**lean,"research_profileset_group_size":64,"research_cubic24":True}
            assert read_controls()==cubic
            search_mode("legacy:14")
            assert read_controls()==lean
            driver.execute_script("setExecutionReviewControls(arguments[0])",cubic)
            assert read_controls()==cubic
            report_mode("details")
            assert conflict()=="EXECUTION_SETTINGS_CONFLICT"
            assert driver.execute_script("return $('execution-method-choice').value")=="cubic24:64"
            click(driver.find_element(By.ID,"execution-use-lean"))
            assert read_controls()==cubic
            search_mode("legacy:14")
            assert read_controls()==lean
            print("PERF23_CUBIC24_UI_ROUNDTRIP_PASS",flush=True)
            controls.update(read_controls())
            print("LAB155_EXECUTION_CONTROLS_BROWSER_PASS",flush=True)
            # Actual ordinary flask dropdown starts auto; exercise explicit
            # fixed/auto/fixed choices before the existing synthetic campaign.
            driver.execute_script("designSetTask('enhance')")
            toggle=Select(driver.find_element(By.ID,"joint-flask-auto"))
            assert toggle.first_selected_option.get_attribute("value")=="auto"
            assert not driver.find_element(By.ID,"joint-flask-manual").is_displayed()
            toggle.select_by_value("locked")
            assert driver.find_element(By.ID,"joint-flask-manual").is_displayed()
            assert driver.execute_script("return jointIntentForControls({embellishments:[]})") is None
            toggle.select_by_value("auto")
            assert not driver.find_element(By.ID,"joint-flask-manual").is_displayed()
            assert driver.execute_script("return jointIntentForControls({embellishments:[]})")=={
                "flask":"auto","crafted":{}}
            toggle.select_by_value("locked")
            assert driver.execute_script("return jointIntentForControls({embellishments:[]})") is None
            driver.execute_script("designSetTask('character')")
            print("JOINT_ORDINARY_FLASK_ACTUAL_CHROME_PASS Native=0",flush=True)
            # Exact existing season selection ownership is tested elsewhere.
            # Here supply a synthetic catalogue and typed request, while the
            # actual addon browser code, API, token and SQLite are unchanged.
            driver.execute_script("""
                const request=arguments[0];
                window.addonConfirms=[];
                const originalConsent=requestCalculationConsent118;
                requestCalculationConsent118=opts=>{window.addonConfirms.push(opts);return originalConsent(opts);};
                state.seasonGear={...state.seasonGear,season_build:'12.1.7.71319',
                  choices:{...state.seasonGear?.choices,trinket:[11,22,33].map(item_id=>
                    ({item_id,name:'Fixture '+item_id}))}};
                window.addonBuildArgs=null;window.addonPreparationCalls=[];
                // Synthetic installed-source boundary only. Execute the shared
                // production preparation dispatcher before the typed fixture.
                validateOptimizerPreparationInput=()=>{};
                window.addonPreparationHalt=false;window.addonPreparationWait=null;
                prepareSeasonBeforeOptimizerStart=async (go,args)=>{window.addonPreparationCalls.push([go,args]);if(window.addonPreparationWait)await window.addonPreparationWait;return window.addonPreparationHalt;};
                const actualApi=api;window.addonApiCalls=[];
                api=async (path,opts)=>{if(path.startsWith("/api/v1/addon-a"))window.addonApiCalls.push([path,opts?.method||"GET"]);return actualApi(path,opts);};
                prepareMissingCraftedDefault=async()=>{};
                retrySelectedCommonOptionCatalogBeforeStart=async()=>{};
                repairSelectedOptionalBeforeStart=async()=>{};
                buildRequest=(args)=>{window.addonBuildArgs=args;return request;};
                window.setAddonTrinkets=(a,b)=>{
                  for(const [id,v] of [['trinket1',a],['trinket2',b]]){
                    const el=document.getElementById(id);
                    el.replaceChildren(option(v,'Fixture '+v));el.value=String(v);
                  }
                };
                setAddonTrinkets(11,22);
            """,request)
            # New independent axes: real pointer clicks and actual draft
            # candidate count, synthetic verified-menu boundary only.
            driver.execute_script("""
                window.originalGemCandidates=matchingInstalledGemVariants;
                window.originalGemIntentNames=gemIntentNames;
                window.originalConsumableOptions=state.options;
                const pot=$('potion');
                window.originalPotionNodes=[...pot.options];
                window.originalPotionValue=pot.value;
                window.originalSocketCount=field('season-target-socket-count');
                matchingInstalledGemVariants=()=>[
                  {special_gem_id:null,installed_manifest_sha256:'a'.repeat(64),socket_total:5}];
                gemIntentNames=()=>new Map([[123,{name:'Fixture Source-only Gem'}]]);
                const tokens=['source_default','fixture_potion',...Array.from({length:10},(_,i)=>'fixture_potion_'+i)];
                state.options={...state.options,current_season_product_choices:{
                  ...state.options?.current_season_product_choices,potion:tokens}};
                pot.replaceChildren(...tokens.map((token,i)=>option(token,'Fixture Potion '+i)));
                $('season-target-socket-count').value='5';
                designSetTask('enhance');
            """)
            assert driver.find_element(By.ID,"addon-a-search-gems").is_displayed()
            assert driver.find_element(By.ID,"addon-a-search-potions").is_displayed()
            assert not driver.find_elements(By.ID,"addon-a-consumables")
            # Both modes use the same native/source control and the same
            # already-visible searchable input. Opening menus must not move
            # the bottom of the consumable grid, even with many candidates.
            before=driver.execute_script("return [field('season-verified-special-gem'),field('potion')]")
            bounds=lambda:driver.execute_script("""
                const pane=document.querySelector('#design-task-enhance .env-input-grid');
                const row=$('choice-potion');
                return {grid:pane.getBoundingClientRect().height,
                  field:row.getBoundingClientRect().width};
            """)
            closed_layout=bounds()
            click(driver.find_element(By.ID,"addon-a-search-gems"))
            click(driver.find_element(By.ID,"addon-a-search-potions"))
            active_layout=bounds()
            assert active_layout["grid"]<=closed_layout["grid"]+2,(closed_layout,active_layout)
            assert active_layout["field"]==closed_layout["field"],(closed_layout,active_layout)
            for field_id in ["season-verified-special-gem","potion"]:
                input_id="choice-"+field_id
                menu_id=input_id+"-results"
                menu=driver.find_element(By.ID,menu_id)
                assert menu.get_attribute("aria-multiselectable")=="true"
                assert not menu.is_displayed()
                # Actual pointer click on the original search field.
                click(driver.find_element(By.ID,input_id))
                assert menu.is_displayed()
                assert bounds()["grid"]==active_layout["grid"],"dropdown expanded grid"
                candidates=driver.find_elements(By.CSS_SELECTOR,f"#{menu_id} .choice-result")
                assert len(candidates)==(12 if field_id=="potion" else 2),candidates
                if field_id=="potion":
                    assert driver.execute_script("const m=arguments[0];return m.scrollHeight>m.clientHeight&&m.getBoundingClientRect().height<=247",menu)
                click(candidates[0])
                assert menu.is_displayed(),"multi-selection closed on first click"
                assert driver.find_elements(By.CSS_SELECTOR,f"#{menu_id} .choice-result")[0].get_attribute("aria-selected")=="true"
                click(driver.find_elements(By.CSS_SELECTOR,f"#{menu_id} .choice-result")[1])
                assert menu.is_displayed()
                assert len(driver.find_elements(By.CSS_SELECTOR,f'#{menu_id} [aria-selected="true"]'))==2
                driver.find_element(By.ID,input_id).send_keys("\ue00c") # Escape closes the overlay
                assert not menu.is_displayed()
                assert driver.find_element(By.ID,input_id).get_attribute("value")=="2개 선택"
            assert driver.execute_script("return $('addon-a-mode').value")=="consumables"
            assert "최대 4개" in driver.execute_script("return document.querySelector('.lab83-draft').textContent")
            assert driver.execute_script("return window.addonApiCalls")==[]
            assert driver.execute_script("return [field('trinket1'),field('trinket2')]")==["11","22"]
            assert driver.execute_script("return [field('season-verified-special-gem'),field('potion')]")==before
            for field_id in ["season-verified-special-gem","potion"]:
                input_id="choice-"+field_id
                menu_id=input_id+"-results"
                click(driver.find_element(By.ID,input_id))
                for index in range(2):
                    click(driver.find_elements(By.CSS_SELECTOR,f"#{menu_id} .choice-result")[index])
                driver.find_element(By.ID,input_id).send_keys("\ue00c")
            click(driver.find_element(By.ID,"addon-a-search-gems"))
            click(driver.find_element(By.ID,"addon-a-search-potions"))
            assert driver.execute_script("return [field('season-verified-special-gem'),field('potion')]")==before
            for field_id in ["season-verified-special-gem","potion"]:
                assert driver.find_element(By.ID,"choice-"+field_id+"-results").get_attribute("aria-multiselectable") is None
            assert bounds()["grid"]==closed_layout["grid"],(bounds(),closed_layout)
            driver.execute_script("""
                matchingInstalledGemVariants=window.originalGemCandidates;
                gemIntentNames=window.originalGemIntentNames;
                state.options=window.originalConsumableOptions;
                $('potion').replaceChildren(...window.originalPotionNodes);
                $('potion').value=window.originalPotionValue;
                $('season-target-socket-count').value=window.originalSocketCount;
                designSetTask('character');
            """)
            print("ADDON_A_CONSUMABLE_AXES_ACTUAL_CHROME_PASS candidates=4 Native=0",flush=True)
            # Lab90: toggle the real shared gear catalogue, seeded once from
            # the two ordinary slots. Select a third item without changing them.
            click(driver.find_element(By.ID,"lab65-search-trinkets"))
            assert not driver.find_elements(By.ID,"addon-a-open")
            assert not driver.find_element(By.ID,"start-btn").is_displayed()
            assert driver.find_element(By.CSS_SELECTOR,".lab65-plan-actions").is_displayed()
            card=wait.until(lambda d:d.find_element(By.CSS_SELECTOR,
                '#equipment-trinket-grid [data-addon-candidate][data-item-id="33"]'))
            click(card)
            lock=driver.find_element(By.CSS_SELECTOR,"input[aria-label='Fixture 33 고정']")
            click(lock)
            assert lock.is_selected()
            assert driver.execute_script("return [field('trinket1'),field('trinket2')]")==["11","22"]
            primary=driver.find_element(By.ID,"addon-a-create")
            assert primary.text=="최적 조합 찾기"
            assert primary.find_element(By.XPATH,"ancestor::div[contains(@class, 'lab65-plan-actions')]")
            assert not driver.find_elements(By.XPATH,"//button[normalize-space()='조합 계획 만들기' or normalize-space()='탐색 계획 확인']")
            driver.execute_script("window.addonPreparationHalt=true;window.addonPreparationWait=new Promise(r=>window.releaseAddonPrep=r)")
            click(primary)
            wait.until(lambda d:"시즌 환경 확인 및 준비" in d.find_element(By.ID,"addon-a-rail-notice").text)
            assert not primary.is_enabled() and primary.text=="준비 중…"
            assert driver.execute_script("return window.addonApiCalls")==[]
            driver.execute_script("window.releaseAddonPrep()")
            wait.until(lambda d:"계산은 시작하지 않았습니다" in d.find_element(By.ID,"addon-a-rail-notice").text)
            wait.until(lambda d:primary.is_enabled())
            assert driver.execute_script("return window.addonConfirms")==[]
            driver.execute_script("""
                window.addonPreparationHalt=false;window.addonPreparationWait=null;window.addonPreparationCalls=[];
            """)
            click(primary)
            facts=consent(False,"조합 계산 시작")
            assert "계산 대상" in facts and "2개" in facts and "경량" in facts,facts
            wait.until(lambda d:"계산 시작 취소" in d.execute_script("return document.getElementById('addon-a-status').textContent"))
            assert driver.find_element(By.ID,"addon-a-panel").get_dom_attribute("open") is not None
            prompts=driver.execute_script("return window.addonConfirms")
            assert len(prompts)==1 and ["계산 대상","2개"] in prompts[0]["facts"],prompts
            assert driver.execute_script("return window.addonApiCalls")==[["/api/v1/addon-a/campaigns","POST"]]
            assert "계산 시작 취소" in driver.find_element(By.ID,"addon-a-rail-notice").text
            assert driver.execute_script("return window.addonBuildArgs")=={
                "searchTrinkets":True,"searchCrafts":False}
            assert driver.execute_script("return window.addonPreparationCalls")==[[True,{"searchTrinkets":True,"searchCrafts":False}]]
            # API persisted the exact candidate and all fixed controls.
            files=list(pathlib.Path(home).rglob("campaign.sqlite3"))
            assert len(files)==1,files
            with sqlite3.connect(files[0]) as db:
                rows=[json.loads(r[0]) for r in db.execute(
                    "SELECT plan FROM candidates ORDER BY ordinal")]
            assert len(rows)==2
            assert [p["controls"]["trinket_ids"] for p in rows]==[[11,33],[22,33]]
            for plan in rows:
                expected=copy.deepcopy(controls)
                expected["trinket_ids"]=plan["controls"]["trinket_ids"]
                assert plan["start_request"]["controls"]==expected
                assert plan["locks"]["trinket_ids"]==[33]
            key=files[0].parent.name
            click(driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=history]"))
            click(driver.find_element(By.ID,"addon-a-cancel"))
            wait.until(lambda d:"일시 중지" in d.find_element(By.ID,"addon-a-status").text)
            assert driver.execute_script("""
                return performance.getEntriesByType('resource').filter(e=>
                  e.name.includes('/advance')||e.name.includes('/longrun/start')).length
            """)==0
            # New one-action entry: explicit consent starts the existing driver
            # exactly once, with no second confirmation or manual plan button.
            click(driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=optimizer]"))
            click(driver.find_element(By.ID,"addon-a-create"))
            consent(True,"조합 계산 시작")
            wait.until(lambda d:d.execute_script("return currentView==='results'"))
            wait.until(lambda d:"2 / 64" in d.find_element(By.ID,"lab160-count").text)
            assert "Fixture 11" in driver.find_element(By.ID,"lab160-combination-items").text
            click(driver.find_element(By.ID,"lab160-back"))
            wait.until(lambda d:"계산 중 1" in d.execute_script("return document.getElementById('addon-a-status').textContent"))
            # Active polls expose real core counts without rebuilding locked
            # input/catalog DOM. Check two more real HTTP polls.
            wait.until(lambda d:"2 / 64" in d.find_element(By.CSS_SELECTOR,
                ".lab83-progress").text)
            # Real HTTP active snapshot is rendered as a full-plan position
            # and an accessible committed-case bar, not an elapsed-time ETA.
            assert driver.execute_script("""
                const root=document.querySelector('.lab83-progress');
                const bar=root.querySelector('.lab83-case-track');
                return root.querySelector('.lab83-current').textContent.includes('1 / 2') &&
                  bar?.getAttribute('role')==='progressbar' &&
                  bar.getAttribute('aria-valuenow')==='2' &&
                  bar.getAttribute('aria-valuemax')==='64' &&
                  bar.firstChild.style.flexBasis==='3.125%';
            """)
            # Exercise exact captured 2/4 shape and zero/full/invalid counts
            # through the same production renderer (no extra network/Native).
            assert driver.execute_script("""
                const root=document.createElement('div');
                const snapshot={counts:{ACTIVE:1,PENDING:1,EXCLUDED:2},
                  current:{ordinal:2,state:'ACTIVE'},paused:false};
                const draw=(completed,attempts,budget)=>renderAddonProgress83(root,{
                  snapshot:{...snapshot,current:{...snapshot.current,native_progress:{
                    completed_cases:completed,native_attempts:attempts,
                    native_budget:budget,worker_running:true}}},
                  planned:4,driving:true});
                for(const n of [0,32,64]){
                  draw(n,n,64);
                  const bar=root.querySelector('.lab83-case-track');
                  if(!root.querySelector('.lab83-current').textContent.includes('2 / 4')||
                     !root.textContent.includes('0 / 2개')||
                     bar.getAttribute('aria-valuenow')!==String(n)||
                     bar.firstChild.style.flexBasis!==String(n/64*100)+'%')return false;
                }
                draw(65,65,64);
                if(root.querySelector('.lab83-case-track'))return false;
                renderAddonProgress83(root,{snapshot,planned:4,driving:true});
                if(root.querySelector('.lab83-case-track'))return false;
                renderAddonProgress83(root,{snapshot:{counts:{COMPLETE:2,EXCLUDED:2},
                  current:null,paused:false},planned:4});
                return root.dataset.tone==='complete'&&root.textContent.includes('조합 계산 완료');
            """)
            print("ADDON_A_PLAN_POSITION_CASE_PROGRESS_BAR_PASS Native=0")
            before=driver.execute_script("""
                window.savedDraftRail=document.querySelector('.lab83-draft').firstChild;
                window.savedCraftCatalog=document.querySelector('.lab67-craft-catalog').firstChild;
                return performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/advance')).length;
            """)
            wait.until(lambda d:d.execute_script("""
                return performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/advance')).length;
            """)>=before+2)
            assert driver.execute_script("""
                return window.savedDraftRail===document.querySelector('.lab83-draft').firstChild &&
                    window.savedCraftCatalog===document.querySelector('.lab67-craft-catalog').firstChild;
            """)
            print("ADDON_A_ACTIVE_POLL_LIVE_CORE_COUNTS_NO_DRAFT_REBUILD_PASS")
            prompts=driver.execute_script("return window.addonConfirms")
            assert len(prompts)==2 and ["계산 대상","2개"] in prompts[1]["facts"],prompts
            second=[p for p in pathlib.Path(home).rglob("campaign.sqlite3") if p!=files[0]]
            assert len(second)==1,second
            files=second;key=files[0].parent.name
            click(driver.find_element(By.ID,"addon-a-rail-stop"))
            click(driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=history]"))
            wait.until(lambda d:"일시 중지" in d.find_element(By.ID,"addon-a-status").text)
            wait.until(lambda d:d.find_element(By.ID,"addon-a-run").is_enabled())
            with sqlite3.connect(files[0]) as db:
                saved=db.execute("SELECT session_id FROM candidates WHERE ordinal=1").fetchone()[0]
                assert saved=="00000000000000000001"
                assert db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=="1"
            driver.refresh()
            panel=ready()
            assert not driver.find_element(By.ID,"lab65-search-trinkets").is_selected()
            assert not driver.find_element(By.ID,"lab65-search-crafts").is_selected()
            assert driver.find_element(By.ID,"start-btn").is_displayed()
            assert not driver.find_element(By.CSS_SELECTOR,".lab65-plan-actions").is_displayed()
            click(driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=history]"))
            click(driver.find_element(By.CSS_SELECTOR,"#addon-a-panel > summary"))
            wait.until(lambda d:d.find_element(By.ID,"addon-a-panel").get_dom_attribute("open") is not None)
            wait.until(lambda d:d.execute_script("""
                const e=document.getElementById("addon-a-restore");
                return !e.disabled&&Array.from(e.options).some(o=>o.value===arguments[0]);
            """,key))
            Select(driver.find_element(By.ID,"addon-a-restore")).select_by_value(key)
            wait.until(lambda d:"일시 중지" in d.find_element(By.ID,"addon-a-status").text)
            assert driver.execute_script("""
                return performance.getEntriesByType('resource').filter(e=>
                  e.name.includes('/advance')||e.name.includes('/longrun/start')).length
            """)==0
            print("ADDON_A_ACTUAL_CHROME_ONE_ACTION_CONSENT_DECLINE_START_CANCEL_RESTORE_PASS candidates=2 Native=0")
            # Same browser, actual saved campaign and HTTP advance. Core
            # outcomes are injected at LocalJobs, not fabricated by the UI.
            click(driver.find_element(By.ID,"addon-a-run"))
            consent(True,"조합 계산 재개")
            wait.until(lambda d:len(d.find_elements(By.CSS_SELECTOR,
                "#addon-a-result-panel .lab82-row:not(.lab82-head)"))==2)
            with sqlite3.connect(files[0]) as db:
                complete=db.execute("SELECT state,session_id FROM candidates ORDER BY ordinal").fetchall()
                assert complete==[("COMPLETE",saved),("COMPLETE","00000000000000000002")]
            wait.until(lambda d:not d.find_element(By.ID,"addon-a-cancel").is_enabled())
            assert not driver.find_element(By.ID,"addon-a-run").is_enabled()
            # Natural terminal campaign completion opens results without
            # an extra click; an individual completed row never does.
            wait.until(lambda d:d.find_element(By.ID,"addon-a-result-panel").is_displayed())
            assert driver.execute_script("return currentView==='results'")
            text=driver.find_element(By.ID,"addon-a-result-panel").text
            assert "123,456" in text and "123,400" in text and "합계 3,150 rating" in text,text
            assert "명목 95% 미확정" in text and "관측 1순위" in text,text
            assert "NaN" not in text,text
            # Use the last fixture session (the actual mock core owner).
            click(driver.find_element(By.CSS_SELECTOR,
                "#addon-a-result-panel button[aria-label='조합 2 상세 결과']"))
            wait.until(lambda d:d.execute_script("""
                const p=document.getElementById('result-panel');
                const h=document.querySelector('.topbar');
                const y=p.getBoundingClientRect().top;
                return state.viewedSession==='00000000000000000002' &&
                    !document.getElementById('filled-result').hidden &&
                    y>=h.getBoundingClientRect().bottom-2 && y<=h.getBoundingClientRect().bottom+60;
            """))
            assert "123,400" in driver.find_element(By.ID,"dps").text
            print("ADDON_A_ACTUAL_CHROME_AUTO_RESULT_DETAIL_SCROLL_PASS Native=0")
            # Completed comparison should remain readable after viewport
            # change; no new job or automatic resume.
            driver.set_window_size(390,844)
            wait.until(lambda d:d.execute_script("return innerWidth<=500"))
            assert driver.find_element(By.ID,"addon-a-result-panel").is_displayed()
            print("ADDON_A_ACTUAL_CHROME_ACTIVE_CANCEL_RESUME_RESULT_PASS synthetic_core=1 Native=0")
            # Shared-slot input model: one physical template per slot, effect
            # selection and pinning independently. Actual UI -> HTTP -> SQLite;
            # the season catalogue and preparation boundary remain synthetic.
            driver.set_window_size(1440,1000)
            click(driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=optimizer]"))
            shared_request=copy.deepcopy(request)
            shared_request["controls"]["trinket_ids"]=[11,22]
            shared_request["controls"]["embellishments"]=[]
            driver.execute_script("""
                const req=arguments[0], spec='paladin/retribution';
                const el=document.getElementById('spec');
                el.replaceChildren(option(spec,'Fixture Retribution'));el.value=spec;
                document.getElementById('ilevel').value='334';
                for(const e of document.querySelectorAll('#crafted-rows [data-field],#special-rows [data-field]'))e.value='';
                const family=classArmor.paladin;
                state.seasonGear={...state.seasonGear,season_build:'12.1.7.71319',
                  choices:{...state.seasonGear?.choices,
                    selectable_stat_craft:[
                      {item_id:101,name:'Fixture Wrist',slot_hint:'wrists',class_id:4,subclass_id:family},
                      {item_id:100,name:'Fixture Alternative Wrist',slot_hint:'wrists',class_id:4,subclass_id:family},
                      {item_id:102,name:'Fixture Feet',slot_hint:'feet',class_id:4,subclass_id:family}]},
                  embellishments:{
                    test_effect:{name:'Shared A',slots:['wrists','feet']},
                    other_effect:{name:'Shared B',slots:['wrists','feet']},
                    only_wrists:{name:'Wrist Only',slots:['wrists']}}};
                window.sharedConsent=[];
                const originalConsent=requestCalculationConsent118;
                requestCalculationConsent118=opts=>{window.sharedConsent.push(opts);return originalConsent(opts);};
                validateOptimizerPreparationInput=()=>{};
                prepareSeasonBeforeOptimizerStart=async()=>false;
                prepareMissingCraftedDefault=async()=>{};
                retrySelectedCommonOptionCatalogBeforeStart=async()=>{};
                repairSelectedOptionalBeforeStart=async()=>{};
                buildRequest=()=>req;
            """,shared_request)
            click(driver.find_element(By.ID,"lab65-search-crafts"))
            assert not driver.find_element(By.ID,"addon-a-auto-craft-stats").is_displayed()
            for slot,item in [("wrists","101"),("feet","102")]:
                Select(driver.find_element(By.ID,"addon-a-shared-slot")).select_by_value(slot)
                click(driver.find_element(By.XPATH,"//*[@id='addon-a-shared-crafts']//button[normalize-space()='부위 추가']"))
                template=driver.find_element(By.CSS_SELECTOR,f'[data-shared-slot="{slot}"]')
                if slot=="wrists":
                    auto=Select(driver.find_element(By.ID,"addon-a-auto-craft-stats"))
                    assert auto.first_selected_option.get_attribute("value")=="auto"
                    auto.select_by_value("locked")
                gear=Select(template.find_element(By.CSS_SELECTOR,'[data-field="item_id"]'))
                assert gear.first_selected_option.get_attribute("value")=={"wrists":"100","feet":"102"}[slot]
                # The exact automatic representative can be overridden;
                # the serialized source and later refresh retain that ID.
                if slot=="wrists":gear.select_by_value(item)
                level=template.find_element(By.CSS_SELECTOR,'[data-field="ilevel"]')
                level.send_keys("334")
                Select(template.find_element(By.CSS_SELECTOR,'[data-field="stat_a"]')).select_by_value("mastery")
                Select(template.find_element(By.CSS_SELECTOR,'[data-field="stat_b"]')).select_by_value("haste")
            for token in ["test_effect","other_effect","only_wrists"]:
                click(driver.find_element(By.CSS_SELECTOR,f'button[data-craft-token="{token}"]'))
            assert len(driver.find_elements(By.CSS_SELECTOR,"[data-shared-slot]"))==2
            assert not driver.find_elements(By.CSS_SELECTOR,"[data-draft-id]")
            click(driver.find_element(By.CSS_SELECTOR,'button[aria-label="Shared A 효과 고정"]'))
            primary=driver.find_element(By.ID,"addon-a-create")
            wait.until(lambda d:primary.is_enabled())
            old_paths=set(pathlib.Path(home).rglob("campaign.sqlite3"))
            click(primary)
            consent(False,"조합 계산 시작")
            wait.until(lambda d:len(d.execute_script("return window.sharedConsent"))==1)
            wait.until(lambda d:"계산 시작 취소" in d.execute_script("return document.getElementById('addon-a-status').textContent"))
            new_paths=set(pathlib.Path(home).rglob("campaign.sqlite3"))-old_paths
            assert len(new_paths)==1,new_paths
            with sqlite3.connect(new_paths.pop()) as db:
                plans=[json.loads(x[0]) for x in db.execute("SELECT plan FROM candidates ORDER BY ordinal")]
            valid=[p for p in plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
            # Source-free synthetic fixture: structural plan only, no Native.
            assert len(valid)==4,plans
            assignments={tuple(sorted((r["slot"],r["options"]["embellishment"])
                                      for r in p["controls"]["embellishments"])) for p in valid}
            assert assignments=={
                (("feet","test_effect"),("wrists","test_effect")),
                (("feet","other_effect"),("wrists","test_effect")),
                (("feet","test_effect"),("wrists","other_effect")),
                (("feet","test_effect"),("wrists","only_wrists"))},assignments
            for p in valid:
                assert p["locks"]["effect_tokens"]==["test_effect"]
                assert p["locks"]["embellishments"]==[]
                assert p["controls"]["trinket_ids"]==[11,22]
                for r in p["controls"]["embellishments"]:
                    assert r["item_id"]=={"wrists":101,"feet":102}[r["slot"]]
                    assert r["ilevel"]==334 and r["options"]["crafted_stats"]=="49/36"
            print("ADDON_A_SHARED_SLOT_EFFECT_POOL_ACTUAL_CHROME_PASS physical_assignments=4 Native=0")
            # Exercise the new real visible toggle and resulting per-child
            # intent through the same HTTP/SQLite planner. No DPS is started.
            driver.execute_script("""
                window.jointRequest=arguments[0];
                window.jointRequest.controls.report_options={report_details:false,collect_action_sequence:false};
                window.jointRequest.controls.research_profileset_group_size=64;
                window.jointRequest.controls.research_cubic24=true;
                buildRequest=()=>window.jointRequest;
            """,copy.deepcopy(shared_request))
            auto=Select(driver.find_element(By.ID,"addon-a-auto-craft-stats"))
            assert auto.first_selected_option.get_attribute("value")=="locked"
            auto.select_by_value("auto")
            assert auto.first_selected_option.get_attribute("value")=="auto"
            assert all(not el.is_displayed() for el in driver.find_elements(By.CSS_SELECTOR,
                '#addon-a-shared-crafts [data-field="stat_a"],#addon-a-shared-crafts [data-field="stat_b"]'))
            old_paths=set(pathlib.Path(home).rglob("campaign.sqlite3"))
            click(primary)
            consent(False,"조합 계산 시작")
            wait.until(lambda d:len(d.execute_script("return window.sharedConsent"))==2)
            wait.until(lambda d:"계산 시작 취소" in d.execute_script("return document.getElementById('addon-a-status').textContent"))
            new_paths=set(pathlib.Path(home).rglob("campaign.sqlite3"))-old_paths
            assert len(new_paths)==1
            with sqlite3.connect(new_paths.pop()) as db:
                joint_plans=[json.loads(x[0]) for x in db.execute("SELECT plan FROM candidates ORDER BY ordinal")]
            valid_joint=[p for p in joint_plans if p["status"]=="PENDING_CORE_SOURCE_VALIDATION"]
            assert len(valid_joint)==4
            for p in valid_joint:
                assert p["controls"]["joint_static_intent"]=={"flask":"locked","crafted":{
                    r["slot"]:"auto" for r in p["controls"]["embellishments"]}}
            auto.select_by_value("locked")
            assert auto.first_selected_option.get_attribute("value")=="locked"
            print("JOINT_ADDON_A_AUTO_CRAFT_ACTUAL_CHROME_PASS physical_assignments=4 Native=0",flush=True)
            # Distinct-slot preview counts include possible 0/1 rows only as
            # an upper bound. With A pinned here: 4 pairs + 2 single rows.
            assert "최대 6조합" in driver.find_element(By.CSS_SELECTOR,
                ".lab67-craft-count").text
            # Responsive shared template fields must fit their card, with no
            # horizontal overflow or hidden selected input on a narrow view.
            for width in (1440,1024,390):
                driver.set_window_size(width,1000)
                wait.until(lambda d:d.execute_script(
                    "return Math.abs(innerWidth-arguments[0])<20",width))
                dimensions=driver.execute_script("""
                    return [...document.querySelectorAll('#addon-a-shared-crafts [data-shared-slot]')].map(c=>{
                      const rect=c.getBoundingClientRect();
                      return {width:rect.width,fields:[...c.querySelectorAll('.lab-shared-fields input,.lab-shared-fields select')].map(e=>{
                        const r=e.getBoundingClientRect();
                        return {width:r.width,inside:r.left>=rect.left-1&&r.right<=rect.right+1};
                      })};
                    })
                """)
                assert len(dimensions)==2 and all(
                    c["width"]>0 and len(c["fields"])==4 and
                    all(f["inside"] and f["width"]>0 for f in c["fields"])
                    for c in dimensions),dimensions
            driver.set_window_size(1440,1000)
            # Both fixed and auto plans above were explicitly declined.
            # The following invalid-source/conflict checks must add neither
            # a consent nor a new saved campaign.
            consent_before_invalid=driver.execute_script("return window.sharedConsent.length")
            assert consent_before_invalid==2,consent_before_invalid
            paths_before_invalid=set(pathlib.Path(home).rglob("campaign.sqlite3"))
            # Same-season source refresh: retain the exact now-missing wrist
            # ID visibly, do not quietly choose the newly available ID.
            driver.execute_script("""
                window.savedSharedGear=state.seasonGear;
                state.seasonGear={...state.seasonGear,choices:{...state.seasonGear.choices,
                  selectable_stat_craft:state.seasonGear.choices.selectable_stat_craft.map(
                    r=>r.item_id===101?{...r,item_id:109,name:'Replacement Wrist'}:r)}};
                designAddonATrinketView.refreshCraft();
            """)
            wrist=driver.find_element(By.CSS_SELECTOR,'[data-shared-slot="wrists"] [data-field="item_id"]')
            assert wrist.get_attribute("value")=="101"
            assert "원본 확인 필요" in Select(wrist).first_selected_option.text
            assert not primary.is_enabled()
            driver.execute_script("state.seasonGear=window.savedSharedGear;designAddonATrinketView.refreshCraft()")
            wait.until(lambda d:primary.is_enabled())
            # A fixed physical conflict introduced after template selection
            # must be visible before any POST. Fixture sets the common form
            # field (source boundary); the production UI owns the warning.
            driver.execute_script("""
                const row=document.querySelector('#special-rows .gear-row');
                const slot=row.querySelector('[data-field="slot"]'),item=row.querySelector('[data-field="item_id"]');
                for(const [e,v] of [[slot,'wrists'],[item,'888']]){
                  if(e.tagName==='SELECT'&&![...e.options].some(o=>o.value===v))e.append(option(v,v));
                  e.value=v;
                }
                designAddonATrinketView.refreshCraft();
            """)
            assert not primary.is_enabled()
            assert "부위 충돌" in driver.find_element(By.CSS_SELECTOR,
                '[data-shared-slot="wrists"]').text
            consent_after_invalid=driver.execute_script("return window.sharedConsent.length")
            assert consent_after_invalid==consent_before_invalid,(consent_before_invalid,consent_after_invalid)
            assert set(pathlib.Path(home).rglob("campaign.sqlite3"))==paths_before_invalid
            print("ADDON_A_SHARED_SLOT_PREVIEW_LAYOUT_SOURCE_DRIFT_CONFLICT_PASS widths=1440/1024/390 Native=0")


        finally:
            if driver is not None:driver.quit()
            server.terminate()
            try:server.wait(timeout=10)
            except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--fixture-server":
        fixture_server(sys.argv[2])
    else:main()
