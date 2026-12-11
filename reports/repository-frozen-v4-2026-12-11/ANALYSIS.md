# Follow-up repair analysis

The policy/runner at commit `f851991` match this manifest's frozen hashes. V4 uses new issue IDs, not held-out repositories; see PROTOCOL_NOTE.md. All four candidates were sealed before model grading. No candidate was repaired with official test feedback or retried as fresh evidence.

- **sympy-23262: resolved.** The generated change adds the required trailing comma when rendering a one-element tuple through the lambdify string helper. The official issue test and 61 designated existing-behavior tests pass. A source-only review requested a correction before the final candidate was sealed; this is part of the declared call budget, not a retry against official tests.
- **sympy-22714: resolved.** A coordinate validation check ran even when evaluation was disabled. The generated change respects the existing evaluate flag. The official issue test and all 11 designated existing-behavior tests pass. This candidate also passed through the declared source-only review/revision step.
- **pytest-7490: unresolved.** Updating an attribute of an already-attached marker did not fix the stale xfail decision in the failure-handling path. Both designated issue tests remain failing. Passing existing tests does not make this a working repair.
- **pytest-8365: unresolved.** The candidate handled a domain-qualified username by keeping its final component, but did not satisfy the full illegal-character/path handling expected by the issue tests. This is a partial proposed repair and is rejected as an official resolution.

Deeper context and AI review produced useful repairs in this small cohort, but also approved two incomplete ones. The difference between V3's 1/4 and V4's 2/4 is descriptive: tasks, sampling and policy changed together, with no paired randomized ablation. It does not prove a causal quality increase or a general 50% repair rate. Independent human acceptance remains unmeasured, and none of these candidates was merged.
