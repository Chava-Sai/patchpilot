# Repair quality — 11 December 2026

PatchPilot now has **three local-model repairs verified on real upstream issues** under the official SWE-bench grader. Pytest-11143 preserves 114 designated existing tests; SymPy-23262 preserves 61; SymPy-22714 preserves 11. Each also passes its designated issue test. The candidates were generated from issue text and pinned original source, before their official model grading. No reference fix was used as a candidate. None has been merged or independently accepted by a person.

- [Generated patch](repository-frozen-v3-2026-12-11/pytest-dev__pytest-11143.patch)
- [Official grading evidence](repository-frozen-v3-2026-12-11/official-reports/model/pytest-dev__pytest-11143.json)
- [Frozen protocol and all four outcomes](repository-frozen-v3-2026-12-11/REPORT.md)
- [Per-issue failure analysis](repository-frozen-v3-2026-12-11/ANALYSIS.md)
- [SymPy tuple repair](repository-frozen-v4-2026-12-11/sympy__sympy-23262.patch) and [grading](repository-frozen-v4-2026-12-11/official-reports/model/sympy__sympy-23262.json)
- [SymPy evaluation-flag repair](repository-frozen-v4-2026-12-11/sympy__sympy-22714.patch) and [grading](repository-frozen-v4-2026-12-11/official-reports/model/sympy__sympy-22714.json)
- [Full V4 report](repository-frozen-v4-2026-12-11/REPORT.md) and [failure analysis](repository-frozen-v4-2026-12-11/ANALYSIS.md)
- [Implementation, free resources and reproduction](../docs/REPOSITORY_REPAIR.md)

## Every cohort stays visible

| Study | Model and policy | Attempts | Verified resolutions | Reference controls resolved |
| --- | --- | --- | --- | --- |
| V1 | 3B; prefix context and JSON source edits | 4 | 0 | 2/4; old Requests environment problems |
| V2 | 7B; named sources and constrained JSON | 2 | 0 | 2/2 |
| V3 | 9B; symbol-aware context and raw source anchors | 4 | 1 | 4/4 |
| V4 | 9B; refined helper context and source-only review | 4 | 2 | 4/4 |

These studies use different issues and policies and are not pooled into a general accuracy score. V3's 1/4 result does not mean the system reliably repairs 25% of arbitrary issues. One of its three candidates with comparable existing-test coverage introduces regressions; the other three failures have not been hidden. One case has no designated existing-test coverage.

V4 resolves 2/4 attempts, with all four reference controls passing and all four unchanged-code controls unresolved. All four candidates preserve their designated existing tests: 0/4 candidates introduced a detected regression under this limited coverage. The two pytest candidates still fail their issue tests. V4 issue IDs are disjoint from earlier evaluations, while its repositories are familiar from V3; see its manifest and scope correction. It is not a repository-held-out or training-held-out set.

Across the four differently scoped cohorts, all **14 attempts** remain recorded, with **three verified resolutions**. These are cumulative project counts under adaptive development and stopping, not a representative or pooled accuracy estimate.

## Why earlier repairs failed and what changed

- **The right code was missing.** A fixed file prefix hid the actual method, and a substring filter wrongly rejected `_pytest` source. The selector now recognizes source path components, ranks implementations and retrieves symbol ranges rather than file prefixes.
- **Code did not survive the response format.** On this local backend, constrained JSON code output lost literal quotes/newlines or exhausted its generation budget. Raw SEARCH/REPLACE preserves code; exact visible anchors, blob hashes, overlap bounds and Python parsing reject unsafe or malformed edits. JSON is reserved for short metadata.
- **A valid edit was not necessarily a repair.** V3 still changed an obsolete parser, added an unused helper and called a set method on a non-set value. V4 reads source before refining targets, includes bounded local callees and referenced class attributes, and uses a source-only semantic review. An incomplete review or invalid revision withholds the candidate. Official tests remain the final check; self-review is not independent validation.
- **Experiments needed stronger boundaries.** The current runner checks model and input digests and rejects evaluator-only fields before inference. Each run refuses overwrite. Canonical evaluation data and reference fixes stay out of model inputs. Source/runner hashes, settings, final responses, candidate patches, official results and upstream licenses are retained.

V3's generation median is **44.912 seconds**. Its combined generation plus per-instance evaluator median is **184.719 seconds**, excluding initial shared-image builds, downloads and queue delay. Model API spend is **$0.00 per attempted issue**. Existing hardware and power cost are unmeasured. V4 median generation is **181.316 seconds**; generation plus per-instance evaluator work is **200.862 seconds**, using cached instance images and excluding shared builds/downloads/queue delay. V3 model evaluation rebuilt instance images; the combined timings are not a paired latency comparison. Independent human acceptance remains unmeasured.

## Boundaries of the result

The model is Qwen3.5 9B running locally through Ollama on the existing 24 GB Mac. It is a practical free local choice, not an established best model. More capable models that exceed available memory and paid model APIs were not silently substituted. The follow-up records the publisher's sampling guidance and per-call effective settings.

The selected issues are public and may occur in model training. Testing new cohorts until patches work is adaptive stopping, so all cohorts and attempts must remain visible; the best/latest cohort alone would be misleading. Larger preregistered studies, paired ablations, broader tests and independent human patch review remain necessary for a strong research claim.

The production GitHub App still uses its controlled sample adapter. The research evaluator executes candidates in official Docker containers inside the Linux VM; it is separate from production Kubernetes isolation. This work does not enable arbitrary public repositories, expand GitHub permissions or auto-merge code. The public Vercel site hosts evidence and the signed webhook; the Mac supplies model/worker compute.
