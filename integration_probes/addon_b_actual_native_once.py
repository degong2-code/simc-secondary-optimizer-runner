"""Explicit bounded B installed-season actual Native E2E on existing 71401 CLI.

No compiler, new WCL talent sample, alternate optimizer, historical budget
substitution, fake source, or worker mocks. Stop on real Live/build/source
mismatch. One common environment build only if the exact install is absent.
"""
import argparse,json,pathlib,shutil,time,sys,os
from fastapi.testclient import TestClient
import v113_local_web_api as web
import v106_user_session_controller as core
import v289_retail_live_build_source as retail
import ssfindout_addon_b_web as extension
import ssfindout_talent_conversion as conv
import ssfindout_addon_b_source as source
import v293_local_longrun_session as longrun
from addon_b_talent_conversion_once import PIN,BUILD,CLI_SHA,CLI_ZIP_SHA
from p3_haj_real_local_web_native_e2e import save_cases

EVIDENCE_SHA="4c4169086e5b4af30b9c8ef1e3f3699c7f1f8589da3eeafca093c7a169da381b"
CONVERSION_RECEIPT_SHA="13b71950255274b769f73531ab5650f8738be32516e3943ee21baf7981ca3554"
ROWS=[1,3,17]
CAP=12
def need(condition,reason):
    if not condition:raise ValueError(reason)

def main():
    p=argparse.ArgumentParser()
    for n in ("cli-zip","evidence","prior","workspace","out"):
        p.add_argument("--"+n,type=pathlib.Path,required=True)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    workspace=a.workspace.resolve();workspace.mkdir(parents=True,exist_ok=False)
    receipt=dict(schema="addon_b_actual_installed_native_once_v1",status="STARTED",
        source_sha=PIN,game_build=BUILD,binary_sha256=CLI_SHA,selected_rows=ROWS,
        candidate_native_ceiling=CAP,combined_dps_ceiling=CAP*len(ROWS),
        compile_attempts=0,new_wcl_talent_requests=0,
        environment_build_attempts=0,environment_native_calls=None,
        dps_native_attempts=0,profile_init_attempts=0,cases=[],
        global_optimum_proven=False,user_pc_tested=False,
        scope="DEVELOPER_WINDOWS_ACTUAL_HTTP_CORE_NATIVE_MINIMUM_BUDGET")
    def save():
        conv.write_json(out/"receipt.json",receipt)
    def phase(name):
        receipt["phase"]=name;save();print("B_NATIVE_PHASE",name,flush=True)
    save();app=None
    try:
        phase("CHECK_EXACT_LIVE")
        live=retail.discover(region="KR")
        receipt["observed_live_build"]=live["game_build"];save()
        need(live["game_build"]==BUILD,"LIVE_CHANGED_STOP_NO_SUBSTITUTE")
        need(conv.file_sha(a.cli_zip)==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        need(conv.file_sha(a.evidence)==EVIDENCE_SHA,"EVIDENCE_SHA")
        need(conv.file_sha(a.prior/"receipt.json")==CONVERSION_RECEIPT_SHA,"PRIOR_CONVERSION_RECEIPT_SHA")
        prior=json.loads((a.prior/"receipt.json").read_bytes())
        need(prior["status"]=="PASS_REUSABLE_EXACT_CONVERSION_CACHE" and
             prior["source_sha"]==PIN and prior["game_build"]==BUILD and
             prior["binary_sha256"]==CLI_SHA and [r["row"] for r in prior["cases"]]==ROWS,
             "PRIOR_CONVERSION_SCOPE")
        phase("INSTALL_RETAINED_CLI")
        root=workspace/"runs"
        app=web.create_app(root=root,update_root=workspace/"managed",token="addon-b-native-one-shot",
                           update_platform="win32",optional_web_extension=extension)
        jobs=app.state.jobs;updater=app.state.simc_updates
        installed=updater.install_self_built(str(a.cli_zip.resolve()))
        exe=pathlib.Path(installed["active_binary"]).resolve(strict=True)
        need(conv.file_sha(exe)==CLI_SHA and installed["installed"]["source_revision_full"]==PIN and
             installed["installed"]["source_game_build"]==BUILD,"MANAGED_CLI_IDENTITY")
        receipt["managed_cli_installed"]=True
        receipt["install_non_dps_smokes"]=installed.get("non_dps_cli_smoke_calls")
        phase("BUILD_EXACT_SEASON_ONCE")
        receipt["environment_build_attempts"]=1;save()
        def progress(value):
            # Core phase names only; never print API credential or response bodies.
            if isinstance(value,str) and value.isupper():phase("ENV_"+value)
        environment=jobs.build_season_environment(game_build=BUILD,target_ilevel=334,
            auto_initial_core_build=True,auto_initial_core_simc_binary=str(exe),
            simc_revision_hint=PIN,source_target_socket_count=4,progress=progress,
            observed_simc_build=BUILD,prefer_installed_variant=True)
        receipt["environment_native_calls"]=environment.get("native_calls")
        receipt["environment_budget"]={k:environment.get(k) for k in ("G","J","F","O","B","T")}
        receipt["environment_ready"]=environment.get("environment_ready")
        receipt["environment_installed"]=environment.get("environment_installed")
        compilation=environment.get("source_compilation") or {}
        verified=compilation.get("verified_environment_install") or {}
        receipt["installed_manifest_sha256"]=verified.get("manifest_sha256")
        receipt["environment_status"]=verified.get("status")
        save()
        need(environment.get("environment_ready") is True and environment.get("environment_installed") is True and
             verified.get("status")=="FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY" and
             isinstance(receipt["installed_manifest_sha256"],str),"EXACT_SEASON_INSTALL_NOT_READY")
        need(environment["B"]==environment["G"]+environment["J"]+environment["F"] and
             environment["T"]==environment["B"]+sum(environment["O"].values()) and
             sum(environment["O"].values())==0,"GJFO_ACCOUNTING")
        phase("B_IMPORT_AND_PLAN")
        controls=core.standard_controls(("mage","fire"))
        controls.update(race="human",ilevel=334,final_T=None,oil_hands=[],embellishments=[],
                        targets=1,duration_seconds=300)
        req=dict(controls=controls,binary=str(exe),revision=PIN,current_season_product=True,
                 installed_season_game_build=BUILD,installed_manifest_sha256=receipt["installed_manifest_sha256"],
                 user_socket_total=4,max_native_calls=CAP,max_new_native_this_invocation=4,
                 max_elapsed_seconds=900,continuous=True)
        request=web.LongRunStartRequest.model_validate(req)
        # Admitted source provider fetches exactly one pinned trait table.
        # Historical verified conversion database is copied only into the
        # isolated QA workspace, never injected into a user's installation.
        c=source.admitted_converter(jobs,updater,request)
        shutil.copyfile(a.prior/"conversion.sqlite3",c.cache)
        doc=json.loads(a.evidence.read_bytes())
        selected=[next(row["pairs"] for row in doc["builds"] if row["row"]==i) for i in ROWS]
        for pairs,old in zip(selected,prior["cases"],strict=True):
            cached=c.lookup("mage","fire",pairs)
            need(cached is not None and cached["key"]==old["key"] and cached["talents"]==old["talents"],
                 "EXACT_PRIOR_CONVERSION_CACHE_DRIFT")
        receipt["verified_cache_hits"]=c.counters["cache_hits"]
        receipt["profile_init_attempts"]=c.counters["profile_init_attempts"];save()
        with TestClient(app,base_url="http://127.0.0.1:8765") as client:
            headers={"x-simc-local-token":"addon-b-native-one-shot","origin":"http://127.0.0.1:8765"}
            def call(method,path,body=None):
                res=client.request(method,path,headers=headers,**({"json":body} if body is not None else {}))
                data=res.json()
                if res.status_code!=200:
                    receipt["http_failure"]={"path":path,"status":res.status_code,"detail":data.get("detail")}
                    save()
                    raise ValueError("B_HTTP_"+str(res.status_code))
                return data
            ev=call("POST",extension.PREFIX+"/evidence",doc)
            plan=call("POST",extension.PREFIX+"/campaigns",{"base_request":req,
                       "selected_pairs":selected,"evidence_id":ev["evidence_id"]})
            key=plan["campaign_id"];url=extension.PREFIX+"/campaigns/"+key
            receipt["campaign_id"]=key
            need(plan["planned_count"]==3 and all(x["state"]=="PENDING" and x["talents"]==old["talents"]
                 and x["conversion_key"]==old["key"] for x,old in zip(plan["plan"],prior["cases"],strict=True)),
                 "REAL_B_PLAN_DRIFT")
            receipt["plans"]=plan["plan"];save()
            for ordinal in range(1,4):
                phase("PREPARE_"+str(ordinal))
                step=call("POST",url+"/advance",{"resume":False})
                need(step["state"]=="PREPARED" and step["ordinal"]==ordinal,"B_PREPARE_STATE")
                sid=step["session_id"];case=dict(ordinal=ordinal,session_id=sid,state="PREPARED");receipt["cases"].append(case);save()
                phase("LAUNCH_"+str(ordinal))
                step=call("POST",url+"/advance",{"resume":False})
                need(step["state"]=="ACTIVE","B_LAUNCH_STATE")
                end=time.monotonic()+900
                while time.monotonic()<end:
                    st=call("GET","/api/v1/sessions/"+sid+"/longrun/status")
                    case["attempts"]=st["progress"].get("native_attempts",0)
                    receipt["dps_native_attempts"]=sum(x.get("attempts",0) for x in receipt["cases"])
                    save()
                    need(case["attempts"]<=CAP,"B_NATIVE_BUDGET")
                    if not st["active"]:break
                    time.sleep(2)
                else:
                    call("POST",url+"/cancel",{})
                    raise ValueError("B_NATIVE_WAIT_BOUND")
                case["core_progress"]=st["progress"];save()
                phase("ACCEPT_"+str(ordinal))
                step=call("POST",url+"/advance",{"resume":False})
                need(step["state"]=="COMPLETE" and step["ordinal"]==ordinal,"B_TERMINAL_NOT_ACCEPTED")
                case["state"]="COMPLETE"
                case["native_evidence"]=save_cases(root,sid,out/("candidate-%d-native.zip"%ordinal))
                # Store safe relative path, not a runner-specific absolute path.
                case["native_evidence"]["name"]="candidate-%d-native.zip"%ordinal
                case["result"]=call("GET",url+"/completed/"+str(ordinal))["result"];save()
                receipt["comparison"]=call("GET",url+"/comparison");save()
            cmp=receipt["comparison"]
            need(cmp["state"]=="COMPLETE" and cmp["unique_observed_sessions"]==3 and
                 cmp["confidence_level"]==.95 and cmp["global_optimum_proven"] is False,
                 "B_COMPARISON_NOT_COMPLETE")
            need(len({x["session_id"] for x in cmp["rows"]})==3 and
                 all(x["final_T"]==environment["T"] and sum(x["absolute_rating_T"].values())==x["final_T"]
                     for x in cmp["rows"]),"B_ACTUAL_T_OR_SESSION_DRIFT")
            receipt["status"]="PASS_ACTUAL_B_INSTALLED_NATIVE_COMPARISON";save()
            print("B_NATIVE_PASS",json.dumps({"dps_native_attempts":receipt["dps_native_attempts"],
                "environment_native_calls":receipt["environment_native_calls"],"comparison":cmp},sort_keys=True),flush=True)
    except Exception as exc:
        receipt["status"]="BLOCKED"
        receipt["problem_type"]=type(exc).__name__
        # Stable diagnostic code only; no credentials or arbitrary URL.
        import re
        message=str(exc).split(":",1)[0]
        receipt["problem"]=message if re.fullmatch(r"[A-Z][A-Z0-9_]{2,160}",message) else "SEE_LOCAL_CORE_FAILURE"
        if app is not None:
            # Stop any real active worker on failure, not launch another.
            for sid in tuple(app.state.jobs.children):
                try:
                    folder=app.state.jobs.folder(sid)
                    if app.state.jobs.is_active(folder):app.state.jobs.longrun_cancel(folder)
                    st=app.state.jobs.longrun_status(folder)
                    receipt.setdefault("failure_core_status",[]).append({"session_id":sid,"progress":st.get("progress")})
                except Exception:pass
        save();print("B_NATIVE_BLOCKED",receipt["phase"],receipt["problem_type"],receipt["problem"],flush=True)
        raise SystemExit(1)
if __name__=="__main__":main()
