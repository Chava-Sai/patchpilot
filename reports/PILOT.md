# PatchPilot engineering pilot — 10 December 2026

## Scope and method

This is a development pilot of three public educational Python functions. The tasks and reference fixes were visible during development. It measures whether the integrated local generation and verification path works; it does not estimate general software-repair performance.

The manifest was written before this batch and records task IDs, source and check hashes, generation settings, and runner image ID. Each task received one generation with qwen2.5-coder:3b through local Ollama: temperature 0, seed 42, 4096 context, 2048 output cap. Reference fixes and evaluation checks were excluded from the prompt. Verification ran in Docker containers with networking disabled, non-root execution and read-only source mounts. Model digest and full evidence are stored per attempt.

## Results

| Metric | Observed result | Denominator / limitation |
| --- | --- | --- |
| Checks-based resolution | 3/3 (100%) | All three development tasks; not held out |
| Detected regression rate | 0/3 (0%) | Three evaluable candidates; finite checks only |
| Human patch acceptance | Unmeasured | 0 reviewed; 3 pending |
| Median completion time | 1.609 seconds | Serial CLI execution; excludes setup, queue and human review |
| API cost per attempted issue | $0.00 | Local inference; hardware and energy unmeasured |
| Total compute cost | Unknown | No cost attribution or energy meter |

| Task | Outcome | Seconds |
| --- | --- | --- |
| Empty-average handling | Ready for review | 3.140 |
| Whitespace normalization | Ready for review | 1.314 |
| Final partial chunk | Ready for review | 1.609 |

A separate real GitHub sample attempt fetched `calculator.py` at a pinned commit, generated locally, passed four Kubernetes verification Jobs, and created [draft PR #2](https://github.com/Chava-Sai/patchpilot-sample/pull/2). Execution took 15.679 seconds; human review remains pending. A later locally signed HTTP replay verified queueing and semantic deduplication, then passed Kubernetes verification in 14.407 seconds. This was a local replay, not delivery from GitHub's servers.

## Evidence

- `pilot-2026-12-10/manifest.json`: pre-run inputs and image provenance.
- `pilot-2026-12-10/report.json`: aggregate metrics and all attempts.
- Individual task JSON files: proposed source, diff, hashes, model digest, tokens, logs and timing.
- `first-ai-docker.json`: first real Docker result.
- `github-repair.json`: real GitHub/Kubernetes result and draft URL.
- `webhook-replay.json`: locally signed event replay and deduplicated run.
- `demo.json`: separate scripted pipeline validation, excluded from AI metrics.

## Interpretation

Three simple familiar tasks are insufficient for a research accuracy claim. A 100% observed result here does not support a claim of perfect repairs. The test process shares Python runtime state with the candidate and is not adversarially secure. Default kind networking alone does not enforce the deny policy. A later security experiment installed kube-router and verified enforcement; see `network-policy.json`. That later result does not change this Docker pilot’s scope. No maintainer acceptance was measured. The machine has an Apple M4 Pro and 24 GiB RAM; timings should not be generalized to other hardware.

For a rigorous report, freeze a separate eligible evaluation set, pin dataset and harness revisions, preserve failures in denominators, compare policies with paired tasks, report uncertainty, and obtain independent human review. Follow `docs/RESEARCH.md` before final evaluation.
