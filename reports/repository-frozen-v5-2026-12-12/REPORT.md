# Repository repair study v5 — 12 December 2026

1/4 fresh issue attempts resolved under the official SWE-bench harness. All attempts remain in the denominator. This is a small, metadata-selected study, not a representative leaderboard score or a private training holdout.

**Reference-control limitation:** only 3/4 controls resolve. This is not a clean comparative accuracy evaluation. Control-validated model resolutions: 1. All frozen attempts remain in the original denominator. Failed controls: pytest-dev__pytest-11148.


## Results

| Issue | Valid patch | Official resolved | Issue tests passed | Existing tests preserved | Reference control |
| --- | --- | --- | --- | --- | --- |
| sympy__sympy-20322 | Yes | No | 0/1 | 89/89 | Pass |
| sympy__sympy-21847 | Yes | Yes | 1/1 | 9/9 | Pass |
| pytest-dev__pytest-11148 | Yes | No | 0/2 | 128/128 | Fail |
| pytest-dev__pytest-9359 | Yes | No | 0/1 | 54/54 | Pass |

- Valid source patches: 4/4; completed official model evaluations: 4/4.
- Reference environment controls: 3/4 resolved. Unchanged-code controls: 0/4 resolved. Reference fixes are controls only and never count as model repairs.
- Detected regressions: 0/4 candidates with PASS_TO_PASS tests that also pass in unchanged-code controls. Cases without comparable existing tests are unmeasured; pre-existing baseline failures are excluded. Coverage is limited to official tests, not all possible behavior.
- Independent human patch acceptance: unmeasured (0 reviews). AI review does not count as human acceptance. No patch was merged.
- Median generation: 162.512 seconds. Combined generation/evaluator timing and its exact scope are in summary.json; shared builds, downloads and queue delay are excluded.
- Local model API spend: $0.00 per attempt. Existing hardware and electricity are not assigned a monetary cost.
- Descriptive Wilson 95% interval: [0.046, 0.699]. Metadata selection and tiny scope limit generalization.

## Frozen protocol and input separation

The manifest pins dataset revision/checksum, task IDs, base commits, local model digest, inference settings, agent/runner code hashes and budget before inference. Its call budget is 6; the declared generation policy is: Dependency-noise filtering with original-input hashes; bounded whole-line source excerpts, syntactic caller/callee hints and alternative implementations; source-only refinement/review; raw SEARCH/REPLACE; reject truncated/incomplete responses and exhausted review budget; journal every request; at most6 model calls, one static correction and one review revision. No evaluator feedback or gold/test input. Canonical-input audit verifies that only issue text, repository name, ID and base commit reach generation. Reference patches and evaluation tests are kept in the ignored evaluator directory and are not supplied to the agent. See input-audit.json, generation-provenance.json and predictions.jsonl.

The agent reads pinned Git blobs without executing repository code on the host. BM25 and Python symbols retrieve implementations; a model call selects source targets. Raw SEARCH/REPLACE blocks preserve Python quotes and newlines. Edits must match a unique visible source anchor, respect source boundaries and parse as Python. At most one static-validation correction is permitted. No official test feedback is used to retry a candidate in this study. Tests execute in the official harness's disposable Docker containers inside the local Linux VM. This research evaluator is separate from the controlled Kubernetes App runner.

The retained model-evaluator image IDs, verified base commits and installed package lists are in container-images.json and evaluator-environments/. They were captured after grading, not pre-registered. V3 reference images were rebuilt for model grading; V4 reused instance images across stages. Source excerpts retain upstream license notices in upstream-licenses/. Full model final outputs are retained in *.agent.json; hidden model reasoning is not exported.

## Interpretation and limitations

Earlier 3B four-issue and 7B two-issue studies produced no usable patches and remain published. Development replays of those known issues are labeled development and never counted as fresh evidence. Changing model, context policy and task set together does not establish which change caused improvement. These public issues may have been included in model training. Further cohorts and independent review are needed before claiming dependable general-purpose repair.

The production App's supported repository adapter and permissions are unchanged. This study does not establish safe arbitrary-repository execution, multi-tenant service readiness or an always-on free cloud worker.

## Reproduce

Install the recorded research environment and local Ollama model. Obtain the dataset revision and verify the parquet checksum in manifest.json. For a new experiment, run freeze_repository_study.py with a new output directory and round, then validate_study_inputs.py and repository_experiment.py. Existing runs refuse overwrite. The official swebench==3.0.15 evaluator uses one worker, namespace empty for local ARM builds, 600-second test timeout and the separately stored selected canonical dataset. Run model, unchanged and reference controls with separate IDs. summarize_repository_study.py archives per-case grading results; it never exports reference fixes or test patches.
