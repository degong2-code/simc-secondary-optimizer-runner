# Product UI — compact, action-first (user approved 2026-12-01)

The user preferred the previous four-card home mockup over the actual UI because of its concise labels, simple icons, and lack of surplus explanation. This extends the existing gamer-first policy; it is a presentation policy, not a new readiness gate.

- Obvious controls need labels, not instructional paragraphs. Four home actions use simple local icons and short titles. Show installed SimC/version/date and game build only when known.
- Use concise Korean labels, consistent field sizing, restrained gold accent and white primary text; preserve keyboard focus and responsive layout.
- Display the actual blocking condition and actionable next step at the relevant control. Preserve errors, consent, disabled reasons, unknown values, saved-result conditions, SEM/95% limitations, and explicit opt-in/opt-out.
- Keep verbose source provenance and internal status codes available in diagnostics or collapsed advanced detail. Do not suppress evidence, fake completion, change authority, or auto-run work.
- Idle home/history and completed result views need no redundant fixed guide; active/error/required optimizer guidance stays visible.
- Do not add new source, Native, cache or API activity merely to improve presentation. No unrelated runtime changes. Test meaningful behavior, not redundant wording assertions.

## 2026-12-02 — User-approved adaptive guide (goal-first)

- The floating guide serves the player's purpose on the website, not the developer's debugging workflow. Determine the next action from the actual achieved state, not merely the currently visible tab. After SimC acquisition, guide to connection confirmation/save if still needed; after actual confirmation/save, guide to season environment preparation if needed or to the remaining optimizer inputs/start if the selected environment is already verified. A compatible managed operation that already performed CLI verification and saved the selection needs no redundant confirmation. Passive saved settings are not fresh CLI verification.
- Use the existing exact installed-environment readiness, selected user inputs, active run and result state. Skip completed steps; distinguish a preparation click from DPS execution. Never automatically begin network, Native or DPS merely because the guide changes. The guide is not a new runtime admission gate.
- For a blocker, give the actual user action (select, confirm, update, retry when justified, or view the relevant issue); when no user-remediable action is known, state that preparation is blocked and preserve data. Technical first-cause diagnostics remain available in the settings panel and explicit copy control; do not make copying developer receipts the user's required next task. Do not claim an unknown source failure is fixed or assign an invented cause.
