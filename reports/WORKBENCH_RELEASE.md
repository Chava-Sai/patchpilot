# PatchPilot repair workbench

[Open the workbench](https://patchpilot-chava-sai.vercel.app/) · [Read the research](https://patchpilot-chava-sai.vercel.app/research-report.html) · [Test the release](https://patchpilot-chava-sai.vercel.app/testing-guide.html)

## What the workbench shows

The default [pytest proposal](https://patchpilot-chava-sai.vercel.app/?run=pytest-dev__pytest-11143#workbench) catches a non-string docstring. It passes the issue test, preserves all 114 designated passing tests and passes nine extra checks.

The [SymPy geometry proposal](https://patchpilot-chava-sai.vercel.app/?run=sympy__sympy-22714#workbench) passed its benchmark but allowed an imaginary coordinate when evaluation was disabled. The [assistant correction](https://patchpilot-chava-sai.vercel.app/?run=sympy__sympy-22714&revision=assistant#workbench) passed the official tests and 26 extra checks. The original model grade remains intact. This is the main reason the workbench keeps benchmark and later verification evidence separate.

The public archive contains the 12 graded proposals from V3 through V5 plus three practice recordings. Six unsuccessful V1/V2 attempts produced no usable patch. All 18 research attempts are accounted for in the [study reports](REPAIR_QUALITY.md). This release adds no new frozen issues. The [SWE-bench evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/) describes the evaluator used in the repository studies.

The build checks the public patch against its prediction, the grade against the archived result and each additional check against the commit and patch digest. Playback steps illustrate the order of events. Timings come from the records. The public site offers no execution or review action. The private App still targets the selected sample repository and creates only drafts. It requires the owner’s awake, connected Mac.

## Repair worker

The worker now requests a single source field using [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) and checks the [completion metadata](https://docs.ollama.com/api/chat). It rejects duplicate keys, partial responses, oversized replies, unsupported operations and changed function identities before saving a candidate. The [controlled checks](controlled-model-checks/README.md) include a blocked proposal, the prompt change and three repeated local AI repairs with raw evidence. A person must still review every patch.

## Interface and interaction

The primary action replays the selected repair. Search by issue number, repository or file. Compare one combined diff with the split view, open the test groups and inspect the base commit, candidate hash and grading record. Shared links retain only the selected recording and applicable revision on production. Responsive guides include a section index and direct repair links.

The design uses an original generated flight panorama, a compact dark teal work surface and the supplied cream and orange palette. The [desktop](../.impeccable/review/desktop.png) and [phone](../.impeccable/review/mobile.png) captures show the same repair. The refreshed [design guide](../DESIGN.md) supersedes the graphite version in Git history. The earlier editable Figma capture remains historical. This release was designed directly in code.

Keyboard navigation follows the [WAI tabs pattern](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/). The interface respects the [reduced-motion preference](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion). Diff layout follows the conventions in [GitHub’s review guide](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request). Local assets include Instrument Sans and Instrument Serif with OFL notices, the [Python icon from Devicon](https://github.com/devicons/devicon/tree/v2.17.0/icons/python) with its license, and the [GitHub mark from Simple Icons](https://github.com/simple-icons/simple-icons).

## Release checks

Local verification passed 81 Python tests, 21 Chromium tests, 10 webhook tests and 12 scripted Docker checks. Two Python tests cover clients disconnecting during a local response and ensure unrelated write errors still surface. The browser checks compare all 12 graded patches against the source archive, confirm selection and revision sharing, and cover errors, search, keyboard behavior and accessible controls. Automated accessibility testing covers selected states and cannot establish full conformance. Desktop and mobile here refer to browser viewport sizes.

The visual reviewer returned **ship** for the three requested fixes after recapture. Links retain the selected correction, wrapped Python is indented and the report heading has more open spacing. The design context launcher was unavailable. A separate automated [layout audit](workbench-layout-audit.json) finished **OPEN** with 46 flags and three inherited waivers. Many recommendations call for a full-screen introduction, extra promotional actions or matching every code row to the page grid. The compact task view was retained to keep the patch visible. Two overlap reports refer to offscreen entries inside the scrolling list. A browser hit test at 1440px confirmed the list clips them and the following heading receives the pointer. These findings remain recorded rather than being counted as a clean automated pass.

## Live verification

Both jobs in the [release CI run](https://github.com/Chava-Sai/patchpilot/actions/runs/51251712140) passed. The production workbench served the expected build on the existing Vercel address. [Public checks](public-verification.json) cover 390px and 1440px views, correction links after reload, unavailable private routes and rejection of an unsigned webhook. [Interaction checks](interaction-states.json) cover keyboard focus, the command dialog, 320px touch input and the private repair form.

The [link audit](link-audit.json) verified 24 distinct destinations, 55 anchor references and 12 recording links against their actual patch digests. Two GitHub HTML requests returned HTTP 429 during the scan. Both exact files returned HTTP 200 through the GitHub contents API. No browser or content policy errors were recorded.


[WebKit verification](webkit-verification.json) passed against production at 320, 390, 768 and 1440 pixels. It exercises search, split comparisons, correction links on reload, additional checks, the research index and horizontal overflow. Run `npm run test:webkit` after building to check the current checkout. Run `node scripts/check_webkit.cjs` to check production. The [updated action pins](https://github.com/Chava-Sai/patchpilot/actions/runs/51252054106) also passed both GitHub CI jobs.
