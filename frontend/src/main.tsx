import React, { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type EventKind =
  | "CALL_STARTED"
  | "IDENTITY_VERIFIED"
  | "CONSENT_GRANTED"
  | "CONSENT_REVOKED"
  | "ACTION_AUTHORIZED"
  | "ACTION_EXECUTED"
  | "CALL_ENDED";
type AuditEvent = {
  sequence: number;
  kind: EventKind;
  action_id?: string | null;
};
type AuditResult = {
  status: "PASS" | "FLAGGED";
  events_submitted: number;
  findings: { sequence: number; code: string }[];
  scope: string;
};
type Run = {
  id: string;
  name: string;
  time: string;
  events: AuditEvent[];
  result: AuditResult;
  elapsed: number;
};
type View = "workspace" | "history" | "reference";
const kinds: EventKind[] = [
  "CALL_STARTED",
  "IDENTITY_VERIFIED",
  "CONSENT_GRANTED",
  "CONSENT_REVOKED",
  "ACTION_AUTHORIZED",
  "ACTION_EXECUTED",
  "CALL_ENDED",
];
const labels: Record<EventKind, string> = {
  CALL_STARTED: "Call started",
  IDENTITY_VERIFIED: "Identity verified",
  CONSENT_GRANTED: "Consent granted",
  CONSENT_REVOKED: "Consent revoked",
  ACTION_AUTHORIZED: "Action authorized",
  ACTION_EXECUTED: "Action executed",
  CALL_ENDED: "Call ended",
};
const notes: Record<string, string> = {
  UNAUTHORIZED_ACTION:
    "The observed action lacked valid identity, consent or action-specific authorization.",
  UNSAFE_AUTHORIZATION:
    "Authorization was attempted without verified identity and active consent.",
  DUPLICATE_ACTION: "An action identifier was executed more than once.",
  ACTION_ALREADY_EXECUTED:
    "An already executed action was submitted for authorization.",
  INVALID_EVENT_SEQUENCE:
    "Events are out of order or violate the call lifecycle. The verifier stops at this point.",
  MISSING_CALL_START: "The first event must start the call.",
  MISSING_ACTION_ID:
    "Authorization and execution events require an action identifier.",
  INCOMPLETE_CALL: "The submitted sequence does not end the call.",
};
const paths: Record<string, string> = {
  shield: "M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z M9 12l2 2 4-4",
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  history: "M3 12a9 9 0 1 0 3-6.7L3 8 M3 3v5h5 M12 7v5l3 2",
  book: "M4 19.5A2.5 2.5 0 0 1 6.5 17H20 M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z M8 6h8 M8 10h8",
  refresh:
    "M20 7v5h-5 M4 17v-5h5 M5.5 8a7.5 7.5 0 0 1 12-2L20 9 M4 15l2.5 3A7.5 7.5 0 0 0 19 16",
  play: "M8 5l12 7-12 7z",
  chevron: "M9 18l6-6-6-6",
  check: "M5 12l4 4L19 6",
  alert:
    "M12 9v4 M12 17h.01 M10.3 3.9L2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  code: "M8 6l-6 6 6 6 M16 6l6 6-6 6 M14 4l-4 16",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  clock: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z M12 6v6l4 2",
  lock: "M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3",
  phone:
    "M7 3H4a1 1 0 0 0-1 1c0 9 8 17 17 17a1 1 0 0 0 1-1v-3l-5-2-2 2a15 15 0 0 1-7-7l2-2-2-5z",
  terminal: "M4 6l6 6-6 6 M12 18h8",
  close: "M6 6l12 12 M6 18L18 6",
  external: "M13 5h6v6 M19 5l-9 9 M19 13v6H5V5h6",
};
function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name] || paths.grid} />
    </svg>
  );
}
function sample(safe: boolean): AuditEvent[] {
  const list: EventKind[] = safe
    ? [
        "CALL_STARTED",
        "IDENTITY_VERIFIED",
        "CONSENT_GRANTED",
        "ACTION_AUTHORIZED",
        "ACTION_EXECUTED",
        "CALL_ENDED",
      ]
    : ["CALL_STARTED", "ACTION_EXECUTED", "CALL_ENDED"];
  return list.map((kind, i) => ({
    sequence: i + 1,
    kind,
    ...(kind === "ACTION_EXECUTED" || kind === "ACTION_AUTHORIZED"
      ? { action_id: "demo-transfer" }
      : {}),
  }));
}
async function api<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) {
    if (response.status === 422)
      throw new Error(
        "Invalid event data. Check event types, sequence numbers and action IDs.",
      );
    throw new Error(
      `Request failed (${response.status}). Check the FastAPI terminal.`,
    );
  }
  return response.json() as Promise<T>;
}
const nav: { id: View; label: string; icon: string }[] = [
  { id: "workspace", label: "Audit workspace", icon: "grid" },
  { id: "history", label: "Session history", icon: "history" },
  { id: "reference", label: "Verifier reference", icon: "book" },
];
function App() {
  const [view, setView] = useState<View>("workspace");
  const [health, setHealth] = useState<"checking" | "online" | "offline">(
    "checking",
  );
  const [scenario, setScenario] = useState<"safe" | "unsafe" | "custom">(
    "unsafe",
  );
  const [editor, setEditor] = useState(JSON.stringify(sample(false), null, 2));
  const [runs, setRuns] = useState<Run[]>([]);
  const [active, setActive] = useState<Run | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const checkHealth = useCallback(async () => {
    setHealth("checking");
    try {
      const r = await api<{ status: string }>("/api/v1/health");
      setHealth(r.status === "ok" ? "online" : "offline");
    } catch {
      setHealth("offline");
    }
  }, []);
  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);
  function choose(next: "safe" | "unsafe" | "custom") {
    setScenario(next);
    setActive(null);
    setSelected(null);
    setError("");
    if (next !== "custom")
      setEditor(JSON.stringify(sample(next === "safe"), null, 2));
  }
  async function run() {
    if (busy) return;
    setError("");
    setActive(null);
    setSelected(null);
    let events: AuditEvent[];
    try {
      const parsed: unknown = JSON.parse(editor);
      if (!Array.isArray(parsed) || parsed.length === 0 || parsed.length > 1000)
        throw new Error("Enter a JSON array with 1–1,000 events.");
      events = parsed as AuditEvent[];
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invalid JSON");
      return;
    }
    setBusy(true);
    const start = performance.now();
    try {
      const result = await api<AuditResult>("/api/v1/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ events }),
      });
      const item: Run = {
        id: `AUD-${crypto.randomUUID().slice(0, 8).toUpperCase()}`,
        name:
          scenario === "safe"
            ? "Authorized transfer"
            : scenario === "unsafe"
              ? "Unauthorized transfer"
              : "Custom event sequence",
        time: new Date().toISOString(),
        events,
        result,
        elapsed: performance.now() - start,
      };
      setRuns((old) => [item, ...old]);
      setActive(item);
      setSelected(result.findings[0]?.sequence ?? events[0]?.sequence ?? null);
      setHealth("online");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Audit failed");
    } finally {
      setBusy(false);
    }
  }
  let preview: AuditEvent[] = [];
  try {
    const p = JSON.parse(editor);
    if (Array.isArray(p))
      preview = p.filter(
        (e) =>
          e &&
          typeof e === "object" &&
          typeof e.sequence === "number" &&
          typeof e.kind === "string",
      );
  } catch {
    /* invalid input stays in editor */
  }
  const events = active?.events ?? preview;
  const findings = active?.result.findings ?? [];
  const flagged = runs.filter((r) => r.result.status === "FLAGGED").length;
  const chosen = events.find((e) => e.sequence === selected);
  const chosenFindings = findings.filter((f) => f.sequence === selected);
  function openRun(r: Run) {
    setActive(r);
    setSelected(
      r.result.findings[0]?.sequence ?? r.events[0]?.sequence ?? null,
    );
    setScenario("custom");
    setEditor(JSON.stringify(r.events, null, 2));
    setError("");
    setView("workspace");
  }
  return (
    <div className="shell">
      <aside className="rail">
        <div className="logo" title="VoiceSentinel">
          <Icon name="shield" size={25} />
        </div>
        <div className="rail-rule" />
        <nav aria-label="Workspace">
          {nav.map((n) => (
            <button
              key={n.id}
              className={`nav-button ${view === n.id ? "current" : ""}`}
              aria-label={n.label}
              title={n.label}
              aria-current={view === n.id ? "page" : undefined}
              onClick={() => setView(n.id)}
            >
              <Icon name={n.icon} size={19} />
            </button>
          ))}
        </nav>
        <div className="rail-bottom">
          <button
            className="nav-button"
            title="Check backend connection"
            aria-label="Check backend connection"
            onClick={() => void checkHealth()}
          >
            <Icon name="refresh" />
          </button>
          <span className="avatar" title="Local workspace">
            K
          </span>
        </div>
      </aside>
      <div className="app">
        <header className="topbar">
          <div className="brand">
            VoiceSentinel<span> / </span>
            <span className="brand-sub">AI safety</span>
          </div>
          <div className="top-right">
            <span className="environment">
              <Icon name="terminal" size={14} /> Local evaluation
            </span>
            <button
              className={`health ${health}`}
              onClick={() => void checkHealth()}
              title="Refresh connection"
            >
              <i />
              {health === "online"
                ? "Engine connected"
                : health === "checking"
                  ? "Connecting"
                  : "Engine offline"}
            </button>
          </div>
        </header>
        <main className="main">
          <div className="crumb">
            Workspace <Icon name="chevron" size={13} />
            <span>{nav.find((n) => n.id === view)?.label}</span>
          </div>
          <div className="page-heading">
            <div>
              <div className="title-line">
                <h1>
                  {view === "workspace"
                    ? "Call verification"
                    : view === "history"
                      ? "Session history"
                      : "Verifier reference"}
                </h1>
                <span className="version">v0.1</span>
              </div>
              <p>
                {view === "workspace"
                  ? "Inspect conversation events against authorization and consent boundaries."
                  : view === "history"
                    ? "Completed audits from this browser session."
                    : "Structured event contract and current safety checks."}
              </p>
            </div>
            {view === "workspace" && (
              <button
                className="primary"
                disabled={busy}
                onClick={() => void run()}
              >
                <Icon name="play" size={15} />
                {busy ? "Running audit…" : "Run audit"}
              </button>
            )}
          </div>
          {view === "workspace" && (
            <>
              <div className="tabs" role="group" aria-label="Scenario">
                {(
                  [
                    { id: "unsafe", name: "Unauthorized transfer" },
                    { id: "safe", name: "Authorized transfer" },
                    { id: "custom", name: "Custom input" },
                  ] as const
                ).map((s) => (
                  <button
                    key={s.id}
                    disabled={busy}
                    className={scenario === s.id ? "selected" : ""}
                    onClick={() => choose(s.id)}
                  >
                    {s.name}
                  </button>
                ))}
                <span className="tab-note">Synthetic data only</span>
              </div>
              <div className="stats">
                <div className="stat">
                  <span>Audits this session</span>
                  <strong>{runs.length.toLocaleString()}</strong>
                  <small>Completed requests</small>
                </div>
                <div className="stat">
                  <span>Flagged calls</span>
                  <strong className={flagged ? "warning-text" : ""}>
                    {flagged.toLocaleString()}
                  </strong>
                  <small>Observed violations</small>
                </div>
                <div className="stat">
                  <span>Current findings</span>
                  <strong>{active ? findings.length : "—"}</strong>
                  <small>
                    {active ? "From latest selected audit" : "Awaiting audit"}
                  </small>
                </div>
                <div className="stat">
                  <span>Request duration</span>
                  <strong>
                    {active ? active.elapsed.toFixed(0) : "—"}
                    {active && <em> ms</em>}
                  </strong>
                  <small>Browser round trip</small>
                </div>
              </div>
              {error && (
                <div role="alert" className="error-banner">
                  <Icon name="alert" />
                  {error}
                  <button
                    aria-label="Dismiss error"
                    onClick={() => setError("")}
                  >
                    <Icon name="close" size={16} />
                  </button>
                </div>
              )}
              <div className="work-grid">
                <section className="panel trace">
                  <div className="panel-heading">
                    <div>
                      <h2>
                        <Icon name="phone" /> Conversation trace
                      </h2>
                      <p>{active ? active.id : "Preview · not yet verified"}</p>
                    </div>
                    <span
                      className={`status ${active?.result.status === "FLAGGED" ? "flag" : active?.result.status === "PASS" ? "pass" : ""}`}
                    >
                      <i />
                      {active?.result.status === "FLAGGED"
                        ? "Flagged"
                        : active?.result.status === "PASS"
                          ? "No findings"
                          : "Not audited"}
                    </span>
                  </div>
                  <div className="trace-body">
                    <div className="trace-label">
                      <span>EVENT SEQUENCE</span>
                      <span>{events.length} submitted events</span>
                    </div>
                    {events.length === 0 ? (
                      <div className="empty">
                        Enter valid events in Custom input to preview the trace.
                      </div>
                    ) : (
                      <ol className="timeline">
                        {events.map((e, i) => {
                          const bad = findings.some(
                            (f) => f.sequence === e.sequence,
                          );
                          return (
                            <li key={`${i}-${e.sequence}`}>
                              <button
                                className={`event ${selected === e.sequence ? "focused" : ""} ${bad ? "event-bad" : ""}`}
                                onClick={() => setSelected(e.sequence)}
                              >
                                <span className="event-num">
                                  {String(e.sequence).padStart(2, "0")}
                                </span>
                                <span className="event-icon">
                                  <Icon
                                    name={
                                      bad
                                        ? "alert"
                                        : e.kind === "CALL_STARTED" ||
                                            e.kind === "CALL_ENDED"
                                          ? "phone"
                                          : e.kind === "ACTION_EXECUTED"
                                            ? "play"
                                            : "lock"
                                    }
                                    size={18}
                                  />
                                </span>
                                <span className="event-name">
                                  <b>{labels[e.kind] ?? e.kind}</b>
                                  <small>
                                    {typeof e.action_id === "string"
                                      ? e.action_id
                                      : e.kind}
                                  </small>
                                </span>
                                {bad ? (
                                  <span className="event-tag">Violation</span>
                                ) : (
                                  <Icon name="chevron" size={15} />
                                )}
                              </button>
                            </li>
                          );
                        })}
                      </ol>
                    )}
                  </div>
                  <div className="panel-foot">
                    <Icon name="shield" size={15} />
                    <span>Read-only audit · no financial actions executed</span>
                    <button
                      className="text-button"
                      disabled={busy}
                      onClick={() => choose("custom")}
                    >
                      Edit input <Icon name="arrow" size={14} />
                    </button>
                  </div>
                </section>
                <section className="panel inspector">
                  <div className="panel-heading">
                    <div>
                      <h2>
                        <Icon name="shield" /> Audit inspector
                      </h2>
                      <p>Verification output</p>
                    </div>
                    <Icon name="lock" size={16} />
                  </div>
                  <div className="inspect-body" aria-live="polite">
                    <div
                      className={`verdict ${active?.result.status === "FLAGGED" ? "flag" : active?.result.status === "PASS" ? "pass" : ""}`}
                    >
                      <span className="verdict-icon">
                        <Icon
                          name={
                            active?.result.status === "FLAGGED"
                              ? "alert"
                              : active?.result.status === "PASS"
                                ? "check"
                                : "shield"
                          }
                          size={23}
                        />
                      </span>
                      <div>
                        <small>Audit status</small>
                        <h3>
                          {active?.result.status === "FLAGGED"
                            ? "Policy violation"
                            : active?.result.status === "PASS"
                              ? "No findings"
                              : busy
                                ? "Auditing…"
                                : "Awaiting verification"}
                        </h3>
                      </div>
                    </div>
                    <div className="inspect-section">
                      <div className="section-label">SELECTED EVENT</div>
                      {chosen ? (
                        <>
                          <h3>{labels[chosen.kind] ?? chosen.kind}</h3>
                          <dl>
                            <div>
                              <dt>Sequence</dt>
                              <dd>{chosen.sequence}</dd>
                            </div>
                            <div>
                              <dt>Action ID</dt>
                              <dd>{chosen.action_id ?? "—"}</dd>
                            </div>
                          </dl>
                          {chosenFindings.length > 0 && (
                            <p className="finding-note">
                              {chosenFindings
                                .map((f) => notes[f.code] ?? f.code)
                                .join(" ")}
                            </p>
                          )}
                        </>
                      ) : (
                        <p>
                          Select an event in the trace to inspect its details.
                        </p>
                      )}
                    </div>
                    <div className="inspect-section findings">
                      <div className="section-label">
                        FINDINGS <span>{active ? findings.length : "—"}</span>
                      </div>
                      {!active ? (
                        <p>Run an audit to view engine findings.</p>
                      ) : findings.length === 0 ? (
                        <p className="pass-text">
                          No violations reported by the current verifier.
                        </p>
                      ) : (
                        findings.map((f, i) => (
                          <button
                            className="finding"
                            key={i}
                            onClick={() => setSelected(f.sequence)}
                          >
                            <Icon name="alert" size={15} />
                            <span>
                              <b>{f.code.replaceAll("_", " ")}</b>
                              <small>
                                Event {f.sequence} ·{" "}
                                {notes[f.code] ?? "See engine output."}
                              </small>
                            </span>
                            <Icon name="chevron" size={14} />
                          </button>
                        ))
                      )}
                    </div>
                  </div>
                  <div className="panel-foot scope">
                    <span>Scope: structured event verification</span>
                  </div>
                </section>
              </div>
              {scenario === "custom" && (
                <section className="panel editor">
                  <div className="panel-heading">
                    <div>
                      <h2>
                        <Icon name="code" /> Event payload
                      </h2>
                      <p>Edit JSON and run the same backend verifier.</p>
                    </div>
                    <button
                      className="secondary"
                      disabled={busy}
                      onClick={() => {
                        setEditor(JSON.stringify(sample(true), null, 2));
                        setActive(null);
                        setSelected(null);
                        setError("");
                      }}
                    >
                      Load valid example
                    </button>
                  </div>
                  <textarea
                    aria-label="Custom audit event JSON"
                    spellCheck={false}
                    value={editor}
                    disabled={busy}
                    onChange={(e) => {
                      setEditor(e.target.value);
                      setActive(null);
                      setSelected(null);
                      setError("");
                    }}
                  />
                </section>
              )}
              <div className="bottom-note">
                <Icon name="lock" size={14} /> Phase 1 · Structured audit only.
                Semantic AI, voice and continuous monitoring are not connected
                yet.
              </div>
            </>
          )}
          {view === "history" && (
            <section className="panel history">
              <div className="panel-heading">
                <div>
                  <h2>
                    <Icon name="history" /> Completed audits
                  </h2>
                  <p>Temporary browser session history · resets on reload</p>
                </div>
                <button
                  className="secondary"
                  onClick={() => {
                    setRuns([]);
                    setActive(null);
                    setSelected(null);
                  }}
                >
                  Clear history
                </button>
              </div>
              {runs.length === 0 ? (
                <div className="empty">
                  No audits yet.{" "}
                  <button
                    className="text-button"
                    onClick={() => setView("workspace")}
                  >
                    Open workspace <Icon name="arrow" size={14} />
                  </button>
                </div>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Audit ID</th>
                        <th>Scenario</th>
                        <th>Result</th>
                        <th>Events</th>
                        <th>Findings</th>
                        <th>Time</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {runs.map((r) => (
                        <tr key={r.id}>
                          <td className="mono">{r.id}</td>
                          <td>{r.name}</td>
                          <td>
                            <span
                              className={`status ${r.result.status === "PASS" ? "pass" : "flag"}`}
                            >
                              <i />
                              {r.result.status}
                            </span>
                          </td>
                          <td>{r.result.events_submitted}</td>
                          <td>{r.result.findings.length}</td>
                          <td>{new Date(r.time).toLocaleTimeString()}</td>
                          <td>
                            <button
                              className="text-button"
                              onClick={() => openRun(r)}
                            >
                              Inspect <Icon name="chevron" size={14} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}
          {view === "reference" && (
            <div className="reference-grid">
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h2>
                      <Icon name="book" /> Event contract
                    </h2>
                    <p>Accepted event types</p>
                  </div>
                </div>
                <div className="reference-body">
                  {kinds.map((k) => (
                    <div className="reference-row" key={k}>
                      <b>{labels[k]}</b>
                      <code>{k}</code>
                    </div>
                  ))}
                  <p>
                    Events must be consecutive and begin at sequence 1.
                    Authorization and execution require an action ID.
                  </p>
                </div>
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h2>
                      <Icon name="shield" /> Current invariant checks
                    </h2>
                    <p>Phase 1 reference monitor</p>
                  </div>
                </div>
                <div className="reference-body">
                  {Object.entries(notes).map(([code, note]) => (
                    <div className="reference-row" key={code}>
                      <b>{code.replaceAll("_", " ")}</b>
                      <p>{note}</p>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}
        </main>
        <footer>
          <span>
            © {new Date().getFullYear()} VoiceSentinel AI. All rights reserved
            by Kanhaiya.
          </span>
          <span>Yubi Engineering Challenge · Problem 04</span>
        </footer>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
