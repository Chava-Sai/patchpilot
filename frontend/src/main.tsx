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
  ChevronRight,
  ChevronDown,
  CircleCheck,
  CircleX,
  CodeXml,
  Activity,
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
  ArrowUpRight,
  LoaderCircle,
  Cpu,
  ListFilter,
  LockKeyhole,
  FlaskConical,
  Link2,
} from "lucide-react";
import { Patch, LayoutSwitch } from "./patch";
import {
  PhaseNote,
  Results,
  Tests,
  Trace,
  repoURL,
  runLabel,
} from "./evidence";

import type { State, Run, Runtime, Case } from "./types";
import "./style.css";
const local =
  location.hostname === "127.0.0.1" || location.hostname === "localhost";
const queryParams = new URLSearchParams(location.search);
const publicMode =
  !local || queryParams.has("preview") || queryParams.has("run");

function publicRecordingURL(id: string, revision = false) {
  const url = new URL(location.pathname, location.origin);
  if (local) url.searchParams.set("preview", "");
  url.searchParams.set("run", id);
  if (revision) url.searchParams.set("revision", "assistant");
  url.hash = "workbench";
  return url;
}
const phaseNames = ["Reproduce", "Generate", "Verify", "Review"];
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
  return <img src="/favicon.svg" width="34" height="34" alt="" />;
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
  const [selectedId, setSelectedId] = useState<string | null>(() =>
    publicMode ? queryParams.get("run") : null,
  );
  const [phase, setPhase] = useState(3);
  const [playing, setPlaying] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [requestedRevision, setRevised] = useState(
    publicMode && queryParams.get("revision") === "assistant",
  );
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

  const token = useRef("");
  const playbackTime = useRef(0);
  const [replayVersion, setReplayVersion] = useState(0);
  const reduced = useReducedMotion();
  const run =
    data.runs.find((r) => r.id === selectedId) ||
    data.runs.find((r) => r.kind === "ai") ||
    data.runs[0];
  const revised =
    !!run?.study?.revision && requestedRevision && run.id === selectedId;
  // Sharing a correction should never silently point at a different proposal.
  useEffect(() => {
    if (!publicMode || !loaded || !selectedId || run?.id !== selectedId) return;
    const url = new URL(location.href);
    if (revised) url.searchParams.set("revision", "assistant");
    else url.searchParams.delete("revision");
    if (location.href !== url.href) history.replaceState(null, "", url);
  }, [revised, selectedId, run?.id, loaded]);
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
    const [next, studies]: [State, Run[]] = await Promise.all([
      request(publicMode ? "/evidence.json" : "/api/state"),
      publicMode
        ? import("./studies.json").then((module) => module.default)
        : Promise.resolve([]),
    ]);
    if (!Array.isArray(next.runs) || !Array.isArray(next.cases))
      throw Error("The evidence is incomplete. Try again.");
    token.current = next.token || "";
    setData(
      publicMode
        ? { runs: [...studies, ...next.runs], cases: next.cases }
        : next,
    );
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
        if (repairOpen) return;
        if (command) {
          setCommand(false);
          setQuery("");
        } else openCommand();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [menu, command, repairOpen]);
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
    let previous = Math.floor(playbackTime.current / 1.2);
    const start = performance.now() - playbackTime.current * 1000;
    const id = setInterval(() => {
      const t = (performance.now() - start) / 1000;
      playbackTime.current = Math.min(t, 4.8);
      setElapsed(playbackTime.current);
      const next = Math.min(3, Math.floor(t / 1.2));
      if (next !== previous) {
        previous = next;
        setTab(next === 2 ? "checks" : "code");
      }
      setPhase(next);
      if (t >= 4.8) {
        setPlaying(false);
        setPhase(3);
      }
    }, 50);
    return () => clearInterval(id);
  }, [playing, run?.id, replayVersion]);
  useEffect(() => {
    if (!loaded || !publicMode) return;
    if (selectedId && !data.runs.some((r) => r.id === selectedId)) {
      notify("That recording is unavailable. Showing the first repair.");
      setSelectedId(null);
    }
    const target = location.hash.slice(1);
    if (["method", "research", "workbench"].includes(target))
      document.getElementById(target)?.scrollIntoView();
  }, [loaded]);
  useEffect(() => {
    if (!run) return;
    const list = document.querySelector<HTMLElement>(".run-list");
    const item = list?.querySelector<HTMLElement>("[aria-current=true]");
    if (!item || !list) return;
    const offset =
      item.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (offset < 0 || offset + item.offsetHeight > list.clientHeight)
      list.scrollTop += offset - 40;
  }, [run?.id]);
  const select = (id: string) => {
    setSelectedId(id);
    setRevised(false);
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
    setRevised(false);
    setTab("code");
    setView("diff");
    setReplayVersion((v) => v + 1);
    playbackTime.current = 0;
    setElapsed(0);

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
  const matches = data.runs.filter((r) =>
    [
      r.title,
      r.case_id,
      r.id,
      r.study?.repo,
      r.source_file,
      r.study ? "SWE-bench " + runLabel(r) : "Practice",
      statuses[r.status],
    ]
      .join(" ")
      .toLowerCase()
      .includes(query.toLowerCase().trim()),
  );

  function choose(id: string) {
    select(id);
    setTab("code");
    setView("diff");
    if (publicMode) {
      history.replaceState(null, "", publicRecordingURL(id));
    }
  }
  async function share() {
    if (!run) return;
    const url = publicRecordingURL(run.id, revised);
    try {
      await navigator.clipboard.writeText(url.toString());
      notify("Link copied to this repair.");
    } catch {
      history.replaceState(null, "", url);
      notify("Copy the link from the address bar.");
    }
  }
  function step(i: number) {
    setPlaying(false);
    setRevised(false);
    setPhase(i);
    if (i === 0) setReplayVersion((v) => v + 1);
    playbackTime.current = i * 1.2;
    setElapsed(i * 1.2);
    setTab(i === 2 ? "checks" : "code");
  }
  const runItem = (r: Run) => {
    const success = r.status === "ready_for_review";
    return (
      <button
        key={r.id}
        aria-current={run?.id === r.id ? "true" : undefined}
        className="run-item"
        onClick={() => choose(r.id)}
      >
        {success ? (
          <CircleCheck size={17} className="success" />
        ) : ["running", "queued"].includes(r.status) ? (
          <LoaderCircle className="spinner" size={17} />
        ) : (
          <CircleX className="failure" size={17} />
        )}
        <span>
          <b>{r.title}</b>
          <small>
            {r.study
              ? runLabel(r)
              : r.case_id + " · " + (r.kind === "ai" ? "Local AI" : "Demo")}
          </small>
        </span>
        {run?.id === r.id && <ChevronRight size={15} />}
      </button>
    );
  };
  return (
    <MotionConfig reducedMotion="user">
      <header className="site-header nav" id="top">
        <div className="wrap">
          <a className="skip-link" href="#main">
            Skip to content
          </a>
          <a className="wordmark" href="#top" aria-label="PatchPilot home">
            <Mark />
            PatchPilot
          </a>
          <nav
            id="mobile-links"
            aria-label="Main navigation"
            className={menu ? "navigation open" : "navigation"}
            onClick={() => setMenu(false)}
          >
            <a href="#workbench" aria-current="page">
              Workbench
            </a>
            <a href="/research-report.html">Research</a>
            <a href="#method">How it works</a>
            <a href="/project-status.html">Project status</a>
          </nav>
          <div className="header-actions">
            <button
              className="command-trigger"
              aria-expanded={command}
              aria-haspopup="dialog"
              onClick={(e) => openCommand(e.currentTarget)}
              aria-label="Open command menu"
              title="Search repairs"
            >
              <Search size={16} />
              <kbd>
                {/Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl"} K
              </kbd>
            </button>
            <a
              href={repoURL}
              className="github-link"
              aria-label="Source code on GitHub"
            >
              <img src="/images/github.svg" alt="" width="19" height="19" />
              <span>GitHub</span>
              <ArrowUpRight size={15} />
            </a>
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
          className={"intro" + (publicMode ? "" : " private-intro")}
          aria-labelledby="intro-title"
        >
          <img
            className="panorama"
            src="/images/flight.webp"
            alt=""
            fetchPriority="high"
            width="2172"
            height="724"
          />
          <div className="wrap">
            <div className="intro-copy">
              <h1 id="intro-title">
                From issue to <em>patch.</em>
              </h1>
              <p>
                PatchPilot drafts and tests fixes for GitHub issues. You decide
                what gets merged.
              </p>
              <div className="intro-actions">
                <Button
                  className="primary"
                  onClick={replay}
                  disabled={!run || active}
                  aria-label="Replay repair from start"
                >
                  <Play size={15} fill="currentColor" />
                  Replay repair
                </Button>
                <a href="/project-guide.html">
                  Project guide
                  <ArrowUpRight size={16} />
                </a>
              </div>
            </div>
          </div>
        </section>
        <section
          className="review-section wrap"
          id="workbench"
          aria-label="Interactive repair workbench"
        >
          <div className="workbench app-frame">
            <aside
              className={"archive" + (publicMode ? "" : " owner-archive")}
              aria-label="Repair history"
            >
              <div className="archive-head">
                <h2 id="workbench-title" tabIndex={-1}>
                  {publicMode ? "Recorded repairs" : "Local repairs"}
                </h2>
                <button
                  className="icon-button"
                  onClick={(e) => openCommand(e.currentTarget)}
                  aria-label="Find another repair"
                  title="Find another repair"
                >
                  <Search size={17} />
                </button>
                {!publicMode && (
                  <Button
                    className="primary"
                    id="new-repair"
                    onClick={() => setRepairOpen(true)}
                  >
                    <Plus size={16} />
                    New repair
                  </Button>
                )}
              </div>
              <div className="run-list">
                {publicMode ? (
                  <>
                    <h3>
                      SWE-bench Lite{" "}
                      <span>{data.runs.filter((r) => r.study).length}</span>
                    </h3>
                    {data.runs.filter((r) => r.study).map(runItem)}
                    <h3>
                      Practice{" "}
                      <span>{data.runs.filter((r) => !r.study).length}</span>
                    </h3>
                    {data.runs.filter((r) => !r.study).map(runItem)}
                  </>
                ) : (
                  data.runs.map(runItem)
                )}
              </div>
              <button
                className="mobile-browse"
                aria-haspopup="dialog"
                onClick={(e) => openCommand(e.currentTarget)}
              >
                Choose a repair
                <ChevronDown size={15} />
              </button>
              <label className="mobile-picker">
                <select
                  aria-label="Choose a repair"
                  value={run?.id || ""}
                  onChange={(e) => choose(e.target.value)}
                >
                  {!data.runs.length && (
                    <option value="">No attempts yet</option>
                  )}
                  {data.runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} ·{" "}
                      {r.study
                        ? runLabel(r)
                        : r.kind === "ai"
                          ? "Local AI"
                          : "Demo"}
                    </option>
                  ))}
                </select>
                <ChevronDown size={16} />
              </label>
              <button
                onClick={(e) => openCommand(e.currentTarget)}
                className="all-repairs"
              >
                <ListFilter size={16} />
                Browse all repairs<span>{data.runs.length}</span>
              </button>
            </aside>
            <div className="repair-canvas">
              {!run ? (
                <div className="empty-state">
                  {error ? (
                    <>
                      <Terminal />
                      <h2>Evidence couldn’t load.</h2>
                      <p>{error}</p>
                      <Button
                        onClick={() => {
                          setError("");
                          refresh().catch((e) => setError(e.message));
                        }}
                      >
                        Try again
                      </Button>
                    </>
                  ) : (
                    <>
                      {!loaded && (
                        <div className="loading" aria-hidden="true">
                          <i />
                          <i />
                          <i />
                        </div>
                      )}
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
                  <div className="repair-heading" aria-live="polite">
                    <div className="title-line">
                      <h2>{run.title}</h2>
                      <span
                        className={
                          "result-status " +
                          (revised
                            ? "expected"
                            : valid
                              ? "success"
                              : active
                                ? "expected"
                                : "failure")
                        }
                      >
                        {revised ? (
                          <GitBranch size={16} />
                        ) : valid ? (
                          <CircleCheck size={16} />
                        ) : active ? (
                          <LoaderCircle className="spinner" size={16} />
                        ) : (
                          <CircleX size={16} />
                        )}
                        {revised
                          ? "Assistant revision"
                          : statuses[run.status] || run.status}
                      </span>
                    </div>
                    <p className="issue-description">{run.issue}</p>
                    <div className="metadata">
                      <span>
                        <GitBranch size={15} />
                        {run.study
                          ? run.study.repo + " · " + run.id.split("-").pop()
                          : run.repository || "Practice · " + run.case_id}
                      </span>
                      {!revised && (
                        <>
                          <span>
                            <Cpu size={15} />
                            {run.model ||
                              (run.kind === "ai"
                                ? "Local AI"
                                : "Scripted demo")}
                          </span>
                          <span
                            title={
                              run.study
                                ? "Generation and evaluation time"
                                : "Execution time"
                            }
                          >
                            <Timer size={15} />
                            {Number(run.seconds.toFixed(3))}s ·{" "}
                            {run.backend === "docker" ? "Docker" : run.backend}
                          </span>
                        </>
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
                          else {
                            setRevised(false);
                            setPlaying(true);
                          }
                        }}
                        disabled={active}
                        aria-label={
                          playing
                            ? "Pause replay"
                            : elapsed > 0 && elapsed < 4.8
                              ? "Resume replay"
                              : "Replay repair"
                        }
                        title={playing ? "Pause" : "Play recorded stages"}
                      >
                        {playing ? (
                          <Pause size={15} fill="currentColor" />
                        ) : (
                          <Play size={15} fill="currentColor" />
                        )}
                      </button>
                      <button
                        className="icon-button"
                        title="Reset replay"
                        aria-label="Reset replay"
                        disabled={active}
                        onClick={() => step(0)}
                      >
                        <RotateCcw size={16} />
                      </button>
                      <span>
                        {active
                          ? run.stage
                          : playing
                            ? "Playing recording"
                            : "Recorded replay"}
                      </span>
                    </div>
                    <div
                      className="phase-navigation"
                      role="group"
                      aria-label="Repair stages"
                    >
                      {phaseNames.map((name, i) => (
                        <button
                          key={name}
                          className={
                            "phase-button" +
                            (i === displayedPhase ? " active" : "") +
                            (i < displayedPhase ? " completed" : "")
                          }
                          disabled={active}
                          aria-pressed={i === displayedPhase}
                          onClick={() => step(i)}
                        >
                          <span>{i + 1}</span>
                          {name}
                        </button>
                      ))}
                    </div>
                    <div className="replay-track" aria-hidden="true">
                      <span
                        style={{
                          transform:
                            "scaleX(" +
                            (elapsed > 0
                              ? elapsed / 4.8
                              : phase === 3
                                ? 1
                                : 0) +
                            ")",
                        }}
                      />
                    </div>
                  </div>
                  <div className="evidence-pane">
                    <div className="evidence-toolbar">
                      <div role="tablist" aria-label="Evidence view">
                        {(["code", "checks", "trace"] as const).map((id, i) => {
                          const Icon = [CodeXml, FlaskConical, Activity][i];
                          return (
                            <button
                              key={id}
                              role="tab"
                              id={"tab-" + id}
                              aria-controls={"panel-" + id}
                              aria-selected={tab === id}
                              tabIndex={tab === id ? 0 : -1}
                              onClick={() => {
                                setPlaying(false);
                                setRevised(false);
                                setTab(id);
                              }}
                              onKeyDown={(e) => {
                                if (
                                  ![
                                    "ArrowLeft",
                                    "ArrowRight",
                                    "Home",
                                    "End",
                                  ].includes(e.key)
                                )
                                  return;
                                e.preventDefault();
                                const next =
                                  e.key === "Home"
                                    ? 0
                                    : e.key === "End"
                                      ? 2
                                      : (i + (e.key === "ArrowRight" ? 1 : 2)) %
                                        3;
                                const name = ["code", "checks", "trace"][next];
                                setPlaying(false);
                                setRevised(false);
                                setTab(name);
                                document.getElementById("tab-" + name)?.focus();
                              }}
                            >
                              <Icon size={16} />
                              {
                                [
                                  "Code change",
                                  "Test evidence",
                                  run.study ? "Run details" : "Trace",
                                ][i]
                              }
                              {id === "checks" && (
                                <span className="count">
                                  {run.events.length}
                                </span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                      <div className="view-actions">
                        {tab === "code" &&
                          displayedPhase !== 0 &&
                          run.patch && (
                            <LayoutSwitch view={view} change={setView} />
                          )}
                        {publicMode && (
                          <button
                            className="icon-button"
                            aria-label="Copy repair link"
                            title="Copy repair link"
                            onClick={share}
                          >
                            <Link2 size={17} />
                          </button>
                        )}
                        <button
                          className="icon-button"
                          aria-label="Download evidence"
                          title="Download evidence"
                          onClick={() => download(run)}
                        >
                          <Download size={17} />
                        </button>
                      </div>
                    </div>
                    <div
                      key={run.id + ":" + replayVersion}
                      className="evidence-body"
                    >
                      <div
                        role="tabpanel"
                        id="panel-code"
                        aria-labelledby="tab-code"
                        hidden={tab !== "code"}
                        className="code-panel"
                      >
                        <Patch
                          run={run}
                          revised={revised}
                          setRevision={(v) => {
                            setPlaying(false);
                            setRevised(v);
                          }}
                          original={displayedPhase === 0}
                          view={view}
                          notify={notify}
                        />
                        {revised && run.study?.revision ? (
                          <a
                            className="check-overview revision-summary"
                            href={
                              repoURL +
                              "/blob/main/reports/point-contract-revision-2026-12-12/REPORT.md"
                            }
                          >
                            <span className="success">
                              <Check size={16} />
                              Revision passed the official tests and{" "}
                              {run.study.revision.probes} extra checks
                            </span>
                            <ArrowUpRight size={16} />
                          </a>
                        ) : (
                          <Results
                            run={run}
                            open={() => {
                              setPlaying(false);
                              setRevised(false);
                              setTab("checks");
                              document.getElementById("tab-checks")?.focus();
                            }}
                          />
                        )}
                      </div>
                      <div
                        role="tabpanel"
                        id="panel-checks"
                        aria-labelledby="tab-checks"
                        hidden={tab !== "checks"}
                        className="checks-panel"
                        tabIndex={0}
                      >
                        <Tests run={run} />
                      </div>
                      <div
                        role="tabpanel"
                        id="panel-trace"
                        aria-labelledby="tab-trace"
                        hidden={tab !== "trace"}
                        className="trace-panel"
                        tabIndex={0}
                      >
                        <Trace run={run} />
                      </div>
                    </div>
                  </div>
                  {revised ? (
                    <div className="phase-summary">
                      <ShieldCheck size={17} />
                      <div>
                        <b>Separate follow-up</b>
                        <p>
                          This assistant-authored edit does not change the
                          frozen model score. Human review is still pending.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <PhaseNote
                      phase={displayedPhase}
                      active={active}
                      run={run}
                    />
                  )}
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
            <LockKeyhole size={15} />
            {publicMode
              ? "Read-only recordings. Replay shows saved stages and never runs or merges code."
              : "Private workspace. Accepting a patch records a decision without merging code."}
          </p>
        </section>
        <section
          className="project-details wrap"
          id="method"
          aria-labelledby="method-title"
        >
          <article className="pipeline-note">
            <h2 id="method-title">How a repair works</h2>
            <p>
              The GitHub App watches one private sample repository. The repair
              worker runs locally, while this site displays saved results.
            </p>
            <ol className="pipeline-flow">
              <li>
                <GitBranch size={18} />
                <span>Reproduce the issue on a fixed commit.</span>
              </li>
              <li>
                <Cpu size={18} />
                <span>Ask a local model for a patch.</span>
              </li>
              <li>
                <FlaskConical size={18} />
                <span>Run the checks in isolated Kubernetes Jobs.</span>
              </li>
              <li>
                <GitPullRequest size={18} />
                <span>Send a passing draft to a human reviewer.</span>
              </li>
            </ol>
            <a className="quiet-link" href="/testing-guide.html">
              Testing guide
              <ArrowUpRight size={15} />
            </a>
          </article>
          <article id="research" className="results-note">
            <h2>Frozen issue results</h2>
            <p>
              The latest study froze 15 new SymPy issues. All original failures
              reproduced and all reference fixes passed.
            </p>
            <dl>
              <div>
                <dt>Latest study</dt>
                <dd>1 of 15 resolved</dd>
              </div>
              <div>
                <dt>New failures in existing tests</dt>
                <dd>2 of 10 patches</dd>
              </div>
              <div>
                <dt>Median generation and verification</dt>
                <dd>84.00 s</dd>
              </div>
              <div>
                <dt>Model API cost per attempt</dt>
                <dd>$0</dd>
              </div>
              <div>
                <dt>Independent human acceptance</dt>
                <dd>Unmeasured</dd>
              </div>
            </dl>
            <p className="results-limit">
              The passing issue included a proposed fix. Automatic verification
              withheld every draft. Timing excludes setup, queues and benchmark
              scoring. Hardware and electricity costs are unknown.
            </p>
            <div className="details-links">
              <a className="quiet-link" href="/research-report.html">
                Research report
                <ArrowUpRight size={15} />
              </a>
              <a className="quiet-link" href="/project-status.html">
                Project status
                <ArrowUpRight size={15} />
              </a>
            </div>
          </article>
        </section>
      </main>
      <footer className="site-footer">
        <div className="wrap">
          <a className="wordmark" href="#top">
            <Mark />
            PatchPilot
          </a>
          <div>
            <a href="/project-guide.html">Project guide</a>
            <a href="/project-status.html">Project status</a>
            <a href="/research-report.html">Research report</a>
            <a href={repoURL}>Source code</a>
            <a href="https://github.com/SWE-bench/SWE-bench">SWE-bench</a>
          </div>
        </div>
      </footer>
      <Dialog.Root
        open={command}
        onOpenChange={(open) => {
          setCommand(open);
          if (!open) setQuery("");
        }}
      >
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
                type="search"
                placeholder="Search title, file or ID…"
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
              {matches.map((r) => (
                <button
                  key={r.id}
                  onClick={() => {
                    commandOpener.current =
                      document.getElementById("workbench-title");
                    choose(r.id);
                    document
                      .getElementById("workbench")
                      ?.scrollIntoView({ block: "start" });
                  }}
                >
                  <FileCode2 size={17} />
                  <span>
                    {r.title}
                    <small>
                      {runLabel(r)} · {statuses[r.status] || r.status} ·{" "}
                      {r.backend}
                    </small>
                  </span>
                  <ChevronRight size={15} />
                </button>
              ))}
              {!matches.length && (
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
          select(id);
          setPhase(0);
          setRevised(false);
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
      await onCreated(result.id);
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
              {strategy === "ollama" || source === "github"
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
