#!/usr/bin/env python3
"""v181: real Windows Python/HTTP process launched FROM the extracted beta ZIP.

No mocked server, no GUI clicks and NO SimC Native. Exercises 3 current
season user plans and restored identities over actual loopback port.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import venv
import zipfile

def need(ok,why):
    if not ok:raise RuntimeError("V181_"+why)

def http(base,path,*,token=None,payload=None,extra=None,timeout=7):
    headers={"Accept":"application/json"}
    if token:headers["x-simc-local-token"]=token
    if payload is not None:
        headers["Content-Type"]="application/json"
        body=json.dumps(payload,ensure_ascii=False).encode("utf8")
    else:body=None
    headers.update(extra or {})
    request=urllib.request.Request(base+path,data=body,headers=headers,
                                   method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(request,timeout=timeout) as response:
            raw=response.read()
            return response.status,(json.loads(raw) if path.startswith("/api/") else raw)
    except urllib.error.HTTPError as exc:
        raw=exc.read()
        try:content=json.loads(raw)
        except ValueError:content=raw.decode("utf8","replace")
        return exc.code,content

def check_existing_user_runtime(root,work):
    """Real extracted easy-start --check with a pre-existing user runtime.

    The Python executable is functional but neither py nor python is on
    the supplied PATH. The package must not attempt setup or touch user
    data. Sentinels are byte-preservation fixtures, not valid Native evidence.
    """
    home=work/"existing-user-home"
    local=work/"existing-user-appdata"
    app_home=home/"SIMC_Secondary_Optimizer"
    envpath=local/"SIMC_Secondary_Optimizer"/"web-python"
    # CI already installed the exact test dependencies; no pip or download.
    venv.create(str(envpath),system_site_packages=True,with_pip=False)
    python=envpath/"Scripts"/"python.exe"
    cfg=envpath/"pyvenv.cfg"
    need(python.is_file() and cfg.is_file(),"V859_EXISTING_RUNTIME_MISSING")
    fixture={
        app_home/"simc-managed"/"versions"/"existing"/"simc.exe":
            b"PREVIOUS_BINARY_SENTINEL_DO_NOT_RUN",
        app_home/"simc-user-connection.json":b"PREVIOUS_CONNECTION_SENTINEL",
        app_home/"runs"/"_fresh_season_sources"/"previous.json":
            b"PREVIOUS_ENVIRONMENT_SENTINEL",
        app_home/"runs"/("a"*20)/"V106_USER_RESULT.json":
            b"PREVIOUS_RESULT_SENTINEL",
        app_home/"runs"/("a"*20)/"generated"/"simc_results"/"previous.json":
            b"PREVIOUS_CACHE_SENTINEL",
    }
    for path,raw in fixture.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    def state():
        return {p.relative_to(app_home).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                for p in app_home.rglob("*") if p.is_file()}
    before=state()
    old_cfg=cfg.read_bytes()
    system32=pathlib.Path(os.environ["SystemRoot"])/"System32"
    isolated_program_files=work/"empty-program-files"
    isolated_program_files.mkdir()
    env={**os.environ,"HOME":str(home),"USERPROFILE":str(home),
         "LOCALAPPDATA":str(local),"ProgramFiles":str(isolated_program_files),
         "PATH":str(system32),"PYTHONDONTWRITEBYTECODE":"1",
         "PYTHONIOENCODING":"utf-8"}
    # Prove the new process actually lacks the normal discovery route.
    for name in ("py","python"):
        located=subprocess.run([str(system32/"where.exe"),name],
            cwd=root,env=env,capture_output=True,timeout=10)
        need(located.returncode!=0,"V859_TEST_SYSTEM_PYTHON_STILL_DISCOVERABLE:"+name)
    checked=subprocess.run([str(system32/"cmd.exe"),"/d","/c",
                            str(root/"START_HERE_AUTO_SETUP_AND_RUN.bat"),"--check"],
        cwd=root,env=env,stdin=subprocess.DEVNULL,capture_output=True,
        text=True,encoding="utf8",errors="replace",timeout=35)
    need(checked.returncode==0 and
         "[READY] Local Python environment is working." in checked.stdout and
         all(marker not in checked.stdout for marker in ("[SETUP]","[PYTHON]","[START]")),
         "V859_EXISTING_RUNTIME_REUSE_FAILED:"+checked.stdout[-800:])
    need(state()==before and cfg.read_bytes()==old_cfg,
         "V859_EXISTING_USER_FILES_CHANGED")
    print("V859_EXTRACTED_EASY_START_EXISTING_RUNTIME_NO_PATH_PASS",
          "preserved_files",len(before),"native 0","pip 0",flush=True)


def check_local_input_model(base,token,origin,root,work):
    """Opt-in real source -> extracted HTTP registry, no CLI or game DB2.

    Exact previously investigated source is the witness; no survey repetition.
    New local definition is distinct from existing packaged presets.
    """
    from urllib.parse import urlencode
    scope={"revision":"04e8e41dba7876cf9853224bf74fb7f7c60a8cab",
           "game_build":"12.1.7.71319"}
    path="/api/v1/season-content/register-local"
    key="omnium_talents"
    query="/api/v1/season-content/modules?"+urlencode(scope)
    st,catalog=http(base,query,token=token)
    need(st==200,"LOCAL_INPUT_PACKAGED_CATALOG:"+str(catalog)[:400])
    original={d["definition_id"]:d["definition_sha256"] for d in catalog["modules"]}
    need(len(original)>=2 and not any(k.startswith("local_input_") for k in original),
         "LOCAL_INPUT_COLD_REGISTRY")
    payload={**scope,"label":"Local exact input smoke",
             "fields":[{"key":key,"label":"Exact input","separator":"/",
                        "source_path":"engine/player/player.cpp"}]}
    st,_=http(base,path,payload=payload,extra=origin)
    need(st==403,"LOCAL_INPUT_AUTH_REQUIRED")
    st,got=http(base,path,token=token,payload=payload,extra=origin,timeout=150)
    need(st==200 and got.get("registration_status")=="REGISTERED",
         "LOCAL_INPUT_REAL_SOURCE_REGISTRATION:"+str(got)[:800])
    doc=got["definition"]
    need(doc["schema"]=="season_content_module_v3" and
         doc["static_CHMV_policy"]=="NO_STATIC_DELTA_USER_ASSUMPTION" and
         doc["input_model"]["fields"][0]["examples"]==[] and
         doc["source_evidence"]==[{"path":"engine/player/player.cpp",
            "blob_sha":"dc9604b6d3849d011ebc2e18deed08b8cecb3691"}],
         "LOCAL_INPUT_SOURCE_OR_MODEL_DRIFT")
    home=work/"empty-home"
    saved=home/"SIMC_Secondary_Optimizer_control"/"season-module-definitions"/(doc["definition_id"]+".json")
    raw=saved.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==doc["definition_sha256"],"LOCAL_INPUT_DISK_IDENTITY")
    value="141198:1/136822:1"
    import_payload={**scope,"definition_id":doc["definition_id"],
        "definition_sha256":doc["definition_sha256"],"profile_text":"mage=x\n"+key+"="+value}
    expected={k:doc[k] for k in ("definition_id","definition_sha256")}
    expected.update(variant_id="manual",manual_assignments={key:value})
    def recheck(current_token):
        st,current=http(base,query,token=current_token)
        need(st==200 and doc in current["modules"],"LOCAL_INPUT_RESTART_CATALOG")
        actual={d["definition_id"]:d["definition_sha256"] for d in current["modules"]
                if not d["definition_id"].startswith("local_input_")}
        need(actual==original and saved.read_bytes()==raw,"LOCAL_INPUT_RESTART_BYTES")
        st,imported=http(base,"/api/v1/season-content/import-module",
                          token=current_token,payload=import_payload,extra=origin)
        need(st==200 and imported.get("choice")==expected,
             "LOCAL_INPUT_RESTART_EXACT_IMPORT:"+str(imported)[:400])
    recheck(token)
    # Use extracted runtime modules, not checkout modules, to check how the
    # same HTTP choice enters the real session contract and profile serializer.
    script="""import json,sys
sys.path.insert(0,'runner')
import v106_user_session_controller as sessions
import season_module_inputs as modules
ref=json.loads(sys.stdin.read())
controls=sessions.standard_controls(("mage","frost"))
controls.update(final_T=3400,oil_hands=[],season_modules=[ref])
user=sessions.user_scenario(controls)
verified=modules.verify_scope(user['season_modules'],'12.1.7.71319','04e8e41dba7876cf9853224bf74fb7f7c60a8cab')
assert modules.apply_profile('mage=x\\n',verified)=='mage=x\\nomnium_talents=141198:1/136822:1\\n'
assert modules.apply_profile('mage=x\\n',[])=='mage=x\\n'
print('EXTRACTED_LOCAL_MODEL_SESSION_INPUT_PASS')
"""
    checked=subprocess.run([sys.executable,"-c",script],cwd=root,
        env={**os.environ,"HOME":str(home),"USERPROFILE":str(home),
             "PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"},
        input=json.dumps(expected),text=True,encoding="utf8",
        capture_output=True,timeout=30)
    need(checked.returncode==0 and "EXTRACTED_LOCAL_MODEL_SESSION_INPUT_PASS" in checked.stdout,
         "LOCAL_INPUT_EXTRACTED_SESSION_CONTRACT:"+checked.stderr[-1000:])
    print("LOCAL_INPUT_EXTRACTED_REAL_SOURCE_AND_SESSION_CONTRACT_PASS",
          doc["definition_sha256"],"native 0",flush=True)
    return recheck


def run(archive_path, *, local_input_smoke=False):
    with tempfile.TemporaryDirectory(prefix="v181_windows_beta_") as tmp:
        work=pathlib.Path(tmp)
        with zipfile.ZipFile(archive_path) as archive:
            # The package manifest binds the exact v213 source artifact bytes.
            names=archive.namelist()
            package_manifest=json.loads(archive.read(
                "SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA/V181_PACKAGE_MANIFEST.json"))
            source_meta=package_manifest.get("source_catalog")
            cold=source_meta is None
            source_member=("SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA/"+
                           "data/current_season_source_to_catalog.json")
            if cold:
                from v181_windows_beta_packager import historical_season_source
                prefix="SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA/"
                need(package_manifest.get("package_variant")=="first_user_zero_history_candidate"
                     and package_manifest.get("historical_season_sources_bundled") is False
                     and not any(historical_season_source(n[len(prefix):]) for n in names),
                     "COLD_PACKAGE_HISTORY_LEAK")
            else:
                need(type(source_meta) is dict and
                     source_meta.get("schema")=="v213_current_season_source_to_catalog_v1",
                     "V213_PACKAGE_IDENTITY_MISSING")
                source_raw=archive.read(source_member)
                source_doc=json.loads(source_raw)
                need(hashlib.sha256(source_raw).hexdigest()==
                     source_meta.get("artifact_sha256") and
                     source_doc.get("manifest_sha256")==
                     source_meta.get("manifest_sha256"),
                     "V213_PACKAGE_SOURCE_SHA_MISMATCH")
            prefix="SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA/"
            rows=package_manifest["files"]
            need(len(names)==len(set(names))==len(rows)+1 and
                 set(names)=={prefix+r["path"] for r in rows}|{prefix+"V181_PACKAGE_MANIFEST.json"},
                 "PACKAGE_MEMBER_MANIFEST_DRIFT")
            for row in rows:
                raw=archive.read(prefix+row["path"])
                need(len(raw)==row["size"] and hashlib.sha256(raw).hexdigest()==row["sha256"],
                     "PACKAGE_PAYLOAD_SHA_DRIFT:"+row["path"])
            need(all(n.startswith("SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA/")
                     and ".." not in pathlib.PurePosixPath(n).parts
                     for n in names),"INVALID_ZIP_MEMBER")
            archive.extractall(work)
        root=work/"SIMC_SECONDARY_OPTIMIZER_WINDOWS_BETA"
        need((root/"START_SIMC_OPTIMIZER_WEB_WINDOWS.cmd").is_file(),
             "EXTRACTED_LAUNCHER_MISSING")
        easy_start=root/"START_HERE_AUTO_SETUP_AND_RUN.bat"
        need(easy_start.is_file() and
             b'VENV_DIR=%LOCALAPPDATA%' in easy_start.read_bytes() and
             b'--open-browser' in easy_start.read_bytes() and
             b'pip install' in easy_start.read_bytes(),
             "EXTRACTED_USER_TESTED_EASY_START_MISSING_OR_DRIFT")
        need((root/"runner/v113_local_web_api.py").is_file(),
             "EXTRACTED_SERVER_MISSING")
        need((root/"runner/v193_simc_local_updater.py").is_file(),
             "EXTRACTED_SIMC_UPDATER_MISSING")
        check=subprocess.run(["cmd","/d","/c",str(root/"START_SIMC_OPTIMIZER_WEB_WINDOWS.cmd"),
                              "--check"],cwd=root,stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             timeout=25,text=True,encoding="utf8",errors="replace")
        need(check.returncode==0 and "READY:" in check.stdout,
             "ONE_CLICK_WINDOWS_DEPENDENCY_CHECK_FAILED:"+check.stdout[-600:])
        print("V181_WINDOWS_EXTRACTED_LAUNCHER_CHECK_PASS",flush=True)
        check_existing_user_runtime(root,work)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        base="http://127.0.0.1:"+str(port)
        fake=work/"NOT_REAL_SIMC_DO_NOT_RUN.exe"
        fake.write_bytes(b"V181_CHECKS_PLAN_ONLY_NATIVE_ZERO")
        server_log=work/"server.log"
        with server_log.open("w",encoding="utf8") as handle:
            server=subprocess.Popen(
                [sys.executable,"-u",str(root/"runner/v113_local_web_api.py"),
                 "--port",str(port)],
                 cwd=root,stdin=subprocess.DEVNULL,stdout=handle,
                 stderr=subprocess.STDOUT,
                 env={**os.environ,"PYTHONIOENCODING":"utf-8",
                      "PYTHONDONTWRITEBYTECODE":"1",
                      **({"LOCALAPPDATA":str(work/"empty-appdata"),
                          "HOME":str(work/"empty-home"),"USERPROFILE":str(work/"empty-home")}
                         if cold else {})})
            try:
                deadline=time.monotonic()+22
                while time.monotonic()<deadline:
                    need(server.poll() is None,"WEB_SERVER_EARLY_EXIT:"+
                         server_log.read_text(encoding="utf8",errors="replace")[-1800:])
                    try:
                        status,health=http(base,"/api/v1/health")
                        if status==200:break
                    except (urllib.error.URLError,ConnectionError,TimeoutError):
                        time.sleep(.16)
                else:raise RuntimeError("V181_LIVE_LOOPBACK_DID_NOT_START")
                need(health["mode"]=="LOCAL_ONLY" and
                     health["native_called_by_health"] is False and
                     health["supported_dps"]==26,
                     "REAL_SERVER_HEALTH_INVALID")
                status,html=http(base,"/")
                need(status==200 and
                     b'id="current_season_product"' not in html and
                     b'id="talents"' in html and b'id="talent-paste-status"' in html and
                b"simc-import-file" in html and
                     b"craft-compatibility-note" in html and
                     b"simc-update-panel" in html and
                     b'id="season-credentials-panel"' in html and
                     b'id="user-variant-prepare-btn"' in html,
                     "BROWSER_UI_NOT_SERVED")
                season_section=html.split(
                    b'class="panel environment-setup"',1)[1].split(
                    b'</section>',1)[0]
                optimizer_form=html.split(b'<form id="optimizer-form"',1)[1].split(
                    b'</form>',1)[0]
                need(b'id="season-target-socket-count"' not in season_section
                     and b'id="season-target-socket-count"' in optimizer_form
                     and b'id="season-verified-flask"' in optimizer_form,
                     "V350_SEASON_USER_CONTROLS_NOT_SEPARATED")
                status,js=http(base,"/assets/app.js")
                need(status==200 and b"current_season_product" in js,
                     "JS_NOT_SERVED")
                status,auth=http(base,"/api/v1/bootstrap")
                need(status==200 and len(auth["supported"])==26,
                     "BOOTSTRAP_26_DPS_FAILED")
                token=auth["session_token"]
                # v348: validate the actual EXTRACTED Windows CMD/HTTP
                # application writes into this OS account's Credential Manager
                # rather than a plaintext file, and never echoes any secret.
                secret_map={
                    "blizzard_client_id":"v348-real-http-blizzard-client-id",
                    "blizzard_client_secret":"v348-real-http-blizzard-secret",
                    "wcl_client_id":"v348-real-http-wcl-client-id",
                    "wcl_client_secret":"v348-real-http-wcl-secret"}
                status,visible=http(base,"/api/v1/source-credentials/status",
                                    token=token)
                need(status==200 and visible.get("supported") is True
                     and visible.get("storage")=="WINDOWS_CREDENTIAL_MANAGER",
                     "V348_WINDOWS_CREDENTIAL_STATUS_MISSING")
                status,none=http(base,"/api/v1/source-credentials/status")
                need(status==403,"V348_LOCAL_SOURCE_STATUS_TOKEN_REQUIRED")
                origin={"Origin":base}
                bad={k:v for k,v in secret_map.items()
                     if k!="wcl_client_secret"}
                status,rejected=http(base,"/api/v1/source-credentials/save",
                                     token=token,payload=bad,extra=origin)
                need(status==422 and rejected.get("detail",{}).get("code")==
                     "SOURCE_API_CREDENTIAL_FIELDS_INVALID" and
                     not any(value in json.dumps(rejected)
                             for value in secret_map.values()),
                     "V348_SOURCE_VALIDATION_SECRET_REFLECTION")
                try:
                    status,saved=http(base,"/api/v1/source-credentials/save",
                                      token=token,payload=secret_map,extra=origin)
                    need(status==200 and saved.get("configured") is True
                         and not any(value in json.dumps(saved)
                                     for value in secret_map.values()),
                         "V348_REAL_HTTP_CREDENTIAL_SAVE_FAILED")
                    status,yes=http(base,"/api/v1/source-credentials/status",
                                    token=token)
                    need(status==200 and yes.get("configured") is True
                         and not any(value in json.dumps(yes)
                                     for value in secret_map.values()),
                         "V348_REAL_HTTP_CREDENTIAL_READBACK_FAILED")
                finally:
                    deleted_code,deleted=http(
                        base,"/api/v1/source-credentials/clear",
                        token=token,payload={},extra=origin)
                    need(deleted_code==200 and deleted.get("configured") is False,
                         "V348_WINDOWS_CREDENTIAL_CLEANUP_FAILED")
                status,cleared=http(base,"/api/v1/source-credentials/status",
                                    token=token)
                need(status==200 and cleared.get("configured") is False,
                     "V348_WINDOWS_CREDENTIAL_SECRET_STILL_PRESENT")
                print("V348_EXTRACTED_WINDOWS_REAL_HTTP_WIN_CREDENTIAL_MANAGER_PASS",
                      "native 0",flush=True)
                status,defaults=http(base,"/api/v1/defaults",token=token)
                need(status==200 and len(defaults["archetypes"])==26,
                     "USER_DEFAULTS_26_DPS_FAILED")
                status,installer=http(base,"/api/v1/simc-updates/status",token=token)
                need(status==200 and installer["windows_supported"] and
                     installer["native_calls_now"]==0 and
                     installer["active_binary"] is None,
                     "REAL_WINDOWS_UPDATER_STATUS_INVALID")
                status,unauth=http(base,"/api/v1/simc-updates/status")
                need(status==403,"UPDATER_STATUS_TOKEN_NOT_REQUIRED")
                print("V193_WINDOWS_MANAGED_SIMC_STATUS_NO_NATIVE_PASS",flush=True)
                status,season_options=http(base,"/api/v1/season-option-catalog",token=token)
                if cold:
                    need(status==200 and
                         season_options.get("status")=="SOURCE_OPTION_CATALOG_UNAVAILABLE"
                         and season_options.get("enchant_candidates",{}).get("selectable_count")==0
                         and season_options.get("native_calls_now")==0
                         and not season_options.get("source_catalog"),
                         "COLD_PACKAGE_UNVERIFIED_OPTIONS_EXPOSED")
                    st,gear=http(base,"/api/v1/season-gear?game_build=99.0.0.1"
                                 +"&installed_manifest_sha256="+"0"*64,token=token)
                    need(st==200 and gear.get("count")==0
                         and gear.get("status")=="SEASON_GEAR_INSTALLED_SOURCE_UNAVAILABLE",
                         "COLD_PACKAGE_INVENTED_INSTALL")
                    st,_=http(base,"/api/v1/defaults")
                    need(st==403,"UNAUTHORIZED_DEFAULTS_NOT_DENIED")
                    st,_=http(base,"/api/v1/bootstrap",
                              extra={"Host":"evil.example:"+str(port)})
                    need(st==403,"DNS_REBINDING_NOT_BLOCKED")
                    st,_=http(base,"/api/v1/defaults",token=token,
                              extra={"Origin":"http://evil.example"})
                    need(st==403,"FOREIGN_ORIGIN_NOT_BLOCKED")
                    print("V181_WINDOWS_COLD_PACKAGE_HTTP_PASS", "native 0",
                          "no historical source",flush=True)
                    # v997: actual restart of the extracted production server.
                    # A SHA-bound fake managed executable and saved settings
                    # exercise storage/selection only; no CLI or DPS is run.
                    recheck_local=check_local_input_model(base,token,origin,root,work) if local_input_smoke else None
                    home=work/"empty-home"
                    old_name=auth["environment_workspace"]["name"]
                    old_root=home/old_name
                    old_runs=old_root/"runs"
                    old_runs.mkdir(parents=True,exist_ok=True)
                    old_data=old_runs/"v997-old-data"
                    old_data.write_bytes(b"original season data")
                    common=home/"SIMC_Secondary_Optimizer_control"/"simc-common"
                    managed=common/"simc-managed"
                    binary_bytes=b"V997_MANAGED_FIXTURE_NEVER_EXECUTE"
                    sha=hashlib.sha256(binary_bytes).hexdigest()
                    exe=managed/"versions"/sha[:24]/"simc.exe"
                    exe.parent.mkdir(parents=True)
                    exe.write_bytes(binary_bytes)
                    install=managed/"installed.json"
                    install.write_text(json.dumps({
                        "schema":"v193_explicit_local_simc_nightly_manager_v1",
                        "active":{"filename":"simc-1210.01.6924096-win64.7z",
                                  "revision_short":"6924096","sha256":sha},
                        "previous":None}),encoding="utf8")
                    prefs=common/"simc-user-connection.json"
                    prefs.write_text(json.dumps({
                        "schema":"v645_user_confirmed_simc_connection_v1",
                        "binary":str(exe),"revision":"6924096","static_cache":"",
                        "binary_sha256":sha,"prefer_managed":True}),encoding="utf8")
                    before=(install.read_bytes(),prefs.read_bytes(),exe.read_bytes())
                    def change_and_reconnect(action,current_token,current_name):
                        st,change=http(base,"/api/v1/environment/workspace-change",
                                       token=current_token,payload={"action":action,"confirm":True},
                                       extra=origin)
                        need(st==200 and change.get("automatic_restart") is True
                             and change.get("selected")!=current_name,
                             "V997_WORKSPACE_CHANGE_FAILED:"+str(change))
                        selected=change["selected"]
                        deadline=time.monotonic()+25
                        while time.monotonic()<deadline:
                            need(server.poll() is None,"V997_SERVER_PROCESS_EXIT:"+
                                 server_log.read_text(encoding="utf8",errors="replace")[-1800:])
                            try:
                                st,boot=http(base,"/api/v1/bootstrap")
                                ws=boot.get("environment_workspace") or {}
                                if (st==200 and ws.get("name")==selected and
                                        ws.get("restart_required") is False):
                                    break
                            except (urllib.error.URLError,ConnectionError,TimeoutError):
                                pass
                            time.sleep(.15)
                        else:raise RuntimeError("V997_AUTOMATIC_RECONNECT_TIMEOUT")
                        new_token=boot["session_token"]
                        need(new_token!=current_token,"V997_OLD_TOKEN_REUSED")
                        st,_=http(base,"/api/v1/defaults",token=current_token)
                        need(st==403,"V997_OLD_WORKSPACE_TOKEN_ACCEPTED")
                        st,observed=http(base,"/api/v1/simc-updates/status",token=new_token)
                        need(st==200 and observed["active_binary"] and
                             pathlib.Path(observed["active_binary"]).resolve()==exe.resolve() and
                             observed["installed"]["sha256"]==sha and
                             observed["native_calls_now"]==0,
                             "V997_SHARED_MANAGED_BINARY_LOST")
                        st,observed=http(base,"/api/v1/simc-connection/status",token=new_token)
                        need(st==200 and observed["saved"]["binary_sha256"]==sha and
                             observed["prefer_managed"] is True,
                             "V997_SHARED_CONNECTION_LOST")
                        need((install.read_bytes(),prefs.read_bytes(),exe.read_bytes())==before
                             and old_data.read_bytes()==b"original season data",
                             "V997_EXISTING_FILES_CHANGED")
                        return new_token,selected
                    token,fresh_name=change_and_reconnect("reset",token,old_name)
                    if recheck_local:recheck_local(token)
                    fresh=home/fresh_name
                    need(fresh.is_dir() and not (fresh/"simc-managed").exists()
                         and not (fresh/"runs"/old_data.name).exists(),
                         "V997_FRESH_WORKSPACE_NOT_ISOLATED")
                    token,restored=change_and_reconnect("restore",token,fresh_name)
                    if recheck_local:
                        recheck_local(token)
                        print("LOCAL_INPUT_EXTRACTED_RESET_RESTORE_PERSISTENCE_PASS","native 0",flush=True)
                    need(restored==old_name and fresh.is_dir(),"V997_RESTORE_NOT_PRESERVED")
                    print("V997_REAL_EXTRACTED_WINDOWS_RESET_RESTORE_AUTO_RECONNECT_PASS",
                          "managed and connection preserved","native 0",flush=True)
                    return 0
                need(status==200 and
                     season_options["schema"]=="v196_current_season_ui_catalog_v1" and
                     season_options["enchant_candidates"]["total"]==38 and
                     season_options["enchant_candidates"]["selectable_count"]==1 and
                     season_options["native_calls_now"]==0,
                     "V196_WINDOWS_UNAPPROVED_ENCHANT_CATALOG_CONTRACT")
                active_source=season_options.get("source_catalog") or {}
                need(active_source.get("schema")==source_meta["schema"] and
                     active_source.get("manifest_sha256")==
                         source_meta["manifest_sha256"] and
                     season_options["season_build"]==source_meta["game_build"] and
                     season_options["simc_revision"]==source_meta["simc_revision"],
                     "V181_WINDOWS_V213_CATALOG_NOT_ACTIVE_IN_API")
                print("V181_WINDOWS_PACKAGED_V213_SOURCE_CATALOG_ACTIVE_PASS",flush=True)
                print("V206_WINDOWS_SOURCE_OPTIONS_EAGLE_ONE_OTHERS_LOCKED_NATIVE_ZERO_PASS",flush=True)
                status,gear=http(base,"/api/v1/season-gear",token=token)
                need(status==200 and gear.get("status")==
                     "CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
                     "CURRENT_SEASON_GEAR_LIST_UNAVAILABLE")
                from_map={(c["class"],c["spec"]):c for c in defaults["archetypes"]}
                seen=set()
                for cls,spec,level in (("paladin","retribution",334),
                                        ("warrior","fury",321),
                                        ("mage","frost",344)):
                    controls={k:v for k,v in from_map[(cls,spec)].items()
                              if k not in ("representative_scope",)}
                    controls["ilevel"]=level
                    # Defaults include fields class/spec and user inputs; no
                    # unknown HTTP keys are introduced.
                    payload={"controls":controls,"binary":str(fake),
                             "revision":source_meta["simc_revision"],
                             "user_socket_total":4,
                             "current_season_product":True}
                    if not seen:
                        st,blocked=http(base,"/api/v1/sessions/plan",
                            token=token,payload={
                                **payload,"user_socket_total":8})
                        need(st==422 and
                             blocked.get("detail",{}).get("code")==
                             "WEB_USER_VARIANT_REQUIRES_VERIFIED_SEASON_INSTALL",
                             "V350_UNVERIFIED_SOCKETS_FALLBACK_NOT_BLOCKED")
                        print("V350_WINDOWS_REAL_HTTP_VARIANT_BLOCKED_NO_NATIVE",
                              flush=True)
                    st,result=http(base,"/api/v1/sessions/plan",
                                   token=token,payload=payload)
                    need(st==200,"CURRENT_SEASON_REAL_HTTP_PLAN_FAILED:"
                         +str((cls,spec,level,st,result))[:450])
                    sid=result["session_id"]
                    need(sid not in seen,"USER_SCENARIOS_CACHE_COLLIDED")
                    seen.add(sid)
                    need(result["native_calls"]==0 and
                         result["plan"]["native_limit"]==6 and
                         result["plan"]["current_season_product"] is True,
                         "WRONG_PLAN_OR_SIMC_WAS_CALLED")
                    environment=result.get("environment_manifest") or {}
                    need(environment.get("status")=="READY_WITH_LIMITATIONS" and
                         environment.get("windows_package_status")=="VERIFIED" and
                         environment.get("source_catalog_sha256")==
                             source_meta["artifact_sha256"] and
                         environment.get("v208_start_receipt_status")==
                             "NOT_REQUIRED_NO_SELECTED_SPECIAL" and
                         environment.get("native_calls")==0 and
                         environment.get("network_calls")==0,
                         "V212_RUNTIME_ENVIRONMENT_MANIFEST_NOT_SEALED")
                    budget_receipt=(result.get("environment_build") or {}).get(
                        "season_budget") or {}
                    need(budget_receipt.get("source_links_verified_by_v223") is True and
                         budget_receipt.get("status") ==
                         "CURRENT_SEASON_REFERENCE_SOURCE_LINKS_VERIFIED_NOT_REFRESHED" and
                         budget_receipt.get("profile_oil_serialization") ==
                         "V091_ORIGINAL_PROFILE_SHA_AND_OIL_SERIALIZER_REPLAYED" and
                         budget_receipt.get("base_B") == result["plan"]["base_B"] and
                         budget_receipt.get("final_T") == result["plan"]["final_T"] and
                         budget_receipt.get("native_calls") == 0,
                         "V223_REAL_WINDOWS_BUILD_BUDGET_PROOF_NOT_BOUND")
                    print("V223_REAL_WINDOWS_HTTP_GJFO_BUILD_PASS",
                          cls+"/"+spec,level, budget_receipt["base_B"],
                          budget_receipt["final_T"],flush=True)
                    st,restore=http(base,"/api/v1/sessions/"+sid+"/inputs",
                                     token=token)
                    need(st==200 and restore["current_season_product"] is True
                         and restore["user"]["target"]["ilevel"]==level,
                         "USER_SESSION_RESTORE_NOT_ROUNDTRIP")
                    st,progress=http(base,"/api/v1/sessions/"+sid+"/status",
                                      token=token)
                    need(st==200 and not progress["active"] and
                         progress["progress"]["native_attempts"]==0 and
                         progress.get("environment_manifest",{}).get(
                             "manifest_sha256")==environment["manifest_sha256"],
                         "PLAN_ACCIDENTALLY_LAUNCHED_NATIVE_OR_ENVIRONMENT_DRIFT")
                    print("V181_WINDOWS_HTTP_PLAN_PASS",cls+"/"+spec,level,
                          "native 0","v212",environment["status"],flush=True)
                # Security: foreign Host rejected, missing token refused.
                st,_=http(base,"/api/v1/defaults")
                need(st==403,"UNAUTHORIZED_DEFAULTS_NOT_DENIED")
                st,_=http(base,"/api/v1/bootstrap",
                           extra={"Host":"evil.example:"+str(port)})
                need(st==403,"DNS_REBINDING_NOT_BLOCKED")
                st,_=http(base,"/api/v1/defaults",token=token,
                           extra={"Origin":"http://evil.example"})
                need(st==403,"FOREIGN_ORIGIN_NOT_BLOCKED")
                print("V181_WINDOWS_LIVE_HTTP_SECURITY_PASS",flush=True)
                return 0
            finally:
                server.terminate()
                try:server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--zip",type=pathlib.Path,required=True)
    parser.add_argument("--local-input-smoke",action="store_true")
    args=parser.parse_args()
    need(os.name=="nt","WINDOWS_ONLY_REAL_PLATFORM_SMOKE")
    code=run(args.zip,local_input_smoke=args.local_input_smoke)
    print("V181_WINDOWS_BETA_LIVE_HTTP_ZERO_NATIVE_PASS",flush=True)
    return code

if __name__=="__main__":raise SystemExit(main())
