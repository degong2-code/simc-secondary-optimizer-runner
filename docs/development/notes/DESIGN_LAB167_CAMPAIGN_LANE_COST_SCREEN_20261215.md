# DESIGN LAB167 — campaign admission and polling cost screen
2026-12-15 KST · research only · HOLD runtime changes.

## Coordination and scope
Re-read actual product HEAD ca2644f6b230c53a2f2f12be11cc08551e20fc91; new CURRENT handoff is documentation only, runtime remains PERF26 (54880b78). Main explicitly owns v208→v098→v436/v096→v293 common preparation reuse. Avoid duplicate implementation; independently screen the distinct campaign lifecycle overhead before asking for additional user measurements. Research base HEAD 9577e9c67de9b82e6aa222d03025b3c842a6affd is historical, not a candidate product runtime.

## Actual code findings
- addons/ssfindout_addon_a_execution.py blob 2ecdd525dad4b5885df36ee718c5d363d859b26e: advance 585–650, _launch 555–582. Active reconciliation does not call lane admission on each poll; preparation and launch do. Existing lane_checked avoids duplicate admission inside a single advance. The core independently checks its own launch under lock.
- runner/v113_local_web_api.py blob c6d7974f76f38c2583ebfeaf084498d67539653f, lines 4761–4784, 4964–4970: scan saved session directories and existing child keys, check actual OS worker lock even after HTTP restart. Completed session lock files remain. Cost is O(saved session count) at a work boundary, not a per-candidate Native or per-active-poll full scan. Do not infer inactivity from persisted COMPLETE or delete lock files.
- runner/v106_user_session_controller.py worker_lock lines 897 onward: genuine Windows byte lock or Unix flock. Independent ownership necessary.
- runner/v293_local_longrun_session.py blob cbe57b2e1cc60e49f8213f12c7b0eee1b4643f0f, read_status 518–565: config, progress, worker state reads; existence-only result check. A _inspect 299–336 projects active status without reparsing result. Terminal context is read under core lock. No evidence of repeated full JSON2 parsing on ACTIVE.
- addons/ssfindout_addon_a.js 525–585 (blob 35f8cc8686ba2974f53634fa56075c08f941905e), addon_b.js 348–379 (blob ecee2a237e42a0a6659a3461aa5ea6bd2095796f): fixed 1500ms wait after ACTIVE/LAUNCHING, refresh on actual state transition; completion-detection residual up to one scheduled interval if foreground/no throttling, excluding HTTP/processing. Cancellation waits for driver (including sleeping interval), no concurrent mutation. Do not reduce interval blindly, introduce background scheduler or invent throughput savings. Ordinary app.js 9942–10059 already guards active/terminal result reads and passive cadence.

## New isolated measurement (not Windows or user PC)
Transcribed exact lane and lock function bodies from current product into a minimal standalone harness (HTTPException and SessionBlocked shims, real filesystem and Linux flock). Compare unchanged path with research-only os.scandir membership enumeration; identical lock owner and no caching. Synthetic ordinary directories all have one-byte unlocked retained lock, 9 alternating measurements each arm, medians milliseconds:
| saved sessions | baseline | scandir |
|---:|---:|---:|
|1|0.038918|0.039569|
|10|0.322580|0.335840|
|100|4.498155|4.243787|
|500|32.634514|33.803103|
|1000|49.249132|56.313266|
Real Linux lock held on another session rejected both paths (409), own exclusion allowed, missing lock file not created, non-session and symlink excluded in this fixture. Three recorded grouped checks. This is not a full imported product/API test, no Windows junction/reparse, concurrency, real user storage or wall time measured. No stable material gain; 1000 history one baseline scan ~49ms in this specific environment, not universal upper bound. Three nominal scans per normal prepared/launched combination (A admission prepare, A admission launch, core launch) would be ~148ms at that same fixed synthetic size, not whole-wall measurement. No lock/admission removal, no cache/index or scandir port; HOLD. Poll wait is separate from measured preparation; only consider cancellable sleep or completion notification if actual UX/wall evidence warrants; preserve one in-flight mutation, explicit consent, pause and restart safety.

## Reproduction and next
Private Library /SSfindout/SSfindout_Lab167_LANE_COST_RESEARCH.zip, libfile_af9bdd621adc8191a877f556286c4098, 3631 bytes, SHA256 ce50fc9c72f8d16030f978f0ab5067fa07b57febb68e6e109828f11648382eee. lane_probe.py SHA256 898caf1c358adda08e8867a469bd23d834832d2c1421bd7ef90002e2cd2c299c; lane_receipt.json SHA256 01fec0f7734f36f5778bd1d4c5b34d2b8db52c9b80b07a5287671b447cd6598c. No private raw uploaded. No production change, Native0, new Actions0.
Next: use existing A/B timing receipts, if accessible, to attribute actual transition residual, preparation, worker admission and terminal result projection separately; avoid repeating prior source reuse implementation or Native. If no material independent overhead, STOP and independently review main's next preparation change for semantic/identity parity, or select actual user UX defect. No new scheduler, default change or new gate.
