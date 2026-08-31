import React from "react";
import { Link } from "react-router-dom";
import { Loader, LoadError, Panel } from "../kit";
import { exceptionsPageState, formatApiError } from "../../lib/metricQuery";

const STATE_COPY = {
  loading: { title: "Loading", body: "Fetching governed metric data…" },
  empty: { title: "No data", body: "No data for this scope. Change a filter or drill out." },
  error: { title: "Panel failed", body: "This panel could not be loaded." },
  stale: { title: "Stale", body: "Figures may lag the source mart. Treat as indicative." },
  insufficient: { title: "Insufficient data", body: "Not enough observations to certify this cut." },
  unauthorized: { title: "Not authorised", body: "This metric or scope is outside your role." },
  unknown: { title: "Unknown metric", body: "This identifier is not in the governed registry." },
  invalid_filter: { title: "Invalid filter", body: "A query parameter is not supported for this metric." },
};

export function MetricEmptyState({ label = "No data for this scope" }) {
  return (
    <div className="text-center text-sm text-[var(--text-3)] py-10" data-testid="metric-empty" role="status">
      {label}
    </div>
  );
}

export function MetricPanelState({ kind = "empty", error, onRetry, label }) {
  const copy = STATE_COPY[kind] || STATE_COPY.empty;
  const body = label || (error ? formatApiError(error) : copy.body);
  return (
    <div
      className="text-center text-sm text-[var(--text-2)] py-8 px-4"
      data-testid={`metric-state-${kind}`}
      role={kind === "error" || kind === "unauthorized" || kind === "unknown" ? "alert" : "status"}
    >
      <div className="font-head font-semibold text-[var(--text)] mb-1">{copy.title}</div>
      <p className="text-[var(--text-3)]">{body}</p>
      {onRetry && (kind === "error" || kind === "unauthorized") && (
        <button type="button" className="btn-ghost text-xs px-3 py-1.5 mt-3" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function MetricErrorState({ error, onRetry, kind, homeHref }) {
  if (kind && kind !== "error") {
    return (
      <div className="panel panel-hi p-6 max-w-lg mx-auto mt-8" data-testid="metric-route-error" role="alert">
        <div className="font-head font-semibold text-[var(--text)] mb-2">{STATE_COPY[kind]?.title || "Unable to open metric"}</div>
        <p className="text-sm text-[var(--text-2)] mb-4">{formatApiError(error) || STATE_COPY[kind]?.body}</p>
        {kind === "unauthorized" && (
          <Link to={homeHref || "/"} className="btn-primary px-4 py-2 text-sm inline-block" data-testid="metric-unauthorized-home">
            Open your command centre
          </Link>
        )}
        {onRetry && (
          <button type="button" data-testid="load-retry" onClick={onRetry} className="btn-primary px-4 py-2 text-sm">
            Retry
          </button>
        )}
      </div>
    );
  }
  return <LoadError error={formatApiError(error)} onRetry={onRetry} />;
}

export function MetricLoading({ label = "Loading metric intelligence…" }) {
  return <Loader label={label} />;
}

export function MetricSection({
  title, subtitle, testid, children, enabled = true, actions,
  loading, error, empty, stale, unauthorized, insufficient, onRetry, emptyLabel,
  className = "",
}) {
  if (!enabled) return null;
  let body = children;
  if (unauthorized) body = <MetricPanelState kind="unauthorized" error={error} onRetry={onRetry} />;
  else if (error) body = <MetricPanelState kind="error" error={error} onRetry={onRetry} />;
  else if (loading) body = <MetricPanelState kind="loading" />;
  else if (insufficient) body = <MetricPanelState kind="insufficient" />;
  else if (empty) body = <MetricPanelState kind="empty" label={emptyLabel} />;
  return (
    <Panel title={title} subtitle={subtitle} testid={testid} className={`mb-4 ${className}`.trim()} actions={actions}>
      {stale && !loading && !error && (
        <div className="text-xs text-[var(--med)] mb-2" role="status" data-testid="metric-state-stale">
          {STATE_COPY.stale.body}
        </div>
      )}
      {body}
    </Panel>
  );
}

export function ExceptionsPager({ data, offset, limit, onOffset }) {
  const pageCount = (data?.exceptions || data?.breach_queue || []).length;
  const st = exceptionsPageState({
    offset,
    limit,
    pageCount,
    total: data?.total,
  });
  const breachOff = data?.first_breach_offset;
  const canJumpBreach = Number.isFinite(breachOff) && breachOff !== offset;
  if (!st.show && !canJumpBreach) return null;
  const label = st.total != null
    ? `${st.from}–${st.to} of ${st.total}`
    : `${st.from}–${st.to}`;
  return (
    <nav
      className="flex items-center justify-end gap-2 mt-3 text-xs flex-wrap"
      data-testid="metric-exceptions-pager"
      aria-label="Exception list pages"
    >
      {canJumpBreach ? (
        <button
          type="button"
          className="btn-ghost text-xs px-3 py-1.5"
          data-testid="metric-exceptions-first-breach"
          onClick={() => onOffset && onOffset(breachOff)}
        >
          First breached
        </button>
      ) : null}
      {st.show ? (
        <>
          <button
            type="button"
            className="btn-ghost text-xs px-3 py-1.5"
            data-testid="metric-exceptions-prev"
            disabled={!st.canPrev}
            onClick={() => onOffset && onOffset(st.prevOffset)}
          >
            Prev
          </button>
          <span data-testid="metric-exceptions-page-label" className="text-[var(--text-3)] tabular-nums">
            {label}
          </span>
          <button
            type="button"
            className="btn-ghost text-xs px-3 py-1.5"
            data-testid="metric-exceptions-next"
            disabled={!st.canNext}
            onClick={() => onOffset && onOffset(st.nextOffset)}
          >
            Next
          </button>
        </>
      ) : null}
    </nav>
  );
}
