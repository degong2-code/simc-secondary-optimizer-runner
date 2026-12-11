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
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from test_ssfindout_addon_a import craft_pair
import v106_user_session_controller as ux
import sqlite3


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
            str(ROOT/"addons/ssfindout_addon_a_web.py"),"--port","8765"],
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
                driver.execute_script("arguments[0].scrollIntoView({block:'center',inline:'nearest'})",element)
                wait.until(lambda d:d.execute_script("""
                    const e=arguments[0],r=e.getBoundingClientRect();
                    const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                    return hit&&(hit===e||e.contains(hit));
                """,element))
                element.click()
            def ready():
                wait.until(lambda d:d.execute_script(
                    "return !!state.token&&state.pollTimer!==null&&!state.busy"))
                driver.execute_script("switchView('optimizer')")
                p=wait.until(lambda d:d.find_element(By.ID,"addon-a-panel"))
                if p.get_attribute("open") is None:click(p.find_element(By.TAG_NAME,"summary"))
                wait.until(lambda d:d.find_element(By.ID,"addon-a-create").is_enabled())
                return p
            driver.get(url)
            panel=ready()
            # Exact existing season selection ownership is tested elsewhere.
            # Here supply a synthetic catalogue and typed request, while the
            # actual addon browser code, API, token and SQLite are unchanged.
            driver.execute_script("""
                const request=arguments[0];
                window.confirm=()=>true;
                state.seasonGear={...state.seasonGear,season_build:'12.1.7.71319',
                  choices:{...state.seasonGear?.choices,trinket:[11,22,33].map(item_id=>
                    ({item_id,name:'Fixture '+item_id}))}};
                window.addonBuildArgs=null;
                buildRequest=(args)=>{window.addonBuildArgs=args;return request;};
                window.setAddonTrinkets=(a,b)=>{
                  for(const [id,v] of [['trinket1',a],['trinket2',b]]){
                    const el=document.getElementById(id);
                    el.replaceChildren(option(v,'Fixture '+v));el.value=String(v);
                  }
                };
                setAddonTrinkets(11,22);
            """,request)
            Select(driver.find_element(By.ID,"addon-a-mode")).select_by_value("trinkets")
            add=panel.find_element(By.XPATH,".//button[normalize-space()='현재 선택한 장신구 추가']")
            click(add)
            driver.execute_script("setAddonTrinkets(22,33)")
            click(add)
            lock=panel.find_element(By.CSS_SELECTOR,"input[aria-label='Fixture 33 고정']")
            click(lock)
            assert lock.is_selected()
            click(driver.find_element(By.ID,"addon-a-create"))
            wait.until(lambda d:"대기 2" in d.find_element(By.ID,"addon-a-status").text)
            assert driver.execute_script("return window.addonBuildArgs")=={
                "searchTrinkets":True,"searchCrafts":False}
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
            click(driver.find_element(By.ID,"addon-a-cancel"))
            wait.until(lambda d:"일시 중지" in d.find_element(By.ID,"addon-a-status").text)
            assert driver.execute_script("""
                return performance.getEntriesByType('resource').filter(e=>
                  e.name.includes('/advance')||e.name.includes('/longrun/start')).length
            """)==0
            driver.refresh()
            panel=ready()
            restore=Select(driver.find_element(By.ID,"addon-a-restore"))
            wait.until(lambda d:any(o.get_attribute("value")==key for o in restore.options))
            restore.select_by_value(key)
            wait.until(lambda d:"일시 중지" in d.find_element(By.ID,"addon-a-status").text)
            assert driver.execute_script("""
                return performance.getEntriesByType('resource').filter(e=>
                  e.name.includes('/advance')||e.name.includes('/longrun/start')).length
            """)==0
            print("ADDON_A_ACTUAL_CHROME_PLAN_CANCEL_RESTORE_PASS candidates=2 Native=0")
        finally:
            if driver is not None:driver.quit()
            server.terminate()
            try:server.wait(timeout=10)
            except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=="__main__":main()
