# Product UI — compact, action-first (user approved 2026-12-01)

The user preferred the previous four-card home mockup over the actual UI because of its concise labels, simple icons, and lack of surplus explanation. This extends the existing gamer-first policy; it is a presentation policy, not a new readiness gate.

- Obvious controls need labels, not instructional paragraphs. Four home actions use simple local icons and short titles. Show installed SimC/version/date and game build only when known.
- Use concise Korean labels, consistent field sizing, restrained gold accent and white primary text; preserve keyboard focus and responsive layout.
- Display the actual blocking condition and actionable next step at the relevant control. Preserve errors, consent, disabled reasons, unknown values, saved-result conditions, SEM/95% limitations, and explicit opt-in/opt-out.
- Keep verbose source provenance and internal status codes available in diagnostics or collapsed advanced detail. Do not suppress evidence, fake completion, change authority, or auto-run work.
- Idle home/history and completed result views need no redundant fixed guide; active/error/required optimizer guidance stays visible.
- Do not add new source, Native, cache or API activity merely to improve presentation. No unrelated runtime changes. Test meaningful behavior, not redundant wording assertions.
