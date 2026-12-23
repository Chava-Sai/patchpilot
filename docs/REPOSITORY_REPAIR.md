# Local repository repair research

PatchPilot has two execution paths. The installed GitHub App uses the supported sample-repository adapter and isolated Kubernetes Jobs. The repository research agent reads pinned upstream Python source and produces candidates that the official SWE-bench harness evaluates in disposable Docker containers. Research results do not widen the App's repository permissions or establish arbitrary-repository production support.

## What broke in the earlier attempts

1. Prefix-only context hid implementations later in files. A substring test filter also excluded `_pytest` implementation paths. The new source selector checks complete path components and uses Python symbol locations.
2. The small model guessed paths or returned source text that did not match. Changes now require a unique, visible source anchor and the original blob's checksum. Python syntax is checked before any candidate executes.
3. On this local model/backend, constrained JSON code responses failed to preserve literal quotes and line breaks. Raw SEARCH/REPLACE carries code; JSON carries only short localization and review metadata. This follows the established [Aider edit format](https://aider.chat/docs/more/edit-formats.html), rather than inventing a fragile patch protocol.
4. A syntactically valid patch can still change an obsolete implementation, add unused code or repeat an existing condition. The follow-up policy reads source before refining localization, includes bounded local helpers and referenced attributes, then performs a source-only semantic review. That review is an AI check, not independent human acceptance or proof of correctness.

The first repository policy is preserved at commit `65b3f2a`; its exact agent and runner hashes are in the v3 manifest. Subsequent policy changes get new manifests and disjoint issue IDs. Development replays are explicitly excluded from fresh results.

## Free local tools

- [Ollama](https://ollama.com/) serves the installed [Qwen3.5 9B model](https://ollama.com/library/qwen3.5:9b). Its 7.6 GB download fits this 24 GB Mac alongside the Linux VM. This is a practical local choice, not a claim that it is the world's best model. The study pins the actual model digest and rejects remote/cloud model entries. The follow-up uses the [model publisher’s coding sampling settings](https://huggingface.co/Qwen/Qwen3.5-9B/blob/ef3d031a90d340a92d71f83ec17d054e100ce713/README.md); its short non-thinking review uses the publisher’s general instruct settings. Effective options and thinking mode are recorded per call.
- Git reads pinned repository objects; the agent never imports or executes repository modules on macOS.
- Python AST and lexical retrieval locate code without a paid embedding service or vector database.
- SWE-bench Lite supplies public real issues. The official `swebench==3.0.15` evaluator, Docker and Colima provide the recorded ARM test environment.

Model API spend is zero. Hardware, power, storage and time still have costs that have not been attributed to individual attempts.

## Reproduce a new cohort

Research dependencies belong in `.patchpilot/research/venv`, separate from the application's dependency-free Python service. Install the recorded environment lock, obtain the dataset revision in an existing study manifest, and verify its parquet checksum. Keep full evaluator records under `.patchpilot/research/`; they include reference fixes and evaluation tests and must never become model inputs.

```sh
.patchpilot/research/venv/bin/python scripts/freeze_repository_study.py \
  --round 4 --output reports/repository-frozen-v4-2026-12-11
.patchpilot/research/venv/bin/python scripts/validate_study_inputs.py \
  --study reports/repository-frozen-v4-2026-12-11
python3 scripts/repository_experiment.py \
  --output reports/repository-frozen-v4-2026-12-11
```

Use a new round and output directory for another study. Freeze refuses to replace a directory; generation refuses to restart a run with existing provenance, even after a partial failure. Input fields are restricted to issue ID, repository, base commit and problem statement. The model digest, source policy, runner and input checksums are checked before generation. Every attempted issue is retained.

Run `python3 scripts/evaluate_repository_study.py --study <study-directory> --round <round>` to create unchanged-code controls and run reference, model and baseline stages once each. Exact invocations and stage duration are retained; an existing stage refuses overwrite. For a manual local ARM model invocation:

```sh
DOCKER_HOST=unix:///Users/sai/.colima/patchpilot/docker.sock \
.patchpilot/research/venv/bin/python -m swebench.harness.run_evaluation \
  --dataset_name .patchpilot/research/evaluations/repository-frozen-v4-2026-12-11/dataset.json \
  --predictions_path reports/repository-frozen-v4-2026-12-11/predictions.jsonl \
  --max_workers 1 --namespace '' --timeout 600 --cache_level instance \
  --run_id patchpilot-repository-v4-model
```

Adapt the Docker socket on another machine. Reference controls use `--predictions_path gold` and a separate `positive-control` run ID. Baselines add a comment to original source and have their own `baseline` prediction label/run ID. Keeping instance images only saves rebuild time; it does not reuse running containers. After grading, archive_evaluator_environment.py records retained image IDs, verifies source commits and captures installed packages in read-only containers with networking disabled. These are post-evaluation records, not pre-registered image digests; V3 reference images were rebuilt for model grading, whereas V4 reused instance images across stages. Official aggregate reports are written to the working directory by this harness version. The summarizer copies aggregate and per-case grading evidence into the study folder.

## How to read the evidence

An issue is resolved only when the official grader reports resolution. A valid patch is merely a candidate. Existing-behavior preservation is measured only where the dataset designates PASS_TO_PASS tests; empty lists provide no regression evidence. Reference fixes establish environment health, never model success. A failed reference control remains in the declared cohort and is marked environment-invalid.

Generation timing covers retrieval, local model calls and edit validation. Combined timing additionally covers per-instance evaluator work; it excludes initial shared-image builds, downloads and queueing. It is not public service latency. Independent human acceptance remains unmeasured until a person reviews the patches. Nothing auto-merges.

Testing successive fresh cohorts until a repair works creates an adaptive stopping process. Report every cohort and its attempts, including failures, and do not present the last or best cohort as an unbiased general accuracy estimate. These are public benchmark issues with unknown model-training exposure. A larger preregistered study and independent patch review are still needed.

## Reliability changes — 12 December 2026

The next policy rejects a token-capped edit even if its first SEARCH/REPLACE block happens to be complete. Prose outside edit blocks, missing review fields, unfinished revisions and an exhausted mandatory review budget also withhold the candidate. Whole-line source excerpts now obey the stated character cap, including oversized headers and fallback ranges. Git blob sizes are checked before reading bodies; inventories above 5,000 files or 64 MiB fail before blob loading, rather than silently dropping the remaining repository. Individual Python blobs above 300,000 bytes remain outside the declared source profile. These limits do not establish safe hostile-repository ingestion or bound the preceding network fetch.

Issue preprocessing removes long package listings while retaining the target package version, reproductions and tracebacks. Raw inputs remain unchanged and hashed. The model sees bounded syntactic caller/callee hints and an alternate relevant implementation before refining localization. Those hints are not a type-resolved call graph.

Each model request is journaled atomically before it starts and after its response or transport error. Previously completed token counts remain available after an interruption. Failed-request usage is marked unknown rather than zero. Hidden model reasoning is never exported.

Before model grading, candidate-seal.json binds the manifest, generation provenance, original inputs, prediction file and individual patch files. The evaluator rejects changed IDs, labels, patches or seals. A separate audit compares evaluator records with the pinned canonical dataset; reference fixes and test patches remain outside model inputs. These checks detect accidental evidence drift; they are not an external attestation against a dishonest workspace owner.

The default two-repository profile refuses to continue once either repository has too few unused eligible issues. For another experiment, explicitly declare a new profile, for example `--repositories sympy/sympy --per-repository 4`. Every profile and prior excluded ID is recorded. Never silently substitute easier cases or overwrite a finished study.

## V6 reproduction and audit

The [completed protocol](ADAPTIVE_PROTOCOL.md) freezes 15 unused SymPy issues. The [report](../reports/adaptive-v6-2026-12-23/REPORT.md) includes exact boundaries and all outcomes. The original agent code and manifests are immutable research records. The custom offline evaluator uses canonical commands and designated scoring functions in a cached image, with no instance image builds. Verification code uses only the original checkout and an independently written probe before benchmark scoring.

To recompute the published metrics without models or containers, run the following from the project root.

```sh
python3.13 scripts/summarize_adaptive.py --study reports/adaptive-v6-2026-12-23
python3.13 -m unittest discover -s tests -p test_adaptive.py
```

A new run needs a separate directory, the pinned parquet dataset, fetched base commits, locally installed weights matching the manifest, and the environment image digest. Research dependencies use Python 3.13, pyarrow and swebench 3.0.15 in `.patchpilot/research/venv`. The Docker context defaults to colima-patchpilot and can be selected using PATCHPILOT_DOCKER_CONTEXT. Its image must already exist. Inputs and paths are specific to the archived SymPy profile.

Run `scripts/repository_experiment.py --output STUDY`, seal with `patchpilot.research_evidence.seal_predictions(STUDY)`, then `scripts/verify_adaptive.py --study STUDY`. Only after `decision-seal.json` exists may the research virtual environment run `scripts/grade_adaptive.py --study STUDY`. Scripts refuse to overwrite original evidence. Generation is a fresh model call and may vary even with pinned options and seed. The checked-in freeze script deliberately refuses another cohort once these IDs are present. A new study needs a new declared population and protocol. Replaying these 15 issues is development.

The original model and policy files are pinned in the manifest. Later runner files are bound in verification and scoring records. Candidate, decision and grade seals detect changes. `scripts/module_guard.py` is an exposed-case replay of a broader test selection. `scripts/guided_repair.py`, `scripts/guided_feedback.py` and `scripts/check_guided.py` reproduce the separately labeled assisted experiments. They contain explicit localization and diagnostic help and must never be counted as independent frozen attempts.

Only public research outputs are published. Private GitHub App credentials, original evaluator dataset, worker records and raw test logs remain under the ignored `.patchpilot` directory. The public UI continues to show twelve V3–V5 proposals, with V6 results on its research page.
