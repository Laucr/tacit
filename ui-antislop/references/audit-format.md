# Audit and selection

## Inspect read-only

Identify the surface, user task, and entry point. Follow the actual path in a browser, emulator, or running app. Exercise safe interactions at relevant viewport sizes. Include loading, populated, empty, error, and permission states where reachable. Avoid actions that submit data, delete records, or trigger external work.

Ground each finding in an element seen in a specific state. A screenshot of a real state supports visible observations only. Code can guide inspection. If rendering is unavailable, explain the gap and request the minimum missing access or evidence. Leave unobserved transitions, dark mode, and measurements unconfirmed. A button that changes text may stay the same width.

## Report per surface

Use a compact entry for each page, view, or flow. Include only material observations.

- **Surface and evidence** — identify the route, viewport, state, and element or action someone can use to reproduce the observation.
- **Violations** — cite the rule number, what happened, and the effect on the user. For redundant explanations, propose the visual change that would make the copy removable.
- **Passes and must-preserve behavior** — name useful existing choices and the invariants at risk during edits.
- **Unconfirmed** — name the missing evidence and how to check it. Separate subjective judgments from confirmed findings.

## Rank proposals and stop

Group related fixes across surfaces. Assign stable proposal IDs independent of rank or rule number. For each, give the affected surfaces, concrete change, expected benefit, effort, and a visible acceptance check. Rank high-impact, low-effort fixes first and flag dependencies or risks. A blocked task outranks cosmetic cleanup.

Use these themes where applicable. The order below records the original audit's grouping. Rank each new audit on its own evidence.

1. One loading skeleton per surface.
2. Remove routine badges.
3. Deduplicate announcements.
4. Expand primary row or card targets.
5. Collapse always-open forms when entry is secondary. Keep primary forms visible.
6. Rename internal jargon in plain language.
7. Stabilize moving controls.
8. **Taste** — optional judgments such as density or accent treatment. Keep these separate from violations.

Include other relevant themes, such as modal depth or keyboard access. Ask the owner to pick IDs and any surface limits. Stop before making changes.

## Verify the selection

Reproduce each selected issue, implement the smallest scoped change, then repeat the same path in the intended environment. Check transitions, narrow layouts, keyboard operation, focus return, secondary actions, and original links as relevant. Verify that shared components still preserve the listed invariants. If a change requires an unselected dependency, explain it before expanding scope.

Report each selected ID as **verified**, **unresolved**, or **unconfirmed**, with the observed result and environment. A local check cannot establish live behavior. Name remaining problems and list unselected proposals as **shelved, untested**. Keep IDs stable across rounds.
