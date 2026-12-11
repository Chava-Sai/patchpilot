# Scope clarification

The frozen manifest contains the phrase “project-held-out.” For this cohort, only **issue IDs** are disjoint from earlier PatchPilot evaluations. SymPy and pytest were both present in v3. This is not a repository-held-out or training-held-out study. The manifest is retained byte-for-byte to preserve its pre-inference hash; the corrected interpretation is documented here rather than rewriting frozen evidence. Future freeze output uses “issue-disjoint.”

The v4 source policy/runner are preserved at commit `f851991`, matching the manifest hashes. Reference controls run independently of patch generation and cannot provide feedback to it. All four model candidates are sealed before model grading. Instance-image caching saves builds; each evaluator stage creates a new disposable container.
