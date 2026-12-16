# SSfindout Design Lab — Structural Execution Study09 (2026-12-17 KST)

## Question and boundaries
Can the Study08 free-lane/live-descendant gap be closed using only existing
persisted V293 state, without an extra runtime ledger/service, arbitrary PID
kill, timeout-based clearance, a new SimC gate, or blind retry? Product scope,
season accounting, optimizer, results, cache, UI and main development remain
unchanged. UDRP 0.1.0-alpha.4 and Project Source v1.4.1 consulted; newest
direct DPS-only policy (26 specs) overrides older historical counts.

Baseline pinned at da520edb992edf018120cebfa322166a281fbe75 (Study08).
Study08 runtime blobs verified by reused probe: v113
826ad067911882ad4c909631df15946c09c36e80; v293
09c2f40cec9aaf82d9f06decec8e05af2b062217; v106
ae3d9e05471927dfd7f04d9322cb450b6c0391bd; group
974cf53206c8faebc920123f383523867b2b70d2; Addon A
1894fd3676e0ad3dd896e91a254938fbb7ac61e9.
This is a pinned research baseline, not a claim that current Main HEAD is that
commit. Current Main CURRENT was read; it documents independent PERF47 work.

## Source audit (D2)
* v113 LocalJobs.assert_calculation_idle and is_active (4871–4894):
  existing children and V106_WORKER.lock; no child-tree proof. The original
  lane check excludes the requested session; normal same-session activity has
  its own is_active check. A dead worker with surviving descendants escapes both.
* v113 longrun_launch (5074–5182): lane admission, staging, QUEUED persisted
  before Popen; same-session launch can overwrite state after OS lock release.
* v106 worker_lock (927–955): Windows byte lock / Unix flock released by OS
  at process death. Lock existence is diagnostic only.
* v293 run_worker (482–623): writes RUNNING after admission; writes normal
  result state or BLOCKED_OR_PARTIAL on caught error. A forced termination cannot
  reliably write new state. A failure may be a timeout, not child-tree proof.
* joint_static_group.execute_or_replay (169–218): persists launch intent before
  subprocess.run, then exit receipt and verified complete receipt; exit receipt
  alone is not a general descendant-lifetime proof.
* Addon A _inspect (314–394), reconciliation (845–855): uncertain status held,
  never blindly retries that campaign, but HELD does not reserve unrelated
  sessions' lane.

The bounded prototype reads only existing V293 worker/config/progress/launch
evidence and existing core lane status. It checks both the same and other
sessions, keeps actual is_active unchanged, fails closed for uncertain state,
and explicitly permits a fresh fixture or a matched PAUSED_USER_CANCEL with
zero observed/attempted Native and no group launch evidence. It does NOT
automatically release all other states. It is intentionally not a product
solution for historical failures, ordinary completion, genuine partial Native,
all APIs, multi-controller TOCTOU, malformed storage, crash/power loss, or
manual crash-recovery clearance. A scan of session folders plus repeated JSON
reads is not a measured acceptable admission cost. No new runtime files.

## Research record
Seven focused web discovery queries, eight direct page operations including two
inaccessible win_safesubprocess paths; no external package installation or
copy. Prior Study06 D2 source audit from pinned win_safesubprocess 24be26f05f78e3869fdec986ad4b478e1a7573ec is reused (not re-executed).
- Microsoft CreateJobObject (D1):
  https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createjobobjecta
  existing name returns ERROR_ALREADY_EXISTS, object destruction follows
  handle close/process shutdown. This is not proof that name admission is
  coupled to process shutdown.
- Microsoft object life cycle (D1):
  https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/life-cycle-of-an-object
  temporary named object can lose its name at last handle closure even with
  a remaining pointer reference. Named Job Object alone therefore lacks a
  documented lane-ordering guarantee. Job-specific name lifetime not tested.
- https://github.com/mokusatsu/win_safesubprocess (D1 current README; D2
  historical Study06): suspended create, assign to unnamed job, resume;
  useful containment implementation, not a lane recovery authority. Directory
  and direct guessed __init__.py page inaccessible in web search. No install.
- https://github.com/dotnet/runtime/issues/107992 and
  https://github.com/dotnet/runtime/pull/128598 (D1 issue and merged PR):
  follow-up specifically reports Windows test did not reproduce original
  reported orphan bug; fix applies to Unix process tree traversal; not evidence
  that a Windows SSfindout lane release race is fixed. Changed-files view
  inspected (D2 limited to displayed file/commit structure, not full code).
  PID enumeration/recursive kill and containment must not be mistaken for
  admission ordering, and no new kill-by-PID is adopted.

Study04 synthetic six-task supervisor medians 8.041160418s fresh vs
1.630951176s shared; Study05 six-session synthetic prep and schedule medians
7.670655s fresh vs 2.876629s warm original memo. These are different,
nonadditive scope measurements; NOT real product/PERF42 PC speedup. Study06
and Study08 showed independent negative lifetime evidence. We should not
build a general supervisor recovery product merely to protect these synthetic gains.

## Reproduction
Research-only probe commit fc788c70d1c3a693575978cca78a4845bb92f7ac;
workflow commit d23013e723f38ceb80c520cd182d6debdc9b9d08;
https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/49935015372
Windows Server 2022 CPython 3.12 and 3.14. Existing web test requirements,
exact pinned baseline and Study08 fixture; no actual SimC or user data.

## Initial runs and correction
* First workflow run 49935015372: both jobs FAIL after clean fixture passed;
  crash fixture timed out before child.json. Original partial artifacts
  preserved in archive. No crash or failure-path observation in that run.
* Diagnostic-only commit a62c54e4ec2ebc0280bb072a4ecd3da4d5f11191, run
  49935413143: both jobs FAIL. Clean passed again; worker returned rc3
  with AssertionError, source admission 1/1 and surrogate calls 0. This
  confirms the test did not reach in-flight crash, not that the guard failed
  on a crash. The Study09 temp root was not canonicalized as Study08 did.
  Corrected the fixture root to .resolve() in b1e8534541b07569d2d937419a45c936b2e68d4d.
  Assertion origin was inferred from code, not from a traceback within the
  worker; success of corrected fixture would support, not prove, attribution.
  No product change, Native, or relaxation of checks.

## Corrected run and decision
Run 49935606063: 1 SUCCESS / 1 FAILURE. 3.12 job 153910159015,
artifact 17061378589 (693 bytes; CRC PASS; SHA256
350c43a5be9c4e03bb3de509d33e58b5af91df39bed4a7cd88618791b78bc0aa).
3.14 job 153910158526 stopped at the exact Study08 v113 source-blob
assertion on import; no study09.json and no surrogate run. Cause of mismatch
not determined, do not weaken hash checks or attribute to real product.
Earlier 3.14 clean fixtures did pass before the separate test readiness
failure. Do not infer corrected 3.14 success.

3.12 direct observations (D3 scoped actual existing code + test seam):
1. Fresh available, committed same-session held. After zero-Native ordinary
   CANCEL, PAUSED_USER_CANCEL, both admissions available.
2. Forced worker death during child/grandchild execution. Both known process
   handles signaled; original state RUNNING. Both same-session and other-session
   actual longrun_launch returned HTTP409 before Popen, again held with a fresh
   owner after a delay. Original seal unchanged, no V291_RESULT or complete
   receipt, campaign HELD. Two sampling iterations only: legacy lane first free
   and first all-dead both observed at 8.6049 ms; no original or candidate
   overlap observed in this specific run. This is NOT replication of the
   Study08 overlap, nor proof of absence.
3. In-flight cancel of surrogate returning exit19 -> BLOCKED_OR_PARTIAL.
   Both process handles signaled, both actual launch routes held. Original
   seal unchanged, no completion/result, campaign HELD. Shows availability
   tradeoff: even known dead descendants do not allow restart automatically.

Result: conservative existing-state admission can deny tested launch attempts
without new durable state. It does not solve verified release after process
death. Treat it as a negative/design feasibility probe, not a ready patch.
Pause persistent-worker adoption: no new recovery service/ledger, no Main
transfer, no repeated synthetic checks or Native, no clearance by time/PID.
Original worker-per-launch path remains Main's current choice; this result
does not certify it free of the previously demonstrated lifetime gap.
Revisit only if actual comparable PC phase evidence demonstrates material
avoidable spawn/prep costs warranting a verified ownership recovery contract.
Main owns product decisions and actual PC trace, including PERF42. Next
independent research should target measured structural source-preparation /
pipeline costs (actual selected v436/geometry scope not yet measured by
Study05) and avoid duplicating Main's PERF updates. No claim this candidate
improved execution time; scanning cost is unmeasured. 
