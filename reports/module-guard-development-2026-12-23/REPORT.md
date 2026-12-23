# Full module checks after the frozen study

A replay on all ten sealed V6 drafts found 37 newly failing tests across three patches, among 359 observed base passes. All chosen test files completed with comparable results and no lost base passes. These checks use the original repository tests, without the benchmark test patch.

| SymPy | Base passes | New failures |
| --- | ---: | ---: |
| 20639 | 141 | 0 |
| 21614 | 84 | 0 |
| 21627 | 61 | 0 |
| 22005 | 4 | 1 |
| 22840 | 42 | 35 |
| 23117 | 3 | 0 |
| 23191 | 4 | 1 |
| 24066 | 8 | 0 |
| 24152 | 8 | 0 |
| 24909 | 4 | 0 |

The filename policy selects the corresponding module test file, tries the stem before `_main`, and includes printing tests when printer methods change. It found the two patches with designated regressions plus the solver regression already caught by V6. Test populations differ. The 37 failures cannot be substituted for the 35 designated preservation failures.

This is a diagnostic designed after inspecting V6 failures. It demonstrates useful additional coverage on exposed examples. It does not establish performance on unseen issues. Green module tests alone cannot show that an issue is resolved. This replay supplies no additional generation or review approvals.

The median paired suite time was 61.723 seconds, totaling 647.946 seconds across cases. The 20B model was running concurrently and caused memory pressure. These times do not support a controlled speed comparison with V6. The runner uses at most two files per candidate, two concurrent cases, resource limits and a 150-second suite deadline.

[Selection and runner](../../scripts/module_guard.py) · [Frozen configuration](plan.json) · [Original paired study](../adaptive-v6-2026-12-23/REPORT.md)
