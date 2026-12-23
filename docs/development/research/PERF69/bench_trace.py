"""Opt-in trace overhead; existing authenticated synthetic projection/F fixtures."""
import json, statistics, time, sys
from contextlib import nullcontext
from tests.test_perf69_deep_prepare_trace import Connected
from tests.test_joint_flask_cohort import JointFlaskCohort
from ssfindout_deep_prepare_trace import capture
from unittest.mock import patch
Connected.setUpClass()
f=JointFlaskCohort();f.setUp()
try:
 c=Connected();baseline=c.read(c.anchor);fexpected,_=f.run_cohort(0)
 # warm source imports and code-anchor locations once, separate from trials.
 with capture() as warm:
  assert c.read(c.anchor)==baseline
  assert f.run_cohort(0)[0]==fexpected
 trials=[]
 for mode in "ABBAAB":
  start=time.perf_counter()
  with (capture() if mode=="B" else nullcontext()) as obs:
   for _ in range(3):
    assert c.read(c.anchor)==baseline
    assert f.run_cohort(0)[0]==fexpected
  elapsed=time.perf_counter()-start
  assert c.inventory()==c.before
  row={"mode":mode,"seconds":elapsed}
  if obs:
   report=obs.report()
   assert report["status"]=="OBSERVED",report
   row.update(setup_seconds=report["monitor_setup_seconds"],rows=len(report["rows"]),
              serialized_bytes=len(json.dumps(report,separators=(",",":")).encode()),
              missing_targets=report["missing_targets"])
  trials.append(row)
 print(json.dumps({"python":sys.version.split()[0],"native_calls":0,"equal":True,"trials":trials,
      "medians":{m:statistics.median(x["seconds"] for x in trials if x["mode"]==m) for m in "AB"}},indent=2))
finally:
 f.doCleanups();Connected.tearDownClass()
