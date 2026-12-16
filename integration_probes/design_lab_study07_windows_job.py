"""Study07: Windows OS primitive experiment, no SimC, no product changes."""
import ast, contextlib, ctypes, hashlib, json, os, pathlib, subprocess, sys, tempfile, time
from ctypes import wintypes as W

K=ctypes.WinDLL("kernel32",use_last_error=True)
def api(name,args,result):
    fn=getattr(K,name);fn.argtypes=args;fn.restype=result
    return fn
create=api("CreateJobObjectW",[ctypes.c_void_p,W.LPCWSTR],W.HANDLE)
setinfo=api("SetInformationJobObject",[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD],W.BOOL)
assign=api("AssignProcessToJobObject",[W.HANDLE,W.HANDLE],W.BOOL)
current=api("GetCurrentProcess",[],W.HANDLE)
member=api("IsProcessInJob",[W.HANDLE,W.HANDLE,ctypes.POINTER(W.BOOL)],W.BOOL)
openproc=api("OpenProcess",[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
wait=api("WaitForSingleObject",[W.HANDLE,W.DWORD],W.DWORD)
terminate=api("TerminateProcess",[W.HANDLE,W.UINT],W.BOOL)
close=api("CloseHandle",[W.HANDLE],W.BOOL)
sethandle=api("SetHandleInformation",[W.HANDLE,W.DWORD,W.DWORD],W.BOOL)
class Basic(ctypes.Structure):
    _fields_=[("ProcessTime",ctypes.c_int64),("JobTime",ctypes.c_int64),("Flags",W.DWORD),("MinWS",ctypes.c_size_t),("MaxWS",ctypes.c_size_t),("ActiveLimit",W.DWORD),("Affinity",ctypes.c_size_t),("Priority",W.DWORD),("Scheduling",W.DWORD)]
class IO(ctypes.Structure):
    _fields_=[(str(i),ctypes.c_uint64) for i in range(6)]
class Extended(ctypes.Structure):
    _fields_=[("Basic",Basic),("IO",IO),("ProcMemory",ctypes.c_size_t),("JobMemory",ctypes.c_size_t),("PeakProc",ctypes.c_size_t),("PeakJob",ctypes.c_size_t)]
def checked(value,label):
    if not value: raise OSError(ctypes.get_last_error(),label)
    return value
def in_job(proc,job=None):
    value=W.BOOL()
    checked(member(proc,job,ctypes.byref(value)),"IsProcessInJob")
    return bool(value.value)
def self_job():
    job=checked(create(None,None),"CreateJobObjectW")
    try:
        checked(sethandle(job,1,0),"SetHandleInformation")
        info=Extended();info.Basic.Flags=0x2000
        checked(setinfo(job,9,ctypes.byref(info),ctypes.sizeof(info)),"SetInformationJobObject")
        checked(assign(job,current()),"AssignProcessToJobObject")
        assert in_job(current(),job)
        return job # deliberately retained until kernel process teardown
    except BaseException:
        close(job);raise
class SessionBlocked(ValueError): pass
def exact_lock(source):
    raw=source.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert blob=="ae3d9e05471927dfd7f04d9322cb450b6c0391bd",blob
    node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="worker_lock")
    ns=dict(contextlib=contextlib,pathlib=pathlib,os=os,SessionBlocked=SessionBlocked)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),"exec"),ns)
    return ns["worker_lock"]
def write(path,data):
    temp=path.with_suffix(".tmp");temp.write_text(json.dumps(data),encoding="utf8");temp.replace(path)
def child(root):
    end=time.monotonic()+12
    while not (root/"release").exists() and time.monotonic()<end: time.sleep(.01)
def worker(root,source,mode):
    lock=exact_lock(source)
    host=in_job(current());job=None
    if mode=="job":
        try:job=self_job()
        except OSError as e:
            write(root/"setup.json",{"host_job":host,"error":str(e),"winerror":e.args[0]})
            return 4
    write(root/"setup.json",{"host_job":host,"job_assigned":bool(job)})
    with lock(root):
        p=subprocess.Popen([sys.executable,__file__,"child",str(root)])
        try:
            inherited=in_job(W.HANDLE(int(p._handle)),job) if job else None
            write(root/"ready.json",{"pid":p.pid,"same_job":inherited})
            p.wait(timeout=16)
        finally:
            if p.poll() is None:p.kill();p.wait(timeout=5)
    return 0
def available(lock,root):
    try:
        with lock(root):return True
    except SessionBlocked:return False
def alive(handle):
    state=wait(handle,0)
    assert state in (0,258),state
    return state==258
def arm(root,source,mode,crash):
    root.mkdir();lock=exact_lock(source)
    p=subprocess.Popen([sys.executable,__file__,"worker",str(root),str(source),mode])
    h=None
    try:
        deadline=time.monotonic()+10
        while not (root/"ready.json").exists() and p.poll() is None and time.monotonic()<deadline:time.sleep(.01)
        setup=json.loads((root/"setup.json").read_text())
        if "error" in setup:
            assert p.wait(timeout=5)==4
            return dict(mode=mode,crash=crash,setup_blocked=setup)
        assert (root/"ready.json").exists(),"no ready"
        ready=json.loads((root/"ready.json").read_text());h=checked(openproc(0x00100001,False,ready["pid"]),"OpenProcess")
        assert alive(h) and not available(lock,root)
        if mode=="job":assert ready["same_job"] is True
        result=dict(mode=mode,crash=crash,setup=setup,ready=ready)
        if crash:
            t=time.perf_counter();p.kill();first_unlock=None;first_exit=None;overlap=False
            while time.perf_counter()-t<3:
                free=available(lock,root);running=alive(h);now=time.perf_counter()-t
                if free and first_unlock is None:first_unlock=now
                if not running and first_exit is None:first_exit=now
                if free and running:overlap=True
                if first_unlock is not None and (first_exit is not None or mode=="baseline"):break
                time.sleep(.001)
            p.wait(timeout=5)
            result.update(first_observed_unlock_s=first_unlock,first_observed_child_exit_s=first_exit,observed_free_lane_with_live_child=overlap,child_alive_after_worker_wait=alive(h))
            assert first_unlock is not None
            if mode=="job":result["containment_observed"]=first_exit is not None
        else:
            (root/"release").touch();assert p.wait(timeout=5)==0
            assert not alive(h) and available(lock,root)
            result["normal_release_ok"]=True
        return result
    finally:
        (root/"release").touch()
        if p.poll() is None:p.kill();p.wait(timeout=5)
        if h:
            if alive(h):
                if wait(h,3000)==258:
                    checked(terminate(h,99),"TerminateProcess test child")
                    assert wait(h,5000)==0
            close(h)
def main(source,out):
    arms=[]
    with tempfile.TemporaryDirectory(prefix="ssfindout-study07-") as tmp:
        root=pathlib.Path(tmp)
        for i,(mode,crash) in enumerate([("baseline",True),("job",False)]+[("job",True)]*5):
            result=arm(root/str(i),source,mode,crash);arms.append(result);print(json.dumps(result),flush=True)
    result={"scope":"Windows OS primitive and exact v106 lock only; not real worker/SimC/HTTP","python":sys.version,"arms":arms,"native_calls":0,"status":"OBSERVED"}
    write(out,result)
if __name__=="__main__":
    if sys.argv[1]=="child":child(pathlib.Path(sys.argv[2]))
    elif sys.argv[1]=="worker":sys.exit(worker(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),sys.argv[4]))
    else:main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
