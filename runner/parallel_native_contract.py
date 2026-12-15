"""Opt-in result-validated parallel contract. Historical lab178 bytes stay intact.
The wire format and numeric validator are unchanged; the session seal identifies
this executor and its exact reused validator. No revision allowlist for new runs.
Unsupported Native behavior stops the whole wave before any result is committed.
"""
from __future__ import annotations
import pathlib
import re
import subprocess
import sys
import time
import lab178_parallel_group as v1
import lab131_profileset_group as legacy

SCHEMA=v1.SCHEMA  # unchanged batch/receipt wire format and case keys
CONTRACT="native_result_validated_v2"
need=v1.need
sha=v1.sha
load=v1.load
engine=v1.engine
atomic_bytes=v1.atomic_bytes
checked_workers=v1.checked_workers
available_cpu_count=v1.available_cpu_count
make_batch=v1.make_batch
checked_results=v1.checked_results


def checked_revision(revision):
    need(type(revision) is str and re.fullmatch(r"[a-fA-F0-9]{40}",revision) is not None,
         "PARALLEL_FULL_SIMC_REVISION_REQUIRED")
    return revision


def select(revision,workers,saved=None):
    """Return the exact executor and seal; never silently upgrade an old session."""
    checked_revision(revision)
    checked_workers(workers)
    if saved is not None:
        need(type(saved) is dict,"PARALLEL_SESSION_CONTRACT")
    old=saved is not None and "contract" not in saved
    adapter=v1 if old else sys.modules[__name__]
    if old:
        need(revision==v1.SUPPORTED_REVISION,"LAB178_UNVERIFIED_SIMC_REVISION")
    mode={"schema":SCHEMA,"workers":workers,"child_threads":1,
          "source_sha256":sha(pathlib.Path(adapter.__file__).read_bytes()),
          "requested_iterations_preserved":True,"counted_samples_preserved":True}
    if not old:
        mode.update(contract=CONTRACT,validator_source_sha256=sha(pathlib.Path(v1.__file__).read_bytes()))
    if saved is not None:
        need(saved==mode,"PARALLEL_SESSION_CONTRACT_DRIFT")
    return adapter,mode


def manifest(plans,requests,workers):
    checked_workers(workers)
    need(len(requests) in (8,16,24) and len(plans)==len(requests) and
         all(r["iterations"] in (56,320) for r in requests),"LAB178_CUBIC_WAVE_SCOPE")
    revision=checked_revision(requests[0]["native_revision"])
    need(all(r["native_revision"]==revision for r in requests),"PARALLEL_WAVE_REVISION_DRIFT")
    return dict(legacy.manifest(plans,requests),schema=SCHEMA,workers=workers,
        child_threads=1,legacy_source_sha256=sha(pathlib.Path(legacy.__file__).read_bytes()))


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
