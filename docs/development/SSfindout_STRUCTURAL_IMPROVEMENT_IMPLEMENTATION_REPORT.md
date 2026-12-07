# SSfindout — 구조 개선 구현 보고서 (UX-01~35)

2026-12-07 KST · V1077 (latest production 6e03e5c74902523067f934bb28138cf9e83c8ab6) · V1076 7409bbabba4881e4d726c120ff4d11e8a05b93f9 · V1075 생산 커밋 66229dc493ba540a31e74d281ed20ee802b3c3ce · 회귀 연결 0e2e645490a15639694013980a966c8936a0eab2.
사용자 승인 Current-Request-Driven Architecture 지시의 진행 원장이다. [CURRENT](../CURRENT_PRODUCT_DEVELOPMENT_STATE.md)는 전체 작업 순서 정본. 아래는 범위별 상태와 근거이며, 35개 신규 개발 Gate나 완료율이 아니다. 이전 Lab49/V1071/V1072 조사 자료는 재사용하며 UI 외관은 미적용. 최신 사용자 직접 결정과 기존 승인 정책 우선.

## V1077 / UX-33–34 — local exact-context Native prefix reuse

V1077 [446faefe](https://github.com/degong2-code/simc-secondary-optimizer-runner/commit/446faefe8724fe51bf72f8bfaaa8d7c77a744105) + [6e03e5c7](https://github.com/degong2-code/simc-secondary-optimizer-runner/commit/6e03e5c74902523067f934bb28138cf9e83c8ab6): normal v293 new product session may reuse a committed prefix from the same workspace through v291/v292. Current context/binary/bounds already authenticated. Reuse existing _same_context and _verify_case: exact policy, budget, profile/scenario, binary/revision, iterations, F/O/E, original/rebased input and JSON2/receipt/seed; only existing v292 permitted attestation wrapper differences, same source catalog SHA. Verify candidate sequence; atomically copy unmodified JSON2 and new destination input/receipt into fresh output. No historical mutation, no new DB, no changed same-session seal; explicit cache-only and experimental paths unchanged. Opportunistic newest 48 metadata candidates, one matching origin, stream cases, existing 160 MB archive expansion budget reused for copied prefix; stop at cancellation/time bound, optional miss or invalid origin falls back to current ordinary calculation. Not a universal effective case cache; different cap/catalog/other effective or conservative context identities not reused. v291 local import counts imported original attempts as existing v292 convention, not fresh Native; actual new execution and cache count separate. Test: real v065/v064/v091/v291/v292 validators with mocked SimC process, differing admitted provenance, 4 original cases→4 reuse+1 new; identical original JSON2 SHA and seeds; same session wrong seal still blocked. Two additional tests: original unchanged and continuation, corrupted optional origin fallback and different context/cancel no import. Initial CI3/3 SUCCESS 47734306785/47734306824/47734306950. Final CI2/2 SUCCESS 47734522100/47734522152; focused job146351333326 751 tests, 748 PASS/0 FAIL/3 SKIP incl all three new tests. No actual Native/PC elapsed or disk benefit measured. v292 blob2fe12aa28eea5af7afe2c0827e550c88926786d0, v291 blobbbd4ee26ecdbec5edd2960a7d380f8eb6b52d90a, v293 blob09c98fdc66b129ac518697f415829853ad723c61. UX-33 PART; UX-34 mitigates new-run redundant DPS only, old code-change resume compatibility remains unresolved. No API/DOM/schema change, not delivered.

V1076 final Actions 9/9 SUCCESS; prior pending v212 47733109931 confirmed.

## V1076 / UX-35 — manual T independence

V1076 [7409bbab](https://github.com/degong2-code/simc-secondary-optimizer-runner/commit/7409bbabba4881e4d726c120ff4d11e8a05b93f9): actual v208 hydration requested changed before/after G even when user final T fixed; v432 treated those missing G-only variants as mandatory. v062/v090 already allow unknown ordinary G in typed manual path. v208 now omits automatic G-only probes for installed selected manual requests; exact selected-special L, measured oil and actual profile still required. v432 uses optional cached delta diagnostics (null if incomplete, never zero), requires L in separate lookup even if an optional lookup missed, uses B=T−O, checks J/F/L/E minima; auto path still needs complete delta. Fully observed successful prior manual budget proof unchanged (not a promise of old full session identity compatibility). No changed public API or UI. v432 blob 97e48958b41e052d7e4b982de375c9776d9ab01e, v208 blob 0e79d185cbac364aafc7820a272a4c85f9b207c9. Existing v414 workflow run47733110019 job146346814938 18 PASS including three new tests. v208 Ubuntu job146346815027 444 PASS including auto/ manual cases, focused47733109952 745 PASS/3 SKIP. Mocked Native process only: changed special 2→1 static calls, crafted-only 2→0; exact L repeat0, missing L and infeasible T blocked, auto remains2 when both missing. Actual Native new0; no PC elapsed/memory measurement. Full CI snapshot 47733110279:success, 47733109946:success, 47733110013:success, 47733109952:success, 47733109931:in_progress, 47733110019:success, 47733109969:success, 47733109962:success, 47733110003:success. No new distribution.

UX-33/34 actual boundary findings: v106 session_key hashes entire static cache and profile_stage; v218 _code_contract includes v113 and transitive module_dependency_fingerprint. v435 recomputes exact full selected identity in v096 replay. v291 uses per-session case dirs and v065.execute_one only reads local result.json/native_receipt.json/input.simc; it does not automatically reuse another session's same case. v064 stable_case_key uses typed scenario digest, relevant reference/profile, calibrated offset, binary/revision/target/iterations/threads; not direct full v046 file SHA. v093 context retains admitted environment provenance. Existing v292 _same_context requires same semantic context and catalog SHA, permits only attestation wrapper differences, imports explicit verified archive; not automatic cross-session cache. Therefore new provenance identity may cause unnecessary re-execution even when actual evaluation input is identical. Exact cross-session execution-cost fixture and safe reuse implementation remain pending. Do not simply remove full hashes, change old sealed keys, silently equate seeds, or infer all cases are reusable. V1076 preserves original complete-cache G-budget proof, but old full session identity compatibility across code changes is a separate unresolved issue (UX-34).

## 실제 구현 및 확인

- **V1074 / UX-31·32:** [2b063862](https://github.com/degong2-code/simc-secondary-optimizer-runner/commit/2b063862c7d6266011399c100b08c9ba158856a0), v113 `_resolve_unqualified_installed_layout()`. 명시 F/O 요청은 기존 build/level/track/F/O locator 외에 명시적 J socket count/special gem/spec mismatch를 full v216 source/catalog/stage 조회 전에 제외. 파싱 불가/비객체인 무지정 과거 locator는 명시 요청의 탐색을 중단시키지 않는다. 이 자료는 identity를 입증하지 못하므로 사용하지 않음. 정확히 SHA 지정한 기존 세션/설치는 기존 엄격 검증 유지. 후보 locator는 음의 필터일 뿐; 채택하려는 후보에는 original v216/v212/v217/v113 검증과 최종 J 일치, 동일 요청 경쟁 후보의 실제 runtime proof 비교 유지. legacy J 또는 불확실한 metadata는 원래 검증 경로. 일반 무지정 default resolve의 보수적 ambiguity 정책 변경 없음. 일치한 후보의 필수 proof 부족은 NO_READY/기존 준비 fallback; 서로 다른 검증 runtime input 충돌은 기존 차단. 현재 요청과 일치하는 검증 자료가 없으면 기존 preparation 경로. 과거 자료 수정/삭제 없음.
- **V1075 / UX-06·07·31:** [66229dc4](https://github.com/degong2-code/simc-secondary-optimizer-runner/commit/66229dc493ba540a31e74d281ed20ee802b3c3ce), v106 `preview_selected_fresh_session_identity()`. V1070 v432는 v101 자동 catalyst 원본 특수 ID→클래스 tier ID + exact redirected_base_stats를 허용했지만 v106은 계속 literal item_id equality만 검사했다. 실제 호출 v098 completed selected preview→v106 future key→store→v096 original replay. 기존 v432 matcher를 재사용하고 proven four_tier_slots/catalyst_special_tier_slots의 최종 tier row에만 redirect 허용. 일반 special 및 crafted 실제 부위/group/ID 유지, 중복 slot 거부. 잘못된 origin, 누락 catalyst mark 거부. 전체 profile/typed scenario/cache/binary/installed identity 및 v096 독립 원본 replay 유지. 기존 정상 입력의 key schema/formula 변경 없음. PC에서 V1069의 정확한 원인으로 실증하지는 않음; 코드상 추가 downstream 차단을 해결.
- 실제 생산 소스 바이트: V1074 v113 Git blob ff82647ff12edc58d59495adda639e0dcc4ed7b8, SHA256 ba244241acc6eda6ce1ee44306990b39d2f7cfb913bdb56007c0253764d74b01, 393119 bytes. V1075 v106 blob 5c066f02a53dab30fa88d51d12493c57e0b0cfc0, SHA256 7f95af6762c47b9ea09c5884f115b8cb7fd1d1e2deb82131d4b38ac50bd9561b, 60014 bytes. 기존 검증 원본에 실제 Git diff 적용 후 blob 일치 확인. UI/CSS/HTML/public API/result schema 변경 없음.

## 새 시험과 실행 비용

| 증거 | 관측 결과 |
|---|---|
| V1073 수정 후 CI a955b7cd | 47730565690/47730565676/47730565710/47730565768 SUCCESS 4/4. 이전 API mock 실패는 역사에 보존. |
| V1074 CI 2b063862 | 15/15 workflows SUCCESS. API 47731170746 jobs 146340636931/146340637142 각각 748 tests, 747 PASS/0 FAIL/1 SKIP. 신설 `test_v1074_explicit_layout_ignores_unrelated_history_before_authentication` 포함. Synthetic locator/auth boundary fixture: 같은 F/O 다른 J2, 다른 F1, 다른 level1, unreadable1, non-object1 제외; 현재 일치 SHA의 finder만 2회, snapshot1, equivalence compare0. 실제 같은 요청 경쟁2는 비교2 및 DIFFERENT_VERIFIED_RUNTIME_INPUTS. 필수 snapshot 없음은 차단/준비, legacy J는 기존 경로. 과거 알고리즘의 unreadable locator 조기 중단 및 J full validation 가능성을 코드로 확인; 전체 전후 wall-time 실측 아님. |
| V1075 CI 66229dc4 | 8/8 workflows SUCCESS (47731483591/83588/83606/83672/83613/83562/83668/83571). Focused 744 PASS/0 FAIL/3 SKIP, v098 529 PASS. |
| V1075 신규 직접 회귀 연결 | 기존 focused workflow에 대상 시험 1개만 추가, 별도 workflow/Gate 없음. 0e2e6454: 47731759529 SUCCESS, [47731759627](https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/47731759627) job146342518214 SUCCESS. 실제 log: `test_v1075_catalyst_origin_is_bound_at_selected_session_boundary ... ok`; Ran 748, 745 PASS/0 FAIL/3 SKIP. 이전 typed/Native proof는 fixture, 실제 v106 key/store + v432 matcher 실행. auto redirect/explicit redirect/stable repeat 성공; wrong origin/mark 누락 차단. |
| Native / network / I/O | 새 실제 Native 실행을 요청하지 않음(기존 opt-in Native 별도, offline 시험). 생산 변경은 cache lookup 및 key guard, 새 API/DB2/Native/캐시/설치 쓰기 없음. V1074 관련 없는 full stage 검증을 피함; V1075 잘못된 세션 차단 제거. 실제 PC 실행시간·메모리·DPS cache hit 향상 미측정. 전체 실행 성능 개선율 주장 금지. |

역사 증거: v567/v570 zero-source, v534 manual T3200/E30, v344 real browser recovery, v440 actual 95, V983 user result, V1069 PC block, V1070 v432 redirect, V1071 same-season routing, V1072 linked gem shared baseline, V1073 snapshot reuse. 관련 범위에서만 재사용. V1070 최신 실제 전달, V1071~1077 미전달. 현재 PC full E2E 미확인.

## UX-01~35 단일 추적표

상태: KEEP=기존 계약 계승(전체 재검증 아님), PART=일부 구현/후속, FIX=이번 실제 변경 범위, DESIGN=기능 계약 확보/표현 후속, CHECK=추가 실제 호출/동작 증거 필요, DECIDE=별도 결정 필요. 항목별 완료율을 계산하지 않는다.

| ID | 상태 | 근거 / 남은 행동 |
|---|---|---|
| UX-01 편집·실행·열람 분리 | PART | restore/markSession 결합 확인. 구조를 먼저 분리 가능; A 실행/B 열람, 초안 복원 및 stale guards 실제 시험 필요. 외관 Lab50. |
| UX-02 환경 관리 책임 분리 | PART | V1070/1071 common/selected prep와 optimizer 유지. A SimC/B 공통/C 선택 준비 상태 분리 지속. 환경 cancel/resume 미지원. |
| UX-03 예산 귀속 | PART | B/T/L/E/O 계약 존재, edit/installed/prepared/session/history 표기 분리 필요. |
| UX-04 진행률 의미 | DESIGN | completed/planned는 평가 수/상한. 실제 invocation/누적/정적/캐시/iterations 계약 유지; ETA 미추정. |
| UX-05 95% 판정 | PART | confirmed_selected_pair_95 사용 가능. 3상태 projection과 독립 seed, B/T 및 pair/전체/대안 분리 시험 필요. |
| UX-06 선택·검증·적용 구별 | FIX/PART | V1075 선택 원본 ID와 최종 tier ID의 정확 관계 보호; 선택/READY/실제 profile 전체 상태 분리는 후속. |
| UX-07 공유 장착 제약 | FIX/KEEP | V1075 final tier/catalyst + crafted group/slot 보존. 기존 combinedEmbellishmentStatus/selectedPhysicalSlotConflict와 서버 검증 계승. |
| UX-08 장신구 교체 | CHECK/DESIGN | 현재 선택/교체 target/search 상태 계약 확인; visual 후속. |
| UX-09 전문화 변경 입력 보호 | CHECK | 목표/수동T/전투/버프 유지와 호환 입력만 갱신하는 실제 behavior 검증. |
| UX-10 상황별 주요 실행 행동 | PART | V1071 same-season prep stays optimizer. 새 계산/열람/명시 restore/resume/cache-only 분리 필요. |
| UX-11 실행과 결과 유효성 | PART | 기존 result_ready/worker 재개 실패 사례. invocation 및 과거 result 귀속 별도 필요. |
| UX-12 근접 대안 이동량 | DESIGN | rating_moved_fraction_B 및 O 포함 최종 T 구별; 실제 표시 계약 유지/확인. |
| UX-13 장비 정보 의미 | PART | 원본 선택지/정적 수치/적격성/표시 자료 구별. 실제 현재 선택 option 적용 조사. |
| UX-14 일반·고급 입력 | DESIGN | 기존 실제 입력 소유권/정확 ID 예외 보호, visual Lab50. |
| UX-15 오류 위치 연결 | PART | describeUserBlocker/고정 안전 코드 활용; raw source, 단계/slot, recovery qualification 확인. |
| UX-16 과거 선택과 현재 자격 | FIX/PART | V1074 명시 현재 F/J/O 탐색 독립화; 기록 restore→새 실행과 재개 분리 남음. |
| UX-17 최초 실행 및 재접속 | PART | 기존 zero-source/real resume 범위 계승. last ID≠active 및 재연결 상태 검증 필요. |
| UX-18 자동·수동 가역성 | PART | manual T authoritative v222/actual v534 계승. edit toggle와 자동 G 의존은 별도. |
| UX-19 비동기 귀속 | KEEP/CHECK | 기존 epoch/scope/stale guard 보호; 실행/열람 분리 및 workspace/start 응답 유실 시험 필요. |
| UX-20 알림 생명주기 | CHECK | 작업별 알림/오류 소유권, busy read-only 차단 실제 조사. |
| UX-21 기록 조회 범위 | PART/DECIDE | 현 API 최대48. 경량 pagination/projection 검토; 즐겨찾기 저장/삭제 등 별도 결정. |
| UX-22 표시 자료/계산 환경 | KEEP/PART | 검증 등록과 locale/icon/effect description 구별, optional gap 기본 차단 금지. |
| UX-23 프로필 가져오기 | KEEP | 캐릭터/특성 중심, 현재 착용 장비 예산 복사 금지. 실제 동작 회귀 필요한 경우만. |
| UX-24 자동 추천/직접 지정 | KEEP/CHECK | tryApplyDefaultOil/applyOptionalAutoDefaults/oilUseIntent 보호; 명시 off/재선택 behavior 확인. |
| UX-25 실행 동의/적용 조건 | KEEP | 기존 최초/환경/최종 실행/재개 동의 및 소모품 조건 보호. |
| UX-26 캐시검증/열람/계산 | PART | 기존 별도 API 계승, 실제 UI action/비용 구별 필요. |
| UX-27 연결 장애/실행 상태 | PART | 요청 유실은 실행 실패 아님; status 확인 후 중복 변경 방지 및 복구 검증. |
| UX-28 검색/실제 선택 | CHECK | 검색/hidden select/actual value, trinket 교체·비동기 결과 확인. |
| UX-29 접근성/키보드 | KEEP/CHECK | 기존 동작 보호, Lab50 integration에서 focus/keyboard 실제 회귀. |
| UX-30 작업별 잠금/효율 | PART | V1073 snapshot read/parse2→1, V1074 unrelated source validation 제거. safe read/DOM/polling 후속. |
| UX-31 현재 요청 중심 독립 실행 | FIX/PART | V1074 explicit scope + V1075 exact user-origin projection. build pin/automatic prepare와 새 계산 vs resume 추가 경계 조사. |
| UX-32 과거 환경 비교 의존 축소 | FIX/PART | V1074 explicit J filter 및 unidentifiable locator skip, same-identity conflict 유지. ordinary unqualified F/J choice 및 exact pinned guards 유지. |
| UX-33 effective dependency identity | FIX/PART | V1077 same workspace compatible context prefix auto reuse via original v292 validators; provenance wrapper change tested with 4 reused+1 new. Same-session seal unchanged. Conservative same cap/catalog/context limitation; no universal per-case cache or full static-cache projection. |
| UX-34 코드 변경/운영 재검증 | PART/CHECK | V1077 mitigates compatible new-session reexecution, not historical resume across changed code. v218 broad transitive fingerprint and v096/v435 replay remain. Determine actual execution dependency/version compatibility without rewriting existing seals. |
| UX-35 수동 T 자동 G 의존성 | FIX/PART | V1076 v208/v432: manual selected G-only delta not required, unknown delta null, exact L and fixed minima kept; auto unchanged. Three new offline tests PASS. Common GJFO installation requirement retained; full PC and other automatic budget dependencies remain to inspect. |

## 다음 작업

P1-A: investigate v218/v096/v435 code-change replay compatibility and remaining effective context misses; V1077 bounded local reuse implemented/tested for exact-compatible new sessions, not all cross-session cases. Existing source/session integrity remains. V1076 manual selected G-only delta removed, common GJFO remains. P1-B state ownership and 95% can proceed independently of visual design. Avoid indefinite cache micro-optimization; prioritize actual user functionality and meaningful PC trial. No new engine/Gate or blanket Native. main/v003/v016/Project UI/official promotion unchanged.
