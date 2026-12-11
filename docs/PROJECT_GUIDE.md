# Understand and extend PatchPilot

## The complete path

An issue describes desired behavior. PatchPilot reads the sample module at an immutable GitHub commit. It first runs the reproduction against the original code and expects a normal test failure, then runs regression checks and expects success. This verifies that the supplied starting point matches the problem.

Ollama runs a code model on the developer's computer. The model sees the issue and original module, and returns a complete proposed module as JSON. It never receives the reference fix or evaluation checks. Python syntax and size validation happen before execution. One attempt means one generation; failed attempts remain visible.

The executor mounts the candidate and independent checks into a disposable Docker container or Kubernetes Job. It runs the reproduction and regression suite again. A proposal becomes reviewable only when both pass. Infrastructure errors and abnormal test exits are reported as errors rather than counted as reproduced bugs. Controlled-source restrictions reject unsupported Python before execution. The general problem of evaluating arbitrary hostile code remains out of scope; see SECURITY.md.

SQLite stores source hashes, model digest, tokens, timings, test output, diff, and review state. The browser polls those records and displays actual stages. Trace and span identifiers link the local events; this is structured evidence, not yet a distributed OpenTelemetry system.

A person can record acceptance or request changes. A separate explicit action creates a draft PR from the pinned base. If main has changed, publication refuses and requires a fresh repair. No merge function exists.

## Key topics to learn

| Topic | What it means here | Where to study in the code |
| --- | --- | --- |
| GitHub webhooks | Signed HTTP event notifications | `server.webhook` |
| Idempotency | Repeated deliveries must not create repeated work | SQLite `deliveries` and `issue_jobs` |
| GitHub App | Repository-scoped installation identity | `github.installation_token` |
| Agent generation | Issue + source → model proposal | `core.generate` |
| Reproduction | A test demonstrating the original bug | `cases.py`, `core.attempt` |
| Regression | Existing valid behavior must continue to pass | `execution.test_script` |
| Container isolation | Restrict generated code's runtime capabilities | `execution.execute`, `job_manifest` |
| Kubernetes Job | A bounded run-to-completion task | `deploy/kubernetes.yaml` |
| Async processing | HTTP queues work; worker executes it | `server.submit`, `worker` |
| CI | Repeat verification when code changes | `.github/workflows/ci.yml` |
| Evaluation | Fixed inputs, explicit denominators, retained failures | `scripts/pilot.py`, `docs/RESEARCH.md` |

## What makes a strong research project

The distinctive contribution should be evidence quality and a measured decision policy, rather than claiming that issuing an LLM prompt is novel. A promising question is: **under a fixed compute budget, can uncertainty-driven extra checks reduce bad patches submitted for review without sacrificing coverage?** This remains a proposal; prior-work review and experiments must establish novelty and benefit.

Compare three policies with the same model: reproduction-only, mandatory regression verification, and an adaptive additional-verification policy. Develop thresholds on development issues only. Predeclare a held-out task list, fixed per-issue budget, stop rules, exclusions, and measures before final testing. Record patch coverage alongside acceptance so abstaining on everything cannot appear successful.

The current three fixtures are development material. A frozen list of familiar tasks is useful for reproducibility, but does not become a held-out research set. SWE-bench requires its own repository setup and official harness; copying its issue descriptions into the current calculator adapter would not be a valid benchmark.

## Remaining milestones

1. **Installed controlled App:** registration, repository-only installation, real Vercel webhook delivery, App authentication and bot-created draft PR are verified. Exact-source Check runs and annotations are verified; see DEPLOYMENT.md.
2. **Execution boundary:** network-policy enforcement, namespace-only controller RBAC, bounded host capture, runner termination and controlled-source rejection tests are implemented. Expand adversarial evaluation before broadening beyond the controlled language; hostile arbitrary repositories remain disabled.
3. **Reliable service:** durable task claims, retry and cancellation policy, authentication, HTTPS ingress, rate limits, secret rotation, and OpenTelemetry export. The current loopback server is a development tool.
4. **Repository breadth:** isolated checkout/build adapters, immutable environments, validated repository-specific commands and official SWE-bench evaluation. Do not let issue text choose arbitrary host commands.
5. **Research report:** paired comparisons on a predeclared set, uncertainty intervals, reviewer rubric, failed-attempt analysis, and measured resource/cost proxies.
6. **Public portfolio:** the read-only evidence desk and signed receiver are deployed at https://patchpilot-chava-sai.vercel.app/. Add a narrated demonstration and richer research comparisons. Repairs continue to use the owner’s Mac, not Vercel compute.

## Resume wording supported today

Built a local AI software repair workbench using Ollama, signed GitHub webhook intake, Docker and Kubernetes verification, persistent patch evidence, and draft PR publication with mandatory human review. Validated a controlled three-task development pilot and a real private GitHub sample issue.

The public site and installed controlled App are deployed; do not claim an always-on cloud repair worker, human acceptance, broad repository repair, or SWE-bench performance.

## Completed engineering and frozen study

See PROJECT_STATUS.md for the current implementation audit and reports/swebench-2026-12-11/REPORT.md for the separate real-issue evaluation. The source is public at https://github.com/Chava-Sai/patchpilot; hosted CI is verified. OTLP traces, cooperative cancellation, heartbeat leases, explicit recovery and a macOS login service are implemented. A source-checked literature review is in LITERATURE_REVIEW.md.
