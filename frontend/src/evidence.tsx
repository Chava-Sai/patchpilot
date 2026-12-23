import {
  AlertCircle,
  ArrowUpRight,
  Check,
  ChevronDown,
  ChevronRight,
  CircleDashed,
  FileCheck2,
  GitCommitHorizontal,
  ShieldCheck,
  X,
} from "lucide-react";
import type { Run, EvidenceEvent } from "./types";

export const repoURL = "https://github.com/Chava-Sai/patchpilot";
export function reportURL(run: Run) {
  return repoURL + "/blob/main/reports/" + run.study?.folder + "/REPORT.md";
}

export function runLabel(r: Run) {
  if (!r.study) return r.kind === "ai" ? "Local AI" : "Scripted demo";
  return (
    r.study.repo.split("/")[1] +
    " · " +
    r.study.folder.split("-")[2].toUpperCase() +
    " · " +
    r.id.split("-").pop()
  );
}

export function TestIcon({
  event,
  index,
}: {
  event: EvidenceEvent;
  index: number;
}) {
  return (
    <span
      className={
        "test-icon " +
        (event.passed ? "success" : index === 0 ? "expected" : "failure")
      }
    >
      {event.passed ? (
        <Check size={13} />
      ) : index === 0 ? (
        <AlertCircle size={16} />
      ) : (
        <X size={13} />
      )}
    </span>
  );
}

function testVerdict(e: EvidenceEvent, i: number) {
  if (i === 0 && !e.passed) return "Bug reproduced";
  if (i === 0 && e.passed) return "Bug not reproduced";
  return e.passed ? "Passed" : "Failed";
}

export function Tests({ run }: { run: Run }) {
  const s = run.study;
  return (
    <>
      {s && (
        <p className="scope">
          SWE-bench Lite compares the unchanged source and the model patch.
          {s.extra ? " Additional checks ran separately after grading." : ""}
          {!s.existing
            ? " No existing tests were available to check for regressions."
            : ""}
          {!s.control
            ? " One existing test failed on the original, candidate and reference. It is excluded from new regressions."
            : ""}
        </p>
      )}
      {run.events.length ? (
        run.events.map((event, i) => (
          <details className="test-row" key={event.span_id || i}>
            <summary>
              <TestIcon event={event} index={i} />
              <span>
                <b>{event.label}</b>
                <small>{testVerdict(event, i)}</small>
              </span>
              <code>
                {event.counts ? event.counts + " passed" : event.seconds + "s"}
              </code>
              <ChevronDown size={16} />
            </summary>
            <pre tabIndex={0}>{event.output || "No output."}</pre>
          </details>
        ))
      ) : (
        <p className="scope">
          {run.error || "The worker has not reported checks yet."}
        </p>
      )}
      {s?.revision && (
        <a
          className="report-link"
          href={
            repoURL +
            "/blob/main/reports/point-contract-revision-2026-12-12/REPORT.md"
          }
        >
          Separate revision results <ArrowUpRight size={15} />
        </a>
      )}
    </>
  );
}

export function Trace({ run }: { run: Run }) {
  const s = run.study;
  return (
    <>
      {s ? (
        <div className="study-trace">
          <h3>Evaluation record</h3>
          <p>
            Frozen study {s.folder.split("-")[2].toUpperCase()} · SWE-bench Lite
            · Docker
          </p>
          <dl>
            <div>
              <dt>Instance</dt>
              <dd>{run.id}</dd>
            </div>
            <div>
              <dt>Base commit</dt>
              <dd>{s.base}</dd>
            </div>
            <div>
              <dt>Patch SHA-256</dt>
              <dd>{s.digest}</dd>
            </div>
            <div>
              <dt>Model calls</dt>
              <dd>{s.calls}</dd>
            </div>
            <div>
              <dt>Generation</dt>
              <dd>{s.generation}s</dd>
            </div>
            <div>
              <dt>With evaluation</dt>
              <dd>{run.seconds.toFixed(3)}s</dd>
            </div>
            <div>
              <dt>Reference control</dt>
              <dd>{s.control ? "Passed" : "Failed"}</dd>
            </div>
            <div>
              <dt>Official grade</dt>
              <dd>{s.resolved ? "Resolved" : "Unresolved"}</dd>
            </div>
          </dl>
          <p>
            Timing excludes shared builds, downloads, queue time and later
            checks. The study records timings without individual trace spans.
          </p>
          <a className="quiet-link" href={reportURL(run)}>
            Study report <ArrowUpRight size={15} />
          </a>
          <details>
            <summary>Upstream source license</summary>
            <pre tabIndex={0}>{s.license}</pre>
          </details>
        </div>
      ) : (
        <>
          <div className="trace-id">
            Trace <code>{run.trace_id || "Unavailable"}</code>
          </div>
          {run.events.map((event, i) => (
            <div className="trace-event" key={i}>
              <code>
                {event.offset_seconds === undefined
                  ? "—"
                  : "+" + event.offset_seconds + "s"}
              </code>
              <GitCommitHorizontal size={18} />
              <div>
                <b>{event.label}</b>
                <small>
                  {event.seconds}s · {event.span_id || "No span ID"}
                </small>
              </div>
            </div>
          ))}
        </>
      )}
      {run.kind === "ai" && (
        <p className="scope">
          {run.tokens?.input_tokens ?? "Unknown"} input tokens ·{" "}
          {run.tokens?.output_tokens ?? "Unknown"} output tokens · Local
          inference
        </p>
      )}
    </>
  );
}

export function summary(run: Run, phase: number, active: boolean) {
  const s = run.study;
  const [first, , fix] = run.events;
  if (active)
    return [
      run.stage || "Worker running",
      "Checks appear as the worker reports them.",
    ];
  if (phase === 0)
    return [
      first && !first.passed ? "Bug reproduced" : "Original code",
      first && !first.passed
        ? "The issue test fails on the unchanged code."
        : run.error || "The issue needs a failing test.",
    ];
  if (phase === 1)
    return [
      run.patch ? "Proposed change" : "No changes",
      run.kind === "ai"
        ? "The local model used the issue and source code."
        : "This demo uses a predefined change.",
    ];
  if (phase === 2)
    return [
      s
        ? s.resolved
          ? "Official tests passed"
          : "Issue unresolved"
        : fix?.passed
          ? "Issue test passed"
          : "Check results",
      s
        ? s.existing
          ? s.existing -
            s.introduced +
            " of " +
            s.existing +
            " previously passing tests still pass."
          : "No comparable regression tests."
        : run.error || "Compare the original and candidate results.",
    ];
  if (s?.revision)
    return [
      "Changes needed",
      "This patch accepts imaginary coordinates. Compare the correction in the diff.",
    ];
  if (s?.introduced)
    return [
      "Regression found",
      s.introduced +
        " existing tests broke. The issue also remains unresolved.",
    ];
  if (s && !s.resolved)
    return [
      "Issue unresolved",
      s.control
        ? "The patch still fails the issue tests."
        : "Issue tests failed. One existing test failed on unchanged code too.",
    ];
  if (run.review === "accepted")
    return ["Review recorded", "Accepted locally. No code was merged."];
  if (run.review === "rejected")
    return ["Review recorded", "Changes requested. No code was merged."];
  if (run.status !== "ready_for_review")
    return [
      "Review blocked",
      "This attempt is not ready for approval. " +
        (run.error || "Inspect its checks."),
    ];
  return ["Awaiting human review", "No code has been merged."];
}

export function Results({ run, open }: { run: Run; open: () => void }) {
  const s = run.study;
  const cols = s
    ? [
        [s.resolved ? "Issue tests passed" : "Issue tests failed", s.resolved],
        [
          s.existing
            ? s.existing - s.introduced + "/" + s.existing + " preserved"
            : "No regression coverage",
          s.existing ? s.introduced === 0 : null,
        ],
        ...(s.extra
          ? [
              [
                s.extra.passed
                  ? s.extra.count + " extra checks"
                  : "Extra check failed",
                s.extra.passed,
              ],
            ]
          : []),
      ]
    : run.events.map((e, i) => [
        ["Reproduced", "Baseline", "Fix", "Regression"][i] || e.label,
        i ? e.passed : !e.passed,
      ]);
  if (!cols.length) return null;
  return (
    <button
      className="check-overview"
      onClick={open}
      aria-label="Inspect test results"
    >
      {cols.map(([text, ok], i) => (
        <span key={i} className={ok === null ? "" : ok ? "success" : "failure"}>
          {ok === null ? (
            <CircleDashed size={16} />
          ) : ok ? (
            <Check size={16} />
          ) : (
            <X size={16} />
          )}
          {text}
        </span>
      ))}
      <ChevronRight size={16} />
    </button>
  );
}

export function PhaseNote({
  phase,
  run,
  active,
}: {
  phase: number;
  run: Run;
  active: boolean;
}) {
  const [title, desc] = summary(run, phase, active);
  return (
    <div className="phase-summary" aria-live="polite">
      {phase === 3 ? <ShieldCheck size={17} /> : <FileCheck2 size={17} />}
      <div key={phase}>
        <b>{title}</b>
        <p>{desc}</p>
      </div>
    </div>
  );
}
