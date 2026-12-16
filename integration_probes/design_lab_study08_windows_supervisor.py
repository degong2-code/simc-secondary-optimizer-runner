"""Study08, research only. Actual launch/worker/group boundary, Windows.
No actual SimC, no production source edits, no user inputs.
"""
import ast,contextlib,hashlib,inspect,json,multiprocessing as mp,os,pathlib as P,secrets,subprocess,sys,tempfile,textwrap,threading,time
from types import SimpleNamespace
from unittest import mock
import design_lab_study07_windows_job as win
import v113_local_web_api as web
import v293_local_longrun_session as local
import v106_user_session_controller as sessions
import v096_unified_product_entry as entry
import v061_scenario_contract as scenario
import v046_static_item_cache as cache
import v212_environment_manifest as installed
import v216_environment_build_coordinator as env
import joint_static_group as groups
import ssfindout_addon_a_execution as campaign
from test_p3_ho_fresh_v212_user_bridge import FreshInstalledV096Bridge
from test_v091_weapon_oil_external_adapter import frost
from fastapi import HTTPException
BLOBS={web:"826ad067911882ad4c909631df15946c09c36e80",local:"09c2f40cec9aaf82d9f06decec8e05af2b062217",sessions:"ae3d9e05471927dfd7f04d9322cb450b6c0391bd",groups:"974cf53206c8faebc920123f383523867b2b70d2",campaign:"1894fd3676e0ad3dd896e91a254938fbb7ac61e9"}
for mod,h in BLOBS.items():
    b=P.Path(mod.__file__).read_bytes()
    assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==h,mod.__name__
def until(fn,seconds=15):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        r=fn()
        if r:return r
        time.sleep(.01)
    raise TimeoutError("condition")
def write(p,v):
    p.write_bytes((json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode())
def fixtures(root,n=6):
    root.mkdir()
    ip,doc,_,F,_,selection,attested=FreshInstalledV096Bridge().make_case(root)
    revision="a"*40
    payload={k:v for k,v in doc.items() if k!="manifest_sha256"}
    payload["simc_revision"]=revision
    doc={**payload,"manifest_sha256":installed.sha(installed.canonical(payload).encode())}
    ip.unlink();ip=ip.with_name("v212_installed_"+doc["manifest_sha256"][:20]+".json")
    ip.write_bytes((installed.canonical(doc)+"\n").encode())
    selection.update(installed_environment_path=str(ip),installed_manifest_sha256=doc["manifest_sha256"])
    attested["installed_manifest_sha256"]=doc["manifest_sha256"]
    profile,cfg,fill=frost(root);crafted=cfg["equipment"]["crafted"];slots={r["slot"] for r in crafted}
    for r in crafted:fill.append({**r,"options":{k:v for k,v in r["options"].items() if k!="crafted_stats"}})
    cfg["equipment"]["crafted"]=[]
    token=doc["official_F_physical_source"]["simc_input_token"];lines=[]
    for line in profile.splitlines():
        k,sep,v=line.partition("=")
        if k=="flask":line="flask="+token
        if k in slots:line=k+"="+",".join(x for x in v.split(",") if not x.startswith("crafted_stats="))
        if k not in ("report_details","collect_action_sequence"):lines.append(line)
    profile="\n".join(lines+["report_details=0","collect_action_sequence=0"])+"\n"
    cfg["source"]["profile_sha256"]=cache.digest(profile.encode())
    cfg["target"]={"mode":"manual_total","ilevel":334,"manual_total":3150,"manual_total_scope":scenario.MANUAL_TOTAL_SCOPE}
    cfg["consumables"]["flask"]=token
    cfg["combat"]["report_options"]={"report_details":False,"collect_action_sequence":False}
    cfg["runtime"]["max_native_calls"]=6
    binary=root/"fake.exe";binary.write_bytes(b"synthetic-never-executed")
    cohort={"schema":"joint_single_environment_F_sources_v1","rows":[{"token":token,"rating":F,"evidence_sha256":"b"*64},{"token":"flask_synthetic_crit","rating":dict(zip(cache.STATS,(sum(F.values()),0,0,0))),"evidence_sha256":"c"*64}],"compatible_tokens":[token,"flask_synthetic_crit"],"compatibility_source":{"status":"JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED"},"pending":[]}
    out={}
    for i in range(n):
        user={entry.JOINT_FIELD:{"flask":"auto","crafted":{}},"combat":{"research_profileset_group_size":64,"research_cubic24":True,"report_options":cfg["combat"]["report_options"]},"study_fixture_ordinal":i}
        identity={"schema":sessions.SCHEMA,"user":user,"simc_revision":revision,"simc_binary_sha256":cache.digest(binary.read_bytes()),"static_cache_sha256":None,"fresh_v212_installed_manifest_sha256":doc["manifest_sha256"]}
        f=root/sessions.sha(sessions.canonical(identity).encode())[:20];g=f/"generated";g.mkdir(parents=True)
        write(f/"user.json",user);write(f/"V106_SESSION_IDENTITY.json",identity)
        (g/"profile.simc").write_bytes(profile.encode());write(g/"scenario.json",cfg);write(g/"fillers.json",fill)
        manifest={"schema":entry.SCHEMA,"profile_simc":"profile.simc","scenario_json":"scenario.json","fillers_json":"fillers.json","static_cache_json":None,"native_binary":str(binary),"native_revision":revision,"weapon_layout":"one_hand_frill","oil_hands":[],"flask_F":F,"seed_targets_B":[],"scouts":1,"material_scouts":1,"native_limit":6,"step":100,"output_dir":"simc_results","cancel_file":"CANCEL",entry.FRESH_SEASON_FIELD:selection,entry.JOINT_FIELD:user[entry.JOINT_FIELD]}
        write(g/"manifest.json",manifest);out[str(f)]=(attested,cohort)
    return out
def worker_fn():
    s=textwrap.dedent(inspect.getsource(local.run_worker))
    a="case_timing_trace=False):";b="with sessions.worker_lock(folder):\n            acquired = True"
    assert s.count(a)==s.count(b)==1
    ns=dict(vars(local));exec(compile(s.replace(a,"case_timing_trace=False,_study_commit=None):").replace(b,"with sessions.worker_lock(folder):\n            if not _study_commit():return 4\n            acquired = True"),"<study locked authorization>","exec"),ns)
    return ns["run_worker"]
def surrogate(attempt,grand=False):
    # Short-lived test processes only. Never run fake binary or SimC.
    if grand:
        write(attempt/"grand.json",{"pid":os.getpid()})
        end=time.monotonic()+20
        while not (attempt/"release").exists() and time.monotonic()<end:time.sleep(.02)
        return 0
    p=subprocess.Popen([sys.executable,__file__,"grand",str(attempt)])
    try:
        until(lambda:(attempt/"grand.json").exists())
        write(attempt/"child.json",{"pid":os.getpid()})
        p.wait(timeout=23)
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=5)
    return 19
def child_main(conn,fs,gate_map):
    # Study07 primitive, before READY/any task; no fallback on setup failure.
    job=win.self_job()
    run=worker_fn()
    original_run=subprocess.run
    try:
        conn.send(("INIT",os.getpid(),win.in_job(win.current(),job)))
        while True:
            try:msg=conn.recv()
            except EOFError:return
            if msg==("STOP",):return
            kind,token,path,budget,batch,elapsed,continuous=msg
            assert kind=="TASK" and path in fs and budget==64 and continuous
            f=P.Path(path);attested,cohort=fs[path]
            seal=local.config_path(f).read_bytes();calls=[]
            def auth():
                conn.send(("READY",token))
                if not conn.poll(10):return False
                try:reply=conn.recv()
                except EOFError:return False
                if reply!=("COMMIT",token):return False
                if path in gate_map:until(lambda:P.Path(gate_map[path]).exists())
                return True
            def fake_run(args,**kw):
                assert P.Path(args[0])==f.parent/"fake.exe" and P.Path(args[1]).name=="input.simc"
                calls.append(str(args[1]))
                return original_run([sys.executable,__file__,"surrogate",str(P.Path(args[1]).parent)],**kw)
            with (f/"V293_WORKER.log").open("a",encoding="utf8",buffering=1) as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                print("STUDY08 TASK",token,flush=True)
                with mock.patch.object(env,"find_verified_installed_season_environment",return_value=attested) as verify,mock.patch.object(env,"prepare_joint_flask_cohort",return_value=cohort) as owner,mock.patch.object(groups.subprocess,"run",side_effect=fake_run):
                    rc=run(f,budget,batch,continuous=continuous,max_elapsed_seconds=elapsed,_study_commit=auth)
                result=dict(rc=rc,pid=os.getpid(),verify=verify.call_count,fowner=owner.call_count,surrogate_calls=len(calls),seal_equal=seal==local.config_path(f).read_bytes())
                print("STUDY08 DONE",token,rc,flush=True)
            conn.send(("DONE",token,result))
            if rc!=0:return
    finally:conn.close()
class Handle:
    def __init__(self,folder):
        self.folder=folder;self.token=secrets.token_hex(16);self.event=threading.Event();self.phase="QUEUED";self.code=None;self.result=None;self.error=None
    def poll(self):return self.code if self.event.is_set() else None
    def wait(self):
        if not self.event.wait(35):raise TimeoutError("task wait")
        return self.code
class Supervisor:
    """S4 single outstanding job + Job Object initial setup, test only."""
    def __init__(self,fs,gates):
        self.guard=threading.Lock();self.active=None;self.retired=False;self.thread=None
        ctx=mp.get_context("spawn");self.conn,other=ctx.Pipe();self.proc=ctx.Process(target=child_main,args=(other,fs,gates));self.proc.start();other.close()
        if not self.conn.poll(25):raise TimeoutError("worker init")
        msg=self.conn.recv();assert msg==("INIT",self.proc.pid,True)
    def submit(self,folder,budget,batch,elapsed,continuous):
        with self.guard:
            if self.retired or not self.proc.is_alive():raise RuntimeError("RETIRED")
            if self.active is not None and self.active.poll() is None:raise RuntimeError("ONE_OUTSTANDING_JOB")
            h=Handle(folder);self.active=h
            self.thread=threading.Thread(target=self.drive,args=(h,budget,batch,elapsed,continuous),daemon=True);self.thread.start();return h
    def drive(self,h,budget,batch,elapsed,continuous):
        try:
            self.conn.send(("TASK",h.token,str(h.folder),budget,batch,elapsed,continuous))
            if not self.conn.poll(15):raise TimeoutError("ready")
            assert self.conn.recv()==("READY",h.token)
            h.phase="COMMIT_SENT";self.conn.send(("COMMIT",h.token))
            # Bounded fixture only; no automatic production kill/retry.
            if not self.conn.poll(35):raise TimeoutError("done")
            msg=self.conn.recv();assert msg[:2]==("DONE",h.token)
            h.result=msg[2];h.code=h.result["rc"]
            if h.code:self.retired=True
        except (EOFError,OSError,AssertionError,TimeoutError) as e:
            self.retired=True;h.error=repr(e);self.conn.close()
            self.proc.join() # deliberately hold active until exit; bounded test children
            h.code=3
        finally:h.event.set()
    def close(self):
        assert self.active is None or self.active.poll() is not None
        if self.thread:self.thread.join(10)
        if self.proc.is_alive() and not self.retired:self.conn.send(("STOP",))
        self.conn.close();self.proc.join(10);assert not self.proc.is_alive()
        self.retired=True
def launch_fn():
    s=textwrap.dedent(inspect.getsource(web.LocalJobs.longrun_launch))
    nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Call) and ast.unparse(n.func)=="subprocess.Popen"]
    assert len(nodes)==1
    orig=ast.get_source_segment(s,nodes[0]);assert s.count(orig)==1
    ns=dict(vars(web));exec(compile(s.replace(orig,"self._study_supervisor.submit(folder,budget,batch,elapsed,continuous)"),"<study dispatch seam>","exec"),ns)
    return ns["longrun_launch"]
class Jobs(web.LocalJobs):
    longrun_launch=launch_fn()
def setup(root,n,gated):
    fs=fixtures(root,n);paths=list(fs)
    gates={p:str(root/(P.Path(p).name+".go")) for p in paths} if gated else {}
    s=Supervisor(fs,gates);j=Jobs(root,source_credential_store=object());j.shared_calculation_lane=True;j._study_supervisor=s
    j._read_environment_summary=lambda f:{"fresh_v212_installed_manifest_sha256":fs[str(f)][0]["installed_manifest_sha256"]}
    j.args_for_existing=mock.Mock(return_value={})
    return paths,gates,s,j
def launch(j,f):
    r=j.longrun_launch(f,budget=64,batch=4,elapsed=900,continuous=True,_campaign_item_metadata=object())
    assert r["status"]=="LONGRUN_WORKER_STARTED";return j.children[f.name]
def restart(root):
    j=web.LocalJobs(root,source_credential_store=object());j.shared_calculation_lane=True;return j
def lane(j,f):
    try:j.assert_calculation_idle(except_session=f.name);return "AVAILABLE"
    except HTTPException as e:assert e.status_code==409;return "BLOCKED"
def inspect_state(j,f):
    return campaign._inspect(j,{"session_id":f.name,"state":"LAUNCHING","plan":"{}"},SimpleNamespace(max_native_calls=64))[0]
def serial(root):
    paths,gates,s,j=setup(root,6,True);rows=[];t=time.perf_counter()
    try:
        for i,path in enumerate(paths):
            f=P.Path(path);h=launch(j,f);assert j.is_active(f)
            until(lambda:h.phase=="COMMIT_SENT");assert lane(restart(root),P.Path(paths[(i+1)%6]))=="BLOCKED"
            assert j.longrun_cancel(f)["status"]=="LONGRUN_CANCEL_REQUESTED_AFTER_CURRENT_NATIVE"
            P.Path(gates[path]).touch();assert h.wait()==0,h.error
            assert h.result["seal_equal"] and h.result["fowner"]==1 and h.result["surrogate_calls"]==0
            assert not j.is_active(f) and s.proc.is_alive() and inspect_state(j,f)=="PAUSED"
            rows.append(h.result)
        assert len({r["pid"] for r in rows})==1;s.close()
        return {"rows":rows,"elapsed":time.perf_counter()-t,"parent_prechecks":j.args_for_existing.call_count}
    finally:
        if s.proc.is_alive():s.proc.kill();s.proc.join(5)
def in_flight(root,crash):
    paths,_,s,j=setup(root,2,False);f,other=map(P.Path,paths);handles=[];attempt=None
    try:
        h=launch(j,f);stage=local.stage_path(f,64)
        attempt=until(lambda:next(iter(stage.rglob("child.json")),None)).parent
        for name in ("child.json","grand.json"):
            pid=json.loads((attempt/name).read_text())["pid"]
            handles.append(win.checked(win.openproc(0x00100001,False,pid),"OpenProcess"))
        assert all(win.alive(x) for x in handles) and lane(restart(root),other)=="BLOCKED"
        seal=local.config_path(f).read_bytes()
        assert (attempt/"launch.json").is_file() and not (attempt.parent/"complete.json").exists()
        r={}
        if crash:
            t=time.perf_counter();s.proc.kill();overlap=False;first_free=None;first_dead=None
            jr=restart(root)
            while time.perf_counter()-t<4:
                free=lane(jr,other)=="AVAILABLE";live=any(win.alive(x) for x in handles);now=time.perf_counter()-t
                if free and first_free is None:first_free=now
                if not live and first_dead is None:first_dead=now
                if free and live:overlap=True
                if first_free is not None and first_dead is not None:break
                time.sleep(.001)
            assert h.wait()==3 and s.retired
            r.update(overlap_observed=overlap,first_free_s=first_free,first_all_dead_s=first_dead,children_alive=[win.alive(x) for x in handles],worker_exit=s.proc.exitcode)
        else:
            assert j.longrun_cancel(f)["status"]=="LONGRUN_CANCEL_REQUESTED_AFTER_CURRENT_NATIVE"
            assert all(win.alive(x) for x in handles) and lane(restart(root),other)=="BLOCKED"
            (attempt/"release").touch();assert h.wait()==3
            assert json.loads((attempt/"exit.json").read_text())["returncode"]==19
            r.update(cancel_held_until_child_release=True,exit_record=19,children_alive=[win.alive(x) for x in handles])
        assert local.config_path(f).read_bytes()==seal and not (attempt.parent/"complete.json").exists()
        assert not (stage/"simc_results"/"V291_RESULT.json").exists()
        assert inspect_state(restart(root),f)=="HELD"
        r.update(seal_equal=True,complete=False,reconciled="HELD",launch_candidates=json.loads((attempt/"launch.json").read_text())["candidate_count"])
        s.close();return r
    finally:
        if attempt is not None:(attempt/"release").touch()
        if s.proc.is_alive():s.proc.kill();s.proc.join(5)
        for x in handles:
            if win.alive(x) and win.wait(x,3000)==258:
                win.checked(win.terminate(x,99),"test cleanup");assert win.wait(x,5000)==0
            win.close(x)
def main(out):
    report={"scope":"Windows, actual LocalJobs launch seam/v293 admission/v096/v291/group and v106 lock; synthetic installed/F/parent checks and test child+grandchild; no actual SimC","native_calls":0,"python":sys.version,"checks":{}}
    with tempfile.TemporaryDirectory(prefix="ss08-") as t:
        root=P.Path(t).resolve()
        for name,fn in [("serial",serial),("cancel",lambda p:in_flight(p,False)),("crash",lambda p:in_flight(p,True))]:
            try:report["checks"][name]=fn(root/name)
            except BaseException:
                for log in (root/name).rglob("V293_WORKER.log"):print(log.read_text(encoding="utf8"),file=sys.stderr)
                raise
            write(out,report);print(name,report["checks"][name],flush=True)
    report["status"]="OBSERVED";write(out,report)
if __name__=="__main__":
    if sys.argv[1] in ("surrogate","grand"):sys.exit(surrogate(P.Path(sys.argv[2]),sys.argv[1]=="grand"))
    main(P.Path(sys.argv[1]))
