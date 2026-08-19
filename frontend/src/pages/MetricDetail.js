import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import { PageHeader } from "../components/kit";
import { useDrill } from "../lib/drillContext";
import {
  applyFilterPatch, errorKind, EXCEPTIONS_PAGE_SIZE, metricQueryString, panelEnabled,
  parseExceptionsOffset, readMetricSearch, resolveMetricRoute, trendVisualType, withDefaultFy,
} from "../lib/metricQuery";
import { visualToChartType } from "../components/metric/MetricVisual";
import { MetricLoading, MetricErrorState } from "../components/metric/MetricStates";
import { MetricPageHeader, MetricHero, MetricStatus, MetricTarget } from "../components/metric/MetricHeader";
import MetricFilters from "../components/metric/MetricFilters";
import {
  MetricTrend, MetricBreakdown, MetricGeography, MetricDistribution, MetricDrivers, MetricComparison,
  MetricWaterfall, MetricMix, MetricHeatmap, MetricFunnel, MetricDecomposition,
} from "../components/metric/MetricCharts";
import {
  MetricAgeing, MetricBoxRange, MetricDemandCapacity, MetricInflowOutflow, MetricBurnDown,
  MetricOpsHeatmaps, MetricBreachQueue, MetricSimulation,
} from "../components/metric/MetricOps";
import { MetricAsrScatter, MetricAsrSimulation, MetricJourneyExtras } from "../components/metric/MetricExperience";
import { MetricPlatform } from "../components/metric/MetricPlatform";
import {
  MetricReviewQueue, MetricExplainability, MetricComparables, MetricRecovery, MetricNetworkPanel,
  MetricNetworkIntel, MetricInvestigativeEvidence, MetricReviewDecision,
} from "../components/metric/MetricRisk";
import { MetricExceptions, MetricEvidence, MetricLineage, MetricRelated, MetricAINarrative, MetricActions, MetricExport } from "../components/metric/MetricIntelligence";

export default function MetricDetail() {
  const { metricId } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const drill = useDrill();

  useEffect(() => {
    if (params.get("fy")) return;
    setParams(withDefaultFy(params), { replace: true });
  }, [params, setParams]);

  const scope = useMemo(() => readMetricSearch(params), [params]);
  const qs = useMemo(() => metricQueryString(scope, scope.extras), [scope]);
  const enc = metricId ? encodeURIComponent(metricId) : "";

  const def = useFetch(metricId ? `/metrics/${enc}` : null);
  const rec = def.data;
  const routeKind = resolveMetricRoute({ errorMeta: def.errorMeta, error: def.error, metric: rec });
  const ready = Boolean(rec?.id) && !def.error;
  const chartType = visualToChartType(trendVisualType(rec) || rec?.primary_visual);

  useEffect(() => {
    if (!ready) return;
    drill.setDrill({
      fy: scope.fy,
      geoLevel: scope.geoLevel,
      geoKey: scope.geoKey,
      division: scope.division || undefined,
      district: scope.district || undefined,
      slices: {
        article: scope.article || undefined,
        urbanRural: scope.urbanRural || undefined,
        ...(scope.extras || {}),
      },
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [qs, ready]);

  const summary = useFetch(ready ? `/metrics/${enc}/summary?${qs}` : null);
  const series = useFetch(ready && (panelEnabled(rec, "trend") || panelEnabled(rec, "sparkline")) ? `/metrics/${enc}/series?${qs}` : null);
  const breakdown = useFetch(ready && panelEnabled(rec, "breakdown") ? `/metrics/${enc}/breakdown?${qs}` : null);
  const geo = useFetch(ready && panelEnabled(rec, "geography") ? `/metrics/${enc}/geo?${qs}` : null);
  const dist = useFetch(ready && panelEnabled(rec, "distribution") ? `/metrics/${enc}/distribution?${qs}` : null);
  const needDrivers = ["drivers", "waterfall", "mix", "heatmap", "funnel", "boxplot", "simulation", "network", "timeline"].some((n) => panelEnabled(rec, n));
  const drivers = useFetch(ready && needDrivers ? `/metrics/${enc}/drivers?${qs}` : null);
  const pageLimit = EXCEPTIONS_PAGE_SIZE;
  const pageOffset = parseExceptionsOffset(params);
  const exceptions = useFetch(ready && panelEnabled(rec, "exceptions")
    ? `/metrics/${enc}/exceptions?${qs}&limit=${pageLimit}&offset=${pageOffset}`
    : null);
  const onExceptionsOffset = (next) => {
    setParams(applyFilterPatch(params, "offset", next ? String(next) : "", rec?.filters?.supported), { replace: true });
  };
  const evidence = useFetch(ready && panelEnabled(rec, "evidence") ? `/metrics/${enc}/evidence?${qs}` : null);
  const lineage = useFetch(ready && panelEnabled(rec, "lineage") ? `/metrics/${enc}/lineage?${qs}` : null);
  const related = useFetch(ready && panelEnabled(rec, "related") ? `/metrics/${enc}/related?${qs}` : null);
  const compare = useFetch(ready && panelEnabled(rec, "comparison") ? `/metrics/${enc}/compare?${qs}` : null);
  const [selectedLead, setSelectedLead] = useState(null);
  const { data: dimData } = useFetch("/executive/mis/dimensions");

  const onFilter = (key, value) => {
    setParams(applyFilterPatch(params, key, value, rec?.filters?.supported), { replace: true });
  };

  const onBreakRow = (r) => {
    const next = breakdown.data?.next_level;
    if (next === "division") onFilter("division", r.division || r.name);
    else if (next === "district") onFilter("district", r.name);
    else if (next === "sro") onFilter("sro", r.code || r.name);
    else if (next === "article") onFilter("article", r.article || r.name);
    else if (next === "slot") onFilter("slot", r.slot || r.name);
    else if (next === "ageBucket") onFilter("ageBucket", r.ageBucket || r.bucket || r.name);
    else if (next === "serviceType") onFilter("serviceType", r.serviceType || r.name);
    else if (next === "riskBand") onFilter("riskBand", r.name);
    else if (next === "network") onFilter("network", r.name || r.id);
    else if (next === "entity") onFilter("entity", r.id || r.code || r.name);
    else if (next === "transaction") {
      if (rec?.family === "NW") onFilter("dimension", "transaction");
      else onFilter("article", r.article || r.name);
    }
    else if (next === "zone") onFilter("zone", r.name || r.id);
    else if (next === "journeyStage") onFilter("journeyStage", r.name);
    else if (next === "channel") onFilter("channel", r.name || r.channel);
    else if (next === "defaceStatus") onFilter("defaceStatus", r.name);
    else if (next === "system") onFilter("system", r.name || r.id);
    else if (next === "qualityDimension") onFilter("qualityDimension", r.name);
    else if (next === "case" && r.reason) onFilter("riskReason", r.reason);
  };

  const onArticle = (row) => {
    const name = row?.article || row?.driver || row?.name;
    if (name) onFilter("article", name);
  };

  if (def.loading) return <MetricLoading />;
  if (routeKind === "unknown" || routeKind === "unauthorized" || def.error) {
    return (
      <div data-testid="metric-detail-page">
        <MetricErrorState kind={routeKind === "pending" ? "error" : routeKind} error={def.error} onRetry={def.refetch} />
      </div>
    );
  }

  const summaryKind = errorKind(summary.errorMeta, summary.error);
  const stale = rec?.freshness === "stale" || summary.data?.summary?.freshness === "stale";
  const insufficient = summary.data?.summary?.status === "Insufficient Data" || summary.data?.summary?.unavailable;
  const heroUnauthorized = summaryKind === "unauthorized";

  return (
    <div data-testid="metric-detail-page">
      <PageHeader
        testid="metric-header"
        title="Metric Intelligence"
        subtitle="Governed KPI workspace — filters are URL-addressable."
      />
      <MetricFilters
        testid="metric-filters"
        metric={rec}
        params={params}
        dimensions={dimData?.dimensions}
        onChange={onFilter}
        onBack={() => navigate(-1)}
      />
      {summary.data?.degraded && (
        <div className="panel p-3 mb-4 text-sm" role="status">{summary.data.degrade_reason}</div>
      )}
      <MetricPageHeader
        metric={rec}
        scope={scope}
        aliasWarning={rec?.deprecation_warning}
      />
      <MetricHero
        summary={summary.data?.summary}
        unit={rec?.unit}
        loading={summary.loading}
        error={summary.error}
        onRetry={summary.refetch}
        unauthorized={heroUnauthorized}
        insufficient={insufficient && !summary.loading && !summary.error}
        stale={stale}
        sparkline={panelEnabled(rec, "sparkline") ? series.data?.series : null}
      />
      <MetricStatus summary={summary.data?.summary} rec={rec} />
      <MetricTarget
        enabled={panelEnabled(rec, "target") && summary.data?.summary?.target != null}
        summary={summary.data?.summary}
        unit={rec?.unit}
        loading={summary.loading}
        error={summary.error}
        onRetry={summary.refetch}
      />
      <MetricTrend enabled={panelEnabled(rec, "trend")} series={series.data} loading={series.loading} error={series.error} onRetry={series.refetch} chartType={chartType} stale={stale} />
      <MetricComparison enabled={panelEnabled(rec, "comparison")} data={compare.data} loading={compare.loading} error={compare.error} onRetry={compare.refetch} />
      <div className="grid lg:grid-cols-2 gap-4">
        <MetricGeography
          enabled={panelEnabled(rec, "geography")}
          data={geo.data}
          loading={geo.loading}
          error={geo.error}
          onRetry={geo.refetch}
          onSelect={(p) => onFilter("district", p.name)}
        />
        <MetricBreakdown
          enabled={panelEnabled(rec, "breakdown")}
          data={breakdown.data}
          loading={breakdown.loading}
          error={breakdown.error}
          onRetry={breakdown.refetch}
          onRow={onBreakRow}
        />
      </div>
      <MetricWaterfall enabled={panelEnabled(rec, "waterfall")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricMix enabled={panelEnabled(rec, "mix")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onSelect={onArticle} />
      <MetricHeatmap enabled={panelEnabled(rec, "heatmap") && !["SRV", "PEN", "CAP"].includes(rec?.family)} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onSelect={(c) => { if (c?.district) { if (rec?.family === "CIT") onFilter("journeyStage", c.district); else onFilter("district", c.district); } if (c?.article && rec?.family === "RSK") onFilter("riskReason", c.article); else if (c?.article && rec?.family !== "CIT") onFilter("article", c.article); }} />
      <MetricOpsHeatmaps
        enabled={panelEnabled(rec, "heatmap") && ["SRV", "PEN", "CAP"].includes(rec?.family)}
        data={drivers.data}
        loading={drivers.loading}
        error={drivers.error}
        onRetry={drivers.refetch}
        onSelect={(c) => {
          if (c?.day || c?.slot) { if (c.slot) onFilter("slot", c.slot); }
          else if (c?.article && ["0–7", "8–30", "31+", "31–90", "90+"].includes(c.article)) onFilter("ageBucket", c.article === "31+" ? "31–90" : c.article);
          else { if (c?.district) onFilter("district", c.district); if (c?.article) onFilter("sro", c.article); }
        }}
      />
      <MetricFunnel enabled={panelEnabled(rec, "funnel")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricAgeing enabled={rec?.family === "PEN"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onSelect={(b) => onFilter("ageBucket", b)} />
      <MetricBoxRange enabled={panelEnabled(rec, "boxplot")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onSelect={(code) => onFilter("sro", code)} />
      <MetricDemandCapacity enabled={rec?.family === "CAP"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricInflowOutflow enabled={rec?.family === "PEN"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricBurnDown enabled={rec?.family === "PEN" || rec?.id === "CAP-05"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricDecomposition enabled={["REV", "REG"].includes(rec?.family) && (panelEnabled(rec, "waterfall") || panelEnabled(rec, "drivers"))} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricDrivers enabled={panelEnabled(rec, "drivers")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onDriver={onArticle} />
      <MetricDistribution enabled={panelEnabled(rec, "distribution")} data={dist.data} loading={dist.loading} error={dist.error} onRetry={dist.refetch} />
      <MetricBreachQueue enabled={panelEnabled(rec, "exceptions") && ["SRV", "PEN", "CAP"].includes(rec?.family)} data={{ ...(exceptions.data || {}), breach_queue: exceptions.data?.exceptions || drivers.data?.breach_queue }} loading={exceptions.loading} error={exceptions.error} onRetry={exceptions.refetch} offset={pageOffset} limit={pageLimit} onOffset={onExceptionsOffset} />
      <MetricReviewQueue enabled={panelEnabled(rec, "exceptions") && ["RSK", "NW"].includes(rec?.family)} data={exceptions.data} loading={exceptions.loading} error={exceptions.error} onRetry={exceptions.refetch} onSelect={setSelectedLead} offset={pageOffset} limit={pageLimit} onOffset={onExceptionsOffset} />
      <MetricExceptions enabled={panelEnabled(rec, "exceptions") && !["SRV", "PEN", "CAP", "RSK", "NW"].includes(rec?.family)} data={exceptions.data} loading={exceptions.loading} error={exceptions.error} onRetry={exceptions.refetch} offset={pageOffset} limit={pageLimit} onOffset={onExceptionsOffset} />
      <MetricNetworkPanel
        enabled={panelEnabled(rec, "network")}
        data={drivers.data || evidence.data}
        loading={drivers.loading}
        error={drivers.error}
        onRetry={drivers.refetch}
        onSelect={(n) => { if (n?.id) { onFilter("entity", n.id); setSelectedLead(n); } }}
      />
      <MetricNetworkIntel
        enabled={rec?.family === "NW" && panelEnabled(rec, "network")}
        data={drivers.data}
        loading={drivers.loading}
        error={drivers.error}
        onRetry={drivers.refetch}
        onSelect={(n) => { if (n?.id) { onFilter("entity", n.id); setSelectedLead(n); } }}
      />
      <MetricExplainability enabled={rec?.family === "RSK" && panelEnabled(rec, "evidence")} data={evidence.data} loading={evidence.loading} error={evidence.error} onRetry={evidence.refetch} />
      <MetricComparables enabled={rec?.family === "RSK" && panelEnabled(rec, "evidence")} data={evidence.data} loading={evidence.loading} error={evidence.error} onRetry={evidence.refetch} />
      <MetricRecovery enabled={rec?.family === "RSK" && panelEnabled(rec, "drivers")} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricInvestigativeEvidence enabled={rec?.family === "NW" && panelEnabled(rec, "evidence")} data={evidence.data} loading={evidence.loading} error={evidence.error} onRetry={evidence.refetch} />
      <MetricReviewDecision enabled={["RSK", "NW"].includes(rec?.family)} metricId={metricId} lead={selectedLead} family={rec?.family} />
      <MetricEvidence enabled={panelEnabled(rec, "evidence")} data={evidence.data} loading={evidence.loading} error={evidence.error} onRetry={evidence.refetch} />
      <MetricSimulation enabled={panelEnabled(rec, "simulation") && ["SRV", "PEN", "CAP"].includes(rec?.family)} metricId={metricId} scope={scope} offices={breakdown.data?.rows} />
      <MetricAsrScatter enabled={rec?.family === "ASR"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} onSelect={(z) => onFilter("zone", z)} />
      <MetricAsrSimulation enabled={rec?.family === "ASR"} metricId={metricId} zones={breakdown.data?.rows} scope={scope} />
      <MetricJourneyExtras enabled={rec?.family === "CIT"} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricPlatform enabled={["SYS", "DQA"].includes(rec?.family)} data={drivers.data} loading={drivers.loading} error={drivers.error} onRetry={drivers.refetch} />
      <MetricLineage enabled={panelEnabled(rec, "lineage")} data={lineage.data} loading={lineage.loading} error={lineage.error} onRetry={lineage.refetch} />
      <MetricRelated enabled={panelEnabled(rec, "related")} data={related.data} metric={rec} scope={scope} loading={related.loading} error={related.error} onRetry={related.refetch} />
      <MetricAINarrative enabled={panelEnabled(rec, "narrative")} metricId={metricId} scope={scope} />
      <MetricActions enabled={panelEnabled(rec, "actions")} metricId={metricId} scope={scope} family={rec?.family} />
      <MetricExport enabled={panelEnabled(rec, "export")} metricId={metricId} scope={scope} />
    </div>
  );
}
