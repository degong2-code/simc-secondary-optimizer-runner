# SSfindout — Addon B 기능 계약 및 구현 연구 명세 v0.1
2026-12-11 KST · DESIGN DRAFT / NOT IMPLEMENTED

## 0. 권한 및 근거

사용자가 2026-12-11 승인한 것은 **기능 구조를 먼저 정리하고 디자인랩에서 A/B/시즌 특수 시스템 UI를 병행 연구한다는 작업 방향**이다. 아래의 기존 승인 정책은 그대로 적용하고, 구체적인 B 후보 선별법·수치·UI·API·최대 비용은 설계 제안이며 추가 연구 대상이다. 이 문서는 공식 승격/완료 판정/새 개발 엔진 도입이 아니다.

- 기준 코드: 격리 브랜치 probe/chat-cache-v035-20261024, 635a295fc9d026a577d8037b2d8f4b1345c0168b.
- 실제 전달판: V1117 REVIEW, production 0fd8758c3f17d011b56dfa24878a3a45cbd5e273, ZIP SHA256 2699fa08adec01818b0afbec9cabe64736f17b2f273d77220ef6a830bde6daaf.
- 정책 및 현재 상태: docs/CURRENT_PRODUCT_DEVELOPMENT_STATE.md, docs/SIMC_SECONDARY_OPTIMIZER_Developer_Notes_v1.4.3_SEASON_GJFO_AUTO_BUILD_APPROVED_20261102.md, docs/DPS26_SCOPE_CORRECTION_20261031.md.
- 실제 A 계약: addons/ssfindout_addon_a.py, addons/ssfindout_addon_a_execution.py, addons/ssfindout_addon_a_web.py, addons/ssfindout_addon_a.js.
- 일반 제품: runner/v113_local_web_api.py LongRunStartRequest / LocalJobs, runner/v106_user_session_controller.py user_scenario, runner/webui/app.js buildRequest, 기존 v290 적응형 실행.
- 실제 71401 CLI 설치용 ZIP은 전달됨. 개인 PC 설치/시즌 구축/실제 Native E2E는 아직 미확인. B 설계·디자인 병행은 가능하지만 실제 사용자 실행 환경 복구를 후순위로 미루지 않는다.

## 1. 제품 목적과 범위

B는 Warcraft Logs(WCL)에서 관측된 해당 조건의 대표적이며 실질적으로 다른 특성 빌드 2~3개를 선택해, 각 특성에서 미래 목표 CHMV 절대 rating을 기존 SimC 엔진으로 독립 탐색하고 비교하는 선택 기능이다. WCL의 관측 인기도·성과는 후보 선별용 관측 정보이지, 통제된 SimC DPS 우월성의 증거가 아니다. 단일 DPS 전문화 또는 26개 DPS 전문화의 연구 묶음 가능성은 유지하되 초기 구현 검증은 한 전문화부터 한다. 26개를 실행한다는 것은 각 전문화별 결과를 구하는 것이며 전문화 간 단일 DPS 순위를 매기는 제품이 아니다.

기본 모드는 특성만 탐색한다. 장신구 2개, 장식, 특수장비, 소비품 등은 일반 사용자 설정 그대로 유지한다. 선택적으로 A의 기존 후보 계획을 B의 각 특성에 적용하는 결합 연구를 제공할 수 있다. B+A는 기존 A의 세 모드, 개별 고정, 정확히 두 장식 효과, source pending 및 기존 core admission을 그대로 따른다. 신규 장비 추천 엔진이나 장비 전체 조합 탐색은 범위 밖이다.

## 2. 공통 설정과 변경 차원

하나의 표준 앱과 공통 설정 원본. 별도 축소 입력 화면/별도 기본값/별도 서버/별도 실행기는 금지한다.

| 모드 | 탐색 차원 | 고정 설정 |
|---|---|---|
| 기본 | CHMV | 모든 일반 입력 |
| A | CHMV + 장신구 및/또는 장식 | 그 외 모든 일반 입력 (특성 포함) |
| B | CHMV + 특성 | 그 외 모든 일반 입력 (장신구·장식 포함) |
| B+A (후속 선택) | CHMV + 특성 + A가 명시적으로 탐색하는 차원 | 나머지 모든 일반 입력 |

고정값: 전문화 내 종족·목표 ilvl 또는 수동 최종 T·무기 형태·특수효과 장비·보석/영약/음식·영구 마부·기름·전투조건(대상 수, 시간, raid buffs, PI 등)·시즌 모듈·호환 SimC/설치 환경·기존 최적화 정책. 전문화 배치 연구에서는 각 전문화의 독립된 유효한 설정을 확정해야 하며 한 전문화의 아이템/특성/종족/예산을 다른 전문화에 그대로 복사하지 않는다.

각 후보를 실제 LongRunStartRequest 및 user_scenario를 통해 검증하고 기존 대표 장비/예산 구성으로 B/T를 산출한다. 수동 T 우선, B=G+J+F, T=B+O, c_final=c_base+o, L/E/O 소유권과 중복 방지 유지. 장신구 고정 rating은 자유 G 밖. 한 특성·조합의 예산을 다른 특성에 복사하거나 옵션을 자동 대체하지 않는다. 호환 불가/원본 미확정은 해당 후보 보류/제외 사유로 표시하고 임의 수정하지 않는다.

## 3. 후보 발견 — 초기 연구 계약 (구체 알고리즘 미확정)

사용자 또는 연구자가 전문화, 시즌/패치·기간, 레이드/보스, 난이도와 비교 가능한 표본 조건을 정한다. WCL에서 해당 범위의 특성 관측을 확보한다. 실제 WCL 접근 방법, 권한, 표본 크기, 중복 제거 단위 및 대표성 검증은 연구 결과로 확정한다. 기존 적법한 접근이나 사용자가 제공한 원본/특성 문자열을 우선 재사용할 수 있다. 서비스 제한을 우회하지 않는다. WCL/GPT가 일반 제품 또는 기존 A의 영구 runtime 의존성이 되어서는 안 된다.

후보 증거에 최소한 출처·조회 시점·시즌/빌드·전문화·레이드/보스·난이도·기간, 표본 분모/집계 단위, 원본 특성 문자열 또는 검증 가능한 정확한 선택 식별자, 후보별 관측 수/비율 및 그룹 대표성 근거를 보존한다. 데이터가 없거나 서로 다른 시즌/조건을 섞어 대표성을 주장하지 않는다. 동일 관측의 중복 계산, 동일 특성의 표현 차이, 영웅 특성/주요 노드 차이를 구별한다. 실제 파싱 및 SimC 호환을 검증해야 한다. 기존 WCL 표본 접근성과 스키마는 아직 이번 작업에서 실측하지 않았다.

기본 연구 방향은 충분한 증거가 있는 2~3개 실질적으로 다른 대표 빌드이다. 상위 로그 DPS 순으로 단순히 3개를 고르지 않는다. 순수 사용빈도만으로 중복 또는 사소한 변경 빌드를 3개로 채우지 않는다. 군집/거리/최소 표본/기간/랭킹 절단 등 수치 문턱은 아직 승인·검증하지 않았다. 출처가 부족하면 '대표성 미확정', '후보 부족' 상태로 표시하고 없는 빌드를 만들지 않는다. 수동 입력 빌드의 비교 가능성은 설계 제안이며 WCL 대표 후보와 명확히 구분한다. 사용자 현재 특성은 자동 삭제/교체하지 않는다.

## 4. 사용자 흐름과 데이터 계약 (설계용 의미 계약, wire schema 아님)

1. 공통 설정과 탐색 모드 선택. B 후보 수집 범위/출처를 별도 작은 영역에서 설정.
2. 원본 수집 또는 기존 증거 재사용 → 후보 카드에 특성/영웅 특성·핵심 차이·사용빈도·표본·출처 표시. 사용자 확인 후 비교 후보 선택.
3. 비교 계획 미리보기: 확정/보류/제외, 실제 계획 건수, 조합별 기존 정책·계산 비용/상한, 고정 설정과 탐색 차원. 계획만 생성할 때는 DPS 실행 0.
4. 명시적 시작 → 기존 LocalJobs prepare/launch/status/cancel/result/context 경로로 후보별 독립 실행. 기존 A 캠페인 상태·저장·체크포인트 방식 재사용을 우선 조사한다. 새 solver나 별도 background worker를 만들지 않는다.
5. 중단·정지 처리 대기·재개·저장 복원. 원본/설치/프로필/바이너리 identity 및 후보를 정확히 보존. 브라우저/작업공간 동시 실행 충돌 처리와 기존 A/B 간 실행 소유권은 구현 전 확인할 사항.
6. 비교 결과 → 상세 core 결과/실질적으로 다른 근접 CHMV 대안 및 출처 증거. 저장된 선택/실행 기록과 현재 편집 중인 값은 분리한다.

화면 연구에 필요한 최소 의미 데이터:

| 영역 | 데이터 |
|---|---|
| 공통 snapshot | 기존 요청 전체 및 설치/SimC identity |
| WCL evidence | 범위, 시점, 표본 단위/분모, 출처, 관측 품질 및 누락 |
| talent candidate | 정확한 특성, 전문화/영웅 특성, 대표성 근거, 관측 수/비율, 차이, 사용자 선택 상태 |
| plan | candidate/고정 차원, 옵션 A 설정, 유효/보류/제외와 이유, 건수/비용, snapshot identity |
| execution | 기존 session ID, 상태·진행·중단 처리·재개, 실패 원문 참조, 캐시 재사용 |
| comparison | 관측 순위, DPS/SEM, 기존 명목 95% 비교, 절대 CHMV/비율/T, 세션 링크, 부분 결과 여부 |

이 표는 UI 시안 제작을 위한 의미 계약이다. API 이름/필드명/저장소/함수나 예시 값은 아직 제품 구현 계약으로 고정하지 않는다. 디자인랩이 임의 API를 실제 존재하는 것처럼 표시해서는 안 된다.

## 5. 결과 및 통계

DPS 관측 1순위와 95% 통계적 우위 판정은 구분한다. 기존 A와 동일하게 독립 평균 가정의 명목 95% 비교를 사용하되 독립성·선택 효과·다중 비교 보정·전역 최적성 미입증을 표시한다. 동일 core session 재사용은 독립 관측으로 중복 집계하지 않는다. 각 후보의 실제 T와 절대 치명/가속/특화/유연 및 비율, 관측 DPS/SEM, 실질적으로 다른 근접 대안 수와 상세 내역을 보존한다. 후보 자체가 미실행/보류/부분 완료이면 전체 비교 완료라고 표시하지 않는다. WCL 사용빈도와 SimC 결과는 다른 열/정보로 표현한다.

## 6. 구현 및 검증 순서

1. WCL 실제 접근·표본/특성 정확도·대표성 연구: 한 전문화, 비교 가능한 범위, 원본과 후보 차이 확인. 기존 저장 자료 재사용, 새로운 전수 수집 금지.
2. B 후보 의미 계약을 구체화하고 샘플/실제 source evidence와 구별. 선택된 exact talent를 기존 typed request로 주입하는 최소 planner; 일반/A의 기능 및 fixed-input 회귀 유지.
3. 기존 캠페인/LocalJobs 연결, 공통 실행 소유권·checkpoint·취소/재개·결과 binding 재사용 검증. 먼저 B 단독; 이후 필요한 B+A 합성 범위와 중복 세션 제거를 검토. 각 조합의 실제 예산 및 효과는 SimC/core가 소유한다.
4. 호환 시즌에서 최소 실제 Native 비교 (기존 정확한 identity의 캐시 우선). 기존 Native 반복이나 전체 26 전문화의 무조건 전수 시험은 요구하지 않는다. 실제 실행 PASS와 오프라인/합성 PASS 분리.
5. 디자인랩의 UI 시안과 최신 실제 제품 기준을 대조·통합. 사용자 승인 이후 공식 디자인 승격 검토.

현재 구현 상태: B 코드/API/후보 데이터/실제 UI/실제 WCL/Native 시험 모두 미구현·미검증. A와 기존 시즌 모듈은 별도 범위에서 이미 구현 및 REVIEW 전달됨. 새로운 B 실행/Native/패키지/공식 승격은 본 문서에서 수행하지 않는다.


## 2026-12-13 연구 진척 보충 (설계 초안 지위 유지)

위 문서 작성 시점의 미구현 상태와 이후 연구 진척을 구분한다. 실제 WCL 보존 표본 49종/72관측, 공식 71401 trait 연결 및 실제 SimC init-only 변환 3종 PASS, 대표 그룹 분류 및 두 연구 제안 PASS는 [기존 연구 정본](ADDON_B_WCL_SOURCE_RESEARCH_20261211.md)과 CURRENT에 기록했다. 연구 구현은 제품 B API/실행/UI 구현이 아니다. 연구용 첫 비교 제안은 전문화 구성 우선 1/3/17이며 영웅 특성/선택 차이도 보존한다. 사용자 승인된 고정 선정 정책이나 새로운 Gate가 아니며, 그룹 빈도와 개별 빌드 빈도 및 SimC DPS를 구별한다. 다음 reusable conversion 및 기존 B-only 실행 경로 연계. 실제 설치 환경/생산 통합 미검증, V1117 유지.


2026-12-13 later research implementation: shared exact installed-CLI/source converter and per-candidate SQLite cache implemented and actual Fire/71401 three proposed codes verified (2 prior reuses +1 new; reopen3/3). Production source admission/provider binding, B request planner/campaign/UI and actual DPS comparison not yet wired. See CURRENT and research note; no new product authority or default selection policy.


2026-12-13 later implementation: optional B-only Python planner/shared lifecycle implemented and verified. Actual retained 3 codes enter existing typed requests and separate B checkpoints, no real prepare/launch in actual-cache test; synthetic LocalJobs lifecycle and existing A regression PASS. B does not apply A exact-two requirement. Existing B-only comparison retains nominal95 and exact talent identity. No B API/UI/source-provider connection or installed-environment Native proof. Explicit selected builds only; no permanent representative selection policy. See CURRENT and detailed research.


2026-12-13 later implementation: optional combined A+B same-local-app API and managed source provider integrated, 44/44 focused offline and existing A Chrome PASS. Managed-only first B admission; source bytes pinned and cached, no WCL dependency or season rebuild. B UI/source evidence ingestion/actual installed Windows B comparison remain unimplemented/unverified. Opt-in common single-worker lane is developer proposal with same-session re-resume/independent process ownership limits; no permanent concurrency policy approval. CURRENT and existing detailed research remain authoritative for progress.


2026-12-13 later implementation: explicit compact evidence import + actual optional B UI REVIEW, exact saved candidate provenance and observed counts, source/representativeness uncertainty, selected group/ID-rank difference, saved budgets, existing browser campaign lifecycle and observed comparison. 45 focused tests and initial real Chrome synthetic core PASS; latest polish verification per CURRENT. Actual Fire compact JSON exported and independently matched, no real B Native or user PC; not official UI/package promotion. No live WCL/automatic representative policy; exact input compatibility and managed-source provider required.


2026-12-13 later actual attempt: real Windows B installed-season Native one-shot (12/candidate,36 combined diagnostic ceiling) stopped before environment build at exact Live mismatch71401→71423. Actual compatibility discovery matched official71423 source only; TLS error accessing official nightly, no matching project cache. No new profile init/DPS/compile/WCL. Prior WCL and converted codes remain historical evidence; 3437 Live trait records unchanged in compared71401/71423 source, but new binary/season execution identity must be verified. See CURRENT for actual receipts and recovery priority; not actual B acceptance or release approval.


2026-12-13 recovery progress: actual 71423 historical observation rebind PASS (same Live trait records and Mage metadata, original observation source/counts/pairs unchanged). Separate derived source mapping artifact and original retained; no new binary conversion or DPS. 71423 CLI actual recovery run49071847828 still in progress at documentation observation, no terminal package. Use exact current verified binary and environment before actual B Native; no cross-binary cache reuse. See CURRENT.


2026-12-13 recovery: actual 71423 CLI compile/managed install PASS, user import ZIP retained, no season READY implied. New actual conversion and bounded B comparison job49073847703 in progress at observation. No cross-binary cache import. See CURRENT for exact receipts.


2026-12-13 actual B bounded Windows HTTP/Core Native PASS for Fire rows1/3/17 on71423, verified installed season T3107, 36 DPS Native, 17 environment Native, 6 profile init, new exact cache. Both nominal95 comparisons unresolved; 12-call diagnostic cap not final optimum. Actual user PC and integrated package remain open. See CURRENT and retained receipt for scope.


2026-12-13 user request: B common/single/multi target and independent duration override, saved combat context, no ordinary form mutation, no source reclassification. Actual combined REVIEW ZIP and Chrome/Windows launcher PASS; ST Native prior actual, AoE only synthetic Core this turn. CURRENT has exact package receipts and user-PC boundary.


2026-12-13 direct WCL runtime integration: explicit installed-season boss scope, one-page mythic sample, anonymous grouping/proposals, saved JSON fallback. Real Fire API/grouping PASS; latest browser/package checks and initial failures in CURRENT. No actual user-PC end-to-end claim or new Native. See CURRENT.
