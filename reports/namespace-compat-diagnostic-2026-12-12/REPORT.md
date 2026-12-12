# Namespace-package environment diagnostic — 12 December 2026

The original V5 reference fix passed both issue tests but failed one existing namespace-package acceptance test. The trace ends in a pkg_resources UserWarning emitted by setuptools 80.9.0, which the old test invocation treats as an error.

A separate image, derived from the exact retained original image, changes only setuptools to 80.8.0. The wheel was downloaded from PyPI and checked against its SHA-256 before an offline Docker build. No test code, assertions, warning filters, source base commit or model patch was changed. Production dependencies were not changed.

In this compatibility environment, the reference fix resolves the issue with 2/2 issue tests and 129/129 existing tests passing. The unchanged control remains unresolved, and the original sealed model candidate remains unresolved. This separates the dependency-related control failure from the candidate's actual failure to repair the issue.

This is a post-hoc diagnostic, not a new model attempt or a replacement for the frozen V5 score. The original V5 control failure and all four attempts remain published. See protocol.json, the exact wheel/source image digests, Dockerfile and grading records.

Sources: [Setuptools history](https://setuptools.pypa.io/en/latest/history.html), [80.8.0 release](https://pypi.org/project/setuptools/80.8.0/).
