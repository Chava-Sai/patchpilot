# Additional contract review — 12 December 2026

These are post-hoc checks of four already exposed proposals that passed the official grader. They are not a new frozen test set or independent human acceptance study. Baseline and candidate run in separate network-disabled containers with no host mounts, all capabilities dropped, no-new-privileges, one CPU, 512 MiB memory, a 64-process limit and a 60-second command timeout. Exact image, source commit, patch and contract hashes are retained.

| Proposal | Additional result | AI technical disposition |
| --- | --- | --- |
| pytest-11143 | 9 docstring/constant probes pass; baseline reproduces the failure | Contract passed |
| sympy-23262 | 10 nested/empty/one-element tuple/list probes pass; baseline reproduces the failure | Contract passed |
| sympy-22714 | An imaginary coordinate is accepted with evaluate=False; baseline rejects it | Request changes |
| sympy-21847 | 46 total-degree/per-variable bound probes pass; baseline reproduces the failure | Contract passed |

The geometry proposal weakens an existing domain invariant despite passing its official issue test and 11 designated regression tests. Its frozen benchmark result remains unchanged, but it should not be treated as ready to use. See the separately labeled assistant-authored revision, which passes the official checks and 26 additional coordinate probes. The revision is not a fresh local-model success.

All source programs and stdout/stderr are retained beside results.json. These contracts provide selected additional evidence, not proof of general correctness. No person has independently accepted these patches, and no patch was merged.
