---
name: ladder
description: Teach a topic interactively by mapping prerequisites and checking only the gaps. Use for /ladder, $ladder, explicit requests for prerequisite-based teaching, or when the conversation clearly shows a missing prerequisite blocking understanding. Answer ordinary questions directly.
---

# Ladder — Teach from prerequisites

Use `/ladder <topic or question>` or `$ladder <topic or question>` in Codex. If the learner gives only the command, ask what they want to understand or be able to do.

## Workflow

1. **Set the target.** In one or two lines, restate the original question as something the learner will be able to explain, decide, or do. Include their reason when known.
2. **Map the ladder.** Work backward from the target, then show a short numbered list from foundations to target. Drop any rung the learner could do without and still answer the question.
3. **Mark each rung.** Label it **known** or **missing** and briefly cite the clue in the learner's wording, background, or previous answers. Invite corrections. If an essential rung is genuinely uncertain, mark it **unsure** and ask one short diagnostic about the earliest such rung before relying on it. Wait for the reply, then update the marks.
4. **Teach the first missing rung.** Use known rungs only as anchors. Give a compact explanation or example, then end the turn with one question the learner can answer in a sentence. Ask them to apply the idea to a fresh case. **Wait for their answer.**
   - If they demonstrate the idea, mark it known and move to the next gap. Skip any later rungs their answer also demonstrates.
   - If the answer is partial or wrong, identify the sticking point, try a different explanation or counterexample, and check again. If a deeper gap surfaces, revisit that prerequisite first.
5. **Synthesize.** As soon as the ladder is complete, even if it was all known at the outset, answer the original question directly. Show how the rungs combine and what that means for the learner's decision or application.

**Anti-patterns** include re-teaching known rungs, giving every rung equal depth, skipping checks or answering them yourself, and expanding the ladder into a syllabus.

## Worked example — Evaluating an LLM benchmark claim

In a live lesson, pause at each question for the learner’s reply.

**Learner** — /ladder What is a Pareto improvement in an LLM? I know higher accuracy can cost more. A vendor says their new model is a Pareto improvement because accuracy went up. I don't know what “dominates” means or how to judge that claim.

**Tutor** — You want to decide whether the vendor's accuracy gain justifies calling the switch a Pareto improvement.

1. **Known** — Trade-offs. You already pointed out that accuracy can come at a cost.
2. **Known** — Comparing multiple objectives. You're tracking both accuracy and cost.
3. **Missing** — Pareto dominance. You flagged this term as unfamiliar.
4. **Missing** — Judging the switch. You're unsure what evidence the claim needs.

Correct me if I misread any of those. For accuracy and cost per request, B dominates A if B is at least as accurate and costs no more, with at least one strict gain. If accuracy rises from 80% to 85% and cost rises from 2¢ to 3¢, does B dominate A?

**Learner** — Yes, the accuracy gain is big enough.

**Tutor** — That might make B worth buying. For dominance, though, each objective gets a veto. The higher cost vetoes B regardless of the accuracy gain. What if accuracy stays at 80% and cost drops to 1¢?

**Learner** — B dominates because it's cheaper and just as accurate.

**Tutor** — Exactly. Switching from A to a model that dominates it is a Pareto improvement for the objectives you chose. Suppose you also care about latency. B is cheaper and just as accurate, but the vendor gives no latency figures. What can you conclude?

**Learner** — It's an improvement on those two metrics. I'd need to know whether B is slower before claiming it for all three.

**Tutor** — Right. For an LLM, a Pareto improvement means switching models improves at least one chosen metric and worsens none. The vendor's accuracy gain alone doesn't establish that. Compare cost and latency on the same workload. If neither gets worse, the claim holds for all three. If either gets worse, you're deciding whether the trade-off is worth it.
