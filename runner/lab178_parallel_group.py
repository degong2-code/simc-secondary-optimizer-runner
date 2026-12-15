"""Opt-in Cubic64 parallel execution candidate; not a release/default.
Keep lab131 v1 source and historical receipts byte-compatible. This adapter
versions the whole-wave executor boundary; it does not replace the planner,
static acceptance, session lock, journal, or ordinary cache. No new dependency.
"""
from __future__ import annotations
import os
import subprocess
import time
import pathlib
import lab131_profileset_group as legacy

SCHEMA="lab178_profileset_parallel_v1"
SUPPORTED_REVISION="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
need=legacy.need
sha=legacy.sha
canonical=legacy.canonical
load=legacy.load
engine=legacy.engine
oil=legacy.oil
atomic_bytes=legacy.atomic_bytes


def checked_workers(workers):
    need(type(workers) is int and 2<=workers<=4,"LAB178_WORKERS_2_TO_4_REQUIRED")
    return workers


def available_cpu_count():
    """Conservative local process CPU capacity, not a performance estimate.
    Windows affinity mask is group-local; on uncertain detection use one.
    No claim of physical topology or CPU load detection.
    """
    count=os.cpu_count() or 1
    try:
        if hasattr(os,"sched_getaffinity"):
            return max(1,min(count,len(os.sched_getaffinity(0))))
        if os.name=="nt":
            import ctypes
            from ctypes import wintypes
            kernel=ctypes.WinDLL("kernel32",use_last_error=True)
            kernel.GetCurrentProcess.restype=wintypes.HANDLE
            kernel.GetProcessAffinityMask.argtypes=(wintypes.HANDLE,
                ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t))
            kernel.GetProcessAffinityMask.restype=wintypes.BOOL
            process=ctypes.c_size_t();system=ctypes.c_size_t()
            if kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(),
                    ctypes.byref(process),ctypes.byref(system)) and process.value:
                return max(1,min(count,process.value.bit_count()))
        if hasattr(os,"process_cpu_count"):
            return max(1,min(count,os.process_cpu_count() or 1))
    except (OSError,ValueError,AttributeError):
        pass
    return 1


def manifest(plans,requests,workers):
    checked_workers(workers)
    need(all(r["native_revision"]==SUPPORTED_REVISION for r in requests),
         "LAB178_UNVERIFIED_SIMC_REVISION")
    need(len(requests) in (8,16,24) and len(plans)==len(requests) and
         all(r["iterations"] in (56,320) for r in requests),"LAB178_CUBIC_WAVE_SCOPE")
    return dict(legacy.manifest(plans,requests),schema=SCHEMA,workers=workers,
        child_threads=1,legacy_source_sha256=sha(pathlib.Path(legacy.__file__).read_bytes()))


def make_batch(requests,attempt,workers):
    checked_workers(workers)
    raw,projected,paths=legacy.make_batch(requests,attempt)
    lines=raw.decode("utf8").splitlines()
    need(lines.count("threads=1")==1,"LAB178_ROOT_THREADS")
    raw=("\n".join(f"threads={workers}" if s=="threads=1" else s for s in lines)+"\n").encode()
    batch_sha=sha(raw)
    result=[dict(q,case_key=sha(canonical({"schema":SCHEMA,"batch":batch_sha,
        "slot":i,"ordinary_key":r["case_key"],"workers":workers})),
        input_sha256=batch_sha,input=raw.decode("utf8"))
        for i,(q,r) in enumerate(zip(projected,requests))]
    return raw,result,paths

def checked_results(requests,attempt,workers):
    body,projected,paths=make_batch(requests,attempt,workers)
    need((attempt/"input.simc").read_bytes()==body,"LAB178_EXECUTED_INPUT_DRIFT")
    values=[]
    seeds=set()
    summary=None
    for slot,(req,path) in enumerate(zip(projected,paths)):
        need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<50_000_000,
             "LAB178_CASE_JSON2_MISSING_OR_SIZE")
        raw=path.read_bytes()
        actual,doc=oil.ingest_native_bytes(req,raw)
        opts=doc["sim"]["options"];seed=opts.get("seed")
        threads=workers if slot==0 else 1
        requested=req["iterations"]
        reported=opts.get("iterations")
        # Narrow evidence-bound contract: retain the full original sample
        # count, record actual work, never silently compensate or retry.
        # If future SimC behaves differently, report the actual discrepancy.
        need(type(seed) is int and seed>0 and seed not in seeds and
             type(opts.get("threads")) is int and opts["threads"]==threads and
             type(reported) is int and requested<=reported<=requested+threads-1 and
             type(actual["dps_samples"]) is int and
             actual["dps_samples"]==reported-threads==requested-1 and
             opts.get("target_error")==0 and opts.get("deterministic")==0,
             "LAB178_ACTUAL_ITERATION_SAMPLE_OR_THREAD_DRIFT:"+
             str({"slot":slot,"requested":requested,"reported":reported,
                  "threads":opts.get("threads"),"samples":actual["dps_samples"]}))
        actual["reported_iterations"]=reported
        actual["actual_threads"]=threads
        seeds.add(seed)
        actual["simc_seed"]=seed
        if slot==0:
            records=doc["sim"]["profilesets"]["results"]
            need(type(records) is list and len(records)==len(paths)-1,
                 "LAB178_PARENT_SUMMARY_COUNT")
            summary={row["name"]:row for row in records}
            need(set(summary)=={"candidate_%03d"%i for i in range(1,len(paths))},
                 "LAB178_PARENT_SUMMARY_NAMES")
        else:
            row=summary["candidate_%03d"%slot]
            need(row["mean"]==actual["dps_mean"] and
                 row["mean_stddev"]==actual["dps_sem"] and
                 row["iterations"]==req["iterations"],
                 "LAB178_PARENT_CHILD_RESULT_DRIFT")
        values.append(actual)
    return projected,values

def execute_or_replay(root,plans,requests,binary,*,workers,cache_only=False):
    """A complete group is immutable. Failed attempt folders are preserved.
    New invocation may retry the same group; no in-invocation retry loop.
    The caller holds existing session lock and owns logical budget/journal.
    """
    expected=manifest(plans,requests,workers)
    root.mkdir(parents=True,exist_ok=True)
    plan_path=root/"plan.json"
    if plan_path.exists():need(load(plan_path)==expected,"LAB178_GROUP_PLAN_DRIFT")
    else:
        need(not any(root.iterdir()) and not cache_only,"LAB178_UNSEALED_OR_CACHE_ONLY")
        engine.write_atomic(plan_path,expected)
    done=root/"complete.json"
    if done.exists():
        receipt=load(done)
        attempt_id=receipt.get("attempt")
        need(type(attempt_id) is int and attempt_id>0,"LAB178_ATTEMPT_ID")
        attempt=root/("attempt_%06d"%attempt_id)
        need(not attempt.is_symlink(),"LAB178_ATTEMPT_SYMLINK")
        exit_record=load(attempt/"exit.json")
        need(exit_record==receipt["exit"] and exit_record["returncode"]==0 and
             sha((attempt/"stdout.txt").read_bytes())==exit_record["stdout_sha256"] and
             sha((attempt/"stderr.txt").read_bytes())==exit_record["stderr_sha256"],"LAB178_EXIT_OR_LOG_DRIFT")
        projected,actual=checked_results(requests,attempt,workers)
        need(receipt=={"schema":SCHEMA,"manifest":expected,"attempt":attempt_id,
                       "exit":exit_record,"results":actual},"LAB178_GROUP_RECEIPT_DRIFT")
        return projected,actual,False
    need(not cache_only,"LAB178_CACHE_ONLY_NO_COMPLETE_GROUP")
    need(workers<=available_cpu_count(),"LAB178_LOCAL_CPU_BUDGET_UNAVAILABLE")
    attempt_ids=[int(p.name[8:]) for p in root.iterdir()
                 if p.is_dir() and p.name.startswith("attempt_") and p.name[8:].isdigit()]
    attempt_id=max(attempt_ids,default=0)+1
    attempt=root/("attempt_%06d"%attempt_id);attempt.mkdir()
    body,_,_=make_batch(requests,attempt,workers)
    atomic_bytes(attempt/"input.simc",body)
    engine.write_atomic(attempt/"launch.json",{"schema":SCHEMA,"candidate_count":len(requests),
        "input_sha256":sha(body),"logical_plan":expected,"actual_starts_unknown_on_failure":True})
    started=time.monotonic()
    with (attempt/"stdout.txt").open("wb") as stdout,(attempt/"stderr.txt").open("wb") as stderr:
        proc=subprocess.run([str(binary),str(attempt/"input.simc")],cwd=binary.parent,
                            stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,timeout=240)
    exit_record={"returncode":proc.returncode,"wall_seconds":time.monotonic()-started,
                 "stdout_sha256":sha((attempt/"stdout.txt").read_bytes()),
                 "stderr_sha256":sha((attempt/"stderr.txt").read_bytes())}
    engine.write_atomic(attempt/"exit.json",exit_record)
    need(proc.returncode==0,"LAB178_NATIVE_EXIT_"+str(proc.returncode)+"_SEE_ORIGINAL_STDERR")
    projected,actual=checked_results(requests,attempt,workers)
    engine.write_atomic(done,{"schema":SCHEMA,"manifest":expected,"attempt":attempt_id,
                             "exit":exit_record,"results":actual})
    return projected,actual,True

