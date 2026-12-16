"""Study09 research-only: fail-closed admission based on existing V293 evidence.
No production patch, new runtime state, actual SimC, automatic recovery or retry.
Reuses Study08 exact source fixture; only new boundary is held admission.
"""
import json,pathlib as P,sys,tempfile,time
from fastapi import HTTPException
import design_lab_study08_windows_supervisor as s
local,web,win=s.local,s.web,s.win

class GuardedJobs(web.LocalJobs):
    """Scoped prototype, NOT general-purpose lane authority.
    No state is modified. Only fresh and proven zero-native user pause
    are released in this fixture. Any other established state is HELD.
    """
    def assert_calculation_idle(self, *, except_session=None):
        super().assert_calculation_idle(except_session=except_session)
        for f in self.root.iterdir():
            if not (web.KEY.fullmatch(f.name) and f.is_dir() and not f.is_symlink()):
                continue
            try:
                wp=local.worker_state_path(f); cp=local.config_path(f)
                if not cp.exists() and not wp.exists():
                    if local.fresh_unestablished(f,64):continue
                    raise ValueError("unexpected launch evidence")
                cfg=local.config(f)
                if cfg is None or wp.is_symlink() or not wp.is_file():
                    raise ValueError("unknown worker state")
                w=json.loads(wp.read_text(encoding="utf8"))
                status=local.read_status(f,active=False)
                p=status["progress"]
                if (w.get("schema")==local.SCHEMA and
                    w.get("status")==p.get("status")=="PAUSED_USER_CANCEL"
                    and p["completed_jobs"]==p["native_attempts"]==0
                    and not any(local.stage_path(f,cfg["native_budget"]).rglob("launch.json"))):
                    continue
            except (OSError,ValueError,KeyError,TypeError):
                pass
            raise HTTPException(409,detail={"code":"STUDY09_UNCERTAIN_LANE_HELD"})

def guarded(root):
    j=GuardedJobs(root,source_credential_store=object())
    j.shared_calculation_lane=True
    return j

def admission(j,f):
    try:j.assert_calculation_idle(except_session=f.name);return "AVAILABLE"
    except HTTPException as e:
        assert e.status_code==409
        return e.detail["code"]

def blocked_launch(j,f):
    try:
        # Deliberately protect Popen even if an invariant regresses.
        with s.mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("must not spawn")) as spawn:
            j.longrun_launch(f,budget=64,batch=4,elapsed=900,continuous=True)
    except HTTPException as e:
        assert e.status_code==409 and spawn.call_count==0
        return e.detail["code"]
    raise AssertionError("launch was not blocked")

def clean(root):
    paths,gates,supervisor,j=s.setup(root,2,True)
    f,other=map(P.Path,paths)
    try:
        assert admission(guarded(root),f)=="AVAILABLE"
        # Actual existing launch -> QUEUED -> lock -> authorization.
        h=s.launch(j,f);s.until(lambda:h.phase=="COMMIT_SENT")
        assert admission(guarded(root),f)=="STUDY09_UNCERTAIN_LANE_HELD"
        assert j.longrun_cancel(f)["status"]=="LONGRUN_CANCEL_REQUESTED_AFTER_CURRENT_NATIVE"
        P.Path(gates[str(f)]).touch()
        assert h.wait()==0 and h.result["surrogate_calls"]==0
        assert s.inspect_state(s.restart(root),f)=="PAUSED"
        state=json.loads(local.worker_state_path(f).read_text())["status"]
        same=admission(guarded(root),f);cross=admission(guarded(root),other)
        assert same==cross=="AVAILABLE",(state,same,cross)
        supervisor.close()
        return {"fresh":"AVAILABLE","committed":"HELD","clean_paused_state":state,
                "same_after_clean":same,"other_after_clean":cross,
                "native_calls":0,"surrogate_calls":0}
    finally:
        if supervisor.proc.is_alive():supervisor.proc.kill();supervisor.proc.join(5)

def crash_or_failure(root,crash):
    paths,_,supervisor,j=s.setup(root,2,False)
    f,other=map(P.Path,paths);handles=[];attempt=None
    try:
        h=s.launch(j,f);stage=local.stage_path(f,64)
        def ready_attempt():
            p=next(iter(stage.rglob("child.json")),None)
            if p is not None:return p
            if h.poll() is not None:
                raise AssertionError(("task exited before surrogate",h.code,h.error,h.result))
        attempt=s.until(ready_attempt).parent
        for name in ("child.json","grand.json"):
            pid=json.loads((attempt/name).read_text())["pid"]
            handles.append(win.checked(win.openproc(0x00100001,False,pid),"OpenProcess"))
        assert all(win.alive(x) for x in handles)
        seal=local.config_path(f).read_bytes()
        g=guarded(root);legacy=s.restart(root)
        codes_before=[admission(g,x) for x in (f,other)]
        assert all(x!="AVAILABLE" for x in codes_before)
        if crash:
            t=time.perf_counter();supervisor.proc.kill()
            samples=0;legacy_overlap=False;guard_overlap=False;first_dead=None;first_free=None
            # Positive exact process handles are only measurement, NEVER clearance authority.
            while time.perf_counter()-t<4:
                a=s.lane(legacy,other)
                b=admission(g,other)
                c=admission(g,f)
                live=any(win.alive(x) for x in handles);now=time.perf_counter()-t
                samples+=1
                if a=="AVAILABLE" and first_free is None:first_free=now
                if not live and first_dead is None:first_dead=now
                legacy_overlap|=a=="AVAILABLE" and live
                guard_overlap|=(b=="AVAILABLE" or c=="AVAILABLE") and live
                assert b!="AVAILABLE" and c!="AVAILABLE"
                if first_dead is not None and first_free is not None:break
                time.sleep(.001)
            assert h.wait()==3 and supervisor.retired
            assert not guard_overlap
            observation={"samples":samples,"legacy_overlap_observed":legacy_overlap,
                         "guard_overlap_observed":guard_overlap,"first_legacy_free_s":first_free,
                         "first_all_dead_s":first_dead}
        else:
            assert j.longrun_cancel(f)["status"]=="LONGRUN_CANCEL_REQUESTED_AFTER_CURRENT_NATIVE"
            (attempt/"release").touch()
            assert h.wait()==3
            assert json.loads((attempt/"exit.json").read_text())["returncode"]==19
            observation={"surrogate_exit":19}
        assert all(win.wait(x,5000)==0 for x in handles)
        # Even with all known descendants dead, a new owner cannot infer
        # release authority from current persisted state. No timer clearance.
        newg=guarded(root)
        before=local.worker_state_path(f).read_bytes()
        codes=[blocked_launch(newg,x) for x in (f,other)]
        assert codes==["STUDY09_UNCERTAIN_LANE_HELD"]*2,codes
        time.sleep(.1)
        assert admission(guarded(root),other)=="STUDY09_UNCERTAIN_LANE_HELD"
        assert before==local.worker_state_path(f).read_bytes()
        assert seal==local.config_path(f).read_bytes()
        assert not (attempt.parent/"complete.json").exists()
        assert not (stage/"simc_results"/"V291_RESULT.json").exists()
        assert s.inspect_state(s.restart(root),f)=="HELD"
        observation.update(known_descendants_dead=True,post_death_launch_codes=codes,
                           worker_state=json.loads(before)["status"],seal_equal=True,
                           reconciled="HELD",new_result=False,automatic_clearance=False)
        supervisor.close()
        return observation
    finally:
        if attempt is not None:(attempt/"release").touch()
        if supervisor.proc.is_alive():supervisor.proc.kill();supervisor.proc.join(5)
        for x in handles:
            if win.alive(x) and win.wait(x,3000)==258:
                win.checked(win.terminate(x,99),"test cleanup")
                assert win.wait(x,5000)==0
            win.close(x)

def main(out):
    report={"scope":"Study08 actual pinned launch/worker/group/campaign seam, source and Native surrogate mocks; new scoped conservative admission only","native_calls":0,"python":sys.version,"checks":{}}
    with tempfile.TemporaryDirectory(prefix="ss09-") as t:
        root=P.Path(t).resolve() # identical to Study08; preserve canonical binary path comparison
        for name,fn in (("clean",clean),("crash",lambda p:crash_or_failure(p,True)),("failed",lambda p:crash_or_failure(p,False))):
            try:report["checks"][name]=fn(root/name)
            except BaseException:
                for log in (root/name).rglob("V293_WORKER.log"):
                    print(log.read_text(encoding="utf8"),file=sys.stderr,flush=True)
                for log in (root/name).rglob("stderr.txt"):
                    print(log.read_text(encoding="utf8",errors="replace"),file=sys.stderr,flush=True)
                raise
            s.write(out,report);print(name,report["checks"][name],flush=True)
    report["status"]="OBSERVED";s.write(out,report)
if __name__=="__main__":main(P.Path(sys.argv[1]))
