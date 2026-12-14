#!/usr/bin/env python3
"""One-shot developer diagnostic: real Python worker startup, never SimC."""
from __future__ import annotations
import json
import os
import pathlib
import platform
import re
import statistics
import subprocess
import sys
import time

ROOT=pathlib.Path(__file__).resolve().parents[1]
RUNNER=ROOT/"runner"
WORKER=RUNNER/"v293_local_longrun_session.py"
CHILD=r"""
import json, sys, time
sys.path.insert(0,sys.argv[1])
start=time.perf_counter()
import v293_local_longrun_session as worker
end=time.perf_counter()
already_v216="v216_environment_build_coordinator" in sys.modules
already_v292="v292_portable_native_case_cache" in sys.modules
import v216_environment_build_coordinator
source_end=time.perf_counter()
import v292_portable_native_case_cache
portable_end=time.perf_counter()
# Real session code contract, on the first call in this fresh interpreter.
contract=worker.sessions.profile_stage
before=contract._code_contract.cache_info()
a=time.perf_counter()
first=contract._code_contract()
b=time.perf_counter()
second=contract._code_contract()
c=time.perf_counter()
assert first==second
after=contract._code_contract.cache_info()
print(json.dumps(dict(worker_import_s=end-start,
    v216_already_loaded=already_v216,v216_additional_import_s=source_end-end,
    v292_already_loaded=already_v292,v292_additional_import_s=portable_end-source_end,
    first_contract_s=b-a,cached_contract_s=c-b,
    contract_preexisting=before.currsize,contract_misses=after.misses-before.misses,
    contract_hits=after.hits-before.hits,contract_modules=first["module_count"],
    contract_sha256=first["sha256"])))
"""

def run(args):
    start=time.perf_counter()
    process=subprocess.run([sys.executable,*args],cwd=ROOT,
        capture_output=True,text=True,encoding="utf8",errors="replace",
        env={**os.environ,"PYTHONIOENCODING":"utf-8"},timeout=60)
    elapsed=time.perf_counter()-start
    if process.returncode:
        raise RuntimeError("PYTHON_STARTUP_PROBE_FAILED: "+str(process.returncode)
                           +" "+process.stderr[-2000:])
    return elapsed,process.stdout,process.stderr

def main():
    # First checkout's CLI launch may create bytecode. Keep it separate.
    first_help,stdout,_=run([str(WORKER),"--help"])
    if "--max-native-calls" not in stdout:
        raise RuntimeError("NOT_REAL_WORKER_CLI")
    records=[]
    for _ in range(3):
        baseline,_,_=run(["-c","pass"])
        help_time,_,_=run([str(WORKER),"--help"])
        wall,stdout,_=run(["-c",CHILD,str(RUNNER)])
        rec=json.loads(stdout.strip().splitlines()[-1])
        records.append(dict(rec,python_baseline_s=baseline,
                            worker_help_s=help_time,child_with_contract_wall_s=wall))
    if len({r["contract_sha256"] for r in records})!=1:
        raise RuntimeError("CODE_IDENTITY_CHANGED_DURING_PROBE")
    # Separate instrumented process: importtime is not a normal wall comparator.
    _,_,stderr=run(["-X","importtime",str(WORKER),"--help"])
    rows=[]
    for line in stderr.splitlines():
        m=re.match(r"import time:\s+(\d+)\s*\|\s*(\d+)\s*\|\s*(.*)",line)
        if m:
            rows.append(dict(module=m[3].strip(),self_us=int(m[1]),cumulative_us=int(m[2])))
    if not rows:
        raise RuntimeError("IMPORTTIME_OUTPUT_MISSING")
    numeric=("python_baseline_s","worker_help_s","worker_import_s",
        "v216_additional_import_s","v292_additional_import_s","first_contract_s",
        "cached_contract_s","child_with_contract_wall_s")
    receipt=dict(status="OFFLINE_DIAGNOSTIC_COMPLETE",platform=platform.system(),
        python=platform.python_version(),first_help_s=first_help,samples=records,
        medians={k:statistics.median(r[k] for r in records) for k in numeric},
        importtime_top_self=sorted(rows,key=lambda r:r["self_us"],reverse=True)[:12],
        importtime_top_cumulative=sorted(rows,key=lambda r:r["cumulative_us"],reverse=True)[:8],
        native_attempts=0,environment_builds=0,real_session_prepare=False)
    print("WORKER_STARTUP_DIAGNOSTIC "+json.dumps(receipt,sort_keys=True))

if __name__=="__main__":
    main()
