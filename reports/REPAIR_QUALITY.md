# Repair quality

Latest completed study — [V7](frozen-v7-2026-12-23/REPORT.md) resolves 2/8 fresh issues with all eight controls valid. Structured edits produce eight patches, but reproduction checks withhold every proposal. Two patches break five designated existing checks. Median generation and verification is 129.235 seconds with $0 paid API cost. Seven cohorts retain 41 distinct attempts. Human acceptance and general reliability remain unmeasured. Earlier results below remain historical.

The earlier [V6 paired experiment](adaptive-v6-2026-12-23/REPORT.md) covers 15 new issues and resolves one, with all controls passing and no proposals clearing automatic review. The passing issue contains a suggested fix. Six frozen cohorts retain 33 distinct attempts. [Guided development](guided-feedback-2026-12-23/REPORT.md) yields two designated passes with remaining limits. [Module checks](module-guard-development-2026-12-23/REPORT.md) catch regressions missed by the smaller selection.

## Earlier report from 12 December 2026

**Four local-model proposals pass the official SWE-bench grader. Broader checks reject one older proposal; a separately labeled assistant-authored revision fixes that regression.** No patch is merged or independently accepted by a person.

| Proposal | Official issue / existing tests | Additional review |
| --- | --- | --- |
| [pytest-11143](repository-frozen-v3-2026-12-11/pytest-dev__pytest-11143.patch) | 1 / 114 pass | 9 additional probes pass |
| [SymPy-23262](repository-frozen-v4-2026-12-11/sympy__sympy-23262.patch) | 1 / 61 pass | 10 nested tuple/list probes pass |
| [SymPy-22714 original](repository-frozen-v4-2026-12-11/sympy__sympy-22714.patch) | 1 / 11 pass | **Request changes:** admits imaginary coordinates with evaluation disabled |
| [SymPy-21847](repository-frozen-v5-2026-12-12/sympy__sympy-21847.patch) | 1 / 9 pass | 46 monomial degree/bounds probes pass |

The [corrected geometry revision](point-contract-revision-2026-12-12/REPORT.md) passes the official issue test, 11 designated existing tests and 26 additional coordinate checks. It is assistant-authored development on an exposed case, uses no new local-model calls, and is **not counted as a new frozen success**. The original model patch and grade stay unchanged. [Additional contract results and programs](extended-contracts-2026-12-12/REPORT.md) explain the regression and review disposition. AI technical review is separate from independent human acceptance, which remains unmeasured.

## Every frozen cohort stays visible

| Study | Policy | Attempts | Official resolutions | Reference controls |
| --- | --- | --- | --- | --- |
| V1 | 3B; prefix context and JSON source edits | 4 | 0 | 2/4; old Requests environment problems |
| V2 | 7B; named sources and constrained JSON | 2 | 0 | 2/2 |
| V3 | 9B; symbol context and raw source anchors | 4 | 1 | 4/4 |
| V4 | 9B; refined helper context and source review | 4 | 2 | 4/4 |
| [V5](repository-frozen-v5-2026-12-12/REPORT.md) | 9B; bounded contexts, callers, strict completion and request journals | 4 | 1 | **3/4; not a clean comparative evaluation** |

All **18 attempts** remain recorded, with four official local-model resolutions. These are cumulative project counts across different tasks and policies under adaptive development/stopping, not a pooled general accuracy estimate. The public issues may occur in model training. V5 uses new issue IDs but familiar repositories, and does not establish a causal improvement over V4. The extra contract checks are post-hoc exposed-case checks, not another fresh benchmark.

V3 introduced failures in 1/3 candidates with comparable designated existing-test coverage. V4 and V5 each introduce none under their designated coverage (0/4 candidates in each). The later geometry invariant failure demonstrates why limited benchmark preservation does not prove absence of regressions. These different coverage selections must not be combined into a single global regression rate.

## What was strengthened

- **Relevant context:** package-list noise is removed while retaining target versions, reproductions and tracebacks. Whole-line excerpts obey the character cap. Bounded caller/callee hints and alternative implementations help localization; they are syntactic evidence, not a type-resolved call graph.
- **Output gates:** token-capped edits are rejected even if the first block looks valid. Unexpected prose, malformed reviews, incomplete revisions and an exhausted review budget withhold the candidate. Source anchors remain unique, visible, checksum-bound and syntax-checked.
- **Resource limits:** Git blob sizes are checked before reading bodies. Inventories above 5,000 files or 64 MiB fail rather than silently dropping the rest; individual blobs above 300,000 bytes remain excluded by the declared profile. This does not bound the preceding network fetch or establish hostile-repository safety.
- **Failure visibility:** every model request is journaled atomically from start through response/error. Known prior token counts survive interruptions, while missing usage remains unknown. Hidden model reasoning is not exported.
- **Evidence integrity:** candidate seals bind manifests, inputs, provenance, predictions, patches, generation records and journals. Evaluator records are checked against the pinned canonical dataset, with model-stage inputs checked again after grading. Audits use explicit validation errors and remain active under Python optimization. These are drift checks, not external attestation against a dishonest owner.

All 75 Python tests and hosted CI passed for the hardening implementation. The known-case development replays still failed; they are retained under development-v7 and never counted as fresh successes. More context and an AI review alone do not make an incorrect repair correct.

## Environment diagnosis and timing

V5's reference namespace-package test fails after a setuptools 80.9.0 pkg_resources warning. A [separate compatibility diagnostic](namespace-compat-diagnostic-2026-12-12/REPORT.md) changes only setuptools to 80.8.0 in a new image, using a checksum-verified wheel and offline build. No source tests, assertions or warning filters change. The reference then passes 2/2 issue tests and 129/129 existing tests; the original model candidate still fails its issue tests. The original frozen result remains 1/4 with 3/4 reference controls. No production dependency was changed.

V5 median generation is **162.512 seconds**; generation plus per-instance evaluator work is **184.169 seconds** with cached instance images, excluding shared builds, downloads and queue delay. This is not public service latency or a paired timing comparison with other cohorts. Model API spend is **$0 per attempt** through local Qwen3.5 9B/Ollama. Hardware, power and developer time have not been attributed per attempt. Effective settings, model digests, source hashes, final outputs, image IDs, package inventories and upstream notices are retained.

## Remaining boundaries

The installed GitHub App still uses the controlled sample-repository adapter and Kubernetes Jobs. The repository research evaluator uses official Docker containers inside the Linux VM. Arbitrary public repositories, multi-user compute and an always-on free cloud worker are not enabled. A larger preregistered study, stronger verification contracts, paired ablations and independent human review remain necessary. Nothing auto-merges.

[Implementation and reproduction](../docs/REPOSITORY_REPAIR.md) · [V5 per-issue analysis](repository-frozen-v5-2026-12-12/ANALYSIS.md) · [Project completion audit](../docs/PROJECT_STATUS.md)
