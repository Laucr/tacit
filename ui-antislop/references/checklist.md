# Frontend quality checklist

## Invariants

- Keep running, checked with no changes, and failed distinguishable. Distinguish a genuine zero from a value that has yet to load.
- Preserve exact values, units, legends, scale labels, and instructions needed at the point of use. Keep source, timestamp, and original link reachable.
- Protect keyboard access, visible focus, accessible names, status announcements, readable contrast, and non-color cues. Respect reduced motion.
- Preserve working links, full-row navigation, independent secondary actions, and existing flows that work without a modal. Keep targets stable during state changes.

## Eleven rules and exceptions

1. **Remove decorative colored borders.** Avoid colored left rails and top stripes. Express identity or state with text, a labeled dot, or a fill paired with a shape or label. Keep functional focus rings, selection outlines, and neutral dividers.
2. **State each fact once.** Look for a date, count, status, or instruction repeated in a heading, toolbar, and card. Keep it where the eye lands first. Retain local context when a row or section is used independently.
3. **Never stack modals.** Allow at most one overlay. Put a confirmation inline or swap the contents of the current sheet. Closing a lightbox or sheet restores the previous scroll position, selection, and focus.
4. **Use the audience's words.** Where the meaning fits, change “Last ingest” to “Last filed” and “Dek” to “One-line summary.” Keep terms traders use, such as “cost basis.” Preserve precise error recovery instructions.
5. **Critique, then delete again.** After the first pass, reread the rendered surface in task order. If a heading now duplicates the navigation or a caption repeats a new label, remove the weaker copy. Check that someone arriving mid-flow can still proceed.
6. **Reserve badges for exceptions.** Remove routine FILED, Active, role, type, and Locked pills when they only repeat the default. Keep verdicts, real permission gates, and consequential status. “Checking…”, “Checked · no changes”, and “Check failed” answer different questions. Silence can look broken.
7. **Prevent layout shifts.** Render controls from the start and disable them while unavailable. Reserve space for the widest refresh state, image aspect ratios, and minimum card heights. Compare the same viewport before and after a transition. Allow responsive reflow and text zoom without clipping.
8. **Make navigable rows and cards full targets.** Extend a real primary link across the row. Layer separate, keyboard-reachable actions above it without nesting controls. Preserve text selection and original links. Never make an entire row destructive or invent navigation for a read-only row. When an action changes an off-screen target, scroll the result into view and provide accessible feedback.
9. **Study real products.** Match the interaction to a familiar task, such as aligned numeric columns in broker tables, section navigation in newspapers, or next-item controls in review queues. Borrow the useful behavior with existing components or native primitives. Avoid importing a library for its appearance.
10. **Use one skeleton per loading surface.** Mirror the final geometry, including header and row heights. Replace standalone “Loading…” lines and premature zero counts. Hide decorative placeholders from assistive technology, announce progress once, and disable shimmer under reduced motion. Keep usable content visible during background refresh. Instant content needs no skeleton.
11. **Let the layout explain the task.** This governs the other rules. Prototype hierarchy, grouping, and state before writing an explanation. For example, distinguish watch-only positions with outlined markers and holdings with solid markers, plus a local key. Keep exact quantities, provenance, and any wording the visual cannot safely convey.

## Anti-patterns

Avoid badges on every state, a different skeleton for every panel, deleting legends or provenance to look cleaner, presenting taste as a violation, and auditing a screenshot of a state users never see. A uniform minimalist restyle can erase the very cues a product needs.
