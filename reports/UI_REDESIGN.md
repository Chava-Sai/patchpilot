# PatchPilot UI redesign — 10 December 2026

Live: https://patchpilot-chava-sai.vercel.app/

Editable Figma reference: https://www.figma.com/design/VCcFm0LqA4aQjagehcewih?node-id=2-2

## Delivered

The rejected navy dashboard was replaced with a light editorial repair journal. The implementation uses React 19, TypeScript, Vite, Motion, Radix Dialog and Lucide, with self-hosted Instrument Sans/Serif and a credited illustrative developer-workspace photograph. Figma contains editable page layers, a reusable replay control and paint styles. Captured CSS font aliases were normalized to editable Instrument Sans fonts.

The public journal offers recorded stage playback with pause/resume/reset, issue search through Command/Ctrl-K, keyboard-operated evidence tabs, diff/split comparison, expandable actual test logs, trace identifiers and downloadable JSON. Replay is explicitly labelled as recorded playback. Private owner mode retains asynchronous repair submission, review decisions and draft PR publication. No merge action exists.

Mobile evidence controls use two rows and 44px touch targets. Reduced motion removes entrance and panel movement. Changed source rows include accessible added/removed labels. Dialogs trap focus, restore it to the opener, and lock scrolling through the external stylesheet. Library-injected inline styles were removed without weakening the Content Security Policy.

## Verification

- Production build and type checking passed.
- 27 Python tests and 10 receiver security tests passed.
- Nine compiled-UI Playwright tests passed, including actual scripted submission, accepted/rejected review states, regression refusal, replay pause/resume/reset, source comparison, keyboard search/tabs, download contents and load-error recovery.
- Full-page Axe WCAG 2 A/AA and 2.1 AA scans reported no violations at 1440, 1024, 768, 390 and 320px; no document overflow was measured.
- Additional dialog and split-view checks passed at 1440px and 320px with touch emulation. Private repair-form accessibility and focus restoration passed. No console errors or policy violations occurred in those final checked states.
- The deployed site passed desktop/phone accessibility and public exposure checks. Private APIs and credential paths returned 404; an unsigned webhook returned 401; public evidence contained no session token.
- The live site was visually inspected in Safari. Automated functional tests used Chromium; this is not exhaustive cross-browser or assistive-technology certification.

Final screenshots are under `reports/screenshots/`. Machine-readable deployment and interaction evidence is in `reports/public-verification.json` and `reports/interaction-states.json`.

## Independent design review

The independent reviewer initially requested accessible source-change labels, a closeable method accordion, and display-size/tracking/entrance corrections. Its correction-scope review marked all three resolved and observed no visual regressions across the five recaptured widths. This is a correction-scope pass, not an unrestricted claim that every design rule passed.

## Outstanding style-check limitations

Taste's automated marketing-page gate returned **FAIL: 53 findings** on its first run against the owner-mode development route. It remains unwaived and was not rerun or represented as a pass. The raw findings remain in `.taste-skill/gate.json`.

Several findings enforce a prescribed marketing skeleton (specific wrapper names, one section per screen, uniform heading sizes, filled closing whitespace, visual material in every section), whereas this interface deliberately embeds an operative evidence workbench. Other findings concerned contrast, small touch controls, command-menu state, fragment links, and source clipping. Concrete contrast, touch, menu-state and link issues were corrected and verified through the checks above; horizontally scrollable source remains intentional. The gate also reported footer overlap with clipped items in the scrollable local issue history. Its remaining findings have not been individually certified or waived. **The Taste gate has not passed.**

## Research and hosting boundary

The UI retains the existing three-task educational development evidence. It makes no held-out accuracy, SWE-bench score or human acceptance claim. Public visitors cannot start repairs. The hosted receiver still depends on the owner's running Mac for Ollama and Kubernetes execution. No paid hosting, API plan or domain was provisioned by this redesign.
