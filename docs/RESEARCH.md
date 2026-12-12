# Research protocol: verification under a fixed budget

Research question: under a fixed resource budget, when does additional verification improve the quality of patches submitted for human review?

This repository is an engineering baseline. It does not claim a novel repair algorithm. Generated-test repair and agent verification have prior work; conduct a source-checked literature review before claiming novelty.

## Current evidence

`python3 -m patchpilot benchmark` runs 3 public educational fixtures with 3 scripted strategies each. It exercises pipeline correctness and failure reporting. It is not a held-out AI benchmark. Its scripts and reference fixes are visible in the repository. Do not describe its success fraction as AI accuracy, human acceptance, or SWE-bench performance. The report explicitly labels this limitation.

The real local-model development pilot is reported in [PILOT.md](../reports/PILOT.md): 3/3 tasks passed finite checks, 0/3 detected regressions, 1.609 s median, no human reviews, zero API spend, unmeasured compute cost. These known development tasks are not held out. A separate real sample GitHub issue passed Kubernetes verification and produced a draft PR with review pending.

## Planned controlled experiment

1. Pin a SWE-bench dataset revision, official harness revision, base commits, container digests, task IDs, model version, model digest, generation settings, and resource budget.
2. Choose development issues separately. Freeze evaluation IDs and eligibility criteria before experiments. Publish exclusions and environment failures.
3. Compare a simple agent, always-on extra verification, and an experimental policy deciding when additional checks are useful. Keep model and budget caps comparable. Choose thresholds only on development tasks.
4. Hide reference fixes and evaluation-only tests from the agent. No final-evaluation feedback may guide another attempt. Public benchmark exposure in model training remains an acknowledged uncertainty.
5. Use paired task comparisons, predeclared repeat counts, uncertainty intervals, and failure categories. Report small samples as exploratory.
6. Conduct independent human review with a written rubric. Distinguish simulated local reviews from maintainer acceptance. Keep unanswered reviews visible.

## Metrics

- Resolution: official evaluation successes / all frozen eligible issues, including unsuccessful and failed attempts in the denominator.
- Regression: candidates breaking previously passing checks / evaluable candidates; report unevaluable counts separately.
- Human acceptance: accepted / reviewed, plus pending counts and reviewer identity categories.
- Completion time: receipt to terminal state, including queue and startup time. Report all-attempt and successful-attempt medians, plus timeouts.
- Cost: model plus attributable execution cost / attempted issues. Local API spend can be zero; compute cost is unknown until measured. Add energy/resource proxies and total experiment cost.
- Coverage: fraction of tasks producing a reviewable patch. A system that abstains on everything cannot win through acceptance rate alone.

## Portfolio claims

Current defensible claim: built a local software-repair verification workbench with persistent evidence, regression rejection, signed webhook intake, and container execution adapters.

Only after measurement: add the number of held-out issues attempted, resolution outcomes, confidence intervals, reviewer results, runtime, and costs. The public evidence site and controlled private GitHub App are deployed. Do not claim arbitrary repository support, secure multi-tenancy, an always-on cloud worker, or SWE-bench performance. Kubernetes execution and enforced egress isolation are verified for the supported sample; see the deployment and network-policy evidence.

## Completed frozen baseline

The four-issue study is in reports/swebench-2026-12-11/REPORT.md. It records 0/4 valid model patches, official empty-prediction handling, a 0/4 unchanged-behavior control and 2/4 reference-control resolution. Failed certificate/environment controls prevent a clean comparative accuracy claim. Model outputs were not repaired or retried against the same evaluation tasks. The literature context is in LITERATURE_REVIEW.md. A separate two-issue Flask follow-up was frozen before 7B inference; its protocol is retained under reports/flask-frozen-v2-2026-12-11. The adaptive-verification-policy experiment above is still proposed.

## Repository repair quality follow-up

The [quality report](../reports/REPAIR_QUALITY.md) retains all cohorts and explains the transition from zero usable outputs to an officially resolved upstream issue. V3 resolves 1/4 attempts with all four reference environments healthy; its successful pytest patch preserves 114 designated existing tests. One failed candidate introduces regressions, so success coverage and regression coverage are reported separately. The V4 policy adds source-guided localization refinement, local dependency context and a bounded source-only review. V4 resolves 2/4 with 0/4 candidates introducing detected failures in designated existing tests; all four reference controls pass and unchanged-code controls resolve none. Its fresh issue IDs are disjoint; its repositories are not held out. All 14 attempts across the four differing cohorts remain retained, with three official resolutions. See [reproduction and input boundaries](REPOSITORY_REPAIR.md). Successive cohort testing is adaptive stopping, not an unbiased broad benchmark score. Independent human acceptance remains unmeasured.

## V5 and additional-contract findings — 12 December 2026

V5 freezes four different issue IDs and resolves one under the official grader. Only three original reference controls fully pass; the comparison is therefore limited. An independent compatibility image changes only setuptools from 80.9.0 to 80.8.0 and restores the failing namespace-package reference control, while the same sealed model candidate remains unresolved. Original V5 grades remain unchanged.

There are now 18 fresh attempts across the five differing cohorts and four official model resolutions. Additional post-hoc contracts reject the older geometry proposal for allowing imaginary coordinates with evaluation disabled. A separate assistant-authored revision passes the official issue test, 11 designated existing tests and 26 additional coordinate probes. This is development feedback, not another fresh local-model success or human acceptance. The other three official passing proposals pass the selected added probes. All outcomes, source programs and dispositions are retained in the quality report.
