import { useState } from "react";
import { Check, Columns2, Copy, List } from "lucide-react";
import type { Run } from "./types";

type Row = {
  text: string;
  old?: number;
  next?: number;
  kind: "added" | "removed" | "context" | "gap";
};

// Line numbers restart at each hunk. Never stitch two distant contexts into
// what looks like a contiguous file, or misread a removed "--" as a header.
function lines(patch: string): Row[] {
  let old = 0,
    next = 0,
    inside = false;
  const rows: Row[] = [];
  for (const text of patch.split("\n")) {
    const hunk = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(text);
    if (hunk) {
      if (inside) rows.push({ text, kind: "gap" });
      old = Number(hunk[1]);
      next = Number(hunk[2]);
      inside = true;
      continue;
    }
    if (!inside || !text) continue;
    if (text[0] === "+")
      rows.push({ text: text.slice(1), next: next++, kind: "added" });
    else if (text[0] === "-")
      rows.push({ text: text.slice(1), old: old++, kind: "removed" });
    else if (text[0] === " ")
      rows.push({
        text: text.slice(1),
        old: old++,
        next: next++,
        kind: "context",
      });
  }
  return rows;
}

function Syntax({ text }: { text: string }) {
  const parts = text.split(
    /('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\b(?:def|return|if|not|raise|for|in|else|elif|is|and|or|True|False|None|try|except|from|import|class|yield)\b|\b\d+\b|#.*$|@\w+|\b\w+(?=\())/g,
  );
  return (
    <>
      {parts.map((part, i) => {
        if (i % 2 === 0) return part;
        const kind = /^['"]/.test(part)
          ? "string"
          : /^(True|False|None|\d+)/.test(part)
            ? "literal"
            : /^#/.test(part)
              ? "comment"
              : /^(def|return|if|not|raise|for|in|else|elif|is|and|or|try|except|from|import|class|yield)$/.test(
                    part,
                  )
                ? "keyword"
                : "function";
        return (
          <span key={i} className={"syntax-" + kind}>
            {part}
          </span>
        );
      })}
    </>
  );
}

function Listing({
  rows,
  label,
  side,
}: {
  rows: Row[];
  label: string;
  side?: "old" | "next";
}) {
  return (
    <div className="listing">
      {side && <div className="side-label">{label}</div>}
      <pre
        tabIndex={0}
        aria-label={
          side && label !== "Original source" ? label + " source" : label
        }
      >
        {rows.map((row, i) => {
          if (row.kind === "gap")
            return (
              <span key={i} className="code-line gap">
                {row.text}
              </span>
            );
          if (side && row[side] === undefined) return null;
          const kind = label === "Original source" ? "context" : row.kind;
          return (
            <span key={i} className={"code-line " + kind}>
              <span className="line-number" aria-hidden="true">
                {side ? row[side] : (row.next ?? row.old)}
              </span>
              <span className="diff-sign" aria-hidden="true">
                {kind === "added" ? "+" : kind === "removed" ? "−" : ""}
              </span>
              {kind !== "context" && (
                <span className="sr-only">
                  {kind === "added" ? "Added line: " : "Removed line: "}
                </span>
              )}
              <code>
                <Syntax text={row.text} />
                {"\n"}
              </code>
            </span>
          );
        })}
      </pre>
    </div>
  );
}

export function LayoutSwitch({
  view,
  change,
}: {
  view: string;
  change: (v: string) => void;
}) {
  return (
    <div className="view-switch" role="group" aria-label="Code layout">
      <button aria-pressed={view === "diff"} onClick={() => change("diff")}>
        <List size={15} />
        Diff
      </button>
      <button aria-pressed={view === "split"} onClick={() => change("split")}>
        <Columns2 size={15} />
        Split
      </button>
    </div>
  );
}

export function Patch({
  run,
  original,
  view,
  notify,
  revised,
  setRevision,
}: {
  run: Run;
  revised: boolean;
  setRevision: (v: boolean) => void;
  original: boolean;
  view: string;
  notify: (v: string) => void;
}) {
  const [copied, setCopied] = useState("");
  const followup = run.study?.revision;

  const patch = revised && followup ? followup.patch : run.patch;
  const rows = lines(patch);
  const plus = rows.filter((r) => r.kind === "added").length,
    minus = rows.filter((r) => r.kind === "removed").length;
  async function copy() {
    try {
      await navigator.clipboard.writeText(patch);
      setCopied(patch);
      setTimeout(() => setCopied(""), 1800);
      notify(revised ? "Revision copied" : "Patch copied");
    } catch {
      notify("Clipboard unavailable. Download the evidence instead.");
    }
  }
  if (!patch)
    return (
      <p className="no-patch">
        {run.error ||
          (run.candidate_source
            ? "No lines changed."
            : "No patch recorded yet.")}
      </p>
    );
  return (
    <>
      {followup && !original && (
        <div className="revision">
          <div
            className="view-switch"
            role="group"
            aria-label="Compare geometry proposals"
          >
            <button aria-pressed={!revised} onClick={() => setRevision(false)}>
              Model patch
            </button>
            <button aria-pressed={revised} onClick={() => setRevision(true)}>
              Assistant revision
            </button>
          </div>
          <p>
            {revised
              ? "This follow-up keeps the coordinate check active. Replay and other tabs show the model run."
              : "An extra check caught a regression. Compare the separate correction."}
          </p>
        </div>
      )}
      <div className="file-bar">
        <img alt="" src="/images/python.svg" width="17" height="17" />
        <code>
          {(run.source_file || "candidate.py").split("/").map((part, i) => (
            <span key={i}>
              {i > 0 && (
                <>
                  /<wbr />
                </>
              )}
              {part}
            </span>
          ))}
        </code>
        {!original && (
          <>
            <span
              className="changes"
              aria-label={plus + " added, " + minus + " removed"}
            >
              <span>+{plus}</span>
              <span>−{minus}</span>
            </span>
            <button
              className="icon-button"
              aria-label={revised ? "Copy revision" : "Copy patch"}
              title="Copy displayed patch"
              onClick={copy}
            >
              {copied === patch ? <Check size={16} /> : <Copy size={16} />}
            </button>
          </>
        )}
      </div>
      {original ? (
        <Listing rows={rows} side="old" label="Original source" />
      ) : view === "split" ? (
        <div className="split-source">
          <Listing rows={rows} side="old" label="Before" />
          <Listing rows={rows} side="next" label="After" />
        </div>
      ) : (
        <Listing
          rows={rows}
          label={revised ? "Assistant revision diff" : "Proposed source diff"}
        />
      )}
    </>
  );
}
