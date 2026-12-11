import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AnimatePresence,
  motion,
  MotionConfig,
  useReducedMotion,
} from "motion/react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  Play,
  Pause,
  RotateCcw,
  Check,
  CheckCheck,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Download,
  ExternalLink,
  FileCode2,
  GitBranch,
  GitPullRequest,
  Keyboard,
  Menu,
  Search,
  ShieldCheck,
  Terminal,
  Timer,
  X,
  Plus,
  Minus,
  ArrowUpRight,
  Command,
  LoaderCircle,
} from "lucide-react";
import type { State, Run, Runtime, Case } from "./types";
import "./style.css";
const local =
  location.hostname === "127.0.0.1" || location.hostname === "localhost";
const publicMode =
  !local || new URLSearchParams(location.search).has("preview");
const phaseNames = ["Reproduce", "Generate", "Verify", "Review"];
const titles: Record<string, string> = {
  "mean-empty": "The empty average",
  "slug-whitespace": "The whitespace trap",
  "chunk-tail": "The missing last chunk",
};
const statuses: Record<string, string> = {
  queued: "Queued",
  running: "Repairing",
  ready_for_review: "Checks passed",
  regression_detected: "Regression found",
  not_resolved: "Not resolved",
  execution_error: "Execution stopped",
  baseline_failed: "Baseline mismatch",
  interrupted: "Interrupted",
  cancelled: "Cancelled",
  integration_error: "Delivery stopped",
};
function original(run: Run) {
  return (
    run.patch
      .split("\n")
      .filter(
        (l) =>
          !l.startsWith("---") &&
          !l.startsWith("+++") &&
          !l.startsWith("@@") &&
          (l.startsWith(" ") || l.startsWith("-")),
      )
      .map((l) => l.slice(1))
      .join("\n") || "Select a repair to inspect its source."
  );
}
function download(run: Run) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(run, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = `patchpilot-${run.id}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function Mark() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 32 32"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M7 27V5h10a8 8 0 0 1 0 16h-5"
        stroke="currentColor"
        strokeWidth="3.3"
      />
      <path d="m13 10 6 6-6 6" stroke="currentColor" strokeWidth="3.3" />
    </svg>
  );
}
function Button({
  children,
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={`button btn ${className.includes("primary") ? "btn--primary" : "btn--secondary"} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
function Syntax({ line }: { line: string }) {
  return (
    <>
      {line
        .split(
          /('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\b(?:def|return|if|not|raise|for|in|else|True|False|None)\b|\b\d+\b|#.*$)/g,
        )
        .map((part, i) => (
          <span
            key={i}
            className={
              /^['"]/.test(part)
                ? "token-string"
                : /^(def|return|if|not|raise|for|in|else)$/.test(part)
                  ? "token-keyword"
                  : /^\d+$/.test(part)
                    ? "token-number"
                    : part.startsWith("#")
                      ? "token-comment"
                      : ""
            }
          >
            {part}
          </span>
        ))}
    </>
  );
}
function Source({
  source,
  label,
  changed = false,
}: {
  source: string;
  label: string;
  changed?: boolean;
}) {
  return (
    <div className={"source " + (changed ? "source-candidate" : "")}>
      <div className="source-label">
        <span className="source-dot" />
        {label}
        <span className="source-language">Python</span>
      </div>
      <pre
        tabIndex={0}
        aria-label={label === "Original source" ? label : label + " source"}
      >
        {source
          .trimEnd()
          .split("\n")
          .map((line, i) => (
            <div className="code-line" key={i}>
              <span className="line-number" aria-hidden="true">
                {i + 1}
              </span>
              <code>
                <Syntax line={line} />
              </code>
            </div>
          ))}
      </pre>
    </div>
  );
}
function Diff({ patch }: { patch: string }) {
  return (
    <div className="diff-source">
      <div className="source-label">
        <GitBranch size={14} />
        Proposed change<span className="source-language">Unified diff</span>
      </div>
      <pre tabIndex={0} aria-label="Proposed source diff">
        {patch
          .split("\n")
          .filter((l) => !l.startsWith("---") && !l.startsWith("+++"))
          .map((line, i) => (
            <div
              key={i}
              className={
                "code-line " +
                (line.startsWith("+")
                  ? "added"
                  : line.startsWith("-")
                    ? "removed"
                    : line.startsWith("@@")
                      ? "hunk"
                      : "")
              }
            >
              <span className="diff-sign" aria-hidden="true">
                {line.startsWith("+") ? (
                  <Plus size={12} />
                ) : line.startsWith("-") ? (
                  <Minus size={12} />
                ) : null}
              </span>
              {(line.startsWith("+") || line.startsWith("-")) && (
                <span className="sr-only">
                  {line.startsWith("+") ? "Added line: " : "Removed line: "}
                </span>
              )}
              <code>
                {line.startsWith("@@") ? (
                  line
                ) : (
                  <Syntax line={/^[+\- ]/.test(line) ? line.slice(1) : line} />
                )}
              </code>
            </div>
          ))}
      </pre>
    </div>
  );
}
// Keep modal scroll locking in our stylesheet; the library overlay injects inline CSS.
let modalLocks = 0;
function DialogBackdrop() {
  useEffect(() => {
    modalLocks += 1;
    document.body.classList.add("dialog-open");
    return () => {
      modalLocks -= 1;
      if (modalLocks === 0) document.body.classList.remove("dialog-open");
    };
  }, []);
  return <div className="dialog-overlay" aria-hidden="true" />;
}

function App() {
  const [loaded, setLoaded] = useState(false);
  const [data, setData] = useState<State>({ runs: [], cases: [] });
  const [runtime, setRuntime] = useState<Runtime | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [phase, setPhase] = useState(3);
  const [playing, setPlaying] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [view, setView] = useState("diff");
  const [tab, setTab] = useState("code");
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");
  const [menu, setMenu] = useState(false);
  const [command, setCommand] = useState(false);
  const commandOpener = useRef<HTMLElement | null>(null);
  const openCommand = (opener?: HTMLElement) => {
    commandOpener.current = opener || (document.activeElement as HTMLElement);
    setCommand(true);
  };
  const [query, setQuery] = useState("");
  const [repairOpen, setRepairOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [copied, setCopied] = useState(false);
  const token = useRef("");
  const playbackTime = useRef(0);
  const [replayVersion, setReplayVersion] = useState(0);
  const reduced = useReducedMotion();
  const run =
    data.runs.find((r) => r.id === selectedId) ||
    data.runs.find((r) => r.kind === "ai") ||
    data.runs[0];
  const active = !!run && ["running", "queued"].includes(run.status);
  useEffect(() => {
    if (run && !["running", "queued"].includes(run.status)) {
      setPhase(3);
    }
  }, [run?.id, run?.status]);
  const notify = useCallback((message: string) => {
    setToast(message);
  }, []);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(""), 4000);
    return () => clearTimeout(id);
  }, [toast]);
  const request = useCallback(async (path: string, body?: unknown) => {
    if (publicMode && body)
      throw Error(
        "This is a recorded public preview. Live execution and review stay private.",
      );
    const response = await fetch(path, {
      method: body ? "POST" : "GET",
      headers: body
        ? {
            "Content-Type": "application/json",
            "X-PatchPilot-Token": token.current,
          }
        : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    let result;
    try {
      result = await response.json();
    } catch {
      throw Error("The server returned an unreadable response. Try again.");
    }
    if (!response.ok)
      throw Error(result.error || "Could not load the repair. Try again.");
    return result;
  }, []);
  const refresh = useCallback(async () => {
    const next: State = await request(
      publicMode ? "/evidence.json" : "/api/state",
    );
    if (!Array.isArray(next.runs) || !Array.isArray(next.cases))
      throw Error("The evidence is incomplete. Try again.");
    token.current = next.token || "";
    setData(next);
    setLoaded(true);
    setError("");
  }, [request]);
  useEffect(() => {
    refresh().catch((e) => setError(e.message));
    if (!publicMode) {
      request("/api/runtime")
        .then(setRuntime)
        .catch(() => {});
      const poll = setInterval(() => refresh().catch(() => {}), 1500);
      return () => clearInterval(poll);
    }
  }, [refresh, request]);
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape" && menu) {
        setMenu(false);
        document
          .querySelector<HTMLButtonElement>(".mobile-menu")
          ?.focus({ preventScroll: true });
      }
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (command) setCommand(false);
        else openCommand();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [menu, command]);
  useEffect(() => {
    if (menu)
      document
        .querySelector<HTMLAnchorElement>(".navigation a")
        ?.focus({ preventScroll: true });
  }, [menu]);
  useEffect(() => {
    if (command) setMenu(false);
  }, [command]);
  useEffect(() => {
    if (!playing || !run) return;
    const start = performance.now() - playbackTime.current * 1000;
    const id = setInterval(() => {
      const t = (performance.now() - start) / 1000;
      playbackTime.current = Math.min(t, 4.8);
      setElapsed(playbackTime.current);
      const next = Math.min(3, Math.floor(t / 1.2));
      setPhase(next);
      if (t >= 4.8) {
        setPlaying(false);
        setPhase(3);
      }
    }, 50);
    return () => clearInterval(id);
  }, [playing, run?.id, replayVersion]);
  const select = (id: string) => {
    setSelectedId(id);
    setPlaying(false);
    setPhase(3);
    setElapsed(0);
    playbackTime.current = 0;
    setCommand(false);
    setQuery("");
  };
  const replay = () => {
    if (!run) return;
    setPhase(0);
    setTab("code");
    playbackTime.current = 0;
    setElapsed(0);
    setReplayVersion((v) => v + 1);
    setPlaying(true);
    document.getElementById("workbench")?.scrollIntoView({
      behavior: reduced ? "instant" : "smooth",
      block: "start",
    });
  };
  const displayedPhase = active
    ? run.events.length < 2
      ? 0
      : run.events.length < 3
        ? 1
        : 2
    : phase;
  const valid = run?.status === "ready_for_review";
  async function review(decision: string) {
    try {
      await request("/api/review", { id: run?.id, review: decision });
      await refresh();
      notify(
        decision === "accepted"
          ? "Review recorded. Nothing was merged."
          : "Changes requested.",
      );
    } catch (e) {
      notify((e as Error).message);
    }
  }
  async function publish() {
    try {
      setSubmitting(true);
      await request("/api/publish", { id: run?.id });
      await refresh();
      notify("Draft pull request created. Human review is pending.");
    } catch (e) {
      notify((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  }
  async function copy() {
    if (!run) return;
    try {
      await navigator.clipboard.writeText(run.patch);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      notify("Clipboard unavailable. Download the evidence instead.");
    }
  }
  return (
    <MotionConfig reducedMotion="user">
      <header className="site-header nav" id="top">
        <div className="wrap">
          <a className="skip-link" href="#main">
            Skip to content
          </a>
          <a className="wordmark" href="#top" aria-label="PatchPilot home">
            <Mark />
            PatchPilot<span aria-hidden="true">.</span>
          </a>
          <nav
            id="mobile-links"
            aria-label="Main navigation"
            className={menu ? "navigation open" : "navigation"}
          >
            <a href="#workbench" onClick={() => setMenu(false)}>
              Inspect a repair
            </a>
            <a href="#method" onClick={() => setMenu(false)}>
              The pipeline
            </a>
            <a href="#research" onClick={() => setMenu(false)}>
              Project status
            </a>
          </nav>
          <div className="header-actions">
            <button
              className="command-trigger"
              aria-expanded={command}
              aria-haspopup="dialog"
              onClick={(e) => openCommand(e.currentTarget)}
              aria-label="Open command menu"
            >
              <Search size={18} />
              <kbd>⌘ K</kbd>
            </button>
            <button
              className="mobile-menu icon-button"
              onClick={() => setMenu((v) => !v)}
              aria-label={menu ? "Close navigation" : "Open navigation"}
              aria-expanded={menu}
              aria-controls="mobile-links"
            >
              {menu ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main id="main">
        <section
          className="review-section section"
          id="workbench"
          aria-labelledby="workbench-title"
        >
          <div className="wrap">
            <div className="section-heading">
              <div className="workspace-title">
                <h1 id="workbench-title" tabIndex={-1}>
                  Review the proposed fix.
                </h1>
                <p>
                  Compare the code, inspect the checks, and keep the merge
                  decision yours.
                </p>
              </div>
              <Button
                className="primary"
                onClick={replay}
                disabled={!run || active}
              >
                <Play size={15} fill="currentColor" />
                Replay recorded repair
              </Button>
            </div>
            <div
              data-visual="interactive-source-review"
              className="workbench app-frame ui app"
              role="region"
              aria-label="Interactive repair workbench"
            >
              <div className="workbench-top">
                <label className="repair-picker">
                  Repair attempt
                  <select
                    aria-label="Choose a repair"
                    value={run?.id || ""}
                    onChange={(e) => select(e.target.value)}
                  >
                    {!data.runs.length && (
                      <option value="">No attempts yet</option>
                    )}
                    {data.runs.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.title} · {r.kind === "ai" ? "AI" : "Demo"}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="workbench-tools">
                  {!publicMode && (
                    <Button
                      className="secondary"
                      id="new-repair"
                      onClick={() => setRepairOpen(true)}
                    >
                      <Plus size={16} />
                      New repair
                    </Button>
                  )}
                  <button
                    className="icon-button"
                    aria-label="Download evidence"
                    disabled={!run}
                    onClick={() => run && download(run)}
                  >
                    <Download size={18} />
                  </button>
                  <button
                    className="icon-button"
                    onClick={(e) => openCommand(e.currentTarget)}
                    aria-label="Find another repair"
                  >
                    <Search size={18} />
                  </button>
                </div>
              </div>
              <div className="repair-canvas">
                {!run ? (
                  <div className="empty-state">
                    {error ? (
                      <>
                        <Terminal />
                        <h2>Evidence couldn’t load.</h2>
                        <p>{error}</p>
                        <Button
                          onClick={() =>
                            refresh().catch((e) => setError(e.message))
                          }
                        >
                          Try again
                        </Button>
                      </>
                    ) : (
                      <>
                        {!loaded && <LoaderCircle className="spinner" />}
                        <h2>
                          {loaded ? "No repairs yet." : "Opening the evidence…"}
                        </h2>
                        {loaded && (
                          <p>
                            {publicMode
                              ? "No saved repairs are available."
                              : "Use New repair to start a controlled demonstration."}
                          </p>
                        )}
                      </>
                    )}
                  </div>
                ) : (
                  <>
                    <div className="review-grid">
                      <aside
                        className="issue-pane"
                        aria-label="Issue and repair stages"
                      >
                        <div className="repair-heading">
                          <div>
                            <h2>{run.title}</h2>
                            <div className="repair-file">
                              <FileCode2 size={14} />
                              {run.source_file || "candidate.py"}
                            </div>
                          </div>
                          <p className="issue-description">{run.issue}</p>
                          <dl className="run-facts">
                            <div>
                              <dt>Execution</dt>
                              <dd>
                                {run.seconds}s · {run.backend}
                              </dd>
                            </div>
                            <div>
                              <dt>Proposal</dt>
                              <dd>
                                {run.kind === "ai"
                                  ? run.model || "Local AI"
                                  : "Scripted demonstration"}
                              </dd>
                            </div>
                          </dl>
                          <span
                            className={
                              "result-status " + (valid ? "success" : "failure")
                            }
                          >
                            {valid ? (
                              <CheckCheck size={15} />
                            ) : active ? (
                              <LoaderCircle className="spinner" size={15} />
                            ) : (
                              <Minus size={15} />
                            )}
                            <span>{statuses[run.status] || run.status}</span>
                          </span>
                        </div>
                        <div
                          className="phase-navigation"
                          aria-label="Repair stages"
                        >
                          {phaseNames.map((name, i) => (
                            <button
                              key={name}
                              className={
                                "phase-button " +
                                (i === displayedPhase ? "active" : "") +
                                (i < displayedPhase ? " completed" : "")
                              }
                              onClick={() => {
                                setPlaying(false);
                                setPhase(i);
                                playbackTime.current = i * 1.2;
                                setElapsed(i * 1.2);
                              }}
                              disabled={active}
                              aria-pressed={i === displayedPhase}
                            >
                              <span className="phase-number">
                                {i < displayedPhase ? (
                                  <Check size={12} />
                                ) : (
                                  i + 1
                                )}
                              </span>
                              {name}
                              <ChevronRight
                                size={13}
                                className="phase-chevron"
                              />
                            </button>
                          ))}
                        </div>
                        <div className="phase-summary">
                          <AnimatePresence mode="wait" initial={false}>
                            <motion.div
                              key={displayedPhase}
                              initial={reduced ? false : { opacity: 0, y: 5 }}
                              animate={{ opacity: 1, y: 0 }}
                              exit={reduced ? {} : { opacity: 0, y: -5 }}
                              transition={{ duration: 0.18 }}
                            >
                              <span className="summary-icon">
                                {displayedPhase === 3 ? (
                                  <ShieldCheck size={18} />
                                ) : displayedPhase === 2 ? (
                                  <CheckCheck size={18} />
                                ) : displayedPhase === 1 ? (
                                  <Code2 size={18} />
                                ) : (
                                  <Terminal size={18} />
                                )}
                              </span>
                              <div>
                                <b>
                                  {
                                    [
                                      "First, prove the bug exists.",
                                      "One local model. One proposal.",
                                      "Check the fix. Check what still works.",
                                      "The next decision belongs to a person.",
                                    ][displayedPhase]
                                  }
                                </b>
                                <p>
                                  {
                                    [
                                      run.issue,
                                      `${run.model || "Scripted demonstration"} receives the issue and original source. Reference fixes stay outside the prompt.`,
                                      valid
                                        ? "The candidate passed the reproduction and regression checks."
                                        : run.error ||
                                          run.stage ||
                                          "Review the checks for the complete outcome.",
                                      run.review === "accepted"
                                        ? "Accepted locally. No code was merged."
                                        : run.review === "rejected"
                                          ? "Changes requested. No code was merged."
                                          : valid
                                            ? "A passing suite supports this proposal. Human review is still pending."
                                            : "This attempt is not ready for approval. Inspect the checks and failure details.",
                                    ][displayedPhase]
                                  }
                                </p>
                              </div>
                            </motion.div>
                          </AnimatePresence>
                        </div>
                      </aside>
                      <div className="evidence-pane">
                        <div className="evidence-toolbar">
                          <div role="tablist" aria-label="Evidence view">
                            {[
                              ["code", "Code change"],
                              ["checks", "Test evidence"],
                              ["trace", "Trace"],
                            ].map(([id, label], i) => (
                              <button
                                key={id}
                                role="tab"
                                id={"tab-" + id}
                                aria-controls={"panel-" + id}
                                aria-selected={tab === id}
                                tabIndex={tab === id ? 0 : -1}
                                onClick={() => setTab(id)}
                                onKeyDown={(e) => {
                                  if (
                                    [
                                      "ArrowLeft",
                                      "ArrowRight",
                                      "Home",
                                      "End",
                                    ].includes(e.key)
                                  ) {
                                    e.preventDefault();
                                    const tabs = ["code", "checks", "trace"];
                                    const next =
                                      e.key === "Home"
                                        ? 0
                                        : e.key === "End"
                                          ? 2
                                          : (i +
                                              (e.key === "ArrowRight"
                                                ? 1
                                                : 2)) %
                                            3;
                                    setTab(tabs[next]);
                                    document
                                      .getElementById("tab-" + tabs[next])
                                      ?.focus();
                                  }
                                }}
                              >
                                {label}
                                {id === "checks" && (
                                  <span className="count">
                                    {run.events.length}
                                  </span>
                                )}
                              </button>
                            ))}
                          </div>
                          <div className="view-actions">
                            {tab === "code" && (
                              <>
                                <div
                                  className="view-switch"
                                  aria-label="Code layout"
                                >
                                  <button
                                    aria-pressed={view === "diff"}
                                    onClick={() => setView("diff")}
                                  >
                                    Diff
                                  </button>
                                  <button
                                    aria-pressed={view === "split"}
                                    onClick={() => setView("split")}
                                  >
                                    Split
                                  </button>
                                </div>
                                <button
                                  className="icon-button"
                                  aria-label="Copy patch"
                                  onClick={copy}
                                >
                                  {copied ? (
                                    <Check size={14} />
                                  ) : (
                                    <Copy size={14} />
                                  )}
                                </button>
                              </>
                            )}
                          </div>
                        </div>
                        <div
                          role="tabpanel"
                          id="panel-code"
                          aria-labelledby="tab-code"
                          hidden={tab !== "code"}
                          className="code-panel"
                        >
                          {displayedPhase === 0 ? (
                            <Source
                              source={original(run)}
                              label="Original source"
                            />
                          ) : view === "split" ? (
                            <div className="split-source">
                              <Source source={original(run)} label="Before" />
                              <Source
                                source={
                                  run.candidate_source ||
                                  "The proposal appears after generation."
                                }
                                label="After"
                                changed
                              />
                            </div>
                          ) : (
                            <Diff
                              patch={
                                run.patch ||
                                "The proposal appears after generation."
                              }
                            />
                          )}
                        </div>
                        <div
                          role="tabpanel"
                          id="panel-checks"
                          aria-labelledby="tab-checks"
                          hidden={tab !== "checks"}
                          className="checks-panel"
                        >
                          {run.events.length ? (
                            run.events.map((event, i) => (
                              <details
                                className="test-row"
                                key={event.span_id || i}
                              >
                                <summary>
                                  <span
                                    className={
                                      "test-icon " +
                                      (event.passed
                                        ? "passed"
                                        : i === 0
                                          ? "expected"
                                          : "failed")
                                    }
                                  >
                                    {event.passed ? (
                                      <Check size={15} />
                                    ) : i === 0 ? (
                                      <Minus size={15} />
                                    ) : (
                                      <X size={15} />
                                    )}
                                  </span>
                                  <span>
                                    <b>{event.label}</b>
                                    <small>
                                      {i === 0 && !event.passed
                                        ? "Expected original failure"
                                        : event.passed
                                          ? "Check passed"
                                          : "Check failed"}
                                    </small>
                                  </span>
                                  <span className="test-seconds">
                                    {event.seconds}s
                                  </span>
                                  <ChevronDown size={15} />
                                </summary>
                                <pre>{event.output || "No output."}</pre>
                              </details>
                            ))
                          ) : (
                            <p className="empty-copy">
                              Checks will appear as the worker completes them.
                            </p>
                          )}
                        </div>
                        <div
                          role="tabpanel"
                          id="panel-trace"
                          aria-labelledby="tab-trace"
                          hidden={tab !== "trace"}
                          className="trace-panel"
                        >
                          <div className="trace-id">
                            TRACE <code>{run.trace_id || "pending"}</code>
                          </div>
                          {run.events.map((event, i) => (
                            <div className="trace-event" key={i}>
                              <span className="trace-time">
                                +{event.offset_seconds || 0}s
                              </span>
                              <span className="trace-node" />
                              <div>
                                <b>{event.label}</b>
                                <small>
                                  {event.seconds}s ·{" "}
                                  {event.span_id || "legacy span"}
                                </small>
                              </div>
                            </div>
                          ))}
                          <p className="trace-tokens">
                            {run.tokens?.input_tokens ?? "—"} input tokens{" "}
                            <span>/</span> {run.tokens?.output_tokens ?? "—"}{" "}
                            output tokens <span>/</span> local inference
                          </p>
                        </div>
                        {tab === "code" && run.events.length > 0 && (
                          <div
                            className="check-overview"
                            aria-label="Verification overview"
                          >
                            {run.events.map((event, i) => (
                              <div key={event.span_id || i}>
                                <span
                                  className={
                                    event.passed
                                      ? "overview-pass"
                                      : i === 0
                                        ? "overview-expected"
                                        : "overview-fail"
                                  }
                                >
                                  {event.passed ? (
                                    <Check size={14} />
                                  ) : i === 0 ? (
                                    <Minus size={14} />
                                  ) : (
                                    <X size={14} />
                                  )}
                                </span>
                                <span>
                                  {event.label}
                                  <small>
                                    {event.passed
                                      ? "Passed"
                                      : i === 0
                                        ? "Expected original failure"
                                        : "Failed"}
                                  </small>
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                    <div className="replay-bar">
                      <div className="playback-controls">
                        <button
                          className="replay-control"
                          onClick={() => {
                            if (playing) setPlaying(false);
                            else if (
                              playbackTime.current === 0 ||
                              playbackTime.current >= 4.8
                            )
                              replay();
                            else setPlaying(true);
                          }}
                          disabled={active}
                          aria-label={
                            playing
                              ? "Pause replay"
                              : elapsed > 0 && elapsed < 4.8
                                ? "Resume replay"
                                : "Replay repair"
                          }
                        >
                          {playing ? (
                            <Pause size={14} fill="currentColor" />
                          ) : (
                            <Play size={14} fill="currentColor" />
                          )}
                        </button>
                        <button
                          className="icon-button reset-replay"
                          aria-label="Reset replay"
                          onClick={() => {
                            setPlaying(false);
                            setPhase(0);
                            setElapsed(0);
                            playbackTime.current = 0;
                          }}
                        >
                          <RotateCcw size={14} />
                        </button>
                        <span>
                          {playing
                            ? "Playing recorded stages"
                            : active
                              ? run.stage
                              : "Recorded repair"}
                          <small>
                            {playing
                              ? `${elapsed.toFixed(1)} / 4.8s playback`
                              : `${run.seconds}s execution · ${run.backend}`}
                          </small>
                        </span>
                      </div>
                      <div className="replay-track" aria-hidden="true">
                        <span
                          style={{
                            width: `${elapsed > 0 ? (elapsed / 4.8) * 100 : phase === 3 ? 100 : 0}%`,
                          }}
                        />
                      </div>
                      <span className="replay-disclosure">
                        Replay ≠ a new AI run
                      </span>
                    </div>
                    {!publicMode && valid && (
                      <div className="owner-review">
                        <p>
                          <ShieldCheck size={16} />
                          Private review
                        </p>
                        <Button
                          className="secondary"
                          onClick={() => review("rejected")}
                        >
                          Request changes
                        </Button>
                        <Button
                          className="primary"
                          onClick={() => review("accepted")}
                        >
                          Accept patch
                        </Button>
                        {run.repository &&
                          (run.pull_request_url ? (
                            <a
                              className="button secondary"
                              href={run.pull_request_url}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open draft PR
                              <ExternalLink size={14} />
                            </a>
                          ) : (
                            <Button onClick={publish} disabled={submitting}>
                              Create draft PR
                            </Button>
                          ))}
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>
            <p className="evidence-boundary">
              {publicMode
                ? "Saved development evidence. Public visitors cannot start repairs or approve patches."
                : "Private controls use your local worker. Accepting a patch records a decision; it never merges code."}
            </p>
          </div>
        </section>
        <section
          className="project-details"
          id="method"
          aria-labelledby="method-title"
        >
          <div className="wrap details-grid">
            <article className="pipeline-note">
              <h2 id="method-title">From issue to draft.</h2>
              <p>
                A local model proposes one change. Four isolated checks preserve
                the original failure, verify the fix, and look for regressions.
              </p>
              <ol className="pipeline-flow">
                <li>
                  <GitBranch size={17} />
                  <span>GitHub issue</span>
                </li>
                <li>
                  <Code2 size={17} />
                  <span>Local model</span>
                </li>
                <li>
                  <Terminal size={17} />
                  <span>Isolated checks</span>
                </li>
                <li>
                  <ShieldCheck size={17} />
                  <span>Human review</span>
                </li>
              </ol>
              <a className="quiet-link" href="/project-guide.html">
                How the pipeline works
                <ArrowUpRight size={15} />
              </a>
            </article>
            <article id="research" className="results-note">
              <h2>Development results.</h2>
              <dl className="results-list">
                {[
                  ["Checks passed", "3 / 3 known tasks"],
                  ["Detected regressions", "0 / 3 candidates"],
                  ["Median execution", "1.61 seconds"],
                  ["Human acceptance", "Not measured"],
                  ["API spend", "$0.00 · compute unmeasured"],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
              <p className="results-limit">
                Development tasks, separate from the frozen real-issue study.
              </p>
              <div className="details-links">
                <a className="quiet-link" href="/project-status.html">
                  Completion audit
                  <ArrowUpRight size={15} />
                </a>
                <a className="quiet-link" href="/testing-guide.html">
                  Testing guide
                  <ArrowUpRight size={15} />
                </a>
              </div>
            </article>
          </div>
        </section>
      </main>
      <footer className="site-footer">
        <div className="wrap">
          <a className="wordmark" href="#top">
            <Mark />
            PatchPilot
          </a>
          <p>Every patch stays a proposal until a person decides.</p>
          <div>
            <a href="/project-guide.html">Project guide</a>
            <a href="/project-status.html">Project status</a>
            <a href="/research-report.html">Research report</a>
            <a href="https://github.com/Chava-Sai/patchpilot">Source code</a>
            <a href="https://github.com/SWE-bench/SWE-bench">SWE-bench</a>
          </div>
        </div>
      </footer>
      <Dialog.Root open={command} onOpenChange={setCommand}>
        <Dialog.Portal>
          <DialogBackdrop />
          <Dialog.Content
            className="command-dialog"
            onCloseAutoFocus={(e) => {
              e.preventDefault();
              commandOpener.current?.focus({ preventScroll: true });
            }}
          >
            <Dialog.Title className="sr-only">Jump to a repair</Dialog.Title>
            <Dialog.Description className="sr-only">
              Search recorded or local repair attempts.
            </Dialog.Description>
            <div className="command-input">
              <Search size={19} />
              <input
                autoFocus
                placeholder="Find an issue…"
                aria-label="Find an issue"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <Dialog.Close
                className="icon-button"
                aria-label="Close command menu"
              >
                <X size={18} />
              </Dialog.Close>
            </div>
            <div className="command-results">
              {data.runs
                .filter((r) =>
                  (r.title + " " + r.case_id)
                    .toLowerCase()
                    .includes(query.toLowerCase()),
                )
                .map((r) => (
                  <button
                    key={r.id}
                    onClick={() => {
                      commandOpener.current =
                        document.getElementById("workbench-title");
                      select(r.id);
                      document
                        .getElementById("workbench")
                        ?.scrollIntoView({ block: "start" });
                    }}
                  >
                    <FileCode2 size={17} />
                    <span>
                      {r.title}
                      <small>
                        {r.kind === "ai" ? "AI repair" : "Scripted demo"} ·{" "}
                        {r.backend}
                      </small>
                    </span>
                    <ChevronRight size={15} />
                  </button>
                ))}
              {!data.runs.some((r) =>
                (r.title + " " + r.case_id)
                  .toLowerCase()
                  .includes(query.toLowerCase()),
              ) && (
                <p className="command-empty">
                  No matching repairs. Try “average” or “chunk”.
                </p>
              )}
            </div>
            <div className="command-footer">
              <Keyboard size={14} />
              Tab to navigate · Enter to select · Esc to close
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      <RepairDialog
        open={repairOpen}
        setOpen={setRepairOpen}
        cases={data.cases}
        runtime={runtime}
        request={request}
        onCreated={async (id) => {
          setSelectedId(id);
          setPhase(0);
          setTab("checks");
          await refresh();
          document
            .getElementById("workbench")
            ?.scrollIntoView({ block: "start" });
        }}
      />
      <AnimatePresence>
        {toast && (
          <motion.div
            className="toast"
            role="status"
            initial={{ opacity: 0, y: 12, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6 }}
          >
            <Check size={16} />
            {toast}
            <button aria-label="Dismiss message" onClick={() => setToast("")}>
              <X size={14} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </MotionConfig>
  );
}
function RepairDialog({
  open,
  setOpen,
  cases,
  runtime,
  request,
  onCreated,
}: {
  open: boolean;
  setOpen: (v: boolean) => void;
  cases: Case[];
  runtime: Runtime | null;
  request: (path: string, body?: unknown) => Promise<any>;
  onCreated: (id: string) => void;
}) {
  const [source, setSource] = useState("fixture");
  const [strategy, setStrategy] = useState("ollama");
  const [backend, setBackend] = useState("kubernetes");
  const [caseId, setCaseId] = useState("mean-empty");
  const [issue, setIssue] = useState("1");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const ai = strategy === "ollama" || source === "github";
    if (
      ai &&
      (!runtime?.models.length || !runtime[backend as "docker" | "kubernetes"])
    ) {
      setError(
        "The local model or container runtime is unavailable. Start the services and refresh.",
      );
      return;
    }
    setBusy(true);
    try {
      const body: any = {
        case_id: caseId,
        strategy: source === "github" ? "ollama" : strategy,
        backend,
        model: ai ? runtime?.models[0] : null,
      };
      if (source === "github") {
        body.repository = runtime?.repositories[0];
        body.issue_number = Number(issue);
        if (!body.repository) throw Error("No repository is configured.");
      }
      const result = await request("/api/attempt", body);
      onCreated(result.id);
      setOpen(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Portal>
        <DialogBackdrop />
        <Dialog.Content
          className="repair-dialog"
          onCloseAutoFocus={(e) => {
            e.preventDefault();
            document
              .getElementById("new-repair")
              ?.focus({ preventScroll: true });
          }}
        >
          <div className="dialog-top">
            <span className="logo-mark">
              <Mark />
            </span>
            <Dialog.Close
              className="icon-button"
              aria-label="Close repair form"
            >
              <X />
            </Dialog.Close>
          </div>
          <Dialog.Title>Start a local repair.</Dialog.Title>
          <Dialog.Description>
            One proposal, independently checked. Your merge decision stays
            separate.
          </Dialog.Description>
          <form onSubmit={submit}>
            <label>
              Issue source
              <select
                value={source}
                onChange={(e) => setSource(e.target.value)}
              >
                <option value="fixture">Educational fixture</option>
                <option value="github">GitHub sample issue</option>
              </select>
            </label>
            {source === "fixture" ? (
              <label>
                Choose an issue
                <select
                  value={caseId}
                  onChange={(e) => setCaseId(e.target.value)}
                >
                  {cases.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <>
                <p className="configured-repo">
                  {runtime?.repositories[0] || "No repository configured"}
                </p>
                <label>
                  Issue number
                  <input
                    type="number"
                    min="1"
                    value={issue}
                    onChange={(e) => setIssue(e.target.value)}
                    required
                  />
                </label>
              </>
            )}
            <label>
              Repair method
              <select
                disabled={source === "github"}
                value={source === "github" ? "ollama" : strategy}
                onChange={(e) => setStrategy(e.target.value)}
              >
                <option value="ollama">Local AI repair</option>
                <option value="fixed">Demo: correct patch</option>
                <option value="regression">Demo: regression</option>
                <option value="noop">Demo: unchanged code</option>
              </select>
            </label>
            {(strategy === "ollama" || source === "github") && (
              <label>
                Execution environment
                <select
                  value={backend}
                  onChange={(e) => setBackend(e.target.value)}
                >
                  <option value="kubernetes">Kubernetes Job</option>
                  <option value="docker">Docker container</option>
                </select>
              </label>
            )}
            <p className="form-error" role="alert">
              {error}
            </p>
            <Button className="primary" type="submit" disabled={busy}>
              {busy ? (
                <LoaderCircle className="spinner" size={16} />
              ) : (
                <Play size={15} />
              )}{" "}
              {busy
                ? "Queuing repair…"
                : strategy === "ollama" || source === "github"
                  ? "Run AI repair"
                  : "Run scripted demo"}
            </Button>
            <p className="form-note">
              {strategy === "ollama"
                ? "Model: " + (runtime?.models[0] || "not available")
                : "Scripted demonstrations are predefined patches, not AI results."}
            </p>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
