# PatchPilot

Latest completed study — [V7](reports/frozen-v7-2026-12-23/REPORT.md) resolves 2/8 fresh issues with all eight controls valid. Structured edits produce eight patches, but reproduction checks withhold every proposal. Two patches break five designated existing checks. Median generation and verification is 129.235 seconds with $0 paid API cost. Seven cohorts retain 41 distinct attempts. Human acceptance and general reliability remain unmeasured. Earlier results below remain historical.

[Live demo](https://patchpilot-chava-sai.vercel.app/) · [Source](https://github.com/Chava-Sai/patchpilot) · [CI](https://github.com/Chava-Sai/patchpilot/actions/workflows/ci.yml)

![PatchPilot source and verification review](frontend/public/social-card.png)

A local AI software repair workbench: reproduce an issue, generate a patch, verify it in disposable containers, and send a draft for human review. **Never auto-merge.**

**Status: deployed controlled-sample prototype.** [Live evidence site](https://patchpilot-chava-sai.vercel.app/) and a private installed GitHub App. Vercel receives signed issues; an outbound worker on the owner’s Mac runs Ollama and Kubernetes. General-purpose repository repair remains out of scope. See [deployment and operation](docs/DEPLOYMENT.md) and [self-hosting onboarding](docs/ONBOARDING.md).

Start with the [pytest docstring fix](https://patchpilot-chava-sai.vercel.app/?run=pytest-dev__pytest-11143#workbench), then compare [a SymPy proposal that passed its benchmark](https://patchpilot-chava-sai.vercel.app/?run=sympy__sympy-22714#workbench) with [the separate correction](https://patchpilot-chava-sai.vercel.app/?run=sympy__sympy-22714&revision=assistant#workbench). An extra check caught a regression in the original. The public workbench offers 12 graded proposals and three practice repairs. The first six frozen cohorts covering 33 issues, including V6 and six earlier attempts without usable patches, are in the [research report](https://patchpilot-chava-sai.vercel.app/research-report.html).

[Project status](https://patchpilot-chava-sai.vercel.app/project-status.html) · [How it works](https://patchpilot-chava-sai.vercel.app/project-guide.html) · [Testing guide](https://patchpilot-chava-sai.vercel.app/testing-guide.html) · [Latest container runs](reports/controlled-model-checks/README.md)

## Try it

```sh
npm ci
npm run build
python3 -m patchpilot serve
```

Open **http://127.0.0.1:8765/**. Scripted demonstrations need only Python 3.11+. For genuine AI repairs, follow [setup](docs/SETUP.md) to start Ollama and the container runtime. The dashboard shows actual service status, async repair stages, diffs, test logs, trace identifiers, review decisions, and downloadable evidence.

No runtime Python packages or paid API are required for local development. The deployed receiver uses the owner’s free Vercel Hobby account. The interface uses React 19, TypeScript and Vite, with Motion interactions and Radix dialogs. Fonts are self-hosted; the interface renders real source and verification evidence. Node builds the interface and runs browser tests. Electricity, storage and hardware costs are unmeasured, not zero.

## Verified results — 10 December 2026

| Experiment | Result | Timing |
| --- | --- | --- |
| First local AI repair in Docker | Empty-average reproduction and regression checks pass | 2.379 s |
| Real GitHub issue in Kubernetes | Pinned source → local model → four disposable Jobs → draft PR | 15.679 s |
| Installed GitHub App → Vercel → Kubernetes → bot draft PR | Issue #3 produced draft PR #4; no merge | 15.157 s repair execution |
| Signed local HTTP webhook replay | Queue → GitHub source → Kubernetes repair; replay deduplicated | 14.407 s repair execution |
| Three-task educational AI pilot | 3/3 pass; 0/3 detected regressions; 0 human reviews | 1.609 s median |

These tasks were visible during development. **These are exploratory engineering results, not held-out AI accuracy or a SWE-bench score.** The pilot freezes a manifest before running, but known development tasks remain known. Timings exclude installation, downloads and human review. See the [pilot report](reports/PILOT.md) and [raw evidence](reports/pilot-2026-12-10/report.json).

Installed App demonstration: issue #3 (private sample; owner access), bot draft PR #4 (private sample; owner access). Raw evidence: [sanitized integration summary](reports/integration-summary.json).

Earlier private demonstration: sample repository (private sample; owner access), issue #1 (private sample; owner access), draft PR #2 (private sample; owner access). Human review is pending; nothing was merged.

## Architecture

```mermaid
flowchart LR
  UI[Local repair desk] --> Q[Bounded queue + SQLite records]
  W[Signed issue webhook] --> A[Allowlist + semantic deduplication]
  A --> Q
  Q --> R[Read source at pinned GitHub commit]
  R --> B[Original reproduction + regression checks]
  B --> L[Local Ollama model]
  L --> V[Candidate checks in Docker or Kubernetes Jobs]
  V --> E[Diff + logs + trace + hashes]
  E --> H[Human review]
  E --> P[Explicit draft PR action]
```

Fixtures use bundled source instead of GitHub. The model receives the issue and original source, excluding reference fixes and evaluation tests. Each attempt generates once, without automatic retries. Evaluation checks stay outside the patch. No merge endpoint exists.

## Capability boundary

| Capability | Current state |
| --- | --- |
| Local Ollama repair | Verified with qwen2.5-coder:3b, cloud mode disabled |
| Docker execution | Verified; no network, read-only mount, non-root, resource limits |
| Kubernetes Jobs | Verified on kind; non-root, no service token, deadlines, quota |
| Kubernetes egress isolation | kube-router enforcement installed; active positive-control/denial test passed |
| GitHub source and draft PR | Verified with the private App installation; bot created draft PR #4 |
| Signed webhook → repair | Real external GitHub issue delivery verified through Vercel |
| App JWT authentication | Private App registered and installed on the sample only; installation authentication verified |
| Repository support | Controlled `calculator.py` / mean-contract adapter, plus three fixtures |
| Queue | Local UI queue: eight waiting jobs; App queue: durable GitHub labels + local semantic deduplication |
| Traces | Local JSON trace/span identifiers; no OpenTelemetry exporter yet |
| CI | Python and Playwright workflow supplied; local checks executed, hosted CI not run |
| Public site / Figma | Vercel public evidence + signed webhook deployed; Mac worker private; [earlier editable Figma iteration](https://www.figma.com/design/VCcFm0LqA4aQjagehcewih?node-id=2-2) |

## Tests and experiments

```sh
python3 -m unittest discover -s tests -v
npm ci
npx playwright install chromium webkit
npm run build
npm run test:browser
npm run test:webkit
python3 -m patchpilot benchmark  # scripted validation only
python3 scripts/pilot.py --output reports/my-new-pilot  # real AI, containers required
```

The pilot refuses to overwrite an existing result directory. Browser tests use a separate database and port 8766. They do not approve real patches or write to GitHub. Tests cover stale-base refusal, draft-only publication, queue replay deduplication, local-model restrictions, reference-fix exclusion, abnormal runner exits, regression rejection, keyboard tabs, export, review states, responsive layouts and automated accessibility checks.

## Learn and extend

- [Current completion audit](docs/PROJECT_STATUS.md)
- [Latest UI verification](reports/WORKBENCH_RELEASE.md)
- [Live deployment and operation](docs/DEPLOYMENT.md)
- [Setup and restart](docs/SETUP.md)
- [Concepts, architecture, and next milestones](docs/PROJECT_GUIDE.md)
- [GitHub App activation](docs/GITHUB_APP.md)
- [Research protocol](docs/RESEARCH.md)
- [Security boundaries](docs/SECURITY.md)
- [Free primary resources](docs/RESOURCES.md)
- [UI design system](DESIGN.md)

For frontend development, run `npm run dev` alongside the Python server. Vite proxies private API calls to localhost:8765. `/?preview` shows the recorded public experience locally. To package a production update: `npm run build`, then `python3 scripts/prepare_public.py`. Deploy only `deploy/vercel`, which contains compiled public assets and the signed webhook receiver.

Application code is MIT licensed. Upstream source excerpts retain their notices under each study’s upstream-licenses directory. Instrument Sans and Instrument Serif retain their OFL licenses in `frontend/public/fonts/`. The abandoned photograph and prior visual iterations are archived under `.impeccable/archive/`. No paid design library is required.

## Operational and research evidence

The worker now supports durable cancellation, heartbeat leases, explicit audited recovery, exact-source draft Check runs and OTLP trace export. A macOS login service is available; it still requires an awake connected Mac. The [frozen real-issue study and its retained failures](reports/swebench-2026-12-11/REPORT.md) distinguish generation failures from evaluator-control problems. See [research context](docs/LITERATURE_REVIEW.md) and the [owner review sheet](reports/OWNER_REVIEW.md).

The [separately frozen 7B Flask follow-up](reports/flask-frozen-v2-2026-12-11/REPORT.md) also produced 0/2 usable model patches; both reference controls passed. These negative results constrain the general-repair claim and are retained with raw predictions. The controlled App repair path is independently verified in [end-to-end evidence](reports/operations-e2e.json).

For V1–V5, the [repair-quality report](reports/REPAIR_QUALITY.md) records four official local-model resolutions across 18 frozen attempts. Additional contracts reject one older geometry proposal; its separate assistant-authored revision passes the official checks and 26 extra coordinate probes. V5 resolves 1/4 with a reference-control limitation, which is diagnosed separately without replacing the frozen score. [Local repository research](docs/REPOSITORY_REPAIR.md) remains separate from the installed sample App adapter. Nothing auto-merges.

The [15-issue V6 experiment](reports/adaptive-v6-2026-12-23/REPORT.md) resolves 1/15 with all controls passing. Verification withholds every proposal and adds no resolutions. The successful issue included a suggested fix. Two model-written changes pass designated checks in a [separate guided development study](reports/guided-feedback-2026-12-23/REPORT.md), with documented remaining failures. [Full module checks](reports/module-guard-development-2026-12-23/REPORT.md) catch regressions missed by the small test sample. Independent acceptance and general repair reliability remain open.
