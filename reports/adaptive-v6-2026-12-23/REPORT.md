# Can a small local model verify its own repairs?

**One of 15 issues passed the benchmark. No patch cleared the review gate.** The single passing change came from an issue that already contained a proposed solution. The verifier blocked it because the generated example used an unsupported import. The experiment gives no evidence that automatic feedback improved resolution.

## Design and results

[Protocol frozen at 1d653f9](https://github.com/Chava-Sai/patchpilot/commit/1d653f9) · [Manifest](manifest.json) · [Recomputed metrics](summary.json) · [Decisions](decisions.json) · [Reproduction guide](../../docs/REPOSITORY_REPAIR.md)

All 15 remaining SymPy cases at version 1.8 or later on the pinned SWE-bench Lite test split were selected before inference. The exclusion list includes the 18 earlier issue IDs. These public problems may appear in training data. This is a census of one narrow remaining group, with no random assignment to repositories. No issues were replaced.

| Measure | First attempt | With adaptive verification |
| --- | ---: | ---: |
| Confirmed resolutions, all 15 attempts | 1/15 | 1/15 |
| Nonempty patches | 10 | 10 retained for analysis |
| Regressing patches with comparable existing checks | 2/10 | 2/10 |
| Existing passes that became failures or errors | 35/312 | 35/312 |
| Median work per attempted issue | 46.511 s | 83.996 s |
| Paid model API charges per attempted issue | $0 | $0 |
| Independent human acceptance | Unmeasured | Unmeasured |

The retained result keeps the original draft when no revision qualifies. It does **not** mean that draft could be sent. An ungated queue would have shown ten patches, one confirmed and nine unsuccessful. The first-draft gate and the adaptive gate each showed zero, withholding the only confirmed success. Precision among sent patches and human acceptance are undefined. No automatic approvals, PRs or merges took place.

There were zero wins, zero losses and 15 ties. With no discordant pairs the prespecified sign test gives no information. The descriptive 95% Wilson interval for 1/15 is 1.19% to 29.82%. Selection, public exposure and a single repository limit any inference beyond this group. A post-hoc sensitivity check excluding the two descriptions with explicit proposed code changes (24152 and 22005) leaves **0/13**. The first draft and feedback arms reuse predictions. Extra inference and test time differ, so this does not isolate feedback from an equal compute allowance.

The [local Qwen3.5 9B model](https://ollama.com/library/qwen3.5:9b) used 39 calls including four feedback attempts, with 105,784 reported input and 13,390 output tokens. The median additional work was 9.222 seconds per issue including empty attempts. Summed verification and revision time was 243.881 seconds, including 121.356 seconds on the retry path. Medians are taken on the paired totals, so the median components need not add to the total median. The timers include source retrieval from the local cache, generation, selection and pre-review checks. They exclude queue wait, shared setup, downloads and final benchmark scoring. Concurrent checks can overlap. Electricity, hardware and developer costs are unmeasured.

## What happened on every issue

| SymPy | Result | Diagnostic |
| --- | --- | --- |
| [20639](sympy__sympy-20639.patch) | Failed | The new printer branch returns the same expression. The generated formatting expectation is unreliable. Retry produced no distinct patch. |
| 24213 | Edit rejected | The source anchor failed the unique exact-match requirement. |
| [24909](sympy__sympy-24909.patch) | Failed | A unit with cancelling scale factors still needs scaling. Retry failed source matching. |
| [24152](sympy__sympy-24152.patch) | **Passed** | Tensor expansion passed one issue check and six preservation checks. The issue author supplied the core change. Wildcard imports invalidated the generated probe. |
| [23117](sympy__sympy-23117.patch) | Failed | Empty input fails before the added check. The [rejected revision](checks/sympy__sympy-23117.patch) also broke three designated existing tests and lost two local checks with name errors. |
| [22005](sympy__sympy-22005.patch) | Failed | Requiring one generator rejects valid finite systems. Two original tests broke before grading. The retry was truncated. The issue includes a proposed diff. |
| 21612 | Abstained | No LaTeX parser edit returned. |
| 21171 | Abstained | No singularity printer edit returned. |
| 21055 | Edit rejected | The refine change failed exact anchor matching. |
| [24066](sympy__sympy-24066.patch) | Failed | Changing the representation of one left the dimension mismatch in the exponential example. |
| 21379 | Edit rejected | The edit response contained content outside complete replacement blocks. |
| [21614](sympy__sympy-21614.patch) | Failed | Both branches returned the same derivative. The generated check allowed an undefined kind and already passed on the base. |
| [21627](sympy__sympy-21627.patch) | Failed | The evaluated value was unused. The recursion remained. |
| [22840](sympy__sympy-22840.patch) | Failed | A missing MatrixElement binding caused 34 preservation errors. None of the eight selected checks caught it. |
| [23191](sympy__sympy-23191.patch) | Failed | The change targeted plain string output and broke one string test while the pretty printer still failed. |

## Why the checks fell short

Of ten drafts, six probes were rejected by the syntax filter, one passed on unchanged code and three failed on unchanged code. Those three still failed with the patch. A red check can express the wrong requirement. For example, the array probe guessed incorrect shapes. The existing-test sample did detect two solver failures outside the designated preservation set. The two patches responsible for all 35 designated regressions escaped detection by that sample. Their invalid probes still blocked review. Combining the two signals would hide this weakness.

The [follow-up on three exposed issues](../guided-feedback-2026-12-23/REPORT.md) changes model, localization, instructions and contracts together. It measures whether specific defects can be repaired with help. It cannot identify which change helped. The [module test replay](../module-guard-development-2026-12-23/REPORT.md) revisits the same ten drafts. Neither contributes to this frozen result.

## Audit and limits

The [input audit](input-audit.json) checks the four canonical fields against the pinned dataset. No separate reference or evaluation fields enter the model. Suggested solutions embedded in the original issue text are retained. The [candidate seal](candidate-seal.json) precedes feedback. The [decision seal](decision-seal.json) precedes grading. The [grade inventory](grade-seal.json) binds individual outcomes. These hashes detect changes within the archive. They are not independent attestations.

All 15 unchanged runs reproduced a designated failure. All 15 reference runs resolved. The 41 scoring jobs consist of these 30 controls, ten first drafts and one distinct feedback revision. The [offline runner](../../scripts/grade_adaptive.py) uses a cached, digest-pinned environment, a fresh in-memory base checkout, the canonical test patch, SymPy test command and SWE-bench 3.0.15 parser and grader. We bypass image construction and invoke the environment Python directly. This is a custom local run, distinct from a full [SWE-bench CLI evaluation](https://www.swebench.com/SWE-bench/guides/evaluation/) or leaderboard submission. Public grade records store designated statuses and log hashes. Full logs stay local. See [prior work](../../docs/LITERATURE_REVIEW.md) and [upstream notices](upstream-licenses/).
