import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Lightbulb, ListChecks, Sparkles } from "lucide-react";
import api from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { buildInsightPack, catalogMetricId } from "../lib/insightPack";
import { metricHref } from "../lib/metricLinks";

function lineHref(it) {
  const mid = catalogMetricId(it?.metric);
  if (!mid) return null;
  const extra = {};
  if (it.district) extra.district = it.district;
  if (it.division) extra.division = it.division;
  if (it.sro) extra.sro = it.sro;
  return metricHref(mid, {}, extra);
}

function Col({ icon: Icon, title, testid, items, empty, children }) {
  return (
    <section className="panel p-4 min-h-[8rem]" data-testid={testid} aria-labelledby={`${testid}-h`}>
      <div className="flex items-center gap-2 mb-3">
        <Icon size={16} className="text-[var(--gold)] shrink-0" aria-hidden />
        <h3 id={`${testid}-h`} className="font-head text-sm font-semibold text-[var(--text)]">{title}</h3>
      </div>
      {(!items || !items.length) && !children ? (
        <p className="text-xs text-[var(--text-3)]">{empty}</p>
      ) : (
        <ul className="space-y-3">
          {(items || []).map((it) => {
            const href = lineHref(it);
            return (
              <li key={it.id || it.title} className="text-sm">
                {href ? (
                  <Link className="font-medium text-[var(--text)] underline-offset-2 hover:underline" to={href} data-testid={`insight-line-${it.id}`}>
                    {it.title}
                  </Link>
                ) : (
                  <div className="font-medium text-[var(--text)]">{it.title}</div>
                )}
                {it.detail ? <div className="text-xs text-[var(--text-3)] mt-0.5">{it.detail}</div> : null}
              </li>
            );
          })}
        </ul>
      )}
      {children}
    </section>
  );
}

export default function InsightPack({ module, data, extra, grain }) {
  const { user } = useAuth();
  const [busy, setBusy] = useState(null);
  const [done, setDone] = useState(null);
  const pack = useMemo(
    () => buildInsightPack(module, data, { grain, ...extra }),
    [module, data, extra, grain],
  );

  const takeAction = async (a, i) => {
    if (a.skipCase) return;
    setBusy(i);
    try {
      const metric = catalogMetricId(a.metric, null);
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: a.module || module,
        severity: a.severity || "Medium",
        division: a.division,
        district: a.district,
        metric,
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from insight pack",
        });
      }
      setDone(i);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mb-6" data-testid="insight-pack">
      <div className="label-xs mb-2">Insights · Recommendations · Action items</div>
      <div className="grid md:grid-cols-3 gap-3 md:gap-4">
        <Col icon={Lightbulb} title="Insights" testid="insight-pack-insights" items={pack.insights} empty="No insight from this payload." />
        <Col icon={Sparkles} title="Recommendations" testid="insight-pack-recs" items={pack.recommendations} empty="No recommendation from this payload." />
        <Col icon={ListChecks} title="Action items" testid="insight-pack-actions" items={[]} empty="">
          {!(pack.actions || []).length ? (
            <p className="text-xs text-[var(--text-3)]">No action item from this payload.</p>
          ) : (
            <ul className="space-y-3">
              {pack.actions.map((a, i) => {
                const href = lineHref(a);
                return (
                  <li key={a.id || i} className="text-sm">
                    <div className="font-medium text-[var(--text)]">{a.title}</div>
                    {a.detail ? <div className="text-xs text-[var(--text-3)] mt-0.5">{a.detail}</div> : null}
                    <div className="mt-1.5 flex flex-wrap gap-2">
                      {href ? (
                        <Link className="btn-ghost text-[11px] px-2 py-1" to={href} data-testid={`insight-pack-open-${i}`}>
                          Open metric
                        </Link>
                      ) : null}
                      {a.skipCase ? (
                        <Link className="btn-ghost text-[11px] px-2 py-1" to={module === "profile" ? "/profile" : "/work"}>
                          Open related panel
                        </Link>
                      ) : (
                        <button
                          type="button"
                          className="btn-ghost text-[11px] px-2 py-1"
                          disabled={busy === i}
                          data-testid={`insight-pack-act-${i}`}
                          onClick={() => takeAction(a, i)}
                        >
                          {busy === i ? "Creating…" : done === i ? "Queued" : "Take action"}
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Col>
      </div>
    </div>
  );
}
