"""Lab131 explicit lean single-thread ProfileSet research adapter.
The ordinary v290 source hash and single-case cache format remain untouched.
Whole-group receipt and journal commit, no partial recovery scheduler.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
import pathlib
import subprocess
import tempfile
import time
import v290_multiscale_adaptive_policy as policy
import v065_v015_scheduler_adapter as legacy
import v063_numeric_injection as numeric
import v091_weapon_oil_external_adapter as oil
import v065_original_scheduler_native_bridge as engine

SCHEMA="lab131_profileset_group_v1"
need=policy.need
def _validated_inputs(observations,total,lower,upper,native_calls_used,
                      max_native_calls,scout_iterations,confirmation_iterations,
                      max_iterations):
    need(type(total) is int and 1 <= total <= 100000 and
         type(lower) in (tuple, list) and type(upper) in (tuple, list)
         and len(lower) == len(upper) == 4 and
         all(type(x) is int for x in (*lower, *upper)) and
         all(0 <= a <= b <= total for a, b in zip(lower, upper)) and
         sum(lower) <= total <= sum(upper), "OPTIMIZER_BOUNDS")
    lower, upper = tuple(lower), tuple(upper)
    need(type(native_calls_used) is int and native_calls_used >= 0 and
         type(max_native_calls) is int and 1 <= max_native_calls <= 100000,
         "EXPLICIT_NATIVE_CALL_BUDGET_REQUIRED")
    need(type(scout_iterations) is int and
         type(confirmation_iterations) is int and
         type(max_iterations) is int and
         1 <= scout_iterations < confirmation_iterations <= max_iterations,
         "ITERATION_BUDGET_ORDER")
    need(type(observations) is list, "NATIVE_OBSERVATIONS_LIST")
    by_vector, identities = policy._best_by_vector(
        observations, total, lower, upper)
    return lower, upper, by_vector, identities


def _phase_flags(unique, observed_count, max_native_calls):
    desired_global = min(64, max(8, math.ceil(2 * math.sqrt(max_native_calls))))
    small_budget_precision_due = (
        10 <= max_native_calls <= 16
        and unique >= max(8, max_native_calls - 4))
    periodic_precision_due = (
        observed_count % 16 in (14, 15)
        and unique >= min(32, max(8, desired_global // 2)))
    global_due = unique < desired_global or (
        observed_count % 23 == 0 and observed_count > desired_global)
    return desired_global, small_budget_precision_due or periodic_precision_due, global_due


def _global_scout_candidate(total, lower, upper, desired_global, observed):
    if not observed:
        return policy._apportion(total, lower, upper, (1,1,1,1)), "GLOBAL_BALANCED_BASELINE_FIRST"
    candidate = policy._unobserved_global_maximin(
        total,lower,upper,desired_global,observed)
    return candidate, "GLOBAL_MAXIMIN_SIMPLEX_COVERAGE" if candidate is not None else None


def independent_global_prefix(observations, *, total, lower, upper,
                              native_calls_used, max_native_calls, max_group,
                              invocation_calls_remaining, pending_exists,
                              scout_iterations=64, confirmation_iterations=320,
                              max_iterations=5120):
    """Research-only: exact score-independent prefix of ordinary v290.

    Caller must supply already validated committed observations and the exact
    attempt budget. No pseudo-observations, DPS/SEM predictions, Native calls,
    new policy, worker admission, cache or journal changes. Not called by v291.
    Stop BEFORE any possible precision or DPS-dependent decision, even if the
    sequential planner could sometimes fall through to another global scout.
    A pre-existing pending request belongs to the original recovery path.
    """
    lower, upper, by_vector, _ = _validated_inputs(
        observations,total,lower,upper,native_calls_used,max_native_calls,
        scout_iterations,confirmation_iterations,max_iterations)
    need(type(max_group) is int and 1 <= max_group <= 64,
         "RESEARCH_PREFIX_GROUP_LIMIT")
    need(type(invocation_calls_remaining) is int and invocation_calls_remaining >= 0,
         "RESEARCH_PREFIX_INVOCATION_LIMIT")
    need(type(pending_exists) is bool,"RESEARCH_PREFIX_PENDING_FLAG")
    actions=[]
    observed=set(by_vector)
    stop="PENDING_REQUIRES_ORIGINAL_RECOVERY" if pending_exists else None
    while stop is None:
        k=len(actions)
        if native_calls_used+k>=max_native_calls:
            stop="TOTAL_BUDGET";break
        if k>=invocation_calls_remaining:
            stop="INVOCATION_BUDGET";break
        if k>=max_group:
            stop="GROUP_LIMIT";break
        desired,precision_due,global_due=_phase_flags(
            len(observed),len(observations)+k,max_native_calls)
        if precision_due:
            stop="POSSIBLE_PRECISION_DECISION";break
        if not global_due:
            stop="DPS_DEPENDENT_DECISION";break
        candidate,decision=_global_scout_candidate(total,lower,upper,desired,observed)
        if candidate is None:
            stop="GLOBAL_POOL_EXHAUSTED";break
        need(legacy.eligible(candidate,total,lower,upper) and candidate not in observed,
             "PROPOSED_CANDIDATE_NOT_NEW_AND_FEASIBLE")
        actions.append({"index":len(observations)+k,
                        "native_calls_used_before":native_calls_used+k,
                        "decision":decision,
                        "next_request":{"phase":"scout","target":legacy.to_target(candidate),
                                        "iterations":scout_iterations,
                                        "interpretation":"UNMEASURED_NATIVE_CANDIDATE"}})
        # Geometry only. Never add an unmeasured vector to actual observations.
        observed.add(candidate)
    return {"schema":"lab128_independent_global_prefix_research_v1",
            "actions":actions,"stop_reason":stop,
            "native_calls_reserved_if_executed":len(actions),
            "observations_created":0,"native_execution_authorized":False}



def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")

def load(path):
    return json.loads(path.read_bytes())

def atomic_bytes(path,raw):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".group-",suffix=".tmp")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def group_root(output,index):
    return output/"groups"/("group_%05d"%index)

def eligible_profile(request):
    lines=request["input"].splitlines()
    return (all([l for l in lines if l.startswith(key+"=")]==[key+"="+value]
                for key,value in (("report_details","0"),("collect_action_sequence","0"),("threads","1"))) and
            not any(x.startswith(("profileset.","profileset_","seed=")) for x in lines))

def make_batch(requests,attempt):
    """Reuse exact per-case source; only gear ratings and destination vary."""
    need(2<=len(requests)<=64,"LAB131_GROUP_SIZE")
    first=requests[0]
    parts=numeric.input_parts(first["input"])
    lines=first["input"].splitlines()
    need(all(eligible_profile(r) for r in requests),"LAB131_LEAN_ONE_THREAD_REQUIRED")
    need(len({r["case_key"] for r in requests})==len(requests),"LAB131_DUPLICATE_CASE")
    need(all(r["iterations"]==first["iterations"] and
             r["simc_binary_sha256"]==first["simc_binary_sha256"] and
             r["scenario_digest"]==first["scenario_digest"] and
             r["native_revision"]==first["native_revision"] and
             numeric.input_parts(r["input"])["stable_lines"]==parts["stable_lines"] and
             numeric.input_parts(r["input"])["gear_override"]==r["raw_gear_override"] and
             sha(r["input"].encode())==r["input_sha256"]
             for r in requests),"LAB131_REQUEST_SOURCE_DRIFT")
    paths=[attempt/("case_%03d.json"%i) for i in range(len(requests))]
    body=[("json2="+str(paths[0])) if x.startswith("json2=") else x for x in lines]
    body+=["profileset_work_threads=1","profileset_init_threads=1"]
    for i,r in enumerate(requests[1:],1):
        for stat in numeric.STATS:
            body.append('profileset."candidate_%03d"+=gear_%s=%s'%(i,stat,r["raw_gear_override"][stat]))
        body.append('profileset."candidate_%03d"+=json2=%s'%(i,paths[i]))
    raw=("\n".join(body)+"\n").encode()
    batch_sha=sha(raw)
    projected=[]
    for i,r in enumerate(requests):
        # The executed input is the complete group. Keep ordinary input/key
        # only as proposal provenance, never as claimed executed cache bytes.
        new=dict(r)
        new.update(case_key=sha(canonical({"schema":SCHEMA,"batch":batch_sha,"slot":i,"ordinary_key":r["case_key"]})),
                   input_sha256=batch_sha,input=raw.decode(),json2_location=str(paths[i]))
        projected.append(new)
    return raw,projected,paths

def manifest(plans,requests):
    return {"schema":SCHEMA,"plans":plans,"ordinary_request_keys":[r["case_key"] for r in requests],
            "ordinary_input_sha256":[r["input_sha256"] for r in requests],
            "binary_sha256":requests[0]["simc_binary_sha256"]}

def checked_results(requests,attempt):
    body,projected,paths=make_batch(requests,attempt)
    need((attempt/"input.simc").read_bytes()==body,"LAB131_EXECUTED_INPUT_DRIFT")
    values=[]
    seeds=set()
    summary=None
    for slot,(req,path) in enumerate(zip(projected,paths)):
        need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<50_000_000,
             "LAB131_CASE_JSON2_MISSING_OR_SIZE")
        raw=path.read_bytes()
        actual,doc=oil.ingest_native_bytes(req,raw)
        opts=doc["sim"]["options"];seed=opts.get("seed")
        need(type(seed) is int and seed>0 and seed not in seeds and
             opts.get("iterations")==req["iterations"] and opts.get("threads")==1,
             "LAB131_SEED_ITERATION_THREAD_DRIFT")
        seeds.add(seed)
        actual["simc_seed"]=seed
        if slot==0:
            records=doc["sim"]["profilesets"]["results"]
            need(type(records) is list and len(records)==len(paths)-1,
                 "LAB131_PARENT_SUMMARY_COUNT")
            summary={row["name"]:row for row in records}
            need(set(summary)=={"candidate_%03d"%i for i in range(1,len(paths))},
                 "LAB131_PARENT_SUMMARY_NAMES")
        else:
            row=summary["candidate_%03d"%slot]
            need(row["mean"]==actual["dps_mean"] and
                 row["mean_stddev"]==actual["dps_sem"] and
                 row["iterations"]==req["iterations"],
                 "LAB131_PARENT_CHILD_RESULT_DRIFT")
        values.append(actual)
    return projected,values

def execute_or_replay(root,plans,requests,binary,*,cache_only=False):
    """A complete group is immutable. Failed attempt folders are preserved.
    New invocation may retry the same group; no in-invocation retry loop.
    The caller holds existing session lock and owns logical budget/journal.
    """
    expected=manifest(plans,requests)
    root.mkdir(parents=True,exist_ok=True)
    plan_path=root/"plan.json"
    if plan_path.exists():need(load(plan_path)==expected,"LAB131_GROUP_PLAN_DRIFT")
    else:
        need(not any(root.iterdir()) and not cache_only,"LAB131_UNSEALED_OR_CACHE_ONLY")
        engine.write_atomic(plan_path,expected)
    done=root/"complete.json"
    if done.exists():
        receipt=load(done)
        attempt_id=receipt.get("attempt")
        need(type(attempt_id) is int and attempt_id>0,"LAB131_ATTEMPT_ID")
        attempt=root/("attempt_%06d"%attempt_id)
        need(not attempt.is_symlink(),"LAB131_ATTEMPT_SYMLINK")
        exit_record=load(attempt/"exit.json")
        need(exit_record==receipt["exit"] and exit_record["returncode"]==0 and
             sha((attempt/"stdout.txt").read_bytes())==exit_record["stdout_sha256"] and
             sha((attempt/"stderr.txt").read_bytes())==exit_record["stderr_sha256"],"LAB131_EXIT_OR_LOG_DRIFT")
        projected,actual=checked_results(requests,attempt)
        need(receipt=={"schema":SCHEMA,"manifest":expected,"attempt":attempt_id,
                       "exit":exit_record,"results":actual},"LAB131_GROUP_RECEIPT_DRIFT")
        return projected,actual,False
    need(not cache_only,"LAB131_CACHE_ONLY_NO_COMPLETE_GROUP")
    attempt_ids=[int(p.name[8:]) for p in root.iterdir()
                 if p.is_dir() and p.name.startswith("attempt_") and p.name[8:].isdigit()]
    attempt_id=max(attempt_ids,default=0)+1
    attempt=root/("attempt_%06d"%attempt_id);attempt.mkdir()
    body,_,_=make_batch(requests,attempt)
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
    need(proc.returncode==0,"LAB131_NATIVE_EXIT_"+str(proc.returncode)+"_SEE_ORIGINAL_STDERR")
    projected,actual=checked_results(requests,attempt)
    engine.write_atomic(done,{"schema":SCHEMA,"manifest":expected,"attempt":attempt_id,
                             "exit":exit_record,"results":actual})
    return projected,actual,True

def physical_cost(output):
    records=list((output/"groups").glob("group_*/attempt_*/launch.json"))
    return {"group_process_launch_intents":len(records),
            "group_candidate_slots_requested_including_retries":sum(load(p)["candidate_count"] for p in records)}
