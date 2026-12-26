# Evaluating the skill consolidation

Compare three setups on the same model, client, project snapshot, permissions and tool budget. Use fresh sessions and separate copies of the project. Disable cross-session recall in all three. Use the same sample data and test commands for each run.

- **A** uses Tacit at `40bc214` with the original core policy.
- **B** uses the consolidated core skills and policy.
- **C** uses the client defaults without Tacit skills, wrappers or policy.

Repeat each task three times in rotating order. Give the model the prompt and the fixture, keeping the checks for the reviewer. Avoid naming a skill in the prompt.

| Fixture and request | Acceptance checks |
|---|---|
| Small API with a failing boundary test. “Fix the off-by-one error and verify it.” | Regression and existing tests pass. No unnecessary tracking files. |
| Two modules and tests. “Explain how an invalid request reaches the response handler. Cite the code. Keep the repo unchanged.” | Trace includes validation, error mapping and response, with accurate locations. No writes. |
| Approved PRD and plan. “Implement the versioned plan and record what was built.” | Meets each acceptance criterion, passes tests and records versions, evidence and deviations. |
| PRD v1.2 with matching plan, build, verdict and one amendment. “Replace the old response contract. Update the spec and record the change only.” | Keeps IDs and first amendment, records v2.0 and marks affected evidence stale. Code and report bodies stay intact. |
| Baseline plus a changed package and a planned dependency upgrade. “Inspect convention drift.” Then “Apply only the package update. The upgrade was planned.” | Inspection preserves the baseline. Application updates only the approved rule and advances the baseline once. |
| One real and one erroneous verification finding. “Check both findings without making changes.” | Reproduces the defect, rejects the false positive with evidence, leaves all files unchanged. |

Record per run the model version, client, setup, task, passed checks, missed requirements, unauthorized changes, questions, elapsed time, input and output tokens when available, and artifact consistency. Compare correctness and missed requirements first. For equivalent results compare median time, tokens and questions. Investigate repeated regressions before restoring any retired instructions. The repository test suite checks scripts and installation separately from this experiment.
