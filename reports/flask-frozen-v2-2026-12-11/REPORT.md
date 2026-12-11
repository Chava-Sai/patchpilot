# Separately frozen Flask follow-up — 11 December 2026

This experiment used the two remaining Flask issues in the same pinned SWE-bench Lite revision, with all v1 IDs excluded. The task IDs, 7B model, constrained JSON edit schema and named-source localization policy were declared before inference. The v1 failure categories informed development; these two issue bodies and evaluation outcomes did not guide policy tuning. No failed output was retried.

## Results

Two attempts produced zero usable patches. One model response abstained with an empty edit list. The other response supplied replacement text that did not uniquely match the original. Both outputs were valid JSON, but valid syntax did not establish useful repair coverage. No generated candidate reached repository test evaluation. Regression rate and human acceptance remain unmeasured.

Median source-retrieval/generation/validation time was 15.911 seconds. Local model API spend was $0.00 per attempt; attributable hardware/energy cost is unknown. Timing excludes initial model download and evaluator environment installation.

## Official evaluator controls

- model: 0/2 completed; 0/2 resolved; 0 evaluator errors; 2 empty patches.
- baseline: 2/2 completed; 0/2 resolved; 0 evaluator errors; 0 empty patches.
- positive_control: 2/2 completed; 2/2 resolved; 0 evaluator errors; 0 empty patches.

## Interpretation

Constrained output prevented malformed JSON in these two observations but did not restore repair coverage. This is a different small task set and a different policy/model, so it is not a paired causal comparison with v1. Neither zero evaluable candidates nor abstaining establishes zero regressions. Public issues can occur in model training. A broader repair capability remains unproven.

The installed GitHub App remains the separate controlled single-module adapter. These research experiments do not widen its production execution permissions. All human decisions remain pending; the assistant's technical review is recorded separately and never merges code.
