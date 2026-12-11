---
name: "PatchPilot"
description: "A compact graphite software repair review instrument"
colors:
  bg: "#0f1217"
  surface: "#181d25"
  ink: "#eef1f6"
  muted: "#a8b3c4"
  line: "#2d3542"
  accent: "#93b1ff"
  selected: "#253450"
  code: "#111720"
  code-ink: "#e7ecf3"
  success: "#8bcea8"
  danger: "#efaaa6"
  action: "#345ee1"
  action-hover: "#416dea"
  action-ink: "#fff"
  secondary-surface: "#222b39"
  control-ink: "#e1e8f3"
  issue-surface: "#141a22"
  header-surface: "#14191f"
  footer-surface: "#12171e"
  field-surface: "#111923"
  source-label: "#1b2636"
  source-muted: "#b7c8df"
  stage-selected: "#243654"
  stage-ink: "#d1dfff"
  tab-muted: "#a4b2c9"
  tab-selected: "#c8d9ff"
  tab-rule: "#89aaff"
  added: "#213e31"
  added-text: "#e0eee5"
  removed: "#4a3034"
  removed-text: "#f1e2e4"
typography:
  headline:
    fontFamily: "Instrument, sans-serif"
    fontSize: "36px"
    fontWeight: 500
    lineHeight: 1.15
    letterSpacing: "-0.035em"
  title:
    fontFamily: "Instrument, sans-serif"
    fontSize: "21px"
    fontWeight: 500
    lineHeight: 1.3
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Instrument, sans-serif"
    fontSize: "16px"
    lineHeight: 1.5
  issue-body:
    fontFamily: "Instrument, sans-serif"
    fontSize: "14px"
    lineHeight: 1.65
  label:
    fontFamily: "Instrument, sans-serif"
    fontSize: "13px"
  control:
    fontFamily: "Instrument, sans-serif"
    fontSize: "14px"
    fontWeight: 500
  code:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "13px"
    lineHeight: 1.85
rounded:
  badge: "3px"
  segmented: "5px"
  control: "6px"
  toast: "8px"
  workbench: "10px"
  dialog: "12px"
spacing:
  tight: "6px"
  related: "8px"
  compact: "12px"
  inset: "16px"
  control: "20px"
  group: "24px"
  section: "40px"
components:
  button-primary:
    backgroundColor: "{colors.action}"
    textColor: "{colors.action-ink}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  button-primary-hover:
    backgroundColor: "{colors.action-hover}"
    textColor: "{colors.action-ink}"
  button-secondary:
    backgroundColor: "{colors.secondary-surface}"
    textColor: "{colors.control-ink}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  field:
    backgroundColor: "{colors.field-surface}"
    textColor: "#eef3fa"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  navigation:
    textColor: "#a7b3c6"
    height: "44px"
  workbench:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.workbench}"
  phase-current:
    backgroundColor: "{colors.stage-selected}"
    textColor: "{colors.stage-ink}"
    rounded: "{rounded.control}"
    padding: "6px 10px"
  evidence-tab:
    textColor: "{colors.tab-muted}"
    padding: "8px 2px"
    height: "54px"
  source-panel:
    height: "300px"
    backgroundColor: "{colors.code}"
    textColor: "{colors.code-ink}"
    typography: "{typography.code}"
---

# Design System: PatchPilot

## Overview

**Creative North Star: "The compact review instrument"**

PatchPilot puts a reported issue beside its proposed patch and verification evidence. Layered graphite surfaces, fine slate rules, pale interface text and a deeper source surface create a compact working interface. A cobalt primary action and lighter blue selection and focus states give the dark materials a clear point of emphasis.

Self-hosted Instrument Sans carries headings and interface copy. Platform monospace distinguishes source, file paths, trace identifiers and timings. Useful density and connected panes make the evidence the visual focus. Motion supplies immediate control feedback, transient notifications and a short phase-summary change; content is visible from first render.

This document records the graphite refinement implemented in `frontend/src/main.tsx` and `frontend/src/style.css`. The user rejected the earlier storm/yellow treatment and then described the compact white version as too plain. After seeing the graphite preview, the user asked to continue. This authorizes the refinement; it is not a formal quality approval. Archived v3 design files and the earlier Taste PASS describe a former implementation; that PASS is historical evidence, not certification of the current design. The superseded compact white specification is archived in v4.

**Key Characteristics:**
- Compact title followed directly by the usable review workbench.
- Issue context and repair stages beside dark source evidence on desktop.
- Layered graphite material hierarchy with a cobalt action and pale-blue selection and focus.
- Content-sized supporting method and measurement sections.
- Visible evidence boundaries, recorded replay and human review.

## Colors

Graphite surfaces vary by working role, with pale text and a deeper source field. The frontmatter contains normative color values; the final graphite CSS overrides are authoritative.

### Primary
- **Pale blue focus** (`accent`): keyboard outline and input caret. The root `selected` token is retained as the implemented palette primitive; stage selection uses its own component treatment.
- **Cobalt action / Action hover / Action ink** (`action`, `action-hover`, `action-ink`): the primary replay button and its white text.
- **Current-stage blue** (`stage-selected`, `stage-ink`): selected stage background and text. Its number uses a lighter blue fill with dark text.
- **Evidence blue** (`tab-selected`, `tab-rule`): selected tab text and underline.

### Secondary
- **Verification green / Failure red** (`success`, `danger`): explicit result statuses on dark surfaces.
- **Added / Removed** (`added`, `added-text`, `removed`, `removed-text`): diff lines retain their plus/minus signs and readable foregrounds.

### Neutral
- **Deep canvas / Graphite surface / Issue surface** (`bg`, `surface`, `issue-surface`): page, connected frame and darker context column.
- **Header / Footer / Field surfaces** (`header-surface`, `footer-surface`, `field-surface`): subtle dark steps distinguish global chrome and editable fields.
- **Pale ink / Muted / Control ink** (`ink`, `muted`, `control-ink`): main copy, explanatory copy and secondary controls.
- **Secondary control surface** (`secondary-surface`): secondary buttons stand slightly above the main frame.
- **Slate rule** (`line`): toolbar, context and evidence boundaries. Stronger frame and field borders remain component-specific.
- **Source / Source ink / Source label / Source muted** (`code`, `code-ink`, `source-label`, `source-muted`): source window, source text, file strip and metadata.
- **Quiet tab text** (`tab-muted`): inactive evidence labels.

**The Evidence Rule.** Use text, signs and explicit outcome labels alongside status color. Passing checks provide evidence, not a correctness guarantee.

## Typography

**Interface font:** Instrument Sans, self-hosted under the CSS family `Instrument`, with sans-serif fallback. Regular, medium and semibold font files are present. **Source font:** the platform monospace stack in the frontmatter.

The main title, “Review the proposed fix.”, uses the headline role rather than a display scale. Its short supporting sentence stays close to the workbench. The selected issue and supporting section headings use the title role; body copy within the issue pane uses the smaller issue-body role. Metadata and controls remain compact and sentence case.

The desktop headline reduces to (32px) at tablet widths, (29px) on phones and (27px) at the narrow-phone breakpoint. Issue titles are (21px) by default, (20px) below the compact-desktop breakpoint, (19px) on tablets, (20px) on phones and (19px) on narrow phones. Code becomes (12px) with line-height (1.9) on phones. Base text uses the body role, while panel copy ranges from (12px) metadata to (15px) title support. The title support is limited to (70ch); supporting method copy to (58ch).

**The Source Rule.** Use monospace for source, identifiers and timing; keep explanations in Instrument Sans.

## Layout

The page is a working instrument with naturally sized supporting content. The desktop header is (72px) tall and the phone header (64px). The main review section starts with (38px) top padding, followed by a compact title row with (24px) below it. There is no hero-sized section or viewport minimum for the page's content sections.

The shared container is `calc(100% - 96px)` with a (1280px) maximum. The desktop review frame is a connected two-column grid: a (300px) issue pane and flexible evidence pane. The issue pane contains the title, path, description, run facts, four stages and selected-stage summary. The evidence pane holds “Code change”, “Test evidence” and “Trace”, view controls, the working evidence area, check overview and recorded replay. The main title's action is “Replay recorded repair”; header navigation still links to “Inspect a repair”.

At widths of (701px) and above, the source panel has a fixed (300px) height and flex basis. It does not stretch to fill the taller issue pane. Below it, verification uses one column of four rows, each with a (38px) minimum height; labels and outcomes sit inline. This overview uses (14px 20px) padding, (6px) row gaps and fills the remaining evidence-column space. Source content scrolls within its evidence area; split source is side-by-side on desktop. Checks and trace use a (445px) height and (440px) minimum. The supporting “From issue to draft.” and “Development results.” sections form a two-column grid (1.05fr / 1fr, 64px gap), padded (40px) above and (36px) below, without forced screen-height spacing.

- At (1600px) and wider, the container maximum is (1360px), page inset totals (128px), issue column is (320px). The final source-height override keeps source at (300px).
- At (1100px) and below, page inset totals (64px) and the issue column is (270px); control spacing contracts.
- At (701–900px), the issue column is (235px), the evidence toolbar wraps into two rows and checks stack. The final source-height override keeps source at (300px).
- At (700px) and below, page inset totals (32px), the header uses a menu, and context stacks before evidence. Repair stages become four equal columns; evidence tabs remain visible above their view controls. Unified source is (310px) tall. Split source stacks Before and After as a naturally sized group with no fixed combined panel height; each source body has a (130px) minimum and (230px) maximum, scrolling only longer content. Checks and trace use (430px). Supporting content and the footer wrap naturally.
- At (370px) and below, page inset totals (28px) and selected text sizes contract further.

## Elevation & Depth

Working surfaces are flat, opaque graphite layers separated by slate rules. The page, header, issue pane, frame, fields and source each have deliberate dark values. Toolbars and check summaries share the graphite frame surface; checks and trace use a separate dark panel. No atmospheric gradient or photographic layer sits behind the evidence.

- **Dialog:** `0 24px 80px rgba(20, 28, 42, 0.2)` over an opaque dimming overlay (`rgba(3, 7, 13, 0.72)`).
- **Toast:** `0 8px 32px rgba(20, 28, 42, 0.15)` for transient feedback.

**The Flat Surface Rule.** Use borders and opaque tonal changes for working surfaces. Reserve shadows for modal dialogs and transient notifications.

## Shapes

Controls use the small radii in the frontmatter. The connected workbench has (10px) corners, dialogs (12px), and notifications (8px). Segmented controls use (5px) outer and (3px) inner corners. Source panes are rectangular inside the shared frame. Stage numbers and replay controls are circular. Fine one-pixel borders establish adjacency; the interface does not rely on floating card stacks.

## Components

### Buttons and navigation

Primary buttons are cobalt, medium-weight and compact, with a (42px) minimum height. Secondary buttons use a raised graphite fill, pale text and a slate border. Both use the frontmatter padding, fine-pointer hover feedback and a brief pressed scale of (0.98). Header links are (14px) with a (44px) minimum height; the command trigger and icon controls are denser on desktop. On phones, primary and secondary buttons, header actions, workbench icons, view controls and replay/reset targets have a (44px) minimum height; replay/reset targets are (44px) square. Stage buttons use (64px). Preserve the implemented per-control sizing rather than claiming a universal touch height.

Keyboard focus is a pale-blue (2px) outline offset by (3px), with transition disabled. Disabled controls use opacity (0.45). The mobile-menu trigger is hidden on desktop. The navigation switches to a dark graphite dropdown under the phone header; the source panel remains in normal page flow.

### Workbench and repair selection

A graphite, fine-bordered frame contains the full review surface. The top strip has a (64px) minimum height with (10px 18px) padding. “Repair attempt” labels the native selector, with refresh and local-only actions alongside it. The phone selector and controls wrap to preserve access to private repair controls when enabled.

### Repair stages

“Reproduce”, “Generate”, “Verify” and “Review” are explicit buttons. Current selection uses a blue graphite fill, a slate-blue border, pale text and a light-blue number with dark ink; completed stages use quiet green verification treatment. Desktop stages form a vertical list beside evidence. Phone stages form four equal columns. The phase summary changes over (180ms), moving only (5px) with opacity; reduced motion removes its transform entrance and exit.

### Evidence tabs and source

Selected tabs use a light-blue (2px) bottom rule plus pale-blue, medium-weight text. Keyboard arrows, Home and End select evidence tabs. Counts use small slate rectangular badges. Unified and split code controls have an explicit pressed state.

Source is real inspectable content with line numbers, wrapping and internal scrolling. Desktop source stays (300px) tall so a short patch does not expand into an empty field; the verification summary below is a single column with inline outcomes. On phones, split Before/After panels stack with a natural combined height so the candidate stays visible; only long source bodies scroll. Diff additions and removals retain signs as well as color. The source label separates path and language metadata from code. Test evidence exposes expandable details; trace uses identifiers, timings and ordinary event rows.

### Replay, status and dialogs

“Replay recorded repair” and the playback bar operate saved stages. Keep the “Replay ≠ a new AI run” boundary explicit where it is displayed, and retain recorded-playback wording across sizes. The replay track is a thin progress line with a (100ms) linear width transition, not a model-completion estimate. Success, expected baseline failure and actual failure use explicit labels and distinct icon treatment.

Search and private repair dialogs are centered, scrollable graphite surfaces (maximum width 590px), with labelled fields and visible error copy. Form controls have a (44px) minimum height. Fields are deeper graphite with pale text and stronger slate borders. The modal overlay darkens the page, and notifications use a blue graphite fill with pale text and remain dismissible. Dialogs and notifications provide short state feedback; no decorative entrance or letter-scatter sequence is part of this system. The loading spinner runs at (900ms); reduced motion disables it. Global reduced-motion styles shorten CSS effects to (0.01ms), and Motion's user preference handles transform feedback.

## Do's and Don'ts

### Do
- Do keep issue selection, source, checks, trace and recorded replay directly usable.
- Do align the title, workbench, supporting sections and footer to shared page edges.
- Do preserve visible keyboard focus, semantic selected states and explicit check labels.
- Do stack issue context before evidence on phones and let supporting content determine section height.
- Do distinguish recorded playback, public saved evidence and private local execution.
- Do honor reduced motion for phase changes, notifications, spinners and replay feedback.

### Don't
- Don't restore the rejected storm-gray, pale-sky and sun-yellow treatment or the too-plain white working surfaces.
- Don't add an oversized marketing hero, desk photograph, viewport-height sections or decorative scatter effect.
- Don't turn source, tests or failure details into decorative cards or synthetic live activity.
- Don't present replay as a new AI run or a completion estimate.
- Don't imply that a passing fixture, pilot result or historical design gate certifies correctness or the current redesign.
