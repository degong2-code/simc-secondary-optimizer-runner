"""8/16-worker opt-in using the existing whole-wave protocol.
Historical v1/v2 modules and seals are intentionally immutable. Only the
worker scope is extended; the batch and result checks below are preserved
from v1 and the receipt lifecycle from v2. No new search or cache policy.
"""
from __future__ import annotations
import pathlib
import subprocess
import sys
import time
import lab178_parallel_group as v1
import parallel_native_contract as v2
import lab131_profileset_group as legacy

SCHEMA=v2.SCHEMA
CONTRACT="native_result_validated_v3"
SUPPORTED_WORKERS=(2,3,4,8,16)
need=v1.need
sha=v1.sha
canonical=v1.canonical
load=v1.load
engine=v1.engine
oil=v1.oil
atomic_bytes=v1.atomic_bytes
available_cpu_count=v1.available_cpu_count
checked_revision=v2.checked_revision


def checked_workers(workers):
    need(type(workers) is int and workers in (8,16),"PARALLEL_EXTENDED_WORKERS_8_OR_16_REQUIRED")
    return workers


def select(revision,workers,saved=None):
    # No reinterpretation of saved v1/v2 modes; even a different valid
    # worker count is a contract drift, not an automatic upgrade.
    if type(workers) is int and workers in (2,3,4):
        return v2.select(revision,workers,saved)
    checked_revision(revision)
    checked_workers(workers)
    mode={"schema":SCHEMA,"workers":workers,"child_threads":1,
          "source_sha256":sha(pathlib.Path(__file__).read_bytes()),
          "requested_iterations_preserved":True,"counted_samples_preserved":True,
          "contract":CONTRACT,"validator_source_sha256":sha(pathlib.Path(__file__).read_bytes())}
    if saved is not None:
        need(type(saved) is dict and saved==mode,"PARALLEL_SESSION_CONTRACT_DRIFT")
    return sys.modules[__name__],mode


def manifest(plans,requests,workers):
    checked_workers(workers)
    need(len(requests) in (8,16,24) and len(plans)==len(requests) and
         all(r["iterations"] in (56,320) for r in requests),"LAB178_CUBIC_WAVE_SCOPE")
    revision=checked_revision(requests[0]["native_revision"])
    need(all(r["native_revision"]==revision for r in requests),"PARALLEL_WAVE_REVISION_DRIFT")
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
