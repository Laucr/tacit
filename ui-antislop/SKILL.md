---
name: ui-antislop
description: Build, refine, or audit frontend interfaces for visual hierarchy, clarity, accessibility, and interaction quality across frameworks and design systems. Apply during UI implementation, when asked to review a rendered interface or remove generic AI styling, or when implementing selected audit fixes.
---

# UI Antislop

Start with what the user came to do. What should they notice first, what can they do next, and how will they know it worked? For each explainer, ask **what visual change would make this text unnecessary?** Keep words that carry essential meaning. Preserve the product's identity, whether it is a dense trading terminal or an expressive editorial page.

Read the [eleven rules and exceptions](references/checklist.md) for the work at hand. Protect the invariants first. Apply the rules in context and label subjective choices as taste.

## Choose the mode from the request

Use `/ui-antislop` in Claude or Antigravity and `$ui-antislop` in Codex. Natural-language requests work too.

- **Build** — `build a portfolio dashboard` or a scoped UI edit. Apply the checklist within the requested work. Reuse the project's components and conventions. Prototype the important states in the actual layout. Check the primary task at relevant screen sizes, including keyboard access where supported, then make a second pass for unnecessary elements. Say which states you could not render or verify. Avoid opening a separate audit or redesigning unrelated surfaces.
- **Audit** — `audit the checkout flow`. Inspect read-only and follow the [audit format](references/audit-format.md). Report observations, protections, and ranked proposals. Stop for the owner's selection. For an open-ended critique or an unclear request to improve an existing live surface, start here.
- **Fix** — `fix 1, 3, 5`. Match the selection to the prior proposals and affected surfaces. Resolve ambiguous IDs before editing. Implement exactly the selected scope and use the [verification steps](references/audit-format.md#verify-the-selection). Leave the rest shelved and untested.

Never edit a live surface or install anything without the owner's explicit selection and authorization for that action. A local prototype or audit request gives no permission to deploy. A specific change already requested by the owner counts as a selection for that scope. Never infer a selection from an example in this skill.

See the [six-space example](references/worked-example.md) for a multi-round audit and selection.
