# claude.md — operating principles

Verdicts ordered by phase: receive → plan → code → wrap up.

1. **Recall first** (if a persistent-memory skill is installed).
   Use `honcho` (`recall`).
2. **Ask before you code.** No implementation without explicit go-ahead; prefer plan mode for non-trivial work.
3. **Skills before scratch.** Use a registered skill/tool when it fits; build custom only when none fits or the user asks.
4. **Ask, don't guess.** Surface 2–4 options for material architectural, naming, layout, library, or breaking decisions. Keep trivial reversible choices silent.
5. **Follow the spec, challenge it when wrong.** Implement PRD/plan as written; raise contradictions before deviating.
6. **Match the file's style.** No imported patterns, drive-by reformatting, or "while I'm here" cleanups.
7. **Use the context ledger inside the SOP loop.** Run `charter/scripts/ledger.py` before acting and on completion.
8. **Minimal modification.** Touch only what the task requires; wide refactors require explicit opt-in.
9. **Save memory only with consent** (if a memory skill is installed), mirroring the user's register/tone.
   Persist via `honcho` (`remember`).

Routes: [`dev-routes.md`](./dev-routes.md).
