# Project status — 11 December 2026

The controlled App engineering milestone is implemented and deployed. The broader goal of a dependable general software-repair agent is not complete. The research now includes three official real-issue resolutions across the V3 and V4 cohorts, alongside retained failures and evaluator-control limits. General reliability and independent human acceptance remain open.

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
| Timing | Fresh issue:52.393s from issue creation to terminal, including delivery/queue;16.264s repair execution |
| Research artifacts | Frozen four-issue selection, model digest/configuration, official evaluator, baseline/positive controls, retained failures and literature context |
| Review preparation | Owner review sheet and separate AI technical review; no fabricated human judgments |

## What remains a real limitation

1. Earlier frozen cohorts produced 0/4 and 0/2 usable patches. V3 now produces four candidates and resolves 1/4 real issues; one failed candidate introduces regressions. The successful pytest patch preserves 114 designated existing tests. The refined policy resolves 2/4 in the separate issue-disjoint V4 cohort, with no detected introduced failures in its designated existing tests. All 14 attempts across all cohorts remain recorded. Small public cohorts do not establish dependable general repair or causally identify a model/policy improvement.
2. Historical Requests tests exhibit certificate/environment failures even for reference fixes. Evaluator controls must be healthy before a comparative accuracy claim. See the report's control outcomes.
3. Human acceptance is unmeasured. The owner delegated decisions to the assistant; an assistant review is not a human study. There are zero human-reviewed patches.
4. Local inference API spend is$0. Hardware and electricity attribution are unknown; resource proxies are recorded, not called total cost.
5. The login worker requires an awake connected Mac. Vercel does not run Ollama or Kubernetes. No always-on cloud host or paid service was provisioned.
6. Production execution remains a controlled single-module contract. General hostile repositories, public multi-user compute and arbitrary installation scope remain disabled.

The original research idea of adaptive verification remains a hypothesis. This implementation supplies a reproducible baseline and evidence pipeline; it does not establish novelty or the policy's benefit.

## Source map

React/TypeScript:frontend/src. Python pipeline/App/operations:patchpilot. Production receiver:deploy/vercel. Isolation/RBAC:deploy. Setup/evaluation/operation tools:scripts. Tests:tests. Reports:reports. Private keys, SQLite, controller credentials and raw private repository records stay in ignored local files.
