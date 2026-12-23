# Repairs with guided localization and contracts

Two of three exposed issues have model-written patches that pass the designated benchmark checks after one guided retry. They remain drafts for technical review. This is development on cases already inspected in V6. It supplies no additional frozen successes or evidence that a larger model is generally better.

| SymPy issue | Initial gpt-oss 20B result | Guided retry | Additional observations |
| --- | --- | --- | --- |
| 21614 derivative kind | Returned the unchanged block | One issue and six preservation checks pass | Matrix and repeated-derivative checks pass. A scalar expectation fails for the model and reference fixes. |
| 23117 empty arrays | Designated checks pass, empty iterator fails | One issue and three preservation checks pass | Empty and nested arrays, empty and populated iterators, and ragged input checks pass. Another test in the benchmark file still fails on a behavior already broken in the base. |
| 24909 unit prefixes | Issue and extra checks fail | Response exceeded its output limit and was rejected | No reviewable repair. |

The assistant selected three failures, localized the edit ranges and supplied assertions. After an initial model pass, the assistant gave explicit diagnostic hints. The derivative hint specifies delegating the missing kind property to its operand. This assistance is material. All source replacements were produced by the installed local gpt-oss 20B weights through Ollama. Initial calls used low reasoning and retries used medium reasoning. The [plan](plan.json) pins weights, options, diagnostics and script hash. Calls retain final output, counts and timings. Private model reasoning is not exported.

The [initial development archive](../guided-development-2026-12-23/REPORT.md) retains unsuccessful proposals. The [array revision](sympy__sympy-23117.patch) reads an iterable once, detects empty materialized inputs before unpacking, and preserves shape handling for populated inputs. The [derivative revision](sympy__sympy-21614.patch) adds a property that reports the operand kind. [Contracts](contracts.json) and [benchmark results](grades/) are available for inspection.

The array suite exits with an error in `test_issue_and_18715`, which is outside the dataset's designated FAIL_TO_PASS and PASS_TO_PASS lists. The original base has that failure as well. The reference patch handles it. Thus the model changes satisfy the designated empty-array objective while leaving another known defect in that test file. The full suite is not green.

The [derivative diagnostic](derivative-diagnostic.json) compares each original assertion on base, reference and model. Both fixes retain UndefinedKind for the scalar polynomial example while passing the matrix examples. The scalar assertion was supplied by the assistant and exceeds what the reference fix establishes. It remains an open semantic review question. Its earlier failed record is retained.

No paid API calls, automated acceptance or merges occurred. Power and hardware costs are unknown. The larger model also caused substantial memory pressure alongside container tests on this Mac. It is a useful diagnostic option with smaller contexts, and is not established as the best free model. A prospective comparison with matched context, contracts and compute remains necessary.
