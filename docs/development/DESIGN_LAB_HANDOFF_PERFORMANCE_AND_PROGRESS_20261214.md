# SSfindout Design Lab — 실행 효율·진행 상태·입력 UX 인계
2026-12-14 KST · 주 제품 개발 → 디자인랩, 참고 및 디자인 연구용. 공식 승격/배포/Project UI 적용 지시가 아니다.

## 1. 기준
Repository: degong2-code/simc-secondary-optimizer-runner
Isolated branch: probe/chat-cache-v035-20261024
Code/test checkpoint: 4bdfd6a821b266489d7dafc2b04ee027edc4a80b
Read CURRENT_PRODUCT_DEVELOPMENT_STATE.md first, then actual production JS/Python and approved policies:
- docs/development/POLICY_COMPACT_ACTION_FIRST_UI_20261201.md
- docs/development/POLICY_UI_INFORMATION_AND_ACTION_CONSISTENCY_20261203.md
- docs/development/UI_DESIGN_VERSION_REGISTRY.md
Do not assume the latest Design Lab mockup or latest delivered package already includes the changes below. Last byte-verified delivered product is P5_SHARED_CRAFT REVIEW (20261213); new package not built. Keep existing Lab versions/rollback; no main/immutable changes or development ownership takeover.

## 2. Actual PC evidence (historical baseline, not new benchmark)
2295 original plan rows: 720 excluded, 1575 initially pending. 11 complete ×64=704 DPS Native observations. Observed 13m18s window: SimC elapsed193.7s, within-calculation other88.3s, between combos516s. Result-to-result median78s (ZIP mtime estimate, not function-level timing). 11/1575=0.70%, same two trinkets, not global sample. Actual observed DPS leader235095.2, SEM405.31; near alternatives conditional nominal95 only. B varies3151/3145, O32, final T3183/3177. Do not hard-code these in live UI. No private ZIP/screenshot or local paths published. No measured speedup yet.

## 3. Implemented code (not delivered yet)
- 3f6ae6f: reduced duplicate parent worker preflight for new Addon A, retains launch/child verification; phase timings V_ADDON_A_PHASE_TIMINGS.jsonl, no repeated writes on poll.
- 493920f: request-local exact selected install lookup reuse; independent profile replay unchanged.
- 2d8b421: active A driver status-only render, actual native_progress from existing advance response (completed_cases/native_attempts/native_budget/worker_running), no additional GET. Only overlay if active ordinal/session match. Full input draw on real edit or start/end. Coverage excludes known excluded/unresolved; actual pending may change.
- 8d8d8e1: shared craft slot automatic compatible representative ID, selected-effect coverage then total coverage, smallest exact ID as tie-break, not DPS recommendation. User can change; source drift retained, no silent replacement. Level and stat pair still user input.
- 23bb578: recent cache locator shortlist path resolution; no visual controls needed.
- Warm start 49c62db/e5e9cfc: research-only v291 opt-in, 1–5 feasible B vectors at early scout positions; old v290 unchanged. Final 49126629629 SUCCESS (782 tests executed), contract SUCCESS. 2443bcd + 4bdfd6a: read-only research extraction from up to eight prior COMPLETE A rows of same campaign, exact geometry/binary/season source; max five distinct confirmed vectors, no DPS transfer, no A default wiring. CI as observed 49127001384 in_progress; 49127001372 SUCCESS. No new Native/WCL or actual speedup claim.

## 4. Design tasks to investigate
1. One coherent compact execution surface: user action, current phase (plan/source preparation/worker start/actual measurement/confirmation/pause/held/complete), elapsed, current combo ordinal, completed/eligible count, actual current measured cases and Native attempts/cap. Distinguish plan count, excluded, unresolved, pending, and observed coverage. Native cap != expected calls. If live fields missing, display unknown/last verified, no fake percent or invented ETA. Do not infer a stall from one unchanged poll. Use existing status route, not new polling.
2. Partial results accessible without interrupting: current observed best + actual completed coverage, near alternative and SEM/95% distinctions, preserve history and pause/resume. Future adaptive scheduling may revisit prior combos; do not treat chronological ordinal as progress or claim global optimum. Distinguish measured/limited/refined/held/not yet measured; future statuses are proposed, not implemented.
3. Show representative craft selection compactly; slot-first, exact ID may be collapsed advanced detail with visible name/override. Keep four fields compact and aligned; source drift actionable. Avoid duplicate selectors or auto changing explicit choices.
4. Verified consumable defaults (pending production): automatic/source pending/explicit off separated; only known appropriate highest-quality options. Never auto apply different effect just for default. Time variance new default20 and actual restored value, not forced overwrite. Omnium reviewed choices immediate apply (pending), valid partial choices and clear; preserve exact module intent/ownership. T preview reference vs actual candidate-dependent T/manual authoritative T.
5. Consent must remain explicit for real workload. Display actual planned/eligible and Native upper limit compactly, distinguish from likely runtime. Future adaptive total budget or exploration policy not yet approved/default. No extra dialogs unless needed.
6. UI performance: preserve input DOM during active polling, only status rail changes; no repeated catalog/source queries, hover network, per-poll storage. Avoid reintroducing full rerender or lock scans. Test real wide/narrow Chrome and actual keyboard/touch, no extra Native purely for design.
7. User aesthetic: unified widths/heights, minimize borders/lines/empty space, concise Korean labels, restrained accent, clear action hierarchy. Develop existing design and independently different concept only as design proposals; do not replace production or existing Lab rollback artifacts without separate user approval.

## 5. Evidence and responsibility
Main product chat owns implementation and ordinary SimC testing. Design Lab researches UI/UX and reports proposed diffs, interactions, visual versions, actual browser checks. No new solver, effects reimplementation, change to B/T/G/J/F/L/O/E, source identity, 95% contract, cache/resume, or separate full rebuild. No automatic official promotion. If design needs new state, document exact data owner and availability; do not fabricate. Keep actual implementation / synthetic test / actual PC observation / proposed separated.
