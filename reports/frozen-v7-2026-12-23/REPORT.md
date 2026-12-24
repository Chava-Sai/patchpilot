# V7 frozen repair study

Eight previously unused SymPy issues produced eight syntactically valid patches. Two chosen patches resolve their designated benchmark checks. All eight original/reference controls are valid. No proposal clears the independent reproduction gate. This is a completed experiment, not a completed general repair service.

## What changed

The agent replaces numbered, hash-bound whole source blocks through structured JSON. It retrieves original API test examples, tries at most two reproductions before editing, and runs up to two corresponding original test modules on both original and changed source. Three bounded edit attempts receive feedback. Test patches and reference fixes remain unavailable to generation. All candidates run in disposable, network-disabled containers with no credentials or host mounts.

The free local Qwen2.5-Coder 7B model fits this machine better than larger models. This is a hardware choice, not proof that it is the best free model. Earlier exposed 9B and 7B development attempts remain published, including their failures. Model and policy changed together, so they are not a controlled model comparison.

## Frozen method

The protocol and eight inputs were published in commit `c0bb9e6` before inference. Selection takes the first eight IDs in fixed SHA-256 order from 15 unused version 1.6/1.7 SymPy issues, excluding 33 earlier cases. See [manifest](manifest.json), [protocol](../../docs/V7_PROTOCOL.md), [generation provenance](provenance.json), [generation seal](seal.json), [grading seal](grades-seal.json) and [computed summary](summary.json). Every candidate was sealed before canonical evaluation. No patches were repaired using benchmark feedback. The selected candidate is the first nonempty draft when none clears review.

This custom local evaluator uses canonical SWE-bench test patches and grading functions. All eight original versions fail at least one designated issue test and all eight reference fixes pass. Public training overlap is unknown. The cohort is small, restricted to one repository and older than V6, so cross-round rates do not establish a causal improvement.

## Results

| Measure | Result |
| --- | --- |
| Designated resolutions, first draft / chosen | 2/8 / 2/8 |
| Nonempty patches | 8/8 |
| Original/reference controls valid | 8/8 |
| Proposals clearing the review gate | 0/8 |
| Passing patches withheld by reproduction gate | 2 |
| Patches breaking designated existing checks | 2/8 |
| Newly failing designated existing tests | 5 across 409 paired base passes |
| Lost designated existing-test coverage | 0 |
| Median generation and verification | 129.235 seconds |
| Paid model API cost per attempted issue | $0 |
| Hardware and electricity cost | Unmeasured |
| Independent human acceptance | Unmeasured |

The descriptive 95% Wilson interval for 2/8 is 7.15–59.07%. Feedback adds zero resolutions, with eight paired ties and no discordant pairs for a sign test. All 48 model calls have recorded usage, totaling 166,853 input and 16,293 output tokens. Timing excludes shared setup, queues and final benchmark scoring. Whole invoked benchmark suites also exit successfully for both resolved candidates.

Five final probes already pass on original source, two cannot import their target and one is invalid. No probe establishes a valid failure-to-pass transition. Module checks catch regressions in both drafts that break designated preservation tests, but their coverage differs from the benchmark. Passing selected modules never establishes universal correctness.

The partitions issue explicitly suggests copying yielded dictionaries. A post-hoc sensitivity check removing that case gives 1/7 designated resolutions. That does not remove unknown training contamination or prove independent discovery. The equality issue supplies a traceback and reproduction, but no strict-conversion patch.

## Every outcome

| Issue | Designated result | Failure analysis |
| --- | --- | --- |
| [18621](sympy__sympy-18621.patch) | Unresolved, withheld | The generated test function was never called and expected the old exception. The patch did not fix the conversion. |
| [18698](sympy__sympy-18698.patch) | Unresolved, withheld | The probe asserted the existing output rather than the requested grouping. The candidate left the issue unresolved. |
| [19254](sympy__sympy-19254.patch) | Unresolved, withheld | The probe contained unsupported imports and unrelated APIs. The edit did not satisfy the designated checks. |
| [20154](sympy__sympy-20154.patch) | Resolved, withheld | The patch copies yielded dictionaries and passes grading. Its probe imports partitions from the wrong module, so automatic review correctly remains withheld. The issue explicitly suggests copying the dictionary. |
| [18057](sympy__sympy-18057.patch) | Resolved, withheld | Strict conversion prevents evaluating arbitrary object representations and passes grading. The probe catches the old exception, so it passes before repair and cannot validate the change. |
| [18835](sympy__sympy-18835.patch) | Unresolved, withheld | The probe targets multiset instead of uniq and fails to import it. The patch breaks two designated existing checks. The original module guard also catches regressions. |
| [18189](sympy__sympy-18189.patch) | Unresolved, withheld | The probe encodes the reported inconsistent behavior as expected output. The candidate leaves the ordering issue unresolved. |
| [20049](sympy__sympy-20049.patch) | Unresolved, withheld | The probe accepts the existing error. The patch uses a nonexistent Point attribute and breaks three designated existing checks. The module guard catches a regression. |

## What remains

The edit-format failure mode is reduced in this cohort, but reproduction quality remains the primary blocker. Future development must reject uncalled tests, distinguish expected behavior from reported symptoms, and resolve imports against the pinned source. These observations come after grading and are hypotheses for a future frozen study, not validated improvements to this one. Do not relax the gate to make the two passing patches appear deployable.

Human reviewers still need to inspect the equality change and the partition documentation, which retains stale advice about copying. Two working benchmark patches are available for inspection; neither is approved or merged. The controlled GitHub App and Kubernetes demonstration remain separate from this offline repository agent. General repository support, independent acceptance and a persistent cloud repair worker remain incomplete.

## Reproduction

Run from the repository root. Generation refuses to overwrite an existing study. Use the sealed artifacts to recompute this result with `python3.13 scripts/summarize_v7.py --study reports/frozen-v7-2026-12-23`. Grading requires the pinned harness and local image described in the manifest. Retain original outputs when making later changes.

See the [official evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/) for the upstream grading framework and [edit-format documentation](https://aider.chat/docs/more/edit-formats.html) for the motivation for constrained edits. These references do not validate this agent's measured performance.
