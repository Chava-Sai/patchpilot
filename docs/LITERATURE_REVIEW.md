# Research context and defensible contribution

Source-checked 11 December 2026. This is a small engineering study, not a claim of a new repair algorithm.

## What prior work establishes

[SWE-bench (Jimenez et al., ICLR2024)](https://arxiv.org/abs/2310.06770) grounds software repair evaluation in real repository issues and corresponding tests. Its tasks often require changes across multiple functions and files. This is a materially harder setting than PatchPilot's three known single-function development contracts. We therefore report development fixtures and real-issue evaluation separately.

[SWE-agent (Yang et al.,2024)](https://arxiv.org/abs/2405.15793) studies how an interface for an agent's repository navigation, editing and execution affects repair performance. PatchPilot's single-shot lexical context selector is a much smaller baseline; it should not inherit the performance claims of an interactive repository agent.

[Agentless (Xia et al.,2024)](https://arxiv.org/abs/2407.01489) separates localization, repair and validation using a simpler pipeline, and discusses problematic benchmark issue descriptions. This motivates keeping PatchPilot's stages inspectable and recording localization/output failures explicitly. A simpler architecture is an engineering choice, not by itself a novel research result.

The [official SWE-bench evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/) defines predictions and evaluates patches against repository tests in Docker. PatchPilot pins an official harness version and dataset revision. Model-generated candidates, unchanged-behavior baseline patches and any reference-patch environment checks must remain distinct. Reference patches are never repair-agent inputs.

## Research question

Under a fixed local inference budget, how much useful reviewable repair coverage can a small model produce, and where do localization, structured editing and verification fail?

A follow-up question is whether an adaptive verification policy reduces regressions under a matched budget. That requires a separately frozen protocol and paired experiment; this version does not claim to have answered it.

## Contribution in this implementation

A free locally operated GitHub App joins signed issue intake, a durable label queue, namespace-limited Kubernetes verification, explicit failure evidence, exact-source checks and draft-only delivery. Recovery is deliberate and audited, rather than silently spending another model attempt. The study preserves unsuccessful attempts in its denominator and separates owner reviews from independent maintainer acceptance.

## Limits

The frozen four-issue sample is small and restricted to Requests/Flask for local environment cost. It is not representative of the full dataset. Public benchmark issues may have appeared in model training. Local-model API spend is zero while total compute cost is unmeasured. The official research evaluator has a different, broader execution surface than the tightly restricted production sample adapter. None of these results establish secure arbitrary-repository hosting, multi-tenancy, or universal patch correctness.
