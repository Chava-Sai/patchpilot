---
name: PatchPilot
description: "A deep teal workbench for reviewing code changes and replaying recorded repairs."
colors:
  bg: "#081716"
  header: "#061614"
  panel: "#102321"
  panel-deep: "#0d1e1d"
  raised: "#192f2d"
  raised-hover: "#2f4844"
  line: "#29413e"
  ink: "#faf5e9"
  muted: "#aac0bc"
  subtle: "#95ada9"
  prose: "#c3d4ce"
  accent: "#ff793c"
  accent-hover: "#ff915d"
  action-ink: "#201205"
  emphasis: "#ff904f"
  focus: "#ffc494"
  report-accent: "#ff8953"
  report-link: "#ffab80"
  success: "#79d9a8"
  danger: "#ff988f"
  expected: "#ffd096"
  code: "#0a1919"
  code-ink: "#deebe6"
  added: "#103827"
  added-sign: "#8ce4af"
  removed: "#432728"
  removed-sign: "#ffa59b"
  keyword: "#ffa67f"
  string: "#a4e6c4"
  function: "#ffda90"
  literal: "#99dbff"
  comment: "#adbdba"
  current: "#243a34"
  pressed: "#2b433e"
  count: "#233b38"
  count-ink: "#c5d8d2"
typography:
  display:
    fontFamily: "Instrument, sans-serif"
    fontSize: "clamp(46px, 4.75vw, 77px)"
    fontWeight: 550
    lineHeight: 1.05
    letterSpacing: "-0.04em"
  emphasis:
    fontFamily: "InstrumentSerif, serif"
    fontSize: "1.13em"
    fontWeight: 400
    lineHeight: 1.05
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Instrument, sans-serif"
    fontSize: "clamp(25px, 2vw, 32px)"
    fontWeight: 600
    lineHeight: 1.16
    letterSpacing: "-0.03em"
  title:
    fontFamily: "Instrument, sans-serif"
    fontSize: "clamp(24px, 2vw, 30px)"
    fontWeight: 600
    lineHeight: 1.16
    letterSpacing: "-0.03em"
  body:
    fontFamily: "Instrument, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  report-body:
    fontFamily: "Instrument, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.65
  action:
    fontFamily: "Instrument, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.5
  tab:
    fontFamily: "Instrument, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1.5
  label:
    fontFamily: "Instrument, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.5
  count:
    fontFamily: "Instrument, sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.5
  code:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "13.5px"
    lineHeight: 1.91
rounded:
  segment: "4px"
  count: "5px"
  field: "6px"
  button: "7px"
  row: "8px"
  dialog: "12px"
  workbench: "14px"
spacing:
  tight: "4px"
  label: "6px"
  related: "8px"
  compact: "12px"
  inset: "16px"
  gutter: "20px"
  group: "24px"
  section: "44px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.action-ink}"
    typography: "{typography.action}"
    rounded: "{rounded.button}"
    padding: "0 18px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-replay:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.action-ink}"
    typography: "{typography.action}"
    rounded: "{rounded.button}"
    padding: "0 21px"
  button-secondary:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.ink}"
    typography: "{typography.action}"
    rounded: "{rounded.button}"
    padding: "0 18px"
  button-secondary-hover:
    backgroundColor: "{colors.raised-hover}"
  field:
    backgroundColor: "{colors.code}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "10px 12px"
  navigation:
    backgroundColor: "{colors.header}"
    textColor: "{colors.muted}"
    height: "68px"
  navigation-current:
    textColor: "{colors.ink}"
  count:
    backgroundColor: "{colors.count}"
    textColor: "{colors.count-ink}"
    typography: "{typography.count}"
    rounded: "{rounded.count}"
    padding: "0 6px"
  workbench:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.workbench}"
  repair-current:
    backgroundColor: "{colors.current}"
    textColor: "{colors.ink}"
    rounded: "{rounded.row}"
    padding: "13px 10px"
  evidence-tab:
    textColor: "{colors.muted}"
    typography: "{typography.tab}"
  evidence-tab-selected:
    textColor: "{colors.ink}"
  layout-switch:
    textColor: "{colors.muted}"
    typography: "{typography.label}"
    rounded: "{rounded.segment}"
    padding: "0 10px"
  layout-switch-pressed:
    backgroundColor: "{colors.pressed}"
    textColor: "{colors.ink}"
  source:
    backgroundColor: "{colors.code}"
    textColor: "{colors.code-ink}"
    typography: "{typography.code}"
    padding: "12px 0"
  dialog:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.dialog}"
---

# Design System: PatchPilot

## Overview

**Creative North Star: "The flight recorder"**

A reviewer can follow a repair from the first failing test to the proposed change and back again. The selected issue, code and check results share one deep teal frame. Fine dividers and aligned numbers make it easy to compare two lines or spot a failed check.

The orange airplane in the wordmark reappears over mountain ridges in the original pixel art. The same orange draws the eye to replay and marks the current step. The illustration stays clear of the evidence, where cream text, explicit verdicts and a darker source pane take priority.

**Key Characteristics:**
- An orange airplane and a single italic word in the introduction.
- Connected teal panes with a clear boundary around source code.
- Numbered replay stages and separate controls for human review.
- Signed code changes and test outcomes that remain legible without color.

## Colors

Warm accents mark actions against a family of dark blue-green surfaces. The values above follow the application stylesheet, with separate accents for the public reports.

### Primary

- **Flight orange** (`accent`) fills the replay button and current stage number. It also marks the current page and selected tab. Pair it with dark brown lettering (`action-ink`) on buttons and use the lighter orange (`accent-hover`) on hover.
- **Apricot** (`emphasis`) picks out the italic word. The guides use their own lighter orange (`report-accent`) for emphasis and peach (`report-link`) for links.
- **Pale peach** (`focus`) outlines keyboard focus on the workbench and in the guides.

### Secondary

- **Mint** (`success`) marks passing checks. **Coral** (`danger`) flags a failed check or form error. **Amber** (`expected`) distinguishes a reproduced bug in the baseline from a new failure.
- **Pine and brick** (`added`, `removed`) span the full width of changed lines. Brighter signs and line numbers stand apart from the syntax colors.
- **Syntax colors** distinguish peach keywords, green strings, gold function names, blue literals and gray comments. Preserve these within changed lines.

### Neutral

- **Deep teal** (`bg`) continues from the workbench into the guides. A darker header and thin green-gray rules (`line`) separate navigation and content.
- **Panel teal** (`panel`) holds the selected repair. Use the deeper shade (`panel-deep`) for history and the check summary, and the raised shade (`raised`) for secondary buttons and notifications. Selected repairs and pressed segments have distinct lighter fills.
- **Cream** (`ink`) carries headings and selected controls. Use pale gray-green (`prose`) for long reading, muted green (`muted`) for supporting labels and the quieter shade (`subtle`) for metadata and line numbers.
- **Source teal** (`code`) sits behind code and form values. Pale source text (`code-ink`) keeps punctuation visible between highlighted tokens.

**The Evidence Rule.** Pair each result with a readable verdict or symbol. Keep missing coverage visible even when the issue tests pass.

## Typography

Instrument Sans is self-hosted as `Instrument`. It carries headings, controls and explanations. Instrument Serif italic is loaded as `InstrumentSerif` in the app and `SerifAccent` in guides. Source text uses the platform monospace stack.

### Hierarchy

- **Display and emphasis** use tight spacing and a shared baseline. The final word of the introduction grows slightly in italic. Guide titles use the same pairing with a smaller accent (1.08em).
- **Headline and title** distinguish supporting sections from the selected issue. Keep the issue description close to its title and limit it to a readable measure (74ch).
- **Body and report body** use a more open line height in long-form guides. Supporting paragraphs in the workbench stop at a narrower measure (58ch).
- **Actions, tabs and labels** use sentence case. Keep counts compact and use tabular figures for counts, timings and aligned results.
- **Code** uses generous line spacing so a reviewer can follow indentation through a wrapped change. Keep paths, source, test output and trace identifiers in monospace.

**The Emphasis Rule.** Reserve the italic serif for a short accent in the page heading. Use Instrument Sans for issue titles, instructions and verdicts.

## Layout

The header, introduction, workbench and footer share centered edges (1312px maximum). Fluid side margins range from 20px to 100px on wide screens. Keep related icons and labels close (6–8px), inset groups of controls (12–16px) and give the description and evidence more room (20–26px). The two supporting columns share a single divider and generous vertical padding (44px).

The wide workbench joins a scrollable history column (265–340px) to a flexible evidence pane. The selected repair determines the height. On wide screens the replay bar follows the evidence and precedes the stage explanation.

- At 1200px and below, margins contract to 3.6vw and code steps down to 13px. At 1010px the history narrows to 230px and split code stacks Before over After.
- At 870px and below, a selector above the issue replaces the history list. Replay moves above evidence so the stage controls stay near the selected repair.
- At 740px and below, the header shrinks from 68px to 60px, navigation moves into a menu, margins become 20px and supporting sections stack.
- At 620px and below, the public introduction places the full airplane below the text and controls. The private introduction hides the panorama. Public history opens from “Choose a repair”. The private selector remains available. Tabs and view controls get separate rows.
- At 384px and below, margins shrink to 12px and the four replay stages take a row of their own.

Public guides use a narrower reading layout (90% width, 1100px maximum). A sticky contents list sits beside the article (745px maximum). At 840px and below, the contents collapse into a disclosure above the article. At 540px and below, side margins shrink to 16px and table cells use tighter padding.

## Elevation & Depth

Opaque fills and fine rules separate working areas. The panorama fades into the introduction at the left on wide screens and at the top on phones. It never sits behind the source or check output.

### Shadow Vocabulary

- **Mobile navigation** casts a short shadow over the introduction.
- **Dialogs** use the broadest shadow and a dark translucent backdrop.
- **Notifications** use a softer shadow near the lower edge of the screen.

**The Overlay Rule.** Reserve shadows for surfaces that temporarily cover content. Mark selections with a fill, a line or both.

## Shapes

A rounded frame encloses the workbench. Internal dividers and diff backgrounds run straight to the edges. Buttons and fields have tighter corners, with smaller radii on counts and segments. Circles distinguish playback, stage numbers and test icons. The angular airplane mark stays sharp alongside the rounded controls.

## Components

### Buttons

The orange primary button names the action. Replay pairs a play icon with a label and has a slightly larger desktop target (46px minimum). Standard primary and secondary buttons share a minimum height (44px). Secondary actions use raised teal and cream. Disabled buttons fade to 55% opacity.

On fine pointers, hover lightens the fill and lifts buttons slightly (1px). Keyboard focus uses a peach outline (2px) with a clear gap (3px). Inset the outline in clipped lists and code panels. Compact icon, stage and layout controls expand to at least 44px in both dimensions on coarse pointers.

### Counts

Place a small rectangular count beside its group or tab label. The same treatment shows the total at the end of the archive. Counts carry quantity. Test verdicts have their own labels and icons.

### Workbench and history

Each history row combines an outcome icon, issue title and smaller source identifier. The current row gains a subtle border, a lighter fill, a stronger title and an orange chevron. Keep long names wrappable. Search results open in a centered, scrollable dialog (590px maximum width).

### Inputs and fields

Search uses a transparent field in the dialog header. Private repair fields use the darker source fill, a green-gray border and a persistent label above each value. Keep values large enough for touch entry (16px) and place validation text with the form.

### Navigation

The current desktop link and selected evidence tab share an orange underline (2px) and cream text. The mobile menu uses separated rows. Keep search and repository shortcuts available beside the menu. In the evidence tab list, arrows move between views and Home and End select the first and last view.

### Source and test evidence

The file strip groups the path, change totals and copy action. Diff and Split share a segmented control with a visible pressed state. Source grows with the patch until it reaches its scroll limit (380px). Retain line numbers, change signs and gaps between distant hunks. On phones, code wraps at 12px with a hanging indent (2ch) that preserves copied whitespace.

The check summary opens expandable test rows. Separate an expected baseline failure from a regression, and identify extra checks separately from the official grade. When a follow-up exists, label the model patch and assistant revision individually. Replay, tests and run details continue to describe the recorded attempt.

### Replay and motion

The circular playback control sits beside reset and four numbered stages. An orange number marks the current stage. A thin track shows elapsed playback. The stage explanation follows the selected evidence. Keep private review decisions in their own row.

The introduction settles once, with the text arriving before the panorama finishes. Tab selection and stage summaries respond quickly (180ms). Respect reduced motion by removing CSS transitions and animations. The controls and outcome must remain understandable at rest.

## Do's and Don'ts

### Do

- Do keep the airplane clear of the title, controls and evidence at every width.
- Do give focus, selection and test outcomes distinct visual cues.
- Do preserve change signs, indentation and line numbers when wrapping source.
- Do keep the original result visible when a later check or revision changes the conclusion.

### Don't

- Don't use color alone to distinguish passed, failed and untested cases.
- Don't obscure evidence with artwork, loading effects or decorative motion.
- Don't present a replay as a new run or a passing test as human approval.
- Don't combine a separate revision with the recorded model score.
