# Design Lab141 — direct integer pair-transfer optimization of existing cubic model (2026-12-14 KST)

User directs continuation after Lab140. Main HEAD7d91191f28a439538b88450ca652d68f35e00de8 checked; isolated research branch base cc672a30b6d8bf4246188e64c4f34a72692ccfaa. Prior IDEA-006 local-fit negative evidence retained: reuse existing v312/Lab135 global cubic feature basis, SEM weighting and degree-dependent ridge, no separate local model or second DPS engine. No change to production/default/main/immutable/Project UI, cache, environment, compile, WCL or Native. 

## Exact retrospective inputs
Four original archives reopened, outer SHA and CRC PASS, 896/896 raw JSON2 SHA, actual mean/SEM/sample/iterations/full integer seed, CHMV feasibility, distinct64 seeds per arm checked:
- Fire craft-change Lab135 artifact16720763671,192 rows, SHA c7e671e181716ff8bf62915a5ee4d836f902b0814d9d422d4cf3bcedb3091555.
- Shadow Lab137 artifact16722371436,256 rows, SHA ca26011b388b30a48d35d8771fc253a3acc33e9069d17bc05f9910bfe54bed26.
- Fury Lab137 artifact16722930230,256 rows, SHA 9fd92aee6f776e82c6db3f1fc5e767320004bedb5e12f7b26f4414885222ca14.
- Fire craft+trinket Lab136 artifact16722180388,192 rows, SHA 58f03ee9935158f4a648196097234cc17de329996ceb739a3f482ae6aff090ab.
All same 71423 revision801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e. B3107; Fire lower0/0/0/165, Shadow/Fury lower0 all, upper1864 each. Shadow/Fury diagnostic manual injection and original upstream reference profile, trinket static unclassified, not installed representative official G/J/F/O/T. No absolute DPS comparison across specs.

## Method and contract
Use only actual completed prefix24 or40 of each existing cubic24 arm, eight stages. Fit exact equivalent 20-term degree<=3 v312 normalized first3 coordinates, ridge (1e-8,1e-4,5e-4,1e-3), clipped SEM weight, centered/10000 scale. Baseline is top model-ranked candidates among the actual subsequent 16 proposals, not claimed best of every possible candidate in the old pool. Starts: up to4 highest measured prefix vectors spatially separated half-L1 >= .035 B, plus top8 predicted among already selected upcoming proposal coordinates (coordinates only, future DPS never used), at most12 starts. For each start consider six undirected stat pairs with signed transfer. Feasible integer step interval from exact lower/upper; substitute normalized t into global cubic to get univariate degree<=3 polynomial, enumerate endpoints, zero and floor/ceil of real roots of derivative, choose best. Greedy best improving pair at each of up to8 passes (one stage reached cap). Dedup resulting unseen points. Compare model predictions only, not actual simulated new points. No global maximization proof: coordinate-wise ascent with finite starts/pass cap, numeric tolerances. Pure Python helper, NumPy used offline fit only. 100 deterministic random feasible small B50 starting/coefficients examples x6 pair moves, exhaustive integer step direct comparison 600/600 at1e-10 tolerance; synthetic math contract, not empirical performance. 

## Results
|profile|prefix|distinct unseen direct|baseline highest predicted DPS|direct highest predicted DPS|predicted delta|nearest actual confirm distance direct|
|---|---:|---:|---:|---:|---:|---:|
|Fire craft|24|1|188500 (rounded)|188538|37.332|102|
|Fire craft|40|1|188854|188871|17.891|96|
|Shadow|24|3|223265|223292|26.823|12|
|Shadow|40|1|224159|224161|1.588|12|
|Fury|24|1|238287|238295|8.841|53|
|Fury|40|1|238738|238784|45.108|34|
|Fire craft+trinket|24|1|186654|186662|7.527|34|
|Fire craft+trinket|40|1|187549|187554|4.873|34|

Median predicted improvement13.366 DPS, max45.108, relative range0.000708–0.019805%; local helper wall median70.777ms (36.9–102.7ms, local machine only, excludes model fit/Native). Seven of eight stages yield only one distinct unseen direct target from multiple starts, one yields3; ten distinct stage proposals total. ZERO exact matches to unobserved historic scout or confirm target for those ten. Thus no measured actual DPS at those targets. Nearest heldout confirmation (all confirm coordinates excluded if in fit prefix; first lexicographic arm then chronological record, not cherry-picked replicate) is distance-only descriptive proxy, not direct target measurement. For best predicted target at each stage, nearest actual confirmed regret vs best available confirmation ties baseline4/8 and worsens4/8; no improvement. Nearest confirms12–102 rating half-L1, nearest fit point21–349. Underlying model and selected sparse measurement noise may exceed predicted differences; do not infer actual improvement/decline or nominal95 significance from these estimates. 
Local analysis files: lab141_cubic_direction.py 2472 bytes SHA53ad58a239f0d075f72a306f66196e82df7c8cda1d8ed6ba0e27b2ea76262faf; lab141_screen.py 5366 bytes SHA e547cc1eb7a64ac5d3ec4c15ea42c3eb3c9de48199c24a447f08f8e49a29625a; lab141_screen_receipt.json 26078 bytes SHA6a8d2412716459631742b35370571fcf4b9b768f55fb615cfd7909aa94c40f9b. Actual local run success, no new CI/Actions. Files delivered locally; this note provides exact reproduction procedure and durable result. 

## Disposition and next research
HOLD direct maximizer as replacement or significant quota-consuming method. Existing discrete cubic proposals already near fitted peaks, large model improvements absent in this screen, convergence collapses diversity; no reason for immediate new Native batch solely to test 1–45 predicted DPS improvement. Possible cheap one-candidate fine-stage option only if future measured evidence of systematic pool gaps. No broad claim all direct methods or gradients fail. Keep cubic24 Maximin initial and current measured anchors. Next distinct research: adaptive batch size based on completed measured prefix and model stability/observed improvement (not new local model, not prior v303 radius allocation or variable-N). Preserve 64 logical, 56 scout/8 confirm and5696 requested iterations initially; compare fixed24/16/16/8 against adaptive wave boundaries, with controls and exact shared prefix where possible, preserve fine exploration. Screen historical prefix stability first, then minimal prospective multi-spec comparison if justified; separate logical/physical reuse and actual wall. No policy promotion. Main owns normal product integration.
