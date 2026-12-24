# Project status — 23 December 2026

Latest completed study — [V7](../reports/frozen-v7-2026-12-23/REPORT.md) resolves 2/8 fresh issues with all eight controls valid. Structured edits produce eight patches, but reproduction checks withhold every proposal. Two patches break five designated existing checks. Median generation and verification is 129.235 seconds with $0 paid API cost. Seven cohorts retain 41 distinct attempts. Human acceptance and general reliability remain unmeasured. Earlier results below remain historical.

The controlled App engineering milestone is implemented and deployed. The broader goal of a dependable general software-repair agent is not complete. V6 adds 15 fresh SymPy cases with all controls healthy, one designated resolution, and zero proposals clearing the automatic review gate. The passing issue contained a suggested fix. The research previously recorded four official local-model resolutions across the V3–V5 cohorts, with an additional-contract failure in one older proposal and a separately tested assistant-authored correction, alongside retained failures and evaluator-control limits. General reliability and independent human acceptance remain open.

- Live demonstration: https://patchpilot-chava-sai.vercel.app/
- Full source: https://github.com/Chava-Sai/patchpilot
- Completion audit: https://patchpilot-chava-sai.vercel.app/project-status.html
- Repair quality: reports/REPAIR_QUALITY.md
- Historical baseline: reports/swebench-2026-12-11/REPORT.md

## Completed and verified

| Deliverable | Evidence |
| --- | --- |
| Installable private GitHub App and sample | Selected-repository installation; real signed production webhook |
| Container repair path | Local Ollama → Kubernetes; original reproduction failure, passing baseline and candidate checks |
| Human-controlled delivery | Draft-only PR; exact-source Check run and line annotation; unmerged |
| Recovery | Durable cancellation, heartbeat leases, single-worker lock and explicit audited recovery |
| Traces | OTLP JSON export received by local Jaeger with five linked spans |
| Deployment | Free Vercel frontend/receiver; supervised macOS login worker |
| Source and CI | Public source, credential scan, pinned CI actions and verified hosted workflow |
| Timing | 52.393 s from issue creation to completion, including delivery and queue time. Repair execution took 16.264 s. |
| Research artifacts | Seven frozen cohorts covering 41 issues, model digest/configuration, official evaluator, baseline/positive controls, retained failures and literature context |
| Review preparation | Owner review sheet and separate AI technical review; no fabricated human judgments |

## What remains a real limitation

1. Earlier frozen cohorts produced 0/4 and 0/2 usable patches. V3 now produces four candidates and resolves 1/4 real issues; one failed candidate introduces regressions. The successful pytest patch preserves 114 designated existing tests. The refined policy resolves 2/4 in the separate issue-disjoint V4 cohort, with no detected introduced failures in its designated existing tests. V5 records 1/4 with 3/4 original reference controls fully passing; a separate dependency diagnostic restores the failed reference control without repairing the unchanged model candidate. All 18 attempts remain recorded. Extra contracts reject the original geometry proposal; the assistant-authored revision passes the official checks plus 26 added coordinate checks and does not count as another frozen model success. Small public cohorts do not establish dependable general repair or causally identify a model/policy improvement.
2. Historical Requests tests exhibit certificate/environment failures even for reference fixes. Evaluator controls must be healthy before a comparative accuracy claim. See the report's control outcomes. The V5 namespace dependency issue is diagnosed separately; original frozen grades are never replaced.
3. Human acceptance is unmeasured. The owner delegated decisions to the assistant; an assistant review is not a human study. There are zero human-reviewed patches.
4. Local inference API spend is $0. Hardware and electricity attribution are unknown; resource proxies are recorded, not called total cost.
5. The login worker requires an awake connected Mac. Vercel does not run Ollama or Kubernetes. No always-on cloud host or paid service was provisioned.
6. Production execution remains a controlled single-module contract. General hostile repositories, public multi-user compute and arbitrary installation scope remain disabled.

The original research idea of adaptive verification remains a hypothesis. This implementation supplies a reproducible baseline and evidence pipeline; it does not establish novelty or the policy's benefit.

## Source map

React/TypeScript:frontend/src. Python pipeline/App/operations:patchpilot. Production receiver:deploy/vercel. Isolation/RBAC:deploy. Setup/evaluation/operation tools:scripts. Tests:tests. Reports:reports. Private keys, SQLite, controller credentials and raw private repository records stay in ignored local files.

## Hardening verified on 12 December

75 Python tests and hosted CI pass for strict output completion, review gates, bounded source loading/context, cross-file evidence, atomic model-request journals, canonical-data audits and candidate seals. Extra contracts run in network-disabled resource-limited containers. They find a regression missed by the official suite, reinforcing the need for broader verification and independent review.


## Workbench release

The [repair inspector](https://patchpilot-chava-sai.vercel.app/) presents the twelve generated proposals, their exact source changes and designated tests. Six earlier attempts produced no usable edit. The [container checks](../reports/controlled-model-checks/README.md) exercise the stricter model response validation on three known examples. They leave all frozen research results unchanged. See the [verification record](../reports/WORKBENCH_RELEASE.md).

## Paired verification release

[V6](../reports/adaptive-v6-2026-12-23/REPORT.md) is complete with sealed candidates, pre-grading decisions, canonical controls, paired metrics and all outcomes. Verification did not improve resolution. [Guided development](../reports/guided-feedback-2026-12-23/REPORT.md) and [module checks](../reports/module-guard-development-2026-12-23/REPORT.md) identify concrete improvements and remaining defects. They need prospective validation in other repositories. Independent human review and general reliability remain open. The installed App continues using its controlled sample adapter.
