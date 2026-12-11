# PatchPilot frozen real-issue study — 11 December 2026

Four Requests/Flask issues were selected by a declared metadata-only hash ordering before inference. The dataset revision, sources, environment, model digest, generation settings and task IDs are retained beside this report. The four issues form a small scoped study, not a private holdout or a representative SWE-bench score.

## Results
| Measure | Result | Interpretation |
| --- | --- | --- |
| End-to-end resolved issues | 0/4 | All attempts retained, including invalid model output |
| Valid model patches | 0/4 | Reviewable repair coverage is zero |
| Model regression rate | Unmeasured | Zero valid/evaluable model candidates; do not call this 0% regressions |
| Human acceptance | Unmeasured | Owner delegated decisions to the assistant; AI review is not human review |
| Median automated attempt | 35.820s | Source retrieval, generation and validation; no successful patch verification |
| Model API cost per attempt | $0.00 | Local Ollama; hardware/energy cost unknown |

The descriptive Wilson95% interval for 0/4 is [0.000, 0.490]. Selection is small and restricted, so this interval does not establish population generalization.

## Failure analysis
- requests-2317: proposed a source path outside the selected context; rejected before execution.
- requests-3362: replacement text did not match the original exactly once; rejected before execution.
- requests-2148 and flask-4045: output reached the generation cap and could not be parsed as complete JSON; rejected before execution.

No candidate was executed or silently repaired by the evaluation script. The official harness received four empty predictions and reports zero completed model instances. This is an end-to-end generation failure result, not evidence that four candidate patches failed repository tests.

## Evaluator controls
- model: 0/4 completed; 0/4 resolved; 0 evaluator errors; 4 empty patches.
- baseline: 4/4 completed; 0/4 resolved; 0 evaluator errors; 0 empty patches.
- positive_control: 4/4 completed; 2/4 resolved; 0 evaluator errors; 0 empty patches.

**Evaluator validity limit:** only 2/4 reference controls resolved. At least one failing Requests control shows certificate-verification errors. These outcomes do not establish a clean comparative accuracy benchmark. The model generation-failure/zero-coverage observation remains independent of these test-environment problems. No certificate validation was disabled to force a pass.

The unchanged-behavior baseline adds only a comment and must leave the original bugs unresolved. Reference-patch positive controls are environment checks only. Neither is a model repair result.

## Reproduce
Create a research virtual environment, install swebench==3.0.15 and the recorded environment lock, then run freeze_swebench.py with a new output directory and swebench_experiment.py against it. The existing output directory refuses overwrite. Use the pinned dataset parquet and official harness with one worker, local ARM builds and a600 second per-instance test timeout. See manifest.json and environment-lock.txt for exact settings. Evaluation-only dataset records remain in the ignored research directory and are never agent inputs.

The first runner had a baseline-export bookkeeping defect: baseline predictions were only appended after successful model output. Baselines were reconstructed from the same pinned original sources after generation. Model prompts, responses, predictions and failure outcomes were unchanged and no model request was repeated. The corrected runner constructs the independent baseline before requesting inference.

## Research interpretation
The gap between 3/3 known educational contracts and 0/4 real issue attempts is the principal observation. Small local inference, coarse lexical localization and fragile structured editing do not establish a general repair agent. A stronger context selector or model should be developed on separate development issues, followed by a newly frozen evaluation. Do not tune on these four and claim the repeats as fresh evidence.

See docs/LITERATURE_REVIEW.md for source-checked prior work. Adaptive verification remains a research hypothesis, not an experimentally demonstrated novelty.
