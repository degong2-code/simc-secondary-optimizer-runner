"""Joint F/P Profileset contract, explicit mode only.

Reuse the PERF41 whole-wave protocol, Native acceptance and v291 journal.
The historical lab131/parallel v1-v3 module bytes remain unchanged so
existing seals are still replayable. Actual batch includes the exact F/P
owner assignments for every child; no new search or independent effect engine.
"""
from __future__ import annotations
import pathlib
import subprocess
import time
import sys
import lab131_profileset_group as legacy
import parallel_extended_contract as previous
import joint_static_runtime as joint
import v063_numeric_injection as numeric

SCHEMA="joint_static_profileset_group_v1"
CONTRACT="joint_F_P_native_result_validated_v1"
SUPPORTED_WORKERS=(1,2,3,4,8,16)
need=previous.need
sha=previous.sha
canonical=previous.canonical
load=previous.load
engine=previous.engine
oil=previous.oil
atomic_bytes=previous.atomic_bytes
available_cpu_count=previous.available_cpu_count
checked_revision=previous.checked_revision

def checked_workers(workers):
    need(type(workers) is int and workers in SUPPORTED_WORKERS,
         "JOINT_GROUP_WORKERS_REQUIRED")
    return workers

def select(revision,workers,saved=None):
    checked_revision(revision)
    checked_workers(workers)
    mode={"schema":SCHEMA,"contract":CONTRACT,"workers":workers,"child_threads":1,
          "source_sha256":sha(pathlib.Path(__file__).read_bytes()),
          "validator_source_sha256":sha(pathlib.Path(joint.__file__).read_bytes()),
          "requested_iterations_preserved":True,"counted_samples_preserved":True}
    need(saved is None or saved==mode,"JOINT_GROUP_SESSION_CONTRACT_DRIFT")
    return sys.modules[__name__],mode

def manifest(plans,requests,workers):
    checked_workers(workers)
    need(len(requests) in (8,16,24) and len(plans)==len(requests) and
         all(r["iterations"] in (56,320) for r in requests),"JOINT_GROUP_CUBIC_WAVE_SCOPE")
    revision=checked_revision(requests[0]["native_revision"])
    need(all(r["native_revision"]==revision and
             p["target"]==r["v092_base_target"] and p["iterations"]==r["iterations"]
             for p,r in zip(plans,requests)),"JOINT_GROUP_WAVE_PLAN_DRIFT")
    return dict(legacy.manifest(plans,requests),schema=SCHEMA,workers=workers,
        child_threads=1,joint_context_sha256=requests[0]["joint_context_sha256"],
        allocation_sha256=[r["joint_allocation"]["allocation_sha256"] for r in requests])

def _owner_values(req):
    w=req["joint_allocation"]
    need(joint.geometry.digest({k:v for k,v in w.items() if k!="allocation_sha256"})==
         w["allocation_sha256"],"JOINT_GROUP_WITNESS_DIGEST")
    tokens={r["owner"]:r["token"] for r in w["options"]}
    need(len(tokens)==len(w["options"]) and "flask" in tokens and
         joint._settings(req["input"],tokens)==tokens and
         joint.vector(req["v092_base_target"])==tuple(w["base"]) and
         joint.vector(req["target"])==tuple(w["final"]) and
         joint.vector(req["static_flask_F_vector"])==tuple(w["flask"]),
         "JOINT_GROUP_REQUEST_WITNESS_DRIFT")
    need(all(req["raw_gear_override"][s]+req["static_flask_F_vector"][s]==
         req["target"][s]+(req.get("external_trinkets") or {}).get("known_vector",{}).get(s,0)
         for s in numeric.STATS),"JOINT_GROUP_REQUEST_STATIC_ACCOUNTING")
    return tokens

def make_batch(requests,attempt,workers):
    checked_workers(workers)
    need(len(requests) in (8,16,24),"JOINT_GROUP_WAVE_SIZE")
    first=requests[0];owners=_owner_values(first)
    need(all(legacy.eligible_profile(r) for r in requests),"LAB131_LEAN_ONE_THREAD_REQUIRED")
    need(len({r["case_key"] for r in requests})==len(requests),"JOINT_GROUP_DUPLICATE_CASE")
    def stable_without_owners(parts):
        return [line for line in parts["stable_lines"].splitlines()
                if line.partition("=")[0] not in owners]
    stable=stable_without_owners(numeric.input_parts(first["input"]))
    values=[]
    for req in requests:
        tokens=_owner_values(req);parts=numeric.input_parts(req["input"])
        need(set(tokens)==set(owners) and
             all(req[k]==first[k] for k in ("iterations","simc_binary_sha256",
                "scenario_digest","native_revision","joint_context_sha256")) and
             req["joint_allocation"]["domain_sha256"]==first["joint_allocation"]["domain_sha256"] and
             req.get("external_trinkets")==first.get("external_trinkets") and
             req["v092_fixed_O"]==first["v092_fixed_O"] and
             stable_without_owners(parts)==stable and
             parts["stable_sha256"]==req["profile_stable_sha256"] and
             parts["gear_override"]==req["raw_gear_override"] and
             sha(req["input"].encode("utf8"))==req["input_sha256"],
             "JOINT_GROUP_REQUEST_SOURCE_DRIFT")
        for owner,token in tokens.items():joint._validate_replacement(owner,owners[owner],token)
        values.append(tokens)
    paths=[attempt/("case_%03d.json"%i) for i in range(len(requests))]
    lines=first["input"].splitlines()
    need(lines.count("threads=1")==1,"LAB178_ROOT_THREADS")
    body=["json2="+str(paths[0]) if l.startswith("json2=") else
          "threads="+str(workers) if l=="threads=1" else l for l in lines]
    body+=["profileset_work_threads=1","profileset_init_threads=1"]
    for i,req in enumerate(requests[1:],1):
        prefix='profileset."candidate_%03d"+='%i
        for s in numeric.STATS:body.append(prefix+"gear_"+s+"="+str(req["raw_gear_override"][s]))
        # Explicit full F/P assignments (even unchanged), matching the
        # proven Lab185 Profileset input form. No child inherits another
        # child's gear or consumable accidentally.
        for owner,token in sorted(values[i].items()):body.append(prefix+owner+"="+token)
        body.append(prefix+"json2="+str(paths[i]))
    raw=("\n".join(body)+"\n").encode("utf8");batch_sha=sha(raw)
    projected=[dict(r,case_key=sha(canonical({"schema":SCHEMA,"batch":batch_sha,
        "slot":i,"ordinary_key":r["case_key"],"workers":workers})),
        input_sha256=batch_sha,input=raw.decode("utf8"),json2_location=str(paths[i]))
        for i,r in enumerate(requests)]
    return raw,projected,paths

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
        actual["joint_native_options"]=joint.accept_options(req,doc)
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
