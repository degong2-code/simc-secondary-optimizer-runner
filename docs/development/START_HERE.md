# SSfindout — 개발 자료 지도 (START HERE)

**여기가 GitHub 개발 문서의 진입점이다.** 현재 상태를 확인할 때 819개 문서를 순서대로 읽지 않는다. [CURRENT](../CURRENT_PRODUCT_DEVELOPMENT_STATE.md) 하나에서 최신 상태/남은 작업/디자인 의존성을 확인하고, 아래 필요한 원문만 연다. 이 문서는 분류·찾기용이지 두 번째 작업 원장이나 설계 승인 문서가 아니다.

## 읽기 순서
1. 최신 사용자 직접 지시 및 Project Sources의 승인 정책(실제 UI 등록 여부는 별도).
2. 실제 격리 브랜치 HEAD → [CURRENT](../CURRENT_PRODUCT_DEVELOPMENT_STATE.md) → 해당 작업의 최근 diff/Actions. 최신 배포와 코드, 실제 PC, 역사적 Native, 합성 테스트를 분리.
3. 작업 관련 승인 정책과 관련 코드/시험/영수증만 선택. [제품 우선·최소 충분 검증](POLICY_PRODUCT_FIRST_MINIMUM_SUFFICIENT_VERIFICATION_20261114.md)을 상시 적용. 78 원장은 수락/증거 범위를 확인할 때만, 전수 재감사나 순서 고정 금지.
4. 사용자가 새 채팅 읽기 전용 복원을 요청했으면 결과 보고 후 STOP. 일반 개발 중이면 현재 실제 결함을 수정/검증/기록. [동적 인계 규칙](../CHAT_HANDOFF_DYNAMIC_GITHUB_RECONSTRUCTION_20261115.md).

## 자료별 역할 및 정확한 위치
| 분류 | 원본 위치 / 찾아가는 방법 | 읽는 시점 |
|---|---|---|
| 현재 작업 및 상태 | [CURRENT](../CURRENT_PRODUCT_DEVELOPMENT_STATE.md) | 매 작업 시작; 이 문서만 현 작업 순서 정본 |
| 승인 설계 | [v1.4.3 GJFO](../SIMC_SECONDARY_OPTIMIZER_Developer_Notes_v1.4.3_SEASON_GJFO_AUTO_BUILD_APPROVED_20261102.md), [26 DPS](../DPS26_SCOPE_CORRECTION_20261031.md), [장비 사용자 흐름](../APPROVED_PRODUCT_GEAR_USER_FLOW_20261029.md), [보석 J](../USER_APPROVED_GEM_J_POLICY_20261117.md) | 해당 기능의 정책 확인 |
| 운영·효율 | [제품 우선 정책](POLICY_PRODUCT_FIRST_MINIMUM_SUFFICIENT_VERIFICATION_20261114.md), [원본 신뢰/1회 구축](POLICY_ONE_BUILD_SOURCE_TRUST_GAMER_FIRST_20261123.md), [실제 소비 감사](PRODUCT_PURPOSE_RUNTIME_CONSUMPTION_AUDIT_20261115.md), [zero-source](POLICY_ZERO_SOURCE_AUTODISCOVERY_GENERALIZATION_20261113.md) | 실제 경계 변경 판단 |
| UI·디자인 | [컴팩트 UI](POLICY_COMPACT_ACTION_FIRST_UI_20261201.md), [정보/행동 일관성](POLICY_UI_INFORMATION_AND_ACTION_CONSISTENCY_20261203.md), [디자인 버전/롤백](UI_DESIGN_VERSION_REGISTRY.md), CURRENT §4 | 기존 승인과 Lab49 미적용 기술 제안 구별; 향후 명세 연계 |
| 과거 로드맵 | [M0~M7](PRODUCT_DELIVERY_ROADMAP_M0_M7_20261115.md) | 큰 목표/승인 배경만; 역사적 PENDING/next가 현재 작업 아님 |
| 구현 지식 | [INDEX](INDEX.md), [FILE_MAP](FILE_MAP.md), [FILE_INVENTORY](FILE_INVENTORY.md), [DECISIONS](DECISIONS.md) | 기능 키/검색어로 필요한 행·노트만; 오래된 최신 표시 무시 |
| 증거 정본 | [EVIDENCE_INDEX](EVIDENCE_INDEX.md), [research_receipts/](research_receipts/), [environment_receipts/](environment_receipts/), [receipts/](receipts/) | 특정 검증 범위/원본 SHA/Actions 확인; compact≠전체 workspace |
| 공식 수락 | [78 JSON](78_ELEMENT_COMPLETION_CONTRACTS.json), [자동 표](78_ELEMENT_STATUS_GENERATED.md), [필수성 감사](78_ELEMENT_ACCEPTANCE_NECESSITY_AUDIT_V441.md), [기존 정책](POLICY_78_ELEMENT_COMPLETION_GATE_V401.md) | 해당 수락 판정/공식 승인 요구 시; next_review≠개발 지시 |
| 누적 일지 | [V1072까지 보존된 CURRENT 원본](../CURRENT_PRODUCT_DEVELOPMENT_HISTORY_THROUGH_V1072.md), [notes/](notes/) | 과거 원인/실패/검증 필요 시 검색 |
| 역사적 인계 | ../CHAT_CONTINUITY_HANDOFF_*, ../CHAT_HANDOFF_*, ../HANDOFF_*, ../NEW_CHAT_*, ../NEW_GENERAL_CHAT_* | 스냅샷 전용. 최신 상태로 복사 금지; [동적 인계](../CHAT_HANDOFF_DYNAMIC_GITHUB_RECONSTRUCTION_20261115.md)는 절차 예외 |
| 실제 제품/실험/배포 | [runner/](../../runner/), [runner/webui/](../../runner/webui/), [tests/](../../tests/), [integration_probes/](../../integration_probes/), [.github/workflows/](../../.github/workflows/), [Windows 안내](../../WINDOWS_BETA_START_HERE.md), [packager](../../integration_probes/v181_windows_beta_packager.py) | 실제 import/call/route/manifest/workflow trigger로 사용 여부 판정; 파일명 버전이 곧 실행 여부 아님 |

### 실제 현재 실행 연결
- 사용자 UI: runner/webui/index.html, styles.css, app.js → v113_local_web_api.py → v216_environment_build_coordinator.py / v212_environment_manifest.py (source/설치) → v098_target_user_scenario_bootstrap.py, v101_common_representative_equipment.py, v432_selected_4pc_budget_bridge.py, v271_user_socket_gem_layout.py (선택/물리/예산) → v293_local_longrun_session.py → v291_durable_multiscale_native_runner.py → 실제 SimC·JSON2 → 결과/저장/취소/재개.
- 실제 코드의 import 및 조건에 따라 달라지는 경로는 코드로 확인한다. v094, v106 등의 과거 실행 증거를 현재 모든 실행 경로의 정본으로 복사하지 않는다.
- UI/API 계약 시험: tests/test_v114_local_web_ui_offline.py, tests/test_v113_local_web_api_offline.py, tests/test_v182_simple_user_inputs_offline.py, tests/webui_behavior_harness.js / fixtures.js. 실제 사용자 행동·회귀 유지, 디자인 문구/배치 assertion은 계약과 분리한다.
- 배포 파일은 실제 v181 packager manifest를 정본으로, 수동 파일 목록을 복제하지 않는다. 실제 프로그램과 테스트·실험·역사 문서를 섞어 배포하지 않는다.

## 정리 전 실제 inventory (고정 스냅샷)
Git tree e33e0c4e9de029b6adf932ab1c36253a586a6f7d, truncated=false, 2028 tracked blobs. docs 819 (7,873,816 bytes); docs root 280, development 539 = root27 + notes451 + research_receipts47 + algorithm_ideas10 + environment_receipts2 + receipts2. 이름 접두어 CHAT_/HANDOFF_/NEW_CHAT_/NEW_GENERAL_CHAT_ 84개(1,418,779 bytes, 동적 인계 포함). workflows266, tests366 (fixtures2 포함), runner230 (webui3 포함), integration_probes310(하위 포함). 숫자는 당시 파일 수이지 미구현/현재 실행 수가 아니다. 새 분류 원장 파일을 자동 생성/중복 유지하지 않는다.

CURRENT 1,591,564 bytes의 누적 본문은 같은 Git blob으로 보존; 원본 SHA `43e76e4ec07e8c829edb837a3bf7941cf7d6ca95`. [이전 START_HERE 전체 원문](https://github.com/degong2-code/simc-secondary-optimizer-runner/blob/e33e0c4e9de029b6adf932ab1c36253a586a6f7d/docs/development/START_HERE.md), [이전 README 전체 원문](https://github.com/degong2-code/simc-secondary-optimizer-runner/blob/e33e0c4e9de029b6adf932ab1c36253a586a6f7d/README.md), [이전 동적 인계 원문](https://github.com/degong2-code/simc-secondary-optimizer-runner/blob/e33e0c4e9de029b6adf932ab1c36253a586a6f7d/docs/CHAT_HANDOFF_DYNAMIC_GITHUB_RECONSTRUCTION_20261115.md). 기존 다른 경로와 78 JSON·INDEX 구조/원본 note/receipt 유지. 과거 CURRENT의 특정 행·anchor 인용은 고정 커밋 또는 새 archive 경로 사용. 문서 위치/버전 변경으로 생산 코드와 자료 무결성 authority가 변하지 않는다.

## 유지 방식
현재 상태는 CURRENT에만 갱신. 기존 관련 노트/정책/영수증을 가리키고, 필요한 한 논리 작업 묶음의 증거를 기존 notes/receipt 방식에 남긴다. 기존 ledger의 정상 INDEX 검사/명시적 역사 감사 규칙 유지; 신규 필수 Gate를 만들지 않는다. 전체 history를 매 턴 복제하거나 같은 정책을 여러 파일에 덧붙이지 않는다. INDEX/FILE_MAP 등은 참조 도구로만, 실제 관련 항목 수정 시에만 갱신한다. 역사적 파일은 실제 소비·링크 의존성 확인 전 이동/삭제하지 않는다. workflow/test 정리는 실제 trigger/coverage/패키지 의존성 조사 후 필요한 것만 변경한다; 현재는 아무 런타임·시험·workflow를 제거하지 않았다.
