# Project status — 10 December 2026

The controlled prototype works; the complete original research product remains unfinished.

- Public demonstration: https://patchpilot-chava-sai.vercel.app/
- Detailed completion audit: https://patchpilot-chava-sai.vercel.app/project-status.html
- Complete system explanation: https://patchpilot-chava-sai.vercel.app/project-guide.html
- Test-case preparation: https://patchpilot-chava-sai.vercel.app/testing-guide.html

## Where the source lives

The full source is in the local Patch Pilot workspace. It is not currently a Git repository. GitHub contains the private patchpilot-sample demonstration repository, not the full project source.

| Part | Location |
| --- | --- |
| React interface | frontend/src |
| Public guide generator | scripts/build_project_pages.py |
| Repair pipeline, App client and local service | patchpilot |
| Hosted receiver and curated deployment assets | deploy/vercel |
| Container and Kubernetes configuration | deploy |
| Sample repository source | examples/sample_repo |
| Verification scripts and pilot runner | scripts |
| Automated tests and CI workflow | tests, .github/workflows/ci.yml |
| Raw measurements and reports | reports |
| Product and research documentation | docs, PRODUCT.md, DESIGN.md |
| Private credentials and local state | Ignored .patchpilot directory; never deploy or publish it |

## Still required

1. Publish full source after a secret/publication review and verify hosted CI.
2. Add GitHub Checks integration and public installation/onboarding if broader availability is intended.
3. Extend beyond the controlled sample using repository-specific isolated environments and stronger adversarial evaluation.
4. Freeze a separate official evaluation set and compare predeclared repair/verification policies with uncertainty and retained failures.
5. Obtain independent patch reviews and measure acceptance with pending counts.
6. Measure complete receipt-to-terminal latency and attributable execution costs.
7. Provision or choose a persistent worker strategy; current free operation depends on the owner's Mac.

The real local services were available during the audit: Ollama, Docker, Kubernetes and App authentication. Both sample pull requests remained open drafts and unmerged. A later service interruption can change availability; these are observations, not an uptime guarantee.
