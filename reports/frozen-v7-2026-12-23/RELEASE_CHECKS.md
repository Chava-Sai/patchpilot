# Release verification

Verified on December 24, 2026 after the December 23 frozen experiment.

- Sealed generation and grading artifacts validate when recomputing the summary.
- 97 Python tests pass.
- 21 Playwright browser tests pass.
- 10 webhook tests pass.
- WebKit passes at widths 320, 390, 768 and 1440.
- Production build and tracked-source credential scan pass.
- The Vercel production report contains the new V7 results.
- Public UI, accessibility and exposure checks pass.
- Live link audit passes 30 destinations, 63 anchors and 12 recordings.

Live report: https://patchpilot-chava-sai.vercel.app/research-report.html

These engineering checks do not establish repair correctness beyond the separate benchmark results. Human acceptance is unmeasured. No repair was merged. GitHub CI status is available on the repository commit checks.
