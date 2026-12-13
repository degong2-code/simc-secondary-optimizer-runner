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


## 2026-12-13 KST — Preserved sample semantic reconstruction and existing SimC input path

User continued the approved B research after read-only handoff. No fresh WCL request, Native run, compile, DB2, production code/package or candidate admission. Actual personal Library ZIP reused and independently read (5326 bytes, SHA256 47b53d066b93be706b332c180b691c5afcf84191673f04d313966354f695ac5c). Exact official SimC pin 8a1213ee4484879044d5f045170de770d44aef7c; trait_data.inc fetched through GitHub at blob acbfd685bc82b0ac79079de9b778ed4cbbec0b37, 686572 characters (ASCII source), 3437 rows parsed; header trait_data.hpp f91716167e3cc040c3819e29edd1003edcd8de32. Used the existing sample rather than another live ranking request. The local original sample was grouped using the extracted pinned tree/entry metadata; an intermediate manual transfer discrepancy (one extra utility rank) was detected by rechecking the original ZIP and corrected before final counts. All final counts below come from direct ZIP aggregation. A helper grouping invocation had a type error and was corrected; no uncorrected result used.

### Exact structural observations (not DPS or tree legality proof)

- All 119 positive IDs map to the pinned class 8 tree records. Tree indices 1=class, 2=spec, 3=hero, 4=selection. Fire spec 63; hero selection entry 123340 (subtree39 Sunfury) or 123343 (subtree41 Frostfire), same selection node99829. Observed active ranks, mutually exclusive choice/selection node membership, matching active hero subtree and observed corresponding granted entry checked from original ZIP for 49/49 builds: no conflict found in these checks. This is not full dependency, point-budget, exact WCL build or in-game legality proof.
- Sunfury 71/72 observations, 48/49 exact builds; Frostfire 1/72 observations, 1 exact build. The latter is a real observed alternative, not demonstrated population-representative. The sample is a single boss/provider-default partition; no arbitrary extrapolation to other fights or patches.
- 71 observations have class/spec/hero/selection rank sums 35/34/14/1 =84. One has 34/33/13/1 =81 (raw histogram row25). It is one rank short in each of class/spec/hero; reason unknown. Keep original observation and hold it from first input trial; do not fill missing ranks or label definitively invalid.
- Observed granted class Blazing Barrier80178 in all72; active hero granted Spellfire Spheres117250 (Sunfury71) and Frostfire Bolt136441 (Frostfire1). Granted rank is not necessarily a purchased point. SimC auto-add behavior needs round-trip comparison; do not assume raw rank sum equals spendable points.
- Fired Up is tiered node110423 with entries137037/137036/137035, max ranks1/2/1; preserve distinct entries rather than collapse by talent name or node ID. Flamestrike node109409 is a choice, same visible name but entries135619 (spell2120) and135602 (spell1254851). Never collapse name equality into identical semantics. No effect/APL reimplementation.

### Candidate structure research — descriptive grouping, not approved pruning

Group by exact positive specialization entry/rank signature and hero selection, retaining all underlying full builds and counts; class/hero node variants are NOT assumed DPS-equivalent.

| Observed group | Raw observations | Distinct full builds | Main difference |
|---|---:|---:|---|
| Sunfury dominant spec, Flamestrike135619 |47|27|exact same specialization signature|
| Sunfury dominant spec, Flamestrike135602 |16|13|one choice entry swap|
| Sunfury alternative spec, Flamestrike135619 |3|3|Fire's Ire+2 and Critical Mass+2 instead of Controlled Destruction, Heat Shimmer, Firestarter, Scorch|
| Same alternative spec, Flamestrike135602 |2|2|same four-point redistribution plus choice swap|
| Other distinct groups |4|4|including Frostfire singleton and 81-rank observation|

Thus the two dominant spec signatures differ by a choice, totaling63/72 observations; the two four-point alternate signatures total5/72. Do not automatically merge choice variants into a single final candidate; this grouping is descriptive only. Independent exact hero signature counts 38,21,5,5,1,1,1; largest two differ at hero choice node94651 (Explosive Potential134249 vs Lessons in Debilitation117254). This is additional reason not to discard hero choices or utility differences without understanding them. Raw rank1 and rank2 differ only Master of Escape134189 vs Improved Counterspell136577 (class); raw rank3 adds the Flamestrike choice swap. No DPS significance established.

For a first conversion trial use actual dominant row1 (14 observations), compact JSON ordered talent-pair list SHA256 20c0bc23d1716f64973c3f19498456ff6dbceba08e9ecce998a6143b1aca34a5. For conversion contrast use actual row3 (3 observations, alternate Flamestrike entry), SHA256 a7e97eb720dc0322ad8f81c7a4ede84e0967de3261f28ffdb99ac2c8e4498ef7; alternate four-point family and observed Frostfire remain candidate research, not a fixed final list. Frostfire row8 SHA256 90c74546f39724a1c96411235b4feba00d7b3942ad71b8d2695394b5dc7b08d3. No invented averaged build, fixed thresholds or claim of final representative selection.

### Reuse SimC's native talent serialization, not a new hash encoder

Read exact pinned engine/player/player.cpp blob80785e8f050b429f28c8d537c72955b767079dee:
- allocate_trait (around 2484–2520) accepts entry/rank and activates a hero subtree for a manually allocated hero entry.
- parse_traits (2987–3105) accepts slash-separated numeric entryID:rank in class_talents, spec_talents and hero_talents; bare numeric ID uses trait_data_t::find, not spell or name. Tiered name branch differs from numeric entry branch. Selection entries have id_spell=0; do not pass them as ordinary hero talents, because parse_traits rejects missing spell. init_talents (3107–3244) adds selection entry from active hero subtree; regenerates talents_str using SimC generate_traits_hash. Granted handling occurs in parse_traits even if input is empty; actual effective tree and automatic granted behavior need verification, especially any granted entry outside selected hero subtree. No existing default hash, default/all flags or previous talent overrides may leak into an exact replacement trial.
- engine/report/json/report_json.cpp:763 exports p.talents_str in actor JSON2. player.cpp SAVE_TALENTS also emits generated talents= hash and any manual tree overrides. Generated hash alone does not prove all effective entries match; compare active entry/rank and selected subtree via SimC diagnostic output (and re-import where necessary), distinguishing automatic granted entries from purchased ranks. Do not create own hash encoder or gameplay-legal-tree engine.
- Current SSfindout v106 user_scenario accepts one nonempty talents token (blank resolves default), v061 validates it, v098 profile replaces talents, v958 default cache is hash-only. The three manual lists are not current public request fields. Prefer isolated, minimal exact SimC conversion to its generated hash then reuse existing single-token contract, subject to actual pinned binary proof. Do not inject multi-line text into talents, modify ordinary input/cache semantics, or copy user's current gear. If hash round-trip does not preserve semantics, use minimal typed internal extension only after finding cause.

Next: build a small research-only projection from retained pairs to exact class/spec/hero entry lists, retain observed selection separately, verify pinned SimC direct input and emitted hash/active entries on the minimum actual contrasting sample. Then select representative candidates using observed full builds, with choice/rank/hero differences and sample limitations explicit; only after that connect existing v113/v106 core and A orchestration. No new WCL request just for this sample, no separate serializer or production feature implemented in this checkpoint. Current product v290 and V1117 unchanged; personal PC71401 recovery remains parallel priority.


## 2026-12-13 KST — Actual exact SimC talent conversion and round-trip PASS

Research-only implementation integration_probes/addon_b_talent_conversion_once.py and focused tests/test_addon_b_talent_conversion_once.py, existing season_module_native_pair_once.yml one-shot marker. No production runtime, solver, default talent cache, user schema, package, UI or environment changes. Reused exact retained WCL sample artifact16495572129 (original ZIP SHA47b53d066b93be706b332c180b691c5afcf84191673f04d313966354f695ac5c, extracted JSON SHA b62c88644691c72665f0015a5fb6950acfd25432762ca2b86e08be601d5bb068) and prior actual 71401 CLI package artifact16494092361 (inner ZIP SHA606f3d5bfb1a73bd3073b07a51581f769fa26ab2e7ae8120e43071270f74edce, executable c3f0294e5d6770a97fce046405b359b8a35dd367125e2de87faa9ce0277c8923). Exact pinned trait source fetched/verified once in each explicit trial. No WCL queries, compilation, DB2 or DPS simulations.

Upstream sc_main.cpp need_to_save_profiles branch calls init() and report::print_profiles rather than DPS execution. Existing numeric entry:rank class/spec/hero input -> save_profiles=1, save_full_profile=0, save_talents=generated.simc. SimC builds hash itself. The test deliberately omits manually selected granted entries and selection pseudo-entry, lets SimC add them; inactive alternate hero granted entry appears in underlying trace, excluded from effective comparison only because pinned create_talent_obj suppresses inactive hero ranks unless explicitly allocated or all talents enabled. No separate encoder/legality engine. QA dummy actor only, no user gear or credentials, not DPS accuracy proof.

Failure history (both actual artifacts retained):
- code3228f54e3e96dd19528a40871311b041b7d7de4c, run49065772434 / job150927612297: focused3/3 PASS, exact artifact acquisition PASS, first SimC profile initialization exits0 and generates actual hash; Python read error unknown encoding utf8-sig. Artifact16655578327 ZIP24274B SHA c3eb50be181fc34fa9a3c3539988ed2589f5b054a3333310eaaf6dbf04c5433e. Actual manual activation log '(39)' vs hash parser '(id=39)'; corrected both supported literal shapes. Reused first successful raw init, did not repeat it. No missing active ranks in direct manual trace (78 entries/84 rank sum incl inferred selection).
- code4c283a313e48d84b76b25b8043e83e8fec8fe3d6, run49065909482 / job150928056542: focused4/4 PASS, manual reuse SHA/identity PASS, actual hash-only import exits0 and emits same hash. Verification failure TRACE_TIERED_AGGREGATE: pinned parse_traits_hash consumes rank during ordered tier allocation before logging residual 0. Actual log has Fired Up137037 rank=0/1 and separate actual effect initialization log rank2 for137036. Do not interpret residual as effective rank or merely preserved hash as newly regenerated hash. Artifact16656205646 ZIP47565B SHA ea00e789393d26f79a64c1d328ace31fecb605a07826ccde210c22b6f483ef5a; old manual input/output/logs unchanged. Direct non-tier replay comparison matched expected, inactive granted separately. This failure is a research observer defect, not proven failed SimC talent application.
- code2e53bf6dd8eb97c6112257ccfa1df572723fff41, [final run49066117248](https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/49066117248) / job150928719999 SUCCESS, focused4/4 PASS. Re-import with one same-rank class entry assignment forces SimC generate_traits_hash() from parsed player_traits, rejects any overwrite or changed generated hash. For tiered node, observed residual zero + exact regenerated hash + pinned ordered allocation proves encoded total4 and ranks1/2/1; not a direct per-entry rank observation in replay debug. Preserves prior pure read-only hash import, does not reuse it as regeneration proof. 5 new init invocations, one prior manual init reused, one earlier read-only import retained separately; total actual init processes across all three trial runs7, six final matched manual/regenerated observations, no DPS iterations. Three build display smoke checks separate. No compile/WCL/DB2/DPS execution.

| Actual anonymized sample row | Observations | Selected hero | Manual effective entries/ranks | Re-import and native regeneration |
|---|---:|---|---|---|
|1|14|39 Sunfury|78/84|78/84, exact hash, PASS|
|3|3|39 Sunfury|78/84|78/84, exact hash, PASS|
|8|1|41 Frostfire|78/84|78/84, exact hash, PASS|

Three different exact output hashes; all preserve observed hero selection and non-tier entry/rank; inactive grant136441 in Sunfury,117250 in Frostfire, separately logged. Selection inferred from unique subtree activation on manual and explicit selection entry in replay. No candidate ranking or population-representativeness claim. Scope is Fire Mage exact sample and 71401; not all 26/spec/patch or gameplay legality. No change to V1117.

Final artifact16656410374, 170667 bytes, SHA256 210125cf74f84a433418d56a0fab1cf06a38d037136c3d17562cf4480dd80648, receipt SHA caf2167414646207794eef1f968f37eb13adbe96470b1b9bf2f0491200753935. Actual download verified CRC, 36 members, six proof JSONs and 24 input/generated/stdout/stderr file hash references directly checked, effective pairs match exact observed pairs. Library /SSfindout/ADDON_B_71401_PROFILE_CONVERSION_20261213.zip libfile_4dbb95a82944819180420eb8213f4018. No raw player identity/secret. Artifact is durable research evidence, not a product release.

Local actual V1117 package read (verified original ZIP SHA2699fa08adec01818b0afbec9cabe64736f17b2f273d77220ef6a830bde6daaf): all three actual generated tokens passed existing v106 user_scenario source-free test using illustrative Fire inputs with manual T3200, target334, trinkets250224/250244, main-hand oil, 3 targets, 300s, raid buffs/PI, cap50. Replacing only character.talents made remaining scenario exactly equal; v098 replace_assignments on controlled no-gear template changed only talents= line in 3/3. Actual existing functions exercised, not installed source preparation or Native DPS or complete v113 E2E. Existing single-token contract is viable without new multi-line public inputs.

Next: analyze representative full-build selection using semantic differences and all retained frequencies; do not mistake the three contrast QA rows for final candidates. Reuse already converted tokens for exact same pin/build/build signatures. Convert only selected additional actual build(s), no WCL re-query for same sample; make bounded reusable conversion path rather than retain historical one-shot artifact pins as product dependency. Then connect existing v113/v106 typed scenario and A campaign lifecycle using only talent substitution, preserving fixed inputs and existing per-case prepare/cache. User PC recovery in parallel, V1117 unchanged, no main/promotion/Project UI. 


## 2026-12-13 KST — Exact observed-group research and alternative representative proposals

User continued the representative research. New research-only integration_probes/addon_b_candidate_research.py, tests/test_addon_b_candidate_research.py and explicit one-shot v155 workflow job. Code commit27122d95a16f830c9754afad275bcc8d584fdc05, [actual run49066892969](https://github.com/degong2-code/simc-secondary-optimizer-runner/actions/runs/49066892969), job150931230642 SUCCESS, focused3/3 PASS; previous v155 offline job also SUCCESS; live-opt-in and addon-b-wcl-shape jobs SKIPPED. Exact retained WCL sample JSON SHA b62c88644691c72665f0015a5fb6950acfd25432762ca2b86e08be601d5bb068, trait source pin8a1213ee4484879044d5f045170de770d44aef7c/blob acbfd685bc82b0ac79079de9b778ed4cbbec0b37, conversion artifact16656410374 receipt caf2167414646207794eef1f968f37eb13adbe96470b1b9bf2f0491200753935 and all 24 raw hashes rechecked. No WCL API, SimC initialization, DPS, DB2 or compilation. Local direct original ZIP aggregation cross-check matched CI exact grouping; local public-source direct HTTP was unavailable (DNS), used authenticated connector and pinned CI retrieval instead.

### Representation and full retention

49/49 full exact observed builds and72/72 proxy observations retained; class signatures42, spec8, hero+selection7, joint spec+hero+selection15. Every group partitions the sample; no member loss. 81-rank row25 (canonical hash d25e460233448479294f2d441b1865cb09746dd1f32da8df242370b232bb91b7) explicitly held, not auto-padded and not used as a first candidate. Denominator remains72, eligible71. No general minimum point count derived. This tool reuses current Fire Mage pinned projection for validation, not universal 26-spec runtime. Grouping uses exact entry/rank signatures, not names; separate axes retained. Zero rank normalization is descriptive; duplicate canonical builds are blocked in this research version, future production must explicitly coalesce equivalent raw representations without double counting observations, not assume all providers identical. Within exact joint group: observed full build with largest frequency, tie by minimum weighted class L1 distance cost to other observed eligible group members, then stable canonical hash. Also report class medoid separately. No synthetic average, no fixed L1 threshold or DPS equivalence. No group frequency imputed to chosen full build. Pair distance L1 is descriptive and does not compare damage impact. New test contracts verify exact grouping/choice distinctions, order stability and hold/known conversion binding, actual-build-only and fewer candidates if insufficient. Algorithm uses bounded pairwise class distance within descriptive groups; no repeated source or SimC work per build. Research JSON includes duplicate projection views for audit (999871B uncompressed, 32453B ZIP); production should keep compact identity/group index and not replicate every audit view in runtime or UI.

| Exact joint group support | Full builds | Main contrast to anchor |
|---:|---:|---|
|29|11|dominant spec and hero signature|
|12|10|hero choice117254 Lessons in Debilitation vs134249 Explosive Potential|
|8|5|Flamestrike choice135602 vs135619|
|4|4|both of those choices|
|3|3|four-point specialization redistribution plus hero choice|
|Remaining16|16|other groups, including held and Frostfire|

Pinned sc_mage.cpp blob bfba5f6f551fa2d20be4b278b5a4d9bb660bd66d lines6142–6143/3909–3939 explicitly binds Flamestrike spell2120 or1254851 and uses corresponding spell data; do not collapse by name. Same file shows different specialization traits linked to spell/actions/buffs (e.g. Firestarter, Controlled Destruction, Heat Shimmer). Hero choice117254/134249 declarations/init observed; no DPS significance or equivalence proven. Do not independently certify every effect or assign damage weights. SimC remains authority and actual DPS comparison depends on user combat conditions.

### Two explicit research proposals, not promoted auto-selection

| Proposal | Actual full sample row IDs | Exact selected full-build observations | Distinct selected joint-group observations | Distinct selected spec-group observations | Reusable exact conversions |
|---|---|---:|---:|---:|---:|
|Joint frequency|1,6,3|19/72|49/72|63/72|2/3|
|Distinct specialization|1,3,17|18/72|40/72|66/72|2/3|

These are different descriptive objectives, not an estimated percentage of DPS coverage. Joint frequency prioritizes observed exact spec+hero group support. Distinct specialization ranks distinct exact spec signatures by eligible count, picks highest-support eligible joint group within each, then its observed representative. Both retain all other observed alternatives. For first B optimizer comparison, developer research recommendation (not user-approved universal selection policy): distinct specialization proposal 1,3,17, to keep 4-point redistribution family visible. Row1 14 exact observations, joint29/spec47, converted. Row3 3 exact observations, joint8/spec16, converted; spec choice ID differs, class swap Master of Escape/Improved Counterspell too. Row17 1 exact observation, joint3/spec3; canonical hash81c7ef15442223f39579215e5a1f65326ca5e4b949ec78614e55b45b80c23405. All three full builds of its group tied at count1; row17 minimizes within-group class distance weighted cost8 vs row14 cost10 and row22 cost14. Compared to row1: class L1=6, spec L1=8 (4 reallocated points, Fire's Ire+2/Critical Mass+2 instead of Controlled Destruction/Heat Shimmer/Firestarter/Scorch), hero L1=2. Additional choice variant in that spec family occurs twice but is separately counted (combined observed family5/72, not merged exact signatures). Row6 2 observations, joint12/spec47, identical class/spec to row1, hero choice only, not converted. Row37 1 observation, same class/hero as row1 and Flamestrike choice changed; class medoid of row3's joint group, useful controlled observed contrast, not same full build as row3. Row8 Frostfire singleton (1/72), converted, available as observed alternative not population representative. Do not replace user settings, force a rare hero quota or hide source uncertainty. User can review/select, show exact counts and groups separately; final representative admission not performed.

Final artifact16655999127 ZIP32453B SHA d1a00dd83c02c0cabb367d4bd464d95b1e161b4eb46ea782ca9277a2538b208f, report.json SHA 4a635e2512c2057137ee0fd0fe8771f101259ce2e4ac3cca1e348c1fc7ae1fcc. Actual downloaded ZIP CRC, original raw pairs/counts49/49, each axis group membership49/49 and observations72/72 independently checked locally. Personal Library /SSfindout/ADDON_B_71401_CANDIDATE_RESEARCH_20261213.zip libfile_6d27c51e62c08191abb5b93cd5d7df5e. Prior converted rows1/3/8 bound to exact canonical signatures + same binary/build/pin/receipt. No new Native or user data; no production change.

Next: build bounded reusable installed-CLI exact-entry-to-hash conversion path without historical artifact pins or duplicate serializer. Use existing verified initialization method, version/binary/build/entry signature identity, atomic cache/checkpoint and explicit source failure; avoid per-candidate source downloads and existing validated conversions repeated. First research proposal requires only one additional exact observed row17 conversion; keep row6/37/8 available for alternative comparison; do not treat proposal as permanent default or start DPS automatically. Then integrate minimal B-only planner using existing v113/v106 and existing Addon A campaign lifecycle, with full fixed settings and existing per-candidate prepare/admission. No promotion or new ZIP. Actual PC recovery/ordinary and A E2E remain parallel.
