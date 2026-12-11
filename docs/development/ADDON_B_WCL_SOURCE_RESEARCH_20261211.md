# Addon B — 실제 WCL 특성 표본 및 SimC 식별자 연구
2026-12-11 KST · RESEARCH EVIDENCE / NOT PRODUCT ADMISSION

## 결과 요약

사용자 승인 B 기능 계약 초안(ADDON_B_FUNCTIONAL_CONTRACT_DRAFT_20261211.md)에 따라 최초 실제 표본을 수집했다. 기존 WCL API 인증 환경 및 v155 OAuth/HTTP 제한을 재사용했다. 주 제품 환경 구축/일반 A 실행 로직은 변경하지 않았다.

- 재사용 근거: runner/v155_season_api_probe.py의 oauth_token/request_json; 기존 .github/workflows/v155_season_api_probe.yml의 SIMC_ALLOW_SEASON_API_PROBE=true 조건과 기존 WCL credential pair. 새로운 인증정보, 비밀 출력, 별도 WCL runtime/client/환경 DB는 도입하지 않았다. 기존 WCL Analysis Platform 공개 저장소 degong2-code/wcl-fresh216 README 및 docs/PRODUCT_DIRECTION.md 확인: 동일 Report/Fight/Actor 근거, dedup/point accounting 및 범용 수집 원칙 재사용. 해당 프로젝트 코드/권한/저장소는 변경하지 않았다. 기존 v155/v242는 시즌 메타데이터 경로이지 특성 응답 검증 근거는 아니다.
- 공식 WCL v2 API schema 문서: https://www.warcraftlogs.com/v2-api-docs/warcraft/encounter.doc.html 및 https://www.warcraftlogs.com/v2-api-docs/warcraft/report.doc.html. 랭킹과 파스 구분: https://www.warcraftlogs.com/help/ranks/. 공식 문서 검색에서 characterRankings/includeCombatantInfo 확인, 실제 JSON 내부 필드는 이번 인증 응답으로 확인했다.
- 한 전문화·보스의 명시적 연구 케이스: Mage Fire, The Twin Fangs encounter3421, difficulty5, page1, metric:dps, includeCombatantInfo:true. WCL 사이트 공개 보스 ID는 시험 대상 선정 참고이고 실제 요청에서 ID/name 검증. 현재 시즌/patch/partition 인증이나 미래 제품의 하드코딩된 기본값이 아니다. partition 미지정(provider default), 실제 해당 응답의 client build/기간 미확정.

## 실제 증거 및 보존

| 단계 | 증거 |
|---|---|
| 1. 응답 구조 확인 | [48733272651](https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/48733272651), job149807460922 SUCCESS; 기존 v155 offline 5/5 PASS. artifact16496132008 1090B SHA256 c38b0ff90e0ac3fc44cafa6ce32ab7a382f8ac8dddeeff685f49bbfe7d1fa652, CRC PASS. |
| 2. 익명 histogram 및 ID 대조 | [48733924360](https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/48733924360), job149809600629 SUCCESS; offline job149809600235 7/7 PASS (기존5+신규2). artifact16495572129 5326B SHA256 47b53d066b93be706b332c180b691c5afcf84191673f04d313966354f695ac5c, 실제 다운로드/CRC/hash PASS. |
| 공통 실제 요청 | request_body_sha256 6c2ec83e05bed381f2a1cd215cc15d0a588e1944288a7e56f37a1493dc324917; 두 응답 모두 raw_response_sha256 5a8b5d0cc53b479d84152f593a1c00da8db503ea6d1c0e3c4c24e908b6aee73d, 454608 bytes. **동일 원본, 독립 표본 두 개가 아니다.** 각 명시적 시험 OAuth 1 + GraphQL 1. 첫 시험은 구조만 보존했기 때문에 두 번째 실제 요청으로 익명 histogram 보존; 이후 같은 자료는 재사용한다. |
| 영구 개인 보존 | Library /SSfindout/ADDON_B_WCL_TALENT_SAMPLE_RESEARCH_20261211.zip, libfile_27e072959e088191a776f07318867488. 원본 raw ranking/개인명/서버명/보고서 코드/인증정보는 보존하지 않음. ZIP 내 익명 정확한 ID/points 조합과 집계·근거 SHA. |

## 관측 결과

실제 response rankings 배열 73 rows, provider count=73, hasMorePages=false, page1. 73건 모두 talents 목록 필드; 총 5619개 talentID(int)/points(int). 72개는 유효 비중복 rank proxy 관측, 1개는 빈/누락 특성 목록으로 제외. 서로 다른 server+character proxy 72개, 상충 proxy 0. proxy key=report.code/fightID/server.id/character name, **실제 actor/sourceID는 미검증**. 이름 및 report 코드는 출력하지 않는다. 동일 관측을 재집계하지 않는다.

정확한 raw (talentID,points) 목록을 순서 무관 비교하면 49종. 단일 관측 조합 42종, 상위 세 정확 조합은 각각 14/72=19.44%, 5/72=6.94%, 3/72=4.17%; 합22/72=30.56%. points 합 84인 표본71, 81인 표본1 (원인/완전성 미확정, 자동 폐기 또는 정상 판정하지 않음). 상위 세 조합 사이 L1 차이 2,4,2이며 서로 다른 entry 개수 2,4,2; 모두 points 합84. 즉 raw top3는 1~2포인트 재배분 차이만으로 분리된다. 이 차이가 실제 DPS에 미미하다고 단정하지 않는다. 전체 인구/레이드 실제 사용률, 정확한 패치, 영웅 특성 또는 대표 그룹 미확정.

## SimC 실제 원본 ID 대조

동일 연구에서 공식 SimC pin8a1213ee4484879044d5f045170de770d44aef7c의 engine/dbc/generated/trait_data.inc (686572 bytes, Git blob acbfd685bc82b0ac79079de9b778ed4cbbec0b37, header12.1.7.71401, 3437 rows) 원본을 정확한 Git blob SHA/크기 검증 후 파싱했다. 필드 순서는 같은 pin engine/dbc/trait_data.hpp (blob f91716167e3cc040c3819e29edd1003edcd8de32) 근거. distinct positive WCL talentID119개:

| SimC namespace | 유일 일치 | 모호 | 불일치 | 유일 일치 중 max rank 초과 |
|---|---:|---:|---:|---:|
| id_trait_node_entry |119|0|0|0|
| id_node |0|0|119|0|
| id_trait_definition |11|0|108|0|
| id_spell |0|0|119|0|

entry 일치 119개 모두 class_id8; definition 우연 일치 11개는 class_id1. 이 표본에서 WCL talentID가 SimC의 trait node entry ID라는 강한 직접 증거. 다른 전문화/시즌 전체에 보편적이라고 인증하지 않는다. 개별 빌드의 spec/hero subtree/granted node/선택 node/rank 합법성, 정확한 WCL patch, 실제 import 문자열 및 SimC 실행은 별도 미검증.

## 구현 범위와 다음 연구

연구 전용 integration_probes/addon_b_wcl_shape_once.py, addon_b_talent_sample_analysis.py, tests/test_addon_b_wcl_sample_analysis.py, 기존 v155 workflow. 각 명시적 marker 및 기존 opt-in 변수로만 live. 별도 A/B runtime/secret 의존성 없음. 최초 code commits9f9a583b,c2844bcf; anonymous mapping 67eabe50,6fa4201d,a22a266b,73c90907; docstring-only 9e1e3a9b. 신규 Native0, compile0, DB2 수집0, 제품 ZIP 변경0.

다음: 저장된 익명 49종을 우선 재사용. exact pinned trait entry→tree/spec/hero/choice node/rank의 의미 연결 및 SimC 자체 입력/직렬화 경로 확인; 별도 talent hash encoder를 먼저 만들지 않는다. 데이터 기반으로 핵심 차이/거리·대표성 연구(빈도 top3만 선택하지 않음). 실제 부족한 patch/partition/scope 확인만 최소 요청으로 보완. 실제 후보로의 admission과 core typed request 주입 및 최소 Native 비교는 이후 검증. 선정 수치 문턱은 미확정. 실제 71401 개인 PC 설치·환경/일반/A 실행 확인은 계속 병행 우선. 디자인랩은 실제 구현 A/시즌 UI와 B 의미 계약 모형 연구; 아직 연구된 대표 후보를 제품에 표시하지 않는다.
